#!/usr/bin/env python3
"""Banc hors ligne de tools/2634-w278-liens-owl.py (W2-78, #2634) -- bibliotheque standard seule.

Pas de reseau hors machine : les lectures de pages et de fichiers passent par une table stricte (une URL
non prevue fait echouer la verification), git par un faux ; la seule prise reelle est un serveur HTTP sur
127.0.0.1, ouvert par le banc pour voir qu une redirection n est PAS suivie.

Chaque verification est jouee sur l instrument tel quel (doit etre VERT), puis sur une version mutee de
la ligne qu elle regarde (doit etre ROUGE) : un mutant qui survit accuse le banc, pas l outil. Un mutant
n est credite tue que par une verification verte sur l outil sain -- tuer une verification rouge ne prouve
rien.

    python -I tools/test_2634-w278-liens-owl.py [--simuler-posix]

Un mutant que l hote ne peut pas distinguer (newline=None la ou os.linesep vaut "\n") est declare NON DISTINGUABLE
sur une ligne INFO : il n est ni compte ni credite tue. --simuler-posix exerce cette branche sur un hote Windows ;
ce n est pas une mesure d un hote POSIX.
"""
import contextlib
import csv
import hashlib
import http.server
import io
import json
import os
import socketserver
import sys
import tempfile
import threading
import time
import types
import urllib.parse
import urllib.request

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "2634-w278-liens-owl.py")
BASE = "https://www.argumentum.games"
B = "https://github.com/ArgumentumGames/argumentum/blob/6da19683/docs/ontology/argumentum.owl"
P = "https://argumentumgames.github.io/docs/ontology/argumentum_virtues.owl"
MENU = ('<nav class="menu"><ul><li><a href="http://argumentum.games/argumentum_fallacies.owl">'
        'Ontologie fallacieuse</a></li></ul></nav>')
LANGS8 = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")

with open(OUTIL, encoding="utf-8") as f:
    SRC = f.read()

MUT = {}       # nom -> (aiguille, remplacement, nombre d occurrences attendu)
LIAISON = {}   # nom de la verification -> [mutants qu elle doit tuer]


def mutant(nom, aiguille, remplacement, n=1):
    assert SRC.count(aiguille) == n, (nom, SRC.count(aiguille), aiguille)
    MUT[nom] = (aiguille, remplacement, n)


def instrument(src=SRC):
    m = types.ModuleType("w278")
    m.__file__ = OUTIL
    exec(compile(src, OUTIL, "exec"), m.__dict__)
    return m


def faux_lire(table):
    """Lecteur hors reseau : table stricte. Un corps texte est envoye en octets, comme un vrai GET."""
    def lire(url, borne=60):
        statut, corps = table[url]
        return {"url": url, "statut": statut, "type": "text/html" if statut == 200 else None}, corps.encode("utf-8")
    return lire


def args(**kw):
    return types.SimpleNamespace(**kw)


# ---------------------------------------------------------------- cible et canal
def c_cible(m):
    admis = [BASE + "/argumentum_fallacies.owl", "http://argumentum.games/argumentum_fallacies.owl",
             B, P, "https://h/a.owl#Fraud", "https://h/a.owl?x=1", "https://h/a.owl?x=/b.owl",
             "argumentum_virtues.owl", "/d/ONTO.OWL"]
    refuses = ["https://h/a.owlx", "https://h/a.owl.html", "https://h/x.html?f=a.owl", "https://h/a.owl.bak",
               "https://h/owl/", "https://h/a.ow", "https://h/owl", "https://h/x.php/ow", "https://h/a.owl/"]
    for u in admis:
        assert m.est_fichier_owl(u), "devrait designer un fichier .owl : " + u
    for u in refuses:
        assert not m.est_fichier_owl(u), "ne devrait pas designer un fichier .owl : " + u


def c_forme(m):
    attendu = {BASE + "/argumentum_fallacies.owl": "site", "http://argumentum.games/x.owl": "site",
               P: "pages", B: "github-blob",
               "https://raw.githubusercontent.com/ArgumentumGames/argumentum/master/docs/ontology/argumentum.owl": "github-raw",
               "https://github.com/ArgumentumGames/argumentum": "autre",
               "https://github.com/ArgumentumGames/argumentum/tree/master/docs/ontology": "autre",
               "https://h/x?u=https://github.com/x/y/blob/z.owl": "autre",
               "https://exemple.org/a.owl": "autre"}
    for u, f in attendu.items():
        assert m.forme(u) == f, "%s : %s au lieu de %s" % (u, m.forme(u), f)
    for u, f in ((B, "github-blob"), ("/argumentum_fallacies.owl", "relative"), ("docs/ontology/x.owl", "relative"),
                 ("argumentum_fallacies.owl", "nom-seul")):
        assert m.forme_cible(u) == f, "%s : %s au lieu de %s" % (u, m.forme_cible(u), f)


