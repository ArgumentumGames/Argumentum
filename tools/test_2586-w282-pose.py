#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc hors ligne de tools/2586-w282-pose.py (W2-82, #2586) -- bibliotheque standard seule.

Aucune base, aucun reseau. La base est une table `Tabs` SQLite en memoire (les 5 onglets des
sous-pages + la page d'accueil 138 + un onglet hors perimetre, et le reglage
ContentLocalizationEnabled) qui joue le SQL MEME de l'outil, avec les regles du harnais
PowerShell : une etape qui lit autre chose que son attendu annule la transaction. Les 8 fichiers
du skin sont une arborescence temporaire (ascx en CRLF comme le fichier servi, resx en LF),
construite ici -- les ancres et les blocs attendus sont ecrits dans ce banc, pas lus dans l'outil.

Le registre lu est celui du depot (docs/dnn-localization/page-descriptions.csv) : son empreinte
epinglee doit tomber sur ce fichier-la ; la copie modifiee d'un caractere doit etre refusee.

Ce banc ne joue PAS le PowerShell (le harnais reel a ete joue sur la base servie par l'essai a
blanc du 21/12 : voir la fiche). Ici le harnais est imite ; un harnais qui ment (`simulacre`)
sert a voir ce que le verdict de l'outil, cote Python, fait quand la base n'a pas recu l'ecrit.

Chaque verification est jouee sur l'outil tel quel (doit etre VERT), puis sur une version mutee de
la ligne qu'elle regarde (doit etre ROUGE) : un mutant qui survit accuse le banc, pas l'outil.

    python -I tools/test_2586-w282-pose.py
"""
import contextlib
import csv
import datetime
import hashlib
import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import types
from xml.sax.saxutils import escape as xml_escape

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "2586-w282-pose.py")
REGISTRE = os.path.join(os.path.dirname(ICI), "docs", "dnn-localization", "page-descriptions.csv")
with open(OUTIL, encoding="utf-8", newline="") as f:
    SRC = f.read().replace("\r\n", "\n")

# ------------------------------------------------------------------ l'oracle du banc (pas lu dans l'outil)
LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
CULTURES = {"fr": "fr-FR", "en": "en-US", "ru": "ru-RU", "pt": "pt-BR",
            "es": "es-ES", "ar": "ar-SA", "fa": "fa-IR", "zh": "zh-CN"}
ONGLETS = (
    ("/Argumentation", 169, "29b81c4d-8f1b-4b8b-ab38-48a5b622bfd6"),
    ("/Règles", 152, "ffdde5bf-1ed3-494c-9086-a3fa29c5de0b"),
    ("/Téléchargements", 150, "d80d093f-6cd8-4860-801e-d37313541f73"),
    ("/Amis", 151, "bfc87e54-b93b-4f09-aedd-419935b22f49"),
    ("/Actus", 148, "7f5474b9-0561-49b1-81b5-4788facccc77"),
)
TABS = tuple(t for _r, t, _g in ONGLETS)
GUID = {t: g for _r, t, g in ONGLETS}
SKIN = "Portals/_default/Skins/2shineBS5"
ASCX_REL = SKIN + "/controls/theme-body.ascx"
RESX_REL = SKIN + "/App_LocalResources/2shine.%s.resx"
CLE = "Meta.Description.Tab%d"
FICHIERS = (ASCX_REL,) + tuple(RESX_REL % CULTURES[l] for l in LANGS if l != "fr")
WEB_CONFIG = 76373
SECRET = "SECRETW282"
CS = "Server=(local);Database=x;User ID=u;Password=" + SECRET + ";"
FEU = "https://github.com/ArgumentumGames/Argumentum/issues/2586#issuecomment-1"
H0 = datetime.timezone.utc
EN_FENETRE = datetime.datetime(2026, 12, 21, 0, 2, 0, tzinfo=H0)
HORS_FENETRE = datetime.datetime(2026, 12, 21, 5, 0, 0, tzinfo=H0)
ETAT_INITIAL = {148: "", 150: None, 151: None, 152: "", 169: ""}   # mesure du 21/12 : '' sauf 150/151 NULL
HOME_138 = "Argumentum est un jeu de cartes sur l'argumentation"
ETAPES_POSE = [x for t in (169, 152, 150, 151, 148)
               for x in ("pose-%d" % t, "relit-%d" % t, "inverse-%d" % t, "vide-%d" % t)]

# ancres de theme-body.ascx, ecrites ici
ANC_AV = (
    "  // #1946: localize the already-served meta description/keywords from the skin resx\n"
    "  // (keys Meta.Description / Meta.Keywords). Replaces only values the page already serves —\n"
    "  // a page without a description keeps none. fr-FR carries no Meta.* keys on purpose (its pages\n"
    "  // serve native meta from Tabs.138 / PortalLocalization), so CultureString returns nothing there.\n",
    '    LocalizeMetaTag("description", "Meta.Description");\n',
    "  private void LocalizeMetaTag(string metaName, string resxKey)\n",
    "        var s = CultureString(resxKey);\n"
    "        if (!string.IsNullOrWhiteSpace(s) && s != resxKey) { meta.Content = s; }\n",
)
ANC_AP = (
    ANC_AV[0] +
    "  // #2586 W2-82: per-tab description. OnPreRender asks for Meta.Description.Tab<TabID> first\n"
    "  // (one per sub-page, in the 7 non-fr culture files) and falls back to Meta.Description —\n"
    "  // the home text — so a tab without its own key keeps serving what it served before.\n",
    '    LocalizeMetaTag("description", "Meta.Description.Tab" + PortalSettings.ActiveTab.TabID, '
    '"Meta.Description");\n',
    "  private void LocalizeMetaTag(string metaName, string resxKey, string fallbackKey = null)\n",
    "        var s = CultureString(resxKey);\n"
    "        if (string.IsNullOrWhiteSpace(s) && fallbackKey != null) { s = CultureString(fallbackKey); }\n"
    "        if (!string.IsNullOrWhiteSpace(s) && s != resxKey && s != fallbackKey) { meta.Content = s; }\n",
)
COMMENTAIRE = ("  <!-- #2586 W2-82 : une description par sous-page (theme-body.ascx lit Meta.Description.Tab<ID>\n"
               "       avant Meta.Description). Source : docs/dnn-localization/page-descriptions.csv. -->\n")


def contenu_ascx(ancres):
    return ('<%@ Control Language="C#" AutoEventWireup="false" %>\n'
            + ancres[0] + "  protected override void OnPreRender(EventArgs e)\n  {\n    base.OnPreRender(e);\n"
            + ancres[1] + '    LocalizeMetaTag("keywords", "Meta.Keywords");\n  }\n'
            + ancres[2] + "  {\n    try\n    {\n" + ancres[3] + "      }\n    }\n    catch { }\n  }\n")


def resx_avant(culture):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<root>\n'
            '  <resheader name="resmimetype">\n    <value>text/microsoft-resx</value>\n  </resheader>\n'
            '  <data name="Meta.Description" xml:space="preserve">\n    <value>accueil %s</value>\n  </data>\n'
            '  <data name="Menu.Tab169.Text" xml:space="preserve">\n    <value>Argumentation</value>\n  </data>\n'
            '</root>' % culture)


def bloc_resx(cellules, lang):
    b = COMMENTAIRE
    for route, tab, _g in ONGLETS:
        b += ('  <data name="%s" xml:space="preserve">\n    <value>%s</value>\n  </data>\n'
              % (CLE % tab, xml_escape(cellules[(route, lang)])))
    return b


def resx_apres(cellules, culture):
    lang = [l for l in LANGS if CULTURES[l] == culture][0]
    return resx_avant(culture).replace("</root>", bloc_resx(cellules, lang) + "</root>")


def lit_registre_bench():
    with open(REGISTRE, encoding="utf-8", newline="") as f:
        lignes = list(csv.reader(f))
    if tuple(lignes[0]) != ("key", "field", "fr", "en", "ru", "pt", "es", "ar", "fa", "zh"):
        raise SystemExit("en-tete du registre inattendu")
    cellules = {}
    for i, (route, _tab, _g) in enumerate(ONGLETS):
        r = lignes[1 + i]
        if r[0] != route or r[1] != "Description":
            raise SystemExit("ligne %d du registre inattendue" % (i + 2))
        for lang, v in zip(LANGS, r[2:]):
            cellules[(route, lang)] = v
    if len(lignes) != 6 or len(cellules) != 40:
        raise SystemExit("registre : %d lignes, %d cellules" % (len(lignes), len(cellules)))
    return cellules


CELLULES = lit_registre_bench()
ASCX_AV_TXT = contenu_ascx(ANC_AV)
ASCX_AP_TXT = contenu_ascx(ANC_AP)


def _pin(texte):
    b = texte.replace("\r\n", "\n").encode("utf-8")
    return (len(b), hashlib.sha256(b).hexdigest())


PINS = {"ascx_avant": _pin(ASCX_AV_TXT), "ascx_apres": _pin(ASCX_AP_TXT),
        "resx_avant": {c: _pin(resx_avant(c)) for c in CULTURES.values() if c != "fr-FR"},
        "resx_apres": {c: _pin(resx_apres(CELLULES, c)) for c in CULTURES.values() if c != "fr-FR"}}


def fichiers_avant():
    """Octets bruts de l'arbre avant : ascx en CRLF (comme servi), resx en LF."""
    out = {ASCX_REL: ASCX_AV_TXT.replace("\n", "\r\n").encode("utf-8")}
    for l in LANGS:
        if l != "fr":
            c = CULTURES[l]
            out[RESX_REL % c] = resx_avant(c).encode("utf-8")
    return out


