#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P24-217 (#2865) — la liste des articles et des fiches qui se citent.

Pour chacun des neuf articles publiés, la liste des sophismes et des vertus dont il
parle, avec la clé de la carte, la ligne de l'article et la PHRASE qui le prouve.
Rien n'est deviné : une citation existe seulement si la phrase est dans l'article,
à la ligne citée.

MODES
  verifier     (défaut) relit la liste et la compare aux sources ; VERT ou ROUGE
  construire   réécrit la liste et le fichier de données de l'application
  liste        imprime la liste, ligne par ligne, avec sa phrase

Le calcul, en bref (chaque règle est un contrôle du banc, `tools/test_2865-p24-217-liens-articles-cartes.py`) :

  1. Une MENTION est un nom de carte que l'article porte dans des guillemets
     (« Faux dilemme »), ou le nom d'un nœud d'un CHEMIN que l'article cite
     (7.3.1.2 : Obstruction, puis Ad hominem, puis Procès en incohérence).
     Un mot qui se trouve être aussi un nom de carte — « Couverture », dans l'en-tête
     d'un tableau — n'est pas une mention : il n'est ni entre guillemets, ni dans un
     chemin cité.

  2. Un NOM ambigu (plusieurs nœuds portent le même nom : « Homme de paille », « Sophisme
     du vrai Écossais », « Pétition de principe ») est départagé dans cet ordre :
     le chemin cité dans la phrase ; sinon l'unique nœud dont la carte est IMPRIMÉE
     (colonne `carte` non vide) ; sinon la mention est AMBIGUË : elle n'est pas citée,
     et l'outil la signale.

  3. La PHRASE est la phrase de l'article qui porte la mention, prise telle quelle ; la
     LIGNE est le numéro de ligne dans le fichier de l'article.

SORTIES
  0  VERT  — la liste est celle que les sources donnent
  1  ROUGE — la liste s'écarte des sources (une citation par écart)
  2  instrument sans verdict (fichier illisible, article absent)

Options :
  --mode <verifier|construire|liste>   défaut : verifier
  --liste <fichier>    la liste (défaut : docs/dnn-localization/articles-cartes-liens.csv)
  --donnees <fichier>  les données de l'application (défaut : le .tsv de l'application)
  --articles <dossier> les articles (défaut : docs/publication/articles)
  --repertoire <dossier> la racine du dépôt (défaut : la racine de ce fichier)