# ---------------------------------------------------------------- lecture d une page
def c_releve(m):
    html = ('<!DOCTYPE html><html><head><title>T &eacute;</title></head><body>'
            '<nav class="dnn_menu"><ul><li class="x"><a href="http://argumentum.games/argumentum_fallacies.owl">'
            'Ontologie<br>fallacieuse</a></li></ul></nav>'
            '<div class="c"><p><em><a href="/argumentum_virtues.owl">Les <b>vertus</b>&nbsp;de l&#39;argumentation</a></em></p>'
            '<ul><li><a href="' + B + '">sur GitHub</a></li>'
            '<li><img src="/p.png"><a href="a.OWL">relatif</a></li>'
            '<li><a href="/x.owl">avant<b>milieu</b>apres</a></li>'
            '<li><a href="b.owlx">pas un fichier owl</a></li>'
            '<li><a href="c.owl#x">fragment</a></li>'
            '<li><a href="/actus/details/un-article/">article un</a></li>'
            '<li><a href="/actus/details/deux">article deux</a></li>'
            '<li><a href="https://ailleurs.example/actus/details/trois/">ailleurs</a></li>'
            '<li><a href="/actus?page=2">page 2</a><a href="?page=3">page 3</a>'
            '<a href="/actus?page=1">page 1</a><a href="/en/actus?page=2">autre liste</a></li>'
            '<li><a name="ancre">sans href</a></li><li><a href="">vide</a></li>'
            '</ul></div><!-- <a href="dans-commentaire.owl">commentaire</a> -->'
            '<script>var s = \'<a href="dans-script.owl">script</a>\';</script></body></html>')
    r = m.relever(html, BASE + "/actus")
    liens = [(l["cible"], l["texte"], l["contexte"]) for l in r["liens"]]
    assert liens == [
        ("http://argumentum.games/argumentum_fallacies.owl", "Ontologie fallacieuse", "body / nav / ul / li"),
        (BASE + "/argumentum_virtues.owl", "Les vertus de l'argumentation", "body / div / p / em"),
        (B, "sur GitHub", "body / div / ul / li"),
        (BASE + "/a.OWL", "relatif", "body / div / ul / li"),
        (BASE + "/x.owl", "avant milieu apres", "body / div / ul / li"),
        (BASE + "/c.owl#x", "fragment", "body / div / ul / li"),
    ], str(liens)
    assert r["nb_ancres"] == 14, r["nb_ancres"]
    assert r["titre"] == "T é", repr(r["titre"])
    # Une page suivante : la meme liste, un numero de page autre que la premiere ; pas une autre liste.
    assert r["pagination"] == [BASE + "/actus?page=2", BASE + "/actus?page=3"], r["pagination"]
    # La lecture d une page note tout ce qu elle declare ; le recensement (mode pages) ne suit que le meme hote.
    assert r["details"] == ["https://ailleurs.example/actus/details/trois", BASE + "/actus/details/deux",
                            BASE + "/actus/details/un-article"], r["details"]


# ---------------------------------------------------------------- recensement des pages, hors reseau
# Les listes declarent leurs articles, une page suivante (?page=N), une vue de connexion de la meme page
# d article (?ctl=login) et une page hors hote ; chaque article est ensuite lu sous l autre prefixe de langue.
# La table porte la casse que le site ecrit (mesure du 18/12 19:53Z) : /actus/details/<cle> dans la liste
# francaise, /en/Actus/... (majuscule) dans la liste anglaise. Une page n est lue qu une fois : la forme en
# minuscules que le recensement ecrit pour une cle deja lue sous l orthographe de sa liste n en fait pas deux.
ACTUS = MENU + '<a href="/actus">actus</a>'
TABLE = {
    BASE + "/": (200, ACTUS),
    BASE + "/actus": (200, MENU + '<a href="/actus/details/un/">un</a><a href="/actus/details/deux">deux</a>'
                      '<a href="/actus/details/un#commentaires">un, commentaires</a>'
                      '<a href="/actus/details/un?ctl=login">connexion</a>'
                      '<a href="https://ailleurs.example/actus/details/trois/">trois</a>'
                      '<a href="?page=1">1</a><a href="?page=2">2</a>'),
    BASE + "/actus?page=2": (200, MENU + '<a href="/actus/details/trois">trois</a>'),
    BASE + "/actus/details/un": (200, MENU + '<a href="' + B + '">lire</a><a href="' + B + '#un-noeud">un noeud</a>'),
    BASE + "/actus/details/deux": (404, ""),
    BASE + "/actus/details/trois": (200, MENU + '<a href="/c.owl">local</a>'),
    BASE + "/en": (200, MENU + '<a href="/en/Actus">actus</a>'),
    BASE + "/en/actus": (200, MENU + '<a href="/en/Actus/details/un">un</a><a href="/en/Actus?page=1">1</a>'
                        '<a href="/en/Actus?page=2">2</a>'),
    BASE + "/en/Actus?page=2": (200, MENU + '<a href="/en/Actus/details/trois">trois</a>'),
    BASE + "/en/Actus/details/un": (200, "<title>Lire un</title>" + MENU + '<a href="' + P + '">lire</a>'),
    BASE + "/en/Actus/details/trois": (404, ""),
    BASE + "/en/actus/details/deux": (200, MENU + '<a href="' + P + '">lire</a>'),
}


