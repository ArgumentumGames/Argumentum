#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Garde de la forme des guillemets des articles du site en espagnol, en arabe et en portugais
(#2471, P24-194) : «mot» collé en espagnol et en arabe, “mot” collé en portugais.

    python -I tools/test_2471-p24-194-guillemets-articles.py [--registry F]
    python -I tools/test_2471-p24-194-guillemets-articles.py --self-test

POURQUOI. La forme des guillemets est une convention de la langue, pas une préférence de
style : l'espagnol et l'arabe collent (`«mot»`), le portugais emploie le guillemet courbe
(`“mot”`) — la forme des six premiers articles, et celle que fixe pour l'espagnol et le
portugais `tools/2227-guillemets-en-pt-es.py`, l'outil de référence du projet. Deux grains ont
dévié sans que personne ne regarde les guillemets : #2761 a mis l'espace insécable *dedans* en
espagnol, et #2766 (P24-188) a fait de même en arabe, « comme en es et pt », au lieu de
l'enlever ailleurs : 42 paires (21 en espagnol, 21 en arabe) sont restées avec une espace
intérieure dans les articles 7, 8 et 9. Le portugais, lui, y était écrit `« »` avec l'insécable
(21 paires), là où sa forme est `“ ”`. Rien ne les voyait : le contrat
`tools/2495-six-pages-fr-check.py` épingle le `fr` cellule par cellule et résume les sept autres
colonnes dans un digest, qu'on ré-épingle à chaque traduction.

LA SOURCE. Le registre `docs/dnn-localization/eav-content.csv` (ce que la pose écrit dans le
site), lu dans le checkout : std-lib seule, hors ligne, aucun artefact, aucune base. Rien n'est
écrit.

LE PÉRIMÈTRE. Les rangées d'articles : `content_type` = `News`, champs `Title`, `Teaser` et
`Content` — le périmètre de l'outil de référence (lui, sur 21 cellules des sept premiers
articles). Les langues jugées sont `es`, `ar` et `pt`.

RÈGLE 1 — PAS D'ESPACE INTÉRIEURE. Dans une paire de guillemets d'une cellule d'article, en
espagnol, en arabe ou en portugais, le premier et le dernier caractère ne sont pas une espace.
Une espace insécable (U+00A0) en est une comme une espace ordinaire (U+0020) : le défaut de
#2761 et de #2766 est un U+00A0.

RÈGLE 2 — LA FORME DU PORTUGAIS. Une cellule d'article en portugais ne porte aucune paire
`« »` : sa forme est `“ ”`, celle que fixe `fix_pt` dans l'outil de référence. La paire est lue
quelle que soit son espace intérieure : c'est la forme qui est en faute, et un `« mot »` en
portugais est UN écart, de forme. Les autres langues jugées n'ont pas de règle de forme : en
espagnol, l'outil de référence la fixe aussi (`fix_es`), et le registre n'en porte aucun écart
au jour de la garde ; en arabe, aucun outil de référence ne la fixe.

COMMENT SE LIT UNE PAIRE. Le texte rendu : balises ôtées, entités HTML décodées (le registre
écrit `&laquo;` dans certaines cellules), NFC. Une paire est le texte entre un ouvrant et le
fermant qui suit. Si les ouvrants et les fermants d'une forme ne se rejoignent pas, la garde ne
conclut pas : elle ne sait pas apparier, elle ne devine pas.

CE QUE LA GARDE NE VOIT PAS (dit ici pour ne pas être lu comme un vert)
  - la colonne `fr`, qui garde son espace insécable (convention française) et que le contrat
    `2495` vérifie sur toute la colonne ;
  - l'anglais, le russe, le persan et le chinois : aucun outil de référence ne fixe leur forme
    (le chinois des articles mêle `“ ”` et `《 》` — mesuré, non jugé) ;
  - un `“ ”` en espagnol ou en arabe : seule la forme portugaise a une règle de forme ;
  - les rangées qui ne sont pas des articles : l'intro de la page des règles (app 33,
    `3B1B930B…|Text`) porte `« … »` avec une espace ordinaire en espagnol et en arabe comme
    dans les six autres langues — une page à part, hors du périmètre de l'outil de référence ;
    elle est signalée dans la fiche du grain, pas corrigée par cette garde ;
  - un guillemet à l'intérieur d'un `<code>` : la garde lit le texte rendu, et l'ouvre comme
    tout le reste, alors que l'outil de référence laisse `<code>…</code>` tel quel (aucun cas
    dans le registre au jour de la garde) ;
  - le rendu de la page servie : aucune base n'est lue, aucun site n'est demandé.

