#!/usr/bin/env python3
"""#131 / W2-38 — status of one external link, read-only. Shared library.

    python tools/131-w238-link-status.py <url> [<url> ...]     # one reading per URL, printed as JSON

Reads the STATUS of an address and never its content: anonymous GET with
`Range: bytes=0-0`, at most ONE byte read, redirects followed and recorded hop by hop,
default TLS verification, one request per host and per second. No form, no login, no
credential, no cookie kept, no proxy.

Why a library and not a one-liner:
  * a 503 is a server error to be read again, never a dead link on one reading — a burst
    of requests drew 503 from github.com for pages that answer 206 when read one at a time;
  * every hop of a redirect is recorded: a redirect to the site's own 404 page would else be
    reported as a direct 404;
  * Python's TLS stack may refuse a legacy CA that the browser and curl (Schannel) accept.
    Verification is NEVER disabled: such a target is read by curl, which still verifies the
    certificate, and reported as read by curl.

Used by `131-w238-mindmap-links.py` (extract / read / synth). Python >= 3.9, std-lib only.
Exit 0 when every URL got a status, 2 when at least one did not (a refusal and a dead page
ARE statuses).
"""
import http.client
import json
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

UA = "argumentum-link-census/1.0 (read-only; W2-38)"
PACE_OTHER = 1.0   # seconds between two requests to any host: a burst drew 503 from github.com
TLS_CONTEXT = ssl.create_default_context()
LOCK = threading.Lock()
LAST = defaultdict(float)
HLOCK = defaultdict(threading.Lock)
TLS_REFUSED = set()   # URLs Python's TLS stack refused: the curl fallback and its outcome are recorded
DECISIVE = ("OK", "MORT", "REFUSE_OU_LIMITE")


def request_url(url):
    """Percent-encode path and query (accented route, legal space), keep existing escapes."""
    p = urllib.parse.urlsplit(url)
    path = urllib.parse.quote(p.path, safe="/%:@!$&'()*+,;=~-._")
    query = urllib.parse.quote(p.query, safe="=&%?:/@!$'()*+,;~.-_[]")
    return urllib.parse.urlunsplit((p.scheme, p.netloc, path, query, p.fragment))


def canonical(url):
    """URL identity: scheme/host case, default port, UTF-8 percent-encoding of the path (any case), no fragment.
    A fragment is a position inside one page, not a new page; a differently escaped accent is not a new URL.
    The query string is NOT rewritten: a signed ticket's %3d padding is part of its value.
    Its two case spellings are kept distinct (cheap: two reads, no guessing)."""
    p = urllib.parse.urlsplit(url)
    if not p.scheme:
        return url
    host = (p.hostname or "").lower()
    port = p.port
    netloc = host + ((":" + str(port)) if port and not ((p.scheme == "https" and port == 443) or (p.scheme == "http" and port == 80)) else "")
    path = urllib.parse.quote(urllib.parse.unquote(p.path), safe="/%:@!$&'()*+,;=~-._") or ("/" if not p.path and host else p.path)
    return urllib.parse.urlunsplit((p.scheme.lower(), netloc, path, p.query, ""))


class RecordingRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Record every hop; otherwise a redirect to a site's 404 page is reported as a direct 404."""
    def __init__(self):
        self.hops = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.hops.append({"status": code, "from": req.full_url, "location": request_url(newurl)})
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def opener():
    redirect = RecordingRedirectHandler()
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), redirect,
                                        urllib.request.HTTPSHandler(context=TLS_CONTEXT)), redirect


