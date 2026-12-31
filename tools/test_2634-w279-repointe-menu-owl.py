#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc hors ligne de tools/2634-w279-repointe-menu-owl.py (W2-79, #2634) -- bibliotheque standard seule.

Aucune base, aucun reseau. La base est une table `Tabs` SQLite en memoire (trois lignes : l'onglet,
un autre onglet de meme URL, une ligne supprimee de meme nom) qui joue le SQL MEME de l'outil, avec
les regles du harnais PowerShell : une etape qui lit autre chose que son attendu annule la
transaction. Le site est une table stricte URL -> reponse (une URL non prevue fait echouer la
verification).

Ce banc ne joue PAS le PowerShell. Que le harnais reel annule bien sur un ecart a ete joue sur la
base servie le 19/12/2026 (`blanc`, `blanc --simuler-ecart` : voir la fiche). Ici le harnais est
imite ; trois harnais defectueux servent a voir ce que le verdict de l'outil, cote Python, voit
quand le harnais ne joue pas son role (`mente` : n'annule jamais ; `sans_effet` : dit avoir ecrit ;
`simulacre` : rend les nombres attendus sans toucher la base -- le cas du lanceur qui ecrit dans
une autre base que celle que lit le temoin).

Chaque verification est jouee sur l'outil tel quel (doit etre VERT), puis sur une version mutee de
la ligne qu'elle regarde (doit etre ROUGE) : un mutant qui survit accuse le banc, pas l'outil. Un
mutant n'est credite tue que par une verification verte sur l'outil sain.

    python -I tools/test_2634-w279-repointe-menu-owl.py
"""
import contextlib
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

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "2634-w279-repointe-menu-owl.py")
with open(OUTIL, encoding="utf-8", newline="") as f:
    SRC = f.read().replace("\r\n", "\n")

# Attentes du banc, ecrites ici et non lues dans l'outil : l'outil doit les retrouver.
AVANT = "http://argumentum.games/argumentum_fallacies.owl"
APRES = "https://argumentumgames.github.io/Argumentum/docs/ontology/"
GUID = "36d80458-2821-4e8d-8b09-1f5792c6ec10"
BASE = "https://www.argumentum.games"
CHEMIN = "/Argumentation/Ontologie-fallacieuse"
LANGS = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
COPIES = ("/argumentum_fallacies.owl", "/argumentum_virtues.owl")
SECRET = "SECRETW279"
CS = "Server=(local);Database=x;User ID=u;Password=" + SECRET + ";"
FEU = "https://github.com/ArgumentumGames/Argumentum/issues/2634#issuecomment-1"
H0 = datetime.timezone.utc
EN_FENETRE = datetime.datetime(2026, 12, 20, 0, 2, 0, tzinfo=H0)
CONCURRENT = "https://example.org/modifie-par-un-autre"
COLS = ("TabID", "PortalID", "TabName", "Url", "CultureCode", "IsDeleted", "UniqueId",
        "LastModifiedOnDate", "LastModifiedByUserID")
ENTIERS = ("TabID", "PortalID", "IsDeleted", "LastModifiedByUserID")
MODELE = dict(TabID=171, PortalID=1, TabName="Ontologie fallacieuse", Url=AVANT, CultureCode=None,
              IsDeleted=0, UniqueId=GUID, LastModifiedOnDate="02/14/2024 13:40:42", LastModifiedByUserID=1)
AUTRE = dict(MODELE, TabID=172, TabName="Autre onglet", UniqueId="11111111-2222-3333-4444-555555555555")
SUPPRIMEE = dict(MODELE, TabID=173, IsDeleted=1, UniqueId="66666666-7777-8888-9999-000000000000")
ETAPES = ["remplace", "relit-cible", "controle-inverse", "relit-residu"]

MUT = {}       # nom -> (aiguille, remplacement, nombre d'occurrences attendu)
LIAISON = {}   # verification -> [mutants qu'elle doit tuer]


def mutant(nom, aiguille, remplacement, n=1):
    assert nom not in MUT, nom
    MUT[nom] = (aiguille, remplacement, n)


def tue(verification, *mutants):
    LIAISON.setdefault(verification, []).extend(mutants)


# ------------------------------------------------------------------ la base et le site, en memoire
class Ecart(Exception):
    pass


def texte(cle, v):
    if v is None:
        return None
    if cle == "IsDeleted":
        return "True" if v else "False"
    return str(v)


def attendue(**changements):
    """La ligne de l'onglet telle que le harnais la rendrait, avec les seuls champs changes."""
    return {c: texte(c, v) for c, v in dict(MODELE, **changements).items()}


def attendue_autre():
    """La ligne de l'autre onglet (172), qui ne doit jamais changer."""
    return dict(attendue(), TabID="172", TabName="Autre onglet", UniqueId=AUTRE["UniqueId"])


def lie(cx, sql, params):
    """sqlite3 nomme un parametre SANS son prefixe (`tab` pour `@tab` : lu sur le Python du banc) ;
    un parametre que le SQL ne nomme plus est ignore, comme par SqlClient."""
    gardes = {k: v for k, v in params.items() if k in sql}
    try:
        return cx.execute(sql, {k[1:]: v for k, v in gardes.items()})
    except sqlite3.ProgrammingError:
        return cx.execute(sql, gardes)


