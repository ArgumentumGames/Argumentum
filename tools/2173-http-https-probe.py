#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""#2173 (P24-82) — les adresses servies en `http://` : statut, taille et empreinte, en http et en https.

    python -I tools/2173-http-https-probe.py              # les cinq adresses relevées par W2-38
    python -I tools/2173-http-https-probe.py --repeat 3   # trois lectures par adresse (page vivante)
    python -I tools/2173-http-https-probe.py URL [URL …]  # d'autres adresses, une ligne chacune

Des GET anonymes, en lecture seule : jamais de formulaire, une pause de 0,6 s entre deux requêtes.
Par défaut les redirections ne sont PAS suivies : le statut rendu est celui de la première réponse,
et `Location` vient à sa suite (`--follow` les suit et rend l'adresse finale).

Ce que rend une ligne, pour chaque adresse : le statut, le nombre d'octets et l'empreinte sha256 du
corps (16 premiers signes), puis l'empreinte du texte visible — scripts, styles et commentaires
retirés — où les chaînes de 24 signes ou plus sont masquées. Cette normalisation peut masquer
un vrai changement de contenu : une égalité normalisée ne démontre jamais l'équivalence.

Le verdict d'une paire lit « identiques » quand les deux corps ont la même empreinte, « texte
normalisé identique ; contenu non établi » si seule l'empreinte normalisée est la même,
« diffèrent » sinon, et « non comparables » dès qu'une adresse n'a pas répondu 200. Une page
vivante peut varier d'une lecture à l'autre : le verdict ne porte que sur les réponses comparées.

Code de sortie : 0 si chaque adresse a répondu (un verdict « diffèrent » est une mesure, pas une
erreur) ; 1 si au moins une adresse n'a pas pu être lue (DNS, TLS, délai) : rien n'est conclu.
"""
import argparse
import datetime
import hashlib
import html
import re
import sys
import time
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (compatible; argumentum-link-probe/1.0; +https://github.com/ArgumentumGames/Argumentum)"
PAUSE = 0.6
DROP = re.compile(r"<(script|style|noscript)\b[^>]*>.*?</\1\s*>|<!--.*?-->", re.I | re.S)
TAG = re.compile(r"<[^>]+>")
TOKEN = re.compile(r"[A-Za-z0-9+/_=-]{24,}")

# (nom, adresse servie, cible) — la cible de l'ontologie n'est qu'une mesure : son IRI ne change
# pas (#133) ; celle du vestige change d'hôte, pour le domaine canonique.
PAIRS = (
    ("ontologie — mesure sans changement d'IRI", "http://argumentum.games/argumentum_fallacies.owl",
     "https://www.argumentum.games/argumentum_fallacies.owl"),
    ("CNIL, déclaration de confidentialité", "http://www.cnil.fr/index.php?id=301",
     "https://www.cnil.fr/index.php?id=301"),
    ("vestige, vignettes McCandless", "http://argumentum.myia.org/fallacies/fallacies.html",
     "https://www.argumentum.games/fallacies/fallacies.html"),
    ("Petits Débrouillards, remerciements", "http://www.lespetitsdebrouillards.org/",
     "https://www.lespetitsdebrouillards.org/"),
    ("AVC France, remerciements", "http://www.avc-france.fr/", "https://www.avc-france.fr/"),
)


def twin(url):
    """La même adresse en https."""
    if not url.lower().startswith("http://"):
        raise ValueError("pas une adresse http:// : %r" % url)
    return "https://" + url[7:]


def visible_text(body):
    """Le texte visible d'un corps : scripts, styles et commentaires retirés, blancs réduits."""
    text = DROP.sub(" ", body.decode("utf-8", "replace"))
    return " ".join(html.unescape(TAG.sub(" ", text)).split())


def masked(text):
    """Le texte où chaque jeton opaque de 24 signes ou plus devient `<jeton>`."""
    return TOKEN.sub("<jeton>", text)


def sha16(body):
    return hashlib.sha256(body).hexdigest()[:16]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def probe(url, follow=False, timeout=40):
    """Une lecture : statut, Location, adresse finale, octets, empreintes — ou `error`."""
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    out = {"url": url, "status": None, "location": "", "final": "", "bytes": 0, "sha": "",
           "text": "", "error": ""}
    try:
        with opener.open(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"}),
                         timeout=timeout) as resp:
            status, headers, final, body = resp.status, resp.headers, resp.geturl(), resp.read()
    except urllib.error.HTTPError as err:
        status, headers, final = err.code, err.headers, url
        body = err.read() if err.fp is not None else b""
    except Exception as err:                       # DNS, TLS, délai : rien n'a été mesuré
        out["error"] = "%s: %s" % (type(err).__name__, err)
        return out
    out["status"], out["final"], out["bytes"], out["sha"] = status, final, len(body), sha16(body)
    out["location"] = headers.get("Location", "") if headers else ""
    out["text"] = sha16(masked(visible_text(body)).encode("utf-8"))
    return out


def verdict(served, target):
    if served["error"] or target["error"] or served["status"] != 200 or target["status"] != 200:
        return "non comparables"
    if served["sha"] == target["sha"]:
        return "identiques"
    if served["text"] == target["text"]:
        return "texte normalisé identique ; contenu non établi"
    return "diffèrent"


def read(url, repeat, follow):
    """`repeat` lectures d'une adresse ; rend la première et le nombre d'empreintes distinctes."""
    runs = []
    for number in range(repeat):
        if number:
            time.sleep(PAUSE)
        runs.append(probe(url, follow=follow))
    first = next((r for r in runs if r["error"]), runs[0])
    return first, len(set(r["sha"] for r in runs)), len(set(r["text"] for r in runs))


def status_of(run, follow):
    if run["error"]:
        return "ERREUR " + run["error"][:60]
    if not follow and run["location"]:
        return "%d → %s" % (run["status"], run["location"])
    return str(run["status"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("urls", nargs="*", help="des adresses ; sans elles, les cinq paires de #2173")
    parser.add_argument("--repeat", type=int, default=1, help="lectures par adresse (défaut 1)")
    parser.add_argument("--follow", action="store_true", help="suivre les redirections")
    args = parser.parse_args(argv)
    if args.urls:
        pairs = [(url, url, twin(url)) for url in args.urls]
    else:
        pairs = PAIRS
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("#2173 — P24-82 : mesuré le %s, GET anonymes, redirections %s." % (
        stamp, "suivies" if args.follow else "non suivies"))
    print()
    print("| Adresse servie | Cible | Statut http | Statut https | Octets http / https | sha256 http / https | Verdict |")
    print("|---|---|---|---|---|---|---|")
    failed = False
    for name, served, target in pairs:
        time.sleep(PAUSE)
        first, raw, text = read(served, args.repeat, args.follow)
        time.sleep(PAUSE)
        second, raw2, text2 = read(target, args.repeat, args.follow)
        failed = failed or bool(first["error"] or second["error"])
        if first["error"] or second["error"]:
            counts = "—"
        else:
            counts = "%d / %d octets ; %d / %d empreintes" % (first["bytes"], second["bytes"], raw, raw2)
        print("| `%s` | `%s` | %s | %s | %s | `%s` / `%s` | %s |" % (
            served, target, status_of(first, args.follow), status_of(second, args.follow), counts,
            first["sha"] or "—", second["sha"] or "—", verdict(first, second)))
        if args.repeat > 1 and not (first["error"] or second["error"]):
            print("|  |  | texte normalisé : %d / %d empreintes | | | | |" % (text, text2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