def get(url, timeout=30):
    """Return the final URL, every redirect hop, the final status and the first byte. Never raises HTTP errors.
    'chain' = the statuses of the hops + the final status; 'final' = the URL that actually answered."""
    url = request_url(url)
    op, redirect = opener()
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": "bytes=0-0"}, method="GET")
    hops = redirect.hops
    try:
        with op.open(req, timeout=timeout) as r:
            first = r.read(1)
            return {"chain": [h["status"] for h in hops] + [r.status], "hops": hops, "status": r.status, "final": r.geturl(),
                    "ctype": r.headers.get("Content-Type", ""), "first_byte": bool(first)}
    except urllib.error.HTTPError as e:
        return {"chain": [h["status"] for h in hops] + [e.code], "hops": hops, "status": e.code, "final": e.geturl(),
                "ctype": e.headers.get("Content-Type", "") if e.headers else "", "error": "HTTPError"}
    except Exception as e:
        return {"chain": [h["status"] for h in hops], "hops": hops, "status": None, "final": url,
                "error": type(e).__name__ + ": " + str(e)[:160]}


def classify(result):
    """Final status only. A 5xx is a server error to be read again, never a dead link on one reading."""
    s = result.get("status")
    if s is None:
        return "NON_CONCLUANT"
    if 200 <= s < 300:
        return "OK"
    if s in (404, 410):
        return "MORT"
    if s in (401, 403, 429) or s >= 600:
        return "REFUSE_OU_LIMITE"
    if s >= 500:
        return "ERREUR_SERVEUR"
    if 300 <= s < 400:
        return "REDIRECTION_NON_SUIVIE"
    return "AUTRE"


def pace(host):
    """One request per host and per pace: serialises per host without blocking the others."""
    host = (host or "").lower()
    with HLOCK[host]:
        wait = PACE_OTHER - (time.monotonic() - LAST[host])
        if wait > 0:
            time.sleep(wait)
        LAST[host] = time.monotonic()