class Base:
    """Trois lignes de `Tabs` et le reglage de cache ; en sortie, ce que rend le harnais de l'outil."""

    def __init__(self, url=AVANT, **ecarts):
        self.cx = sqlite3.connect(":memory:", isolation_level=None)
        self.cx.create_function("GETDATE", 0, lambda: EN_FENETRE.strftime("%Y-%m-%d %H:%M:%S"))
        self.cx.execute("CREATE TABLE Tabs (%s)" % ", ".join(
            "%s %s" % (c, "INTEGER" if c in ENTIERS else "TEXT") for c in COLS))
        for modele in (MODELE, AUTRE, SUPPRIMEE):
            r = dict(modele, Url=url)
            if modele is MODELE:
                r.update(ecarts)
            self.cx.execute("INSERT INTO Tabs VALUES (%s)" % ",".join("?" * len(COLS)), [r[c] for c in COLS])
        self.cx.execute("CREATE TABLE HostSettings (SettingName TEXT, SettingValue TEXT)")
        self.cx.execute("INSERT INTO HostSettings VALUES ('PerformanceSetting', '3')")
        self.garde_lecture = None
        self.garde_forme = None
        self.avant_transaction = None    # crochet : la base change entre le pre-controle et la transaction
        self.mente = False               # harnais qui n'annule jamais
        self.sans_effet = False          # harnais qui dit avoir ecrit
        self.simulacre = False           # harnais qui rend les nombres attendus sans toucher la base
        self.ecritures = []              # (mode, etiquettes) des transactions jouees jusqu'au bout
        self.perd_resultat = None        # "commit" | "rollback" : la transaction est jouee, la sortie du harnais manque
        self.annule = False              # le harnais annule (ROLLBACK) puis ne rend pas de resultat
        self.resultats = None            # int : nombre d'entrees rendues (liste tronquee)
        self.etiquettes = None           # labels substitues, meme longueur : entrees mal etiquetees

    def _lignes(self, sql, params=None):
        cur = lie(self.cx, sql.replace("dbo.", ""), params or {})
        noms = [d[0] for d in cur.description]
        return [{n: texte(n, v) for n, v in zip(noms, r)} for r in cur.fetchall()]

    def ligne(self, tab=171):
        return self._lignes("SELECT * FROM dbo.Tabs WHERE TabID = %d" % tab)[0]

    def select(self, cs, sql):
        self.garde_lecture(sql)
        return [self._lignes(lot) for lot in (s.strip() for s in sql.split(";")) if lot]

    def ecriture(self, cs, mode, steps):
        self.garde_forme(steps)
        if self.avant_transaction:
            self.avant_transaction(self)
        self.cx.execute("BEGIN")
        res = []
        try:
            for s in steps:
                coll = s["collect"]
                e = {"label": s["label"], "collect": coll}
                sql = s["sql"]
                if self.simulacre or (self.sans_effet and not sql.lstrip().upper().startswith("SELECT")):
                    if coll == "verdict":
                        e["value"] = str(s["attendu"])
                    else:
                        e["affected"] = s["attendu"]
                else:
                    cur = lie(self.cx, sql.replace("dbo.", ""), s.get("params") or {})
                    if coll == "verdict":
                        v = cur.fetchone()[0]
                        e["value"] = None if v is None else str(v)
                    elif coll == "rows":
                        noms = [d[0] for d in cur.description]
                        e["rows"] = [{n: texte(n, v) for n, v in zip(noms, r)} for r in cur.fetchall()]
                    else:
                        e["affected"] = cur.rowcount
                if "attendu" in s and not self.mente:
                    lu = e.get("value") if coll == "verdict" else (len(e["rows"]) if coll == "rows" else e["affected"])
                    if str(lu) != str(s["attendu"]):
                        raise Ecart("W279: REFUS -- etape '%s' : %s lu, %s attendu" % (s["label"], lu, s["attendu"]))
                res.append(e)
            jeu = "rollback" if self.annule else mode
            self.cx.execute("COMMIT" if jeu == "commit" else "ROLLBACK")
            self.ecritures.append((jeu, [e["label"] for e in res]))
            if self.resultats is not None:
                res = res[:self.resultats]
            if self.etiquettes is not None:
                res = [dict(e, label=lab) for e, lab in zip(res, self.etiquettes)]
            if self.perd_resultat == mode or self.annule:
                raise SystemExit("ECRITURE ECHOUEE (rc=1): la sortie du harnais est absente")
            return {"ok": True, "mode": mode, "results": res}
        except Ecart as e:
            self.cx.execute("ROLLBACK")
            raise SystemExit("ECRITURE ANNULEE: " + str(e))   # ce que run_ecriture leve pour l'outil
        except Exception:
            self.cx.execute("ROLLBACK")
            raise


class Dossier:
    """Un faux web.config de taille commandee et un chemin de journal, hors de tout depot."""

    def __init__(self, tmp):
        self.tmp = tmp
        self.config = os.path.join(tmp, "web.config")
        self.taille(11)
        self.journal = os.path.join(tmp, "pose.json")

    def taille(self, n):
        with open(self.config, "wb") as f:
            f.write(b"x" * n)


@contextlib.contextmanager
def dossier():
    tmp = tempfile.mkdtemp(prefix="w279-banc-")
    try:
        yield Dossier(tmp)
    finally:
        shutil.rmtree(tmp)


def lire_journal(d):
    if not os.path.exists(d.journal):
        return {}
    with open(d.journal, encoding="utf-8") as f:
        return json.load(f)


def ancre(href, libelle, fois=2):
    return ("<li class=\"nav-item nav-171 last inactive\">\n <a class=\"dropdown-item\" target='_self' "
            "href='%s'>%s</a>\n </li>" % (href, libelle)) * fois


def site(href, location, code=200):
    t = {BASE + "/" + ("" if lg == "fr" else lg): (code, {}, ancre(href, "lib " + lg).encode("utf-8"))
         for lg in LANGS}
    t[BASE + CHEMIN] = (302, {"location": location}, b"")
    t[APRES] = (200, {"content-type": "text/html; charset=utf-8"},
                "<title>Argumentum — OWL ontologies</title>".encode("utf-8"))
    for c in COPIES:
        t[BASE + c] = (200, {}, b"")
    return t


def lecteur(t):
    appels = []

    def lire(url, suivre=True, methode="GET"):
        appels.append((url, suivre, methode))
        if url not in t or methode not in ("GET", "HEAD"):
            raise AssertionError("URL ou methode non prevue : %s %s" % (methode, url))
        code, ent, corps = t[url]
        return code, dict(ent), corps if methode == "GET" else b"", url
    return lire, appels


# ------------------------------------------------------------------ l'instrument
def instrument(src=SRC):
    m = types.ModuleType("w279")
    exec(compile(src, OUTIL, "exec"), m.__dict__)
    m.SOURCE = src
    return m


def mute(nom):
    aiguille, remplacement, n = MUT[nom]
    vu = SRC.count(aiguille)
    if vu != n:
        raise SystemExit("MUTANT MAL FORME: %s -- %d occurrence(s) de l'aiguille, %d attendue(s)" % (nom, vu, n))
    return SRC.replace(aiguille, remplacement)


def autorisation(m, **ecarts):
    doc = {"lane": "myia-web2", "feu_vert": FEU, "par": "ai-01", "blob": m.empreinte(m.SOURCE)}
    doc.update(ecarts)
    return json.dumps(doc)


def argv_pose(m, d, go=True, aut="defaut", taille="11", journal="defaut", extra=()):
    argv = ["pose", "--config", d.config] + (["--go"] if go else [])
    if aut is not None:
        argv += ["--autorisation", autorisation(m) if aut == "defaut" else aut]
    if taille is not None:
        argv += ["--webconfig-size", taille]
    if journal is not None:
        argv += ["--journal", d.journal if journal == "defaut" else journal]
    return argv + list(extra)


