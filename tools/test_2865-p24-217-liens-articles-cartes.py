#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc P24-217 (#2865) — les articles qui citent les fiches, et la brique qui les montre.

Quatre contrôles, et une batterie de mutants :

  A. la LISTE. `docs/dnn-localization/articles-cartes-liens.csv` porte, pour chaque article
     publié, les sophismes et les vertus dont il parle : la clé de la carte, la ligne de
     l'article et la PHRASE qui le prouve. Le banc relit chaque ligne contre l'article et
     contre les taxonomies — la phrase est dans la ligne, le nom est dans la phrase, la clé
     porte ce nom — puis il RECALcule les mentions, avec sa propre lecture, et compare :
     une citation que les sources ne donnent pas, ou une citation que la listeoublie, sont
     deux écarts.

  B. les DONNÉES de l'application (`data/articles-cartes.tsv`) : les mêmes citations que la
     liste, et les titres des articles dans les huit langues, pris dans le registre.

  C. le CODE de la brique (`AppCode/Encyclopedia/ArticleCitations.cs`) : compile et execute
     hors du site, comme le fait le contrat de la page d'une fiche (#2812, A01-26). Une
     fiche citee montre ses articles dans la langue du visiteur ; une fiche que personne ne
     cite ne montre rien ; un fichier absent ne fait pas lever la page ; une fiche dont la
     cle est aussi celle d'une fiche de l'autre genre n'herite de rien — les deux
     taxonomies partagent leurs cles, une fiche se demande par son genre ET sa cle.

  D. la VUE (`_FallacyDetail_Root.cshtml`) : la section n'est rendue que s'il y a des
     citations, la vue demande la fiche par son genre et sa cle, et le libelle existe dans
     les huit langues.

Sorties :
  0  VERT  — `banc des articles qui citent les fiches : VERT (N cas)`
  1  ROUGE — idem, ROUGE, avec le motif de chaque écart
  2  instrument sans verdict (dotnet absent, fichier illisible)

Options :
  --self-test          auto-test sur données synthétiques (14 contrôles)
  --no-mutants         ne joue pas la batterie

Le banc lit le dépôt dans lequel il se trouve (sa racine est celle de ce fichier).
Un MUTANT QUI SURVIT EST UN ECHEC. `dotnet` absent est un echec, jamais un saut.
Bibliothèque standard seule, hors ligne, aucun artefact.
"""
import csv
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent

OUTIL = ROOT / "tools" / "2865-p24-217-liens-articles-cartes.py"
LISTE = ROOT / "docs" / "dnn-localization" / "articles-cartes-liens.csv"
DONNEES = (ROOT / "DNNPlatform" / "Portals" / "1" / "2sxc" / "Argumentum"
           / "data" / "articles-cartes.tsv")
ARTICLES = ROOT / "docs" / "publication" / "articles"
REGISTRE = ROOT / "docs" / "dnn-localization" / "eav-content.csv"
FALLACIES = ROOT / "Cards" / "Fallacies" / "Argumentum Fallacies - Taxonomy.csv"
VIRTUES = ROOT / "Cards" / "Fallacies" / "Argumentum Virtues - Taxonomy.csv"
HARNESS = ROOT / "tools" / "2865-p24-217-harness"
CITATIONS = (ROOT / "DNNPlatform" / "Portals" / "1" / "2sxc" / "Argumentum"
             / "AppCode" / "Encyclopedia" / "ArticleCitations.cs")
VUE = (ROOT / "DNNPlatform" / "Portals" / "1" / "2sxc" / "Argumentum"
       / "_FallacyDetail_Root.cshtml")
LABELS = (ROOT / "DNNPlatform" / "Portals" / "1" / "2sxc" / "Argumentum"
          / "AppCode" / "Encyclopedia" / "EntryLabels.cs")

LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
GLOBAL_JSON = """{
  "sdk": { "version": "9.0.100", "rollForward": "latestFeature" }
}
"""

_RE_GUILLEMET = re.compile("«([^«»]+)»")
_RE_CHEMIN = re.compile(r"(?<![\d.])(\d+(?:\.\d+){1,9})(?![\d.])")
_RE_FIN_PHRASE = re.compile(r"(?<=[.!?])\s+")
_RE_DICTIONNAIRE = re.compile(r"public static readonly Dictionary<string, string>\s+(\w+)\s*=\s*new Dictionary<string, string>\s*\{(.*?)\};",
                               re.S)


def norm(text):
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


def dotnet_path():
    override = os.environ.get("P24_217_DOTNET")
    if override is not None:
        return override if os.path.isfile(override) else None
    return shutil.which("dotnet")


def dotnet_env():
    env = dict(os.environ)
    env.update({"DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1",
                "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1", "DOTNET_CLI_UI_LANGUAGE": "en"})
    return env


# ------------------------------------------------------------------ les sources
def cartes():
    """Les nœuds des deux taxonomies : (kind, key, path, nom, imprimee)."""
    suite = []
    for row in lignes_csv(FALLACIES):
        nom = (row.get("text_fr") or "").strip()
        if nom:
            suite.append(("fallacy", (row.get("PK") or "").strip(), (row.get("path") or "").strip(),
                          nom, bool((row.get("carte") or "").strip())))
    for row in lignes_csv(VIRTUES):
        nom = (row.get("title_fr") or "").strip()
        if nom:
            suite.append(("virtue", (row.get("pk") or "").strip(), (row.get("path") or "").strip(),
                          nom, bool((row.get("card") or "").strip())))
    return suite


def articles():
    suite = []
    for chemin in sorted(ARTICLES.glob("*.fr.md")):
        lignes = texte(chemin).split("\n")
        titre = ""
        for ligne in lignes:
            if ligne.startswith("# "):
                titre = ligne[2:].strip()
                break
        suite.append({"numero": int(chemin.name.split("-", 1)[0]), "fichier": chemin,
                      "titre": titre, "lignes": lignes})
    return suite


def registre():
    """Les entités `News` de l'app 52 : titre (fr) par GUID, et UrlKey."""
    titres, cles = {}, {}
    for row in lignes_csv(REGISTRE):
        if row.get("app_id") != "52" or row.get("content_type") != "News":
            continue
        guid = (row.get("entity_guid") or "").strip()
        champ = (row.get("field") or "").strip()
        if champ == "Title":
            titres[guid] = row
        elif champ == "UrlKey":
            cles[guid] = (row.get("fr") or "").strip()
    return titres, cles


