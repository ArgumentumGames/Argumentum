#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc hors ligne de scripts/triage/reponse-due.py (#2652, P24-134) — std-lib seule.

    python -I tools/test_2652-reponse-due.py

Le banc éprouve l'organe « réponse due » sans réseau : un faux `gh` sert des données
synthétiques (la chronologie réelle de #2630 pour le témoin, plus des fils construits
pour chaque règle). Chaque vérification est jouée sur la source saine (doit être verte)
puis sur une version mutée de la ligne qu'elle regarde (doit être rouge) : un mutant qui
survit nomme le trou et met le banc à 1. Un mutant n'est crédité tué que par une
vérification verte sur l'outil sain — tuer une vérification rouge ne prouve rien.

TÉMOIN (Epic #2652). Rejoué au 2026-12-19T04:30:00Z, l'organe rend #2630 « due » depuis
environ 32 h : dernier message d'Adeline le 2026-12-17T20:30:10Z, la réponse du cluster
est datée 2026-12-19T04:34:59Z — postérieure à l'instant rejoué, donc ignorée. Les dates
et auteurs sont ceux mesurés sur GitHub le 2026-12-21T00:18Z (13 commentaires de #2630).

MUTANTS (ceux de la fiche, plus les gardes de l'organe) :
  - issue fermée : `state=open` la fait disparaître — rouge ;
  - PR (ouverte ou fusionnée) : un filtre « pas une PR » la fait disparaître — rouge ;
  - un message d'agent postérieur éteint l'alerte ; l'ordre inverse la rallume — rouge ;
  - un échec d'API rend 2, jamais 0 ; la panne déguisée en `[]` rend 0 — rouge ;
  - la fenêtre `--days`, la casse des logins, le préfixe `app/`, les bots (type et nom),
    le corps seul, le rejeu (`--now`), le repli par fil et le tri par attente.

SUITE P24-136 (#2655, revue de fusion d'ai-01 — deux mutants lui ont survécu) :
  - `repli-premier` : dans le repli par fil, garder le PREMIER commentaire au lieu du plus
    récent — tué par `repli_dernier_commentaire` (deux commentaires sur un fil qui passe
    par le repli) ;
  - `commentaire-priorite` : à la même seconde, le corps l'emporte sur le commentaire —
    tué par `commentaire_prioritaire` ;
  - `cluster-sans-epita`, `cluster-sans-web1` : la liste par défaut perd un des deux
    comptes de lanes ajoutés le 21/12 (`jsboigeEpita`, `MyIA-Web1`) — tués par
    `cluster_par_defaut`.

Le banc éprouve la liste PAR DÉFAUT : `TRIAGE_CLUSTER_LOGINS` est ignoré du banc (la
variable reste honorée par l'organe en usage réel).

Condition d'exécution : std-lib seule, hors ligne, aucun artefact, aucun appel réseau.
"""
import io
import json
import os
import re
import sys
import types
import urllib.parse
from datetime import datetime, timedelta, timezone

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "..", "scripts", "triage", "reponse-due.py")
with open(OUTIL, encoding="utf-8") as _f:
    SRC = _f.read()

REPO = "ArgumentumGames/Argumentum"
NOW = "2026-12-21T00:30:00Z"
REPLAY = "2026-12-19T04:30:00Z"
CLUSTER = "jsboige,myia-ai-01,myia-po-2023,myia-po-2024,app/dependabot"


# --- chargement de l'organe (nom de fichier à tiret : exec dans un module) -------------

def instrument(src=SRC):
    m = types.ModuleType("reponse_due")
    m.__file__ = OUTIL
    exec(compile(src, OUTIL, "exec"), m.__dict__)
    return m


# --- faux GitHub : un `gh api` en mémoire, table stricte ---------------------------------

def _user(login, utype="User"):
    return {"login": login, "type": utype}


def _issue(number, state, created, updated, login, comments, utype="User",
           pr=False, merged=None, title=None):
    obj = {"number": number, "state": state, "created_at": created, "updated_at": updated,
           "user": _user(login, utype), "comments": comments,
           "title": title or ("Sujet %d" % number),
           "html_url": "https://github.com/%s/issues/%d" % (REPO, number)}
    if pr:
        obj["pull_request"] = {"url": "https://api.github.com/repos/%s/pulls/%d" % (REPO, number),
                               "html_url": obj["html_url"], "merged_at": merged}
    return obj


def _comment(number, created, login, utype="User"):
    return {"issue_url": "https://api.github.com/repos/%s/issues/%d" % (REPO, number),
            "created_at": created, "user": _user(login, utype)}


# La chronologie réelle de #2630 (mesurée le 2026-12-21T00:18Z) : corps 17/12 19:54:20Z,
# 4 commentaires d'Adeline, puis la réponse du cluster 19/12 04:34:59Z, etc. — 13 commentaires.
T2630_COMMENTS = [
    ("2026-12-17T20:10:35Z", "addinette", "User"),
    ("2026-12-17T20:16:25Z", "addinette", "User"),
    ("2026-12-17T20:21:31Z", "addinette", "User"),
    ("2026-12-17T20:30:10Z", "addinette", "User"),
    ("2026-12-19T04:34:59Z", "jsboige", "User"),
    ("2026-12-19T12:40:10Z", "jsboige", "User"),
    ("2026-12-19T16:37:38Z", "addinette", "User"),
    ("2026-12-19T16:41:28Z", "addinette", "User"),
    ("2026-12-20T00:10:16Z", "jsboige", "User"),
    ("2026-12-20T00:10:20Z", "jsboige", "User"),
    ("2026-12-20T00:10:24Z", "jsboige", "User"),
    ("2026-12-20T22:43:38Z", "addinette", "User"),
    ("2026-12-20T22:49:33Z", "jsboige", "User"),
]


def fixture():
    """Construit (threads, comments) — cohérent par construction (compte de commentaires vérifié)."""
    threads, comments = [], []

    def th(*a, **k):
        threads.append(_issue(*a, **k))

    def cm(number, created, login, utype="User"):
        comments.append(_comment(number, created, login, utype))

    # Témoin : #2630 (13 commentaires réels)
    th(2630, "open", "2026-12-17T19:54:20Z", "2026-12-20T22:51:08Z", "addinette", 13, title="Marketing")
    for created, login, utype in T2630_COMMENTS:
        cm(2630, created, login, utype)

    # #2701 : issue FERMÉE, dernier message externe (addinette) — reste vue
    th(2701, "closed", "2026-12-18T08:00:00Z", "2026-12-19T10:00:00Z", "addinette", 1)
    cm(2701, "2026-12-19T10:00:00Z", "addinette")

    # #2702 : PR OUVERTE, dernier message externe
    th(2702, "open", "2026-12-19T09:00:00Z", "2026-12-20T08:00:00Z", "jsboige", 1, pr=True)
    cm(2702, "2026-12-20T08:00:00Z", "addinette")

    # #2712 : PR FUSIONNÉE, dernier message externe
    th(2712, "closed", "2026-12-17T10:00:00Z", "2026-12-18T15:00:00Z", "jsboige", 1,
       pr=True, merged="2026-12-18T15:00:00Z")
    cm(2712, "2026-12-18T12:00:00Z", "addinette")

    # #2703 : message externe puis réponse du cluster — alerte éteinte
    th(2703, "open", "2026-12-19T08:00:00Z", "2026-12-19T10:00:00Z", "jsboige", 2)
    cm(2703, "2026-12-19T09:00:00Z", "addinette")
    cm(2703, "2026-12-19T10:00:00Z", "jsboige")

    # #2704 : dernier message d'un bot par TYPE (login hors motif de nom)
    th(2704, "open", "2026-12-18T00:00:00Z", "2026-12-19T00:00:00Z", "jsboige", 1)
    cm(2704, "2026-12-19T00:00:00Z", "renovate-bot", "Bot")

    # #2714 : login de bot mais type User — le filtre de NOM doit tenir seul
    th(2714, "open", "2026-12-18T10:00:00Z", "2026-12-19T00:00:00Z", "jsboige", 1)
    cm(2714, "2026-12-19T00:00:00Z", "github-actions[bot]", "User")

    # #2705 : corps seul (aucun commentaire) d'un auteur externe — dû
    th(2705, "open", "2026-12-20T06:00:00Z", "2026-12-20T06:00:00Z", "addinette", 0)

    # #2706 : que du cluster — jamais dû
    th(2706, "open", "2026-12-19T00:00:00Z", "2026-12-19T05:00:00Z", "jsboige", 1)
    cm(2706, "2026-12-19T05:00:00Z", "jsboige")

    # #2707 : hors fenêtre (mis à jour le 01/11) — vu seulement avec --days 60
    th(2707, "open", "2026-10-01T00:00:00Z", "2026-11-01T00:00:00Z", "addinette", 1)
    cm(2707, "2026-11-01T00:00:00Z", "addinette")

    # #2708 : login du cluster à la casse près
    th(2708, "open", "2026-12-19T12:00:00Z", "2026-12-20T05:00:00Z", "jsboige", 1)
    cm(2708, "2026-12-20T05:00:00Z", "Myia-PO-2024")

    # #2709 : dernier commentaire (12/12) plus ancien que 120 commentaires de remplissage
    #         sur #2799 → page 2 du flux ; avec --max-pages 1, seul le repli par fil le trouve.
    th(2709, "open", "2026-12-10T00:00:00Z", "2026-12-12T00:00:00Z", "jsboige", 1)
    cm(2709, "2026-12-12T00:00:00Z", "addinette")

    # #2710 : ouvert APRÈS l'instant rejoué — absent du rejeu, dû maintenant
    th(2710, "open", "2026-12-20T23:00:00Z", "2026-12-20T23:00:00Z", "addinette", 0)

    # #2799 : remplissage (120 commentaires du cluster, 13/12 00:00Z + i heures)
    base = datetime(2026, 12, 13, 0, 0, 0, tzinfo=timezone.utc)
    for i in range(120):
        when = (base + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M:%SZ")
        cm(2799, when, "jsboige")
    th(2799, "open", "2026-12-12T00:00:00Z", "2026-12-17T23:00:00Z", "jsboige", 120)

    # cohérence par construction : le compteur `comments` du listing = les commentaires servis
    counts = {}
    for c in comments:
        n = int(c["issue_url"].rsplit("/", 1)[-1])
        counts[n] = counts.get(n, 0) + 1
    for t in threads:
        assert t["comments"] == counts.get(t["number"], 0), \
            "fixture : #%d annonce %d commentaires, %d servis" % (t["number"], t["comments"], counts.get(t["number"], 0))
    return threads, comments


class FauxGitHub:
    """`gh api` en mémoire. Table STRICTE : un endpoint non prévu échoue bruyamment."""

    def __init__(self, threads, comments):
        self.threads = threads
        self.comments = comments
        self.calls = []
        self.panne = None      # (sous-chaîne du chemin, (rc, out, err))

    def __call__(self, args):
        if not args or args[0] != "api":
            return 1, "", "faux gh : commande inattendue : %r" % (args,)
        flags = [a for a in args[1:] if a.startswith("--")]
        rest = [a for a in args[1:] if not a.startswith("--")]
        if not rest:
            return 1, "", "faux gh : chemin absent"
        path = rest[-1]
        self.calls.append(path)
        if self.panne and self.panne[0] in path:
            return self.panne[1]
        split = urllib.parse.urlsplit(path)
        qs = urllib.parse.parse_qs(split.query)
        paginate = "--paginate" in flags
        m = re.search(r"/issues/(\d+)/comments$", split.path)
        if m:
            number = int(m.group(1))
            items = [c for c in self.comments
                     if int(c["issue_url"].rsplit("/", 1)[-1]) == number]
            items.sort(key=lambda c: c["created_at"])          # ordre croissant par défaut
            return self._page(items, qs, paginate)
        if split.path.endswith("/issues/comments"):
            items = list(self.comments)
            direction = (qs.get("direction") or ["asc"])[0]
            items.sort(key=lambda c: c["created_at"], reverse=(direction == "desc"))
            return self._page(items, qs, paginate)
        if split.path.endswith("/issues"):
            items = list(self.threads)
            state = (qs.get("state") or ["open"])[0]            # défaut GitHub : open
            if state != "all":
                items = [t for t in items if t["state"] == state]
            since = (qs.get("since") or [None])[0]
            if since:
                items = [t for t in items if t["updated_at"] >= since]
            sort = (qs.get("sort") or ["created"])[0]
            key = "updated_at" if sort == "updated" else "created_at"
            direction = (qs.get("direction") or ["desc"])[0]
            items.sort(key=lambda t: (t[key], t["number"]), reverse=(direction == "desc"))
            return self._page(items, qs, paginate)
        return 1, "", "faux gh : endpoint inattendu : %s" % path

    @staticmethod
    def _page(items, qs, paginate):
        per_page = int((qs.get("per_page") or ["30"])[0])
        page = int((qs.get("page") or ["1"])[0])
        total_pages = max(1, (len(items) + per_page - 1) // per_page)

        def chunk(p):
            return items[(p - 1) * per_page: p * per_page]

        if paginate:
            # `gh api --paginate` colle les pages JSON les unes aux autres (tableaux nus)
            return 0, "".join(json.dumps(chunk(p)) for p in range(1, total_pages + 1)), ""
        return 0, json.dumps(chunk(page)), ""


# --- exécution -------------------------------------------------------------------------

def run(mod, argv, faux=None):
    faux = faux if faux is not None else FauxGitHub(*fixture())
    out, err = io.StringIO(), io.StringIO()
    rc = mod.main(["--repo", REPO] + list(argv), runner=faux, out=out, err=err)
    return rc, out.getvalue(), err.getvalue()


def numbers(out):
    return [int(x) for x in re.findall(r"(?m)^\s+#(\d+)\s+attente", out)]


# --- vérifications -----------------------------------------------------------------------

def v_temoin_rejeu_2630(mod):
    rc, out, err = run(mod, ["--now", REPLAY])
    assert rc == 1, "rc attendu 1, lu %r (err=%r)" % (rc, err[:200])
    m = re.search(r"(?m)^\s+#2630\s+attente ([0-9.]+) h\s+\[addinette\].*dernier message 2026-12-17T20:30:10Z", out)
    assert m, "ligne #2630 [addinette] 2026-12-17T20:30:10Z absente :\n" + out
    wait = float(m.group(1))
    assert abs(wait - 32.0) <= 0.05, "attente attendue ~32.0 h, lu %.3f" % wait
    assert "0 repli(s) par fil" in out, "le rejeu ne devrait pas avoir besoin du repli :\n" + out


def v_temoin_reponse_eteint(mod):
    rc, out, err = run(mod, ["--now", "2026-12-19T05:00:00Z"])
    assert 2630 not in numbers(out), "la reponse du cluster (04:34:59Z) n'eteint pas #2630 :\n" + out


def v_rejeu_fils_posterieurs(mod):
    rc, out, err = run(mod, ["--now", REPLAY])
    nums = numbers(out)
    assert 2710 not in nums, "fil cree apres l'instant rejoue vu dans le rejeu :\n" + out
    rc2, out2, err2 = run(mod, ["--now", NOW])
    assert 2710 in numbers(out2), "fil externe posterieur absent hors rejeu :\n" + out2


def v_issue_fermee_vue(mod):
    rc, out, err = run(mod, ["--now", NOW])
    assert 2701 in numbers(out), "issue fermee #2701 absente :\n" + out
    assert "issue fermée" in out, out


def v_pr_vue(mod):
    rc, out, err = run(mod, ["--now", NOW])
    nums = numbers(out)
    assert 2702 in nums, "PR ouverte #2702 absente :\n" + out
    assert 2712 in nums, "PR fusionnee #2712 absente :\n" + out
    assert "PR fusionnée" in out, out


def v_extinction_par_cluster(mod):
    rc, out, err = run(mod, ["--now", NOW])
    assert 2703 not in numbers(out), "message d'agent posterieur non pris en compte :\n" + out


def v_bots_non_dus(mod):
    rc, out, err = run(mod, ["--now", NOW])
    nums = numbers(out)
    assert 2704 not in nums, "bot (type Bot) compte comme externe :\n" + out
    assert 2714 not in nums, "login de bot (type User) compte comme externe :\n" + out


def v_corps_seul_du(mod):
    rc, out, err = run(mod, ["--now", NOW])
    nums = numbers(out)
    assert 2705 in nums, "corps seul d'auteur externe (#2705) absent :\n" + out
    assert 2710 in nums, "#2710 absent :\n" + out


def v_attente_en_heures(mod):
    rc, out, err = run(mod, ["--now", NOW])
    for number, want in ((2702, "16.5"), (2705, "18.5"), (2701, "38.5")):
        m = re.search(r"#%d\s+attente ([0-9.]+) h" % number, out)
        assert m, "#%d absent :\n%s" % (number, out)
        assert m.group(1) == want, "#%d : attente %s h, attendu %s" % (number, m.group(1), want)


def v_cluster_seul_non_du(mod):
    rc, out, err = run(mod, ["--now", NOW])
    assert 2706 not in numbers(out), out
    assert 2799 not in numbers(out), out


def v_fenetre_n_jours(mod):
    rc, out, err = run(mod, ["--now", NOW])
    assert 2707 not in numbers(out), "fil hors fenetre 14 j vu :\n" + out
    rc2, out2, err2 = run(mod, ["--now", NOW, "--days", "60"])
    assert 2707 in numbers(out2), "--days 60 ne voit pas #2707 :\n" + out2


def v_casse_cluster(mod):
    rc, out, err = run(mod, ["--now", NOW])
    assert 2708 not in numbers(out), "login du cluster a la casse pres compte comme externe :\n" + out


def v_prefixe_app(mod):
    cl = mod.cluster_logins("app/robot-alpha,jsboige")
    assert "robot-alpha" in cl and "app/robot-alpha" not in cl, cl
    assert not mod.is_external("robot-alpha", "User", cl), "le prefixe app/ n'est pas retire"
    assert mod.is_external("robot-alpha", "User", mod.cluster_logins("jsboige")), \
        "sans app/ dans la liste, robot-alpha doit rester externe"


def v_repli_par_fil(mod):
    rc, out, err = run(mod, ["--now", NOW, "--max-pages", "1"])
    assert 2709 in numbers(out), "fil resolu par repli (commentaire en page 2) manquant :\n" + out
    assert "1 repli(s) par fil" in out, out
    rc2, out2, err2 = run(mod, ["--now", NOW])
    assert "0 repli(s) par fil" in out2 and "2 page(s) de commentaires" in out2, out2


def v_ordre_attente(mod):
    rc, out, err = run(mod, ["--now", NOW])
    assert numbers(out) == [2709, 2712, 2701, 2705, 2702, 2710], numbers(out)


def v_panne_api_code_2(mod):
    for needle, rep in (("issues/comments", (1, "", "HTTP 502: Bad Gateway")),
                        ("/issues?", (1, "", "HTTP 500: Internal Server Error")),
                        ("/issues?", (0, "", "")),                       # rc 0 mais sortie vide
                        ("/issues?", (0, "<html>pas du json</html>", ""))):  # sortie illisible
        faux = FauxGitHub(*fixture())
        faux.panne = (needle, rep)
        out, err = io.StringIO(), io.StringIO()
        rc = mod.main(["--repo", REPO, "--now", NOW], runner=faux, out=out, err=err)
        assert rc == 2, "panne %r : rc attendu 2, lu %r" % (rep[:2], rc)
        assert "ORGANE AVEUGLE" in err.getvalue(), "panne %r : cri absent de stderr : %r" % (rep[:2], err.getvalue())
        assert out.getvalue() == "", "panne %r : sortie standard non vide : %r" % (rep[:2], out.getvalue())


def v_rien_code_0(mod):
    threads = [_issue(3000, "open", "2026-12-20T00:00:00Z", "2026-12-20T01:00:00Z", "jsboige", 1)]
    comments = [_comment(3000, "2026-12-20T01:00:00Z", "jsboige")]
    rc, out, err = run(mod, ["--now", NOW], FauxGitHub(threads, comments))
    assert rc == 0, "rc attendu 0, lu %r — %s" % (rc, out)
    assert "aucune" in out, out


# --- suite P24-136 (#2655) : les deux mutants survivants et la liste par défaut --------------

def v_repli_dernier_commentaire(mod):
    """Le repli par fil juge le PLUS RÉCENT commentaire daté <= now, pas le premier servi.

    L'endpoint par fil rend les commentaires du plus ancien au plus récent. #2731 et #2732
    portent deux commentaires plus anciens que la page 1 du flux : `--max-pages 1` les
    renvoie au repli (comme #2709), et le jugement dépend alors de la seule ligne du choix.
    """
    threads, comments = fixture()
    # #2731 : ancien message externe, puis réponse du cluster — alerte éteinte
    threads.append(_issue(2731, "open", "2026-12-10T08:00:00Z", "2026-12-11T10:00:00Z", "jsboige", 2))
    comments.append(_comment(2731, "2026-12-10T10:00:00Z", "addinette"))
    comments.append(_comment(2731, "2026-12-11T10:00:00Z", "jsboige"))
    # #2732 : que du cluster, puis message externe — dû
    threads.append(_issue(2732, "open", "2026-12-10T08:00:00Z", "2026-12-11T08:00:00Z", "jsboige", 2))
    comments.append(_comment(2732, "2026-12-10T08:30:00Z", "jsboige"))
    comments.append(_comment(2732, "2026-12-11T08:00:00Z", "addinette"))
    faux = FauxGitHub(threads, comments)
    rc, out, err = run(mod, ["--now", NOW, "--max-pages", "1"], faux)
    assert rc == 1, "rc attendu 1, lu %r (err=%r)" % (rc, err[:200])
    assert "3 repli(s) par fil" in out, "attendu 3 replis (#2709, #2731, #2732) :\n" + out
    lus = [p for p in faux.calls if p.endswith("/issues/2731/comments?per_page=100")
           or p.endswith("/issues/2732/comments?per_page=100")]
    assert len(lus) == 2, "les fils #2731 et #2732 doivent passer par le repli, appels lus : %r" % faux.calls
    assert 2731 not in numbers(out), \
        "le repli juge #2731 sur son ANCIEN message externe au lieu de la réponse du cluster :\n" + out
    m = re.search(r"(?m)^\s+#2732\s+attente ([0-9.]+) h\s+\[addinette\].*dernier message 2026-12-11T08:00:00Z", out)
    assert m, "#2732 dû (dernier message addinette 2026-12-11T08:00:00Z) absent :\n" + out
    assert m.group(1) == "232.5", "#2732 : attente %s h, attendu 232.5" % m.group(1)


def v_commentaire_prioritaire(mod):
    """Corps et commentaire à la même seconde : le commentaire fait foi."""
    same = "2026-12-20T06:00:00Z"
    threads = [
        _issue(2741, "open", same, same, "addinette", 1),      # externe, répondu par le cluster
        _issue(2742, "open", same, same, "jsboige", 1),         # cluster, repris par un externe
    ]
    comments = [
        _comment(2741, same, "jsboige"),
        _comment(2742, same, "addinette"),
    ]
    rc, out, err = run(mod, ["--now", NOW], FauxGitHub(threads, comments))
    assert rc == 1, "rc attendu 1, lu %r (err=%r)" % (rc, err[:200])
    assert numbers(out) == [2742], \
        "à la même seconde, le commentaire doit l'emporter sur le corps (dû : #2742 seul) :\n" + out
    assert re.search(r"(?m)^\s+#2742\s+attente 18\.5 h\s+\[addinette\]", out), out


def v_cluster_par_defaut(mod):
    """La liste par défaut porte `jsboigeEpita` (po-2023) et `MyIA-Web1` (web2) — #2655."""
    avant = os.environ.pop("TRIAGE_CLUSTER_LOGINS", None)
    try:
        cl = mod.cluster_logins(mod.DEFAULT_CLUSTER)
        assert "jsboigeepita" in cl and "myia-web1" in cl, "liste par défaut : %r" % sorted(cl)
        for login in ("jsboigeEpita", "JsbOigeEpita", "MyIA-Web1", "myia-web1", "MYIA-WEB1"):
            assert not mod.is_external(login, "User", cl), "%s lu comme externe (liste par défaut)" % login
        assert mod.is_external("jsboigeEpita", "User", mod.cluster_logins("jsboige")), \
            "TRIAGE_CLUSTER_LOGINS remplace la liste : sans jsboigeEpita, il doit rester externe"
        threads = [
            _issue(3101, "open", "2026-12-20T06:00:00Z", "2026-12-20T06:00:00Z", "MyIA-Web1", 0),
            _issue(3102, "open", "2026-12-20T06:00:00Z", "2026-12-20T06:00:00Z", "jsboigeEpita", 0),
            _issue(3103, "open", "2026-12-20T06:00:00Z", "2026-12-20T06:00:00Z", "addinette", 0),
        ]
        rc, out, err = run(mod, ["--now", NOW], FauxGitHub(threads, []))
        assert rc == 1, "rc attendu 1, lu %r (err=%r)" % (rc, err[:200])
        assert numbers(out) == [3103], \
            "avec la liste par défaut, seuls les fils externes sont dus (#3103 seul) :\n" + out
    finally:
        if avant is not None:
            os.environ["TRIAGE_CLUSTER_LOGINS"] = avant


CHECKS = [
    ("temoin_rejeu_2630", v_temoin_rejeu_2630),
    ("temoin_reponse_eteint", v_temoin_reponse_eteint),
    ("rejeu_fils_posterieurs", v_rejeu_fils_posterieurs),
    ("issue_fermee_vue", v_issue_fermee_vue),
    ("pr_vue", v_pr_vue),
    ("extinction_par_cluster", v_extinction_par_cluster),
    ("bots_non_dus", v_bots_non_dus),
    ("corps_seul_du", v_corps_seul_du),
    ("attente_en_heures", v_attente_en_heures),
    ("cluster_seul_non_du", v_cluster_seul_non_du),
    ("fenetre_n_jours", v_fenetre_n_jours),
    ("casse_cluster", v_casse_cluster),
    ("prefixe_app", v_prefixe_app),
    ("repli_par_fil", v_repli_par_fil),
    ("ordre_attente", v_ordre_attente),
    ("panne_api_code_2", v_panne_api_code_2),
    ("rien_code_0", v_rien_code_0),
    ("repli_dernier_commentaire", v_repli_dernier_commentaire),
    ("commentaire_prioritaire", v_commentaire_prioritaire),
    ("cluster_par_defaut", v_cluster_par_defaut),
]


# --- mutants -------------------------------------------------------------------------------

MUT = {}


def mutant(nom, aiguille, remplacement, n=1):
    got = SRC.count(aiguille)
    assert got == n, "mutant %s : aiguille presente %d fois (attendu %d) : %r" % (nom, got, n, aiguille[:60])
    MUT[nom] = (aiguille, remplacement)


mutant("etat-ouvert", "issues?state=all&since=%s", "issues?state=open&since=%s")
mutant("sans-pr",
       '        if item["created_at"] > now_iso:      # fil pas encore ouvert à l\'instant rejoué\n            continue',
       '        if item["created_at"] > now_iso or "pull_request" in item:      # fil pas encore ouvert à l\'instant rejoué\n            continue')
mutant("corps-ignore",
       '        messages = [("corps", t["created_at"], t["login"], t["user_type"])]',
       "        messages = []")
mutant("ordre-inverse",
       "        kind, when, login, user_type = max(",
       "        kind, when, login, user_type = min(")
mutant("type-bot",
       '    if (user_type or "User") == "Bot":\n        return False',
       "    if False:\n        return False")
mutant("nom-bot",
       "    if BOT_LOGIN_RE.search(login):\n        return False",
       "    if False:\n        return False")
mutant("casse-cluster",
       "    return login.lower() not in cluster",
       "    return login not in cluster")
mutant("prefixe-app",
       '        if login.lower().startswith("app/"):\n            login = login[4:]',
       "        if False:\n            login = login[4:]")
mutant("panne-en-vide",
       '    if rc != 0:\n        raise ApiError("%s : appel API en échec (rc=%s) — %s — endpoint : %s"\n                       % (what, rc, _first_line(err) or "sans message", path))',
       '    if rc != 0:\n        return "[]"')
mutant("fenetre-ignoree",
       "    since = fmt_iso(now_dt - timedelta(days=days))",
       '    since = "1970-01-01T00:00:00Z"')
mutant("repli-supprime",
       "    for number in sorted(pending):\n        fallback += 1",
       "    for number in ():\n        fallback += 1")
mutant("commentaire-futur",
       "            if number in pending and created <= now_iso:",
       "            if number in pending:")
mutant("tri-attente",
       '    due.sort(key=lambda d: (-d["wait_hours"], d["number"]))',
       '    due.sort(key=lambda d: (d["wait_hours"], d["number"]))')
mutant("regle-anciennete", "        if oldest:\n", "        if False:\n")
mutant("fils-futur",
       '        if item["created_at"] > now_iso:      # fil pas encore ouvert à l\'instant rejoué\n            continue',
       '        if False:      # fil pas encore ouvert à l\'instant rejoué\n            continue')
# --- P24-136 (#2655) ---------------------------------------------------------------
mutant("repli-premier",
       '            if created <= now_iso and (best is None or created > best["created_at"]):',
       '            if created <= now_iso and best is None:')
mutant("commentaire-priorite",
       '            messages, key=lambda m: (m[1], 1 if m[0] == "commentaire" else 0))',
       '            messages, key=lambda m: (m[1], 0))')
mutant("cluster-sans-epita", '"jsboigeEpita,MyIA-Web1")', '"MyIA-Web1")')
mutant("cluster-sans-web1", '"jsboigeEpita,MyIA-Web1")', '"jsboigeEpita")')


def outcomes(src):
    """Joue les vérifications sur une source ; rend {nom: message d'échec ou None}."""
    mod = instrument(src)
    res = {}
    for name, fn in CHECKS:
        try:
            fn(mod)
            res[name] = None
        except Exception as exc:                     # assertion, plantage : tout échec tue le mutant
            res[name] = "%s: %s" % (type(exc).__name__, str(exc).split("\n")[0][:160])
    return res


def main():
    rc = 0
    os.environ.pop("TRIAGE_CLUSTER_LOGINS", None)      # le banc éprouve la liste PAR DÉFAUT
    sain = outcomes(SRC)
    ok = sum(1 for v in sain.values() if v is None)
    for name, failure in sain.items():
        print("%s %s%s" % ("OK  " if failure is None else "FAIL", name, "" if failure is None else " : " + failure))
    if ok != len(CHECKS):
        rc = 1

    killed = 0
    for nom, (needle, repl) in MUT.items():
        src = SRC.replace(needle, repl)
        try:
            compile(src, OUTIL, "exec")
        except SyntaxError as exc:
            print("FAIL mutant %s : source mutee invalide (%s)" % (nom, exc))
            rc = 1
            continue
        res = outcomes(src)
        reds = [name for name, failure in res.items() if failure is not None]
        if reds:
            killed += 1
            print("TUE mutant %s : rougit %s" % (nom, ", ".join(reds)))
        else:
            print("FAIL mutant %s : SURVIT a %d verification(s)" % (nom, len(CHECKS)))
            rc = 1

    print("BANC: %d/%d verifications OK | mutants tues %d/%d" % (ok, len(CHECKS), killed, len(MUT)))
    return rc


if __name__ == "__main__":
    sys.exit(main())