def c_decouverte(m):
    m.LANGS = ("fr", "en")
    m.lire = faux_lire(TABLE)
    sommeil = []
    m.time = types.SimpleNamespace(sleep=sommeil.append, strftime=time.strftime, gmtime=time.gmtime)
    with tempfile.TemporaryDirectory(prefix="w278-banc-") as d:
        sortie = os.path.join(d, "pages.json")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m.mode_pages(args(base=BASE, pause=0.05, out=sortie))
        with open(sortie, "rb") as f:
            brut = f.read()
    assert b"\r\n" not in brut, "fins de ligne CRLF dans la sortie JSON"
    doc = json.loads(brut.decode("utf-8"))
    pages = doc["pages"]
    # Les quatre premieres pages sont lues dans l ordre des langues ; ensuite ce que chaque page amene,
    # une fois chacune : les articles declares sur le meme hote (le fragment et la requete ne comptent pas),
    # dans l ordre du releve, les pages suivantes des listes, puis la meme cle sous l autre prefixe. Ce que
    # la liste anglaise declare en majuscules (/en/Actus/...) est suivi comme celui de la liste francaise.
    # La page declaree hors hote et la vue de connexion ne sont pas lues.
    attendues = [BASE + p for p in ("/", "/actus", "/en", "/en/actus", "/actus/details/deux", "/actus/details/un",
                                    "/actus?page=2", "/en/Actus/details/un", "/en/Actus?page=2",
                                    "/en/actus/details/deux", "/actus/details/trois", "/en/Actus/details/trois")]
    assert [p["url"] for p in pages] == attendues, str([p["url"] for p in pages])
    assert [p["origine"] for p in pages] == [
        "accueil", "liste", "accueil", "liste", "article declare", "article declare", "liste, page suivante",
        "article declare", "liste, page suivante", "meme cle, autre langue", "article declare", "article declare"], str([p["origine"] for p in pages])
    assert sum(len(p["liens"]) for p in pages) == 15, str([len(p["liens"]) for p in pages])
    par_url = {p["url"]: p for p in pages}
    # Ce que la liste francaise declare : ni le fragment ni la requete ne font une page a part ; la page hors
    # hote est notee, pas lue.
    assert par_url[BASE + "/actus"]["details"] == [
        "https://ailleurs.example/actus/details/trois", BASE + "/actus/details/deux", BASE + "/actus/details/un"], str(par_url[BASE + "/actus"]["details"])
    un = par_url[BASE + "/actus/details/un"]
    assert [l["cible"] for l in un["liens"]] == ["http://argumentum.games/argumentum_fallacies.owl", B, B + "#un-noeud"]
    assert un["titre"] is None and par_url[BASE + "/en/Actus/details/un"]["titre"] == "Lire un", "titre"
    assert par_url[BASE + "/actus/details/trois"]["liens"][1]["cible"] == BASE + "/c.owl"
    perdue = par_url[BASE + "/actus/details/deux"]
    assert perdue["statut"] == 404 and perdue["liens"] == [] and perdue["langue"] == "fr", str(perdue)
    # L article « un » existe en anglais sous une seule orthographe lue : celle que declare la liste ; la forme
    # en minuscules que le recensement ecrit pour la meme cle n est pas une seconde page.
    assert BASE + "/en/actus/details/un" not in par_url, "page lue sous deux orthographes"
    assert len({m.canon(p["url"]) for p in pages}) == len(pages), "une page lue deux fois"
    assert [p["langue"] for p in pages] == ["fr", "fr", "en", "en", "fr", "fr", "fr", "en", "en", "en", "fr", "en"], str([p["langue"] for p in pages])
    assert sommeil == [0.05] * 11, str(sommeil)
    out = buf.getvalue()
    for chaine in ("12 page(s) lue(s)", "fr=6 en=6",
                   "accueil=2 | article declare=5 | liste=2 | liste, page suivante=2 | meme cle, autre langue=1",
                   "4 cible(s) distincte(s)", "10 page(s) portant un lien sur 12", "liens par page portante : 1 a 3",
                   "fragments : #un-noeud", "2 page(s) autre que 200",
                   "AUTRE QUE 200 : " + BASE + "/actus/details/deux | 404",
                   "page : en | Lire un | /en/Actus/details/un"):
        assert chaine in out, "absent du resume : " + chaine + "\n" + out