Aucune écriture sur le site, aucun appel réseau, bibliothèque standard seule. Le mode
`construire` n'écrit que deux fichiers du dépôt, et les annonce.
"""
import argparse
import csv
import io
import json
import os
import pathlib
import re
import sys
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent

ARTICLES = ROOT / "docs" / "publication" / "articles"
LISTE = ROOT / "docs" / "dnn-localization" / "articles-cartes-liens.csv"
DONNEES = (ROOT / "DNNPlatform" / "Portals" / "1" / "2sxc" / "Argumentum"
           / "data" / "articles-cartes.tsv")
REGISTRE = ROOT / "docs" / "dnn-localization" / "eav-content.csv"
FALLACIES = ROOT / "Cards" / "Fallacies" / "Argumentum Fallacies - Taxonomy.csv"
VIRTUES = ROOT / "Cards" / "Fallacies" / "Argumentum Virtues - Taxonomy.csv"

LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
NEWS_APP = "52"

# Les colonnes de la liste, dans l'ordre.
COLONNES = ["article", "article_fichier", "article_titre", "card_kind", "card_key",
            "card_path", "card_nom", "ligne", "phrase"]
# Les colonnes du fichier de données de l'application (une ligne par article cité).
COLONNES_DONNEES = (["card_key", "card_kind", "article", "url_key"] + list(LANGS))

_RE_GUILLEMET = re.compile("«([^«»]+)»")
_RE_CHEMIN = re.compile(r"(?<![\d.])(\d+(?:\.\d+){1,9})(?![\d.])")
_RE_FIN_PHRASE = re.compile(r"(?<=[.!?])\s+")


def norm(text):
    """La forme comparée : NFC, apostrophes droites, guillemets retirés, espaces unis."""
    text = unicodedata.normalize("NFC", text)
    text = text.replace("’", "'").replace("‘", "'")
    text = text.replace("«", " ").replace("»", " ")
    text = text.replace(" ", " ").replace(" ", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip().lower()


def lignes_csv(path):
    with io.open(str(path), encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            yield row


def texte(path):
    return io.open(str(path), encoding="utf-8").read()


# ------------------------------------------------------------------ les cartes
class Carte(object):
    def __init__(self, kind, key, path, nom, imprimee):
        self.kind = kind
        self.key = key
        self.path = path
        self.nom = nom
        self.imprimee = imprimee
        self.nom_normalise = norm(nom)

    def __repr__(self):
        return "<%s %s %s %s>" % (self.kind, self.key, self.path, self.nom)


def les_cartes():
    """Les nœuds des deux taxonomies, avec leur clé, leur chemin et leur nom français."""
    cartes = []
    for row in lignes_csv(FALLACIES):
        nom = (row.get("text_fr") or "").strip()
        if not nom:
            continue
        cartes.append(Carte("fallacy", (row.get("PK") or "").strip(),
                            (row.get("path") or "").strip(), nom,
                            bool((row.get("carte") or "").strip())))
    for row in lignes_csv(VIRTUES):
        nom = (row.get("title_fr") or "").strip()
        if not nom:
            continue
        cartes.append(Carte("virtue", (row.get("pk") or "").strip(),
                            (row.get("path") or "").strip(), nom,
                            bool((row.get("card") or "").strip())))
    return cartes


def par_nom(cartes):
    table = {}
    for carte in cartes:
        table.setdefault(carte.nom_normalise, []).append(carte)
    return table


def ancetres(cartes, chemin):
    """Les nœuds du chemin et de ses parents, du plus proche au plus haut.

    Les DEUX taxonomies ont leurs propres chemins : « 7 » est un sophisme et une
    vertu. Les nœuds des deux familles sont donc renvoyés, et c'est le NOM qui
    décide ensuite si le nœud est nommé par l'article.
    """
    table = {}
    for carte in cartes:
        table.setdefault(carte.path, []).append(carte)
    suite = []
    courant = chemin
    while courant and courant in table:
        suite.extend(table[courant])
        courant = courant.rsplit(".", 1)[0] if "." in courant else ""
    return suite


# ------------------------------------------------------------------ les articles
class Article(object):
    def __init__(self, numero, fichier, titre, lignes):
        self.numero = numero
        self.fichier = fichier
        self.titre = titre
        self.lignes = lignes

    @property
    def nom(self):
        return self.fichier.name


def les_articles(dossier):
    articles = []
    for chemin in sorted(dossier.glob("*.fr.md")):
        lignes = texte(chemin).split("\n")
        titre = ""
        for ligne in lignes:
            if ligne.startswith("# "):
                titre = ligne[2:].strip()
                break
        numero = int(chemin.name.split("-", 1)[0])
        articles.append(Article(numero, chemin, titre, lignes))
    return articles


def phrases(ligne):
    """Les phrases d'une ligne, prises telles quelles."""
    morceaux = _RE_FIN_PHRASE.split(ligne.strip())
    return [morceau.strip() for morceau in morceaux if morceau.strip()]


# ------------------------------------------------------------------ les mentions
def mentions(article, cartes, table_noms):
    """Les citations de l'article : (carte, ligne, phrase).

    Une mention est un nom entre guillemets, ou le nom d'un nœud d'un chemin cité.
    """
    cites = []
    ambigues = []
    for numero, ligne in enumerate(article.lignes, 1):
        norm_ligne = norm(ligne)
        phrases_ligne = phrases(ligne)
        # 1. les noms entre guillemets
        for fragment in _RE_GUILLEMET.findall(ligne):
            nom = norm(fragment)
            candidats = table_noms.get(nom)
            if not candidats:
                continue
            porte = phrase_de(phrases_ligne, nom)
            if porte is None:
                continue
            carte, raison = departager(candidats, norm_ligne)
            if carte is None:
                ambigues.append((article, numero, fragment.strip(), candidats, raison))
            else:
                cites.append((carte, numero, porte))
        # 2. les noms des nœuds d'un chemin cité
        for chemin in _RE_CHEMIN.findall(ligne):
            suite = ancetres(cartes, chemin)
            if not suite:
                continue
            for carte in suite:
                if carte.nom_normalise not in norm_ligne:
                    continue
                porte = phrase_de(phrases_ligne, carte.nom_normalise)
                if porte is None:
                    continue
                cites.append((carte, numero, porte))
    return cites, ambigues


