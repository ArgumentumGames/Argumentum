#!/usr/bin/env python3
"""Executable merge gate for pull requests (std-lib only, read-only).

Mechanises the checklist a merger runs before `gh pr merge`: PR state, pinned
head, merge state, CI, reviews, inline threads, lane signature, counter-review,
closing keywords, diff hygiene, protected paths, single taxonomy-CSV PR, and the
docs index-of-record contract, replayed on the merged tree -- a PR that adds a file
its index does not cite is held before the squash, not after.
It never merges and never writes to GitHub.

Exit codes: 0 PASS, 3 HOLD, 2 BLOCK, 1 blind instrument (API failure,
incomplete pagination, missing core data). A failure never reads as PASS.

Architecture: collect() does all the I/O and returns a JSON-serialisable
snapshot; evaluate() is pure. `--self-test` runs offline.
See scripts/gates/README.md.
"""
from __future__ import annotations

import argparse
import ast
import copy
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

SCHEMA = 2  # 2 = le snapshot porte la lecture des piles (P24-64)
DEFAULT_REPO = "ArgumentumGames/Argumentum"
DEFAULT_MERGER_LANE = "ai-01"
MERGE_IDENTITY = "jsboige"
FALLBACK_CONTEXTS = ["build (Debug)", "build (Release)", "guard", "behaviour"]
TAXONOMY_CSV = "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"

LEVELS = {"OK": 0, "INFO": 1, "HOLD": 2, "BLOCK": 3}
EXIT_CODES = {"PASS": 0, "HOLD": 3, "BLOCK": 2}
EXIT_BLIND = 1

LANE_TOKEN = r"ai-01|po-2023|po-2024|web2|cloud-[a-z0-9-]+"
LANE_RE = re.compile(r"^\*(" + LANE_TOKEN + r")\*$")
LANE_MENTION_RE = re.compile(r"(?<![A-Za-z0-9-])(" + LANE_TOKEN + r")(?![A-Za-z0-9])")
ATTRIB_RE = re.compile(r"^(?:\U0001F916\s*Generated with\b.*|Co-Authored-By:\s.*)$", re.I)
# R8 : a comment counts as a counter-review only when it says so AND pins the head
# it reviewed -- an arbitration comment from another lane is not a counter-review
# (measured on a live PR). Formal review objects keep their own rule.
COUNTER_REVIEW_RE = re.compile(r"contre-revue|counter-review", re.I)

# R13 : la porte ne réimplémente pas le lecteur des index de dossier -- elle REJOUE
# le contrat réel (tools/test_docs-index-contract.py) sur l'ARBRE FUSIONNÉ :
#   git fetch origin <base> -> merge-tree --write-tree <base> <tête> -> commit-tree
#   -> worktree --detach -> python -B <contrat> DocsIndexContract (les deux assertions
#   réelles ; les contrôles inverses du contrat tournent dans le job CI `agent-docs-contracts`)
# La base est rafraîchie d'abord : sur un clone périmé, l'arbre lu n'est pas celui du
# squash, et le rejeu y disait VERT là où le squash rougit (mesuré 27/11/2026).
# Un lecteur réimplémenté valait moins : sur les dix formes mesurées en contre-revue
# po-2023 (27/11), deux concordaient avec le contrat ; six passaient quand il refuse
# (index créé par la PR au-dessus d'un fichier déjà suivi, renommé, copié, lien `./`,
# lien vers le dossier parent, ligne qui cite dans un bloc de code) ; deux retenaient
# à tort (sous-index cité par `sub/README.md`, cible écrite `%20`). Le rejeu rend le
# verdict du contrat sur l'arbre fusionné, sur tous les dossiers à la fois.
# Casses de master de cette famille, vues par le même rejeu :
#   - 27/11 : un fichier AJOUTÉ sous un index déjà sur master (#2384 pose l'index de
#     docs/quality, #2372 ajoute le fichier 131) -- merge-tree propre, contrat rouge
#     APRÈS le squash (#2409 l'a réparée).
#   - 14/11 : la forme inverse -- #2263 ajoute articles/README.md alors qu'aucun index
#     n'existe (rien ne casse), puis #2252 CRÉE les trois index et omet
#     articles/README.md, déjà suivi. Le contrat la voit sur l'arbre fusionné de #2252.
# Un instrument qui ne peut pas lire (git absent, dépôt local absent ou sans origin,
# base non rafraîchissable, tête introuvable, conflit de fusion, contrat absent de
# l'arbre, sortie non reconnue) est AVEUGLE : code 1, jamais PASS.
DOCS_CONTRACT = "tools/test_docs-index-contract.py"
DOCS_CONTRACT_CLASS = "DocsIndexContract"
DOCS_CONTRACT_TESTS = 2      # les deux assertions réelles ; `Ran 1 test` n'est pas un vert
DOCS_CONTRACT_TIMEOUT = 180  # secondes, PAR sous-processus ; le contrat seul mesure 2 à 12 s
DOCS_INDEX_MARKER = "<!-- index-of-record -->"   # la marque que le contrat reconnaît
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def declares_counter_review(body):
    """True only when the keyword OPENS the comment: its first non-blank line.

    Anywhere in the body is not a declaration. Measured false positive (#2246):
    a comment whose prose *mentioned* a counter-review further down was read as
    one, so a merge gate counted a discussion as a verdict. The first line is
    where a comment states what it is -- a title, in practice.
    """
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        if line.strip():
            return bool(COUNTER_REVIEW_RE.search(line))
    return False


ACKABLE_READ = ("R5", "R10")


class Blind(Exception):
    """The instrument could not see: never a PASS, always exit code 1."""


# --------------------------------------------------------------------------
# I/O side: gh runner and collector
# --------------------------------------------------------------------------