# ---------------------------------------------------------------- casse des chemins (mesure du 18/12 19:53Z)
# Le site ecrit /en/Actus/details/<cle> (majuscule) dans ses sept listes non francaises, et la liste
# demandee /en/actus pointe sa page 2 par /en/Actus?page=2. Une lecture sensible a la casse y voit « aucune
# page d article declaree, pas de pagination » : premiere version de l outil, qui a publie une observation
# fausse avant ce banc.
def c_casse(m):
    html = (MENU + '<a href="/en/Actus/details/Un-Article/">un</a><a href="/en/actus/details/deux">deux</a>'
            '<a href="/EN/ACTUS/DETAILS/TROIS/">trois</a><a href="/en/Actus?page=2">2</a>'
            '<a href="/en/Actus?page=1">1</a><a href="/en/actus/Details/Quatre">quatre</a>')
    r = m.relever(html, BASE + "/en/actus")
    assert r["details"] == [BASE + "/EN/ACTUS/DETAILS/TROIS", BASE + "/en/Actus/details/Un-Article",
                            BASE + "/en/actus/Details/Quatre", BASE + "/en/actus/details/deux"], r["details"]
    assert r["pagination"] == [BASE + "/en/Actus?page=2"], r["pagination"]
    # L autre sens : une page de liste lue sous l orthographe du site et qui pointe la suivante.
    r = m.relever(MENU + '<a href="/en/Actus?page=3">3</a><a href="/en/actus?page=4">4</a>', BASE + "/en/Actus?page=2")
    assert r["pagination"] == [BASE + "/en/Actus?page=3", BASE + "/en/actus?page=4"], r["pagination"]
    for chemin, attendu in (("/en/Actus/details/Un-Article/", ("/en", "Un-Article")),
                            ("/actus/details/deux", ("", "deux")), ("/ACTUS/Details/Trois", ("", "Trois"))):
        g = m.RE_CLE.match(chemin)
        assert g and (g.group(1) or "", g.group(2)) == attendu, (chemin, g and g.groups())
    assert m.canon(BASE + "/en/Actus/details/un#x") == m.canon(BASE + "/en/actus/details/un"), "une page, deux orthographes"
    assert m.canon(BASE + "/en/Actus?page=2") != m.canon(BASE + "/en/Actus"), "la requete fait la page"


# ---------------------------------------------------------------- redirection, schemas
class Rebond(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/a":
            self.send_response(301)
            self.send_header("Location", "http://127.0.0.1:%d/b" % self.server.server_address[1])
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        corps = b"<html><body>page b</body></html>"
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *a):
        pass


class Serveur(http.server.HTTPServer):
    def server_bind(self):   # sans getfqdn (resolution inverse lente sur certains hotes)
        socketserver.TCPServer.server_bind(self)
        self.server_name = "127.0.0.1"
        self.server_port = self.server_address[1]


def c_redirection(m):
    srv = Serveur(("127.0.0.1", 0), Rebond)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        # Sans mandant : le banc veut joindre 127.0.0.1 directement, quelle que soit la configuration du hote.
        m.OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), m.PasDeRedirection)
        r, corps = m.lire("http://127.0.0.1:%d/a" % srv.server_address[1])
        assert r["statut"] == 301 and r.get("emplacement", "").endswith("/b") and corps == b"", str(r)
        r, corps = m.lire("http://127.0.0.1:%d/b" % srv.server_address[1])
        assert r["statut"] == 200 and b"page b" in corps, str(r)
    finally:
        srv.shutdown()
        srv.server_close()
    assert m.PasDeRedirection().redirect_request(None, None, 301, "", {}, "x") is None


def c_schemas(m):
    r, corps = m.lire("file:///w278-non-lu.owl")
    assert r["statut"] is None and corps == b"" and r["erreur"].startswith("scheme non http(s)"), str(r)


# ---------------------------------------------------------------- fichiers
A = b'<?xml version="1.0" encoding="utf-8"?>\n<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">\n</rdf:RDF>\n'
C = (b'<?xml version="1.0"?>\n<?xml-stylesheet type="text/xsl" href="lire.owl.xsl"?>\n<!-- ontologie -->\n'
     b'<Ontology xmlns:owl="http://www.w3.org/2002/07/owl#" rdf:about="x"/>\n')
# cible et attribut de l instruction en casse melee : l outil lit l instruction sans distinction de casse (re.I de RE_XSL)
D = (b'<?xml version="1.0"?>\n<?XML-StyleSheet type="text/xsl" HREF="mixte.xsl"?>\n<!-- ontologie -->\n'
     b'<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">\n</rdf:RDF>\n')