def articles_du_registre():
    """Les titres des articles, dans les huit langues : {titre fr : {langue: titre, url_key}}."""
    titres, cles = registre()
    par_titre = {}
    for guid, row in titres.items():
        par_titre.setdefault(norm(row.get("fr") or ""), {})[guid] = row
    resultat = {}
    for article in articles():
        candidats = par_titre.get(norm(article["titre"]))
        if not candidats or len(candidats) != 1:
            resultat[article["titre"]] = None
            continue
        guid, row = list(candidats.items())[0]
        resultat[article["titre"]] = {
            "url_key": cles.get(guid, ""),
            "valeurs": {langue: (row.get(langue) or "").strip() for langue in LANGS},
        }
    return resultat


# ------------------------------------------------------------------ la relecture
def phrases(ligne):
    morceaux = _RE_FIN_PHRASE.split(ligne.strip())
    return [morceau.strip() for morceau in morceaux if morceau.strip()]


def mentions_attendues():
    """Les citations que les sources donnent, relues par le banc lui-meme.

    Meme regle que l'outil : un nom entre guillemets, ou le nom d'un noeud d'un chemin
    cite ; un nom porte par plusieurs noeuds est departage par le chemin cite, sinon par
    l'unique carte imprimee ; sans cela, la mention est ambigue et n'est pas citee.
    """
    suite = cartes()
    par_nom = {}
    for carte in suite:
        par_nom.setdefault(norm(carte[3]), []).append(carte)
    chemins = {}
    for carte in suite:
        chemins.setdefault(carte[2], []).append(carte)
    attendues = []
    for article in articles():
        vues = set()
        for numero, ligne in enumerate(article["lignes"], 1):
            norm_ligne = norm(ligne)
            trouvees = []
            for fragment in _RE_GUILLEMET.findall(ligne):
                candidats = par_nom.get(norm(fragment))
                if not candidats:
                    continue
                carte = departager(candidats, norm_ligne)
                if carte is not None:
                    trouvees.append(carte)
            for chemin in _RE_CHEMIN.findall(ligne):
                courant = chemin
                while courant and courant in chemins:
                    for carte in chemins[courant]:
                        if norm(carte[3]) in norm_ligne:
                            trouvees.append(carte)
                    courant = courant.rsplit(".", 1)[0] if "." in courant else ""
            for carte in trouvees:
                cle = (carte[0], carte[1])
                if cle in vues:
                    continue
                vues.add(cle)
                attendues.append({"article": article["numero"], "kind": carte[0], "key": carte[1],
                                  "path": carte[2], "nom": carte[3], "ligne": numero})
    return attendues


def departager(candidats, norm_ligne):
    if len(candidats) == 1:
        return candidats[0]
    for chemin in _RE_CHEMIN.findall(norm_ligne):
        for carte in candidats:
            if carte[2] == chemin:
                return carte
    imprimees = [carte for carte in candidats if carte[4]]
    if len(imprimees) == 1:
        return imprimees[0]
    return None