SORTIES. 0 : vert. 1 : au moins un écart (`ECART règle 1 | clé | détail`, `ECART règle 2 |
clé | détail`). 2 : l'instrument ne voit pas (`INSTRUMENT : …` — colonne absente, aucun
article, aucune paire de guillemets, guillemets non appariables) : ce n'est jamais lu comme un
vert.

L'AUTO-TEST (--self-test) joue les deux règles sur des données synthétiques (deux articles, une
rangée qui n'est pas un article, un champ d'article hors périmètre), exige de chaque mutant
qu'il rougisse sur SA règle, à la clé attendue, et de chaque règle neutralisée qu'elle laisse
son mutant vert. L'avant-dernier contrôle porte sur le comptage d'une paire de l'autre forme ;
le dernier, sur le registre du dépôt : il doit être vert.
Un contrôle qui échoue sort en 1 ; le nombre de contrôles joués s'imprime.
"""

import argparse
import csv
import html
import io
import pathlib
import re
import sys
import unicodedata

REGISTRE = "docs/dnn-localization/eav-content.csv"
LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
LANGS_JUGEES = ("es", "ar", "pt")
# La forme de chaque langue jugée : l'ouvrant et le fermant. Le courbe est écrit par échappement.
OUVRE, FERME = "«", "»"
COURBE_OUVRE, COURBE_FERME = "\u201c", "\u201d"
FORMES = {"es": (OUVRE, FERME), "ar": (OUVRE, FERME), "pt": (COURBE_OUVRE, COURBE_FERME)}
# La forme qui n'est pas celle de la langue : une paire de cette forme dans une cellule de la
# langue est un écart de forme (règle 2). Le portugais seul.
AUTRES_FORMES = {"pt": (OUVRE, FERME)}
COLONNES = ("key", "content_type", "entity_guid", "field") + LANGS
ARTICLE = "News"
CHAMPS = ("Title", "Teaser", "Content")
BALISE = re.compile(r"<[^>]+>", re.S)


def nfc(texte):
    return unicodedata.normalize("NFC", texte)


def rendu(texte):
    """Le texte rendu : balises ôtées, entités décodées, NFC."""
    return nfc(html.unescape(BALISE.sub("", texte or "")))


def nature(caractere):
    """Le nom d'un caractère d'espace : `U+00A0`, `U+0020`… — une espace insécable ne se voit pas."""
    return "U+%04X" % ord(caractere)


def et(noms):
    """Une énumération lisible : `es, ar et pt`."""
    return ", ".join(noms[:-1]) + " et " + noms[-1] if len(noms) > 1 else noms[0]


def paires_de(texte, forme):
    """Les paires d'une forme de guillemets dans un texte : (contenus, ouvrants, fermants)."""
    ouvre, ferme = forme
    segs, i, ouvrants, fermants = [], 0, 0, 0
    while True:
        a = texte.find(ouvre, i)
        if a < 0:
            break
        ouvrants += 1
        b = texte.find(ferme, a + 1)
        if b < 0:
            break
        fermants += 1
        segs.append(texte[a + 1:b])
        i = b + 1
    return segs, ouvrants, fermants


def lire_csv(chemin):
    """Les rangées d'un CSV du dépôt, en-tête compris. Décodage UTF-8, BOM toléré."""
    texte = chemin.read_bytes().decode("utf-8-sig")
    return list(csv.reader(io.StringIO(texte, newline="")))


class Instrument(Exception):
    """L'instrument ne peut pas conclure : `verifier` la lève pour un défaut de forme
    (colonne absente, rangée bancale, rien à compter) qui rendrait tout verdict un hasard."""


