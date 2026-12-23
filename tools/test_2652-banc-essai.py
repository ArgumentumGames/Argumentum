#!/usr/bin/env python3
"""Banc hors ligne de tools/2652-banc-essai.py (#2652, P24-142), bibliothèque standard seule.

    python -I tools/test_2652-banc-essai.py

Chaque vérification est jouée sur l'outil tel quel, où elle doit passer, puis sur des copies en mémoire
où une seule règle est cassée : au moins une vérification doit alors échouer. Une règle cassée que
personne ne remarque met le banc à 1, et son nom est affiché. Les votes sont inventés ; seule la dernière
vérification lit de vraies données, la taxonomie et les paquets du dépôt.
"""
import contextlib
import io
import itertools
import json
import sys
import tempfile
import types
from pathlib import Path

ICI = Path(__file__).resolve().parent
OUTIL = ICI / "2652-banc-essai.py"
SOURCE = OUTIL.read_text(encoding="utf-8")


def charger(source=SOURCE):
    m = types.ModuleType("banc_essai")
    m.__file__ = str(OUTIL)
    exec(compile(source, str(OUTIL), "exec"), m.__dict__)
    return m


# --- données inventées -----------------------------------------------------------------------------

A, B, C = "Appel à l’ennui", "Bouc émissaire", "Coup de théâtre"
PAQUETS = {"1": {"titre": "essai", "cartes": [A, B, C]}, "2": {"titre": "suite", "cartes": [A, B]}}
NIVEAUX = {"appel à l'ennui": 1, "bouc émissaire": 4, "coup de théâtre": 8}
ENTETES = ["Horodateur", "Adresse e-mail", "Laquelle est la plus facile à placer ?", "Et la plus dure ?"]
INTRUS = "quelquun@exemple.org"


def export(votes, entetes=ENTETES, sep=","):
    """Un export de formulaire : date, adresse, puis les réponses de chaque ligne."""
    def champ(v):
        return '"%s"' % v.replace('"', '""') if any(c in v for c in (sep, '"', "\n")) else v
    lignes = [entetes] + [["08/01/2027 10:00:00", INTRUS, *v] for v in votes]
    return "\r\n".join(sep.join(champ(c) for c in ligne) for ligne in lignes).encode("utf-8")


def rapport(m, votes, paquets=PAQUETS, niveaux=NIVEAUX, semaine="1", **options):
    entetes = options.pop("entetes", ENTETES)
    return m.depouiller([(semaine, "essai.csv", export(votes, entetes))], paquets, niveaux, **options)


def ligne_de(texte, carte):
    trouvees = [l for l in texte.splitlines() if l.startswith(f"| {carte} |")]
    assert len(trouvees) == 1, (carte, trouvees)
    return [c.strip() for c in trouvees[0].strip("|").split("|")]


def refuse(m, extrait, appel):
    try:
        appel()
    except m.Refus as refus:
        assert extrait in str(refus), f"refus sans « {extrait} » : {refus}"
        return
    raise AssertionError(f"accepté, alors qu'il fallait refuser ({extrait})")


# --- vérifications ---------------------------------------------------------------------------------

def compte_les_votes(m):
    t = rapport(m, [[A, C]] * 3 + [[B, C]] * 2 + [[A, B]])
    assert ligne_de(t, A)[1:5] == ["1", "6", "4", "0"], ligne_de(t, A)
    assert ligne_de(t, B)[1:5] == ["4", "6", "2", "1"], ligne_de(t, B)
    assert ligne_de(t, C)[1:5] == ["8", "6", "0", "5"], ligne_de(t, C)
    assert "6 réponse(s) retenue(s)." in t


def ecarte_les_reponses_inutilisables(m):
    t = rapport(m, [[A, C], [B, B], ["", ""], [" ", ""], [B, ""], ["", B], [B, " "]])
    assert ("1 réponse(s) retenue(s) ; écartées : 1 avec la même carte aux deux questions, "
            "3 à une seule des deux questions, 2 sans choix.") in t
    assert ligne_de(t, B)[2:5] == ["1", "0", "0"]