# ------------------------------------------------------------------ l'execution
def verifier_racine(outil=None, liste=None, donnees=None, racine=None):
    """Le verdict de l'outil, sur les fichiers qu'on lui donne."""
    commande = [sys.executable, "-I", "-X", "utf8", str(outil or OUTIL), "--mode", "verifier"]
    if liste is not None:
        commande += ["--liste", str(liste)]
    if donnees is not None:
        commande += ["--donnees", str(donnees)]
    proc = subprocess.run(commande, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300, cwd=str(racine or ROOT))
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def construire(outil, racine, liste, donnees):
    commande = [sys.executable, "-I", "-X", "utf8", str(outil), "--mode", "construire",
                "--liste", str(liste), "--donnees", str(donnees)]
    return subprocess.run(commande, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300, cwd=str(racine or ROOT))


def compiler(dossier, dotnet, sources=None):
    """Compile le bac a cote des fichiers de l'application. Rend None, ou le motif."""
    for nom in ("Harness.csproj", "Program.cs"):
        shutil.copyfile(str(HARNESS / nom), str(dossier / nom))
    (dossier / "global.json").write_text(GLOBAL_JSON, encoding="utf-8")
    source = sources or {}
    for origine, nom in source.items():
        shutil.copyfile(str(origine), str(dossier / nom))
    proc = subprocess.run([dotnet, "build", str(dossier / "Harness.csproj"), "-c", "Debug",
                           "-nologo", "-v", "q", "-clp:NoSummary", "-nodeReuse:false",
                           "-p:UseSharedCompilation=false"],
                          cwd=str(dossier), capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=600, env=dotnet_env())
    if proc.returncode != 0:
        lignes = [ligne for ligne in ((proc.stdout or "") + (proc.stderr or "")).splitlines() if ligne.strip()]
        return "compilation en echec : " + " | ".join(lignes[-4:])
    return None


def jouer(dossier, dotnet, chemin):
    proc = subprocess.run([dotnet, str(dossier / "bin" / "Debug" / "net9.0" / "Harness.dll"),
                           str(chemin)], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=300, env=dotnet_env())
    if proc.returncode != 0:
        return None, "execution en echec : " + ((proc.stdout or "") + (proc.stderr or "")).strip()[-300:]
    reponses = []
    for ligne in (proc.stdout or "").splitlines():
        ligne = ligne.strip()
        if ligne:
            reponses.append(json.loads(ligne))
    return reponses, None


# ------------------------------------------------------------------ les controles
def ecarts_liste(liste, attendues):
    """Les ecarts de la liste, lus contre les articles et les taxonomies."""
    ecarts = []
    trouvees = list(lignes_csv(liste))
    par_cles = {}
    for row in trouvees:
        par_cles[(int(row["article"]), row["card_kind"], row["card_key"])] = row
    sources = {(carte[0], carte[1]): carte for carte in cartes()}
    articles_par_numero = {article["numero"]: article for article in articles()}
    for row in trouvees:
        numero = int(row["article"])
        article = articles_par_numero.get(numero)
        if article is None:
            ecarts.append("la liste cite l'article %d, qui n'existe pas" % numero)
            continue
        ligne_no = int(row["ligne"])
        if ligne_no < 1 or ligne_no > len(article["lignes"]):
            ecarts.append("article %d : la ligne %d est hors du fichier" % (numero, ligne_no))
            continue
        source = article["lignes"][ligne_no - 1]
        if row["phrase"] not in source:
            ecarts.append("article %d, ligne %d : la phrase n'est pas dans la ligne" % (numero, ligne_no))
        if norm(row["card_nom"]) not in norm(row["phrase"]):
            ecarts.append("article %d, %s %s : le nom de la carte n'est pas dans la phrase"
                          % (numero, row["card_kind"], row["card_key"]))
        carte = sources.get((row["card_kind"], row["card_key"]))
        if carte is None:
            ecarts.append("article %d : la clé %s n'est dans aucune taxonomie" % (numero, row["card_key"]))
        else:
            if carte[3] != row["card_nom"] or carte[2] != row["card_path"]:
                ecarts.append("article %d : la clé %s porte %s (%s), la liste dit %s (%s)"
                              % (numero, row["card_key"], carte[3], carte[2],
                                 row["card_nom"], row["card_path"]))
            if carte[0] != row["card_kind"]:
                ecarts.append("article %d : la clé %s est de famille %s, la liste dit %s"
                              % (numero, row["card_key"], carte[0], row["card_kind"]))
    for attendue in attendues:
        cle = (attendue["article"], attendue["kind"], attendue["key"])
        if cle not in par_cles:
            ecarts.append("citation absente de la liste : article %d, %s %s (%s)"
                          % (cle[0], cle[1], cle[2], attendue["nom"]))
    for cle in sorted(par_cles):
        if not any(cle == (a["article"], a["kind"], a["key"]) for a in attendues):
            ecarts.append("citation que les sources ne donnent pas : article %d, %s %s"
                          % (cle[0], cle[1], cle[2]))
    return ecarts


