#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Organe « réponse due » — chaque fil GitHub où un auteur hors du cluster a parlé en dernier.

    python scripts/triage/reponse-due.py                                   # l'état, maintenant
    python scripts/triage/reponse-due.py --days 30                         # fenêtre réglable
    python scripts/triage/reponse-due.py --now 2026-12-19T04:30:00Z        # rejeu d'un instant passé

POURQUOI CET ORGANE. La cause est mesurée (Epic #2652, volet 1) : #2630 a attendu sa
première réponse environ 32 h, du 17/12 19:54Z au 19/12 04:35Z. `human-requests.sh` la
voyait bien, rejoué sur la fenêtre — mais sa fenêtre fixe de 26 h, avec des passes
espacées de 16 h, laisse un message sortir du champ après une seule passe manquée. Cet
organe ne remplace pas `human-requests.sh` (qui trouve les demandes nouvelles) : il
garde le DÉLAI d'une demande déjà vue, jusqu'à ce qu'une réponse parte.

CE QU'IL REND. Chaque issue ou PR, ouverte OU FERMÉE, mise à jour depuis N jours
(`--days`, défaut 14), dont le DERNIER MESSAGE vient d'un auteur hors `CLUSTER_LOGINS`,
avec l'attente en heures (la plus longue d'abord).

  - Un MESSAGE = le corps d'ouverture (created_at, l'auteur du fil) ou un commentaire
    de conversation (`/issues/comments`, qui couvre issues ET PR). Le plus récent des
    deux, avec ses égalités départagées en faveur du commentaire, fait foi.
  - Les revues formelles (`pulls/{n}/reviews`) ne sont pas comptées comme messages.
    Motifs mesurés le 21/12 : (1) aucun endpoint REST ne les rend globalement — il
    faudrait un appel par PR candidate (~130 sur 14 jours) ; (2) les seules revues du
    dépôt sont déposées par NanoClaw (`clusterManager-Myia`, agent de l'équipe) — les
    compter rendrait chaque PR revue « due » jusqu'au premier commentaire du cluster ;
    (3) zéro commentaire de revue inline dans tout le dépôt (`pulls/comments` → `[]`).
  - `CLUSTER_LOGINS` = la liste de `human-requests.sh` PLUS `jsboigeEpita` (po-2023) et
    `MyIA-Web1` (web2), deux comptes de lanes du cluster — décision de coordination du
    21/12 (#2655, « l'owner peut la réviser »). Sans eux, mesuré le 21/12 04:38Z : les 8
    fils rendus « dus » venaient tous de ces deux comptes, et l'organe sortait toujours 1.
    La variable `TRIAGE_CLUSTER_LOGINS` remplace toute la liste (défaut : la constante
    `DEFAULT_CLUSTER` ci-dessous, qui fait foi ; le préfixe `app/` est retiré avant
    comparaison, la casse est ignorée).
    `human-requests.sh` garde sa liste à lui, qui ne bouge que par une PR dédiée.
  - Un bot n'est jamais « dû » : `user.type == "Bot"`, ou login `dependabot|github-actions|[bot]`.
  - Un message d'un auteur du cluster POSTÉRIEUR au message externe ÉTEINT l'alerte :
    seul le dernier message de chaque fil compte.
  - Fermer l'issue ou fusionner la PR n'éteint rien : seule une réponse le fait.
  - Un fil créé après `--now` (rejeu) n'existe pas encore et est ignoré ; un message
    daté après `--now` non plus — le rejeu lit l'état de l'instant demandé.

CODES DE SORTIE : `0` rien à faire, `1` réponse due (au moins un fil), `2` organe
aveugle — appel API en échec ou réponse illisible. Un 2 n'est JAMAIS lu comme « vide » :
toute panne lève ApiError et rend 2, un cri part sur stderr.

APPELS REST SEULEMENT (`gh api`), jamais GraphQL : la panne fondatrice de
`human-requests.sh` (2026-09-13) était l'épuisement du quota GraphQL partagé par le
compte ; REST a répondu pendant toute la panne.

ÉCONOMIE D'APPELS. La liste des fils (`since=` porte la fenêtre) coûte 1 à 3 appels ;
le flux des commentaires, trié par date décroissante, rend le dernier commentaire de
chaque fil en quelques pages (100 commentaires ≈ 3 jours mesurés le 21/12) ; un fil
dont le dernier commentaire est plus ancien que le flux lu (au-delà de `--max-pages`,
défaut 10) est repris PAR FIL. Aucun état n'est conservé entre deux passes.

TÉMOIN (Epic #2652) : rejoué au 2026-12-19 04:30Z, l'organe rend #2630 « due » depuis
environ 32 h (dernier message d'Adeline le 17/12 20:30:10Z ; la réponse du cluster est
datée 19/12 04:34:59Z, après l'instant rejoué). Rejeu réel mesuré dans
docs/quality/2652-reponse-due-2026-12-21.md ; le banc hors ligne
`tools/test_2652-reponse-due.py` épingle les mêmes faits et les mutants.

CONDITION D'EXÉCUTION : Python ≥ 3.8, bibliothèque standard seule, `gh` authentifié en
usage réel. Le banc est hors ligne (faux `gh`), aucun réseau.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

DEFAULT_REPO = "ArgumentumGames/Argumentum"
DEFAULT_CLUSTER = ("jsboige,myia-ai-01,myia-po-2023,myia-po-2024,app/dependabot,"
                   "jsboigeEpita,MyIA-Web1")
BOT_LOGIN_RE = re.compile(r"dependabot|github-actions|\[bot\]")
DEFAULT_DAYS = 14
DEFAULT_MAX_PAGES = 10


class ApiError(Exception):
    """L'organe ne peut pas lire : jamais un « rien à faire », toujours le code 2."""


def _first_line(text, limit=200):
    for line in (text or "").replace("\r", "").split("\n"):
        if line.strip():
            return line.strip()[:limit]
    return ""


def gh_run(args, timeout=120):
    """Run `gh <args>`; return (returncode, stdout, stderr) as text."""
    try:
        proc = subprocess.run(["gh"] + list(args), capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", "%s: %s" % (type(exc).__name__, exc)
    return (proc.returncode,
            proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


# --- temps -------------------------------------------------------------------

def parse_iso(value):
    text = (value or "").strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def fmt_iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- cluster -----------------------------------------------------------------

def cluster_logins(value=None):
    """Les logins du cluster, en minuscules, préfixe `app/` retiré (même règle que human-requests.sh)."""
    raw = value if value is not None else os.environ.get("TRIAGE_CLUSTER_LOGINS", DEFAULT_CLUSTER)
    out = set()
    for part in raw.split(","):
        login = part.strip()
        if not login:
            continue
        if login.lower().startswith("app/"):
            login = login[4:]
        out.add(login.lower())
    return out


def is_external(login, user_type, cluster):
    """Vrai si l'auteur n'est ni un bot ni un login du cluster (casse ignorée)."""
    login = login or ""
    if (user_type or "User") == "Bot":
        return False
    if BOT_LOGIN_RE.search(login):
        return False
    return login.lower() not in cluster


# --- lecture REST ------------------------------------------------------------

def _call(runner, path, what, paginate=False):
    """Un appel REST via `gh api`. Lève ApiError sur rc != 0 ou sortie vide."""
    args = ["api"]
    if paginate:
        args.append("--paginate")
    args.append(path)
    rc, out, err = runner(args)
    if rc != 0:
        raise ApiError("%s : appel API en échec (rc=%s) — %s — endpoint : %s"
                       % (what, rc, _first_line(err) or "sans message", path))
    if not (out or "").strip():
        raise ApiError("%s : réponse vide — endpoint : %s" % (what, path))
    return out


def _decode_arrays(text, what):
    """Décode un flux de pages JSON : tableaux concaténés (`--paginate`) ou tableau de tableaux."""
    dec = json.JSONDecoder()
    pages = []
    i, n = 0, len(text)
    while True:
        while i < n and text[i].isspace():
            i += 1
        if i >= n:
            break
        try:
            obj, i = dec.raw_decode(text, i)
        except ValueError as exc:
            raise ApiError("%s : réponse non JSON (%s)" % (what, exc))
        pages.append(obj)
    items = []

    def take(obj, depth=0):
        if isinstance(obj, list):
            if depth == 0 and obj and isinstance(obj[0], list):
                for sub in obj:
                    take(sub, depth + 1)
            else:
                items.extend(obj)
        else:
            raise ApiError("%s : forme de réponse inattendue (pas un tableau)" % what)

    for obj in pages:
        take(obj)
    return items


def _get_json(runner, path, what, paginate=False):
    return _decode_arrays(_call(runner, path, what, paginate=paginate), what)


def _issue_number(comment):
    url = comment.get("issue_url") or ""
    tail = url.rstrip("/").rsplit("/", 1)[-1]
    try:
        return int(tail)
    except ValueError:
        raise ApiError("commentaire sans numéro de fil (issue_url=%r)" % url)


def _slim_user(obj):
    user = obj.get("user") or {}
    return {"login": user.get("login") or "", "user_type": user.get("type") or "User"}


def fetch_threads(runner, repo, since, now_iso):
    """Issues + PR (state=all) mises à jour depuis `since` ; celles créées après `now` sont écartées."""
    path = ("repos/%s/issues?state=all&since=%s&sort=updated&direction=desc&per_page=100"
            % (repo, since))
    raw = _get_json(runner, path, "liste des issues et PR", paginate=True)
    threads = []
    for item in raw:
        if not isinstance(item, dict) or "number" not in item or "created_at" not in item:
            raise ApiError("liste des issues et PR : entrée sans numéro ou sans created_at")
        if item["created_at"] > now_iso:      # fil pas encore ouvert à l'instant rejoué
            continue
        pr = item.get("pull_request") if isinstance(item.get("pull_request"), dict) else None
        slim = _slim_user(item)
        threads.append({
            "number": int(item["number"]),
            "state": item.get("state") or "",
            "is_pr": pr is not None,
            "merged": bool(pr and pr.get("merged_at")),
            "title": item.get("title") or "",
            "html_url": item.get("html_url") or "",
            "created_at": item["created_at"],
            "login": slim["login"],
            "user_type": slim["user_type"],
            "comments": int(item.get("comments") or 0),
        })
    return threads


def collect(runner, repo, now_dt, days=DEFAULT_DAYS, max_pages=DEFAULT_MAX_PAGES):
    """Lit GitHub et rend un instantané sérialisable : fils + dernier commentaire de chacun.

    Lève ApiError (jamais une liste vide silencieuse) si un appel échoue ou rend une forme
    inattendue. L'instantané est ce que `evaluate` juge, hors de tout I/O.
    """
    now_iso = fmt_iso(now_dt)
    since = fmt_iso(now_dt - timedelta(days=days))
    threads = fetch_threads(runner, repo, since, now_iso)
    by_number = {t["number"]: t for t in threads}

    # Fils qui ont au moins un commentaire (compteur du listing) : on cherche leur dernier
    # commentaire daté <= now. Celui qui n'en a aucun garde son corps pour dernier message.
    pending = {n for n, t in by_number.items() if t["comments"] > 0}
    last_comment = {}
    pages_read = 0
    page = 1
    while pending and page <= max_pages:
        path = ("repos/%s/issues/comments?sort=created&direction=desc&per_page=100&page=%d"
                % (repo, page))
        items = _get_json(runner, path, "commentaires de conversation (page %d)" % page)
        pages_read += 1
        if not items:
            break
        oldest = ""
        for c in items:
            created = c.get("created_at") or ""
            if created and (not oldest or created < oldest):
                oldest = created
            number = _issue_number(c)
            if number in pending and created <= now_iso:
                # Le flux est trié par date décroissante (`sort=created&direction=desc`) :
                # le premier commentaire vu <= now pour un fil est son plus récent.
                last_comment[number] = dict(_slim_user(c), created_at=created)
                pending.discard(number)
        # Une page dont le commentaire le plus ancien précède la création d'un fil
        # encore en attente : les pages suivantes lui sont antérieures, il n'aura pas
        # de commentaire <= now (rejeu) — il est résolu avec son corps.
        if oldest:
            for number in list(pending):
                if by_number[number]["created_at"] > oldest:
                    pending.discard(number)
        page += 1

    # Repli par fil : dernier commentaire plus ancien que le flux lu (ou fenêtre rejouée).
    fallback = 0
    for number in sorted(pending):
        fallback += 1
        path = "repos/%s/issues/%d/comments?per_page=100" % (repo, number)
        items = _get_json(runner, path, "commentaires du fil #%d" % number, paginate=True)
        best = None
        for c in items:
            created = c.get("created_at") or ""
            if created <= now_iso and (best is None or created > best["created_at"]):
                best = dict(_slim_user(c), created_at=created)
        if best is not None:
            last_comment[number] = best

    return {
        "now": now_iso,
        "since": since,
        "days": days,
        "comment_pages": pages_read,
        "fallback_fetches": fallback,
        "threads": threads,
        "last_comment": {str(n): c for n, c in last_comment.items()},
    }


# --- jugement (pur) ----------------------------------------------------------

def evaluate(snapshot, cluster):
    """Rend la liste des fils « réponse due », triée par attente décroissante.

    Pur : ne lit que l'instantané et l'ensemble des logins du cluster.
    """
    now = parse_iso(snapshot["now"])
    last_comment = snapshot.get("last_comment") or {}
    due = []
    for t in snapshot.get("threads") or []:
        messages = [("corps", t["created_at"], t["login"], t["user_type"])]
        c = last_comment.get(str(t["number"]))
        if c:
            messages.append(("commentaire", c["created_at"], c["login"], c["user_type"]))
        kind, when, login, user_type = max(
            messages, key=lambda m: (m[1], 1 if m[0] == "commentaire" else 0))
        if not is_external(login, user_type, cluster):
            continue
        wait = (now - parse_iso(when)).total_seconds() / 3600.0
        due.append({
            "number": t["number"],
            "is_pr": t["is_pr"],
            "state": t["state"],
            "merged": t["merged"],
            "title": t["title"],
            "html_url": t["html_url"],
            "login": login,
            "last_at": when,
            "message_kind": kind,
            "wait_hours": wait,
        })
    due.sort(key=lambda d: (-d["wait_hours"], d["number"]))
    return due


def _short_title(title, limit=70):
    title = " ".join((title or "").split())
    return title if len(title) <= limit else title[: limit - 1] + "…"


def _thread_kind(entry):
    if entry["is_pr"]:
        return "PR" + (" fusionnée" if entry["merged"] else (" fermée" if entry["state"] != "open" else " ouverte"))
    return "issue " + ("ouverte" if entry["state"] == "open" else "fermée")


def render(due, snapshot):
    lines = []
    if due:
        lines.append("### Réponse due — %d fil(s) en attente au %s (fenêtre %d j, %d fil(s) examiné(s), %d page(s) de commentaires, %d repli(s) par fil)"
                     % (len(due), snapshot["now"], snapshot["days"], len(snapshot["threads"]),
                        snapshot.get("comment_pages", 0), snapshot.get("fallback_fetches", 0)))
        for d in due:
            lines.append("  #%d  attente %.1f h  [%s]  %s  dernier message %s  « %s »  %s"
                         % (d["number"], d["wait_hours"], d["login"], _thread_kind(d),
                            d["last_at"], _short_title(d["title"]), d["html_url"]))
    else:
        lines.append("Réponse due : aucune — %d fil(s) examiné(s) (fenêtre %d j au %s), aucun dernier message externe en attente."
                     % (len(snapshot["threads"]), snapshot["days"], snapshot["now"]))
    return "\n".join(lines)


# --- point d'entrée ----------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        description="Organe « réponse due » : fils GitHub dont le dernier message vient d'un auteur hors CLUSTER_LOGINS.")
    parser.add_argument("--now", help="instant de référence, ISO 8601 UTC (défaut : maintenant) — pour un rejeu")
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS,
                        help="fenêtre : fils mis à jour depuis N jours (défaut %d)" % DEFAULT_DAYS)
    parser.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES,
                        help="pages de 100 commentaires lues dans le flux avant repli par fil (défaut %d)" % DEFAULT_MAX_PAGES)
    parser.add_argument("--repo", default=os.environ.get("TRIAGE_REPO", DEFAULT_REPO),
                        help="dépôt owner/name (défaut TRIAGE_REPO ou %s)" % DEFAULT_REPO)
    return parser


def main(argv=None, runner=None, out=None, err=None):
    args = build_parser().parse_args(argv)
    out = out if out is not None else sys.stdout
    err = err if err is not None else sys.stderr
    runner = runner or gh_run
    try:
        if args.days < 1:
            raise ApiError("--days doit être >= 1 (reçu %d)" % args.days)
        if args.max_pages < 0:
            raise ApiError("--max-pages doit être >= 0 (reçu %d)" % args.max_pages)
        try:
            now_dt = parse_iso(args.now) if args.now else datetime.now(timezone.utc)
        except ValueError as exc:
            raise ApiError("--now illisible : %s" % exc)
        snapshot = collect(runner, args.repo, now_dt, days=args.days, max_pages=args.max_pages)
        due = evaluate(snapshot, cluster_logins())
    except ApiError as exc:
        print("  ⛔ ORGANE AVEUGLE — l'appel API a échoué, AUCUNE conclusion possible.", file=err)
        print("     %s" % exc, file=err)
        return 2
    print(render(due, snapshot), file=out)
    return 1 if due else 0


if __name__ == "__main__":
    sys.exit(main())