def phrase_de(phrases_ligne, nom_normalise):
    """La phrase qui porte le nom, ou None."""
    for phrase in phrases_ligne:
        if nom_normalise in norm(phrase):
            return phrase
    return None


def departager(candidats, norm_ligne):
    """Le nœud que la mention désigne, ou None si elle reste ambiguë."""
    if len(candidats) == 1:
        return candidats[0], ""
    # le chemin cité dans la phrase
    for chemin in _RE_CHEMIN.findall(norm_ligne):
        for carte in candidats:
            if carte.path == chemin:
                return carte, ""
    # l'unique carte imprimée
    imprimees = [carte for carte in candidats if carte.imprimee]
    if len(imprimees) == 1:
        return imprimees[0], ""
    return None, "%d nœuds portent ce nom" % len(candidats)


# ------------------------------------------------------------------ le registre
def articles_du_registre(chemin):
    """Les entités `News` de l'app 52 : titre (fr) et UrlKey, par GUID."""
    titres = {}
    cles = {}
    for row in lignes_csv(chemin):
        if row.get("app_id") != NEWS_APP or row.get("content_type") != "News":
            continue
        guid = (row.get("entity_guid") or "").strip()
        champ = (row.get("field") or "").strip()
        if not guid or not champ:
            continue
        if champ == "Title":
            titres[guid] = row
        elif champ == "UrlKey":
            cles[guid] = (row.get("fr") or "").strip()
    return titres, cles


def langues_du_registre(titres, cles, titres_fr):
    """Le titre d'un article dans les huit langues, par titre français."""
    par_titre = {}
    for guid, row in titres.items():
        par_titre.setdefault(norm(row.get("fr") or ""), {})[guid] = row
    resultat = {}
    for titre_fr in titres_fr:
        candidats = par_titre.get(norm(titre_fr))
        if not candidats or len(candidats) != 1:
            resultat[titre_fr] = None
            continue
        guid, row = list(candidats.items())[0]
        valeurs = []
        for langue in LANGS:
            valeur = (row.get(langue) or "").strip()
            valeurs.append(valeur if langue != "fr" else (row.get("fr") or "").strip())
        resultat[titre_fr] = {"guid": guid, "url_key": cles.get(guid, ""), "valeurs": valeurs}
    return resultat


# ------------------------------------------------------------------ la liste
def construire_liste(articles, cartes):
    """Les lignes de la liste : (article, carte, ligne, phrase)."""
    table_noms = par_nom(cartes)
    lignes = []
    ambigues = []
    for article in articles:
        cites, amb = mentions(article, cartes, table_noms)
        ambigues.extend(amb)
        vues = set()
        for carte, numero, phrase in cites:
            if (carte.kind, carte.key) in vues:
                continue
            vues.add((carte.kind, carte.key))
            lignes.append({"article": article, "carte": carte, "ligne": numero, "phrase": phrase})
    return lignes, ambigues


def ecrire_liste(chemin, lignes):
    dossier = chemin.parent
    if not dossier.exists():
        dossier.mkdir(parents=True)
    with io.open(str(chemin), "w", encoding="utf-8", newline="") as handle:
        # LF : la convention des CSV de documents suivis par git du dépôt (mesuré le
        # 2027-01-02 sur origin/master : 7 blobs en LF sur 8 échantillonnés sous docs/).
        # Un blob en CRLF y ferait voir un diff de tout le fichier à la machine qui
        # le réécrit avec un autre réglage d'autocrlf.
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(COLONNES)
        for ligne in lignes:
            writer.writerow([
                ligne["article"].numero,
                "docs/publication/articles/%s" % ligne["article"].nom,
                ligne["article"].titre,
                ligne["carte"].kind,
                ligne["carte"].key,
                ligne["carte"].path,
                ligne["carte"].nom,
                ligne["ligne"],
                ligne["phrase"],
            ])