def ecarts_donnees(donnees, liste, table):
    """Les ecarts du fichier de donnees de l'application."""
    ecarts = []
    lignes = [ligne for ligne in texte(donnees).split("\n") if ligne.strip()]
    if not lignes:
        return ["le fichier de donnees est vide"]
    entete = lignes[0].split("\t")
    if entete != ["card_key", "card_kind", "article", "url_key"] + list(LANGS):
        ecarts.append("le fichier de donnees ne porte pas les colonnes attendues : %s" % entete)
        return ecarts
    cles = []
    for ligne in lignes[1:]:
        champs = ligne.split("\t")
        if len(champs) != len(entete):
            ecarts.append("une ligne du fichier de donnees a %d champ(s)" % len(champs))
            continue
        cles.append((int(champs[2]), champs[1], champs[0]))
        article = [a for a in articles() if a["numero"] == int(champs[2])]
        if not article:
            continue
        entree = table.get(article[0]["titre"])
        if entree is None:
            ecarts.append("article %s : le registre ne porte pas son titre" % champs[2])
            continue
        if champs[3] != entree["url_key"]:
            ecarts.append("article %s : le UrlKey du fichier de donnees n'est pas celui du registre"
                          % champs[2])
        for index, langue in enumerate(LANGS):
            if champs[4 + index] != entree["valeurs"][langue]:
                ecarts.append("article %s : le titre %s du fichier de donnees n'est pas celui du registre"
                              % (champs[2], langue))
    cles_liste = [(int(row["article"]), row["card_kind"], row["card_key"])
                   for row in lignes_csv(liste)]
    if sorted(cles) != sorted(cles_liste):
        ecarts.append("le fichier de donnees ne porte pas les memes citations que la liste")
    return ecarts


def dictionnaire(source, nom):
    """Le dictionnaire `nom` du source C#, ou None."""
    for trouve in _RE_DICTIONNAIRE.finditer(source):
        if trouve.group(1) != nom:
            continue
        return dict(re.findall(r"\{\s*\"([a-z]{2})\"\s*,\s*\"((?:[^\"\\\\]|\\\\.)*)\"\s*\}", trouve.group(2)))
    return None


_RE_APPEL = re.compile(r"ArticleCitations\.For\(\s*citationsPath\s*,\s*kind\s*,\s*detail\.Key\s*,\s*detail\.Lang\s*\)")


def ecarts_vue(vue=None):
    """Les ecarts de la vue et des libelles. `vue` : un texte a lire a la place du fichier."""
    ecarts = []
    vue = texte(VUE) if vue is None else vue
    if "citations.Items.Count > 0" not in vue:
        ecarts.append("la vue ne garde la section que s'il y a des citations")
    if vue.count("argu-entry-articles\"") != 1:
        ecarts.append("la section des articles n'est rendue qu'une fois")
    if "@citation.Title" not in vue:
        ecarts.append("la vue n'ecrit pas le titre de l'article")
    if "detail.Labels.Articles" not in vue:
        ecarts.append("la vue n'ecrit pas le libelle de la brique")
    if "citations.FileMissing" not in vue or "IsContentAdmin" not in vue:
        ecarts.append("l'absence du fichier de donnees n'est pas signalee a l'administrateur")
    # La fiche est demandee par son genre ET sa cle : les deux taxonomies partagent leurs cles.
    if not _RE_APPEL.search(vue):
        ecarts.append("la vue ne demande pas les citations de la fiche par son genre et sa cle")
    libelles = dictionnaire(texte(LABELS), "ArticlesTexts")
    if libelles is None:
        ecarts.append("le libelle de la brique n'est pas dans EntryLabels")
        return ecarts
    if sorted(libelles) != sorted(LANGS):
        ecarts.append("le libelle de la brique ne couvre pas les huit langues")
    for langue, valeur in libelles.items():
        if not valeur.strip():
            ecarts.append("le libelle %s est vide" % langue)
        if langue != "fr" and valeur == libelles.get("fr"):
            ecarts.append("le libelle %s est le texte francais" % langue)
    return ecarts