def c_fichiers(m):
    m.lire = faux_lire({"https://h/a.owl": (200, A.decode("ascii")), "https://h/b.owl": (200, C.decode("ascii")),
                        "https://h/c.owl": (404, ""), "https://h/d.owl": (200, D.decode("ascii"))})
    appels = []

    def faux_git(cmd, capture_output):
        appels.append(cmd)
        ok = cmd[-1].endswith("ok.owl")
        return types.SimpleNamespace(returncode=0 if ok else 128, stdout=A if ok else b"", stderr=b"fatal: pas de blob")
    m.subprocess = types.SimpleNamespace(run=faux_git)
    with tempfile.TemporaryDirectory(prefix="w278-banc-") as d:
        sortie = os.path.join(d, "fichiers.json")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m.mode_fichiers(args(url=["https://h/a.owl", "https://h/b.owl", "https://h/c.owl", "https://h/d.owl"], depot="depot-fictif",
                                 blob=["X:ok.owl", "X:absent.owl"], pause=0, out=sortie))
        with open(sortie, encoding="utf-8") as f:
            doc = json.load(f)
    assert appels == [["git", "-C", "depot-fictif", "show", "X:ok.owl"], ["git", "-C", "depot-fictif", "show", "X:absent.owl"]], str(appels)
    a, b, c, d = doc["servis"]
    assert a["sha256"] == hashlib.sha256(A).hexdigest() and a["octets"] == len(A), str(a)
    assert a["xml_stylesheet"] is None and a["racine"] == "rdf:RDF", str(a)
    assert b["xml_stylesheet"] == "lire.owl.xsl" and b["racine"] == "Ontology", str(b)
    assert c["statut"] == 404 and c["octets"] == 0 and "sha256" not in c, str(c)
    assert d["xml_stylesheet"] == "mixte.xsl" and d["racine"] == "rdf:RDF", str(d)
    assert [x["blob"] for x in doc["depot"]] == ["X:ok.owl", "X:absent.owl"] and doc["depot"][0]["sha256"] == a["sha256"]
    assert "fatal" in doc["depot"][1]["erreur"], str(doc["depot"][1])
    lignes = buf.getvalue().splitlines()
    l1 = [l for l in lignes if l.startswith("SERVI https://h/a.owl ")]
    l2 = [l for l in lignes if l.startswith("SERVI https://h/b.owl ")]
    assert len(l1) == 1 and l1[0].endswith(" | = blob X:ok.owl"), str(l1)
    assert len(l2) == 1 and "= blob" not in l2[0], str(l2)
    assert any(l.startswith("DEPOT X:absent.owl ") and "ERREUR" in l for l in lignes), str(lignes)


# ---------------------------------------------------------------- registre
def ligne(cle, typ, guid, champ, valeurs):
    return [cle, "2", typ, guid, champ, "String", "editorial"] + [valeurs.get(lg, "") for lg in LANGS8]


L1 = {lg: '<p>Voir <a href="' + B + '">l’ontologie</a> et <a href="' + P + '">les vertus</a>.</p>' for lg in LANGS8}
L2 = {lg: "le fichier <code>argumentum_fallacies.owl</code> du menu (ni argumentum_fallacies.owlx, ni argumentum.owl.html)" for lg in LANGS8}
L3 = {"fr": '<a href="/argumentum_fallacies.owl">x</a>, une copie dans docs/ontology/argumentum_fallacies.owl, '
            'puis la page argumentum_fallacies.owl.',
      "en": "rien ici : a.owlx b.owl.html"}
G = lambda n: n + "-0000-4000-8000-000000000000"   # noqa: E731
LIGNES = [
    ligne("k1", "News", G("2E10F534"), "Title", {lg: "Le site Argumentum, en huit langues – été" for lg in LANGS8}),
    ligne("k2", "News", G("2E10F534"), "Content", L1),
    ligne("k3", "News", G("39355C1D"), "Title", {lg: "Chaque sophisme à sa place" for lg in LANGS8}),
    ligne("k4", "News", G("39355C1D"), "Content", L2),
    ligne("k5", "Content", G("8A8636A4"), "Title", {lg: "L’argumentation" if lg == "fr" else "The argumentation" for lg in LANGS8}),
    ligne("k6", "Content", G("8A8636A4"), "Text", L3),
    ligne("k7", "News", G("D6A2A0CF"), "Title", {lg: "Sans owl" for lg in LANGS8}),
    ligne("k8", "News", G("D6A2A0CF"), "Content", {lg: "rien de tel ici" for lg in LANGS8}),
    ["k9"],
]


def registre_fictif(d):
    p = os.path.join(d, "registre.csv")
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(["key", "app_id", "content_type", "entity_guid", "field", "field_type", "value_kind"] + list(LANGS8))
        w.writerows(LIGNES)
    return p


