#!/usr/bin/env python3
"""Suite de l'outil « types proposition et vote » (#2580) -- std-lib, hors ligne.

    python -I tools/test_2580-types-proposition-vote.py
    python -I tools/test_2580-types-proposition-vote.py --mutants
    python -I tools/test_2580-types-proposition-vote.py --contrat    # les comptes, pour la CI

CE QU'ELLE GARDE, ET POURQUOI ELLE EST SEPAREE DE L'AUTO-TEST.
`tools/2580-types-proposition-vote.py --selftest` verifie ses fonctions internes
sur une base fictive qu'il construit lui-meme, avec le lecteur P23-69. Cette
suite-ci prend l'outil par la LIGNE DE COMMANDE, ne lit que ce qu'un operateur
lirait (code de sortie, sortie standard et d'erreur, fichiers), compare le
comparateur a des documents ECRITS A LA MAIN dans la forme du lecteur, et lit
l'ordre des gestes dans le source (AST).

QUATRE CHOSES QUE L'AUTO-TEST NE PEUT PAS VOIR, ET QU'ELLE MESURE
  1. LE CABLAGE. L'auto-test teste `etapes_compilage`, pas l'endroit d'ou il est
     appele. Un appel retire (plus de compilation avant le commit, plus de
     repetition avant la pose, plus de feu vert avant tout) passe son auto-test.
     Les cas de `Cablage` lisent l'ordre des appels dans chaque mode.
  2. LE COMPILATEUR DU SERVEUR. Le 2026-12-14, un alias `AS Transaction` (mot
     reserve du T-SQL) a casse le lot inverse a la premiere repetition sur la
     base reelle : l'auto-test ne joue aucun T-SQL. L'outil compile maintenant
     ses lots par `SET NOEXEC ON` avant le premier INSERT ; ici, seul un plancher
     hors ligne est verifiable, et il est nomme comme tel.
  3. LA POSE SANS FEU VERT. Aucun cas ne joue une pose : le cas exige qu'elle
     refuse AVANT de chercher une base (web.config factice, port ferme).
  4. LES TROIS RESERVES DE LA REVUE DE #2603 (P23-99). Le retour arriere applique
     prend le feu vert nomme, et son lot ne supprime qu'une pose de l'outil ; la
     garde d'interpolation n'a plus de seuil de longueur ; les comptes de cette
     suite sont lus par la CI (`--contrat`), plus ecrits une deuxieme fois dans
     le workflow.

Aucun cas n'ouvre de connexion : le web.config factice pointe sur un port ferme.
"""

import ast
import concurrent.futures
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "2580-types-proposition-vote.py")
LECTEUR = "2457-p23-69-app60-schema.py"
PLANCHER = 100          # l'auto-test comptait 108 controles a l'ecriture de cette suite
FEU = "#issuecomment-1"


def run_tool(mode, *extra):
    cmd = [sys.executable, "-I", "-X", "utf8", TOOL, mode] + list(extra)
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


# ---------------------------------------------------------------- documents ecrits a la main
# La forme est celle du lecteur P23-69, lue sur le document reel de la base de
# pre-production (2026-12-14) : ni l'outil ni ses fixtures ne les produisent.
ALBUM = (
    "-- Album (id 371, statique 11111111-1111-1111-1111-111111111111) : 2 champ(s) vivant(s), "
    "3 entite(s) vivante(s)\n"
    "   Title                    String     ordre 0   titre\n"
    "   Images                   Entity     ordre 1   relation, aucune valeur\n")
FALLACY = (
    "-- Fallacy (id 376, statique 22222222-2222-2222-2222-222222222222) : 3 champ(s) vivant(s), "
    "175 entite(s) vivante(s)\n"
    "   Title                    String     ordre 0   titre\n"
    "   Family                   Entity     ordre 1   relation, aucune valeur\n"
    "   Pk                       Number     ordre 2   \n")
PROPOSITION = (
    "-- Change Proposal (id 391, statique ChangeProposal) : 10 champ(s) vivant(s), 0 entite(s) vivante(s)\n"
    "   Dataset                  String     ordre 0   \n"
    "   Pk                       String     ordre 1   \n"
    "   Column                   String     ordre 2   \n"
    "   CurrentValue             String     ordre 3   \n"
    "   ProposedValue            String     ordre 4   titre\n"
    "   Reason                   String     ordre 5   \n"
    "   State                    String     ordre 6   \n"
    "   PrUrl                    Hyperlink  ordre 7   \n"
    "   Author                   String     ordre 8   \n"
    "   CreatedAt                DateTime   ordre 9   \n")
VOTE = (
    "-- Vote (id 392, statique Vote) : 4 champ(s) vivant(s), 0 entite(s) vivante(s)\n"
    "   Proposal                 Entity     ordre 0   relation, aucune valeur\n"
    "   Voter                    String     ordre 1   titre\n"
    "   Value                    Number     ordre 2   \n"
    "   CreatedAt                DateTime   ordre 3   \n")