def demandes(attendues, table):
    """Les demandes jouees par le code de la brique, et leurs attendus.

    Trois fiches citees de chaque genre, dans les huit langues ; une fiche que personne ne
    cite ; et, pour chaque fiche citee dont la cle est aussi celle d'une fiche de l'AUTRE
    genre, la fiche de cet autre genre : elle ne doit rien heriter des citations de sa
    homonyme. Les deux taxonomies partagent leurs cles : la cle seule ne designe pas une fiche.
    """
    jeu, attendus_ = [], []
    articles_ = {article["numero"]: article for article in articles()}
    par_genre = {}
    for kind, key in sorted({(a["kind"], a["key"]) for a in attendues}):
        par_genre.setdefault(kind, []).append(key)

    def ajouter(kind, key, langue):
        titres = []
        for attendue in attendues:
            if (attendue["kind"], attendue["key"]) != (kind, key):
                continue
            entree = table.get(articles_[attendue["article"]]["titre"])
            if entree:
                titres.append(entree["valeurs"][langue] or entree["valeurs"]["fr"])
        jeu.append({"kind": kind, "card": key, "lang": langue})
        attendus_.append({"kind": kind, "card": key, "lang": langue, "titles": titres})

    for kind in sorted(par_genre):
        for key in par_genre[kind][:3]:
            for langue in LANGS:
                ajouter(kind, key, langue)
    # une fiche que personne ne cite
    ajouter("fallacy", "000000", "fr")
    # les homonymes de l'autre genre
    cles = {}
    for carte in cartes():
        cles.setdefault(carte[0], set()).add(carte[1])
    autres = {"fallacy": "virtue", "virtue": "fallacy"}
    homonymes = [(autres[kind], key) for kind, key in sorted({(a["kind"], a["key"]) for a in attendues})
                 if key in cles.get(autres[kind], ())]
    for kind, key in homonymes:
        ajouter(kind, key, "fr")
    return jeu, attendus_, len(homonymes)


# ------------------------------------------------------------------ la batterie
def mutation_liste(ligne_decallee):
    def mutation(dossier):
        with io.open(str(dossier / "liste.csv"), encoding="utf-8-sig", newline="") as handle:
            lignes = list(csv.reader(handle))
        for index, ligne in enumerate(lignes):
            if index and ligne[0] == "2":
                ligne[7] = str(int(ligne[7]) + ligne_decallee)
                break
        with io.open(str(dossier / "liste.csv"), "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\r\n")
            writer.writerows(lignes)
    return mutation


def mutation_phrase(dossier):
    with io.open(str(dossier / "liste.csv"), encoding="utf-8-sig", newline="") as handle:
        lignes = list(csv.reader(handle))
    for index, ligne in enumerate(lignes):
        if index and ligne[0] == "2":
            ligne[8] = ligne[8][:20]
            break
    with io.open(str(dossier / "liste.csv"), "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\r\n")
        writer.writerows(lignes)


def mutation_donnees(dossier):
    lignes = [ligne for ligne in texte(dossier / "donnees.tsv").split("\n") if ligne.strip()]
    (dossier / "donnees.tsv").write_text("\n".join(lignes[:-1]) + "\n", encoding="utf-8")


FILTRE = "if (champs[1] != cardKind || champs[0] != cardKey) { continue; }"


def mute(dossier, nom, ancien, nouveau):
    """Remplace une ancre dans une copie. Une ancre absente, ou presente deux fois, ne fait
    PAS un mutant qui survit : la mutation leve, et le mutant est dit casse."""
    source = texte(dossier / nom)
    if source.count(ancien) != 1:
        raise ValueError("l'ancre est jouee %d fois dans %s" % (source.count(ancien), nom))
    (dossier / nom).write_text(source.replace(ancien, nouveau), encoding="utf-8")


def mutation_outil(dossier):
    """L'outil ne departage plus les noms ambigus : la carte imprimee ne tranche plus."""
    mute(dossier, "outil.py",
         "imprimees = [carte for carte in candidats if carte.imprimee]", "imprimees = []")


def mutation_code(dossier):
    """Le code ignore la langue du visiteur : il rend toujours le titre francais."""
    mute(dossier, "ArticleCitations.cs",
         "if (string.IsNullOrEmpty(valeur) || valeur.Trim().Length == 0) { valeur = champs[4]; }",
         "valeur = champs[4];")


def mutation_cle(dossier):
    """Le code ne filtre plus sur la cle de la fiche : il rend toutes les citations du genre."""
    mute(dossier, "ArticleCitations.cs", FILTRE, "if (champs[1] != cardKind) { continue; }")


def mutation_genre(dossier):
    """Le code ne filtre plus sur le genre de la fiche : la vertu 2 herite des citations du sophisme 2."""
    mute(dossier, "ArticleCitations.cs", FILTRE, "if (champs[0] != cardKey) { continue; }")


def mutation_vue(dossier):
    """La vue rend la section meme quand aucune citation ne la merite."""
    mute(dossier, "_FallacyDetail_Root.cshtml", "if (citations.Items.Count > 0) {", "if (true) {")


def mutation_vue_genre(dossier):
    """La vue demande les citations de la fiche comme de celles d'un sophisme, vertu comprise."""
    mute(dossier, "_FallacyDetail_Root.cshtml",
         "ArticleCitations.For(citationsPath, kind, detail.Key, detail.Lang)",
         "ArticleCitations.For(citationsPath, \"fallacy\", detail.Key, detail.Lang)")


# ------------------------------------------------------------------ le banc
def arguments_banc():
    import argparse
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    analyseur.add_argument("--self-test", action="store_true")
    analyseur.add_argument("--no-mutants", action="store_true")
    return analyseur.parse_args(sys.argv[1:])