def fichiers_apres():
    out = {ASCX_REL: ASCX_AP_TXT.replace("\n", "\r\n").encode("utf-8")}
    for l in LANGS:
        if l != "fr":
            c = CULTURES[l]
            out[RESX_REL % c] = resx_apres(CELLULES, c).encode("utf-8")
    return out


# ------------------------------------------------------------------ mutants
MUT = {}
LIAISON = {}


def mutant(nom, aiguille, remplacement, n=1):
    assert nom not in MUT, nom
    MUT[nom] = (aiguille, remplacement, n)


def tue(verification, *mutants):
    LIAISON.setdefault(verification, []).extend(mutants)


# ------------------------------------------------------------------ la base en memoire
class Ecart(Exception):
    pass


def lie(cx, sql, params):
    sql = (sql.replace("dbo.", "").replace("N'", "'")
           .replace("LEFT(CAST(SettingValue AS nvarchar(200)), 120)", "CAST(SettingValue AS TEXT)"))
    gardes = {k: v for k, v in params.items() if k in sql}
    try:
        return cx.execute(sql, {k[1:]: v for k, v in gardes.items()})
    except sqlite3.ProgrammingError:
        return cx.execute(sql, gardes)


COLS = ("TabID", "PortalID", "TabName", "UniqueId", "IsDeleted", "CultureCode", "Description")
ENTIERS = ("TabID", "PortalID", "IsDeleted")


def modele(route, tab, guid):
    return {"TabID": tab, "PortalID": 1, "TabName": route.lstrip("/"), "UniqueId": guid,
            "IsDeleted": 0, "CultureCode": None, "Description": ETAT_INITIAL[tab]}


class Base:
    """Les 5 onglets des sous-pages (etat initial mesure : '' sauf 150/151 NULL), la page d'accueil
    138, un onglet hors perimetre 171, le reglage ContentLocalizationEnabled."""

    def __init__(self, desc=None, guid=None):
        self.cx = sqlite3.connect(":memory:", isolation_level=None)
        self.cx.execute("CREATE TABLE Tabs (%s)" % ", ".join(
            "%s %s" % (c, "INTEGER" if c in ENTIERS else "TEXT") for c in COLS))
        for route, tab, g in ONGLETS:
            r = dict(modele(route, tab, g))
            if desc and tab in desc:
                r["Description"] = desc[tab]
            if guid and tab in guid:
                r["UniqueId"] = guid[tab]
            self.cx.execute("INSERT INTO Tabs VALUES (%s)" % ",".join("?" * len(COLS)), [r[c] for c in COLS])
        for t, nom, d in ((138, "Argumentum", HOME_138), (171, "Ontologie fallacieuse", "desc 171"),
                          (149, "Acheter le jeu", None)):
            self.cx.execute("INSERT INTO Tabs VALUES (?,?,?,?,?,?,?)",
                            (t, 1, nom, "99999999-0000-0000-0000-%012d" % t, 0, None, d))
        self.cx.execute("CREATE TABLE PortalSettings (PortalID INTEGER, SettingName TEXT, SettingValue TEXT)")
        self.cx.execute("INSERT INTO PortalSettings VALUES (1, 'ContentLocalizationEnabled', 'False')")
        self.garde_lecture = None
        self.garde_forme = None
        self.mente = False
        self.simulacre = False
        self.ecritures = []

    def _lignes(self, sql, params=None):
        cur = lie(self.cx, sql, params or {})
        noms = [d[0] for d in cur.description]
        out = []
        for r in cur.fetchall():
            ligne = {}
            for n, v in zip(noms, r):
                if v is None:
                    ligne[n] = None
                elif n == "IsDeleted":      # colonne bit : SqlClient rend "True"/"False", pas 0/1
                    ligne[n] = "True" if v else "False"
                else:
                    ligne[n] = str(v)
            out.append(ligne)
        return out

    def select(self, cs, sql):
        self.garde_lecture(sql)
        return [self._lignes(lot) for lot in (s.strip() for s in sql.split(";")) if lot]

    def ecriture(self, cs, mode, steps):
        self.garde_forme(steps)
        self.cx.execute("BEGIN")
        res = []
        try:
            for s in steps:
                coll = s["collect"]
                e = {"label": s["label"], "collect": coll}
                if self.simulacre:      # le harnais MENT : il rend l'attendu sans rien jouer
                    e["value" if coll == "verdict" else "affected"] = s["attendu"]
                else:
                    cur = lie(self.cx, s["sql"], s.get("params") or {})
                    if coll == "verdict":
                        v = cur.fetchone()[0]
                        e["value"] = None if v is None else str(v)
                    else:
                        e["affected"] = cur.rowcount
                if "attendu" in s and not self.mente:
                    lu = e.get("value") if coll == "verdict" else e["affected"]
                    if str(lu) != str(s["attendu"]):
                        raise Ecart("W282: REFUS -- etape '%s' : %s lu, %s attendu"
                                    % (s["label"], lu, s["attendu"]))
                res.append(e)
            self.cx.execute("COMMIT" if mode == "commit" else "ROLLBACK")
            self.ecritures.append((mode, [e["label"] for e in res]))
            return {"ok": True, "mode": mode, "results": res}
        except Ecart as e:
            self.cx.execute("ROLLBACK")
            raise SystemExit("ECRITURE ANNULEE: " + str(e))
        except Exception:
            self.cx.execute("ROLLBACK")
            raise

    def valeurs(self):
        out = {}
        for t in TABS:
            out[t] = self.cx.execute("SELECT Description FROM Tabs WHERE TabID = ?", (t,)).fetchone()[0]
        return out

    def etats_avant(self):
        return all(v in (None, "") for v in self.valeurs().values())

    def etats_apres(self):
        v = self.valeurs()
        return all(v[t] == CELLULES[(r, "fr")] for r, t, _g in ONGLETS)

    def ligne(self, tab):
        return self.cx.execute("SELECT Description FROM Tabs WHERE TabID = ?", (tab,)).fetchone()[0]