class Rapport:
    """Ce que la vérification a vu : `ecarts` (règle, clé, détail), `mesures` (comptes)."""

    def __init__(self):
        self.ecarts = []
        self.mesures = {}


def verifier(rangees, regles=None):
    """Les défauts d'un registre lu — `Rapport`, ou `Instrument`.
    `regles` nomme les règles jouées (`espace`, `forme`) ; une règle absente est neutralisée :
    usage de l'auto-test seul."""
    actives = set(regles) if regles is not None else {"espace", "forme"}
    r = Rapport()
    if not rangees:
        raise Instrument("registre vide")
    entete, corps = rangees[0], rangees[1:]
    colonnes = {}
    for nom in COLONNES:
        if nom not in entete:
            raise Instrument("colonne `%s` absente du registre" % nom)
        colonnes[nom] = entete.index(nom)
    borne = max(colonnes.values()) + 1
    if any(not borne <= len(ligne) <= len(entete) for ligne in corps):
        raise Instrument("une rangée du registre n'a pas de %d à %d colonnes" % (borne, len(entete)))

    articles = [l for l in corps
                if l[colonnes["content_type"]] == ARTICLE and l[colonnes["field"]] in CHAMPS]
    if not articles:
        raise Instrument("aucun article : pas de rangée `%s` de champ %s" % (ARTICLE, ", ".join(CHAMPS)))
    r.mesures["entités"] = len({l[colonnes["entity_guid"]] for l in articles})
    r.mesures["rangées d'articles"] = len(articles)

    paires, vues = 0, 0
    for ligne in articles:
        cle = "%s|%s" % (ligne[colonnes["entity_guid"]][:8], ligne[colonnes["field"]])
        for langue in LANGS_JUGEES:
            texte = rendu(ligne[colonnes[langue]])
            # la forme de la langue (règle 1), et celle qui n'est pas la sienne (règle 2)
            segs, ouvrants, fermants = paires_de(texte, FORMES[langue])
            autres = AUTRES_FORMES.get(langue, ())
            segs_autres, ouv_autres, fer_autres = paires_de(texte, autres) if autres else ([], 0, 0)
            if ouvrants != fermants:
                raise Instrument("%s %s : %d ouvrant(s) et %d fermant(s) — l'instrument ne peut "
                                 "pas apparier" % (cle, langue, ouvrants, fermants))
            if ouv_autres != fer_autres:
                raise Instrument("%s %s : %d ouvrant(s) et %d fermant(s) de la forme « » — "
                                 "l'instrument ne peut pas apparier"
                                 % (cle, langue, ouv_autres, fer_autres))
            vues += bool(segs)
            paires += len(segs)
            vues += bool(segs_autres)
            paires += len(segs_autres)
            if "espace" in actives:
                for s in segs:
                    if s and (s[0].isspace() or s[-1].isspace()):
                        r.ecarts.append(("règle 1", "%s %s" % (cle, langue),
                                         "guillemet à espace intérieure : %s%s%s (bords : %s)" % (
                                             FORMES[langue][0], s[:40], FORMES[langue][1], ", ".join(
                                                 nature(c) for c in (s[0], s[-1]) if c.isspace()))))
            if "forme" in actives:
                for s in segs_autres:
                    r.ecarts.append(("règle 2", "%s %s" % (cle, langue),
                                     "guillemet « » en portugais : «%s» — la forme du portugais est "
                                     "\u201c \u201d" % s.strip()[:40]))
    if not paires:
        raise Instrument("aucune paire de guillemets en %s : la règle ne verrait rien"
                         % et(list(LANGS_JUGEES)))
    r.mesures["paires"] = paires
    r.mesures["cellules"] = vues
    return r


# ----------------------------------------------------------------------------- auto-test
# Données synthétiques : deux articles (un `Content`, un `Teaser`), une rangée qui n'est pas un
# article et un champ d'article hors périmètre. Les guillemets courbes et les insécables sont
# écrits par échappements Unicode, jamais recopiés.

