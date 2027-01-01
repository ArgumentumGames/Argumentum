#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Garde des noms de jeux (#2471, P24-188, 2026-12-28) : dans un article du site, un jeu est
cité sous le `Title` de sa langue — et ce `Title` est le titre de sa carte.

    python -I tools/test_2471-p24-188-noms-jeux.py [--registry F] [--cards F]
    python -I tools/test_2471-p24-188-noms-jeux.py --self-test

POURQUOI. La relecture de #2761 (ai-01, 27/12) a relevé que l'article 9 annonçait les cinq
jeux sous d'autres noms que ceux du site : 28 écarts sur les 35 couples (langue × jeu), et
7 de plus dans l'article 5 (le grain P24-188 les corrige). Rien ne les voyait : le contrat
`tools/2495-six-pages-fr-check.py` épingle le `fr` cellule par cellule et résume les 7
autres colonnes dans un digest, qu'on ré-épingle à chaque traduction.

LES DEUX SOURCES. Le registre `docs/dnn-localization/eav-content.csv` (ce que la pose
écrit dans le site) et les cartes de règles `Cards/Rules/Argumentum Rules - Cards.csv` (la
vérité du contenu). Les deux sont lus dans le checkout : std-lib seule, hors ligne, aucun
artefact, aucune base. Rien n'est écrit.

LE RÉFÉRENTIEL. Un JEU est une rangée du registre dont `content_type` vaut `Game Rule` et
le champ `Title` (5 au 01/01/2027, épinglé par la règle 3). Sa CARTE est celle dont le
titre `fr` (première ligne `## ` de la colonne `Text`) est égal au `Title` `fr` du jeu.