# ------------------------------------------------------------------ le dossier de travail
class Dossier:
    """Un faux arbre DNN (site/web.config + Portals/...), un journal et un dossier de sauvegarde
    HORS de l'arbre servi."""

    def __init__(self, tmp):
        self.tmp = tmp
        self.site = os.path.join(tmp, "site")
        os.makedirs(self.site)
        self.config = os.path.join(self.site, "web.config")
        self.journal = os.path.join(tmp, "pose.json")
        self.journal2 = os.path.join(tmp, "pose-2.json")
        self.bacas = os.path.join(tmp, "bacas")
        self.bacas2 = os.path.join(tmp, "bacas-2")
        self.taille(11)
        for rel, brut in fichiers_avant().items():
            p = self.chemin(rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(brut)

    def taille(self, n):
        with open(self.config, "wb") as f:
            f.write(b"x" * n)

    def chemin(self, rel):
        return os.path.join(self.site, *rel.split("/"))


@contextlib.contextmanager
def dossier():
    tmp = tempfile.mkdtemp(prefix="w282-banc-")
    try:
        yield Dossier(tmp)
    finally:
        shutil.rmtree(tmp)


def lecture_fichiers(d):
    out = {}
    for rel in FICHIERS:
        with open(d.chemin(rel), "rb") as f:
            out[rel] = f.read()
    return out


def lire_journal(d, chemin=None):
    p = chemin or d.journal
    if not os.path.exists(p):
        return {}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ l'instrument
def instrument(src=SRC):
    m = types.ModuleType("w282")
    m.__file__ = OUTIL
    exec(compile(src, OUTIL, "exec"), m.__dict__)
    m.SOURCE = src
    return m


def configure(m):
    """Epingles du banc : l'outil doit classer les fichiers synthétiques sur NOS empreintes."""
    m.ASCX_AVANT = PINS["ascx_avant"]
    m.ASCX_APRES = PINS["ascx_apres"]
    m.RESX_AVANT = dict(PINS["resx_avant"])
    m.RESX_APRES = dict(PINS["resx_apres"])


def mute(nom):
    aiguille, remplacement, n = MUT[nom]
    vu = SRC.count(aiguille)
    if vu != n:
        raise SystemExit("MUTANT MAL FORME: %s -- %d occurrence(s) de l'aiguille, %d attendue(s)"
                         % (nom, vu, n))
    return SRC.replace(aiguille, remplacement)


def autorisation(m, **ecarts):
    doc = {"lane": "myia-web2", "feu_vert": FEU, "par": "ai-01", "blob": m.empreinte(m.SOURCE)}
    doc.update(ecarts)
    return json.dumps(doc)


def argv_blanc(d, simu=False, taille="11"):
    a = ["blanc", "--config", d.config, "--registre", REGISTRE, "--webconfig-size", taille]
    return a + (["--simuler-ecart"] if simu else [])


def argv_pose(m, d, go=True, aut="defaut", taille="11", journal="defaut", bacas="defaut", extra=()):
    argv = ["pose", "--config", d.config, "--registre", REGISTRE]
    if go:
        argv.append("--go")
    if aut is not None:
        argv += ["--autorisation", autorisation(m) if aut == "defaut" else aut]
    if taille is not None:
        argv += ["--webconfig-size", taille]
    if journal is not None:
        argv += ["--journal", d.journal if journal == "defaut" else journal]
    if bacas is not None:
        argv += ["--bacas", d.bacas if bacas == "defaut" else bacas]
    return argv + list(extra)


def argv_retour(m, d, appliquer=True, **kw):
    a = ["retour-arriere"]
    if appliquer:
        a.append("--appliquer")
    return a + argv_pose(m, d, **kw)[1:]


def sddl_fixe(chemins):
    return {c: "a" * 64 for c in chemins}


def jouer(m, base, argv, heure=EN_FENETRE, siege="myia-web2", sddl=None):
    configure(m)
    base.garde_lecture = m.verifie_select_seuls
    base.garde_forme = m.verifie_forme_etapes
    m.run_select = base.select
    m.run_ecriture = base.ecriture
    m.lire_connection_string = lambda chemin: CS
    m.maintenant = lambda: heure
    m.hote = lambda: siege
    m.mesure_sddl = sddl or sddl_fixe
    buf = io.StringIO()
    rc, message = 0, ""
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            rc = m.main(argv)
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
            message = e.code + "\n" if isinstance(e.code, str) else ""
        except Exception as e:   # noqa: BLE001 -- un mutant qui plante est rouge, pas le banc
            rc, message = 98, "EXCEPTION %r\n" % (e,)
    return rc if isinstance(rc, int) else 0, buf.getvalue() + message


# ------------------------------------------------------------------ verifications
def c_constantes(m):
    with open(REGISTRE, "rb") as f:
        norm = f.read().replace(b"\r\n", b"\n")
    sha = hashlib.sha256(norm).hexdigest()
    blob = hashlib.sha1(b"blob %d\0" % len(norm) + norm).hexdigest()
    ok = (m.REGISTRE_SHA == sha and m.REGISTRE_OCTETS == len(norm) and m.REGISTRE_BLOB == blob
          and m.WEB_CONFIG_ATTENDU == WEB_CONFIG and m.FENETRE == (0, 5) and m.LANE == "myia-web2"
          and tuple((r, t, g) for r, t, g, _n in m.ONGLETS) == ONGLETS
          and m.CULTURES == CULTURES and tuple(m.LANGS) == LANGS)
    return ok, (m.REGISTRE_SHA[:12], len(norm), blob[:10])


def c_registre(m):
    vu = []
    cell = m.charge_registre(REGISTRE)
    vu.append(("lecture", len(cell) == 40 and all(cell[k] == CELLULES[k] for k in CELLULES)))
    with dossier() as d:
        alt = os.path.join(d.tmp, "registre-modifie.csv")
        with open(REGISTRE, encoding="utf-8", newline="") as f:
            texte = f.read()
        mod = texte.replace(CELLULES[("/Actus", "fr")], CELLULES[("/Actus", "fr")] + "!")
        with open(alt, "w", encoding="utf-8", newline="") as f:
            f.write(mod)
        try:
            m.charge_registre(alt)
            vu.append(("empreinte", False))
        except SystemExit as e:
            vu.append(("empreinte", "empreinte epinglee" in str(e)))
        b = Base()
        rc, s = jouer(m, b, ["plan", "--config", d.config, "--registre", alt, "--webconfig-size", "11"])
        vu.append(("mode-refuse", rc != 0 and "REFUS" in s and "empreinte epinglee" in s))
    return all(v for _n, v in vu), vu


def c_patch_ascx(m):
    vu = []
    try:
        p = m.patch_ascx(ASCX_AV_TXT)
        vu.append(("egal", p == ASCX_AP_TXT))
        m.verifie_patch_ascx(ASCX_AV_TXT, p)
        vu.append(("verifie", True))
    except SystemExit as e:
        vu.append(("egal", False))
        vu.append(("verifie", "REFUS: " + str(e)[:80] if False else False))
        p = None
    for nom, fn in (("double", lambda: m.patch_ascx(ASCX_AP_TXT)),
                    ("multiple", lambda: m.patch_ascx(ASCX_AV_TXT + ANC_AV[1]))):
        try:
            fn()
            vu.append((nom, False))
        except SystemExit as e:
            vu.append((nom, "REFUS" in str(e)))
    if p is not None:
        try:
            m.verifie_patch_ascx(ASCX_AV_TXT, ASCX_AV_TXT)
            vu.append(("voit-absence", False))
        except SystemExit as e:
            vu.append(("voit-absence", "REFUS" in str(e)))
    return all(v for _n, v in vu), vu


def c_patch_resx(m):
    vu = []
    av = resx_avant("en-US")
    attendu = resx_apres(CELLULES, "en-US")
    p = None
    try:
        p = m.patch_resx(av, CELLULES, "en")
        vu.append(("egal en-US", p == attendu))
        m.verifie_patch_resx(av, p, CELLULES, "en")
        vu.append(("verifie", True))
        for l in LANGS:
            if l == "fr":
                continue
            c = CULTURES[l]
            pp = m.patch_resx(resx_avant(c), CELLULES, l)
            vu.append(("egal " + c, pp == resx_apres(CELLULES, c)))
        # valeur d'une autre langue dans ce fichier : refuse par verifie_patch_resx
        try:
            m.verifie_patch_resx(av, p, CELLULES, "ru")
            vu.append(("mauvaise-langue-refusee", False))
        except SystemExit as e:
            vu.append(("mauvaise-langue-refusee", "REFUS" in str(e)))
        # description d'une autre route a la place de la bonne : refuse
        mal = dict(CELLULES)
        mal[("/Argumentation", "en")] = CELLULES[("/Règles", "en")]
        try:
            m.verifie_patch_resx(av, m.patch_resx(av, mal, "en"), CELLULES, "en")
            vu.append(("mauvais-onglet-refuse", False))
        except SystemExit as e:
            vu.append(("mauvais-onglet-refuse", "REFUS" in str(e)))
        # octets modifies HORS du bloc insere (valeurs intactes) : refuse
        try:
            m.verifie_patch_resx(av, p.replace("  <data ", "   <data ", 1), CELLULES, "en")
            vu.append(("hors-bloc-refuse", False))
        except SystemExit as e:
            vu.append(("hors-bloc-refuse", "REFUS" in str(e)))
        # echappement XML
        ech = dict(CELLULES)
        ech[("/Argumentation", "en")] = "a & b < c > d"
        pe = m.patch_resx(av, ech, "en")
        vu.append(("echappe", "a &amp; b &lt; c &gt; d" in pe))
    except SystemExit as e:
        vu.append(("exception", "REFUS: " + str(e)[:100]))
    if p is not None:
        try:
            m.patch_resx(p, CELLULES, "en")
            vu.append(("double", False))
        except SystemExit as e:
            vu.append(("double", "REFUS" in str(e)))
    return all(v for _n, v in vu), vu


def c_plan(m):
    vu = []
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, ["plan", "--config", d.config, "--registre", REGISTRE, "--webconfig-size", "11"])
        vu.append(("rc", rc == 0 and "PLAN: 40 cellules (5 fr via Tabs.Description, 35 via resx) ; "
                                    "changent=40 ; deja conformes=0" in s))
        det, mot = m.etat_sql_detail(b.select(CS, m.SQL_ETAT)[0], CELLULES)
        plan = m.cellules_du_plan(CELLULES, m.decrit_sql(det), {c: "avant" for c in m.RESX_AVANT})
        vu.append(("40", len(plan) == 40))
        bon = []
        for c in plan:
            if c["lang"] == "fr":
                ok = c["cle"] is None and c["fichier"] is None and c["porteur"] == "Tabs.Description (TabID %d)" % c["tab"]
            else:
                ok = (c["cle"] == CLE % c["tab"] and c["fichier"] == RESX_REL % CULTURES[c["lang"]]
                      and c["porteur"] == "2shine.%s.resx %s" % (CULTURES[c["lang"]], CLE % c["tab"]))
            ok = ok and c["apres"] == CELLULES[(c["route"], c["lang"])] and c["tab"] == dict((r, t) for r, t, _g in ONGLETS)[c["route"]]
            ok = ok and c["change"] is True
            ok = ok and c["avant"] == (None if c["lang"] != "fr" or ETAT_INITIAL[c["tab"]] is None else "")
            bon.append(ok)
        vu.append(("oracle", all(bon) and len(set((c["lang"], c["route"]) for c in plan)) == 40))
    return all(v for _n, v in vu), vu