def ne_classe_pas_une_question_sautee(m):
    """Trente « facile » sans aucune « dure » : la question sautée n'est pas une voix opposée absente."""
    t = rapport(m, [[A, ""]] * 30)
    assert "plutôt" not in t.split("## Comment lire")[0] and "Aucune réponse exploitable" in t
    assert ligne_de(t, A)[2:5] == ["0", "0", "0"]
    t = rapport(m, [[A, C]] * 15 + [[A, ""]] * 30)
    assert ligne_de(t, A)[2:4] == ["15", "15"] and ligne_de(t, A)[-1] == "trop peu de réponses"


def arrete_sur_une_carte_inconnue(m):
    refuse(m, "2 vote(s) pour une carte absente du paquet : « coup de théâtre » (2 ; réponse n° 2, 3)",
           lambda: rapport(m, [[A, B], [C, A], [A, C.upper()]], semaine="2"))


def ne_recopie_pas_le_texte_libre_d_un_refus(m):
    libre = f"autre : voir mon mail {INTRUS}"
    refuse(m, "un texte qui n'est pas une carte du jeu (1 ; réponse n° 2)", lambda: rapport(m, [[A, C], [libre, C]]))
    try:
        rapport(m, [[A, C], [libre, C]])
    except m.Refus as refus:
        assert INTRUS not in str(refus) and "voir mon mail" not in str(refus)
    refuse(m, "(7 ; réponse n° 1, 2, 3, 4, 5…)", lambda: rapport(m, [[libre, C]] * 7))


def previent_quand_la_tete_n_est_pas_nette(m):
    """31 réponses où chaque tête a aussi des voix contraires : la phrase est juste, le classement non."""
    t = rapport(m, [[A, C]] * 7 + [[B, C]] * 6 + [[C, B]] * 18)
    assert "la plus facile à placer : Coup de théâtre (18 voix) ; la plus dure : Bouc émissaire (18 voix)." in t
    assert ("⚠ Avant de publier : en tête, mais sans écart net : Coup de théâtre (18 fois la plus facile, 13 fois la plus dure) ; "
            "Bouc émissaire (6 fois la plus facile, 18 fois la plus dure).") in t
    assert "Avant de publier" not in rapport(m, [[A, C]] * 40)
    assert "Avant de publier" not in rapport(m, [[A, C], [C, A]]), "sous le minimum, la phrase porte déjà sa réserve"


def nomme_les_colonnes_non_lues(m):
    t = rapport(m, [[A, C, B]], entetes=ENTETES + ["Laquelle vous a fait le plus sourire ?"])
    assert "Colonnes de l'export non lues : Horodateur | Adresse e-mail | Laquelle vous a fait le plus sourire ?\n" in t
    assert "drôle" not in t


def reconnait_un_titre_malgre_sa_forme(m):
    import unicodedata
    t = rapport(m, [["appel à l'ennui", unicodedata.normalize("NFD", C)], [" Appel  à\u00a0l’ennui ", C.upper()]])
    assert ligne_de(t, A)[3] == "2" and ligne_de(t, C)[4] == "2"


def lit_les_deux_separateurs(m):
    entetes = ["Horodateur", "Adresse", "La plus facile, à table ?", "La plus dure, à table ?"]
    for sep in (",", ";", "\t"):
        octets = b"\xef\xbb\xbf" + export([[A, C]], entetes, sep)
        assert m.lire_csv(octets, "x")[0] == entetes, sep
        t = m.depouiller([("1", "x", octets)], PAQUETS, NIVEAUX)
        assert ligne_de(t, A)[3] == "1", sep


def refuse_un_fichier_illisible(m):
    refuse(m, "pas en UTF-8", lambda: m.lire_csv("Réponse,Énigme".encode("cp1252"), "x"))
    refuse(m, "aucune colonne", lambda: m.lire_csv(b"", "x"))
    refuse(m, "aucune colonne", lambda: m.lire_csv(b"une seule colonne\r\nvaleur", "x"))


def refuse_un_intitule_ambigu(m):
    double = ["Date", "Adresse", "La plus facile ?", "Trop facile, ce jeu ?", "La plus dure ?"]
    refuse(m, "2 colonne(s) pour la question « facile »", lambda: rapport(m, [[A, B, C]], entetes=double))
    t = rapport(m, [[A, B, C]], entetes=double, imposees={"facile": "la plus facile ?"})
    assert ligne_de(t, A)[3] == "1" and ligne_de(t, B)[3] == "0"
    refuse(m, "0 colonne(s) pour la question « dure »",
           lambda: rapport(m, [[A, C]], entetes=["Date", "Adresse", "La plus facile ?", "Autre"]))
    refuse(m, "un même intitulé porte deux questions",
           lambda: rapport(m, [[A, C]], entetes=["Date", "Adresse", "La plus facile ou la plus dure ?", "Autre"]))