def sans_base(chemin):
    raise AssertionError("ce mode ne lit aucune base (web.config demande : %s)" % chemin)


def jouer(m, base, argv, heure=EN_FENETRE, siege="myia-web2"):
    """Joue `main(argv)` sur la base en memoire ; rend (code de retour, sortie complete)."""
    base.garde_lecture = m.verifie_select_seuls
    base.garde_forme = m.verifie_forme_etapes
    m.run_select = base.select
    m.run_ecriture = base.ecriture
    m.lire_connection_string = lambda chemin: CS
    m.maintenant = lambda: heure
    m.hote = lambda: siege
    buf = io.StringIO()
    rc, message = 0, ""
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            rc = m.main(argv)
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)
            message = e.code + "\n" if isinstance(e.code, str) else ""
    return rc, buf.getvalue() + message


def change_entre_temps(b):
    """Un autre acteur reecrit la ligne apres le pre-controle de l'outil, avant sa transaction."""
    b.cx.execute("UPDATE Tabs SET Url = ? WHERE TabID = 171", (CONCURRENT,))


def leve_oserror(message="PermissionError simulee : dossier du journal en lecture seule"):
    """Remplace `_ouvrir` de l'outil : toute ouverture echoue."""
    def ouvrir(*a, **k):
        raise PermissionError(13, message)
    return ouvrir


def echec_apres(n, exc):
    """Laisse passer n ouvertures reelles du journal, puis leve `exc` : la reserve s'ecrit, la reecriture non."""
    etat = {"n": 0}

    def ouvrir(chemin, mode, **k):
        etat["n"] += 1
        if etat["n"] > n:
            raise exc
        k.setdefault("encoding", "utf-8")   # comme `_ouvrir` de l'outil : le journal est ecrit en UTF-8
        return open(chemin, mode, **k)
    return ouvrir


# ------------------------------------------------------------------ verifications (outil sain : VERT)
def c_constantes(m):
    return (m.AVANT == AVANT and m.APRES == APRES and m.GUID == GUID and m.TAB == 171 and m.PORTAL == 1
            and m.FENETRE == (0, 5) and m.LANE == "myia-web2" and m.CHEMIN == CHEMIN
            and tuple(m.LANGS) == LANGS and tuple(m.COPIES) == COPIES), "constantes"


def c_selftest(m):
    with contextlib.redirect_stdout(io.StringIO()):
        total, ok = m.selftest()
    return total[0] == ok[0] and total[0] >= 48, "selftest %d/%d" % (ok[0], total[0])


def c_selftest_voit(m):
    """L'auto-test de l'outil doit voir lui-meme un outil mute (neuf gardes, liste fermee)."""
    vu = []
    for nom in ("fenetre-inerte", "empreinte-crlf", "garde-source-absente", "identite-toleree", "colonne-en-plus",
                "harnais-commit-toujours", "longueur-non-controlee", "lecture-tout-lot", "ordre-non-controle"):
        try:
            mut_src = mute(nom)
        except SystemExit:
            vu.append((nom, 0, 0))      # ligne absente de l'outil : mutant impossible -> cette verification rougit
            continue
        with contextlib.redirect_stdout(io.StringIO()):
            total, ok = instrument(mut_src).selftest()
        vu.append((nom, ok[0], total[0]))
    return all(ok < total for _n, ok, total in vu), vu


c_selftest_voit.exerce = ("fenetre-inerte", "empreinte-crlf", "garde-source-absente", "identite-toleree",
                          "colonne-en-plus", "harnais-commit-toujours", "longueur-non-controlee",
                          "lecture-tout-lot", "ordre-non-controle")   # mutants que CETTE verification tue elle-meme


def c_lecture(m):
    with dossier() as d:
        rc, s = jouer(m, Base(), ["lecture", "--config", d.config])
    return (rc == 0 and "etat=avant" in s and "AUTRES ONGLETS A URL .owl : 2" in s and "TabID=171 " in s
            and "TabID=172 " in s and "TabID=173" not in s and "60 min" in s and SECRET not in s
            and APRES not in s), s[-300:]


def c_blanc(m):
    """A blanc : le plan complet, TOUJOURS annule -- meme lance avec --go et une autorisation valide."""
    vu = []
    with dossier() as d:
        for argv in (["blanc", "--config", d.config], ["blanc"] + argv_pose(m, d)[1:]):
            b = Base()
            rc, s = jouer(m, b, argv)
            vu.append((rc == 0 and "BLANC: OK" in s
                       and "remplace=1 relit-cible=1 controle-inverse=0 relit-residu=0" in s
                       and b.ligne() == attendue() and b.ligne(172)["Url"] == AVANT
                       and b.ecritures == [("rollback", ETAPES)] and not os.path.exists(d.journal)
                       and SECRET not in s, rc))
    return all(v for v, _rc in vu), "rc=%s" % [rc for _v, rc in vu]


def c_pose(m):
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, argv_pose(m, d))
        j = lire_journal(d)
    l = b.ligne()
    ok = (rc == 0 and "POSE CONSTATE" in s and l == attendue(Url=APRES)
          and b.ligne(172) == attendue_autre()
          and b.ecritures == [("commit", ETAPES)]
          and j.get("mode") == "pose" and j["avant"]["Url"] == AVANT and j["apres"]["Url"] == APRES
          and j["autorisation"]["feu_vert"] == FEU and j["empreinte_outil"] == m.empreinte(m.SOURCE)
          and "non vide par cet outil" in s and SECRET not in s + json.dumps(j))
    return ok, "rc=%s ecritures=%s" % (rc, b.ecritures)


def c_horodatage(m):
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, argv_pose(m, d, extra=["--horodater"]))
    return (rc == 0 and b.ligne() == attendue(Url=APRES, LastModifiedOnDate="2026-12-20 00:02:00",
                                              LastModifiedByUserID=-1) and b.ligne(172) == attendue_autre()), \
        "rc=%s %s %s" % (rc, b.ligne()["LastModifiedOnDate"], b.ligne()["LastModifiedByUserID"])


def c_course(m):
    """La ligne change entre le pre-controle et la transaction : rien n'est ecrit, l'autre valeur survit."""
    with dossier() as d:
        b = Base()
        b.avant_transaction = change_entre_temps
        rc, s = jouer(m, b, argv_pose(m, d))
        journal = os.path.exists(d.journal)
    ok = rc != 0 and "ECRITURE ANNULEE" in s and "remplace" in s and b.ligne()["Url"] == CONCURRENT and not journal
    return ok, "rc=%s url=%s" % (rc, b.ligne()["Url"])