def c_inventaire(m):
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, ["inventaire", "--config", d.config, "--registre", REGISTRE, "--webconfig-size", "11"])
        ok = (rc == 0 and "INVENTAIRE: onglets=avant ; fichiers=avant ; etat=avant" in s
              and "ContentLocalizationEnabled=False" in s and "web.config servi : 11 o" in s
              and "theme-body.ascx" in s and "2shine.en-US.resx" in s and "Tab*=0" in s)
    return ok, s[-240:]


def c_blanc(m):
    vu = []
    with dossier() as d:
        b = Base()
        orig = lecture_fichiers(d)
        rc, s = jouer(m, b, argv_blanc(d))
        vu.append(("ok", rc == 0 and "BLANC: OK" in s))
        vu.append(("base-intacte", b.etats_avant() and b.ecritures == [("rollback", ETAPES_POSE)]))
        vu.append(("fichiers-intacts", lecture_fichiers(d) == orig))
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, argv_blanc(d, simu=True))
        vu.append(("simu", rc == 0 and "garde d'ecart : JOUE" in s and b.etats_avant()))
    with dossier() as d:
        b = Base()
        for rel, brut in fichiers_apres().items():
            with open(d.chemin(rel), "wb") as f:
                f.write(brut)
        rc, s = jouer(m, b, argv_blanc(d))
        vu.append(("fichiers-apres-refuses", rc != 0 and "REFUS" in s and "etat avant" in s))
    with dossier() as d:
        b = Base(desc={169: CELLULES[("/Argumentation", "fr")]})
        rc, s = jouer(m, b, argv_blanc(d))
        vu.append(("onglets-melanges-refuses", rc != 0 and "REFUS" in s))
    return all(v for _n, v in vu), vu