def c_registre(m):
    with tempfile.TemporaryDirectory(prefix="w278-banc-") as d:
        sortie = os.path.join(d, "registre.json")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            m.mode_registre(args(registre=registre_fictif(d), out=sortie))
        with open(sortie, encoding="utf-8") as f:
            doc = json.load(f)
    assert (doc["occurrences"], doc["cellules"]) == (27, 17), str((doc["occurrences"], doc["cellules"]))
    assert sorted(doc["entites"]) == sorted([G("2E10F534"), G("39355C1D"), G("8A8636A4")]), str(sorted(doc["entites"]))
    e1, e2, e3 = (doc["entites"][g] for g in (G("2E10F534"), G("39355C1D"), G("8A8636A4")))
    assert e1["titre"] == "Le site Argumentum, en huit langues – été" and e1["type"] == "News", str(e1["titre"])
    assert e3["titre"] == "L’argumentation" and e3["type"] == "Content", str(e3)
    assert e1["champs"]["Content"]["formes"] == {"github-blob": 8, "pages": 8}, str(e1["champs"])
    assert e2["champs"]["Content"]["formes"] == {"nom-seul": 8}, str(e2["champs"])
    assert e3["champs"]["Text"]["formes"] == {"relative": 2, "nom-seul": 1} and e3["champs"]["Text"]["cellules"][0]["langue"] == "fr", str(e3["champs"])
    assert e1["champs"]["Content"]["cellules"][0]["key"] == "k2" and sorted(e1["champs"]["Content"]["cellules"][0]["urls"]) == sorted([B, P])
    assert sorted(e3["champs"]["Text"]["cellules"][0]["urls"]) == sorted(
        ["/argumentum_fallacies.owl", "docs/ontology/argumentum_fallacies.owl", "argumentum_fallacies.owl"]), str(e3["champs"])
    assert sorted(doc["urls"]) == sorted([B, P, "/argumentum_fallacies.owl", "docs/ontology/argumentum_fallacies.owl", "argumentum_fallacies.owl"]), str(doc["urls"])
    for chaine in ("27 occurrence(s) de .owl dans 17 cellule(s), 3 entite(s)", "cible(s) distincte(s) : 5",
                   "2E10F534 | News | Le site Argumentum", "Content | 8 cellule(s) | github-blob=8, pages=8"):
        assert chaine in buf.getvalue(), "absent du resume : " + chaine + "\n" + buf.getvalue()


def c_sortie(m):
    with tempfile.TemporaryDirectory(prefix="w278-banc-") as d:
        sortie = os.path.join(d, "registre.json")
        with contextlib.redirect_stdout(io.StringIO()):
            m.mode_registre(args(registre=registre_fictif(d), out=sortie))
        with open(sortie, "rb") as f:
            brut = f.read()
        assert not os.path.exists(sortie + ".tmp")
    assert b"\r\n" not in brut, "fins de ligne CRLF dans la sortie JSON"
    assert brut[:3] != b"\xef\xbb\xbf", "BOM en tete de la sortie JSON"
    assert "Le site Argumentum, en huit langues – été".encode("utf-8") in brut, "caracteres non ASCII echappes dans la sortie JSON"


# ---------------------------------------------------------------- mutants
mutant("suffixe-sans-ancre", 'RE_OWL = re.compile(r"\\.owl$", re.I)', 'RE_OWL = re.compile(r"\\.owl", re.I)')
mutant("suffixe-casse", 'RE_OWL = re.compile(r"\\.owl$", re.I)', 'RE_OWL = re.compile(r"\\.owl$")')
mutant("pages-jamais", 'if h == "argumentumgames.github.io":', 'if h == "pages.invalid":')
mutant("nom-seul-confondu", 'return "relative" if "/" in u else "nom-seul"', 'return "relative"')
mutant("entites-brutes", "super().__init__(convert_charrefs=True)", "super().__init__(convert_charrefs=False)")
mutant("base-ometee", "cible = urllib.parse.urljoin(self.base, href)", "cible = href")
mutant("balises-sans-fin-dans-la-pile",
       "        if tag in SANS_FIN:\n            return\n        self.pile.append(tag)\n", "        self.pile.append(tag)\n")
mutant("espace-debut-absent",
       '        if self.ancre is not None:\n            self.ancre["texte"] += " "\n        if tag in SANS_FIN:\n',
       "        if tag in SANS_FIN:\n")
mutant("espace-fin-absent",
       '        elif self.ancre is not None:\n            self.ancre["texte"] += " "\n', "")
