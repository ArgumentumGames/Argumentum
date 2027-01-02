#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Releve des violations de la Content Security Policy en mode Report Only (#2607, grain P23-84).

    python -I tools/2607-p23-84-releve-csp.py --self-test
    python tools/2607-p23-84-releve-csp.py --self-test-navigateur
    python tools/2607-p23-84-releve-csp.py --json .tmp/p23-84.json --markdown .tmp/p23-84.md
    python -I tools/2607-p23-84-releve-csp.py --depuis-json .tmp/p23-84.json --markdown .tmp/p23-84.md

POURQUOI. Le palier 2 de #131 a pose le 07/12 une `Content-Security-Policy-Report-Only`
sur le site servi, avec la valeur derivee par P23-66. Report-Only ne bloque RIEN :
la page fonctionne, et la seule trace d'une ressource que la version bloquante
refuserait est une ligne dans la console du navigateur. Un controle fonctionnel
est donc aveugle sur ce point : il faut LIRE LA CONSOLE d'un vrai navigateur.
L'inventaire de P23-66 a liste les origines chargees ; il n'a pas dit si la valeur
posee les couvre toutes, ni si le site ecrit du `eval` (que la valeur refuse
exprès). Ce releve repond aux deux, page par page.

CE QUE CELA FAIT (et ne fait pas)
    - Charge chaque URL du perimetre de P23-66 (les 120 pages : 8 langues x 9
      routes — les 5 du bilan P23-54, puis, depuis le 2027-01-01, `/Sophismes`
      et `/Vertus`, et, depuis le 2027-01-02, les deux fiches de detail
      `/Sophismes/pk/813` et `/Vertus/pk/1` —, un article par langue, les 4
      gabarits de carte mentale et `/Login`) dans un Chromium (Playwright), en
      LECTURE SEULE, et lit la console.
    - Garde chaque ligne « Content Security Policy », en extrait le mode
      (report-only / bloquant), la nature du refus, la directive en cause, la
      ressource refusee et son origine, et le document qui rapporte.
    - Dit, pour chaque page, si l'en-tête a ete SERVI : sans en-tête, « 0 violation »
      n'est pas une mesure (zero structurel), et le releve le nomme.
    - Agrege : tableau page x directive x origine refusee, puis directive x origine
      x nombre de pages.
    - N'ecrit rien dans le depot ni sur le site : stdout, `--json`, `--markdown`.

CE QUI EST MESURE, PAS SUPPOSE
    - Sous Playwright 1.52 / Chromium 136 (mesure du 2026-12-14), les violations
      Report-Only arrivent dans l'evenement `console` surtout avec le type `info`,
      parfois `error`. Un filtre sur le type les perdrait : l'instrument ne filtre
      pas sur le type.
    - Les messages sont en anglais, meme avec `locale="fr-FR"`. Chromium 151 /
      Playwright 1.62 ecrit d'autres formes (mesurees par po-2024, revue 6339522798) ;
      elles sont epinglees hors ligne, sans faire disparaitre les témoins 136.
    - En Report-Only, un `eval` refuse n'est PAS bloque : aucune exception n'est
      levee, la page marche. Il ne se voit que dans la console.