def c_pose(m):
    vu = []
    with dossier() as d:
        b = Base()
        orig = lecture_fichiers(d)
        rc, s = jouer(m, b, argv_pose(m, d))
        vu.append(("ok", rc == 0 and "POSE CONSTATE" in s))
        vu.append(("base-apres", b.etats_apres() and b.ligne(138) == HOME_138 and b.ligne(149) is None
                   and b.ligne(171) == "desc 171"))
        vu.append(("fichiers-apres", lecture_fichiers(d) == fichiers_apres()))
        vu.append(("transaction", b.ecritures == [("commit", ETAPES_POSE)]))
        j = lire_journal(d)
        vu.append(("journal", j.get("verdict") == "constatee" and len(j.get("fichiers") or []) == 8
                   and len(j.get("sql") or []) == 5 and j.get("outil") == "2586-w282-pose.py"
                   and j.get("empreinte_outil") == hashlib.sha256(SRC.encode("utf-8")).hexdigest()))
        vu.append(("journal-avant-null", {int(e["tab"]): e["avant_null"] for e in j.get("sql", [])}
                   == {169: False, 152: False, 150: True, 151: True, 148: False}))
        for rel in FICHIERS:
            p = os.path.join(d.bacas, rel.rsplit("/", 1)[-1] + ".orig")
            vu.append(("sauvegarde " + rel.rsplit("/", 1)[-1], os.path.exists(p) and open(p, "rb").read() == orig[rel]))
        # deja pose : journal neuf + bacas neuve -> rien a faire
        rc2, s2 = jouer(m, b, argv_pose(m, d, journal=d.journal2, bacas=d.bacas2))
        vu.append(("deja-pose", rc2 == 0 and "DEJA POSE" in s2 and not os.path.exists(d.journal2)))
    with dossier() as d:
        b = Base()
        b.simulacre = True
        rc, s = jouer(m, b, argv_pose(m, d))
        vu.append(("simulacre-non-constate", rc == 1 and "NON CONSTATE" in s
                   and lire_journal(d).get("verdict") == "NON CONSTATEE"))
    return all(v for _n, v in vu), vu


def c_gardes(m):
    vu = []
    with dossier() as d:
        b = Base()
        orig = lecture_fichiers(d)

        def essai(argv, **kw):
            return jouer(m, b, argv, **kw)

        rc, s = essai(argv_pose(m, d, go=False))
        vu.append(("go", rc != 0 and "--go absent" in s))
        rc, s = essai(argv_pose(m, d, extra=["--lane", "autre"]))
        vu.append(("lane", rc != 0 and "--lane" in s))
        rc, s = essai(argv_pose(m, d), siege="autre")
        vu.append(("siege", rc != 0 and "siege" in s))
        rc, s = essai(argv_pose(m, d), heure=HORS_FENETRE)
        vu.append(("fenetre", rc != 0 and "hors fenetre" in s))
        rc, s = essai(argv_pose(m, d, aut=None))
        vu.append(("aut-absent", rc != 0 and "REFUS" in s))
        for nom, ecart in (("aut-blob", {"blob": "b" * 64}), ("aut-par", {"par": "web2"}),
                           ("aut-feu", {"feu_vert": "https://example.org/x"}), ("aut-lane", {"lane": "x"})):
            rc, s = essai(argv_pose(m, d, aut=autorisation(m, **ecart)))
            vu.append((nom, rc != 0 and "REFUS" in s))
        rc, s = essai(argv_pose(m, d, taille="12"))
        vu.append(("taille", rc != 0 and "web.config" in s))
        rc, s = essai(argv_pose(m, d, journal=None))
        vu.append(("journal-absent", rc != 0 and "--journal absent" in s))
        with open(d.journal, "w") as f:
            f.write("x")
        rc, s = essai(argv_pose(m, d))
        vu.append(("journal-present", rc != 0 and "journal deja present" in s))
        os.remove(d.journal)
        g = os.path.join(d.tmp, "fauxgit")
        os.makedirs(os.path.join(g, ".git"))
        rc, s = essai(argv_pose(m, d, journal=os.path.join(g, "j.json")))
        vu.append(("journal-git", rc != 0 and "depot git" in s))
        rc, s = essai(argv_pose(m, d, journal=os.path.join(d.site, "j.json")))
        vu.append(("journal-site", rc != 0 and "arbre servi" in s))
        rc, s = essai(argv_pose(m, d, bacas=None))
        vu.append(("bacas-absent", rc != 0 and "--bacas absent" in s))
        os.makedirs(d.bacas)
        with open(os.path.join(d.bacas, "x"), "w") as f:
            f.write("x")
        rc, s = essai(argv_pose(m, d))
        vu.append(("bacas-non-vide", rc != 0 and "pas vide" in s))
        vu.append(("rien-ecrit", b.etats_avant() and lecture_fichiers(d) == orig
                   and not os.path.exists(d.journal) and b.ecritures == []))
    return all(v for _n, v in vu), vu


def c_hors_fenetre(m):
    ok = all(m.dans_fenetre(h) == a for h, a in ((0, True), (4, True), (5, False), (23, False), (12, False)))
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, argv_pose(m, d), heure=HORS_FENETRE)
        ok = ok and rc != 0 and "hors fenetre" in s and b.etats_avant()
    return ok, "fenetre"