def curl_status(url):
    """Read-only fallback when Python's TLS stack refuses a legacy CA of the machine's store.
    curl uses Schannel: the certificate is still verified (`ssl_verify_result` 0 = trusted).
    Same request shape as get(): anonymous GET, Range: bytes=0-0, redirects followed.
    curl writes one line per response of the chain: the chain is read, never guessed."""
    fmt = "%{http_code}\t%{url_effective}\t%{ssl_verify_result}\n"
    try:
        r = subprocess.run(["curl.exe" if sys.platform == "win32" else "curl", "-sS", "-L", "--max-time", "45",
                            "-r", "0-0", "-o", "NUL" if sys.platform == "win32" else "/dev/null",
                            "-A", UA, "-w", fmt, request_url(url)],
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
    except Exception as e:
        return {"status": None, "chain": [], "final": url, "error": "curl: " + type(e).__name__}
    rows = [ln.split("\t") for ln in (r.stdout or "").strip().splitlines() if ln.strip()]
    if r.returncode != 0 or not rows or not rows[-1][0].isdigit():
        return {"status": None, "chain": [], "final": url, "error": ("curl: " + (r.stderr or "").strip())[:200]}
    chain = [int(row[0]) for row in rows if row[0].isdigit()]
    return {"status": chain[-1], "chain": chain, "final": rows[-1][1], "reader": "curl (Schannel)" if sys.platform == "win32" else "curl",
            "curl_ssl_verify_result": rows[-1][2] if len(rows[-1]) > 2 else "", "ctype": "", "error": ""}


def check(url):
    """One reading of `url`. Returns (url, reading). `reading['verdict']` is the class of THIS reading:
    a verdict on the link is drawn from several readings, never from this one alone (see synth)."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme not in ("http", "https"):
        return url, {"verdict": "NON_HTTP", "status": None, "chain": []}
    pace(parsed.hostname or "")
    r = get(url)
    if r.get("status") is None and not r.get("chain") and "CERTIFICATE_VERIFY_FAILED" in (r.get("error") or ""):
        TLS_REFUSED.add(url)
        alt = curl_status(url)
        # The fallback attempt is recorded even when it FAILS. Otherwise a site whose certificate both TLS
        # stacks refuse leaves no trace of the attempt, and its 'not conclusive' reads as a blind instrument.
        if alt.get("status") is not None:
            alt["python_tls_error"] = r["error"]
            r = alt
        else:
            r["curl_fallback"] = {"attempted": True, "status": None, "error": alt.get("error") or ""}
    r["verdict"] = classify(r)
    r["http_initial"] = parsed.scheme == "http"
    return url, r


def synth(url, readings):
    """(verdict, settled) from ALL the readings of a target — never from the last one alone.
    settled: one 2xx answer (OK) ; or two readings agreeing on 404/410 (MORT) or on 401/403/429/>=600
    (REFUSE_OU_LIMITE) with no reading of another of these three classes (else DISCORDANT).
    Without any of the three: ERREUR_SERVEUR when every reading is a 5xx, else NON_CONCLUANT."""
    if urllib.parse.urlsplit(url).scheme not in ("http", "https"):
        return "NON_HTTP", True
    classes = [classify(r) for r in readings]
    found = sorted({c for c in classes if c in DECISIVE})
    if len(found) > 1:
        return "DISCORDANT", False
    if found:
        return found[0], found[0] == "OK" or classes.count(found[0]) >= 2
    # NOTE (proposed, not enabled — see the PR note): a certificate refused by BOTH TLS stacks deserves its
    # own class rather than 'NON_CONCLUANT' (a link not readable over HTTPS as served is a result about the
    # site). Enabling it would reclassify 1 of the 10 non-conclusive targets of the 02/12 run, so it is left
    # for a decision instead of changing the published figures here.
    if classes and all(c == "ERREUR_SERVEUR" for c in classes):
        return "ERREUR_SERVEUR", False
    return "NON_CONCLUANT", False


def dump(obj, out):
    """tmp + os.replace: a failed write never leaves a truncated file behind.
    If the write or the replace fails, the destination is left byte-identical and the error is raised.
    The half-written tmp is removed too (measured 02/12: a refused replace left a `.tmp` beside the file,
    which the next write would have overwritten silently). If even that removal fails, the original error
    is the one raised: it is the one that matters."""
    import os
    from pathlib import Path
    out = Path(out)
    tmp = out.with_suffix(out.suffix + ".tmp")
    try:
        tmp.write_text(json.dumps(obj, ensure_ascii=False, default=str), encoding="utf-8")
        os.replace(tmp, out)
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise


def selftest(say=print):
    """The decision table, without any request. 16 cases; a change in synth or classify must come from here."""
    def R(status, error=""):
        return {"status": status, "chain": [status] if status else [], "error": error}

    cases = [
        ("http://a/1", [R(200)], "OK", True), ("http://a/2", [R(206)], "OK", True),
        ("http://a/3", [R(503), R(200)], "OK", True), ("http://a/4", [R(404), R(404)], "MORT", True),
        ("http://a/5", [R(404)], "MORT", False), ("http://a/6", [R(404), R(503), R(410)], "MORT", True),
        ("http://a/7", [R(403), R(403)], "REFUSE_OU_LIMITE", True), ("http://a/8", [R(999)], "REFUSE_OU_LIMITE", False),
        ("http://a/9", [R(503)] * 4, "ERREUR_SERVEUR", False),
        ("http://a/10", [R(None, "timeout")] * 4, "NON_CONCLUANT", False),
        ("http://a/11", [R(None, "x"), R(503)], "NON_CONCLUANT", False),
        ("http://a/12", [R(200), R(404)], "DISCORDANT", False), ("http://a/13", [R(403), R(404)], "DISCORDANT", False),
        ("http://a/14", [], "NON_CONCLUANT", False), ("_ou_vous", [], "NON_HTTP", True),
        ("http://a/16", [R(301)], "NON_CONCLUANT", False),
    ]
    for url, readings, verdict, settled in cases:
        got = synth(url, readings)
        assert got == (verdict, settled), (url, readings, got, (verdict, settled))
    say("SELF_TEST OK", len(cases), "cases")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    if sys.argv[1] == "--selftest":
        selftest()
        sys.exit(0)
    bad = 0
    for u in sys.argv[1:]:
        _, r = check(u)
        bad += r.get("status") is None
        print(json.dumps({"url": u, **{k: v for k, v in r.items() if k != "hops"}}, ensure_ascii=False))
    sys.exit(2 if bad else 0)