RÈGLE 1 — LE `Title` EST LE TITRE DE LA CARTE. Pour chaque jeu, dans les 8 langues, la
valeur `Title` est égale, caractère pour caractère (NFC), au titre de sa carte. Sans elle,
un site qui renomme un jeu dans toutes ses langues reste vert à la règle 2.
RÈGLE 2 — LES ARTICLES CITENT LES JEUX SOUS LEUR `Title`. Une rangée d'article a
`content_type` = `News`. Pour chacun de ses champs : chaque jeu est cité autant de fois
dans chacune des 7 traductions que dans le `fr`, et il ne peut l'être que sous son
`Title`. Le `fr` est le repère : un nom fautif dans une traduction se lit comme un
`Title` cité zéro fois là où le `fr` cite le jeu une fois.
RÈGLE 3 — LE RÉFÉRENTIEL EST COMPLET. Le registre porte le nombre de jeux attendus,
épinglé ici (`JEUX_ATTENDUS`, 5 au 01/01/2027). Sans cette épingle, retirer une rangée
`Game Rule` laissait la garde verte : deux jeux n'en faisaient plus qu'un, et la règle 2
comparait ce qui restait (témoin de po-2023 sur #2766, contre-revue du 28/12). Un jeu
ajouté ou retiré est donc un écart tant que l'épingle n'est pas mise à jour.

COMMENT SE COMPTE UNE CITATION. Le texte est rendu — balises ôtées, `<em>` gardé, entités
HTML décodées, NFC, sans casse — puis un NOM est un segment délimité : entre guillemets
(`« … »`, `“ … ”`, `" … "`) ou dans un `<em>`. Les guillemets qui doublent un `<em>` (le
russe écrit `«Школа лжецов»` dans le sien) ne comptent qu'une fois. Une citation est un nom
dont le texte EST le titre, ou une occurrence du titre hors de tout nom délimité (mesuré
le 01/01/2027 : aucune dans le registre). Un nom PLUS LONG qui contient le titre n'est pas
une citation : `The school of impostors` ne cite pas « The school » (témoin de po-2023,
contre-revue du 28/12). Deux titres ne doivent jamais être l'un dans l'autre (mesuré le
28/12 : aucun, dans les 8 langues) : sinon un compte en cacherait deux, et l'instrument le
dit au lieu de conclure.

CE QUE LA GARDE NE VOIT PAS (dit ici pour ne pas être lu comme un vert)
  - un nom fautif dans le `fr` que toutes les traductions portent à l'identique : le `fr`
    est le repère de la règle 2 ;
  - une page qui n'est pas un article. L'intro de la page des règles (app 33,
    `2538A3F0…|Text`) intègre les noms dans des phrases : « the school of liars », « l’école
    des menteurs », et en portugais « Escola dos Mentirosos », sans article — un écart
    avec le titre de la carte, hors du périmètre demandé, rapporté dans la fiche du grain ;
  - le rendu de la page servie : aucune base n'est lue, aucun site n'est demandé ;
  - un nom rallongé écrit en texte nu, hors guillemets et hors `<em>` : le titre y est
    cherché comme une occurrence, sans borne de nom ; un titre cité en texte nu reste compté.

SORTIES. 0 : vert. 1 : au moins un écart (`ECART règle N | clé | détail`). 2 : l'instrument
ne voit pas (`INSTRUMENT : …` — colonne absente, aucun jeu, aucun article, aucun article
qui cite un jeu, titre vide ou inclus dans un autre) : ce n'est jamais lu comme un vert.

L'AUTO-TEST (--self-test) joue chaque règle sur des données synthétiques (2 jeux, 2
articles, 1 rangée qui n'en est pas un), exige de chaque mutant qu'il rougisse sur SA
règle, à la clé attendue, et de chaque règle neutralisée qu'elle laisse son mutant vert.
Le dernier contrôle porte sur le registre et les cartes du dépôt : ils doivent être verts.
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
CARTES = "Cards/Rules/Argumentum Rules - Cards.csv"
LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
COLONNES_CARTES = {"fr": "Text", "en": "Text_en", "ru": "Text_ru", "pt": "Text_pt",
                   "es": "Text_es", "ar": "Text_ar", "fa": "Text_fa", "zh": "Text_zh"}
COLONNES_REGISTRE = ("key", "content_type", "entity_guid", "field") + LANGS
ARTICLE = "News"
JEU = "Game Rule"
TITRE = "Title"
# Le nombre de jeux que le registre porte : une rangée `Game Rule` de champ `Title` retirée
# du registre doit rougir (règle 3). Mesuré sur `master` `d9647bfc` le 01/01/2027 : cinq.
JEUX_ATTENDUS = 5
BALISE = re.compile(r"<[^>]+>", re.S)
EM = re.compile(r"\x01(.*?)\x02", re.S)
GUILLEMETS = re.compile(r"[«»“”\"]([^«»“”\"]{1,160}?)[«»“”\"]", re.S)


def nfc(texte):
    return unicodedata.normalize("NFC", texte)


def norm(texte):
    """Le texte rendu, sans casse : balises ôtées, entités décodées, NFC."""
    return nfc(html.unescape(BALISE.sub("", texte))).casefold()


def texte_nomme(texte):
    """Le texte rendu d'une cellule, `<em>` et `</em>` gardés comme deux sentinelles : les
    noms délimités se lisent sur ce texte, aux mêmes positions que la recherche."""
    brut = re.sub(r"<em\b[^>]*>", "\x01", texte, flags=re.I)
    brut = re.sub(r"</em\s*>", "\x02", brut, flags=re.I)
    return norm(brut)


def noms(texte):
    """Les noms délimités d'un texte normalisé : (début, fin, nom). Un guillemet ou un
    `<em>` ; un `<em>` qui n'est qu'un guillemet de plus ne compte qu'une fois."""
    guillemets = [(m.start(), m.end(), m.group(1)) for m in GUILLEMETS.finditer(texte)]
    out = [(a, b, t.strip()) for a, b, t in guillemets]
    for m in EM.finditer(texte):
        a, b = m.span(1)
        if any(a < y and x < b for x, y, _ in guillemets):
            continue
        out.append((a, b, m.group(1).strip().strip("«»“”\"'").strip()))
    return out


def citations(texte, titre_norm):
    """Combien de fois un titre est cité dans un texte normalisé : un nom délimité dont le
    texte EST le titre, ou une occurrence hors de tout nom délimité. Un nom plus long qui
    contient le titre (`The school of impostors`) n'en est pas une citation."""
    segs = noms(texte)
    n = sum(1 for _, _, t in segs if t == titre_norm)
    for m in re.finditer(re.escape(titre_norm), texte):
        a, b = m.span()
        if any(a < y and x < b for x, y, _ in segs):
            continue
        n += 1
    return n


def lire_csv(chemin):
    """Les rangées d'un CSV du dépôt, en-tête compris. Décodage UTF-8, BOM toléré."""
    texte = chemin.read_bytes().decode("utf-8-sig")
    return list(csv.reader(io.StringIO(texte, newline="")))


def titre(texte):
    """Le titre d'une carte : la première ligne `## ` de la cellule, NFC, bornes ôtées."""
    for ligne in texte.splitlines():
        if ligne.startswith("## "):
            return nfc(ligne[3:].strip())
    return None


class Instrument(Exception):
    """L'instrument ne peut pas conclure : `verifier` la lève pour un défaut de forme
    (colonne absente, rangée bancale, rien à compter) qui rendrait tout verdict un hasard."""


class Rapport:
    """Ce que la vérification a vu : `ecarts` (règle, clé, détail), `mesures` (comptes)."""

    def __init__(self):
        self.ecarts = []
        self.mesures = {}


def verifier(rangees, cartes, regles=None, jeux_attendus=None):
    """Les défauts d'un registre lu face à des cartes lues — `Rapport`, ou `Instrument`.
    `regles` nomme les règles jouées (`titre`, `citations`) ; une règle absente est
    neutralisée : usage de l'auto-test seul. `jeux_attendus` : le nombre de rangées
    `Game Rule` de champ `Title` que le registre doit porter (règle 3) ; `None` la
    neutralise."""
    actives = set(regles) if regles is not None else {"titre", "citations"}
    r = Rapport()
    if not rangees or not cartes:
        raise Instrument("registre ou cartes vides")
    entete, corps = rangees[0], rangees[1:]
    colonnes = {}
    for nom in COLONNES_REGISTRE:
        if nom not in entete:
            raise Instrument("colonne `%s` absente du registre" % nom)
        colonnes[nom] = entete.index(nom)
    c_cartes = {}
    for lang, nom in COLONNES_CARTES.items():
        if nom not in cartes[0]:
            raise Instrument("colonne `%s` absente des cartes" % nom)
        c_cartes[lang] = cartes[0].index(nom)
    if "pk" not in cartes[0]:
        raise Instrument("colonne `pk` absente des cartes")
    pk_c = cartes[0].index("pk")

    # Une rangée se lit par position : plus courte que la colonne lue la plus à droite, elle
    # décalerait la lecture en silence (mémoire #458 : 6 noms pour 7 valeurs). Plus large que
    # l'en-tête, elle porte une valeur que rien ne nomme. Les cartes du dépôt omettent leur
    # dernière colonne, `variant_class` (vide), sur 10 de leurs 15 rangées (mesuré le 28/12) :
    # plus courtes d'une colonne inutilisée, elles se lisent quand même juste.
    for nom, lignes, lus, largeur in (
            ("registre", corps, list(colonnes.values()), len(entete)),
            ("cartes", cartes[1:], list(c_cartes.values()) + [pk_c], len(cartes[0]))):
        borne = max(lus) + 1
        if any(not borne <= len(ligne) <= largeur for ligne in lignes):
            raise Instrument("une rangée %s n'a pas de %d à %d colonnes" % (
                "du registre" if nom == "registre" else "des cartes", borne, largeur))

    # --- le référentiel : les jeux, leur carte ---------------------------------------------
    par_pk = {ligne[pk_c]: ligne for ligne in cartes[1:]}
    porteurs = {}
    for pk, ligne in par_pk.items():
        t = titre(ligne[c_cartes["fr"]])
        if t:
            porteurs.setdefault(t, []).append(pk)
    jeux = []  # (clé, pk, rangée)
    lignes_jeu = 0
    for ligne in corps:
        if ligne[colonnes["content_type"]] == JEU and ligne[colonnes["field"]] == TITRE:
            lignes_jeu += 1
            cle = "%s|%s" % (ligne[colonnes["entity_guid"]][:8], TITRE)
            t = nfc(ligne[colonnes["fr"]]).strip()
            if len(porteurs.get(t, [])) != 1:
                if "titre" in actives:
                    r.ecarts.append(("règle 1", cle, "aucune carte ne porte le titre fr de ce jeu : %r" % t
                                     if not porteurs.get(t) else
                                     "plusieurs cartes portent ce titre fr : %s" % ", ".join(porteurs[t])))
                continue
            jeux.append((cle, porteurs[t][0], ligne))
    if not jeux:
        raise Instrument("aucun jeu : pas de rangée `%s` de champ `%s` appariée à une carte" % (JEU, TITRE))
    r.mesures["jeux"] = len(jeux)
    # --- règle 3 : le référentiel est complet --------------------------------------------
    if jeux_attendus is not None and lignes_jeu != jeux_attendus:
        r.ecarts.append(("règle 3", "registre|%s" % JEU,
                         "le registre porte %d jeu(x) ; %d attendu(s)" % (lignes_jeu, jeux_attendus)))

    # --- règle 1 : le `Title` est le titre de la carte -------------------------------------
    titres, comptes_titres = {}, {}
    paires = 0
    for cle, pk, ligne in jeux:
        titres[cle], comptes_titres[cle] = {}, {}
        for lang in LANGS:
            du_site = nfc(ligne[colonnes[lang]]).strip()
            if not du_site:
                raise Instrument("le `Title` de %s est vide en %s : un titre vide se compte partout" % (cle, lang))
            titres[cle][lang], comptes_titres[cle][lang] = du_site, norm(du_site)
            if "titre" in actives:
                paires += 1
                de_la_carte = titre(par_pk[pk][c_cartes[lang]])
                if de_la_carte is None:
                    r.ecarts.append(("règle 1", cle, "la carte %s n'a pas de titre en %s" % (pk, lang)))
                elif du_site != de_la_carte:
                    r.ecarts.append(("règle 1", cle, "%s : le `Title` %r n'est pas le titre de la carte %s %r" % (
                        lang, du_site, pk, de_la_carte)))
    if "titre" in actives:
        r.mesures["paires"] = paires
    for cle_a, _, _ in jeux:
        for cle_b, _, _ in jeux:
            for lang in LANGS:
                if cle_a != cle_b and comptes_titres[cle_a][lang] in comptes_titres[cle_b][lang]:
                    raise Instrument("le titre de %s est dans celui de %s en %s : un compte en cacherait deux" % (
                        cle_a, cle_b, lang))

    # --- règle 2 : les articles citent chaque jeu sous son `Title`, autant que le fr --------
    articles = [ligne for ligne in corps if ligne[colonnes["content_type"]] == ARTICLE]
    if not articles:
        raise Instrument("aucun article : pas de rangée `%s`" % ARTICLE)
    r.mesures["articles"] = len({ligne[colonnes["entity_guid"]] for ligne in articles})
    r.mesures["rangées d'articles"] = len(articles)
    cites, comptees = 0, 0
    if "citations" in actives:
        for ligne in articles:
            cle = "%s|%s" % (ligne[colonnes["entity_guid"]][:8], ligne[colonnes["field"]])
            textes = {lang: texte_nomme(ligne[colonnes[lang]]) for lang in LANGS}
            comptes = {lang: {j: citations(textes[lang], comptes_titres[j][lang]) for j in comptes_titres}
                       for lang in LANGS}
            if any(comptes["fr"].values()):
                cites += 1
            comptees += sum(sum(c.values()) for c in comptes.values())
            for lang in LANGS[1:]:
                for cle_j, pk, _ in jeux:
                    if comptes[lang][cle_j] != comptes["fr"][cle_j]:
                        r.ecarts.append(("règle 2", cle, "%s : %s (%s) cité %d fois, le fr %d fois" % (
                            lang, pk, titres[cle_j][lang], comptes[lang][cle_j], comptes["fr"][cle_j])))
    for ligne in articles:
        if any(citations(texte_nomme(ligne[colonnes["fr"]]), comptes_titres[j]["fr"]) for j in comptes_titres):
            break
    else:
        raise Instrument("aucun article ne cite un jeu : la règle 2 ne verrait rien")
    if "citations" in actives:
        r.mesures["rangées citantes"] = cites
        r.mesures["citations"] = comptees
    return r


# ----------------------------------------------------------------------------- auto-test
# Données synthétiques : 2 jeux, 2 articles (l'un cite les deux jeux, l'autre un seul), et
# une rangée qui n'est pas un article. Les titres des écritures non latines sont écrits par
# échappements Unicode, jamais recopiés. Le titre arabe de Rules_01 porte deux marques
# combinantes (voyelle puis chadda : l'ordre de NFC) — le contrôle 16 l'écrit à l'envers.

ENTETE_REGISTRE = ["key", "app_id", "content_type", "entity_guid", "field", "field_type", "value_kind"] + list(LANGS)
ENTETE_CARTES = ["pk", "Text", "Text_en", "Text_ru", "Text_pt", "print_and_play", "Text_ar",
                 "Text_es", "Text_zh", "Text_fa", "variant_class"]
ORDRE_CARTES = ("fr", "en", "ru", "pt", None, "ar", "es", "zh", "fa", None)
TITRES = {
    "Rules_01": {"fr": "L’école", "en": "The school", "ru": "\u0428\u043a\u043e\u043b\u0430", "pt": "A escola",
                 "es": "La escuela", "ar": "\u0644\u064e\u0651\u0639\u0628\u0629", "fa": "\u0645\u062f\u0631\u0633\u0647",
                 "zh": "\u5b66\u6821"},
    "Rules_11": {"fr": "Le moulin", "en": "The mill", "ru": "\u041c\u0435\u043b\u044c\u043d\u0438\u0446\u0430",
                 "pt": "O moinho", "es": "El molino", "ar": "\u0627\u0644\u0637\u0627\u062d\u0648\u0646\u0629",
                 "fa": "\u0622\u0633\u06cc\u0627\u0628", "zh": "\u78e8\u574a"},
}
G1, G2, A1, A2, N1 = "11111111", "22222222", "33333333", "44444444", "55555555"


def cartes_fictives():
    """L'en-tête réel des cartes ; Rules_11 omet sa dernière colonne, comme 10 cartes du dépôt."""
    lignes = [list(ENTETE_CARTES)]
    for pk in ("Rules_01", "Rules_11"):
        ligne = [pk] + ["## %s" % TITRES[pk][lang] if lang else "" for lang in ORDRE_CARTES]
        lignes.append(ligne if pk == "Rules_01" else ligne[:-1])
    return lignes


def rangee(guid, type_, champ, valeurs):
    return ["%s-0000-0000-0000-000000000000|%s" % (guid, champ), "60" if type_ == JEU else "52", type_,
            "%s-0000-0000-0000-000000000000" % guid, champ, "string", "text"] + [valeurs.get(lang, "") for lang in LANGS]


def cite(pks, lang):
    """Une cellule qui cite chaque jeu une fois, entre `<em>`."""
    return "".join("<em>%s</em>" % TITRES[pk][lang] for pk in pks)


def base():
    deux, un = ("Rules_01", "Rules_11"), ("Rules_11",)
    lignes = [list(ENTETE_REGISTRE),
              rangee(G1, JEU, TITRE, TITRES["Rules_01"]),
              rangee(G2, JEU, TITRE, TITRES["Rules_11"]),
              rangee(A1, ARTICLE, TITRE, {}),
              rangee(A1, ARTICLE, "Content", {lang: cite(deux, lang) for lang in LANGS}),
              rangee(A2, ARTICLE, "Content", {lang: cite(un, lang) for lang in LANGS}),
              # pas un article : son nom fautif en anglais n'est pas jugé (contrôle 18)
              rangee(N1, "Content", "Text",
                     dict({lang: cite(("Rules_01",), lang) for lang in LANGS}, **{"en": "<em>The skewl</em>"}))]
    return lignes, cartes_fictives()


def cellule(rangees, guid, champ, lang):
    return next(l for l in rangees[1:] if l[3].startswith(guid) and l[4] == champ)[ENTETE_REGISTRE.index(lang)]


def poser(rangees, guid, champ, lang, valeur):
    next(l for l in rangees[1:] if l[3].startswith(guid) and l[4] == champ)[ENTETE_REGISTRE.index(lang)] = valeur


def declause(rangees, type_):
    return [l for l in rangees if len(l) < 5 or l[2] != type_]


def nfd(texte):
    return unicodedata.normalize("NFD", texte)


def controle(mutations, voulu, regles=None, instrument=None, jeux_attendus=None):
    """Une copie mutée, jouée. `voulu` : les écarts attendus, dans l'ordre, sous la forme
    (règle, clé, fragment du détail — ou n-uplet de fragments, tous exigés). `instrument` :
    le texte que `Instrument` doit porter à la place de tout verdict."""
    rangees, cartes = base()
    for fonction in mutations:
        fonction(rangees, cartes)
    try:
        r = verifier(rangees, cartes, regles, jeux_attendus)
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
        r = verifier(*base())
    except Exception as exc:  # Instrument ou plantage : l'un comme l'autre, le témoin tombe
        return False, "%s : %s" % (type(exc).__name__, exc)
    mesure = {"jeux": 2, "paires": 16, "articles": 2, "rangées d'articles": 3, "rangées citantes": 2, "citations": 24}
    return (not r.ecarts and r.mesures == mesure), "écarts : %s ; mesures : %s" % (r.ecarts, r.mesures)


def temoin_depot(racine):
    try:
        r = verifier(lire_csv(racine / REGISTRE), lire_csv(racine / CARTES),
                     jeux_attendus=JEUX_ATTENDUS)
    except Exception as exc:  # fichiers illisibles, instrument ou plantage : le témoin tombe
        return False, "%s : %s" % (type(exc).__name__, exc)
    return not r.ecarts, "%d écart(s), le premier : %s" % (len(r.ecarts), r.ecarts[:1])


CONTROLES = [
    ("témoin : les données synthétiques sont vertes (carte plus courte d'une colonne inutilisée, "
     "rangée hors article à nom fautif : lues, non jugées)", temoin),
    ("nom fautif dans une traduction",
     lambda: controle([lambda q, c: poser(q, A1, "Content", "en", "<em>The skewl</em><em>The mill</em>")],
                      [("règle 2", A1 + "|Content", "en : Rules_01 (The school) cité 0 fois, le fr 1 fois")])),
    ("nom répété une fois de trop",
     lambda: controle([lambda q, c: poser(q, A1, "Content", "en", cellule(q, A1, "Content", "en") + "<em>The school</em>")],
                      [("règle 2", A1 + "|Content", "en : Rules_01 (The school) cité 2 fois, le fr 1 fois")])),
    ("un jeu cité dans une traduction, pas dans le fr",
     lambda: controle([lambda q, c: poser(q, A1, TITRE, "en", "<em>The mill</em>")],
                      [("règle 2", A1 + "|" + TITRE, "en : Rules_11 (The mill) cité 1 fois, le fr 0 fois")])),
    ("cellule traduite vide : un écart par jeu que le fr cite",
     lambda: controle([lambda q, c: poser(q, A1, "Content", "zh", "")],
                      [("règle 2", A1 + "|Content", "zh : Rules_01"),
                       ("règle 2", A1 + "|Content", "zh : Rules_11")])),

    ("le `Title` d'un jeu n'est pas le titre de sa carte : les deux règles le voient",
     lambda: controle([lambda q, c: poser(q, G1, TITRE, "ru", "\u0428\u043a\u043e\u043b\u0430 \u043b\u0436\u0435\u0446\u043e\u0432")],
                      [("règle 1", G1 + "|" + TITRE, ("ru : le `Title`", "n'est pas le titre de la carte Rules_01")),
                       ("règle 2", A1 + "|Content", "ru : Rules_01")])),
    ("le site et l'article changent de nom ensemble : seule la règle 1 le voit",
     lambda: controle([lambda q, c: poser(q, G1, TITRE, "ru", "\u0428\u043a\u043e\u043b\u0430 \u043b\u0436\u0435\u0446\u043e\u0432"),
                       lambda q, c: poser(q, A1, "Content", "ru",
                                          "<em>\u0428\u043a\u043e\u043b\u0430 \u043b\u0436\u0435\u0446\u043e\u0432</em><em>"
                                          + TITRES["Rules_11"]["ru"] + "</em>")],
                      [("règle 1", G1 + "|" + TITRE, "ru : le `Title`")])),
    ("aucune carte ne porte le titre fr d'un jeu",
     lambda: controle([lambda q, c: poser(q, G1, TITRE, "fr", "L’école des menteurs")],
                      [("règle 1", G1 + "|" + TITRE, "aucune carte ne porte le titre fr de ce jeu")])),
    ("deux cartes portent le même titre fr",
     lambda: controle([lambda q, c: c.append(["Rules_99"] + c[2][1:])],
                      [("règle 1", G2 + "|" + TITRE, "plusieurs cartes portent ce titre fr : Rules_11, Rules_99")])),
    ("la carte d'un jeu n'a pas de titre dans une langue",
     lambda: controle([lambda q, c: c[1].__setitem__(ENTETE_CARTES.index("Text_ru"), "sans titre")],
                      [("règle 1", G1 + "|" + TITRE, "la carte Rules_01 n'a pas de titre en ru")])),
    ("règle 2 neutralisée : le nom fautif passe",
     lambda: controle([lambda q, c: poser(q, A1, "Content", "en", "<em>The skewl</em><em>The mill</em>")], [], ["titre"])),
    ("règle 1 neutralisée : le `Title` fautif passe, l'article qui le cite toujours rougit",
     lambda: controle([lambda q, c: poser(q, G1, TITRE, "ru", "\u0428\u043a\u043e\u043b\u0430 \u043b\u0436\u0435\u0446\u043e\u0432")],
                      [("règle 2", A1 + "|Content", "ru : Rules_01")], ["citations"])),
    ("règle 1 neutralisée : le site et l'article qui changent ensemble passent",
     lambda: controle([lambda q, c: poser(q, G1, TITRE, "ru", "\u0428\u043a\u043e\u043b\u0430 \u043b\u0436\u0435\u0446\u043e\u0432"),
                       lambda q, c: poser(q, A1, "Content", "ru",
                                          "<em>\u0428\u043a\u043e\u043b\u0430 \u043b\u0436\u0435\u0446\u043e\u0432</em><em>"
                                          + TITRES["Rules_11"]["ru"] + "</em>")], [], ["citations"])),

    ("forme admise : entités HTML dans l'article",
     lambda: controle([lambda q, c: poser(q, A1, "Content", "fr", "<em>L&rsquo;&eacute;cole</em><em>Le moulin</em>")], [])),
    ("forme admise : bas de casse",
     lambda: controle([lambda q, c: poser(q, A1, "Content", "en", "<em>the school</em><em>THE MILL</em>")], [])),
    ("forme admise : une balise dans le nom",
     lambda: controle([lambda q, c: poser(q, A1, "Content", "fr", "<em>L’<strong>école</strong></em><em>Le moulin</em>")], [])),
    ("forme admise : décomposition Unicode (NFD) dans l'article, et marques arabes dans l'ordre inverse",
     lambda: controle([lambda q, c: poser(q, A1, "Content", "es", nfd(cellule(q, A1, "Content", "es"))),
                       lambda q, c: poser(q, A1, "Content", "ar", "<em>\u0644\u0651\u064e\u0639\u0628\u0629</em><em>"
                                          + TITRES["Rules_11"]["ar"] + "</em>")], [])),
    ("forme admise : le `Title` du site et le titre de la carte en NFD",
     lambda: controle([lambda q, c: poser(q, G1, TITRE, "es", nfd("La escuela")),
                       lambda q, c: c[1].__setitem__(ENTETE_CARTES.index("Text_es"), nfd("## La escuela"))], [])),

    ("périmètre : le même nom fautif est un écart dès que la rangée est un article",
     lambda: controle([lambda q, c: next(l for l in q[1:] if l[3].startswith(N1)).__setitem__(2, ARTICLE)],
                      [("règle 2", N1 + "|Text", "en : Rules_01 (The school) cité 0 fois, le fr 1 fois")])),

    ("témoin de po-2023 : un jeu retiré du registre est un écart d'inventaire (règle 3)",
     lambda: controle([lambda q, c: q.__delitem__(next(i for i, l in enumerate(q) if l[3].startswith(G2)))],
                      [("règle 3", "registre|" + JEU, "le registre porte 1 jeu(x) ; 2 attendu(s)")],
                      None, None, 2)),
    ("témoin de po-2023 : un nom plus long qui contient le titre n'est pas une citation "
     "(`The school of impostors`)",
     lambda: controle([lambda q, c: poser(q, A1, "Content", "en",
                                          "<em>The school of impostors</em><em>The mill</em>")],
                      [("règle 2", A1 + "|Content", "en : Rules_01 (The school) cité 0 fois, le fr 1 fois")])),

    ("instrument : colonne absente du registre",
     lambda: controle([lambda q, c: [l.pop(ENTETE_REGISTRE.index("ar")) for l in q]], [], None, "colonne `ar` absente du registre")),
    ("instrument : colonne absente des cartes",
     lambda: controle([lambda q, c: c[0].__setitem__(ENTETE_CARTES.index("Text_zh"), "Text_zh2")], [], None,
                      "colonne `Text_zh` absente des cartes")),
    ("instrument : rangée du registre plus courte que ses colonnes",
     lambda: controle([lambda q, c: next(l for l in q[1:] if l[3].startswith(A2)).pop()], [], None,
                      "une rangée du registre n'a pas de 15 à 15 colonnes")),
    ("instrument : rangée des cartes plus courte que les colonnes lues",
     lambda: controle([lambda q, c: c[2].__delitem__(slice(8, None))], [], None,
                      "une rangée des cartes n'a pas de 10 à 11 colonnes")),
    ("instrument : aucun jeu", lambda: controle([lambda q, c: q.__setitem__(slice(None), declause(q, JEU))], [], None, "aucun jeu")),
    ("instrument : aucun article",
     lambda: controle([lambda q, c: q.__setitem__(slice(None), declause(q, ARTICLE))], [], None, "aucun article")),
    ("instrument : aucun article ne cite un jeu",
     lambda: controle([lambda q, c: [poser(q, g, "Content", lang, "rien") for g in (A1, A2) for lang in LANGS]], [], None,
                      "aucun article ne cite un jeu")),
    ("instrument : un titre dans un autre",
     lambda: controle([lambda q, c: poser(q, G2, TITRE, "en", "The school mill")], [], None,
                      "le titre de %s|%s est dans celui de %s|%s en en" % (G1, TITRE, G2, TITRE))),
    ("instrument : titre vide",
     lambda: controle([lambda q, c: poser(q, G1, TITRE, "pt", "")], [], None, "le `Title` de %s|%s est vide en pt" % (G1, TITRE))),
]


def auto_test(racine=None):
    """Joue chaque contrôle ; 0 quand aucun n'échoue, 1 sinon."""
    controles = list(CONTROLES) + [("témoin : le registre et les cartes du dépôt sont verts",
                                    lambda: temoin_depot(racine or pathlib.Path(__file__).resolve().parent.parent))]
    echecs = 0
    for nom, jouer in controles:
        bon, lu = jouer()
        echecs += not bon
        print("%s %s%s" % ("ok    " if bon else "ECHEC:", nom, "" if bon else " — obtenu : %s" % lu))
    print("self-test : %d contrôles joués, %d échec(s)" % (len(controles), echecs))
    return 1 if echecs else 0


def main(argv=None):
    """La garde sur un registre et des cartes (ceux du dépôt par défaut)."""
    if hasattr(sys.stdout, "reconfigure"):
        # Un titre cyrillique ou arabe imprimé sur une console à une page de code étroite
        # doit donner un point d'interrogation, jamais une trace à la place du verdict.
        sys.stdout.reconfigure(errors="replace")
    analyseur = argparse.ArgumentParser(description="Garde des noms de jeux (#2471, P24-188).")
    analyseur.add_argument("--registry", help="le registre à lire (défaut : celui du dépôt)")
    analyseur.add_argument("--cards", help="les cartes à lire (défaut : celles du dépôt)")
    analyseur.add_argument("--self-test", action="store_true", help="jouer l'auto-test et sortir")
    args = analyseur.parse_args(argv)
    racine = pathlib.Path(__file__).resolve().parent.parent
    if args.self_test:
        return auto_test()
    registre = pathlib.Path(args.registry) if args.registry else racine / REGISTRE
    cartes_chemin = pathlib.Path(args.cards) if args.cards else racine / CARTES
    try:
        r = verifier(lire_csv(registre), lire_csv(cartes_chemin), jeux_attendus=JEUX_ATTENDUS)
    except (Instrument, OSError, UnicodeDecodeError, csv.Error, IndexError) as exc:
        print("INSTRUMENT : %s" % exc)
        print("garde des noms de jeux : SANS VERDICT (l'instrument ne voit pas)")
        return 2
    for regle, cle, detail in r.ecarts:
        print("ECART %s | %s | %s" % (regle, cle, detail))
    m = r.mesures
    print("jeux : %d ; articles : %d (%d rangées, dont %d citent un jeu) ; citations comptées : %d" % (
        m["jeux"], m["articles"], m["rangées d'articles"], m["rangées citantes"], m["citations"]))
    print("règle 1 — le `Title` de chaque jeu est le titre de sa carte : %d paires, %d écart(s)" % (
        m["paires"], sum(1 for e in r.ecarts if e[0] == "règle 1")))
    print("règle 2 — les articles citent chaque jeu sous son `Title`, autant que le fr : %d écart(s)" % (
        sum(1 for e in r.ecarts if e[0] == "règle 2")))
    print("règle 3 — le registre porte ses %d jeu(x) : %d écart(s)" % (
        JEUX_ATTENDUS, sum(1 for e in r.ecarts if e[0] == "règle 3")))
    if r.ecarts:
        print("garde des noms de jeux : ROUGE (%d écart(s))" % len(r.ecarts))
        return 1
    print("garde des noms de jeux : VERT")
    return 0


if __name__ == "__main__":
    sys.exit(main())