mutant("ancres-vides-comptees", "        if not href:\n            return\n        self.nb_ancres += 1\n", "        self.nb_ancres += 1\n")
mutant("contexte-vide", '"contexte": " / ".join(self.pile[-5:-1])', '"contexte": ""')
mutant("details-non-suivis", "        elif RE_DETAILS.search(urllib.parse.urlsplit(cible).path):", "        elif False:")
mutant("fragment-dans-l-url", 'u.path.rstrip("/"), "", "")))', 'u.path.rstrip("/"), "", fragment)))')
mutant("requete-article-gardee", 'u.path.rstrip("/"), "", "")))', 'u.path.rstrip("/"), u.query, "")))')
mutant("pagination-non-suivie", "        elif lien_pagination(cible, self.base):\n", "        elif False:\n")
mutant("page-une-suivie", 'and len(n) == 1 and n[0].isdigit() and n[0] != "1")', 'and len(n) == 1 and n[0].isdigit())')
mutant("traductions-non-lues", "        if m:\n            for pf in prefixes:\n", "        if False:\n            for pf in prefixes:\n")
mutant("titre-non-lu", "        if self.dans_titre:\n            self.titre += data\n", "")
mutant("fragments-non-groupes", '            cible, fragment = urllib.parse.urldefrag(l["cible"])', '            cible, fragment = l["cible"], ""')
mutant("hors-hote-suivi", "            if urllib.parse.urlsplit(d).hostname == hote:", "            if True:")
mutant("fr-avec-prefixe", 'PREFIXE = {"fr": ""}   # le francais n a pas de prefixe de langue dans le chemin', 'PREFIXE = {"fr": "fr/"}')
mutant("pause-supprimee", "time.sleep(args.pause)", "pass", 2)
mutant("redirection-suivie",
       "    def redirect_request(self, req, fp, code, msg, headers, newurl):\n        return None\n",
       "    def redirect_request(self, req, fp, code, msg, headers, newurl):\n"
       "        return urllib.request.HTTPRedirectHandler.redirect_request(self, req, fp, code, msg, headers, newurl)\n")
mutant("schemas-tous-admis",
       '    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):\n'
       '        return r | {"statut": None, "erreur": "scheme non http(s) : " + url[:120]}, b""\n', "")
mutant("blob-non-reconnu", '" | = blob " + blobs[r["sha256"]] if r.get("sha256") in blobs else ""))', '""))')
mutant("pi-non-lue", '    xsl = RE_XSL.search(octets[:600].decode("utf-8", errors="replace"))', "    xsl = None")
mutant("cellules-sans-pretri", "        portees = [(entete[c], l[c]) for c in cellules_lang if RE_URL_OWL.search(l[c])]",
       "        portees = [(entete[c], l[c]) for c in cellules_lang]")
mutant("titre-non-rapporte", '"titre": titres.get(guid, "")', '"titre": ""')
mutant("suffixe-owlx-admis", r'(?!(?:[A-Za-z0-9_\-/]|\.[A-Za-z0-9_\-]))", re.I)', '", re.I)')
mutant("fin-de-phrase-perdue", r'(?!(?:[A-Za-z0-9_\-/]|\.[A-Za-z0-9_\-]))", re.I)', r'(?![A-Za-z0-9_\-/.])", re.I)')
mutant("chemin-relatif-tronque", r"|\.{0,2}/(?:[A-Za-z0-9_.\-]+/)*|(?:[A-Za-z0-9_.\-]+/)+)?", r")?")
mutant("crlf", '    with open(tmp, "w", encoding="utf-8", newline="\\n") as f:', '    with open(tmp, "w", encoding="utf-8", newline=None) as f:')
# newline=None confond les deux formes sur un hote a fins de ligne LF (voir NON_DISTINGUABLES) ; celui-ci force CRLF partout
mutant("crlf-force", '    with open(tmp, "w", encoding="utf-8", newline="\\n") as f:', '    with open(tmp, "w", encoding="utf-8", newline="\\r\\n") as f:')
mutant("blob-sans-chemin", 'if h == "github.com" and "/blob/" in url:', 'if h == "github.com" or "/blob/" in url:')
# re.I retire de RE_XSL : l instruction a cible et attribut en casse melee (fixture D) n est plus lue
mutant("xsl-casse", r"""([^\"']+)[\"']", re.I)""", r'''([^\"']+)[\"']")''')
mutant("ascii-echappe", "json.dump(obj, f, ensure_ascii=False, indent=1)", "json.dump(obj, f, ensure_ascii=True, indent=1)")
mutant("details-casse", 'RE_DETAILS = re.compile(r"(?:^|/)actus/details/[^/]+/?$", re.I)',
       'RE_DETAILS = re.compile(r"(?:^|/)actus/details/[^/]+/?$")')
mutant("cle-casse", 'RE_CLE = re.compile(r"^(/[^/]+)?/actus/details/([^/]+)/?$", re.I)',
       'RE_CLE = re.compile(r"^(/[^/]+)?/actus/details/([^/]+)/?$")')
mutant("pagination-casse", 'a.path.rstrip("/").lower()) == (b.scheme, b.netloc, b.path.rstrip("/").lower())',
       'a.path.rstrip("/").lower()) == (b.scheme, b.netloc, b.path.rstrip("/"))')
mutant("dedup-casse", 'return urllib.parse.urlunsplit((u.scheme, u.netloc.lower(), u.path.lower(), u.query, ""))',
       'return urllib.parse.urlunsplit((u.scheme, u.netloc.lower(), u.path, u.query, ""))')
mutant("dedup-requete", 'return urllib.parse.urlunsplit((u.scheme, u.netloc.lower(), u.path.lower(), u.query, ""))',
       'return urllib.parse.urlunsplit((u.scheme, u.netloc.lower(), u.path.lower(), "", ""))')