def ecrire_donnees(chemin, lignes, registre):
    dossier = chemin.parent
    if not dossier.exists():
        dossier.mkdir(parents=True)
    titres_fr = []
    for ligne in lignes:
        if ligne["article"].titre not in titres_fr:
            titres_fr.append(ligne["article"].titre)
    table = langues_du_registre(registre[0], registre[1], titres_fr)
    with io.open(str(chemin), "w", encoding="utf-8", newline="") as handle:
        handle.write("\t".join(COLONNES_DONNEES) + "\n")
        for ligne in lignes:
            article = ligne["article"]
            entree = table.get(article.titre)
            valeurs = entree["valeurs"] if entree else [""] * len(LANGS)
            url_key = entree["url_key"] if entree else ""
            champs = [ligne["carte"].key, ligne["carte"].kind, str(article.numero), url_key]
            for valeur in valeurs:
                if "\t" in valeur or "\n" in valeur:
                    raise SystemExit("un titre de la liste porte une tabulation : %r" % valeur)
                champs.append(valeur)
            handle.write("\t".join(champs) + "\n")


def lire_liste(chemin):
    """Les lignes de la liste, lues du fichier."""
    lignes = []
    for row in lignes_csv(chemin):
        lignes.append(row)
    return lignes


# ------------------------------------------------------------------ la vérification
def verifier(arguments):
    articles = les_articles(arguments.articles)
    cartes = les_cartes()
    attendues, ambigues = construire_liste(articles, cartes)
    trouvees = lire_liste(arguments.liste)
    ecarts = []

    def num(row):
        return int(row["article"])

    if len(trouvees) != len(attendues):
        ecarts.append("la liste compte %d ligne(s), les sources en donnent %d"
                      % (len(trouvees), len(attendues)))
    index = {}
    for row in trouvees:
        index[(num(row), row["card_kind"], row["card_key"])] = row
    for ligne in attendues:
        cle = (ligne["article"].numero, ligne["carte"].kind, ligne["carte"].key)
        row = index.get(cle)
        if row is None:
            ecarts.append("citation absente de la liste : article %d, %s %s (%s)"
                          % (cle[0], cle[1], cle[2], ligne["carte"].nom))
            continue
        if int(row["ligne"]) != ligne["ligne"]:
            ecarts.append("article %d, %s %s : la liste dit la ligne %s, elle est à la ligne %d"
                          % (cle[0], cle[1], cle[2], row["ligne"], ligne["ligne"]))
        if row["phrase"] != ligne["phrase"]:
            ecarts.append("article %d, %s %s : la phrase de la liste n'est pas celle de la ligne %d"
                          % (cle[0], cle[1], cle[2], ligne["ligne"]))
        if row["card_path"] != ligne["carte"].path or row["card_nom"] != ligne["carte"].nom:
            ecarts.append("article %d, %s %s : la liste nomme %s (%s), la source dit %s (%s)"
                          % (cle[0], cle[1], cle[2], row["card_nom"], row["card_path"],
                             ligne["carte"].nom, ligne["carte"].path))
    for cle in sorted(index):
        if not any(cle == (ligne["article"].numero, ligne["carte"].kind, ligne["carte"].key)
                   for ligne in attendues):
            ecarts.append("citation que les sources ne donnent pas : article %d, %s %s"
                          % (cle[0], cle[1], cle[2]))
    # la phrase est bien dans la ligne, et la ligne est bien celle de l'article
    for row in trouvees:
        article = None
        for candidat in articles:
            if candidat.numero == num(row):
                article = candidat
                break
        if article is None:
            ecarts.append("la liste cite l'article %s, qui n'existe pas" % row["article"])
            continue
        if int(row["ligne"]) > len(article.lignes):
            ecarts.append("article %d : la ligne %s est au-delà du fichier"
                          % (num(row), row["ligne"]))
            continue
        source = article.lignes[int(row["ligne"]) - 1]
        if row["phrase"] not in source:
            ecarts.append("article %d, ligne %s : la phrase n'est pas dans la ligne"
                          % (num(row), row["ligne"]))
    # le fichier de données de l'application est la projection de la liste
    ecarts.extend(verifier_donnees(arguments, lignes_cles(trouvees), attendues))
    # les ambiguïtés sont signalées, pas citées
    for article, numero, nom, candidats, raison in ambigues:
        print("AMBIGU : article %d, ligne %d, « %s » : %s (nœuds %s)"
              % (article.numero, numero, nom, raison,
                 ", ".join("%s %s" % (c.key, c.path) for c in candidats)))
    if ecarts:
        print("garde des liens entre articles et fiches : ROUGE (%d écart(s))" % len(ecarts))
        for ecart in ecarts:
            print("  - %s" % ecart)
        return 1
    print("garde des liens entre articles et fiches : VERT (%d citation(s), %d mention(s) ambiguë(s))"
          % (len(attendues), len(ambigues)))
    return 0