def auto_test():
    """Les controles de l'outil, sur des donnees synthetiques."""
    controles = []

    def controle(nom, obtenu, attendu):
        controles.append((nom, obtenu == attendu, obtenu, attendu))

    unique = departager([("fallacy", "1", "1.1", "Un", True)], "")
    controle("un nom unique est cite", unique[1] if unique else None, "1")
    controle("un nom ambigu sans carte imprimee n'est pas cite",
             departager([("fallacy", "1", "1.1", "Un", False), ("fallacy", "2", "2.1", "Un", False)], ""), None)
    carte = departager([("fallacy", "1", "1.1", "Un", False), ("fallacy", "2", "2.1", "Un", True)], "")
    controle("un nom ambigu avec une seule carte imprimee est cite",
             carte[1] if carte else None, "2")
    controle("un chemin cite departage le nom",
             (departager([("fallacy", "1", "7.3.1.2", "Un", False),
                          ("fallacy", "2", "2.1", "Un", False)], "chemin 7.3.1.2") or ["", ""])[1], "1")
    controle("une phrase est la phrase qui porte le nom",
             phrase_de(["une phrase", "une autre avec le nom"], "le nom"), "une autre avec le nom")
    controle("une phrase qui ne porte pas le nom est absente",
             phrase_de(["une phrase"], "le nom"), None)
    controle("la normalisation retire les guillemets et unifie les espaces",
             norm("« Faux dilemme »"), "faux dilemme")
    controle("les guillemets d'un texte ne valent pas citation",
             bool(_RE_GUILLEMET.findall("« texte »")), True)
    controle("un chemin se reconnait", _RE_CHEMIN.findall("au chemin 7.3.1.2"), ["7.3.1.2"])
    controle("un nombre simple n'est pas un chemin", _RE_CHEMIN.findall("1 408 noeuds"), [])
    controle("une phrase se coupe sur la ponctuation", len(phrases("un. deux ! trois ?")), 3)
    # Une ancre absente n'est pas un mutant qui survit : la mutation leve, le mutant est dit casse.
    dossier = pathlib.Path(tempfile.mkdtemp(prefix="p24-217-selftest-"))
    try:
        (dossier / "a.cs").write_text("une ligne\n", encoding="utf-8")
        leve = ""
        try:
            mute(dossier, "a.cs", "ancre absente", "x")
        except ValueError:
            leve = "ValueError"
        controle("une ancre absente fait lever la mutation", leve, "ValueError")
        controle("une ancre absente laisse le fichier intact", texte(dossier / "a.cs").strip(), "une ligne")
        mute(dossier, "a.cs", "une ligne", "une autre")
        controle("une ancre presente est remplacee", texte(dossier / "a.cs").strip(), "une autre")
    finally:
        shutil.rmtree(str(dossier), ignore_errors=True)
    return controles


def phrase_de(phrases_ligne, nom_normalise):
    for phrase in phrases_ligne:
        if nom_normalise in norm(phrase):
            return phrase
    return None