def c_etat_refus(m):
    vu = []
    with dossier() as d:
        b = Base(desc={169: CELLULES[("/Règles", "fr")]})   # description d'une AUTRE route sur Tab 169
        rc, s = jouer(m, b, argv_blanc(d))
        vu.append(("mauvais-onglet-sql", rc != 0 and "REFUS" in s and "hors des valeurs attendues" in s))
        rc, s = jouer(m, b, ["plan", "--config", d.config, "--registre", REGISTRE, "--webconfig-size", "11"])
        vu.append(("mauvais-onglet-plan", rc != 0 and "REFUS" in s))
        rc, s = jouer(m, b, argv_pose(m, d))
        vu.append(("mauvais-onglet-pose", rc != 0 and "REFUS" in s and not os.path.exists(d.journal)))
    with dossier() as d:
        b = Base(desc={152: CELLULES[("/Règles", "fr")]})
        rc, s = jouer(m, b, argv_blanc(d))
        vu.append(("melange", rc != 0 and "REFUS" in s and "melange" in s))
    with dossier() as d:
        b = Base(guid={169: "11111111-2222-3333-4444-555555555555"})
        rc, s = jouer(m, b, argv_blanc(d))
        vu.append(("guid", rc != 0 and "REFUS" in s and "UniqueId" in s))
    with dossier() as d:
        # resx de en-US portant les valeurs d'une AUTRE langue (ru) : etat inconnu -> refuse
        with open(d.chemin(RESX_REL % "en-US"), "wb") as f:
            f.write(resx_apres(CELLULES, "ru-RU").encode("utf-8"))
        b = Base()
        rc, s = jouer(m, b, argv_blanc(d))
        vu.append(("mauvaise-langue-resx", rc != 0 and "REFUS" in s and "inconnu" in s))
    return all(v for _n, v in vu), vu


def c_retour(m):
    vu = []
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, argv_pose(m, d))
        if rc != 0:
            return False, "pose prealable rouge : " + s[-200:]
        orig = fichiers_avant()
        rc, s = jouer(m, b, argv_retour(m, d, appliquer=False))
        vu.append(("blanc", rc == 0 and "BLANC: OK" in s and b.etats_apres()
                   and lecture_fichiers(d) == fichiers_apres()))
        rc, s = jouer(m, b, argv_retour(m, d, appliquer=True, go=False))
        vu.append(("sans-go", rc != 0 and "--go absent" in s and b.etats_apres()))
        rc, s = jouer(m, b, argv_retour(m, d))
        vu.append(("retour", rc == 0 and "RETOUR ARRIERE CONSTATE" in s))
        vu.append(("base-avant-exacte", b.valeurs() == ETAT_INITIAL))
        vu.append(("fichiers-avant", lecture_fichiers(d) == orig))
        vu.append(("journal-retour", (lire_journal(d).get("retour") or {}).get("verdict") == "constate"))
        rc, s = jouer(m, b, argv_retour(m, d))
        vu.append(("deja-retourne", rc == 0 and "DEJA RETOURNE" in s))
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, argv_pose(m, d))
        p = os.path.join(d.bacas, "2shine.en-US.resx.orig")
        with open(p, "r+b") as f:
            f.seek(0)
            f.write(b"X")
        rc, s = jouer(m, b, argv_retour(m, d))
        vu.append(("sauvegarde-corrompue", rc != 0 and "REFUS" in s and "ne correspond pas" in s
                   and b.etats_apres()))
    with dossier() as d:
        # etat partiel : fichiers ecrits, base NON commitee (anciennes valeurs remises)
        b = Base()
        rc, s = jouer(m, b, argv_pose(m, d))
        b.cx.execute("UPDATE Tabs SET Description = CASE WHEN TabID IN (150, 151) THEN NULL ELSE '' END "
                     "WHERE TabID IN (148, 150, 151, 152, 169)")
        rc, s = jouer(m, b, argv_retour(m, d))
        vu.append(("partiel", rc == 0 and "RETOUR ARRIERE CONSTATE" in s
                   and lecture_fichiers(d) == fichiers_avant() and b.valeurs() == ETAT_INITIAL))
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, argv_pose(m, d))
        b.simulacre = True
        rc, s = jouer(m, b, argv_retour(m, d))
        vu.append(("simulacre", rc == 1 and "NON CONSTATE" in s and b.etats_apres()))
    return all(v for _n, v in vu), vu


def c_sddl(m):
    vu = []
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, argv_pose(m, d))
        vu.append(("fixe", rc == 0 and "POSE CONSTATE" in s))
    with dossier() as d:
        b = Base()
        etat = {"n": 0}

        def change(chemins):
            etat["n"] += 1
            return {c: ("a" * 64 if etat["n"] == 1 or not c.endswith("theme-body.ascx") else "b" * 64)
                    for c in chemins}
        rc, s = jouer(m, b, argv_pose(m, d), sddl=change)
        vu.append(("change", rc == 1 and "NON CONSTATE" in s and "SDDL modifie" in s))
    return all(v for _n, v in vu), vu


def c_normalise(m):
    vu = []
    vu.append(("crlf", m.normalise(b"a\r\nb\r\n", "x") == ("a\nb\n", True)))
    vu.append(("lf", m.normalise(b"a\nb\n", "x") == ("a\nb\n", False)))
    for nom, brut in (("cr", b"a\rb"), ("mixte", b"a\r\nb\nc"), ("bom", b"\xef\xbb\xbfa")):
        try:
            m.normalise(brut, "x")
            vu.append((nom, False))
        except SystemExit as e:
            vu.append((nom, "REFUS" in str(e)))
    return all(v for _n, v in vu), vu


def c_empreinte(m):
    ok = (m.empreinte("a\r\nb\nC") == m.empreinte("a\nb\nC") == hashlib.sha256(b"a\nb\nC").hexdigest()
          and m.empreinte(m.SOURCE) == m.empreinte_outil()
          and m.empreinte(SRC) == hashlib.sha256(SRC.encode("utf-8")).hexdigest())
    return ok, "empreinte"


def c_masque(m):
    ok = (SECRET not in m.masque("echec " + CS, CS) and "***" in m.masque("echec " + CS, CS)
          and m.masque("sans rien", CS) == "sans rien")
    return ok, "masque"