def lit_la_question_facultative(m):
    entetes = ENTETES + ["Et celle qui vous fait le plus rire ?"]
    t = rapport(m, [[A, C, B], [A, C, ""]], entetes=entetes)
    assert ligne_de(t, B)[5] == "1" and "la plus drôle : Bouc émissaire (1 voix)" in t
    assert "drôle" not in rapport(m, [[A, C]])


def calcule_le_hasard_juste(m):
    """Contre toutes les suites de pile ou face possibles, pas contre une autre formule."""
    for n in range(0, 11):
        ecarts = [abs(2 * sum(s) - n) for s in itertools.product((0, 1), repeat=n)]
        for facile in range(n + 1):
            attendu = sum(e >= abs(2 * facile - n) for e in ecarts) / 2 ** n
            assert abs(m.hasard(facile, n - facile) - attendu) < 1e-12, (facile, n)


def ne_classe_rien_sans_assez_de_reponses(m):
    t = rapport(m, [[A, C]] * 29)
    assert ligne_de(t, A)[-1] == "trop peu de réponses" and "aucune carte n'est classée" in t
    assert "Peu de réponses" in t
    t = rapport(m, [[A, C]] * 30)
    assert ligne_de(t, A)[-1] == "plutôt facile" and ligne_de(t, C)[-1] == "plutôt dure"
    assert ligne_de(t, B)[-1] == "au milieu, ou partagée" and "Peu de réponses" not in t


def partage_le_risque_entre_les_cartes(m):
    """8 voix contre 1 : 3,9 % de chances au hasard. Assez pour une carte seule, pas pour trois."""
    assert 0.05 / 3 < m.hasard(8, 1) < 0.05
    assert m.lecture(8, 1, 30, 3, 30) == "au milieu, ou partagée"
    assert m.lecture(8, 1, 30, 1, 30) == "plutôt facile"
    assert m.lecture(1, 8, 30, 1, 30) == "plutôt dure"


def signale_le_desaccord_avec_les_auteurs(m):
    t = rapport(m, [[C, A]] * 40)
    assert ("Les joueurs et les auteurs ne sont pas d'accord : Coup de théâtre (niveau 8, plutôt facile) ; "
            "Appel à l’ennui (niveau 1, plutôt dure).") in t
    assert "Aucun désaccord net" in rapport(m, [[A, C]] * 40)


def parle_autrement_des_cartes_de_meme_niveau(m):
    egaux = dict.fromkeys(NIVEAUX, 4)
    t = rapport(m, [[A, C]] * 40, niveaux=egaux)
    assert "Toutes ces cartes ont le niveau 4. Les joueurs les séparent pourtant : Appel à l’ennui (plutôt facile) ; " in t
    assert "ne les séparent pas nettement non plus" in rapport(m, [[A, C], [C, A]] * 20, niveaux=egaux)


def publie_les_egalites(m):
    t = rapport(m, [[A, C], [B, C]])
    assert ("**À publier** : Sur 2 réponses, la plus facile à placer : Appel à l’ennui et Bouc émissaire "
            "(1 voix, à égalité) ; la plus dure : Coup de théâtre (2 voix).") in t
    assert "Aucune réponse exploitable" in rapport(m, [])


def cumule_les_cartes_revues(m):
    exports = [("1", "a", export([[A, C]] * 20)), ("2", "b", export([[A, B]] * 15))]
    t = m.depouiller(exports, PAQUETS, NIVEAUX)
    revues = t.split("## Cartes montrées plusieurs semaines")[1]
    assert ligne_de(revues, A) == [A, "1, 2", "35", "35", "0", "plutôt facile"]
    assert C not in revues and "ne compare pas au niveau des auteurs" in revues
    refuse(m, "donnée deux fois", lambda: m.depouiller([exports[0], exports[0]], PAQUETS, NIVEAUX))
    refuse(m, "aucun paquet de ce nom", lambda: m.depouiller([("9", "a", exports[0][2])], PAQUETS, NIVEAUX))