def lignes_cles(trouvees):
    return [(int(row["article"]), row["card_kind"], row["card_key"]) for row in trouvees]


def verifier_donnees(arguments, cles_liste, attendues):
    """Le fichier de données est la liste, projetée, et rien de plus."""
    ecarts = []
    if not arguments.donnees.exists():
        return ["le fichier de données de l'application est absent : %s" % arguments.donnees.name]
    lignes = io.open(str(arguments.donnees), encoding="utf-8").read().split("\n")
    lignes = [ligne for ligne in lignes if ligne.strip()]
    if not lignes:
        return ["le fichier de données de l'application est vide"]
    entete = lignes[0].split("\t")
    if entete != COLONNES_DONNEES:
        ecarts.append("le fichier de données ne porte pas les colonnes attendues : %s" % entete)
        return ecarts
    cles = []
    for ligne in lignes[1:]:
        champs = ligne.split("\t")
        if len(champs) != len(COLONNES_DONNEES):
            ecarts.append("une ligne du fichier de données a %d champ(s)" % len(champs))
            continue
        cles.append((int(champs[2]), champs[1], champs[0]))
    if sorted(cles) != sorted(cles_liste):
        ecarts.append("le fichier de données ne porte pas les mêmes citations que la liste")
    return ecarts


def imprimer_liste(arguments):
    for row in lire_liste(arguments.liste):
        print("article %s | %s %s (%s) | %s | L%s | %s"
              % (row["article"], row["card_kind"], row["card_key"], row["card_path"],
                 row["card_nom"], row["ligne"], row["phrase"]))
    return 0


def main(argv):
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    analyseur.add_argument("--mode", choices=["verifier", "construire", "liste"], default="verifier")
    analyseur.add_argument("--liste", default=str(LISTE))
    analyseur.add_argument("--donnees", default=str(DONNEES))
    analyseur.add_argument("--articles", default=str(ARTICLES))
    analyseur.add_argument("--repertoire", default=str(ROOT))
    arguments = analyseur.parse_args(argv)
    arguments.liste = pathlib.Path(arguments.liste)
    arguments.donnees = pathlib.Path(arguments.donnees)
    arguments.articles = pathlib.Path(arguments.articles)
    if not arguments.articles.exists():
        print("dossier d'articles introuvable : %s" % arguments.articles)
        return 2
    if arguments.mode == "liste":
        return imprimer_liste(arguments)
    if arguments.mode == "construire":
        articles = les_articles(arguments.articles)
        cartes = les_cartes()
        lignes, ambigues = construire_liste(articles, cartes)
        registre = articles_du_registre(REGISTRE)
        ecrire_liste(arguments.liste, lignes)
        ecrire_donnees(arguments.donnees, lignes, registre)
        print("liste écrite : %s (%d ligne(s))" % (arguments.liste, len(lignes)))
        print("données écrites : %s" % arguments.donnees)
        return 0
    return verifier(arguments)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