def c_derogee(m):
    """Une ligne qui n'est plus exactement la ligne relevee : refus AVANT la base, rien n'est ecrit."""
    vu = []
    for ecarts in ({"TabName": "Autre"}, {"PortalID": 2}, {"IsDeleted": 1}, {"CultureCode": "fr-FR"},
                   {"UniqueId": "000080458-2821-4e8d-8b09-1f5792c6ec10"}, {"Url": CONCURRENT}):
        with dossier() as d:
            b = Base(**ecarts)
            rc, s = jouer(m, b, argv_pose(m, d))
        intacte = b.ligne()["Url"] == ecarts.get("Url", AVANT) and b.ligne()["LastModifiedOnDate"] == MODELE["LastModifiedOnDate"]
        vu.append((sorted(ecarts)[0], rc != 0 and "REFUS" in s and intacte and b.ecritures == []))
    return all(v for _n, v in vu), vu


def c_deja_pose(m):
    with dossier() as d:
        b = Base(url=APRES)
        rc, s = jouer(m, b, argv_pose(m, d))
        journal = os.path.exists(d.journal)
    return rc == 0 and "DEJA POSE" in s and b.ligne()["Url"] == APRES and b.ecritures == [] and not journal, "rc=%s" % rc


def c_gardes(m):
    """Seize refus, tous AVANT la base : aucune transaction n'est jouee."""
    refus = []

    def cas(nom, argv=None, siege="myia-web2", preparer=None, journal_apres=None):
        with dossier() as d:
            if preparer:
                preparer(d)
            b = Base()
            rc, s = jouer(m, b, argv(d) if argv else argv_pose(m, d), siege=siege)
            ok = (rc != 0 and "REFUS" in s and b.ligne() == attendue() and b.ecritures == []
                  and (journal_apres is None or journal_apres(d)) and SECRET not in s)
        if not ok:
            refus.append((nom, rc, s[-200:]))

    cas("sans --go", lambda d: argv_pose(m, d, go=False))
    cas("autorisation absente", lambda d: argv_pose(m, d, aut=None))
    cas("autorisation : lane", lambda d: argv_pose(m, d, aut=autorisation(m, lane="autre")))
    cas("autorisation : autre adresse", lambda d: argv_pose(m, d, aut=autorisation(m, feu_vert="https://example.com/x")))
    cas("autorisation : issue sans commentaire", lambda d: argv_pose(m, d, aut=autorisation(
        m, feu_vert="https://github.com/ArgumentumGames/Argumentum/issues/2634")))
    cas("autorisation : signataire", lambda d: argv_pose(m, d, aut=autorisation(m, par="web2")))
    cas("autorisation : autre blob", lambda d: argv_pose(m, d, aut=autorisation(m, blob="0" * 64)))
    cas("autorisation : pas du JSON", lambda d: argv_pose(m, d, aut="{ pas du json"))
    cas("--lane autre", lambda d: argv_pose(m, d, extra=["--lane", "autre"]))
    cas("--lane autre, depuis ce siege-la", lambda d: argv_pose(m, d, extra=["--lane", "autre"]), siege="autre")
    cas("autre siege", siege="autre-siege")
    cas("web.config : taille", preparer=lambda d: d.taille(12))
    cas("web.config : sans epingle", lambda d: argv_pose(m, d, taille=None))
    cas("journal absent", lambda d: argv_pose(m, d, journal=None))

    def existant(d):
        with open(d.journal, "wb") as f:
            f.write(b"ancien")
    cas("journal deja present", preparer=existant,
        journal_apres=lambda d: open(d.journal, "rb").read() == b"ancien")

    def en_depot(d):
        depot = os.path.join(d.tmp, "depot")
        os.makedirs(os.path.join(depot, ".git"))
        d.journal = os.path.join(depot, "pose.json")
    cas("journal dans un depot git", preparer=en_depot, journal_apres=lambda d: not os.path.exists(d.journal))
    return not refus, refus


def c_hors_fenetre(m):
    vu = []
    for heure, pose in ((datetime.datetime(2026, 12, 20, 5, 0, 0, tzinfo=H0), False),
                        (datetime.datetime(2026, 12, 19, 13, 0, 0, tzinfo=H0), False),
                        (datetime.datetime(2026, 12, 19, 23, 59, 59, tzinfo=H0), False),
                        (datetime.datetime(2026, 12, 20, 0, 0, 0, tzinfo=H0), True),
                        (datetime.datetime(2026, 12, 20, 4, 59, 59, tzinfo=H0), True)):
        with dossier() as d:
            b = Base()
            rc, s = jouer(m, b, argv_pose(m, d), heure=heure)
        attendu = "POSE CONSTATE" if pose else "hors fenetre"
        vu.append((heure.strftime("%H:%M:%S"), attendu in s and b.ligne()["Url"] == (APRES if pose else AVANT)))
    return all(v for _h, v in vu), vu


def c_menteur(m):
    """Un harnais qui n'annule pas sur un ecart : le verdict Python de l'outil doit le voir."""
    with dossier() as d:
        b = Base()
        b.mente = True
        b.avant_transaction = change_entre_temps
        rc, s = jouer(m, b, ["blanc", "--config", d.config])
    return rc != 0 and "ECART APRES LA TRANSACTION" in s and b.ligne()["Url"] == CONCURRENT, "rc=%s %s" % (rc, s[-200:])


def c_garde_ecart(m):
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, ["blanc", "--simuler-ecart", "--config", d.config])
        b2 = Base()
        b2.mente = True
        rc2, s2 = jouer(m, b2, ["blanc", "--simuler-ecart", "--config", d.config])
    return (rc == 0 and "garde d'ecart : JOUE" in s and "simu-ecart" in s and b.ligne() == attendue()
            and rc2 != 0 and "GARDE INERTE" in s2 and b2.ligne() == attendue()), "rc=%s rc2=%s" % (rc, rc2)


def c_non_constatee(m):
    """Le harnais dit que tout s'est passe comme prevu sans rien ecrire (ou en ecrivant mal) :
    la pose n'est pas declaree constatee."""
    vu = []
    for reglage in ({"simulacre": True}, {"mente": True, "sans_effet": True}):
        with dossier() as d:
            b = Base()
            for cle, val in reglage.items():
                setattr(b, cle, val)
            rc, s = jouer(m, b, argv_pose(m, d))
            j = lire_journal(d)
        vu.append((sorted(reglage)[0], rc == 1 and "POSE NON CONSTATE" in s and "retour arriere" in s
                   and b.ligne()["Url"] == AVANT and j.get("apres", {}).get("Url") == AVANT))
    return all(v for _n, v in vu), vu