ENTETE = ["key", "app_id", "content_type", "entity_guid", "field", "field_type", "value_kind"] + list(LANGS)
A1, A2, N1 = "11111111", "22222222", "33333333"
MESURE_VERTE = {"entités": 2, "rangées d'articles": 2, "paires": 6, "cellules": 6}


def rangee(guid, type_, champ, valeurs):
    return ["%s-0000-0000-0000-000000000000|%s" % (guid, champ), "60" if type_ == ARTICLE else "52",
            type_, "%s-0000-0000-0000-000000000000" % guid, champ, "string", "text"] + [
        valeurs.get(lang, "") for lang in LANGS]


def base():
    propre = {lang: "un texte %smot%s et rien d'autre" % FORMES.get(lang, (OUVRE, FERME)) for lang in LANGS}
    lignes = [list(ENTETE),
              rangee(A1, ARTICLE, "Content", propre),
              rangee(A2, ARTICLE, "Teaser", propre),
              # pas un article : l'espace intérieure de l'intro de la page des règles n'est pas jugée
              rangee(N1, "Content", "Text", {lang: "« %s »" % lang for lang in LANGS})]
    return lignes


def poser(rangees, guid, champ, langue, valeur):
    next(l for l in rangees[1:] if l[3].startswith(guid) and l[4] == champ)[ENTETE.index(langue)] = valeur


def control(mutations, voulu, regles=None, instrument=None):
    """Une copie mutée, jouée. `voulu` : les écarts attendus, dans l'ordre, sous la forme
    (règle, clé, fragment du détail — ou n-uplet de fragments, tous exigés). `instrument` :
    le texte que `Instrument` doit porter à la place de tout verdict."""
    rangees = base()
    try:
        for fonction in mutations:
            fonction(rangees)
    except Exception as exc:  # une mutation qui plante est un plantage, pas un vert
        return False, "PLANTAGE : %s : %s" % (type(exc).__name__, exc)
    try:
        r = verifier(rangees, regles)
    except Instrument as exc:
        return bool(instrument) and instrument in str(exc), "INSTRUMENT : %s" % exc
    except Exception as exc:  # un plantage n'est jamais un vert : le contrôle le nomme
        return False, "PLANTAGE : %s : %s" % (type(exc).__name__, exc)
    if instrument:
        return False, "un verdict au lieu d'un instrument : %s" % r.ecarts
    lus = r.ecarts
    bon = len(lus) == len(voulu) and all(
        a == x and b == y and all(z in c for z in ((frag,) if isinstance(frag, str) else frag))
        for (a, b, c), (x, y, frag) in zip(lus, voulu))
    return bon, "écarts lus : %s" % lus


def temoin():
    try:
        r = verifier(base())
    except Exception as exc:  # Instrument ou plantage : l'un comme l'autre, le témoin tombe
        return False, "%s : %s" % (type(exc).__name__, exc)
    return (not r.ecarts and r.mesures == MESURE_VERTE), "écarts : %s ; mesures : %s" % (r.ecarts, r.mesures)


def temoin_autre_forme():
    """Une paire « » en portugais est vue : comptée comme les autres, et UN écart, de forme."""
    rangees = base()
    poser(rangees, A1, "Content", "pt", "un texte «mot» et rien d'autre")
    try:
        r = verifier(rangees)
    except Exception as exc:  # Instrument ou plantage : l'un comme l'autre, le témoin tombe
        return False, "%s : %s" % (type(exc).__name__, exc)
    bon = (len(r.ecarts) == 1 and r.ecarts[0][:2] == ("règle 2", A1 + "|Content pt")
           and r.mesures == MESURE_VERTE)
    return bon, "écarts : %s ; mesures : %s" % (r.ecarts, r.mesures)


def temoin_depot(racine):
    try:
        r = verifier(lire_csv(racine / REGISTRE))
    except Exception as exc:  # fichier illisible, instrument ou plantage : le témoin tombe
        return False, "%s : %s" % (type(exc).__name__, exc)
    return not r.ecarts, "%d écart(s), le premier : %s" % (len(r.ecarts), r.ecarts[:1])