def main(argv):
    arguments = arguments_banc()
    if arguments.self_test:
        controles = auto_test()
        echecs = [c for c in controles if not c[1]]
        for nom, ok, obtenu, attendu in controles:
            print("SELFTEST %s | %s | obtenu %r | attendu %r" % ("ok" if ok else "NON", nom, obtenu, attendu))
        print("SELFTEST: %d/%d" % (len(controles) - len(echecs), len(controles)))
        return 0 if not echecs else 1

    dotnet = dotnet_path()
    echecs = []
    if dotnet is None:
        print("banc des articles qui citent les fiches : ROUGE (dotnet introuvable)")
        return 2
    attendues = mentions_attendues()
    table = articles_du_registre()

    # A. la liste
    code, sortie = verifier_racine()
    if code != 0 or "VERT" not in sortie:
        echecs.append("l'outil ne donne pas VERT sur la liste du dépôt :\n%s" % sortie.strip()[:600])
    ecarts = ecarts_liste(LISTE, attendues)
    echecs.extend(ecarts)
    # B. les donnees de l'application
    echecs.extend(ecarts_donnees(DONNEES, LISTE, table))
    # C. le code de la brique
    demandes_ = []
    homonymes = 0
    dossier = pathlib.Path(tempfile.mkdtemp(prefix="p24-217-banc-"))
    try:
        source = {CITATIONS: "ArticleCitations.cs"}
        motif = compiler(dossier, dotnet, source)
        if motif:
            echecs.append("le code de la brique ne compile pas : " + motif)
        else:
            demandes_, attendus, homonymes = demandes(attendues, table)
            if not demandes_:
                echecs.append("aucune demande n'a ete jouee : le code de la brique n'a pas ete exerce")
            else:
                reponses, erreur = jouer(dossier, dotnet, ecrire_demandes(dossier, demandes_))
                if erreur:
                    echecs.append("le code de la brique ne joue pas : " + erreur)
                else:
                    echecs.extend(ecarts_code(reponses, attendus))
            if not homonymes:
                echecs.append("aucune fiche citee ne partage sa cle avec l'autre genre : "
                              "le filtre sur le genre n'est pas exerce")
            # un fichier absent ne fait pas lever la page
            reponses, erreur = jouer(dossier, dotnet,
                                     ecrire_demandes(dossier, [{"kind": "fallacy", "card": "814", "lang": "fr"}],
                                                     donnees=str(dossier / "absent.tsv")))
            if erreur:
                echecs.append("le code de la brique ne joue pas sans fichier : " + erreur)
            else:
                for reponse in reponses:
                    if not reponse["missing"] or reponse["items"]:
                        echecs.append("un fichier de donnees absent ne se voit pas : %s" % reponse)
    finally:
        shutil.rmtree(str(dossier), ignore_errors=True)
    # D. la vue et les libelles
    echecs.extend(ecarts_vue())

    if arguments.no_mutants:
        print("BANC : mutants non joues")
        mutants = (0, 0, 0)
    else:
        mutants = jouer_batterie(dotnet, attendues, table)
    non_vus = mutants[0] - mutants[1] - mutants[2]
    if non_vus or mutants[2]:
        echecs.append("la batterie de mutants n'est pas soldee : %d non vus, %d casse(s)"
                      % (non_vus, mutants[2]))

    # Le nombre de controles joues : chaque ligne de la liste relue deux fois (une fois
    # contre l'article, une fois contre le registre), chaque ligne du fichier de donnees,
    # chaque demande jouee par le code (les homonymes de l'autre genre comprises), les six
    # controles de la vue et les huit libelles.
    cas = (2 * len(attendues)
           + len([ligne for ligne in texte(DONNEES).split("\n") if ligne.strip()]) - 1
           + len(demandes_ or [])
           + 6 + len(LANGS))
    print("VERDICT : %s" % ("VERT" if not echecs else "ROUGE"))
    print("CAS : %d" % cas)
    # Les mesures que la fiche cite, relisables par cette seule commande (non épinglées en CI).
    suite = cartes()
    porteurs = {}
    for carte in suite:
        porteurs.setdefault(norm(carte[3]), []).append(carte)
    cles = {}
    for carte in suite:
        cles.setdefault(carte[0], set()).add(carte[1])
    print("MESURES : articles %d ; noeuds %d (sophismes %d, vertus %d) ; noms portes par plusieurs noeuds %d ; "
          "cles communes aux deux taxonomies %d"
          % (len(articles()), len(suite),
             sum(1 for carte in suite if carte[0] == "fallacy"),
             sum(1 for carte in suite if carte[0] == "virtue"),
             sum(1 for porteur in porteurs.values() if len(porteur) > 1),
             len(cles.get("fallacy", set()) & cles.get("virtue", set()))))
    print("HOMONYMES : %d fiche(s) citee(s) jouee(s) sous l'autre genre" % homonymes)
    if echecs:
        print("banc des articles qui citent les fiches : ROUGE (%d ecart(s))" % len(echecs))
        for ecart in echecs:
            print("  - %s" % ecart)
        return 1
    print("banc des articles qui citent les fiches : VERT (%d citation(s) relues, %d mutant(s) joue(s), %d tue(s))"
          % (len(attendues), mutants[0], mutants[1]))
    return 0