def c_journal_reserve(m):
    """Le journal est cree AVANT la transaction : present et marque RESERVE quand la base s'ouvre,
    puis complete avec l'etat relu (verdict, apres, sans la consigne de relecture)."""
    vu = {}
    with dossier() as d:
        b = Base()

        def au_moment(base):
            vu["existe"] = os.path.exists(d.journal)
            if vu["existe"]:
                with open(d.journal, encoding="utf-8") as f:
                    vu["contenu"] = json.load(f)
        b.avant_transaction = au_moment
        rc, s = jouer(m, b, argv_pose(m, d))
        j = lire_journal(d)
    c = vu.get("contenu", {})
    ok = (rc == 0 and vu.get("existe") is True and c.get("verdict") == "RESERVE" and "a_lire" in c
          and c.get("avant", {}).get("Url") == AVANT and "apres" not in c
          and j.get("verdict") == "constatee" and j.get("constatee") is True and j.get("apres", {}).get("Url") == APRES
          and j.get("mode_harnais") == "commit" and "a_lire" not in j and len(j.get("etapes") or []) == 4)
    return ok, "rc=%s avant=%r verdict=%r" % (rc, c.get("verdict"), j.get("verdict"))


def c_journal_refus(m):
    """Journal non inscriptible : REFUS avant la base, rien n'est ecrit ni sur le site ni dans le journal."""
    vu = []
    with dossier() as d:
        bloque = os.path.join(d.tmp, "un-fichier")
        with open(bloque, "w", encoding="utf-8") as f:
            f.write("x")
        b = Base()
        rc, s = jouer(m, b, argv_pose(m, d, journal=os.path.join(bloque, "pose.json")))
        vu.append(("dossier impossible", rc != 0 and "REFUS" in s and "non inscriptible" in s
                   and b.ecritures == [] and b.ligne() == attendue() and SECRET not in s))
    with dossier() as d:
        b = Base()
        m._ouvrir = leve_oserror()
        rc, s = jouer(m, b, argv_pose(m, d))
        vu.append(("creation refusee", rc != 0 and "REFUS" in s and "non inscriptible" in s and "rien n'a ete ecrit" in s
                   and b.ecritures == [] and b.ligne() == attendue() and not os.path.exists(d.journal)))
    return all(v for _n, v in vu), vu


def c_journal_incomplet(m):
    """Transaction commitee, puis la reecriture du journal echoue : la pose est dite CONSTATE (etat relu),
    le journal reserve reste sur disque, la sortie porte le conseil de retour arriere ; rc 1."""
    with dossier() as d:
        b = Base()
        m._ouvrir = echec_apres(1, OSError(28, "No space left on device (simule)"))
        rc, s = jouer(m, b, argv_pose(m, d))
        j = lire_journal(d)
    ok = (rc == 1 and "POSE CONSTATE" in s and "JOURNAL INCOMPLET" in s and "etat relu = apres" in s
          and "retour arriere" in s and b.ligne()["Url"] == APRES and b.ecritures == [("commit", ETAPES)]
          and j.get("verdict") == "RESERVE" and j.get("avant", {}).get("Url") == AVANT and SECRET not in s)
    return ok, "rc=%s verdict=%r" % (rc, j.get("verdict"))


def c_harnais_muet(m):
    """Le harnais ne rend pas de resultat apres avoir joue : l'outil RELIT la ligne au lieu de supposer.
    COMMIT vu -> NON CONSTATE, journal garde, rc 1 ; ROLLBACK vu -> reserve retiree, erreur d'origine ;
    relecture impossible -> la reserve reste, la sortie le dit."""
    vu = []
    with dossier() as d:
        b = Base()
        b.perd_resultat = "commit"
        rc, s = jouer(m, b, argv_pose(m, d))
        j = lire_journal(d)
        vu.append(("commit vu", rc == 1 and "POSE NON CONSTATE" in s and "etat=apres" in s and "retour arriere" in s
                   and b.ligne()["Url"] == APRES and j.get("verdict") == "NON CONSTATEE"
                   and j.get("apres", {}).get("Url") == APRES and "ECRITURE ECHOUEE" in s))
    with dossier() as d:
        b = Base()
        b.annule = True
        rc, s = jouer(m, b, argv_pose(m, d))
        vu.append(("rollback vu", rc != 0 and "ECRITURE ECHOUEE" in s and b.ligne()["Url"] == AVANT
                   and not os.path.exists(d.journal) and b.ecritures == [("rollback", ETAPES)]))
    with dossier() as d:
        b = Base()
        b.annule = True
        appels = {"n": 0}
        base_select = Base.select

        def select_qui_tombe(cs, sql):
            appels["n"] += 1
            if appels["n"] > 1:                       # le pre-controle a lu ; la relecture, non
                raise SystemExit("LECTURE ECHOUEE: base muette (simule)")
            return base_select(b, cs, sql)
        b.select = select_qui_tombe
        rc, s = jouer(m, b, argv_pose(m, d))
        vu.append(("relecture impossible", rc != 0 and "ETAT NON RELU" in s and "journal reserve conserve" in s
                   and os.path.exists(d.journal) and lire_journal(d).get("verdict") == "RESERVE"))
    return all(v for _n, v in vu), vu


def c_resultats_tronques(m):
    """Un harnais qui rend moins d'entrees que d'etapes, ou des entrees mal etiquetees, n'est pas cru."""
    vu = []
    for reglage in ({"resultats": 3}, {"resultats": 1}, {"resultats": 0},
                    {"etiquettes": ["a", "b", "c", "d"]}):
        with dossier() as d:
            b = Base()
            for cle, val in reglage.items():
                setattr(b, cle, val)
            rc, s = jouer(m, b, ["blanc", "--config", d.config])
            vu.append((repr(reglage), rc != 0 and "ECART APRES LA TRANSACTION" in s and b.ligne() == attendue()))
    with dossier() as d:
        b = Base()
        b.resultats = 3
        rc, s = jouer(m, b, argv_pose(m, d))
        vu.append(("pose tronquee", rc == 1 and "POSE NON CONSTATE" in s and "retour arriere" in s
                   and b.ligne()["Url"] == APRES and lire_journal(d).get("verdict") == "NON CONSTATEE"))
    return all(v for _n, v in vu), vu


