#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""#2173 (W2-42 / W2-44) -- contrat de la redirection HTTP -> HTTPS du gabarit `web.config.example`.

    python -I tools/test_2173-w244-https-rewrite.py        # contrat complet + batterie de mutants
    python -I tools/test_2173-w244-https-rewrite.py -v     # chaque regle et chaque mutant nommes

Ce que le contrat eprouve, et sur quoi il porte
-----------------------------------------------
`DNNPlatform/web.config.example` est le seul porteur versionne de la configuration IIS du site
(#972 / #1049 : `DNNPlatform/web.config` n'est jamais suivi). La regle qui envoie `http://` vers
`https://` y est donc lue comme une DONNEE : XML parse, attributs et motifs lus, puis EVALUES par
un petit modele des semantiques publiees du module URL Rewrite (conditions regroupees par
`MatchAll`, `{HTTPS}`, `{HTTP_HOST}`, `{REQUEST_URI}`, capture `(.*)` -> `{R:1}`, `{HTTP_HOST}`
dans l'action, `appendQueryString`). Le modele suit la regle telle qu'elle est ecrite, jamais ce
qu'IIS fera.

Pourquoi la regle est bornee a trois hotes (mesure du 04/12/2026)
----------------------------------------------------------------
Lié au site `Argumentum` sur le port 80 seul : `constituons.fr` et `democratie.biz` (aucune
liaison 443) -- rediriges vers https, ils tomberaient sur une connexion refusee, alors que
`http://constituons.fr/` repond 200 aujourd'hui. `argumentum.fr` et `www.argumentum.fr` ont une
liaison 443 et repondent deja 301 vers `https://www.argumentum.games/` : ils ne servent rien en
clair. Une liaison 443 ne suffit donc pas : le critere est (a) une liaison 443 mesuree ET (b) un
contenu servi en clair aujourd'hui. Les vecteurs v12 a v17 ENCODENT ces mesures ; ils ne les
refont pas (le contrat est hors ligne).

Ce que le contrat NE prouve PAS : que le module URL Rewrite est installe sur un serveur donne
(sans lui, la section `<rewrite>` fait refuser le fichier entier par IIS, erreur 500.19), ni
qu'une reponse servie obeit a la regle. Le premier point se mesure sur la machine cible avant
toute pose ; le second par les sondes http/https du jour J (W2-42 etape 3).

Pourquoi chaque regle a un mutant
---------------------------------
Un contrat de configuration qui ne rougit jamais ne mesure rien. Chaque regle porte donc un
mutant qui l'aveugle, et chaque mutant doit etre vu par la forme **et** par la semantique quand
la semantique peut le voir : sans l'exemption ACME, le renouvellement de certificat casse ; une
action restee en `http://` fait boucler le navigateur ; `appendQueryString="false"` fait perdre
le jeton d'un lien `LinkClick.aspx?fileticket=...` ; un motif non ancre exempte un chemin
regardant ; `{HTTPS}` compare a `^ON$` rend la regle inerte ; sans la borne d'hote, un domaine
lie au seul port 80 est renvoye vers un port ferme ; etc. Les mutants sont construits en memoire
sur l'arbre reel, jamais sur le fichier : le depot n'est pas modifie. Le temoin (arbre reel,
aucune mutation) doit rester vert -- sans lui, un contrat toujours rouge passerait pour un
contrat qui voit tout.

Condition d'execution : std-lib, offline, aucun artefact, aucun reseau. Un seul appel externe :
`git ls-files`, pour l'invariant #1049. Si git manque, le test ECHOUE au lieu de se sauter (meme
choix que tools/test_dataset-byte-contract.py, dont deux cas lisent `git check-attr`).

Code de sortie : 0 contrat vert, 1 au moins une regle rouge.
"""
import copy
import functools
import pathlib
import re
import subprocess
import unittest
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
EXAMPLE_REL = "DNNPlatform/web.config.example"
LIVE_REL = "DNNPlatform/web.config"
EXAMPLE = ROOT / EXAMPLE_REL

ACME = "/.well-known/acme-challenge/"  # chemin HTTP-01 de win-acme, doit rester joignable en clair
RULE_NAME = "HTTP to HTTPS"
HOSTS = r"^(?:www\.)?argumentum\.games$|^argumentum\.myia\.org$"

# (id, schema, hote, URI demandee, attendu) -- "pass" : aucune redirection ; sinon adresse et code.
VECTORS = (
    ("v01 page http", "http", "www.argumentum.games", "/privacy",
     ("redirect", 301, "https://www.argumentum.games/privacy")),
    ("v02 fichier statique html http", "http", "www.argumentum.games", "/fallacies/fallacies.html",
     ("redirect", 301, "https://www.argumentum.games/fallacies/fallacies.html")),
    ("v03 ontologie http", "http", "www.argumentum.games", "/argumentum_fallacies.owl",
     ("redirect", 301, "https://www.argumentum.games/argumentum_fallacies.owl")),
    ("v04 racine http", "http", "www.argumentum.games", "/",
     ("redirect", 301, "https://www.argumentum.games/")),
    ("v05 requete conservee", "http", "www.argumentum.games",
     "/LinkClick.aspx?fileticket=abc%3D&portalid=0",
     ("redirect", 301, "https://www.argumentum.games/LinkClick.aspx?fileticket=abc%3D&portalid=0")),
    ("v06 defi ACME http", "http", "www.argumentum.games", ACME + "AbC123_-x", "pass"),
    ("v07 defi ACME http avec requete", "http", "www.argumentum.games", ACME + "tok?x=1", "pass"),
    ("v08 page https", "https", "www.argumentum.games", "/privacy", "pass"),
    ("v09 defi ACME https", "https", "www.argumentum.games", ACME + "tok", "pass"),
    ("v10 regardant sous un dossier", "http", "www.argumentum.games", "/files" + ACME + "x",
     ("redirect", 301, "https://www.argumentum.games/files" + ACME + "x")),
    ("v11 prefixe adjacent", "http", "www.argumentum.games", "/.well-known/acme-challengeX/tok",
     ("redirect", 301, "https://www.argumentum.games/.well-known/acme-challengeX/tok")),
    ("v12 hote lie au port 80 seul", "http", "constituons.fr", "/", "pass"),
    ("v13 hote deja redirige par DNN", "http", "www.argumentum.fr", "/", "pass"),
    ("v14 casse de l'hote", "http", "WWW.Argumentum.Games", "/x",
     ("redirect", 301, "https://WWW.Argumentum.Games/x")),
    ("v15 ontologie sur l'apex", "http", "argumentum.games", "/argumentum_fallacies.owl",
     ("redirect", 301, "https://argumentum.games/argumentum_fallacies.owl")),
    ("v16 vestige servi en clair", "http", "argumentum.myia.org", "/fallacies/fallacies.html",
     ("redirect", 301, "https://argumentum.myia.org/fallacies/fallacies.html")),
    ("v17 hote sans contenu en clair", "http", "myia.org", "/", "pass"),
)

STATUS = {"Permanent": 301, "Found": 302, "SeeOther": 303, "Temporary": 307}
MODEL_INPUTS = ("{HTTPS}", "{HTTP_HOST}", "{REQUEST_URI}")


@functools.lru_cache(maxsize=None)
def _tracked(rel):
    """Les chemins suivis par git sous `rel` ; fige pendant le run (les mutants le relisent)."""
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--", rel],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError("git ls-files a echoue (code %d) : l'invariant ne peut pas etre mesure"
                           % out.returncode)
    return out.stdout.split()


def shape(tree):
    """Contrat de forme (R1-R5) : ce que le gabarit DOIT porter, attribut par attribut."""
    out = []

    def fail(code, text):
        out.append((code, text))

    # R1 -- le porteur : le gabarit est suivi, le fichier vivant ne l'est jamais (#1049).
    if not EXAMPLE.is_file():
        fail("R1", "%s est absent" % EXAMPLE_REL)
        return out
    try:
        if EXAMPLE_REL not in _tracked(EXAMPLE_REL):
            fail("R1", "%s n'est pas suivi par git" % EXAMPLE_REL)
        if LIVE_REL in _tracked(LIVE_REL):
            fail("R1", "%s est SUIVI : le fichier vivant est dans le depot (mine #1049)" % LIVE_REL)
    except RuntimeError as exc:
        fail("R1", str(exc))

    # R2 -- une seule section, une seule regle.
    servers = tree.findall("system.webServer")
    if len(servers) != 1:
        fail("R2", "attendu 1 <system.webServer>, trouve %d" % len(servers))
        return out
    rewrites = list(tree.iter("rewrite"))
    if len(rewrites) != 1:
        fail("R2", "attendu 1 <rewrite>, trouve %d" % len(rewrites))
        return out
    rulez = rewrites[0].findall("rules/rule")
    if len(rulez) != 1:
        fail("R2", "attendu 1 <rule>, trouve %d" % len(rulez))
        return out
    rule = rulez[0]

    # R3 -- l'allumette : tout capturer, et ne pas enchainer sur une regle suivante.
    if rule.get("name") != RULE_NAME:
        fail("R3", "nom de regle attendu %r, lu %r" % (RULE_NAME, rule.get("name")))
    if rule.get("stopProcessing") != "true":
        fail("R3", "stopProcessing attendu 'true', lu %r" % rule.get("stopProcessing"))
    match = rule.find("match")
    if match is None:
        fail("R3", "<match> absent")
    else:
        if match.get("url") != "(.*)":
            fail("R3", "match url attendu '(.*)', lu %r" % match.get("url"))
        if (match.get("negate") or "false").lower() == "true":
            fail("R3", "match url ne doit pas etre inverse (negate)")

    # R4 -- l'action : 301 vers https sur le meme hote, requete conservee.
    action = rule.find("action")
    if action is None:
        fail("R4", "<action> absente")
    else:
        if action.get("type") != "Redirect":
            fail("R4", "action type attendu 'Redirect', lu %r" % action.get("type"))
        if action.get("redirectType") != "Permanent":
            fail("R4", "redirectType attendu 'Permanent', lu %r" % action.get("redirectType"))
        if action.get("url") != "https://{HTTP_HOST}/{R:1}":
            fail("R4", "url d'action attendue 'https://{HTTP_HOST}/{R:1}', lue %r"
                 % action.get("url"))
        if action.get("appendQueryString") != "true":
            fail("R4", "appendQueryString doit etre ecrit 'true' (jamais laisse au defaut), lu %r"
                 % action.get("appendQueryString"))

    # R5 -- les trois conditions, ETees : HTTPS eteint, hote servi en clair, chemin non-ACME.
    conds_el = rule.find("conditions")
    if conds_el is None:
        fail("R5", "<conditions> absente")
        return out
    if conds_el.get("logicalGrouping") != "MatchAll":
        fail("R5", "logicalGrouping attendu 'MatchAll', lu %r"
             % conds_el.get("logicalGrouping"))
    adds = conds_el.findall("add")
    by_input = {}
    for add in adds:
        by_input.setdefault(add.get("input"), []).append(add)
    if sorted(by_input) != sorted(MODEL_INPUTS):
        fail("R5", "conditions attendues sur %s, lues sur %s"
             % (sorted(MODEL_INPUTS), sorted(by_input)))
        return out
    for value in by_input.values():
        if len(value) != 1:
            fail("R5", "une seule condition par variable attendue, %d trouvees" % len(value))
    https = by_input.get("{HTTPS}", [None])[0]
    if https is not None:
        if https.get("pattern") != "^OFF$":
            fail("R5", "motif {HTTPS} attendu '^OFF$', lu %r" % https.get("pattern"))
        if (https.get("negate") or "false").lower() == "true":
            fail("R5", "la condition {HTTPS} ne doit pas etre inversee")
    host = by_input.get("{HTTP_HOST}", [None])[0]
    if host is not None:
        if host.get("pattern") != HOSTS:
            fail("R5", "motif {HTTP_HOST} attendu %r, lu %r" % (HOSTS, host.get("pattern")))
        if host.get("ignoreCase") != "true":
            fail("R5", "la condition {HTTP_HOST} doit porter ignoreCase='true' ecrit "
                 "(jamais laisse au defaut), lu %r" % host.get("ignoreCase"))
        if (host.get("negate") or "false").lower() == "true":
            fail("R5", "la condition {HTTP_HOST} ne doit pas etre inversee")
    acme = by_input.get("{REQUEST_URI}", [None])[0]
    if acme is not None:
        if acme.get("pattern") != r"^/\.well-known/acme-challenge/":
            fail("R5", "motif ACME attendu '^/\\.well-known/acme-challenge/', lu %r"
                 % acme.get("pattern"))
        if (acme.get("negate") or "false").lower() != "true":
            fail("R5", "la condition ACME doit etre inversee (negate='true'), lu %r"
                 % acme.get("negate"))
    return out


def model(tree):
    """Modele de la regle telle qu'ecrite ; leve ValueError si elle n'est pas modelisable."""
    rule = tree.find("system.webServer/rewrite/rules/rule")
    if rule is None:
        raise ValueError("aucune regle a modeliser")
    match = rule.find("match")
    action = rule.find("action")
    conds_el = rule.find("conditions")
    if match is None or action is None or conds_el is None:
        raise ValueError("regle incomplete (match, action ou conditions manquant)")
    conds = []
    for add in conds_el.findall("add"):
        value = add.get("input")
        if value not in MODEL_INPUTS:
            raise ValueError("variable non modelisee : %r" % value)
        flags = re.I if (add.get("ignoreCase") or "true").lower() == "true" else 0
        conds.append((value, re.compile(add.get("pattern") or "", flags),
                      (add.get("negate") or "false").lower() == "true"))
    return {
        "match": re.compile(match.get("url") or ""),
        "grouping": conds_el.get("logicalGrouping") or "MatchAll",
        "conds": conds,
        "type": action.get("type"),
        "status": STATUS.get(action.get("redirectType"), action.get("redirectType")),
        "url": action.get("url") or "",
        "keep_query": (action.get("appendQueryString") or "true").lower() == "true",
    }


def decide(mdl, scheme, host, uri):
    """Ce que la regle fait d'une requete : ('pass',) ou ('redirect', code, adresse)."""
    path, _, query = uri.partition("?")
    relative = path[1:] if path.startswith("/") else path
    found = mdl["match"].search(relative)
    if found is None:
        return ("pass",)
    values = {"{HTTPS}": "ON" if scheme == "https" else "OFF",
              "{HTTP_HOST}": host, "{REQUEST_URI}": uri}
    seen = [bool(rx.search(values[var])) != negate for var, rx, negate in mdl["conds"]]
    hit = all(seen) if mdl["grouping"] == "MatchAll" else any(seen)
    if not hit:
        return ("pass",)
    capture = found.group(1) if found.groups() else found.group(0)
    target = mdl["url"].replace("{HTTP_HOST}", host).replace("{R:1}", capture)
    if mdl["keep_query"] and query and "?" not in target:
        target = target + "?" + query
    return ("redirect", mdl["status"], target)


def semantics(tree):
    """Contrat de semantique (R6) : la regle rend, requete par requete, ce qu'elle declare."""
    try:
        mdl = model(tree)
    except ValueError as exc:
        return [("R6", "regle non modelisable : %s" % exc)]
    out = []
    for name, scheme, host, uri, expected in VECTORS:
        got = decide(mdl, scheme, host, uri)
        want = ("pass",) if expected == "pass" else tuple(expected)
        if got != want:
            out.append(("R6", "%s (%s %s // %s) : attendu %r, obtenu %r"
                        % (name, scheme.upper(), host, uri, want, got)))
    return out


def audit(tree):
    return shape(tree) + semantics(tree)


# ---------------------------------------------------------------------------------------------
# Mutants : chacun aveugle une regle, et doit etre vu par la semantique quand elle peut le voir.
# ---------------------------------------------------------------------------------------------

def _rule(tree):
    return tree.find("system.webServer/rewrite/rules/rule")


def _cond(tree, var):
    for add in _rule(tree).find("conditions").findall("add"):
        if add.get("input") == var:
            return add
    raise AssertionError("condition %s absente de l'arbre de depart" % var)


def m01_exemption_supprimee(tree):
    _rule(tree).find("conditions").remove(_cond(tree, "{REQUEST_URI}"))


def m02_exemption_inversee(tree):
    _cond(tree, "{REQUEST_URI}").set("negate", "false")


def m03_cible_non_ancree(tree):
    _cond(tree, "{REQUEST_URI}").set("pattern", "acme-challenge/")


def m04_motif_acme_ferme(tree):
    _cond(tree, "{REQUEST_URI}").set("pattern", r"^/\.well-known/acme-challenge$")


def m05_condition_https_supprimee(tree):
    _rule(tree).find("conditions").remove(_cond(tree, "{HTTPS}"))


def m06_condition_https_inversee(tree):
    _cond(tree, "{HTTPS}").set("pattern", "^ON$")


def m07_conditions_ouees(tree):
    _rule(tree).find("conditions").set("logicalGrouping", "MatchAny")


def m08_redirection_temporaire(tree):
    _rule(tree).find("action").set("redirectType", "Found")


def m09_cible_restee_http(tree):
    _rule(tree).find("action").set("url", "http://{HTTP_HOST}/{R:1}")


def m10_requete_perdue(tree):
    _rule(tree).find("action").set("appendQueryString", "false")


def m11_allumette_retiree(tree):
    _rule(tree).set("stopProcessing", "false")


def m12_regle_dupliquee(tree):
    rules = tree.find("system.webServer/rewrite/rules")
    rules.append(copy.deepcopy(_rule(tree)))


def m13_borne_hote_supprimee(tree):
    _rule(tree).find("conditions").remove(_cond(tree, "{HTTP_HOST}"))


def m14_borne_hote_sans_apex(tree):
    _cond(tree, "{HTTP_HOST}").set("pattern", r"^www\.argumentum\.games$")


# (id, mutateur, codes de forme attendus, la semantique doit-elle le voir ?)
MUTANTS = (
    ("M01 exemption ACME supprimee", m01_exemption_supprimee, {"R5"}, True),
    ("M02 exemption ACME inversee", m02_exemption_inversee, {"R5"}, True),
    ("M03 cible ACME non ancree", m03_cible_non_ancree, {"R5"}, True),
    ("M04 motif ACME ferme sans slash", m04_motif_acme_ferme, {"R5"}, True),
    ("M05 condition {HTTPS} supprimee", m05_condition_https_supprimee, {"R5"}, True),
    ("M06 {HTTPS} compare a ^ON$", m06_condition_https_inversee, {"R5"}, True),
    ("M07 conditions regroupees en OU", m07_conditions_ouees, {"R5"}, True),
    ("M08 redirection 302 au lieu de 301", m08_redirection_temporaire, {"R4"}, True),
    ("M09 cible restee en http", m09_cible_restee_http, {"R4"}, True),
    ("M10 requete non conservee", m10_requete_perdue, {"R4"}, True),
    ("M11 allumette non bloquante", m11_allumette_retiree, {"R3"}, False),
    ("M12 regle dupliquee", m12_regle_dupliquee, {"R2"}, False),
    ("M13 borne d'hote supprimee", m13_borne_hote_supprimee, {"R5"}, True),
    ("M14 borne d'hote sans l'apex", m14_borne_hote_sans_apex, {"R5"}, True),
)


def parse_real():
    return ET.fromstring(EXAMPLE.read_bytes())


def parse_mutant(mutator):
    tree = parse_real()
    mutator(tree)
    return tree


class Contract(unittest.TestCase):
    def test_le_gabarit_est_un_XML_bien_forme(self):
        # Un `--` dans un commentaire XML, un attribut non echappe : IIS refuse le fichier
        # ENTIER (500.19). Le defaut s'est deja produit une fois sur ce gabarit (04/12/2026).
        try:
            ET.fromstring(EXAMPLE.read_bytes())
        except ET.ParseError as exc:
            self.fail("%s n'est pas un XML bien forme : %s" % (EXAMPLE_REL, exc))

    def test_temoin_le_gabarit_reel_est_vert(self):
        self.assertEqual(audit(parse_real()), [],
                         "le gabarit reel doit passer toutes les regles")

    def test_R1_R5_forme_du_gabarit(self):
        codes = {code for code, _ in shape(parse_real())}
        self.assertEqual(codes, set())

    def test_R6_vecteurs_du_gabarit(self):
        self.assertEqual(semantics(parse_real()), [])

    def test_mutants_tous_vus(self):
        for name, mutator, codes, seen_by_semantics in MUTANTS:
            with self.subTest(mutant=name):
                tree = parse_mutant(mutator)
                got_shape = {code for code, _ in shape(tree)}
                missing = codes - got_shape
                self.assertFalse(missing, "%s : la forme ne voit pas %s (vu : %s)"
                                 % (name, sorted(missing), sorted(got_shape)))
                got_sem = semantics(tree)
                if seen_by_semantics:
                    self.assertTrue(got_sem, "%s : la semantique ne voit rien" % name)
                else:
                    self.assertEqual(got_sem, [],
                                     "%s : la semantique n'a rien a voir ici, or : %r"
                                     % (name, got_sem))
                self.assertNotEqual(audit(tree), [], "%s : le contrat reste vert" % name)


if __name__ == "__main__":
    unittest.main()