def ne_recopie_ni_adresse_ni_date(m):
    for t in (rapport(m, [[A, C]] * 40), rapport(m, [[A, C]])):
        assert INTRUS not in t and "exemple.org" not in t and "2027" not in t


def controle_les_paquets(m):
    def defauts(*cartes, niveaux=NIVEAUX):
        return " | ".join(m.verifier_paquets({"7": {"titre": "x", "cartes": list(cartes)}}, niveaux))
    assert defauts(A, B, C) == ""
    assert "« Inventée » n'est pas le titre" in defauts(A, "Inventée")
    assert "y est deux fois" in defauts(A, B, A)
    assert "moins de deux cartes" in defauts(A)
    assert "n'a pas de niveau" in defauts(A, B, niveaux={**NIVEAUX, "bouc émissaire": None})


def lit_le_niveau_des_seules_cartes_du_jeu(m):
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "t.csv"
        f.write_text("text_fr,carte,niveau,depth_max4\nDans le jeu,1,7,2\nSans niveau,2,,3\nHors jeu,,5,4+\n", encoding="utf-8-sig")
        assert m.lire_niveaux(f) == {"dans le jeu": 7, "sans niveau": None}


def rend_un_code_de_sortie(m):
    def lancer(*args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            return m.main(list(args)), out.getvalue(), err.getvalue()
    with tempfile.TemporaryDirectory() as d:
        paquets, reponses, sortie = Path(d) / "p.json", Path(d) / "r.csv", Path(d) / "bilan.md"
        paquets.write_text(json.dumps({"1": {"titre": "x", "cartes": ["Homme de paille", "Tu quoque"]}}), encoding="utf-8")
        reponses.write_bytes(export([["Homme de paille", "Tu quoque"]]))
        assert lancer("--paquets", str(paquets), "--reponses", f"1={reponses}", "--sortie", str(sortie))[0] == 0
        assert ligne_de(sortie.read_text(encoding="utf-8"), "Homme de paille")[1:5] == ["1", "1", "1", "0"]
        for args, extrait in ((("--reponses", "1=absent.csv"), "un fichier qui existe"), ((), "aucun export"),
                              (("--reponses", f"1={reponses}", "--minimum", "0"), "au moins 1")):
            code, out, err = lancer("--paquets", str(paquets), *args)
            assert code == 1 and extrait in err and not out, (args, code, err)


def les_vrais_paquets_sont_dans_le_jeu(m):
    paquets, niveaux = m.lire_paquets(m.PAQUETS), m.lire_niveaux()
    assert m.verifier_paquets(paquets, niveaux) == []
    assert [len(p["cartes"]) for p in paquets.values()] == [6, 6, 7]
    assert {niveaux[m.cle(c)] for c in paquets["3"]["cartes"]} == {4}, "la semaine 3 compare des cartes de même niveau"
    for p in paquets.values():
        assert p["cartes"] == sorted(p["cartes"], key=m.sans_accent), "l'ordre montré est l'ordre alphabétique"


VERIFICATIONS = [v for v in list(globals().values()) if isinstance(v, types.FunctionType)
                 and v.__name__ not in ("charger", "export", "rapport", "ligne_de", "refuse")]


# --- une règle cassée à la fois --------------------------------------------------------------------

MUTANTS = [
    ("apostrophe", '.replace("\\u2019", "\'")', ""),
    ("espace-insecable", '" ".join(texte.split()).casefold()', "texte.casefold()"),
    ("forme-unicode", 'unicodedata.normalize("NFC", texte or "")', '(texte or "")'),
    ("bom", '"utf-8-sig")\n    except', '"utf-8")\n    except'),
    ("separateur-premier-venu", "max(lectures, key=lambda rs: len(rs[0]) if rs else 0)", "lectures[0]"),
    ("intitule-ambigu", "if len(candidates) == 1:", "if candidates:"),
    ("intitule-double", "if len(set(colonnes.values())) != len(colonnes):", "if False:"),
    ("intitule-impose", "if imposees.get(question):", "if False:"),
    ("contradiction-comptee", 'elif choix["facile"] == choix["dure"]:', "elif False:"),
    ("incomplete-retenue", '        elif "facile" not in choix or "dure" not in choix:\n            bilan["incompletes"] += 1\n'
     '        elif choix["facile"] == choix["dure"]:', '        elif choix.get("facile") == choix.get("dure"):'),
    ("texte-libre-recopie", 'f"« {v} »" if v in jeu else', 'f"« {v} »" if True else'),
    ("tete-sans-reserve", "    if incertaines:\n", "    if False:\n"),
    ("reserve-toujours", '!= attendu:', '!= "":'),
    ("reserve-sous-le-minimum", 'if bilan["retenues"] < minimum:\n        return []', 'if False:\n        return []'),
    ("colonne-perdue", "    if non_lues:\n", "    if False:\n"),
    ("carte-inconnue-ignoree", "    if inconnues:\n", "    if False:\n"),
    ("vides-comptees", 'if "facile" not in choix and "dure" not in choix:', "if False:"),
    ("unilateral", "min(1.0, 2 * sum(", "min(1.0, sum("),
    ("queue-stricte", "range(min(facile, dure) + 1)", "range(min(facile, dure))"),
    ("minimum-decale", "if montree < minimum:", "if montree <= minimum:"),
    ("risque-non-partage", "> RISQUE / nb_cartes", "> RISQUE"),
    ("sens-inverse", 'return "plutôt facile" if facile > dure', 'return "plutôt facile" if facile < dure'),
    ("desaccord-inverse", 'verdict == "plutôt facile" and niveau > milieu', 'verdict == "plutôt facile" and niveau < milieu'),
    ("desaccord-dure", 'verdict == "plutôt dure" and niveau < milieu', 'verdict == "plutôt dure" and niveau > milieu'),
    ("meme-niveau", "elif len(set(du_paquet)) == 1:", "elif False:"),
    ("egalite-tue", '", à égalité" if len(cartes) > 1 else ""', '""'),
    ("peu-de-reponses", "    if n < minimum:\n        phrase +=", "    if False:\n        phrase +="),
    ("semaine-double", "        if semaine in resultats:\n", "        if False:\n"),
    ("cumul-de-tout", 'if len(c["semaines"]) > 1]', 'if c["semaines"]]'),
    ("fuite-de-la-ligne", "        resultats[semaine] = compter(", "        lignes += [str(rangees)]\n        resultats[semaine] = compter("),
    ("profondeur-pour-niveau", 'int(r["niveau"]) if r["niveau"].strip()', 'int(r["depth_max4"][0]) if r["depth_max4"].strip()'),
    ("noeuds-hors-jeu", 'for r in csv.DictReader(f) if r["carte"].strip()}', "for r in csv.DictReader(f)}"),
    ("carte-hors-jeu", "if cle(c) not in niveaux]", "if False]"),
    ("carte-en-double", "if cle(c) in cles[:i]]", "if False]"),
    ("sans-niveau", "if cle(c) in niveaux and niveaux[cle(c)] is None]", "if False]"),
    ("code-de-sortie", "file=sys.stderr)\n        return 1", "file=sys.stderr)\n        return 0"),
    ("minimum-nul", "if a.minimum < 1:", "if False:"),
]


def echecs(m):
    rouges = []
    for verification in VERIFICATIONS:
        try:
            verification(m)
        except Exception as e:  # une exception imprévue est un échec comme un autre
            rouges.append((verification.__name__, e))
    return rouges


def main():
    rouges = echecs(charger())
    for nom, e in rouges:
        print(f"ECHEC {nom} : {type(e).__name__}: {e}")
    survivants = []
    for nom, avant, apres in MUTANTS:
        if SOURCE.count(avant) != 1:
            survivants.append(nom)
            print(f"ECHEC règle {nom} : le texte à casser est présent {SOURCE.count(avant)} fois au lieu d'une")
        elif not echecs(charger(SOURCE.replace(avant, apres))):
            survivants.append(nom)
            print(f"ECHEC règle {nom} : cassée, et personne ne le remarque")
    print(f"BANC : {len(VERIFICATIONS) - len(rouges)}/{len(VERIFICATIONS)} vérifications passent ; "
          f"{len(MUTANTS) - len(survivants)}/{len(MUTANTS)} règles cassées sont remarquées")
    return 1 if rouges or survivants else 0


if __name__ == "__main__":
    for flux in (sys.stdout, sys.stderr):
        flux.reconfigure(encoding="utf-8")
    sys.exit(main())