CONDITION D'EXECUTION
    - `--self-test` : hors reseau, std-lib seul, executable en mode isole (`-I`).
      Eprouve l'analyse des messages, la deduplication, le zero structurel, le
      tableau et le verdict, avec un MUTANT par garde.
    - `--self-test-navigateur` : Playwright + Chromium, AUCUN reseau (les pages
      sont servies par routage). Prouve le canal de lecture contre le vrai texte
      du navigateur : le temoin de lecture que joue aussi chaque releve reel.
    - Releve reel : reseau vers le site public + Chromium (`playwright install
      chromium`). Le temoin de lecture est joue AVANT et APRES le releve ; s'il
      n'est pas vu entier, rien n'est conclu (code 3).
    - `--politique-essai FICHIER` : le meme releve sous une politique CANDIDATE,
      posee dans le navigateur seul (rien n'est ecrit sur le site). A jouer avant
      de faire poser une valeur. Une page qui n'a pas recu la candidate n'est pas
      mesuree ; les redirections ne sont pas nommees dans ce mode.
    - `--largeur PIXELS` : la largeur de la fenetre (1280 par defaut). Une feuille
      de style ne demande pas les memes images a un telephone : un releve a une
      seule largeur ne dit rien de l'autre (mesure du 2026-12-31).
    - `--routes` : une route commence par `/`. Une route qui ne commence pas par `/`
      est refusee, en la nommant, AVANT toute visite : sous Git Bash, un argument
      qui commence par `/` est transforme en chemin Windows (`C:/Program Files/Git/…`)
      et le releve visiterait des adresses qui n'existent pas (W2-124).

SORTIE
    `0` : tout a ete mesure. `2` : au moins une ligne `ECHEC|`. `1` : argument
    invalide ou dependance absente. `3` : le temoin de lecture n'a pas ete vu
    entier -- le releve ne prouve rien, il n'est pas publiable.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import time
import urllib.parse

ICI = os.path.dirname(os.path.abspath(__file__))
PERIMETRE = os.path.join(ICI, "131-p23-66-origines-csp.py")

ENTETE_RO = "content-security-policy-report-only"
ENTETE_CSP = "content-security-policy"
MARQUEUR_RO = "[Report Only]"
MODE_RO = "report-only"
MODE_BLOQUANT = "bloquant"

# L'utilisateur-agent et la locale de P23-66 : le meme perimetre dans les memes
# conditions, sinon deux releves ne se comparent pas.
AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 sondes-131")
LOCALE = "fr-FR"
# La largeur par defaut de Playwright : celle de tous les releves d'avant `--largeur`.
LARGEUR = 1280

ORIGINE_EN_LIGNE = "(en ligne)"
ORIGINE_SANS_RESSOURCE = "(sans ressource)"

FAILURES = []
_ACTIF = {}

_perimetre = None


def perimetre():
    """Le module de P23-66, charge par chemin : le perimetre des 120 pages n'a
    qu'UNE source. Le nom du fichier commence par un chiffre, d'ou importlib."""
    global _perimetre
    if _perimetre is None:
        spec = importlib.util.spec_from_file_location("p23_66_origines", PERIMETRE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        _perimetre = module
    return _perimetre


def origin_of(url):
    return perimetre().origin_of(url)


def emettre(ligne):
    """Une ligne sur la sortie standard, toujours imprimable (console en page de
    codes 437 comprise) : tout caractere non ASCII est escape, jamais perdu."""
    sys.stdout.write(ligne.encode("ascii", "backslashreplace").decode("ascii") + "\n")
    sys.stdout.flush()


def empreinte(valeur):
    """`empreinte:longueur` d'un en-tete : de dire s'il a change sans le recopier."""
    if valeur is None:
        return None
    brut = valeur.encode("utf-8", "replace")
    return "%s:%d" % (hashlib.sha256(brut).hexdigest()[:12], len(brut))


def fail(message):
    FAILURES.append(message)
    emettre("ECHEC|%s" % message)


def _impl(nom):
    """Le point de substitution des mutants : la fonction active, ou l'originale."""
    return _ACTIF.get(nom) or globals()[nom]


# ---------------------------------------------------------------------------
# Analyse des messages de console
# ---------------------------------------------------------------------------

# Une ressource citee par la console commence toujours par un schema (la
# console rend l'URL resolue) et est citee entre apostrophes (forme mesuree)
# ou entre chevrons (forme construite, non mesuree : les deux sont lues,
# aucune n'est supposee). Le schema est exige juste apres l'apostrophe
# ouvrante : une apostrophe adverse (celle de « document's ») decalerait toutes
# les paires d'un appariement depuis la gauche et sauterait la vraie ressource.
RE_CIBLE = re.compile(r"'([a-z][a-z0-9+.-]*:[^']*)'", re.I)
RE_CIBLE_CHEVRONS = re.compile(r"«\s*([a-z][a-z0-9+.-]*:[^»]*?)\s*»", re.I)
# La directive en cause : un nom de directive CSP suivi d'un espace, entre
# guillemets ou entre chevrons.
RE_DIRECTIVE = re.compile(r"[\"]([a-z]+(?:-[a-z]+)+)(?=[ \"'])")
# Forme 151 d'un refus en ligne : la directive ET ses sources sont entre une
# paire d'apostrophes, SANS deux-points (« directive 'script-src 'self''. »,
# mesure du 2026-12-31 sur Chromium 151.0.7922.34). La premiere version exigeait
# les deux-points d'une forme rapportee : la directive sortait vide, et seul le
# temoin navigateur l'a vu. Les deux ecritures sont lues.
RE_DIRECTIVE_151 = re.compile(r"\bdirective:?\s*'([a-z]+(?:-[a-z]+)+)\s+")
# Le texte entier de cette directive : jusqu'a l'apostrophe fermante, celle que
# suit le point de fin de phrase.
RE_POLITIQUE_151 = re.compile(r"\bdirective:?\s*'([a-z]+(?:-[a-z]+)+\s.*?)'\.(?:\s|$)")
RE_DIRECTIVE_CHEVRONS = re.compile(r"«\s*([a-z]+(?:-[a-z]+)+)(?=[ »])")
# La directive qui n'etait pas explicite et dont une autre a servi de repli.
RE_NOTE = re.compile(r"Note that '([a-z-]+)' was not explicitly set")

# Nature du refus, lue sur les premiers mots du message (formes MESUREES sur
# Chromium 136 le 2026-12-14 et Chromium 151 par po-2024, revue 6339522798).
# Un motif inconnu n'est jamais jete : il est garde, classe `autre` et signale.
MOTIFS = (
    (r"Refused to set the document's base URI to", "base-uri"),
    (r"Setting the document's base URI to", "base-uri"),
    (r"Refused to apply inline style", "style-en-ligne"),
    (r"Applying inline style", "style-en-ligne"),
    (r"Refused to load the stylesheet", "style"),
    (r"Loading the stylesheet", "style"),
    (r"Refused to execute inline script", "script-en-ligne"),
    (r"Executing inline script", "script-en-ligne"),
    (r"Refused to execute inline event handler", "gestionnaire-evenement-en-ligne"),
    (r"Executing inline event handler", "gestionnaire-evenement-en-ligne"),
    (r"Refused to execute JavaScript URL", "url-javascript"),
    (r"Executing JavaScript URL", "url-javascript"),
    (r"Refused to evaluate a string as JavaScript", "eval"),
    (r"Evaluating a string as JavaScript", "eval"),
    (r"Refused to load the script", "script"),
    (r"Loading the script", "script"),
    (r"Refused to load the image", "image"),
    (r"Loading the image", "image"),
    (r"Refused to load the font", "police"),
    (r"Loading the font", "police"),
    (r"Refused to load plugin data from", "objet"),
    (r"Loading plugin data from", "objet"),
    (r"Refused to load the document", "document"),
    (r"Loading the document", "document"),
    (r"Refused to frame", "cadre"),
    (r"Framing '", "cadre"),
    (r"Refused to connect to", "connexion"),
    (r"Connecting to", "connexion"),
    (r"Refused to create a (?:shared )?worker from", "worker"),
    (r"Creating a (?:shared )?worker from", "worker"),
    (r"Refused to load (?:the )?manifest from", "manifest"),
    (r"Loading (?:the )?manifest from", "manifest"),
    (r"Refused to load (?:the )?media from", "media"),
    (r"Loading (?:the )?media from", "media"),
)

# Les natures qui designent une RESSOURCE. Les autres (en ligne, eval) n'en ont
# pas : sur un eval, la premiere chaine entre apostrophes du message est
# `'unsafe-eval'` -- la lire comme une ressource inventerait une origine.
NATURES_AVEC_RESSOURCE = frozenset((
    "base-uri", "style", "script", "image", "police", "objet", "document", "cadre",
    "connexion", "worker", "manifest", "media", "gestionnaire-evenement-en-ligne",
    "url-javascript", "autre"))

ORIGINE_SANS_RESSOURCE = {
    "script-en-ligne": ORIGINE_EN_LIGNE,
    "style-en-ligne": ORIGINE_EN_LIGNE,
    "eval": "(aucune)",
}

ATTRIBUTEE = "attribuee"
DOCUMENT_TIERS = "document-tiers"
ATTRIBUTION_INCONNUE = "inconnue"


def premiere_chaine(texte, modeles):
    """La premiere chaine citee dans un message, quelle que soit la forme de
    ses guillemets : la premiere par POSITION, pas la premiere par forme.

    Un message entre chevrons cite encore `'self'` entre apostrophes : chercher
    d'abord les apostrophes lirait `self` comme la ressource refusee.
    """
    trouvailles = [m for m in (modele.search(texte) for modele in modeles) if m]
    if not trouvailles:
        return None
    return min(trouvailles, key=lambda m: m.start()).group(1)


def premiere_ressource(corps):
    """La ressource refusee : la premiere URL absolue citee dans le message.

    Un message cite d'autres chaines entre apostrophes. L'apostrophe de
    « document's » ouvre une fausse citation (« s base URI to ») ; `'self'` et
    `'unsafe-eval'` sont de vraies citations qui ne sont pas des ressources.
    Seule une chaine qui commence par un schema en est une.
    """
    for modele in (RE_CIBLE, RE_CIBLE_CHEVRONS):
        m = modele.search(corps)
        if m:
            return m.group(1)
    return None


def origine_repli(nature, origine=None):
    """Le repli affichable d'une origine absente : JAMAIS le dictionnaire.

    `ORIGINE_SANS_RESSOURCE` est reassignee en dictionnaire plus bas pour les
    trois natures connues ; le repli de secours doit rester la CHAINE du meme
    nom, pas ce dictionnaire (qui n'est pas hachable dans `par_directive`).
    """
    return origine or ORIGINE_SANS_RESSOURCE.get(
        nature, "(sans ressource)")


RE_GUILLEMETS = re.compile(r'"([^"]+)"')


def politique_citee(texte):
    """Le texte de la directive que le message dit violee : la chaine entre
    guillemets doubles qui commence par un nom de directive.

    Mesure du 2026-12-14 : Chromium cite la directive TELLE QU'ELLE EST ECRITE
    dans l'en-tete (« connect-src 'self' https://region1.google-analytics.com »),
    y compris quand elle vient du repli `default-src`. Sous Chromium 151, un
    refus en ligne la cite entre apostrophes. Un message sans citation rend None.
    """
    for m in RE_GUILLEMETS.finditer(texte or ""):
        valeur = " ".join(m.group(1).split())
        if re.match(r"[a-z][a-z-]*(\s|$)", valeur):
            return valeur
    m = RE_POLITIQUE_151.search(texte or "")
    return " ".join(m.group(1).split()) if m else None


def directives_politique(en_tete):
    """Les directives d'un en-tete CSP, normalisees : espaces reduits, vides
    retires. La comparaison a la politique citee par la console se fait ainsi
    directive par directive, jamais par sous-chaine."""
    if not en_tete:
        return ()
    return tuple(" ".join(p.split()) for p in en_tete.split(";") if p.strip())


def parse_message(texte):
    """Rend la violation lue dans une ligne de console, ou None si ce n'en est pas une.

    Champs : `mode` (report-only | bloquant), `nature`, `motif_inconnu`,
    `directive` (celle qui a refuse), `directive_non_explicite` (celle qui a
    servi de repli, s'il y en a une), `cible` (la ressource refusee), `origine`
    (l'origine de la cible), `politique_citee` (le texte de la directive citee
    par la console), `texte` (le message brut).
    """
    texte = (texte or "").strip()
    if "Content Security Policy" not in texte:
        return None
    mode = MODE_BLOQUANT
    corps = texte
    if texte.startswith(MARQUEUR_RO):
        mode = MODE_RO
        corps = texte[len(MARQUEUR_RO):].strip()
    elif ("The policy is report-only" in texte
          or "report-only Content Security Policy directive" in texte):
        # Forme mesuree par po-2024 sous Chromium 151 / Playwright 1.62 : le
        # prefixe a disparu, la phrase finale porte le mode.
        mode = MODE_RO
    nature, inconnu = "autre", True
    for motif, nom in MOTIFS:
        if re.match(motif, corps):
            nature, inconnu = nom, False
            break
    directive = premiere_chaine(texte, (RE_DIRECTIVE, RE_DIRECTIVE_CHEVRONS))
    if directive is None:
        m151 = RE_DIRECTIVE_151.search(texte)
        directive = m151.group(1) if m151 else None
    m = RE_NOTE.search(texte)
    non_explicite = m.group(1) if m else None
    cible = None
    if nature in NATURES_AVEC_RESSOURCE:
        cible = _impl("premiere_ressource")(corps)
    origine = origin_of(cible) if cible else None
    if origine is None:
        # Une image ecrite dans la feuille de style n'a pas d'hote : sa source,
        # dans une politique, est son schema.
        schema = re.match(r"(?:data|blob):", cible or "", re.I)
        origine = schema.group(0).lower() if schema else None
    return {"mode": mode, "nature": nature, "motif_inconnu": inconnu,
            "directive": directive, "directive_non_explicite": non_explicite,
            "cible": cible, "origine": origine,
            "politique_citee": politique_citee(texte), "texte": texte[:600]}


def filtre_console(messages):
    """Les messages de console conserves : TOUS.

    Mesure du 2026-12-14 (Chromium 136, Playwright 1.52) : les violations
    Report-Only arrivent surtout avec le type `info` (« Refused to load the
    script ... »), parfois `error` (« Refused to frame ... »). Garder les
    `error` seuls perdrait la majorite des violations, et un releve qui ne
    garde que les erreurs rendrait un zero tres propre.
    """
    return list(messages)


def tiers_seul_possible(origine_page, en_tete_ro, en_tete_csp, sous_documents):
    """Vrai si un refus d'observation dont la directive n'est pas dans la
    politique de la page ne peut venir que d'un document tiers DEJA VU : tous nos
    documents portent la meme politique d'observation et aucune bloquante, et un
    document tiers a servi la sienne.

    Un cadre de notre origine sous une AUTRE politique, dont le texte n'est pas
    lu, pourrait etre l'auteur du refus : le nom de la directive ne dit plus rien.
    """
    nous = [s for s in sous_documents if s.get("origine") in (None, origine_page)]
    if en_tete_ro is None or en_tete_csp is not None:
        return False
    if any(s.get("en_tete_ro") != en_tete_ro or s.get("en_tete_csp") is not None for s in nous):
        return False
    return any(s.get("en_tete_ro") is not None for s in sous_documents
               if s.get("origine") not in (None, origine_page))


def attribution(violation, origine_page, politique=None, tiers_seul=False):
    """Qui rapporte la violation : la page (ou un de ses documents de meme
    origine), ou un document tiers.

    L'URL que porte le message console est celle de la SOURCE de l'appel, pas
    toujours celle du document qui porte la politique : un script tiers charge
    par nos pages (`gtm.js`, `gtag/js`) s'execute dans NOTRE page, sous NOTRE
    politique. Mesure du 2026-12-14 : `connect-src` refuse
    `https://www.googletagmanager.com/td?id=…` et le message cite
    « connect-src 'self' https://region1.google-analytics.com » -- la directive
    de notre en-tete. La regle est donc : la violation est a nous quand la
    politique citee est une directive de NOTRE en-tete (`politique`), meme si
    l'URL source est d'une autre origine. Un document tiers (un cadre d'une
    autre origine) porte sa propre politique : citee hors de notre en-tete, sa
    violation est gardee et comptee a part.

    Mesure du 2026-12-31 (Chromium 151) : le cadre de reCAPTCHA rapporte
    « frame-ancestors 'self' » SANS document. Chromium cite la directive telle
    qu'elle est ecrite dans l'en-tete qui refuse : un NOM de directive absent de
    notre politique ne peut pas venir d'elle. Cela n'accuse un tiers que si
    `tiers_seul_possible` l'a etabli pour la page ; un refus bloquant ne se
    compare pas a une politique d'observation. Dans tous les autres cas on ne
    tranche pas, et le releve est INCOMPLET.
    """
    document = violation.get("document") or ""
    origine = origin_of(document) if document else None
    if not origine:
        citee = violation.get("politique_citee")
        if citee and politique:
            if citee in politique:
                return ATTRIBUTEE
            if (tiers_seul and violation.get("mode") == MODE_RO
                    and citee.split()[0] not in [d.split()[0] for d in politique]):
                return DOCUMENT_TIERS
        return ATTRIBUTION_INCONNUE
    if origine_page and origine == origine_page:
        return ATTRIBUTEE
    citee = violation.get("politique_citee")
    if citee and citee in (politique or ()):
        return ATTRIBUTEE
    return DOCUMENT_TIERS


def dedupe(violations):
    """Une ligne par violation DISTINCTE d'une page, avec son nombre d'occurrences.

    Chromium logue deux fois la meme connexion refusee et quatre fois le meme
    cadre refuse. Compter les lignes brutes gonflerait le releve ; ne garder que
    la premiere cible par page en perdrait. La cle porte donc le mode, la nature,
    la directive, la ressource et qui rapporte.
    """
    uniques, ordre = {}, []
    for v in violations:
        cle = (v.get("mode"), v.get("nature"), v.get("directive"), v.get("cible"),
               v.get("attribution"))
        if cle in uniques:
            uniques[cle]["occurrences"] += v.get("occurrences", 1)
            continue
        copie = dict(v)
        copie["occurrences"] = v.get("occurrences", 1)
        uniques[cle] = copie
        ordre.append(copie)
    return ordre


def famille_de(url):
    """La famille d'une URL du perimetre : route, article, statique, connexion."""
    if re.search(r"/[Aa]ctus/details/", url):
        return "article"
    if url.endswith(".html"):
        return "statique"
    if url.rstrip("/").endswith("/Login"):
        return "connexion"
    return "route"


def meme_page(a, b):
    """Deux ecritures d'une meme page : le navigateur rend `/Règles` encode
    (`/R%C3%A8gles`) et ajoute ou retire la barre finale -- ni l'un ni l'autre
    n'est une redirection."""
    def norm(u):
        u = urllib.parse.unquote((u or "").split("#")[0])
        return u if u.endswith("/") else u + "/"
    if not a or not b:
        return True  # sans URL finale, rien ne dit qu'il y a eu redirection
    return norm(a) == norm(b)


PREFIXE_ZERO = "0 violation sur "


def construit_page(url, statut=None, url_finale=None, en_tete_ro=None,
                   en_tete_csp=None, sous_documents=(), messages=(), erreur=None,
                   passe=1, requete_n=0, sondes=None, politique_ro=None):
    """Le releve d'une page : violations lues, et s'il est une MESURE.

    `saine` : la page a ete chargee (pas d'echec, statut < 400) ET l'en-tête
    Report-Only a ete servi sur son document principal. Sans en-tête, le zero
    n'est pas une mesure (zero structurel) : la page est nommee, jamais comptee
    parmi celles « a 0 violation ».
    """
    origine_page = origin_of(url_finale or url)
    politique = directives_politique(politique_ro)
    sous_documents = [dict(s) for s in (sous_documents or ())]
    tiers_seul = _impl("tiers_seul_possible")(origine_page, en_tete_ro, en_tete_csp, sous_documents)
    violations = []
    for type_console, texte, document in _impl("filtre_console")(messages):
        v = _impl("parse_message")(texte)
        if v is None:
            continue
        v["type_console"] = type_console
        v["document"] = document
        v["attribution"] = _impl("attribution")(v, origine_page, politique, tiers_seul)
        violations.append(v)
    distinctes = _impl("dedupe")(violations)
    echec = erreur is not None or statut is None or statut >= 400
    zero_structurel = (en_tete_ro is None) and not echec
    page = {
        "url": url, "passe": passe, "statut": statut, "url_finale": url_finale,
        "erreur": erreur, "en_tete_ro": en_tete_ro, "en_tete_csp": en_tete_csp,
        "politique_ro": politique_ro, "sous_documents": sous_documents,
        "sous_documents_sans_en_tete": sum(
            1 for s in sous_documents
            if s.get("en_tete_ro") is None and s.get("origine") in (None, origine_page)),
        "requete_n": requete_n, "famille": _impl("famille_de")(url),
        "origine_page": origine_page,
        "violations_brutes": len(violations), "violations": distinctes,
        "echec": echec, "zero_structurel": zero_structurel,
        "saine": (not echec) and (not zero_structurel),
    }
    if sondes:
        page["sondes"] = sondes
    return page


def reclasser(page):
    """Rejoue la regle d'attribution sur une page relue d'un fichier. Rend le
    nombre de lignes qui changent, ou None si le fichier ne porte pas la politique
    servie (ou en porte une autre que celle de l'empreinte) : rien n'est alors
    touche, et l'appelant le dit."""
    politique_ro = page.get("politique_ro")
    if politique_ro is None or empreinte(politique_ro) != page["en_tete_ro"]:
        return None
    politique = directives_politique(politique_ro)
    tiers_seul = _impl("tiers_seul_possible")(page["origine_page"], page["en_tete_ro"],
                                              page["en_tete_csp"], page["sous_documents"])
    changees = 0
    for v in page["violations"]:
        neuve = _impl("attribution")(v, page["origine_page"], politique, tiers_seul)
        changees += neuve != v["attribution"]
        v["attribution"] = neuve
    page["violations"] = _impl("dedupe")(page["violations"])
    return changees


def agregere(pages):
    """Le tableau page x directive x origine refusee, sur l'union des passes.

    Une ligne par (page, violation attribuee) ; `passes` dit lesquelles l'ont
    vue -- une violation vue une seule fois sur deux passes depend du moment, et
    le tableau doit le montrer.
    """
    table, ordre = {}, []
    for p in pages:
        if not p.get("saine"):
            continue
        for v in p.get("violations") or ():
            if v.get("attribution") != ATTRIBUTEE:
                continue
            cle = (p["url"], v.get("mode"), v.get("nature"), v.get("directive"),
                   v.get("cible"))
            if cle in table:
                table[cle]["passes"].add(p.get("passe"))
                table[cle]["brutes"] += v.get("occurrences", 1)
                continue
            ligne = dict(v)
            ligne["page"] = p["url"]
            ligne["famille"] = p.get("famille")
            ligne["passes"] = set([p.get("passe")])
            ligne["brutes"] = v.get("occurrences", 1)
            table[cle] = ligne
            ordre.append(ligne)
    return ordre


def par_directive(lignes):
    """Directive x origine refusee x pages : l'union des pages, pas la derniere."""
    table = {}
    for l in lignes:
        cle = (l.get("directive") or "(sans directive)",
               _impl("origine_repli")(l.get("nature"), l.get("origine")),
               l.get("nature"))
        ligne = table.setdefault(cle, {"directive": cle[0], "origine": cle[1], "nature": cle[2],
                                       "pages": set(), "brutes": 0})
        ligne["pages"].add(l["page"])
        ligne["brutes"] += l.get("brutes", 1)
    sortie = list(table.values())
    sortie.sort(key=lambda l: (-len(l["pages"]), l["directive"], l["origine"]))
    return sortie


def verdict(pages):
    """Ce que le releve etablit -- et ce qu'il n'etablit pas.

    « 0 violation » n'est dit que si toutes les pages ont ete mesurees : une
    page en echec, ou servie sans l'en-tête, ou un motif non reconnu, rendent
    le releve INCOMPLET et le verdict le dit en premier.
    """
    pages = list(pages or ())
    saines = [p for p in pages if p.get("saine")]
    echecs = [p for p in pages if p.get("echec")]
    zeros = [p for p in pages if p.get("zero_structurel") and not p.get("echec")]
    partiels = [p for p in saines if p.get("sous_documents_sans_en_tete")]
    attribuees = agregere(saines)
    pages_atteintes = sorted(set(l["page"] for l in attribuees))
    tiers = sum(1 for p in saines for v in p.get("violations") or ()
                if v.get("attribution") == DOCUMENT_TIERS)
    inconnues = sum(1 for p in saines for v in p.get("violations") or ()
                    if v.get("motif_inconnu"))
    sans_attribution = sum(1 for p in saines for v in p.get("violations") or ()
                           if v.get("attribution") == ATTRIBUTION_INCONNUE)
    if echecs or zeros or inconnues or sans_attribution or partiels:
        etat = "INCOMPLET"
    elif not saines:
        etat = "INCOMPLET"
    elif attribuees:
        etat = "VIOLATIONS"
    else:
        etat = "ZERO_VIOLATION"
    texte = {
        "INCOMPLET": "releve INCOMPLET -- aucune conclusion d'absence : pages en echec %d ; pages sans en-tete %d ; motifs non reconnus %d ; violations sans document connu %d ; pages a sous-document sans en-tete %d" % (
            len(echecs), len(zeros), inconnues, sans_attribution, len(partiels)),
        "VIOLATIONS": "%d violation(s) attribuee(s) au site sur %d page(s), %d page(s) mesurees" % (
            len(attribuees), len(pages_atteintes), len(saines)),
        "ZERO_VIOLATION": PREFIXE_ZERO + "%d page(s) mesurees" % len(saines),
    }[etat]
    return {"pages": len(pages), "mesurees": len(saines), "echecs": len(echecs),
            "sans_en_tete": len(zeros), "sous_documents_sans_en_tete": len(partiels),
            "violations_attribuees": len(attribuees), "pages_a_violation": len(pages_atteintes),
            "violations_document_tiers": tiers, "motifs_inconnus": inconnues,
            "sans_attribution": sans_attribution, "etat": etat, "texte": texte}


# ---------------------------------------------------------------------------
# Releve (Playwright) -- charge a la demande : le module reste importable sans
# navigateur (l'auto-test hors reseau et le contrat CI le chargent).
# ---------------------------------------------------------------------------

SONDES_TEMOIN = {"ext": "window.__ext || null", "err": "window.__err || null",
                 "avant": "window.__avant || null"}

POLITIQUE_TEMOIN = ("default-src 'self'; base-uri 'self'; script-src 'self'; "
                    "style-src 'self'; img-src 'self'; connect-src 'self'")
PAGE_TEMOIN = """<!doctype html><html><head><meta charset="utf-8">
<base href="https://tiers.invalid/">
<style>@font-face { font-family: F; src: url(https://tiers.invalid/f.woff); } .a { color: red; }</style>
<script src="https://tiers.invalid/x.js"></script>
<script src="https://fictif.invalid/ok.js"></script>
<script>window.__avant = 1; try { eval("1+1"); } catch (e) { window.__err = String(e); }
fetch("https://tiers.invalid/api").catch(function () {});</script>
</head><body>
<div style="color: blue" id="cible">x</div>
<img src="https://tiers.invalid/pixel.png">
<img src="https://fictif.invalid/local.png">
<iframe src="https://tiers.invalid/f"></iframe>
<object data="https://tiers.invalid/o.svg" type="image/svg+xml"></object>
</body></html>"""
PAGE_BLOQUANTE = """<!doctype html><html><head><meta charset="utf-8">
<script src="https://tiers.invalid/x.js"></script>
</head><body>b</body></html>"""
PAGE_CADRES = """<!doctype html><html><head><meta charset="utf-8"></head><body>
<iframe src="https://fictif.invalid/sous.html"></iframe>
<object data="https://fictif.invalid/sous.svg" type="image/svg+xml" width="200" height="200"></object>
<iframe src="https://tiers.invalid/f.html"></iframe>
</body></html>"""
PAGE_SOUS = """<!doctype html><html><head><meta charset="utf-8"></head><body>
<script>window.sous = 1;</script></body></html>"""
PAGE_SOUS_SVG = """<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
width="200" height="200"><image xlink:href="https://autre.invalid/a.png" width="60" height="60"/>
<rect width="100" height="100" fill="red"/></svg>"""
PAGE_TIERS = """<!doctype html><html><head><meta charset="utf-8"></head><body>
<img src="https://autre.invalid/a.png"></body></html>"""

# (content-type, en-tetes, corps) par URL exacte. Tout le reste rend 404.
REPERTOIRE = {
    "https://fictif.invalid/page.html": ("text/html; charset=utf-8",
                                         {ENTETE_RO: POLITIQUE_TEMOIN}, PAGE_TEMOIN),
    "https://fictif.invalid/bloquante.html": ("text/html; charset=utf-8",
                                              {ENTETE_CSP: "script-src 'self'"}, PAGE_BLOQUANTE),
    "https://fictif.invalid/cadres.html": ("text/html; charset=utf-8",
                                           {ENTETE_RO: "default-src 'self'; frame-src 'self' https://tiers.invalid; "
                                                       "script-src 'self' 'unsafe-inline'"}, PAGE_CADRES),
    "https://fictif.invalid/sous.html": ("text/html; charset=utf-8",
                                         {ENTETE_RO: "script-src 'self'"}, PAGE_SOUS),
    "https://fictif.invalid/sous.svg": ("image/svg+xml",
                                        {ENTETE_RO: "img-src 'self'"}, PAGE_SOUS_SVG),
    "https://tiers.invalid/f.html": ("text/html; charset=utf-8",
                                     {ENTETE_RO: "img-src 'self'"}, PAGE_TIERS),
    "https://fictif.invalid/ok.js": ("application/javascript", {}, "window.__ok = 1;"),
    "https://fictif.invalid/local.png": ("image/png", {}, ""),
    # Le script tiers fait un appel SOUS NOTRE politique : sa violation arrive
    # avec l'URL du script (origine tiers) pour source -- le cas mesure le
    # 2026-12-14 sur gtm.js / gtag/js.
    "https://tiers.invalid/x.js": ("application/javascript", {},
                                   "window.__ext = 1; fetch('https://tiers.invalid/api2').catch(function () {});"),
}

# Les violations DISTINCTES attendues sur la page temoin, (nature, directive,
# ressource) : onze classes de refus, ecrites a la main d'apres la mesure du
# 2026-12-14 sur Chromium 136, jamais generees par l'analyseur. La onzieme
# (connect-src vers api2) est l'appel depuis le script tiers x.js : la source
# du message est l'URL du script tiers, la politique citee est la NOTRE.
ATTENDUES_TEMOIN = {
    ("base-uri", "base-uri", "https://tiers.invalid/"),
    ("style-en-ligne", "style-src", None),
    ("script", "script-src", "https://tiers.invalid/x.js"),
    ("script-en-ligne", "script-src", None),
    ("eval", "script-src", None),
    ("connexion", "connect-src", "https://tiers.invalid/api"),
    ("connexion", "connect-src", "https://tiers.invalid/api2"),
    ("image", "img-src", "https://tiers.invalid/pixel.png"),
    ("police", "default-src", "https://tiers.invalid/f.woff"),
    ("cadre", "default-src", "https://tiers.invalid/"),
    ("objet", "default-src", "https://tiers.invalid/o.svg"),
}


def visiter(context, url, settle_ms=3500, timeout_ms=45000, sondes=None):
    """Charge une URL et rend la matiere premiere du releve (aucune analyse).

    Lectures : evenement `console` (type, texte, document qui rapporte) et
    reponses (statut, en-têtes CSP du document principal et des sous-documents).
    Aucun clic, aucun envoi de formulaire.
    """
    matiere = {"statut": None, "url_finale": None, "en_tete_ro": None,
               "en_tete_csp": None, "politique_ro": None, "sous_documents": [],
               "messages": [], "erreur": None, "requete_n": 0, "sondes": {}}
    page = context.new_page()

    def on_console(message):
        localisation = message.location or {}
        matiere["messages"].append((message.type, message.text,
                                    localisation.get("url") or ""))

    def on_pageerror(erreur):
        matiere["messages"].append(("pageerror", str(erreur), ""))

    def on_requete(requete):
        matiere["requete_n"] += 1

    def on_reponse(reponse):
        requete = reponse.request
        if requete.resource_type != "document":
            return
        try:
            cadre = requete.frame
            sous_document = cadre is not None and cadre.parent_frame is not None
        except Exception:
            sous_document = False
        if not sous_document:
            return
        try:
            entetes = reponse.headers
        except Exception:
            return
        matiere["sous_documents"].append({
            "url": reponse.url[:400], "statut": reponse.status,
            "origine": origin_of(reponse.url),
            "en_tete_ro": empreinte(entetes.get(ENTETE_RO)),
            "en_tete_csp": empreinte(entetes.get(ENTETE_CSP))})

    page.on("console", on_console)
    page.on("pageerror", on_pageerror)
    page.on("request", on_requete)
    page.on("response", on_reponse)
    try:
        reponse = page.goto(url, wait_until="load", timeout=timeout_ms)
        matiere["statut"] = reponse.status if reponse else None
        try:
            entetes = reponse.headers if reponse else {}
        except Exception:
            entetes = {}
        matiere["en_tete_ro"] = empreinte(entetes.get(ENTETE_RO))
        matiere["en_tete_csp"] = empreinte(entetes.get(ENTETE_CSP))
        # Le texte brut de la politique (pas seulement son empreinte) : c'est lui
        # qui dit si une violation citee par la console est la NOTRE.
        matiere["politique_ro"] = entetes.get(ENTETE_RO)
        try:
            page.wait_for_load_state("networkidle", timeout=10000)
        except Exception:
            pass
        page.wait_for_timeout(settle_ms)
        for nom, js in (sondes or {}).items():
            try:
                matiere["sondes"][nom] = page.evaluate(js)
            except Exception as e:
                matiere["sondes"][nom] = "NON LUE : %s" % str(e)[:120]
    except Exception as e:
        matiere["erreur"] = str(e)[:200]
    finally:
        matiere["url_finale"] = page.url
        page.close()
    return matiere


def attendues_temoins():
    """Les refus que le temoin de lecture exige -- lus par une fonction, pour
    qu'un mutant puisse amputer la liste et qu'un controle le voie."""
    return set(ATTENDUES_TEMOIN)


def temoin_lecture(navigateur):
    """Le temoin du canal de lecture : des violations FABRIQUEES, servies par
    routage (aucun reseau), que l'instrument doit voir ENTIERES.

    Trois pages : (A) Report-Only, onze classes de refus -- et trois resources
    autorisees qui ne doivent produire AUCUNE ligne ; (B) une politique
    BLOQUANTE : le script tiers n'est pas charge, la ligne n'a pas le marqueur ;
    (C) des sous-documents : un cadre et un SVG charge par <object>, tous deux
    de meme origine (leurs violations sont a nous -- la structure exacte des
    gabarits `_ext` de carte mentale), et un cadre tiers (sa violation est
    comptee a part).
    """
    resultats = {}

    def servir(handler):
        url = handler.request.url
        if url in REPERTOIRE:
            contenu, en_tetes, corps = REPERTOIRE[url]
            handler.fulfill(status=200, content_type=contenu, headers=en_tetes, body=corps)
        else:
            handler.fulfill(status=404, content_type="text/plain", body="absent")

    for nom, url in (("A", "https://fictif.invalid/page.html"),
                     ("B", "https://fictif.invalid/bloquante.html"),
                     ("C", "https://fictif.invalid/cadres.html")):
        context = navigateur.new_context(user_agent=AGENT, locale=LOCALE)
        context.route("**/*", servir)
        matiere = visiter(context, url, settle_ms=1500, timeout_ms=30000,
                          sondes=SONDES_TEMOIN)
        context.close()
        resultats[nom] = construit_page(url, passe=0, **matiere)

    a, b, c = resultats["A"], resultats["B"], resultats["C"]
    vues = set((v["nature"], v["directive"], v["cible"]) for v in a["violations"]
               if v["attribution"] == ATTRIBUTEE)
    attendues = _impl("attendues_temoins")()
    fausses = sorted(vues - attendues, key=repr)
    manquantes = sorted(attendues - vues, key=repr)
    b_vues = [(v["mode"], v["nature"], v["cible"]) for v in b["violations"]]
    c_notres = [(v["nature"], v["directive"], v["document"]) for v in c["violations"]
                if v["attribution"] == ATTRIBUTEE]
    c_tiers = [(v["nature"], v["directive"], v["document"]) for v in c["violations"]
               if v["attribution"] == DOCUMENT_TIERS]
    problemes = []
    for e in manquantes:
        problemes.append("A : refus NON VU %r" % (e,))
    for e in fausses:
        problemes.append("A : ligne NON ATTENDUE %r" % (e,))
    if a["sondes"].get("ext") != 1:
        problemes.append("A : le script tiers n'a pas ete charge (%r) -- la page temoin ne fonctionne pas" % a["sondes"].get("ext"))
    if a["sondes"].get("err") is not None:
        problemes.append("A : l'eval a leve (%r) -- la politique temoin n'est pas Report-Only" % a["sondes"].get("err"))
    if a["en_tete_ro"] is None or a["echec"]:
        problemes.append("A : page non mesuree (statut %r, en-tete %r, erreur %r)" % (a["statut"], a["en_tete_ro"], a["erreur"]))
    if b_vues != [(MODE_BLOQUANT, "script", "https://tiers.invalid/x.js")]:
        problemes.append("B : attendu exactement le script tiers en mode bloquant, lu %r" % (b_vues,))
    if b["sondes"].get("ext") is not None:
        problemes.append("B : le script tiers a ete charge (%r) -- la politique temoin n'est pas bloquante" % b["sondes"].get("ext"))
    attendus_notres = sorted([("script-en-ligne", "script-src", "https://fictif.invalid/sous.html"),
                              ("image", "img-src", "https://fictif.invalid/sous.svg")])
    if sorted(c_notres, key=repr) != attendus_notres:
        problemes.append("C : violations des sous-documents de meme origine NON VUES telles qu'attendues : %r" % (c_notres,))
    if c_tiers != [("image", "img-src", "https://tiers.invalid/f.html")]:
        problemes.append("C : violation du sous-document tiers NON VUE telle qu'attendue : %r" % (c_tiers,))
    resultat = {"ok": not problemes, "vues": sorted("%r" % (e,) for e in vues),
                "manquantes": ["%r" % (e,) for e in manquantes],
                "fausses": ["%r" % (e,) for e in fausses], "problemes": problemes,
                "navigateur": None}
    for ligne in sorted("%s|%s|%s" % e for e in vues):
        emettre("TEMOIN|lecture|A|" + sans_risque(ligne))
    if a["sondes"]:
        emettre("TEMOIN|sondes|A|%s" % "|".join("%s=%r" % (k, a["sondes"].get(k)) for k in sorted(a["sondes"])))
    if b["sondes"]:
        emettre("TEMOIN|sondes|B|%s" % "|".join("%s=%r" % (k, b["sondes"].get(k)) for k in sorted(b["sondes"])))
    emettre("TEMOIN|lecture|B|%s" % "|".join("%s|%s|%s" % e for e in b_vues))
    for e in c_notres:
        emettre("TEMOIN|lecture|C|meme-origine|%s|%s|%s" % e)
    for e in c_tiers:
        emettre("TEMOIN|lecture|C|tiers|%s|%s|%s" % e)
    for p in problemes:
        emettre("ECHEC|temoin|" + sans_risque(p))
    if not problemes:
        emettre("TEMOIN|lecture|VERT|%d refus vus, 0 manquant, 0 non attendu ; bloquant vu ; sous-documents (cadre, object SVG, tiers) vus" % len(vues))
    return resultat


def sans_risque(texte):
    return str(texte).encode("ascii", "backslashreplace").decode("ascii")


def en_tetes_essai(entetes, valeur):
    """Les en-tetes d'un document, la politique Report-Only remplacee par la
    candidate. Tout le reste est rendu tel quel, politique bloquante comprise."""
    gardes = dict((k, v) for k, v in entetes.items() if k.lower() != ENTETE_RO)
    gardes[ENTETE_RO] = valeur
    return gardes


def essai_applique(page, valeur):
    """Une page rejouee sous la candidate n'est une mesure que si le navigateur a
    bien RECU la candidate, sur la page et sur ses sous-documents de meme
    origine. Sinon le zero serait celui de l'ancienne politique : la page est
    rendue non mesuree, et le verdict devient INCOMPLET."""
    attendue = empreinte(valeur)
    recues = [page["en_tete_ro"]] + [s.get("en_tete_ro") for s in page["sous_documents"]
                                     if s.get("origine") == page["origine_page"]]
    if not page["echec"] and any(x != attendue for x in recues):
        page["zero_structurel"], page["saine"] = True, False
    return page


def poser_essai(context, base, valeur):
    """Pose la candidate DANS LE NAVIGATEUR SEUL, sur les documents du site.
    Lecture : rien n'est ecrit sur le serveur. Limite : la reponse est cherchee
    redirections suivies, donc un essai ne nomme pas les pages redirigees."""
    origine = origin_of(base)

    def reecrire(route):
        if route.request.resource_type != "document" or origin_of(route.request.url) != origine:
            route.continue_()
            return
        reponse = route.fetch()
        route.fulfill(response=reponse, headers=en_tetes_essai(reponse.headers, valeur))

    context.route("**/*", reecrire)


def contexte(navigateur, largeur=LARGEUR):
    """Le contexte d'un releve : meme agent, meme langue, et la largeur dite."""
    return navigateur.new_context(user_agent=AGENT, locale=LOCALE,
                                  viewport={"width": largeur, "height": 720})


def releve(urls, passes=2, settle_ms=3500, timeout_ms=45000, essai=None, base=None,
           largeur=LARGEUR):
    """Le releve reel : temoin de lecture, `passes` passages sur le perimetre,
    temoin de lecture. Rend (pages, meta) ou (None, meta) si le temoin echoue.
    `essai` : une politique candidate, rejouee dans le navigateur seul.
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        emettre("ECHEC|Playwright absent : `pip install playwright` puis `playwright install chromium`")
        return None, {"erreur": "Playwright absent"}
    pages, meta = [], {"passees": [], "temoin_avant": None, "temoin_apres": None, "largeur": largeur}
    with sync_playwright() as p:
        navigateur = p.chromium.launch(headless=True)
        meta["navigateur"] = "chromium %s" % navigateur.version
        resultat = temoin_lecture(navigateur)
        resultat["navigateur"] = meta["navigateur"]
        meta["temoin_avant"] = resultat
        if not resultat["ok"]:
            navigateur.close()
            return None, meta
        for passe in range(1, passes + 1):
            context = contexte(navigateur, largeur)
            if essai:
                poser_essai(context, base, essai)
            debut = time.time()
            for url in urls:
                matiere = visiter(context, url, settle_ms=settle_ms, timeout_ms=timeout_ms)
                page = construit_page(url, passe=passe, **matiere)
                if essai:
                    page = essai_applique(page, essai)
                pages.append(page)
                attribuees = sum(1 for v in page["violations"] if v["attribution"] == ATTRIBUTEE)
                emettre("PAGE|passe=%d|%s|%s|statut=%s|en_tete_ro=%s|brutes=%d|distinctes=%d|attribuees=%d|tiers=%d|requetes=%d" % (
                    passe, "ERR" if page["echec"] else ("ZERO-STRUCTUREL" if page["zero_structurel"] else "OK"),
                    sans_risque(page["url_finale"] or url), page["statut"],
                    "oui" if page["en_tete_ro"] else "NON", page["violations_brutes"],
                    len(page["violations"]), attribuees,
                    len(page["violations"]) - attribuees, matiere["requete_n"]))
                for v in page["violations"]:
                    emettre("VIOLATION|passe=%d|%s|%s|%s|%s|%s|%s|x%d" % (
                        passe, sans_risque(page["url"]), v["mode"], v["nature"],
                        v["directive"] or "(sans directive)",
                        origine_repli(v["nature"], v["origine"]),
                        sans_risque(v["document"]), v["occurrences"]))
                if page["erreur"]:
                    emettre("ECHEC|%s : %s" % (sans_risque(url), sans_risque(page["erreur"])))
                elif page["statut"] is None or page["statut"] >= 400:
                    emettre("ECHEC|%s : statut %s" % (sans_risque(url), page["statut"]))
                elif page["zero_structurel"] and essai:
                    emettre("ECHEC|%s : la politique d'essai n'a pas ete recue -- le zero n'est pas une mesure" % sans_risque(url))
                elif page["zero_structurel"]:
                    emettre("ECHEC|%s : en-tete %s NON SERVI -- le zero n'est pas une mesure" % (sans_risque(url), ENTETE_RO))
                elif page["en_tete_csp"]:
                    emettre("AVERTISSEMENT|%s : une politique BLOQUANTE est servie sur cette page" % sans_risque(url))
                if not page["echec"] and not meme_page(url, page["url_finale"]):
                    emettre("AVERTISSEMENT|%s : REDIRIGEE vers %s -- la page mesuree n'est pas celle demandee" % (
                        sans_risque(url), sans_risque(page["url_finale"])))
                for s in page["sous_documents"]:
                    if s["en_tete_ro"] is None and s["origine"] == page["origine_page"]:
                        emettre("ECHEC|%s : sous-document de meme origine sans en-tete : %s" % (sans_risque(url), sans_risque(s["url"])))
            context.close()
            meta["passees"].append({"passe": passe, "secondes": round(time.time() - debut, 1)})
        resultat = temoin_lecture(navigateur)
        resultat["navigateur"] = meta["navigateur"]
        meta["temoin_apres"] = resultat
        navigateur.close()
    if not meta["temoin_apres"]["ok"]:
        return None, meta
    return pages, meta


# ---------------------------------------------------------------------------
# Rapport markdown (fonctions pures : rejouables depuis le JSON, sans reseau)
# ---------------------------------------------------------------------------

def chemin_court(url, base):
    return url[len(base):] if url.startswith(base) else url


def cellule(texte):
    """Un texte libre en cellule de tableau : sur une ligne, sans barre.
    Un texte absent rend une chaine VIDE (jamais « None » : l'appelant s'en
    sert pour choisir une cause par defaut)."""
    if texte is None:
        return ""
    return re.sub(r"\s+", " ", str(texte)).replace("|", "\\|")


def markdown(pages, meta, base):
    """Le rapport : page x directive x origine refusee, puis directive x origine
    x pages, puis l'etat de chaque page (mesuree, en echec, zero structurel)."""
    resultat = verdict(pages)
    familles = ("route", "article", "statique", "connexion")
    lignes = []
    ajouter = lignes.append
    info = meta.get("perimetre") or {}
    if info.get("url_n"):
        surface = "%d URL du perimetre P23-66 + %d hors perimetre" % (info["url_n"], info.get("complement_n", 0))
    else:
        surface = "surface inconnue"
    ajouter("## Releve CSP Report-Only -- %s" % meta.get("date_utc", "?"))
    ajouter("")
    ajouter("- Base : `%s` ; %d page-passes mesurees (%s) ; passes : %s ; navigateur : %s ; "
            "fenetre : %s px de large ; temporisation : %s ms par page." % (base, resultat["pages"], surface,
                                                 ", ".join(str(x) for x in meta.get("passes", [])) or "?",
                                                 meta.get("navigateur", "?"), meta.get("largeur", LARGEUR),
                                                 meta.get("settle_ms", "?")))
    if meta.get("politique_essai"):
        ajouter("- **ESSAI d'une politique candidate, posee dans le navigateur seul : le site ne la sert pas.** "
                "`%s`" % meta["politique_essai"])
    ajouter("- **%s**" % resultat["texte"])
    ajouter("- Temoin de lecture : avant = %s, apres = %s." % (
        "VERT" if (meta.get("temoin_avant") or {}).get("ok") else "ROUGE",
        "VERT" if (meta.get("temoin_apres") or {}).get("ok") else "ROUGE"))
    ajouter("")
    volets = meta.get("verdicts") or {}
    if volets:
        ajouter("### Verdict par volet")
        ajouter("")
        ajouter("| Volet | Pages mesurees | Etat | Texte |")
        ajouter("|---|---:|---|---|")
        for nom, cle in (("perimetre P23-66", "perimetre"), ("complement articles", "complement")):
            if cle in volets:
                vv = volets[cle]
                ajouter("| %s | %d | %s | %s |" % (nom, vv.get("pages", 0), vv.get("etat", "?"),
                                                  cellule(vv.get("texte", ""))))
        ajouter("")
    ajouter("### Pages mesurees, par famille")
    ajouter("")
    ajouter("| Famille | Pages | Mesurees | Avec violation attribuee | En echec | Sans en-tete |")
    ajouter("|---|---:|---:|---:|---:|---:|")
    for f in familles:
        groupe = [p for p in pages if p["famille"] == f]
        atteintes = set(l["page"] for l in agregere(groupe))
        ajouter("| %s | %d | %d | %d | %d | %d |" % (
            f, len(groupe), sum(1 for p in groupe if p["saine"]),
            len(atteintes), sum(1 for p in groupe if p["echec"]),
            sum(1 for p in groupe if p["zero_structurel"] and not p["echec"])))
    ajouter("")

    tableau = agregere(pages)
    ajouter("### Page x directive x origine refusee")
    ajouter("")
    if not tableau:
        ajouter("Aucune violation attribuee au site sur les pages mesurees.")
    else:
        ajouter("| Page | Passe(s) | Mode | Directive | Nature | Origine refusee | Ressource | Lignes brutes |")
        ajouter("|---|---|---|---|---|---|---|---:|")
        for l in sorted(tableau, key=lambda l: (l["page"], l["directive"] or "", l["origine"] or "")):
            ajouter("| `%s` | %s | %s | `%s` | %s | %s | `%s` | %d |" % (
                chemin_court(l["page"], base), "+".join(str(x) for x in sorted(l["passes"])),
                l["mode"], l["directive"] or "(sans directive)", l["nature"],
                "`%s`" % origine_repli(l["nature"], l["origine"]),
                sans_risque(l["cible"][:140]) if l["cible"] else "--", l["brutes"]))
    ajouter("")

    ajouter("### Directive x origine refusee x pages")
    ajouter("")
    synthese = par_directive(tableau)
    if not synthese:
        ajouter("Aucune.")
    else:
        ajouter("| Directive | Nature | Origine refusee | Pages | Lignes brutes |")
        ajouter("|---|---|---|---:|---:|")
        for l in synthese:
            ajouter("| `%s` | %s | %s | %d | %d |" % (
                l["directive"], l["nature"],
                "`%s`" % origine_repli(l["nature"], l["origine"]),
                len(l["pages"]), l["brutes"]))
    ajouter("")

    ajouter("### Violations rapportees par des documents tiers (comptees a part)")
    ajouter("")
    tiers = {}
    for p in pages:
        if not p.get("saine"):
            continue
        for v in p.get("violations") or ():
            if v.get("attribution") == DOCUMENT_TIERS:
                cle = (v.get("directive") or "(sans directive)", v.get("origine") or ORIGINE_SANS_RESSOURCE.get(v.get("nature"), ""),
                       v.get("document"))
                entree = tiers.setdefault(cle, {"pages": set(), "brutes": 0})
                entree["pages"].add(p["url"])
                entree["brutes"] += v.get("occurrences", 1)
    if not tiers:
        ajouter("Aucune.")
    else:
        ajouter("| Directive | Origine refusee | Document tiers qui rapporte | Pages de notre site | Lignes brutes |")
        ajouter("|---|---|---|---:|---:|")
        for cle in sorted(tiers):
            e = tiers[cle]
            ajouter("| `%s` | `%s` | `%s` | %d | %d |" % (cle[0], cle[1], cle[2], len(e["pages"]), e["brutes"]))
    ajouter("")

    problemes = [p for p in pages if not p["saine"]]
    ajouter("### Pages non mesurees (aucune conclusion d'absence ne les couvre)")
    ajouter("")
    if not problemes:
        ajouter("Aucune : chaque page a repondu et a servi l'en-tete `%s`." % ENTETE_RO)
    else:
        ajouter("| Page | Passe | Statut | En-tete | Cause |")
        ajouter("|---|---:|---|---|---|")
        for p in problemes:
            cause = cellule(p["erreur"]) or ("statut >= 400" if (p["statut"] or 0) >= 400 else "en-tete non servi")
            ajouter("| `%s` | %d | %s | %s | %s |" % (chemin_court(p["url"], base), p["passe"], p["statut"],
                                                     p["en_tete_ro"] or "absent", cause))
        ajouter("")
    redirigees = [p for p in pages if not p["echec"] and not meme_page(p["url"], p["url_finale"])]
    if redirigees:
        ajouter("### Pages redirigees (la page mesuree n'est pas celle demandee)")
        ajouter("")
        ajouter("| Page demandee | Passe | Page mesuree |")
        ajouter("|---|---:|---|")
        for p in redirigees:
            ajouter("| `%s` | %d | `%s` |" % (chemin_court(p["url"], base), p["passe"],
                                              chemin_court(p["url_finale"], base)))
        ajouter("")
    return "\n".join(lignes) + "\n"


# ---------------------------------------------------------------------------
# Auto-test hors reseau (std-lib seul, mode isole)
# ---------------------------------------------------------------------------

T_SCRIPT = ("[Report Only] Refused to load the script 'https://tiers.invalid/x.js' because it "
            "violates the following Content Security Policy directive: \"script-src 'self'\". "
            "Note that 'script-src-elem' was not explicitly set, so 'script-src' is used as a fallback.")
T_INLINE = ("[Report Only] Refused to execute inline script because it violates the following Content "
            "Security Policy directive: \"script-src 'self'\". Either the 'unsafe-inline' keyword, a "
            "hash ('sha256-4KyIGiHWb2eHazhJNZCo1ls6arxd4W9D70LyfbaViDc='), or a nonce ('nonce-...') is "
            "required to enable inline execution.")
T_EVAL = ("[Report Only] Refused to evaluate a string as JavaScript because 'unsafe-eval' is not an "
          "allowed source of script in the following Content Security Policy directive: \"script-src 'self'\".")
T_CONNECT = ("[Report Only] Refused to connect to 'https://tiers.invalid/api' because it violates the "
             "following Content Security Policy directive: \"connect-src 'self'\".")
T_CADRE = ("[Report Only] Refused to frame 'https://tiers.invalid/' because it violates the following "
           "Content Security Policy directive: \"default-src 'self'\". Note that 'frame-src' was not "
           "explicitly set, so 'default-src' is used as a fallback.")
T_BASE = ("[Report Only] Refused to set the document's base URI to 'https://tiers.invalid/' because it "
          "violates the following Content Security Policy directive: \"base-uri 'self'\".")

# Formes MESUREES par po-2024 sous Chromium 151 / Playwright 1.62 (revue
# 6339522798). Elles ne remplacent pas les témoins 136 : les deux formes restent
# épinglées. Le témoin réel a été rejoué sous Chromium 151.0.7922.34 le
# 2026-12-31 : la forme du script est exacte, les deux formes en ligne ne
# l'étaient pas (pas de deux-points). `T151_*_MESURE` sont les textes relevés.
T151_SCRIPT = ("Loading the script 'https://tiers.invalid/x.js' violates the following Content Security "
               "Policy directive: \"script-src 'self'\". Note that 'script-src-elem' was not explicitly set, "
               "so 'script-src' is used as a fallback. The policy is report-only, so the violation has been "
               "logged but no further action has been taken.")
T151_INLINE = ("Executing inline script violates the following Content Security Policy directive: "
               "'script-src 'self''. The action has been blocked. The policy is report-only, so the "
               "violation has been logged but no further action has been taken.")
T151_STYLE = ("Applying inline style violates the following Content Security Policy directive: "
              "'style-src 'self''. The action has been blocked. The policy is report-only, so the "
              "violation has been logged but no further action has been taken.")
T151_INLINE_MESURE = ("Executing inline script violates the following Content Security Policy directive "
                      "'script-src 'self' https://cdn.invalid'. Either the 'unsafe-inline' keyword, a hash "
                      "('sha256-a4ayc/80/OGda4BO/1o/V0etpOqiLx1JwB5S3beHW0s='), or a nonce ('nonce-...') is "
                      "required to enable inline execution. The policy is report-only, so the violation has "
                      "been logged but no further action has been taken.")
T151_STYLE_MESURE = ("Applying inline style violates the following Content Security Policy directive "
                     "'style-src 'self''. Either the 'unsafe-inline' keyword, a hash "
                     "('sha256-X1RutGBrXCt9KkSaXMK7tHftWiRscFHOhxsS8tv8hBk='), or a nonce ('nonce-...') is "
                     "required to enable inline execution. The policy is report-only, so the violation has "
                     "been logged but no further action has been taken.")


def _checks():
    """Les controles du self-test : (nom, fonction). Un controle rend None s'il
    passe, un message s'il echoue. Tous sont rejoues contre chaque MUTANT."""
    checks = []

    def check(nom):
        def deco(fn):
            checks.append((nom, fn))
            return fn
        return deco

    @check("un script tiers est lu : mode, directive, repli, ressource, origine")
    def _c1():
        v = _impl("parse_message")(T_SCRIPT)
        if not v:
            return "le message n'est pas reconnu comme violation"
        attendus = {"mode": MODE_RO, "nature": "script", "directive": "script-src",
                    "directive_non_explicite": "script-src-elem", "cible": "https://tiers.invalid/x.js",
                    "origine": "https://tiers.invalid", "motif_inconnu": False}
        lus = {k: v.get(k) for k in attendus}
        if lus != attendus:
            return "lu %r, attendu %r" % (lus, attendus)

    @check("un script en ligne n'a pas de ressource cible")
    def _c2():
        v = _impl("parse_message")(T_INLINE)
        if not v or v["nature"] != "script-en-ligne" or v["directive"] != "script-src":
            return "lu %r" % (v,)
        if v["cible"] is not None or v["origine"] is not None:
            return "un script en ligne a une ressource : %r" % (v["cible"],)

    @check("un eval n'a pas de ressource cible")
    def _c3():
        v = _impl("parse_message")(T_EVAL)
        if not v or v["nature"] != "eval" or v["directive"] != "script-src":
            return "lu %r" % (v,)
        if v["cible"] is not None:
            return "'unsafe-eval' est lu comme une ressource : %r" % (v["cible"],)

    @check("un message sans marqueur est lu bloquant")
    def _c4():
        v = _impl("parse_message")(T_SCRIPT[len(MARQUEUR_RO) + 1:])
        if not v:
            return "le message sans marqueur n'est pas reconnu"
        if v["mode"] != MODE_BLOQUANT:
            return "mode lu %r" % (v["mode"],)

    @check("une ligne hors CSP n'est pas une violation")
    def _c5():
        for texte in ("Failed to load resource: the server responded with a status of 404 (Not Found)",
                      "$2sxc 22.01.00 with insights-logging", "", None):
            if _impl("parse_message")(texte) is not None:
                return "%r est lu comme une violation" % (texte,)

    @check("un motif inconnu est garde, classe autre et signale")
    def _c6():
        texte = ("[Report Only] Refused to teleport to 'https://x.invalid/a' because it violates the "
                 "following Content Security Policy directive: \"default-src 'self'\".")
        v = _impl("parse_message")(texte)
        if v is None:
            return "un motif inconnu est JETE"
        if v["nature"] != "autre" or v["motif_inconnu"] is not True:
            return "lu %r" % (v,)
        if v["cible"] != "https://x.invalid/a":
            return "la ressource d'un motif inconnu est perdue : %r" % (v["cible"],)

    @check("dedupe garde deux origines distinctes d'une meme page")
    def _c7():
        brutes = []
        for texte in (T_CONNECT, T_CONNECT, T_SCRIPT):
            v = _impl("parse_message")(texte)
            v["attribution"] = ATTRIBUTEE
            brutes.append(v)
        distinctes = _impl("dedupe")(brutes)
        cibles = sorted(d["cible"] for d in distinctes)
        if cibles != ["https://tiers.invalid/api", "https://tiers.invalid/x.js"]:
            return "deux refus distincts ne survivent pas : %r" % (cibles,)
        occurrences = {d["cible"]: d["occurrences"] for d in distinctes}
        if occurrences.get("https://tiers.invalid/api") != 2:
            return "les occurrences brutes ne sont pas comptees : %r" % (occurrences,)

    @check("un en-tete absent n'est jamais un 0 violation")
    def _c8():
        p = _impl("construit_page")("https://site/a", statut=200, en_tete_ro=None)
        if not p["zero_structurel"] or p["saine"]:
            return "une page sans en-tete est lue saine : zero_structurel=%r saine=%r" % (p["zero_structurel"], p["saine"])

    @check("une page en echec n'est jamais une page a 0 violation")
    def _c9():
        p = _impl("construit_page")("https://site/a", erreur="Timeout 45000ms exceeded.")
        if not p["echec"] or p["saine"]:
            return "une page en echec est lue saine : echec=%r saine=%r" % (p["echec"], p["saine"])
        p2 = _impl("construit_page")("https://site/b", statut=503, en_tete_ro="aa:10")
        if not p2["echec"] or p2["saine"]:
            return "un statut 503 est lu sain"

    @check("le tableau fait l'union des pages")
    def _c10():
        def page(url, cible):
            v = _impl("parse_message")(T_SCRIPT.replace("https://tiers.invalid/x.js", cible))
            v["attribution"] = ATTRIBUTEE
            v["occurrences"] = 1
            return {"url": url, "saine": True, "passe": 1, "famille": "route",
                    "violations": [v]}
        tableau = _impl("agregere")([page("u1", "https://cdn.a/x.js"),
                                     page("u2", "https://cdn.b/x.js"),
                                     page("u2", "https://cdn.a/x.js")])
        par_origine = {}
        for l in tableau:
            par_origine.setdefault(l["origine"], set()).add(l["page"])
        if par_origine.get("https://cdn.a") != {"u1", "u2"} or par_origine.get("https://cdn.b") != {"u2"}:
            return "pages par origine : %r" % (par_origine,)

    @check("le verdict ne dit 0 violation que sur une mesure complete")
    def _c11():
        saine = {"url": "u1", "saine": True, "echec": False, "zero_structurel": False,
                 "sous_documents_sans_en_tete": 0, "violations": [], "passe": 1}
        r = _impl("verdict")([dict(saine)])
        if r["etat"] != "ZERO_VIOLATION" or not r["texte"].startswith("0 violation"):
            return "une page saine sans violation ne donne pas le verdict attendu : %r" % (r,)
        v = _impl("parse_message")(T_SCRIPT)
        v["attribution"] = ATTRIBUTEE
        r = _impl("verdict")([dict(saine, violations=[v])])
        if r["etat"] != "VIOLATIONS" or r["violations_attribuees"] != 1:
            return "une violation attribuee n'est pas dans le verdict : %r" % (r,)
        sans = _impl("construit_page")("u2", statut=200, en_tete_ro=None)
        r = _impl("verdict")([dict(saine), sans])
        if r["etat"] != "INCOMPLET" or r["texte"].startswith(PREFIXE_ZERO) or r["sans_en_tete"] != 1:
            return "un zero structurel laisse dire 0 violation : %r" % (r,)
        echec = _impl("construit_page")("u3", erreur="x")
        r = _impl("verdict")([dict(saine), echec])
        if r["etat"] != "INCOMPLET" or r["texte"].startswith(PREFIXE_ZERO) or r["echecs"] != 1:
            return "un echec laisse dire 0 violation : %r" % (r,)
        partiel = _impl("construit_page")("https://site/u4", statut=200, en_tete_ro="aa:10", sous_documents=[
            {"url": "https://site/s.svg", "origine": "https://site", "en_tete_ro": None}])
        r = _impl("verdict")([dict(saine), partiel])
        if r["etat"] != "INCOMPLET" or r["sous_documents_sans_en_tete"] != 1:
            return "un sous-document sans en-tete laisse conclure : %r" % (r,)

    @check("un message entre chevrons est lu (forme construite, non mesuree)")
    def _c12():
        texte = ("[Report Only] Refused to load the script « https://tiers.invalid/x.js » because "
                 "it violates the following Content Security Policy directive: « script-src 'self' ».")
        v = _impl("parse_message")(texte)
        if not v or v["cible"] != "https://tiers.invalid/x.js" or v["directive"] != "script-src":
            return "lu %r" % (v,)

    @check("un message info compte autant qu'un error")
    def _c13():
        p = _impl("construit_page")("https://site/a", statut=200, en_tete_ro="aa:10",
                                    messages=[("info", T_SCRIPT, "https://site/a"),
                                              ("error", T_CADRE, "https://site/a")])
        natures = sorted(v["nature"] for v in p["violations"])
        if natures != ["cadre", "script"]:
            return "lu %r -- un filtre sur le type perd des violations" % (natures,)

    @check("une violation d'un document tiers n'est pas attribuee a la page")
    def _c14():
        for document, attendu in (("https://tiers.invalid/f.html", DOCUMENT_TIERS),
                                  ("https://site/sous.html", ATTRIBUTEE),
                                  ("", ATTRIBUTION_INCONNUE)):
            v = _impl("parse_message")(T_SCRIPT)
            v["document"] = document
            lu = _impl("attribution")(v, "https://site")
            if lu != attendu:
                return "document %r lu %r, attendu %r" % (document, lu, attendu)
        p = _impl("construit_page")("https://site/a", statut=200, en_tete_ro="aa:10",
                                    messages=[("info", T_SCRIPT, "https://tiers.invalid/f.html")])
        r = _impl("verdict")([p])
        if r["violations_document_tiers"] != 1 or r["violations_attribuees"] != 0:
            return "une violation tiers est comptee pour le site : %r" % (r,)

    @check("sans document, seule la politique citee tranche, et sur le nom de la directive")
    def _c24():
        nous = ("script-src 'self' https://a.invalid", "default-src 'self'")
        for citee, politique, tiers_seul, mode, attendu in (
                ("frame-ancestors 'self'", nous, True, MODE_RO, DOCUMENT_TIERS),
                ("frame-ancestors 'self'", nous, True, MODE_BLOQUANT, ATTRIBUTION_INCONNUE),
                ("frame-ancestors 'self'", nous, False, MODE_RO, ATTRIBUTION_INCONNUE),
                ("default-src 'self'", nous, True, MODE_RO, ATTRIBUTEE),
                ("script-src 'self'", nous, True, MODE_RO, ATTRIBUTION_INCONNUE),
                (None, nous, True, MODE_RO, ATTRIBUTION_INCONNUE),
                ("frame-ancestors 'self'", (), True, MODE_RO, ATTRIBUTION_INCONNUE)):
            lu = _impl("attribution")({"document": "", "politique_citee": citee, "mode": mode},
                                      "https://site", politique, tiers_seul)
            if lu != attendu:
                return "cite %r sous %r (tiers seul %r, %s) : lu %r, attendu %r" % (
                    citee, politique, tiers_seul, mode, lu, attendu)

    @check("un cadre de meme origine sous une autre politique interdit d'accuser un tiers")
    def _c25():
        # Le cas construit par po-2023 (relecture de #2826) : la page sert
        # « default-src 'self' », son cadre « img-src 'none' », et le refus du
        # cadre arrive sans document. Il est a nous : jamais ZERO_VIOLATION.
        politique = "default-src 'self'"
        refus = ("[Report Only] Refused to load the image 'https://site/i.png' because it violates "
                 "the following Content Security Policy directive: \"img-src 'none'\".")
        ro, autre = empreinte(politique), empreinte("img-src 'none'")

        def cadre(origine, en_tete_ro, en_tete_csp=None):
            return {"url": origine + "/c", "statut": 200, "origine": origine,
                    "en_tete_ro": en_tete_ro, "en_tete_csp": en_tete_csp}

        tiers = cadre("https://tiers", autre)
        for nom, cadres, csp, etat in (
                ("cadre a nous sous une autre politique", [cadre("https://site", autre)], None, "INCOMPLET"),
                ("le meme, plus un tiers", [cadre("https://site", autre), tiers], None, "INCOMPLET"),
                ("cadre a nous avec une bloquante", [cadre("https://site", ro, autre), tiers], None, "INCOMPLET"),
                ("page avec une bloquante", [tiers], autre, "INCOMPLET"),
                ("aucun tiers sous sa propre politique", [cadre("https://tiers", None)], None, "INCOMPLET"),
                ("tiers seul possible", [cadre("https://site", ro), tiers], None, "ZERO_VIOLATION")):
            page = _impl("construit_page")("https://site/a", statut=200, en_tete_ro=ro, en_tete_csp=csp,
                                           politique_ro=politique, sous_documents=cadres,
                                           messages=[("info", refus, "")])
            lu = _impl("verdict")([page])["etat"]
            if lu != etat:
                return "%s : verdict %s, attendu %s" % (nom, lu, etat)

    @check("un releve relu d'un fichier est reclasse, ou laisse tel quel et compte comme tel")
    def _c26():
        politique = "default-src 'self'"
        refus = ("[Report Only] Refused to frame 'https://tiers/' because it violates the following "
                 "Content Security Policy directive: \"frame-ancestors 'self'\".")
        cadre = {"url": "https://tiers/c", "statut": 200, "origine": "https://tiers",
                 "en_tete_ro": "aa:10", "en_tete_csp": None}
        page = construit_page("https://site/a", statut=200, en_tete_ro=empreinte(politique),
                              politique_ro=politique, sous_documents=[cadre],
                              messages=[("info", refus, "")] * 2)
        page["violations"] = [dict(page["violations"][0], attribution=ATTRIBUTION_INCONNUE, occurrences=1),
                              dict(page["violations"][0], occurrences=1)]
        for champ, valeur in (("politique_ro", None), ("politique_ro", "autre")):
            sans = json.loads(json.dumps(dict(page, **{champ: valeur})))
            avant = json.dumps(sans, sort_keys=True)
            if _impl("reclasser")(sans) is not None or json.dumps(sans, sort_keys=True) != avant:
                return "une page sans sa politique est reclassee"
        if _impl("reclasser")(page) != 1:
            return "la ligne inconnue n'est pas reclassee"
        lues = [(v["attribution"], v["occurrences"]) for v in page["violations"]]
        if lues != [(DOCUMENT_TIERS, 2)]:
            return "apres reclassement : %r" % (lues,)

    @check("une image ecrite dans la feuille de style a son schema pour origine, et la largeur est dite")
    def _c27():
        # Forme mesuree le 2026-12-31 (Chromium 151, fenetre de 375 px).
        texte = ("Loading the image 'data:image/svg+xml,%3csvg xmlns=%27http://www.w3.org/2000/svg%27%3e' "
                 "violates the following Content Security Policy directive: \"img-src 'self'\". "
                 "The policy is report-only, so the violation has been logged but no further action has been taken.")
        v = _impl("parse_message")(texte)
        if (v["nature"], v["directive"], v["origine"]) != ("image", "img-src", "data:"):
            return "lu %r" % ((v["nature"], v["directive"], v["origine"]),)
        for meta, attendu in (({}, "fenetre : 1280 px de large"), ({"largeur": 375}, "fenetre : 375 px de large")):
            if attendu not in _impl("markdown")([], meta, "https://site"):
                return "%r absent du rapport" % attendu

    @check("le perimetre est celui de P23-66 : 120 pages, une seule source")
    def _c15():
        m = perimetre()
        urls = m.build_urls(m.DEFAULT_BASE, m.LANGS, m.ROUTES,
                            dict((l, "https://site/%s/Actus/details/a" % l) for l in m.LANGS),
                            m.STATIC_ROOTS, m.LOGIN_ROUTE)
        if len(urls) != 120 or len(set(urls)) != 120:
            return "perimetre de %d URL (%d distinctes)" % (len(urls), len(set(urls)))
        familles = {}
        for u in urls:
            f = _impl("famille_de")(u)
            familles[f] = familles.get(f, 0) + 1
        if familles != {"route": 72, "article": 8, "statique": 32, "connexion": 8}:
            return "familles %r" % (familles,)

    @check("le temoin de lecture exige onze classes de refus, ecrites a la main")
    def _c16():
        attendues = _impl("attendues_temoins")()
        if len(attendues) != 11:
            return "%d classes attendues" % len(attendues)
        natures = set(e[0] for e in attendues)
        for nature in ("eval", "script-en-ligne", "style-en-ligne", "connexion",
                       "image", "police", "cadre", "objet", "base-uri", "script"):
            if nature not in natures:
                return "le temoin n'exige pas le refus %r" % nature
        # La violation d'un script TIERS sous notre politique : sa source est
        # d'une autre origine, il doit pourtant etre attribue a la page.
        if ("connexion", "connect-src", "https://tiers.invalid/api2") not in attendues:
            return "le temoin n'exige pas le refus du script tiers sous notre politique"
        tiers = [cle for cle in REPERTOIRE if cle.startswith("https://tiers.invalid/")]
        if "https://tiers.invalid/x.js" not in tiers:
            return "le script tiers du temoin n'est pas servi"

    @check("le rapport markdown porte le tableau et l'etat des pages")
    def _c17():
        p = _impl("construit_page")("https://site/a", statut=200, en_tete_ro="aa:10",
                                    messages=[("info", T_SCRIPT, "https://site/a")] * 3)
        sans = _impl("construit_page")("https://site/b", statut=200, en_tete_ro=None)
        if (p["violations_brutes"] != 3 or len(p["violations"]) != 1
                or p["violations"][0]["occurrences"] != 3):
            return "3 lignes d'un meme refus ne font pas 1 violation vue 3 fois : %r" % (p["violations"],)
        texte = _impl("markdown")([p, sans], {"date_utc": "X", "passes": [1],
                                              "temoin_avant": {"ok": True}, "temoin_apres": {"ok": True}},
                                  "https://site")
        for attendu in ("| `/a` | 1 | report-only | `script-src` | script | `https://tiers.invalid` | `https://tiers.invalid/x.js` | 3 |",
                        "| `/b` | 1 | 200 | absent | en-tete non servi |",
                        "| `script-src` | script | `https://tiers.invalid` | 1 | 3 |",
                        "INCOMPLET"):
            if attendu not in texte:
                return "%r absent du rapport" % (attendu,)
        if PREFIXE_ZERO in texte:
            return "le rapport dit 0 violation sur un releve incomplet"

    @check("l'apostrophe de document's n'ouvre pas une ressource (forme mesuree)")
    def _c18():
        v = _impl("parse_message")(T_BASE)
        if not v or v["nature"] != "base-uri" or v["directive"] != "base-uri":
            return "lu %r" % (v,)
        if v["cible"] != "https://tiers.invalid/" or v["origine"] != "https://tiers.invalid":
            return "ressource lue %r" % (v["cible"],)

    @check("un script tiers sous NOTRE politique est attribue a la page")
    def _c19():
        # Forme mesuree le 2026-12-14 : gtm.js / gtag/js appellent
        # googletagmanager.com/td, refuse par NOTRE connect-src ; la source du
        # message est l'URL du script tiers, pas celle de la page.
        texte = ("[Report Only] Refused to connect to 'https://www.googletagmanager.com/td?id=GTM-1' "
                 "because it violates the following Content Security Policy directive: "
                 "\"connect-src 'self' https://region1.google-analytics.com\".")
        v = _impl("parse_message")(texte)
        if v is None:
            return "message non reconnu"
        if v.get("politique_citee") != "connect-src 'self' https://region1.google-analytics.com":
            return "politique citee lue %r" % (v.get("politique_citee"),)
        v["document"] = "https://www.googletagmanager.com/gtm.js?id=GTM-1"
        politique = _impl("directives_politique")(
            "connect-src 'self' https://region1.google-analytics.com; frame-src 'self'")
        if _impl("attribution")(v, "https://www.argumentum.games", politique) != ATTRIBUTEE:
            return "un script tiers sous notre politique n'est pas attribue a la page"
        if _impl("attribution")(v, "https://www.argumentum.games", ("default-src 'self'",)) != DOCUMENT_TIERS:
            return "une politique etrangere est attribuee a la page"
        p = _impl("construit_page")("https://www.argumentum.games/a", statut=200, en_tete_ro="aa:10",
                                    politique_ro="connect-src 'self' https://region1.google-analytics.com",
                                    messages=[("info", texte, "https://www.googletagmanager.com/gtm.js?id=GTM-1")])
        r = _impl("verdict")([p])
        if r["etat"] != "VIOLATIONS" or r["violations_attribuees"] != 1 or r["violations_document_tiers"] != 0:
            return "la violation d'un script tiers sous notre politique n'entre pas dans le verdict : %r" % (r,)

    @check("Chromium 151 : mode, nature, ressource et repli sont lus")
    def _c21():
        v = _impl("parse_message")(T151_SCRIPT)
        attendus = {"mode": MODE_RO, "nature": "script", "directive": "script-src",
                    "directive_non_explicite": "script-src-elem",
                    "cible": "https://tiers.invalid/x.js", "origine": "https://tiers.invalid",
                    "motif_inconnu": False}
        if not v or {k: v.get(k) for k in attendus} != attendus:
            return "lu %r, attendu %r" % (v, attendus)

    @check("Chromium 151 : directives en ligne entre apostrophes et tri ROUGE")
    def _c22():
        for texte, nature, directive in ((T151_INLINE, "script-en-ligne", "script-src"),
                                         (T151_STYLE, "style-en-ligne", "style-src"),
                                         (T151_INLINE_MESURE, "script-en-ligne", "script-src"),
                                         (T151_STYLE_MESURE, "style-en-ligne", "style-src")):
            v = _impl("parse_message")(texte)
            if not v or (v["mode"], v["nature"], v["directive"], v["cible"]) != (
                    MODE_RO, nature, directive, None):
                return "lu %r pour %s" % (v, nature)
        for texte, citee in ((T151_INLINE_MESURE, "script-src 'self' https://cdn.invalid"),
                             (T151_STYLE_MESURE, "style-src 'self'")):
            lue = _impl("parse_message")(texte)["politique_citee"]
            if lue != citee:
                return "politique citee %r, attendu %r" % (lue, citee)
        triplets = [("autre", None, None), ("script", "script-src", "https://tiers.invalid/x.js")]
        if sorted(triplets, key=repr) != [("autre", None, None),
                                          ("script", "script-src", "https://tiers.invalid/x.js")]:
            return "le tri tolere les champs absents"

    @check("un essai remplace la seule politique Report-Only, et ne compte que s'il a ete recu")
    def _c23():
        rendus = _impl("en_tetes_essai")({"Content-Security-Policy-Report-Only": "vieille",
                                          "content-security-policy": "bloquante", "x": "1"}, "neuve")
        if rendus != {ENTETE_RO: "neuve", "content-security-policy": "bloquante", "x": "1"}:
            return "en-tetes rendus %r" % (rendus,)
        for principale, cadre, saine in (("neuve", "neuve", True), ("vieille", "neuve", False),
                                         ("neuve", "vieille", False)):
            page = construit_page("https://site/a", statut=200, url_finale="https://site/a",
                                  en_tete_ro=empreinte(principale), politique_ro=principale,
                                  sous_documents=[{"url": "https://site/b", "statut": 200,
                                                   "origine": "https://site", "en_tete_csp": None,
                                                   "en_tete_ro": empreinte(cadre)},
                                                  {"url": "https://tiers/c", "statut": 200,
                                                   "origine": "https://tiers", "en_tete_csp": None,
                                                   "en_tete_ro": None}])
            if _impl("essai_applique")(page, "neuve")["saine"] is not saine:
                return "page %r, cadre %r : saine attendue %r" % (principale, cadre, saine)

    @check("un refus sans ressource produit un rapport, jamais un dictionnaire")
    def _c20():
        for nature in ("gestionnaire-evenement-en-ligne", "url-javascript", "autre"):
            v = {"mode": MODE_RO, "nature": nature, "motif_inconnu": nature == "autre",
                 "directive": "script-src", "directive_non_explicite": None,
                 "cible": None, "origine": None, "texte": "construit", "type_console": "info",
                 "document": "https://site/a", "attribution": ATTRIBUTEE, "occurrences": 1}
            p = {"url": "https://site/a", "passe": 1, "statut": 200,
                 "url_finale": "https://site/a", "erreur": None, "en_tete_ro": "aa:10",
                 "en_tete_csp": None, "sous_documents": [], "sous_documents_sans_en_tete": 0,
                 "requete_n": 1, "famille": "route", "origine_page": "https://site",
                 "violations_brutes": 1, "violations": [v], "echec": False,
                 "zero_structurel": False, "saine": True}
            texte = _impl("markdown")([p], {"date_utc": "X", "passes": [1],
                                            "temoin_avant": {"ok": True}, "temoin_apres": {"ok": True}},
                                      "https://site")
            if "(sans ressource)" not in texte:
                return "origine de repli absente pour %s" % nature

    return checks


def _m_cible_naive(corps):
    """La premiere chaine entre apostrophes, quelle qu'elle soit : le defaut
    que le temoin navigateur a pris dans la premiere version de l'analyseur."""
    m = re.search(r"'([^']*)'", corps)
    return m.group(1) if m else None


def _m_filtre_erreur(messages):
    return [m for m in messages if m[0] == "error"]


def _m_repli_dictionnaire(nature, origine=None):
    """Le defaut mesure par po-2024 : le dictionnaire comme valeur de repli."""
    return origine or ORIGINE_SANS_RESSOURCE.get(nature, ORIGINE_SANS_RESSOURCE)


def _m_sans_forme_151(texte):
    """Le prefixe etait la seule source du mode : le message 151 devient bloquant."""
    v = parse_message(texte)
    if v and "The policy is report-only" in texte and not texte.startswith(MARQUEUR_RO):
        v["mode"] = MODE_BLOQUANT
    return v


def _m_sans_motifs_151(texte):
    """Les messages 151 sans leurs motifs ne sont plus reconnus."""
    corps = texte
    if corps.startswith(MARQUEUR_RO):
        corps = corps[len(MARQUEUR_RO):].strip()
    for motif, nom in MOTIFS:
        if motif.startswith(("Loading", "Executing", "Applying")) and re.match(motif, corps):
            return None
    return parse_message(texte)


def _m_deux_points_exiges(texte):
    """Le defaut vu par le temoin navigateur le 2026-12-31 : la directive d'un
    refus en ligne n'est lue que derriere des deux-points."""
    v = parse_message(texte)
    if v and re.search(r"\bdirective\s+'", texte):
        v["directive"] = None
    return v


def _m_essai_deux_politiques(entetes, valeur):
    """La candidate s'ajoute a l'ancienne au lieu de la remplacer."""
    return dict(entetes, **{ENTETE_RO: valeur})


def _m_essai_cru_sur_parole(page, valeur):
    """La page est comptee sans regarder ce que le navigateur a recu."""
    return page


def _m_essai_page_seule(page, valeur):
    """Les sous-documents de meme origine restes sous l'ancienne politique
    passent inapercus."""
    if page["en_tete_ro"] != empreinte(valeur):
        page["zero_structurel"], page["saine"] = True, False
    return page


def _m_politique_151_perdue(texte):
    """La politique citee entre apostrophes n'est pas lue : un refus en ligne
    provoque par un script tiers ne serait plus attribue a la page."""
    v = parse_message(texte)
    if v and RE_POLITIQUE_151.search(texte):
        v["politique_citee"] = None
    return v


def _m_image_en_ligne_sans_origine(texte):
    """Un refus d'image `data:` ne dit pas ce qu'il faudrait autoriser."""
    v = parse_message(texte)
    if v and v["origine"] == "data:":
        v["origine"] = None
    return v


def _m_marque_ignore(texte):
    v = parse_message(texte)
    if v:
        v["mode"] = MODE_RO
    return v


def _m_dedupe_par_page(violations):
    if not violations:
        return []
    premiere = dict(violations[0])
    premiere["occurrences"] = len(violations)
    return [premiere]


def _m_motif_inconnu_jete(texte):
    v = parse_message(texte)
    return None if (v and v["motif_inconnu"]) else v


def _m_eval_avec_ressource(texte):
    v = parse_message(texte)
    if v and v["cible"] is None:
        m = re.search(r"'([^']+)'", v["texte"])
        if m:
            v["cible"] = m.group(1)
            v["origine"] = origin_of(v["cible"])
    return v


def _m_agrege_derniere(pages):
    return agregere(list(pages)[-1:])


def _m_sans_chevrons(texte):
    v = parse_message(texte)
    return None if (v and "«" in texte) else v


def _m_tiers_pour_nous(violation, origine_page, politique=None, tiers_seul=False):
    return ATTRIBUTEE


def _m_attribution_source_seule(violation, origine_page, politique=None, tiers_seul=False):
    """L'ancienne regle : l'origine de la SOURCE decide seule. Un script tiers
    sous notre politique (gtm.js, gtag/js) part alors en document-tiers -- le
    defaut mesure le 2026-12-14, qui cachait 6 refus connect-src."""
    document = violation.get("document") or ""
    origine = origin_of(document) if document else None
    if not origine:
        return ATTRIBUTION_INCONNUE
    if origine_page and origine == origine_page:
        return ATTRIBUTEE
    return DOCUMENT_TIERS


def _m_sans_document_jamais_tranche(violation, origine_page, politique=None, tiers_seul=False):
    """Le defaut vu le 2026-12-31 : quatre lignes de reCAPTCHA sans document
    rendaient tout le releve INCOMPLET."""
    if not violation.get("document"):
        return ATTRIBUTION_INCONNUE
    return attribution(violation, origine_page, politique, tiers_seul)


def _m_sans_document_toujours_tiers(violation, origine_page, politique=None, tiers_seul=False):
    """Tout texte qui differe du notre est range chez un tiers : un refus a nous
    dont la citation est abregee disparaitrait du verdict."""
    lu = attribution(violation, origine_page, politique, tiers_seul)
    if lu == ATTRIBUTION_INCONNUE and violation.get("politique_citee") and politique:
        return DOCUMENT_TIERS
    return lu


def _m_mode_ignore_sans_document(violation, origine_page, politique=None, tiers_seul=False):
    """Un refus bloquant compare a une politique d'observation."""
    return attribution(dict(violation, mode=MODE_RO), origine_page, politique, tiers_seul)


def _m_tiers_toujours_possible(origine_page, en_tete_ro, en_tete_csp, sous_documents):
    """La regle de la premiere version de #2826 : les cadres ne sont pas regardes."""
    return True


def _m_cadres_sans_bloquante(origine_page, en_tete_ro, en_tete_csp, sous_documents):
    """La politique bloquante de nos cadres passe inapercue."""
    return tiers_seul_possible(origine_page, en_tete_ro, en_tete_csp,
                               [dict(s, en_tete_csp=None) for s in sous_documents])


def _m_page_sans_bloquante(origine_page, en_tete_ro, en_tete_csp, sous_documents):
    """La politique bloquante de la page passe inapercue."""
    return tiers_seul_possible(origine_page, en_tete_ro, None, sous_documents)


def _m_tiers_non_exige(origine_page, en_tete_ro, en_tete_csp, sous_documents):
    """Un tiers est accuse sans qu'aucun n'ait servi de politique."""
    return tiers_seul_possible(origine_page, en_tete_ro, en_tete_csp, list(sous_documents) + [
        {"origine": "https://suppose", "en_tete_ro": "x", "en_tete_csp": None}])


def _m_reclasse_sans_politique(page):
    """Un fichier sans politique est declare relu : rien n'est reclasse, rien n'est dit."""
    return reclasser(page) or 0


def _m_echec_aveugle(url, statut=None, url_finale=None, en_tete_ro=None, en_tete_csp=None,
                     sous_documents=(), messages=(), erreur=None, passe=1, requete_n=0,
                     sondes=None, politique_ro=None):
    """Un echec de navigation lu comme une page chargee, avec en-tete."""
    if erreur is not None:
        return construit_page(url, statut=200, url_finale=url_finale or url,
                              en_tete_ro=en_tete_ro or "000000000000:0",
                              en_tete_csp=en_tete_csp, sous_documents=sous_documents,
                              messages=messages, passe=passe, requete_n=requete_n,
                              sondes=sondes, politique_ro=politique_ro)
    return construit_page(url, statut=statut, url_finale=url_finale, en_tete_ro=en_tete_ro,
                          en_tete_csp=en_tete_csp, sous_documents=sous_documents,
                          messages=messages, erreur=erreur, passe=passe, requete_n=requete_n,
                          sondes=sondes, politique_ro=politique_ro)


def _m_en_tete_toujours_vu(url, statut=None, url_finale=None, en_tete_ro=None, en_tete_csp=None,
                           sous_documents=(), messages=(), erreur=None, passe=1, requete_n=0,
                           sondes=None, politique_ro=None):
    """Un en-tete absent lu comme servi."""
    return construit_page(url, statut=statut, url_finale=url_finale,
                          en_tete_ro=en_tete_ro or "000000000000:0", en_tete_csp=en_tete_csp,
                          sous_documents=sous_documents, messages=messages, erreur=erreur,
                          passe=passe, requete_n=requete_n, sondes=sondes,
                          politique_ro=politique_ro)


def _m_verdict_zero(pages):
    """Un releve incomplet lu comme 0 violation."""
    r = verdict(pages)
    if r["violations_attribuees"] == 0 and r["mesurees"]:
        r["etat"] = "ZERO_VIOLATION"
        r["texte"] = PREFIXE_ZERO + "%d page(s) mesurees" % r["mesurees"]
    return r


def _m_famille_login_route(url):
    return "route" if famille_de(url) == "connexion" else famille_de(url)


def _m_attendues_amputees():
    return set(e for e in ATTENDUES_TEMOIN if e[0] != "eval")


# (nom du mutant, fonction remplacee, mutant, controle qui DOIT le voir)
MUTANTS = (
    ("filtre_console ne garde que les messages error", "filtre_console", _m_filtre_erreur,
     "un message info compte autant qu'un error"),
    ("parse_message ignore le marqueur Report Only", "parse_message", _m_marque_ignore,
     "un message sans marqueur est lu bloquant"),
    ("dedupe ne garde qu'une violation par page", "dedupe", _m_dedupe_par_page,
     "dedupe garde deux origines distinctes d'une meme page"),
    ("parse_message jette les motifs inconnus", "parse_message", _m_motif_inconnu_jete,
     "un motif inconnu est garde, classe autre et signale"),
    ("parse_message lit 'unsafe-eval' comme une ressource", "parse_message", _m_eval_avec_ressource,
     "un eval n'a pas de ressource cible"),
    ("la ressource est la premiere chaine entre apostrophes", "premiere_ressource", _m_cible_naive,
     "l'apostrophe de document's n'ouvre pas une ressource (forme mesuree)"),
    ("agregere ne retient que la derniere page", "agregere", _m_agrege_derniere,
     "le tableau fait l'union des pages"),
    ("parse_message ne lit que les apostrophes", "parse_message", _m_sans_chevrons,
     "un message entre chevrons est lu (forme construite, non mesuree)"),
    ("attribution range un document tiers parmi les notres", "attribution", _m_tiers_pour_nous,
     "une violation d'un document tiers n'est pas attribuee a la page"),
    ("attribution ne regarde que l'origine de la source, pas la politique citee",
     "attribution", _m_attribution_source_seule,
     "un script tiers sous NOTRE politique est attribue a la page"),
    ("un refus sans document n'est jamais tranche", "attribution", _m_sans_document_jamais_tranche,
     "sans document, seule la politique citee tranche, et sur le nom de la directive"),
    ("un refus sans document est toujours chez un tiers", "attribution", _m_sans_document_toujours_tiers,
     "sans document, seule la politique citee tranche, et sur le nom de la directive"),
    ("un refus bloquant sans document est compare a la politique d'observation", "attribution",
     _m_mode_ignore_sans_document,
     "sans document, seule la politique citee tranche, et sur le nom de la directive"),
    ("les politiques des cadres ne sont pas regardees", "tiers_seul_possible", _m_tiers_toujours_possible,
     "un cadre de meme origine sous une autre politique interdit d'accuser un tiers"),
    ("la politique bloquante d'un cadre est ignoree", "tiers_seul_possible", _m_cadres_sans_bloquante,
     "un cadre de meme origine sous une autre politique interdit d'accuser un tiers"),
    ("la politique bloquante de la page est ignoree", "tiers_seul_possible", _m_page_sans_bloquante,
     "un cadre de meme origine sous une autre politique interdit d'accuser un tiers"),
    ("un tiers est accuse sans avoir ete vu", "tiers_seul_possible", _m_tiers_non_exige,
     "un cadre de meme origine sous une autre politique interdit d'accuser un tiers"),
    ("un fichier sans politique est declare reclasse", "reclasser", _m_reclasse_sans_politique,
     "un releve relu d'un fichier est reclasse, ou laisse tel quel et compte comme tel"),
    ("construit_page ne voit pas l'echec de navigation", "construit_page", _m_echec_aveugle,
     "une page en echec n'est jamais une page a 0 violation"),
    ("construit_page lit un en-tete absent comme servi", "construit_page", _m_en_tete_toujours_vu,
     "un en-tete absent n'est jamais un 0 violation"),
    ("verdict compte les zeros structurels comme des zeros", "verdict", _m_verdict_zero,
     "le verdict ne dit 0 violation que sur une mesure complete"),
    ("famille_de range la page de connexion parmi les routes", "famille_de", _m_famille_login_route,
     "le perimetre est celui de P23-66 : 120 pages, une seule source"),
    ("le temoin de lecture n'exige plus l'eval", "attendues_temoins", _m_attendues_amputees,
     "le temoin de lecture exige onze classes de refus, ecrites a la main"),
    ("le repli d'origine est le dictionnaire", "origine_repli", _m_repli_dictionnaire,
     "un refus sans ressource produit un rapport, jamais un dictionnaire"),
    ("le mode report-only de Chromium 151 n'est pas lu", "parse_message", _m_sans_forme_151,
     "Chromium 151 : mode, nature, ressource et repli sont lus"),
    ("les natures de Chromium 151 sont jetees", "parse_message", _m_sans_motifs_151,
     "Chromium 151 : mode, nature, ressource et repli sont lus"),
    ("la directive en ligne n'est lue que derriere des deux-points", "parse_message",
     _m_deux_points_exiges, "Chromium 151 : directives en ligne entre apostrophes et tri ROUGE"),
    ("la politique citee entre apostrophes est perdue", "parse_message",
     _m_politique_151_perdue, "Chromium 151 : directives en ligne entre apostrophes et tri ROUGE"),
    ("une image de la feuille de style n'a pas d'origine", "parse_message", _m_image_en_ligne_sans_origine,
     "une image ecrite dans la feuille de style a son schema pour origine, et la largeur est dite"),
    ("la candidate s'ajoute a l'ancienne politique", "en_tetes_essai", _m_essai_deux_politiques,
     "un essai remplace la seule politique Report-Only, et ne compte que s'il a ete recu"),
    ("un essai est cru sans lire l'en-tete recu", "essai_applique", _m_essai_cru_sur_parole,
     "un essai remplace la seule politique Report-Only, et ne compte que s'il a ete recu"),
    ("un essai ne regarde pas les sous-documents", "essai_applique", _m_essai_page_seule,
     "un essai remplace la seule politique Report-Only, et ne compte que s'il a ete recu"),
)


def _jouer(checks):
    """Joue chaque controle et rend (nom, message) -- message None s'il est vert."""
    resultats = []
    for nom, fn in checks:
        try:
            message = fn()
        except Exception as e:  # noqa: BLE001 - un controle qui leve est un controle rouge
            message = "leve %s : %s" % (e.__class__.__name__, e)
        resultats.append((nom, message))
    return resultats


def self_test():
    """L'auto-test : les controles d'abord ; les mutants ensuite, et seulement
    si AUCUN controle n'est rouge.

    Un mutant n'est tue que par un controle qui est VERT sans lui. Sur un
    temoin rouge, chaque mutant parait tue par les controles deja rouges, et ce
    « tue » ne mesure rien : baseline rouge => aucun mutant n'est juge.
    """
    del FAILURES[:]
    checks = _checks()
    _ACTIF.clear()
    for nom, message in _jouer(checks):
        if message:
            fail("controle << %s >> : %s" % (nom, sans_risque(message)))
        else:
            emettre("CONTROLE|VERT|%s" % nom)
    rouges_base = len(FAILURES)
    emettre("CONTROLES|%d joues|%d rouges" % (len(checks), rouges_base))
    if rouges_base:
        emettre("MUTANTS|NON JUGES|baseline rouge (%d) : un mutant ne se juge que sur un temoin vert"
                % rouges_base)
        emettre("SELF-TEST|ROUGE (%d)" % len(FAILURES))
        return 2
    tues, vivants, accidentels = 0, 0, 0
    for nom, cible, mutant, attendu in MUTANTS:
        _ACTIF.clear()
        _ACTIF[cible] = mutant
        tues_par = [n for n, message in _jouer(checks) if message]
        _ACTIF.clear()
        if not tues_par:
            vivants += 1
            fail("MUTANT SURVIVANT|%s" % nom)
        elif attendu not in tues_par:
            accidentels += 1
            fail("MUTANT TUE PAR ACCIDENT|%s|par %s|attendu : %s" % (nom, " + ".join(tues_par), attendu))
        else:
            tues += 1
            emettre("MUTANT TUE|%s|par %s" % (nom, " + ".join(tues_par)))
    emettre("MUTANTS|%d joues|%d tues par leur controle|%d vivants|%d par accident" % (
        len(MUTANTS), tues, vivants, accidentels))
    emettre("SELF-TEST|%s" % ("VERT" if not FAILURES else "ROUGE (%d)" % len(FAILURES)))
    return 0 if not FAILURES else 2


def temoin_essai(navigateur):
    """L'essai contre le vrai navigateur : un serveur local sert une politique
    trop courte. Sans essai, une image tierce et une image du cadre sont
    refusees ; sous la candidate qui les autorise, plus rien, et la page reste
    une mesure. Rend la liste des problemes."""
    import http.server
    import threading
    corps = {"/": b"<img src='https://tiers.invalid/i.png'><iframe src='/cadre'></iframe>",
             "/cadre": b"<img src='https://tiers.invalid/j.png'>",
             "/etroit": b"<style>@media (max-width: 600px) { div { background: url(\"data:image/svg+xml,"
                        b"%3csvg xmlns=%27http://www.w3.org/2000/svg%27/%3e\") } }</style><div>x</div>"}

    class Serveur(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - nom impose par http.server
            contenu = corps.get(self.path)
            self.send_response(200 if contenu else 404)
            self.send_header("Content-Type", "text/html")
            self.send_header(ENTETE_RO, "default-src 'self'")
            self.end_headers()
            self.wfile.write(contenu or b"")

        def log_message(self, *a):
            pass

    serveur = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Serveur)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % serveur.server_address[1]
    candidate = "default-src 'self'; img-src https://tiers.invalid"
    problemes = []
    try:
        for nom, essai, attendus in (("sans essai", None, 2), ("avec essai", candidate, 0)):
            context = contexte(navigateur)
            if essai:
                poser_essai(context, base, essai)
            page = construit_page(base + "/", passe=0, **visiter(context, base + "/", settle_ms=800))
            context.close()
            if essai:
                page = essai_applique(page, essai)
            lus = sum(1 for v in page["violations"] if v["nature"] == "image")
            emettre("TEMOIN|essai|%s|%d image(s) refusee(s)|mesure=%s" % (nom, lus, page["saine"]))
            if lus != attendus or not page["saine"]:
                problemes.append("%s : %d refus (attendu %d), saine=%s" % (nom, lus, attendus, page["saine"]))
        # Une feuille de style ne demande pas la meme image a deux largeurs.
        for largeur, attendus in ((LARGEUR, 0), (375, 1)):
            context = contexte(navigateur, largeur)
            page = construit_page(base + "/etroit", passe=0,
                                  **visiter(context, base + "/etroit", settle_ms=800))
            context.close()
            lus = sum(1 for v in page["violations"] if v["origine"] == "data:")
            emettre("TEMOIN|largeur|%d px|%d image(s) data: refusee(s)|mesure=%s" % (largeur, lus, page["saine"]))
            if lus != attendus or not page["saine"]:
                problemes.append("%d px : %d refus (attendu %d), saine=%s" % (
                    largeur, lus, attendus, page["saine"]))
    finally:
        serveur.shutdown()
        serveur.server_close()
    for x in problemes:
        emettre("ECHEC|temoin d'essai|" + sans_risque(x))
    return problemes


def self_test_navigateur():
    """Le temoin de lecture contre le vrai navigateur (aucun reseau)."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        emettre("ECHEC|Playwright absent : `pip install playwright` puis `playwright install chromium` "
                "(et sans le mode isole `-I`, qui cache les paquets de l'utilisateur)")
        return 1
    with sync_playwright() as p:
        navigateur = p.chromium.launch(headless=True)
        emettre("NAVIGATEUR|chromium %s|locale %s" % (navigateur.version, LOCALE))
        resultat = temoin_lecture(navigateur)
        essai = temoin_essai(navigateur)
        navigateur.close()
    vert = resultat["ok"] and not essai
    emettre("SELF-TEST-NAVIGATEUR|%s" % ("VERT" if vert else "ROUGE"))
    return 0 if vert else 2


# ---------------------------------------------------------------------------
# Ligne de commande
# ---------------------------------------------------------------------------

def urls_du_perimetre(base, langs, routes, articles_mode):
    """Les URL du releve, son complement eventuel, la provenance des articles
    (lue dans la liste, ou derivee) et le nombre d'URL DEMANDEES.

    Une URL demandee deux fois (deux langues dont la liste d'articles designe
    le meme article) n'est visitee qu'une fois, et le releve le dit : une page
    visitee deux fois ne fait pas deux pages mesurees.
    """
    m = perimetre()
    langs = langs or m.LANGS
    routes = routes or m.ROUTES
    articles = m.list_articles(base, langs)
    source = dict((l, (articles.get(l) or {}).get("source") or "aucun article pour cette langue")
                  for l in langs)
    demandees = m.build_urls(base, langs, routes, articles, m.STATIC_ROOTS, m.LOGIN_ROUTE)
    urls = list(dict.fromkeys(demandees))
    if len(urls) != len(demandees):
        emettre("AVERTISSEMENT|perimetre|%d URL demandees, %d distinctes" % (len(demandees), len(urls)))
    complement = []
    if articles_mode == "tous":
        tous = liste_articles_tous(base, langs)
        vus = set(urls)
        for lang in langs:
            premier = (articles.get(lang) or {}).get("url")
            for lien in tous.get(lang) or ():
                if lien != premier and lien not in vus:
                    vus.add(lien)
                    complement.append(lien)
    return urls, complement, source, len(demandees)


def liste_articles_tous(base, langs):
    """Tous les liens d'articles de la PREMIERE page de liste `/Actus` de chaque
    langue (lecture seule). Un lien vu deux fois compte une fois."""
    import urllib.request
    tous = {}
    for lang in langs:
        prefix = "" if lang == "fr" else "/" + lang
        url = "%s%s/Actus" % (base, prefix)
        try:
            requete = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(requete, timeout=45) as r:
                html = r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            emettre("ECHEC|liste d'articles %s illisible : %s" % (lang, sans_risque(str(e)[:120])))
            tous[lang] = []
            continue
        vus, liens = set(), []
        for h in re.findall(r'href="([^"]+)"', html):
            h = h.replace("&amp;", "&")
            if re.search(r"/[Aa]ctus/details/[^/?#]+", h) and h not in vus:
                vus.add(h)
                liens.append(h)
        tous[lang] = liens
    return tous


def main(argv=None):
    analyse = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    analyse.add_argument("--self-test", action="store_true")
    analyse.add_argument("--self-test-navigateur", action="store_true")
    analyse.add_argument("--json", help="ecrire le releve complet (violations brutes comprises)")
    analyse.add_argument("--markdown", help="ecrire le rapport markdown")
    analyse.add_argument("--depuis-json", help="recomposer le rapport d'un releve, sans reseau")
    analyse.add_argument("--base", default=None)
    analyse.add_argument("--langs", nargs="*")
    analyse.add_argument("--routes", nargs="*")
    analyse.add_argument("--passes", type=int, default=2)
    analyse.add_argument("--settle-ms", type=int, default=3500)
    analyse.add_argument("--articles", choices=("un", "tous"), default="un",
                         help="`un` : le perimetre de P23-66 (defaut) ; `tous` : ajoute les autres "
                              "articles de la premiere page de liste de chaque langue")
    analyse.add_argument("--politique-essai", metavar="FICHIER",
                         help="fichier portant une politique candidate : elle remplace, dans le navigateur "
                              "seul, la politique Report-Only servie -- a rejouer AVANT de la poser")
    analyse.add_argument("--largeur", type=int, default=LARGEUR, metavar="PIXELS",
                         help="largeur de la fenetre (%d par defaut) ; 375 : un telephone" % LARGEUR)
    args = analyse.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.self_test_navigateur:
        return self_test_navigateur()
    base = args.base or perimetre().DEFAULT_BASE
    if args.depuis_json:
        with open(args.depuis_json, "rb") as f:
            releve_json = json.loads(f.read().decode("utf-8"))
        for p in releve_json["pages"]:
            for l in p.get("violations") or ():
                if isinstance(l.get("passes"), list):
                    l["passes"] = set(l["passes"])
        relues = [reclasser(p) for p in releve_json["pages"]]
        emettre("RECLASSEMENT|%d ligne(s) changee(s) sur %d page(s)|%d page(s) laissee(s) telles quelles, "
                "leur politique n'est pas dans le fichier" % (
                    sum(n or 0 for n in relues), sum(n is not None for n in relues),
                    sum(n is None for n in relues)))
        # Les verdicts par volet ont ete ecrits sous l'ancienne regle : les refaire.
        # Les pages sont dans l'ordre du releve, le perimetre de P23-66 d'abord.
        meta = releve_json["meta"]
        if meta.get("verdicts"):
            distinctes = list(dict.fromkeys(p["url"] for p in releve_json["pages"]))
            perimetre_urls = set(distinctes[:meta["perimetre"]["url_n"]])
            for nom, dedans in (("perimetre", True), ("complement", False)):
                if nom in meta["verdicts"]:
                    meta["verdicts"][nom] = verdict(
                        [p for p in releve_json["pages"] if (p["url"] in perimetre_urls) is dedans])
        texte = markdown(releve_json["pages"], releve_json["meta"], releve_json["meta"].get("base", base))
        v = verdict(releve_json["pages"])
        emettre("VERDICT|%s|%s" % (v["etat"], v["texte"]))
        if args.markdown:
            with open(args.markdown, "wb") as f:
                f.write(texte.encode("utf-8"))
        else:
            sys.stdout.write(texte)
        return 2 if v["etat"] == "INCOMPLET" else 0
    if args.passes < 1:
        emettre("ECHEC|--passes attend 1 ou plus")
        return 1
    if args.largeur < 200:
        emettre("ECHEC|--largeur attend 200 pixels ou plus")
        return 1
    # Une route qui ne commence pas par '/' n'est pas une route. Sous Git Bash, un
    # argument qui commence par '/' est transforme en chemin Windows AVANT
    # d'arriver ici (`C:/Program Files/Git/Sophismes/pk/175`), et le releve
    # visiterait alors des adresses qui n'existent pas : 16 pages en echec sur 64,
    # en 400 ou en `ERR_NAME_NOT_RESOLVED` (mesure du 2027-01-01, W2-124).
    # Le refus nomme la route et precede toute visite.
    for r in (args.routes or ()):
        if not r.startswith("/"):
            emettre("ECHEC|route invalide|%s|une route commence par '/' : sous Git Bash, "
                    "un argument qui commence par '/' devient un chemin Windows" % sans_risque(r))
            return 1

    essai = None
    if args.politique_essai:
        with open(args.politique_essai, "rb") as f:
            essai = f.read().decode("utf-8").strip()
        if not essai or "\n" in essai or not directives_politique(essai):
            emettre("ECHEC|--politique-essai attend UNE ligne portant au moins une directive")
            return 1

    emettre("DEBUT|%s|base=%s|largeur=%d px" % (
        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), base, args.largeur))
    if essai:
        emettre("ESSAI|politique candidate, navigateur seul|%s" % sans_risque(essai))
    urls, complement, source, demandees = urls_du_perimetre(base, args.langs, args.routes, args.articles)
    for lang, provenance in sorted(source.items()):
        emettre("ARTICLE|%s|%s" % (lang, sans_risque(provenance)))
    emettre("PERIMETRE|%d URL distinctes (%d demandees)|%d hors perimetre de P23-66" % (
        len(urls), demandees, len(complement)))
    pages, meta = releve(urls + complement, passes=args.passes, settle_ms=args.settle_ms,
                         essai=essai, base=base, largeur=args.largeur)
    v = verdict(pages or [])
    volets = {}
    if pages:
        complement_pages = [p for p in pages if p["url"] in set(complement)]
        pages_perimetre = [p for p in pages if p["url"] not in set(complement)]
        v_perimetre = verdict(pages_perimetre)
        volets["perimetre"] = v_perimetre
        emettre("VERDICT|perimetre P23-66|%s|%s" % (v_perimetre["etat"], v_perimetre["texte"]))
        if complement_pages:
            vc = verdict(complement_pages)
            volets["complement"] = vc
            emettre("VERDICT|complement articles|%s|%s" % (vc["etat"], vc["texte"]))
            tableau = agregere(complement_pages)
            for l in sorted(tableau, key=lambda l: (l["page"], l["directive"] or "")):
                emettre("VIOLATION|complement|%s|%s|%s|%s|%s" % (sans_risque(l["page"]), l["mode"], l["nature"],
                                                                 l["directive"] or "(sans directive)",
                                                                 l["origine"] or ORIGINE_SANS_RESSOURCE.get(l["nature"], "")))
    else:
        emettre("VERDICT|AUCUN RELEVE|le temoin de lecture n'a pas ete vu entier -- rien n'est conclu")
    if v["motifs_inconnus"] and pages:
        for p in pages:
            for x in p["violations"]:
                if x["motif_inconnu"]:
                    emettre("ECHEC|motif non reconnu|%s|%s" % (sans_risque(p["url"]), sans_risque(x["texte"][:300])))
    if args.json and pages is not None:
        meta.update({"date_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "base": base,
                     "passes": list(range(1, args.passes + 1)), "settle_ms": args.settle_ms,
                     "perimetre": {"url_n": len(urls), "complement_n": len(complement),
                                   "source": "tools/131-p23-66-origines-csp.py",
                                   "articles": source},
                     "politique_essai": essai, "verdict": v, "verdicts": volets})
        brut = json.dumps({"meta": meta, "pages": pages}, ensure_ascii=False, indent=1).encode("utf-8")
        with open(args.json, "wb") as f:
            f.write(brut)
        emettre("JSON|%s|%d octets" % (args.json, len(brut)))
        if args.markdown:
            texte = markdown(pages, meta, base)
            with open(args.markdown, "wb") as f:
                f.write(texte.encode("utf-8"))
            emettre("MARKDOWN|%s" % args.markdown)
    if pages is None:
        return 3
    code = 0 if v["etat"] != "INCOMPLET" else 2
    emettre("FIN|%s|code=%d" % (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), code))
    return code


if __name__ == "__main__":
    sys.exit(main())