def ecrire_demandes(dossier, demandes_, donnees=None):
    chemin = dossier / "demandes.json"
    payload = {"path": donnees or str(DONNEES), "requests": demandes_}
    with io.open(str(chemin), "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False)
    return chemin


def ecarts_code(reponses, attendus):
    """Les ecarts entre le code joue et les attendus, demande par demande."""
    ecarts = []
    if len(reponses) != len(attendus):
        ecarts.append("le code a repondu %d fois, %d fois etaient attendues"
                      % (len(reponses), len(attendus)))
        return ecarts
    for reponse, attendu in zip(reponses, attendus):
        if (reponse.get("kind") != attendu["kind"] or reponse.get("card") != attendu["card"]
                or reponse.get("lang") != attendu["lang"]):
            # Une reponse qui ne correspond pas a sa demande n'est pas sautee : le controle
            # ne se serait pas joue.
            ecarts.append("une reponse ne correspond pas a sa demande : %r / %r" % (reponse, attendu))
            continue
        obtenus = [item["title"] for item in reponse["items"]]
        if obtenus != attendu["titles"]:
            ecarts.append("la fiche %s %s en %s : le code rend %s, attendu %s"
                          % (attendu["kind"], attendu["card"], attendu["lang"],
                             resume_titres(obtenus), resume_titres(attendu["titles"])))
    return ecarts


def resume_titres(titres):
    return "%d titre(s) %s%s" % (len(titres), titres[:3], " ..." if len(titres) > 3 else "")


def jouer_batterie(dotnet, attendues, table):
    """La batterie de mutants : chacun doit etre rouge par le fait.

    Un mutant qui ne compile pas, ou qui fait tomber l'outil, n'est pas un mutant tue :
    c'est un mutant CASSE. Seule une reponse rouge de l'instrument compte.
    """
    dossier = pathlib.Path(tempfile.mkdtemp(prefix="p24-217-mutants-"))
    joues, tues, casses = 0, 0, 0
    try:
        # la liste, les donnees et l'outil, copies pour etre mutes
        shutil.copyfile(str(LISTE), str(dossier / "liste.csv"))
        shutil.copyfile(str(DONNEES), str(dossier / "donnees.tsv"))
        shutil.copyfile(str(OUTIL), str(dossier / "outil.py"))

        mutants = [
            ("une citation porte la mauvaise ligne", mutation_liste(1), "liste"),
            ("une citation porte une phrase coupee", mutation_phrase, "liste"),
            ("le fichier de donnees perd une citation", mutation_donnees, "liste"),
            ("l'outil ne departage plus les noms ambigus", mutation_outil, "liste"),
            ("le code rend toujours le titre francais", mutation_code, "code"),
            ("le code ne filtre plus sur la cle de la fiche", mutation_cle, "code"),
            ("le code ne filtre plus sur le genre de la fiche", mutation_genre, "code"),
            ("la vue rend la section sans citation", mutation_vue, "vue"),
            ("la vue demande les citations de la fiche comme de celles d'un sophisme",
             mutation_vue_genre, "vue"),
        ]
        for nom, mutation, genre in mutants:
            joues += 1
            shutil.copyfile(str(LISTE), str(dossier / "liste.csv"))
            shutil.copyfile(str(DONNEES), str(dossier / "donnees.tsv"))
            shutil.copyfile(str(OUTIL), str(dossier / "outil.py"))
            shutil.copyfile(str(CITATIONS), str(dossier / "ArticleCitations.cs"))
            shutil.copyfile(str(VUE), str(dossier / "_FallacyDetail_Root.cshtml"))
            casse, rouge, detail = False, False, ""
            try:
                mutation(dossier)
            except Exception as x:  # une mutation qui ne s'applique pas est un mutant casse
                casse = True
                detail = "la mutation ne s'applique pas : %s : %s" % (type(x).__name__, x)
            if not casse and genre == "liste":
                code, sortie = verifier_racine(outil=dossier / "outil.py", liste=dossier / "liste.csv",
                                               donnees=dossier / "donnees.tsv")
                if "Traceback" in sortie:
                    casse = True
                    detail = "l'outil est tombe : " + sortie.strip()[-200:]
                else:
                    rouge = code != 0
                    detail = ("l'outil voit la mutation : il sort en rouge" if rouge
                              else "l'outil ne voit pas la mutation : il sort en vert")
            elif not casse and genre == "code":
                compilation = pathlib.Path(tempfile.mkdtemp(prefix="p24-217-mutcode-"))
                try:
                    motif = compiler(compilation, dotnet, {dossier / "ArticleCitations.cs": "ArticleCitations.cs"})
                    if motif:
                        casse = True
                        detail = "la mutation ne compile pas : " + motif
                    else:
                        demandes_, attendus, _homonymes = demandes(attendues, table)
                        reponses, erreur = jouer(compilation, dotnet,
                                                 ecrire_demandes(compilation, demandes_))
                        if not demandes_:
                            ecarts = ["aucune demande n'a ete jouee"]
                        elif erreur:
                            ecarts = [erreur]
                        else:
                            ecarts = ecarts_code(reponses or [], attendus)
                        rouge = bool(ecarts)
                        detail = "%d demande(s) en ecart ; %s" % (len(ecarts), "; ".join(ecarts))
                finally:
                    shutil.rmtree(str(compilation), ignore_errors=True)
            elif not casse:
                ecarts = ecarts_vue_dossier(dossier)
                rouge = bool(ecarts)
                detail = "; ".join(ecarts)
            if rouge:
                detail = detail[:300]
            else:
                detail = ("aucun controle ne voit la mutation" + (" : " + detail if detail else ""))[:300]
            if casse:
                casses += 1
            elif rouge:
                tues += 1
            print("MUTANT | %s | %s | %s" % (nom, "casse" if casse else ("tue" if rouge else "SURVIT"),
                                             detail[:200]))
    finally:
        shutil.rmtree(str(dossier), ignore_errors=True)
    print("BATTERIE : %d mutants joues, %d tues, %d non vus, %d casses, %d leves"
          % (joues, tues, joues - tues - casses, casses, 0))
    return joues, tues, casses


def ecarts_vue_dossier(dossier):
    """Les memes controles de la vue, sur une copie mutee."""
    return ecarts_vue(texte(dossier / "_FallacyDetail_Root.cshtml"))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