LIAISON.update({
    "cible": ["suffixe-sans-ancre", "suffixe-casse"],
    "forme": ["pages-jamais", "nom-seul-confondu", "blob-sans-chemin"],
    "releve": ["entites-brutes", "base-ometee", "balises-sans-fin-dans-la-pile", "espace-debut-absent", "espace-fin-absent",
               "ancres-vides-comptees", "contexte-vide", "titre-non-lu"],
    "decouverte": ["details-non-suivis", "fragment-dans-l-url", "fragments-non-groupes", "hors-hote-suivi",
                   "fr-avec-prefixe", "pause-supprimee", "requete-article-gardee", "pagination-non-suivie",
                   "page-une-suivie", "traductions-non-lues", "dedup-casse", "dedup-requete"],
    "casse": ["details-casse", "cle-casse", "pagination-casse"],
    "redirection": ["redirection-suivie"],
    "schemas": ["schemas-tous-admis"],
    "fichiers": ["blob-non-reconnu", "pi-non-lue", "xsl-casse"],
    "registre": ["cellules-sans-pretri", "titre-non-rapporte", "suffixe-owlx-admis", "fin-de-phrase-perdue", "chemin-relatif-tronque"],
    "sortie": ["crlf", "crlf-force", "ascii-echappe"],
})
VERIFS = {"cible": c_cible, "forme": c_forme, "releve": c_releve, "decouverte": c_decouverte, "casse": c_casse,
          "redirection": c_redirection, "schemas": c_schemas, "fichiers": c_fichiers, "registre": c_registre, "sortie": c_sortie}
N_MUTANTS_ATTENDUS = 41
# Mutants que l hote ne peut pas distinguer : newline=None traduit "\n" en os.linesep, donc rien ne change la ou
# os.linesep vaut "\n". Sur un tel hote le mutant est declare non distinguable (ligne INFO), ni compte ni credite tue ;
# il reste attendu mort partout ailleurs. crlf-force, lui, est distinguable sur tout hote.
SIMULER_POSIX = sys.argv[1:] == ["--simuler-posix"]   # exerce cette branche sur un hote Windows ; ce n est pas une mesure de POSIX
NON_DISTINGUABLES = {"crlf"} if os.linesep == "\n" or SIMULER_POSIX else set()


def main():
    ok, total, tues, verts = 0, 0, set(), set()
    assert sorted(MUT) == sorted(sum(LIAISON.values(), [])), "un mutant sans verification, ou l inverse"
    if sys.argv[1:] not in ([], ["--simuler-posix"]):
        sys.exit("argument inconnu : %r" % sys.argv[1:])
    for nom, verif in VERIFS.items():
        total += 1
        try:
            verif(instrument())
            print("PASS %s" % nom)
            ok += 1
            verts.add(nom)
        except Exception as e:   # l instrument tel quel doit etre vert
            print("FAIL %s : %s : %s" % (nom, type(e).__name__, str(e)[:900]))
    for mn, (aiguille, remplacement, n) in sorted(MUT.items()):
        if mn in NON_DISTINGUABLES:
            print("INFO mutant %s : NON DISTINGUABLE sur cet hote (os.linesep=%r%s) -- ni compte ni credite" % (mn, os.linesep, ", simule" if SIMULER_POSIX else ""))
            continue
        tue_par = []
        for nom in [v for v, ms in LIAISON.items() if mn in ms]:
            if nom not in verts:
                print("INFO mutant %s : NON CONCLUANT -- la verification %s est rouge sur l outil sain" % (mn, nom))
                continue
            total += 1
            try:
                mute = instrument(SRC.replace(aiguille, remplacement))
            except SyntaxError as e:   # mutant mal forme : il n est pas tue, il est faux
                print("FAIL mutant %s : MAL FORME pour %s (ne compile pas : %s)" % (mn, nom, e))
                continue
            try:
                VERIFS[nom](mute)
                print("FAIL mutant %s : SURVIT a %s" % (mn, nom))
            except AssertionError:
                tue_par.append(nom)
                ok += 1
            except Exception as e:   # plante : la table stricte a vu une lecture non prevue, par exemple
                tue_par.append("%s (plante : %s)" % (nom, type(e).__name__))
                ok += 1
        if tue_par:
            tues.add(mn)
            print("PASS mutant %s : tue par %s" % (mn, ", ".join(tue_par)))
    vert = ok == total and len(MUT) == N_MUTANTS_ATTENDUS and tues == set(MUT) - NON_DISTINGUABLES
    print("BANC: %d/%d assertions OK | %d verifications | mutants tues %d/%d | non distinguables sur cet hote : %d" % (ok, total, len(VERIFS), len(tues), len(MUT), len(NON_DISTINGUABLES)))
    sys.exit(0 if vert else 1)


if __name__ == "__main__":
    main()