CONTROLES = [
    ("témoin : les données synthétiques sont vertes",
     temoin),
    ("espace ordinaire en espagnol",
     lambda: control([lambda q: poser(q, A1, "Content", "es", "un « mot » et rien d'autre")],
                     [("règle 1", A1 + "|Content es", "guillemet à espace intérieure")])),
    ("espace insécable en arabe",
     lambda: control([lambda q: poser(q, A1, "Content", "ar", "un «\u00a0mot\u00a0» et rien d'autre")],
                     [("règle 1", A1 + "|Content ar", ("guillemet à espace intérieure", "U+00A0"))])),
    ("espace intérieure dans un `Teaser`",
     lambda: control([lambda q: poser(q, A2, "Teaser", "es", "un « mot »")],
                     [("règle 1", A2 + "|Teaser es", "guillemet à espace intérieure")])),
    ("espace intérieure en portugais, dans la forme courbe",
     lambda: control([lambda q: poser(q, A2, "Teaser", "pt", "un \u201c mot \u201d et rien d'autre")],
                     [("règle 1", A2 + "|Teaser pt", ("guillemet à espace intérieure", "U+0020"))])),
    ("espace intérieure à un seul bord du guillemet",
     lambda: control([lambda q: poser(q, A1, "Content", "es", "un «mot » et rien d'autre"),
                      lambda q: poser(q, A2, "Teaser", "ar", "un « mot» et rien d'autre")],
                     [("règle 1", A1 + "|Content es", "«mot »"), ("règle 1", A2 + "|Teaser ar", "« mot»")])),
    ("forme vide : «» ne plante pas et n'est pas un écart",
     lambda: control([lambda q: poser(q, A1, "Content", "es", "un «» et rien d'autre")], [])),
    ("règle 2 : un guillemet « » dans une cellule en portugais, dans un `Content` et dans un `Teaser`",
     lambda: control([lambda q: poser(q, A1, "Content", "pt", "un texte «mot» et rien d'autre"),
                      lambda q: poser(q, A2, "Teaser", "pt", "un texte «\u00a0mot\u00a0» et rien d'autre")],
                     [("règle 2", A1 + "|Content pt", ("guillemet « » en portugais", "«mot»")),
                      ("règle 2", A2 + "|Teaser pt", ("guillemet « » en portugais", "«mot»"))])),
    ("règle 2 l'emporte : un « mot » à espace intérieure en portugais est UN écart, de forme",
     lambda: control([lambda q: poser(q, A1, "Content", "pt", "un « mot » et rien d'autre")],
                     [("règle 2", A1 + "|Content pt", "guillemet « » en portugais")])),
    ("témoin : une paire « » en portugais est comptée comme les autres",
     temoin_autre_forme),
    ("forme admise : «mot» sans espace en espagnol et en arabe, “mot” en portugais",
     lambda: control([lambda q: poser(q, A1, "Content", "es", "«mot»"),
                      lambda q: poser(q, A1, "Content", "ar", "«mot»"),
                      lambda q: poser(q, A1, "Content", "pt", "\u201cmot\u201d")],
                     [])),
    ("forme admise : la colonne `fr` garde son espace insécable (convention française)",
     lambda: control([lambda q: poser(q, A1, "Content", "fr", "«\u00a0mot\u00a0»")], [])),
    ("langues non jugées : `en`, `ru`, `fa` et `zh` ne sont pas lues",
     lambda: control([lambda q: [poser(q, A1, "Content", l, "« mot »")
                                 for l in ("en", "ru", "fa", "zh")]], [])),
    ("périmètre : une rangée qui n'est pas un article n'est pas jugée",
     lambda: control([lambda q: poser(q, N1, "Text", "es", "« mot »"),
                      lambda q: poser(q, N1, "Text", "pt", "«mot»")], [])),
    ("règle 1 neutralisée : le défaut d'espace passe",
     lambda: control([lambda q: poser(q, A1, "Content", "es", "un « mot »")], [], [])),
    ("règle 2 neutralisée : le guillemet « » en portugais passe",
     lambda: control([lambda q: poser(q, A1, "Content", "pt", "un texte «mot» et rien d'autre")],
                     [], ["espace"])),
    ("instrument : colonne absente du registre",
     lambda: control([lambda q: [l.pop(ENTETE.index("ar")) for l in q]], [], None, "colonne `ar` absente du registre")),
    ("instrument : aucun article",
     lambda: control([lambda q: q.__setitem__(slice(None), [q[0]])], [], None, "aucun article")),
    ("instrument : aucune paire de guillemets",
     lambda: control([lambda q: [poser(q, g, c, l, "rien") for g, c in ((A1, "Content"), (A2, "Teaser"))
                                 for l in LANGS_JUGEES]], [], None, "aucune paire de guillemets")),
    ("instrument : guillemets non appariables",
     lambda: control([lambda q: poser(q, A1, "Content", "es", "« mot")], [], None,
                      "l'instrument ne peut pas apparier")),
    ("instrument : guillemets non appariables en portugais",
     lambda: control([lambda q: poser(q, A1, "Content", "pt", "un «mot et rien d'autre")], [], None,
                      "l'instrument ne peut pas apparier")),
]