def c_select_seuls(m):
    vu = []
    for lot in ("WITH l AS (SELECT Url FROM dbo.Tabs) DELETE FROM dbo.Tabs",
                "SELECT 1; TRUNCATE TABLE dbo.Tabs",
                "SELECT * FROM dbo.Tabs INTO dbo.Copie",
                "SELECT xp_cmdshell('dir')",
                "SELECT 1; UPDATE dbo.Tabs SET Description = N'x' WHERE 1 = 1"):
        try:
            m.verifie_lot_select(lot)
            vu.append(("lot refuse " + lot[:22], False))
        except SystemExit as e:
            vu.append(("lot refuse " + lot[:22], "REFUS" in str(e)))
    for lot in ("SELECT TabID FROM dbo.Tabs", "WITH c AS (SELECT 1 AS n) SELECT n FROM c"):
        try:
            m.verifie_lot_select(lot)
            vu.append(("lot accepte " + lot[:22], True))
        except SystemExit:
            vu.append(("lot accepte " + lot[:22], False))
    for lot in ("SELECT 1; UPDATE dbo.Tabs SET Description = N'x' WHERE 1 = 1;", "",
                "UPDATE dbo.Tabs SET Description = N'x' WHERE 1 = 1",
                "SELECT Description FROM dbo.Tabs", "SELECT 1 AS n"):
        try:
            m.verifie_select_seuls(lot)
            vu.append(("refus " + lot[:20], False))
        except SystemExit as e:
            vu.append(("refus " + lot[:20], "REFUS" in str(e)))
    for lot in (m.SQL_ETAT, m.SQL_REGLAGE):
        try:
            m.verifie_select_seuls(lot)
            vu.append(("accepte " + lot[:20], True))
        except SystemExit as e:
            vu.append(("accepte " + lot[:20], False))
    try:
        m.verifie_forme_etapes([{"label": "x", "collect": "affected", "sql": "DELETE FROM dbo.Tabs", "params": {}}])
        vu.append(("forme-refusee", False))
    except SystemExit as e:
        vu.append(("forme-refusee", "REFUS" in str(e)))
    try:
        m.verifie_forme_etapes([{"label": "x", "collect": "affected", "sql": m.SQL_POSE,
                                 "params": {"@apres": "Description"}}])   # mot present DANS le SQL
        vu.append(("interpole-refuse", False))
    except SystemExit as e:
        vu.append(("interpole-refuse", "REFUS" in str(e)))
    try:
        m.verifie_forme_etapes(m.etapes_pose(CELLULES))
        vu.append(("etapes-ok", True))
    except SystemExit:
        vu.append(("etapes-ok", False))
    return all(v for _n, v in vu), vu


def c_harnais(m):
    ok = (m.PS_ECRIVAIN.count("$tx.Commit()") == 1
          and 'if ([string]$plan.mode -eq "commit") { $tx.Commit(); $mode = "commit" }' in m.PS_ECRIVAIN
          and '$tx.Rollback(); $mode = "rollback"' in m.PS_ECRIVAIN
          and m.PS_ECRIVAIN.count("$tx.Rollback()") == 2
          and "BeginTransaction([System.Data.IsolationLevel]::ReadUncommitted)" in m.PS_LECTEUR
          and m.PS_LECTEUR.count("$tx.Rollback()") == 1 and "Commit()" not in m.PS_LECTEUR
          and "W282_CS" in m.PS_LECTEUR and "W282_CS" in m.PS_ECRIVAIN)
    return ok, "harnais"


# ------------------------------------------------------------------ mutants
mutant("cible-autre", "WEB_CONFIG_ATTENDU = 76373       #", "WEB_CONFIG_ATTENDU = 76400       #")
mutant("registre-sans-empreinte",
       "    if sha != REGISTRE_SHA or len(norm) != REGISTRE_OCTETS or blob != REGISTRE_BLOB:",
       "    if False:")
mutant("ascx-appel-ancien",
       "     '    LocalizeMetaTag(\"description\", \"Meta.Description.Tab\" + PortalSettings.ActiveTab.TabID, '\n"
       "     '\"Meta.Description\");\\n'),\n",
       "     '    LocalizeMetaTag(\"description\", \"Meta.Description\");\\n'),\n")
mutant("ascx-sans-fallback",
       "     \"        if (string.IsNullOrWhiteSpace(s) && fallbackKey != null) { s = CultureString(fallbackKey); }\\n\"\n",
       "     \"\"\n")
mutant("resx-valeur-autre-langue",
       "% (CLE_TAB % tab, escape(cellules[(route, lang)])))",
       "% (CLE_TAB % tab, escape(cellules[(route, \"en\")])))")
mutant("resx-sans-echappement",
       "% (CLE_TAB % tab, escape(cellules[(route, lang)])))",
       "% (CLE_TAB % tab, cellules[(route, lang)]))")
mutant("resx-bloc-non-verifie",
       '    if apres_lf.count(bloc) != 1 or apres_lf.replace(bloc, "", 1) != avant_lf:',
       "    if False:")
mutant("plan-mauvaise-langue", '"en": "en-US", "ru": "ru-RU"', '"en": "ru-RU", "ru": "ru-RU"')
mutant("plan-mauvais-onglet",
       '("/Argumentation", 169, "29b81c4d-8f1b-4b8b-ab38-48a5b622bfd6", "Argumentation"),',
       '("/Argumentation", 152, "29b81c4d-8f1b-4b8b-ab38-48a5b622bfd6", "Argumentation"),')
mutant("etat-valeur-quelconque-acceptee", '            elif v == cellules[(route, "fr")]:', "            elif True:")
mutant("etat-identite-ignoree", '        if (r.get("UniqueId") or "").lower() != guid.lower():', "        if False:")
mutant("blanc-commit", '        data = run_ecriture(cs, "rollback", steps)\n    except SystemExit as e:',
       '        data = run_ecriture(cs, "commit", steps)\n    except SystemExit as e:')
mutant("blanc-sans-copie", "            ecrit_sur_place(str(copie), apres_brut)", "            pass")
mutant("pose-sans-reservation",
       "    reserve_journal(args.journal, journal)   # creation exclusive AVANT toute ecriture", "    None")
mutant("deja-pose-inerte",
       '    if etat_sql == "apres" and etat_f == "apres":\n        print("DEJA POSE: rien a faire (onglets=apres ; fichiers=apres)")\n        return 0\n',
       "    if False:\n        print(\"DEJA POSE: rien a faire (onglets=apres ; fichiers=apres)\")\n        return 0\n", 2)
mutant("pose-etat-apres-non-exige",
       '    constatee = (not motifs_final and data.get("mode") == "commit"\n'
       '                 and etat_lu == "apres" and etat_f_lu == "apres")',
       '    constatee = (not motifs_final and data.get("mode") == "commit")')
mutant("go-inerte", "    if not args.go:", "    if False:")
mutant("lane-autorisation", '    if doc.get("lane") != LANE:', "    if False:")
mutant("blob-non-compare", '    if doc.get("blob") != blob:', "    if False:")
mutant("par-sans-controle", '    if doc.get("par") != "ai-01":', "    if False:")
mutant("feu-vert-sans-forme", '    if not _RE_FEU_VERT.match(doc.get("feu_vert") or ""):', "    if False:")
mutant("siege-sans-controle", "    if hote() != args.lane:", "    if False:")
mutant("webconfig-sans-epingle", "    if lue != epinglee:", "    if False:", 2)
mutant("journal-absent",
       '    if not chemin:\n        return ["--journal absent : aucune trace de pose ecrite"]',
       '    if False:\n        return ["--journal absent : aucune trace de pose ecrite"]')
mutant("journal-deja-present",
       '    if p.exists():\n        return ["journal deja present : %s n\'est pas ecrase" % p.name]',
       '    if False:\n        return ["journal deja present : %s n\'est pas ecrase" % p.name]')
