#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gardes de refus G1-G3 de l'outil de reinjection EAV (#2326) - stdlib, hors ligne.

    python tools/test_458-eav-reinject-guards.py

POURQUOI CE FICHIER EXISTE. `tools/458-eav-reinject.py` lit et ecrit la base DNN, ce
que seule la lane qui la sert peut faire : son dry-run exige la base. Les gardes
exigees par la revue ai-01 (c.7053569313) doivent pourtant se rejouer partout,
parce que l'outil tournera sur le staging - une copie de la prod que M1 n'a pas
mesuree. Ce test charge le module SANS se connecter (EXP.run_query remplace par un
faux qui sert des rangees synthetiques) et eprouve chaque garde, son controle
inverse (entree saine acceptee) ET SA MUTATION (garde neutralisee dans le source ->
le meme defaut passe sans refus : le test epingle la garde, pas un effet de bord).

LES TROIS GARDES (revue c.7053569313) :
  G1  une paire (app cible, GUID) qui designe plus d'une entite vivante — les
      valeurs des deux entites se melangeraient sous une meme cle et le writer
      prendrait la premiere ligne. Refus au dry-run (fetch_target) + re-detection
      in-tx dans le writer (source PS, non executee ici).
  G2  un vainqueur de la carte d'apps sans marge — matched == 0 (le contenu n'a
      rien departage) ou 2e candidat a matched == vainqueur (l'overlap de GUIDs
      ne departage plus rien entre deux copies d'un meme gabarit).
  G3  une carte non injective — deux apps du registre vers la meme app cible.

RETOUCHES P23-27 (contre-revue po-2024 c.7057778259) — trois proprietes de plus :
  R1  la carte d'apps est imprimee AVANT fetch_target : un refus (G1, dimension
      absente) se lit alors sur des apps etablies (resolve_target).
  R2  le REFUS (G1) liste les EntityId des paires, pas seulement leur nombre, et
      le refus tient meme si cette seconde lecture echoue.
  R3  le source ne met plus une rangee « servie » et le ValueId MAX sur la meme
      ligne — regle refutee par M1/M3 (c.7050026044 : le MAX ne departage que les
      rangees d'une meme entite). Garde de SOURCE : un detecteur des formulations
      ecrites, pas une preuve d'absence d'idee. La retouche du docstring (l. 39)
      est une precision de prose, sans garde machine : le defaut y etait une
      implicature (« la rangee au MAX »), pas une phrase.

RESERVES DE LA CONTRE-REVUE #2362 (ai-01 c.7131327983, P23-38) — deux cas de plus :
  R4  le fragment FROM..WHERE de g1_entity_ids est le MEME que celui de la requete
      de comptage : les ids listes sont exactement ceux qui ont ete comptes. Le
      detecteur compare les SQL captures a l'execution (ce que l'outil ENVOIE) ;
      deux mutations retirent `TransDeletedId IS NULL` d'un seul des deux cotes, une
      troisieme ajoute un JOIN a la seule liste (contre-revue po-2024 : sous une
      ancre WHERE, ce mutant restait vert), et un controle inverse verifie qu'une
      divergence hors FROM..WHERE ne rougit pas.
  R5  l'avertissement « la base a bouge entre les deux lectures » (liste plus
      courte ou plus longue que le compte) a son cas, son temoin muet quand les
      deux concordent, et sa mutation.
ECRASEMENT NOMME (P24-51, ne de la mesure de P24-32). Le bloc de tete dit qu'un
CONFLIT « aucune ecriture » ; la base servie porte encore l'ancienne valeur du
registre pour trois cellules corrigees en typographie. Quatre proprietes de plus :
  F1  --force ne sort du CONFLIT que la cellule NOMMEE (GUID complet, champ,
      langue) ; tout autre conflit refuse l'apply comme avant (compute_actions).
  F2  un nom qui ne designe aucune cellule du plan est un REFUS (faute de frappe) ;
      un nom dont la cellule n'est pas en conflit est rapporte sans ecriture forcee.
  F3  le writer epingle la rangee lue par le dry-run (ValueId MAX de la dimension)
      et exige qu'elle porte ENCORE la valeur mesuree, comparaison ORDINALE — une
      rangee, sinon ROLLBACK (WRITER_PS, lue ici, jamais executee).
  F4  la valeur d'avant d'un ecrasement est sauvegardee AVANT la transaction
      (`reinject-force-prior-*.json`, ecrit avant l'appel du writer) — garde de
      SOURCE, comme R3 : elle voit la place du nom, pas le contenu du fichier.

BORNE JUSQU'AU WRITER (P24-55, contre-revue po-2023 c.6093174887) — trois de plus :
  B1  l'apply borne ne transmet au writer QUE les cellules nommees : 7 traductions
      nommees -> 7 INSERT et aucune base fr, meme quand une base fr hors lot derive.
      Le writer est remplace par un CAPTEUR (il n'ecrit rien) : c'est ce que l'apply
      PASSE qui est affirme, pas un effet en base. Controle inverse : nommer en plus
      B Summary en et sa base fr rend 8 ecritures dimensionnees dont 1 FR_UPDATE.
  B2  les deux listes de cellules ecartees (`SKIP_PRESERVED_2181`, `FR_EXCLUDED`) ne
      valent que pour un perimetre NOMME : sans `--only-cell` elles ne bloquent ni le
      dry-run ni l'apply (une cellule que personne n'a nommee n'est pas une demande).
  B3  `--force` sur une cellule que `--only-cell` a exclue est un REFUS de perimetre.
  B4  quand le seul blocage est une cellule nommee qu'un reglage ecarte, le verdict et
      le refus d'apply ne parlent pas de « conflits ou cibles manquantes » — il n'y en
      a pas ; ils nomment le reglage. Le temoin de l'autre branche est le cas du
      conflit hors lot, qui epingle la phrase quand le conflit existe.

LEVIER NOMME de la base fr du bloc (P24-54). La base fr du bloc « L'argumentation »
est FR_EXCLUDED par defaut (arbitrage du 20/11) et AUCUNE option ne levait l'exclusion :
la correction du registre n'avait aucun chemin vers la base servie. `--fr-force
GUID:CHAMP` la leve pour UN nom, le sien. Neuf proprietes de plus :
  L1  sans le levier, le bloc reste FR_EXCLUDED — nomme ou pas en `--only-cell` ;
  L2  le nom complet leve l'exclusion pour cette seule base : op FR_FORCE (jamais le
      chemin FR_UPDATE), montree a blanc, GUID COMPLET au rapport ;
  L3  tout autre nom, et toute forme incomplete, est un REFUS avant toute lecture ;
  L4  exclue (`--fr-exclude`) ET nommee (`--fr-force`) sur la meme base : REFUS ;
  L5  le levier sur une base hors du perimetre `--only-cell` est un REFUS de perimetre ;
  L6  une base nommee deja egale au registre est FR_SAME : rien a reecrire ;
  L7  l'apply transmet UN FR_FORCE avec sa valeur d'avant, et ecrit
      `reinject-fr-force-prior-*.json` AVANT l'appel du writer (capteur) ;
  L8  la branche FR_FORCE du writer porte la discipline de `--force` (source LUE), et
      la garde « #2181 identique » n'accepte que LE nom, UNE fois, sur la rangee du
      dry-run, la base valant le registre — cette garde est aussi JOUEE : ses lignes de
      decision sont extraites du script et executees sous PowerShell, un payload factice
      a la main (le script entier, lui, exige la base) ;
  L9  le post-contrat de `run_writer` n'accepte la base changee que pour LE nom, UNE
      fois, la base valant le registre sur la rangee mesuree avant, #2182 intact.

LISTE FERMEE du levier (P24-81, #135 c.7345303588). `--fr-force` accepte trois noms, plus
un : le bloc, et la base fr `Link` des deux cartes de telechargement (6A24AE92… et
C50AC298…). Decision de coordination du 02/12, revocable par l'owner. Sept proprietes de
plus (`LevierListeFermee`) :
  N1  la liste est fermee, et chaque entree cite sa decision ;
  N2  un GUID arbitraire, un quasi-identique, un nom de la liste sous un autre champ :
      REFUS avant toute lecture — le refus imprime la liste, avec ses decisions ;
  N3  nommer une carte ne leve PAS l'exclusion par defaut du bloc ; le bloc nomme avec
      une autre base est un REFUS — il s'ecrit seul ;
  N4  CHAQUE nom doit etre au plan : le refus de perimetre nomme les absents, eux seuls ;
  N5  replique hors ligne du plan attendu par W2-36 : perimetre borne aux 16 cellules
      des deux cartes + les deux noms -> 2 FR_FORCE, 14 INSERT, rien d'autre, « plan
      coherent » ; en --apply le writer recoit exactement cela ;
  N6  la sauvegarde d'avant porte, pour chaque base nommee, SA rangee (ValueId lu a la
      cible) — la sauvegarde inscrivait celle du bloc pour toute base nommee ;
  N7  une entree retiree de la liste fait refuser SON nom ;
  N8  un nom qui SORT de la liste est refuse comme un autre, avant toute lecture — la
      base fr `Content` de W2-40 (857B89C4…) l'a quittee le 02/01 (suite de #2847,
      c.8290446788 : cette actu est une fiche deplacee) ; sa ligne, réintroduite dans
      une copie, rend l'ancien plan. Le nom `Link` de W2-40 reste (`LevierW240`).
La garde « #2181 identique » est de plus JOUEE devant deux FR_FORCE de cartes, le bloc
non nomme (`Garde2181Levier`) : intact il passe, modifie il refuse — la garde n'a pas
change.

CARTE D'APPS NOMMEE (P24-67, arbitrage ai-01 c.7256010935). G2 reconnait une app cible
par son CONTENU fr : une app du registre qui n'a qu'UNE cellule de base fr devient
irresolvable des que cette cellule change (mesure web2, W2-19 c.7251421746 : app 48,
`cells_fr: 1, matched: 0`, un seul candidat). `--app-map APP:CIBLE` remplace ce
departage POUR CETTE SEULE APP. Cinq proprietes :
  M1  sans levier, la preuve imprimee et l'evidence sont celles d'avant (cle par cle) ;
  M2  l'app 48 a une seule cellule qui ne concorde plus passe avec `--app-map 48:48`
      (dry-run : 7 FORCE, 1 FR_DRIFT, « plan coherent »), la carte NOMMEE est imprimee
      avec son compte de GUID communs et parvient au writer en --apply ; le meme run
      SANS le nom est le REFUS (G2) que web2 a mesure ;
  M3  G4 : l'app nommee doit etre candidate et partager au moins un GUID avec le
      registre — nommer ne cree pas une identite ;
  M4  G5 : aucun autre candidat ne doit partager AUTANT de GUIDs (meme absence de
      marge que G2, ecrite a la main) ;
  M5  G3 reste : une carte nommee non injective est refusee.
Et trois refus de la ligne de commande : un nom mal forme et deux cibles pour une meme
app du registre (avant toute lecture), une app absente du registre (apres le registre,
avant la base).
Chaque garde a son mutant (le defaut passe sans elle : la carte se construit) et son
controle inverse (une marge reelle passe). Les rouges sont des ASSERTIONS : le banc de
cette classe rend l'ISSUE d'un appel (`issue`, `run_main`) au lieu de laisser sortir
une exception — sous mutation, un plantage est nomme (« attendu un REFUS, eu plante
KeyError: 48 »), jamais compte pour un refus. Sans le refus de forme, `pair` vaut None
et le deballage leve TypeError : le cas epingle le MESSAGE du refus, son jumeau (N78)
epingle le plantage qui le remplace.

FICHE AU FRANCAIS DEPLACE (W2-123, #2457 c.8270650833). Quand 2sxc enregistre une fiche
depuis l'ecran d'edition du site, le francais quitte la rangee sans langue pour celle de
`fr-FR`. L'outil lisait alors un francais vide et repondait `MISSING_ENTITY_OR_FIELD` :
un re-export du registre viderait ces textes dans le depot. Le francais se lit desormais
comme dans l'outil d'export (rangee sans langue quand elle en porte un, sinon rangee
fr-FR), et l'ecrivain REFUSE ces fiches en les nommant — il n'ecrit le francais que sur
la rangee sans langue. Proprietes de plus (`FicheFrDeplacee`, 22 cas) :
  D1  la base fr d'une fiche deplacee est FR_DEPLACEE (ni FR_MISSING, ni FR_FORCE) et
      chacune de ses traductions DEPLACEE (ni MISSING_ENTITY_OR_FIELD) ; aucune ecriture
      n'en resulte ;
  D2  le dry-run nomme les fiches et a un verdict a lui (rc 1) ; deux francais differents
      sont dits ; avec une autre cause, le verdict est celui des causes mixtes ;
  D3  `--apply` refuse par un message qui les nomme, avant tout dossier de sauvegarde et
      sans appel du writer ;
  D4  le rapport porte `fr_moved_refused` (la cle est ABSENTE sans fiche deplacee) ;
  D5  une fiche NON deplacee est classee comme avant (FR_SAME, FR_DRIFT) ;
  D6  `--only-cell` borne l'EVALUATION : une fiche deplacee hors perimetre ne bloque
      rien, nommee elle est refusee et nommee ;
  D7  une cible sans dimension fr-FR declare aucune fiche deplacee ; la cle fr-FR est
      reconnue quelle que soit sa casse, et resolue PAR ZONE ;
  D8  une cible batie a la main (sans `fr_dim_by_app`) se lit comme avant ;
  D9  la carte d'apps lit le francais de meme : une cellule reconnue par la seule rangee
      fr-FR compte dans « fr reconnu », une ligne dit combien, la requete DEMANDE les
      deux rangees ;
  D10 mutants joues : lecture aveugle a la rangee fr-FR (base absente, base vide), base
      declaree deplacee alors que les deux rangees portent le meme francais, verdict sans
      nom, apply qui laisse passer, carte aveugle.
L'aiguille du mutant de la mesure des GUID communs (G4,
`test_mutation_les_guids_communs_sont_l_overlap`) a ete ADAPTEE a la nouvelle expression
de `common` (l'intersection avec le registre des GUIDs portes par l'une ou l'autre
rangee) : `mutated_source` echoue bruyamment sur une aiguille perimee ; le sens de la
mutation n'a pas change.
"""
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE / "458-eav-reinject.py"
# Le registre officiel (pivot, pas la base) : l'ancre qui prouve que les noms de la
# liste fermee designent des cellules REELLES. Absent de la copie de batterie (qui
# vit hors de tout depot) : l'ancre se saute alors, comme les sept cas de l'arbre.
REGISTRE_OFFICIEL = HERE.parent / "docs" / "dnn-localization" / "eav-content.csv"


def load_tool():
    """Charge le module hors ligne (aucune connexion : main() n'est pas appele)."""
    spec = importlib.util.spec_from_file_location("eav_reinject", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def mutated_source(replacements):
    """Copie du source avec des remplacements litteraux (mutations). Chaque aiguille
    doit exister : une mutation muette ferait passer le test pour une garde qui mord."""
    src = TOOL.read_text(encoding="utf-8")
    for needle, repl in replacements:
        assert needle in src, f"aiguille de mutation introuvable: {needle[:70]!r}"
        src = src.replace(needle, repl)
    return src


def load_source(src):
    ns = {"__file__": str(TOOL)}
    exec(compile(src, str(TOOL), "exec"), ns)  # noqa: S102 (mutation volontaire)
    return ns


def mutated_tool(tag):
    """Charge une COPIE du source ou la garde `tag` (G1/G2/G3) est neutralisee :
    son `raise SystemExit(f"REFUS (tag)...")` devient un simple print. Si le test
    echoue sur cette copie, c'est qu'il epingle autre chose que la garde."""
    return load_source(mutated_source([(f'raise SystemExit(f"REFUS ({tag})',
                                        f'print(f"REFUS ({tag})')]))


class NsView:
    """Vue attributaire sur le namespace d'une copie mutee (`load_source`).

    Les fonctions chargees par `load_source` lisent leurs globales dans le dict
    passe a exec, pas dans l'objet rendu par `type("M", (), ns)` : ecrire
    `mod.CURRENT_PLAN = ...` sur l'objet n'atteint pas la globale que la fonction
    lit. Cette vue delegue au dict — indispensable pour eprouver un etat de module
    (CURRENT_NAMED_APP_MAP) et deux appels de `main()` dans la meme copie.
    """

    def __init__(self, ns):
        object.__setattr__(self, "_ns", ns)

    def __getattr__(self, name):
        try:
            return self._ns[name]
        except KeyError:
            raise AttributeError(name)

    def __setattr__(self, name, value):
        self._ns[name] = value


def issue(fn, *args, **kwargs):
    """Issue d'un appel, sans laisser sortir d'exception : (sortie, charge).

    sortie = 'ok' (charge = la valeur de retour) | 'refus' (un REFUS de garde sort
    en SystemExit ; charge = son message) | 'plante' (toute autre exception ;
    charge = son type et son texte). Un plantage n'est PAS un refus : rendu comme
    valeur, il fait rougir le cas par ASSERTION — « attendu un REFUS, eu plante
    KeyError: 48 » — au lieu d'une ERROR, qui ne dit pas quelle garde a manque
    (mutants A1/A2 de ai-01 sur #2431).
    """
    try:
        return "ok", fn(*args, **kwargs)
    except SystemExit as exc:
        return "refus", (str(exc.code) if not isinstance(exc.code, int)
                         else f"(code {exc.code})")
    except Exception as exc:  # noqa: BLE001 — le banc NOMME le plantage, il ne le cache pas
        return "plante", f"{type(exc).__name__}: {exc}"


def from_of(sql):
    """Fragment `FROM..WHERE` d'une requete, normalise : de « FROM » a la clause
    suivante (GROUP BY / ORDER BY / fin d'instruction). Sert a comparer deux
    requetes telles qu'elles ont ete ENVOYEES, sans epingler leur mise en forme.

    L'ancre est FROM, pas WHERE : un JOIN ajoute a une seule des deux requetes
    change l'ensemble des lignes lues sans toucher un mot du WHERE. Constat de la
    contre-revue po-2024 de #2362 — un `JOIN TsDynDataValue` sur la seule liste
    des EntityId laissait R4 vert, alors que « les ids listes sont exactement ceux
    qu'elle a comptes » (docstring de `g1_entity_ids`) ne tenait plus.

    Limite : c'est la PREMIERE clause FROM de l'instruction qui est lue, et jusqu'a
    GROUP BY / ORDER BY / fin. Une sous-requete dans le SELECT deroberait l'ancre a
    la sienne ; aucune des deux requetes n'en porte. Detecteur des SQL envoyees, pas
    une preuve d'equivalence des resultats.
    """
    m = re.search(r"\bFROM\b(.*?)(?:\bGROUP BY\b|\bORDER BY\b|;)", sql, re.S)
    assert m, f"requete sans FROM: {sql[:120]!r}"
    return " ".join(m.group(1).split())


class FakeQuery:
    """EXP.run_query de remplacement : sert des rangees synthetiques par marqueur SQL."""

    def __init__(self, mod, dup_rows, val_rows, eid_rows=None, eid_fails=False):
        self.dup_rows, self.val_rows = dup_rows, val_rows
        self.eid_rows, self.eid_fails = eid_rows or [], eid_fails
        self.original = mod.EXP.run_query
        mod.EXP.run_query = self
        self.calls = []

    def __call__(self, conn, sql):
        self.calls.append(sql)
        if "HAVING COUNT(DISTINCT e.EntityId) > 1" in sql:
            return self.dup_rows
        if "e.EntityId AS eid" in sql:  # liste des EntityId du refus G1 (P23-27, R2)
            if self.eid_fails:
                raise RuntimeError("liste des EntityId indisponible (test)")
            return self.eid_rows
        if "FROM TsDynDataApp" in sql:
            return [{"app": 33, "zone": 3}]
        if "FROM TsDynDataDimension" in sql:
            # Les 7 cultures de LANGS dans la zone 3 (ids 7..13 comme la preprod).
            ext_by_lang = {v: k for k, v in self.ext_map.items()}
            out = []
            for i, lang in enumerate(sorted(ext_by_lang)):
                if lang in ("fr-FR",):
                    continue
                out.append({"id": 7 + i, "ext": lang, "zone": 3})
            return out
        if "vd.ValueId IS NULL" in sql and "ct.Name IN" in sql:
            return self.val_rows  # requete de build_app_map
        if "ORDER BY app, entity_guid, field, dimension_id, vid" in sql:
            return []  # grand SELECT de fetch_target : cible vierge
        raise AssertionError("SQL inattendu sous faux run_query:\n" + sql[:200])

    @property
    def ext_map(self):
        # LANGS -> codes culture, relus depuis le module d'export recharge (stable).
        spec = importlib.util.spec_from_file_location("eavexp_probe", HERE / "458-eav-content-export.py")
        exp = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(exp)
        return dict(exp.DIM_EXTERNAL_KEY)

    def restore(self, mod):
        mod.EXP.run_query = self.original


def reg_rows():
    """Registre synthetique : 1 app (33), 2 lignes, cellules fr non vides."""
    return [
        {"app_id": "33", "entity_guid": "AAAAAAAA-0000-0000-0000-000000000001",
         "content_type": "News", "field": "Title", "fr": "Titre fr", "en": "Title en"},
        {"app_id": "33", "entity_guid": "AAAAAAAA-0000-0000-0000-000000000002",
         "content_type": "News", "field": "Content", "fr": "Contenu fr", "en": "Content en"},
    ]


def val_rows_healthy():
    """La copie configuree (app 33) dit fr = registre ; la demo (app 2) dit autre chose."""
    rows = []
    for r in reg_rows():
        rows.append({"app": 33, "g": r["entity_guid"], "f": r["field"], "val": r["fr"]})
        rows.append({"app": 2, "g": r["entity_guid"], "f": r["field"], "val": "demo value"})
    return rows


class G1MultiEntityPair(unittest.TestCase):
    """Une paire (app, guid) qui designe plus d'une entite vivante -> REFUS."""

    def setUp(self):
        self.mod = load_tool()
        self.mod.CURRENT_PLAN = [{"app_id": 33, "entity_guid": "AAAAAAAA-0000-0000-0000-000000000001",
                                  "field": "Title", "lang": "en", "value": "Title en",
                                  "content_type": "News"}]
        self.mod.CURRENT_FR_PLAN = []

    def run_fetch(self, mod, dup_rows):
        fake = FakeQuery(mod, dup_rows, val_rows_healthy())
        try:
            return mod.fetch_target("fake-conn", {33: 33})
        finally:
            fake.restore(mod)

    def test_refuse(self):
        dup = [{"app": 33, "g": "aaaaaaaa-0000-0000-0000-000000000001", "n": 2}]
        with self.assertRaises(SystemExit) as cm:
            self.run_fetch(self.mod, dup)
        self.assertIn("REFUS (G1)", str(cm.exception))

    def test_saine_acceptee(self):
        out = self.run_fetch(self.mod, [])
        self.assertIn(33, out["lang_dim_by_app"])

    def test_mutation_la_garde_passe(self):
        ns = mutated_tool("G1")
        mod = type("M", (), ns)  # namespace -> attributs
        mod.CURRENT_PLAN = self.mod.CURRENT_PLAN
        mod.CURRENT_FR_PLAN = []
        dup = [{"app": 33, "g": "aaaaaaaa-0000-0000-0000-000000000001", "n": 2}]
        out = self.run_fetch(mod, dup)  # sans la garde : PAS de refus
        self.assertIn(33, out["lang_dim_by_app"])

    def run_fetch_with_ids(self, mod, dup_rows, **kw):
        fake = FakeQuery(mod, dup_rows, val_rows_healthy(), **kw)
        try:
            return mod.fetch_target("fake-conn", {33: 33})
        finally:
            fake.restore(mod)

    def test_refus_liste_les_entityid(self):
        """R2 : le refus nomme les EntityId relus, pas seulement leur nombre."""
        dup = [{"app": 33, "g": "aaaaaaaa-0000-0000-0000-000000000001", "n": 2}]
        with self.assertRaises(SystemExit) as cm:
            self.run_fetch_with_ids(self.mod, dup, eid_rows=[
                {"app": 33, "g": "AAAAAAAA-0000-0000-0000-000000000001", "eid": 102},
                {"app": 33, "g": "AAAAAAAA-0000-0000-0000-000000000001", "eid": 101}])
        msg = str(cm.exception)
        self.assertIn("REFUS (G1)", msg)
        self.assertIn("EntityId 101/102", msg)

    def test_refus_tient_si_la_liste_echoue(self):
        """R2 : la liste est une aide au debogage — son echec ne desarme pas le refus."""
        dup = [{"app": 33, "g": "aaaaaaaa-0000-0000-0000-000000000001", "n": 2}]
        with self.assertRaises(SystemExit) as cm:
            self.run_fetch_with_ids(self.mod, dup, eid_fails=True)
        msg = str(cm.exception)
        self.assertIn("REFUS (G1)", msg)
        self.assertIn("EntityId non listes", msg)

    def test_mutation_sans_les_ids(self):
        """R2 mutation : remettre l'ancien message (nombre seul) doit faire rougir R2."""
        ns = load_source(mutated_source([(
            "g1_pair_detail(d, ids)",
            '''f"app {d['app']} {str(d['g']).upper()} ({d['n']} entites)"''',
        )]))
        mod = type("M", (), ns)
        mod.CURRENT_PLAN = self.mod.CURRENT_PLAN
        mod.CURRENT_FR_PLAN = []
        dup = [{"app": 33, "g": "aaaaaaaa-0000-0000-0000-000000000001", "n": 2}]
        with self.assertRaises(SystemExit) as cm:
            self.run_fetch_with_ids(mod, dup, eid_rows=[
                {"app": 33, "g": "AAAAAAAA-0000-0000-0000-000000000001", "eid": 101},
                {"app": 33, "g": "AAAAAAAA-0000-0000-0000-000000000001", "eid": 102}])
        self.assertNotIn("EntityId 101/102", str(cm.exception))  # defaut revu par R2


class G1MemeClauseWhere(unittest.TestCase):
    """R4 : le fragment FROM..WHERE de g1_entity_ids est celui de la requete de comptage.

    « Les ids listes sont exactement ceux qu'elle a comptes » est une affirmation du
    docstring de l'outil, tenue par RIEN avant ce cas : la mutation « sans
    TransDeletedId IS NULL », appliquee a une seule des deux requetes, laissait la
    suite verte. Le detecteur compare les SQL captures a l'execution — ce que
    l'outil envoie, pas une formulation du source. L'ancre porte sur FROM et non sur
    WHERE : un JOIN ajoute a la seule liste change les lignes lues sans toucher au
    WHERE (constat po-2024, mutant ci-dessous).
    """

    def setUp(self):
        self.mod = load_tool()
        self.mod.CURRENT_PLAN = [{"app_id": 33, "entity_guid": "AAAAAAAA-0000-0000-0000-000000000001",
                                  "field": "Title", "lang": "en", "value": "Title en",
                                  "content_type": "News"}]
        self.mod.CURRENT_FR_PLAN = []
        self.dup = [{"app": 33, "g": "aaaaaaaa-0000-0000-0000-000000000001", "n": 2}]

    def clauses(self, mod):
        """(FROM..WHERE du comptage, FROM..WHERE de la liste des EntityId), captures
        a l'execution."""
        fake = FakeQuery(mod, self.dup, val_rows_healthy(), eid_rows=[
            {"app": 33, "g": "AAAAAAAA-0000-0000-0000-000000000001", "eid": 101},
            {"app": 33, "g": "AAAAAAAA-0000-0000-0000-000000000001", "eid": 102}])
        try:
            with self.assertRaises(SystemExit):
                mod.fetch_target("fake-conn", {33: 33})
        finally:
            fake.restore(mod)
        count = [s for s in fake.calls if "HAVING COUNT(DISTINCT e.EntityId) > 1" in s]
        listed = [s for s in fake.calls if "e.EntityId AS eid" in s]
        self.assertEqual((len(count), len(listed)), (1, 1), "une requete de chaque attendue")
        return from_of(count[0]), from_of(listed[0])

    def mutant(self, replacements):
        ns = load_source(mutated_source(replacements))
        mod = type("M", (), ns)
        mod.CURRENT_PLAN = self.mod.CURRENT_PLAN
        mod.CURRENT_FR_PLAN = []
        return mod

    def test_clauses_identiques_et_vivantes(self):
        compte, liste = self.clauses(self.mod)
        self.assertEqual(compte, liste)
        self.assertIn("e.TransDeletedId IS NULL", compte)
        self.assertIn("e.TransDeletedId IS NULL", liste)

    def test_mutation_sans_transdeletedid_dans_la_liste(self):
        """Retirer la clause de la SEULE liste des EntityId doit etre vu."""
        mod = self.mutant([(
            "WHERE e.TransDeletedId IS NULL AND e.AppId IN ({in_apps})\n"
            "  AND CONVERT(nvarchar(64), e.EntityGuid) IN ({in_guids});",
            "WHERE e.AppId IN ({in_apps})\n"
            "  AND CONVERT(nvarchar(64), e.EntityGuid) IN ({in_guids});",
        )])
        compte, liste = self.clauses(mod)
        self.assertNotIn("e.TransDeletedId IS NULL", liste)
        self.assertNotEqual(compte, liste)  # la mutation ne passe plus inapercue

    def test_mutation_sans_transdeletedid_dans_le_comptage(self):
        """Retirer la clause du SEUL comptage doit etre vu."""
        mod = self.mutant([(
            "WHERE e.TransDeletedId IS NULL AND e.AppId IN ({in_apps})\n"
            "  AND CONVERT(nvarchar(64), e.EntityGuid) IN ({in_guids})\nGROUP BY",
            "WHERE e.AppId IN ({in_apps})\n"
            "  AND CONVERT(nvarchar(64), e.EntityGuid) IN ({in_guids})\nGROUP BY",
        )])
        compte, liste = self.clauses(mod)
        self.assertNotIn("e.TransDeletedId IS NULL", compte)
        self.assertNotEqual(compte, liste)

    def test_mutation_join_dans_la_liste(self):
        """Un JOIN ajoute a la SEULE liste des EntityId doit etre vu (po-2024).

        Sous l'ancre WHERE de P23-38 ce mutant restait vert : le WHERE est identique
        caractere pour caractere, et pourtant la requete ne lit plus les memes lignes
        — un JOIN interne ne rend que les entites qui ont une valeur. La promesse du
        docstring de `g1_entity_ids` tombe alors sans un rouge.
        """
        mod = self.mutant([(
            "FROM TsDynDataEntity e\n"
            "WHERE e.TransDeletedId IS NULL AND e.AppId IN ({in_apps})\n"
            "  AND CONVERT(nvarchar(64), e.EntityGuid) IN ({in_guids});",
            "FROM TsDynDataEntity e\n"
            "JOIN TsDynDataValue v ON v.EntityId = e.EntityId\n"
            "WHERE e.TransDeletedId IS NULL AND e.AppId IN ({in_apps})\n"
            "  AND CONVERT(nvarchar(64), e.EntityGuid) IN ({in_guids});",
        )])
        compte, liste = self.clauses(mod)
        self.assertIn("JOIN TsDynDataValue", liste)
        self.assertNotIn("JOIN", compte)
        self.assertNotEqual(compte, liste)

    def test_mutation_select_seul_reste_verte(self):
        """Controle inverse de l'ancre : une divergence hors FROM..WHERE ne rougit pas.

        Sans ce cas, l'ancre FROM pourrait passer pour un « comparer toute la
        requete » — et rougirait sur une divergence legitime de colonnes lues, que
        R4 n'a jamais eu a interdire.
        """
        mod = self.mutant([(
            "COUNT(DISTINCT e.EntityId) AS n",
            "COUNT(DISTINCT e.EntityId) AS entites",
        )])
        compte, liste = self.clauses(mod)
        self.assertEqual(compte, liste)


class G1AvertissementBaseBougee(unittest.TestCase):
    """R5 : la liste des EntityId peut ne pas concorder avec le compte — le dire.

    Entre la requete de comptage et la lecture des EntityId, la base peut bouger
    (une entite supprimee, une autre apparue). `g1_pair_detail` porte la branche qui
    l'annonce ; avant ce cas, aucun test ne la couvrait, dans aucun sens.
    """

    PHRASE = "la base a bouge entre les deux lectures"

    def setUp(self):
        self.mod = load_tool()
        self.mod.CURRENT_PLAN = [{"app_id": 33, "entity_guid": "AAAAAAAA-0000-0000-0000-000000000001",
                                  "field": "Title", "lang": "en", "value": "Title en",
                                  "content_type": "News"}]
        self.mod.CURRENT_FR_PLAN = []
        self.dup = [{"app": 33, "g": "aaaaaaaa-0000-0000-0000-000000000001", "n": 2}]

    def message(self, mod, eid_rows):
        fake = FakeQuery(mod, self.dup, val_rows_healthy(), eid_rows=eid_rows)
        try:
            with self.assertRaises(SystemExit) as cm:
                mod.fetch_target("fake-conn", {33: 33})
        finally:
            fake.restore(mod)
        return str(cm.exception)

    def ids(self, *eids):
        return [{"app": 33, "g": "AAAAAAAA-0000-0000-0000-000000000001", "eid": e} for e in eids]

    def test_avertissement_quand_la_liste_est_plus_courte(self):
        msg = self.message(self.mod, self.ids(101))
        self.assertIn("EntityId 101, " + self.PHRASE, msg)

    def test_avertissement_quand_la_liste_est_plus_longue(self):
        msg = self.message(self.mod, self.ids(101, 102, 103))
        self.assertIn("EntityId 101/102/103, " + self.PHRASE, msg)

    def test_pas_d_avertissement_quand_le_compte_concorde(self):
        msg = self.message(self.mod, self.ids(101, 102))
        self.assertIn("EntityId 101/102)", msg)
        self.assertNotIn(self.PHRASE, msg)

    def test_mutation_avertissement_toujours_muet(self):
        """Remplacer la branche par `moved = ""` doit se voir : sans elle, le cas
        « liste plus courte » ci-dessus resterait vert."""
        ns = load_source(mutated_source([(
            'moved = "" if len(ids) == int(dup_row["n"]) else ", la base a bouge entre les deux lectures"',
            'moved = ""',
        )]))
        mod = type("M", (), ns)
        mod.CURRENT_PLAN = self.mod.CURRENT_PLAN
        mod.CURRENT_FR_PLAN = []
        msg = self.message(mod, self.ids(101))
        self.assertNotIn(self.PHRASE, msg)


class G2CarteSansMarge(unittest.TestCase):
    """Vainqueur matched=0, ou 2e candidat a matched == vainqueur -> REFUS."""

    def setUp(self):
        self.mod = load_tool()

    def run_map(self, mod, val_rows):
        fake = FakeQuery(mod, [], val_rows)
        try:
            return mod.build_app_map("fake-conn", reg_rows())
        finally:
            fake.restore(mod)

    def test_saine_acceptee(self):
        out = self.run_map(self.mod, val_rows_healthy())
        self.assertEqual(out["map"], {33: 33})

    def test_matched_zero_refuse(self):
        rows = [{"app": 33, "g": r["entity_guid"], "f": r["field"], "val": "autre chose"}
                for r in reg_rows()]
        with self.assertRaises(SystemExit) as cm:
            self.run_map(self.mod, rows)
        self.assertIn("REFUS (G2)", str(cm.exception))

    def test_egalite_sans_marge_refuse(self):
        # Deux copies du meme gabarit : les DEUX disent fr = registre (matched 2/2
        # chacune). L'ancien code departageait par l'overlap de GUIDs — c'est
        # exactement le tie-break silencieux que G2 interdit.
        rows = []
        for r in reg_rows():
            rows.append({"app": 33, "g": r["entity_guid"], "f": r["field"], "val": r["fr"]})
            rows.append({"app": 34, "g": r["entity_guid"], "f": r["field"], "val": r["fr"]})
        with self.assertRaises(SystemExit) as cm:
            self.run_map(self.mod, rows)
        self.assertIn("REFUS (G2)", str(cm.exception))

    def test_mutation_egalite_passe(self):
        ns = mutated_tool("G2")
        mod = type("M", (), ns)
        rows = []
        for r in reg_rows():
            rows.append({"app": 33, "g": r["entity_guid"], "f": r["field"], "val": r["fr"]})
            rows.append({"app": 34, "g": r["entity_guid"], "f": r["field"], "val": r["fr"]})
        out = self.run_map(mod, rows)  # sans la garde : PAS de refus
        self.assertEqual(out["map"], {33: 33})


class G3CarteNonInjective(unittest.TestCase):
    """Deux apps du registre mappees vers la meme app cible -> REFUS."""

    def setUp(self):
        self.mod = load_tool()

    def rows_two_apps(self):
        # Le registre porte les apps 33 et 35 ; la cible ne reconnait ses GUIDs
        # que dans l'app 33 -> les deux lignes de la carte pointent vers 33.
        rows = []
        for r in reg_rows():
            rows.append({"app": 33, "g": r["entity_guid"], "f": r["field"], "val": r["fr"]})
        rows.append({"app": 33, "g": "BBBBBBBB-0000-0000-0000-000000000001",
                     "f": "Title", "val": "Titre fr 2"})
        return rows

    def reg_two_apps(self):
        return reg_rows() + [
            {"app_id": "35", "entity_guid": "BBBBBBBB-0000-0000-0000-000000000001",
             "content_type": "News", "field": "Title", "fr": "Titre fr 2", "en": "Title en 2"}]

    def run_map(self, mod):
        fake = FakeQuery(mod, [], self.rows_two_apps())
        try:
            return mod.build_app_map("fake-conn", self.reg_two_apps())
        finally:
            fake.restore(mod)

    def test_refuse(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_map(self.mod)
        self.assertIn("REFUS (G3)", str(cm.exception))

    def test_mutation_passe_et_carte_fausse(self):
        ns = mutated_tool("G3")
        mod = type("M", (), ns)
        out = self.run_map(mod)  # sans la garde : PAS de refus, carte non injective
        self.assertEqual(sorted(out["map"].values()), [33, 33])


class CarteImprimeeAvantFetch(unittest.TestCase):
    """R1 (P23-27) : la carte d'apps est a l'ecran avant que fetch_target puisse refuser."""

    def setUp(self):
        self.mod = load_tool()
        self.mod.CURRENT_PLAN = [{"app_id": 33, "entity_guid": "AAAAAAAA-0000-0000-0000-000000000001",
                                  "field": "Title", "lang": "en", "value": "Title en",
                                  "content_type": "News"}]
        self.mod.CURRENT_FR_PLAN = []
        self.dup = [{"app": 33, "g": "aaaaaaaa-0000-0000-0000-000000000001", "n": 2}]

    def run_resolve(self, mod):
        fake = FakeQuery(mod, self.dup, val_rows_healthy(), eid_rows=[
            {"app": 33, "g": "AAAAAAAA-0000-0000-0000-000000000001", "eid": 101},
            {"app": 33, "g": "AAAAAAAA-0000-0000-0000-000000000001", "eid": 102}])
        out, exc = io.StringIO(), None
        try:
            with contextlib.redirect_stdout(out):
                mod.resolve_target("fake-conn", reg_rows())
        except SystemExit as e:
            exc = e
        finally:
            fake.restore(mod)
        return out.getvalue(), exc

    def test_carte_imprimee_avant_le_refus(self):
        stdout, exc = self.run_resolve(self.mod)
        self.assertIsNotNone(exc, "G1 doit refuser ce cas")
        self.assertIn("REFUS (G1)", str(exc))
        self.assertIn("carte d'apps", stdout)
        self.assertIn("app 33 -> 33", stdout)

    def test_mutation_carte_apres_fetch(self):
        """R1 mutation : imprimer la carte apres fetch_target la rend invisible au refus."""
        before = ('    info = build_app_map(conn, reg_rows)\n'
                  '    print_app_map(info["evidence"])\n'
                  '    return info, fetch_target(conn, info["map"])')
        after = ('    info = build_app_map(conn, reg_rows)\n'
                 '    target = fetch_target(conn, info["map"])\n'
                 '    print_app_map(info["evidence"])\n'
                 '    return info, target')
        ns = load_source(mutated_source([(before, after)]))
        mod = type("M", (), ns)
        mod.CURRENT_PLAN = self.mod.CURRENT_PLAN
        mod.CURRENT_FR_PLAN = []
        stdout, exc = self.run_resolve(mod)
        self.assertIsNotNone(exc)                 # le refus tombe toujours...
        self.assertNotIn("carte d'apps", stdout)  # ...mais sans la carte : R1 rougit


class SourceSansLaRegleRefutee(unittest.TestCase):
    """R3 (P23-27) : le source ne met pas une rangee « servie » ET le ValueId MAX sur la
    meme ligne — la regle refutee par M1/M3 (c.7050026044).

    Garde de SOURCE : elle voit les formulations ecrites sur une ligne, pas une
    reformulation en deux lignes ni une implicature. C'est un detecteur des deux
    phrases historiques, pas une preuve que l'idee est absente.
    """

    # Les deux formulations explicites retirees par P23-27, telles qu'elles etaient
    # sur master avant le changement (writer PowerShell : epingle et relecture FR).
    HISTORIQUES = (
        "porter plusieurs rangees dim-0 (orphelines + servie = ValueId MAX, mesure",
        "Relecture in-tx des bases fr reecrites : la rangee SERVIE (ValueId MAX) doit",
    )

    @staticmethod
    def accuse(line):
        return bool(re.search(r"servi", line, re.IGNORECASE)) and "MAX" in line

    def accusations(self, text):
        return [(i, ln.strip()) for i, ln in enumerate(text.splitlines(), 1) if self.accuse(ln)]

    def test_source_propre(self):
        hits = self.accusations(TOOL.read_text(encoding="utf-8"))
        self.assertEqual(hits, [], f"formulation refutee remise dans le source: {hits}")

    def test_mutation_reintroduction_vue(self):
        """Re-introduire une formulation historique dans une copie du source doit etre vu."""
        marker = "# Reecritures de BASE fr (FR_DRIFT)"
        src = TOOL.read_text(encoding="utf-8")
        self.assertIn(marker, src)
        for h in self.HISTORIQUES:
            mutant = src.replace(marker, "# " + h + "\n    " + marker)
            hits = self.accusations(mutant)
            self.assertEqual(len(hits), 1, f"reintroduction non vue: {h!r} -> {hits}")


class ForceNomme(unittest.TestCase):
    """F1/F2 (P24-51) : un CONFLIT ne s'ecrit que si la cellule est NOMMEE, entiere."""

    GUID = "AE1EDEFA-6F1B-4593-8230-97FA1EDF4F78"
    OLD = "alubia..."     # l'ancienne valeur du registre, encore en base
    NEW = "alubia…"       # la correction typographique (P24-32)
    KEY = (GUID, "Installation", "es")

    def setUp(self):
        self.mod = load_tool()
        self.plan = [{"app_id": 60, "entity_guid": self.GUID, "field": "Installation",
                      "lang": "es", "value": self.NEW, "content_type": "Configuration"}]
        self.target = {"existing": {(60, self.GUID, "Installation", 0): "Installation",
                                    (60, self.GUID, "Installation", 12): self.OLD},
                       "lang_dim_by_app": {60: {"es": 12}}}

    def ops(self, mod, force=None):
        return mod.compute_actions(self.plan, self.target, {60: 60}, force=force)

    def check_forcee(self, mod):
        """Ce que F1 demande : nommee => FORCE, avec sa valeur d'avant, et au plan d'ecriture."""
        (a,) = self.ops(mod, force={self.KEY})
        self.assertEqual(a["op"], "FORCE")
        self.assertEqual((a["dim"], a["db_value"], a["value"]), (12, self.OLD, self.NEW))
        self.assertEqual(mod.planned_writes([a]), [a])

    def test_sans_nom_le_conflit_refuse(self):
        (a,) = self.ops(self.mod)
        self.assertEqual(a["op"], "CONFLICT")
        self.assertEqual(self.mod.planned_writes([a]), [])

    def test_nommee_la_cellule_passe_en_force(self):
        self.check_forcee(self.mod)

    def test_un_autre_nom_ne_force_rien(self):
        autre = {(self.GUID, "Installation", "ru")}
        (a,) = self.ops(self.mod, force=autre)
        self.assertEqual(a["op"], "CONFLICT")   # la cellule es n'est pas nommee
        self.assertEqual(self.mod.unmatched_force([a], autre), sorted(autre))

    def test_mutation_f1_retombe_en_conflit(self):
        """F1 neutralisee (la clause `in force`): la meme entree donne CONFLICT — c'est
        bien `test_nommee_la_cellule_passe_en_force` qui voit la classification."""
        ns = load_source(mutated_source([(
            "elif (g.upper(), field, lang) in force:", "elif False:")]))
        (a,) = self.ops(type("M", (), ns), force={self.KEY})
        self.assertEqual(a["op"], "CONFLICT")

    def test_nom_hors_conflit_rapporte_sans_forcer(self):
        """F2 : une cellule nommee qui n'est PAS en conflit n'est pas ecrite."""
        self.target["existing"][(60, self.GUID, "Installation", 12)] = self.NEW
        (a,) = self.ops(self.mod, force={self.KEY})
        self.assertEqual(a["op"], "SKIP_SAME")
        self.assertEqual(self.mod.planned_writes([a]), [])
        self.assertEqual(self.mod.unmatched_force([a], {self.KEY}), [])

    def test_parse_force(self):
        """Le GUID doit etre COMPLET, la langue doit exister : un prefixe ne nomme rien."""
        p = self.mod.parse_force
        self.assertEqual(p(f"{self.GUID.lower()}:Installation:es"), self.KEY)
        for bad in ("AE1EDEFA:Installation:es",       # prefixe de 8 : refuse
                    f"{self.GUID}:Installation:xx",    # langue inconnue
                    f"{self.GUID}:Installation",       # deux morceaux
                    f"{self.GUID}::es",                # champ vide
                    f"{self.GUID}:A:B:es"):            # quatre morceaux
            self.assertIsNone(p(bad), bad)

    def test_cli_refuse_un_force_mal_forme_avant_toute_lecture(self):
        """Le REFUS tombe avant le registre et avant la base : rien n'est lu."""
        self.mod.read_registry = lambda path=None: self.fail("registre lu avant le refus")
        self.mod.EXP.read_connection_string = (
            lambda *a, **k: self.fail("base lue avant le refus"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = self.mod.main(["--force", "AE1EDEFA:Installation:es"])
        self.assertEqual(rc, 1)
        self.assertIn("REFUS: --force mal forme", out.getvalue())


class WriterForce(unittest.TestCase):
    """F3/F4 (P24-51) : la branche FORCE du writer, et la sauvegarde d'avant — LUES."""

    START = '} elseif ($w.op -eq "FORCE") {'
    END = "# Reecritures de BASE fr (FR_DRIFT)"
    # Ce que la branche doit porter, formes ecrites (detecteur de source, pas une preuve
    # que le script fait ce qu'il dit — lui, seule la lane qui sert la base l'execute).
    ASSERTS = (
        "[System.StringComparison]::Ordinal",                        # comparaison exacte
        "UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid",   # rangee epinglee
        "ORDER BY v.ValueId DESC",                                   # ... la MAX lue au dry-run
        "if ($n -ne 1)",                                             # une rangee, sinon throw
        "$old = $w.db_value",                                        # la valeur d'avant du PLAN
        "WITH (UPDLOCK,HOLDLOCK)",                                   # sous verrou
        "if (-not $r.Read())",                                       # la rangee epinglee est LUE...
        "aucune rangee a cette dimension",                           # ...absente = refus nomme (M1)
    )

    def block(self, text):
        i = text.index(self.START)
        return text[i:text.index(self.END, i)]

    def check(self, text):
        b = self.block(text)
        self.assertEqual([a for a in self.ASSERTS if a not in b], [])

    def test_une_seule_branche_et_conforme(self):
        ps = load_tool().WRITER_PS
        self.assertEqual(ps.count(self.START), 1)   # un seul chemin FORCE : celui qu'on lit
        self.check(ps)

    def test_mutation_comparaison_non_ordinale_rougit(self):
        ns = load_source(mutated_source([
            (", [System.StringComparison]::Ordinal)", ")")]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    def test_mutation_update_non_epinglee_rougit(self):
        ns = load_source(mutated_source([(
            "UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid",
            "UPDATE TsDynDataValue SET [Value]=@v WHERE EntityId=@e")]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    def test_mutation_sans_verrou_rougit(self):
        ns = load_source(mutated_source([(
            "SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v WITH (UPDLOCK,HOLDLOCK)",
            "SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v")]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    def test_mutation_sans_refus_de_rangee_rougit(self):
        """M1 (verification du merger de #2373, c.7218159963) : retirer ce refus laissait
        38/38 verts. Le comportement restait sur (catch + ROLLBACK de la transaction),
        mais AUCUN cas ne fixait le refus lui-meme — donc rien n'empechait de le perdre.
        Ici le refus est retire en entier : les deux assertions de la branche tombent."""
        ns = load_source(mutated_source([(
            'if (-not $r.Read()) { $r.Close(); throw "FORCE $guid.$field dim$dim : '
            'aucune rangee a cette dimension (base modifiee depuis le dry-run?)" }',
            "# M1 : refus de rangee absente retire")]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    def check_prior_force_avant_writer(self, src):
        """F4, garde de SOURCE : le fichier des valeurs d'avant est ecrit AVANT l'appel."""
        self.assertLess(src.index("reinject-force-prior-{stamp}.json"),
                        src.index("return run_writer("))

    def test_prior_force_sauvegarde_avant_le_writer(self):
        self.check_prior_force_avant_writer(TOOL.read_text(encoding="utf-8"))

    def test_mutation_prior_force_absent_rougit(self):
        mutant = mutated_source([("reinject-force-prior-{stamp}.json", "reinject-aucun-{stamp}.json")])
        with self.assertRaises(ValueError):
            self.check_prior_force_avant_writer(mutant)


class PerimetreBorneOnlyCell(unittest.TestCase):
    """#2181 (W2-14) : `--only-cell GUID:CHAMP:LANGUE` borne l'ECRITURE, pas la mesure.

    Le fait reproduit est celui de la premiere passe W2-14 (web2, 27/11, c.7215188925) :
    sur le registre derive, la seule raison qui refusait `--apply` etait 3 CONFLIT sur
    une AUTRE entite (la regle AE1EDEFA, Installation es/ar/zh) ; le lot des 7 langues
    du bloc « L'argumentation » n'en portait aucun. `--only-cell` resserre le plan
    d'ecriture sur les cellules nommees ; la carte d'apps, la lecture de la cible (G1)
    et la preservation restent mesurees sur le registre COMPLET — un perimetre de
    lecture borne ferait perdre leur marge a la carte (G2 refuse une egalite) et
    masquerait les paires G1 hors lot.

    Tout est hors ligne : registre synthetique sur disque, `EXP.run_query` remplace par
    une cible synthetique, `EXP.read_connection_string` par une chaine factice. Aucun
    `curl`, aucune base, aucun `powershell` (les cas `--apply` s'arretent aux refus, ou
    remplacent `run_writer` par un capteur qui ne lance rien).
    """
    BODY = {"app_id": "33", "entity_guid": "8A8636A4-069A-4692-A139-4773B161931B",
            "content_type": "Content", "field": "Text"}
    B = {"app_id": "33", "entity_guid": "BBBBBBBB-0000-0000-0000-00000000000B",
         "content_type": "Content", "field": "Summary"}

    def setUp(self):
        self.mod = load_tool()
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="onlycell-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.registry = self.tmp / "eav-content.csv"
        self.write_registry()
        self.fr_report = self.tmp / "fr-report.json"
        self.log = self.TargetLog()
        # P24-68 : le writer est remplace par un capteur qui MEMORISE ses appels. Les
        # trois refus d'apply de ce mode (reglage, politique, --backup-dir absent)
        # doivent chacun etre tenus par un cas NOMME « zero appel » — un capteur muet
        # laissait un refus place APRES l'appel du writer passer la suite (mutant A1
        # d'ai-01 sur #2431, c.7255917658).
        self.writer_calls = []
        self.mod.run_writer = lambda *a, **k: self.writer_calls.append((a, k)) or 0

    # -- le registre synthetique : le bloc (7 traductions) + une AUTRE entite en
    #    conflit sur es, hors du lot. Le fr du bloc est exclu par defaut (PRESERVED).
    def write_registry(self):
        header = ("key,app_id,content_type,entity_guid,field,field_type,value_kind,"
                  "fr,en,ru,pt,es,ar,fa,zh")
        rows = []
        body = dict(self.BODY, fr="Corps du registre (adouci)")
        body.update({lang: "Bloc %s" % lang for lang in self.mod.LANGS})
        rows.append(body)
        b = dict(self.B, fr="Base B", en="B en", es="B es du registre")
        rows.append(b)
        with open(self.registry, "w", newline="", encoding="utf-8") as fh:
            fh.write(header + "\r\n")
            for r in rows:
                vals = [f"{r['entity_guid']}|{r['field']}", r["app_id"], r["content_type"],
                        r["entity_guid"], r["field"], "String", "editorial"]
                vals += [r.get(lang, "") or "" for lang in ("fr",) + tuple(self.mod.LANGS)]
                fh.write(",".join('"%s"' % v.replace('"', '""') for v in vals) + "\r\n")

    class TargetLog:
        """Cible synthetique : sert les deux entites, compte les appels, garde les SQL."""
        def __init__(self):
            self.sqls = []

        def __call__(self, conn, sql):
            self.sqls.append(sql)
            if "HAVING COUNT(DISTINCT e.EntityId) > 1" in sql:
                return []
            if "e.EntityId AS eid" in sql:
                return []
            if "FROM TsDynDataApp" in sql:
                return [{"app": 33, "zone": 3}]
            if "FROM TsDynDataDimension" in sql:
                spec = importlib.util.spec_from_file_location(
                    "eavexp_probe2", HERE / "458-eav-content-export.py")
                exp = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(exp)
                return [{"id": 7 + i, "ext": ext, "zone": 3}
                        for i, ext in enumerate(sorted(exp.DIM_EXTERNAL_KEY.values()))
                        if ext != "fr-FR"]
            if "ct.Name IN" in sql and "vd.ValueId IS NULL" in sql:  # build_app_map
                return [
                    {"app": 33, "g": "8A8636A4-069A-4692-A139-4773B161931B",
                     "f": "Text", "val": "Corps du registre (adouci)"},
                    {"app": 33, "g": "BBBBBBBB-0000-0000-0000-00000000000B",
                     "f": "Summary", "val": "Base B"},
                    {"app": 2, "g": "8A8636A4-069A-4692-A139-4773B161931B",
                     "f": "Text", "val": "corps de la copie demo"},
                ]
            if "TOP 1 v.ValueId AS vid" in sql:  # preservation du bloc #2181
                return [{"vid": 27942, "val": "Corps servi (plus long)"}]
            if "CONVERT(nvarchar(64), e.EntityGuid) AS g, e.EntityId AS id" in sql:
                return []  # aucune entite News synthetique
            if "ORDER BY app, entity_guid, field, dimension_id, vid" in sql:
                return self.rows()
            raise AssertionError("SQL inattendu sous cible synthetique:\n" + sql[:200])

        def rows(self):
            # base (dim 0) des deux entites ; le fr du bloc DIFFERE du registre (exclu
            # par defaut, donc jamais compare), celui de B concorde ; B.es est en
            # CONFLIT ; toutes les traductions du bloc sont ABSENTES (7 INSERT).
            out = [
                {"app": 33, "entity_guid": "8A8636A4-069A-4692-A139-4773B161931B",
                 "entity_id": 11915, "field": "Text", "dimension_id": None, "vid": 27942,
                 "val": "Corps servi (plus long)"},
                {"app": 33, "entity_guid": "BBBBBBBB-0000-0000-0000-00000000000B",
                 "entity_id": 13001, "field": "Summary", "dimension_id": None, "vid": 500,
                 "val": "Base B"},
                {"app": 33, "entity_guid": "BBBBBBBB-0000-0000-0000-00000000000B",
                 "entity_id": 13001, "field": "Summary", "dimension_id": 9, "vid": 501,
                 "val": "B es servi, different"},
            ]
            return out

    def run_main(self, extra=()):
        self.mod.EXP.run_query = self.log
        self.mod.EXP.read_connection_string = lambda p: "Server=synthetic;Database=x"
        argv = ["--config", str(self.tmp / "web.config"), "--registry", str(self.registry),
                "--fr-report", str(self.fr_report)] + list(extra)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self.mod.main(argv)
        return rc, buf.getvalue()

    def only_cells(self, which="body"):
        if which == "body":
            return [(self.BODY["entity_guid"], "Text", lang) for lang in self.mod.LANGS]
        return [(self.B["entity_guid"], "Summary", lang) for lang in ("en", "es")]

    def args_for(self, cells, **flags):
        argv = []
        for g, f, lang in cells:
            argv += ["--only-cell", f"{g}:{f}:{lang}"]
        if flags.get("include_preserved"):
            argv.append("--include-preserved-2181")
        return argv

    # -- formes -------------------------------------------------------------------
    def test_parse_only_cell_formes(self):
        p = self.mod.parse_only_cell
        self.assertEqual(p("8a8636a4-069a-4692-a139-4773b161931b:Text:en"),
                         ("8A8636A4-069A-4692-A139-4773B161931B", "Text", "en"))
        self.assertEqual(p("8A8636A4-069A-4692-A139-4773B161931B:Text:fr")[2], "fr")
        # MEME validateur que --force : 32 hex sans tirets n'est pas une cle (uuid le
        # tolérait, FORCE_GUID_RE non) — le témoin est la fonction voisine, pas une idée.
        self.assertIsNone(p("8A8636A4069A4692A1394773B161931B:Text:ru"))
        self.assertIsNone(self.mod.parse_force("8A8636A4069A4692A1394773B161931B:Text:ru"))
        self.assertEqual(self.mod.parse_force("8a8636a4-069a-4692-a139-4773b161931b:Text:ru"),
                         p("8a8636a4-069a-4692-a139-4773b161931b:Text:ru"))
        for bad in ("8A8636A4:Text:en", "8A8636A4-069A-4692-A139-4773B161931B:Text",
                    "8A8636A4-069A-4692-A139-4773B161931B:Text:de",
                    "8A8636A4-069A-4692-A139-4773B161931B::en",
                    "pas-un-guid:Text:en", ""):
            self.assertIsNone(p(bad), bad)

    def test_scope_plan_borne_et_garde_les_bases_fr_nommees(self):
        plan = [{"entity_guid": self.BODY["entity_guid"], "field": "Text", "lang": "en"},
                {"entity_guid": self.B["entity_guid"], "field": "Summary", "lang": "en"}]
        fr = [{"entity_guid": self.B["entity_guid"], "field": "Summary", "lang": "fr"}]
        kept, kept_fr, unknown = self.mod.scope_plan(
            plan, fr, {(self.B["entity_guid"], "Summary", "fr")})
        self.assertEqual(kept, [])
        self.assertEqual(kept_fr, fr)
        self.assertEqual(unknown, [])
        kept, kept_fr, unknown = self.mod.scope_plan(
            plan, fr, {(self.B["entity_guid"], "Summary", "ru")})
        self.assertEqual((kept, kept_fr), ([], []))
        self.assertEqual(unknown, [(self.B["entity_guid"], "Summary", "ru")])

    def test_les_deux_listes_se_partagent_les_ops(self):
        # Bloquantes des le dry-run : reglage oublie (levier : un drapeau) et cellule
        # jamais inscriptible (file:NNN). Montrees a blanc, refusees a l'apply : la
        # politique de base fr.
        nw = self.mod.named_cells_not_written
        pol = self.mod.named_cells_policy
        acts = [{"op": "SKIP_PRESERVED_2181"}, {"op": "SKIP_SAME"}, {"op": "INSERT"}]
        fr = [{"op": "FR_EXCLUDED"}, {"op": "FR_DB_LOCAL"}, {"op": "FR_SAME"}]
        self.assertEqual([a["op"] for a in nw(acts, fr)], ["SKIP_PRESERVED_2181", "FR_DB_LOCAL"])
        self.assertEqual([a["op"] for a in pol(acts, fr)], ["FR_EXCLUDED"])

    # -- refus de perimetre ---------------------------------------------------------
    def test_un_nom_absent_du_plan_est_refuse_avant_toute_lecture(self):
        # `ru` de B est vide au registre : le nom ne designe aucune cellule. Un
        # perimetre borne a rien rendrait « plan coherent » sans ecrire.
        rc, out = self.run_main(self.args_for(
            [(self.B["entity_guid"], "Summary", "ru")]))
        self.assertEqual(rc, 1, out)
        self.assertIn("--only-cell nomme une cellule absente du plan", out)
        self.assertEqual(self.log.sqls, [], "le refus tombe avant la connexion")

    def test_un_nom_mal_forme_est_refuse(self):
        rc, out = self.run_main(["--only-cell", "pas-un-guid:Summary:en"])
        self.assertEqual(rc, 1, out)
        self.assertIn("REFUS: --only-cell mal forme", out)
        self.assertEqual(self.log.sqls, [])

    # -- le fait de W2-14, reproduit puis leve --------------------------------------
    def test_le_conflit_hors_lot_bloque_l_apply_sans_perimetre(self):
        rc, out = self.run_main(["--include-preserved-2181"])
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("CONFLICT: 1", out)
        self.assertIn("VERDICT: ECHEC", out)
        rc, out = self.run_main(["--include-preserved-2181", "--apply",
                                 "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 1, out[-900:])
        # Le message EXACT : le refus des apps #2182 partage le prefixe
        # « REFUS d'appliquer » et suffirait a une assertion sur le prefixe.
        self.assertIn("REFUS d'appliquer: conflits ou cibles manquantes non arbitres.", out)

    def test_le_perimetre_borne_leve_le_blocage_et_ne_garde_que_ses_cellules(self):
        rc, out = self.run_main(self.args_for(self.only_cells("body"), include_preserved=True))
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("INSERT: 7", out)
        self.assertNotIn("CONFLICT", out.split("DRY-RUN")[0])
        self.assertIn("perimetre (--only-cell): 7 cellule(s) nommee(s)", out)
        self.assertIn("2 cellule(s) traduisible(s) et 2 base(s) fr HORS perimetre", out)
        self.assertIn("VERDICT: plan coherent, pret pour --apply", out)
        # Le perimetre passe les gardes : le run va jusqu'au refus de sauvegarde.
        rc, out = self.run_main(self.args_for(self.only_cells("body"),
                                              include_preserved=True) + ["--apply"])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS: --apply exige --backup-dir", out)

    def test_le_plan_borne_ne_borne_pas_la_lecture_de_la_cible(self):
        self.run_main(self.args_for(self.only_cells("body"), include_preserved=True))
        big = [s for s in self.log.sqls
               if "ORDER BY app, entity_guid, field, dimension_id, vid" in s]
        self.assertEqual(len(big), 1)
        # L'autre entite (hors lot) est LUE : la garde G1 et la preservation la voient.
        self.assertIn(self.B["entity_guid"], big[0])
        self.assertIn(self.BODY["entity_guid"], big[0])

    def test_une_cellule_nommee_ecartee_par_defaut_refuse_l_apply(self):
        # Sans --include-preserved-2181 les 7 cellules nommees tombent en SKIP : le
        # run n'ecrirait RIEN en pretendant un plan coherent.
        rc, out = self.run_main(self.args_for(self.only_cells("body")))
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("7 cellule(s) NOMMEE(S) qu'un reglage ecarte de l'ecriture", out)
        self.assertIn("--include-preserved-2181", out)
        self.assertIn("VERDICT: ECHEC", out)
        # Le seul blocage est un REGLAGE, pas un conflit : le verdict doit le nommer,
        # sinon il envoie chercher des « conflits ou cibles manquantes » qui n'existent
        # pas (contre-revue po-2023 6093174887, §4.4). Le temoin de l'autre branche
        # est `test_le_conflit_hors_lot_bloque_l_apply_sans_perimetre`, qui epingle la
        # phrase « conflits ou cibles manquantes » quand il y a vraiment un conflit.
        self.assertIn("ECHEC (7 cellule(s) NOMMEE(S) qu'un reglage ecarte de l'ecriture "
                      "— rien a arbitrer)", out)
        self.assertNotIn("conflits ou cibles manquantes", out)
        # Sans --backup-dir : meme mute, l'apply ne peut pas atteindre le writer
        # PowerShell ; le refus epingle est celui du reglage, qui vient avant.
        rc, out = self.run_main(self.args_for(self.only_cells("body")) + ["--apply"])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS d'appliquer: cellule(s) nommee(s) qu'un reglage ecarte de "
                      "l'ecriture", out)
        self.assertNotIn("conflits ou cibles manquantes", out)

    def test_une_base_fr_hors_perimetre_n_est_pas_comparee(self):
        # Lot = B.en seulement : la base fr du BLOC (exclue par defaut) ne doit pas
        # entrer dans le perimetre, sinon une cellule NON nommee se lirait
        # « NOMMEE(S) EXCLUE(S) » et sa base fr serait comparee.
        rc, out = self.run_main(self.args_for([(self.B["entity_guid"], "Summary", "en")]))
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("INSERT: 1", out)
        self.assertNotIn("FR_EXCLUDED", out)
        # la section des bases fr est VIDE, et les 2 bases du registre sont hors lot.
        self.assertIn("base fr (dim-0) :\nperimetre (--only-cell): 1 cellule(s) nommee(s)", out)
        self.assertIn("et 2 base(s) fr HORS perimetre", out)

    # -- les bases fr nommees ------------------------------------------------------
    def append_registry(self, guid, field, **langs):
        with open(self.registry, "a", newline="", encoding="utf-8") as fh:
            vals = [f"{guid}|{field}", "33", "Content", guid, field, "String", "editorial",
                    langs.get("fr", "")]
            vals += [langs.get(lang, "") for lang in self.mod.LANGS]
            fh.write(",".join('"%s"' % v for v in vals) + "\r\n")

    def with_base_row(self, guid, field, value):
        base_rows = self.log.rows
        self.log.rows = lambda: base_rows() + [
            {"app": 33, "entity_guid": guid, "entity_id": 14001, "field": field,
             "dimension_id": None, "vid": 600, "val": value}]

    def test_une_base_fr_nommee_exclue_est_montree_a_blanc_et_refusee_a_l_apply(self):
        # La base fr du bloc #2181 est preservee par defaut (arbitrage du 20/11).
        # La NOMMER n'est pas le levier : ni `--only-cell`, ni meme
        # --include-preserved-2181 (drapeau des traductions) ne levent l'exclusion —
        # seul `--fr-force` la leve, et pour ce nom (P24-54, `LevierBaseFrBloc`).
        # A blanc : montree, et le verdict ne dit pas « pret pour --apply ». En apply :
        # refuse.
        cell = f"{self.BODY['entity_guid']}:Text:fr"
        for extra in ([], ["--include-preserved-2181"]):
            rc, out = self.run_main(["--only-cell", cell] + extra)
            self.assertEqual(rc, 0, (extra, out[-900:]))
            self.assertIn("1 cellule(s) NOMMEE(S) EXCLUE(S) par la politique de base fr", out)
            self.assertIn("FR_EXCLUDED", out)
            self.assertIn("0 cellule(s) inscriptible(s) ; 1 nommee(s) EXCLUE(S)", out)
            self.assertNotIn("pret pour --apply", out)
        rc, out = self.run_main(["--only-cell", cell, "--apply",
                                 "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS d'appliquer: cellule(s) nommee(s) exclue(s) par la politique", out)

    def test_la_passe_de_onze_cellules_de_w2_09_se_joue_a_blanc(self):
        # W2-09 : « un mode a blanc borne aux 11 cellules (dont le francais) » — les
        # 7 langues du bloc, son francais, et les 3 cellules de P24-32. Jouee sur une
        # cible synthetique : le conflit d'une AUTRE entite ne bloque plus, les 10
        # cellules inscriptibles sont coherentes, le francais du bloc est MONTRE comme
        # exclu — et l'apply le refuse tant qu'il reste nomme.
        e = "EEEEEEEE-0000-0000-0000-00000000000E"
        self.append_registry(e, "Installation", fr="Base E", en="E en", ru="E ru", zh="E zh")
        self.with_base_row(e, "Installation", "Base E")
        cells = self.only_cells("body") + [(self.BODY["entity_guid"], "Text", "fr")] + [
            (e, "Installation", lang) for lang in ("en", "ru", "zh")]
        self.assertEqual(len(cells), 11)
        # sans le drapeau du bloc : les 7 traductions tomberaient en SKIP — refus
        rc, out = self.run_main(self.args_for(cells))
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("VERDICT: ECHEC", out)
        # a blanc, drapeau leve
        rc, out = self.run_main(self.args_for(cells, include_preserved=True))
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("INSERT: 10", out)
        self.assertNotIn("CONFLICT", out.split("DRY-RUN")[0])
        self.assertIn("perimetre (--only-cell): 11 cellule(s) nommee(s)", out)
        self.assertIn("1 cellule(s) NOMMEE(S) EXCLUE(S) par la politique de base fr", out)
        self.assertIn("10 cellule(s) inscriptible(s) ; 1 nommee(s) EXCLUE(S)", out)
        # l'apply des 11 refuse ; celui des 10 part (jusqu'au refus de sauvegarde)
        rc, out = self.run_main(self.args_for(cells, include_preserved=True) + [
            "--apply", "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS d'appliquer: cellule(s) nommee(s) exclue(s) par la politique", out)
        ten = self.args_for([c for c in cells if c[2] != "fr"], include_preserved=True)
        rc, out = self.run_main(ten + ["--apply"])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS: --apply exige --backup-dir", out)

    def test_une_base_fr_nommee_hors_bloc_se_reecrit(self):
        # Controle inverse : une base fr NON exclue qui derive s'ecrit bien en mode
        # borne — l'exclusion ci-dessus est celle de la politique, pas celle du mode.
        d = "DDDDDDDD-0000-0000-0000-00000000000D"
        self.append_registry(d, "Title", fr="Titre D du registre")
        self.with_base_row(d, "Title", "Titre D servi")
        rc, out = self.run_main(["--only-cell", f"{d}:Title:fr"])
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("FR_DRIFT: 1", out)
        self.assertIn("1 REECRITURE(S) de base fr", out)
        self.assertIn("VERDICT: plan coherent, pret pour --apply", out)
        rc, out = self.run_main(["--only-cell", f"{d}:Title:fr", "--apply"])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS: --apply exige --backup-dir", out)

    def test_une_reference_file_nommee_est_refusee(self):
        # `file:NNN` = id ADAM local a la base : jamais ecrit, quel que soit le nom.
        c = "CCCCCCCC-0000-0000-0000-00000000000C"
        self.append_registry(c, "Link", fr="file:777")
        self.with_base_row(c, "Link", "file:42")
        rc, out = self.run_main(["--only-cell", f"{c}:Link:fr"])
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("FR_DB_LOCAL (reference file:NNN locale", out)

    # -- ce que l'apply borne TRANSMET au writer (contre-revue po-2023 6093174887 §3.1) --
    def capteur(self):
        """Remplace `run_writer` : garde les ecritures transmises, n'ecrit rien.

        Le writer PowerShell ne s'execute qu'avec la base servie ; la promesse du mode
        borne est ce qu'il PASSE a ce writer. Avant ces cas, aucun `--apply` de la
        suite n'atteignait `run_writer` : tous s'arretoient a un refus, et l'on
        n'affirmait donc rien de ce qui part.
        """
        vu = {"writes": None, "fr": None, "appels": 0}

        def sensor(conn, writes, fr_writes, pres_before, backup_dir, stamp, app_map):
            vu["appels"] += 1
            vu["writes"] = sorted((w["entity_guid"], w["field"], w["lang"], w["op"])
                                  for w in writes)
            vu["fr"] = sorted((w["entity_guid"], w["field"], w["lang"], w["op"])
                              for w in fr_writes)
            return 0

        original = self.mod.run_writer
        self.mod.run_writer = sensor
        self.addCleanup(setattr, self.mod, "run_writer", original)
        return vu

    def test_l_apply_borne_ne_transmet_au_writer_que_les_cellules_nommees(self):
        # La base fr de B DERIVE de la cible : hors perimetre ce serait un FR_DRIFT.
        # Le lot ne nomme que les 7 traductions du bloc -> 7 INSERT, aucune base fr.
        self.with_base_row(self.B["entity_guid"], "Summary", "Base B servie")
        vu = self.capteur()
        rc, out = self.run_main(self.args_for(self.only_cells("body"), include_preserved=True)
                                + ["--apply", "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 0, out[-900:])
        self.assertEqual(vu["appels"], 1, out[-900:])
        self.assertEqual(vu["writes"], sorted(
            (self.BODY["entity_guid"], "Text", lang, "INSERT") for lang in self.mod.LANGS))
        self.assertEqual(vu["fr"], [])

    def test_controle_inverse_nommer_la_base_et_la_traduction_transmet_huit_ecritures(self):
        # Controle inverse du cas precedent : les deux cellules NOMMEES de B partent
        # bien (8 ecritures dimensionnees, dont B Summary en ; 1 base fr). Sans lui,
        # un perimetre qui ne transmettrait RIEN passerait pour « la borne marche ».
        self.with_base_row(self.B["entity_guid"], "Summary", "Base B servie")
        vu = self.capteur()
        cells = self.only_cells("body") + [(self.B["entity_guid"], "Summary", "en"),
                                           (self.B["entity_guid"], "Summary", "fr")]
        rc, out = self.run_main(self.args_for(cells, include_preserved=True)
                                + ["--apply", "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 0, out[-900:])
        self.assertEqual(len(vu["writes"]), 8, vu["writes"])
        self.assertIn((self.B["entity_guid"], "Summary", "en", "INSERT"), vu["writes"])
        self.assertEqual(vu["fr"], [(self.B["entity_guid"], "Summary", "fr", "FR_UPDATE")])

    def test_sans_only_cell_les_reglages_hors_perimetre_ne_bloquent_pas(self):
        """§3.2 : sans `--only-cell`, SKIP_PRESERVED_2181 et FR_EXCLUDED ne bloquent rien.

        Le mode borne a ete ajoute pour qu'un conflit d'une AUTRE entite ne bloque plus ;
        il ne doit pas, a l'inverse, rendre bloquant ce qui ne l'etait pas. Cible rendue
        conforme sur son seul conflit (B Summary es) : il ne reste que 7 SKIP et 1
        FR_EXCLUDED, et le plan est coherent. Ces deux listes ne valent que pour un
        perimetre NOMME — hors mode borne, elles decrivent des cellules que personne
        n'a demandees.
        """
        base_rows = self.log.rows
        self.log.rows = lambda: [
            dict(r, val="B es du registre")
            if (r["entity_guid"] == self.B["entity_guid"] and r["field"] == "Summary"
                and r["dimension_id"] == 9) else r
            for r in base_rows()]
        rc, out = self.run_main([])
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("SKIP_PRESERVED_2181: 7", out)
        self.assertIn("FR_EXCLUDED: 1", out)
        self.assertNotIn("NOMMEE(S)", out)
        self.assertIn("VERDICT: plan coherent, pret pour --apply", out)
        # L'apply passe les deux listes : il s'arrete au dossier de sauvegarde.
        rc, out = self.run_main(["--apply"])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS: --apply exige --backup-dir", out)

    def test_force_hors_perimetre_est_refuse(self):
        """§3.3 : `--force` sur une cellule que `--only-cell` a exclue est un contresens.

        Demander l'ecrasement d'une cellule qu'on vient de retirer du perimetre n'a pas
        de sens lisible : c'est une faute de perimetre, pas « rien a forcer ». Le refus
        tombe apres la lecture de la cible (il se calcule sur les actions), et avant
        toute ecriture.
        """
        rc, out = self.run_main(
            self.args_for([(self.B["entity_guid"], "Summary", "en")])
            + ["--force", f"{self.BODY['entity_guid']}:Text:ru"])
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("REFUS: --force nomme une cellule qui n'est pas au perimetre", out)

    # -- P24-68 : chaque refus d'apply precede TOUT appel du writer ----------------
    # Trois cas NOMMES, un par refus. Ils ne repetent pas les cas ci-dessus : ceux-ci
    # epinglent le MESSAGE et le code de sortie ; un refus deplace APRES l'appel du
    # writer les laissait verts. Ici c'est l'ordre qui est epingle.
    def test_p24_68_le_refus_de_reglage_precede_tout_appel_du_writer(self):
        """`noop` : 7 cellules nommees ecartees par defaut, --apply refuse, ZERO appel."""
        rc, out = self.run_main(self.args_for(self.only_cells("body"))
                                + ["--apply", "--backup-dir", str(self.tmp / "bak-noop")])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS d'appliquer: cellule(s) nommee(s) qu'un reglage ecarte de "
                      "l'ecriture", out)
        self.assertEqual(self.writer_calls, [],
                         "le writer a ete appele AVANT le refus de reglage (noop)")

    def test_p24_68_le_refus_de_politique_precede_tout_appel_du_writer(self):
        """`policy` : la base fr du bloc, nommee et exclue, --apply refuse, ZERO appel."""
        cell = f"{self.BODY['entity_guid']}:Text:fr"
        rc, out = self.run_main(["--only-cell", cell, "--apply",
                                 "--backup-dir", str(self.tmp / "bak-policy")])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS d'appliquer: cellule(s) nommee(s) exclue(s) par la politique",
                      out)
        self.assertEqual(self.writer_calls, [],
                         "le writer a ete appele AVANT le refus de politique")

    def test_p24_68_le_refus_dossier_de_sauvegarde_absent_precede_tout_appel_du_writer(self):
        """`--backup-dir` absent : le plan est coherent, --apply refuse, ZERO appel.

        C'est le seul des trois refus qui tombe alors que RIEN d'autre ne bloque :
        sans son cas, un appel du writer place avant le controle du dossier
        ecrirait sans aucune sauvegarde des valeurs d'avant.
        """
        cells = [(self.B["entity_guid"], "Summary", "en")]
        rc, out = self.run_main(self.args_for(cells) + ["--apply"])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS: --apply exige --backup-dir (hors depot).", out)
        self.assertNotIn("REFUS d'appliquer", out)  # le plan lui-meme est coherent
        self.assertEqual(self.writer_calls, [],
                         "le writer a ete appele SANS dossier de sauvegarde")


# ---------------------------------------------------------------------------
# P24-54 : le levier NOMME de la base fr du bloc #2181 (`--fr-force GUID:CHAMP`).
# ---------------------------------------------------------------------------
def powershell_disponibles():
    """Les shells PowerShell de la machine, le plus ancien d'abord : le writer part
    sous `powershell` (Windows PowerShell 5.1) ; `pwsh` est celui d'une CI Linux."""
    return [b for b in ("powershell", "pwsh") if shutil.which(b)]


# Le harnais qui JOUE la garde : une fonction par variante du bloc de decision, les cas
# en JSON, une ligne par (variante, cas). Les messages sont en ASCII : ce qui traverse
# le pipe ne depend pas de la page de code de la console.
HARNAIS_PS = r"""
$ErrorActionPreference = "Stop"
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
%s
$cases = ConvertFrom-Json -InputObject ([System.IO.File]::ReadAllText($env:FRFF_CASES, [System.Text.Encoding]::UTF8))
foreach ($v in $env:FRFF_VARIANTES.Split("|")) {
    foreach ($c in $cases) {
        $script:dernier = "?"
        $res = "PASSE"
        try {
            & ("Invoke-Garde-" + $v) -frwrites $c.frwrites -payload @{ expected_2181_vid = [int]$c.vid_attendu; expected_2181_value = [string]$c.valeur_attendue } -vidfr ([int]$c.vid_ecrit) -v2181 $c.valeur_lue
        } catch { $res = "THROW: " + $_.Exception.Message }
        Write-Output ("CAS|" + $v + "|" + $c.nom + "|" + $script:dernier + "|" + $res)
    }
}
foreach ($k in @("reel", "brise")) {
    $t = $null; $e = $null
    $chemin = if ($k -eq "reel") { $env:FRFF_PS } else { $env:FRFF_PS_BRISE }
    [void][System.Management.Automation.Language.Parser]::ParseInput([System.IO.File]::ReadAllText($chemin, [System.Text.Encoding]::UTF8), [ref]$t, [ref]$e)
    Write-Output ("PARSE|" + $k + "|" + @($e).Count + "|" + ((@($e) | ForEach-Object { $_.Message }) -join " / "))
}
"""


def ligne_bloc(valeur, vid=27942):
    """Une ligne de `preservation_probe` pour le bloc #2181 (meme forme que l'outil)."""
    return {"value_id": vid, "len": len(valeur),
            "sha256": hashlib.sha256(valeur.encode("utf-16-le")).hexdigest(), "value": valeur}


class LevierBaseFrBloc(unittest.TestCase):
    """L1 a L7 : `--fr-force`, du parseur au seuil du writer.

    Le banc est celui de `PerimetreBorneOnlyCell`, COMPOSE : un heritage ferait charger
    ses cas une seconde fois sous un autre nom de classe. Sa cible synthetique sert, pour
    la base fr du bloc, « Corps servi (plus long) » (ValueId 27942) ; son registre porte
    « Corps du registre (adouci) ». Le GUID du banc EST celui du bloc — la base que la
    prod sert en avance sur le registre (6709 c. contre 6687, #2181 c.7218258887).
    """
    SERVI = "Corps servi (plus long)"
    REGISTRE = "Corps du registre (adouci)"

    def setUp(self):
        self.h = PerimetreBorneOnlyCell(methodName="test_parse_only_cell_formes")
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        self.mod = self.h.mod
        self.G = self.h.BODY["entity_guid"]
        self.NOM = f"{self.G}:Text"

    def report(self):
        return json.loads(self.h.fr_report.read_text(encoding="utf-8"))

    def capteur(self):
        """`run_writer` remplace : garde ce qui lui est TRANSMIS, et un instantane du
        dossier de sauvegarde AU MOMENT de l'appel — c'est la preuve que la valeur d'avant
        est ecrite avant le writer, pas apres."""
        vu = {"appels": 0, "fr": None, "writes": None, "fichiers": None, "backup": None}

        def sensor(conn, writes, fr_writes, pres_before, backup_dir, stamp, app_map):
            vu["appels"] += 1
            vu["fr"] = [dict(w) for w in fr_writes]
            vu["writes"] = [dict(w) for w in writes]
            vu["backup"] = pathlib.Path(backup_dir)
            vu["fichiers"] = sorted(p.name for p in vu["backup"].iterdir())
            return 0

        original = self.mod.run_writer
        self.mod.run_writer = sensor
        self.addCleanup(setattr, self.mod, "run_writer", original)
        return vu

    # -- L1, L2 -------------------------------------------------------------------
    def test_le_banc_parle_du_vrai_bloc(self):
        # Sans cette amorce, tout ce qui suit eprouverait un GUID que l'outil ne connait pas.
        self.assertEqual(self.G, self.mod.PRESERVED_2181_GUID)
        self.assertEqual(self.h.BODY["field"], self.mod.PRESERVED_2181_FIELD)
        self.assertEqual([r["val"] for r in self.h.log.rows() if r["vid"] == 27942], [self.SERVI])

    def test_sans_le_levier_le_bloc_reste_exclu(self):
        for extra in ([], ["--only-cell", f"{self.G}:Text:fr"]):
            rc, out = self.h.run_main(extra)
            self.assertIn("FR_EXCLUDED: 1", out, extra)
            self.assertNotIn("FR_FORCE", out, extra)
            self.assertNotIn("NOMMEE(S) de base fr", out, extra)
            # La ligne du dry-run ne parle pas d'un levier que personne n'a leve.
            self.assertNotIn("--fr-force", out.split("DRY-RUN")[-1].split("VERDICT")[0], extra)
            # Sans levier, le rapport ne porte AUCUNE section du levier : aucune cle du
            # levier n'y apparait (la cle `nature`, P24-71, est la seule ajoutee depuis).
            self.assertNotIn("fr_named", self.report(), extra)

    def test_le_nom_complet_reecrit_la_base(self):
        for nom in (self.NOM, f"{self.G.lower()}:Text"):  # un GUID ne distingue pas la casse
            rc, out = self.h.run_main(["--only-cell", f"{self.G}:Text:fr", "--fr-force", nom])
            self.assertEqual(rc, 0, out[-900:])
            self.assertIn("base fr (dim-0) :\n  FR_FORCE: 1", out)
            self.assertNotIn("FR_EXCLUDED", out)
            self.assertNotIn("NOMMEE(S) EXCLUE(S)", out)
            self.assertIn("1 REECRITURE(S) NOMMEE(S) de base fr (--fr-force)", out)
            # GUID COMPLET sur la ligne que l'operateur relit avant de nommer la base.
            self.assertIn(f"  - {self.G} Content.Text [fr] db={len(self.SERVI)}c "
                          f"-> registre={len(self.REGISTRE)}c", out)
            self.assertIn("+ 1 REECRITURE(S) de base fr (FR_DRIFT non exclues, "
                          "dont 1 NOMMEE(S) par --fr-force)", out)
            self.assertIn("VERDICT: plan coherent, pret pour --apply", out)
            self.assertEqual(self.report()["fr_named"], [{
                "guid": self.G, "key": f"{self.G}/Text", "content_type": "Content",
                "field": "Text", "len_base": len(self.SERVI), "len_registre": len(self.REGISTRE)}])
            self.assertEqual(self.report()["excluded"], [])

    # -- L3, L4, L5 : les refus ----------------------------------------------------
    def test_le_nom_faux_est_refuse_avant_toute_lecture(self):
        # Un nom JUSTE mais pas de la liste fermee (P24-81) : l'outil refuse, relit le
        # nom refuse en entier, et imprime la liste acceptee avec ses decisions.
        faux = {"un autre GUID": (f"{self.h.B['entity_guid']}:Summary",
                                  self.h.B["entity_guid"], "Summary"),
                "un autre champ": (f"{self.G}:Summary", self.G, "Summary"),
                "le champ en minuscules": (f"{self.G}:text", self.G, "text")}
        for label, (nom, g, f) in faux.items():
            rc, out = self.h.run_main(["--fr-force", nom])
            self.assertEqual(rc, 1, (label, out[-600:]))
            self.assertIn("REFUS: --fr-force n'accepte que les noms de sa liste fermee — "
                          f"refuse : {g} champ {f}.", out, label)
            self.assertIn(f"  - {self.G} champ Text : #2181 c.7218258887", out, label)
        # Le cas des cartes (un quasi-identique, un autre champ) : `LevierListeFermee`.
        incomplets = ("8A8636A4:Text", self.G.replace("-", "") + ":Text", f"{self.G}:Text:fr",
                      f"{self.G}:", f"{self.G}::", "", ":Text")
        for nom in incomplets:
            rc, out = self.h.run_main(["--fr-force", nom])
            self.assertEqual(rc, 1, (nom, out[-300:]))
            self.assertIn("REFUS: --fr-force mal forme", out, nom)
        self.assertEqual(self.h.log.sqls, [], "aucune lecture de la cible")

    def test_exclue_et_nommee_sur_la_meme_base_refuse(self):
        rc, out = self.h.run_main(["--fr-exclude", self.NOM, "--fr-force", f"{self.G.lower()}:Text"])
        self.assertEqual(rc, 1, out[-400:])
        self.assertIn("REFUS: --fr-force et --fr-exclude nomment la meme base fr "
                      "(8A8636A4… Text) — choisir l'un des deux", out)
        self.assertEqual(self.h.log.sqls, [])

    def test_le_levier_hors_perimetre_est_refuse(self):
        # Le lot ne nomme qu'une traduction : la base fr n'y est pas. Croire avoir demande
        # sa reecriture et n'ecrire rien — meme contresens que --force hors perimetre.
        rc, out = self.h.run_main(["--only-cell", f"{self.G}:Text:en", "--include-preserved-2181",
                                   "--fr-force", self.NOM])
        self.assertEqual(rc, 1, out[-400:])
        self.assertIn("REFUS: --fr-force nomme une base fr qui n'est pas au perimetre : "
                      "8A8636A4… Text", out)
        self.assertEqual(self.h.log.sqls, [], "le refus tombe avant la connexion")
        # Controle inverse : la base nommee au perimetre, le levier passe.
        rc, out = self.h.run_main(["--only-cell", f"{self.G}:Text:fr", "--only-cell",
                                   f"{self.G}:Text:en", "--include-preserved-2181",
                                   "--fr-force", self.NOM])
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("INSERT: 1", out)
        self.assertIn("FR_FORCE: 1", out)
        self.assertIn("VERDICT: plan coherent, pret pour --apply", out)

    # -- L6 ------------------------------------------------------------------------
    def test_une_base_deja_egale_au_registre_rien_a_reecrire(self):
        rows = self.h.log.rows
        self.h.log.rows = lambda: [dict(r, val=self.REGISTRE) if r["vid"] == 27942 else r
                                   for r in rows()]
        vu = self.capteur()
        rc, out = self.h.run_main(["--only-cell", f"{self.G}:Text:fr", "--fr-force", self.NOM,
                                   "--apply", "--backup-dir", str(self.h.tmp / "backup")])
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("FR_SAME: 1", out)
        self.assertNotIn("FR_FORCE", out)
        self.assertNotIn("NOMMEE(S) de base fr", out)
        self.assertEqual(vu["fr"], [])
        self.assertEqual([n for n in vu["fichiers"] if "fr-force-prior" in n], [])

    # -- L7 ------------------------------------------------------------------------
    def test_l_apply_transmet_un_fr_force_et_sauvegarde_l_avant_avant_le_writer(self):
        vu = self.capteur()
        rc, out = self.h.run_main(["--only-cell", f"{self.G}:Text:fr", "--fr-force", self.NOM,
                                   "--apply", "--backup-dir", str(self.h.tmp / "backup")])
        self.assertEqual(rc, 0, out[-900:])
        self.assertEqual(vu["appels"], 1, out[-600:])
        self.assertEqual(vu["writes"], [])
        (w,) = vu["fr"]
        self.assertEqual({k: w[k] for k in ("entity_guid", "field", "lang", "op", "db_value",
                                            "value", "target_app")},
                         {"entity_guid": self.G, "field": "Text", "lang": "fr", "op": "FR_FORCE",
                          "db_value": self.SERVI, "value": self.REGISTRE, "target_app": 33})
        self.assertIn("1 base(s) fr nommee(s) (--fr-force), valeur d'avant sauvegardee "
                      "+ 1 bases fr", out)
        # L'inverse se lit : la valeur d'avant, la nouvelle valeur, et la rangee mesuree.
        (nom,) = [n for n in vu["fichiers"] if n.startswith("reinject-fr-force-prior-")]
        avant = json.loads((vu["backup"] / nom).read_text(encoding="utf-8"))
        self.assertEqual(avant, [{"entity_guid": self.G, "content_type": "Content", "field": "Text",
                                  "lang": "fr", "target_app": 33, "base_value_id": 27942,
                                  "prior_value": self.SERVI, "new_value": self.REGISTRE}])

    def test_sans_le_levier_rien_de_cela_n_arrive_au_writer(self):
        vu = self.capteur()
        rc, out = self.h.run_main(["--only-cell", f"{self.G}:Text:en", "--include-preserved-2181",
                                   "--apply", "--backup-dir", str(self.h.tmp / "backup")])
        self.assertEqual(rc, 0, out[-900:])
        self.assertEqual(vu["fr"], [])
        self.assertEqual([n for n in vu["fichiers"] if "fr-force-prior" in n], [])
        self.assertNotIn("base(s) fr nommee(s)", out)


class LevierListeFermee(unittest.TestCase):
    """N1 a N7 (P24-81, #135 c.7345303588) : `--fr-force` accepte une LISTE FERMEE.

    Trois noms, plus un : le bloc « L'argumentation » (P24-54), et la base fr `Link` des
    deux cartes de telechargement de la page Cartes — la Print and Play allegee
    (6A24AE92…) et l'affiche A0 (C50AC298…). Decision de coordination du 02/12,
    revocable par l'owner : la page passe tout de suite sur la pre-version v2.1.0-review ;
    le motif de la protection du 29/11 (#2181 c.7256008446, decision 1) tombe.

    Depuis P24-87 (03/12), s'y ajoute la base fr `Link` de W2-40 — le lien « En savoir
    plus » de la page des sophismes (830C93A5…) — decision d'ai-01 du 03/12 (#2173
    c.7378251852, volet (a)). La seconde base fr de W2-40, le corps de l'actu « Lancement
    d'Argumentum » (857B89C4…), y est entree par la meme decision et en est SORTIE le
    02/01 (ai-01, #2847 c.8290446788 : cette actu a ete enregistree depuis l'ecran
    d'edition du site). Le banc de W2-40 est une classe a part (`LevierW240`) : ses
    cellules sont dans une AUTRE app que le bloc et les cartes.

    Le banc est celui de `PerimetreBorneOnlyCell`, COMPOSE (cf. `LevierBaseFrBloc`), plus
    les deux cartes : au registre, une rangee chacune comme au registre officiel apres
    P24-81 (content type Link, huit URL de la pre-version) ; sur la cible synthetique,
    une base fr SERVIE differente par carte (ValueId 601 et 602), sans lien de dimension
    — les 7 traductions sont a inserer. Valeurs servies, ids et numeros de dimension sont
    SYNTHETIQUES : cette suite ne lit aucune base.
    """
    BLOC = "8A8636A4-069A-4692-A139-4773B161931B"
    LIGHT = "6A24AE92-8177-44EF-841B-6A7C41937597"
    A0 = "C50AC298-0283-46F8-A86D-72E5115F7BF5"
    W2_40_LINK = "830C93A5-68F0-423B-B385-20E72251A3CC"
    W2_40_CONTENT = "857B89C4-AE62-4376-AC23-C728213800D9"
    PREF = "https://github.com/ArgumentumGames/Argumentum/releases/download/v2.1.0-review/"
    FICHIER = {LIGHT: "Argumentum_TarotCards_Print.Play_Light_A4_%s.pdf",
               A0: "Argumentum_Fallacies_Web_A0_%s.pdf"}
    SERVI = {LIGHT: "/Portals/1/Downloads/light-servi.pdf",   # SYNTHETIQUE
             A0: "/Portals/1/Downloads/a0-servi.zip"}         # SYNTHETIQUE
    VID = {LIGHT: 601, A0: 602}
    ENTITE = {LIGHT: 14001, A0: 14002}

    class Cible:
        """La cible du banc, PLUS les deux cartes (bases fr servies, sans dimension)."""

        def __init__(self, base, lignes):
            self.base, self.lignes = base, lignes
            self.sqls = base.sqls

        def rows(self):
            return self.base.rows() + self.lignes

        def __call__(self, conn, sql):
            if "ORDER BY app, entity_guid, field, dimension_id, vid" in sql:
                self.sqls.append(sql)
                return self.rows()
            if "FROM TsDynDataDimension" in sql:
                # Les 7 cultures de la zone 3, numeros 31 a 37 (SYNTHETIQUES).
                spec = importlib.util.spec_from_file_location(
                    "eavexp_probe3", HERE / "458-eav-content-export.py")
                exp = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(exp)
                cultures = [e for e in sorted(exp.DIM_EXTERNAL_KEY.values()) if e != "fr-FR"]
                return [{"id": 31 + i, "ext": ext, "zone": 3} for i, ext in enumerate(cultures)]
            if "ct.Name IN" in sql and "vd.ValueId IS NULL" in sql:  # build_app_map
                # Les cartes sont candidates de l'app 33 sans y dire le fr du registre.
                return self.base(conn, sql) + [
                    {"app": 33, "g": l["entity_guid"], "f": l["field"], "val": l["val"]}
                    for l in self.lignes]
            return self.base(conn, sql)

    def setUp(self):
        self.h = PerimetreBorneOnlyCell(methodName="test_parse_only_cell_formes")
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        self.mod = self.h.mod
        for g in (self.LIGHT, self.A0):
            self.ajoute_au_registre(g, self.url(g, "fr"))
        self.h.log = self.Cible(self.h.log, [
            {"app": 33, "entity_guid": g, "entity_id": self.ENTITE[g], "field": "Link",
             "dimension_id": None, "vid": self.VID[g], "val": self.SERVI[g]}
            for g in (self.LIGHT, self.A0)])

    def url(self, g, lang):
        return self.PREF + self.FICHIER[g] % lang

    def ajoute_au_registre(self, g, fr):
        """Une rangee de carte, comme au registre officiel apres P24-81."""
        with open(self.h.registry, "a", newline="", encoding="utf-8") as fh:
            vals = [f"{g}|Link", "33", "Link", g, "Link", "Hyperlink", "editorial", fr]
            vals += [self.url(g, lang) for lang in self.mod.LANGS]
            fh.write(",".join('"%s"' % v for v in vals) + "\r\n")

    def cartes(self):
        return [(self.LIGHT, "Link"), (self.A0, "Link")]

    def argv(self, perimetre=(), noms=()):
        """`--only-cell` sur les 8 langues de chaque (GUID, champ) + un `--fr-force` par nom."""
        argv = []
        for g, f in perimetre:
            for lang in ("fr",) + tuple(self.mod.LANGS):
                argv += ["--only-cell", f"{g}:{f}:{lang}"]
        for g, f in noms:
            argv += ["--fr-force", f"{g}:{f}"]
        return argv

    def capteur(self, mod=None):
        """`run_writer` remplace par un capteur, sur le module JOUE (cf. `LevierBaseFrBloc`) :
        garde ce qui lui est transmis, et un instantane du dossier de sauvegarde au
        moment de l'appel."""
        cible = mod or self.h.mod
        vu = {"appels": 0, "fr": None, "writes": None, "fichiers": None, "backup": None}

        def sensor(conn, writes, fr_writes, pres_before, backup_dir, stamp, app_map):
            vu["appels"] += 1
            vu["fr"] = [dict(w) for w in fr_writes]
            vu["writes"] = [dict(w) for w in writes]
            vu["backup"] = pathlib.Path(backup_dir)
            vu["fichiers"] = sorted(p.name for p in vu["backup"].iterdir())
            return 0

        original = cible.run_writer
        cible.run_writer = sensor
        self.addCleanup(setattr, cible, "run_writer", original)
        return vu

    def sur_une_copie(self, remplacements):
        """Braque le banc sur une COPIE mutee de l'outil, pour la suite du cas.

        Le capteur de `run_writer` y est pose d'office : le banc d'origine ne connait
        que SON module, et un `--apply` joue sur la copie ne doit jamais atteindre le
        vrai writer.
        """
        self.h.mod = NsView(load_source(mutated_source(remplacements)))
        self.addCleanup(setattr, self.h, "mod", self.mod)
        self.capteur()

    # -- amorce ---------------------------------------------------------------------
    def test_le_banc_parle_des_vraies_cartes(self):
        # Sans cette amorce, tout ce qui suit eprouverait des GUID que l'outil ne connait pas.
        self.assertEqual(self.mod.PRESERVED_2181_GUID, self.BLOC)
        self.assertEqual(self.mod.DOWNLOAD_LIGHT_GUID, self.LIGHT)
        self.assertEqual(self.mod.DOWNLOAD_A0_GUID, self.A0)
        # Les longueurs du registre officiel (mesurees le 02/12 sur `6A24AE92…|Link`).
        self.assertEqual((len(self.url(self.LIGHT, "fr")), len(self.url(self.A0, "fr"))), (126, 112))

    # -- N1 ------------------------------------------------------------------------
    def test_la_liste_est_fermee_et_chaque_entree_cite_sa_decision(self):
        noms = self.mod.FR_FORCE_NAMES
        self.assertEqual(set(noms), {(self.BLOC, "Text"), (self.LIGHT, "Link"), (self.A0, "Link"),
                                     (self.W2_40_LINK, "Link")})
        # Chaque decision se CITE : une issue et un commentaire, tous deux numerotes.
        self.assertIn("#2181 c.7218258887", noms[(self.BLOC, "Text")])
        self.assertIn("#2181 c.7256008446", noms[(self.BLOC, "Text")])
        decision_cartes = "#135 c.7345303588 (decision de coordination du 02/12)"
        self.assertEqual(noms[(self.LIGHT, "Link")], decision_cartes)
        self.assertEqual(noms[(self.A0, "Link")], decision_cartes)
        # La base fr `Link` de W2-40 : la decision d'ai-01 du 03/12 (volet (a)). Sa base
        # fr `Content` en est sortie le 02/01 (suite de #2847) : elle n'y est PLUS.
        decision_w2_40 = "#2173 c.7378251852 (decision d'ai-01 du 03/12)"
        self.assertEqual(noms[(self.W2_40_LINK, "Link")], decision_w2_40)
        self.assertNotIn((self.W2_40_CONTENT, "Content"), noms)
        self.assertFalse(hasattr(self.mod, "W2_40_CONTENT_GUID"))

    def test_chaque_nom_de_la_liste_est_accepte(self):
        for g, f in ((self.BLOC, "Text"), (self.LIGHT, "Link"), (self.A0, "Link")):
            with self.subTest(nom=f"{g}:{f}"):
                rc, out = self.h.run_main(["--only-cell", f"{g}:{f}:fr", "--fr-force", f"{g.lower()}:{f}"])
                self.assertEqual(rc, 0, out[-900:])
                self.assertIn("base fr (dim-0) :\n  FR_FORCE: 1", out)
                self.assertIn(f"  - {g} ", out)
                self.assertIn("VERDICT: plan coherent, pret pour --apply", out)

    # -- N2 ------------------------------------------------------------------------
    def test_un_nom_hors_liste_est_refuse_avant_toute_lecture(self):
        hors = {"un GUID arbitraire": "0F2E4C6A-1234-4ABC-9DEF-001122334455",
                "la carte allegee, UN chiffre de difference": "6A24AE93" + self.LIGHT[8:],
                "la carte A0, UN chiffre de difference": "C50AC299" + self.A0[8:],
                "la cellule de W2-40 du lien, UN chiffre de difference":
                    "830C93A4" + self.W2_40_LINK[8:],
                "la cellule de W2-40 de l'actu, UN chiffre de difference":
                    "857B89C3" + self.W2_40_CONTENT[8:],
                "la base fr Content de W2-40, sortie de la liste le 02/01": self.W2_40_CONTENT,
                "une carte sous un autre champ": self.LIGHT,
                "le bloc sous un autre champ": self.BLOC,
                "la cellule de W2-40 du lien sous un autre champ": self.W2_40_LINK,
                "la cellule de W2-40 de l'actu sous un autre champ": self.W2_40_CONTENT,
                "une autre entite du registre": self.h.B["entity_guid"]}
        champs = {"une carte sous un autre champ": "LinkText", "le bloc sous un autre champ": "Summary",
                  "la cellule de W2-40 du lien sous un autre champ": "LinkText",
                  "la cellule de W2-40 de l'actu sous un autre champ": "Title",
                  "la cellule de W2-40 de l'actu, UN chiffre de difference": "Content",
                  "la base fr Content de W2-40, sortie de la liste le 02/01": "Content",
                  "une autre entite du registre": "Summary"}
        for label, g in hors.items():
            with self.subTest(cas=label):
                rc, out = self.h.run_main(["--fr-force", f"{g}:{champs.get(label, 'Link')}"])
                self.assertEqual(rc, 1, out[-600:])
                self.assertIn("REFUS: --fr-force n'accepte que les noms de sa liste fermee — refuse",
                              out)
                # Le refus imprime la liste acceptee — TOUTE la liste, et rien qu'elle.
                liste = [l for l in out.splitlines() if l.startswith("  - ")]
                self.assertEqual([l.split(" : ")[0] for l in liste],
                                 [f"  - {self.BLOC} champ Text", f"  - {self.LIGHT} champ Link",
                                  f"  - {self.A0} champ Link",
                                  f"  - {self.W2_40_LINK} champ Link"], out[-700:])
        # Un nom de la liste sans ses tirets n'est pas une cle : refus de FORME.
        rc, out = self.h.run_main(["--fr-force", self.LIGHT.replace("-", "") + ":Link"])
        self.assertEqual(rc, 1, out[-300:])
        self.assertIn("REFUS: --fr-force mal forme", out)
        self.assertEqual(self.h.log.sqls, [], "aucune lecture de la cible")

    # -- N3 ------------------------------------------------------------------------
    def test_nommer_une_carte_ne_leve_pas_l_exclusion_du_bloc(self):
        noms = self.cartes()
        # Plan complet, puis perimetre borne aux deux cartes et a la seule base fr du bloc.
        for borne in (False, True):
            with self.subTest(borne=borne):
                argv = self.argv(noms, noms) if borne else self.argv((), noms)
                if borne:
                    argv = ["--only-cell", f"{self.BLOC}:Text:fr"] + argv
                rc, out = self.h.run_main(argv)
                # Le bloc n'est pas nomme : il reste sous l'exclusion par defaut.
                self.assertIn("FR_EXCLUDED: 1", out, out[-900:])
                self.assertIn("FR_FORCE: 2", out)
                self.assertNotIn("8A8636A4-069A-4692-A139-4773B161931B Content.Text [fr]", out)
        # Perimetre borne : le bloc, nomme par --only-cell mais pas par --fr-force, est la
        # seule cellule ecartee — le verdict le dit a blanc…
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("plan coherent pour les 16 cellule(s) inscriptible(s) ; 1 nommee(s) "
                      "EXCLUE(S) par la politique de base fr", out)
        # …et l'apply le refuse, sans atteindre le writer.
        vu = self.capteur()
        rc, out = self.h.run_main(argv + ["--apply", "--backup-dir", str(self.h.tmp / "backup")])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS d'appliquer: cellule(s) nommee(s) exclue(s) par la politique "
                      "de base fr", out)
        self.assertEqual(vu["appels"], 0)

    def test_mutation_la_ligne_de_master_leve_l_exclusion_des_qu_une_carte_est_nommee(self):
        # `if named:` levait l'exclusion du bloc des qu'UN nom etait donne : nommer les
        # deux cartes y rendait sa base FR_DRIFT — et le chemin commun la reecrivait en
        # --apply (FR_UPDATE), alors que personne ne l'avait demande.
        self.sur_une_copie([("    if levier in named:\n", "    if named:\n")])
        vu = self.capteur()
        rc, out = self.h.run_main(["--only-cell", f"{self.BLOC}:Text:fr"]
                                  + self.argv(self.cartes(), self.cartes())
                                  + ["--apply", "--backup-dir", str(self.h.tmp / "backup")])
        self.assertEqual(rc, 0, out[-700:])
        self.assertNotIn("FR_EXCLUDED", out)
        self.assertIn("  FR_DRIFT: 1", out)
        self.assertEqual([(w["entity_guid"][:8], w["op"]) for w in vu["fr"]],
                         [("8A8636A4", "FR_UPDATE"), ("6A24AE92", "FR_FORCE"),
                          ("C50AC298", "FR_FORCE")])

    def test_le_bloc_nomme_avec_une_autre_base_est_refuse(self):
        for autres in ([(self.LIGHT, "Link")], [(self.A0, "Link")], self.cartes()):
            with self.subTest(autres=autres):
                rc, out = self.h.run_main(self.argv((), [(self.BLOC, "Text")] + autres))
                self.assertEqual(rc, 1, out[-500:])
                self.assertIn(f"REFUS: --fr-force nomme la base fr du bloc #2181 avec "
                              f"{len(autres)} autre(s) base(s) — le bloc s'ecrit seul", out)
        self.assertEqual(self.h.log.sqls, [], "le refus tombe avant la connexion")
        # Controle inverse : le bloc seul passe comme avant (L2).
        rc, out = self.h.run_main(["--only-cell", f"{self.BLOC}:Text:fr",
                                   "--fr-force", f"{self.BLOC}:Text"])
        self.assertEqual(rc, 0, out[-600:])
        self.assertIn("FR_FORCE: 1", out)

    def test_mutation_bloc_et_carte_acceptes_rougit(self):
        # Sans le refus, le plan parviendrait au writer avec le bloc ET une carte : la
        # garde du writer roulerait la transaction APRES avoir ecrit.
        self.sur_une_copie([("    if len(named) > 1 and levier in named:", "    if False:")])
        rc, out = self.h.run_main(["--only-cell", f"{self.BLOC}:Text:fr",
                                   "--only-cell", f"{self.LIGHT}:Link:fr",
                                   "--fr-force", f"{self.BLOC}:Text",
                                   "--fr-force", f"{self.LIGHT}:Link"])
        self.assertEqual(rc, 0, out[-700:])
        self.assertIn("FR_FORCE: 2", out)

    # -- N4 ------------------------------------------------------------------------
    def test_chaque_nom_doit_etre_au_perimetre(self):
        refus = "REFUS: --fr-force nomme une base fr qui n'est pas au perimetre : "
        light, a0 = self.cartes()
        # L'A0, nommee, hors du perimetre borne a l'allegee : REFUS, et elle seule est nommee.
        rc, out = self.h.run_main(self.argv([light], [light, a0]))
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn(refus + "C50AC298… Link", out.splitlines(), out[-600:])
        # Les deux cartes nommees, hors d'un perimetre qui n'a que le bloc : les deux, dans
        # l'ordre des GUID — ni plus, ni moins.
        rc, out = self.h.run_main(["--only-cell", f"{self.BLOC}:Text:fr"]
                                  + self.argv((), [light, a0]))
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn(refus + "6A24AE92… Link; C50AC298… Link", out.splitlines(), out[-600:])
        # Le bloc, nomme, hors du perimetre des deux cartes.
        rc, out = self.h.run_main(self.argv([light, a0], [(self.BLOC, "Text")]))
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn(refus + "8A8636A4… Text", out.splitlines(), out[-600:])
        self.assertEqual(self.h.log.sqls, [], "le refus tombe avant la connexion")

    def test_mutation_un_nom_hors_perimetre_passe_rougit(self):
        # L'ancienne ligne refusait quand AUCUN nom n'etait au plan : un nom de trop
        # passait, et le run disait « plan coherent » en n'ecrivant que l'autre.
        self.sur_une_copie([(
            'if not any((p["entity_guid"].upper(), p["field"]) == n',
            'if named and not any((p["entity_guid"].upper(), p["field"]) in named')])
        light, a0 = self.cartes()
        rc, out = self.h.run_main(self.argv([light], [light, a0]))
        self.assertEqual(rc, 0, out[-700:])
        self.assertIn("FR_FORCE: 1", out)
        self.assertNotIn("C50AC298", out)

    def test_un_nom_dont_la_base_est_vide_au_registre_est_refuse(self):
        # Avant P24-81, la rangee A0 n'avait que sa cellule fr ; apres, les huit. Une
        # base fr VIDE au registre n'entre pas dans le plan : le nom ne designe rien.
        self.h.write_registry()
        for g in (self.LIGHT, self.A0):
            self.ajoute_au_registre(g, self.url(g, "fr") if g == self.LIGHT else "")
        rc, out = self.h.run_main(["--fr-force", f"{self.A0}:Link"])
        self.assertEqual(rc, 1, out[-500:])
        self.assertIn("REFUS: --fr-force nomme une base fr qui n'est pas au plan : C50AC298… Link",
                      out.splitlines(), out[-500:])
        self.assertEqual(self.h.log.sqls, [])

    # -- L4, pour une carte ----------------------------------------------------------
    def test_une_carte_exclue_et_nommee_est_refusee(self):
        argv = ["--fr-exclude", f"{self.LIGHT}:Link", "--fr-force", f"{self.A0}:Link",
                "--fr-force", f"{self.LIGHT.lower()}:Link"]
        rc, out = self.h.run_main(argv)
        self.assertEqual(rc, 1, out[-500:])
        self.assertIn("REFUS: --fr-force et --fr-exclude nomment la meme base fr "
                      "(6A24AE92… Link) — choisir l'un des deux", out)
        self.assertEqual(self.h.log.sqls, [])

    # -- ce que le levier change pour une carte --------------------------------------
    def test_sans_le_levier_les_cartes_suivent_la_regle_commune(self):
        # CONSTAT, epingle pour ce qu'il dit : les cartes ne sont PAS exclues par defaut.
        # Sans --fr-force leur base derive (FR_DRIFT) et se reecrit par le chemin commun
        # en --apply ; le levier ne les AUTORISE pas, il les NOMME — valeur d'avant a
        # part, ligne relue par l'operateur. Seul `--only-cell` les tient hors d'un lot.
        rc, out = self.h.run_main(self.argv(self.cartes(), ()))
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("FR_DRIFT: 2", out)
        self.assertNotIn("FR_FORCE", out)
        self.assertIn("+ 2 REECRITURE(S) de base fr (FR_DRIFT non exclues)", out)
        self.assertNotIn("dont", out.split("REECRITURE(S) de base fr (FR_DRIFT non exclues")[1])

    # -- N5 ------------------------------------------------------------------------
    def test_replique_w2_36_le_plan_attendu(self):
        # Plan attendu par la decision de coordination du 02/12 (#135 c.7345303588) :
        # perimetre borne aux 16 cellules des deux cartes + les deux noms -> 2 FR_FORCE,
        # 14 INSERT, 0 autre ecriture, 0 cible manquante, « plan coherent ». Sans le
        # changement, ce run est le REFUS « un seul nom » de P24-54.
        cartes = self.cartes()
        self.assertEqual(len(self.argv(cartes, ())) // 2, 16)
        rc, out = self.h.run_main(self.argv(cartes, cartes))
        self.assertEqual(rc, 0, out[-1800:])
        self.assertIn("perimetre (--only-cell): 16 cellule(s) nommee(s)", out)
        self.assertIn("base fr (dim-0) :\n  FR_FORCE: 2", out)
        self.assertIn("  - 6A24AE92-8177-44EF-841B-6A7C41937597 Link.Link [fr] "
                      f"db={len(self.SERVI[self.LIGHT])}c -> registre=126c", out)
        self.assertIn("  - C50AC298-0283-46F8-A86D-72E5115F7BF5 Link.Link [fr] "
                      f"db={len(self.SERVI[self.A0])}c -> registre=112c", out)
        self.assertIn("DRY-RUN: 14 ecriture(s) dimensionnees prevues (14 INSERT + 0 UPDATE) "
                      "+ 2 REECRITURE(S) de base fr (FR_DRIFT non exclues, dont 2 NOMMEE(S) "
                      "par --fr-force). Aucune ecriture effectuee.", out)
        self.assertIn("VERDICT: plan coherent, pret pour --apply", out)
        # Comptes du run : rien d'autre que 14 INSERT et 2 FR_FORCE. (`\n  X:` en tete de
        # ligne : le compte de l'operation X — « FORCE: » seul se lit aussi dans FR_FORCE.)
        for interdit in ("FR_DRIFT:", "FR_EXCLUDED", "CONFLICT", "UPDATE:", "MISSING",
                         "\n  FORCE:", "REFUS", "ECHEC", "EXCLUE(S)"):
            self.assertNotIn(interdit, out, interdit)
        self.assertNotIn("NOMMEE(S) de base fr", out.replace(
            "2 REECRITURE(S) NOMMEE(S) de base fr (--fr-force)", ""))

    def test_replique_w2_36_l_apply_transmet_exactement_ce_plan_au_writer(self):
        vu = self.capteur()
        rc, out = self.h.run_main(self.argv(self.cartes(), self.cartes())
                                  + ["--apply", "--backup-dir", str(self.h.tmp / "backup")])
        self.assertEqual(rc, 0, out[-1200:])
        self.assertEqual(vu["appels"], 1, out[-600:])
        self.assertEqual(sorted(w["op"] for w in vu["writes"]), ["INSERT"] * 14, vu["writes"])
        self.assertEqual([(w["entity_guid"], w["op"]) for w in vu["fr"]],
                         [(self.LIGHT, "FR_FORCE"), (self.A0, "FR_FORCE")])
        # Les 14 INSERT : les 7 dimensions de chacune des deux cartes, pas une autre.
        self.assertEqual(sorted({(w["entity_guid"]) for w in vu["writes"]}),
                         sorted([self.LIGHT, self.A0]))
        self.assertEqual(sorted({w["dim"] for w in vu["writes"]}), [31, 32, 33, 34, 35, 36, 37])
        self.assertEqual(sorted({w["value"] for w in vu["writes"]}),
                         sorted(self.url(g, lang) for g in (self.LIGHT, self.A0) for lang in self.mod.LANGS))

    # -- N6 ------------------------------------------------------------------------
    def test_la_sauvegarde_d_avant_porte_la_rangee_de_chaque_base(self):
        vu = self.capteur()
        rc, out = self.h.run_main(self.argv(self.cartes(), self.cartes())
                                  + ["--apply", "--backup-dir", str(self.h.tmp / "backup")])
        self.assertEqual(rc, 0, out[-1200:])
        self.assertIn("2 base(s) fr nommee(s) (--fr-force), valeur d'avant sauvegardee "
                      "+ 2 bases fr", out)
        # L'inverse se lit, base par base : la valeur d'avant, la nouvelle, et LA rangee
        # de CETTE base — sur master, toute base nommee recevait celle du bloc (27942).
        (nom,) = [n for n in vu["fichiers"] if n.startswith("reinject-fr-force-prior-")]
        avant = json.loads((vu["backup"] / nom).read_text(encoding="utf-8"))
        self.assertEqual(avant, [
            {"entity_guid": self.LIGHT, "content_type": "Link", "field": "Link", "lang": "fr",
             "target_app": 33, "base_value_id": 601, "prior_value": self.SERVI[self.LIGHT],
             "new_value": self.url(self.LIGHT, "fr")},
            {"entity_guid": self.A0, "content_type": "Link", "field": "Link", "lang": "fr",
             "target_app": 33, "base_value_id": 602, "prior_value": self.SERVI[self.A0],
             "new_value": self.url(self.A0, "fr")}])

    def test_mutation_la_sauvegarde_porte_la_rangee_du_bloc_pour_toute_base(self):
        # La ligne de master : `b2181.get("value_id")` pour toute base nommee. Un retour
        # arriere lu sur cette sauvegarde reecrirait la rangee du BLOC pour une carte.
        self.sur_une_copie([('(target.get("existing_vid") or {}).get(',
                            '(lambda *_: b2181.get("value_id"))(')])
        vu = self.capteur()
        rc, out = self.h.run_main(self.argv(self.cartes(), self.cartes())
                                  + ["--apply", "--backup-dir", str(self.h.tmp / "backup")])
        self.assertEqual(rc, 0, out[-900:])
        self.assertEqual(vu["appels"], 1, out[-600:])
        (nom,) = [n for n in vu["fichiers"] if n.startswith("reinject-fr-force-prior-")]
        avant = json.loads((vu["backup"] / nom).read_text(encoding="utf-8"))
        self.assertEqual([(a["entity_guid"][:8], a["base_value_id"]) for a in avant],
                         [("6A24AE92", 27942), ("C50AC298", 27942)])

    # -- N7 ------------------------------------------------------------------------
    def test_mutation_une_entree_retiree_fait_refuser_son_nom(self):
        entrees = {
            (self.BLOC, "Text"): (
                '    (PRESERVED_2181_GUID, PRESERVED_2181_FIELD): "#2181 c.7218258887 ; '
                '#2181 c.7256008446 (decision 2)",\n'),
            (self.LIGHT, "Link"): (
                '    (DOWNLOAD_LIGHT_GUID, "Link"): "#135 c.7345303588 '
                '(decision de coordination du 02/12)",\n'),
            (self.A0, "Link"): (
                '    (DOWNLOAD_A0_GUID, "Link"): "#135 c.7345303588 '
                '(decision de coordination du 02/12)",\n'),
        }
        for cle, ligne in entrees.items():
            with self.subTest(entree=cle):
                self.sur_une_copie([(ligne, "")])
                rc, out = self.h.run_main(["--fr-force", f"{cle[0]}:{cle[1]}"])
                self.assertEqual(rc, 1, out[-500:])
                self.assertIn("REFUS: --fr-force n'accepte que les noms de sa liste fermee", out)
                self.assertEqual(sum(1 for l in out.splitlines() if l.startswith("  - ")), 3,
                                 out[-600:])
                # Temoin : les deux autres noms de la liste passent encore.
                for autre in set(entrees) - {cle}:
                    rc, out = self.h.run_main(["--only-cell", f"{autre[0]}:{autre[1]}:fr",
                                               "--fr-force", f"{autre[0]}:{autre[1]}"])
                    self.assertEqual(rc, 0, (autre, out[-600:]))
                    self.assertIn("FR_FORCE: 1", out)

    # -- un nom qui SORT de la liste (suite de #2847) ----------------------------------
    def test_le_nom_sorti_de_la_liste_est_refuse_et_son_retour_est_vu(self):
        # La base fr `Content` de W2-40 a quitte la liste le 02/01 : la nommer est le
        # refus de la liste fermee, avant toute lecture — pas un plan FR_FORCE.
        rc, out = self.h.run_main(["--fr-force", f"{self.W2_40_CONTENT}:Content"])
        self.assertEqual(rc, 1, out[-500:])
        self.assertIn("REFUS: --fr-force n'accepte que les noms de sa liste fermee — refuse : "
                      f"{self.W2_40_CONTENT} champ Content", out)
        self.assertEqual(self.h.log.sqls, [], "le refus tombe avant la connexion")
        # Contrôle inverse : la ligne d'avant, réintroduite dans une copie, rend le nom
        # accepté par la liste — le refus n'est alors plus celui de la liste fermée.
        ligne = ('    (W2_40_LINK_GUID, "Link"): "#2173 c.7378251852 '
                '(decision d\'ai-01 du 03/12)",\n')
        self.sur_une_copie([(ligne, ligne + '    ("857B89C4-AE62-4376-AC23-C728213800D9", '
                                     '"Content"): "retour",\n')])
        self.assertEqual(set(self.h.mod.FR_FORCE_NAMES) - set(self.mod.FR_FORCE_NAMES),
                         {(self.W2_40_CONTENT, "Content")})
        rc, out = self.h.run_main(["--fr-force", f"{self.W2_40_CONTENT}:Content"])
        self.assertNotIn("liste fermee", out, out[-500:])


class LevierW240(unittest.TestCase):
    """P24-87 (#2173 c.7378251852, volet (a)) : les deux bases fr de W2-40.

    W2-40 pose 9 cellules du registre : la base fr `Link` du lien « En savoir plus » de la
    page des sophismes (830C93A5…, app 33) et le corps de l'actu « Lancement
    d'Argumentum » (857B89C4…, app 52) sur ses huit langues. L'outil n'ecrit une base
    francaise que par `--fr-force` : le nom `Link` porte la LISTE FERMEE (P24-87).
    L'essai a blanc, puis la pose, appartiennent a web2 (W2-40).

    Depuis le 02/01 (suite de #2847, c.8290446788), le nom `Content` n'y est PLUS :
    l'actu a ete enregistree depuis l'ecran d'edition du site, et l'outil refuse la
    fiche (FR_DEPLACEE) qu'on la nomme ou non — c'est la classe `FicheFrDeplacee`.
    Ici la cible est synthetique et NON deplacee : sans son nom, la base fr `Content`
    suit la regle commune (FR_DRIFT, ecrite par FR_UPDATE en --apply). Le banc epingle
    ce que la ligne de commande de W2-40 rend DEPUIS, et que le nom sorti est refuse
    avant toute lecture.

    Le banc est celui de `PerimetreBorneOnlyCell` (cible synthetique, aucune base lue),
    COMPLETE de quatre rangees de registre et de quatre rangees de cible :

    - une ANCRE dans l'app 33 (`Summary`, base servie EGALE au registre) : sans elle, G2
      ne reconnaitrait pas l'app 33, dont la seule cellule de base derive ;
    - la cellule de W2-40 du lien : au registre, la seule base fr (aucune traduction) ;
      sur la cible, une base fr SERVIE differente — c'est la derive que le levier nomme ;
    - la cellule de W2-40 de l'actu : au registre, la base fr et ses sept traductions ;
      sur la cible, une base fr SERVIE differente, et rien pour les sept traductions ;
    - une ANCRE dans l'app 52 (le `Title` de l'actu, base servie EGALE au registre) :
      meme raison que pour l'app 33.

    Valeurs, ids et numeros de dimension sont SYNTHETIQUES : cette suite ne lit aucune
    base et ne touche aucun registre officiel. Ce qu'elle ne dit pas : que les deux
    cellules sont REELLES au registre — c'est l'ancre
    `test_les_deux_cellules_sont_au_registre_et_un_seul_nom_est_dans_la_liste`, qui lit
    le registre officiel (et se saute hors du depot, comme les sept cas de l'arbre).
    """
    LINK = "830C93A5-68F0-423B-B385-20E72251A3CC"
    CONTENT = "857B89C4-AE62-4376-AC23-C728213800D9"
    ANCRE_33 = "44444444-4444-4444-4444-444444444433"
    ANCRE_VALEUR = "Ancre app 33"
    LIEN_REGISTRE = "Lien du registre"
    LIEN_SERVI = "Lien servi (synthetique)"
    CONTENU_REGISTRE = "Contenu du registre"
    CONTENU_SERVI = "Contenu servi (synthetique)"
    TITRE_REGISTRE = "Titre du registre"
    VID_LIEN = 701
    VID_CONTENU = 702
    VID_TITRE = 703
    VID_ANCRE = 704
    DIMS = [7, 8, 9, 10, 11, 12, 13]  # numeros de dimension SYNTHETIQUES de ce banc

    class Cible:
        """La cible du banc, PLUS les quatre rangees de W2-40.

        Les CANDIDATS (carte d'apps) sont filtres par les GUIDs de la requete, comme
        le SQL reel les filtre : sinon la carte de l'app 52 verrait les rangees de
        l'app 33, et G2 mesurerait un rival qui n'existe pas.
        """

        def __init__(self, base, lignes, candidats):
            self.base, self.lignes, self.candidats = base, lignes, candidats
            self.sqls = base.sqls

        def rows(self):
            return self.base.rows() + self.lignes

        def __call__(self, conn, sql):
            if "ORDER BY app, entity_guid, field, dimension_id, vid" in sql:
                self.sqls.append(sql)
                return self.rows()
            if "FROM TsDynDataApp" in sql:
                # Les DEUX apps de W2-40 sont en zone 3 (numeros SYNTHETIQUES).
                self.sqls.append(sql)
                return [{"app": 33, "zone": 3}, {"app": 52, "zone": 3}]
            if "ct.Name IN" in sql and "vd.ValueId IS NULL" in sql:  # build_app_map
                self.sqls.append(sql)
                guids = {g.upper() for g in re.findall(
                    r"'([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-"
                    r"[0-9A-Fa-f]{12})'", sql)}
                return [c for c in self.candidats if c["g"].upper() in guids]
            if "TOP 1 v.ValueId AS vid" in sql:  # preservation du bloc #2181 : hors de ce banc
                self.sqls.append(sql)
                return []
            return self.base(conn, sql)

    def setUp(self):
        self.h = PerimetreBorneOnlyCell(methodName="test_parse_only_cell_formes")
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        self.mod = self.h.mod
        self.ecrit_le_registre()
        self.h.log = self.Cible(self.h.log, self.lignes_cible(), self.candidats())

    # -- le registre synthetique ----------------------------------------------------
    def ecrit_le_registre(self):
        header = ("key,app_id,content_type,entity_guid,field,field_type,value_kind,"
                  "fr,en,ru,pt,es,ar,fa,zh")
        rangees = [
            # (app, content_type, GUID, champ, field_type, fr, traductions)
            (33, "Link", self.ANCRE_33, "Summary", "String", self.ANCRE_VALEUR, {}),
            (33, "Link", self.LINK, "Link", "Hyperlink", self.LIEN_REGISTRE, {}),
            (52, "News", self.CONTENT, "Content", "String", self.CONTENU_REGISTRE,
             {lang: "Contenu %s du registre" % lang for lang in self.mod.LANGS}),
            (52, "News", self.CONTENT, "Title", "String", self.TITRE_REGISTRE, {}),
        ]
        with open(self.h.registry, "w", newline="", encoding="utf-8") as fh:
            fh.write(header + "\r\n")
            for app, ct, g, champ, ft, fr, trads in rangees:
                vals = [f"{g}|{champ}", str(app), ct, g, champ, ft, "editorial", fr]
                vals += [trads.get(lang, "") for lang in self.mod.LANGS]
                fh.write(",".join('"%s"' % v for v in vals) + "\r\n")

    # -- la cible synthetique ------------------------------------------------------
    def lignes_cible(self):
        return [
            {"app": 33, "entity_guid": self.ANCRE_33, "entity_id": 14001, "field": "Summary",
             "dimension_id": None, "vid": self.VID_ANCRE, "val": self.ANCRE_VALEUR},
            {"app": 33, "entity_guid": self.LINK, "entity_id": 14002, "field": "Link",
             "dimension_id": None, "vid": self.VID_LIEN, "val": self.LIEN_SERVI},
            {"app": 52, "entity_guid": self.CONTENT, "entity_id": 14003, "field": "Content",
             "dimension_id": None, "vid": self.VID_CONTENU, "val": self.CONTENU_SERVI},
            {"app": 52, "entity_guid": self.CONTENT, "entity_id": 14003, "field": "Title",
             "dimension_id": None, "vid": self.VID_TITRE, "val": self.TITRE_REGISTRE},
        ]

    def candidats(self):
        """Les lignes de la carte d'apps (forme : app, g, f, val)."""
        return [
            {"app": 33, "g": self.ANCRE_33, "f": "Summary", "val": self.ANCRE_VALEUR},
            {"app": 33, "g": self.LINK, "f": "Link", "val": self.LIEN_SERVI},
            {"app": 52, "g": self.CONTENT, "f": "Content", "val": self.CONTENU_SERVI},
            {"app": 52, "g": self.CONTENT, "f": "Title", "val": self.TITRE_REGISTRE},
        ]

    # -- la ligne de commande de W2-40 ----------------------------------------------
    def perimetre(self):
        """Les 9 `--only-cell` de W2-40 : la base fr du lien, puis `Content` sur ses 8 langues."""
        argv = ["--only-cell", f"{self.LINK}:Link:fr"]
        for lang in ("fr",) + tuple(self.mod.LANGS):
            argv += ["--only-cell", f"{self.CONTENT}:Content:{lang}"]
        return argv

    def noms(self):
        """Le seul nom de W2-40 que la liste fermee porte depuis le 02/01."""
        return ["--fr-force", f"{self.LINK}:Link"]

    def capteur(self, mod=None):
        """`run_writer` remplace par un capteur : ce que l'apply PASSE est affirme,
        pas un effet en base."""
        cible = mod or self.h.mod
        vu = {"appels": 0, "fr": None, "writes": None, "fichiers": None, "backup": None}

        def sensor(conn, writes, fr_writes, pres_before, backup_dir, stamp, app_map):
            vu["appels"] += 1
            vu["fr"] = [dict(w) for w in fr_writes]
            vu["writes"] = [dict(w) for w in writes]
            vu["backup"] = pathlib.Path(backup_dir)
            vu["fichiers"] = sorted(p.name for p in vu["backup"].iterdir())
            return 0

        original = cible.run_writer
        cible.run_writer = sensor
        self.addCleanup(setattr, cible, "run_writer", original)
        return vu

    def sur_une_copie(self, remplacements):
        """Braque le banc sur une COPIE mutee de l'outil (cf. `LevierListeFermee`)."""
        self.h.mod = NsView(load_source(mutated_source(remplacements)))
        self.addCleanup(setattr, self.h, "mod", self.mod)
        self.capteur()

    # -- l'ancre : les cellules sont REELLES au registre, un seul nom est liste --------
    def test_les_deux_cellules_sont_au_registre_et_un_seul_nom_est_dans_la_liste(self):
        if not REGISTRE_OFFICIEL.exists():
            self.skipTest("hors du depot (copie de batterie) : le registre officiel n'est pas la")
        with open(REGISTRE_OFFICIEL, "r", encoding="utf-8-sig", newline="") as fh:
            lignes = {r["key"]: r for r in csv.DictReader(fh)}
        # La cellule du lien : UNE base fr, aucune traduction (un lien ne se traduit pas).
        lien = lignes.get(f"{self.LINK}|Link")
        self.assertIsNotNone(lien, "la cellule du lien n'est pas au registre officiel")
        self.assertEqual(lien["app_id"], "33")
        self.assertEqual(lien["field"], "Link")
        self.assertTrue(lien["fr"], "la base fr du lien est vide au registre")
        self.assertEqual([lien[lang] for lang in self.mod.LANGS], [""] * len(self.mod.LANGS))
        # La cellule du corps de l'actu : UNE base fr ET ses sept traductions.
        actu = lignes.get(f"{self.CONTENT}|Content")
        self.assertIsNotNone(actu, "la cellule du corps de l'actu n'est pas au registre officiel")
        self.assertEqual(actu["app_id"], "52")
        self.assertEqual(actu["field"], "Content")
        self.assertTrue(actu["fr"], "la base fr du corps de l'actu est vide au registre")
        self.assertTrue(all(actu[lang] for lang in self.mod.LANGS),
                        "les sept traductions du corps de l'actu ne sont pas toutes au registre")
        # Un seul des deux noms est dans la liste fermee de l'outil : `Content` en est
        # sortie le 02/01 (suite de #2847) — la cellule, elle, reste au registre.
        self.assertIn((self.LINK, "Link"), self.mod.FR_FORCE_NAMES)
        self.assertNotIn((self.CONTENT, "Content"), self.mod.FR_FORCE_NAMES)

    # -- le levier change l'operation, sans rien changer d'autre -------------------
    def test_sans_le_levier_les_deux_bases_suivent_la_regle_commune(self):
        rc, out = self.h.run_main(self.perimetre())
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("FR_DRIFT: 2", out)
        self.assertNotIn("FR_FORCE", out)
        self.assertIn("+ 2 REECRITURE(S) de base fr (FR_DRIFT non exclues)", out)

    def test_le_levier_nomme_la_base_du_lien_seule(self):
        # Le nom `Link` nomme SA base ; l'autre suit la regle commune : sur une cible
        # NON deplacee, elle derive (FR_DRIFT) et s'ecrit par le chemin commun.
        rc, out = self.h.run_main(self.perimetre() + self.noms())
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("base fr (dim-0) :\n  FR_DRIFT: 1", out)
        self.assertIn("  FR_FORCE: 1", out)

    # -- le plan de la ligne de commande de W2-40, depuis le 02/01 -----------------
    def test_le_plan_depuis_le_02_janvier(self):
        # 1 FR_FORCE (la base du lien, nommee), 1 FR_DRIFT (la base du corps, regle
        # commune), les 7 ecritures des cellules non francaises, 0 cible manquante,
        # « plan coherent ». Le plan d'avant (2 FR_FORCE) n'est plus atteignable : le
        # cas du nom sorti le dit, et son mutant le rejoue.
        argv = self.perimetre() + self.noms()
        self.assertEqual(sum(1 for a in argv if a == "--only-cell"), 9)
        self.assertEqual(sum(1 for a in argv if a == "--fr-force"), 1)
        rc, out = self.h.run_main(argv)
        self.assertEqual(rc, 0, out[-1800:])
        self.assertIn("perimetre (--only-cell): 9 cellule(s) nommee(s)", out)
        self.assertIn("base fr (dim-0) :\n  FR_DRIFT: 1", out)
        self.assertIn("  FR_FORCE: 1", out)
        self.assertIn(f"  - {self.LINK} Link.Link [fr] "
                      f"db={len(self.LIEN_SERVI)}c -> registre={len(self.LIEN_REGISTRE)}c", out)
        self.assertIn("DRY-RUN: 7 ecriture(s) dimensionnees prevues (7 INSERT + 0 UPDATE) "
                      "+ 2 REECRITURE(S) de base fr (FR_DRIFT non exclues, dont 1 NOMMEE(S) "
                      "par --fr-force). Aucune ecriture effectuee.", out)
        self.assertIn("VERDICT: plan coherent, pret pour --apply", out)
        # Rien d'autre : ni conflit, ni cible manquante, ni exclusion.
        for interdit in ("FR_EXCLUDED", "CONFLICT", "UPDATE:", "MISSING",
                         "\n  FORCE:", "REFUS", "ECHEC", "EXCLUE(S)"):
            self.assertNotIn(interdit, out, interdit)

    def test_l_apply_transmet_exactement_ce_plan_au_writer(self):
        vu = self.capteur()
        rc, out = self.h.run_main(self.perimetre() + self.noms()
                                  + ["--apply", "--backup-dir", str(self.h.tmp / "backup")])
        self.assertEqual(rc, 0, out[-1200:])
        self.assertEqual(vu["appels"], 1, out[-600:])
        # Les 7 INSERT : les sept dimensions de la cellule de l'actu, et rien d'autre.
        self.assertEqual(sorted(w["op"] for w in vu["writes"]), ["INSERT"] * 7, vu["writes"])
        self.assertEqual({w["entity_guid"] for w in vu["writes"]}, {self.CONTENT})
        self.assertEqual(sorted({w["dim"] for w in vu["writes"]}), self.DIMS)
        self.assertEqual(sorted({w["value"] for w in vu["writes"]}),
                         sorted("Contenu %s du registre" % lang for lang in self.mod.LANGS))
        # La base nommee prend le chemin nomme, dans SON app ; l'autre, non nommee, le
        # chemin commun — chacun dans la sienne.
        self.assertEqual([(w["entity_guid"], w["op"], w["target_app"]) for w in vu["fr"]],
                         [(self.CONTENT, "FR_UPDATE", 52), (self.LINK, "FR_FORCE", 33)])

    # -- un nom hors liste reste refuse --------------------------------------------
    def test_un_nom_hors_liste_est_refuse_avant_toute_lecture(self):
        hors = {"la cellule du lien, UN chiffre de difference": "830C93A4" + self.LINK[8:],
                "la cellule de l'actu, UN chiffre de difference": "857B89C3" + self.CONTENT[8:],
                "la base fr Content de W2-40, sortie de la liste le 02/01": self.CONTENT,
                "la cellule du lien sous un autre champ": self.LINK,
                "la cellule de l'actu sous un autre champ": self.CONTENT}
        champs = {"la cellule de l'actu, UN chiffre de difference": "Content",
                  "la base fr Content de W2-40, sortie de la liste le 02/01": "Content",
                  "la cellule du lien sous un autre champ": "LinkText",
                  "la cellule de l'actu sous un autre champ": "Title"}
        for label, g in hors.items():
            with self.subTest(cas=label):
                rc, out = self.h.run_main(["--fr-force", f"{g}:{champs.get(label, 'Link')}"])
                self.assertEqual(rc, 1, out[-600:])
                self.assertIn("REFUS: --fr-force n'accepte que les noms de sa liste fermee — refuse",
                              out)
                # Le refus imprime la liste acceptee — TOUTE la liste, et rien qu'elle.
                liste = [l for l in out.splitlines() if l.startswith("  - ")]
                self.assertEqual([l.split(" : ")[0] for l in liste],
                                 [f"  - 8A8636A4-069A-4692-A139-4773B161931B champ Text",
                                  f"  - 6A24AE92-8177-44EF-841B-6A7C41937597 champ Link",
                                  f"  - C50AC298-0283-46F8-A86D-72E5115F7BF5 champ Link",
                                  f"  - {self.LINK} champ Link"], out[-700:])
        self.assertEqual(self.h.log.sqls, [], "aucune lecture de la cible")

    def test_la_ligne_de_commande_de_w2_40_d_avant_est_refusee(self):
        # La ligne de commande de W2-40 telle qu'elle fut jouee le 04/12 — les deux noms
        # — n'est plus acceptee : `Content` a quitte la liste le 02/01. Refus de liste,
        # avant toute lecture ; le nom `Link`, lui, est toujours accepte.
        for argv in ([f"{self.CONTENT}:Content"], [f"{self.LINK}:Link", f"{self.CONTENT}:Content"]):
            with self.subTest(noms=argv):
                noms = [a for paire in zip(["--fr-force"] * len(argv), argv) for a in paire]
                rc, out = self.h.run_main(self.perimetre() + noms)
                self.assertEqual(rc, 1, out[-600:])
                self.assertIn("REFUS: --fr-force n'accepte que les noms de sa liste fermee — refuse : "
                              f"{self.CONTENT} champ Content", out)
        self.assertEqual(self.h.log.sqls, [], "le refus tombe avant toute connexion")

    def test_mutation_la_ligne_d_avant_rend_l_ancien_plan(self):
        # La ligne d'avant, réintroduite dans une copie : les deux noms passent la liste
        # et le plan est de nouveau 2 FR_FORCE. Le refus tient donc à cette ligne et à
        # rien d'autre — le cas qui le nomme, joué sur cette copie, rougit.
        ligne = ('    (W2_40_LINK_GUID, "Link"): "#2173 c.7378251852 '
                '(decision d\'ai-01 du 03/12)",\n')
        self.sur_une_copie([(ligne, ligne + '    ("857B89C4-AE62-4376-AC23-C728213800D9", '
                                     '"Content"): "ligne d avant",\n')])
        self.assertIn((self.CONTENT, "Content"), self.h.mod.FR_FORCE_NAMES)
        rc, out = self.h.run_main(self.perimetre() + self.noms()
                                  + ["--fr-force", f"{self.CONTENT}:Content"])
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("base fr (dim-0) :\n  FR_FORCE: 2", out)
        self.assertNotIn("FR_DRIFT:", out)

    def test_mutation_le_nom_hors_liste_passe_rougit(self):
        # La garde de la liste fermee neutralisee : le quasi-identique passe le premier
        # filtre et meurt plus loin, sur un AUTRE message (« hors plan »). Le cas qui
        # fixe le REFUS de liste rougit alors — c'est ce rouge qui prouve que la garde
        # mord, et que le nom hors liste n'est refuse QUE par elle.
        self.sur_une_copie([("        if key not in FR_FORCE_NAMES:", "        if False:")])
        rc, out = self.h.run_main(["--fr-force", "830C93A4" + self.LINK[8:] + ":Link"])
        self.assertEqual(rc, 1, out[-600:])
        self.assertNotIn("n'accepte que les noms de sa liste fermee", out)
        self.assertIn("REFUS: --fr-force nomme une base fr qui n'est pas au plan", out)

    def test_mutation_une_entree_retiree_fait_refuser_son_nom(self):
        # Un seul nom de W2-40 est liste depuis le 02/01 : retire, il est refuse comme un
        # autre, et la liste imprimee compte une ligne de moins.
        ligne = ('    (W2_40_LINK_GUID, "Link"): "#2173 c.7378251852 '
                 '(decision d\'ai-01 du 03/12)",\n')
        self.sur_une_copie([(ligne, "")])
        rc, out = self.h.run_main(["--fr-force", f"{self.LINK}:Link"])
        self.assertEqual(rc, 1, out[-500:])
        self.assertIn("REFUS: --fr-force n'accepte que les noms de sa liste fermee", out)
        self.assertEqual(sum(1 for l in out.splitlines() if l.startswith("  - ")), 3,
                         out[-600:])
        # Temoin : sans nom, les deux bases de W2-40 suivent toujours la regle commune.
        rc, out = self.h.run_main(self.perimetre())
        self.assertEqual(rc, 0, out[-600:])
        self.assertIn("FR_DRIFT: 2", out)


class WriterFrForce(unittest.TestCase):
    """L8 (branche) : le chemin FR_FORCE du writer, LU — il exige la base pour tourner.

    Il porte la discipline de `--force` (branche de P24-51), sur la rangee de BASE :
    la MAX lue au dry-run, sous verrou, la valeur d'avant comparee OCTETALEMENT, une
    rangee, sinon ROLLBACK — et il ne tombe JAMAIS dans le chemin FR_UPDATE.
    """

    START = 'if ($w.op -eq "FR_FORCE") {'
    END = "# Epingle une seule rangee dim-0"
    ORDINAL = "[string]::Equals([string]$cur, [string]$old, [System.StringComparison]::Ordinal)"
    REFUS_ORDINAL = ("throw \"FR_FORCE $guid.$field : la valeur en base n'est plus celle du "
                     "dry-run - ROLLBACK\"")
    ASSERTS = (
        ORDINAL,                                                    # la valeur d'avant, octets a octets
        "UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid",  # rangee epinglee par son ValueId
        "ORDER BY v.ValueId DESC",                                  # ... la MAX lue au dry-run
        "WITH (UPDLOCK,HOLDLOCK)",                                  # sous verrou
        "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId",
        "AND vd.ValueId IS NULL",                                   # la rangee de BASE (dim-0)
        "if (-not $r.Read())",                                      # la rangee epinglee est LUE...
        "aucune rangee de base (dim-0)",                            # ...absente = refus nomme
        "if ($n -ne 1)",                                            # une rangee, sinon throw
        REFUS_ORDINAL,                                              # valeur d'avant differente = refus
        "$frforced++",
        "continue",                                                 # jamais le chemin FR_UPDATE ensuite
    )

    def block(self, text):
        self.assertEqual(text.count(self.START), 1)   # un seul chemin FR_FORCE
        i = text.index(self.START)
        return text[i:text.index(self.END, i)]

    def check(self, text):
        b = self.block(text)
        self.assertEqual([a for a in self.ASSERTS if a not in b], [])
        self.assertEqual(b.count("continue"), 1)
        self.assertNotIn("@old", b)   # pas de parametre de valeur d'avant : elle est LUE et comparee
        # Apres la resolution de l'entite (le G1 in-tx vaut pour elle aussi), avant
        # l'epingle du chemin FR_UPDATE.
        self.assertLess(text.index('throw "FR G1 in-tx: plusieurs entites'), text.index(self.START))
        self.assertLess(text.index(self.END),
                        text.index('throw "FR_UPDATE $guid.$field : aucune rangee dim-0'))

    def test_une_seule_branche_fr_force_et_conforme(self):
        self.check(load_tool().WRITER_PS)

    def test_mutation_fr_force_non_ordinale_rougit(self):
        ns = load_source(mutated_source([(self.ORDINAL, "($cur -eq $old)")]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    def test_mutation_fr_force_update_non_epinglee_rougit(self):
        ns = load_source(mutated_source([(
            "UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid",
            "UPDATE TsDynDataValue SET [Value]=@v WHERE EntityId=@e")]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    def test_mutation_fr_force_sans_verrou_rougit(self):
        ns = load_source(mutated_source([(
            "SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v WITH (UPDLOCK,HOLDLOCK)",
            "SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v")]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    def test_mutation_fr_force_hors_base_rougit(self):
        # Sans `vd.ValueId IS NULL`, la rangee epinglee pourrait etre une TRADUCTION.
        ns = load_source(mutated_source([(
            "WHERE v.EntityId=@e AND v.AttributeId=@a AND vd.ValueId IS NULL",
            "WHERE v.EntityId=@e AND v.AttributeId=@a")]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    def test_mutation_fr_force_sans_refus_de_rangee_rougit(self):
        ns = load_source(mutated_source([(
            'if (-not $r.Read()) { $r.Close(); throw "FR_FORCE $guid.$field : aucune rangee de '
            'base (dim-0) — base modifiee depuis le dry-run" }',
            "# refus de rangee absente retire")]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    def test_mutation_fr_force_plusieurs_rangees_rougit(self):
        ns = load_source(mutated_source([(
            'if ($n -ne 1) { throw "FR_FORCE', 'if ($false) { throw "FR_FORCE')]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    def test_mutation_fr_force_tombe_dans_fr_update_rougit(self):
        # Sans `continue`, la base nommee prendrait AUSSI le chemin FR_UPDATE : un second
        # UPDATE sur la meme rangee.
        ns = load_source(mutated_source([(
            "            $frforced++\n            continue\n", "            $frforced++\n")]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])


class Garde2181Levier(unittest.TestCase):
    """L8 (garde) : « #2181 identique » ne cede que pour LE nom, UNE fois.

    Deux instruments. Le premier LIT le script : le nom ecrit en LITTERAL, le refus
    d'avant toujours present — une fois —, la verification de rangee. Le second JOUE :
    les lignes de DECISION de la garde sont extraites de `WRITER_PS` telles quelles et
    executees sous PowerShell sur un payload factice — le cas sain, et chacun des cas
    qui doit rougir. Sans PowerShell sur la machine, le second est saute et le dit ; en
    CI, l'absence est un ECHEC : une garde sautee n'y serait jamais vue.

    Ce que le second n'etablit pas : que le VRAI script, lui, fait cela. La lecture
    (premier instrument) et le refus d'une valeur qui n'est pas celle du dry-run
    (`WriterFrForce`) sont les deux autres cotes ; le script entier exige la base.
    """

    START = '    $ff = @($frwrites | Where-Object { $_.op -eq "FR_FORCE" })'
    FIN = "    if (-not $named2181 -and ("
    NOMMEE = "    $named2181 = ("
    REFUS = ('if (-not $named2181 -and ($null -eq $v2181 -or -not ([string]$v2181 -ceq '
             '[string]$payload.expected_2181_value))) { throw "preservation #2181: valeur de base '
             'MODIFIEE (attendu identique au dry-run) - ROLLBACK" }')
    # Les quatre lignes qui lisent la base (remplacees, a l'execution, par la valeur lue).
    LECTURES = ("    $cmd.", "    [void]$cmd.", "    $v2181 = ")
    ANCIEN = "THROW: preservation #2181: valeur de base MODIFIEE (attendu identique au dry-run) - ROLLBACK"
    VALEUR = "THROW: preservation #2181 (base fr nommee) : la base ne vaut pas le registre - ROLLBACK"
    RANGEE = ("THROW: preservation #2181 (base fr nommee) : la rangee reecrite n'est pas celle "
              "du dry-run - ROLLBACK")
    AUTRE = "BBBBBBBB-0000-0000-0000-00000000000B"
    # P24-81 : les deux cartes de la liste fermee de --fr-force (le temoin est l'amorce
    # de `test_la_garde_est_jouee_sous_powershell` : ce sont celles de l'outil).
    CARTE_LIGHT = "6A24AE92-8177-44EF-841B-6A7C41937597"
    CARTE_A0 = "C50AC298-0283-46F8-A86D-72E5115F7BF5"

    # -- ce qui est LIT --------------------------------------------------------------
    def decision(self, text):
        """Les lignes de decision de la garde, DECALEES de 4 espaces, dans l'ordre.

        Les quatre lignes qui lisent la base (`$cmd...`) sont remplacees, a l'execution,
        par la valeur lue passee en parametre. Toute autre forme entre les deux bornes —
        une deuxieme naissance du bloc, une cinquieme lecture, une decision entre le
        predicat et son bloc — est un echec : le harnais ne jouerait plus la garde lue.
        """
        lines = text.split("\n")
        debuts = [i for i, l in enumerate(lines) if l == self.START]
        fins = [i for i, l in enumerate(lines) if l.startswith(self.FIN)]
        self.assertEqual((len(debuts), len(fins)), (1, 1), "la garde doit tenir en UN bloc")
        garde, lectures, captures = [], 0, 0
        for l in lines[debuts[0]:fins[0] + 1]:
            if l.startswith(self.LECTURES):
                lectures += 1
                continue
            garde.append(l[4:])
            if l.startswith(self.NOMMEE):
                garde.append("$script:dernier = [string]$named2181")   # sonde du harnais
                captures += 1
        self.assertEqual((lectures, captures), (4, 1))
        i = next((k for k, l in enumerate(garde) if l.startswith(self.NOMMEE[4:])), None)
        self.assertIsNotNone(i, "le predicat de la garde est introuvable")
        self.assertEqual(garde[i + 2], "if ($named2181) {")
        return garde

    def code(self, text):
        """Le texte SANS ses commentaires : lignes `#` et blocs `<# ... #>`.

        La LECTURE cherchait le refus d'avant dans le texte BRUT (`count(self.REFUS)`) :
        une COPIE commentee le satisfait — la ligne de decision pouvait etre MORTE sans
        que la lecture la voie (mesure du 06/12, rejeu po-2023 sur une copie du trio
        hors depot : VERT avant ce filtre, ROUGE apres). Ce filtre ne PROUVE pas qu'une
        decision est vivante ; il empeche seulement un commentaire d'en tenir lieu.
        Ce qui est JOUE (le harnais PowerShell) reste l'autre cote, et c'est lui qui
        juge de la decision.
        """
        texte = re.sub(r"<#.*?#>", "", text, flags=re.S)
        return "\n".join(l for l in texte.split("\n") if not l.lstrip().startswith("#"))

    def check_source(self, text, mod):
        # La LECTURE porte sur le CODE : un commentaire ne peut pas tenir lieu de
        # decision (mesure 06/12 : la lecture brute acceptait une copie commentee).
        code = self.code(text)
        self.assertEqual(code.count(self.REFUS), 1,
                         "le refus d'avant, une fois, inchange — dans le CODE, pas en commentaire")
        self.assertIn("$ff.Count -eq 1 -and ", code)                  # UNE fois, pas « au moins »
        # Le nom est ecrit en LITTERAL dans le script, pas recu du payload — et ce
        # litteral est celui de la constante de l'outil (les deux ne doivent pas diverger).
        self.assertIn(f'-ieq "{mod.PRESERVED_2181_GUID}"', code)
        self.assertIn(f'-ceq "{mod.PRESERVED_2181_FIELD}"', code)
        self.assertIn("if ($vidfr -ne [int]$payload.expected_2181_vid) { throw", code)
        self.assertIn("[string]$v2181 -ceq [string]$ff[0].value", code)
        # La STRUCTURE est lue sur le texte brut : c'est elle que le harnais joue.
        self.decision(text)
        # Apres la relecture in-tx, avant le COMMIT.
        self.assertLess(text.index("RELECTURE FR ECHEC"), text.index(self.START))
        self.assertLess(text.index(self.START), text.index("$tx.Commit()"))

    def test_la_garde_est_lue_dans_le_script(self):
        mod = load_tool()
        self.check_source(mod.WRITER_PS, mod)

    def test_mutation_le_refus_d_avant_perd_sa_condition_rougit(self):
        ns = load_source(mutated_source([("if (-not $named2181 -and (", "if ((")]))
        with self.assertRaises(AssertionError):
            self.check_source(ns["WRITER_PS"], load_tool())

    def test_mutation_le_nom_deux_fois_accepte_rougit(self):
        ns = load_source(mutated_source([("$ff.Count -eq 1 -and ", "$ff.Count -ge 1 -and ")]))
        with self.assertRaises(AssertionError):
            self.check_source(ns["WRITER_PS"], load_tool())

    def test_mutation_le_nom_litteral_diverge_de_la_constante_rougit(self):
        ns = load_source(mutated_source([(
            '-ieq "8A8636A4-069A-4692-A139-4773B161931B"',
            '-ieq "0A8636A4-069A-4692-A139-4773B161931B"')]))
        with self.assertRaises(AssertionError):
            self.check_source(ns["WRITER_PS"], load_tool())

    def test_mutation_sans_verification_de_rangee_rougit(self):
        ns = load_source(mutated_source([(
            "if ($vidfr -ne [int]$payload.expected_2181_vid) { throw", "if ($false) { throw")]))
        with self.assertRaises(AssertionError):
            self.check_source(ns["WRITER_PS"], load_tool())

    def test_mutation_le_nom_n_est_plus_verifie_rougit(self):
        ns = load_source(mutated_source([(
            '([string]$ff[0].entity_guid) -ieq "8A8636A4-069A-4692-A139-4773B161931B" -and ',
            "")]))
        with self.assertRaises(AssertionError):
            self.check_source(ns["WRITER_PS"], load_tool())

    def test_mutation_le_refus_d_avant_n_existe_qu_en_commentaire_rougit(self):
        """La DECISION est morte ; le refus d'avant n'existe plus qu'EN COMMENTAIRE.

        Mesure du 06/12 (rejeu po-2023, copie du trio hors depot) : la lecture BRUTE
        comptait le refus d'avant dans le TEXTE — une copie precedee de `#` suffisait, et
        la lecture restait VERTE sur une decision morte. Le filtre `code()` fait rougir
        cette forme : la LECTURE devient un temoin a elle seule, sans dependre d'un
        PowerShell. (Le harnais JOUE voyait deja cette forme — N111 ; les deux cotes se
        tiennent, celui-ci ne dépend plus d'un shell.)
        """
        ns = load_source(mutated_source([(self.REFUS + "\n",
                                          "if (-not $named2181 -and ($false)) { }\n"
                                          "    # " + self.REFUS + "\n")]))
        with self.assertRaises(AssertionError):
            self.check_source(ns["WRITER_PS"], load_tool())

    def test_mutation_le_refus_d_avant_dans_un_bloc_commente_rougit(self):
        """Meme forme, en BLOC `<# ... #>` : le filtre le retire aussi."""
        ns = load_source(mutated_source([(self.REFUS + "\n",
                                          "if (-not $named2181 -and ($false)) { }\n"
                                          "    <# " + self.REFUS + " #>\n")]))
        with self.assertRaises(AssertionError):
            self.check_source(ns["WRITER_PS"], load_tool())

    def test_un_commentaire_sans_decision_ne_rougit_pas(self):
        """Controle inverse : commenter autre chose que la decision ne change rien.

        Sans ce cas, un filtre qui retiring TOUT (le code compris) passerait les deux
        cas precedents : ils ne verraient plus rien.
        """
        mod = load_tool()
        texte = mod.WRITER_PS.replace(
            self.START,
            "    # relecture du 06/12 : rien a voir avec la decision de la garde\n" + self.START,
            1)
        self.check_source(texte, mod)

    # -- ce qui est JOUE --------------------------------------------------------------
    def cas(self, g, f):
        """(nom, frwrites, ValueId epingle par la branche, valeur lue in-tx, nomme, issue).

        La valeur attendue au dry-run est « avant » partout, la valeur du registre
        « registre ». `None` = liste absente (pas une liste vide) : PowerShell les
        distingue, la garde ne doit pas.
        """
        def ff(guid, champ):
            return {"op": "FR_FORCE", "entity_guid": guid, "field": champ, "value": "registre"}
        return [
            ("sans_FR_FORCE_base_intacte", [], 0, "avant", "False", "PASSE"),
            ("sans_FR_FORCE_liste_absente", None, 0, "avant", "False", "PASSE"),
            ("sans_FR_FORCE_base_modifiee", [], 0, "apres", "False", self.ANCIEN),
            ("une_FR_UPDATE_base_intacte", [{"op": "FR_UPDATE", "entity_guid": g, "field": f}],
             0, "avant", "False", "PASSE"),
            ("le_nom_base_egale_au_registre", [ff(g, f)], 27942, "registre", "True", "PASSE"),
            ("le_nom_en_minuscules_base_egale_au_registre", [ff(g.lower(), f)], 27942,
             "registre", "True", "PASSE"),
            ("le_nom_base_differente_du_registre", [ff(g, f)], 27942, "autre", "True", self.VALEUR),
            ("le_nom_autre_rangee", [ff(g, f)], 27940, "registre", "True", self.RANGEE),
            ("le_nom_rangee_juste_base_nulle", [ff(g, f)], 27942, None, "True", self.VALEUR),
            ("un_AUTRE_GUID", [ff(self.AUTRE, f)], 27942, "registre", "False", self.ANCIEN),
            ("le_GUID_du_bloc_un_AUTRE_champ", [ff(g, "Summary")], 27942, "registre",
             "False", self.ANCIEN),
            ("le_champ_d_une_autre_casse", [ff(g, "text")], 27942, "registre", "False", self.ANCIEN),
            ("le_nom_DEUX_fois", [ff(g, f), ff(g, f)], 27942, "registre", "False", self.ANCIEN),
            ("le_nom_ET_un_autre", [ff(g, f), ff(self.AUTRE, f)], 27942, "registre",
             "False", self.ANCIEN),
            # P24-81 (plan W2-36 de #135) : deux FR_FORCE de CARTES, le bloc non nomme —
            # la ligne de commande ne permet plus l'autre combinaison. `$ff.Count -eq 1`
            # est faux : la garde reste celle d'avant P24-54, le bloc doit etre identique
            # au dry-run. La branche FR_FORCE epingle alors la rangee de la carte (601).
            ("deux_CARTES_base_intacte", [ff(self.CARTE_LIGHT, "Link"), ff(self.CARTE_A0, "Link")],
             601, "avant", "False", "PASSE"),
            ("deux_CARTES_base_modifiee", [ff(self.CARTE_LIGHT, "Link"), ff(self.CARTE_A0, "Link")],
             601, "apres", "False", self.ANCIEN),
        ]

    def variantes(self, mod):
        """(nom, remplacements sur le bloc de decision, cas qui DOIT changer).

        Chaque variante retire UNE decision de la garde — dans une COPIE du bloc, le
        bloc reel reste celui qui est joue en premier. Le cas nomme est celui qui passe
        (ou echoue) autrement des qu'elle manque.
        """
        g, f = mod.PRESERVED_2181_GUID, mod.PRESERVED_2181_FIELD
        return [
            ("le_nom_deux_fois", [("$ff.Count -eq 1", "$ff.Count -ge 1")], "le_nom_DEUX_fois"),
            ("n_importe_quel_GUID", [(f'([string]$ff[0].entity_guid) -ieq "{g}"',
                                      '([string]$ff[0].entity_guid) -ieq ([string]$ff[0].entity_guid)')],
             "un_AUTRE_GUID"),
            ("champ_insensible", [(f'-ceq "{f}"', f'-ieq "{f}"')], "le_champ_d_une_autre_casse"),
            ("sans_verification_de_rangee",
             [("if ($vidfr -ne [int]$payload.expected_2181_vid) { throw", "if ($false) { throw")],
             "le_nom_autre_rangee"),
            ("sans_verification_de_valeur",
             [("if ($null -eq $v2181 -or -not ([string]$v2181 -ceq [string]$ff[0].value)) { throw",
               "if ($false) { throw")], "le_nom_base_differente_du_registre"),
            ("refus_sans_condition", [("if (-not $named2181 -and (", "if ((")],
             "le_nom_base_egale_au_registre"),
        ]

    def fonction(self, nom, lignes):
        return ("function Invoke-Garde-%s {\n    param($frwrites, $payload, $vidfr, $v2181)\n%s\n}\n"
                % (nom, "\n".join(lignes)))

    def jouer(self, ps, binaire):
        """Un processus PowerShell : toutes les variantes, tous les cas, les 2 parses."""
        mod = load_tool()
        cas = self.cas(mod.PRESERVED_2181_GUID, mod.PRESERVED_2181_FIELD)
        reel = self.decision(ps)
        texte = "\n".join(reel)
        variantes = [("reel", texte)]
        for nom, remplacements, _ in self.variantes(mod):
            t = texte
            for aiguille, remplace in remplacements:
                assert t.count(aiguille) == 1, f"aiguille de variante introuvable ou ambigue: {aiguille[:60]!r}"
                t = t.replace(aiguille, remplace)
            variantes.append((nom, t))
        d = pathlib.Path(tempfile.mkdtemp(prefix="garde2181-"))
        self.addCleanup(shutil.rmtree, d, True)
        (d / "harnais.ps1").write_text(
            HARNAIS_PS % "".join(self.fonction(n, t.split("\n")) for n, t in variantes),
            encoding="utf-8-sig")
        (d / "reel.ps1").write_text(ps, encoding="utf-8")
        (d / "brise.ps1").write_text(ps + "\n}\n", encoding="utf-8")   # une accolade de trop
        (d / "cas.json").write_text(json.dumps([
            {"nom": n, "frwrites": fr, "vid_attendu": 27942, "valeur_attendue": "avant",
             "vid_ecrit": vid, "valeur_lue": lu} for n, fr, vid, lu, _, _ in cas]), encoding="utf-8")
        env = os.environ.copy()
        env.update(FRFF_CASES=str(d / "cas.json"), FRFF_PS=str(d / "reel.ps1"),
                   FRFF_PS_BRISE=str(d / "brise.ps1"),
                   FRFF_VARIANTES="|".join(n for n, _ in variantes))
        p = subprocess.run([binaire, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                            "-File", str(d / "harnais.ps1")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=env, timeout=300)
        vus, parses = {}, {}
        for l in p.stdout.splitlines():
            c = l.split("|")
            if c[0] == "CAS" and len(c) >= 5:
                vus[(c[1], c[2])] = (c[3], "|".join(c[4:]))
            elif c[0] == "PARSE" and len(c) >= 4:
                parses[c[1]] = (int(c[2]), "|".join(c[3:]))
        self.assertEqual(p.returncode, 0, p.stderr[-800:])
        self.assertEqual(len(vus), len(cas) * len(variantes), (p.stdout[-800:], p.stderr[-800:]))
        self.assertEqual(sorted(parses), ["brise", "reel"], p.stdout[-800:])
        return vus, parses

    def test_la_garde_est_jouee_sous_powershell(self):
        mod = load_tool()
        # Amorce P24-81 : les cartes jouees sont bien celles de la liste fermee de l'outil.
        self.assertEqual((mod.DOWNLOAD_LIGHT_GUID, mod.DOWNLOAD_A0_GUID),
                         (self.CARTE_LIGHT, self.CARTE_A0))
        dispo = powershell_disponibles()
        if not dispo:
            if os.environ.get("CI"):
                self.fail("CI sans PowerShell : la garde jouee ne peut pas l'etre (instrument absent)")
            self.skipTest("aucun PowerShell sur cette machine : garde LUE, pas JOUEE")
        attendu = {n: (nomme, issue) for n, _, _, _, nomme, issue in
                   self.cas(mod.PRESERVED_2181_GUID, mod.PRESERVED_2181_FIELD)}
        for binaire in dispo:
            with self.subTest(shell=binaire):
                vus, parses = self.jouer(mod.WRITER_PS, binaire)
                for n, (nomme, issue) in attendu.items():
                    self.assertEqual(vus[("reel", n)], (nomme, issue), n)
                for v, _, temoin in self.variantes(mod):
                    self.assertNotEqual(vus[(v, temoin)], vus[("reel", temoin)], (v, temoin))
                # Le script ENTIER se parse — et l'instrument voit un script casse.
                self.assertEqual(parses["reel"], (0, ""), parses["reel"])
                self.assertGreaterEqual(parses["brise"][0], 1, parses["brise"])

    def test_le_script_tient_sur_une_ligne_de_commande(self):
        # Le writer part par `-Command <script>` : Windows borne une ligne de commande a
        # 32 767 caracteres. Au dela, l'outil ne parte plus — loudement, mais sans dire pourquoi.
        self.assertLess(len(load_tool().WRITER_PS), 30_000)


class PostContratLevier(unittest.TestCase):
    """L9 : le post-contrat de `run_writer` (APRES le COMMIT), sur un writer factice.

    Le contrat general — « preservation APRES identique a AVANT » — ne cede que sur la
    base du bloc, et seulement pour LE nom, UNE fois, la base valant le registre sur la
    rangee mesuree avant, les 7 News #2182 intactes. Le script PowerShell n'est pas
    lance : `subprocess.run` est remplace, la sonde de preservation sert AVANT puis APRES.
    """

    def setUp(self):
        self.mod = load_tool()
        self.G = self.mod.PRESERVED_2181_GUID
        self.F = self.mod.PRESERVED_2181_FIELD
        self.AVANT = "Corps servi (plus long)"
        self.REGISTRE = "Corps du registre (adouci)"
        self.news = [{"guid": g.upper(), "entity_id": i + 1}
                     for i, g in enumerate(self.mod.NEWS_2182_GUIDS)]
        self.assertEqual(len(self.news), 7)
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="postcontrat-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.appels = []

    def fr_force(self, **touches):
        return {"entity_guid": self.G, "field": self.F, "lang": "fr", "op": "FR_FORCE",
                "value": self.REGISTRE, "db_value": self.AVANT, "target_app": 33,
                "content_type": "Content"} | touches

    def appliquer(self, fr_writes, apres, news_apres=None, avant_valeur=None):
        mod = self.mod
        # Les apps #2182 se resolvent par la carte, sur le plan COMPLET.
        mod.CURRENT_PLAN = [{"app_id": "33", "entity_guid": mod.NEWS_2182_GUIDS[0],
                             "field": "Title", "lang": "en"}]
        if avant_valeur is None:
            avant_valeur = self.AVANT
        avant = {"block_2181": [ligne_bloc(avant_valeur)], "news_2182": self.news}
        pile = [dict(apres, news_2182=self.news if news_apres is None else news_apres)]
        mod.preservation_probe = lambda conn, app_map=None: pile.pop(0)

        def faux_writer(cmdl, **kwargs):
            self.appels.append((cmdl[0], kwargs.get("env") or {}))
            return subprocess.CompletedProcess(cmdl, 0, stdout="COMMIT OK\n", stderr="")

        out = io.StringIO()
        with mock.patch("subprocess.run", faux_writer), contextlib.redirect_stdout(out):
            rc = mod.run_writer("Server=synthetic;Database=x", [], list(fr_writes), avant,
                                self.tmp, "20261128T000000Z", {"33": 33})
        self.assertEqual(len(pile), 0, "la sonde doit etre lue AVANT et APRES, pas plus")
        resultat = json.loads((self.tmp / "reinject-result-20261128T000000Z.json")
                              .read_text(encoding="utf-8"))
        return rc, out.getvalue(), resultat

    def test_sans_fr_force_une_base_intacte_est_conforme(self):
        rc, out, r = self.appliquer([], {"block_2181": [ligne_bloc(self.AVANT)]})
        self.assertEqual((rc, r["preservation_intact"]), (0, True))
        # Sans levier, le fichier de resultat est celui de master : aucune cle du levier.
        self.assertEqual(set(r), {"preservation_after", "preservation_intact"})
        self.assertIn("preservation APRES identique a AVANT: True", out)
        self.assertIn("VERDICT: apply termine — preservation OK", out)
        self.assertNotIn("LEVIER --fr-force", out)

    def test_sans_fr_force_une_base_changee_est_un_echec(self):
        rc, out, r = self.appliquer([], {"block_2181": [ligne_bloc("autre chose")]})
        self.assertEqual(rc, 1, out)
        self.assertEqual(r["preservation_intact"], False)
        self.assertEqual(set(r), {"preservation_after", "preservation_intact"})
        self.assertIn("VERDICT: apply termine — ⚠️ PRESERVATION A QUALIFIER", out)

    def test_le_nom_base_egale_au_registre_sur_la_rangee_du_dry_run_est_conforme(self):
        rc, out, r = self.appliquer([self.fr_force()], {"block_2181": [ligne_bloc(self.REGISTRE)]})
        self.assertEqual(rc, 0, out)
        # Honnete : la base N'EST PAS identique. Le post-contrat le dit, et dit pourquoi il l'accepte.
        self.assertEqual((r["preservation_intact"], r["base_fr_2181_reecrite_nommee"]),
                         (False, True))
        self.assertIn("preservation APRES identique a AVANT: False", out)
        self.assertIn(f"LEVIER --fr-force : base fr du bloc #2181 reecrite NOMMEMENT, comme "
                      f"demande — rangee du dry-run (ValueId 27942), apres = registre "
                      f"({len(self.REGISTRE)} c.), avant = {len(self.AVANT)} c.", out)
        self.assertIn("reinject-fr-force-prior-20261128T000000Z.json", out)
        self.assertIn("VERDICT: apply termine — preservation OK", out)

    def test_un_fr_force_d_un_autre_nom_ne_relache_rien(self):
        alien = self.fr_force(entity_guid="BBBBBBBB-0000-0000-0000-00000000000B", field="Summary",
                              value="autre chose")
        rc, out, r = self.appliquer([alien], {"block_2181": [ligne_bloc("autre chose")]})
        self.assertEqual(rc, 1, out)
        # Un FR_FORCE d'un autre nom n'est pas « le levier » : le fichier de resultat ne
        # porte meme pas la cle.
        self.assertNotIn("base_fr_2181_reecrite_nommee", r)
        self.assertNotIn("reecrite NOMMEMENT, comme demande", out)

    def test_le_nom_deux_fois_ne_relache_rien(self):
        rc, out, r = self.appliquer([self.fr_force(), self.fr_force()],
                                    {"block_2181": [ligne_bloc(self.REGISTRE)]})
        self.assertEqual(rc, 1, out)
        self.assertNotIn("base_fr_2181_reecrite_nommee", r)

    def test_base_apres_differente_du_registre_est_un_echec(self):
        rc, out, r = self.appliquer([self.fr_force()], {"block_2181": [ligne_bloc(
            self.REGISTRE[:-4])]})   # tronquee : ce n'est pas le registre
        self.assertEqual(rc, 1, out)
        self.assertIn("le post-contrat la REFUSE", out)
        self.assertEqual(r["base_fr_2181_reecrite_nommee"], False)

    def test_autre_rangee_est_un_echec(self):
        rc, out, r = self.appliquer([self.fr_force()], {"block_2181": [ligne_bloc(self.REGISTRE, 27941)]})
        self.assertEqual(rc, 1, out)
        self.assertEqual(r["base_fr_2181_reecrite_nommee"], False)

    def test_le_nom_sans_changement_de_base_est_un_echec(self):
        # Le plan nomme la base et elle n'a pas bouge : l'ecriture demandee n'a pas eu lieu.
        rc, out, r = self.appliquer([self.fr_force()], {"block_2181": [ligne_bloc(self.AVANT)]})
        self.assertEqual(rc, 1, out)
        self.assertEqual((r["preservation_intact"], r["base_fr_2181_reecrite_nommee"]), (True, False))
        self.assertIn("VERDICT: apply termine — ⚠️ PRESERVATION A QUALIFIER", out)

    def test_le_nom_une_base_deja_egale_au_registre_n_est_pas_une_reecriture(self):
        # AVANT vaut deja le registre, APRES aussi : rien n'a ete reecrit, et le post-contrat ne
        # dit pas « reecrite » sur la seule foi du plan — il compare SES deux mesures. Etat que le
        # dry-run ne produit pas (une base egale au registre est FR_SAME) : ce cas epingle la
        # comparaison AVANT/APRES elle-meme, que le cas precedent n'atteint pas.
        rc, out, r = self.appliquer([self.fr_force()], {"block_2181": [ligne_bloc(self.REGISTRE)]},
                                    avant_valeur=self.REGISTRE)
        self.assertEqual(rc, 1, out)
        self.assertEqual((r["preservation_intact"], r["base_fr_2181_reecrite_nommee"]), (True, False))
        self.assertIn("preservation APRES identique a AVANT: True", out)
        self.assertNotIn("reecrite NOMMEMENT, comme demande", out)
        self.assertIn("le post-contrat la REFUSE", out)

    def test_une_news_2182_disparue_est_un_echec(self):
        rc, out, r = self.appliquer([self.fr_force()], {"block_2181": [ligne_bloc(self.REGISTRE)]},
                                    news_apres=self.news[:6])
        self.assertEqual(rc, 1, out)
        self.assertEqual(r["base_fr_2181_reecrite_nommee"], False)

    def test_le_payload_porte_la_base_et_sa_valeur_d_avant(self):
        rc, out, r = self.appliquer([self.fr_force()], {"block_2181": [ligne_bloc(self.REGISTRE)]})
        ((binaire, env),) = self.appels
        self.assertEqual(binaire, "powershell")
        payload = json.loads(pathlib.Path(env["REINJECT_PAYLOAD"]).read_text(encoding="utf-8"))
        self.assertEqual(payload["fr_writes"], [self.fr_force()])
        self.assertEqual((payload["expected_2181_vid"], payload["expected_2181_value"]),
                         (27942, self.AVANT))


class GardesCiblesManquantes(unittest.TestCase):
    """#2181 / P24-63 (§3.4 de la contre-revue po-2023 c.6093174887) : les deux gardes
    de CIBLE MANQUANTE, au dry-run ET à l'apply.

    L'outil classe deux situations distinctes, et les deux REFUSENT :

    - `MISSING_ENTITY_OR_FIELD` — une cellule dont l'entité/le champ n'est pas résolu
      sur la cible (pas de base dim-0 pour ce couple (app, GUID, champ)) ;
    - `FR_MISSING` — une base fr du registre dont la cible ne porte aucune valeur de
      base : la réécriture porterait alors sur un texte qui n'est pas celui qui est
      servi.

    Elles bloquent le dry-run (« VERDICT: ECHEC (conflits ou cibles manquantes a
    arbitrer) », rc 1) ET l'apply (« REFUS d'appliquer: conflits ou cibles manquantes
    non arbitres. », rc 1).

    **Aucun cas ne les eprouait.** Avant ce grain, le fichier de garde ne contenait ni
    l'un ni l'autre de ces deux noms d'opération : une garde non eprouvée est une garde
    qui peut disparaître sans que rien ne rougisse. Le trou est ANTERIEUR à #2405 — les
    deux gardes sont plus anciennes que le mode borné.

    Cible synthetique : UNE entité saine (base fr presente et concordante) et des
    entités ABSENTES de la cible — le manque est la mesure. Tout est hors ligne :
    registre synthetique sur disque, `EXP.run_query` remplacé, `EXP.read_connection_string`
    factice, `run_writer` remplacé par un capteur qui n'écrit rien et qui MÉMORISE ses
    appels (réserve B de la contre-revue po-2024 c.7254313361 : « le refus precede
    toute ecriture » doit etre tenu par un cas, pas par une intention). Aucun `curl`,
    aucune base, aucun PowerShell.
    """

    SAIN = "AAAAAAAA-0000-0000-0000-0000000000AA"
    ABSENTE_TRAD = "BBBBBBBB-0000-0000-0000-0000000000BB"
    ABSENTE_FR = "CCCCCCCC-0000-0000-0000-0000000000CC"
    ABSENTE_LES_DEUX = "DDDDDDDD-0000-0000-0000-0000000000DD"

    def setUp(self):
        self.mod = load_tool()
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="cibles-manquantes-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.registry = self.tmp / "eav-content.csv"
        self.fr_report = self.tmp / "fr-report.json"
        self.log = self.TargetLog()
        # Le writer est remplace PAR TOUT : si une garde disparait, le run doit
        # s'echouer sur l'assertion du cas, pas executer un script PowerShell.
        # Il MEMORISE ses appels (contre-revue po-2024 c.7254313361, reserve B) :
        # un capteur muet (lambda: 0) ne tenait pas « le refus precede toute
        # ecriture » -- un refus place APRES l'appel du writer laissait la suite
        # verte. Les deux cas d'apply exigent desormais ZERO appel.
        self.writer_calls = []
        self.mod.run_writer = lambda *a, **k: self.writer_calls.append((a, k)) or 0
        self.write_registry([])

    # -- le registre synthetique ---------------------------------------------------
    def write_registry(self, rows):
        """Ecrase le registre : une liste de (guid, champ, {langue: valeur})."""
        header = ("key,app_id,content_type,entity_guid,field,field_type,value_kind,"
                  "fr,en,ru,pt,es,ar,fa,zh")
        with open(self.registry, "w", newline="", encoding="utf-8") as fh:
            fh.write(header + "\r\n")
            for guid, field, langs in rows:
                vals = [f"{guid}|{field}", "33", "Content", guid, field, "String", "editorial"]
                vals += [langs.get(lang, "") for lang in ("fr",) + tuple(self.mod.LANGS)]
                fh.write(",".join('"%s"' % v.replace('"', '""') for v in vals) + "\r\n")

    def registre_sain(self):
        """L'entite SAINE : sa base fr est presente sur la cible et concorde."""
        return (self.SAIN, "Title", {"fr": "Base A"})

    class TargetLog:
        """Cible synthetique : une seule entite reellement presente, les autres absentes."""

        def __init__(self):
            self.sqls = []

        def __call__(self, conn, sql):
            self.sqls.append(sql)
            if "HAVING COUNT(DISTINCT e.EntityId) > 1" in sql:
                return []
            if "e.EntityId AS eid" in sql:
                return []
            if "FROM TsDynDataApp" in sql:
                return [{"app": 33, "zone": 3}]
            if "FROM TsDynDataDimension" in sql:
                spec = importlib.util.spec_from_file_location(
                    "eavexp_probe3", HERE / "458-eav-content-export.py")
                exp = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(exp)
                return [{"id": 7 + i, "ext": ext, "zone": 3}
                        for i, ext in enumerate(sorted(exp.DIM_EXTERNAL_KEY.values()))
                        if ext != "fr-FR"]
            if "ct.Name IN" in sql and "vd.ValueId IS NULL" in sql:  # build_app_map
                return [{"app": 33, "g": "AAAAAAAA-0000-0000-0000-0000000000AA",
                         "f": "Title", "val": "Base A"}]
            if "TOP 1 v.ValueId AS vid" in sql:  # preservation du bloc #2181
                return [{"vid": 27942, "val": "Corps servi (plus long)"}]
            if "CONVERT(nvarchar(64), e.EntityGuid) AS g, e.EntityId AS id" in sql:
                return []
            if "ORDER BY app, entity_guid, field, dimension_id, vid" in sql:
                return self.rows()
            raise AssertionError("SQL inattendu sous cible synthetique:\n" + sql[:200])

        def rows(self):
            # Une seule entite presente : sa base (dim 0). Les entites sous test
            # n'ont AUCUNE rangee — c'est la mesure du manque.
            return [{"app": 33, "entity_guid": "AAAAAAAA-0000-0000-0000-0000000000AA",
                     "entity_id": 15001, "field": "Title", "dimension_id": None,
                     "vid": 700, "val": "Base A"}]

    def run_main(self, extra=()):
        self.mod.EXP.run_query = self.log
        self.mod.EXP.read_connection_string = lambda p: "Server=synthetic;Database=x"
        argv = ["--config", str(self.tmp / "web.config"), "--registry", str(self.registry),
                "--fr-report", str(self.fr_report)] + list(extra)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self.mod.main(argv)
        return rc, buf.getvalue()

    # -- MISSING_ENTITY_OR_FIELD ---------------------------------------------------
    def test_le_dry_run_refuse_la_cellule_sans_entite_resolue(self):
        """Une cellule dont l'entite n'est pas resolue sur la cible : le dry-run ECHOUCE."""
        self.write_registry([
            self.registre_sain(),
            (self.ABSENTE_TRAD, "Title", {"en": "B en"}),
        ])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("MISSING_ENTITY_OR_FIELD: 1", out)
        self.assertIn("1 cellule(s) sans entite/champ resolu sur la cible", out)
        self.assertIn("VERDICT: ECHEC (conflits ou cibles manquantes a arbitrer)", out)
        # Une cible manquante n'est PAS une ecriture : rien n'est dimensionne.
        self.assertIn("DRY-RUN: 0 ecriture(s)", out)

    def test_l_apply_refuse_la_cellule_sans_entite_resolue(self):
        """Meme manque, a l'apply : le refus precede toute ecriture."""
        self.write_registry([
            self.registre_sain(),
            (self.ABSENTE_TRAD, "Title", {"en": "B en"}),
        ])
        rc, out = self.run_main(["--apply", "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS d'appliquer: conflits ou cibles manquantes non arbitres.", out)
        # Le refus vient de la cible manquante, pas d'un forgot de sauvegarde.
        self.assertNotIn("--apply exige --backup-dir", out)
        # Le refus PRECEDE toute ecriture : le writer n'a pas ete appele.
        self.assertEqual(self.writer_calls, [], "le writer a ete appele avant le refus")

    # -- FR_MISSING ----------------------------------------------------------------
    def test_le_dry_run_refuse_la_base_fr_sans_valeur_sur_la_cible(self):
        """Une base fr que la cible ne porte pas : le dry-run ECHOUCE."""
        self.write_registry([
            self.registre_sain(),
            (self.ABSENTE_FR, "Title", {"fr": "Base C du registre"}),
        ])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("FR_MISSING: 1", out)
        self.assertIn("1 cellule(s) de base fr SANS valeur sur la cible", out)
        self.assertIn("VERDICT: ECHEC (conflits ou cibles manquantes a arbitrer)", out)

    def test_l_apply_refuse_la_base_fr_sans_valeur_sur_la_cible(self):
        """Meme base fr absente, a l'apply : le refus precede toute ecriture."""
        self.write_registry([
            self.registre_sain(),
            (self.ABSENTE_FR, "Title", {"fr": "Base C du registre"}),
        ])
        rc, out = self.run_main(["--apply", "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS d'appliquer: conflits ou cibles manquantes non arbitres.", out)
        self.assertNotIn("--apply exige --backup-dir", out)
        # Le refus PRECEDE toute ecriture : le writer n'a pas ete appele.
        self.assertEqual(self.writer_calls, [], "le writer a ete appele avant le refus")

    # -- les deux a la fois ---------------------------------------------------------
    def test_une_cellule_absente_des_deux_cotes_signale_les_deux_manques(self):
        """Une entite absente de la cible, avec une base fr ET une traduction.

        Les deux gardes sont alors mesurees sur la meme cellule : l'entite n'existe
        pas sur la cible, donc ni sa base ni sa traduction n'ont de support.
        """
        self.write_registry([
            self.registre_sain(),
            (self.ABSENTE_LES_DEUX, "Title", {"fr": "Base D du registre", "en": "D en"}),
        ])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("MISSING_ENTITY_OR_FIELD: 1", out)
        self.assertIn("FR_MISSING: 1", out)
        self.assertIn("1 cellule(s) sans entite/champ resolu sur la cible", out)
        self.assertIn("1 cellule(s) de base fr SANS valeur sur la cible", out)
        self.assertIn("VERDICT: ECHEC (conflits ou cibles manquantes a arbitrer)", out)

    # -- §5 : la base fr hors perimetre, signalee PAR TRADUCTION --------------------
    def test_la_base_fr_non_nommee_est_signalee_par_traduction(self):
        """§5 : une LIGNE PAR traduction nommee dont la base fr n'est pas nommee.

        Le compte global (« N base(s) fr HORS perimetre ») ne dit pas QUELLE base n'a
        pas ete comparee. L'operateur qui nomme sept traductions sans leur francais
        doit lire, pour chacune, que sa base n'a pas ete comparee — c'est la
        comparaison qui garantit que la traduction traduisait le texte servi.
        """
        self.write_registry([(self.SAIN, "Title", {"fr": "Base A", "en": "A en"})])
        # Hors perimetre : toutes les bases fr sont comparees, rien a signaler.
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out[-900:])
        self.assertNotIn("base fr hors perimetre, non comparee", out)
        # Traduction nommee SANS sa base : une ligne, qui la nomme.
        rc, out = self.run_main(["--only-cell", f"{self.SAIN}:Title:en"])
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("base fr hors perimetre, non comparee : AAAAAAAA… Title [en]", out)
        # La base nommee en plus : plus rien a signaler.
        rc, out = self.run_main(["--only-cell", f"{self.SAIN}:Title:en",
                                 "--only-cell", f"{self.SAIN}:Title:fr"])
        self.assertEqual(rc, 0, out[-900:])
        self.assertNotIn("base fr hors perimetre, non comparee", out)
        # DEUX traductions nommees SANS leur base : une ligne CHACUNE (contre-revue
        # po-2024 c.7254313361, reserve A). Un cas a une seule cellule ne distingue
        # pas « une ligne par traduction » de « une ligne, la premiere » : sans ce
        # second nom, la mutation N65 (la ligne §5 n'est imprimee que pour la
        # premiere traduction) ne rougirait pas.
        self.write_registry([(self.SAIN, "Title", {"fr": "Base A", "en": "A en", "ru": "A ru"})])
        rc, out = self.run_main(["--only-cell", f"{self.SAIN}:Title:en",
                                 "--only-cell", f"{self.SAIN}:Title:ru"])
        self.assertEqual(rc, 0, out[-900:])
        self.assertEqual(out.count("base fr hors perimetre, non comparee"), 2, out[-900:])
        self.assertIn("base fr hors perimetre, non comparee : AAAAAAAA… Title [en]", out)
        self.assertIn("base fr hors perimetre, non comparee : AAAAAAAA… Title [ru]", out)


class BaseFrNulle(GardesCiblesManquantes):
    """P24-76 (#2181 c.7324720212) : une base fr NULL n'est pas une base VIDE.

    Le lecteur de la cible rend une valeur SQL NULL comme "" (`row["val"] or ""`) :
    `compute_fr_actions` la comparait donc comme une chaine vide et la classait
    FR_DRIFT, contre sa propre docstring (« les deux non vides »). Depuis #2453 le
    chemin FR_UPDATE refuse une base NULL (`la base fr est NULL (le dry-run l'a lue
    comme vide) - ROLLBACK`) : le dry-run promettait une reecriture que l'apply
    refusait. Le dry-run la refuse desormais, avec CE motif.

    Une chaine VIDE n'est pas ce cas : l'apply l'ecrit (la comparaison ordinale passe),
    et le third cas le pin — une garde qui refuserait les deux rougirait ici.

    Meme cible synthetique que `GardesCiblesManquantes` (hors ligne, writer remplace
    par un capteur qui memorise ses appels), plus deux rangees dim-0 : une NULL, une
    vide.
    """

    NULLE = "EEEEEEEE-0000-0000-0000-0000000000EE"
    VIDE = "FFFFFFFF-0000-0000-0000-0000000000FF"

    class TargetLog(GardesCiblesManquantes.TargetLog):
        def rows(self):
            return super().rows() + [
                {"app": 33, "entity_guid": BaseFrNulle.NULLE, "entity_id": 15002,
                 "field": "Title", "dimension_id": None, "vid": 701, "val": None},
                {"app": 33, "entity_guid": BaseFrNulle.VIDE, "entity_id": 15003,
                 "field": "Title", "dimension_id": None, "vid": 702, "val": ""},
            ]

    def test_le_dry_run_refuse_la_base_fr_nulle_avec_le_motif_de_l_apply(self):
        self.write_registry([
            self.registre_sain(),
            (self.NULLE, "Title", {"fr": "Base E du registre"}),
        ])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("FR_NULL: 1", out)
        # Le motif est celui de l'apply, mot pour mot — pas une paraphrase.
        self.assertIn(self.mod.FR_NULL_REASON, out)
        self.assertIn("1 base(s) fr NULL en base", out)
        self.assertIn("VERDICT: ECHEC (1 base(s) fr NULL", out)
        # Aucune reecriture n'est promise : c'est le defaut que le grain corrige.
        self.assertIn("DRY-RUN: 0 ecriture(s)", out)
        self.assertIn("+ 0 REECRITURE(S) de base fr", out)
        self.assertNotIn("FR_DRIFT: 1", out)

    def test_l_apply_refuse_la_base_fr_nulle(self):
        self.write_registry([
            self.registre_sain(),
            (self.NULLE, "Title", {"fr": "Base E du registre"}),
        ])
        rc, out = self.run_main(["--apply", "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS d'appliquer: base(s) fr NULL en base", out)
        self.assertIn(self.mod.FR_NULL_REASON, out)
        # Le refus precede toute ecriture : le writer n'a pas ete appele.
        self.assertEqual(self.writer_calls, [], "le writer a ete appele avant le refus")

    def test_une_base_fr_vide_reste_une_reecriture(self):
        """Controle inverse : VIDE (chaine de longueur 0) n'est PAS NULL."""
        self.write_registry([
            self.registre_sain(),
            (self.VIDE, "Title", {"fr": "Base F du registre"}),
        ])
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("FR_DRIFT: 1", out)
        self.assertNotIn("FR_NULL", out)
        self.assertIn("+ 1 REECRITURE(S) de base fr", out)


class BaseFrNulleDernierGagnant(BaseFrNulle):
    """Increment po-2023 sur P24-76 (#2538) : les deux clauses que les mutants de la
    revue ai-01 (c.7457725818) ont traversees, et le nom des bases refusees au rapport.

    **V2 — « le dernier gagnant n'efface plus un NULL anterieur ».** L'ECRIVAIN epingle
    sa rangee par `ORDER BY v.ValueId DESC` (`FR_UPDATE` comme `FR_FORCE`) : c'est la
    rangee du ValueId MAX qui est la base, pas la premiere rencontree. Le LECTEUR suit
    le meme ordre (tri `vid`, dernier-gagnant). Les deux doivent donc dire la meme chose
    d'une meme cle : un NULL d'une rangee ANTERIEURE, recouvert par un gagnant non NULL,
    n'est PAS la base. Le classer `FR_NULL` ferait refuser au dry-run une reecriture que
    l'apply accomplit — le defaut de P24-76, en miroir. Le mutant qui retire
    `null_base.discard` traversait #2537 ; le premier cas le tue.

    **V6 — « FR_NULL_REASON paraphrase ».** Les tests de #2537 comparent la sortie du
    dry-run a la CONSTANTE ; le texte que leve l'ECRIVAIN (source PowerShell) est un
    litteral distinct. Une paraphrase de l'une sans l'autre laissait le dry-run
    annoncer un motif que l'apply ne dirait pas. Le troisieme cas compare les deux
    textes **observes** : le motif que le dry-run **imprime** (releve dans sa sortie)
    et le litteral que l'ecrivain **leve** — sans passer par la constante, qu'une
    paraphrase rendrait fausse des deux cotes.

    **Rapport.** `null_base_refused` nomme les bases refusees, avec `len_base` a `null`
    et JAMAIS `0` : une longueur nulle est celle d'une chaine VIDE — le rapport
    ferait revivre la confusion que le grain vient de separer.

    Meme cible synthetique que `BaseFrNulle`, plus deux cles portees par DEUX rangees
    dim-0 (une NULL puis une valeur, l'une inversee) — le lecteur les recoit dans
    l'ordre du tri, le dernier est le gagnant.
    """

    ANTERIEUR_NULL = "12121212-0000-0000-0000-0000000000A1"
    ANTERIEUR_VALEUR = "23232323-0000-0000-0000-0000000000A2"

    class TargetLog(BaseFrNulle.TargetLog):
        def rows(self):
            return super().rows() + [
                # Le gagnant est la rangee de ValueId MAX : ici la 704, non NULL.
                {"app": 33, "entity_guid": BaseFrNulleDernierGagnant.ANTERIEUR_NULL,
                 "entity_id": 15004, "field": "Title", "dimension_id": None,
                 "vid": 703, "val": None},
                {"app": 33, "entity_guid": BaseFrNulleDernierGagnant.ANTERIEUR_NULL,
                 "entity_id": 15004, "field": "Title", "dimension_id": None,
                 "vid": 704, "val": "Ancienne valeur"},
                # Ici le gagnant est la 706, NULL : elle est la base, malgre la 705.
                {"app": 33, "entity_guid": BaseFrNulleDernierGagnant.ANTERIEUR_VALEUR,
                 "entity_id": 15005, "field": "Title", "dimension_id": None,
                 "vid": 705, "val": "Ancienne valeur"},
                {"app": 33, "entity_guid": BaseFrNulleDernierGagnant.ANTERIEUR_VALEUR,
                 "entity_id": 15005, "field": "Title", "dimension_id": None,
                 "vid": 706, "val": None},
            ]

    def test_un_null_anterieur_recouvert_par_un_gagnant_non_nul_est_une_reecriture(self):
        """V2 : le gagnant vaut « Ancienne valeur » — la base n'est PAS NULL.

        La base lue fait 15 caracteres : c'est la valeur du gagnant, pas la chaine vide
        que le repli `row["val"] or ""` produirait pour un NULL.
        """
        self.write_registry([
            self.registre_sain(),
            (self.ANTERIEUR_NULL, "Title", {"fr": "Base du registre"}),
        ])
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("FR_DRIFT: 1", out)
        self.assertNotIn("FR_NULL", out)
        self.assertIn("+ 1 REECRITURE(S) de base fr", out)
        self.assertIn("base=15c", out)

    def test_un_gagnant_nul_est_refuse_malgre_une_valeur_anterieure(self):
        """Controle inverse : le gagnant est NULL — c'est LUI la base, refus ecrite."""
        self.write_registry([
            self.registre_sain(),
            (self.ANTERIEUR_VALEUR, "Title", {"fr": "Base du registre"}),
        ])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("FR_NULL: 1", out)
        self.assertIn(self.mod.FR_NULL_REASON, out)
        self.assertIn("DRY-RUN: 0 ecriture(s)", out)
        self.assertIn("+ 0 REECRITURE(S) de base fr", out)

    def test_le_motif_que_leve_l_ecrivain_est_celui_du_dry_run(self):
        """V6 : le motif que le dry-run IMPRIME est celui que l'ecrivain LEVE.

        Comparaison des deux textes **observes** — le motif imprime par le dry-run,
        releve dans sa sortie, et le litteral que l'ecrivain leve dans son `throw` —
        et **non** la constante `FR_NULL_REASON` : comparer a la constante laisserait
        passer une paraphrase du cote du dry-run (mutant N114).

        L'ecrivain leve quatre `throw "FR_UPDATE ..."` (rangee absente, valeur changee,
        base NULL, compte de rangees) : c'est celui de la base NULL qui doit porter le
        motif du dry-run, mot pour mot.
        """
        motifs = re.findall(r'throw "FR_UPDATE \$guid\.\$field : ([^"]+)"', self.mod.WRITER_PS)
        nul = [m for m in motifs if "NULL" in m]
        self.assertEqual(len(nul), 1, "UN throw FR_UPDATE porte le motif de la base NULL")
        motif_ecrivain = nul[0]

        # Le dry-run, joue : son motif imprime (texte observe, pas la constante).
        self.write_registry([
            self.registre_sain(),
            (self.NULLE, "Title", {"fr": "Base E du registre"}),
        ])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        lignes = [l for l in out.split("\n")
                  if "base(s) fr NULL en base" in l and "refusee(s) : " in l]
        self.assertEqual(len(lignes), 1, out[-900:])
        motif_imprime = lignes[0].split("refusee(s) : ", 1)[-1].strip()
        self.assertEqual(motif_imprime, motif_ecrivain,
                         "le motif que le dry-run imprime n'est pas celui que l'ecrivain leve")

    def test_le_rapport_nomme_les_bases_null_refusees_sans_longueur(self):
        """`null_base_refused` : la cle, `len_base` a `null` — jamais 0 (chaine VIDE)."""
        self.write_registry([
            self.registre_sain(),
            (self.NULLE, "Title", {"fr": "Base E du registre"}),
        ])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        payload = json.loads(self.fr_report.read_text(encoding="utf-8"))
        self.assertIn("null_base_refused", payload)
        self.assertEqual(payload["null_base_refused"],
                         [{"key": f"{self.NULLE}/Title", "len_base": None,
                           "len_registre": len("Base E du registre")}])


class CarteNommeeAppMap(unittest.TestCase):
    """#2421 / P24-67 (arbitrage ai-01 c.7256010935, voie (a)) : la carte d'apps NOMMEE.

    Le cas fondateur est la mesure de web2 (W2-19, c.7251421746) : avec le registre
    de la PR #2428, l'app 48 n'a QU'UNE cellule de base fr, celle que la PR change ;
    G2 — qui reconnait une app cible par son contenu fr — refuse donc avant tout
    rapport de cellule, alors qu'un seul candidat porte son GUID.

    `--app-map APP_REGISTRE:APP_CIBLE` (cumulable) remplace ce departage pour CETTE
    SEULE app. Il ne relache rien : la cible nommee doit etre candidate (G4), partager
    au moins un GUID avec le registre (G4), n'etre egalee par aucun rival sur ce
    compte (G5), et la carte entiere reste injective (G3). La preuve dit « carte
    NOMMEE » avec les GUID communs : un nom verifie ne se lit pas comme une mesure.

    Tout est hors ligne : registre synthetique sur disque, `EXP.run_query` remplace,
    `EXP.read_connection_string` factice, `run_writer` remplace par un capteur qui
    MEMORISE ses appels (et n'ecrit rien). Aucune base, aucun PowerShell.
    """

    FRAG = "FB8362B1-1A0D-4621-8F64-5CCB1D6E2F91"   # l'entite Html de l'app 48 (W2-19)
    FRAG2 = "FB8362B1-0000-0000-0000-0000000000B2"
    AUTRE = "99999999-0000-0000-0000-000000000099"
    A1 = "AAAAAAAA-0000-0000-0000-00000000000A"
    B1 = "BBBBBBBB-0000-0000-0000-00000000000B"

    def setUp(self):
        self.mod = load_tool()
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="carte-nommee-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.registry = self.tmp / "eav-content.csv"
        self.fr_report = self.tmp / "fr-report.json"
        self.map_rows = []      # rangees de la requete de build_app_map
        self.target_rows = []   # rangees du grand SELECT de fetch_target
        self.apps = [{"app": 48, "zone": 3}]
        self.sqls = []
        self.writer_calls = []
        self.mod.run_writer = lambda *a, **k: self.writer_calls.append((a, k)) or 0
        self.dims_map, self.dim_rows = self.dimensions()
        self.write_registry([])

    # -- le banc -------------------------------------------------------------------
    def dimensions(self):
        """({langue: DimensionId} de la zone 3, rangees a servir) — comme la preprod (7..13)."""
        spec = importlib.util.spec_from_file_location(
            "eavexp_appmap", HERE / "458-eav-content-export.py")
        exp = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(exp)
        by_lang, rows = {}, []
        for i, (lang, ext) in enumerate(sorted(exp.DIM_EXTERNAL_KEY.items())):
            if ext == "fr-FR":
                continue
            by_lang[lang] = 7 + i
            rows.append({"id": 7 + i, "ext": ext, "zone": 3})
        return by_lang, rows

    def write_registry(self, rows):
        """Ecrase le registre : une liste de (app_id, guid, champ, {langue: valeur})."""
        header = ("key,app_id,content_type,entity_guid,field,field_type,value_kind,"
                  "fr,en,ru,pt,es,ar,fa,zh")
        with open(self.registry, "w", newline="", encoding="utf-8") as fh:
            fh.write(header + "\r\n")
            for app, guid, field, langs in rows:
                vals = [f"{guid}|{field}", str(app), "Content", guid, field,
                        "String", "editorial"]
                vals += [langs.get(lang, "") for lang in ("fr",) + tuple(self.mod.LANGS)]
                fh.write(",".join('"%s"' % v.replace('"', '""') for v in vals) + "\r\n")

    def trow(self, app, guid, field, fr_value, trans=None, eid=15001, vid=700):
        """Rangees de la cible pour une (app, GUID, champ) : base dim-0 + traductions."""
        rows = [{"app": app, "entity_guid": guid, "entity_id": eid, "field": field,
                 "dimension_id": None, "vid": vid, "val": fr_value}]
        for lang, val in (trans or {}).items():
            vid += 1
            rows.append({"app": app, "entity_guid": guid, "entity_id": eid, "field": field,
                         "dimension_id": self.dims_map[lang], "vid": vid, "val": val})
        return rows

    def query(self, conn, sql):
        self.sqls.append(sql)
        if "HAVING COUNT(DISTINCT e.EntityId) > 1" in sql:
            return []
        if "e.EntityId AS eid" in sql:
            return []
        if "FROM TsDynDataApp" in sql:
            return list(self.apps)
        if "FROM TsDynDataDimension" in sql:
            return list(self.dim_rows)
        if "vd.ValueId IS NULL" in sql and "ct.Name IN" in sql:  # build_app_map
            return list(self.map_rows)
        if "TOP 1 v.ValueId AS vid" in sql:  # preservation du bloc #2181
            return [{"vid": 27942, "val": "Corps servi (plus long)"}]
        if "CONVERT(nvarchar(64), e.EntityGuid) AS g, e.EntityId AS id" in sql:
            return []
        if "ORDER BY app, entity_guid, field, dimension_id, vid" in sql:
            return list(self.target_rows)
        raise AssertionError("SQL inattendu sous cible synthetique:\n" + sql[:200])

    def run_main(self, extra=(), mod=None):
        """(rc, sortie) d'un main() ; un plantage n'est ni un refus (1) ni une reussite (0).

        rc vaut None quand main() leve autre chose que SystemExit, et la sortie porte
        alors « PLANTAGE <type>: <texte> » : le cas qui attendait un refus rougit par
        assertion, en nommant le plantage (cf. issue()).
        """
        mod = mod or self.mod
        mod.EXP.run_query = self.query
        mod.EXP.read_connection_string = lambda p: "Server=synthetic;Database=x"
        argv = ["--config", str(self.tmp / "web.config"), "--registry", str(self.registry),
                "--fr-report", str(self.fr_report)] + list(extra)
        buf, msg, rc = io.StringIO(), "", None
        with contextlib.redirect_stdout(buf):
            try:
                rc = mod.main(argv)
            except SystemExit as exc:  # un REFUS de garde sort de main comme du CLI
                if isinstance(exc.code, int):
                    rc = exc.code
                else:
                    rc, msg = 1, str(exc.code or "")
            except Exception as exc:  # noqa: BLE001 — le banc NOMME le plantage
                rc, msg = None, f"PLANTAGE {type(exc).__name__}: {exc}"
        return rc, buf.getvalue() + (("\n" + msg) if msg else "")

    def carte(self, rows, reg, named=None, mod=None):
        """Issue de `build_app_map` sur des rangees servies, sans passer par main()."""
        return issue(self.map_with, rows, reg, named=named, mod=mod)

    def assert_refus(self, resultat, *fragments):
        """Le resultat est un REFUS dont le message porte chacun des fragments."""
        sortie, charge = resultat
        if sortie != "refus":
            self.fail(f"attendu un REFUS portant {fragments[0]!r}, eu {sortie} : "
                      f"{str(charge)[:400]}")
        for fragment in fragments:
            self.assertIn(fragment, charge)

    def assert_carte(self, resultat):
        """Le resultat est une carte (ni refus, ni plantage) : la renvoie."""
        sortie, charge = resultat
        if sortie != "ok":
            self.fail(f"attendu une carte, eu {sortie} : {str(charge)[:400]}")
        return charge

    @staticmethod
    def reg(*rows):
        """Rangees de registre telles que les rend `read_registry` (dict, app en texte)."""
        return [{"app_id": str(app), "entity_guid": guid, "content_type": "Content",
                 "field": field, "fr": fr}
                for app, guid, field, fr in rows]

    def map_with(self, rows, reg, named=None, mod=None):
        """`build_app_map` sur des rangees servies, sans passer par main().

        `named=None` laisse la carte nommee du module telle quelle (celle que
        `ns_mutant` a posee) ; un dict la remplace.
        """
        mod = mod or self.mod
        mod.EXP.run_query = lambda conn, sql: list(rows)
        if named is not None:
            mod.CURRENT_NAMED_APP_MAP = dict(named)
        return mod.build_app_map("fake-conn", reg)

    def ns_mutant(self, replacements, named=None):
        """Copie mutee du source, carte nommee posee sur SA globale (cf. NsView)."""
        ns = {"__file__": str(TOOL)}
        exec(compile(mutated_source(replacements), str(TOOL), "exec"), ns)  # noqa: S102
        ns["CURRENT_NAMED_APP_MAP"] = dict(named or {})
        return NsView(ns)

    # -- le banc W2-19 : l'app 48 a UNE cellule de base fr --------------------------
    def w219_bench(self):
        """Le registre de la PR #2428 (447 o dans les 8 langues) contre la base servie.

        La base porte encore la version de master : le fr du registre ne concorde plus,
        et l'app 48 n'a qu'une cellule de base fr — c'est la mesure de web2.
        """
        self.apps = [{"app": 48, "zone": 3}]
        self.write_registry([(48, self.FRAG, "Html",
                              {"fr": "Nouveau fragment 447 o",
                               **{lang: f"Nouveau fragment 447 o {lang}"
                                  for lang in self.mod.LANGS}})])
        self.map_rows = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "vieux fragment fr"}]
        self.target_rows = self.trow(48, self.FRAG, "Html", "vieux fragment fr",
                                     {lang: f"vieux fragment {lang}" for lang in self.mod.LANGS})

    def w219_args(self):
        """Les 8 cellules nommees (7 traductions + la base fr) et les 7 --force."""
        extra = []
        for lang in list(self.mod.LANGS) + ["fr"]:
            extra += ["--only-cell", f"{self.FRAG}:Html:{lang}"]
        for lang in self.mod.LANGS:
            extra += ["--force", f"{self.FRAG}:Html:{lang}"]
        return extra

    # -- M1 : sans le levier, rien ne change ---------------------------------------
    def test_sans_le_nom_la_preuve_est_celle_d_avant(self):
        """La preuve et l'evidence d'un run sans levier sont celles d'avant, cle par cle."""
        self.write_registry([(48, self.FRAG, "Html", {"fr": "Base fr", "en": "Base en"})])
        self.map_rows = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "Base fr"}]
        self.target_rows = self.trow(48, self.FRAG, "Html", "Base fr", {"en": "Base en"})
        rc, out = self.run_main(["--only-cell", f"{self.FRAG}:Html:en"])
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("  app 48 -> 48 (fr reconnu 1/1 ; candidats 48:1/1)", out)
        self.assertNotIn("carte NOMMEE", out)
        self.assertNotIn("GUID communs", out)
        ev = json.loads(self.fr_report.read_text(encoding="utf-8"))["app_map"]
        self.assertEqual(set(ev[0]), {"registry_app", "target_app", "matched", "candidats"})

    # -- M2 : le cas app 48, refus mesure puis passage nomme ------------------------
    def test_l_app_48_une_seule_cellule_refuse_sans_le_nom(self):
        """Le controle : le run SANS le nom est le REFUS (G2) que web2 a mesure."""
        self.w219_bench()
        rc, out = self.run_main(self.w219_args())
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("REFUS (G2): app 48", out)
        self.assertIn("aucun contenu fr reconnu chez le candidat vainqueur", out)
        self.assertIn("[{'app': 48, 'cells_fr': 1, 'matched': 0, 'overlap_guids': 1}]", out)
        # Le refus vient AVANT toute preuve de carte : aucun plan, aucun compteur.
        self.assertNotIn("carte d'apps", out)
        self.assertNotIn("DRY-RUN:", out)

    def test_l_app_48_une_seule_cellule_passe_avec_le_nom(self):
        """Le meme run avec `--app-map 48:48` : plan coherent, 7 FORCE, 1 FR_DRIFT."""
        self.w219_bench()
        rc, out = self.run_main(["--app-map", "48:48"] + self.w219_args())
        self.assertEqual(rc, 0, out[-1500:])
        # La preuve NOMMEE dit son nom ET ses GUID communs : elle ne se lit pas comme
        # une mesure de contenu (arbitrage ai-01 c.7256010935).
        self.assertIn("carte NOMMEE --app-map 48:48 ; GUID communs 1/1 ; fr reconnu 0/1", out)
        self.assertIn("  FORCE: 7", out)
        self.assertIn("  FR_DRIFT: 1", out)
        self.assertIn("DRY-RUN: 7 ecriture(s) dimensionnees prevues (0 INSERT + 0 UPDATE + "
                      "7 ECRASEMENT(S) NOMME(S)) + 1 REECRITURE(S) de base fr", out)
        self.assertIn("VERDICT: plan coherent, pret pour --apply", out)
        ev = json.loads(self.fr_report.read_text(encoding="utf-8"))["app_map"]
        self.assertEqual(ev[0]["nommee"], "--app-map 48:48")
        self.assertEqual(ev[0]["guids_communs"], "1/1")
        self.assertEqual(ev[0]["matched"], "0/1")

    def test_l_apply_transmet_la_carte_nommee_au_writer(self):
        """La carte nommee n'est pas qu'un affichage : elle parvient au writer."""
        self.w219_bench()
        rc, out = self.run_main(["--app-map", "48:48"] + self.w219_args()
                                + ["--apply", "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 0, out[-1200:])
        self.assertEqual(len(self.writer_calls), 1, "le writer doit etre appele une fois")
        args, _ = self.writer_calls[0]
        self.assertEqual(args[6], {48: 48}, "la carte NOMMEE doit parvenir au writer")
        self.assertEqual(len(args[1]), 7, "7 ecrasements nommes")
        self.assertEqual(len(args[2]), 1, "1 reecriture de base fr")

    def test_le_nom_ne_survit_pas_a_un_run_sans_levier(self):
        """Deux main() dans le meme module : la carte nommee ne fuit pas au second run.

        C'est le prix de la globale CURRENT_NAMED_APP_MAP (le fichier porte deja
        CURRENT_PLAN ainsi). Un run sans levier doit refuser exactement comme avant.
        """
        self.w219_bench()
        rc1, out1 = self.run_main(["--app-map", "48:48"] + self.w219_args())
        self.assertEqual(rc1, 0, out1[-900:])
        rc2, out2 = self.run_main(self.w219_args())
        self.assertEqual(rc2, 1, out2[-900:])
        self.assertIn("REFUS (G2)", out2)

    def test_mutation_le_nom_survit_au_run_suivant(self):
        """Mutant de la vie de la globale : posee seulement si le levier a servi."""
        mod = self.ns_mutant([
            ("    CURRENT_NAMED_APP_MAP = named_app_map",
             "    if named_app_map:\n        CURRENT_NAMED_APP_MAP = named_app_map")])
        self.w219_bench()
        rc1, _ = self.run_main(["--app-map", "48:48"] + self.w219_args(), mod=mod)
        rc2, out2 = self.run_main(self.w219_args(), mod=mod)
        self.assertEqual(rc1, 0)
        self.assertEqual(rc2, 0, "sous le mutant, la carte du run precedent survit")
        self.assertNotIn("REFUS (G2)", out2)

    # -- M3 : G4, nommer ne cree pas une identite ----------------------------------
    def test_g4_l_app_nommee_doit_etre_candidate(self):
        reg = self.reg((48, self.FRAG, "Html", "447 o nouveau"))
        rows = [{"app": 44, "g": self.AUTRE, "f": "Html", "val": "x"}]
        self.assert_refus(self.carte(rows, reg, named={48: 48}),
                          "REFUS (G4): app 48", "app cible nommee 48", "n'est pas candidate",
                          "candidats [44]")

    def test_g4_aucun_guid_commun_refuse(self):
        """Un candidat qui ne partage AUCUN GUID du registre : le nom ne le cree pas."""
        reg = self.reg((48, self.FRAG, "Html", "447 o nouveau"))
        rows = [{"app": 48, "g": self.AUTRE, "f": "Html", "val": "x"}]
        self.assert_refus(self.carte(rows, reg, named={48: 48}), "REFUS (G4): app 48",
                          "sans aucun GUID commun avec l'app du registre (1 GUID(s) cote registre)")
        # CONTROLE INVERSE : le meme candidat portant le GUID du registre passe.
        good = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "x"}]
        self.assertEqual(self.assert_carte(self.carte(good, reg, named={48: 48}))["map"],
                         {48: 48})

    def test_mutation_g4_sans_guid_commun_passe(self):
        """Jumeau en suite de N77 : le refus « aucun GUID commun » retire, la carte se fait.

        L'aiguille nomme le SECOND refus G4 (celui de l'intersection) : le premier,
        « n'est pas candidate », partage son prefixe, et la batterie les mute a part
        (N67 et N77) pour que chacun ait son propre rouge.
        """
        mod = self.ns_mutant([(
            'raise SystemExit(f"REFUS (G4): app {a} — app cible nommee {tgt} sans',
            'print(f"REFUS (G4): app {a} — app cible nommee {tgt} sans')], named={48: 48})
        reg = self.reg((48, self.FRAG, "Html", "447 o nouveau"))
        rows = [{"app": 48, "g": self.AUTRE, "f": "Html", "val": "x"}]
        # sans G4 : PAS de refus — le defaut passe en silence
        out = self.assert_carte(self.carte(rows, reg, mod=mod))
        self.assertEqual(out["map"], {48: 48})

    def test_mutation_les_guids_communs_sont_l_overlap(self):
        """Mutant de la MESURE : compter les GUIDs portes au lieu de l'intersection.

        C'est ce que G4 refuse : une app qui porte des GUIDs de la cible sans partager
        ceux de l'app du registre n'a AUCUN GUID commun, et le nom ne l'etablit pas.
        """
        mod = self.ns_mutant([('len(({g for g, _ in by_cand.get(cand, {})}\n'
                               '                             | {g for g, _ in fr_cand.get(cand, {})}) & d["guids"])',
                               'len({g for g, _ in by_cand.get(cand, {})}\n'
                               '                             | {g for g, _ in fr_cand.get(cand, {})})')],
                             named={48: 48})
        reg = self.reg((48, self.FRAG, "Html", "447 o nouveau"))
        rows = [{"app": 48, "g": self.AUTRE, "f": "Html", "val": "x"}]
        out = self.assert_carte(self.carte(rows, reg, mod=mod))
        self.assertEqual(out["map"], {48: 48})

    # -- M4 : G5, nommer ne departage pas une egalite ------------------------------
    def test_g5_une_egalite_de_guids_communs_refuse_le_nom(self):
        reg = self.reg((48, self.FRAG, "Html", "447 o nouveau"))
        rows = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "vieux"}]
        self.assert_refus(self.carte(rows, reg, named={48: 48}), "REFUS (G5): app 48",
                          "carte nommee sans marge", "autant qu'un autre candidat [49]")

    def test_g5_une_marge_reelle_passe(self):
        """Controle inverse de G5 : une app qui partage DEUX GUIDs contre un seul."""
        reg = self.reg((48, self.FRAG, "Html", "nouveau"),
                       (48, self.FRAG2, "Html", "nouveau 2"))
        rows = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 48, "g": self.FRAG2, "f": "Html", "val": "vieux 2"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "vieux"}]
        out = self.assert_carte(self.carte(rows, reg, named={48: 48}))
        self.assertEqual(out["map"], {48: 48})
        self.assertEqual(out["evidence"][0]["guids_communs"], "2/2")

    def test_mutation_g5_egalite_passe(self):
        """Jumeau en suite de N68 : G5 retiree, l'egalite passe en silence."""
        mod = self.ns_mutant([('raise SystemExit(f"REFUS (G5)', 'print(f"REFUS (G5)')],
                             named={48: 48})
        reg = self.reg((48, self.FRAG, "Html", "447 o nouveau"))
        rows = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "vieux"}]
        out = self.assert_carte(self.carte(rows, reg, mod=mod))  # sans G5 : PAS de refus
        self.assertEqual(out["map"], {48: 48})

    def test_mutation_g5_ne_voit_que_le_depassement(self):
        """Jumeau en suite de N81 : `>=` devient `>` — l'egalite n'est plus une egalite.

        Le spec dit « si un autre candidat a AUTANT de GUID communs » : un rival qui
        en partage exactement autant est une egalite, pas un depassement.
        """
        mod = self.ns_mutant([('if s["app"] != tgt and common[s["app"]] >= common[tgt])',
                               'if s["app"] != tgt and common[s["app"]] > common[tgt])')],
                             named={48: 48})
        reg = self.reg((48, self.FRAG, "Html", "447 o nouveau"))
        rows = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "vieux"}]
        out = self.assert_carte(self.carte(rows, reg, mod=mod))  # l'egalite passe
        self.assertEqual(out["map"], {48: 48})

    # -- P24-68 : G5 dit « autant » ou « plus » ; G6 ; et le nom ne relache pas G2 --
    def test_p24_68_g5_un_rival_strictement_plus_fort_est_nomme(self):
        """Le nom designe l'app la plus PAUVRE en GUID communs : G5 refuse, en disant PLUS.

        Controle inverse de l'egalite (ci-dessus) : le rival partage strictement plus
        de GUIDs. Un message qui dirait « autant » enverrait chercher une egalite
        qui n'existe pas.
        """
        reg = self.reg((48, self.FRAG, "Html", "nouveau"), (48, self.FRAG2, "Html", "nouveau 2"))
        rows = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 49, "g": self.FRAG2, "f": "Html", "val": "vieux 2"}]
        self.assert_refus(self.carte(rows, reg, named={48: 48}), "REFUS (G5): app 48",
                          "carte nommee sans marge", "PLUS qu'un autre candidat",
                          "49 : 2", "ne rattrape pas un rival plus fort")

    def test_p24_68_g5_egalite_le_message_dit_autant_et_jamais_plus(self):
        """Le temoin de forme : a egalite, le message dit AUTANT et pas PLUS."""
        reg = self.reg((48, self.FRAG, "Html", "447 o nouveau"))
        rows = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "vieux"}]
        _, msg = self.carte(rows, reg, named={48: 48})
        self.assertIn("autant qu'un autre candidat", msg)
        self.assertNotIn("PLUS qu'un autre candidat", msg)

    def test_p24_68_mutation_g5_le_message_ne_dit_plus_qu_autant(self):
        """Jumeau en suite de N82 : « PLUS » remplace par « autant » — le cas rouge."""
        mod = self.ns_mutant([('PLUS qu\'un autre candidat', 'autant qu\'un autre candidat')],
                             named={48: 48})
        reg = self.reg((48, self.FRAG, "Html", "nouveau"), (48, self.FRAG2, "Html", "nouveau 2"))
        rows = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 49, "g": self.FRAG2, "f": "Html", "val": "vieux 2"}]
        sortie, msg = self.carte(rows, reg, mod=mod)
        self.assertEqual(sortie, "refus", msg)  # G5 parle toujours : c est son MOT qui ment
        self.assertNotIn("PLUS qu'un autre candidat", msg)
        self.assertIn("autant qu'un autre candidat", msg)

    def test_p24_68_g6_un_nom_qui_contredit_un_vainqueur_accepte_est_refuse(self):
        """G6 : G2 aurait accepte l'app 50 (fr reconnu 1/2, avec marge) ; on nomme 49.

        Le nom passe G4 (candidate, 2 GUIDs communs) et G5 (le rival n en partage
        qu un) : sans G6, il designait la copie demo — celle que le contenu designe
        deja, sans ambiguite. Les deux apps sont nommees.
        """
        reg = self.reg((48, self.FRAG, "Html", "nouveau"), (48, self.FRAG2, "Html", "nouveau 2"))
        # Le rival ne porte qu UN des deux GUIDs : c est ce qui laisse le nom passer
        # G5 (2 communs contre 1) — avec deux, G5 parlerait avant G6.
        rows = [{"app": 50, "g": self.FRAG, "f": "Html", "val": "nouveau"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 49, "g": self.FRAG2, "f": "Html", "val": "vieux 2"}]
        self.assert_refus(self.carte(rows, reg, named={48: 49}), "REFUS (G6): app 48",
                          "le nom contredit le departage par le contenu",
                          "l'app cible nommee 49", "l'app cible 50",
                          "fr reconnu 1/2, avec marge")

    def test_p24_68_g6_le_nom_identique_au_vainqueur_passe(self):
        """Controle inverse de G6 : nommer l'app que G2 reconnait n'est pas une contradiction."""
        reg = self.reg((48, self.FRAG, "Html", "nouveau"), (48, self.FRAG2, "Html", "nouveau 2"))
        rows = [{"app": 50, "g": self.FRAG, "f": "Html", "val": "nouveau"},
                {"app": 50, "g": self.FRAG2, "f": "Html", "val": "nouveau 2"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "vieux"}]
        out = self.assert_carte(self.carte(rows, reg, named={48: 50}))
        self.assertEqual(out["map"], {48: 50})

    def test_p24_68_g6_se_tait_devant_un_vainqueur_sans_marge(self):
        """Pas de departage a contredire : G2 aurait refuse (egalite 1 contre 1).

        Le nom 49 a deux GUIDs communs contre un pour le vainqueur de tri : G5 ne
        parle pas, et G6 non plus — il ne compare que des vainqueurs que G2 aurait
        ACCEPTES. Ici 49 et 50 reconnaissent chacune une cellule (1 contre 1) : G2
        aurait refuse, il n y a pas de departage a contredire. Le nom passe.
        """
        # Deux GUIDs au registre, un seul avec fr ; l AUTRE est absent du registre.
        # 50 : 1 GUID commun, 1 fr reconnu, 3 GUIDs portes ; 49 : 2 communs, 1 fr
        # reconnu, 2 portes. Tri : 50 devant (meme fr reconnu, plus d overlap),
        # mais SANS marge (1 contre 1) : G2 aurait refuse.
        reg = self.reg((48, self.FRAG, "Html", "nouveau"), (48, self.FRAG2, "Html", ""))
        rows = [{"app": 50, "g": self.FRAG, "f": "Html", "val": "nouveau"},
                {"app": 50, "g": self.AUTRE, "f": "Html", "val": "hors registre"},
                {"app": 50, "g": self.A1, "f": "Html", "val": "hors registre"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "nouveau"},
                {"app": 49, "g": self.FRAG2, "f": "Html", "val": "sans fr au registre"}]
        out = self.assert_carte(self.carte(rows, reg, named={48: 49}))
        self.assertEqual(out["map"], {48: 49})

    def test_p24_68_mutation_g6_neutralisee_le_nom_contredisant_passe(self):
        """Jumeau en suite de N83 : G6 retiree, le nom contraire a la mesure se fait."""
        mod = self.ns_mutant([('raise SystemExit(f"REFUS (G6)', 'print(f"REFUS (G6)')],
                             named={48: 49})
        reg = self.reg((48, self.FRAG, "Html", "nouveau"), (48, self.FRAG2, "Html", "nouveau 2"))
        rows = [{"app": 50, "g": self.FRAG, "f": "Html", "val": "nouveau"},
                {"app": 49, "g": self.FRAG, "f": "Html", "val": "vieux"},
                {"app": 49, "g": self.FRAG2, "f": "Html", "val": "vieux 2"}]
        out = self.assert_carte(self.carte(rows, reg, mod=mod))  # sans G6 : PAS de refus
        self.assertEqual(out["map"], {48: 49})

    def p24_68_bench_m_scope(self):
        """Deux apps au registre : la 48 du banc W2-19, et la 33 sans marge (35 l'egale)."""
        self.apps = [{"app": 33, "zone": 3}, {"app": 48, "zone": 3}]
        self.write_registry([(33, self.A1, "Title", {"fr": "Titre fr"}),
                             (48, self.FRAG, "Html",
                              {"fr": "Nouveau fragment 447 o",
                               **{lang: f"Nouveau fragment 447 o {lang}"
                                  for lang in self.mod.LANGS}})])
        self.map_rows = [{"app": 33, "g": self.A1, "f": "Title", "val": "Titre fr"},
                         {"app": 35, "g": self.A1, "f": "Title", "val": "Titre fr"},
                         {"app": 48, "g": self.FRAG, "f": "Html", "val": "vieux fragment fr"}]

    def test_p24_68_m_scope_avec_un_nom_une_autre_app_sans_marge_reste_refusee(self):
        """M-SCOPE : `--app-map 48:48` ne relache G2 que pour la seule app 48.

        Mutant d'ai-01 sur #2433 (c.7262099552) : G2 neutralisee pour TOUTES les
        apps des qu'un `--app-map` est donne. Ici l'app 33 n'est pas nommee, et son
        egalite (33 contre 35) doit toujours refuser.
        """
        self.p24_68_bench_m_scope()
        rc, out = self.run_main(["--app-map", "48:48"])
        self.assertIn("REFUS (G2): app 33", out)
        self.assertNotIn("REFUS (G2): app 48", out)
        self.assertEqual(rc, 1, out[-600:])

    def test_p24_68_m_scope_le_temoin_l_app_48_passe_seule(self):
        """Controle inverse : la meme base, la 33 EN RETIRE du registre — plus aucun refus G2."""
        self.p24_68_bench_m_scope()
        self.write_registry([(48, self.FRAG, "Html", {"fr": "Nouveau fragment 447 o"})])
        self.target_rows = self.trow(48, self.FRAG, "Html", "vieux fragment fr")
        rc, out = self.run_main(["--app-map", "48:48"])
        self.assertNotIn("REFUS", out)
        self.assertIn("carte NOMMEE --app-map 48:48", out)
        self.assertIn("VERDICT: plan coherent, pret pour --apply", out)
        self.assertEqual(rc, 0, out[-900:])

    def test_p24_68_mutation_m_scope_g2_neutralisee_des_qu_un_nom_est_donne(self):
        """Jumeau en suite de N84 : les deux motifs de G2 ferment sous `not named_map`."""
        self.p24_68_bench_m_scope()
        mod = self.ns_mutant([('if win["matched"] == 0:', 'if win["matched"] == 0 and not named_map:'),
                              ('if len(scored) > 1 and scored[1]["matched"] >= win["matched"]:',
                               'if len(scored) > 1 and scored[1]["matched"] >= win["matched"] '
                               'and not named_map:')])
        rc, out = self.run_main(["--app-map", "48:48"], mod=mod)
        # Sans la garde : l'egalite de la 33 (33 contre 35) est tranchee en silence.
        self.assertNotIn("REFUS (G2): app 33", out)
        self.assertIn("app 33 -> 33 (fr reconnu 1/1 ; candidats 33:1/1, 35:1/1", out)

    # -- M5 : G3 reste, nommee ou non ----------------------------------------------
    def g3_rows(self):
        """Deux apps du registre partageant A1 ; la cible app 33 porte A1 ET B1."""
        return [{"app": 33, "g": self.A1, "f": "Title", "val": "Titre fr"},
                {"app": 33, "g": self.B1, "f": "Title", "val": "demo value"},
                {"app": 35, "g": self.B1, "f": "Title", "val": "Titre fr 2"}]

    def g3_reg(self):
        return self.reg((33, self.A1, "Title", "Titre fr"),
                        (35, self.A1, "Title", "Titre fr"),
                        (35, self.B1, "Title", "Titre fr 2"))

    def test_g3_une_carte_nommee_non_injective_refuse(self):
        """Nommer l'app 35 vers l'app 33 rend la carte non injective : G3 refuse.

        Sans le nom, l'app 35 serait departagee par le contenu (egalite 1 contre 1 :
        REFUS G2) — c'est pourquoi le nom est le seul chemin vers ce cas, et G3 le
        dernier mot.
        """
        self.assert_refus(self.carte(self.g3_rows(), self.g3_reg(), named={35: 33}),
                          "REFUS (G3): carte non injective", "apps 33 et 35")

    def test_mutation_g3_la_carte_nommee_non_injective_passe(self):
        """Jumeau en suite de N69 : G3 retiree, la carte non injective se fait."""
        mod = self.ns_mutant([('raise SystemExit(f"REFUS (G3)', 'print(f"REFUS (G3)')],
                             named={35: 33})
        out = self.assert_carte(self.carte(self.g3_rows(), self.g3_reg(), mod=mod))
        self.assertEqual(sorted(out["map"].values()), [33, 33])

    def test_deux_apps_nommees_vers_deux_cibles_restent_injectives(self):
        """Cumulable et injective : deux noms distincts, deux cibles distinctes."""
        reg = self.reg((33, self.A1, "Title", "Titre fr"),
                       (35, self.B1, "Title", "Titre fr 2"))
        rows = [{"app": 33, "g": self.A1, "f": "Title", "val": "Titre fr"},
                {"app": 35, "g": self.B1, "f": "Title", "val": "Titre fr 2"}]
        out = self.assert_carte(self.carte(rows, reg, named={33: 33, 35: 35}))
        self.assertEqual(out["map"], {33: 33, 35: 35})
        self.assertEqual([e["guids_communs"] for e in out["evidence"]], ["1/1", "1/1"])

    # -- la forme du nom, et les contresens de portee ------------------------------
    def test_parse_app_map_formes(self):
        """Deux AppId entiers, ni zero de tete, ni signe, ni espace, ni troisieme membre."""
        parse = self.mod.parse_app_map
        self.assertEqual(issue(parse, "48:48"), ("ok", (48, 48)))
        self.assertEqual(issue(parse, "0:0"), ("ok", (0, 0)))
        for bad in ("48", "48:", ":48", "a:48", "48:4a", "-1:48", "48:-1",
                    "048:48", "48:048", "48:5:6", " 48:48", "48:48 ", "48 : 48"):
            self.assertEqual(issue(parse, bad), ("ok", None), bad)

    def test_mutation_la_forme_accepte_un_zero_de_tete(self):
        """Jumeau en suite de N79 : l'expression rationnelle large accepte « 048 »."""
        mod = self.ns_mutant([(
            'APP_MAP_ID_RE = re.compile(r"^(?:0|[1-9][0-9]*)$")',
            'APP_MAP_ID_RE = re.compile(r"[0-9]+")')])
        self.assertEqual(issue(mod.parse_app_map, "048:48"), ("ok", (48, 48)))
        self.assertEqual(issue(mod.parse_app_map, "48:48 "), ("ok", (48, 48)))

    def test_mutation_la_forme_laisse_passer_un_troisieme_membre(self):
        """Jumeau en suite de N80 : sans le compte de membres, « 48:5:6 » nomme 48 -> 5."""
        mod = self.ns_mutant([(
            "    if len(parts) != 2 or not all(APP_MAP_ID_RE.match(p) for p in parts):",
            "    if not all(APP_MAP_ID_RE.match(p) for p in parts):")])
        self.assertEqual(issue(mod.parse_app_map, "48:5:6"), ("ok", (48, 5)))

    def test_le_nom_mal_forme_est_refuse_avant_toute_lecture(self):
        rc, out = self.run_main(["--app-map", "48"])
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("REFUS: --app-map mal forme ('48')", out)
        self.assertIn("attendu APP_REGISTRE:APP_CIBLE", out)
        self.assertEqual(self.sqls, [], "un nom mal forme ne doit rien lire")

    def test_mutation_le_nom_mal_forme_plante(self):
        """Jumeau en suite de N78 : le refus retire, « 48 » plante au lieu d'etre refuse.

        Il n'y a pas de mutant PROPRE de ce refus — sans lui, `pair` vaut None et le
        deballage leve TypeError. Le banc nomme le plantage (run_main) : le cas rouge
        par assertion, pas par exception.
        """
        mod = self.ns_mutant([("    if pair is None:", "    if False:")])
        rc, out = self.run_main(["--app-map", "48"], mod=mod)
        self.assertIsNone(rc, "sous le mutant main() doit planter, pas rendre un refus")
        self.assertIn("PLANTAGE TypeError", out)
        self.assertEqual(self.sqls, [], "un plantage du nom mal forme ne doit rien lire")

    def test_deux_cibles_pour_une_meme_app_refuse(self):
        rc, out = self.run_main(["--app-map", "48:48", "--app-map", "48:49"])
        self.assertEqual(rc, 1)
        self.assertIn("REFUS: --app-map nomme l'app 48 du registre vers deux cibles "
                      "(48 et 49)", out)
        self.assertEqual(self.sqls, [], "deux noms contradictoires ne doivent rien lire")

    def test_une_app_absente_du_registre_est_refusee(self):
        """Un nom hors registre ne nomme rien : refus APRES lecture du registre, AVANT la base.

        Le banc est COMPLET pour l'app 33 du registre (apps, dimensions, rangees
        servies) : sans le refus, le run irait jusqu'au bout en ignorant le nom —
        c'est le defaut que le cas doit montrer, pas un plantage du banc.
        """
        self.apps = [{"app": 33, "zone": 3}]
        self.write_registry([(33, self.A1, "Title", {"fr": "Base", "en": "Base en"})])
        self.map_rows = [{"app": 33, "g": self.A1, "f": "Title", "val": "Base"}]
        self.target_rows = self.trow(33, self.A1, "Title", "Base", {"en": "Base en"})
        rc, out = self.run_main(["--app-map", "48:48"])
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("REFUS: --app-map nomme une app absente du registre : 48", out)
        self.assertIn("(apps du registre : 33)", out)
        self.assertEqual(self.sqls, [], "un nom hors registre ne doit rien lire de la base")
        # TEMOIN du banc : le meme registre sans le nom va au bout — le refus vient
        # du nom, pas d'un banc incomplet.
        rc_t, out_t = self.run_main()
        self.assertEqual(rc_t, 0, out_t[-900:])

    def test_le_meme_nom_deux_fois_est_admis(self):
        """Nommer deux fois la MEME cible n'est pas une contradiction."""
        self.write_registry([(48, self.FRAG, "Html", {"fr": "Base fr"})])
        self.map_rows = [{"app": 48, "g": self.FRAG, "f": "Html", "val": "Base fr"}]
        self.target_rows = self.trow(48, self.FRAG, "Html", "Base fr")
        rc, out = self.run_main(["--app-map", "48:48", "--app-map", "48:48"])
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("carte NOMMEE --app-map 48:48", out)


# Les cas d'« arbre du depot » n'ont de sens que depuis le depot : la batterie de
# mutations (2181-reinject-mutations.py) rejoue la suite sur une COPIE hors depot, ou
# `repo_root_of` rend None par construction. Ils sautent alors, NOMMES — jamais verts
# a vide — et le refus d'arbre y est tenu par personne : c'est dit dans la batterie.
_OUTIL_HORS_DEPOT = load_tool().repo_root_of(str(TOOL)) is None


class RapportFrHorsRepertoire(unittest.TestCase):
    """P24-70 (#2181) : le rapport FR ne s'ecrit plus dans le repertoire courant.

    Avant : `--fr-report` valait par defaut `fr-drift-report.json`, un chemin RELATIF,
    donc le repertoire courant — ecrit sans condition, avant meme les refus d'apply.
    Un essai lance depuis la racine du depot y laissait un fichier non suivi (0
    occurrence dans .gitignore). La suite passait toujours un `--fr-report` explicite :
    le defaut n'avait jamais ete exercé.

    Banc : celui de `PerimetreBorneOnlyCell` (registre et cible synthetiques, aucune
    base, `run_writer` capteur). Chaque cas part d'un repertoire courant VIDE et le
    relit apres le run.
    """

    BENCH = PerimetreBorneOnlyCell
    NOTE = "NOTE: rapport FR NON ecrit"

    def setUp(self):
        self.b = self.BENCH("run")  # le banc, sans lancer un de ses cas
        self.BENCH.setUp(self.b)
        self.addCleanup(self.b.doCleanups)
        self.mod = self.b.mod
        self.cwd = self.b.tmp / "cwd"
        self.cwd.mkdir()
        self.outside = self.b.tmp / "rapports"
        self.backups = self.b.tmp / "sauvegardes"
        here = pathlib.Path.cwd()
        os.chdir(self.cwd)
        self.addCleanup(os.chdir, here)

    def run_main(self, extra=(), mod=None):
        """Comme le banc, mais SANS `--fr-report` : c'est le defaut qu'on eprouve."""
        m = NsView(mod) if isinstance(mod, dict) else (mod or self.mod)
        m.EXP.run_query = self.b.log
        m.EXP.read_connection_string = lambda p: "Server=synthetic;Database=x"
        argv = ["--config", str(self.b.tmp / "web.config"), "--registry", str(self.b.registry)]
        argv += list(extra)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = m.main(argv)
        return rc, buf.getvalue()

    def cwd_entries(self):
        return sorted(e.name for e in self.cwd.iterdir())

    def rmdir_if_exists(self, path):
        path.unlink(missing_ok=True)

    # -- le defaut, sans dossier

    def test_p24_70_sans_dossier_le_rapport_ne_secrit_pas_dans_le_repertoire_courant(self):
        """Controle qui rougissait avant : le defaut ecrivait ./fr-drift-report.json."""
        rc, out = self.run_main()
        self.assertNotIn("PLANTAGE", out)
        self.assertIn("VERDICT:", out, out[-600:])
        self.assertEqual(self.cwd_entries(), [], "rien dans le repertoire courant")
        self.assertFalse((self.b.tmp / "fr-drift-report.json").exists(), "rien a cote non plus")
        self.assertIn(self.NOTE, out)

    def test_p24_70_sans_dossier_le_verdict_et_le_code_de_sortie_ne_changent_pas(self):
        """La NOTE n'est pas un refus : dry-run avec conflit => rc 1, perimetre coherent => rc 0."""
        rc_c, out_c = self.run_main()                                   # B.es en conflit
        self.assertEqual(rc_c, 1, out_c[-600:])
        self.assertIn("ECHEC (conflits", out_c)
        cell = f"{self.b.BODY['entity_guid']}:Text:en"
        rc_ok, out_ok = self.run_main(["--only-cell", cell, "--include-preserved-2181"])
        self.assertEqual(rc_ok, 0, out_ok[-600:])
        self.assertIn("plan coherent, pret pour --apply", out_ok)
        self.assertEqual(self.cwd_entries(), [])

    # -- un dossier nomme

    def test_p24_70_report_dir_porte_le_rapport_en_dry_run(self):
        rc, out = self.run_main(["--report-dir", str(self.outside)])
        want = self.outside / "fr-drift-report.json"
        self.assertTrue(want.is_file(), out[-600:])
        payload = json.loads(want.read_text(encoding="utf-8"))
        self.assertIn("fr_drift", payload)
        self.assertIn("app_map", payload)
        self.assertNotIn(self.NOTE, out)
        self.assertEqual(self.cwd_entries(), [])

    def test_p24_71_le_rapport_dit_qu_il_decrit_le_plan_et_non_le_resultat(self):
        """Lecture du merger de #2449 (c.7311286113) : en --apply, le rapport s'ecrit AVANT la
        transaction. Il decrit le plan mesure au dry-run — et le dit, pour qu'on ne le lise
        pas comme le compte rendu de l'ecriture. Le fichier d'un apply est celui du dry-run
        qui le precede, cle par cle — et il est DEJA la quand le writer est appele : le
        capteur lit le dossier a l'instant de l'appel, et l'apply part SANS rapport (sinon
        celui du dry-run ferait croire a l'ordre qu'on mesure)."""
        cell = f"{self.b.BODY['entity_guid']}:Text:en"
        args = ["--only-cell", cell, "--include-preserved-2181", "--report-dir", str(self.outside)]
        rc, out = self.run_main(args)
        self.assertEqual(rc, 0, out[-600:])
        want = self.outside / "fr-drift-report.json"
        avant = want.read_text(encoding="utf-8")
        charge = json.loads(avant)
        self.assertIn("nature", charge, list(charge))
        for attendu in ("PLAN mesure au dry-run", "AVANT la transaction", "ne dit pas si elle a ete commise",
                        "COMMIT OK", "ROLLBACK"):
            self.assertIn(attendu, charge["nature"], attendu)
        self.assertEqual(list(charge)[:2], ["nature", "fr_drift"])   # lue en premier

        want.unlink()
        vu, capteur = [], self.mod.run_writer
        def lecteur(*a, **k):
            vu.append((want.exists(), want.read_text(encoding="utf-8") if want.exists() else None))
            return capteur(*a, **k)
        self.mod.run_writer = lecteur
        self.addCleanup(setattr, self.mod, "run_writer", capteur)
        rc, out = self.run_main(args + ["--apply", "--backup-dir", str(self.backups)])
        self.assertEqual(rc, 0, out[-900:])
        self.assertEqual(vu, [(True, avant)],
                         "a l'instant de l'appel du writer, le rapport du plan doit deja etre la")
        self.assertEqual(want.read_text(encoding="utf-8"), avant, "apply : le rapport est le plan")

    def test_p24_70_fr_report_nomme_gagne_sur_report_dir(self):
        want = self.outside / "a-moi.json"
        rc, out = self.run_main(["--report-dir", str(self.b.tmp / "ailleurs"),
                                 "--fr-report", str(want)])
        self.assertTrue(want.is_file(), out[-600:])
        self.assertFalse((self.b.tmp / "ailleurs").exists(),
                         "--report-dir ne cree rien quand --fr-report est donne")

    def test_p24_70_backup_dir_porte_le_rapport_meme_en_dry_run(self):
        rc, out = self.run_main(["--backup-dir", str(self.backups)])
        self.assertTrue((self.backups / "fr-drift-report.json").is_file(), out[-600:])
        self.assertEqual([e.name for e in self.backups.iterdir()], ["fr-drift-report.json"],
                         "en dry-run le dossier de sauvegarde ne porte que le rapport")

    def test_p24_70_report_dir_gagne_sur_backup_dir(self):
        rc, out = self.run_main(["--backup-dir", str(self.backups), "--report-dir", str(self.outside)])
        self.assertTrue((self.outside / "fr-drift-report.json").is_file())
        self.assertFalse((self.backups / "fr-drift-report.json").exists())

    # -- apply : apres les refus, jamais avant

    def test_p24_70_apply_ecrit_le_rapport_dans_backup_dir(self):
        cell = f"{self.b.BODY['entity_guid']}:Text:en"
        rc, out = self.run_main(["--apply", "--backup-dir", str(self.backups), "--only-cell", cell, "--include-preserved-2181"])
        self.assertEqual(rc, 0, out[-900:])
        self.assertEqual(len(self.b.writer_calls), 1, "le writer capteur a ete appele une fois")
        self.assertTrue((self.backups / "fr-drift-report.json").is_file())
        self.assertEqual(self.cwd_entries(), [])

    def test_p24_70_apply_refuse_necrit_le_rapport_nulle_part(self):
        """Conflit non arbitre : avant, le rapport s'ecrivait quand meme (dans le cwd)."""
        rc, out = self.run_main(["--apply", "--backup-dir", str(self.backups),
                                 "--report-dir", str(self.outside)])
        self.assertEqual(rc, 1)
        self.assertIn("REFUS d'appliquer: conflits", out)
        self.assertEqual(self.b.writer_calls, [])
        self.assertFalse((self.backups / "fr-drift-report.json").exists())
        self.assertFalse((self.outside / "fr-drift-report.json").exists(),
                         "le dossier du rapport non plus : le rapport suit les refus")
        self.assertEqual(self.cwd_entries(), [])

    def test_p24_70_apply_refuse_ne_cree_meme_pas_le_dossier_du_rapport(self):
        rc, out = self.run_main(["--apply", "--backup-dir", str(self.backups),
                                 "--report-dir", str(self.outside)])
        self.assertEqual(rc, 1)
        self.assertFalse(self.outside.exists(), "un apply refuse ne cree pas le dossier du rapport")

    # -- l'arbre du depot

    @unittest.skipIf(_OUTIL_HORS_DEPOT, "l'outil n'est pas dans un depot (copie de batterie) : le refus d'arbre est sans objet")
    def test_p24_70_refus_d_un_fr_report_dans_l_arbre_du_depot(self):
        target = HERE / "fr-drift-report.json"           # un chemin du vrai depot, jamais cree
        self.addCleanup(self.rmdir_if_exists, target)
        sortie, charge = issue(self.run_main, ["--fr-report", str(target)])
        self.assertEqual(sortie, "refus", (sortie, charge))
        self.assertIn("REFUS: le rapport FR ne s'ecrit pas dans l'arbre du depot", charge)
        self.assertFalse(target.exists(), "aucun fichier dans l'arbre du depot")
        self.assertEqual(self.cwd_entries(), [])

    @unittest.skipIf(_OUTIL_HORS_DEPOT, "l'outil n'est pas dans un depot (copie de batterie) : le refus d'arbre est sans objet")
    def test_p24_70_refus_d_un_report_dir_dans_l_arbre_du_depot(self):
        target = HERE / "fr-drift-report.json"
        self.addCleanup(self.rmdir_if_exists, target)
        sortie, charge = issue(self.run_main, ["--report-dir", str(HERE)])
        self.assertEqual(sortie, "refus", (sortie, charge))
        self.assertIn("arbre du depot", charge)
        self.assertFalse(target.exists())

    @unittest.skipIf(_OUTIL_HORS_DEPOT, "l'outil n'est pas dans un depot (copie de batterie) : le refus d'arbre est sans objet")
    def test_p24_70_refus_d_un_backup_dir_dans_l_arbre_du_depot(self):
        sortie, charge = issue(self.run_main, ["--backup-dir", str(HERE / "outils-inexistants")])
        self.assertEqual(sortie, "refus", (sortie, charge))
        self.assertFalse((HERE / "outils-inexistants").exists(),
                         "le refus precede la creation du dossier")

    @unittest.skipIf(_OUTIL_HORS_DEPOT, "l'outil n'est pas dans un depot (copie de batterie) : le refus d'arbre est sans objet")
    def test_p24_70_un_chemin_qui_remonte_dans_le_depot_est_vu(self):
        """Un chemin lexicalement hors depot remonte dans sa racine : refuse."""
        root = self.mod.repo_root_of(str(TOOL))
        target = root.parent / "voisin-absent" / ".." / root.name / "fr-drift-report.json"
        sortie, charge = issue(self.mod.resolve_fr_report, str(target), None, None)
        self.assertEqual(sortie, "refus", (sortie, charge))
        self.assertIn("arbre du depot", charge)

    @unittest.skipIf(_OUTIL_HORS_DEPOT, "l'outil n'est pas dans un depot : refus d'arbre sans objet")
    def test_p24_71_mutation_absolute_accepte_le_chemin_qui_revient_dans_le_depot(self):
        root = self.mod.repo_root_of(str(TOOL))
        target = root.parent / "voisin-absent" / ".." / root.name / "fr-drift-report.json"
        mod = NsView(load_source(mutated_source([(
            "target, root = path.resolve(), pathlib.Path(root).resolve()",
            "target, root = path.absolute(), pathlib.Path(root).resolve()") ])))
        sortie, charge = issue(mod.resolve_fr_report, str(target), None, None)
        self.assertEqual(sortie, "ok", (sortie, charge))
        self.assertEqual(charge, target)

    @unittest.skipIf(_OUTIL_HORS_DEPOT, "l'outil n'est pas dans un depot (copie de batterie) : le refus d'arbre est sans objet")
    def test_p24_70_la_racine_est_celle_du_depot_du_tool(self):
        root = self.mod.repo_root_of(str(TOOL))
        self.assertIsNotNone(root)
        self.assertTrue((root / ".git").exists())
        self.assertEqual((root / "tools" / "458-eav-reinject.py").resolve(), TOOL.resolve())

    def test_p24_70_hors_depot_aucun_refus_mais_jamais_le_repertoire_courant(self):
        """Copie du tool seule (pas de .git au-dessus) : pas de refus d'arbre, et le defaut
        reste None — le repertoire courant n'est jamais une destination."""
        self.assertIsNone(self.mod.repo_root_of(str(self.b.tmp / "pas-de-depot" / "tool.py")))
        self.assertIsNone(self.mod.resolve_fr_report(None, None, None, repo_root=None))
        self.assertEqual(self.mod.resolve_fr_report(None, str(self.outside), None, repo_root=None),
                         self.outside / "fr-drift-report.json")

    # -- mutants : chaque garde, neutralisee, est VUE par son cas

    def test_p24_70_mutation_retour_au_repertoire_courant_le_fichier_y_reapparait(self):
        """Le defaut rend de nouveau `fr-drift-report.json` relatif : le repertoire courant
        recoit le fichier — le controle du premier cas, constate sur le mutant."""
        mod = load_source(mutated_source([(
            "        if not base:\n            return None\n",
            "        if not base:\n            return pathlib.Path(FR_REPORT_NAME)\n")]))
        rc, out = self.run_main(mod=mod)
        self.assertEqual(self.cwd_entries(), ["fr-drift-report.json"], out[-400:])
        self.assertNotIn(self.NOTE, out)

    @unittest.skipIf(_OUTIL_HORS_DEPOT, "l'outil n'est pas dans un depot (copie de batterie) : le refus d'arbre est sans objet")
    def test_p24_70_mutation_refus_d_arbre_neutralise_le_fichier_entre_dans_le_depot(self):
        needle = 'raise SystemExit(f"REFUS: le rapport FR ne s\'ecrit pas dans l\'arbre du depot'
        mod = load_source(mutated_source([(needle, needle.replace("raise SystemExit", "print"))]))
        target = HERE / "fr-drift-report.json"
        self.addCleanup(self.rmdir_if_exists, target)
        sortie, charge = issue(self.run_main, ["--fr-report", str(target)], mod=mod)
        self.assertTrue(target.is_file(), f"sous le mutant, le fichier entre dans l'arbre ({sortie}, {charge})")
        target.unlink()

    def test_p24_70_mutation_rapport_ecrit_avant_les_refus_d_apply_un_refus_le_laisse(self):
        """Le rapport replace AVANT les refus d'apply : un apply refuse le laisse derriere."""
        old = "    if conflicts or missing or fr_missing:\n        print(\"REFUS d'appliquer: conflits"
        new = ("    if report_path is not None:\n        write_fr_report(report_path, report_payload)\n" + old)
        mod = load_source(mutated_source([(old, new)]))
        rc, out = self.run_main(["--apply", "--backup-dir", str(self.backups),
                                 "--report-dir", str(self.outside)], mod=mod)
        self.assertEqual(rc, 1)
        self.assertTrue((self.outside / "fr-drift-report.json").is_file(),
                        "sous le mutant, un apply refuse ecrit le rapport")
# ---------------------------------------------------------------------------
# P24-71 (#2421) : le chemin FR_UPDATE porte la discipline de FR_FORCE.
# ---------------------------------------------------------------------------
# Le lecteur factice du bloc JOUE : `Read`, `GetInt32`, `GetValue`, `Close`, tels
# que le bloc les appelle. Une classe PowerShell (5.1 comme 7). Une colonne NULL y
# est `[System.DBNull]::Value`, comme sous SqlClient — et PAS `$null` : mesure du
# 01/12 sous les deux shells, `$null -eq [DBNull]::Value` est faux et la conversion
# en chaine d'un DBNull est la chaine vide.
HARNAIS_FRU_PS = r"""
$ErrorActionPreference = "Stop"
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}
class LecteurFrUpdate {
    [object[]]$Rangee = @()
    [bool]$Ferme = $false
    [bool] Read() { return $this.Rangee.Length -gt 0 }
    [int] GetInt32([int]$k) { return [int]$this.Rangee[$k] }
    [object] GetValue([int]$k) { return $this.Rangee[$k] }
    [void] Close() { $this.Ferme = $true }
}
%s
$cases = ConvertFrom-Json -InputObject ([System.IO.File]::ReadAllText($env:FRU_CASES, [System.Text.Encoding]::UTF8))
foreach ($v in $env:FRU_VARIANTES.Split("|")) {
    foreach ($c in $cases) {
        $r = [LecteurFrUpdate]::new()
        if ($c.lue -ne "SANS_RANGEE") {
            $valeur = switch ($c.lue) { "NULL_SQL" { [System.DBNull]::Value } "NUL" { $null } default { [string]$c.lue } }
            $r.Rangee = @(27942, $valeur)
        }
        $script:lecteur = $r
        $res = "PASSE"
        try { & ("Invoke-FrUpdate-" + $v) -r $r -old $c.avant } catch { $res = "THROW: " + $_.Exception.Message }
        Write-Output ("CAS|" + $v + "|" + $c.nom + "|" + $r.Ferme + "|" + $res)
    }
}
"""


class AiguilleAbsente(Exception):
    """Une aiguille de mutation introuvable — ou ambigue — dans le bloc FR_UPDATE."""

    def __init__(self, needle):
        super().__init__(f"aiguille absente ou ambigue dans le bloc FR_UPDATE : {needle[:70]!r}")


class WriterFrUpdate(unittest.TestCase):
    """P24-71 : le chemin FR_UPDATE du writer, LU et JOUE — il exige la base pour tourner.

    Reserve de web2 (c.7264864139 sur #2421) : une base fr classee FR_DRIFT etait
    reecrite sous une EGALITE SQL sur sa valeur d'avant — `WHERE v.[Value]=@old` —
    or l'egalite SQL suit le classement de la colonne (casse, espaces de fin ; c'est
    une DEDUCTION de web2, le classement n'a ete mesure par personne), la ou FORCE
    et FR_FORCE comparent ordinalement. Une base qui n'avait change que par la casse
    entre le dry-run et l'apply etait donc ecrasee. Desormais le chemin FR_UPDATE
    porte la discipline de FR_FORCE : la rangee de base est LUE sous verrou, sa valeur
    comparee ORDINALEMENT a celle du dry-run, puis la rangee ecrite par son ValueId.
    Un ecart — de casse ou d'autre chose — est un ROLLBACK.

    Une base fr NULL est un ROLLBACK aussi, nomme comme tel. Le dry-run lit NULL et
    '' comme vide (`row["val"] or ""`) et classe les deux FR_DRIFT ; l'ancien
    `UPDATE ... AND v.[Value]=@old` ne touchait jamais une valeur NULL. Ce grain
    resserre ce qui s'ecrit, il ne l'elargit pas : la base VIDE s'ecrit (comme avant),
    la base NULL est refusee (comme avant), et le message dit pourquoi.

    Deux instruments, comme pour la garde « #2181 identique ». Le premier LIT le bloc
    (de l'amorce « Epingle une seule rangee dim-0 » au compteur) et epingle l'ordre :
    lire, refuser NULL, comparer, ecrire. Le second JOUE sous PowerShell les neuf
    lignes du bloc qui lisent la rangee et decident, extraites telles quelles, sur un
    lecteur factice.

    Ce que le second n'etablit pas : que le VRAI script fait cela (il exige la base),
    ni le comportement du serveur SQL (aucun ici) : le verrou, le tri et le filtre
    dim-0 sont des formes LUES, pas des effets joues — et le refus de l'ancien bloc
    sur une base NULL est une DEDUCTION de la logique a trois valeurs de SQL.
    """

    START = "# Epingle une seule rangee dim-0"
    END = "        $frupdated++"
    ORDINAL = WriterFrForce.ORDINAL
    IF_NULL = "if ($null -eq $cur -or $cur -is [System.DBNull]) {"
    REFUS_NULL = ('throw "FR_UPDATE $guid.$field : la base fr est NULL (le dry-run l\'a lue comme '
                  'vide) - ROLLBACK"')
    IF = "if (-not " + WriterFrForce.ORDINAL + ") {"
    REFUS = ('throw "FR_UPDATE $guid.$field : la valeur en base n\'est plus celle du '
             'dry-run - ROLLBACK"')
    PAS_DE_RANGEE = ('if (-not $r.Read()) { $r.Close(); throw "FR_UPDATE $guid.$field : aucune '
                     'rangee dim-0')
    LECTURE = "$vid0 = [int]$r.GetInt32(0); $cur = $r.GetValue(1); $r.Close()"
    UPDATE = "UPDATE TsDynDataValue SET [Value]=@v WHERE ValueId=@vid0"
    N_RANGEES = 'if ($n -ne 1) { throw "FR_UPDATE $guid.$field : $n rangee(s) touchee(s), attendu 1'
    # La valeur d'avant comparee : celle du dry-run, chargee en tete de la boucle.
    BOUCLE = "        $val = $w.value; $old = $w.db_value; $app = [int]$w.target_app"
    ASSERTS = (
        "SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v "
        "WITH (UPDLOCK,HOLDLOCK)",                               # la rangee et sa valeur, sous verrou
        "LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId",
        "AND vd.ValueId IS NULL",                                # la rangee de BASE (dim-0)
        "ORDER BY v.ValueId DESC",                               # ... la MAX lue au dry-run
        PAS_DE_RANGEE,                                           # rangee absente = refus nomme
        LECTURE,                                                 # la valeur en base est LUE
        IF_NULL,                                                 # une base NULL...
        REFUS_NULL,                                              # ... = refus nomme
        IF,                                                      # sinon : comparee ordinalement
        REFUS,                                                   # ecart = refus
        UPDATE,                                                  # la rangee epinglee par son ValueId
        N_RANGEES,                                               # une rangee, sinon throw
        "$frupdated++",
    )
    # Le bloc d'avant P24-71 (master 22c67578), litteral : la rangee MAX relue sans sa
    # valeur, puis un UPDATE sous EGALITE SQL sur la valeur d'avant.
    AVANT = '''        $cmd.Parameters.Clear()
        $cmd.CommandText = @"
SELECT MAX(v.ValueId) FROM TsDynDataValue v WITH (UPDLOCK,HOLDLOCK)
LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId
WHERE v.EntityId=@e AND v.AttributeId=@a AND vd.ValueId IS NULL
"@
        [void]$cmd.Parameters.Add("@e",[System.Data.SqlDbType]::Int); $cmd.Parameters["@e"].Value=$eid
        [void]$cmd.Parameters.Add("@a",[System.Data.SqlDbType]::Int); $cmd.Parameters["@a"].Value=$aid
        $vid0 = $cmd.ExecuteScalar()
        if ($null -eq $vid0) { throw "FR_UPDATE $guid.$field : aucune rangee dim-0 (base modifiee depuis le dry-run?)" }

        $cmd.Parameters.Clear()
        $cmd.CommandText = @"
UPDATE v SET v.[Value]=@v FROM TsDynDataValue v
WHERE v.ValueId=@vid0 AND v.[Value]=@old
"@
        [void]$cmd.Parameters.Add("@v",[System.Data.SqlDbType]::NVarChar,-1); $cmd.Parameters["@v"].Value=$val
        [void]$cmd.Parameters.Add("@old",[System.Data.SqlDbType]::NVarChar,-1); $cmd.Parameters["@old"].Value=$old
        [void]$cmd.Parameters.Add("@vid0",[System.Data.SqlDbType]::Int); $cmd.Parameters["@vid0"].Value=[int]$vid0
        $n = $cmd.ExecuteNonQuery()
        if ($n -ne 1) { throw "FR_UPDATE $guid.$field : $n rangee(s) touchee(s), attendu 1 (base modifiee depuis le dry-run?)" }
        $frupdated++'''
    # Les lignes JOUEES : de l'execution du SELECT a la fin de la decision.
    DEBUT = "        $r = $cmd.ExecuteReader()"
    # (nom, valeur servie par le lecteur — SANS_RANGEE, NULL_SQL, NUL, sinon la valeur —,
    #  valeur d'avant du dry-run, issue attendue du bloc reel)
    CAS = (
        ("base_intacte", "Corps du dry-run", "Corps du dry-run", "PASSE"),
        ("la_casse_a_change", "corps du dry-run", "Corps du dry-run", "REFUS"),
        ("un_accent_a_change_de_casse", "Été", "été", "REFUS"),
        ("un_espace_de_fin_en_plus", "Corps du dry-run ", "Corps du dry-run", "REFUS"),
        ("la_valeur_a_change", "Autre chose", "Corps du dry-run", "REFUS"),
        ("la_base_est_devenue_NULL", "NULL_SQL", "Corps du dry-run", "NULL"),
        # Le dry-run lit NULL et vide comme vide ; seule la base VIDE s'ecrit.
        ("base_vide_mesuree_vide", "", "", "PASSE"),
        ("base_NULL_mesuree_vide", "NULL_SQL", "", "NULL"),
        ("base_nulle_et_mesuree_vide", "NUL", "", "NULL"),
        ("plus_de_rangee_dim_0", "SANS_RANGEE", "Corps du dry-run", "ABSENTE"),
    )
    ISSUES = {
        "PASSE": "PASSE",
        "REFUS": "THROW: FR_UPDATE G.F : la valeur en base n'est plus celle du dry-run - ROLLBACK",
        "NULL": "THROW: FR_UPDATE G.F : la base fr est NULL (le dry-run l'a lue comme vide) - ROLLBACK",
        "ABSENTE": "THROW: FR_UPDATE G.F : aucune rangee dim-0 (base modifiee depuis le dry-run?)",
    }

    # -- ce qui est LU --------------------------------------------------------------
    def block(self, text):
        self.assertEqual((text.count(self.START), text.count(self.END)), (1, 1))   # un seul chemin
        i = text.index(self.START)
        return text[i:text.index(self.END, i) + len(self.END)]

    def decision(self, b):
        """Les trois lignes de decision du bloc, verbatim."""
        i = b.index(self.IF)
        lines = b[i:].splitlines()
        self.assertGreaterEqual(len(lines), 3)
        self.assertEqual(lines[2].strip(), "}")
        return "\n".join(line.strip() for line in lines[:3])

    def code(self, b):
        """Le bloc SANS ses lignes de commentaire (`#` en tete). Une decision commentee
        ne satisfait aucune garde : un `throw` ainsi mis en commentaire laisse un bloc
        vide, valide en PowerShell, et le chemin FR_UPDATE n'ecarte plus rien."""
        return "\n".join(l for l in b.split("\n") if not l.strip().startswith("#"))

    def check(self, text):
        b = self.block(text)
        code = self.code(b)
        self.assertEqual([a for a in self.ASSERTS if a not in code], [])
        # Plus d'egalite SQL sur la valeur d'avant : ni dans le WHERE de l'UPDATE, ni en
        # parametre — elle est LUE et comparee. Un commentaire du bloc cite l'ancienne
        # forme pour dire pourquoi elle est partie : il n'est pas du code.
        self.assertEqual([s for s in ("@old", "v.[Value]=@", "SELECT MAX(v.ValueId)") if s in code], [])
        # Lire, refuser NULL, comparer, puis ecrire — dans cet ordre.
        for avant, apres in ((self.PAS_DE_RANGEE, self.LECTURE), (self.LECTURE, self.IF_NULL),
                             (self.IF_NULL, self.REFUS_NULL), (self.REFUS_NULL, self.IF),
                             (self.IF, self.REFUS), (self.REFUS, self.UPDATE),
                             (self.UPDATE, self.N_RANGEES), (self.N_RANGEES, "$frupdated++")):
            self.assertLess(code.index(avant), code.index(apres), (avant, apres))
        # La valeur d'avant comparee est celle du dry-run : chargee en tete de boucle, avant le bloc.
        self.assertEqual(text.count(self.BOUCLE), 1)
        self.assertLess(text.index(self.BOUCLE), text.index(self.START))
        # Le bloc vit dans la boucle des reecritures de base fr : apres la branche nommee,
        # avant la relecture in-tx et le COMMIT.
        self.assertLess(text.index('if ($w.op -eq "FR_FORCE") {'), text.index(self.START))
        self.assertLess(text.index(self.END), text.index("RELECTURE FR ECHEC"))
        self.assertLess(text.index(self.END), text.index("$tx.Commit()"))

    def mute(self, replacements=None, avant=None):
        """Une COPIE du source, mutee dans le SEUL bloc FR_UPDATE. Le jumeau FR_FORCE
        porte les memes lignes et ne doit pas bouger : le rouge dira quel bloc est
        epingle. `avant` remplace toute la partie executable du bloc (du premier
        `$cmd.Parameters.Clear()` au compteur)."""
        src = TOOL.read_text(encoding="utf-8")
        self.assertEqual((src.count(self.START), src.count(self.END)), (1, 1))
        i, j = src.index(self.START), src.index(self.END) + len(self.END)
        b = src[i:j]
        if avant is not None:
            b = b[:b.index("        $cmd.Parameters.Clear()")] + avant
        for needle, repl in replacements or []:
            if b.count(needle) != 1:
                # Une aiguille absente n'est PAS un mutant vu : ce n'est pas une AssertionError,
                # que `rougit` attendrait — le cas doit rougir, pas passer.
                raise AiguilleAbsente(needle)
            b = b.replace(needle, repl)
        return load_source(src[:i] + b + src[j:])

    def rougit(self, **mutation):
        ns = self.mute(**mutation)   # AVANT le assertRaises : l'aiguille absente est une erreur
        with self.assertRaises(AssertionError, msg="le bloc mute est passe pour conforme"):
            self.check(ns["WRITER_PS"])

    def test_p24_71_une_aiguille_absente_n_est_pas_un_mutant_vu(self):
        """La valeur d'avant est chargee HORS du bloc : une mutation qui la vise ne peut
        pas passer pour « vue » par `rougit`."""
        with self.assertRaises(AiguilleAbsente):
            self.rougit(replacements=[(self.BOUCLE, self.BOUCLE.replace("$old = $w.db_value", "$old = $w.value"))])

    def test_p24_71_une_seule_branche_fr_update_et_conforme(self):
        self.check(load_tool().WRITER_PS)

    def test_p24_71_la_comparaison_est_celle_de_fr_force(self):
        """Le predicat ordinal est celui de FR_FORCE ; le refus NULL de FR_UPDATE est
        supplementaire (l'ancien UPDATE ne touchait pas SQL NULL)."""
        text = load_tool().WRITER_PS
        jumelle = WriterFrForce(methodName="test_une_seule_branche_fr_force_et_conforme")
        self.assertIn(self.ORDINAL, jumelle.block(text))
        self.assertIn(self.ORDINAL, self.decision(self.block(text)))

    def test_p24_71_mutation_le_bloc_d_avant_rougit(self):
        """Le bloc de master (22c67578), remis a sa place : lu comme non conforme."""
        self.rougit(avant=self.AVANT)

    def test_p24_71_mutation_retour_a_l_egalite_sql_rougit(self):
        """La lecture gardee, la decision retiree, l'egalite SQL de retour dans le UPDATE :
        la forme exacte du defaut signale — une base qui n'a change que par la casse
        n'est plus comparee."""
        self.rougit(replacements=[(self.IF + "\n            " + self.REFUS + "\n        }", ""),
                                  (self.UPDATE, self.UPDATE + " AND v.[Value]=@old")])

    def test_p24_71_mutation_fr_update_non_ordinale_rougit(self):
        self.rougit(replacements=[(self.ORDINAL, "($cur -eq $old)")])

    def test_p24_71_mutation_fr_update_sans_verrou_rougit(self):
        self.rougit(replacements=[(
            "SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v "
            "WITH (UPDLOCK,HOLDLOCK)",
            "SELECT TOP 1 v.ValueId, CONVERT(nvarchar(max), v.[Value]) FROM TsDynDataValue v")])

    def test_p24_71_mutation_fr_update_hors_base_rougit(self):
        # Sans `vd.ValueId IS NULL`, la rangee epinglee pourrait etre une TRADUCTION.
        self.rougit(replacements=[(
            "WHERE v.EntityId=@e AND v.AttributeId=@a AND vd.ValueId IS NULL",
            "WHERE v.EntityId=@e AND v.AttributeId=@a")])

    def test_p24_71_mutation_fr_update_n_epingle_pas_la_max_rougit(self):
        # Sans le tri, TOP 1 rend une rangee dim-0 ARBITRAIRE parmi celles de la paire.
        self.rougit(replacements=[("ORDER BY v.ValueId DESC\n", "\n")])

    def test_p24_71_mutation_fr_update_update_non_epinglee_rougit(self):
        self.rougit(replacements=[(self.UPDATE, "UPDATE TsDynDataValue SET [Value]=@v WHERE EntityId=@e")])

    def test_p24_71_mutation_fr_update_sans_refus_de_rangee_rougit(self):
        self.rougit(replacements=[(
            'if (-not $r.Read()) { $r.Close(); throw "FR_UPDATE $guid.$field : aucune rangee dim-0 '
            '(base modifiee depuis le dry-run?)" }',
            "# refus de rangee absente retire")])

    def test_p24_71_mutation_fr_update_sans_refus_ordinal_rougit(self):
        self.rougit(replacements=[(self.IF, "if ($false) {")])

    def test_p24_71_mutation_une_base_null_acceptee_rougit(self):
        """Le refus de la base NULL retire : sous sa seule comparaison ordinale, NULL_SQL
        vaut le vide mesure par le dry-run — la base s'ecrirait (joue, ci-dessous)."""
        self.rougit(replacements=[(self.IF_NULL + "\n            " + self.REFUS_NULL + "\n        }", "")])

    def test_p24_71_mutation_un_refus_commente_rougit(self):
        """Un `throw` mis en commentaire : texte encore present, decision absente. Lu
        avec ses commentaires, le bloc passait pour conforme — et le bloc vide est
        valide en PowerShell : plus rien n'est ecarte."""
        self.rougit(replacements=[("            " + self.REFUS, "            # " + self.REFUS)])
        self.rougit(replacements=[("            " + self.REFUS_NULL, "            # " + self.REFUS_NULL)])

    def test_p24_71_mutation_fr_update_plusieurs_rangees_rougit(self):
        self.rougit(replacements=[(self.N_RANGEES, 'if ($false) { throw "FR_UPDATE')])

    def test_p24_71_mutation_la_valeur_d_avant_n_est_plus_celle_du_dry_run_rougit(self):
        # `$old` pris ailleurs que de la mesure du dry-run : la comparaison ne garde plus rien.
        ns = load_source(mutated_source([(self.BOUCLE, self.BOUCLE.replace(
            "$old = $w.db_value", "$old = $w.value"))]))
        with self.assertRaises(AssertionError):
            self.check(ns["WRITER_PS"])

    # -- ce qui est JOUE --------------------------------------------------------------
    def jouees(self, b):
        lignes = b[b.index(self.DEBUT):]
        fin_null = lignes.index("\n        }") + len("\n        }")
        fin_ordinal = lignes.index("\n        }", fin_null) + len("\n        }")
        return lignes[:fin_ordinal]

    def variantes(self):
        """(nom, remplacements sur les lignes jouees, cas qui DOIT changer). Chaque variante
        retire UNE decision — dans une COPIE des lignes ; les lignes reelles sont jouees
        en premier."""
        return [
            # `-eq` : l'egalite de PowerShell, insensible a la casse — l'analogue, jouable
            # ici, du classement que web2 deduit de la colonne.
            ("egalite_insensible_a_la_casse", [(self.ORDINAL, "($cur -eq $old)")], "la_casse_a_change"),
            ("lit_l_identifiant", [("GetValue(1)", "GetValue(0)")], "base_intacte"),
            ("refus_neutralise", [(self.IF, "if ($false) {")], "la_valeur_a_change"),
            ("lecteur_non_ferme", [("$cur = $r.GetValue(1); $r.Close()", "$cur = $r.GetValue(1)")],
             "base_intacte"),
            ("sans_refus_de_rangee_absente", [(self.PAS_DE_RANGEE, 'if ($false) { throw "FR_UPDATE')],
             "plus_de_rangee_dim_0"),
            # Le refus de la base NULL neutralise : NULL_SQL lu comme vide vaut le vide
            # mesure — la base s'ecrit. C'est l'ecriture que ce grain interdit.
            ("base_null_acceptee", [(self.IF_NULL, "if ($false) {")], "base_NULL_mesuree_vide"),
            # Le refus ordinal en commentaire : un bloc vide, qui n'ecarte plus rien.
            ("refus_ordinal_commente", [("            " + self.REFUS, "            # " + self.REFUS)],
             "la_valeur_a_change"),
        ]

    def fonction(self, nom, lignes):
        return ("function Invoke-FrUpdate-%s {\n    param($r, $old)\n"
                "    $cmd = [pscustomobject]@{}\n"
                "    $cmd | Add-Member -MemberType ScriptMethod -Name ExecuteReader -Value "
                "{ return $script:lecteur }\n"
                "    $guid = \"G\"; $field = \"F\"\n%s\n}\n" % (nom, lignes))

    def jouer(self, ps, binaire):
        """Un processus PowerShell : les lignes reelles et leurs variantes, tous les cas."""
        reel = self.jouees(self.block(ps))
        self.assertEqual(len(reel.split("\n")), 9, reel)   # rien d'autre entre elles
        variantes = [("reel", reel)]
        for nom, remplacements, _ in self.variantes():
            t = reel
            for aiguille, remplace in remplacements:
                assert t.count(aiguille) == 1, f"aiguille de variante introuvable ou ambigue: {aiguille[:60]!r}"
                t = t.replace(aiguille, remplace)
            variantes.append((nom, t))
        d = pathlib.Path(tempfile.mkdtemp(prefix="frupdate-"))
        self.addCleanup(shutil.rmtree, d, True)
        (d / "harnais.ps1").write_text(
            HARNAIS_FRU_PS % "".join(self.fonction(n, t) for n, t in variantes),
            encoding="utf-8-sig")
        (d / "cas.json").write_text(json.dumps(
            [{"nom": n, "lue": lue, "avant": avant} for n, lue, avant, _ in self.CAS]), encoding="utf-8")
        env = os.environ.copy()
        env.update(FRU_CASES=str(d / "cas.json"), FRU_VARIANTES="|".join(n for n, _ in variantes))
        p = subprocess.run([binaire, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                            "-File", str(d / "harnais.ps1")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=env, timeout=300)
        vus = {}
        for l in p.stdout.splitlines():
            c = l.split("|")
            if c[0] == "CAS" and len(c) >= 5:
                vus[(c[1], c[2])] = (c[3] == "True", "|".join(c[4:]))
        self.assertEqual(p.returncode, 0, p.stderr[-800:])
        self.assertEqual(len(vus), len(self.CAS) * len(variantes), (p.stdout[-800:], p.stderr[-800:]))
        return vus

    def test_p24_71_le_bloc_fr_update_est_jouee_sous_powershell(self):
        dispo = powershell_disponibles()
        if not dispo:
            if os.environ.get("CI"):
                self.fail("CI sans PowerShell : le bloc FR_UPDATE ne peut pas etre joue (instrument absent)")
            self.skipTest("aucun PowerShell sur cette machine : bloc LU, pas JOUE")
        attendu = {n: (True, self.ISSUES[issue]) for n, _, _, issue in self.CAS}   # lecteur ferme partout
        for binaire in dispo:
            with self.subTest(shell=binaire):
                vus = self.jouer(load_tool().WRITER_PS, binaire)
                for n, issue in attendu.items():
                    self.assertEqual(vus[("reel", n)], issue, n)
                for v, _, temoin in self.variantes():
                    self.assertNotEqual(vus[(v, temoin)], vus[("reel", temoin)], (v, temoin))
                # Le cas de la reserve, dans les deux sens : la base qui n'a change que par la
                # casse est REFUSEE par le bloc reel, et PASSEE des que la comparaison redevient
                # une egalite insensible a la casse.
                self.assertEqual(vus[("reel", "la_casse_a_change")], (True, self.ISSUES["REFUS"]))
                self.assertEqual(vus[("egalite_insensible_a_la_casse", "la_casse_a_change")], (True, "PASSE"))
                # La base NULL, dans les deux sens : refusee par le bloc reel — mesuree
                # vide, elle ne vaut le vide qu'une fois son refus neutralise.
                self.assertEqual(vus[("reel", "base_NULL_mesuree_vide")], (True, self.ISSUES["NULL"]))
                self.assertEqual(vus[("base_null_acceptee", "base_NULL_mesuree_vide")], (True, "PASSE"))


class FicheFrDeplacee(unittest.TestCase):
    """W2-123 (#2457 c.8270650833) : le francais d'une fiche enregistree depuis l'ecran
    d'edition du site a quitte la rangee sans langue pour celle de fr-FR.

    L'outil lisait le francais sur la seule rangee sans langue. Une fiche deplacee y
    etait classee FR_MISSING, et chacune de ses traductions MISSING_ENTITY_OR_FIELD —
    un refus qui parlait d'une cible ABSENTE alors que la fiche est la, lue. Desormais
    le francais se lit comme dans l'outil d'export (rangee sans langue quand elle en
    porte un, sinon rangee fr-FR), et l'outil REFUSE d'ecrire ces fiches en les NOMMANT :
    le writer n'ecrit le francais que sur la rangee sans langue.

      D1  la base fr d'une fiche deplacee est FR_DEPLACEE — ni FR_MISSING, ni FR_EXCLUDED
          sous --fr-exclude, ni FR_FORCE sous --fr-force (un nom REEL de la liste fermee,
          celui du lien de W2-40 : depuis le 02/01, suite de #2847, le nom `Content` de
          W2-40 en est sortie, et est refuse avant toute lecture) ; chacune de ses
          traductions DEPLACEE — ni MISSING_ENTITY_OR_FIELD ; aucune ecriture n'en resulte ;
      D2  le dry-run nomme les fiches (GUID complet, type, champ par champ avec l'ecart
          au registre, nombre de traductions) et a un verdict a lui, rc 1 ; deux
          francais DIFFERENTS (l'un sans langue, l'autre sur fr-FR) sont dits ; avec une
          AUTRE cause, le verdict est celui des causes mixtes ;
      D3  --apply refuse par un message qui les nomme, avant tout dossier de sauvegarde
          et sans appel du writer ;
      D4  le rapport FR porte `fr_moved_refused` (GUID complet, type, champ, etat de la
          rangee sans langue, longueurs, ecarts au registre) ; la cle est ABSENTE sans
          fiche deplacee ;
      D5  une fiche NON deplacee de la meme cible est classee comme avant : base egale
          au registre -> FR_SAME ; le meme francais sur les deux rangees -> FR_SAME ;
          base VIDE sans rangee fr-FR -> FR_DRIFT (une reecriture, pas une fiche
          deplacee) ;
      D6  les autres fiches s'ecrivent : --only-cell borne l'EVALUATION, une fiche
          deplacee hors perimetre ne bloque ni le dry-run ni l'apply ; nommee, elle est
          refusee, et nommee ;
      D7  une cible sans dimension fr-FR dans la zone declare aucune fiche deplacee —
          lecture d'avant, a la ligne pres (FR_MISSING / MISSING_ENTITY_OR_FIELD) ; la
          cle fr-FR est reconnue quelle que soit sa casse, et resolue PAR ZONE ;
      D8  une cible lue qui ne porte pas la cle `fr_dim_by_app` (cible batie a la main
          dans ce banc) se lit comme une cible sans dimension fr-FR ;
      D9  la CARTE D'APPS lit le francais de meme : une cellule reconnue par la seule
          rangee fr-FR compte dans « fr reconnu », une ligne dit combien, la requete
          DEMANDE les deux rangees (epinglee : le faux les sert toujours) ; une app du
          registre dont tout le francais est deplace n'est plus refusee par G2 ;
      D10 mutants : la lecture aveugle a la rangee fr-FR (base absente, base vide), la
          lecture qui declare deplacee une base egale sur les deux rangees, le verdict
          sans nom, l'apply qui laisse passer, la carte aveugle. Chaque cas epingle la
          DIFFERENCE entre l'outil et sa copie mutee sur le meme registre.

    Cible synthetique : celle de `GardesCiblesManquantes` (fixtures empruntees par
    affectation, sans en heriter les cas), plus la dimension fr-FR (id 30) de la zone 3
    et les rangees des fiches. Hors ligne : `EXP.run_query` remplace, writer remplace
    par un capteur. Aucune base, aucun PowerShell.

    Formes JOUEES et formes MESUREES. La base servie n'a montre qu'une forme (sonde du
    01/01, lecture seule : 15 cellules sur la seule rangee fr-FR, aucune sur les deux,
    5 fiches de l'app 52). « Vide sans langue + fr-FR », « NULL sans langue + fr-FR »,
    « deux francais differents » et « meme francais sur les deux rangees » sont des
    gardes sur la REGLE, pas des observations.
    """

    # Les fiches de la cible synthetique (app 33, zone 3 ; champ `Title` sauf mention).
    DEPLACEE = "51515151-0000-0000-0000-000000000051"      # sans langue ABSENTE ; francais sur fr-FR
    LES_DEUX = "53535353-0000-0000-0000-000000000053"      # PLEINE sans langue, AUTRE francais sur fr-FR
    VIDE = "55555555-0000-0000-0000-000000000055"          # sans langue VIDE ; rien sur fr-FR
    NON_DEPLACEE = "54545454-0000-0000-0000-000000000054"  # sans langue = registre ; rien sur fr-FR
    MEME = "56565656-0000-0000-0000-000000000056"          # le MEME francais sur les deux rangees
    VIDE_ET_FR = "57575757-0000-0000-0000-000000000057"    # sans langue VIDE ; francais sur fr-FR
    # Deux cellules REELLES de W2-40, pour que le levier nomme soit joue sur une fiche
    # deplacee de la cible synthetique (tout y est en app 33) :
    # - le lien « En savoir plus » de la page des sophismes (830C93A5…, champ Link) : un
    #   nom de la liste fermee depuis P24-87. Nomme sur cette fiche deplacee, il
    #   ecrirait un francais sans langue a cote de celui que sert la rangee fr-FR ;
    # - le corps de l'actu « Lancement d'Argumentum » (857B89C4…, champ Content) : un
    #   nom de la liste jusqu'au 02/01, SORTI depuis (suite de #2847). Son guid8 est l'une
    #   des CINQ fiches mesurees deplacees sur la base servie (sonde du 01/01).
    W2_40_LINK = "830C93A5-68F0-423B-B385-20E72251A3CC"
    W2_40_CONTENT = "857B89C4-AE62-4376-AC23-C728213800D9"
    FR_DIM = 30  # DimensionId de fr-FR dans la zone 3 (celui de la base servie, sonde du 01/01)

    # Fixtures du parent, EMPRUNTEES par affectation : heriter de la classe ferait
    # rejouer ses six cas sous la nouvelle.
    setUp = GardesCiblesManquantes.setUp
    write_registry = GardesCiblesManquantes.write_registry
    registre_sain = GardesCiblesManquantes.registre_sain
    run_main = GardesCiblesManquantes.run_main
    SAIN = GardesCiblesManquantes.SAIN
    ABSENTE_TRAD = GardesCiblesManquantes.ABSENTE_TRAD

    @staticmethod
    def dim_de(lang):
        """DimensionId de `lang` dans la cible synthetique du parent : `7 + i`, i etant le
        rang de sa cle externe parmi les cles triees (en-US = 8)."""
        spec = importlib.util.spec_from_file_location(
            "eavexp_probe_deplacee", HERE / "458-eav-content-export.py")
        exp = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(exp)
        cles = sorted(exp.DIM_EXTERNAL_KEY.values())
        return 7 + cles.index(exp.DIM_EXTERNAL_KEY[lang])

    @classmethod
    def vals(cls, avec_fr=True):
        """Rangees de la cible, champ par champ : (guid, champ, dim, vid, valeur)."""
        fr = cls.FR_DIM
        return [
            # Fiche NON deplacee : sa base est sur la rangee sans langue.
            (cls.NON_DEPLACEE, "Title", None, 710, "Titre U"),
            (cls.NON_DEPLACEE, "Title", cls.dim_de("en"), 711, "U en"),
            # Fiche DEPLACEE, la forme mesuree : AUCUNE rangee sans langue ; le francais
            # sur la rangee fr-FR, la traduction a son rang.
            (cls.DEPLACEE, "Title", fr, 720, "Titre M"),
            (cls.DEPLACEE, "Title", cls.dim_de("en"), 721, "M en"),
            (cls.DEPLACEE, "Teaser", fr, 722, "Titre M teaser"),
            # Deux francais DIFFERENTS : l'un sans langue, l'autre sur fr-FR.
            (cls.LES_DEUX, "Title", None, 740, "Titre sans langue 12"),
            (cls.LES_DEUX, "Title", fr, 741, "Titre fr-FR 12"),
            # Base VIDE, sans rangee fr-FR : une reecriture (FR_DRIFT), comme avant.
            (cls.VIDE, "Title", None, 750, ""),
            # Le MEME francais sur les deux rangees : rien n'a bouge.
            (cls.MEME, "Title", None, 760, "Titre E"),
            (cls.MEME, "Title", fr, 761, "Titre E"),
            # Base VIDE et francais sur fr-FR.
            (cls.VIDE_ET_FR, "Title", None, 770, ""),
            (cls.VIDE_ET_FR, "Title", fr, 771, "Titre VF"),
            # La cellule du lien de W2_40, deplacee : un nom de --fr-force, sans rangee
            # sans langue.
            (cls.W2_40_LINK, "Link", fr, 780, "Lien servi sur fr-FR"),
        ]

    @classmethod
    def rows_valeurs(cls, avec_fr=True):
        """Ce que rend la lecture de la cible (`fetch_target`) : une rangee par valeur."""
        sain = GardesCiblesManquantes.TargetLog().rows()
        ids = {}
        out = list(sain)
        for g, champ, dim, vid, val in cls.vals(avec_fr):
            if dim != cls.FR_DIM or avec_fr:
                ids[g] = ids.get(g, 15010) + 1
                out.append({"app": 33, "entity_guid": g, "entity_id": ids[g], "field": champ,
                            "dimension_id": dim, "vid": vid, "val": val})
        return out

    @classmethod
    def rows_carte(cls, avec_fr=True):
        """Ce que rend la requete de la carte d'apps : la rangee sans langue (pas de
        `dext`) et, depuis W2-123, la rangee fr-FR (`dext`). Les VID et EntityId n'y
        sont pas : la carte lit des valeurs, pas des rangees."""
        sain = GardesCiblesManquantes.SAIN
        out = [{"app": 33, "g": sain, "f": "Title", "val": "Base A"}]
        for g, champ, dim, vid, val in cls.vals(avec_fr):
            if dim is not None and dim != cls.FR_DIM:
                continue  # une traduction : la requete de la carte ne la lit pas
            r = {"app": 33, "g": g, "f": champ, "val": val}
            if dim == cls.FR_DIM:
                if avec_fr:
                    r["dext"] = "fr-FR"
                else:
                    continue
            out.append(r)
        return out

    class TargetLog(GardesCiblesManquantes.TargetLog):
        """La cible du parent, plus la dimension fr-FR et les rangees des fiches.

        `fr` = False : la zone 3 n'a PAS de dimension fr-FR, et aucune rangee n'en
        porte (une dimension absente ne porte rien) — la lecture d'avant W2-123.
        `ext_fr` : l'orthographe de la cle de la dimension fr-FR (casse indifferente).
        `zone_fr` : la zone ou porte la dimension fr-FR (3 = celle de l'app 33).
        """

        def __init__(self, fr=True, ext_fr="fr-FR", zone_fr=3):
            super().__init__()
            self.fr = fr
            self.ext_fr = ext_fr
            self.zone_fr = zone_fr

        def __call__(self, conn, sql):
            if self.fr and "FROM TsDynDataDimension" in sql:
                return (super().__call__(conn, sql)
                        + [{"id": FicheFrDeplacee.FR_DIM, "ext": self.ext_fr,
                            "zone": self.zone_fr}])
            if "ct.Name IN" in sql and "vd.ValueId IS NULL" in sql:  # build_app_map
                self.sqls.append(sql)
                return FicheFrDeplacee.rows_carte(self.fr)
            return super().__call__(conn, sql)

        def rows(self):
            return FicheFrDeplacee.rows_valeurs(self.fr)

    def registre_deplacee(self):
        """La fiche DEPLACEE au registre : deux bases fr (Title egale au francais servi,
        Teaser differente) et une traduction."""
        return [(self.DEPLACEE, "Title", {"fr": "Titre M", "en": "M en"}),
                (self.DEPLACEE, "Teaser", {"fr": "Titre M teaser du registre"})]

    def run_copy(self, replacements, extra=(), registry=None):
        """Joue main() sur une COPIE mutee de l'outil, sur la cible du cas.

        Rend (issue, charge, sortie, appels_du_writer) : `issue` vaut 'ok' (charge =
        code de sortie), 'refus' (un REFUS de garde sort en SystemExit ; charge = son
        message) ou 'plante' (un plantage n'est pas un comportement).
        """
        mod = NsView(load_source(mutated_source(replacements)))
        mod.EXP.run_query = self.log
        mod.EXP.read_connection_string = lambda p: "Server=synthetic;Database=x"
        appels = []
        mod.run_writer = lambda *a, **k: appels.append((a, k)) or 0
        if registry is not None:
            self.write_registry(registry)
        argv = ["--config", str(self.tmp / "web.config"), "--registry", str(self.registry),
                "--fr-report", str(self.fr_report)] + list(extra)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            sortie, charge = issue(mod.main, argv)
        return sortie, charge, buf.getvalue(), appels

    def rapport(self):
        return json.loads(self.fr_report.read_text(encoding="utf-8"))

    # -- D1 : la lecture -------------------------------------------------------------------------
    def test_une_fiche_deplacee_est_lue_sur_la_rangee_fr_fr(self):
        """D1 : FR_DEPLACEE / DEPLACEE a la place de FR_MISSING / MISSING_ENTITY_OR_FIELD,
        et aucune ecriture n'en resulte."""
        self.write_registry([self.registre_sain()] + self.registre_deplacee())
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("  DEPLACEE: 1", out)
        self.assertIn("  FR_DEPLACEE: 2", out)
        self.assertIn("  FR_SAME: 1", out)  # le temoin sain n'a pas bouge
        # Les comptes, pas les mots : la ligne du dry-run parle toujours de FR_DRIFT.
        for absent in ("  FR_MISSING:", "  MISSING_ENTITY_OR_FIELD:", "  FR_EXCLUDED:",
                       "  FR_DRIFT:", "  FR_FORCE:", "  CONFLICT:"):
            self.assertNotIn(absent, out)
        self.assertIn("DRY-RUN: 0 ecriture(s) dimensionnees prevues (0 INSERT + 0 UPDATE)"
                      " + 0 REECRITURE(S) de base fr", out)

    def test_aucun_levier_ne_fait_passer_une_fiche_deplacee(self):
        """D1 : --fr-exclude ne la range pas parmi les exclues ; --fr-force ne la nomme
        pas pour reecriture. Un reglage d'ECRITURE ne dit pas que l'outil sait LIRE la
        fiche. Le nom de --fr-force est reel, et TOUJOURS dans la liste fermee (celui du
        lien de W2-40, P24-87)."""
        m, w = self.DEPLACEE, self.W2_40_LINK
        self.write_registry([self.registre_sain()] + self.registre_deplacee()
                            + [(w, "Link", {"fr": "Lien du registre"})])
        leviers = ["--fr-exclude", f"{m}:Title", "--fr-force", f"{w}:Link"]
        rc, out = self.run_main(leviers)
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("  FR_DEPLACEE: 3", out)
        for absent in ("  FR_FORCE:", "  FR_EXCLUDED:", "  FR_MISSING:", "  FR_DRIFT:"):
            self.assertNotIn(absent, out)
        self.assertIn(f"  - {w} Content : base fr = Link "
                      f"(registre {len('Lien du registre')}c, "
                      f"lu fr-FR {len('Lien servi sur fr-FR')}c) ; traductions = 0 cellule(s)", out)
        rc, out = self.run_main(leviers + ["--apply", "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("REFUS d'appliquer: 2 fiche(s) au francais deplace", out)
        self.assertEqual(self.writer_calls, [], "le writer a ete appele avant le refus")

    def test_le_nom_sorti_de_la_liste_est_refuse_avant_toute_lecture(self):
        """Suite de #2847 (c.8290446788) : la base fr `Content` de W2-40 a quitte la
        liste fermee le 02/01 — cette actu est l'une des fiches deplacees de la base
        servie. La nommer est le refus de la liste, avant toute lecture : le levier n'y
        mene plus, et la fiche se corrige par l'ecran d'edition du site."""
        self.write_registry([self.registre_sain()])
        self.log.sqls.clear()
        rc, out = self.run_main(["--fr-force", f"{self.W2_40_CONTENT}:Content"])
        self.assertEqual(rc, 1, out[-600:])
        self.assertIn("REFUS: --fr-force n'accepte que les noms de sa liste fermee — refuse : "
                      f"{self.W2_40_CONTENT} champ Content", out)
        self.assertEqual(self.log.sqls, [], "le refus tombe avant toute lecture")
        self.assertNotIn((self.W2_40_CONTENT, "Content"), self.mod.FR_FORCE_NAMES)

    # -- D2 : le dry-run nomme -------------------------------------------------------------------
    def test_le_dry_run_nomme_les_fiches_et_a_un_verdict_a_lui(self):
        """D2 : une ligne par fiche, champ par champ ; un verdict qui ne parle ni de
        cible absente ni de cible manquante."""
        self.write_registry([self.registre_sain()] + self.registre_deplacee())
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("\n1 fiche(s) au francais DEPLACE sur la rangee fr-FR "
                      "(enregistree(s) depuis l ecran d edition du site) — 2 base(s) fr "
                      "et 1 traduction(s) refusees : le writer n ecrit le francais que "
                      "sur la rangee sans langue", out)
        self.assertIn(f"  - {self.DEPLACEE} Content : base fr = Title (=registre), "
                      f"Teaser (registre {len('Titre M teaser du registre')}c, "
                      f"lu fr-FR {len('Titre M teaser')}c) ; traductions = 1 cellule(s)", out)
        self.assertIn("VERDICT: ECHEC (1 fiche(s) au francais deplace sur la rangee fr-FR "
                      "— l apply les refuse)", out)
        for absent in ("cibles manquantes a arbitrer", "SANS valeur sur la cible",
                       "sans entite/champ resolu"):
            self.assertNotIn(absent, out)

    def test_deux_francais_differents_sont_refuses_et_dits(self):
        """D2 : la rangee sans langue est PLEINE, d'un AUTRE francais que fr-FR. Le
        registre est egal a la rangee sans langue : la lecture d'avant disait FR_SAME
        (« rien a faire ») pendant qu'un autre francais se servait, peut-etre."""
        self.write_registry([self.registre_sain(),
                             (self.LES_DEUX, "Title", {"fr": "Titre sans langue 12"})])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("  FR_DEPLACEE: 1", out)
        self.assertIn(f"  - {self.LES_DEUX} Content : base fr = Title "
                      f"(registre {len('Titre sans langue 12')}c, "
                      f"lu fr-FR {len('Titre fr-FR 12')}c) ; traductions = 0 cellule(s)"
                      " ; AUTRE francais plein sur la rangee sans langue : Title", out)
        self.assertIn("VERDICT: ECHEC (1 fiche(s) au francais deplace sur la rangee fr-FR", out)

    def test_avec_une_autre_cause_le_verdit_est_celui_des_causes_mixtes(self):
        """D2 : une fiche deplacee ET une cible reellement absente — le verdict nomme
        les deux familles de causes ; chaque liste reste nommee a cote."""
        self.write_registry([self.registre_sain()] + self.registre_deplacee()
                            + [(self.ABSENTE_TRAD, "Title", {"en": "B en"})])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("  FR_DEPLACEE: 2", out)
        self.assertIn("  MISSING_ENTITY_OR_FIELD: 1", out)
        self.assertIn("1 cellule(s) sans entite/champ resolu sur la cible (extrait):", out)
        self.assertIn(f"  - {self.DEPLACEE} Content : base fr = Title (=registre)", out)
        self.assertIn("VERDICT: ECHEC (conflits, cibles manquantes, bases fr NULL ou fiches "
                      "au francais deplace a arbitrer)", out)
        # Toute la phrase des causes mixtes disparait si l'une des deux familles
        # s'efface : temoin de chaque cote.
        self.assertNotIn("VERDICT: ECHEC (conflits ou cibles manquantes a arbitrer)", out)

    # -- D3 : l'apply refuse ---------------------------------------------------------------------
    def test_l_apply_refuse_en_nommant_avant_toute_sauvegarde_et_tout_writer(self):
        """D3 : le refus nomme les fiches, vient avant le dossier de sauvegarde, et le
        writer n'est pas appele."""
        self.write_registry([self.registre_sain()] + self.registre_deplacee())
        sauve = self.tmp / "backup"
        rc, out = self.run_main(["--apply", "--backup-dir", str(sauve)])
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("REFUS d'appliquer: 1 fiche(s) au francais deplace sur la rangee "
                      "fr-FR (enregistree(s) depuis l ecran d edition du site) — "
                      "2 base(s) fr et 1 traduction(s) ne s ecrivent pas par cet outil. "
                      f"Fiches : {self.DEPLACEE} Content. "
                      "Les autres fiches s ecrivent par --only-cell.", out)
        self.assertNotIn("VERDICT: apply termine", out)
        self.assertEqual(self.writer_calls, [], "le writer a ete appele avant le refus")
        self.assertFalse(sauve.exists(), "le dossier de sauvegarde a ete cree avant le refus")

    # -- D4 : le rapport FR ----------------------------------------------------------------------
    def test_le_rapport_fr_nomme_les_bases_refusees(self):
        """D4 : GUID complet, type, champ, etat de la rangee sans langue, longueurs et
        ecart au registre ; la cle est ABSENTE (pas vide) sans fiche deplacee."""
        self.write_registry([self.registre_sain()] + self.registre_deplacee())
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        m = self.DEPLACEE
        self.assertEqual(self.rapport()["fr_moved_refused"], [
            {"key": f"{m}/Title", "content_type": "Content", "field": "Title",
             "dim0": "absente", "fr_dim": 30, "len_fr_fr": len("Titre M"),
             "len_registre": len("Titre M"), "same_as_registry": True},
            {"key": f"{m}/Teaser", "content_type": "Content", "field": "Teaser",
             "dim0": "absente", "fr_dim": 30, "len_fr_fr": len("Titre M teaser"),
             "len_registre": len("Titre M teaser du registre"), "same_as_registry": False}])
        self.write_registry([self.registre_sain(),
                             (self.NON_DEPLACEE, "Title", {"fr": "Titre U"})])
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out[-900:])
        self.assertNotIn("fr_moved_refused", self.rapport())

    # -- D5 : la garde ne deborde pas ------------------------------------------------------------
    def test_une_fiche_non_deplacee_est_classee_comme_avant(self):
        """D5 : les trois temoins de la meme cible — base egale au registre, meme
        francais sur les deux rangees, base VIDE sans rangee fr-FR."""
        self.write_registry([self.registre_sain(),
                             (self.NON_DEPLACEE, "Title", {"fr": "Titre U", "en": "U en"}),
                             (self.MEME, "Title", {"fr": "Titre E"}),
                             (self.VIDE, "Title", {"fr": "Titre V du registre"})])
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("  FR_SAME: 3", out)
        self.assertIn("  FR_DRIFT: 1", out)
        self.assertIn("  SKIP_SAME: 1", out)
        self.assertIn("DRY-RUN: 0 ecriture(s) dimensionnees prevues (0 INSERT + 0 UPDATE)"
                      " + 1 REECRITURE(S) de base fr", out)
        self.assertIn("VERDICT: plan coherent, pret pour --apply", out)
        self.assertNotIn("DEPLACEE", out)
        payload = self.rapport()
        self.assertNotIn("fr_moved_refused", payload)
        self.assertEqual([(r["key"], r["len_base"], r["len_registre"]) for r in payload["fr_drift"]],
                         [(f"{self.VIDE}/Title", 0, len("Titre V du registre"))])

    # -- D6 : les autres fiches s'ecrivent -------------------------------------------------------
    def test_only_cell_borne_l_evaluation_et_les_autres_fiches_s_ecrivent(self):
        """D6 : hors perimetre, la fiche deplacee n'est ni evaluee ni refusee, et
        l'apply borne ecrit la cellule nommee ; nommee, elle est refusee, et nommee."""
        u = self.NON_DEPLACEE
        self.write_registry([self.registre_sain()] + self.registre_deplacee()
                            + [(u, "Title", {"fr": "Titre U", "en": "U en", "ru": "U ru"})])
        # La traduction `ru` de la fiche non deplacee est ABSENTE de la cible : un INSERT.
        perimetre = ["--only-cell", f"{u}:Title:fr", "--only-cell", f"{u}:Title:ru"]
        rc, out = self.run_main(perimetre)
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("  FR_SAME: 1", out)
        self.assertIn("  INSERT: 1", out)
        self.assertNotIn("DEPLACEE", out)
        self.assertIn("VERDICT: plan coherent, pret pour --apply", out)
        rc, out = self.run_main(perimetre + ["--apply", "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 0, out[-900:])
        self.assertEqual(len(self.writer_calls), 1, out[-600:])
        ecritures, bases_fr = self.writer_calls[0][0][1], self.writer_calls[0][0][2]
        self.assertEqual([(a["op"], a["entity_guid"], a["field"], a["lang"]) for a in ecritures],
                         [("INSERT", u, "Title", "ru")])
        self.assertEqual(bases_fr, [])
        rc, out = self.run_main(["--only-cell", f"{self.DEPLACEE}:Title:en"])
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("  DEPLACEE: 1", out)
        self.assertIn(f"  - {self.DEPLACEE} Content : base fr = (aucune au registre)"
                      " ; traductions = 1 cellule(s)", out)
        self.assertIn("VERDICT: ECHEC (1 fiche(s) au francais deplace sur la rangee fr-FR "
                      "— l apply les refuse)", out)
        rc, out = self.run_main(["--only-cell", f"{self.DEPLACEE}:Title:en",
                                 "--apply", "--backup-dir", str(self.tmp / "backup-2")])
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn(f"Fiches : {self.DEPLACEE} Content.", out)
        self.assertEqual(len(self.writer_calls), 1, "un second appel du writer : la fiche "
                         "deplacee a ete ecrite")

    # -- D7 : sans dimension fr-FR, la lecture est celle d'avant --------------------------------
    def test_sans_dimension_fr_fr_la_lecture_est_celle_d_avant(self):
        """D7 : la zone n'a pas de dimension fr-FR — aucune fiche ne peut etre lue
        deplacee, et le refus est celui d'avant, a la ligne pres."""
        self.log = self.TargetLog(fr=False)
        self.write_registry([self.registre_sain(),
                             (self.DEPLACEE, "Title", {"fr": "Titre M", "en": "M en"})])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("  FR_MISSING: 1", out)
        self.assertIn("  MISSING_ENTITY_OR_FIELD: 1", out)
        self.assertNotIn("DEPLACEE", out)
        self.assertIn("VERDICT: ECHEC (conflits ou cibles manquantes a arbitrer)", out)
        self.assertNotIn("fr_moved_refused", self.fr_report.read_text(encoding="utf-8"))
        self.assertNotIn("lue(s) sur la rangee fr-FR", out)

    def test_la_dimension_fr_fr_est_resolue_par_zone_et_sans_casse(self):
        """D7 : `fr_dim_by_app` — la dimension fr-FR de la zone de l'app, sous quelque
        casse que sa cle s'ecrive ; une dimension fr-FR d'AUTRE zone ne compte pas.

        Chaque cible est BRANCHEE avant d'etre lue, et l'on verifie qu'elle a servi :
        sans cela, un faux remplace apres le branchement laisse l'outil lire l'ancien —
        le cas de la casse passait ainsi par accident (mesure du 01/01)."""
        def lire_apres_avoir_branche():
            self.mod.EXP.run_query = self.log
            self.log.sqls.clear()
            lu = self.mod.fetch_target(None, {33: 33})["fr_dim_by_app"]
            self.assertTrue(self.log.sqls, "la cible n a pas servi : l outil a lu un autre faux")
            return lu

        self.log = self.TargetLog()
        self.assertEqual(lire_apres_avoir_branche(), {33: 30})
        self.log = self.TargetLog(ext_fr="fr-fr")
        self.assertEqual(lire_apres_avoir_branche(), {33: 30})
        # Meme id (30), mais dans la zone 2 : la zone de l'app 33 n'a pas de fr-FR.
        self.log = self.TargetLog(zone_fr=2)
        self.assertEqual(lire_apres_avoir_branche(), {33: None})
        self.write_registry([self.registre_sain(),
                             (self.DEPLACEE, "Title", {"fr": "Titre M", "en": "M en"})])
        rc, out = self.run_main()
        self.assertNotIn("DEPLACEE", out)
        self.assertIn("  FR_MISSING: 1", out)

    # -- D8 : la regle, cellule par cellule ------------------------------------------------------
    def test_fr_deplacee_lit_l_etat_des_deux_rangees(self):
        """D8 : la regle elle-meme — (sur_fr, deplacee, dim0) pour chaque forme."""
        g = self.DEPLACEE

        def cible(sans_langue, sur_fr, nulle=False, dim=30):
            existing = {}
            if sans_langue is not None:
                existing[(33, g, "Title", 0)] = sans_langue
            if sur_fr is not None:
                existing[(33, g, "Title", dim)] = sur_fr
            return {"existing": existing, "null_base": {(33, g, "Title", 0)} if nulle else set(),
                    "fr_dim_by_app": {33: dim}}

        lire = self.mod.fr_deplacee
        self.assertEqual(lire(cible(None, "Titre M"), 33, g, "Title"), ("Titre M", True, "absente"))
        self.assertEqual(lire(cible("", "Titre VF"), 33, g, "Title"), ("Titre VF", True, "vide"))
        # NULL n'est pas vide (P24-76) : refuse de meme, et dit NULL.
        self.assertEqual(lire(cible("", "Titre NF", nulle=True), 33, g, "Title"),
                         ("Titre NF", True, "NULL"))
        self.assertEqual(lire(cible("Titre E", "Titre E"), 33, g, "Title"), ("Titre E", False, "pleine"))
        self.assertEqual(lire(cible("Titre sans langue 12", "Titre fr-FR 12"), 33, g, "Title"),
                         ("Titre fr-FR 12", True, "pleine"))
        self.assertEqual(lire(cible("Titre U", None), 33, g, "Title"), ("", False, "pleine"))
        self.assertEqual(lire(cible("", None), 33, g, "Title"), ("", False, "vide"))
        self.assertEqual(lire(cible(None, None), 33, g, "Title"), ("", False, "absente"))
        # Pas de dimension fr-FR dans la zone : jamais deplacee, meme si une valeur se
        # trouvait sous l'id 30.
        c = cible(None, "Titre M")
        c["fr_dim_by_app"] = {33: None}
        self.assertEqual(lire(c, 33, g, "Title"), ("", False, "absente"))

    def test_une_cible_sans_cle_fr_dim_se_lit_comme_avant(self):
        """D8 : une cible batie a la main (sans `fr_dim_by_app`, comme celles de ce banc
        d'avant W2-123) se lit comme une cible sans dimension fr-FR — pas de plantage."""
        g = self.DEPLACEE
        en = self.dim_de("en")
        cible = {"existing": {(33, g, "Title", 0): "Titre M", (33, g, "Title", 30): "Autre francais",
                             (33, g, "Title", en): "M en"},
                 "null_base": set(), "lang_dim_by_app": {33: {"en": en}},
                 "existing_vid": {}, "entities": {(33, g): 15012}}
        fr_plan = [{"app_id": 33, "content_type": "Content", "entity_guid": g, "field": "Title",
                    "lang": "fr", "value": "Titre M"}]
        plan = [dict(fr_plan[0], lang="en", value="M en")]
        self.assertEqual([a["op"] for a in self.mod.compute_fr_actions(fr_plan, cible, {33: 33}, set())],
                         ["FR_SAME"])
        self.assertEqual([a["op"] for a in self.mod.compute_actions(plan, cible, {33: 33})],
                         ["SKIP_SAME"])
        # La cle presente : les deux rangees portent un francais DIFFERENT — refuse, et dit.
        cible["fr_dim_by_app"] = {33: 30}
        fr = self.mod.compute_fr_actions(fr_plan, cible, {33: 33}, set())
        self.assertEqual([(a["op"], a["db_value"], a["dim0"], a["fr_dim"]) for a in fr],
                         [("FR_DEPLACEE", "Autre francais", "pleine", 30)])
        tr = self.mod.compute_actions(plan, cible, {33: 33})
        self.assertEqual([(a["op"], a["db_value"], a["dim0"]) for a in tr],
                         [("DEPLACEE", "Autre francais", "pleine")])

    # -- D9 : la carte d'apps lit le francais de meme --------------------------------------------
    def test_la_carte_compte_le_francais_lu_sur_la_rangee_fr_fr(self):
        """D9 : « fr reconnu » compte la cellule reconnue par la seule rangee fr-FR ; la
        ligne le dit ; la preuve porte le nombre — et rien sans elle."""
        self.write_registry([self.registre_sain()] + self.registre_deplacee())
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("app 33 -> 33 (fr reconnu 2/3 ; candidats 33:2/3)", out)
        self.assertIn("    dont 1 lue(s) sur la rangee fr-FR (fiches enregistrees depuis l "
                      "ecran d edition du site)", out)
        self.assertEqual(self.rapport()["app_map"], [{
            "registry_app": 33, "target_app": 33, "matched": "2/3",
            "candidats": [{"app": 33, "cells_fr": 3, "matched": 2, "overlap_guids": 8}],
            "lus_sur_fr_fr": 1}])
        # Temoin de l'autre branche : aucune cellule du registre ne correspond a une
        # fiche deplacee — ni ligne, ni cle.
        self.write_registry([self.registre_sain(),
                             (self.NON_DEPLACEE, "Title", {"fr": "Titre U"})])
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("app 33 -> 33 (fr reconnu 2/2 ; candidats 33:2/2)", out)
        self.assertNotIn("lue(s) sur la rangee fr-FR", out)
        self.assertNotIn("lus_sur_fr_fr", self.rapport()["app_map"][0])

    def test_une_app_dont_tout_le_francais_est_deplace_n_est_pas_refusee_par_g2(self):
        """D9 : la lecture d'avant ne reconnaissait AUCUN contenu fr d'une telle app —
        G2 refusait la carte, avant toute lecture des fiches (temoin : la copie aveugle)."""
        tout_deplace = [(self.DEPLACEE, "Title", {"fr": "Titre M"})]
        self.write_registry(tout_deplace)
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("app 33 -> 33 (fr reconnu 1/1 ; candidats 33:1/1)", out)
        self.assertIn("  FR_DEPLACEE: 1", out)
        sortie, charge, out_m, _ = self.run_copy(
            [("elif not any(valeurs) and fr in sur_fr.get((g, f), ()):", "elif False:")],
            registry=tout_deplace)
        self.assertEqual(sortie, "refus", (sortie, charge))
        self.assertIn("REFUS (G2): app 33 — aucun contenu fr reconnu chez le candidat vainqueur",
                      str(charge))

    def test_la_requete_de_la_carte_demande_les_deux_rangees(self):
        """D9 : le faux sert toujours les deux rangees — seule l'epingle sur le texte
        de la requete prouve que l'outil les DEMANDE. Sans elle, un outil dont la
        requete ne lirait plus la rangee fr-FR passerait tout le banc."""
        self.write_registry([self.registre_sain()] + self.registre_deplacee())
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        requetes = [s for s in self.log.sqls if "ct.Name IN" in s and "vd.ValueId IS NULL" in s]
        self.assertEqual(len(requetes), 1, len(requetes))
        self.assertIn("LEFT JOIN TsDynDataDimension dd ON dd.DimensionId = vd.DimensionId",
                      requetes[0])
        self.assertIn("dd.ExternalKey AS dext", requetes[0])
        self.assertIn("(vd.ValueId IS NULL OR LOWER(dd.ExternalKey) = N'fr-fr')", requetes[0])

    # -- D10 : mutants ---------------------------------------------------------------------------
    def test_mutant_lecture_aveugle_base_absente(self):
        """La copie qui ne lit pas la rangee fr-FR rend la lecture d'AVANT — le cas
        reel epingle l'autre lecture, sur le meme registre."""
        self.write_registry([self.registre_sain()] + self.registre_deplacee())
        rc, out = self.run_main()
        self.assertIn("  FR_DEPLACEE: 2", out)
        sortie, charge, out_m, _ = self.run_copy(
            [('return (sur_fr, bool(sur_fr), "absente")', 'return (sur_fr, False, "absente")')])
        self.assertEqual(sortie, "ok", charge)
        self.assertIn("  FR_MISSING: 2", out_m)
        self.assertIn("  MISSING_ENTITY_OR_FIELD: 1", out_m)
        self.assertNotIn("FR_DEPLACEE", out_m)
        self.assertIn("VERDICT: ECHEC (conflits ou cibles manquantes a arbitrer)", out_m)

    def test_mutant_lecture_aveugle_base_vide(self):
        """Une base VIDE sans langue et un francais sur fr-FR : fiche deplacee. La copie
        qui ne regarde que la base absente la promet en reecriture (FR_DRIFT) : le
        writer ecrirait un francais sans langue a cote de celui de la rangee fr-FR."""
        self.write_registry([self.registre_sain(),
                             (self.VIDE_ET_FR, "Title", {"fr": "Titre VF du registre"})])
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("  FR_DEPLACEE: 1", out)
        self.assertIn(f"  - {self.VIDE_ET_FR} Content : base fr = Title "
                      f"(registre {len('Titre VF du registre')}c, lu fr-FR {len('Titre VF')}c)"
                      " ; traductions = 0 cellule(s)", out)
        sortie, charge, out_m, _ = self.run_copy(
            [('return (sur_fr, bool(sur_fr), "vide")', 'return (sur_fr, False, "vide")')])
        self.assertEqual(sortie, "ok", charge)
        self.assertIn("  FR_DRIFT: 1", out_m)
        self.assertIn("+ 1 REECRITURE(S) de base fr", out_m)
        self.assertNotIn("FR_DEPLACEE", out_m)

    def test_mutant_lecture_qui_declare_deplacee_une_base_egale(self):
        """Le meme francais sur les deux rangees : rien n'a bouge. La copie qui
        declare deplacee toute base pleine refuse une fiche saine."""
        self.write_registry([self.registre_sain(), (self.MEME, "Title", {"fr": "Titre E"})])
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out[-900:])
        self.assertIn("  FR_SAME: 2", out)
        sortie, charge, out_m, _ = self.run_copy(
            [('return (sur_fr, bool(sur_fr) and sur_fr != base, "pleine")',
              'return (sur_fr, bool(sur_fr), "pleine")')])
        self.assertEqual(sortie, "ok", charge)
        self.assertIn("  FR_DEPLACEE: 1", out_m)
        self.assertNotEqual(charge, 0, "la copie a rendu un plan coherent")

    def test_mutant_verdict_sans_nom(self):
        """Sans son verdict a lui, le dry-run parle de « cibles manquantes » — ce que
        la fiche n'est pas."""
        self.write_registry([self.registre_sain()] + self.registre_deplacee())
        rc, out = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("VERDICT: ECHEC (1 fiche(s) au francais deplace sur la rangee fr-FR "
                      "— l apply les refuse)", out)
        sortie, charge, out_m, _ = self.run_copy([(
            'if deplacees and not (conflicts or missing or fr_missing or fr_null):\n'
            '                # La cause est NOMMEE quand elle est seule (W2-123)',
            'if False:\n                # La cause est NOMMEE quand elle est seule (W2-123)')])
        self.assertEqual((sortie, charge), ("ok", 1))
        self.assertNotIn("VERDICT: ECHEC (1 fiche(s) au francais deplace", out_m)
        self.assertIn("VERDICT: ECHEC (conflits, cibles manquantes, bases fr NULL ou fiches au "
                      "francais deplace a arbitrer)", out_m)

    def test_mutant_apply_qui_laisse_passer(self):
        """Sans le refus de l'apply, la copie cree le dossier de sauvegarde et appelle
        le writer sur un plan qui porte une fiche deplacee."""
        self.write_registry([self.registre_sain()] + self.registre_deplacee())
        rc, out = self.run_main(["--apply", "--backup-dir", str(self.tmp / "backup")])
        self.assertEqual(rc, 1, out[-900:])
        self.assertIn("REFUS d'appliquer: 1 fiche(s) au francais deplace", out)
        sortie, charge, out_m, appels = self.run_copy([(
            '    if deplacees:\n        # W2-123 : refuse AVANT tout dossier de sauvegarde',
            '    if False:\n        # W2-123 : refuse AVANT tout dossier de sauvegarde')],
            extra=["--apply", "--backup-dir", str(self.tmp / "backup-mutant")])
        self.assertEqual(sortie, "ok", charge)
        self.assertNotIn("REFUS d'appliquer: 1 fiche(s) au francais deplace", out_m)
        self.assertTrue((self.tmp / "backup-mutant").exists(),
                        "attendu : la copie a cree le dossier de sauvegarde")
        self.assertNotEqual(appels, [], "attendu : la copie a appele le writer")


if __name__ == "__main__":
    unittest.main(verbosity=2)