def auto_test(racine=None):
    """Joue chaque contrôle ; 0 quand aucun n'échoue, 1 sinon."""
    controles = list(CONTROLES) + [("témoin : le registre du dépôt est vert",
                                    lambda: temoin_depot(racine or pathlib.Path(__file__).resolve().parent.parent))]
    echecs = 0
    for nom, jouer in controles:
        bon, lu = jouer()
        echecs += not bon
        print("%s %s%s" % ("ok    " if bon else "ECHEC:", nom, "" if bon else " — obtenu : %s" % lu))
    print("self-test : %d contrôles joués, %d échec(s)" % (len(controles), echecs))
    return 1 if echecs else 0


def main(argv=None):
    """La garde sur un registre (celui du dépôt par défaut)."""
    if hasattr(sys.stdout, "reconfigure"):
        # Un texte cyrillique ou arabe imprimé sur une console à une page de code étroite
        # doit donner un point d'interrogation, jamais une trace à la place du verdict.
        sys.stdout.reconfigure(errors="replace")
    analyseur = argparse.ArgumentParser(
        description="Garde de la forme des guillemets des articles en es, ar et pt (#2471, P24-194).")
    analyseur.add_argument("--registry", help="le registre à lire (défaut : celui du dépôt)")
    analyseur.add_argument("--self-test", action="store_true", help="jouer l'auto-test et sortir")
    args = analyseur.parse_args(argv)
    racine = pathlib.Path(__file__).resolve().parent.parent
    if args.self_test:
        return auto_test()
    registre = pathlib.Path(args.registry) if args.registry else racine / REGISTRE
    try:
        r = verifier(lire_csv(registre))
    except (Instrument, OSError, UnicodeDecodeError, csv.Error, IndexError) as exc:
        print("INSTRUMENT : %s" % exc)
        print("garde des guillemets es/ar/pt : SANS VERDICT (l'instrument ne voit pas)")
        return 2
    for regle, cle, detail in r.ecarts:
        print("ECART %s | %s | %s" % (regle, cle, detail))
    m = r.mesures
    print("articles : %d entités, %d rangées ; paires de guillemets en %s : %d, dans %d cellule(s)" % (
        m["entités"], m["rangées d'articles"], et(list(LANGS_JUGEES)), m["paires"], m["cellules"]))
    print("règle 1 — pas d'espace intérieure dans un guillemet en %s : %d écart(s)" % (
        et(list(LANGS_JUGEES)), sum(1 for e in r.ecarts if e[0] == "règle 1")))
    print("règle 2 — la forme du portugais est \u201c \u201d : %d écart(s)" % sum(1 for e in r.ecarts if e[0] == "règle 2"))
    if r.ecarts:
        print("garde des guillemets es/ar/pt : ROUGE (%d écart(s))" % len(r.ecarts))
        return 1
    print("garde des guillemets es/ar/pt : VERT")
    return 0


if __name__ == "__main__":
    sys.exit(main())