def c_harnais(m):
    """Le PowerShell n'est pas joue par ce banc : ses lignes critiques sont epinglees par leur texte."""
    return (m.PS_ECRIVAIN.count("$tx.Commit()") == 1
            and 'if ([string]$plan.mode -eq "commit") { $tx.Commit(); $mode = "commit" }' in m.PS_ECRIVAIN
            and '$tx.Rollback(); $mode = "rollback"' in m.PS_ECRIVAIN
            and m.PS_ECRIVAIN.count("$tx.Rollback()") == 2
            and "BeginTransaction([System.Data.IsolationLevel]::ReadUncommitted)" in m.PS_LECTEUR
            and m.PS_LECTEUR.count("$tx.Rollback()") == 1 and "Commit()" not in m.PS_LECTEUR), "harnais"


def c_retour(m):
    etapes = []
    with dossier() as d:
        b = Base()
        rc, s = jouer(m, b, ["retour-arriere", "--config", d.config])
        etapes.append(rc != 0 and "REFUS" in s and b.ecritures == [])                  # rien a defaire
        b = Base(url=APRES)
        rc, s = jouer(m, b, ["retour-arriere", "--config", d.config])
        etapes.append(rc == 0 and "PLAN :" in s and APRES + " -> " + AVANT in s and "BLANC: OK" in s
                      and b.ligne()["Url"] == APRES)                                    # ecrit, a blanc
        rc, s = jouer(m, b, ["retour-arriere", "--appliquer", "--config", d.config])
        etapes.append(rc != 0 and "REFUS" in s and b.ligne()["Url"] == APRES)           # sans --go
        rc, s = jouer(m, b, ["retour-arriere", "--appliquer"] + argv_pose(m, d)[1:])
        j = lire_journal(d)
        etapes.append(rc == 0 and "RETOUR ARRIERE CONSTATE" in s and b.ligne() == attendue()
                      and b.ligne(172)["Url"] == APRES and j.get("mode") == "retour arriere")
        rc, s = jouer(m, b, ["retour-arriere", "--appliquer"] + argv_pose(m, d)[1:])
        etapes.append(rc != 0 and "REFUS" in s and "journal deja present" in s)          # meme journal : refuse
        autre = os.path.join(d.tmp, "retour-2.json")
        rc, s = jouer(m, b, ["retour-arriere", "--appliquer"] + argv_pose(m, d, journal=autre)[1:])
        etapes.append(rc == 0 and "DEJA POSE" in s
                      and b.ecritures == [("rollback", ETAPES), ("commit", ETAPES)]
                      and not os.path.exists(autre))                                     # plus rien a defaire
    return all(etapes), etapes


def c_temoin(m):
    def releve(t):
        lire, appels = lecteur(t)
        return m.temoin(lire), appels

    r, appels = releve(site(AVANT, AVANT))
    if not (r["bascule"] == "avant" and [p["etat"] for p in r["pages"]] == ["avant"] * 8
            and [p["avant"] for p in r["pages"]] == [2] * 8 and r["cible"]["titre"] == "Argumentum — OWL ontologies"):
        return False, "avant non lu : %s" % r["bascule"]
    if not ((BASE + CHEMIN, False, "GET") in appels and (APRES, True, "GET") in appels
            and (BASE + "/argumentum_virtues.owl", True, "HEAD") in appels):
        return False, "le chemin se lit SANS suivre la redirection, les copies par HEAD : %s" % appels[-3:]
    r, _a = releve(site(APRES, APRES))
    if not (r["bascule"] == "apres" and [p["etat"] for p in r["pages"]] == ["apres"] * 8
            and [p["apres"] for p in r["pages"]] == [2] * 8):
        return False, "apres non lu : %s" % r["bascule"]
    if releve(site(APRES, AVANT))[0]["bascule"] != "partiel" or releve(site(AVANT, APRES))[0]["bascule"] != "partiel":
        return False, "pages et chemin d'accord differents : partiel attendu"
    for nom, index, code, corps, attendu in (
            ("page sans ancre nav-171", 2, 200, b"<nav><ul></ul></nav>", "absent"),
            ("page en erreur", 2, 500, ancre(APRES, "x").encode("utf-8"), "erreur"),
            ("liens hors nav-171", 3, 200, (ancre(APRES, "x") + '<li class="item-corps"><a href="%s">telecharger</a></li>'
                                           % AVANT + "<li class=\"nav-item nav-1710\"><a href='%s'>autre</a></li>" % AVANT).encode("utf-8"), "apres")):
        t = site(APRES, APRES)
        t[BASE + "/" + LANGS[index]] = (code, {}, corps)
        r, _a = releve(t)
        if not (r["pages"][index]["etat"] == attendu and r["bascule"] == ("apres" if attendu == "apres" else "partiel")):
            return False, "%s : %s attendu, lu %s / %s" % (nom, attendu, r["pages"][index]["etat"], r["bascule"])
    lire, _a = lecteur(site(APRES, APRES))
    m.http = lire
    m.lire_connection_string = sans_base
    rc, s = jouer(m, Base(), ["temoin"])
    return rc == 0 and "BASCULE: apres (apres=8 ; chemin apres)" in s, "mode temoin rc=%s" % rc


def c_masque(m):
    with dossier() as d:
        rc, s = jouer(m, Base(), ["blanc", "--config", d.config])
        b = Base()

        def plantage(cs, sql):
            raise SystemExit("LECTURE ECHOUEE: " + m.masque("echec " + cs, cs))
        b.select = plantage
        rc2, s2 = jouer(m, b, ["blanc", "--config", d.config])
    return (rc == 0 and rc2 != 0 and "LECTURE ECHOUEE" in s2 and "***" in s2
            and SECRET not in m.masque("echec " + CS, CS) + s + s2), s2[-160:]


def c_empreinte(m):
    return (m.empreinte("a\r\nb\nC") == m.empreinte("a\nb\nC") == hashlib.sha256(b"a\nb\nC").hexdigest()
            and m.empreinte(m.SOURCE) == m.empreinte_outil()
            and m.empreinte(SRC) == hashlib.sha256(SRC.encode("utf-8")).hexdigest()), "empreinte"