def gh_run(args, timeout=120):
    """Run `gh <args>`; return (returncode, stdout, stderr) as text."""
    try:
        proc = subprocess.run(["gh"] + list(args), capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, "", "%s: %s" % (type(exc).__name__, exc)
    return (proc.returncode,
            proc.stdout.decode("utf-8", "replace"),
            proc.stderr.decode("utf-8", "replace"))


def _first_line(text, limit=160):
    for line in (text or "").replace("\r", "").split("\n"):
        if line.strip():
            return line.strip()[:limit]
    return ""


def _api_json(runner, path, what, extra=()):
    rc, out, err = runner(["api"] + list(extra) + [path])
    if rc != 0:
        raise Blind("%s : appel API en échec (rc=%s) -- %s" % (what, rc, _first_line(err) or "sans message"))
    try:
        return json.loads(out)
    except ValueError:
        raise Blind("%s : réponse non JSON" % what)


def _api_pages(runner, path, what, key=None, max_pages=40):
    """Read every page (100/page). Returns (items, total_count or None)."""
    items, total = [], None
    for page in range(1, max_pages + 1):
        sep = "&" if "?" in path else "?"
        data = _api_json(runner, "%s%sper_page=100&page=%d" % (path, sep, page), what)
        if key is not None:
            if not isinstance(data, dict) or not isinstance(data.get(key), list):
                raise Blind("%s : forme de réponse inattendue" % what)
            if total is None:
                total = data.get("total_count")
            chunk = data[key]
        else:
            chunk = data
        if not isinstance(chunk, list):
            raise Blind("%s : forme de réponse inattendue" % what)
        items.extend(chunk)
        if len(chunk) < 100:
            return items, total
    raise Blind("%s : pagination non terminée après %d pages" % (what, max_pages))


def _expect_count(what, got, want):
    if want is None or got != want:
        raise Blind("%s : %s lus pour %s annoncés -- pagination incomplète ou lecture concurrente"
                    % (what, got, want))


def _slim_user(user):
    user = user or {}
    return {"login": user.get("login") or "?", "type": user.get("type") or "?"}


def _slim_pr(p):
    out = {k: p.get(k) for k in (
        "number", "title", "body", "state", "draft", "merged", "mergeable", "mergeable_state",
        "comments", "review_comments", "commits", "additions", "deletions", "changed_files",
        "html_url")}
    out["user"] = _slim_user(p.get("user"))
    hrepo = p["head"].get("repo")
    hrepo = hrepo.get("full_name") if isinstance(hrepo, dict) else hrepo
    out["head"] = {"sha": p["head"]["sha"], "ref": p["head"].get("ref"), "repo": hrepo}
    out["base"] = {"ref": p["base"]["ref"]}
    return out


_THREADS_QUERY = (
    "query($o:String!,$r:String!,$n:Int!,$c:String){repository(owner:$o,name:$r){"
    "pullRequest(number:$n){reviewThreads(first:100,after:$c){totalCount "
    "pageInfo{hasNextPage endCursor} nodes{isResolved isOutdated path line}}}}}")


def _collect_threads(runner, repo, pr):
    owner, _, name = repo.partition("/")
    nodes, cursor, total = [], None, None
    for _ in range(40):
        args = ["api", "graphql", "-f", "query=" + _THREADS_QUERY,
                "-f", "o=" + owner, "-f", "r=" + name, "-F", "n=%d" % pr]
        if cursor:
            args += ["-f", "c=" + cursor]
        rc, out, err = runner(args)
        if rc != 0:
            raise Blind("fils de revue : appel GraphQL en échec -- %s" % (_first_line(err) or "sans message"))
        try:
            data = json.loads(out)
            if data.get("errors"):
                raise Blind("fils de revue : GraphQL rend des erreurs")
            block = data["data"]["repository"]["pullRequest"]["reviewThreads"]
            total = block["totalCount"]
            nodes.extend(block["nodes"])
            more, cursor = block["pageInfo"]["hasNextPage"], block["pageInfo"]["endCursor"]
        except (ValueError, KeyError, TypeError):
            raise Blind("fils de revue : forme de réponse GraphQL inattendue")
        if not more:
            _expect_count("fils de revue", len(nodes), total)
            return nodes
    raise Blind("fils de revue : pagination non terminée")


def _required_contexts(runner, base, ref):
    rc, out, err = runner(["api", "%s/rules/branches/%s" % (base, ref)])
    if rc != 0:
        why = "lecture du ruleset en échec : %s" % (_first_line(err) or "sans message")
    else:
        try:
            rules = json.loads(out)
        except ValueError:
            rules = None
        if not isinstance(rules, list):
            why = "réponse du ruleset illisible"
        else:
            ctxs = []
            for rule in rules:
                if isinstance(rule, dict) and rule.get("type") == "required_status_checks":
                    for chk in (rule.get("parameters") or {}).get("required_status_checks") or []:
                        if chk.get("context") and chk["context"] not in ctxs:
                            ctxs.append(chk["context"])
            if ctxs:
                return {"source": "ruleset lu en direct (rules/branches/%s)" % ref, "contexts": ctxs}
            why = "le ruleset lu en direct ne déclare aucun check requis"
    return {"source": "REPLI NOMMÉ (%s)" % why, "contexts": list(FALLBACK_CONTEXTS)}


def _assertion_message(block):
    """Le message d'une `AssertionError`, sans rien de ce qui suit.

    `block` commence APRÈS `AssertionError: `. Ce qu'unittest imprime ensuite : la ligne
    vide, le diff s'il y en a un, la règle de séparation, le bilan. Mesuré (27/11/2026,
    Python 3.13) : le message tient sur sa première ligne -- une liste longue est
    raccourcie par unittest (`[N chars]`), elle ne se replie pas. On s'arrête à la
    première ligne vide ou à la règle, pour ne pas citer le bilan comme un défaut.
    """
    lines = []
    for line in block.replace("\r", "").split("\n"):
        stripped = line.strip()
        if not stripped or (len(stripped) >= 10 and set(stripped) == {"-"}):
            break
        lines.append(stripped)
    return " ".join(lines)


def _contract_verdict(rc, text):
    """La sortie de `python -B <contrat> DocsIndexContract`, LUE telle quelle.

    Vert seulement si les deux assertions réelles ont tourné et passé : un bilan
    `Ran 1 test ... OK` n'est pas un vert, c'est un instrument qui n'a pas tout vu.
    Rouge seulement sur `AssertionError` -- le message du contrat est repris, jamais
    re-dérivé (c'est lui qui nomme le fichier non cité), et repris JUSQU'À la ligne vide
    ou la règle d'unittest qui le suivent : jamais le diff, jamais le bilan (mesuré
    27/11/2026 : sur le plancher du contrat, `aucun README.md ne porte la marque`, le
    défaut cité embarquait la règle et `Ran 2 tests … FAILED`).
    Un `ERROR` (traceback,
    `RuntimeError: git ls-files a échoué`) est un instrument aveugle, pas un rouge :
    le contrat dit qu'il ne peut pas voir, la porte ne traduit pas cela en défaut.
    """
    def blind(why):
        return {"status": "blind", "tree": "", "defects": [], "detail": why}

    counts = re.findall(r"^Ran (\d+) tests? in ", text, re.M)
    if len(counts) != 1 or int(counts[0]) != DOCS_CONTRACT_TESTS:
        return blind("sortie non reconnue (pas un bilan `Ran %d tests` unique) -- %s"
                     % (DOCS_CONTRACT_TESTS, _first_line(text) or "sortie vide"))
    failed = re.search(r"^FAILED \(([^)]*)\)", text, re.M)
    if rc == 0 and not failed and re.search(r"^OK\b", text, re.M):
        return {"status": "ok", "tree": "", "defects": [], "detail": ""}
    errors = re.search(r"errors=(\d+)", failed.group(1)) if failed else None
    if rc == 1 and failed and not (errors and int(errors.group(1))):
        blocks = [block.strip() for block in text.split("AssertionError: ")[1:]]
        defects = [_assertion_message(block)[:300] for block in blocks]
        defects = [defect for defect in defects if defect]
        if defects:
            return {"status": "red", "tree": "", "defects": defects, "detail": failed.group(1)}
        return blind("sortie rouge sans `AssertionError` lisible")
    return blind("sortie non reconnue (rc=%s, %s) -- %s"
                 % (rc, failed.group(1) if failed else "sans bilan d'échec",
                    _first_line(text) or "sortie vide"))


def _origin_names_repo(url, repo):
    """L'URL de l'origin designe-t-elle le depot `repo` (`Owner/Repo`) ?

    Formes vues : `https://github.com/<owner>/<repo>.git`, `git@github.com:<owner>/<repo>.git`,
    un chemin local. La comparaison porte sur le couple `owner/repo`, casse indifférente.
    Une forme qui ne porte pas ce couple ne vaut PAS confirmation : le rejeu se fait dans
    le clone LOCAL, sur son origin -- si ce clone n'est pas celui du depot de la PR, le
    contrat est rejoue sur le mauvais arbre, et un vert y serait un vert sur rien.
    """
    u = (url or "").strip().rstrip("/")
    if u.endswith(".git"):
        u = u[:-4]
    m = re.search(r"[:/]([^/:]+/[^/:]+)$", u)
    return bool(m) and m.group(1).lower() == repo.lower()


def _child_env():
    """L'environnement d'un PROCESS FILS : ses flux de sortie sont poses en UTF-8.

    Un fils herite de l'encodage prefere de la plateforme (cp1252 sur un poste
    Windows a page de code classique) alors que sa sortie est relue en UTF-8
    par le parent : le moindre accent y devient un caractere de remplacement, et
    la comparaison des messages echoue sur un arbre sain (contre-revue web2 du
    29/12, R-b, P24-177). Seuls les flux sont vises : `PYTHONIOENCODING` ne
    touche pas a l'encodage par defaut de `open()` dans le fils.
    """
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _docs_replay(number, base_ref, head_sha, root=None, repo=None, runner=None):
    """Rejoue le contrat des index de dossier sur l'ARBRE FUSIONNÉ de la PR.

    Forme : fetch de la base depuis origin -> merge-tree --write-tree -> commit-tree ->
    worktree add --detach -> `python -B <contrat> DocsIndexContract` -> worktree remove.
    Le contrat est lu DANS l'arbre fusionné, pas dans le checkout : c'est la version que
    le squash rendra exécutable, et `git ls-files` y voit les fichiers suivis du merge.
    `-B` évite tout `__pycache__`, donc le worktree reste propre et se retire sans
    `--force`.

    La base est rafraîchie, jamais présumée à jour (mesuré 27/11/2026) : sur un clone
    périmé, le rejeu disait VERT là où le squash rougit. Master crée un index
    au-dessus d'un dossier déjà suivi (forme #2252/#2263), une PR branchée avant ajoute
    un fichier dessous -- couvert par le lien de dossier de l'ancienne base, dû au nouvel
    index après le squash.

    `repo` : le dépôt de la PR (`Owner/Repo`). Le rejeu se fait dans le clone local, sur
    SON origin : si le clone n'est pas celui du dépôt demandé, le contrat rejoué porterait
    sur un autre arbre -- c'est un AVEUGLE, pas un vert. `runner` : couture de test, un
    `git(*args)` qui remplace l'appel système (le self-test en use pour faire échouer le
    retrait du worktree).

    Coût mesuré sur ce dépôt (27/11/2026, machine partagée) : 16 à 37 s par rejeu sur
    9 passes SANS le fetch de la base, 19,9 / 23,7 / 35,6 s sur 3 passes AVEC (le
    fetch : 1,0 à 1,6 s) -- extraction complète de l'arbre 11 à 17 s, son retrait 3 à
    8 s, le contrat 2 à 12 s. L'écart entre deux passes est attribué à la charge de
    la machine, non isolé. L'extraction est COMPLÈTE et doit le rester : clairsemée
    (`sparse-checkout set docs tools`), elle rend le contrat rouge à tort -- `lien mort
    : ../../.github/workflows/static.yml` -- sur l'arbre fusionné comme sur la tête,
    parce qu'un index de `docs/` lie un fichier hors de `docs/` et que le contrat lit
    le système de fichiers. Même raison pour l'absence de raccourci « la PR ne touche
    ni `docs/` ni `tools/` » : retirer ce fichier lié casse un index sans toucher ni
    l'un ni l'autre.

    Écritures : ce qu'un `git fetch` écrit (la référence de suivi
    `refs/remotes/origin/<base>`, `FETCH_HEAD` pour la tête) et un worktree temporaire,
    retiré ensuite ; rien sur GitHub.
    Tout empêchement de lire rend AVEUGLE (code 1) : jamais une absence, jamais un vert.
    Un retrait de worktree EN ÉCHEC ne change pas le verdict (le contrat a bien été
    rejoué) mais laisse une fuite : un checkout complet et son enregistrement sous
    `.git/worktrees/`. Elle est nommée (chemin + commande de retrait) et reprise dans la
    ligne R13 -- sinon rien ne la nommerait.
    """
    top = root or REPO_ROOT
    state = {"git_error": None}

    def git(*args):
        try:
            if runner is not None:
                return runner(top, *args)
            return subprocess.run(["git", "-C", top] + list(args), capture_output=True,
                                  timeout=DOCS_CONTRACT_TIMEOUT)
        except (OSError, subprocess.TimeoutExpired) as exc:
            state["git_error"] = "%s: %s" % (type(exc).__name__, exc)
            return subprocess.CompletedProcess(args, 1, b"", b"")

    def blind(why):
        return {"status": "blind", "tree": "", "defects": [], "detail": why}

    def said(done):
        return (_first_line(done.stderr.decode("utf-8", "replace"))
                or _first_line(done.stdout.decode("utf-8", "replace")) or "sans message")

    base = "refs/remotes/origin/%s" % base_ref
    # Le dépôt local d'abord : depuis un répertoire qui n'en est pas un, dire « base
    # absente, faites un fetch » enverrait l'opérateur chercher ce qui n'y est pour rien.
    done = git("rev-parse", "--is-inside-work-tree")
    if state["git_error"]:
        return blind("git indisponible (%s)" % state["git_error"])
    if done.returncode != 0 or b"true" not in done.stdout:
        return blind("dépôt local absent ou illisible depuis %s" % top)
    # Le rejeu se fait dans le clone LOCAL, sur son origin. Si ce clone n'est pas celui du
    # dépôt demandé (`--repo`), le contrat rejoué porterait sur un autre arbre : c'est un
    # AVEUGLE, jamais un vert (revue ai-01, P24-60).
    if repo:
        origin = git("remote", "get-url", "origin")
        if origin.returncode != 0 or not _origin_names_repo(
                origin.stdout.decode("utf-8", "replace"), repo):
            return blind("origin local (%s) ne designe pas le depot %s -- le rejeu se fait dans "
                         "le clone de ce depot" % (said(origin) or "inconnu", repo))
    # La base est RAFRAÎCHIE, jamais présumée à jour. Mesuré (27/11/2026) : sur un clone
    # périmé, le rejeu dit VERT là où le squash rougit -- master crée un index
    # au-dessus d'un dossier déjà suivi (forme #2252/#2263), la PR ajoute un fichier
    # dessous ; l'arbre lu (ancienne base + tête) n'est pas celui que le squash rendra.
    # Un fetch qui échoue n'est pas « base absente » : c'est un instrument qui n'a pas pu
    # lire la vraie base -- aveugle, code 1.
    fetched = git("fetch", "--quiet", "--no-tags", "--no-auto-gc", "--no-recurse-submodules", "origin",
                  "+refs/heads/%s:refs/remotes/origin/%s" % (base_ref, base_ref))
    if fetched.returncode != 0:
        return blind("base %s : fetch origin en échec -- %s" % (base_ref, said(fetched)))
    done = git("rev-parse", "--verify", "--quiet", base + "^{commit}")
    if done.returncode != 0:
        return blind("base %s : fetch réussi, référence introuvable ensuite -- %s"
                     % (base_ref, said(done)))
    done = git("rev-parse", "--verify", "--quiet", head_sha + "^{commit}")
    if done.returncode != 0:
        git("fetch", "--quiet", "--no-tags", "--no-auto-gc", "--no-recurse-submodules", "origin",
            "refs/pull/%d/head" % number)
        done = git("rev-parse", "--verify", "--quiet", head_sha + "^{commit}")
        if done.returncode != 0:
            return blind("tête %s absente du dépôt local (fetch refs/pull/%d/head)"
                         % (head_sha[:12], number))
    merged = git("merge-tree", "--write-tree", base, head_sha)
    if merged.returncode != 0:
        return blind("arbre fusionné non calculable (conflit, base illisible) -- %s" % said(merged))
    tree = (merged.stdout.decode("utf-8", "replace").split("\n") or [""])[0].strip()
    if not re.match(r"^[0-9a-f]{40,64}$", tree):
        return blind("merge-tree n'a pas rendu d'oid d'arbre -- %s"
                     % (_first_line(merged.stdout.decode("utf-8", "replace")) or "sortie vide"))
    made = git("commit-tree", tree, "-p", base, "-p", head_sha, "-m", "gate-docs-replay")
    if made.returncode != 0:
        return blind("commit-tree en échec -- %s" % said(made))
    commit = made.stdout.decode("utf-8", "replace").strip().split("\n")[0].strip()
    work = tempfile.mkdtemp(prefix="gate-docs-replay-")
    added = git("worktree", "add", "--detach", work, commit)
    result = blind("rejeu interrompu")
    try:
        if added.returncode != 0:
            result = blind("worktree de rejeu non créé -- %s"
                           % (_first_line(added.stderr.decode("utf-8", "replace")) or "sans message"))
        else:
            contract = os.path.join(work, *DOCS_CONTRACT.split("/"))
            if not os.path.isfile(contract):
                result = blind("contrat absent de l'arbre fusionné (%s)" % DOCS_CONTRACT)
            else:
                try:
                    # Le contrat est un PROCESS FILS. Hérité, il écrit avec l'encodage préféré
                    # de l'interprète (cp1252 sur un poste Windows à page de code classique),
                    # alors que sa sortie est relue en UTF-8 ci-dessous : « non cité » y
                    # revenait « non cit\ufffd » et le rejeu disait ROUGE sur un clone sain
                    # (contre-revue web2 du 29/12, R-b). L'encodage de sortie du fils est donc
                    # POSÉ, jamais hérité. Seuls ses flux sont visés : `PYTHONIOENCODING` ne
                    # touche pas à l'encodage par défaut de `open()` dans le fils.
                    run = subprocess.run([sys.executable, "-X", "utf8", "-B", contract, DOCS_CONTRACT_CLASS],
                                         cwd=work, capture_output=True, timeout=DOCS_CONTRACT_TIMEOUT,
                                         env=_child_env())
                except (OSError, subprocess.TimeoutExpired) as exc:
                    result = blind("contrat non exécutable -- %s: %s" % (type(exc).__name__, exc))
                else:
                    text = (run.stdout + b"\n" + run.stderr).decode("utf-8", "replace")
                    result = _contract_verdict(run.returncode, text)
                    if result["status"] != "blind":
                        result["tree"] = tree
    finally:
        removed = git("worktree", "remove", work)
        try:
            os.rmdir(work)                    # seulement s'il est vide (retrait réussi)
        except OSError:
            pass
        # Un retrait en échec laisse un CHECKOUT COMPLET et son enregistrement sous
        # `.git/worktrees/` : sous Windows, un verrou de fichier suffit. Le verdict
        # reste le sien (le contrat a bien été rejoué), mais la fuite est NOMMÉE --
        # chemin et commande de retrait -- et reprise dans la ligne R13.
        if removed.returncode != 0 or os.path.isdir(work):
            result["leak"] = ("worktree de rejeu NON RETIRE : %s -- retrait : git worktree remove %s"
                              % (work, work))
    return result


def _parse_numstat(text):
    """`git diff --numstat -z` -> {chemin: lignes ajoutées}.

    Le format `-z` : un enregistrement par changement, « ajoutées\\tsupprimées\\tchemin\\0 ».
    Pour un renommage, le chemin ne tient pas dans le troisième champ : il vient en
    deux morceaux, l'ancien puis le nouveau — c'est le NOUVEAU qui est retenu (c'est
    lui que la PR affiche). Un fichier binaire vaut « -\\t-\\tchemin » : le compte y
    est inconnu, on n'invente pas de référence (le fichier compte 0, comme l'API
    l'annonce).
    """
    counts, fields, i = {}, text.split("\0"), 0
    while i < len(fields):
        field = fields[i]
        i += 1
        if not field:
            continue
        parts = field.split("\t", 2)
        add, path = parts[0], None
        if len(parts) >= 3 and parts[2]:
            path = parts[2]
        elif len(parts) >= 2 and i + 1 < len(fields):
            i += 1                      # l'ancien chemin
            path = fields[i]            # le nouveau
            i += 1
        if path is None:
            continue
        if add == "-":
            continue                    # binaire : pas de compte, pas de référence
        try:
            counts[path] = int(add)
        except ValueError:
            continue
    return counts


def _numstat(number, base_ref, head_sha, root=None, repo=None, git_runner=None):
    """Les comptes de lignes ajoutées par fichier, lus dans GIT et non dans l'API.

    L'API `pulls/N/files` tronque ses annonces sur les grosses PR : au-delà d'un budget
    de diff, les DERNIERS fichiers sont annoncés `additions: 0`, `deletions: 0`,
    `changes: 0` et sans `patch` — alors que le diff unifié, lui, porte leurs lignes.
    Mesuré sur #2403 (28/11/2026) : l'API annonce 0 pour quatre fichiers dont
    `git diff --numstat` dit 278, 278, 1512 et 4 lignes ajoutées ; le diff unifié porte
    les 38 fichiers, et le compte de lignes lues concorde avec le `--numstat` sur les
    38 (0 écart). Une porte qui comparait l'ANNONCE de l'API aux lignes lues y voyait
    donc quatre fichiers « non lus » qui l'étaient : faux HOLD « scan AVEUGLE ».

    Ici la référence n'est plus l'annonce de l'API mais le COMPTE de git : la question
    n'est plus « l'API a-t-elle bien compté ? » mais « ai-je lu toutes les lignes
    ajoutées de ce fichier ? ». Un fichier dont le compte lu diffère du compte git
    reste AVEUGLE ; un fichier dont les comptes concordent est lu, quel que soit ce
    que l'API en a dit.

    Écritures : `git fetch` (base et tête) dans le clone local. Rien sur GitHub.
    Toute empêchement de lire rend AVEUGLE (status « blind ») : un instrument qui ne
    peut pas lire ne lève jamais un doute — le HOLD reste, il se nomme.
    """
    top = root or REPO_ROOT
    state = {"git_error": None}

    def git(*args):
        try:
            if git_runner is not None:
                return git_runner(top, *args)
            return subprocess.run(["git", "-C", top] + list(args), capture_output=True,
                                  timeout=DOCS_CONTRACT_TIMEOUT)
        except (OSError, subprocess.TimeoutExpired) as exc:
            state["git_error"] = "%s: %s" % (type(exc).__name__, exc)
            return subprocess.CompletedProcess(args, 1, b"", b"")

    def blind(why):
        return {"status": "blind", "counts": {}, "detail": why}

    def said(done):
        return (_first_line(done.stderr.decode("utf-8", "replace"))
                or _first_line(done.stdout.decode("utf-8", "replace")) or "sans message")

    done = git("rev-parse", "--is-inside-work-tree")
    if state["git_error"]:
        return blind("git indisponible (%s)" % state["git_error"])
    if done.returncode != 0 or b"true" not in done.stdout:
        return blind("dépôt local absent ou illisible depuis %s" % top)
    # Le recoupement se fait dans le clone local, sur SON origin : sur le clone d'un
    # autre dépôt, les comptes porteraient sur un autre arbre (revue ai-01, P24-60).
    if repo:
        origin = git("remote", "get-url", "origin")
        if origin.returncode != 0 or not _origin_names_repo(
                origin.stdout.decode("utf-8", "replace"), repo):
            return blind("origin local (%s) ne designe pas le depot %s -- le recoupement se fait "
                         "dans le clone de ce depot" % (said(origin) or "inconnu", repo))
    base = "refs/remotes/origin/%s" % base_ref
    fetched = git("fetch", "--quiet", "--no-tags", "--no-auto-gc", "--no-recurse-submodules", "origin",
                  "+refs/heads/%s:refs/remotes/origin/%s" % (base_ref, base_ref))
    if fetched.returncode != 0:
        return blind("base %s : fetch origin en échec -- %s" % (base_ref, said(fetched)))
    done = git("rev-parse", "--verify", "--quiet", base + "^{commit}")
    if done.returncode != 0:
        return blind("base %s : fetch réussi, référence introuvable ensuite -- %s"
                     % (base_ref, said(done)))
    done = git("rev-parse", "--verify", "--quiet", head_sha + "^{commit}")
    if done.returncode != 0:
        git("fetch", "--quiet", "--no-tags", "--no-auto-gc", "--no-recurse-submodules", "origin",
            "refs/pull/%d/head" % number)
        done = git("rev-parse", "--verify", "--quiet", head_sha + "^{commit}")
        if done.returncode != 0:
            return blind("tête %s absente du dépôt local (fetch refs/pull/%d/head)"
                         % (head_sha[:12], number))
    mb = git("merge-base", base, head_sha)
    if mb.returncode != 0:
        return blind("base de fusion introuvable (%s...%s) -- %s" % (base_ref, head_sha[:12], said(mb)))
    merge_base = mb.stdout.decode("utf-8", "replace").strip().split("\n")[0].strip()
    done = git("diff", "--numstat", "-z", merge_base, head_sha)
    if done.returncode != 0:
        return blind("git diff --numstat en échec -- %s" % said(done))
    counts = _parse_numstat(done.stdout.decode("utf-8", "replace"))
    return {"status": "ok", "counts": counts, "detail": ""}


def collect(pr, repo=DEFAULT_REPO, runner=gh_run, sleep=time.sleep, replay=None, numstat=None):
    """Read everything the rules need. Raises Blind on any core failure.

    `replay` is the docs-contract replay (git side); the self-test injects it so the
    fake-gh cases stay offline. A replay that cannot see raises here: no verdict.
    `numstat` is the git-side count cross-check (P24-61), injected the same way.
    """
    base = "repos/%s" % repo
    pr_path = "%s/pulls/%d" % (base, pr)
    prj = _api_json(runner, pr_path, "PR")
    tries = 0
    while (isinstance(prj, dict) and prj.get("state") == "open"
           and prj.get("mergeable_state") in (None, "unknown") and tries < 3):
        sleep(2)  # GitHub computes mergeability lazily; bounded retry
        prj = _api_json(runner, pr_path, "PR")
        tries += 1
    try:
        slim = _slim_pr(prj)
    except (KeyError, TypeError, AttributeError):
        raise Blind("PR : objet sans head.sha / base.ref")
    head = slim["head"]["sha"]
    snap = {"schema": SCHEMA, "repo": repo, "number": pr, "pr": slim,
            "collected_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}

    hc = _api_json(runner, "%s/commits/%s" % (base, head), "commit de tête")
    try:
        snap["head_commit"] = {"sha": hc["sha"], "date": hc["commit"]["committer"]["date"]}
    except (KeyError, TypeError):
        raise Blind("commit de tête : date absente")

    raw, _ = _api_pages(runner, "%s/issues/%d/comments" % (base, pr), "commentaires")
    _expect_count("commentaires", len(raw), slim.get("comments"))
    snap["issue_comments"] = [{"id": c.get("id"), "user": _slim_user(c.get("user")),
                               "created_at": c.get("created_at"), "body": c.get("body") or ""} for c in raw]

    raw, _ = _api_pages(runner, pr_path + "/reviews", "revues")
    snap["reviews"] = [{"id": r.get("id"), "user": _slim_user(r.get("user")), "state": r.get("state"),
                        "submitted_at": r.get("submitted_at"), "commit_id": r.get("commit_id"),
                        "body": r.get("body") or ""} for r in raw]

    raw, _ = _api_pages(runner, pr_path + "/comments", "commentaires inline")
    _expect_count("commentaires inline", len(raw), slim.get("review_comments"))
    snap["inline_comments"] = [{"id": c.get("id"), "user": _slim_user(c.get("user")), "path": c.get("path"),
                                "line": c.get("line"), "created_at": c.get("created_at"),
                                "body": c.get("body") or ""} for c in raw]

    # Both listings are capped by GitHub. Past the cap the gate cannot read every
    # path (R11) or every commit message (R9): say so, instead of "pagination".
    for what, field, cap in (("fichiers", "changed_files", MAX_LISTED_FILES),
                             ("commits", "commits", MAX_LISTED_COMMITS)):
        if isinstance(slim.get(field), int) and slim[field] > cap:
            raise Blind("%s : %d annoncés, l'API GitHub n'en liste que %d -- le gate ne peut pas tout lire, "
                        "il ne rend aucun verdict sur cette PR" % (what, slim[field], cap))

    raw, _ = _api_pages(runner, pr_path + "/files", "fichiers")
    _expect_count("fichiers", len(raw), slim.get("changed_files"))
    snap["files"] = [{k: f.get(k) for k in ("filename", "previous_filename", "status", "additions",
                                            "deletions", "patch")} for f in raw]

    # R13 : le contrat réel rejoué sur l'arbre fusionné. Aveugle = aucune lecture,
    # donc aucun verdict -- la règle du gate entier.
    contract = (replay or _docs_replay)(pr, slim["base"]["ref"], head, repo=repo)
    if contract.get("status") == "blind":
        raise Blind("index de record : contrat des index de dossier non rejoué -- %s"
                    % (contract.get("detail") or "cause non nommée"))
    snap["docs_contract"] = contract

    raw, _ = _api_pages(runner, pr_path + "/commits", "commits")
    _expect_count("commits", len(raw), slim.get("commits"))
    snap["commits"] = [{"sha": c.get("sha"), "message": (c.get("commit") or {}).get("message") or ""}
                       for c in raw]

    rc, out, err = runner(["api", "-H", "Accept: application/vnd.github.v3.diff", pr_path])
    if rc == 0 and (out.startswith("diff --git ") or (out == "" and not snap["files"])):
        snap["diff_text"], snap["diff_error"] = out, None
    else:
        snap["diff_text"] = None
        snap["diff_error"] = _first_line(err) or "réponse inattendue"

    # P24-61 : le compte de référence vient de GIT quand l'annonce de l'API et les
    # lignes lues ne concordent pas -- ou quand un fichier sans patch est annoncé 0.
    # Ailleurs le recoupement ne tourne pas : il ne peut rien changer.
    snap["numstat"] = {"status": "absent", "counts": {}, "detail": "annonce de l'API et lignes lues concordent"}
    if _needs_crosscheck(snap):
        ns = (numstat or _numstat)(pr, slim["base"]["ref"], head, repo=repo)
        snap["numstat"] = (ns if isinstance(ns, dict) and ns.get("status") in ("ok", "blind")
                           else {"status": "blind", "counts": {}, "detail": "réponse inattendue du recoupement"})

    raw, total = _api_pages(runner, "%s/commits/%s/check-runs" % (base, head), "check-runs", key="check_runs")
    _expect_count("check-runs", len(raw), total)
    snap["checks"] = [{"name": c.get("name"), "status": c.get("status"), "conclusion": c.get("conclusion"),
                       "app": {"slug": (c.get("app") or {}).get("slug")}} for c in raw]

    st = _api_json(runner, "%s/commits/%s/status?per_page=100" % (base, head), "statuts")
    if not isinstance(st, dict) or not isinstance(st.get("statuses"), list):
        raise Blind("statuts : forme de réponse inattendue")
    if (st.get("total_count") or 0) > len(st["statuses"]):
        raise Blind("statuts : pagination incomplète")
    snap["statuses"] = [{"context": s.get("context"), "state": s.get("state")} for s in st["statuses"]]

    snap["threads"] = _collect_threads(runner, repo, pr)
    snap["required_contexts"] = _required_contexts(runner, base, slim["base"]["ref"])

    # P24-64 : la porte voit les piles. Une PR ouverte peut avoir pour base la
    # branche de tête de la PR jugée : supprimer cette branche à la fusion ferme
    # la PR du dessus. Mesure du 28/11/2026 : #2416 fermée à 04:26:35Z, trois
    # secondes après la fusion de #2413 (04:26:31Z) qui supprimait sa branche.
    # La lecture des PR ouvertes est donc inconditionnelle : une porte qui ne peut
    # pas vérifier les piles ne rend pas de verdict là-dessus.
    opens, _ = _api_pages(runner, "%s/pulls?state=open" % base, "PR ouvertes")
    head_ref = slim["head"].get("ref")
    head_repo = slim["head"].get("repo") or repo
    snap["stacked_prs"] = []
    if head_ref:
        for other in opens:
            if not isinstance(other, dict) or other.get("number") == pr:
                continue
            obase = other.get("base") or {}
            if obase.get("ref") != head_ref:
                continue
            obase_repo = (obase.get("repo") or {}).get("full_name") or head_repo
            if obase_repo != head_repo:
                # la branche de la pile vit dans un autre dépôt : la supprimer ici ne la touche pas
                continue
            snap["stacked_prs"].append({"number": other.get("number"), "title": other.get("title"),
                                        "base_ref": obase.get("ref"),
                                        "head_ref": (other.get("head") or {}).get("ref")})

    touched = set()
    for f in snap["files"]:
        touched.update(p for p in (f.get("filename"), f.get("previous_filename")) if p)
    snap["csv_taxonomy_other_prs"] = None
    if TAXONOMY_CSV in touched:
        others = []
        for other in opens:
            num = other.get("number")
            if num == pr or ((other.get("user") or {}).get("login") or "").startswith("dependabot"):
                continue
            ofiles, _ = _api_pages(runner, "%s/pulls/%d/files" % (base, num), "fichiers de #%s" % num)
            if any(TAXONOMY_CSV in (f.get("filename"), f.get("previous_filename")) for f in ofiles):
                others.append({"number": num, "title": other.get("title")})
        snap["csv_taxonomy_other_prs"] = others
    return snap


# --------------------------------------------------------------------------
# Pure side: helpers (no I/O below this line until the CLI)
# --------------------------------------------------------------------------

def _ts(value):
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def _read_at_command(value):
    """La commande qui produit une valeur ACCEPTÉE, à partir de la valeur refusée.

    Le refus nomme la valeur lue ; il nomme aussi celle qu'il faut écrire : un
    message qui ne dit que la valeur refusée laisse le merger chercher (contre-revue
    web2 du 29/12, P24-177).

    Une valeur sans fuseau est l'heure locale du poste : la commande acceptée est le
    même instant, en UTC. Lui coller un `Z` décale la lecture d'une heure en hiver sur
    un poste à UTC+1 (P24-202).
    """
    naive = _ts(value)
    if naive is None:
        return "--read-at 2026-12-29T14:03:00Z"
    return "--read-at %sZ" % naive.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def _as_read_at(value):
    """Instant de lecture déclaré par le merger (--read-at) : datetime avec fuseau, ou None.

    Une valeur illisible ou sans fuseau est AVEUGLE (Blind) : comparer une heure
    naïve à des dates GitHub (UTC) lèverait une TypeError, et une valeur mal lue ne
    doit jamais rendre PASS (P24-177). Le refus nomme la commande qui produit une
    valeur acceptée.
    """
    if value is None or value == "":
        return None
    dt = value if isinstance(value, datetime) else _ts(value)
    if dt is None or dt.tzinfo is None:
        raise Blind("--read-at attend une date ISO 8601 AVEC fuseau (Z ou +00:00), lu : %r\n"
                    "Commande qui produit une valeur acceptée : %s\n"
                    "Une heure sans fuseau n'est jamais lue en UTC : la commande ci-dessus est cette heure-là, "
                    "lue comme celle de ce poste et rendue en UTC."
                    % (value, _read_at_command(value)))
    return dt


def _signature_lines(body):
    """Body lines with trailing blank and attribution lines removed."""
    lines = (body or "").replace("\r\n", "\n").split("\n")
    while lines and (not lines[-1].strip() or ATTRIB_RE.match(lines[-1].strip())):
        lines.pop()
    return lines


def lane_signature(body):
    """Lane named by the literal signature on the last meaningful line, else None."""
    lines = _signature_lines(body)
    if not lines:
        return None
    m = LANE_RE.match(lines[-1].strip())
    return m.group(1) if m else None


def _cited_head(body, head):
    """First hex string of 7-40 chars in `body` that is not `head` (a prefix of it
    counts as the head itself): the previous head a comment says it reviewed.

    The pattern is lowercase-only: a SHA written in capitals is not seen at all, so
    `None` here means "no lowercase hex other than the head", not "nothing cited"."""
    for m in re.finditer(r"\b[0-9a-f]{7,40}\b", body or ""):
        if not head.lower().startswith(m.group(0)):
            return m.group(0)
    return None


def _glob_re(glob, flags=0):
    out, i = "", 0
    while i < len(glob):
        if glob.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif glob.startswith("**", i):
            out, i = out + ".*", i + 2
        elif glob[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif glob[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile("^" + out + "$", flags)


def _glob_any(path, globs, flags=0):
    return any(_glob_re(g, flags).match(path) for g in globs)


def _protected(path, globs):
    # A protected path is matched whatever its case: `Web.config` and
    # `web.config` are one file on a Windows checkout, and the repository tracks
    # both spellings. Acknowledgement globs stay case-exact (the narrower reading).
    return _glob_any(path, globs, re.I)


def _rx(*parts, **kw):
    # Patterns are assembled from fragments so that this file never contains a
    # string its own rules (or an external secret scanner) would flag.
    return re.compile("".join(parts), kw.get("flags", 0))


HARD_PATTERNS = (
    ("jeton GitHub", _rx(r"(?<![A-Za-z0-9_])gh", r"[pousr]_[A-Za-z0-9]{36,}")),
    ("jeton GitHub à portée fine", _rx(r"(?<![A-Za-z0-9_])github", r"_pat_[A-Za-z0-9_]{22,}")),
    ("clé de forme sk", _rx(r"(?<![A-Za-z0-9_-])sk", r"-(?=[A-Za-z0-9_-]*[0-9])(?=[A-Za-z0-9_-]*[A-Za-z])",
                            r"[A-Za-z0-9_-]{20,}")),
    ("identifiant de clé AWS", _rx(r"(?<![A-Z0-9])AK", r"IA[0-9A-Z]{16}(?![0-9A-Z])")),
    ("jeton Slack", _rx(r"xox", r"[bap]-[A-Za-z0-9-]{10,}")),
    ("clé privée PEM", _rx(r"-----BEGIN ", r"[A-Z ]*PRIVATE ", r"KEY-----")),
)
_KW = r"(?i)(?:api[_-]?key|token|secret|pass" + r"word|passwd|pwd)\s*[:=]\s*"
_VAL = (r"(?:\"[^\"\s]{12,}\"|'[^'\s]{12,}'"
        r"|(?=[A-Za-z0-9_\-+/=]*[0-9])[A-Za-z0-9_\-+/=]{12,}(?=\s|$|[;\"'&]))")
SOFT_PATTERNS = (
    ("affectation d'une valeur à un nom de secret", re.compile(_KW + _VAL)),
    ("chemin de profil machine", _rx(r"[A-Za-z]:[\\/](?i:users)[\\/]", r"|/home/[A-Za-z0-9._-]+/",
                                     r"|/(?i:users)/[A-Za-z0-9._-]+/")),
    ("mention du dossier de clés", _rx(r"(?i:\.keys)", r"[\\/]")),
)
def _looks_like_address(dotted):
    # A taxonomy decimal path ("2.3.2.1") has the shape of an address. Keep only
    # quads whose first part is >= 10 or that hold a part >= 20 (measured on a
    # real taxonomy PR: 17 occurrences of 5 section numbers were otherwise
    # reported as addresses). Known cost: 1.1.1.1-style quads are not noted.
    parts = [int(p) for p in dotted.split(".")]
    return parts[0] >= 10 or max(parts) >= 20


NOTE_PATTERNS = (
    ("chemin de lecteur", _rx(r"(?<![A-Za-z])[A-Za-z]:", r"\\(?![Uu]sers[\\/])"), None),
    ("adresse IPv4", re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}"
                                r"(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])"), _looks_like_address),
)
PROSE_MARKERS = (
    ("CHANGES_REQUESTED", re.compile(r"CHANGES[_ ]REQUESTED", re.I)),
    ("renvoy", re.compile(r"renvoy", re.I)),
    ("à corriger avant", re.compile(r"[àa] corriger avant", re.I)),
    ("ne pas merger", re.compile(r"ne pas merger", re.I)),
    ("do not merge", re.compile(r"do not merge", re.I)),
    ("ligne ouverte par le signe sens interdit", re.compile(r"(?m)^[ \t>*-]*⛔")),
)
# GitHub closes an issue on `<keyword> #N`, `<keyword> owner/repo#N`, `<keyword> GH-N`
# and `<keyword> <issue URL>`. The URL form is how another repository's issue gets closed.
CLOSING_RE = re.compile(
    r"(?i)\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+"
    r"(?:(?P<repo>[\w.-]+/[\w.-]+)?#|GH-"
    r"|https?://(?:www\.)?github\.com/(?P<urlrepo>[\w.-]+/[\w.-]+)/(?:issues|pull)/)(?P<num>\d+)")
ARCHIVE_GLOBS = ("Cards/*/Archive", "Cards/*/Archive/**",
                 "Generation/CardPen/examples", "Generation/CardPen/examples/**")
SENSITIVE_GLOBS = (".github/workflows/**", ".claude/**", "AGENTS.md", "CLAUDE.md",
                   "scripts/gates/**", "**/web.config",
                   # Le contrat que R13 REJOUE : une PR qui l'affaiblit (une assertion
                   # retirée, une entrée de REQUIRED_INDEXES enlevée) serait rejouée
                   # affaiblie, sans HOLD. Le gate lui-même est protégé ; ce fichier, que
                   # la porte exécute, ne l'était pas (revue ai-01, P24-60).
                   "tools/test_docs-index-contract.py")
_KEYS_DIR = "." + "keys"
_ENV_RE = re.compile(r"^\.env(?:rc)?(?:$|[._-])")
ENV_MODELS = tuple(".env" + sfx for sfx in (".example", ".sample", ".template", ".dist"))
BAD_CONCLUSIONS = ("failure", "timed_out", "cancelled", "action_required", "startup_failure")
HUNK_RE = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
MAX_LISTED_COMMITS, MAX_LISTED_FILES = 250, 3000  # caps of the two GitHub listings


def _env_file(name):
    """'secret' for an environment file, 'model' for its committed template, else None.

    `.env`, `.env.local`, `.env-prod`, `.envrc` are secrets; `.env.example` and
    its three usual spellings are models; `.environment.md` is neither.
    """
    name = name.lower()
    if not _ENV_RE.match(name):
        return None
    return "model" if name in ENV_MODELS else "secret"


def _is_secret_path(path):
    segs = [seg.lower() for seg in path.split("/")]
    return _env_file(segs[-1]) == "secret" or segs[-1].endswith(".pfx") or _KEYS_DIR in segs


def _unquote(text):
    body, out, i = text[1:-1], bytearray(), 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body):
            nxt = body[i + 1]
            if nxt in "01234567":
                out.append(int(body[i + 1:i + 4], 8) & 0xFF)
                i += 4
                continue
            out.extend({"n": b"\n", "t": b"\t"}.get(nxt, nxt.encode("utf-8")))
            i += 2
            continue
        out.extend(ch.encode("utf-8"))
        i += 1
    return out.decode("utf-8", "replace")


def _diff_path(text):
    text = text.rstrip("\r")
    if text.startswith('"') and text.endswith('"') and len(text) >= 2:
        text = _unquote(text)
    else:
        text = text.split("\t")[0]
    if text == "/dev/null":
        return None
    return text[2:] if text.startswith("b/") else text


def _parse_diff(text, single_path=None):
    """Added lines of a unified diff: {path: [(new_line_number, text)]}.

    Hunk bodies are consumed by the counts of their header, so an added line
    whose own text starts with '+++' or 'diff --git' is never read as a header.
    """
    added, path = {}, single_path
    old_left = new_left = lineno = 0
    for raw in text.split("\n"):
        if old_left > 0 or new_left > 0:
            tag = raw[:1]
            if tag == "+":
                added.setdefault(path, []).append((lineno, raw[1:]))
                lineno += 1
                new_left -= 1
            elif tag == "-":
                old_left -= 1
            elif tag != "\\":
                old_left -= 1
                new_left -= 1
                lineno += 1
            continue
        m = HUNK_RE.match(raw)
        if m:
            old_left = 1 if m.group(1) is None else int(m.group(1))
            lineno = int(m.group(2))
            new_left = 1 if m.group(3) is None else int(m.group(3))
        elif single_path is None:
            if raw.startswith("diff --git "):
                path = None
            elif raw.startswith("+++ "):
                path = _diff_path(raw[4:])
    return added


def _read_added(s):
    """-> (added, mode) : les lignes ajoutées lues, et par quel canal."""
    if s.get("diff_text") is not None:
        return _parse_diff(s["diff_text"]), "diff unifié"
    added = {}
    for f in s["files"]:
        if f.get("patch"):
            added.update(_parse_diff(f["patch"], single_path=f["filename"]))
    return added, "REPLI sur les patchs par fichier (diff unifié indisponible : %s)" % (
        s.get("diff_error") or "raison inconnue")


def _needs_crosscheck(s):
    """Vrai quand le recoupement par git peut changer le verdict -- et seulement alors.

    Deux cas, tous deux mesurés sur #2403 :
    - un fichier lu avec un compte différent de l'annonce de l'API (le diff unifié
      porte des lignes que l'API annonce 0) : c'est le cas qui retient à tort ;
    - un fichier sans patch, annoncé 0 ligne : rien ne dit s'il n'a rien à lire ou si
      l'API a tronqué (en repli, il n'est alors pas lu du tout). Git tranche.
    Partout ailleurs l'annonce de l'API et les lignes lues concordent : le recoupement
    ne tourne pas, il ne peut donc ni lever ni retenir quoi que ce soit. Le recoupement
    ne retient JAMAIS un fichier que l'annonce de l'API laissait passer, sauf un
    fichier sans patch que git dit porteur de lignes -- un vrai fichier non lu.
    """
    added = _read_added(s)[0]
    for f in s["files"]:
        said = f.get("additions") or 0
        if len(added.get(f["filename"], [])) != said:
            return True
        if not f.get("patch") and said == 0:
            return True
    return False


def _added_lines(s):
    """-> (added, blind, mode, api_wrong, unconfirmed). `blind` names every file the
    scan could not fully read; `api_wrong` every file whose API announcement git
    contradicts; `unconfirmed` every zero-announced, patch-less file that git could
    not vouch for.

    La référence d'un « fichier lu » est le compte de GIT (`git diff --numstat`,
    `s["numstat"]`) quand le recoupement a tourné, et l'annonce de l'API sinon.
    L'annonce de l'API n'est pas fiable sur les grosses PR : tronquée, elle dit 0 pour
    un fichier qui en compte 1512 (mesuré sur #2403). Un fichier dont le compte lu
    égale le compte git est LU ; la contradiction de l'API est rapportée (INFO), elle
    ne retient pas. Sans référence git on ferme sur l'annonce de l'API : un doute
    qui ne peut pas être levé reste un HOLD, il se nomme.
    """
    files = s["files"]
    added, mode = _read_added(s)
    ns = s.get("numstat") if isinstance(s.get("numstat"), dict) else None
    counts = (ns.get("counts") or {}) if ns and ns.get("status") == "ok" else None
    blind, api_wrong, unconfirmed, names = [], [], [], set()
    for f in files:
        names.add(f["filename"])
        said = f.get("additions") or 0
        got = len(added.get(f["filename"], []))
        if counts is not None and f["filename"] in counts:
            # La référence est git. L'annonce de l'API, si elle diffère, est une
            # troncature de l'API, pas un fichier non lu.
            truth = counts[f["filename"]]
            if truth != said and got == truth:
                # Lu dans le diff, compté par git : c'est l'ANNONCE qui est fausse.
                api_wrong.append("%s (annoncées %d par l'API, %d par git)" % (f["filename"], said, truth))
            if got != truth:
                blind.append("%s (%d lignes ajoutées selon git, %d lues)" % (f["filename"], truth, got))
        else:
            if got != said:
                blind.append("%s (%d lignes ajoutées annoncées, %d lues)" % (f["filename"], said, got))
            if not f.get("patch") and said == 0 and got == 0:
                # Ni patch ni lignes : git n'a pas donné de compte pour ce fichier
                # (binaire, ou recoupement indisponible). Le zéro n'est pas confirmé.
                unconfirmed.append(f["filename"])
    for extra in sorted(str(p) for p in set(added) - names):
        blind.append("%s (dans le diff, absent de la liste des fichiers)" % extra)
    return added, blind, mode, api_wrong, unconfirmed
def _context(s):
    return {"head": s["pr"]["head"]["sha"], "head_dt": _ts(s["head_commit"]["date"]),
            "lane": lane_signature(s["pr"].get("body")), "author": s["pr"]["user"]["login"]}


def _short(when):
    return str(when or "date inconnue")[:16].replace("T", " ")


def _cap(items, limit=6):
    items = list(items)
    more = len(items) - limit
    return ", ".join(items[:limit]) + (" (+%d autres)" % more if more > 0 else "")


# --------------------------------------------------------------------------
# Rules. Each returns (reasons, ok_text); a reason is (level, text).
# --------------------------------------------------------------------------

def r1_state(s, o, c):
    pr, reasons = s["pr"], []
    if pr.get("state") != "open":
        reasons.append(("BLOCK", "PR non ouverte (state=%s, merged=%s)" % (pr.get("state"), pr.get("merged"))))
    if pr.get("draft"):
        reasons.append(("BLOCK", "PR en brouillon"))
    if pr["base"]["ref"] != "master":
        reasons.append(("BLOCK", "base = %s, attendu master" % pr["base"]["ref"]))
    return reasons, "PR ouverte, non brouillon, base master"


def r2_head(s, o, c):
    want, head = o["expect_head"], c["head"]
    if not want:
        return [("INFO", "tête non épinglée par l'appelant (--expect-head absent) ; tête lue = %s" % head[:12])], ""
    if len(want) >= 7 and head.lower().startswith(want.lower()):
        return [], "tête = %s, conforme à --expect-head" % head[:12]
    return [("BLOCK", "tête lue %s différente de --expect-head %s (préfixe d'au moins 7 caractères exigé)"
             % (head[:12], want[:12]))], ""


def r3_mergeable(s, o, c):
    state, reasons = s["pr"].get("mergeable_state"), []
    if state == "dirty" or s["pr"].get("mergeable") is False:
        reasons.append(("BLOCK", "conflit avec la base (mergeable_state=%s)" % state))
    elif state in (None, "unknown"):
        reasons.append(("HOLD", "état de fusion non calculé par GitHub (unknown) : relancer"))
    elif state == "behind":
        reasons.append(("INFO", "en retard sur la base (behind) : toléré, le ruleset n'est pas strict"))
    elif state == "blocked":
        # GitHub does not say WHY. If R4, R5 or R6 hold or block, the cause is in view.
        # Otherwise it lies where the gate does not look (an approval rule of the
        # ruleset, an unattributed push) and a PASS would print a command GitHub refuses.
        seen = any(level in ("HOLD", "BLOCK") for fn in (r4_ci, r5_reviews, r6_threads)
                   for level, _ in fn(s, o, c)[0])
        if seen:
            reasons.append(("INFO", "GitHub déclare la fusion bloquée : cause en vue dans R4, R5 ou R6"))
        else:
            reasons.append(("HOLD", "GitHub déclare la fusion bloquée et ni R4 (checks), ni R5 (revues), ni R6 "
                            "(fils) n'en voient la cause : règle du ruleset que le gate ne lit pas "
                            "(approbation exigée, poussée non attribuée), ou état pas encore recalculé -- "
                            "relancer, puis lire le ruleset"))
    elif state not in ("clean", "has_hooks"):
        reasons.append(("INFO", "mergeable_state=%s : voir R4" % state))
    return reasons, "mergeable_state=%s" % state


def r4_ci(s, o, c):
    runs, reasons = {}, []
    for chk in s["checks"]:
        runs.setdefault(chk.get("name") or "?", []).append((chk.get("status"), chk.get("conclusion")))
    for st in s["statuses"]:
        state = st.get("state")
        conv = ("in_progress", None) if state == "pending" else (
            "completed", "success" if state == "success" else "failure")
        runs.setdefault(st.get("context") or "?", []).append(conv)
    required = s["required_contexts"]["contexts"]
    for name in required:
        if name not in runs:
            reasons.append(("HOLD", "check requis absent sur la tête : %s" % name))
    for name in sorted(runs):
        for status, concl in runs[name]:
            if status != "completed":
                reasons.append(("HOLD", "CI en cours, pas verte : %s (%s)" % (name, status)))
            elif concl in BAD_CONCLUSIONS:
                reasons.append(("BLOCK", "check en échec : %s (%s)" % (name, concl)))
            elif concl != "success" and (name in required or concl not in ("neutral", "skipped")):
                reasons.append(("HOLD", "check non concluant : %s (%s)" % (name, concl)))
    return reasons, "%d checks requis verts (%s) ; %d exécutions lues, aucune en échec ni en cours" % (
        len(required), ", ".join(required), sum(len(v) for v in runs.values()))


def r5_reviews(s, o, c):
    reasons, last = [], {}
    for rv in sorted(s["reviews"], key=lambda r: r.get("submitted_at") or ""):
        if rv.get("state") in ("CHANGES_REQUESTED", "APPROVED", "DISMISSED"):
            last[rv["user"]["login"]] = rv
    for login in sorted(last):
        if last[login]["state"] == "CHANGES_REQUESTED":
            reasons.append(("BLOCK", "CHANGES_REQUESTED de %s (%s) non levée par le même auteur"
                            % (login, _short(last[login].get("submitted_at")))))
    items = [("revue", r, r.get("submitted_at"), r.get("commit_id") == c["head"]) for r in s["reviews"]]
    items += [("commentaire", m, m.get("created_at"), False) for m in s["issue_comments"]]
    items += [("commentaire inline %s" % m.get("path"), m, m.get("created_at"), False)
              for m in s["inline_comments"]]
    for kind, item, when, at_head in items:
        names = [name for name, rx in PROSE_MARKERS if rx.search(item.get("body") or "")]
        if not names:
            continue
        dt = _ts(when)
        after = at_head or dt is None or dt > c["head_dt"]
        text = "%s de %s (%s) porte un marqueur bloquant [%s]" % (
            kind, item["user"]["login"], _short(when), ", ".join(names))
        if not after:
            reasons.append(("INFO", text + " -- antérieur à la tête"))
        elif "R5" in o["ack_read"]:
            reasons.append(("INFO", text + " -- postérieur à la tête, acquitté par --ack-read R5"))
        else:
            reasons.append(("HOLD", text + " -- postérieur à la tête : à lire (heuristique de prose, "
                            "levée par --ack-read R5 après lecture)"))
    return reasons, "%d revues lues, aucune CHANGES_REQUESTED en vigueur, aucun marqueur bloquant en prose" % len(
        s["reviews"])


def r6_threads(s, o, c):
    reasons = []
    live = [t for t in s["threads"] if not t.get("isResolved") and not t.get("isOutdated")]
    stale = [t for t in s["threads"] if not t.get("isResolved") and t.get("isOutdated")]
    if live:
        reasons.append(("BLOCK", "%d fil(s) inline non résolu(s) : %s" % (
            len(live), _cap("%s:%s" % (t.get("path"), t.get("line")) for t in live))))
    if stale:
        reasons.append(("INFO", "%d fil(s) non résolu(s) mais périmé(s) (outdated) : %s" % (
            len(stale), _cap(str(t.get("path")) for t in stale))))
    return reasons, "%d fil(s) inline, tous résolus" % len(s["threads"])


def r7_signature(s, o, c):
    if c["lane"]:
        return [], "corps signé *%s* en dernière ligne" % c["lane"]
    body = s["pr"].get("body") or ""
    seen = sorted(set(LANE_MENTION_RE.findall(body)))
    clue = ("mention(s) non littérale(s) dans le corps : %s" % ", ".join(seen)) if seen else (
        "aucune mention de lane dans le corps")
    return [("HOLD", "pas de signature littérale *lane* en dernière ligne du corps : provenance par "
             "recoupement (%s)" % clue)], ""


def r8_counter_review(s, o, c):
    lane, author, found, rejected, earlier = c["lane"], c["author"], [], [], []
    head8 = c["head"][:8].lower()

    def foreign(kind, item, when):
        """How the item would count before the declaration test: another lane's
        signature, or a non-bot account other than the PR author's."""
        login, sig = item["user"]["login"], lane_signature(item.get("body"))
        if sig and lane and sig != lane:
            return "%s signée *%s* (%s)" % (kind, sig, _short(when))
        if login != author and item["user"]["type"] != "Bot" and not login.endswith("[bot]"):
            return "%s du compte %s (%s)" % (kind, login, _short(when))
        return None

    for rv in s["reviews"]:
        if rv.get("commit_id") == c["head"]:  # formal reviews keep their rule
            hit = foreign("revue", rv, rv.get("submitted_at"))
            if hit:
                found.append(hit)
    for cm in s["issue_comments"]:
        dt = _ts(cm.get("created_at"))
        body = cm.get("body") or ""
        hit = foreign("commentaire", cm, cm.get("created_at"))
        if dt is not None and dt <= c["head_dt"]:
            # Before the head: can never count, but a DECLARED counter-review from
            # another lane reviewed a previous head -- name it (stacked PRs).
            if hit and declares_counter_review(body):
                earlier.append((hit, _cited_head(body, c["head"])))
            continue
        if dt is None or hit is None:  # (a) after the head: unchanged rule
            continue
        if not declares_counter_review(body):  # (b) declares itself a counter-review, in its first line
            rejected.append("%s -- non déclaré contre-revue en tête de commentaire" % hit)
        elif head8 not in body.lower():  # (c) names the head (first 8 hex chars)
            rejected.append("%s -- ne nomme pas la tête %s" % (hit, head8))
        else:
            found.append(hit)
    excluded = ""
    if rejected:
        excluded = (" ; commentaire(s) postérieur(s) à la tête mais écarté(s) : %s -- un commentaire ne "
                    "compte comme contre-revue que déclaré contre-revue et nommant la tête %s"
                    % (_cap(rejected, 3), head8))
    if earlier:
        items = ["contre-revue déclarée sur une %s (%s)" % (
            ("tête antérieure `%s`" % cited[:8]) if cited else "tête antérieure non nommée", hit)
            for hit, cited in earlier]
        excluded += (" ; contre-revue(s) déclarée(s) par une autre lane sur une tête ANTÉRIEURE, qui ne "
                     "comptent pas : %s -- si la tête courante n'est qu'une fusion de la base, comparer "
                     "`git diff <base>...<tête revue>` et `git diff <base>...<tête>` hors fichiers résolus"
                     % _cap(items, 3))
    if found:
        return [], "contre-revue présente sur la tête (présence, pas teneur) : %s" % _cap(found, 3)
    if o["require_counter_review"] or (lane is not None and lane == o["merger_lane"]):
        why = "--require-counter-review" if o["require_counter_review"] else (
            "la PR est de la lane du merger (*%s*)" % lane)
        return [("HOLD", "aucune contre-revue sur la tête par une autre lane ni un autre compte, or %s : "
                 "producteur et vérificateur doivent différer (revue rattachée au commit de tête, ou "
                 "commentaire postérieur à sa date, se déclarant contre-revue et nommant la tête %s "
                 "-- approximation)%s" % (why, head8, excluded))], ""
    if lane is None:
        return [("INFO", "aucune contre-revue trouvée, et lane de la PR inconnue (R7) : le gate ne peut pas "
                 "établir que le merger n'est pas le producteur%s" % excluded)], ""
    return [("INFO", "aucune contre-revue ; PR de *%s*, merger *%s* : le merger est le vérificateur%s"
             % (lane, o["merger_lane"], excluded))], ""


def r9_closing(s, o, c):
    found, reasons = {}, []
    sources = [("corps", s["pr"].get("body") or ""), ("titre", s["pr"].get("title") or "")]
    sources += [("commit %s" % (cm.get("sha") or "")[:7], cm.get("message") or "") for cm in s["commits"]]
    here = (s.get("repo") or "").lower()
    for where, text in sources:
        for m in CLOSING_RE.finditer(text):
            repo = m.group("repo") or m.group("urlrepo") or ""
            target = "#%s" % m.group("num") if repo.lower() in ("", here) else "%s#%s" % (repo, m.group("num"))
            found.setdefault((int(m.group("num")), target), set()).add(where)
    for num, target in sorted(found):
        where = _cap(sorted(found[(num, target)]), 3)
        if num in o["ack_closes"]:
            reasons.append(("INFO", "le merge fermera %s (%s) -- acquitté par --ack-closes" % (target, where)))
        else:
            reasons.append(("HOLD", "le merge fermera %s (%s) : confronter à la DoD de l'issue, puis "
                            "--ack-closes %d" % (target, where, num)))
    return reasons, "aucun mot de fermeture dans le corps, le titre ni les messages de commit"


def r10_diff(s, o, c):
    added, blind, mode, api_wrong, unconfirmed = _added_lines(s)
    groups, reasons = {}, []
    for path in sorted(added, key=str):
        for lineno, text in added[path]:
            for level, patterns in (("BLOCK", HARD_PATTERNS), ("HOLD", SOFT_PATTERNS)):
                for name, rx in patterns:
                    if rx.search(text):
                        groups.setdefault((level, name), []).append("%s:%d" % (path, lineno))
            for name, rx, accept in NOTE_PATTERNS:
                if any(accept is None or accept(m.group(0)) for m in rx.finditer(text)):
                    groups.setdefault(("INFO", name), []).append("%s:%d" % (path, lineno))
    for level, name in sorted(groups, key=lambda k: (-LEVELS[k[0]], k[1])):
        text = "%s : %s" % (name, _cap(groups[(level, name)]))  # location and pattern name, never the value
        if level == "HOLD" and "R10" in o["ack_read"]:
            level, text = "INFO", text + " -- acquitté par --ack-read R10"
        elif level == "HOLD":
            text += " (heuristique : lire, puis --ack-read R10)"
        reasons.append((level, text))
    if blind:
        reasons.append(("HOLD", "scan AVEUGLE sur %d fichier(s), sans dérogation : %s" % (len(blind), _cap(blind, 4))))
        cross = s.get("numstat") if isinstance(s.get("numstat"), dict) else None
        if cross and cross.get("status") == "blind":
            # Fail-closed : un recoupement qui n'a pas pu lire ne lève aucun doute.
            reasons.append(("HOLD", "recoupement par git indisponible -- %s : l'annonce de l'API ne peut pas "
                                    "être contestée, le doute reste" % (cross.get("detail") or "cause non nommée")))
    if api_wrong:
        # L'API a tronqué son annonce ; le diff unifié, lui, portait les lignes. Le
        # fichier est lu : la contradiction est rapportée, elle ne retient pas.
        reasons.append(("INFO", "annonce de l'API contredite par git -- troncature de l'API, "
                                "fichier(s) lu(s) malgré tout : %s" % _cap(api_wrong, 4)))
    if unconfirmed:
        reasons.append(("INFO", "zéro ligne annoncé sans patch, non confirmé par git (binaire ou "
                                "recoupement indisponible) : %s" % _cap(unconfirmed, 4)))
    if s.get("diff_text") is None:
        reasons.append(("INFO", mode))
    return reasons, "%d ligne(s) ajoutée(s) lue(s) dans %d fichier(s) (%s), aucun motif" % (
        sum(len(v) for v in added.values()), len(added), mode)


def r11_paths(s, o, c):
    seen, secret, archive, shared, acked = set(), [], [], [], []
    for f in s["files"]:
        for path in (f.get("filename"), f.get("previous_filename")):
            if not path or path in seen:
                continue
            seen.add(path)
            if _is_secret_path(path):
                secret.append(path)
            elif _protected(path, ARCHIVE_GLOBS):
                (acked if _glob_any(path, o["ack_paths"]) else archive).append(path)
            elif _protected(path, SENSITIVE_GLOBS) or _env_file(path.split("/")[-1]) == "model":
                (acked if _glob_any(path, o["ack_paths"]) else shared).append(path)
    reasons = []
    if secret:
        reasons.append(("BLOCK", "chemin de secret, sans dérogation : %s" % _cap(secret)))
    if archive:
        reasons.append(("BLOCK", "référence imprimée (Archive / examples), levée seulement par --ack-path : %s"
                        % _cap(archive)))
    if shared:
        reasons.append(("HOLD", "fichier partagé ou modèle d'environnement, intention à confirmer "
                        "(--ack-path, à la casse exacte) : %s" % _cap(shared)))
    if acked:
        reasons.append(("INFO", "chemin protégé acquitté par --ack-path : %s" % _cap(acked)))
    return reasons, "%d chemin(s), aucun protégé" % len(seen)


def _touched(s):
    out = set()
    for f in s["files"]:
        out.update(p for p in (f.get("filename"), f.get("previous_filename")) if p)
    return out


def r12_csv(s, o, c):
    touched, reasons = _touched(s), []
    if TAXONOMY_CSV in touched and s["csv_taxonomy_other_prs"]:
        reasons.append(("BLOCK", "une seule PR à la fois sur le CSV de taxonomie ; autre(s) PR ouverte(s) : %s"
                        % _cap("#%s" % p.get("number") for p in s["csv_taxonomy_other_prs"])))
    csvs = sorted(p for p in touched if p.startswith("Cards/") and p.lower().endswith(".csv"))
    if csvs:
        reasons.append(("INFO", "CSV touché(s) : %s -- re-parse BOM/CRLF/colonnes à faire "
                        "(tools/bytecheck-datasets.py) ; le gate ne re-parse pas" % _cap(csvs, 3)))
    return reasons, "aucun CSV sous Cards/ touché"


def r13_index(s, o, c):
    """Le contrat des index de dossier, tel que le rejeu l'a rendu sur l'arbre fusionné.

    La règle ne lit aucun README : elle rapporte le verdict et les mots du contrat
    (tools/test_docs-index-contract.py). Vert = les deux assertions réelles ont passé
    sur l'arbre que le squash produira si master ne bouge pas d'ici la fusion ; le
    reste du job `agent-docs-contracts` (contrôles inverses, contrats voisins) n'est
    pas couvert ici.
    """
    dc = s["docs_contract"]
    status = dc.get("status")
    if status not in ("ok", "red"):
        raise Blind("index de record : contrat non rejoué (statut %r)" % (status,))
    # Une FUITE de rejeu (worktree non retiré) ne change pas le verdict -- le contrat a
    # bien été rejoué -- mais elle doit être NOMMÉE dans la ligne R13 : sans cela, un
    # checkout complet et son enregistrement sous `.git/worktrees/` resteraient sur
    # disque sans que rien ne les nomme (revue ai-01, P24-60).
    leak = dc.get("leak") or ""
    tail = (" ; " + leak) if leak else ""
    if status == "red":
        defects = dc.get("defects") or []
        return [("HOLD", "le contrat %s refuse l'arbre fusionné (arbre %s) : %s -- "
                          "c'est le contrat qui rougira APRÈS le squash ; ajouter la ligne d'index (ou "
                          "corriger le lien/statut) dans cette PR"
                          % (DOCS_CONTRACT, dc.get("tree") or "?", _cap(defects, 4)))], \
               ("contrat %s vert sur l'arbre fusionné (arbre %s)%s"
                % (DOCS_CONTRACT, dc.get("tree"), tail))
    return [], "contrat %s vert sur l'arbre fusionné (arbre %s)%s" % (DOCS_CONTRACT, dc.get("tree"), tail)


def r14_stack(s, o, c):
    """Piles : une PR ouverte a pour base la branche de tête de la PR jugée.

    Supprimer la branche de tête à la fusion ferme la PR empilée dessus : GitHub
    ferme la PR dont la base vient de disparaître. Mesure du 28/11/2026 : #2416
    fermée trois secondes après la fusion de #2413, qui supprimait sa branche.
    """
    stacked = s.get("stacked_prs") or []
    head_ref = s["pr"]["head"].get("ref") or "?"
    if not stacked:
        return [], "aucune PR ouverte n'a pour base la branche de tête (%s)" % head_ref
    numbers = ", ".join("#%s" % p.get("number") for p in stacked)
    return [("HOLD", "PR empilée : %s a pour base la branche de tête %s -- la supprimer à la fusion "
            "(suppression de branche) fermerait %s : merger la pile d'abord, ou fusionner sans "
            "supprimer la branche" % (numbers, head_ref, numbers))], ""


def r15_reading(s, o, c):
    """Heure de lecture : un avis ou un commentaire plus récent que l'instant déclaré
    par le merger retient la fusion, sauf s'il est signé de la lane du merger.

    P24-177 : la porte reçoit `--read-at` (instant où le merger déclare avoir lu
    avis, commentaires et fils). Tout élément daté APRÈS cet instant et non signé
    `*<lane du merger>*` retient la fusion : le remède est de relire et de relancer
    avec une heure plus récente, jamais un acquittement.

    Sans `--read-at`, la règle est INACTIVE et le dit (INFO) : le point aveugle
    reste visible, il ne devient pas un PASS muet.

    Les dates sont celles de GitHub (`submitted_at` pour une revue, `created_at`
    pour un commentaire). La signature de la lane du merger DISPENSE de la date :
    c'est son propre élément, le merger sait ce qu'il a écrit — un élément signé
    dont la date est illisible ne retient donc pas (contre-revue web2 du 29/12,
    P24-177). Un élément NON signé dont la date est illisible retient, et le
    remède qu'il annonce est celui qui le lève : relancer avec une heure de
    lecture plus récente ne le lève pas.
    """
    read_at = o["read_at"]
    items = [("revue", r, r.get("submitted_at")) for r in s["reviews"]]
    items += [("commentaire", m, m.get("created_at")) for m in s["issue_comments"]]
    items += [("commentaire inline %s" % m.get("path"), m, m.get("created_at"))
              for m in s["inline_comments"]]
    if read_at is None:
        return [("INFO", "aucune heure de lecture déclarée (--read-at absent) : règle inactive -- un avis ou un "
                        "commentaire postérieur à la lecture ne serait pas vu")], ""
    own, newer, undated = [], [], []
    for kind, item, when in items:
        login = (item.get("user") or {}).get("login") or "?"
        sig = lane_signature(item.get("body"))
        dt = _ts(when)
        if sig == o["merger_lane"]:
            own.append("%s de %s%s signé *%s*" % (kind, login,
                                                  " (%s)" % _short(when) if dt else " (date illisible)", sig))
            continue
        if dt is None:
            undated.append("%s de %s" % (kind, login))
            continue
        if dt <= read_at:
            continue
        newer.append("%s de %s (%s)%s" % (
            kind, login, _short(when),
            " signé *%s*, pas *%s*" % (sig, o["merger_lane"]) if sig else " sans signature de lane"))
    reasons = [("HOLD", "%s -- postérieur à la lecture déclarée (%s) : relire, puis relancer avec une heure "
                     "de lecture plus récente" % (text, _short(read_at.isoformat())))
               for text in newer]
    reasons += [("HOLD", "%s (date illisible) -- sa date ne peut pas être lue, donc elle ne peut pas être dite "
                        "antérieure à la lecture ; relancer avec une heure de lecture plus récente NE LÈVE PAS "
                        "ce point : il faut un élément dont la date est lisible (relire l'instantané, ou "
                        "republier le commentaire)" % text)
                for text in undated]
    note = (" ; signé(s) de la lane du merger : %s" % _cap(own, 3)) if own else ""
    if reasons:
        return reasons, ""
    return [], ("aucun avis ni commentaire postérieur à la lecture déclarée (%s) hors signature de la lane du "
                "merger%s" % (_short(read_at.isoformat()), note))


RULES = (
    ("R1", "état", r1_state), ("R2", "tête épinglée", r2_head), ("R3", "état de fusion", r3_mergeable),
    ("R4", "CI", r4_ci), ("R5", "revues", r5_reviews), ("R6", "fils inline", r6_threads),
    ("R7", "signature de lane", r7_signature), ("R8", "contre-revue", r8_counter_review),
    ("R9", "mots de fermeture", r9_closing), ("R10", "hygiène du diff", r10_diff),
    ("R11", "chemins protégés", r11_paths), ("R12", "CSV de taxonomie", r12_csv),
    ("R13", "index de record", r13_index), ("R14", "piles", r14_stack),
    ("R15", "lecture du merger", r15_reading),
)


def normalize_options(options=None):
    o = dict(options or {})
    return {"expect_head": o.get("expect_head") or None,
            "merger_lane": o.get("merger_lane") or DEFAULT_MERGER_LANE,
            "require_counter_review": bool(o.get("require_counter_review")),
            "ack_closes": frozenset(int(n) for n in (o.get("ack_closes") or ())),
            "ack_paths": tuple(o.get("ack_paths") or ()),
            "ack_read": frozenset(o.get("ack_read") or ()),
            "read_at": _as_read_at(o.get("read_at"))}


def _validate(s):
    def need(cond, what):
        if not cond:
            raise Blind("instantané incomplet ou incohérent : %s" % what)

    need(isinstance(s, dict), "ce n'est pas un objet")
    need(s.get("schema") == SCHEMA, "schéma %r inattendu" % (s.get("schema"),))
    pr = s.get("pr")
    need(isinstance(pr, dict), "objet PR absent")
    try:
        head, _, _ = pr["head"]["sha"], pr["base"]["ref"], pr["user"]["login"]
    except (KeyError, TypeError):
        raise Blind("instantané incomplet ou incohérent : PR sans head.sha / base.ref / user.login")
    need(isinstance(head, str) and len(head) == 40, "head.sha n'est pas un SHA complet")
    need(isinstance(pr.get("number"), int), "numéro de PR absent")
    for key in ("issue_comments", "reviews", "inline_comments", "threads", "files", "commits",
                "checks", "statuses"):
        need(isinstance(s.get(key), list), "%s absent" % key)
    hc = s.get("head_commit") or {}
    need(hc.get("sha") == head and _ts(hc.get("date")) is not None, "commit de tête absent ou non daté")
    rq = s.get("required_contexts") or {}
    need(isinstance(rq.get("contexts"), list) and rq["contexts"] and rq.get("source"), "contextes requis absents")
    for key, field in (("files", "changed_files"), ("issue_comments", "comments"),
                       ("inline_comments", "review_comments"), ("commits", "commits")):
        need(len(s[key]) == pr.get(field), "%s : %d lus pour %s annoncés" % (key, len(s[key]), pr.get(field)))
    need(all(isinstance(f, dict) and f.get("filename") for f in s["files"]), "fichier sans nom")
    dc = s.get("docs_contract")
    need(isinstance(dc, dict), "contrat des index de dossier : rejeu absent de l'instantané")
    need(dc.get("status") in ("ok", "red"),
         "contrat des index de dossier : statut %r -- un rejeu aveugle ne porte pas de verdict"
         % (dc.get("status"),))
    need(isinstance(dc.get("defects"), list) and all(isinstance(d, str) for d in dc["defects"]),
         "contrat des index de dossier : défauts illisibles")
    need((dc.get("status") == "ok") == (not dc["defects"]),
         "contrat des index de dossier : statut %r avec %d défaut(s) -- instantané incohérent"
         % (dc.get("status"), len(dc["defects"])))
    need(isinstance(s.get("stacked_prs"), list),
         "piles : les PR ouvertes n'ont pas été lues -- une porte qui ne voit pas les piles "
         "ne rend pas de verdict")
    need(isinstance(dc.get("tree"), str) and dc["tree"], "contrat des index de dossier : arbre fusionné non consigné")
    need("diff_text" in s, "diff absent")
    if TAXONOMY_CSV in _touched(s):
        need(isinstance(s.get("csv_taxonomy_other_prs"), list),
             "CSV de taxonomie touché mais les autres PR ouvertes n'ont pas été lues")


def merge_command(s):
    repo_opt = "" if s.get("repo") == DEFAULT_REPO else " -R %s" % s.get("repo")
    # P24-64 : la branche de tête ne doit pas disparaître si une PR ouverte est
    # empilée dessus. La commande perd alors la suppression de branche -- y compris
    # si la règle R14 est désactivée ou contournée : la commande reste sûre.
    delete = "" if (s.get("stacked_prs") or []) else " --delete-branch"
    return ("GH_TOKEN=$(gh auth token --user %s) gh pr merge %d%s --squash%s "
            "--match-head-commit %s" % (MERGE_IDENTITY, s["pr"]["number"], repo_opt, delete,
                                        s["pr"]["head"]["sha"]))


def evaluate(snapshot, options=None, disabled=frozenset()):
    """Pure: snapshot + options -> result. Raises Blind when the snapshot cannot be trusted.

    `disabled` exists for the self-test's falsifying mutations only; a result
    obtained with a rule disabled never carries a merge command.
    """
    o = normalize_options(options)
    _validate(snapshot)
    c = _context(snapshot)
    findings = []
    for rid, title, fn in RULES:
        if rid in disabled:
            continue
        reasons, ok_text = fn(snapshot, o, c)
        reasons = sorted(reasons or [("OK", ok_text)], key=lambda r: -LEVELS[r[0]])
        findings.append({"rule": rid, "title": title, "level": reasons[0][0],
                         "reasons": [list(r) for r in reasons]})
    worst = max([LEVELS[f["level"]] for f in findings] or [0])
    verdict = "BLOCK" if worst == 3 else "HOLD" if worst == 2 else "PASS"
    pr = snapshot["pr"]
    surface = {"body_chars": len(pr.get("body") or ""),
               "comments": [len(m.get("body") or "") for m in snapshot["issue_comments"]],
               "reviews": [[r.get("state"), len(r.get("body") or "")] for r in snapshot["reviews"]],
               "inline_comments": [len(m.get("body") or "") for m in snapshot["inline_comments"]],
               "threads": len(snapshot["threads"]),
               "threads_unresolved": sum(1 for t in snapshot["threads"] if not t.get("isResolved")),
               "files": len(snapshot["files"]), "additions": pr.get("additions"),
               "deletions": pr.get("deletions")}
    return {"verdict": verdict, "exit_code": EXIT_CODES[verdict], "findings": findings, "surface": surface,
            "head": c["head"], "lane": c["lane"], "required_contexts": snapshot["required_contexts"],
            "disabled": sorted(disabled), "stacked_prs": snapshot.get("stacked_prs") or [],
            "merge_command": merge_command(snapshot) if verdict == "PASS" and not disabled else None}


NOT_ESTABLISHED = (
    "il ne lit pas le fond à la place du merger : corps, commentaires, revues et diff restent à lire ;",
    "il ne re-parse aucun CSV (BOM, CRLF, colonnes) : c'est le rôle de tools/bytecheck-datasets.py ;",
    "il ne juge aucun verdict visuel (rendu de carte, PDF, mindmap) ;",
    "une signature de lane est déclarative : plusieurs lanes écrivent par le même compte, le gate "
    "n'authentifie pas qui a écrit -- R7 et R8 voient l'oubli, pas l'usurpation ;",
    "R5 (prose), R8 (dates et déclaration par mot-clé) et R10 (motifs) sont des heuristiques : "
    "leur silence n'est pas une preuve.",
    "R13 rejoue le contrat des index de dossier sur l'arbre fusionné (`git merge-tree`), pas dans "
    "le checkout : il ne re-vérifie pas le contrat lui-même (ses contrôles inverses tournent dans "
    "le job `agent-docs-contracts`) et n'atteint pas une PR dont l'arbre fusionné n'est pas "
    "calculable (conflit, base non rafraîchissable depuis origin, tête absente) -- code 1, jamais "
    "un verdict.",
    "R15 compare des dates à l'instant que le merger DÉCLARE (--read-at) : il ne vérifie pas que "
    "la lecture a eu lieu, et la signature d'une lane reste déclarative (R7) ; sans --read-at la "
    "règle est inactive, et le dit.",
)


def render(s, result, origin="lecture en direct"):
    pr, sf, out = s["pr"], result["surface"], []
    out.append("Gate de merge -- PR #%d (%s)" % (pr["number"], s.get("repo")))
    out.append("  titre : %s" % pr.get("title"))
    out.append("  tête  : %s" % result["head"])
    out.append("  lane  : %s   données : %s, collectées le %s" % (
        result["lane"] or "inconnue", origin, s.get("collected_at")))
    out.append("")
    for f in result["findings"]:
        out.append("%-4s %-5s %s -- %s" % (f["rule"], f["level"], f["title"], f["reasons"][0][1]))
        for level, text in f["reasons"][1:]:
            out.append("           [%s] %s" % (level, text))
    out.append("")
    rq = result["required_contexts"]
    out.append("Contextes requis : %s -- source : %s" % (", ".join(rq["contexts"]), rq["source"]))
    out.append("VERDICT : %s (code de sortie %d)" % (result["verdict"], result["exit_code"]))
    if result["merge_command"]:
        out.append("")
        out.append("Commande de merge, à lancer par le merger après lecture du fond (le gate ne merge jamais) :")
        out.append("  " + result["merge_command"])
    elif result["verdict"] == "PASS":
        out.append("  (règles désactivées : %s -- aucune commande de merge)" % ", ".join(result["disabled"]))
    elif result["verdict"] == "HOLD" and result.get("stacked_prs"):
        # P24-64 : pile ouverte. La variante est donnée SANS suppression de branche :
        # le verdict reste HOLD, la fusion reste une décision du merger.
        numbers = ", ".join("#%s" % p.get("number") for p in result["stacked_prs"])
        out.append("")
        out.append("Pile ouverte (%s). Variante SANS suppression de branche -- le verdict reste HOLD ; "
                   "la fusion reste une décision du merger :" % numbers)
        out.append("  " + merge_command(s))
    out.append("")
    out.append("Ce que ce gate n'établit pas :")
    out.extend("  - " + line for line in NOT_ESTABLISHED)
    out.append("")
    out.append("Surface de lecture (ce que le merger doit avoir lu) :")
    out.append("  corps : %d caractères" % sf["body_chars"])
    out.append("  commentaires : %d%s" % (len(sf["comments"]), _sizes(sf["comments"])))
    out.append("  revues : %d%s" % (len(sf["reviews"]), _sizes(["%s %d" % (st, n) for st, n in sf["reviews"]])))
    out.append("  commentaires inline : %d%s ; fils : %d (%d non résolus)" % (
        len(sf["inline_comments"]), _sizes(sf["inline_comments"]), sf["threads"], sf["threads_unresolved"]))
    out.append("  fichiers : %d (+%s / -%s)" % (sf["files"], sf["additions"], sf["deletions"]))
    return "\n".join(out) + "\n"


def _sizes(values):
    return (" (tailles : %s)" % _cap((str(v) for v in values), 12)) if values else ""


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse exits with 2 by default, which means BLOCK here: use the blind code instead.
        self.print_usage(sys.stderr)
        sys.stderr.write("%s : arguments invalides : %s\n" % (self.prog, message))
        sys.exit(EXIT_BLIND)


def build_parser():
    p = _Parser(prog="pr_merge_gate.py",
                description="Gate de merge exécutable : lit une PR, rend PASS (0), HOLD (3), BLOCK (2) "
                            "ou instrument aveugle (1). Ne merge jamais.")
    p.add_argument("pr", nargs="?", type=int, help="numéro de la PR")
    p.add_argument("--repo", default=DEFAULT_REPO)
    p.add_argument("--expect-head", metavar="SHA", help="tête attendue (préfixe d'au moins 7 caractères)")
    p.add_argument("--merger-lane", default=DEFAULT_MERGER_LANE, help="lane qui merge (défaut : %(default)s)")
    p.add_argument("--require-counter-review", action="store_true",
                   help="exiger une contre-revue même si la PR vient d'une autre lane")
    p.add_argument("--ack-closes", default="", metavar="N[,N]",
                   help="issues dont la fermeture par le merge a été confrontée à leur DoD")
    p.add_argument("--ack-path", action="append", default=[], metavar="GLOB",
                   help="chemin protégé dont la modification est voulue (répétable)")
    p.add_argument("--ack-read", default="", metavar="R5[,R10]",
                   help="lever les HOLD heuristiques de R5 (prose) et R10 (motifs) après lecture ; "
                        "ne lève aucun BLOCK ni le scan aveugle")
    p.add_argument("--read-at", default=None, metavar="ISO8601",
                   help="instant où le merger déclare avoir lu avis, commentaires et fils (ISO 8601 avec "
                        "fuseau) : tout avis ou commentaire plus récent, non signé de --merger-lane, retient "
                        "la fusion ; absent, la règle est inactive et le dit")
    p.add_argument("--snapshot-out", metavar="FILE", help="écrire l'instantané collecté (JSON)")
    p.add_argument("--from-snapshot", metavar="FILE", help="rejouer un instantané, sans réseau")
    p.add_argument("--json", action="store_true", help="sortie JSON")
    p.add_argument("--self-test", action="store_true", help="auto-test hors ligne")
    return p


def _options_from_args(args):
    try:
        closes = [int(n) for n in args.ack_closes.replace("#", "").split(",") if n.strip()]
    except ValueError:
        raise Blind("--ack-closes attend des numéros séparés par des virgules")
    reads = [r.strip().upper() for r in args.ack_read.split(",") if r.strip()]
    if any(r not in ACKABLE_READ for r in reads):
        raise Blind("--ack-read n'accepte que %s" % " et ".join(ACKABLE_READ))
    return {"expect_head": args.expect_head, "merger_lane": args.merger_lane,
            "require_counter_review": args.require_counter_review, "ack_closes": closes,
            "ack_paths": args.ack_path, "ack_read": reads, "read_at": args.read_at}


def _write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def main(argv=None, runner=gh_run, out=None, sleep=time.sleep, replay=None, numstat=None):
    out = out or sys.stdout
    args = build_parser().parse_args(argv)
    if args.self_test:
        return self_test(out)
    try:
        options = _options_from_args(args)
        if args.from_snapshot:
            origin = "instantané rejoué"
            try:
                with open(args.from_snapshot, encoding="utf-8") as fh:
                    snap = json.load(fh)
            except (OSError, ValueError) as exc:
                raise Blind("instantané illisible : %s" % exc)
            if args.pr is not None and isinstance(snap, dict) and snap.get("number") != args.pr:
                raise Blind("l'instantané porte la PR #%s, pas #%d" % (snap.get("number"), args.pr))
        else:
            if args.pr is None:
                raise Blind("numéro de PR absent")
            origin = "lecture en direct"
            snap = collect(args.pr, args.repo, runner=runner, sleep=sleep, replay=replay, numstat=numstat)
        if args.snapshot_out:
            _write_json(args.snapshot_out, snap)
        result = evaluate(snap, options)
    except Exception as exc:  # Blind, or anything unexpected: never a verdict, never 0
        reason = str(exc) if isinstance(exc, Blind) else "erreur interne %s : %s" % (type(exc).__name__, exc)
        if args.json:
            out.write(json.dumps({"verdict": "AVEUGLE", "exit_code": EXIT_BLIND, "error": reason},
                                 ensure_ascii=False) + "\n")
        else:
            out.write("INSTRUMENT AVEUGLE (code de sortie %d) : %s\n" % (EXIT_BLIND, reason))
            out.write("Aucun verdict n'est rendu : une lecture en échec n'est ni un PASS ni un "
                      "\"rien à signaler\".\n")
        return EXIT_BLIND
    if args.json:
        payload = dict(result, pr=snap["pr"]["number"], repo=snap.get("repo"), origin=origin)
        out.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    else:
        out.write(render(snap, result, origin))
    return result["exit_code"]


# --------------------------------------------------------------------------
# Offline self-test: fixtures
# --------------------------------------------------------------------------

_FX_HEAD = "a1b2c3d4" * 5
_FX_TREE = "22ba3f6a" * 5
_FX_ATTRIB = "\U0001F916 Generated with [Claude Code](https://claude.com/claude-code)"
_FX_AFTER, _FX_BEFORE = "2026-01-01T12:00:00Z", "2025-12-31T12:00:00Z"
# Secret-shaped strings are assembled at run time: none exists literally in this file.
_FX_HARD = {
    "jeton GitHub": "gh" + "p_" + "a1B2" * 9,
    "jeton GitHub à portée fine": "github" + "_pat_" + "a1B2" * 6,
    "clé de forme sk": "sk" + "-" + "a1B2" * 6,
    "identifiant de clé AWS": "AK" + "IA" + "A1B2" * 4,
    "jeton Slack": "xox" + "b-" + "a1b2" * 4,
    "clé privée PEM": "-----BEGIN " + "RSA PRIVATE " + "KEY-----",
}
_FX_SOFT = {
    "affectation d'une valeur à un nom de secret": "pass" + "word" + ' = "' + "x9" * 8 + '"',
    "chemin de profil machine": "C:" + "\\Users\\" + "someone\\notes.txt",
    "mention du dossier de clés": "see ." + "keys" + "/deploy.txt",
}
_FX_SOFT_MORE = ("api" + "_key: " + "abcd1234efgh5678", "/ho" + "me/someone/x", "/Us" + "ers/someone/x",
                 "c:" + "\\users\\" + "someone\\notes.txt", "see ." + "KEYS" + "/deploy.txt")
_FX_NOTE = ("D:" + "\\data\\file.txt", "host 10.1." + "2.3 here")
_FX_PROSE = ("le secret des mots", "mot de passe oublié", "pass" + "word: voir le gestionnaire",
             "GH_" + "TOKEN=$(gh auth status)", "mcp__sk" + "-agent__run_conversation_with_tools_v2",
             "secret = compute_secret_from_vault(name)", "version 1.43.0 of the tool",
             "decimal path 2.3.2.1 then 1.1.10.12 in the taxonomy")


def _fx_snapshot():
    user = {"login": "owner", "type": "User"}
    checks = [{"name": n, "status": "completed", "conclusion": "success", "app": {"slug": "github-actions"}}
              for n in FALLBACK_CONTEXTS]
    checks.append({"name": "External Security Checks", "status": "completed", "conclusion": "success",
                   "app": {"slug": "external"}})
    snap = {
        "schema": SCHEMA, "repo": DEFAULT_REPO, "number": 4242, "collected_at": "2026-01-02T03:04:05Z",
        "pr": {"number": 4242, "title": "feat(x): sample", "body": "Objet de la PR.\n\n*po-2024*\n",
               "state": "open", "draft": False, "merged": False, "mergeable": True,
               "mergeable_state": "clean", "comments": 0, "review_comments": 0, "commits": 1,
               "additions": 0, "deletions": 0, "changed_files": 0, "html_url": "",
               "user": dict(user),
               "head": {"sha": _FX_HEAD, "ref": "feat/x", "repo": {"full_name": DEFAULT_REPO}},
               "base": {"ref": "master"}},
        "head_commit": {"sha": _FX_HEAD, "date": "2026-01-01T10:00:00Z"},
        "issue_comments": [], "inline_comments": [], "threads": [],
        "reviews": [{"id": 1, "user": dict(user), "state": "COMMENTED", "submitted_at": "2026-01-01T11:00:00Z",
                     "commit_id": _FX_HEAD, "body": "Relu.\n\n*po-2023*"}],
        "files": [{"filename": "tools/sample.py", "previous_filename": None, "status": "modified",
                   "additions": 2, "deletions": 0,
                   "patch": "@@ -1,2 +1,4 @@\n line one\n+added alpha\n+added beta\n line two"}],
        "commits": [{"sha": _FX_HEAD, "message": "feat(x): sample"}],
        "checks": checks, "statuses": [],
        "required_contexts": {"source": "auto-test", "contexts": list(FALLBACK_CONTEXTS)},
        "csv_taxonomy_other_prs": None,
        "stacked_prs": [],
        "open_prs": None,
        "docs_contract": {"status": "ok", "tree": _FX_TREE, "defects": [], "detail": ""},
        "numstat": {"status": "absent", "counts": {},
                    "detail": "annonce de l'API et lignes lues concordent"},
    }
    return _fx_sync(snap)


def _fx_sync(snap):
    """Rebuild the unified diff and the PR counters from the file list."""
    parts = []
    for f in snap["files"]:
        if f.get("patch"):
            name = f["filename"]
            parts.append("diff --git a/%s b/%s\nindex 1111111..2222222 100644\n--- a/%s\n+++ b/%s\n%s\n"
                         % (name, name, name, name, f["patch"]))
    snap["diff_text"], snap["diff_error"] = "".join(parts), None
    snap["pr"]["changed_files"] = len(snap["files"])
    snap["pr"]["additions"] = sum(f["additions"] for f in snap["files"])
    return snap


def _fx_add_file(snap, path, lines):
    snap["files"].append({"filename": path, "previous_filename": None, "status": "added",
                          "additions": len(lines), "deletions": 0,
                          "patch": "@@ -0,0 +1,%d @@\n%s" % (len(lines), "\n".join("+" + ln for ln in lines))})
    return _fx_sync(snap)


def _fx_contract(snap, status="ok", defects=(), detail="", tree=_FX_TREE):
    """Installe ce que le rejeu du contrat aurait rendu pour cet arbre fusionné."""
    snap["docs_contract"] = {"status": status, "tree": "" if status == "blind" else tree,
                             "defects": list(defects), "detail": detail}
    return snap


def _fx_replay(contract):
    """Un rejeu figé : rend le contrat donné, sans git."""
    def replay(_number, _base_ref, _head_sha, root=None, repo=None, runner=None):
        return copy.deepcopy(contract)
    return replay


def _fx_numstat(counts=None, status=None, detail=""):
    """Un recoupement figé : rend le compte git donné, sans git. Compte ses appels."""
    seen = {"calls": 0}

    def numstat(_number, _base_ref, _head_sha, root=None, repo=None, git_runner=None):
        seen["calls"] += 1
        return {"status": status or ("ok" if counts is not None else "blind"),
                "counts": dict(counts or {}), "detail": detail}

    numstat.seen = seen
    return numstat


def _fx_truncate(snap, path="docs/big.md", lines=("alpha", "beta", "gamma"), in_diff=True):
    """L'API tronque : le fichier est annonce 0 ligne et sans patch.

    Mesure sur #2403 (28/11/2026) : au-dela d'un budget de diff, `pulls/N/files`
    annonce `additions: 0` et ne donne pas de patch pour les DERNIERS fichiers, alors
    que le diff unifie porte leurs lignes. `in_diff=False` simule le fichier
    reellement absent du diff : c'est le vrai fichier non lu.
    """
    snap["files"].append({"filename": path, "previous_filename": None, "status": "modified",
                           "additions": 0, "deletions": 0, "patch": None})
    snap["pr"]["changed_files"] = len(snap["files"])
    if in_diff:
        snap["diff_text"] += ("diff --git a/%s b/%s\nindex 1111111..2222222 100644\n"
                              "--- a/%s\n+++ b/%s\n@@ -0,0 +1,%d @@\n%s\n"
                              % (path, path, path, path, len(lines),
                                 "\n".join("+" + line for line in lines)))
    return snap


def _fx_fallback(snap, path="docs/big.md"):
    """Le repli : le diff unifié est refusé, et un fichier est annoncé 0 sans patch.

    Deux refus qui se cumulent : l'API ne livre pas le diff unifié (406) et elle
    annonce 0 ligne sans patch pour le dernier fichier. En repli, ce fichier
    n'est lu par AUCUN canal -- le diff ne le porte pas, il n'a pas de patch.
    Le second declencheur de `_needs_crosscheck` est le seul qui peut le voir :
    le premier compare l'annonce de l'API aux lignes lues, et il n'y en a pas.
    """
    if path:
        snap["files"].append({"filename": path, "previous_filename": None, "status": "modified",
                               "additions": 0, "deletions": 0, "patch": None})
        snap["pr"]["changed_files"] = len(snap["files"])
    snap["diff_text"], snap["diff_error"] = None, "HTTP 406"
    return snap


def _fx_comment(snap, body, when, login="owner"):
    snap["issue_comments"].append({"id": len(snap["issue_comments"]) + 1, "created_at": when, "body": body,
                                   "user": {"login": login, "type": "User"}})
    snap["pr"]["comments"] = len(snap["issue_comments"])


def _fx_review(state, when=_FX_AFTER, body="", login="reviewer", commit=_FX_HEAD):
    return {"id": 0, "user": {"login": login, "type": "User"}, "state": state, "submitted_at": when,
            "commit_id": commit, "body": body}


def _fx_runner(snap, fail=None, short_files=False, tamper=None, unknown_reads=0, replay=None,
               numstat=None):
    """Fake `gh`: serves a snapshot back through the API shapes collect() reads.

    `fail` makes one endpoint exit non-zero. `tamper` makes one endpoint ANSWER
    (exit 0, well-formed) while announcing one item more than it serves, or, for
    "graphql-errors", while carrying an `errors` envelope next to complete data --
    the partial reads a guard on the return code alone would wave through.
    `unknown_reads` serves that many first PR reads with an uncomputed merge state.
    The runner also carries the docs-contract replay (`run.replay`), so `main` can
    run the whole collector without git or a network.
    """
    pr, head, num = snap["pr"], snap["pr"]["head"]["sha"], snap["pr"]["number"]
    prefix = "repos/%s/" % snap["repo"]
    seen = {"pr_reads": 0}

    def more(what):
        return 1 if tamper == what else 0

    def run(args):
        if fail and fail in " ".join(args):
            return 1, "", "HTTP 500: simulated failure"
        if "graphql" in args:
            block = {"totalCount": len(snap["threads"]) + more("threads"), "nodes": snap["threads"],
                     "pageInfo": {"hasNextPage": False, "endCursor": None}}
            reply = {"data": {"repository": {"pullRequest": {"reviewThreads": block}}}}
            if tamper == "graphql-errors":
                reply["errors"] = [{"message": "simulated partial failure"}]
            return 0, json.dumps(reply), ""
        path, _, query = args[-1].partition("?")
        later = "page=" in query and "page=1" not in query.split("&")
        tail = path[len(prefix):] if path.startswith(prefix) else None

        def listing(items):
            return 0, json.dumps([] if later else items), ""

        if tail == "pulls/%d" % num:
            if any("diff" in a for a in args[:-1]):
                return 0, snap["diff_text"], ""
            seen["pr_reads"] += 1
            if seen["pr_reads"] <= unknown_reads:
                return 0, json.dumps(dict(pr, mergeable_state="unknown", mergeable=None)), ""
            return 0, json.dumps(pr), ""
        if tail == "issues/%d/comments" % num:
            return listing(snap["issue_comments"])
        if tail == "pulls/%d/reviews" % num:
            return listing(snap["reviews"])
        if tail == "pulls/%d/comments" % num:
            return listing(snap["inline_comments"])
        if tail == "pulls/%d/files" % num:
            return listing(snap["files"][:-1] if short_files else snap["files"])
        if tail == "pulls/%d/commits" % num:
            return listing([{"sha": c["sha"], "commit": {"message": c["message"]}} for c in snap["commits"]])
        if tail == "commits/%s/check-runs" % head:
            return 0, json.dumps({"total_count": len(snap["checks"]) + more("check-runs"),
                                  "check_runs": [] if later else snap["checks"]}), ""
        if tail == "commits/%s/status" % head:
            return 0, json.dumps({"state": "pending", "total_count": len(snap["statuses"]) + more("statuses"),
                                  "statuses": snap["statuses"]}), ""
        if tail == "commits/%s" % head:
            return 0, json.dumps({"sha": head, "commit": {"committer": {"date": snap["head_commit"]["date"]}}}), ""
        if tail == "rules/branches/master":
            ctxs = [{"context": c} for c in snap["required_contexts"]["contexts"]]
            return 0, json.dumps([{"type": "pull_request"}, {"type": "required_status_checks",
                                  "parameters": {"required_status_checks": ctxs}}]), ""
        if tail == "pulls":
            served = snap.get("open_prs")
            if served is None:
                served = [{"number": num, "user": {"login": "owner"}, "title": "self"}]
            return listing(served)
        return 1, "", "HTTP 404: unrouted %s" % path

    run.seen = seen
    run.replay = replay or _fx_replay(snap.get("docs_contract")
                                      or {"status": "ok", "tree": _FX_TREE, "defects": [], "detail": ""})
    run.numstat = numstat or _fx_numstat()
    return run


# --------------------------------------------------------------------------
# Offline self-test: cases
# --------------------------------------------------------------------------

def _rm_tree(path):
    """Retire un dépôt jetable SANS RESTE. Les objets git sont en lecture seule : sous
    Windows `shutil.rmtree(ignore_errors=True)` les laisse en place sans rien dire
    (mesuré : 4 dépôts par exécution d'auto-test). Rend le booléen de l'absence."""
    for base, _dirs, names in os.walk(path):
        for name in names:
            try:
                os.chmod(os.path.join(base, name), stat.S_IWRITE)
            except OSError:
                pass
    shutil.rmtree(path, ignore_errors=True)
    return not os.path.exists(path)


def _required_indexes(path):
    """Les dossiers que le contrat exige de garder marqués, lus dans SA source (AST).

    Le fixture du rejeu les dérive du contrat au lieu de les recopier : un dossier
    ajouté à `REQUIRED_INDEXES` suit sans que l'auto-test se mette à dériver.
    """
    try:
        with io.open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
    except (OSError, SyntaxError, ValueError):
        return ()
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "REQUIRED_INDEXES"
                                                for t in node.targets):
            try:
                return tuple(name for name in ast.literal_eval(node.value) if isinstance(name, str))
            except (ValueError, SyntaxError):
                return ()
    return ()


