#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc hors ligne de tools/2654-w286-pose.py (W2-86, #2654) - std-lib, sans reseau, sans fichier servi.

Lancement : python -I tools/test_2654-w286-pose.py [-v]

Le banc fabrique un monde synthetique jetable (dossier temporaire) : un depot git avec un commit
« avant » (8 pages `fallacies_<lang>.html` sans le selecteur, 3 liens chacune) et un commit « cible »
(le selecteur exact une fois, memes 3 liens), un arbre servi qui porte l'avant, un dossier hors depot.
Les blobs et sha256 epingles (BORNE) sont recalcules sur ce monde ; `http`, `acl`, `sddl` et
`lecture_seule` sont remplaces par des doublures. Rien n'est ecrit hors du dossier temporaire.

Deux familles :
  * test_*      : le comportement attendu de l'instrument (check, apply, pose, retour, restore, temoin) ;
  * test_mutants: chaque garde est desactivee a son tour dans une copie du source ; le cas qui la
                  couvre doit alors ROUGIR. Un mutant qui survit accuse le banc, pas la garde.
"""
import atexit
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import types
import unittest

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "2654-w286-pose.py")
# Monde synthetique : 3 liens par page (au lieu de 568 en vrai), un selecteur unique dans la cible.
LIENS = 3
SELECTEUR = b"card .texte + .relations:not(.hidden) {"
REGLE = SELECTEUR + b"width: 100%; }\n"


# Le banc n'attend pas le cache IIS : le sleep(15) de l'instrument devient un no-op dans ce processus.
_VRAI_SOMMEIL = time.sleep
time.sleep = lambda s: None


def _rmtree(path):
    """rmtree qui repare les attributs lecture seule (les objets git sont en 0444 sous Windows)."""
    def repare(func, p, exc):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    kw = {"onexc": repare} if sys.version_info >= (3, 12) else {"onerror": repare}
    shutil.rmtree(path, **kw)


def _git_run(cwd, *a):
    p = subprocess.run(["git", "-C", cwd] + list(a), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError("git %s : %s" % (a, p.stderr.decode(errors="replace")[:300]))
    return p.stdout.decode().strip()


def page_avant(lang, liens=LIENS):
    return (b"<!doctype html><html><head><title>" + lang.encode() + b"</title><style>"
            b"card .texte { color: #000; }</style></head><body><div class='map'>"
            + (b'<span data-crosslink-source="' + lang.encode() + b'">lien</span>') * liens
            + b"</div></body></html>")


def page_cible(lang, liens=LIENS, regles=1):
    return page_avant(lang, liens).replace(b"</style>", REGLE * regles + b"</style>")


def oid_git(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def charger():
    spec = importlib.util.spec_from_file_location("w286_pose", OUTIL)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def mutant(remplacements):
    with open(OUTIL, encoding="utf-8") as f:
        src = f.read()
    for ancien, nouveau in remplacements:
        n = src.count(ancien)
        if n != 1:
            raise AssertionError("mutant impossible : %d occurrence(s) de %r" % (n, ancien[:70]))
        src = src.replace(ancien, nouveau)
    m = types.ModuleType("w286_mutant")
    m.__file__ = OUTIL
    exec(compile(src, OUTIL, "exec"), m.__dict__)
    return m


class FauxShutil:
    """Doublure de shutil : copy2 ecrit des octets corrompus (pour tuer la garde de relecture)."""

    @staticmethod
    def copy2(src, dst):
        with open(dst, "wb") as f:
            f.write(b"copie corrompue")


_GABARIT = [None]


def gabarit():
    """Depot git modele (commit avant, commit cible, origin/master) construit UNE fois ; chaque monde
    en copie l'arbre au lieu de refaire init + 2 commits (le banc passe de ~15 s a ~0,1 s par monde)."""
    if _GABARIT[0]:
        return _GABARIT[0]
    d = tempfile.mkdtemp(prefix="w286-gabarit-")
    repo = os.path.join(d, "depot")
    nohooks = os.path.join(d, "nohooks")
    os.makedirs(repo)
    os.makedirs(nohooks)
    _git_run(repo, "init", "-q")
    _git_run(repo, "symbolic-ref", "HEAD", "refs/heads/master")
    for k, v in (("core.autocrlf", "false"), ("user.email", "banc@example.invalid"),
                 ("user.name", "banc"), ("commit.gpgsign", "false"), ("gc.auto", "0"),
                 ("core.hooksPath", nohooks.replace("\\", "/"))):
        _git_run(repo, "config", k, v)
    for name, path, lang in charger().FICHES:
        full = os.path.join(repo, *path.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(page_avant(lang))
    _git_run(repo, "add", "-A")
    _git_run(repo, "commit", "-q", "-m", "avant")
    for name, path, lang in charger().FICHES:
        with open(os.path.join(repo, *path.split("/")), "wb") as f:
            f.write(page_cible(lang))
    _git_run(repo, "add", "-A")
    _git_run(repo, "commit", "-q", "-m", "cible")
    _git_run(repo, "update-ref", "refs/remotes/origin/master", _git_run(repo, "rev-parse", "HEAD"))
    _GABARIT[0] = d
    atexit.register(lambda: _rmtree(d) if os.path.isdir(d) else None)
    return d


class Monde:
    def __init__(self, m, variante=None):
        self.m = m
        self.variante = variante or {}
        self.tmp = tempfile.mkdtemp(prefix="w286-banc-")
        self.repo = os.path.join(self.tmp, "depot")
        self.servi = os.path.join(self.tmp, "servi")
        self.hors = os.path.join(self.tmp, "hors")
        self.appels = []
        self.http_override = None
        self.acl_fn = None
        self.sddl_fn = None
        self.ro = False
        self._sauve = {}
        self._sauve_lot = None

    # --- construction -----------------------------------------------------
    def _ecrire_repo(self, path, data):
        full = os.path.join(self.repo, *path.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as f:
            f.write(data)

    def ecrire_servi(self, name, data):
        with open(os.path.join(self.servi, name), "wb") as f:
            f.write(data)

    def __enter__(self):
        m = self.m
        for k in ("REPO", "ROOT", "HORS_DEPOT", "BACKUP_ROOT", "PLAN", "FENETRE", "BORNE", "FICHES",
                  "ATTENDU_LIENS", "acl", "sddl", "http", "lecture_seule", "shutil"):
            self._sauve[k] = getattr(m, k)
        self._sauve_lot = m.LOT_DIR[0]
        m.LOT_DIR[0] = None
        os.makedirs(self.servi)
        os.makedirs(self.hors)
        shutil.copytree(os.path.join(gabarit(), "depot"), self.repo)
        self.git = lambda *a: _git_run(self.repo, *a)
        g = self.git
        self.noms = [n for n, _, _ in m.FICHES]
        self.avant, self.cible = {}, {}
        faire_avant = self.variante.get("avant", {})
        faire_cible = self.variante.get("cible", {})
        for name, path, lang in m.FICHES:
            self.avant[name] = faire_avant.get(lang) or page_avant(lang)
            self.cible[name] = faire_cible.get(lang) or page_cible(lang)
        if faire_avant or faire_cible:
            # variante : commits de plus sur la copie (seulement s'il y a matiere) ; le blob epingle
            # est celui des octets de la variante
            if faire_avant:
                for name, path, lang in m.FICHES:
                    if lang in faire_avant:
                        self._ecrire_repo(path, self.avant[name])
                g("add", "-A")
                g("commit", "-q", "-m", "avant variante")
            for name, path, lang in m.FICHES:
                if lang in faire_avant or lang in faire_cible:
                    self._ecrire_repo(path, self.cible[name])
            g("add", "-A")
            g("commit", "-q", "-m", "cible variante")
            g("update-ref", "refs/remotes/origin/master", g("rev-parse", "HEAD"))
        self.cible_commit = g("rev-parse", "refs/remotes/origin/master")
        borne = {}
        for name, path, lang in m.FICHES:
            borne[lang] = {"path": path,
                           "avant": oid_git(self.avant[name]),
                           "avant_sha256": hashlib.sha256(self.avant[name]).hexdigest(),
                           "cible": oid_git(self.cible[name]),
                           "cible_sha256": hashlib.sha256(self.cible[name]).hexdigest()}
        m.BORNE = borne
        m.FENETRE = (0, 24)
        m.ATTENDU_LIENS = LIENS
        for name, _, _ in m.FICHES:
            self.ecrire_servi(name, self.avant[name])
        m.acl = lambda p: self.acl_fn(p) if self.acl_fn else "ICACLS-STABLE"
        m.sddl = lambda p: self.sddl_fn(p) if self.sddl_fn else "SDDL-STABLE"
        m.lecture_seule = lambda p: self.ro
        m.http = self._http
        m.configurer(depot=self.repo, servi=self.servi, hors_depot=self.hors)
        for name, data in (self.variante.get("servi") or {}).items():
            self.ecrire_servi(name, data)
        return self

    def __exit__(self, *exc):
        m = self.m
        for k, v in self._sauve.items():
            setattr(m, k, v)
        m.LOT_DIR[0] = self._sauve_lot
        _rmtree(self.tmp)
        return False

    # --- doublures ----------------------------------------------------------
    def _http(self, name):
        i = len(self.appels)
        self.appels.append(name)
        if self.http_override is not None:
            r = self.http_override(name, i)
            if r is not None:
                return r
        try:
            with open(os.path.join(self.servi, name), "rb") as f:
                data = f.read()
        except OSError:
            return (404, {"Cache-Control": "public"}, b"")
        return (200, {"Cache-Control": "public,max-age=600"}, data)

    # --- gestes -------------------------------------------------------------
    def jouer(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                self.m.main(list(argv))
                code = 0
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 2
                if not isinstance(e.code, int) and e.code is not None:
                    out.write(str(e.code))
        return code, out.getvalue()

    def check(self, hors=None):
        return self.jouer("check", "--servi", self.servi, "--hors-depot", hors or self.hors, "--depot", self.repo)

    def pose(self):
        return self.jouer("pose", "--servi", self.servi, "--hors-depot", self.hors, "--depot", self.repo)

    def apply(self, name, hors=None):
        return self.jouer("apply", name, "--servi", self.servi, "--hors-depot", hors or self.hors,
                          "--depot", self.repo)

    def retour(self):
        return self.jouer("retour", "--servi", self.servi, "--hors-depot", self.hors, "--depot", self.repo)

    def restore(self, name):
        return self.jouer("restore", name, "--servi", self.servi, "--hors-depot", self.hors, "--depot", self.repo)

    def http_cli(self, name):
        return self.jouer("http", name, "--servi", self.servi, "--depot", self.repo)

    def temoin(self, attendu="cible"):
        return self.jouer("temoin", "--servi", self.servi, "--attendu", attendu, "--depot", self.repo)

    # --- lecture ------------------------------------------------------------
    def octets(self, name):
        with open(os.path.join(self.servi, name), "rb") as f:
            return f.read()

    def etats(self):
        res = {}
        for name in self.noms:
            d = self.octets(name)
            res[name] = "AVANT" if d == self.avant[name] else ("CIBLE" if d == self.cible[name] else "AUTRE")
        return res

    def plan(self):
        with open(self.m.PLAN, encoding="utf-8") as f:
            return json.load(f)

    def ecrire_plan(self, plan):
        with open(self.m.PLAN, "w", encoding="utf-8") as f:
            json.dump(plan, f)

    def manifestes(self):
        out = []
        root = self.m.BACKUP_ROOT
        if not os.path.isdir(root):
            return out
        for d in sorted(os.listdir(root)):
            f = os.path.join(root, d, "manifest.jsonl")
            if os.path.isfile(f):
                with open(f, encoding="utf-8") as fh:
                    out += [json.loads(ln) for ln in fh if ln.strip()]
        return out

    def dossiers_sauvegarde(self):
        root = self.m.BACKUP_ROOT
        if not os.path.isdir(root):
            return []
        return sorted(d for d in os.listdir(root) if d.startswith("w286-"))

    def sauvegarde_de(self, name):
        for d in self.dossiers_sauvegarde():
            p = os.path.join(self.m.BACKUP_ROOT, d, name)
            if os.path.isfile(p):
                return p
        return None

    def nouveau_master(self, cible_par_lang):
        """Nouveau commit sur origin/master : remplace les cibles des langues nommees."""
        for name, path, lang in self.m.FICHES:
            if lang in cible_par_lang:
                self._ecrire_repo(path, cible_par_lang[lang])
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "master bouge")
        self.git("update-ref", "refs/remotes/origin/master", self.git("rev-parse", "HEAD"))


class Banc(unittest.TestCase):
    maxDiff = None

    @contextlib.contextmanager
    def monde(self, variante=None, m=None):
        wd = Monde(m or charger(), variante)
        try:
            wd.__enter__()
            yield wd
        finally:
            wd.__exit__(None, None, None)

    # ====================== check ==========================================
    def cas_check_nominal(self, m):
        with self.monde(m=m) as wd:
            avant = {n: os.stat(os.path.join(wd.servi, n)) for n in wd.noms}
            code, out = wd.check()
            self.assertEqual(code, 0, out)
            self.assertEqual(out.count("POSABLE"), 8, out)
            self.assertIn("ecarts=0", out)
            self.assertIn("temoin selecteur : servi=[0] cible=[1]", out)
            self.assertIn("liens servi=[3] cible=[3] (attendu 3)", out)
            plan = wd.plan()
            self.assertEqual(sorted(plan["lot"]), sorted(wd.noms))
            self.assertEqual(plan["cible_commit"], wd.cible_commit)
            self.assertEqual(plan["liens_attendus"], LIENS)
            self.assertEqual(plan["marqueur"], SELECTEUR.decode("ascii"))
            self.assertEqual(len(plan["fiches"]), 8)
            for name, row in plan["fiches"].items():
                b = m.BORNE[row["langue"]]
                self.assertEqual(row["servi_blob"], b["avant"])
                self.assertEqual(row["cible_blob"], b["cible"])
                self.assertEqual(row["servi_sha256"], b["avant_sha256"])
                self.assertEqual(row["cible_sha256"], b["cible_sha256"])
                self.assertEqual((row["selecteur_servi"], row["selecteur_cible"]), (0, 1))
                self.assertEqual((row["liens_servi"], row["liens_cible"]), (LIENS, LIENS))
                self.assertEqual(row["http_status"], 200)
                self.assertIsNotNone(row["origine"])
            # lecture seule : aucun octet servi ni mtime ne bouge
            for n in wd.noms:
                st = os.stat(os.path.join(wd.servi, n))
                self.assertEqual(wd.octets(n), wd.avant[n])
                self.assertEqual((st.st_size, st.st_mtime_ns), (avant[n].st_size, avant[n].st_mtime_ns))
            self.assertEqual(set(wd.etats().values()), {"AVANT"})

    def test_check_nominal(self):
        self.cas_check_nominal(charger())

    def cas_check_cible_sans_selecteur(self, m):
        sans = page_avant("fr").replace(b"</body>", b"<!-- cible sans selecteur --></body>")
        with self.monde({"cible": {"fr": sans}}, m=m) as wd:
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_fr.html")][0]
            self.assertIn("ECART", ligne)
            self.assertIn("cible sans le selecteur (compte 0, attendu 1)", ligne)
            self.assertNotIn("blob cible inattendu", ligne)
            self.assertNotIn("liens", ligne.split("ECART")[1])
            self.assertEqual(out.count("POSABLE"), 7, out)
            self.assertFalse(os.path.exists(wd.m.PLAN))

    def test_check_cible_sans_selecteur(self):
        self.cas_check_cible_sans_selecteur(charger())

    def cas_check_selecteur_deux_fois(self, m):
        with self.monde({"cible": {"fr": page_cible("fr", regles=2)}}, m=m) as wd:
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_fr.html")][0]
            self.assertIn("cible : selecteur compte 2 (attendu 1)", ligne)
            self.assertEqual(out.count("POSABLE"), 7, out)
            self.assertFalse(os.path.exists(wd.m.PLAN))

    def test_check_selecteur_deux_fois(self):
        self.cas_check_selecteur_deux_fois(charger())

    def cas_check_servi_deja_corrige(self, m):
        with self.monde({"servi": {"fallacies_fr.html": page_cible("fr")}}, m=m) as wd:
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_fr.html")][0]
            self.assertIn("ECART", ligne)
            self.assertIn("deja egale a la cible", ligne)
            self.assertIn("servi porte deja le selecteur (1)", ligne)
            self.assertIn("blob servi inattendu", ligne)
            self.assertEqual(out.count("POSABLE"), 7, out)
            self.assertFalse(os.path.exists(wd.m.PLAN))
            self.assertEqual(wd.octets("fallacies_fr.html"), wd.cible["fallacies_fr.html"])

    def test_check_servi_deja_corrige(self):
        self.cas_check_servi_deja_corrige(charger())

    def cas_check_deja_egale(self, m):
        with self.monde({"servi": {"fallacies_fr.html": page_cible("fr")}}, m=m) as wd:
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_fr.html")][0]
            self.assertIn("deja egale a la cible", ligne)

    def test_check_deja_egale(self):
        self.cas_check_deja_egale(charger())

    def cas_check_blob_servi_inattendu(self, m):
        with self.monde({"servi": {"fallacies_fr.html": page_avant("fr") + b"?"}}, m=m) as wd:
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_fr.html")][0]
            self.assertIn("ECART", ligne)
            self.assertIn("blob servi inattendu", ligne)
            self.assertIn("blob servi d'aucun commit de master", ligne)
            self.assertEqual(out.count("POSABLE"), 7, out)
            self.assertFalse(os.path.exists(wd.m.PLAN))

    def test_check_blob_servi_inattendu(self):
        self.cas_check_blob_servi_inattendu(charger())

    def cas_check_origine_absente(self, m):
        with self.monde({"servi": {"fallacies_fr.html": page_avant("fr") + b"?"}}, m=m) as wd:
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_fr.html")][0]
            self.assertIn("blob servi d'aucun commit de master", ligne)

    def test_check_origine_absente(self):
        self.cas_check_origine_absente(charger())

    def cas_check_blob_cible_inattendu(self, m):
        with self.monde(m=m) as wd:
            autre = page_cible("fr").replace(b"</body>", b"<!-- master a bouge --></body>")
            wd.nouveau_master({"fr": autre})
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_fr.html")][0]
            self.assertIn("ECART", ligne)
            self.assertIn("blob cible inattendu", ligne)
            self.assertEqual(out.count("POSABLE"), 7, out)
            self.assertFalse(os.path.exists(wd.m.PLAN))

    def test_check_blob_cible_inattendu(self):
        self.cas_check_blob_cible_inattendu(charger())

    def cas_check_liens_changes(self, m):
        with self.monde({"cible": {"fr": page_cible("fr", liens=LIENS + 1)}}, m=m) as wd:
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_fr.html")][0]
            self.assertIn("liens changes servi/cible 3/4", ligne)
            self.assertIn("liens cible 4 != 3", ligne)
            self.assertFalse(os.path.exists(wd.m.PLAN))

    def test_check_liens_changes(self):
        self.cas_check_liens_changes(charger())

    def cas_check_liens_cible_hors_attendu(self, m):
        v = {"avant": {"fr": page_avant("fr", liens=2)}, "cible": {"fr": page_cible("fr", liens=2)}}
        with self.monde(v, m=m) as wd:
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_fr.html")][0]
            self.assertIn("liens cible 2 != 3", ligne)
            self.assertNotIn("liens changes", ligne)
            self.assertFalse(os.path.exists(wd.m.PLAN))

    def test_check_liens_cible_hors_attendu(self):
        self.cas_check_liens_cible_hors_attendu(charger())

    def cas_check_http_404(self, m):
        with self.monde(m=m) as wd:
            wd.http_override = lambda name, i: (404, {"Cache-Control": "no-cache"}, b"") if name == "fallacies_en.html" else None
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_en.html")][0]
            self.assertIn("ECART", ligne)
            self.assertIn("HTTP 404", ligne)
            self.assertEqual(out.count("POSABLE"), 7, out)
            self.assertFalse(os.path.exists(wd.m.PLAN))

    def test_check_http_404(self):
        self.cas_check_http_404(charger())

    def cas_check_http_differe(self, m):
        with self.monde(m=m) as wd:
            wd.http_override = lambda name, i: (200, {"Cache-Control": "public"}, wd.avant["fallacies_pt.html"] + b"!") \
                if name == "fallacies_pt.html" else None
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_pt.html")][0]
            self.assertIn("HTTP != disque", ligne)
            self.assertFalse(os.path.exists(wd.m.PLAN))

    def test_check_http_differe(self):
        self.cas_check_http_differe(charger())

    def cas_check_http_encode(self, m):
        with self.monde(m=m) as wd:
            wd.http_override = lambda name, i: (200, {"Cache-Control": "public", "Content-Encoding": "gzip"},
                                                 wd.avant["fallacies_ar.html"]) if name == "fallacies_ar.html" else None
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_ar.html")][0]
            self.assertIn("corps HTTP encode gzip", ligne)
            self.assertFalse(os.path.exists(wd.m.PLAN))

    def test_check_http_encode(self):
        self.cas_check_http_encode(charger())

    def cas_check_http_illisible(self, m):
        with self.monde(m=m) as wd:
            wd.http_override = lambda name, i: (0, {"X-W286-Erreur": "TimeoutError: timed out"}, b"") \
                if name == "fallacies_zh.html" else None
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            ligne = [l for l in out.splitlines() if l.startswith("fallacies_zh.html")][0]
            self.assertIn("HTTP illisible (TimeoutError: timed out)", ligne)
            self.assertFalse(os.path.exists(wd.m.PLAN))

    def test_check_http_illisible(self):
        self.cas_check_http_illisible(charger())

    def cas_check_plan_invalide_sur_echec(self, m):
        with self.monde(m=m) as wd:
            code, out = wd.check()
            self.assertEqual(code, 0, out)
            self.assertTrue(os.path.exists(wd.m.PLAN))
            wd.ecrire_servi("fallacies_fr.html", page_avant("fr") + b"?")
            code, out = wd.check()
            self.assertEqual(code, 2, out)
            self.assertFalse(os.path.exists(wd.m.PLAN), "un check en echec laisse un plan utilisable")
            refuses = [f for f in os.listdir(wd.hors) if f.startswith("w286-plan.json.refuse-")]
            self.assertEqual(len(refuses), 1, os.listdir(wd.hors))
            self.assertIn("plan precedent invalide", out)
            code, out = wd.pose()
            self.assertEqual(code, 2, out)
            self.assertIn("aucun plan", out)
            self.assertEqual(wd.octets("fallacies_fr.html"), page_avant("fr") + b"?")

    def test_check_plan_invalide_sur_echec(self):
        self.cas_check_plan_invalide_sur_echec(charger())

    def cas_check_hors_depot_interdit(self, m):
        with self.monde(m=m) as wd:
            interdit = os.path.join(wd.servi, "hors-depot")
            code, out = wd.check(hors=interdit)
            self.assertEqual(code, 2, out)
            self.assertIn("hors-depot dans l'arbre servi", out)
            self.assertFalse(os.path.exists(interdit))
            interdit2 = os.path.join(wd.repo, "hors-depot")
            code, out = wd.check(hors=interdit2)
            self.assertEqual(code, 2, out)
            self.assertIn("hors-depot dans le depot", out)
            self.assertFalse(os.path.exists(interdit2))
            self.assertEqual(set(wd.etats().values()), {"AVANT"})

    def test_check_hors_depot_interdit(self):
        self.cas_check_hors_depot_interdit(charger())

    def cas_check_servi_et_depot_distincts(self, m):
        with self.monde(m=m) as wd:
            # un dossier voisin dont le nom COMMENCE par le chemin servi n'est pas « sous » lui
            voisin = wd.servi + "-voisin"
            code, out = wd.check(hors=voisin)
            self.assertEqual(code, 0, out)
            self.assertTrue(os.path.exists(os.path.join(voisin, "w286-plan.json")))

    def test_check_servi_et_depot_distincts(self):
        self.cas_check_servi_et_depot_distincts(charger())

    # ====================== apply / restore ================================
    def cas_apply_nominal_et_restore(self, m):
        with self.monde(m=m) as wd:
            code, out = wd.check()
            self.assertEqual(code, 0, out)
            ino = os.stat(os.path.join(wd.servi, "fallacies_fr.html")).st_ino
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            self.assertIn("OK fallacies_fr.html: avant", out)
            self.assertIn("selecteur 0 -> 1", out)
            self.assertIn("liens 3 -> 3", out)
            self.assertIn("(essai 1)", out)
            self.assertEqual(os.stat(os.path.join(wd.servi, "fallacies_fr.html")).st_ino, ino,
                             "ecriture en place attendue : meme fichier")
            etats = wd.etats()
            self.assertEqual(etats["fallacies_fr.html"], "CIBLE")
            self.assertEqual([n for n, e in etats.items() if e == "CIBLE"], ["fallacies_fr.html"])
            man = wd.manifestes()
            self.assertEqual(len(man), 1)
            self.assertEqual((man[0]["geste"], man[0]["verdict"], man[0]["http_essai"]), ("pose", "OK", 1))
            self.assertEqual(man[0]["selecteur_apres"], 1)
            self.assertEqual(man[0]["liens_apres"], LIENS)
            bk = wd.sauvegarde_de("fallacies_fr.html")
            self.assertIsNotNone(bk)
            with open(bk, "rb") as f:
                self.assertEqual(f.read(), wd.avant["fallacies_fr.html"])
            code, out = wd.restore("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            self.assertIn("OK restore fallacies_fr.html", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")
            man = wd.manifestes()
            self.assertEqual(len(man), 2)
            self.assertEqual((man[-1]["geste"], man[-1]["verdict"]), ("restore", "OK"))
            code, out = wd.restore("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            self.assertIn("DEJA fallacies_fr.html", out)
            self.assertEqual(len(wd.manifestes()), 2)

    def test_apply_nominal_et_restore(self):
        self.cas_apply_nominal_et_restore(charger())

    def cas_pose_complet_puis_retour(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            code, out = wd.pose()
            self.assertEqual(code, 0, out)
            self.assertIn("LOT OK : 8 pose(s), 0 deja, 8/8", out)
            self.assertEqual(out.count("selecteur 0 -> 1"), 8, out)
            self.assertEqual(set(wd.etats().values()), {"CIBLE"})
            man = wd.manifestes()
            self.assertEqual(len(man), 8)
            self.assertTrue(all(x["verdict"] == "OK" and x["geste"] == "pose" for x in man))
            self.assertEqual(wd.dossiers_sauvegarde().__len__(), 1)
            d = os.path.join(wd.m.BACKUP_ROOT, wd.dossiers_sauvegarde()[0])
            self.assertEqual(sorted(f for f in os.listdir(d) if f != "manifest.jsonl"), sorted(wd.noms))
            code, out = wd.temoin("cible")
            self.assertEqual(code, 0, out)
            self.assertIn("TEMOIN (CIBLE) : 8/8", out)
            # pose rejouee : 8 DEJA, rien de neuf
            code, out = wd.pose()
            self.assertEqual(code, 0, out)
            self.assertIn("LOT OK : 0 pose(s), 8 deja, 8/8", out)
            self.assertEqual(len(wd.manifestes()), 8)
            # retour a toute heure, fenetre fermee
            wd.m.FENETRE = (0, 0)
            code, out = wd.retour()
            self.assertEqual(code, 0, out)
            self.assertIn("RETOUR : 8 remis, 0 deja, 0 echec(s), exit 0", out)
            self.assertEqual(set(wd.etats().values()), {"AVANT"})
            man = wd.manifestes()
            self.assertEqual(len(man), 16)
            self.assertEqual(sum(1 for x in man if x["geste"] == "restore" and x["verdict"] == "OK"), 8)
            code, out = wd.temoin("avant")
            self.assertEqual(code, 0, out)
            self.assertIn("TEMOIN (AVANT) : 8/8", out)
            # retour rejoue : 8 deja
            code, out = wd.retour()
            self.assertEqual(code, 0, out)
            self.assertIn("RETOUR : 0 remis, 8 deja, 0 echec(s), exit 0", out)

    def test_pose_complet_puis_retour(self):
        self.cas_pose_complet_puis_retour(charger())

    def cas_pose_partiel_puis_retour(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            code, out = wd.pose()
            self.assertEqual(code, 0, out)
            self.assertIn("DEJA fallacies_fr.html (1/8)", out)
            self.assertIn("LOT OK : 7 pose(s), 1 deja, 8/8", out)
            self.assertEqual(set(wd.etats().values()), {"CIBLE"})
            code, out = wd.retour()
            self.assertEqual(code, 0, out)
            self.assertEqual(set(wd.etats().values()), {"AVANT"})
            self.assertEqual(len(wd.manifestes()), 1 + 7 + 8)

    def test_pose_partiel_puis_retour(self):
        self.cas_pose_partiel_puis_retour(charger())

    def cas_pose_hors_fenetre(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            wd.m.FENETRE = (0, 0)
            code, out = wd.pose()
            self.assertEqual(code, 2, out)
            self.assertIn("hors fenetre 00:00-00:00Z", out)
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("hors fenetre", out)
            self.assertEqual(set(wd.etats().values()), {"AVANT"})
            self.assertEqual(wd.manifestes(), [])
            self.assertEqual(wd.dossiers_sauvegarde(), [])
            # restore et retour marchent fenetre fermee
            wd.m.FENETRE = (0, 24)
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            wd.m.FENETRE = (0, 0)
            code, out = wd.restore("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")

    def test_pose_hors_fenetre(self):
        self.cas_pose_hors_fenetre(charger())

    def cas_pose_arret_au_premier_ecart(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            # l'ordre du lot est fr, en, ru, ... : ru est le 3e ; on le rend etranger avant la pose
            wd.ecrire_servi("fallacies_ru.html", page_avant("ru") + b"?")
            code, out = wd.pose()
            self.assertEqual(code, 2, out)
            self.assertIn("LOT ARRETE sur fallacies_ru.html (3/8) : poses 2, deja 0, non posees 6", out)
            etats = wd.etats()
            self.assertEqual(etats["fallacies_fr.html"], "CIBLE")
            self.assertEqual(etats["fallacies_en.html"], "CIBLE")
            self.assertEqual(etats["fallacies_ru.html"], "AUTRE")
            self.assertEqual([n for n in wd.noms[3:] if etats[n] != "AVANT"], [])
            self.assertEqual(len(wd.manifestes()), 2)
            code, out = wd.retour()
            self.assertEqual(code, 2, out)
            self.assertIn("RETOUR : 2 remis, 5 deja, 1 echec(s) [fallacies_ru.html], exit 2", out)
            self.assertEqual(set(wd.etats().values()), {"AVANT", "AUTRE"})
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")
            self.assertEqual(wd.etats()["fallacies_en.html"], "AVANT")

    def test_pose_arret_au_premier_ecart(self):
        self.cas_pose_arret_au_premier_ecart(charger())

    def cas_apply_servi_modifie_apres_check(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            wd.ecrire_servi("fallacies_fr.html", page_avant("fr") + b"x")
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("n'est pas le blob avant epingle", out)
            self.assertEqual(wd.octets("fallacies_fr.html"), page_avant("fr") + b"x")
            self.assertEqual(wd.manifestes(), [])
            self.assertEqual(wd.dossiers_sauvegarde(), [])

    def test_apply_servi_modifie_apres_check(self):
        self.cas_apply_servi_modifie_apres_check(charger())

    def cas_apply_http_different_du_plan(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            wd.http_override = lambda name, i: (200, {"Cache-Control": "public"}, wd.avant["fallacies_fr.html"] + b"!") \
                if name == "fallacies_fr.html" else None
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("n'est pas celui de l'essai a blanc", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")
            self.assertEqual(wd.manifestes(), [])

    def test_apply_http_different_du_plan(self):
        self.cas_apply_http_different_du_plan(charger())

    def cas_apply_master_bouge(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            wd.nouveau_master({"fr": page_cible("fr").replace(b"</body>", b"<!-- bouge --></body>")})
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("master ne porte plus ce blob a ce chemin", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")
            self.assertEqual(wd.manifestes(), [])

    def test_apply_master_bouge(self):
        self.cas_apply_master_bouge(charger())

    def cas_apply_plan_forge(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            plan = wd.plan()
            plan["fiches"]["fallacies_fr.html"]["cible_blob"] = "0" * 40
            wd.ecrire_plan(plan)
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("differente du blob cible epingle", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")
            plan = wd.plan()
            plan["fiches"]["fallacies_fr.html"]["cible_blob"] = m.BORNE["fr"]["cible"]
            plan["fiches"]["fallacies_fr.html"]["cible_sha256"] = "0" * 64
            wd.ecrire_plan(plan)
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("differente du blob cible epingle", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")
            self.assertEqual(wd.manifestes(), [])

    def test_apply_plan_forge(self):
        self.cas_apply_plan_forge(charger())

    def cas_apply_hors_perimetre(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            plan = wd.plan()
            plan["lot"] = [n for n in plan["lot"] if n != "fallacies_fr.html"]
            wd.ecrire_plan(plan)
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("hors perimetre", out)
            self.assertEqual(set(wd.etats().values()), {"AVANT"})
            code, out = wd.pose()
            self.assertEqual(code, 2, out)
            self.assertIn("plan illisible : le lot doit etre exactement les 8 pages Sophismes de W2-86", out)
            self.assertEqual(set(wd.etats().values()), {"AVANT"})
            self.assertEqual(wd.manifestes(), [])

    def test_apply_hors_perimetre(self):
        self.cas_apply_hors_perimetre(charger())

    def cas_plan_marqueur_different(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            plan = wd.plan()
            plan["marqueur"] = "autre chose {"
            wd.ecrire_plan(plan)
            code, out = wd.pose()
            self.assertEqual(code, 2, out)
            self.assertIn("marqueur different du selecteur W2-86", out)
            self.assertEqual(set(wd.etats().values()), {"AVANT"})

    def test_plan_marqueur_different(self):
        self.cas_plan_marqueur_different(charger())

    def cas_apply_sans_plan(self, m):
        with self.monde(m=m) as wd:
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("aucun plan", out)
            code, out = wd.apply("fallacies_virtues_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("aucun plan", out)

    def test_apply_sans_plan(self):
        self.cas_apply_sans_plan(charger())

    def cas_apply_nom_inconnu(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            code, out = wd.apply("fallacies_virtues_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("nom inconnu", out)
            self.assertEqual(set(wd.etats().values()), {"AVANT"})

    def test_apply_nom_inconnu(self):
        self.cas_apply_nom_inconnu(charger())

    def cas_apply_lecture_seule(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            wd.ro = True
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("attribut lecture seule sur la fiche servie", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")
            self.assertEqual(wd.manifestes(), [])
            self.assertEqual(wd.dossiers_sauvegarde(), [])

    def test_apply_lecture_seule(self):
        self.cas_apply_lecture_seule(charger())

    def cas_apply_http_500_remet(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            wd.http_override = lambda name, i: (500, {"Cache-Control": "no-cache"}, b"") \
                if wd.octets(name) == wd.cible[name] else None
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 3, out)
            self.assertIn("HTTP 500 apres la pose : sauvegarde remise en place", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")
            man = wd.manifestes()
            self.assertEqual(man[-1]["verdict"], "ARRET HTTP 500 - sauvegarde remise en place")
            self.assertTrue(man[-1]["remise_verifiee"])
            code, out = wd.pose()
            self.assertEqual(code, 3, out)
            self.assertIn("LOT ARRETE sur fallacies_fr.html (1/8) : poses 0, deja 0, non posees 8", out)
            self.assertEqual(set(wd.etats().values()), {"AVANT"})

    def test_apply_http_500_remet(self):
        self.cas_apply_http_500_remet(charger())

    def cas_apply_http_illisible_apres_pose(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            wd.http_override = lambda name, i: (0, {"X-W286-Erreur": "URLError: down"}, b"") \
                if wd.octets(name) == wd.cible[name] else None
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 3, out)
            self.assertIn("HTTP illisible (URLError: down) apres la pose : sauvegarde remise en place", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")

    def test_apply_http_illisible_apres_pose(self):
        self.cas_apply_http_illisible_apres_pose(charger())

    def cas_apply_cache_six_essais(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            wd.http_override = lambda name, i: (200, {"Cache-Control": "public,max-age=600"}, wd.avant[name]) \
                if wd.octets(name) == wd.cible[name] else None
            n0 = len(wd.appels)
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 4, out)
            self.assertIn("disque = cible", out)
            self.assertEqual(len(wd.appels) - n0, 1 + 6)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "CIBLE")
            man = wd.manifestes()
            self.assertEqual(man[-1]["verdict"], "ARRET HTTP != cible apres 6 essais (disque = cible)")

    def test_apply_cache_six_essais(self):
        self.cas_apply_cache_six_essais(charger())

    def cas_apply_cache_resolu(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            compteur = {"n": 0}

            def ov(name, i):
                if wd.octets(name) != wd.cible[name]:
                    return None
                compteur["n"] += 1
                if compteur["n"] == 1:
                    return (200, {"Cache-Control": "public,max-age=600"}, wd.avant[name])
                return None

            wd.http_override = ov
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            self.assertIn("(essai 2)", out)
            self.assertEqual(wd.manifestes()[-1]["http_essai"], 2)

    def test_apply_cache_resolu(self):
        self.cas_apply_cache_resolu(charger())

    def cas_apply_droits_changes(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            wd.sddl_fn = lambda p: "SDDL-A" if wd.octets("fallacies_fr.html") == wd.avant["fallacies_fr.html"] else "SDDL-B"
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("droits changes apres ecriture", out)
            man = wd.manifestes()
            self.assertEqual(man[-1]["verdict"], "ARRET droits changes")
            self.assertEqual(wd.etats()["fallacies_fr.html"], "CIBLE")
            # pas de rollback : le retour reste disponible des que les droits sont stables
            wd.sddl_fn = None
            code, out = wd.retour()
            self.assertEqual(code, 0, out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")

    def test_apply_droits_changes(self):
        self.cas_apply_droits_changes(charger())

    def cas_apply_sauvegarde_corrompue_existante(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            d = os.path.join(wd.m.BACKUP_ROOT, "w286-20000101T000000Z")
            os.makedirs(d)
            with open(os.path.join(d, "fallacies_fr.html"), "wb") as f:
                f.write(b"corrompu")
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("sauvegarde deja presente et differente du servi", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")

    def test_apply_sauvegarde_corrompue_existante(self):
        self.cas_apply_sauvegarde_corrompue_existante(charger())

    def cas_apply_sauvegarde_copie_corrompue(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            wd.m.shutil = FauxShutil
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("sauvegarde differente du servi", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "AVANT")
            self.assertEqual(wd.manifestes(), [])

    def test_apply_sauvegarde_copie_corrompue(self):
        self.cas_apply_sauvegarde_copie_corrompue(charger())

    def cas_restore_servi_etranger(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            etranger = page_avant("fr") + b"Z"
            wd.ecrire_servi("fallacies_fr.html", etranger)
            code, out = wd.restore("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("ni l'avant ni la cible posee", out)
            self.assertEqual(wd.octets("fallacies_fr.html"), etranger)

    def test_restore_servi_etranger(self):
        self.cas_restore_servi_etranger(charger())

    def cas_restore_sauvegarde_differente(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            bk = wd.sauvegarde_de("fallacies_fr.html")
            with open(bk, "wb") as f:
                f.write(b"corrompu")
            code, out = wd.restore("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("differente du servi de l'essai a blanc", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "CIBLE")

    def test_restore_sauvegarde_differente(self):
        self.cas_restore_sauvegarde_differente(charger())

    def cas_restore_deja_avant(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            code, out = wd.restore("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            self.assertIn("DEJA fallacies_fr.html", out)
            self.assertEqual(wd.manifestes(), [])

    def test_restore_deja_avant(self):
        self.cas_restore_deja_avant(charger())

    def cas_restore_sans_sauvegarde(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            os.remove(wd.sauvegarde_de("fallacies_fr.html"))
            code, out = wd.restore("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("aucune sauvegarde de fallacies_fr.html", out)
            self.assertEqual(wd.etats()["fallacies_fr.html"], "CIBLE")

    def test_restore_sans_sauvegarde(self):
        self.cas_restore_sans_sauvegarde(charger())

    def cas_pose_deja_servi_perime(self, m):
        with self.monde(m=m) as wd:
            wd.check()
            code, out = wd.pose()
            self.assertEqual(code, 0, out)
            wd.http_override = lambda name, i: (200, {"Cache-Control": "public"}, wd.avant[name]) \
                if name == "fallacies_fr.html" else None
            code, out = wd.pose()
            self.assertEqual(code, 2, out)
            self.assertIn("deja pose sur le disque mais servi", out)
            self.assertIn("LOT ARRETE sur fallacies_fr.html (1/8) : poses 0, deja 0, non posees 8", out)

    def test_pose_deja_servi_perime(self):
        self.cas_pose_deja_servi_perime(charger())

    # ====================== temoin / http / CLI ============================
    def test_temoin_et_http(self):
        with self.monde() as wd:
            wd.check()
            code, out = wd.temoin("avant")
            self.assertEqual(code, 0, out)
            self.assertIn("TEMOIN (AVANT) : 8/8", out)
            code, out = wd.temoin("cible")
            self.assertEqual(code, 2, out)
            self.assertIn("TEMOIN (CIBLE) : 0/8", out)
            code, out = wd.http_cli("fallacies_fr.html")
            self.assertEqual(code, 2, out)
            self.assertIn("-> AVANT", out)
            code, out = wd.apply("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            code, out = wd.http_cli("fallacies_fr.html")
            self.assertEqual(code, 0, out)
            self.assertIn("-> CIBLE", out)
            code, out = wd.temoin("cible")
            self.assertEqual(code, 2, out)
            self.assertIn("TEMOIN (CIBLE) : 1/8", out)
            code, out = wd.http_cli("inconnu.html")
            self.assertEqual(code, 2, out)
            self.assertIn("nom inconnu", out)

    def test_cli_options(self):
        with self.monde() as wd:
            code, out = wd.jouer("check")
            self.assertEqual(code, 2)
            self.assertIn("--servi", out)
            code, out = wd.jouer("apply", "--servi", wd.servi, "--hors-depot", wd.hors, "--depot", wd.repo)
            self.assertEqual(code, 2)
            self.assertIn("nom servi requis pour apply", out)
            code, out = wd.jouer("check", "x", "--servi", wd.servi, "--hors-depot", wd.hors, "--depot", wd.repo)
            self.assertEqual(code, 2)
            self.assertIn("aucun nom attendu pour check", out)
            code, out = wd.jouer("check", "--servi", wd.servi, "--depot", wd.repo)
            self.assertEqual(code, 2)
            self.assertIn("--hors-depot", out)
            code, out = wd.jouer("temoin", "--servi", wd.servi, "--attendu", "avant", "--depot", wd.repo)
            self.assertEqual(code, 0, out)

    def test_aides(self):
        m = charger()
        self.assertEqual(m.etat(b"a", "fr"), "AUTRE")
        self.assertEqual(m.libelle_http(0, {"X-W286-Erreur": "boom"}), "HTTP illisible (boom)")
        self.assertEqual(m.libelle_http(500, {}), "HTTP 500")
        self.assertTrue(m.sha(b"abc").startswith("ba7816bf"))
        # les 8 entrees epinglees portent toutes 4 valeurs distinctes et le chemin de la langue
        self.assertEqual(len(m.BORNE), 8)
        for lang in m.LANGS:
            b = m.BORNE[lang]
            self.assertTrue(b["path"].endswith("Fallacies_%s.html" % lang))
            self.assertEqual(len(b["avant"]), 40)
            self.assertEqual(len(b["cible"]), 40)
            self.assertEqual(len(b["avant_sha256"]), 64)
            self.assertEqual(len(b["cible_sha256"]), 64)
            self.assertNotEqual(b["avant"], b["cible"])
            self.assertNotEqual(b["avant_sha256"], b["cible_sha256"])
        self.assertEqual([n for n, _, _ in m.FICHES], ["fallacies_%s.html" % l for l in m.LANGS])

    # ====================== mutants ========================================
    MUTANTS = [
        ("pin blob servi epingle (check)",
         [('        if oid != b["avant"] or sha(disk) != b["avant_sha256"]:', '        if False:')],
         "cas_check_blob_servi_inattendu"),
        ("origine du blob servi (check)",
         [('        if orig is None:\n            why.append("blob servi d\'aucun commit de master")',
           '        if False:\n            pass')],
         "cas_check_origine_absente"),
        ("pin blob cible epingle (check)",
         [('        if cible_oid != b["cible"] or sha(new) != b["cible_sha256"]:', '        if False:')],
         "cas_check_blob_cible_inattendu"),
        ("deja egale a la cible (check)",
         [('        if sha(disk) == sha(new):\n            why.append("deja egale a la cible")',
           '        if False:\n            pass')],
         "cas_check_deja_egale"),
        ("corps HTTP encode (check)",
         [('        if enc not in (None, "identity"):\n            why.append("corps HTTP encode %s" % enc)',
           '        if False:\n            pass')],
         "cas_check_http_encode"),
        ("servi porte deja le selecteur (check)",
         [('        if sel_disk != 0:\n            why.append("servi porte deja le selecteur (%d)" % sel_disk)',
           '        if False:\n            pass')],
         "cas_check_servi_deja_corrige"),
        ("selecteur cible 0 ou N (check)",
         [('        if sel_new == 0:\n            why.append("cible sans le selecteur (compte 0, attendu 1)")\n'
           '        elif sel_new != 1:\n            why.append("cible : selecteur compte %d (attendu 1)" % sel_new)',
           '        pass')],
         "cas_check_cible_sans_selecteur"),
        ("selecteur cible deux fois (check)",
         [('        if sel_new == 0:\n            why.append("cible sans le selecteur (compte 0, attendu 1)")\n'
           '        elif sel_new != 1:\n            why.append("cible : selecteur compte %d (attendu 1)" % sel_new)',
           '        pass')],
         "cas_check_selecteur_deux_fois"),
        ("liens changes servi/cible (check)",
         [('        if lk_disk != lk_new:\n            why.append("liens changes servi/cible %d/%d" % (lk_disk, lk_new))',
           '        pass')],
         "cas_check_liens_changes"),
        ("liens cible != attendu (check)",
         [('        if lk_new != ATTENDU_LIENS:\n            why.append("liens cible %d != %d" % (lk_new, ATTENDU_LIENS))',
           '        pass')],
         "cas_check_liens_cible_hors_attendu"),
        ("liens (les deux gardes ensemble)",
         [('        if lk_disk != lk_new:\n            why.append("liens changes servi/cible %d/%d" % (lk_disk, lk_new))\n'
           '        if lk_new != ATTENDU_LIENS:\n            why.append("liens cible %d != %d" % (lk_new, ATTENDU_LIENS))',
           '        pass')],
         "cas_check_liens_changes"),
        ("HTTP != 200 (check)",
         [('        if st != 200:\n            why.append(libelle_http(st, hdrs))', '        pass')],
         "cas_check_http_404"),
        ("HTTP != disque (check)",
         [('        if sha(net) != sha(disk):\n            why.append("HTTP != disque")', '        pass')],
         "cas_check_http_differe"),
        ("plan invalide sur check en echec",
         [('        invalider_plan()', '        pass')],
         "cas_check_plan_invalide_sur_echec"),
        ("hors-depot dans l'arbre servi",
         [('    if sous(HORS_DEPOT, ROOT):\n        die("hors-depot dans l\'arbre servi")', '    if False:\n        pass')],
         "cas_check_hors_depot_interdit"),
        ("hors-depot dans le depot",
         [('    if sous(HORS_DEPOT, REPO):\n        die("hors-depot dans le depot")', '    if False:\n        pass')],
         "cas_check_hors_depot_interdit"),
        ("fenetre apply",
         [('    garde_fenetre()\n    dest = os.path.join(ROOT, name)', '    pass\n    dest = os.path.join(ROOT, name)')],
         "cas_pose_hors_fenetre"),
        ("fenetre pose (garde de pose ET garde d'apply)",
         [('    garde_fenetre()\n    dest = os.path.join(ROOT, name)', '    pass\n    dest = os.path.join(ROOT, name)'),
          ('    garde_fenetre()\n    LOT_DIR[0] = None', '    pass\n    LOT_DIR[0] = None')],
         "cas_pose_hors_fenetre"),
        ("lot exactement les 8 pages (pose)",
         [('    if sorted(lot) != sorted(noms) or sorted(plan["fiches"]) != sorted(noms):', '    if False:')],
         "cas_apply_hors_perimetre"),
        ("hors perimetre (apply)",
         [('    if name not in plan["lot"]:\n        die("hors perimetre : le plan W2-86 ne pose que les 8 pages Sophismes")',
           '    if False:\n        pass')],
         "cas_apply_hors_perimetre"),
        ("servi disque = blob avant (apply)",
         [('    if sha(disk) != row["servi_sha256"] or row["servi_blob"] != b["avant"]:\n'
           '        die("servi disque %s n\'est pas le blob avant epingle %s - rejouer check" % (\n'
           '            sha(disk)[:12], b["avant"][:8]))\n'
           '    st, hdrs, net = http(name)\n'
           '    if st != 200 or sha(net) != row["servi_sha256"]:\n'
           '        die("servi %s n\'est pas celui de l\'essai a blanc (%s)" % (libelle_http(st, hdrs), sha(net)[:12]))\n',
           '    st, hdrs, net = http(name)\n')],
         "cas_apply_servi_modifie_apres_check"),
        ("master porte toujours le blob cible (apply)",
         [('    if git("rev-parse", "%s:%s" % (REF, row["path"])) != row["cible_blob"]:\n'
           '        die("master ne porte plus ce blob a ce chemin - rejouer check")', '    if False:\n        pass')],
         "cas_apply_master_bouge"),
        ("cible du plan = blob cible epingle (apply)",
         [('    if sha(new) != row["cible_sha256"] or sha(new) != b["cible_sha256"] or row["cible_blob"] != b["cible"]:\n'
           '        die("cible %s differente du blob cible epingle %s" % (sha(new)[:12], b["cible"][:8]))', '    pass')],
         "cas_apply_plan_forge"),
        ("attribut lecture seule (apply)",
         [('    if lecture_seule(dest):\n        die("attribut lecture seule sur la fiche servie")\n'
           '    before = rights(dest)\n    # Sauvegarde hors depot',
           '    before = rights(dest)\n    # Sauvegarde hors depot')],
         "cas_apply_lecture_seule"),
        ("sauvegarde relue avant ecriture",
         [('    with open(bk, "rb") as f:\n        if sha(f.read()) != servi_sha256:\n            die("sauvegarde differente du servi")',
           '    pass')],
         "cas_apply_sauvegarde_copie_corrompue"),
        ("droits changes apres ecriture (apply)",
         [('    if not same:\n        line["verdict"] = "ARRET droits changes"\n        log(bdir, line)\n'
           '        die("droits changes apres ecriture : %s" % detail)', '    pass')],
         "cas_apply_droits_changes"),
        ("remise de la sauvegarde sur HTTP non 200",
         [('            write_in_place(dest, disk)\n            back = read_disk(name)', '            back = disk')],
         "cas_apply_http_500_remet"),
        ("cache 6 essais -> exit 4",
         [('        line["verdict"] = "ARRET HTTP != cible apres 6 essais (disque = cible)"\n'
           '        log(bdir, line)\n'
           '        die("HTTP apres %d %d/%s != cible (6 essais) ; disque = cible" % (st, len(net), sha(net)[:12]), 4)',
           '        return 0')],
         "cas_apply_cache_six_essais"),
        ("restore : servi ni avant ni cible",
         [('    if sha(disk) != row["cible_sha256"]:\n'
           '        die("servi %s ni l\'avant ni la cible posee - arret, rien ecrit" % sha(disk)[:12])',
           '    if False:\n        pass')],
         "cas_restore_servi_etranger"),
        ("restore : sauvegarde = servi de l'essai a blanc",
         [('    if sha(old) != row["servi_sha256"]:\n'
           '        die("sauvegarde %s differente du servi de l\'essai a blanc %s" % (sha(old)[:12], row["servi_sha256"][:12]))',
           '    if False:\n        pass')],
         "cas_restore_sauvegarde_differente"),
        ("restore : deja a l'avant",
         [('    if sha(disk) == row["servi_sha256"]:\n'
           '        print("DEJA %s: servi = avant %d/%s, rien a faire" % (name, len(disk), sha(disk)[:12]))\n        return 0',
           '    pass')],
         "cas_restore_deja_avant"),
        ("pose : DEJA exige HTTP = cible",
         [('                if st != 200 or sha(net) != row["cible_sha256"]:\n'
           '                    die("deja pose sur le disque mais servi %s %s - arret" % (\n'
           '                        libelle_http(st, hdrs), sha(net)[:12]))', '                pass')],
         "cas_pose_deja_servi_perime"),
    ]

    def test_mutants(self):
        tues, survivants = [], []
        for libelle, remplacements, cas in self.MUTANTS:
            m = mutant(remplacements)
            try:
                getattr(self, cas)(m)
            except AssertionError as e:
                tues.append((libelle, cas, "assert: %s" % (str(e).splitlines()[0][:110] if str(e) else "")))
            except Exception as e:  # le mutant casse autrement : la garde etait portee par ce chemin
                tues.append((libelle, cas, "%s: %s" % (type(e).__name__, str(e)[:90])))
            else:
                survivants.append((libelle, cas))
        print("\nMUTANTS : %d/%d tues" % (len(tues), len(self.MUTANTS)))
        for libelle, cas, comment in tues:
            print("  tue   %-46s <- %s (%s)" % (libelle, cas, comment))
        for libelle, cas in survivants:
            print("  SURVIT %-45s <- %s" % (libelle, cas))
        self.assertEqual(survivants, [], "mutant(s) survivant(s) : le banc accuse le banc")


if __name__ == "__main__":
    unittest.main(verbosity=2)