def c_lecture_seule(m):
    """Deux couches : la liste fermee des lots constants de l'outil (verifiee par b.select), et le
    controle de forme de chaque lot (verifie seul, directement, sur les formes que le reviewer a listees)."""
    b = Base()
    b.garde_lecture = m.verifie_select_seuls
    vu = []
    for lot in ("WITH l AS (SELECT Url FROM dbo.Tabs) DELETE FROM dbo.Tabs;",
                "SELECT 1; UPDATE dbo.Tabs SET Url = N'x' WHERE 1 = 1;", "SELECT 1; TRUNCATE TABLE dbo.Tabs;",
                "SELECT 1; BACKUP DATABASE x TO DISK = N'y'", "",
                "SELECT * FROM dbo.Tabs; SELECT 1 AS n",
                "SELECT Url INTO dbo.Copie FROM dbo.Tabs",
                "SELECT * FROM OPENROWSET(BULK N'x', SINGLE_BLOB) AS f"):
        try:
            b.select(CS, lot)
            vu.append(lot)
        except SystemExit as e:
            vu.append(None if "REFUS" in str(e) else "sans REFUS: " + lot[:24])
    for lot in m.SQL_ETAT, m.SQL_LECTURE:
        m.verifie_select_seuls(lot)                                  # les deux lots constants passent
    refus_forme = []
    for lot in ("SELECT Url INTO dbo.Copie FROM dbo.Tabs",
                "WITH l AS (SELECT Url FROM dbo.Tabs) SELECT * INTO dbo.Copie FROM l",
                "SELECT * FROM OPENQUERY(lnk, N'SELECT 1')",
                "SELECT * FROM OPENROWSET(BULK N'x', SINGLE_BLOB) AS f",
                "SELECT 1; SHUTDOWN", "WITH x AS (DELETE FROM dbo.Tabs) SELECT * FROM x",
                "DELETE FROM dbo.Tabs", "SELECT 1; TRUNCATE TABLE t"):
        try:
            m.verifie_lot_select(lot)
            refus_forme.append(lot)
        except SystemExit as e:
            if "REFUS" not in str(e):
                refus_forme.append("sans REFUS: " + lot[:24])
    return (vu == [None] * 8 and not refus_forme
            and b.cx.execute("SELECT COUNT(*) FROM Tabs").fetchone()[0] == 3), (vu, refus_forme)


def c_forme(m):
    b = Base()
    b.garde_forme = m.verifie_forme_etapes
    vu = []
    for step in ({"label": "x", "collect": "affected", "sql": "DELETE FROM dbo.Tabs"},
                 {"label": "x", "collect": "affected", "sql": "UPDATE dbo.Tabs SET Url = 'http://x/' WHERE 1 = 1"},
                 {"label": "x", "collect": "affected", "sql": m.SQL_UPDATE.replace(" Url = @source", " TabName = @source")},
                 {"label": "x", "collect": "affected", "sql": m.SQL_UPDATE.replace("@source", "@cible")}):
        try:
            b.ecriture(CS, "commit", [step])
            vu.append(step["sql"][:30])
        except SystemExit as e:
            vu.append(None if "REFUS" in str(e) else "sans REFUS")
    return vu == [None] * 4 and b.cx.execute("SELECT COUNT(*) FROM Tabs").fetchone()[0] == 3, vu


# ------------------------------------------------------------------ mutants : une ligne de l'outil, changee
mutant("cible-autre", 'APRES = "%s"' % APRES, 'APRES = "%s"' % APRES.rstrip("/"))
mutant("fenetre-inerte", "return FENETRE[0] <= heure < FENETRE[1]", "return True")
mutant("empreinte-crlf", r'texte.replace("\r\n", "\n").encode("utf-8")', 'texte.encode("utf-8")')
mutant("garde-source-absente", '+ " AND Url = @source"', '+ ""', n=2)
mutant("identite-toleree", 'ecarts.append("%s: %r lu, %r attendu" % (cle, lu, attendu))', "pass")
mutant("colonne-en-plus", '"UPDATE dbo.Tabs SET Url = @cible WHERE "', '"UPDATE dbo.Tabs SET Url = @cible, TabName = @cible WHERE "')
mutant("delai-faux", "delai = 20 * int(perf)", "delai = int(perf)")
mutant("rollback-par-defaut", 'data = run_ecriture(cs, "rollback", steps)', 'data = run_ecriture(cs, "commit", steps)')
mutant("garde-identite-absente", '_CLAUSE = "TabID = @tab AND UniqueId = @guid AND IsDeleted = @supprime"', '_CLAUSE = "1 = 1"')
mutant("attendu-1-sur-inverse", '"label": "controle-inverse", "collect": "affected", "attendu": 0,', '"label": "controle-inverse", "collect": "affected", "attendu": 1,')
mutant("relit-cible-0", '"label": "relit-cible", "collect": "verdict", "attendu": 1,', '"label": "relit-cible", "collect": "verdict", "attendu": 0,')
mutant("horodatage-absent", "LastModifiedOnDate = GETDATE(), ", "")
mutant("etat-avant-non-exige", 'if etat != "avant":', "if False:")
mutant("deja-pose-inerte", 'if qualifie(lignes, source, cible)[0] == "apres":', "if False:")
mutant("go-inerte", "if not args.go:", "if False:")
mutant("autorisation-inerte", "ecarts += garde_autorisation(charger_autorisation(args.autorisation), empreinte_outil())", "ecarts += []")
mutant("blob-non-compare", 'if doc.get("blob") != blob:', "if False:")
mutant("feu-vert-sans-forme", 'if not _RE_FEU_VERT.match(doc.get("feu_vert") or ""):', "if False:")
mutant("par-sans-controle", 'if doc.get("par") != "ai-01":', "if False:")
mutant("lane-autorisation", 'if doc.get("lane") != LANE:', "if False:")
mutant("option-lane", "if args.lane != LANE:", "if False:")
mutant("siege-sans-controle", "if hote() != args.lane:", "if False:")
mutant("webconfig-sans-epingle", "if args.webconfig_size is None or lue != args.webconfig_size:", "if False:")
mutant("journal-absent", "if not chemin:", "if False:")
mutant("journal-en-depot", 'if any((a / ".git").exists() for a in p.resolve().parents):', "if False:")
mutant("etat-apres-non-exige", 'constatee = not ecarts and data.get("mode") == "commit" and etat2 == "apres"', 'constatee = not ecarts and data.get("mode") == "commit"')
mutant("attendu-ignores-par-python", 'if lu is None or int(lu) != s["attendu"]:', "if False:")
mutant("simu-ecart-inerte", 'if annulee is None or "simu-ecart" not in annulee:', "if False:")
mutant("retour-cible-inversee", 'return mode_pose(cs, args, APRES, AVANT, "retour arriere")', 'return mode_pose(cs, args, AVANT, APRES, "retour arriere")')
mutant("absent-vu-apres", '            etat = "absent"', '            etat = "apres"')
mutant("erreur-vue-apres", '            etat = "erreur"', '            etat = "apres"')
mutant("compteur-faux", "            elif href == APRES:", "            elif href == AVANT:")
mutant("chemin-ignore", 'and chemin["etat"] == "apres":', "and True:")
mutant("chemin-ignore-avant", 'and chemin["etat"] == "avant":', "and True:")
mutant("regex-large", r'[^\"]*\bnav-171\b[^\"]*\"[^>]*>\s*<a\b', r'[^\"]*\"[^>]*>\s*<a\b')
mutant("masque-inerte", 'return texte.replace(m.group(1), "***")', "return texte")
mutant("select-seuls-inerte", "if _MOTS_ECRITURE.search(lot):", "if False:")
mutant("liste-formes-large", 'if s["sql"] not in (SQL_UPDATE, SQL_UPDATE_HORODATE, SQL_COMPTE):', "if False:")
mutant("lecture-tout-lot", "    if sql not in LOTS_LECTURE:", "    if False:")
mutant("mots-into-absent", '"REVOKE|DENY|BACKUP|RESTORE|REINDEX|INTO|DBCC|SHUTDOWN|WAITFOR|"', '"REVOKE|DENY|BACKUP|RESTORE|REINDEX|DBCC|SHUTDOWN|WAITFOR|"')
mutant("mots-openquery-absent", '"OPENQUERY|OPENROWSET|OPENDATASOURCE|OPENXML)', '"OPENROWSET|OPENDATASOURCE|OPENXML)')
mutant("longueur-non-controlee", "    if not isinstance(entrees, list) or len(entrees) != len(steps):", "    if False:")
mutant("ordre-non-controle", '        if not isinstance(entree, dict) or entree.get("label") != s["label"]:', "        if False:")
mutant("reservation-absente", "    reserve_journal(args.journal, journal)   # creation exclusive", "    None   # creation exclusive")
mutant("journal-echec-sans-refus", '        raise SystemExit("REFUS: journal non inscriptible, rien n\'a ete ecrit (%s : %s)" % (type(e).__name__, e))', "        raise")
mutant("journal-incomplet-tu", '        probleme = "%s : %s" % (type(e).__name__, str(e)[:200])', '        probleme = ""')
mutant("echec-suppose-avant", '        etat_lu, motifs_lu = qualifie(relues, source, cible)\n        if etat_lu != "apres":', '        etat_lu, motifs_lu = "apres", []\n        if etat_lu != "apres":')
mutant("reserve-non-retiree", "                os.remove(args.journal)   # rien n'a ete ecrit par nous : pas de trace a garder", "                pass   # rien n'a ete ecrit")
mutant("harnais-commit-toujours", 'if ([string]$plan.mode -eq "commit") { $tx.Commit(); $mode = "commit" }', 'if ($true) { $tx.Commit(); $mode = "commit" }')
mutant("harnais-lecture-commit", "BeginTransaction([System.Data.IsolationLevel]::ReadUncommitted)", "BeginTransaction()")
mutant("harnais-ecrivain-sans-rollback-mode", '$tx.Rollback(); $mode = "rollback"', '$mode = "rollback"')

