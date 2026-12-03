#!/usr/bin/env python3
"""#131 / W2-38 — status of the external links carried by the 16 served mind-map pages.

The 16 integrated mind maps (`fallacies_<lang>.html`, `Virtues_<lang>.html`, 8 languages) carry almost
no `<a href>`: each node is a `<g ... link="https://...">` and a script puts that address on the page's
single `<a id="externalLink">` when the visitor clicks the node. A link checker that reads anchors
sees NOTHING of them. This tool reads the node attributes instead, then the status of each target.

Three steps, each one writing its file before the next reads it — a crash loses nothing already read:

    python tools/131-w238-mindmap-links.py extract --root <served tree> --out <mm-links.json> [--census <census.json>]
    python tools/131-w238-mindmap-links.py read    <mm-links.json> <out.json> [--workers 6] [--sample K] [--pause 60] [--rounds 3]
    python tools/131-w238-mindmap-links.py synth   <readings.json> <mm-links.json> <out.json> [--expected-targets N] [--lists]
    python tools/131-w238-mindmap-links.py --selftest

  extract   offline. Parses the 16 pages of `--root` (read them from the SERVED tree: the question is
            what visitors get, not what the repository holds) and lists every distinct target with the
            languages and node ids that point to it. An attribute holding several addresses is split
            BEFORE canonicalisation and each address keeps the mark `multi_address_node`: such a node is
            a data defect even when both addresses answer. With `--census`, also proves that the bytes
            read on disk are the bytes the site sent over HTTPS.
  read      online, read-only, anonymous GET only: one request per host and per second, `Range: bytes=0-0`,
            at most one byte read, default TLS verification (never disabled), see 131-w238-link-status.py.
            Every reading is written as it comes (every 50 answers, at the end of every block and round):
            a started file is RESUMED, a target that has a reading is not read again. Non-OK targets are
            read again in rounds, never on a sleep per target.
  synth     offline. Aggregates ALL the readings of each target into one verdict (never the last one
            alone), prints the guards and exits 2 when one fails.

A verdict is SETTLED by one 2xx answer, or by two readings agreeing on 404/410 (dead) or on
401/403/429/>=600 (refused or rate-limited). A 5xx is never a dead link: it is a server error to be
read again. `--selftest` runs the decision table without any request.

Exit 0 when the step ran and its guards hold, 2 when a guard fails, 1 on a usage or input error.
Python >= 3.9, std-lib only. Output files hold public URLs only: no credential, no cookie.
"""
import argparse
import contextlib
import datetime
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import re
import sys
import tempfile
import time
import urllib.parse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("link_status", HERE / "131-w238-link-status.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)

LANGS = ("fr", "en", "es", "pt", "ru", "zh", "ar", "fa")
KINDS = ("fallacies", "Virtues")
DECISIVE = ("OK", "MORT", "REFUSE_OU_LIMITE")
ORDER = ("OK", "MORT", "REFUSE_OU_LIMITE", "ERREUR_SERVEUR", "NON_CONCLUANT", "DISCORDANT", "NON_HTTP")
RECALL = re.compile(r"""\slink="([^"]*)""", re.I)
BLOCK = 250

# Read before and after: the reader must still see a wall, a page and a dead page.
CONTROLS = {
    "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000801164": "REFUSE_OU_LIMITE",
    "https://fr.linkedin.com/in/guillaume-piau-502085152": "REFUSE_OU_LIMITE",
    "https://fr.wikipedia.org/wiki/Sophisme": "OK",
    "https://fr.wikipedia.org/wiki/W238_page_qui_n_existe_pas": "MORT",
}
# The LinkedIn wall has answered 999 at times: a mismatch there is reported, not fatal.
MANDATORY_CONTROLS = ("https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000000801164",
                      "https://fr.wikipedia.org/wiki/Sophisme",
                      "https://fr.wikipedia.org/wiki/W238_page_qui_n_existe_pas")


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


class Nodes(HTMLParser):
    """Every element carrying a `link` attribute, with the node attributes that identify it."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.nodes = []
        self.tags = Counter()

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): ("" if v is None else v) for k, v in attrs}
        if "link" in a:
            self.tags[tag.lower()] += 1
            self.nodes.append({"tag": tag.lower(), "link": a["link"].strip(), "pk": a.get("pk", ""),
                               "path": a.get("path", ""), "family": a.get("familyclass", "")})


def host_of(u):
    return urllib.parse.urlsplit(u).hostname or "(sans hôte)"


# ---------------------------------------------------------------- extract (offline)
def split_addresses(link):
    """Split a node's `link` attribute into its addresses, separated by whitespace before a scheme.
    The served pages keep a cell holding two addresses as ONE attribute joined by &#xA; (a newline).
    Read whole by urlsplit, a '#fragment' of the first address swallows the second, and canonical()
    strips that fragment. Measured 02/12: pk 341 (8 languages) was then reduced to its first address.
    Wayback addresses are left whole: their inner address has no whitespace before its scheme."""
    return [part for part in re.split(r"\s+(?=https?://)", link.strip()) if part]


def extract(args):
    root, out = pathlib.Path(args.root), pathlib.Path(args.out)
    census = json.loads(pathlib.Path(args.census).read_text(encoding="utf-8")) if args.census else None
    occurrences, files = [], []
    for kind in KINDS:
        for lang in LANGS:
            name = "%s_%s.html" % (kind, lang)
            p = root / name
            if not p.is_file():
                files.append({"name": name, "missing": True})
                continue
            raw = p.read_bytes()
            text = raw.decode("utf-8", "replace")
            parser = Nodes()
            parser.feed(text)
            parser.close()
            nonempty = [n for n in parser.nodes if n["link"]]
            entry = {"name": name, "bytes_disk": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "lang": lang,
                     "nodes_with_link_attribute": len(parser.nodes), "nodes_with_a_link": len(nonempty),
                     "recall_regex_links": len(RECALL.findall(text)), "tags": dict(parser.tags)}
            if census:
                page = next((x for x in census["pages"] if x["requested"].lower().endswith("/" + name.lower())), None)
                entry["bytes_over_https"] = (page or {}).get("bytes")
            files.append(entry)
            for n in nonempty:
                occurrences.append({"file": name, "kind": kind, "lang": lang, "link": n["link"], "pk": n["pk"],
                                    "path": n["path"], "family": n["family"], "tag": n["tag"]})

    multi = [o for o in occurrences if len(split_addresses(o["link"])) > 1]
    multi_keys = set()
    for o in multi:
        for a in split_addresses(o["link"]):
            multi_keys.add(S.canonical(a) if urllib.parse.urlsplit(a).scheme in ("http", "https") else a)
    by_url = defaultdict(lambda: {"langs": set(), "pks": set(), "kinds": set(), "families": set(), "files": set()})
    for o in occurrences:
        for address in split_addresses(o["link"]):
            key = S.canonical(address) if urllib.parse.urlsplit(address).scheme in ("http", "https") else address
            b = by_url[key]
            b["langs"].add(o["lang"])
            b["pks"].add(o["pk"])
            b["kinds"].add(o["kind"])
            b["families"].add(o["family"])
            b["files"].add(o["file"])
    targets = {k: {"langs": sorted(v["langs"]), "pks": sorted(v["pks"]), "kinds": sorted(v["kinds"]),
                   "families": sorted(v["families"]), "files": sorted(v["files"]),
                   "multi_address_node": k in multi_keys,
                   "http": urllib.parse.urlsplit(k).scheme in ("http", "https")} for k, v in by_url.items()}
    hosts = Counter(host_of(k) for k, t in targets.items() if t["http"])
    guards = {
        "all_16_pages_present": sum(1 for f in files if not f.get("missing")) == 16,
        "parser_sees_what_the_regex_sees": all(f["nodes_with_link_attribute"] == f["recall_regex_links"]
                                               for f in files if not f.get("missing")),
        "https_bytes_equal_disk_bytes": (census is None) or all(
            f.get("bytes_disk") == f.get("bytes_over_https") for f in files if not f.get("missing")),
        "every_target_has_a_language": all(t["langs"] for t in targets.values()),
        "positive_control_known_link_seen": any("fr.wikipedia.org/wiki/Sophisme" in k for k in targets),
        "every_address_of_a_node_is_a_target": all(
            (S.canonical(a) if urllib.parse.urlsplit(a).scheme in ("http", "https") else a) in targets
            for o in occurrences for a in split_addresses(o["link"])),
        "no_collapsed_address_remains": not any(re.search(r"\s+https?://", k) for k in targets),
    }
    summary = {
        "extracted_local": now(), "root_kind": "served tree (read offline)",
        "occurrences": len(occurrences),
        "occurrences_multi_address": len(multi),
        "multi_address_pks": dict(Counter(m["pk"] for m in multi)),
        "targets_on_multi_address_nodes": sum(t["multi_address_node"] for t in targets.values()),
        "occurrences_by_kind": dict(Counter(o["kind"] for o in occurrences)),
        "occurrences_by_lang": dict(Counter(o["lang"] for o in occurrences)),
        "distinct_targets": len(targets),
        "http_targets": sum(t["http"] for t in targets.values()),
        "non_http_targets": dict(Counter(urllib.parse.urlsplit(k).scheme or "(autre)" for k, t in targets.items() if not t["http"])),
        "hosts": len(hosts),
        "by_host": dict(hosts.most_common()),
        "http_scheme_targets": sum(1 for k in targets if urllib.parse.urlsplit(k).scheme == "http"),
        "targets_by_number_of_languages": dict(sorted(Counter(len(t["langs"]) for t in targets.values()).items())),
        "distinct_pks": len({pk for t in targets.values() for pk in t["pks"]}),
        "guards": guards,
    }
    S.dump({"summary": summary, "files": files, "occurrences": occurrences, "targets": targets}, out)
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    for f in files:
        print("  ", f["name"], "| disk", f.get("bytes_disk"), "| https", f.get("bytes_over_https"),
              "| nodes", f.get("nodes_with_link_attribute"), "| regex", f.get("recall_regex_links"), "| tags", f.get("tags"))
    return 0 if all(guards.values()) else 2


# ---------------------------------------------------------------- read (online, read-only)
def read(args):
    mm_path, out = pathlib.Path(args.mm_links), pathlib.Path(args.out)
    log = out.with_suffix(".run.txt")

    def say(*a):
        line = " ".join(str(x) for x in a)
        print(line, flush=True)
        with open(log, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    S.selftest(say)
    mm = json.loads(mm_path.read_text(encoding="utf-8"))
    all_targets = sorted(mm["targets"])
    if args.sample:
        targets = all_targets[::max(1, len(all_targets) // args.sample)][:args.sample]
    else:
        targets = all_targets
    if out.exists():
        state = json.loads(out.read_text(encoding="utf-8"))
        if state.get("targets") != targets:
            say("REFUS: the existing file holds another target list:", len(state.get("targets") or []), "vs", len(targets))
            return 1
    else:
        state = {"targets": targets, "readings": {}, "controls_before": None, "controls_after": None,
                 "https_twin": {}, "runs": []}
    readings = state["readings"]
    state["runs"].append({"started_local": now(), "pid": os.getpid(), "workers": args.workers})
    S.dump(state, out)
    say("START", now(), "| targets", len(targets), "| already read", sum(1 for u in targets if readings.get(u)),
        "| workers", args.workers, "| rounds", args.rounds)

    def read_controls(tag):
        got = {}
        for u, expected in CONTROLS.items():
            _, r = S.check(u)
            got[u] = {"expected": expected, "status": r.get("status"), "verdict": r.get("verdict"),
                      "chain": r.get("chain"), "final": r.get("final"), "error": r.get("error"), "at": now()}
        state[tag] = got
        S.dump(state, out)
        bad = [u for u in got if got[u]["verdict"] != got[u]["expected"]]
        say("CONTROLS", tag, "as expected" if not bad else "MISMATCH: " + "; ".join(
            "%s -> %s (attendu %s)" % (u, got[u]["verdict"], got[u]["expected"]) for u in bad))
        return all(u not in bad for u in MANDATORY_CONTROLS)

    def settled(u):
        return S.synth(u, readings.get(u) or [])[1]

    def verdicts():
        return dict(Counter(S.synth(u, readings.get(u) or [])[0] for u in targets))

    def read_block(block):
        done = 0
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(S.check, u): u for u in block}
            try:
                for f in as_completed(futures):
                    u = futures[f]
                    try:
                        _, r = f.result()
                    except Exception as e:   # a target never kills the reading
                        r = {"status": None, "chain": [], "error": "worker: " + type(e).__name__ + " " + str(e)[:120]}
                    r["at"] = now()
                    readings.setdefault(u, []).append(r)
                    done += 1
                    if done % 50 == 0:
                        S.dump(state, out)
            except KeyboardInterrupt:
                for f in futures:
                    f.cancel()
                S.dump(state, out)
                say("INTERRUPTED:", len(readings), "targets with a reading — file written")
                raise
        S.dump(state, out)

    missing = [u for u in targets if not readings.get(u)]
    for i in range(0, len(missing), BLOCK):
        read_block(missing[i:i + BLOCK])
        say("first reading %d/%d" % (min(i + BLOCK, len(missing)), len(missing)), now(), verdicts())
    ok_before = read_controls("controls_before") if state.get("controls_before") is None else True

    for n in range(1, args.rounds + 1):
        todo = [u for u in targets if not settled(u)]
        if not todo:
            say("round", n, ": nothing left to read")
            break
        if args.pause:
            say("pause", args.pause, "s before round", n)
            time.sleep(args.pause)
        say("round", n, ":", len(todo), "targets to read again", now())
        read_block(todo)
        say("round", n, "done", now(), verdicts())

    # an http:// target that is not OK: does its https:// twin answer? (A move, not a death.)
    for u in [u for u in targets if u.startswith("http://") and S.synth(u, readings.get(u) or [])[0] != "OK"]:
        p = urllib.parse.urlsplit(u)
        alt = urllib.parse.urlunsplit(("https", p.netloc, p.path, p.query, ""))
        _, r = S.check(alt)
        r["at"] = now()
        state["https_twin"][u] = {"https_url": alt, "reading": r}
        S.dump(state, out)
    ok_after = read_controls("controls_after")
    state["tls_refused_by_python"] = sorted(S.TLS_REFUSED)
    state["finished_local"] = now()
    S.dump(state, out)

    guards = {
        "every_target_read": all(readings.get(u) or urllib.parse.urlsplit(u).scheme not in ("http", "https") for u in targets),
        "every_reading_has_a_time": all(r.get("at") for rs in readings.values() for r in rs),
        "controls_before_as_expected": ok_before,
        "controls_after_as_expected": ok_after,
    }
    say("readings per target:", dict(sorted(Counter(len(readings.get(u) or []) for u in targets).items())))
    say("VERDICTS", verdicts())
    say(json.dumps(guards))
    return 0 if all(guards.values()) else 2


# ---------------------------------------------------------------- synth (offline)
def synth(args):
    readings_path, mm_path, out = pathlib.Path(args.readings), pathlib.Path(args.mm_links), pathlib.Path(args.out)
    state = json.loads(readings_path.read_text(encoding="utf-8"))
    mm = json.loads(mm_path.read_text(encoding="utf-8"))
    targets, readings, info = state["targets"], state["readings"], mm["targets"]
    expected = args.expected_targets

    def tail(h):   # last two labels: enough to flag a move to ANOTHER site, not a registrable-domain test
        return ".".join(h.lower().removeprefix("www.").split(".")[-2:])

    rows = []
    for u in targets:
        rs = readings.get(u) or []
        v, st = S.synth(u, rs)
        finals = sorted({str(r.get("final")) for r in rs if r.get("final") and r.get("final") != u})
        rows.append({"url": u, "host": host_of(u), "verdict": v, "settled": st, "n": len(rs),
                     "statuses": [r.get("status") for r in rs],
                     "readers": sorted({str(r.get("reader") or "python") for r in rs}),
                     "finals": finals, "moved_site": sorted({tail(urllib.parse.urlsplit(f).hostname or "")
                                                             for f in finals if tail(urllib.parse.urlsplit(f).hostname or "") != tail(host_of(u))}),
                     "errors": sorted({str(r.get("error") or "")[:90] for r in rs if r.get("status") is None}),
                     **{k: info.get(u, {}).get(k) for k in ("langs", "pks", "kinds", "families", "http", "multi_address_node")}})
    by_verdict = defaultdict(list)
    for r in rows:
        by_verdict[r["verdict"]].append(r)

    def brief(r):
        return {"url": r["url"], "host": r["host"], "statuses": r["statuses"], "finals": r["finals"][:2],
                "errors": r["errors"][:2], "n_langs": len(r["langs"] or []), "langs": r["langs"],
                "pks": (r["pks"] or [])[:8], "kinds": r["kinds"], "readers": r["readers"],
                "multi_address_node": r["multi_address_node"]}

    dead = sorted(by_verdict["MORT"], key=lambda r: (-len(r["langs"] or []), r["url"]))
    refused = sorted(by_verdict["REFUSE_OU_LIMITE"], key=lambda r: (-len(r["langs"] or []), r["url"]))
    by_host = {}
    for h in sorted({r["host"] for r in rows}):
        c = Counter(r["verdict"] for r in rows if r["host"] == h)
        by_host[h] = {"targets": sum(c.values()), **{v: c[v] for v in ORDER if c[v]}}
    dead_by_lang = Counter(len(r["langs"] or []) for r in by_verdict["MORT"])
    moved = [r for r in rows if r["verdict"] == "OK" and r["moved_site"]]
    twin = state.get("https_twin") or {}
    controls_ok = all(c["verdict"] == c["expected"] for tag in ("controls_before", "controls_after")
                      for u, c in (state.get(tag) or {}).items() if u not in CONTROLS or CONTROLS[u] != "REFUSE_OU_LIMITE" or u in MANDATORY_CONTROLS)
    # A non-http target has no host: the aggregator labels it "(sans hôte)" and counts one host too many
    # (the 102-vs-101 gap seen on the 02/12 run, closed by reading the two counters). `hosts_all` keeps that
    # figure as aggregated; `hosts_http` counts the way extraction does, over the http/https targets only.
    hosts_all = {r["host"] for r in rows}
    hosts_http = {r["host"] for r in rows if r["verdict"] != "NON_HTTP"}
    # the first version of the extract step named this figure `hosts_to_read`; both names are read
    hosts_extracted = mm["summary"].get("hosts", mm["summary"].get("hosts_to_read"))
    non_http_extracted = sum(mm["summary"].get("non_http_targets", {}).values())
    non_http_here = len(by_verdict["NON_HTTP"])
    # A target Python's TLS refused: either the curl fallback READ it (a legacy CA of this machine's store),
    # or the fallback was attempted and refused too: then BOTH TLS stacks refuse the certificate — a result
    # about the site, reported as such. Readings persisted by the first version carry neither mark: for
    # them the fallback's outcome is unknown and the guard says so rather than guessing.
    tls_refused = state.get("tls_refused_by_python") or []
    tls_fallback_read, tls_refused_by_both, tls_fallback_unknown = [], [], []
    for u in tls_refused:
        rs_u = readings.get(u) or []
        if any((x.get("reader") or "").startswith("curl") and x.get("status") is not None for x in rs_u):
            tls_fallback_read.append(u)
        elif any((x.get("curl_fallback") or {}).get("attempted") for x in rs_u):
            if all(x.get("status") is None for x in rs_u):
                tls_refused_by_both.append({"url": u, "python": (rs_u[0].get("error") or "")[:120],
                                            "curl": ((rs_u[0].get("curl_fallback") or {}).get("error") or "")[:160]})
            else:
                tls_fallback_read.append(u)
        else:
            tls_fallback_unknown.append(u)
    summary = {
        "readings_file": readings_path.name, "aggregated_local": now(),
        "runs": state.get("runs"), "finished_local": state.get("finished_local"),
        "targets": len(targets),
        "hosts": len(hosts_all),
        "hosts_http_targets": len(hosts_http),
        "non_http_label_without_host": len(hosts_all) - len(hosts_http),
        "verdicts": {v: len(by_verdict[v]) for v in ORDER if by_verdict[v]},
        "readings_per_target": dict(sorted(Counter(r["n"] for r in rows).items())),
        "settled_targets": sum(1 for r in rows if r["settled"]),
        "unsettled_targets": sorted(r["url"] for r in rows if not r["settled"]),
        "dead": len(dead), "dead_in_8_languages": dead_by_lang.get(8, 0),
        "dead_by_number_of_languages": dict(sorted(dead_by_lang.items(), reverse=True)),
        "dead_hosts": dict(Counter(r["host"] for r in by_verdict["MORT"]).most_common()),
        "dead_single_concordant_reading": [r["url"] for r in dead if r["statuses"].count(404) + r["statuses"].count(410) < 2],
        "refused": len(refused), "refused_hosts": dict(Counter(r["host"] for r in refused).most_common()),
        "refused_statuses": dict(Counter(s for r in refused for s in r["statuses"] if s is not None)),
        "discordant": len(by_verdict["DISCORDANT"]),
        "server_error": len(by_verdict["ERREUR_SERVEUR"]),
        "server_error_hosts": dict(Counter(r["host"] for r in by_verdict["ERREUR_SERVEUR"]).most_common()),
        "server_error_statuses": dict(Counter(s for r in by_verdict["ERREUR_SERVEUR"] for s in r["statuses"] if s is not None)),
        "not_conclusive": len(by_verdict["NON_CONCLUANT"]),
        "not_conclusive_errors": dict(Counter(e for r in by_verdict["NON_CONCLUANT"] for e in r["errors"]).most_common()),
        "non_http": [brief(r) for r in by_verdict["NON_HTTP"]],
        "multi_address_target_count": sum(1 for r in rows if r["multi_address_node"]),
        "multi_address_targets": [brief(r) for r in rows if r["multi_address_node"]],
        "multi_address_targets_not_ok": [r["url"] for r in rows if r["multi_address_node"] and r["verdict"] != "OK"],
        "ok_in_all_8_languages": sum(1 for r in by_verdict["OK"] if len(r["langs"] or []) == 8),
        "ok_single_reading": sum(1 for r in by_verdict["OK"] if r["n"] == 1),
        "ok_statuses": dict(Counter(r["statuses"][0] for r in by_verdict["OK"])),
        "ok_redirected_to_another_site": len(moved),
        "ok_redirected_sites": dict(Counter(s for r in moved for s in r["moved_site"]).most_common(15)),
        "http_links": sum(1 for r in rows if r["url"].startswith("http://")),
        "http_links_ok": sum(1 for r in rows if r["url"].startswith("http://") and r["verdict"] == "OK"),
        "https_twin_of_failed_http_links": {u: {"https_url": t["https_url"], "status": t["reading"].get("status"),
                                                 "final": t["reading"].get("final")} for u, t in twin.items()},
        "targets_redirected": sum(1 for r in rows if any(len(x.get("chain") or []) > 1 for x in readings.get(r["url"]) or [])),
        "read_by_curl": [r["url"] for r in rows if any(x.startswith("curl") for x in r["readers"])],
        "tls_refused_by_python": tls_refused,
        "tls_refused_fallback_read_by_curl": tls_fallback_read,
        "tls_refused_by_both_stacks": tls_refused_by_both,
        "tls_refused_fallback_outcome_unknown": tls_fallback_unknown,
        "controls": {tag: {u: [c["verdict"], c["expected"], c["status"]] for u, c in (state.get(tag) or {}).items()}
                     for tag in ("controls_before", "controls_after")},
        "by_host": by_host,
    }
    required_multi = set()
    for o in mm.get("occurrences", []):
        parts = split_addresses(o["link"])
        if len(parts) > 1:
            required_multi.update(S.canonical(a) if urllib.parse.urlsplit(a).scheme in ("http", "https") else a for a in parts)
    marked_multi = {u for u, t in mm["targets"].items() if t.get("multi_address_node")}
    guards = {
        "every_target_has_a_verdict": len(rows) == len(targets) == len(set(targets)),
        "every_http_target_read_at_least_once": all(r["n"] >= 1 for r in rows if r["verdict"] != "NON_HTTP"),
        "every_non_ok_read_at_least_twice": all(r["n"] >= 2 for r in rows if r["verdict"] not in ("OK", "NON_HTTP")),
        "positive_controls_as_expected": controls_ok,
        # Was: `tls_refusals_have_a_reading`, red on the 02/12 run for a reason it could not name. One
        # target was refused by Python AND by curl (certificate not valid for the site's name): the old
        # guard demanded a reading that no TLS stack can produce. The guard now checks what can be true:
        # every TLS refusal Python met is accounted for — read by the fallback, refused by both stacks
        # (reported above), or of unknown outcome (readings persisted before the fallback was recorded).
        "tls_refusals_accounted_for": len(tls_fallback_read) + len(tls_refused_by_both) + len(tls_fallback_unknown) == len(tls_refused)
                                       and set(tls_fallback_read) | set(x["url"] for x in tls_refused_by_both) | set(tls_fallback_unknown) == set(tls_refused),
        # compares the targets AND the hosts with the extraction. The first version compared the targets only,
        # under a name that promised both: a missing host would have passed. Non-http targets, which carry no
        # host, are compared apart so that excluding them from the host count cannot hide one.
        # W2-41 (merger reading c.7367638407): the host and non-http comparisons are made ALWAYS. Only the
        # equality of the target COUNT with --expected-targets stays conditional, because the documented
        # command is the one that carries the option. Before, omitting the option silenced the two
        # comparisons the guard's name promises: a run against a truncated extraction passed unseen.
        "targets_and_hosts_as_extracted": (len(hosts_http) == hosts_extracted
                                           and non_http_here == non_http_extracted
                                           and (expected is None or len(targets) == expected)),
        "no_dead_link_on_a_single_reading": not summary["dead_single_concordant_reading"],
        "multi_address_targets_match_their_attributes": marked_multi == required_multi and all(
            r["multi_address_node"] is mm["targets"][r["url"]].get("multi_address_node") for r in rows),
    }
    summary["guards"] = guards
    S.dump({"summary": summary, "dead": [brief(r) for r in dead], "refused": [brief(r) for r in refused],
            "discordant": [brief(r) for r in by_verdict["DISCORDANT"]],
            "server_error": [brief(r) for r in by_verdict["ERREUR_SERVEUR"]],
            "not_conclusive": [brief(r) for r in by_verdict["NON_CONCLUANT"]],
            "moved_ok": [brief(r) for r in moved]}, out)
    lines = [json.dumps({k: v for k, v in summary.items() if k not in ("by_host", "non_http", "unsettled_targets")},
                        ensure_ascii=False, indent=1),
             "GUARDS " + json.dumps(guards), "SYNTH_EXIT=" + ("0" if all(guards.values()) else "2")]
    if args.lists:
        lines.append("DEAD (%d)" % len(dead))
        lines += ["   %s | %d langues | pk %s | %s" % (r["statuses"], len(r["langs"] or []), (r["pks"] or [])[:4], r["url"]) for r in dead]
        lines.append("REFUSED (%d)" % len(refused))
        lines += ["   %s | %d langues | %s" % (r["statuses"], len(r["langs"] or []), r["url"]) for r in refused]
        lines.append("DISCORDANT (%d)" % len(by_verdict["DISCORDANT"]))
        lines += ["   %s | %s" % (r["statuses"], r["url"]) for r in by_verdict["DISCORDANT"]]
        lines.append("NOT_CONCLUSIVE (%d)" % len(by_verdict["NON_CONCLUANT"]))
        lines += ["   %s | %s | %s" % (r["statuses"], (r["errors"] or [""])[0][:60], r["url"]) for r in by_verdict["NON_CONCLUANT"]]
        lines.append("OK REDIRECTED TO ANOTHER SITE (%d) — read before calling them alive" % len(moved))
        lines += ["   -> %s | %s" % (r["moved_site"], r["url"]) for r in moved[:40]]
    out.with_suffix(".txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if all(guards.values()) else 2


# ---------------------------------------------------------------- selftest (offline, no request)
def _fixture(folder, hosts=("a.test", "b.test"), non_http=("curie",), read_hosts=None, read_non_http=True):
    """Write the two files `synth` reads, in a temporary folder, and return their paths.

    `read_hosts` narrows the targets of the READINGS file only: a host present in the extraction and
    absent from the readings is exactly the fault the guard has to see (a run played on a truncated
    extraction). Every reading is one 200, so no other guard has a reason to go red."""
    read_hosts = tuple(hosts if read_hosts is None else read_hosts)
    mm_targets = {}
    for h in hosts:
        mm_targets["https://%s/p" % h] = {"langs": ["fr"], "pks": ["1"], "kinds": ["fallacies"],
                                          "families": ["f"], "http": True, "multi_address_node": False}
    for n in non_http:
        mm_targets[n] = {"langs": ["fr"], "pks": ["1"], "kinds": ["fallacies"], "families": ["f"],
                         "http": False, "multi_address_node": False}
    mm = {"summary": {"hosts": len(hosts), "non_http_targets": {n: 1 for n in non_http}},
          "targets": mm_targets, "occurrences": []}
    urls = ["https://%s/p" % h for h in read_hosts] + (list(non_http) if read_non_http else [])
    state = {"targets": urls, "readings": {}, "controls_before": None, "controls_after": None,
             "https_twin": {}, "runs": []}
    for u in urls:
        if urllib.parse.urlsplit(u).scheme in ("http", "https"):
            state["readings"][u] = [{"status": 200, "chain": [200], "final": u, "at": "2026-12-03T00:00:00+01:00"}]
    r, m = folder / "readings.json", folder / "mm.json"
    r.write_text(json.dumps(state), encoding="utf-8")
    m.write_text(json.dumps(mm), encoding="utf-8")
    return r, m


def selftest_guards(folder):
    """The guards of `synth`, played on a fixture — the case the merger asked for (c.7367638407):
    'option omitted + wrong host => exit 2'. A list rather than a single run, so that the first case
    (everything consistent, option omitted => exit 0) proves each red case can see a green too."""
    cases = [
        # name, fixture keywords, --expected-targets, expected exit, expected value of the guard
        ("consistent, option omitted", {}, None, 0, True),
        ("option omitted, one host absent from the readings", {"read_hosts": ("a.test",)}, None, 2, False),
        ("option omitted, one non-http target absent", {"read_non_http": False}, None, 2, False),
        ("option given, right count, one host absent", {"read_hosts": ("a.test",)}, 2, 2, False),
        ("option given, wrong count", {}, 4, 2, False),
    ]
    results = []
    for i, (name, kw, expected, want_exit, want_guard) in enumerate(cases):
        d = folder / ("case%d" % i)
        d.mkdir()
        readings, mm_links = _fixture(d, **kw)
        out = d / "out.json"
        args = argparse.Namespace(readings=str(readings), mm_links=str(mm_links), out=str(out),
                                  expected_targets=expected, lists=False)
        with contextlib.redirect_stdout(io.StringIO()):
            got_exit = synth(args)
        guard = json.loads(out.read_text(encoding="utf-8"))["summary"]["guards"]["targets_and_hosts_as_extracted"]
        results.append((name, got_exit == want_exit and guard is want_guard,
                        "exit %s (attendu %s), garde %s (attendu %s)" % (got_exit, want_exit, guard, want_guard)))
    # the control case must keep every other guard green, otherwise the red cases above could be red for
    # a reason that has nothing to do with the guard under test
    control = json.loads((folder / "case0" / "out.json").read_text(encoding="utf-8"))["summary"]["guards"]
    other = {k: v for k, v in control.items() if k != "targets_and_hosts_as_extracted"}
    results.append(("control: every other guard green", all(other.values()), json.dumps(other)))
    return results


def selftest():
    """Offline, no request: the reader's decision table, the address split, canonical()'s identity and
    the aggregator's guards on a fixture. Exit 2 as soon as one case is red — a red guard is a result,
    not an instrument failure."""
    failures, run = [], []

    def case(name, ok, detail=""):
        run.append(name)
        print("%-72s %s%s" % (name, "OK" if ok else "RED", "" if ok else "   <- " + str(detail)))
        if not ok:
            failures.append(name)

    try:
        S.selftest(lambda *a: None)
        case("reader decision table (16 cases)", True)
    except AssertionError as e:
        case("reader decision table (16 cases)", False, e)

    split_cases = [
        ("https://a.test/x#f\nhttps://b.test/y", ["https://a.test/x#f", "https://b.test/y"]),
        ("http://web.archive.org/web/20210109083616/http://www.example.org/x#force",
         ["http://web.archive.org/web/20210109083616/http://www.example.org/x#force"]),
        ("https://a.test/x", ["https://a.test/x"]),
        # W2-41, mutant M1: a space that separates nothing. The whitespace sits INSIDE one address (a
        # query) and no scheme follows it; splitting on any whitespace would cut one address in two.
        ("https://a.test/recherche?q=mot compose", ["https://a.test/recherche?q=mot compose"]),
        ("", []),
    ]
    for value, wanted in split_cases:
        got = split_addresses(value)
        case("split_addresses %r" % value, got == wanted, "got %r" % (got,))

    # W2-41, mutant S5: canonical() must drop the fragment — two positions inside one page are one target.
    for value, wanted in [("https://a.test/x#haut", "https://a.test/x"),
                          ("https://A.test:443/X?a=b%3d#bas", "https://a.test/X?a=b%3d")]:
        got = S.canonical(value)
        case("canonical %r" % value, got == wanted, "got %r" % (got,))

    with tempfile.TemporaryDirectory() as tmp:
        for name, ok, detail in selftest_guards(pathlib.Path(tmp)):
            case("synth guard: " + name, ok, detail)

    print("SELFTEST_CASES=%d FAILURES=%d" % (len(run), len(failures)))
    print("SELFTEST_EXIT=" + ("0" if not failures else "2"))
    return 0 if not failures else 2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="step")
    x = sub.add_parser("extract", help="offline: list the link targets of the 16 pages")
    x.add_argument("--root", required=True, help="directory holding fallacies_<lang>.html and Virtues_<lang>.html (the SERVED tree)")
    x.add_argument("--out", required=True)
    x.add_argument("--census", help="census JSON with per-page `bytes` sent over HTTPS, to prove disk == served")
    r = sub.add_parser("read", help="online, read-only: read the status of each target")
    r.add_argument("mm_links")
    r.add_argument("out")
    r.add_argument("--workers", type=int, default=6)
    r.add_argument("--sample", type=int, default=0, help="read only K targets spread over the list (a smoke test, not a result)")
    r.add_argument("--pause", type=int, default=60)
    r.add_argument("--rounds", type=int, default=3)
    s = sub.add_parser("synth", help="offline: aggregate the readings into one verdict per target")
    s.add_argument("readings")
    s.add_argument("mm_links")
    s.add_argument("out")
    s.add_argument("--expected-targets", type=int, help="fail unless this many targets were aggregated")
    s.add_argument("--lists", action="store_true", help="print the dead, refused, discordant, not-conclusive and moved lists")
    ap.add_argument("--selftest", action="store_true",
                    help="run the decision table, the address split, canonical() and the aggregator's guards, without any request")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    if not args.step:
        ap.print_help()
        return 1
    return {"extract": extract, "read": read, "synth": synth}[args.step](args)


if __name__ == "__main__":
    sys.exit(main())