def document(blocs, vivants, supprimes=1, probleme=None):
    """Un document du lecteur : sain (`RESULTAT: 0`), ou portant son bloc PROBLEME
    (`RESULTAT: 1`, deux lignes de plus)."""
    queue = ("\nPROBLEME (jointure a zero, ce n'est pas une absence) :\n   %s\nRESULTAT: 1\n" % probleme
             if probleme else "\nRESULTAT: 0\n")
    return (
        "== TsDynDataContentType : vue ==\n"
        "   AppId, ContentTypeId, Name, StaticName, TransDeletedId\n"
        "\n"
        "== types de l'application 60 : %d vivant(s), %d supprime(s) ecarte(s) ==\n" % (vivants, supprimes)
        + "".join("\n" + b for b in blocs)
        + "\n\n   (1 champ(s) supprime(s) ecarte(s))\n"
        "\n== langues declarees : 1 dimension(s) ==\n"
        "   id 1   zone 3   fr-fr      French   active\n"
        + queue)


AVANT = document([ALBUM, FALLACY], 2)
APRES = document([ALBUM, PROPOSITION, FALLACY, VOTE], 4)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="t2580-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.config = self.write("web.config", '<add name="SiteSqlServer" connectionString='
                               '"Server=127.0.0.1,1;Database=none;User ID=none;Password=none;Connect Timeout=1" />')

    def write(self, nom, texte):
        chemin = os.path.join(self.dir, nom)
        with open(chemin, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(texte)
        return chemin

    def comparer(self, avant, apres):
        return run_tool("comparer", "--avant", self.write("avant.txt", avant),
                        "--apres", self.write("apres.txt", apres))


class LigneDeCommande(Base):
    def test_auto_test_de_l_outil_est_vert(self):
        """Contrat visible : l'auto-test compte ses controles, et le compte ne s'effondre pas."""
        r = run_tool("--selftest")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        m = re.search(r"^SELFTEST: (\d+)/(\d+)$", r.stdout, re.M)
        self.assertIsNotNone(m, r.stdout)
        self.assertEqual(m.group(1), m.group(2))
        self.assertGreaterEqual(int(m.group(2)), PLANCHER)

    def test_plan_sans_base(self):
        """`plan` ne lit aucune chaine de connexion et rend les 17 lignes et les deux lots."""
        r = run_tool("plan")
        self.assertEqual(r.returncode, 0, r.stderr)
        for aiguille in ("17 lignes en UNE transaction", "LOT DE POSE", "LOT DE RETOUR ARRIERE",
                         "rien ecrit", "retour arriere refuse"):
            self.assertIn(aiguille, r.stdout)
        r = run_tool("plan", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        tables = [l["table"] for l in d["lignes"]]
        self.assertEqual(len(tables), 17)
        self.assertEqual((tables.count("TsDynDataTransaction"), tables.count("TsDynDataContentType"),
                          tables.count("TsDynDataAttribute")), (1, 2, 14))
        # Aucune valeur du plan n'est un litteral du lot : tout passe par un parametre.
        for nom in ("ChangeProposal", "Change Proposal", "ProposedValue", "Vote", "Voter"):
            self.assertNotIn("N'" + nom + "'", d["pose"])
            self.assertNotIn("'" + nom + "'", d["pose"])
        self.assertEqual(d["pose"].count("THROW "), 6)

    def test_pose_exige_un_feu_vert_nomme(self):
        """Sans `--feu-vert`, la pose refuse avant de chercher une base : rien n'est ecrit."""
        sortie = os.path.join(self.dir, "sortie")
        r = run_tool("pose", "--config", self.config, "--dir", sortie, "--appliquer")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("feu vert", r.stderr)
        self.assertNotIn("TRANSACTION", r.stderr)
        self.assertNotIn("EXECUTION", r.stderr)
        self.assertFalse(os.path.exists(os.path.join(sortie, "rapport-pose.json")))

    def test_pose_avec_feu_vert_sans_appliquer_ne_fait_rien(self):
        """Le feu vert seul ne suffit pas : sans `--appliquer`, rien n'est tente, rien n'est ecrit."""
        sortie = os.path.join(self.dir, "sortie")
        r = run_tool("pose", "--config", self.config, "--dir", sortie, "--feu-vert", FEU)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("rien fait", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(sortie, "rapport-pose.json")))
        # Temoin dans le MEME cas : avec --appliquer, l'outil cherche la base (port ferme).
        r2 = run_tool("pose", "--config", self.config, "--dir", sortie, "--feu-vert", FEU, "--appliquer")
        self.assertNotEqual(r2.returncode, 0)
        self.assertNotIn("rien fait", r2.stdout)

    def test_les_modes_qui_touchent_une_base_exigent_leur_arguments(self):
        r = run_tool("repetition")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("exige --config", r.stderr)
        r = run_tool("inventaire", "--config", self.config)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("exige --dir", r.stderr)
        r = run_tool("comparer", "--avant", self.write("a.txt", AVANT))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("exige --avant et --apres", r.stderr)

    # ---- P23-99 : les trois reserves de la revue de #2603
    def test_le_retour_arriere_applique_exige_un_feu_vert_nomme(self):
        """Le retour arrière appliqué est le geste qui supprime : sans `--feu-vert`, il refuse
        avant de chercher une base. Un numéro d'issue n'est pas un feu vert."""
        sortie = os.path.join(self.dir, "sortie")
        for feu in (None, "#2580"):
            extra = ["--feu-vert", feu] if feu else []
            r = run_tool("retour-arriere", "--config", self.config, "--dir", sortie, "--appliquer", *extra)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("feu vert", r.stderr)
            self.assertIn("retour arriere", r.stderr)     # le refus nomme le geste
            self.assertNotIn("TRANSACTION", r.stderr)
            self.assertNotIn("EXECUTION", r.stderr)
        # Témoin dans le MÊME cas : avec un feu vert nommé, l'outil cherche la base (port ferme).
        r2 = run_tool("retour-arriere", "--config", self.config, "--dir", sortie, "--appliquer", "--feu-vert", FEU)
        self.assertNotEqual(r2.returncode, 0)
        self.assertNotIn("feu vert", r2.stderr)
        self.assertRegex(r2.stderr + r2.stdout, "TRANSACTION ANNULEE|EXECUTION ECHOUEE")

    def test_le_retour_arriere_a_blanc_atteint_la_base_sans_feu_vert(self):
        """Sans `--appliquer`, rien n'est supprimé : le feu vert n'est pas exigé (la garde ne
        refuse pas trop), et l'outil va jusqu'à la base."""
        sortie = os.path.join(self.dir, "sortie")
        r = run_tool("retour-arriere", "--config", self.config, "--dir", sortie)
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("feu vert", r.stderr)
        self.assertRegex(r.stderr + r.stdout, "TRANSACTION ANNULEE|EXECUTION ECHOUEE")

    def test_une_marque_etrangere_est_refusee_avant_la_base(self):
        """Le retour arrière ne supprime qu'une pose marquée par l'outil : une pose qui porterait
        une autre marque serait sans retour arrière. Refusée avant la base."""
        sortie = os.path.join(self.dir, "sortie")
        for mode in ("pose", "repetition"):
            for marque in ("etranger", "P2580-temp", "x-p2580-pose"):
                r = run_tool(mode, "--config", self.config, "--dir", sortie, "--feu-vert", FEU,
                             "--marque", marque, *(["--appliquer"] if mode == "pose" else []))
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("doit commencer par p2580-", r.stderr)
                self.assertNotIn("TRANSACTION", r.stderr)
                self.assertNotIn("EXECUTION", r.stderr)
        # Témoin dans le MÊME cas : la même pose, marquée par l'outil, cherche la base (port fermé).
        r2 = run_tool("pose", "--config", self.config, "--dir", sortie, "--feu-vert", FEU,
                      "--marque", "p2580-temoin", "--appliquer")
        self.assertNotEqual(r2.returncode, 0)
        self.assertNotIn("doit commencer par", r2.stderr)
        self.assertRegex(r2.stderr + r2.stdout, "TRANSACTION ANNULEE|EXECUTION ECHOUEE")

    def test_le_lot_de_retour_arriere_ne_supprime_qu_une_pose_de_l_outil(self):
        """Lu dans le plan publié (sortie JSON) : la garde de provenance est dans le lot, avant
        la première écriture, et la marque y est un paramètre -- jamais un littéral."""
        r = run_tool("plan", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        lot = json.loads(r.stdout)["retour_arriere"]
        garde = ("IF NOT EXISTS (SELECT 1 FROM TsDynDataTransaction WHERE TransactionId = @tx1 AND "
                 "LEFT([User], LEN(@pre)) = @pre) THROW 50026, ")
        self.assertEqual(lot.count(garde), 1)
        self.assertLess(lot.index(garde), lot.index("UPDATE TsDynDataAttribute SET TransDeletedId"))
        self.assertNotIn("p2580", lot)


class Comparateur(Base):
    """Le critere 2 de #2580, sur des documents ecrits a la main : seuls les deux
    types nouveaux separent l'avant de l'apres."""

    def assert_ecart(self, apres, etiquette):
        r = self.comparer(AVANT, apres)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("VERDICT : ROUGE", r.stdout)
        self.assertIn(etiquette, r.stdout)
        return r

    def test_sain(self):
        r = self.comparer(AVANT, APRES)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("VERDICT : VERT", r.stdout)
        self.assertIn("2 type(s) avant, 4 apres", r.stdout)
        self.assertIn("nouveau : Change Proposal (id 391), 10 champ(s)", r.stdout)
        self.assertIn("nouveau : Vote (id 392), 4 champ(s)", r.stdout)

    def test_un_champ_d_un_ancien_type_change_de_type(self):
        self.assert_ecart(document([ALBUM.replace("Entity     ordre 1", "String     ordre 1"), PROPOSITION,
                                    FALLACY, VOTE], 4), "CHAMPS MODIFIES : Album (id 371)")

    def test_un_ancien_type_perd_son_titre(self):
        self.assert_ecart(document([ALBUM.replace("ordre 0   titre", "ordre 0"), PROPOSITION, FALLACY, VOTE], 4),
                          "CHAMPS MODIFIES : Album (id 371)")

    def test_un_ancien_type_est_renomme(self):
        self.assert_ecart(document([ALBUM, PROPOSITION, FALLACY.replace("-- Fallacy (", "-- Fallacies ("), VOTE], 4),
                          "TYPE RENOMME : Fallacy (id 376) -> Fallacies")

    def test_un_ancien_type_disparait(self):
        self.assert_ecart(document([PROPOSITION, FALLACY, VOTE], 3), "TYPE DISPARU : Album (id 371)")

    def test_un_troisieme_type_apparait(self):
        intrus = "-- Report (id 393, statique Report) : 0 champ(s) vivant(s), 0 entite(s) vivante(s)\n"
        self.assert_ecart(document([ALBUM, PROPOSITION, FALLACY, VOTE, intrus], 5), "NOUVEAUX TYPES")

    def test_un_type_nouveau_porte_une_entite(self):
        self.assert_ecart(document([ALBUM, PROPOSITION, FALLACY,
                                    VOTE.replace("0 entite(s) vivante(s)", "1 entite(s) vivante(s)")], 4),
                          "ENTITES NOUVELLES : Vote porte 1 entite(s), attendu 0")

    def test_un_champ_du_plan_manque(self):
        self.assert_ecart(document([ALBUM, PROPOSITION.replace("   State                    String     ordre 6   \n", "")
                                    .replace("ordre 7", "ordre 6").replace("ordre 8", "ordre 7").replace("ordre 9", "ordre 8"),
                                    FALLACY, VOTE], 4), "CHAMPS DU PLAN : ChangeProposal")

    def test_le_titre_du_plan_se_deplace(self):
        sans = VOTE.replace("Voter                    String     ordre 1   titre", "Voter                    String     ordre 1")
        avec = sans.replace("Proposal                 Entity     ordre 0   relation, aucune valeur",
                            "Proposal                 Entity     ordre 0   titre · relation, aucune valeur")
        self.assert_ecart(document([ALBUM, PROPOSITION, FALLACY, avec], 4), "CHAMPS DU PLAN : Vote")

    def test_le_nombre_de_types_supprimes_change(self):
        self.assert_ecart(document([ALBUM, PROPOSITION, FALLACY, VOTE], 4, supprimes=2), "HORS TYPES")

    def test_une_langue_change(self):
        self.assert_ecart(APRES.replace("French", "Francais"), "HORS TYPES")

    def test_un_document_rouge_du_lecteur_est_un_ecart(self):
        """L'étiquette doit OUVRIR une ligne d'écart : le `diff` affiché plus bas recopie
        le bloc PROBLEME du document, chercher le mot seul dans la sortie ne prouve rien."""
        r = self.assert_ecart(document([ALBUM, PROPOSITION, FALLACY, VOTE], 4, probleme="types sans attribute : 1"),
                              "ECART : PROBLEME : un document porte un probleme du lecteur")
        self.assertIn("resultat du lecteur (avant, apres) : [0, 1]", r.stdout)

    def test_un_changement_de_contenu_est_note_et_non_exige(self):
        """Le nombre d'entites d'un ancien type est du contenu : note, jamais un ecart."""
        r = self.comparer(AVANT, document([ALBUM, PROPOSITION, FALLACY.replace("175 entite(s)", "176 entite(s)"), VOTE], 4))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("note : entites de Fallacy : 175 -> 176", r.stdout)

    def test_un_texte_sans_en_tete_de_type_ne_passe_pas(self):
        r = self.comparer("x", "y")
        self.assertEqual(r.returncode, 1)
        self.assertIn("VERDICT : ROUGE", r.stdout)


class Cablage(unittest.TestCase):
    """L'ordre des gestes, lu dans le source. Un appel retire passe l'auto-test."""

    @classmethod
    def setUpClass(cls):
        with open(TOOL, encoding="utf-8") as fh:
            cls.arbre = ast.parse(fh.read())
        cls.fonctions = {n.name: n for n in ast.walk(cls.arbre) if isinstance(n, ast.FunctionDef)}

    def appels(self, nom):
        """[(ligne, nom de la fonction appelee, premiere constante passee)] d'une fonction."""
        out = []
        for n in ast.walk(self.fonctions[nom]):
            if isinstance(n, ast.Call):
                callee = n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", "?")
                premier = next((a.value for a in n.args if isinstance(a, ast.Constant)), None)
                out.append((n.lineno, callee, premier))
        # Deux appels de meme nom sur une ligne, l'un sans constante (un nom) : le tri ne
        # doit pas comparer None a une chaine (P23-99, temoin de la garde de provenance).
        return sorted(out, key=lambda t: (t[0], t[1], "" if t[2] is None else str(t[2])))

    def ligne(self, nom, fonction, premier=None):
        touches = [l for l, c, p in self.appels(nom) if c == fonction and (premier is None or p == premier)]
        self.assertTrue(touches, "%s : appel a %s(%r) introuvable" % (nom, fonction, premier))
        return touches[0]

    def test_seuls_deux_modes_committent(self):
        commiteurs = sorted(n for n in self.fonctions
                            if any(c == "executer" and p == "commit" for _l, c, p in self.appels(n)))
        self.assertEqual(commiteurs, ["pose_mode", "retour_arriere_mode"])

    def test_la_repetition_garde_puis_compile_puis_ne_commite_jamais(self):
        self.assertEqual([p for _l, c, p in self.appels("repetition_mode") if c == "executer"], ["rollback"])
        ordre = [self.ligne("repetition_mode", "garde_avant_pose"),
                 self.ligne("repetition_mode", "compiler_lots"),
                 self.ligne("repetition_mode", "executer")]
        self.assertEqual(ordre, sorted(ordre))

    def test_la_pose_feu_vert_puis_repetition_puis_compilation_puis_commit(self):
        premier = self.fonctions["pose_mode"].body[0]
        self.assertIsInstance(premier, ast.Expr)
        self.assertEqual(getattr(premier.value.func, "id", None), "garde_feu_vert")
        sans_appliquer = [n for n in ast.walk(self.fonctions["pose_mode"])
                          if isinstance(n, ast.If) and isinstance(n.test, ast.UnaryOp)
                          and getattr(n.test.operand, "id", None) == "appliquer"]
        self.assertEqual(len(sans_appliquer), 1)
        self.assertTrue(any(isinstance(e, ast.Return) for e in sans_appliquer[0].body))
        ordre = [self.ligne("pose_mode", "garde_feu_vert"),
                 sans_appliquer[0].lineno,
                 self.ligne("pose_mode", "repetition_mode"),
                 self.ligne("pose_mode", "garde_avant_pose"),
                 self.ligne("pose_mode", "compiler_lots"),
                 self.ligne("pose_mode", "executer", "commit")]
        self.assertEqual(ordre, sorted(ordre))
        self.assertEqual(len(set(ordre)), len(ordre))   # strictement croissant

    def test_le_retour_arriere_ne_commite_qu_avec_appliquer(self):
        bloc = [n for n in ast.walk(self.fonctions["retour_arriere_mode"])
                if isinstance(n, ast.If) and isinstance(n.test, ast.UnaryOp)
                and getattr(n.test.operand, "id", None) == "appliquer"]
        self.assertEqual(len(bloc), 1)
        self.assertTrue(any(isinstance(e, ast.Return) for e in bloc[0].body))
        # Le commit est APRES le bloc `if not appliquer` (qui retourne).
        self.assertLess(bloc[0].end_lineno, self.ligne("retour_arriere_mode", "executer", "commit"))

    def test_le_retour_arriere_exige_le_feu_vert_avant_de_commite(self):
        """P23-99 : la garde est l'instruction qui SUIT le bloc `if not appliquer`, au premier
        niveau du corps -- ni dans une branche, ni après le commit."""
        corps = self.fonctions["retour_arriere_mode"].body
        i = next(k for k, n in enumerate(corps) if isinstance(n, ast.If) and isinstance(n.test, ast.UnaryOp)
                 and getattr(n.test.operand, "id", None) == "appliquer")
        garde = corps[i + 1]
        self.assertIsInstance(garde, ast.Expr)
        self.assertIsInstance(garde.value, ast.Call)
        self.assertEqual(getattr(garde.value.func, "id", None), "garde_feu_vert")
        self.assertLess(garde.lineno, self.ligne("retour_arriere_mode", "executer", "commit"))

    def test_le_retour_arriere_compile_avant_de_commite(self):
        self.assertLess(self.ligne("retour_arriere_mode", "compiler_lots"),
                        self.ligne("retour_arriere_mode", "executer", "commit"))

    def test_les_lots_ne_portent_aucun_alias_de_la_liste_reservee_du_lecteur(self):
        """Plancher hors ligne, relu par la sortie JSON du plan : la grammaire du
        serveur, c'est `compiler_lots` (SET NOEXEC ON), qui ne se joue pas hors ligne."""
        spec = importlib.util.spec_from_file_location("lecteur", os.path.join(os.path.dirname(TOOL), LECTEUR))
        lecteur = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(lecteur)
        self.assertIn("TRANSACTION", lecteur.REFUSED_KEYWORDS)   # le temoin voit un 1
        r = run_tool("plan", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.loads(r.stdout)
        for cle in ("pose", "retour_arriere"):
            alias = {a.upper() for a in re.findall(r"\bAS\s+(\w+)", d[cle])}
            self.assertTrue(alias, cle)
            self.assertEqual(alias & set(lecteur.REFUSED_KEYWORDS), set(), cle)


MUTANTS = [
    # (nom, ancre, remplacement) -- l'ancre doit etre lue EXACTEMENT une fois, sinon la batterie
    # la compte comme un trou du banc. Six gardes du lot inverses sont aussi recopiees par
    # l'auto-test de l'outil comme chaines de controle : leur ancre est prise DANS le lot
    # (la fin de la phrase, ou la ligne qui suit), sinon la mutation toucherait le temoin
    # en meme temps que la garde et le mutant survivrait sans avoir ete joue.
    # Une ancre multiligne se lit sur le texte normalise en LF (lecture `newline=None`) :
    # un checkout `core.autocrlf=true` lit la meme ancre qu'un checkout LF.
    ("m1-garde-de-presence-du-lot-desactivee",
     'OR Name IN (@n1, @n2))) ', 'OR 1 = 0) '),
    ("m2-compte-des-champs-ecrits-non-garde",
     'IF @na <> %d THROW 50015, ', 'IF 0 <> %d THROW 50015, '),
    ("m3-retour-arriere-marque-un-champ-qui-porte-une-valeur",
     '"WHERE ContentTypeId IN (@ct1, @ct2) AND TransDeletedId IS NULL "\n'
     '        "AND NOT EXISTS (SELECT 1 FROM TsDynDataValue v WHERE v.AttributeId = TsDynDataAttribute.AttributeId) "',
     '"WHERE ContentTypeId IN (@ct1, @ct2) AND TransDeletedId IS NULL "'),
    ("m4-retour-arriere-marque-un-champ-qui-porte-une-relation",
     '"AND NOT EXISTS (SELECT 1 FROM TsDynDataRelationship r "\n'
     '        "WHERE r.AttributeId = TsDynDataAttribute.AttributeId);",',
     ','),
    ("m5-retour-arriere-ne-verifie-pas-le-compte-des-types-marques",
     'IF @@ROWCOUNT <> 2 THROW 50001, ', 'IF 0 <> 2 THROW 50001, '),
    ("m6-retour-arriere-oublie-l-historique-pour-la-transaction",
     '"AND NOT EXISTS (SELECT 1 FROM TsDynDataHistory WHERE TransactionId = @tx1) "', '""'),
    ("m7-retour-arriere-supprime-la-transaction_sans_condition",
     '"IF NOT EXISTS (SELECT 1 FROM TsDynDataContentType WHERE TransCreatedId = @tx1 "',
     '"IF 1 = 1 OR NOT EXISTS (SELECT 1 FROM TsDynDataContentType WHERE TransCreatedId = @tx1 "'),
    ("m8-comparateur-champs-modifies-aveugle",
     'problemes.append("CHAMPS MODIFIES : %s (id %s)" % (ta["nom"], i))', 'pass'),
    ("m9-comparateur-entites-nouvelles-acceptees",
     'problemes.append("ENTITES NOUVELLES : %s porte %s entite(s), attendu 0" % (t["statique"], t["entites"]))',
     'pass'),
    ("m10-comparateur-types-attendus-non-exiges",
     'if statiques != sorted(t["StaticName"] for t in attendu):', 'if False:'),
    ("m11-comparateur-en-tete-des-supprimes-aveugle",
     'autres.append("   supprime(s) ecarte(s) : " + m.group(2))',
     'autres.append("   supprime(s) ecarte(s) : ")'),
    ("m12-comparateur-titre-toujours-faux",
     r'titre = marques == "titre" or marques.startswith("titre · ")', 'titre = False'),
    ("m13-feu-vert-tout-passe",
     'not _RE_FEU_VERT.search(texte)', 'False'),
    ("m14-garde-de-lecture-accepte-un-print",
     r'r"(?is)^\(*\s*(SELECT|WITH)\b"', r'r"(?is)^\(*\s*(SELECT|WITH|PRINT)\b"'),
    ("m15-garde-de-lecture-perd-delete",
     r'r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|"',
     r'r"\b(INSERT|UPDATE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|GRANT|"'),
    ("m16-garde-de-lecture-perd-into",
     r'r"REVOKE|DENY|BACKUP|RESTORE|REINDEX|INTO)\b', r'r"REVOKE|DENY|BACKUP|RESTORE|REINDEX)\b'),
    ("m17-lecture-commitee",
     'if lecture and mode != "rollback":', 'if False:'),
    ("m18-mode-inconnu-accepte",
     'if mode not in ("rollback", "commit"):', 'if False:'),
    ("m19-garde-avant-pose-aveugle-a-la-presence",
     'if inv["presence"]:', 'if False:'),
    ("m20-garde-avant-pose-aveugle-aux-declencheurs",
     'if inv["declencheurs"]:', 'if False:'),
    ("m21-garde-avant-pose-aveugle-aux-colonnes",
     'if absentes:', 'if False:'),
    ("m22-verdict-compteurs-non-exiges",
     'and rap["compteurs"]["identiques"] and list(codes) == [0, 0, 0, 0]',
     'and list(codes) == [0, 0, 0, 0]'),
    ("m23-verdict-document-retour-non-exige",
     '"document_apres_retour_identique": texte_retour == texte_avant,',
     '"document_apres_retour_identique": True,'),
    ("m24-verdict-document-hors-transaction-non-exige",
     '"document_hors_transaction_identique": texte_hors == texte_avant,',
     '"document_hors_transaction_identique": True,'),
    ("m25-verdict-13-champs-verts",
     'and ids_pose.get("Attributes") == N_CHAMPS and ids_pose.get("DistinctAttributeIds") == N_CHAMPS',
     'and ids_pose.get("DistinctAttributeIds") == N_CHAMPS'),
    ("m26-plan-value-en-chaine",
     '("Value", "Number", False)', '("Value", "String", False)'),
    ("m27-compteurs-de-la-pose-tous-permis",
     'if delta != attendus.get(cle, 0):', 'if False:'),
    ("m28-compilation-jamais-jouee-dans-la-repetition",
     '    compiler_lots(cs, [("pose", sql_pose, p_pose), ("retour-arriere", sql_retour, p_retour)])\n', ''),
    ("m29-compilation-jamais-jouee-avant-le-commit",
     '    compiler_lots(cs, [("pose", sql_pose, params), ("retour-arriere", *lot_retour_arriere())])\n', ''),
    ("m30-pose-commite-sans-repetition",
     '    if repetition_mode(cs, lecteur, dossier / "repetition", marque + "-repetition", False) != 0:',
     '    if False:'),
    ("m31-pose-sans-feu-vert-execute",
     '    garde_feu_vert(feu_vert)\n    if not appliquer:', '    if not appliquer:'),
    ("m32-pose-sans-appliquer-execute",
     'La pose exige --appliquer ET --feu-vert <source>.")\n        return 0',
     'La pose exige --appliquer ET --feu-vert <source>.")\n        pass'),
    ("m33-retour-arriere-commite-sans-compiler",
     '        compiler_lots(cs, [("retour-arriere", sql, params)])\n', ''),
    ("m34-compilation-un-set-etranger-est-accepte",
     'if s["sql"].strip().upper() not in ("SET NOEXEC ON", "SET NOEXEC OFF"):',
     'if s["sql"].strip().upper() not in ("SET NOEXEC ON", "SET NOEXEC OFF", "SET NOCOUNT ON"):'),
    # Le defaut rencontre le 2026-12-14 : une en-tete retapee (un lettre de moins) et
    # tout document sain se lisait HORS TYPES. Ce mutant est ce defaut, rejoue.
    ("m35-comparateur-en-tete-retapee",
     r'supprime\(s\) ecarte\(s\) ==', r'supprime\(s\) ecart\(s\) =='),
    ("m36-garde-d-interpolation-desactivee",
     'if valeur in s["sql"]:', 'if False:'),
    ("m37-retour-arriere-marque-un-type-qui-porte-une-entite",
     '"AND NOT EXISTS (SELECT 1 FROM TsDynDataEntity e "\n'
     '        "WHERE e.ContentTypeId = TsDynDataContentType.ContentTypeId);",',
     '"AND 1 = 1",'),
    ("m38-comparateur-type-renomme-accepte",
     'problemes.append("TYPE RENOMME : %s (id %s) -> %s" % (ta["nom"], i, tb["nom"]))', 'pass'),
    ("m39-comparateur-type-disparu-accepte",
     'problemes.append("TYPE DISPARU : %s (id %s)" % (ta["nom"], i))', 'pass'),
    ("m40-comparateur-hors-types-aveugle",
     'if a["autres"] != b["autres"]:', 'if False:'),
    ("m41-comparateur-probleme-du-lecteur-accepte",
     'if a["probleme"] or b["probleme"]:', 'if False:'),
    ("m42-retour-arriere-ne-verifie-pas-les-champs-supprimes",
     'IF @@ROWCOUNT <> @na THROW 50006, ', 'IF 0 <> @na THROW 50006, '),
    ("m43-verdict-une-transaction-non-supprimee-est-verte",
     'and ids_retour.get("TransactionDeleted") == 1)', 'and ids_retour.get("TransactionDeleted") in (0, 1))'),
    # ---- P23-99 : une mutation par garde ajoutee. Les ancres sont des fragments du source
    # (un appel, une ligne de lot, une affectation), jamais recopies tels quels par un temoin
    # de l'auto-test : sinon la mutation toucherait le temoin en meme temps que la garde.
    ("m44-garde-d-interpolation-a-un-seuil-de-longueur",
     'if valeur in s["sql"]:', 'if len(valeur) >= 4 and valeur in s["sql"]:'),
    ("m45-retour-arriere-applique-sans-feu-vert-execute",
     '    garde_feu_vert(feu_vert, "le retour arriere")\n', ''),
    ("m46-retour-arriere-supprime-une-pose-etrangere",
     '"IF NOT EXISTS (SELECT 1 FROM TsDynDataTransaction WHERE TransactionId = @tx1 "',
     '"IF 1 = 1 OR NOT EXISTS (SELECT 1 FROM TsDynDataTransaction WHERE TransactionId = @tx1 "'),
    ("m47-retour-arriere-controle-de-provenance-aveugle",
     '"AND LEFT([User], LEN(@pre)) = @pre) "', '"AND 1 = 1) "'),
    ("m48-une-marque-etrangere-acceptee",
     '    marque = args.marque or (PREFIXE + mode + "-" + horloge())\n    garde_marque(marque)\n',
     '    marque = args.marque or (PREFIXE + mode + "-" + horloge())\n'),
    ("m49-retour-arriere-cherche-une-autre-marque",
     'params["@pre"] = PREFIXE', 'params["@pre"] = "p2580"'),
    ("m50-un-parametre-sans-valeur-passe-la-garde",
     'if not valeur:', 'if False:'),
    ("m51-retour-arriere-conseille-sans-feu-vert",
     '"python -I tools/%s retour-arriere --config <web.config> --feu-vert <source> --appliquer"',
     '"python -I tools/%s retour-arriere --config <web.config> --appliquer"'),
]

SELF = os.path.abspath(__file__)
# Posee dans l'environnement d'une suite rejouee par la batterie : le cas qui joue la batterie
# s'y saute lui-meme, sinon batterie -> suite -> batterie -> ... ne s'arrete pas.
ENFANT = "P2580_BATTERIE_ENFANT"


def lignes_rouges(resultat):
    """Les lignes `FAIL:` et `ERROR:` d'une suite rejouee, lues sur les DEUX flux."""
    lignes = []
    for flux in (resultat.stdout, resultat.stderr):
        lignes += [l for l in flux.splitlines() if l.startswith(("FAIL:", "ERROR:"))]
    return lignes


def temoin(resultat):
    """Pour un mutant tue par l'auto-test de l'outil : le premier controle que
    l'auto-test dit rouge (`ROUGE : <nom>`), relu dans les deux flux de la suite."""
    for flux in (resultat.stdout, resultat.stderr):
        # Le motif entre parentheses peut en porter lui-meme (un message de refus de l'outil,
        # « refus d un autre motif : REFUS: … (etape x) ») : une imbrication est lue.
        m = re.search(r"ROUGE(?: \((?:[^()]|\([^()]*\))*\))? : (.+)", flux)
        if m:
            return m.group(1).strip()
    return None


def jouer_mutant(name, old, new):
    """Joue UN mutant sur une copie jetable de l'outil (avec le lecteur et la suite).
    -> (nom, nombre d'ancres lues, code de sortie de la suite, lignes rouges, temoin)."""
    tmp = tempfile.mkdtemp(prefix="mut2580-")
    try:
        tool = os.path.join(tmp, os.path.basename(TOOL))
        test = os.path.join(tmp, os.path.basename(SELF))
        shutil.copy(TOOL, tool)
        shutil.copy(os.path.join(os.path.dirname(TOOL), LECTEUR), os.path.join(tmp, LECTEUR))
        shutil.copy(SELF, test)
        # L'ancre doit etre lue EXACTEMENT une fois : introuvable, le mutant ne dit rien ;
        # presente deux fois (le lot ET la chaine de controle de l'auto-test), une mutation
        # des deux exemplaires touperait le temoin en meme temps que la garde, et le
        # mutant survivrait sans avoir ete joue. Dans les deux cas il n'est pas joue, et la
        # batterie le compte comme un trou (sortie 1). Le texte est lu normalise en LF.
        with open(tool, encoding="utf-8", newline=None) as fh:
            src = fh.read()
        remplaces, n = re.subn(re.escape(old), lambda m: new, src)
        if n != 1:
            return name, n, None, [], None
        with open(tool, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(remplaces)
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", test], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=tmp,
                           env=dict(os.environ, **{ENFANT: "1"}))
        return name, n, r.returncode, lignes_rouges(r), temoin(r)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def mutants(noms=None):
    """Batterie de mutants : chacun doit ALLUMER cette suite, sur une copie jetable.

    L'outil, le lecteur P23-69 et la suite sont copies HORS de tout depot ; la
    mutation est appliquee a la copie de l'outil, puis la copie de la suite est
    jouee. Les mutants se jouent en parallèle (des dossiers jetables distincts,
    rien de partage) et se racontent dans l'ordre de la liste. Un mutant qui
    survit (exit 0) sort en 1 : c'est un trou du banc.
    """
    connus = [m[0] for m in MUTANTS]
    inconnus = [n for n in (noms or ()) if n not in connus]
    if inconnus:
        print("MUTANT INCONNU : %s -- rien joue" % inconnus)
        return 1
    retenus = [m for m in MUTANTS if noms is None or m[0] in noms]
    survivants = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        for name, n, rc, fails, vu in pool.map(lambda m: jouer_mutant(*m), retenus):
            if n != 1:
                print("%s : ANCRE LUE %d FOIS (attendu 1) -- MUTANT NON JOUE" % (name, n))
                survivants.append(name)
                continue
            print("%s : %s (exit %s)" % (name, "TUE" if rc != 0 else "SURVIVANT", rc))
            if fails:
                print("  " + "\n  ".join(fails[:3]))
            if vu:
                print("  controle rouge de l auto-test : " + vu)
            if rc == 0:
                survivants.append(name)
    print()
    if survivants:
        print("MUTANTS SURVIVANTS : %d / %d -> %s" % (len(survivants), len(retenus), survivants))
        return 1
    print("BATTERIE : %d mutants joues, %d tues" % (len(retenus), len(retenus)))
    return 0


class Batterie(unittest.TestCase):
    """La batterie de mutants est un harnais : ce qu'elle promet de montrer doit se voir."""

    def test_le_nom_du_cas_rouge_est_imprime(self):
        """Un mutant tue imprime le nom du cas qui l'a tue, par le vrai chemin."""
        if os.environ.get(ENFANT):
            self.skipTest("suite jouee par la batterie : pas de recursion")
        tmp = tempfile.mkdtemp(prefix="e2580-")
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copy(TOOL, os.path.join(tmp, os.path.basename(TOOL)))
        shutil.copy(os.path.join(os.path.dirname(TOOL), LECTEUR), os.path.join(tmp, LECTEUR))
        test = os.path.join(tmp, os.path.basename(SELF))
        shutil.copy(SELF, test)
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", test, "--mutants", MUTANTS[0][0]],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=tmp,
                           env=dict(os.environ, **{ENFANT: "1"}))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("BATTERIE : 1 mutants joues, 1 tues", r.stdout)
        self.assertIn("\n  FAIL: test_", r.stdout)

    def test_le_contrat_rend_les_comptes_de_la_suite(self):
        """La CI lit les comptes ici (`--contrat`) au lieu de les écrire une deuxième fois dans
        le workflow : la commande rend ce que la suite compte, par le vrai chemin."""
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", SELF, "--contrat"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=os.path.dirname(SELF) or None)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        d = json.loads(r.stdout)
        attendus = sum(unittest.defaultTestLoader.loadTestsFromTestCase(c).countTestCases()
                       for c in (LigneDeCommande, Comparateur, Cablage, Batterie))
        self.assertEqual((d["cas"], d["mutants"]), (attendus, len(MUTANTS)))
        self.assertEqual(d["plancher_auto_test"], PLANCHER)


def contrat():
    """Les comptes de cette suite, pour la CI (P23-99) : une seule source. Le workflow lit
    ici le nombre de cas et de mutants au lieu de les porter une deuxieme fois."""
    cas = sum(unittest.defaultTestLoader.loadTestsFromTestCase(c).countTestCases()
              for c in (LigneDeCommande, Comparateur, Cablage, Batterie))
    print(json.dumps({"cas": cas, "mutants": len(MUTANTS), "plancher_auto_test": PLANCHER}, sort_keys=True))
    return 0



if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--mutants" in argv:
        apres = argv[argv.index("--mutants") + 1:]
        sys.exit(mutants(apres or None))
    if "--contrat" in argv:
        sys.exit(contrat())
    unittest.main(verbosity=2)