tue("constantes", "cible-autre")
tue("lecture", "delai-faux")
tue("blanc", "rollback-par-defaut")
tue("pose", "garde-identite-absente", "attendu-1-sur-inverse", "relit-cible-0", "colonne-en-plus")
tue("horodatage", "horodatage-absent")
tue("course", "garde-source-absente")
tue("derogee", "identite-toleree", "etat-avant-non-exige")
tue("deja_pose", "deja-pose-inerte")
tue("gardes", "go-inerte", "autorisation-inerte", "blob-non-compare", "feu-vert-sans-forme", "par-sans-controle",
    "lane-autorisation", "option-lane", "siege-sans-controle", "webconfig-sans-epingle", "journal-absent", "journal-en-depot")
tue("hors_fenetre", "fenetre-inerte")
tue("menteur", "attendu-ignores-par-python")
tue("garde_ecart", "simu-ecart-inerte")
tue("non_constatee", "etat-apres-non-exige")
tue("retour", "retour-cible-inversee")
tue("temoin", "absent-vu-apres", "erreur-vue-apres", "compteur-faux", "chemin-ignore", "chemin-ignore-avant", "regex-large")
tue("masque", "masque-inerte")
tue("empreinte", "empreinte-crlf")
tue("lecture_seule", "select-seuls-inerte", "lecture-tout-lot", "mots-into-absent", "mots-openquery-absent")
tue("forme", "liste-formes-large")
tue("journal_reserve", "reservation-absente")
tue("journal_refus", "journal-echec-sans-refus")
tue("journal_incomplet", "journal-incomplet-tu")
tue("harnais_muet", "echec-suppose-avant", "reserve-non-retiree")
tue("resultats_tronques", "longueur-non-controlee", "ordre-non-controle")
tue("harnais", "harnais-commit-toujours", "harnais-lecture-commit", "harnais-ecrivain-sans-rollback-mode")

VERIFS = [("constantes", c_constantes), ("selftest", c_selftest), ("selftest_voit", c_selftest_voit), ("lecture", c_lecture),
          ("blanc", c_blanc), ("pose", c_pose), ("horodatage", c_horodatage), ("course", c_course), ("derogee", c_derogee),
          ("deja_pose", c_deja_pose), ("gardes", c_gardes), ("hors_fenetre", c_hors_fenetre), ("menteur", c_menteur),
          ("garde_ecart", c_garde_ecart), ("non_constatee", c_non_constatee), ("retour", c_retour), ("temoin", c_temoin),
          ("masque", c_masque), ("empreinte", c_empreinte), ("lecture_seule", c_lecture_seule), ("forme", c_forme),
          ("journal_reserve", c_journal_reserve), ("journal_refus", c_journal_refus),
          ("journal_incomplet", c_journal_incomplet), ("harnais_muet", c_harnais_muet),
          ("resultats_tronques", c_resultats_tronques), ("harnais", c_harnais)]


def main():
    verts, rouges, tues, problemes = 0, 0, set(), []
    for nom, verif in VERIFS:
        try:
            ok, detail = verif(instrument())
        except Exception as e:   # noqa: BLE001 -- le banc rapporte, il ne s'arrete pas
            ok, detail = False, "exception %r" % (e,)
        if ok:
            verts += 1
        else:
            problemes.append("VERT attendu, ROUGE lu : %s -- %s" % (nom, detail))
            continue
        for mut in getattr(verif, "exerce", ()):
            tues.add(mut)
        for mut in LIAISON.get(nom, []):
            try:
                okm, detailm = verif(instrument(mute(mut)))
            except SystemExit as e:      # mutant mal forme : l'aiguille ne se lit plus dans l'outil
                okm, detailm = True, str(e)
            except Exception as e:       # un outil mute qui plante est rouge
                okm, detailm = False, "exception %r" % (e,)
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