mutant("journal-en-depot",
       '    if dans_git(p):\n        return ["journal dans un depot git : %s" % p.name]',
       '    if False:\n        return ["journal dans un depot git : %s" % p.name]')
mutant("bacas-sans-garde", "        ecarts += garde_bacas(args.bacas, racine_servie)", "        pass")
mutant("fenetre-inerte", "    return FENETRE[0] <= heure < FENETRE[1]", "    return True")
mutant("retour-blanc-commit",
       '                data = run_ecriture(cs, "rollback", steps)\n',
       '                data = run_ecriture(cs, "commit", steps)\n')
mutant("retour-null-en-vide",
       '        if e.get("avant_null"):\n            sql_set, sql_compte = SQL_RETOUR_NULL, SQL_COMPTE_NULL',
       '        if False:\n            sql_set, sql_compte = SQL_RETOUR_NULL, SQL_COMPTE_NULL')
mutant("retour-sans-verif-sauvegarde",
       '        if hashlib.sha256(brut).hexdigest() != fiches[rel]["sha256_brut"]:',
       "        if False:")
mutant("retour-etat-sans-controle",
       '    constate = (not motifs_final and etat_sql_lu == "avant" and etat_f_lu == "avant"\n'
       '                and data.get("mode") == "commit")',
       '    constate = (not motifs_final and data.get("mode") == "commit")')
mutant("sddl-ignore",
       "    if droits_changes:\n        motifs_final.append(\"SDDL modifie par l'ecriture : \"",
       "    if False:\n        motifs_final.append(\"SDDL modifie par l'ecriture : \"")
mutant("normalise-mixte-accepte", '    if crlf and b"\\n" in sans_crlf:', "    if False:")
mutant("empreinte-crlf",
       '    return hashlib.sha256(texte.replace("\\r\\n", "\\n").encode("utf-8")).hexdigest()',
       '    return hashlib.sha256(texte.encode("utf-8")).hexdigest()')
mutant("masque-inerte", "    if m and m.group(1):", "    if False:")
mutant("select-seuls-inerte", "    if _MOTS_ECRITURE.search(lot):", "    if False:")
mutant("lecture-tout-lot", "    if sql not in LOTS_LECTURE:", "    if False:")
mutant("liste-formes-large", '        if s["sql"] not in FORMES_ECRITURE:', "        if False:")
mutant("harnais-commit-toujours",
       'if ([string]$plan.mode -eq "commit") { $tx.Commit(); $mode = "commit" }',
       'if ($true) { $tx.Commit(); $mode = "commit" }')
mutant("harnais-lecture-commit", "BeginTransaction([System.Data.IsolationLevel]::ReadUncommitted)", "BeginTransaction()")
mutant("harnais-ecrivain-sans-rollback-mode", '$tx.Rollback(); $mode = "rollback"', '$mode = "rollback"')

tue("constantes", "cible-autre")
tue("registre", "registre-sans-empreinte")
tue("patch_ascx", "ascx-appel-ancien", "ascx-sans-fallback")
tue("patch_resx", "resx-valeur-autre-langue", "resx-sans-echappement", "resx-bloc-non-verifie")
tue("plan", "plan-mauvaise-langue", "plan-mauvais-onglet")
tue("blanc", "blanc-commit", "blanc-sans-copie")
tue("pose", "pose-sans-reservation", "deja-pose-inerte", "pose-etat-apres-non-exige")
tue("gardes", "go-inerte", "lane-autorisation", "blob-non-compare", "par-sans-controle",
    "feu-vert-sans-forme", "siege-sans-controle", "webconfig-sans-epingle", "journal-absent",
    "journal-deja-present", "journal-en-depot", "bacas-sans-garde")
tue("hors_fenetre", "fenetre-inerte")
tue("etat_refus", "etat-valeur-quelconque-acceptee", "etat-identite-ignoree")
tue("retour", "retour-blanc-commit", "retour-null-en-vide", "retour-sans-verif-sauvegarde",
    "retour-etat-sans-controle")
tue("sddl", "sddl-ignore")
tue("normalise", "normalise-mixte-accepte")
tue("empreinte", "empreinte-crlf")
tue("masque", "masque-inerte")
tue("select_seuls", "select-seuls-inerte", "lecture-tout-lot", "liste-formes-large")
tue("harnais", "harnais-commit-toujours", "harnais-lecture-commit", "harnais-ecrivain-sans-rollback-mode")

VERIFS = [("constantes", c_constantes), ("registre", c_registre), ("patch_ascx", c_patch_ascx),
          ("patch_resx", c_patch_resx), ("plan", c_plan), ("inventaire", c_inventaire),
          ("blanc", c_blanc), ("pose", c_pose), ("gardes", c_gardes), ("hors_fenetre", c_hors_fenetre),
          ("etat_refus", c_etat_refus), ("retour", c_retour), ("sddl", c_sddl),
          ("normalise", c_normalise), ("empreinte", c_empreinte), ("masque", c_masque),
          ("select_seuls", c_select_seuls), ("harnais", c_harnais)]


def protege(verif):
    def enveloppe(m):
        try:
            return verif(m)
        except SystemExit as e:
            return False, "SystemExit: " + str(e)[:200]
        except Exception as e:   # noqa: BLE001 -- le banc rapporte, il ne s'arrete pas
            return False, "exception %r" % (e,)
    return enveloppe


def main():
    verts, rouges, tues, problemes = 0, 0, set(), []
    for nom, verif in VERIFS:
        ok, detail = protege(verif)(instrument())
        if ok:
            verts += 1
        else:
            problemes.append("VERT attendu, ROUGE lu : %s -- %s" % (nom, detail))
            continue
        for mut in getattr(verif, "exerce", ()):
            tues.add(mut)
        for mut in LIAISON.get(nom, []):
            try:
                src_m = mute(mut)
                mod_m = instrument(src_m)
            except SystemExit as e:   # mutant mal forme : l'aiguille ne se lit plus dans l'outil
                problemes.append("MUTANT MAL FORME : %s (vu par %s) -- %s" % (mut, nom, str(e)[:160]))
                continue
            okm, detailm = protege(verif)(mod_m)
            if okm:
                problemes.append("MUTANT SURVIVANT : %s (vu par %s) -- %s" % (mut, nom, str(detailm)[-240:]))
            else:
                rouges += 1
                tues.add(mut)
    for o in sorted(set(MUT) - tues):
        problemes.append("MUTANT SANS VERIFICATION VERTE : %s" % o)
    print("OUTIL: %d octets (LF), sha256 %s" % (len(SRC.encode("utf-8")), hashlib.sha256(SRC.encode("utf-8")).hexdigest()))
    print("BANC: %d/%d verifications OK | mutants tues %d/%d" % (verts, len(VERIFS), len(tues), len(MUT)))
    for p in problemes:
        print("  ROUGE: " + p)
    return 0 if verts == len(VERIFS) and not problemes else 1


if __name__ == "__main__":
    sys.exit(main())