def self_test(out):
    results = []
    base = _fx_snapshot()

    def check(label, cond):
        results.append((bool(cond), label))

    def level_of(res, rid):
        return next((f["level"] for f in res["findings"] if f["rule"] == rid), None)

    def nop(s):
        return None

    def case(label, rid, verdict, mutate, opts=None):
        """Defect injected -> expected verdict carried by `rid`; rule disabled -> PASS again."""
        snap = copy.deepcopy(base)
        mutate(snap)
        res = evaluate(snap, opts)
        check("%s %s -> %s" % (rid, label, verdict), res["verdict"] == verdict and level_of(res, rid) == verdict
              and res["merge_command"] is None)
        again = evaluate(snap, opts, disabled=frozenset([rid]))
        check("%s %s : règle désactivée -> PASS (mutation falsifiante)" % (rid, label),
              again["verdict"] == "PASS" and again["merge_command"] is None)
        return snap, res

    def control(label, mutate, opts=None, rid=None, level=None):
        """Inverse control: the gate must NOT fire."""
        snap = copy.deepcopy(base)
        mutate(snap)
        res = evaluate(snap, opts)
        check("contrôle : %s -> PASS%s" % (label, " (%s %s)" % (rid, level) if rid else ""),
              res["verdict"] == "PASS" and (rid is None or level_of(res, rid) == level)
              and bool(res["merge_command"]))
        return snap, res

    def blind(label, mutate):
        snap = copy.deepcopy(base)
        mutate(snap)
        try:
            evaluate(snap)
            check("aveugle : %s" % label, False)
        except Blind:
            check("aveugle : %s" % label, True)

    def run_main(argv, runner, replay=None):
        buf = io.StringIO()
        return main(argv, runner=runner, out=buf, sleep=lambda _s: None,
                    replay=replay or getattr(runner, "replay", None),
                    numstat=getattr(runner, "numstat", None)), buf.getvalue()

    # --- baseline
    res = evaluate(base)
    check("base -> PASS", res["verdict"] == "PASS" and res["exit_code"] == 0)
    text = render(base, res)
    check("base : la commande épingle la tête complète", ("--match-head-commit " + _FX_HEAD) in text)
    check("codes de sortie 0/3/2/1", EXIT_CODES == {"PASS": 0, "HOLD": 3, "BLOCK": 2} and EXIT_BLIND == 1)

    # --- R1 / R2 / R3
    case("PR fermée", "R1", "BLOCK", lambda s: s["pr"].update(state="closed", merged=True))
    case("brouillon", "R1", "BLOCK", lambda s: s["pr"].update(draft=True))
    case("base autre que master", "R1", "BLOCK", lambda s: s["pr"]["base"].update(ref="develop"))
    case("tête différente", "R2", "BLOCK", nop, {"expect_head": "f" * 40})
    case("préfixe trop court", "R2", "BLOCK", nop, {"expect_head": _FX_HEAD[:5]})
    control("tête conforme", nop, {"expect_head": _FX_HEAD[:12]}, "R2", "OK")
    control("tête non épinglée", nop, None, "R2", "INFO")
    case("conflit (dirty)", "R3", "BLOCK", lambda s: s["pr"].update(mergeable_state="dirty", mergeable=False))
    case("fusion non calculée (unknown)", "R3", "HOLD",
         lambda s: s["pr"].update(mergeable_state="unknown", mergeable=None))
    control("behind", lambda s: s["pr"].update(mergeable_state="behind"), None, "R3", "INFO")
    case("mergeable=false sous un état clean", "R3", "BLOCK", lambda s: s["pr"].update(mergeable=False))
    case("blocked sans cause vue par R4, R5 ni R6", "R3", "HOLD",
         lambda s: s["pr"].update(mergeable_state="blocked"))

    def blocked_by_ci(s):
        s["pr"]["mergeable_state"] = "blocked"
        s["checks"][0].update(status="in_progress", conclusion=None)
    snap = copy.deepcopy(base)
    blocked_by_ci(snap)
    res = evaluate(snap)
    check("R3 blocked, cause en vue dans R4 -> R3 INFO, R4 HOLD",
          level_of(res, "R3") == "INFO" and level_of(res, "R4") == "HOLD" and res["verdict"] == "HOLD")

    # --- R4
    case("check requis absent", "R4", "HOLD", lambda s: s["checks"].pop(0))
    case("check requis en cours", "R4", "HOLD",
         lambda s: s["checks"][0].update(status="in_progress", conclusion=None))
    case("check requis en échec", "R4", "BLOCK", lambda s: s["checks"][1].update(conclusion="failure"))
    case("check requis skipped", "R4", "HOLD", lambda s: s["checks"][2].update(conclusion="skipped"))
    case("check non requis en échec", "R4", "BLOCK",
         lambda s: s["checks"][-1].update(conclusion="action_required"))
    case("check non requis en cours", "R4", "HOLD",
         lambda s: s["checks"][-1].update(status="queued", conclusion=None))
    case("statut de commit en échec", "R4", "BLOCK",
         lambda s: s["statuses"].append({"context": "ext", "state": "failure"}))
    case("statut de commit pending", "R4", "HOLD",
         lambda s: s["statuses"].append({"context": "ext", "state": "pending"}))
    control("check non requis neutral", lambda s: s["checks"][-1].update(conclusion="neutral"), None, "R4", "OK")

    # --- R5
    cr = "CHANGES_REQUESTED"
    case("CHANGES_REQUESTED en vigueur", "R5", "BLOCK", lambda s: s["reviews"].append(_fx_review(cr)))
    case("CHANGES_REQUESTED puis COMMENTED du même auteur", "R5", "BLOCK", lambda s: s["reviews"].extend(
        [_fx_review(cr), _fx_review("COMMENTED", "2026-01-01T13:00:00Z")]))
    case("CHANGES_REQUESTED puis APPROVED d'un AUTRE auteur", "R5", "BLOCK", lambda s: s["reviews"].extend(
        [_fx_review(cr), _fx_review("APPROVED", "2026-01-01T13:00:00Z", login="someone-else")]))
    case("CHANGES_REQUESTED : --ack-read R5 ne lève pas", "R5", "BLOCK",
         lambda s: s["reviews"].append(_fx_review(cr)), {"ack_read": ["R5"]})
    control("CHANGES_REQUESTED puis APPROVED du même auteur", lambda s: s["reviews"].extend(
        [_fx_review(cr), _fx_review("APPROVED", "2026-01-01T13:00:00Z")]), None, "R5", "OK")
    control("CHANGES_REQUESTED puis DISMISSED", lambda s: s["reviews"].extend(
        [_fx_review(cr), _fx_review("DISMISSED", "2026-01-01T13:00:00Z")]), None, "R5", "OK")
    case("marqueur de prose après la tête", "R5", "HOLD",
         lambda s: _fx_comment(s, "Ne pas merger en l'état.", _FX_AFTER))
    case("ligne ouverte par le signe sens interdit, après la tête", "R5", "HOLD",
         lambda s: _fx_comment(s, "Constat :\n⛔ lot incomplet", _FX_AFTER))
    case("marqueur dans une revue rattachée à la tête", "R5", "HOLD", lambda s: s["reviews"].append(
        _fx_review("COMMENTED", _FX_BEFORE, "PR renvoyée : à corriger avant merge.", login="owner")))
    control("marqueur de prose avant la tête", lambda s: _fx_comment(s, "Do not merge yet.", _FX_BEFORE),
            None, "R5", "INFO")
    control("marqueur après la tête, acquitté", lambda s: _fx_comment(s, "Ne pas merger en l'état.", _FX_AFTER),
            {"ack_read": ["R5"]}, "R5", "INFO")
    control("prose neutre après la tête", lambda s: _fx_comment(s, "Relu, merge propre.", _FX_AFTER),
            None, "R5", "OK")

    # --- R6
    def thread(resolved, outdated):
        return lambda s: s["threads"].append({"isResolved": resolved, "isOutdated": outdated,
                                              "path": "tools/sample.py", "line": 3})
    case("fil non résolu actif", "R6", "BLOCK", thread(False, False))
    control("fil non résolu périmé", thread(False, True), None, "R6", "INFO")
    control("fil résolu", thread(True, False), None, "R6", "OK")

    # --- R7
    case("corps non signé", "R7", "HOLD", lambda s: s["pr"].update(body="Objet."))
    case("corps vide", "R7", "HOLD", lambda s: s["pr"].update(body=None))
    case("signature ailleurs qu'en dernière ligne", "R7", "HOLD",
         lambda s: s["pr"].update(body="*po-2024*\n\nObjet."))
    case("signature décorée, non littérale", "R7", "HOLD",
         lambda s: s["pr"].update(body="Objet.\n\n-- *po-2024 (worker lane) -- signale*"))
    # Witness of LANE_RE's anchors: without ^...$ this line matches and R7 would
    # turn OK with a "signature" that is only the start of the last line.
    case("signature littérale suivie de texte sur la dernière ligne", "R7", "HOLD",
         lambda s: s["pr"].update(body="Objet.\n\n*po-2024* texte après"))
    case("lane inconnue", "R7", "HOLD", lambda s: s["pr"].update(body="Objet.\n\n*po-9999*"))
    control("attribution finale tolérée", lambda s: s["pr"].update(
        body="Objet.\r\n\r\n*po-2024*\r\n\r\n" + _FX_ATTRIB + "\r\nCo-Authored-By: X <x@example.invalid>\r\n"),
        None, "R7", "OK")
    control("lane cloud", lambda s: s["pr"].update(body="Objet.\n\n*cloud-codex-1*"), None, "R7", "OK")

    # --- R8
    def own(s):
        s["pr"]["body"] = "Objet.\n\n*ai-01*"

    def own_with(*reviews):
        def mutate(s):
            own(s)
            s["reviews"][:] = list(reviews)
        return mutate

    case("PR de la lane du merger, sans contre-revue", "R8", "HOLD", own_with())
    case("revue signée de la MÊME lane", "R8", "HOLD",
         own_with(_fx_review("COMMENTED", body="Relu.\n\n*ai-01*", login="owner")))
    case("contre-revue sur un commit antérieur", "R8", "HOLD",
         own_with(_fx_review("COMMENTED", body="Relu.\n\n*po-2023*", login="owner", commit="0" * 40)))
    case("compte robot non compté", "R8", "HOLD", own_with(_fx_review("COMMENTED", login="scanner[bot]")))
    case("--require-counter-review, aucune revue", "R8", "HOLD", lambda s: s["reviews"].clear(),
         {"require_counter_review": True})
    case("commentaire d'une autre lane ANTÉRIEUR à la tête", "R8", "HOLD",
         lambda s: (own_with()(s), _fx_comment(s, "Relu.\n\n*web2*", _FX_BEFORE)))
    control("lane du merger, contre-revue d'une autre lane", own, None, "R8", "OK")
    control("lane du merger, contre-revue d'un autre compte", own_with(_fx_review("COMMENTED")), None, "R8", "OK")
    # A comment counts only when it DECLARES itself a counter-review and NAMES the
    # head: each guard has a case that still holds when the other guard is neutralised.
    snap, res = case("arbitrage d'une autre lane après la tête, non déclaré", "R8", "HOLD",
                     lambda s: (own_with()(s), _fx_comment(
                         s, "Arbitrage, sur la tête " + _FX_HEAD[:8] + " : reprendre la trame.\n\n*web2*",
                         _FX_AFTER)))
    check("R8 : l'arbitrage écarté est dit dans la sortie, avec la raison",
          "écarté" in render(snap, res) and "non déclaré" in render(snap, res))
    case("--require-counter-review : arbitrage non déclaré", "R8", "HOLD",
         lambda s: (s["reviews"].clear(), _fx_comment(
             s, "Arbitrage, tête " + _FX_HEAD[:8] + " : reprendre la trame.\n\n*ai-01*", _FX_AFTER)),
         {"require_counter_review": True})
    snap, res = case("déclaré contre-revue, mais nommant une autre tête", "R8", "HOLD",
                     lambda s: (own_with()(s), _fx_comment(
                         s, "Contre-revue de " + "f" * 8 + " : relu, RAS.\n\n*web2*", _FX_AFTER)))
    check("R8 : le commentaire nommant une autre tête est dit écarté",
          "écarté" in render(snap, res) and "ne nomme pas la tête" in render(snap, res))
    # Witness of the "first line only" rule (#2246): the same comment counts when the
    # keyword opens it, and stops counting when the keyword merely appears below.
    snap, res = case("contre-revue annoncée plus bas que la première ligne", "R8", "HOLD",
                     lambda s: (own_with()(s), _fx_comment(
                         s, "Arbitrage, tête " + _FX_HEAD[:8] + " : relu.\n\n"
                            "Cette contre-revue reprend la trame.\n\n*web2*", _FX_AFTER)))
    check("R8 : le rejet dit que le mot-clé n'est pas en tête",
          "en tête de commentaire" in render(snap, res))
    control("première ligne ouverte par le mot-clé, prose ensuite",
            lambda s: (own_with()(s), _fx_comment(
                s, "Contre-revue de la tête " + _FX_HEAD[:8] + " : relu.\n\nDétail ensuite.\n\n*web2*",
                _FX_AFTER)), None, "R8", "OK")
    # Witness of the blank-line skip in declares_counter_review (P24-20, counter-review
    # of #2267, c.6873032337, mutation M3): GitHub trims bodies but does not guarantee
    # they open on a non-empty line. Reading the first line even when it is empty would
    # reject this declared counter-review, so the gate must skip the blank lines.
    control("contre-revue déclarée après des lignes vides initiales",
            lambda s: (own_with()(s), _fx_comment(
                s, "\n\nContre-revue de la tête " + _FX_HEAD[:8] + " : relu, RAS.\n\n*web2*",
                _FX_AFTER)), None, "R8", "OK")
    # Witness of _cited_head's prefix exclusion: a comment quoting the head in ITS OWN
    # short form must not have that citation read as "some other head".
    check("_cited_head écarte le préfixe de la tête et rend le suivant",
          _cited_head("têtes " + _FX_HEAD[:8] + " et 8b72140e", _FX_HEAD) == "8b72140e")
    check("_cited_head ne rend rien quand seule la tête est citée",
          _cited_head("tête " + _FX_HEAD[:8], _FX_HEAD) is None)
    # Declared by another lane but BEFORE the head, naming another SHA: the
    # counter-review of a previous head -- it must not count, but be named.
    snap, res = case("contre-revue déclarée d'une autre lane, ANTÉRIEURE, sur un autre SHA", "R8", "HOLD",
                     lambda s: (own_with()(s), _fx_comment(
                         s, "Contre-revue de " + "8b72140e" + " : relu, RAS.\n\n*web2*", _FX_BEFORE)))
    check("R8 : la contre-revue d'une tête antérieure est citée, sans compter",
          "tête antérieure" in render(snap, res) and "8b72140e" in render(snap, res))
    # Witness of the declaration test at the before-head site (P24-20, counter-review
    # of #2267, c.6873032337, mutation M4): a comment that only MENTIONS a counter-
    # review below its first line must not be named "contre-revue d'une tête
    # antérieure", which would read as a stacked-PR counter-review having taken place.
    snap, res = case("ANTÉRIEUR à la tête : contre-revue mentionnée en cours de corps", "R8", "HOLD",
                     lambda s: (own_with()(s), _fx_comment(
                         s, "Arbitrage du lot précédent, sur " + "8b72140e" + ".\n\n"
                            "Cette contre-revue reprend la trame.\n\n*web2*", _FX_BEFORE)))
    check("R8 : la mention en cours de corps n'est pas dite « tête antérieure »",
          "tête antérieure" not in render(snap, res))
    control("lane du merger : commentaire déclaré contre-revue et nommant la tête",
            lambda s: (own_with()(s), _fx_comment(
                s, "Contre-revue de la tête " + _FX_HEAD[:8] + " : relu, RAS.\n\n*web2*", _FX_AFTER)),
            None, "R8", "OK")
    control("--require-counter-review : commentaire déclaré (anglais), tête nommée en majuscules",
            lambda s: (s["reviews"].clear(), _fx_comment(
                s, "Counter-review of head " + _FX_HEAD[:8].upper() + ": verified.\n\n*ai-01*", _FX_AFTER)),
            {"require_counter_review": True}, "R8", "OK")
    control("autre lane, aucune revue, sans drapeau", lambda s: s["reviews"].clear(), None, "R8", "INFO")

    # --- R9
    def closes(s):
        s["pr"]["body"] = "Closes #12\n\n*po-2024*"
    case("mot de fermeture dans le corps", "R9", "HOLD", closes)
    case("acquittement d'un autre numéro", "R9", "HOLD", closes, {"ack_closes": [13]})
    case("mot de fermeture dans un message de commit", "R9", "HOLD",
         lambda s: s["commits"][0].update(message="feat: x\n\nfixes: #7"))
    case("mot de fermeture dans le titre", "R9", "HOLD", lambda s: s["pr"].update(title="Resolved #5"))
    issue_url = "https://github.com/%s/issues/12" % DEFAULT_REPO
    case("mot de fermeture suivi de l'URL de l'issue", "R9", "HOLD",
         lambda s: s["pr"].update(body="Closes %s\n\n*po-2024*" % issue_url))
    case("mot de fermeture, forme GH-N", "R9", "HOLD",
         lambda s: s["commits"][0].update(message="feat: x\n\nFixed GH-31"))
    snap, res = case("fermeture d'une issue d'un AUTRE dépôt, par URL", "R9", "HOLD", lambda s: s["pr"].update(
        body="Resolves https://github.com/other-org/other-repo/issues/7\n\n*po-2024*"))
    check("R9 autre dépôt : la cible est nommée avec son dépôt", "other-org/other-repo#7" in render(snap, res))
    control("fermeture acquittée", closes, {"ack_closes": [12]}, "R9", "INFO")
    control("URL d'issue citée sans mot de fermeture",
            lambda s: s["pr"].update(body="Voir %s et GH-12.\n\n*po-2024*" % issue_url), None, "R9", "OK")
    control("prose sans mot de fermeture",
            lambda s: s["pr"].update(body="Le suffix #12, voir #12, prefixes #3.\n\n*po-2024*"), None, "R9", "OK")

    # --- R10
    for name in sorted(_FX_HARD):
        value = _FX_HARD[name]
        snap, res = case("motif dur : %s" % name, "R10", "BLOCK",
                         lambda s, v=value: _fx_add_file(s, "docs/n.md", ["intro", "x " + v + " y"]))
        shown = render(snap, res)
        check("R10 %s : emplacement donné, valeur jamais réimprimée" % name,
              "docs/n.md:2" in shown and name in shown and value not in shown
              and value not in json.dumps(res, ensure_ascii=False))
        case("motif dur : %s : --ack-read R10 ne lève pas" % name, "R10", "BLOCK",
             lambda s, v=value: _fx_add_file(s, "docs/n.md", [v]), {"ack_read": ["R10"]})
    for name in sorted(_FX_SOFT):
        value = _FX_SOFT[name]
        snap, res = case("motif souple : %s" % name, "R10", "HOLD",
                         lambda s, v=value: _fx_add_file(s, "docs/n.md", [v]))
        check("R10 %s : nommé, valeur jamais réimprimée" % name,
              name in render(snap, res) and value not in render(snap, res))
        control("motif souple acquitté : %s" % name, lambda s, v=value: _fx_add_file(s, "docs/n.md", [v]),
                {"ack_read": ["R10"]}, "R10", "INFO")
    for value in _FX_SOFT_MORE:
        case("motif souple, variante %d" % _FX_SOFT_MORE.index(value), "R10", "HOLD",
             lambda s, v=value: _fx_add_file(s, "docs/n.md", [v]))
    control("chemin de lecteur et IPv4", lambda s: _fx_add_file(s, "docs/n.md", list(_FX_NOTE)), None, "R10", "INFO")
    control("prose et code qui ne doivent rien déclencher",
            lambda s: _fx_add_file(s, "docs/n.md", list(_FX_PROSE)), None, "R10", "OK")

    def removed_only(s):
        s["files"][0].update(additions=1, deletions=1,
                             patch="@@ -1,1 +1,1 @@\n-%s\n+clean line" % _FX_HARD["jeton GitHub"])
        _fx_sync(s)
    control("motif dur dans une ligne SUPPRIMÉE", removed_only, None, "R10", "OK")

    def header_lookalikes(s):
        _fx_add_file(s, "docs/n.md", ["++ b/elsewhere.md", "diff --git a/x b/y", _FX_HARD["jeton Slack"]])
    snap, res = case("ligne ajoutée imitant un en-tête de diff", "R10", "BLOCK", header_lookalikes)
    check("R10 imitation d'en-tête : numéro de ligne exact", "docs/n.md:3" in render(snap, res))

    def no_patch(s):
        s["files"][0]["patch"] = None
        s["diff_text"], s["diff_error"] = None, "HTTP 406"
    case("fichier sans patch (repli) : jamais PASS", "R10", "HOLD", no_patch)
    case("fichier sans patch : --ack-read R10 ne lève pas", "R10", "HOLD", no_patch, {"ack_read": ["R10"]})
    case("diff incomplet (lignes annoncées != lues)", "R10", "HOLD", lambda s: s["files"][0].update(additions=5))

    def fallback_ok(s):
        s["diff_text"], s["diff_error"] = None, "HTTP 406"
    control("repli sur les patchs, tous présents", fallback_ok, None, "R10", "INFO")

    # --- R10 : la troncature de l'API (P24-61). Mesuré sur #2403 -- au-delà d'un budget
    # de diff, `pulls/N/files` annonce `additions: 0` et ne donne pas de patch pour les
    # DERNIERS fichiers, alors que le diff unifié porte leurs lignes. L'annonce de l'API
    # n'est pas une référence : le compte de git en est une.
    def r10_reasons(res):
        return [text for _level, text in
                next(f["reasons"] for f in res["findings"] if f["rule"] == "R10")]

    check("numstat -z : ajout simple", _parse_numstat("3\t1\ta.py\0") == {"a.py": 3})
    check("numstat -z : plusieurs enregistrements",
          _parse_numstat("3\t1\ta.py\x005\t0\tb.md\x00") == {"a.py": 3, "b.md": 5})
    check("numstat -z : renommage -- l'ancien chemin est sauté, le NOUVEAU retenu",
          _parse_numstat("0\t0\t\0old/dir/a.py\0new/dir/b.py\0") == {"new/dir/b.py": 0})
    check("numstat -z : binaire -- pas de compte, pas de référence",
          _parse_numstat("-\t-\timg.png\0") == {})
    check("numstat -z : le rendu réel de git sur un renommage (167fbd33, R076)",
          _parse_numstat("7\t0\t.gitignore\x00981\t823\t\x00DNNPlatform/web.config\x00"
                         "DNNPlatform/web.config.example\x00")
          == {".gitignore": 7, "DNNPlatform/web.config.example": 981})
    check("recoupement : il ne tourne pas quand l'annonce et les lignes lues concordent",
          _needs_crosscheck(base) is False)
    check("recoupement : il tourne sur une annonce tronquée (0 annoncé, des lignes lues)",
          _needs_crosscheck(_fx_truncate(copy.deepcopy(base))) is True)
    # P24-64 : la garde de M6. En repli, le fichier annonce 0 sans patch n'est lu
    # par aucun canal : seul le second declencheur le voit. Sans lui, le
    # recoupement ne tourne pas et le fichier non lu passe en INFO au lieu de HOLD.
    check("recoupement : il tourne en repli sur un fichier annoncé 0 sans patch "
          "(le second déclencheur, seul à le voir)",
          _needs_crosscheck(_fx_fallback(copy.deepcopy(base))) is True)
    check("recoupement : le repli seul ne le déclenche pas (contrôle inverse)",
          _needs_crosscheck(_fx_fallback(copy.deepcopy(base), path=None)) is False)

    def git_vouches(s):
        _fx_truncate(s)
        s["numstat"] = {"status": "ok", "counts": {"docs/big.md": 3}, "detail": ""}

    snap, res = control("API tronquée, recoupée par git : le fichier est lu, plus de HOLD",
                        git_vouches, None, "R10", "INFO")
    check("R10 troncature recoupée : l'annonce contredite est nommée, fichier et comptes",
          any("annonce de l'API contredite par git" in t and "docs/big.md" in t
              and "0 par l'API, 3 par git" in t for t in r10_reasons(res)))

    def no_crosscheck(s):
        _fx_truncate(s)             # « absent » : l'annonce de l'API reste la référence
    snap, res = case("API tronquée SANS recoupement : HOLD -- c'est le recoupement qui lève",
                     "R10", "HOLD", no_crosscheck)
    check("R10 sans recoupement : le HOLD nomme le fichier et les deux comptes",
          "docs/big.md (0 lignes ajoutées annoncées, 3 lues)" in render(snap, res))

    def git_blind(s):
        _fx_truncate(s)
        s["numstat"] = {"status": "blind", "counts": {}, "detail": "tête absente du dépôt local (simulé)"}
    snap, res = case("API tronquée, recoupement indisponible : HOLD, et la cause est dite",
                     "R10", "HOLD", git_blind)
    check("R10 recoupement indisponible : la cause est dans la sortie",
          "tête absente du dépôt local (simulé)" in render(snap, res))

    def absent_from_diff(s):
        _fx_truncate(s, in_diff=False)
        s["numstat"] = {"status": "ok", "counts": {"docs/big.md": 3}, "detail": ""}
    snap, res = case("API tronquée ET fichier absent du diff : HOLD même recoupé (vrai non lu)",
                     "R10", "HOLD", absent_from_diff)
    check("R10 fichier non lu : c'est le compte de git qui est dit",
          "docs/big.md (3 lignes ajoutées selon git, 0 lues)" in render(snap, res))
    check("R10 fichier non lu : la contradiction de l'API n'est pas alléguée",
          not any("annonce de l'API contredite" in t for t in r10_reasons(res)))

    def repli_unread(s):
        _fx_truncate(s)
        s["diff_text"], s["diff_error"] = None, "HTTP 406"
        s["numstat"] = {"status": "ok", "counts": {"docs/big.md": 3}, "detail": ""}
    snap, res = case("repli : fichier sans patch annoncé 0 que git dit porteur de 3 lignes : HOLD",
                     "R10", "HOLD", repli_unread)
    check("R10 repli, fichier non lu : le compte de git est dit",
          "3 lignes ajoutées selon git, 0 lues" in render(snap, res))

    def repli_nothing(s):
        _fx_truncate(s)
        s["diff_text"], s["diff_error"] = None, "HTTP 406"
        s["numstat"] = {"status": "ok", "counts": {"docs/big.md": 0}, "detail": ""}
    control("repli : fichier sans patch annoncé 0, git dit 0 : il n'y a rien à lire",
            repli_nothing, None, "R10", "INFO")

    def zero_unconfirmed(s):
        _fx_truncate(s, in_diff=False)
        s["diff_text"], s["diff_error"] = None, "HTTP 406"
        s["numstat"] = {"status": "blind", "counts": {}, "detail": "origin local (simulé)"}
    snap, res = control("zéro annoncé sans patch, git muet : PASS, et le zéro est dit non confirmé",
                        zero_unconfirmed, None, "R10", "INFO")
    check("R10 zéro non confirmé : le fichier est nommé",
          any("non confirmé par git" in t and "docs/big.md" in t for t in r10_reasons(res)))
    check("diff : numéros de ligne", _parse_diff(base["diff_text"]) == {
        "tools/sample.py": [(2, "added alpha"), (3, "added beta")]})
    check("diff : chemin avec espaces", _diff_path("b/" + TAXONOMY_CSV + "\t") == TAXONOMY_CSV)
    check("diff : chemin cité", _diff_path('"b/caf\\303\\251 x.txt"') == "café x.txt")

    # --- R11
    def add(path):
        return lambda s: _fx_add_file(s, path, ["x"])
    case("référence imprimée (Archive)", "R11", "BLOCK", add("Cards/Fallacies/Archive/sub/ref.txt"))
    case("exemples CardPen", "R11", "BLOCK", add("Generation/CardPen/examples/a.json"))
    case("renommage hors d'Archive", "R11", "BLOCK",
         lambda s: s["files"][0].update(previous_filename="Cards/Rules/Archive/old.csv"))
    case("fichier d'environnement", "R11", "BLOCK", add("site/.env.local"))
    case("fichier d'environnement : --ack-path ne lève pas", "R11", "BLOCK", add(".env"), {"ack_paths": ["**"]})
    case("certificat pfx", "R11", "BLOCK", add("certs/site.PFX"))
    case("dossier de clés", "R11", "BLOCK", add("." + "keys" + "/a.txt"), {"ack_paths": ["**"]})
    case("workflow", "R11", "HOLD", add(".github/workflows/x.yml"))
    case("configuration d'agent", "R11", "HOLD", add(".claude/skills/x/SKILL.md"))
    case("point d'entrée des agents", "R11", "HOLD", add("AGENTS.md"))
    case("le gate lui-même", "R11", "HOLD", add("scripts/gates/x.py"))
    case("le contrat que la porte rejoue", "R11", "HOLD", add("tools/test_docs-index-contract.py"))
    case("web.config imbriqué", "R11", "HOLD", add("site/app/web.config"))
    # Case: the repository tracks `Web.config` AND `web.config`; on Windows they are one file.
    case("Web.config, majuscule (forme réelle du dépôt)", "R11", "HOLD", add("DNNPlatform/Install/Web.config"))
    case("workflow, autre casse", "R11", "HOLD", add(".GitHub/Workflows/x.yml"))
    case("référence imprimée, autre casse", "R11", "BLOCK", add("cards/Fallacies/archive/ref.txt"))
    case("fichier d'environnement, autre casse", "R11", "BLOCK", add("site/.ENV"))
    case("dossier de clés, autre casse", "R11", "BLOCK", add("." + "KEYS" + "/a.txt"))
    case("acquittement à la mauvaise casse : ne lève pas", "R11", "HOLD", add("DNNPlatform/Install/Web.config"),
         {"ack_paths": ["**/web.config"]})
    case("le dossier de référence lui-même (lien, sous-module)", "R11", "BLOCK", add("Cards/Fallacies/Archive"))
    case(".envrc", "R11", "BLOCK", add("deploy/.envrc"), {"ack_paths": ["**"]})
    case("fichier d'environnement à tiret", "R11", "BLOCK", add(".env-prod"))
    case("modèle d'environnement (.env.example)", "R11", "HOLD", add(".env.example"))
    control("modèle d'environnement acquitté", add("site/.env.example"), {"ack_paths": ["site/.env.example"]},
            "R11", "INFO")
    control("référence imprimée acquittée", add("Cards/Fallacies/Archive/ref.txt"),
            {"ack_paths": ["Cards/*/Archive/**"]}, "R11", "INFO")
    control("workflow acquitté", add(".github/workflows/x.yml"), {"ack_paths": [".github/workflows/**"]},
            "R11", "INFO")
    control("chemins voisins non protégés",
            lambda s: (add("Cards/Fallacies/ArchiveNotes/x.txt")(s), add("docs/AGENTS.md")(s),
                       add("docs/environment.md")(s), add("docs/.environment.md")(s),
                       add("docs/web.config.md")(s)), None, "R11", "OK")

    # --- R12
    def taxonomy(others):
        def mutate(s):
            _fx_add_file(s, TAXONOMY_CSV, ["a,b"])
            s["csv_taxonomy_other_prs"] = others
        return mutate
    case("autre PR ouverte sur le CSV de taxonomie", "R12", "BLOCK", taxonomy([{"number": 99, "title": "t"}]))
    control("CSV de taxonomie, seule PR ouverte", taxonomy([]), None, "R12", "INFO")
    control("autre CSV sous Cards/", add("Cards/Rules/x.csv"), None, "R12", "INFO")

    # --- R13 : la lecture de la sortie du contrat (unitaire, sans git)
    OK_OUT = "Ran 2 tests in 0.12s\n\nOK\n"
    ASSERT = ("FAIL: test_01 (__main__.DocsIndexContract)\n---\n"
              "AssertionError: Lists differ: ['non cité : docs/quality/x.md'] != []\n")
    check("sortie du contrat : 2 tests, OK -> vert", _contract_verdict(0, OK_OUT)["status"] == "ok")
    check("sortie du contrat : 1 seul test exécuté -> AVEUGLE (un bilan partiel n'est pas un vert)",
          _contract_verdict(0, OK_OUT.replace("Ran 2 tests", "Ran 1 test"))["status"] == "blind")
    parsed = _contract_verdict(1, "Ran 2 tests in 0.1s\n\nFAILED (failures=1)\n" + ASSERT)
    check("sortie du contrat : AssertionError -> rouge, message du contrat repris mot pour mot",
          parsed["status"] == "red" and "non cité : docs/quality/x.md" in parsed["defects"][0])
    check("sortie du contrat : ERROR (traceback) -> AVEUGLE, jamais un défaut",
          _contract_verdict(1, "Ran 2 tests in 0.1s\n\nFAILED (errors=1)\n")["status"] == "blind")
    check("sortie du contrat : rouge sans AssertionError lisible -> AVEUGLE",
          _contract_verdict(1, "Ran 2 tests in 0.1s\n\nFAILED (failures=1)\n")["status"] == "blind")
    check("sortie du contrat : rc=0 sans bilan -> AVEUGLE", _contract_verdict(0, "OK\n")["status"] == "blind")
    check("sortie du contrat : sortie vide -> AVEUGLE", _contract_verdict(1, "")["status"] == "blind")
    check("sortie du contrat : FAILED imprimé alors que rc=0 -> AVEUGLE",
          _contract_verdict(0, "Ran 2 tests in 0.1s\n\nFAILED (failures=1)\n" + ASSERT)["status"]
          == "blind")
    check("sortie du contrat : un AssertionError à côté d'un ERROR -> AVEUGLE (lecture incomplète)",
          _contract_verdict(1, "Ran 2 tests in 0.1s\n\nFAILED (failures=1, errors=1)\n" + ASSERT)["status"]
          == "blind")
    check("sortie du contrat : deux bilans dans la sortie -> AVEUGLE",
          _contract_verdict(0, OK_OUT + OK_OUT)["status"] == "blind")
    # Forme RÉELLE d'unittest (mesurée 27/11/2026) : le message, une ligne vide, la règle,
    # le bilan. Le plancher du contrat (`assertTrue`) n'a pas de diff -- sa règle suit
    # la ligne vide de près ; un défaut cité ne doit embarquer ni la règle ni le bilan.
    RULE = "-" * 70
    floor = ("FAIL: test_01 (__main__.DocsIndexContract)\n" + RULE + "\n"
             "Traceback (most recent call last):\n"
             "  File \"tools/test_docs-index-contract.py\", line 179, in test_01\n"
             "AssertionError: [] is not true : aucun README.md ne porte la marque "
             "<!-- index-of-record -->\n\n" + RULE + "\n")
    floored = _contract_verdict(1, floor + "Ran 2 tests in 0.231s\n\nFAILED (failures=1)\n")
    check("sortie du contrat : message suivi de la règle d'unittest -> rouge, le défaut s'arrête au message",
          floored["status"] == "red" and floored["defects"]
          == ["[] is not true : aucun README.md ne porte la marque <!-- index-of-record -->"])
    differed = ("FAIL: test_01 (__main__.DocsIndexContract)\n" + RULE + "\n"
                "AssertionError: Lists differ: ['non cité : docs/quality/x.md'] != []\n\n"
                "First list contains 1 additional elements.\nFirst extra element 0:\n"
                "'non cité : docs/quality/x.md'\n\n+ []\n- ['non cité : docs/quality/x.md']\n\n"
                + RULE + "\n")
    got = _contract_verdict(1, differed + "Ran 2 tests in 0.1s\n\nFAILED (failures=1)\n")
    check("sortie du contrat : le diff d'unittest n'entre pas dans le défaut",
          got["status"] == "red"
          and got["defects"] == ["Lists differ: ['non cité : docs/quality/x.md'] != []"])
    # La coupe à la RÈGLE d'unittest : forme DÉFENSIVE (le message suivi de la règle,
    # sans ligne vide entre les deux). Sur les formes réelles la coupe à la ligne vide
    # passe toujours avant — donc, sans ce cas, le mutant qui retire la coupe à la règle
    # survivait (revue ai-01, P24-60). La forme n'est pas mesurée sur une sortie réelle :
    # elle est écrite ici pour que la coupe ne soit pas un code mort.
    check("sortie du contrat : message suivi de la règle d'unittest (sans ligne vide) -> "
          "le défaut s'arrête au message",
          _assertion_message("msg du defaut\n" + "-" * 70 + "\nRan 2 tests") == "msg du defaut")

    # --- R13 : le contrat des index de dossier, rejoué sur l'arbre fusionné
    Q_DEFECT = "non cité : docs/quality/131-reveil-demarrage-a-froid-2026-11-24.md"

    def contract_red(s):
        _fx_add_file(s, "docs/quality/131-reveil-demarrage-a-froid-2026-11-24.md", ["# constat"])
        _fx_contract(s, "red", defects=[Q_DEFECT])

    snap, res = case("contrat rouge sur l'arbre fusionné (rejeu du cas #2372)", "R13", "HOLD", contract_red)
    check("R13 : le défaut nommé par le contrat ET le chemin du contrat sont dans la sortie",
          Q_DEFECT in render(snap, res) and DOCS_CONTRACT in render(snap, res))
    control("contrat vert sur l'arbre fusionné", lambda s: None, None, "R13", "OK")
    check("R13 : vert -> l'arbre fusionné rejoué est nommé",
          _FX_TREE[:12] in render(base, evaluate(base)))

    # Mutants du consommateur, nommés par ce qu'ils font : chacun doit être VU.
    blind("mutant : rejeu absent de l'instantané", lambda s: s.pop("docs_contract"))
    blind("mutant : rejeu aveugle consigné comme un instantané",
          lambda s: _fx_contract(s, "blind", detail="git ls-files a échoué (simulé)"))
    blind("mutant : rouge sans défaut nommé (rien à dire = rien vu)",
          lambda s: _fx_contract(s, "red"))
    blind("mutant : vert portant des défauts (statut et liste se contredisent)",
          lambda s: _fx_contract(s, "ok", defects=[Q_DEFECT]))
    blind("mutant : arbre fusionné non consigné", lambda s: _fx_contract(s, tree=""))

    # Le rejeu lui-même, sur des dépôts jetables : git réel, contrat réel.
    required = _required_indexes(os.path.join(REPO_ROOT, *DOCS_CONTRACT.split("/")))
    check("rejeu : les %d dossiers requis sont lus dans la source du contrat" % len(required),
          len(required) >= 10)

    def _git_lite(cwd, *args):
        return subprocess.run(["git", "-C", cwd] + list(args), capture_output=True, timeout=120)

    # L'ORIGINE du clone doit désigner le dépôt de la porte : c'est là que le rejeu se
    # fait (revue ai-01, P24-60).
    check("origine : une URL https désigne le dépôt",
          _origin_names_repo("https://github.com/ArgumentumGames/Argumentum.git", DEFAULT_REPO))
    check("origine : une URL ssh désigne le dépôt",
          _origin_names_repo("git@github.com:ArgumentumGames/Argumentum.git", DEFAULT_REPO))
    check("origine : un autre dépôt ne désigne pas le dépôt",
          not _origin_names_repo("https://github.com/Autre/Depot.git", DEFAULT_REPO))
    check("origine : une forme inconnue ne vaut pas confirmation",
          not _origin_names_repo("/chemin/local/dossier", DEFAULT_REPO))
    real_origin = _git_lite(REPO_ROOT, "remote", "get-url", "origin").stdout.decode().strip()
    check("origine : le clone du dépôt nomme bien le dépôt de la porte (%s)" % real_origin,
          _origin_names_repo(real_origin, DEFAULT_REPO))

    def _put(root, rel, text):
        full = os.path.join(root, *rel.split("/"))
        if not os.path.isdir(os.path.dirname(full)):
            os.makedirs(os.path.dirname(full))
        with io.open(full, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def _replay_base():
        """Base verte : contrats + les index requis marqués. `root` est un clone dont
        l'origin est un dépôt nu sur disque ; sa base est sous refs/remotes/origin/master
        -- ce qu'un `git fetch` laisse derrière lui. Le gate rafraîchit cette base avant
        de la lire : un dépôt sans origin ne le laisserait pas faire."""
        root = tempfile.mkdtemp(prefix="gate-replay-")
        origin = tempfile.mkdtemp(prefix="gate-replay-origin-")
        _git_lite(origin, "init", "-q", "--bare")
        _git_lite(root, "init", "-q")
        _git_lite(root, "checkout", "-q", "-b", "master")
        _git_lite(root, "config", "user.email", "selftest@example.invalid")
        _git_lite(root, "config", "user.name", "selftest")
        for rel in (DOCS_CONTRACT, "tools/test_agent-docs-contract.py"):
            with io.open(os.path.join(REPO_ROOT, *rel.split("/")), encoding="utf-8") as fh:
                _put(root, rel, fh.read())
        for folder in required:
            _put(root, folder + "/README.md", "# %s\n\n%s\n" % (folder, DOCS_INDEX_MARKER))
        # Un index PARENT (« docs », ajouté à REQUIRED_INDEXES par #2515) doit citer chacun de
        # ses sous-index, sinon la base du rejeu est rouge et toutes ses têtes le sont aussi.
        # La forme est dérivée de `required`, jamais recopiée à la main.
        for parent in [f for f in required if "/" not in f]:
            subs = [f for f in required if f.startswith(parent + "/")]
            rows = "".join("| [%s](%s/) | `current` |\n" % (f.split("/")[-1], f.split("/")[-1])
                           for f in subs)
            _put(root, parent + "/README.md",
                 "# %s\n\n%s\n\n| Dossier | Statut |\n|---|---|\n%s"
                 % (parent, DOCS_INDEX_MARKER, rows))
        # docs/taxonomy tient un sous-dossier par un lien de dossier : forme licite du
        # contrat, dont le cas « base locale périmée » a besoin.
        _put(root, "docs/taxonomy/README.md",
             "# docs/taxonomy\n\n%s\n\n| [sub](sub/) | `current` |\n" % DOCS_INDEX_MARKER)
        _put(root, "docs/taxonomy/sub/x.md", "# X\n")
        _git_lite(root, "add", "-A")
        _git_lite(root, "commit", "-q", "-m", "base")
        base_sha = _git_lite(root, "rev-parse", "HEAD").stdout.decode().strip()
        _git_lite(root, "remote", "add", "origin", origin)
        _git_lite(root, "push", "-q", "origin", "master")
        _git_lite(root, "fetch", "-q", "--no-tags", "origin")
        return root, origin, base_sha

    def _head_commit(root, base_sha, write, drop_contract=False):
        """Une tête de PR par-dessus la base verte ; rend son sha. Une base, quatre têtes :
        `git init` + commits + origin nu coûtent plusieurs secondes sur Windows, inutile
        de payer cela par cas."""
        _git_lite(root, "checkout", "-q", "--force", base_sha)
        _git_lite(root, "clean", "-fdq")
        write(root)
        if drop_contract:
            _git_lite(root, "rm", "-q", "--", DOCS_CONTRACT)
        _git_lite(root, "add", "-A")
        _git_lite(root, "commit", "-q", "-m", "head")
        return _git_lite(root, "rev-parse", "HEAD").stdout.decode().strip()

    def _sha(repo, ref):
        return _git_lite(repo, "rev-parse", "--verify", "--quiet", ref).stdout.decode().strip()

    NEW = "docs/quality/131-reveil-demarrage-a-froid-2026-11-24.md"

    def _uncited_tree(root):
        _put(root, NEW, "# constat\n")

    def _cited_tree(root):
        _uncited_tree(root)
        _put(root, "docs/quality/README.md",
             "# docs/quality\n\n%s\n\n| [131](131-reveil-demarrage-a-froid-2026-11-24.md) | `current` |\n"
             % DOCS_INDEX_MARKER)

    root, origin, base_sha = _replay_base()
    try:
        check("rejeu : la base du clone est sous refs/remotes/origin/master (état posé par un fetch)",
              _sha(root, "refs/remotes/origin/master") == base_sha
              and _sha(origin, "refs/heads/master") == base_sha)
        heads = {name: _head_commit(root, base_sha, write, drop)
                 for name, write, drop in (("rouge", _uncited_tree, False),
                                           ("vert", _cited_tree, False),
                                           ("aveugle", lambda r: None, True))}
        # (cas, base, tête, statut attendu, cause attendue dans `detail` -- un aveugle nomme
        # sa cause : sans cela, muter une garde redondante en un autre aveugle se verrait à peine)
        for label, base_ref, head_sha, want, cause in (
                ("tête non citée -> contrat ROUGE", "master", heads["rouge"], "red", ""),
                ("tête citée -> contrat VERT", "master", heads["vert"], "ok", ""),
                ("contrat retiré de la tête -> AVEUGLE", "master", heads["aveugle"], "blind",
                 "contrat absent de l'arbre fusionné"),
                ("base absente d'origin -> AVEUGLE", "absente", heads["rouge"], "blind",
                 "fetch origin en échec"),
                ("tête absente du dépôt local -> AVEUGLE", "master", "0" * 40, "blind",
                 "tête 000000000000 absente du dépôt local")):
            got = _docs_replay(4242, base_ref, head_sha, root=root)
            check("rejeu : %s (statut %s%s)" % (label, got["status"],
                                                ", cause : %s" % got["detail"] if cause else ""),
                  got["status"] == want and cause in got["detail"])
            if want == "red":
                check("rejeu : le contrat nomme le fichier non cité, mot pour mot",
                      any(Q_DEFECT in defect for defect in got["defects"]))
                check("rejeu : l'arbre fusionné (40 hex) est consigné", len(got.get("tree") or "") == 40)
                # ENCODAGE DU FILS (contre-revue web2 du 29/12, R-b). Posé : le poste dit
                # cp1252 à tout processus qui l'hérite. Sans l'encodage que le rejeu pose au
                # fils, « non cité » revenait « non cit\ufffd » et ce contrôle était rouge sur
                # un arbre sain (mesuré : 424/426 sous `PYTHONIOENCODING=cp1252`).
                _saved = os.environ.get("PYTHONIOENCODING")
                os.environ["PYTHONIOENCODING"] = "cp1252"
                try:
                    got_cp1252 = _docs_replay(4242, base_ref, head_sha, root=root)
                finally:
                    if _saved is None:
                        os.environ.pop("PYTHONIOENCODING", None)
                    else:
                        os.environ["PYTHONIOENCODING"] = _saved
                check("rejeu : le verdict du contrat ne dépend pas de la page de code du poste "
                      "(fils qui hériterait de cp1252 : « non cité » lu mot pour mot)",
                      got_cp1252["status"] == "red"
                      and any(Q_DEFECT in defect for defect in got_cp1252["defects"]))

        # Base locale PÉRIMÉE. origin/master bouge : un index est créé au-dessus d'un
        # dossier déjà suivi (la forme #2252/#2263). La tête, branchée sur l'ancienne
        # base, ajoute un fichier sous ce dossier : couvert par le lien de dossier de
        # l'ancienne base (vert), dû au nouvel index après le squash (rouge). Mesuré
        # 27/11/2026 : sans rafraîchir la base, le rejeu disait VERT.
        _git_lite(root, "checkout", "-q", "--force", base_sha)
        _put(root, "docs/taxonomy/sub/README.md",
             "# Sub\n\n%s\n\n- [x](x.md) — `current`\n" % DOCS_INDEX_MARKER)
        _git_lite(root, "add", "-A")
        _git_lite(root, "commit", "-q", "-m", "origin a bougé")
        moved = _sha(root, "HEAD")
        _git_lite(root, "push", "-q", "origin", moved + ":refs/heads/master")
        stale_head = _head_commit(root, base_sha, lambda r: _put(r, "docs/taxonomy/sub/new.md", "# N\n"))
        _git_lite(root, "update-ref", "refs/remotes/origin/master", base_sha)
        check("rejeu : état posé -- origin/master a bougé, le clone ne le sait pas",
              _sha(origin, "refs/heads/master") == moved and moved != base_sha
              and _sha(root, "refs/remotes/origin/master") == base_sha)
        got = _docs_replay(4242, "master", stale_head, root=root)
        check("rejeu : base locale périmée -> ROUGE, le verdict du squash et non celui du clone",
              got["status"] == "red"
              and any("non cité : docs/taxonomy/sub/new.md" in defect for defect in got["defects"]))
        check("rejeu : la base rafraîchie, la référence de suivi du clone a suivi",
              _sha(root, "refs/remotes/origin/master") == moved)

        # FUITE DE MÉNAGE : un retrait de worktree en échec (sous Windows, un verrou de
        # fichier suffit) laissait un checkout complet ET son enregistrement sous
        # `.git/worktrees/`, sans que rien ne les nomme (revue ai-01, P24-60). Le verdict
        # reste le sien — le contrat a bien été rejoué — mais la fuite est nommée et
        # reprise dans la ligne R13.
        def _git_no_remove(cwd, *args):
            if args[:2] == ("worktree", "remove"):
                return subprocess.CompletedProcess(list(args), 1, b"",
                                                   b"fatal: worktree contains modified or untracked files")
            return _git_lite(cwd, *args)

        got = _docs_replay(4242, "master", heads["vert"], root=root, runner=_git_no_remove)
        leak = got.get("leak") or ""
        check("rejeu : un retrait de worktree en échec -> le verdict reste le sien, la fuite est nommée "
              "(chemin + commande de retrait)",
              got["status"] == "ok" and "NON RETIRE" in leak and "git worktree remove" in leak)
        snap = copy.deepcopy(base)
        snap["docs_contract"] = dict(snap["docs_contract"], leak=leak)
        check("R13 : la fuite de worktree est nommée dans la ligne R13",
              bool(leak) and leak in render(snap, evaluate(snap)))
        # Ménage : le worktree laissé et son enregistrement doivent disparaître avant
        # le relevé final des worktrees.
        leaked = leak.split("NON RETIRE : ", 1)[-1].split(" -- ")[0] if leak else ""
        if leaked:
            _git_lite(root, "worktree", "remove", "--force", leaked)
            _rm_tree(leaked)

        # CONFLIT de fusion : l'arbre fusionné n'est pas calculable -> AVEUGLE, jamais un
        # verdict. Aucun cas ne tenait cette promesse (revue ai-01, P24-60) : le seul
        # cas « conflit » de la suite est celui de R3 (`mergeable_state=dirty`), qui ne
        # passe pas par R13. Sous le mutant « if False and merged.returncode », le rejeu
        # poursuivrait sur l'arbre en marqueurs de conflit et rendrait un VERT.
        _git_lite(root, "checkout", "-q", "--force", moved)
        _put(root, "docs/taxonomy/sub/x.md", "# X version PR\n")
        _git_lite(root, "add", "-A")
        _git_lite(root, "commit", "-q", "-m", "pr")
        conflict_head = _sha(root, "HEAD")
        _git_lite(root, "checkout", "-q", "--force", moved)
        _put(root, "docs/taxonomy/sub/x.md", "# X version origin\n")
        _git_lite(root, "add", "-A")
        _git_lite(root, "commit", "-q", "-m", "origin")
        conflict_base = _sha(root, "HEAD")
        _git_lite(root, "push", "-q", "origin", conflict_base + ":refs/heads/master")
        got = _docs_replay(4242, "master", conflict_head, root=root)
        check("rejeu : conflit de fusion -> AVEUGLE (cause : arbre fusionné non calculable), "
              "jamais un verdict",
              got["status"] == "blind" and "arbre fusionné non calculable" in got["detail"])

        # L'ORIGINE local doit être celui du dépôt de la PR : le rejeu se fait dans le
        # clone local, donc un clone d'un autre dépôt rejouerait le contrat sur le mauvais
        # arbre (revue ai-01, P24-60).
        got = _docs_replay(4242, "master", conflict_head, root=root, repo="Autre/Depot")
        check("rejeu : un origin local qui ne désigne pas le dépôt de la PR -> AVEUGLE",
              got["status"] == "blind" and "ne designe pas le depot" in got["detail"])

        # origin injoignable : la base n'est pas lue, donc pas de verdict.
        good_url = _git_lite(root, "remote", "get-url", "origin").stdout.decode().strip()
        _git_lite(root, "remote", "set-url", "origin", os.path.join(root, "no-such-origin"))
        got = _docs_replay(4242, "master", heads["rouge"], root=root)
        check("rejeu : origin injoignable -> AVEUGLE (cause : fetch origin en échec), la tête ne suffit pas",
              got["status"] == "blind" and "fetch origin en échec" in got["detail"])
        _git_lite(root, "remote", "set-url", "origin", good_url)

        listed = _git_lite(root, "worktree", "list").stdout.decode().strip().splitlines()
        check("rejeu : aucun worktree de rejeu laissé dans le dépôt (%d worktree(s))" % len(listed),
              len(listed) == 1)
    finally:
        gone = _rm_tree(root)
        gone_origin = _rm_tree(origin)
    check("rejeu : aucun dépôt jetable laissé derrière (clone %s, origin %s)"
          % ("retiré" if gone else "RESTANT", "retiré" if gone_origin else "RESTANT"),
          gone and gone_origin)
    got = _docs_replay(4242, "master", _FX_HEAD, root=os.path.join(tempfile.gettempdir(),
                                                                  "gate-replay-absent"))
    check("rejeu : un répertoire qui n'est pas un dépôt -> AVEUGLE (cause : dépôt local absent)",
          got["status"] == "blind" and "dépôt local absent ou illisible" in got["detail"])
    repo_no_origin = tempfile.mkdtemp(prefix="gate-replay-noorigin-")
    try:
        _git_lite(repo_no_origin, "init", "-q")
        got = _docs_replay(4242, "master", _FX_HEAD, root=repo_no_origin)
        check("rejeu : un dépôt sans origin -> AVEUGLE (cause : fetch origin en échec)",
              got["status"] == "blind" and "fetch origin en échec" in got["detail"])
    finally:
        gone = _rm_tree(repo_no_origin)
    check("rejeu : dépôt sans origin retiré", gone)

    # --- Le recoupement par git, sur un dépôt jetable : git réel, comptes réels.
    # La tête de PR est faite dans un AUTRE clone et publiée sous refs/pull/7/head :
    # le clone de la porte ne la connaît pas, il doit la chercher (le chemin réel).
    num_root = num_origin = num_other = None
    try:
        num_root = tempfile.mkdtemp(prefix="gate-numstat-")
        num_origin = tempfile.mkdtemp(prefix="gate-numstat-origin-")
        _git_lite(num_origin, "init", "-q", "--bare")
        _git_lite(num_root, "clone", "-q", num_origin, num_root)
        _git_lite(num_root, "checkout", "-q", "-b", "master")
        _git_lite(num_root, "config", "user.email", "selftest@example.invalid")
        _git_lite(num_root, "config", "user.name", "selftest")
        _put(num_root, "docs/keep.md", "# base\n")
        _put(num_root, "docs/old.md", "".join("ligne %d\n" % i for i in range(40)))
        _git_lite(num_root, "add", "-A")
        _git_lite(num_root, "commit", "-q", "-m", "base")
        _git_lite(num_root, "push", "-q", "origin", "master")
        num_other = tempfile.mkdtemp(prefix="gate-numstat-other-")
        _git_lite(num_other, "clone", "-q", num_origin, num_other)
        _git_lite(num_other, "checkout", "-q", "master")
        _git_lite(num_other, "config", "user.email", "selftest@example.invalid")
        _git_lite(num_other, "config", "user.name", "selftest")
        _put(num_other, "docs/keep.md", "# base\n+un\n+deux\n+trois\n")
        _git_lite(num_other, "mv", "docs/old.md", "docs/new.md")
        _put(num_other, "docs/new.md", "".join("ligne %d\n" % i for i in range(39)) + "changée\n")
        with io.open(os.path.join(num_other, "docs", "img.bin"), "wb") as handle:
            handle.write(bytes(range(256)) * 4)
        _git_lite(num_other, "add", "-A")
        _git_lite(num_other, "commit", "-q", "-m", "head")
        num_head = _sha(num_other, "HEAD")
        _git_lite(num_other, "push", "-q", "origin", num_head + ":refs/pull/7/head")
        got = _numstat(7, "master", num_head, root=num_root)
        check("recoupement : tête absente du clone, fetch de refs/pull/7/head, comptes justes",
              got["status"] == "ok" and got["counts"] == {"docs/keep.md": 3, "docs/new.md": 1},
              )
        check("recoupement : le binaire n'a pas de compte (pas de référence inventée)",
              "docs/img.bin" not in got.get("counts", {}))
        got = _numstat(7, "master", "0" * 40, root=num_root)
        check("recoupement : une tête introuvable -> AVEUGLE, la cause est dite",
              got["status"] == "blind" and "absente du dépôt local" in got["detail"])
        got = _numstat(7, "branche-inexistante", num_head, root=num_root)
        check("recoupement : une base introuvable -> AVEUGLE, la cause est dite",
              got["status"] == "blind" and "fetch origin en échec" in got["detail"])
        nowhere = tempfile.mkdtemp(prefix="gate-numstat-nowhere-")
        try:
            got = _numstat(7, "master", num_head, root=nowhere)
            check("recoupement : un répertoire qui n'est pas un dépôt -> AVEUGLE",
                  got["status"] == "blind" and "dépôt local absent" in got["detail"])
        finally:
            _rm_tree(nowhere)
        got = _numstat(7, "master", num_head, root=num_root, repo=DEFAULT_REPO)
        check("recoupement : un clone dont l'origin ne désigne pas le dépôt -> AVEUGLE",
              got["status"] == "blind" and "ne designe pas le depot" in got["detail"])
    finally:
        for path in (num_root, num_origin, num_other):
            if path:
                _rm_tree(path)
    check("recoupement : les dépôts jetables sont retirés",
          not any(os.path.exists(p) for p in (num_root, num_origin, num_other) if p))

    # Le collecteur, de bout en bout, avec le rejeu injecté. Le cas aveugle exige la
    # CAUSE dans la sortie : c'est la garde de `collect` qui parle, pas le repli de
    # `_validate` (les deux rendraient code 1 -- muter l'une doit se voir).
    red = copy.deepcopy(base)
    contract_red(red)
    rc, text = run_main(["4242"], _fx_runner(red))
    check("collecte : contrat rouge -> HOLD, code 3", rc == 3 and "R13  HOLD" in text
          and Q_DEFECT in text)
    rc, text = run_main(["4242"], _fx_runner(base, replay=_fx_replay(
        {"status": "blind", "tree": "", "defects": [], "detail": "git ls-files a échoué (simulé)"})))
    check("collecte : rejeu aveugle -> code 1, aucun verdict, la cause dite par la collecte",
          rc == 1 and "AVEUGLE" in text and "VERDICT" not in text
          and "non rejoué -- git ls-files a échoué (simulé)" in text)

    # --- P24-64 : la porte voit les piles
    def stack(s):
        s["stacked_prs"].append({"number": 4243, "title": "feat(y): pile au-dessus",
                                 "base_ref": "feat/x", "head_ref": "feat/y"})
        return s

    stack_snap, stack_res = case("pile ouverte sur la branche de tête", "R14", "HOLD", stack)
    control("aucune pile ouverte", nop, None, "R14", "OK")
    stack_text = render(stack_snap, stack_res)
    check("R14 : la sortie HOLD d'une pile donne la commande SANS suppression de branche",
          "gh pr merge" in stack_text and "--delete-branch" not in stack_text)
    check("R14 : la commande de merge perd la suppression de branche quand une pile est ouverte",
          "--delete-branch" not in merge_command(stack_snap))
    check("R14 : sans pile, la commande de merge supprime la branche",
          "--delete-branch" in merge_command(base))
    # La pile doit etre vue par la COLLECTE, pas seulement par la regle pure :
    # le lecteur des PR ouvertes sert la pile, la porte s'en apercoit.
    piled = copy.deepcopy(base)
    piled["open_prs"] = [{"number": 4243, "title": "feat(y): pile", "user": {"login": "owner"},
                          "base": {"ref": "feat/x", "repo": {"full_name": DEFAULT_REPO}},
                          "head": {"ref": "feat/y"}}]
    rc, text = run_main(["4242"], _fx_runner(piled))
    check("collecte : une PR ouverte sur la branche de tête -> HOLD, code 3, la pile est nommée",
          rc == 3 and "R14  HOLD" in text and "#4243" in text)
    # Controle inverse : une PR ouverte sur une AUTRE branche n'est pas une pile.
    other = copy.deepcopy(base)
    other["open_prs"] = [{"number": 4244, "title": "feat(z): autre branche",
                          "user": {"login": "owner"},
                          "base": {"ref": "feat/autre", "repo": {"full_name": DEFAULT_REPO}},
                          "head": {"ref": "feat/z"}}]
    rc, text = run_main(["4242"], _fx_runner(other))
    check("collecte : une PR ouverte sur une autre branche -> PASS, pas de pile",
          rc == 0 and "R14  OK" in text)
    # Une pile dont la branche de base vit dans un AUTRE depot : la supprimer ici
    # ne la touche pas.
    fork = copy.deepcopy(base)
    fork["open_prs"] = [{"number": 4245, "title": "feat(w): pile dans un fork",
                         "user": {"login": "owner"},
                         "base": {"ref": "feat/x", "repo": {"full_name": "Autre/Depot"}},
                         "head": {"ref": "feat/w"}}]
    rc, text = run_main(["4242"], _fx_runner(fork))
    check("collecte : une pile basée dans un autre dépôt -> PASS, la branche d'ici ne la touche pas",
          rc == 0 and "R14  OK" in text)
    blind("instantané sans la lecture des piles", lambda s: s.pop("stacked_prs"))

    # --- R15 : l'heure de lecture déclarée par le merger (P24-177)
    _READ_AT = "2026-01-01T20:00:00Z"

    def inline_after(s):
        s["inline_comments"].append({"id": 1, "path": "tools/sample.py",
                                     "created_at": "2026-01-01T21:00:00Z", "body": "A revoir.",
                                     "user": {"login": "owner", "type": "User"}})
        s["pr"]["review_comments"] = len(s["inline_comments"])

    case("commentaire postérieur à la lecture, sans signature", "R15", "HOLD",
         lambda s: _fx_comment(s, "Relu, RAS.", "2026-01-01T21:00:00Z"), {"read_at": _READ_AT})
    case("commentaire postérieur signé d'une AUTRE lane", "R15", "HOLD",
         lambda s: _fx_comment(s, "Relu, RAS.\n\n*web2*", "2026-01-01T21:00:00Z"), {"read_at": _READ_AT})
    case("revue postérieure à la lecture, non signée du merger", "R15", "HOLD",
         lambda s: s["reviews"].append(_fx_review("COMMENTED", "2026-01-01T21:00:00Z", "Relu.", login="autre")),
         {"read_at": _READ_AT})
    case("commentaire inline postérieur à la lecture", "R15", "HOLD", inline_after, {"read_at": _READ_AT})
    _undated_snap, _undated_res = case("commentaire à date illisible, non signé", "R15", "HOLD",
                                       lambda s: _fx_comment(s, "Relu, RAS.", None), {"read_at": _READ_AT})
    check("R15 : le HOLD d'une date illisible nomme le remède qui le lève, et pas un autre",
          any("NE LÈVE PAS" in " ".join(str(r[1]) for r in f["reasons"])
              and "date est lisible" in " ".join(str(r[1]) for r in f["reasons"])
              for f in _undated_res["findings"] if f["rule"] == "R15"))
    control("commentaire à date illisible signé de la lane du merger",
            lambda s: _fx_comment(s, "Relu, RAS.\n\n*ai-01*", None),
            {"read_at": _READ_AT}, "R15", "OK")
    control("commentaire antérieur à la lecture", lambda s: _fx_comment(s, "Relu, RAS.\n\n*web2*", _FX_BEFORE),
            {"read_at": _READ_AT}, "R15", "OK")
    control("commentaire postérieur signé de la lane du merger",
            lambda s: _fx_comment(s, "Relu, RAS.\n\n*ai-01*", "2026-01-01T21:00:00Z"),
            {"read_at": _READ_AT}, "R15", "OK")
    control("revue de base antérieure à la lecture", nop, {"read_at": _READ_AT}, "R15", "OK")
    control("aucune heure de lecture : la règle est inactive et le dit", nop, None, "R15", "INFO")
    control("heure de lecture postérieure à tout", nop, {"read_at": "2026-01-02T00:00:00Z"}, "R15", "OK")

    # --- blind snapshots: never a verdict
    blind("instantané sans liste de fichiers", lambda s: s.pop("files"))
    blind("fichiers lus != annoncés", lambda s: s["pr"].update(changed_files=7))
    blind("commentaires lus != annoncés", lambda s: s["pr"].update(comments=3))
    blind("commit de tête d'un autre SHA", lambda s: s["head_commit"].update(sha="0" * 40))
    blind("contextes requis vides", lambda s: s["required_contexts"].update(contexts=[]))
    blind("schéma inconnu", lambda s: s.update(schema=99))
    blind("CSV de taxonomie touché, autres PR non lues", taxonomy(None))

    # --- collector, through a fake gh
    rc, text = run_main(["4242"], _fx_runner(base))
    check("collecte factice -> PASS, code 0", rc == 0 and "VERDICT : PASS" in text
          and ("--match-head-commit " + _FX_HEAD) in text)
    # Le recoupement, de bout en bout : il tourne quand il peut changer le verdict, et
    # pas sinon.
    cut = copy.deepcopy(base)
    _fx_truncate(cut)
    fake = _fx_runner(cut)
    rc, text = run_main(["4242"], fake)
    check("collecte : API tronquée, recoupement indisponible -> HOLD, code 3, il a tourné",
          rc == 3 and "R10  HOLD" in text and fake.numstat.seen["calls"] == 1)
    fake = _fx_runner(cut, numstat=_fx_numstat({"docs/big.md": 3}))
    rc, text = run_main(["4242"], fake)
    check("collecte : API tronquée, recoupée par git -> PASS, code 0, la contradiction est dite",
          rc == 0 and "VERDICT : PASS" in text and "annonce de l'API contredite par git" in text)
    # P24-64 : la garde de M6, de bout en bout. Le diff unifié est refuse (le
    # repli) ET un fichier est annonce 0 sans patch : le recoupement ne peut
    # tourner que si le second declencheur le voit. Sous M6 (declencheur retire),
    # le recoupement ne tourne pas, le fichier passe en INFO et le verdict
    # devient PASS : ce cas rougit.
    fb = copy.deepcopy(base)
    _fx_fallback(fb)
    fake = _fx_runner(fb, fail="diff", numstat=_fx_numstat({"docs/big.md": 3}))
    rc, text = run_main(["4242"], fake)
    check("collecte : repli + fichier annoncé 0 sans patch que git dit porteur de 3 lignes "
          "-> HOLD, code 3, le recoupement a tourné",
          rc == 3 and "R10  HOLD" in text and fake.numstat.seen["calls"] == 1
          and "3 lignes ajoutées selon git" in text)
    fake = _fx_runner(base)
    rc, text = run_main(["4242"], fake)
    check("collecte : sans écart, le recoupement ne tourne pas",
          rc == 0 and fake.numstat.seen["calls"] == 0)
    fake = _fx_runner(base)
    replay = json.loads(json.dumps(collect(4242, DEFAULT_REPO, runner=fake, sleep=lambda _s: None,
                                           replay=fake.replay, numstat=fake.numstat)))
    check("instantané sérialisable, même verdict rejoué", evaluate(replay)["verdict"] == "PASS")
    for needle in ("pulls/4242", "issues/4242/comments", "/reviews", "pulls/4242/comments", "/files",
                   "pulls/4242/commits", "check-runs", "/status", "commits/" + _FX_HEAD, "graphql"):
        rc, text = run_main(["4242"], _fx_runner(base, fail=needle))
        check("échec API simulé (%s) -> code 1, aucun verdict" % needle.replace(_FX_HEAD, "<tête>"),
              rc == 1 and "AVEUGLE" in text and "VERDICT" not in text and "gh pr merge" not in text)
    rc, text = run_main(["4242"], _fx_runner(base, short_files=True))
    check("pagination incomplète (fichiers) -> code 1", rc == 1 and "VERDICT" not in text)
    # An endpoint that ANSWERS (exit 0, well-formed) but serves less than it announces.
    # No count in the PR object backs these three up: the collector guard is the only one.
    for what in ("check-runs", "threads", "statuses"):
        rc, text = run_main(["4242"], _fx_runner(base, tamper=what))
        check("lecture partielle annoncée par le serveur (%s) -> code 1, aucun verdict" % what,
              rc == 1 and "AVEUGLE" in text and "VERDICT" not in text and "gh pr merge" not in text)
    rc, text = run_main(["4242"], _fx_runner(base, tamper="graphql-errors"))
    check("GraphQL : enveloppe d'erreurs à côté de données complètes -> code 1",
          rc == 1 and "AVEUGLE" in text and "VERDICT" not in text)
    many = copy.deepcopy(base)
    many["pr"]["commits"] = MAX_LISTED_COMMITS + 1
    rc, text = run_main(["4242"], _fx_runner(many))
    check("plus de commits que l'API n'en liste -> code 1, et la cause est dite",
          rc == 1 and ("n'en liste que %d" % MAX_LISTED_COMMITS) in text)
    lazy = _fx_runner(base, unknown_reads=2)
    rc, text = run_main(["4242"], lazy)
    check("état de fusion calculé à la 3e lecture -> PASS (relance bornée)",
          rc == 0 and lazy.seen["pr_reads"] == 3)
    never = _fx_runner(base, unknown_reads=99)
    rc, text = run_main(["4242"], never)
    check("état de fusion jamais calculé -> HOLD après 3 relances, pas de boucle",
          rc == 3 and never.seen["pr_reads"] == 4 and "R3   HOLD" in text)
    rc, text = run_main(["4242"], _fx_runner(base, fail="rules/branches"))
    check("ruleset illisible -> repli nommé, dit dans la sortie", rc == 0 and "REPLI NOMMÉ" in text)
    rc, text = run_main(["4242"], _fx_runner(base, fail="v3.diff"))
    check("diff refusé, patchs présents -> repli dit dans la sortie", rc == 0 and "REPLI sur les patchs" in text)
    blinded = copy.deepcopy(base)
    blinded["files"][0]["patch"] = None
    rc, text = run_main(["4242"], _fx_runner(blinded, fail="v3.diff"))
    check("diff refusé, fichier sans patch -> HOLD, code 3, aucune commande", rc == 3 and "gh pr merge" not in text)
    with_tax = copy.deepcopy(base)
    taxonomy(None)(with_tax)
    rc, text = run_main(["4242"], _fx_runner(with_tax))
    check("CSV de taxonomie : PR ouvertes lues par la collecte", rc == 0 and "R12  INFO" in text)
    rc, text = run_main(["4242"], _fx_runner(with_tax, fail="state=open"))
    check("lecture des PR ouvertes en échec -> code 1 (la porte ne peut pas voir les piles)", rc == 1)
    rc, text = run_main(["4242", "--json"], _fx_runner(base, fail="/reviews"))
    check("échec en sortie JSON -> code 1, verdict AVEUGLE", rc == 1 and json.loads(text)["verdict"] == "AVEUGLE")
    rc, text = run_main(["--from-snapshot", os.path.join("no-such-dir", "no-such-snapshot.json")], _fx_runner(base))
    check("instantané illisible -> code 1", rc == 1 and "AVEUGLE" in text)
    rc, text = run_main(["4242", "--ack-read", "R4"], _fx_runner(base))
    check("--ack-read hors R5/R10 -> code 1", rc == 1)
    rc, text = run_main(["4242", "--read-at", "hier"], _fx_runner(base))
    check("--read-at illisible -> code 1, aucun verdict", rc == 1 and "AVEUGLE" in text and "VERDICT" not in text)
    check("--read-at illisible : la commande acceptée est donnée",
          "Commande qui produit une valeur acceptée" in text and "--read-at 2026-12-29T14:03:00Z" in text)
    rc, text = run_main(["4242", "--read-at", "2026-01-01T20:00:00"], _fx_runner(base))
    check("--read-at sans fuseau -> code 1, la cause est nommée",
          rc == 1 and "VERDICT" not in text and "--read-at" in text and "erreur interne" not in text)
    # P24-202 : une valeur sans fuseau est l'heure locale du poste ; la commande acceptee est le
    # meme instant en UTC. Chemin independant de celui de la porte : mktime, puis fromtimestamp.
    meme_instant = datetime.fromtimestamp(time.mktime((2026, 1, 1, 20, 0, 0, 0, 0, -1)), timezone.utc)
    attendu = "--read-at %sZ" % meme_instant.strftime("%Y-%m-%dT%H:%M:%S")
    check("--read-at sans fuseau : la commande qui produit une valeur acceptee est le meme instant, en UTC (%s)" % attendu,
          "Commande qui produit une valeur acceptée" in text and attendu in text)
    rc, text = run_main(["4242", "--read-at", "2026-01-01T20:00:00Z"], _fx_runner(base))
    check("--read-at postérieur à la revue de base -> PASS, R15 vu dans la sortie",
          rc == 0 and "R15  OK" in text)
    late = copy.deepcopy(base)
    _fx_comment(late, "Relu, RAS.\n\n*web2*", "2026-01-01T21:00:00Z")
    rc, text = run_main(["4242", "--read-at", "2026-01-01T20:00:00Z"], _fx_runner(late))
    check("--read-at : un commentaire postérieur non signé du merger -> HOLD, code 3, aucune commande",
          rc == 3 and "R15  HOLD" in text and "gh pr merge" not in text)
    rc, text = run_main(["4242", "--ack-closes", "douze"], _fx_runner(base))
    check("--ack-closes non numérique -> code 1, argument nommé", rc == 1 and "--ack-closes attend" in text)
    fd, replay_path = tempfile.mkstemp(suffix=".json", prefix="pr-merge-gate-selftest-")
    os.close(fd)
    try:
        _write_json(replay_path, base)
        rc, text = run_main(["--from-snapshot", replay_path], _fx_runner(base, fail="repos/"))
        check("instantané rejoué sans réseau -> même verdict", rc == 0 and "instantané rejoué" in text)
        rc, text = run_main(["4243", "--from-snapshot", replay_path], _fx_runner(base, fail="repos/"))
        check("instantané d'une AUTRE PR que celle demandée -> code 1", rc == 1 and "#4242" in text)
    finally:
        os.remove(replay_path)
    check("commande de merge : dépôt nommé seulement s'il n'est pas le dépôt par défaut",
          " -R " not in merge_command(base) and " -R other/repo " in merge_command(dict(base, repo="other/repo")))
    blind("tête abrégée dans l'instantané", lambda s: (s["pr"]["head"].update(sha=_FX_HEAD[:7]),
                                                       s["head_commit"].update(sha=_FX_HEAD[:7])))
    check("diff : fichier supprimé, aucune ligne attribuée", _diff_path("/dev/null") is None and _parse_diff(
        "diff --git a/gone.txt b/gone.txt\n--- a/gone.txt\n+++ /dev/null\n@@ -1,1 +0,0 @@\n-gone\n") == {})
    check("limite déclarée dans la sortie : signature de lane déclarative",
          "déclarative" in render(base, evaluate(base)))
    hold_snap, hold_res = case("sortie HOLD", "R7", "HOLD", lambda s: s["pr"].update(body="Objet."))
    check("sortie non PASS : aucune commande de merge", "gh pr merge" not in render(hold_snap, hold_res))
    check("globs", _glob_any("web.config", ["**/web.config"]) and _glob_any("a/b/web.config", ["**/web.config"])
          and not _glob_any("Cards/Fallacies/Archivex/a", ARCHIVE_GLOBS)
          and not _glob_any("x/Cards/Fallacies/Archive/a", ARCHIVE_GLOBS))

    failed = [label for ok, label in results if not ok]
    for ok, label in results:
        out.write("%s  %s\n" % ("ok   " if ok else "ECHEC", label))
    out.write("auto-test : %d/%d\n" % (len(results) - len(failed), len(results)))
    return 0 if not failed and results else 1


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
