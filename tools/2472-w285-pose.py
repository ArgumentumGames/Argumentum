#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-85 (#2472) -- lanceur borne de la pose des 105 cellules traduites par P24-112.

Le perimetre n'est pas recopie : les noms `--only-cell` et `--force` sont LUS dans le diff
entre le registre d'avant P24-112 (`ffc6261d^`, commit ec655385 pour ce fichier) et HEAD.
Toute forme autre que 15 cles / 105 cellules changees dans en,ru,pt,es,ar,fa,zh / 120 cellules
non vides examinees / 0 base fr changee est un REFUS : aucun nom n'est alors transmis a l'outil.

Le lanceur n'ecrit jamais dans la base : il refuse tant qu'une porte n'est pas mesuree OK.
L'outil de reinjection #2181, seul, peut ecrire, en une transaction, apres sauvegarde des
valeurs d'avant. Le levier `--include-preserved-2181` est transmis UNE fois : il rend les sept
traductions de `8A8636A4…|Text` inscriptibles sans lever la preservation de leur base fr.
Aucun levier de base fr, de carte d'apps ou de rapport n'est transmis.

  check     lecture seule -- les portes mesurables et l'essai a blanc de l'outil (sans --apply)
  blanc     lecture seule -- versionnement et temoin AVANT bloquants, puis dry-run borne
  apply     toutes les portes, puis --apply UNE fois ; exige --go, --autorisation et
            --webconfig-size ; journal d'intention avant l'appel ; jamais rejoue
  apres     lecture seule -- garde DEJA POSEE, dry-run 105 SKIP_SAME, sauvegardes ; temoin
            APRES informatif (le recyclage du domaine d'application est une autorisation a part)
  selftest  hors ligne -- simulacre : chaque porte et le chemin d'ecriture sont eprouves

Codes : 0 conforme ; 1 non conforme, rien d'ecrit ; 2 refus avant ecriture ; 3 --apply lance,
issue non conforme -- NE RIEN REJOUER. Une porte bloquante non mesuree vaut NON CONFORME.

La FORME du feu vert est mesuree (deux commentaires, signature, mention de w2-85, age <= 48 h) ;
la lane en lit le FOND. La chaine de connexion n'est jamais lue ici. Les sorties sont balayees
avant conservation ; seuls comptes, longueurs et empreintes s'impriment.

usage : 2472-w285-pose.py <check|blanc|apply> --config <web.config servi>
        --hors-depot <dossier de journal> --lane <myia-web2> [--webconfig-size N]
        [--autorisation <json> --go]
        2472-w285-pose.py apres <meme arguments> --backup-dir <dossier laisse par apply>
        2472-w285-pose.py selftest
"""
import argparse
import contextlib
import csv
import datetime as dt
import hashlib
import io
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import tempfile
import types

LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
L7 = LANGS[1:]
REG_REL = "docs/dnn-localization/eav-content.csv"
AVANT = "ffc6261d^"
GRAIN = "P24-112"
OUTIL = "tools/458-eav-reinject.py"
DERIVE = "tools/458-derive-run-registry.py"
EXPORT = "tools/458-eav-content-export.py"
GARDE, HTTP, MOI = "2472-w285-garde.py", "2472-w285-http.py", "2472-w285-pose.py"
FAMILLE = (GARDE, HTTP, MOI)
ATTENDU = {"cles": 15, "cellules": 105, "examinees": 120}
PLAN_ATTENDU = {"AVANT": {"FORCE": 105}, "POSEE": {"SKIP_SAME": 105}}
COMPTES_POSE = {"INSERT": 0, "UPDATE": 0, "FORCE": 105, "FR_UPDATE": 0}
PRESERVE_2181 = ("8A8636A4-069A-4692-A139-4773B161931B", "Text")
PREFIXES = ("reinject-force-prior-", "reinject-fr-prior-", "reinject-plan-",
            "reinject-payload-", "reinject-result-")
INTERDITS = {"--fr-force", "--fr-exclude", "--fr-report", "--report-dir", "--app-map"}
FENETRE = (0, 5)             # heures UTC, borne finale exclue
AGE_MIN_CONFIG_H = 2
AGE_MAX_FEU_VERT_H = 48
SECRET = re.compile(r"(?i)\b(password|pwd|user\s*id|uid|data\s*source)\s*=|<machine\s*key")
COMPTES = re.compile(r"^  ([A-Z][A-Z_0-9]*): (\d+)\s*$", re.M)
VERDICT = re.compile(r"^VERDICT: (.+)$", re.M)
URL_COMMENTAIRE = re.compile(
    r"^https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/(?:issues|pull)/\d+#issuecomment-(\d+)$")
BLOQUANTES = {
    "check": ("hote", "dossier", "fichiers", "registre", "garde"),
    "blanc": ("hote", "dossier", "fichiers", "versionnement", "registre", "garde", "temoin", "blanc"),
    "apply": ("go", "hote", "dossier", "fenetre", "autorisation", "journal", "fichiers",
              "versionnement", "registre", "webconfig", "garde", "temoin", "blanc",
              "garde_apres", "blanc_apres", "sauvegardes"),
    "apres": ("hote", "dossier", "fichiers", "registre", "garde", "blanc", "sauvegardes"),
}
# Empreintes de BLOBS (git show <ref>:<chemin>) et du registre de course derive, re-mesurees
# le 2026-12-22 sur 4e7b18c9, origin/master. Un changement est un nouveau plan : la porte
# refuse ; on ne re-accorde pas une epingle sans rejouer l'essai a blanc.
REFERENCE = {
    "avant": {"sha16": "ba68f79b60d7e41c", "octets": 1178953},
    "fichiers": (
        ("outil", OUTIL, {"sha16": "dedc48d5d48e8c46", "octets": 108740}),
        ("derive", DERIVE, {"sha16": "3ad4d9463ca14b5e", "octets": 20988}),
        ("export", EXPORT, {"sha16": "1719ac7c02f968bc", "octets": 36317}),
        ("officiel", REG_REL, {"sha16": "eb0800b4a1db0a1f", "octets": 1195433}),
    ),
    "course": {"sha16": "02bef4584974a376", "octets": 1192822, "lignes": 676},
}
ONLY, FORCE = [], []


# ------------------------------------------------------------------ communs

def sha256(brut):
    return hashlib.sha256(brut).hexdigest()


def normalise(brut):
    return brut.replace(b"\r\n", b"\n")


def conforme(brut, pin):
    return any(sha256(b)[:16] == pin["sha16"] and len(b) == pin["octets"]
               for b in (brut, normalise(brut)))


def sous(chemin, racine):
    try:
        pathlib.Path(chemin).resolve().relative_to(pathlib.Path(racine).resolve())
    except ValueError:
        return False
    except OSError:
        return True
    return True


def lire(chemin):
    try:
        return chemin.read_bytes()
    except OSError:
        return None


def motifs_secrets(texte):
    return sorted({(m.group(1) or "machineKey").lower() for m in SECRET.finditer(texte)})


def ecrire(chemin, texte):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tmp = chemin.with_name(chemin.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(texte.encode("utf-8"))
    os.replace(tmp, chemin)


def verdict_de(texte):
    m = VERDICT.search(texte)
    return m.group(1).strip() if m else ""


def cellules(raw):
    out = {}
    with io.StringIO(raw.decode("utf-8-sig"), newline="") as f:
        for r in csv.DictReader(f):
            for lang in LANGS:
                if r.get(lang):
                    out[(r["entity_guid"].upper(), r["field"], lang)] = r[lang]
    return out


def args_outil(ctx):
    """La ligne EXACTE : config, registre derive, les 105 noms LUS, les 105 forces LUS,
    puis le levier #2181 une fois. Aucun autre levier."""
    args = [sys.executable, "-X", "utf8", "-I", str(ctx.racine / OUTIL),
            "--config", str(ctx.config), "--registry", str(ctx.registre)]
    for cle in ONLY:
        args += ["--only-cell", cle]
    for cle in FORCE:
        args += ["--force", cle]
    args.append("--include-preserved-2181")
    return args


def perimetre_depuis_blobs(racine, reference=None, ref_avant=AVANT):
    """Construit ONLY/FORCE a partir des DEUX blobs pins, puis verifie leur diff et le bloc #2181.
    Aucun nom n'est laisse en place si un blob, la forme ou le bloc #2181 differe."""
    global ONLY, FORCE
    ONLY, FORCE = [], []
    reference = reference or REFERENCE
    pin_actuel = next(p for _, rel, p in reference["fichiers"] if rel == REG_REL)
    bruts = {}
    for nom, ref, pin in (("avant", ref_avant, reference["avant"]), ("officiel", "HEAD", pin_actuel)):
        p = subprocess.run(["git", "-C", str(racine), "show", ref + ":" + REG_REL], capture_output=True)
        if p.returncode != 0:
            raise SystemExit("REFUS: git show %s:%s a echoue (exit %d)" % (ref, REG_REL, p.returncode))
        if not conforme(p.stdout, pin):
            raise SystemExit("REFUS: registre %s = %s/%d octets, epingle %s/%d -- nouveau plan" % (
                nom, sha256(p.stdout)[:16], len(p.stdout), pin["sha16"], pin["octets"]))
        bruts[nom] = p.stdout
    av, ac = cellules(bruts["avant"]), cellules(bruts["officiel"])
    changees = sorted(k for k in set(av) | set(ac) if k[2] in L7 and av.get(k) != ac.get(k))
    cles = sorted({(k[0], k[1]) for k in changees})
    examinees = sorted(k for k in ac if (k[0], k[1]) in set(cles))
    fr_changees = [k for k in examinees if k[2] == "fr" and av.get(k) != ac.get(k)]
    if (len(cles), len(changees), len(examinees)) != (ATTENDU["cles"], ATTENDU["cellules"], ATTENDU["examinees"]) \
            or fr_changees:
        raise SystemExit("REFUS: perimetre lu %d cles / %d cellules / %d examinees / %d fr changees, attendu "
                         "15 / 105 / 120 / 0" % (len(cles), len(changees), len(examinees), len(fr_changees)))
    if any(not av.get(k) or not ac.get(k) for k in changees):
        raise SystemExit("REFUS: une des 105 cellules est vide dans un registre : FORCE n'est pas un remplissage")
    if sorted(k for k in changees if k[:2] == PRESERVE_2181) != \
            sorted((PRESERVE_2181[0], PRESERVE_2181[1], lang) for lang in L7):
        raise SystemExit("REFUS: les 7 traductions du bloc preserve #2181 ne sont pas exactement dans le perimetre")
    noms = [f"{g}:{f}:{lang}" for g, f, lang in changees]
    if len(set(noms)) != 105 or len({g for g, _ in cles}) != 15 \
            or not all(re.fullmatch(r"[0-9A-F-]{36}:(Text|Description):[a-z]{2}", k) for k in noms):
        raise SystemExit("REFUS: les noms de cellules derives sont mal formes ou dupliques")
    ONLY, FORCE = noms, list(noms)


# ------------------------------------------------------------------ portes : (etat, mesure)

def porte_hote(ctx):
    ok = ctx.hote.lower() == ctx.lane.lower()
    return ("OK" if ok else "ECHEC"), "hote=%s lane=%s" % (ctx.hote.lower(), ctx.lane.lower())


def porte_go(ctx):
    return ("OK" if ctx.go else "ECHEC"), ("--go present" if ctx.go else "sans --go : rien ne sera lance")


def porte_dossier(ctx, strict):
    motifs = []
    if str(ctx.dossier).startswith("\\\\"):
        motifs.append("chemin reseau")
    if sous(ctx.dossier, ctx.config.parent):
        motifs.append("dans l'arbre servi")
    if strict and sous(ctx.dossier, ctx.racine):
        motifs.append("dans le depot")
    return ("ECHEC" if motifs else "OK"), ", ".join(motifs) if motifs else "hors arbre servi"


def porte_fenetre(ctx):
    heure = ctx.maintenant.astimezone(dt.timezone.utc).hour
    ok = FENETRE[0] <= heure < FENETRE[1]
    return ("OK" if ok else "ECHEC"), "%s, fenetre %02dh-%02dh UTC" % (
        ctx.maintenant.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"), FENETRE[0], FENETRE[1])


def porte_fichiers(ctx, lancer):
    lus, ecarts = [], 0
    for nom, rel, pin in ctx.reference["fichiers"]:
        brut = lire(ctx.racine / rel)
        bon = brut is not None and conforme(brut, pin)
        ecarts += int(not bon)
        lus.append("%s=%s" % (nom, "OK" if bon else "ABSENT" if brut is None
                              else "ECART %s/%d" % (sha256(brut)[:16], len(brut))))
    return ("ECHEC" if ecarts else "OK"), " ".join(lus)


def porte_versionnement(ctx, lancer):
    lus, ecarts = [], 0
    for nom in FAMILLE:
        rc, texte = lancer(["git", "-C", str(ctx.racine), "show", "HEAD:tools/" + nom])
        brut = lire(ctx.instruments / nom)
        if brut is None:
            etat, ecarts = "ABSENT_DU_DISQUE", ecarts + 1
        elif rc != 0:
            etat, ecarts = "ABSENT_DE_HEAD", ecarts + 1
        elif normalise(brut) != normalise(texte.encode("utf-8")):
            etat, ecarts = "MODIFIE", ecarts + 1
        else:
            etat = "OK"
        lus.append("%s=%s" % (nom, etat))
    return ("ECHEC" if ecarts else "OK"), " ".join(lus)


def porte_registre(ctx, lancer, sortie):
    pin = ctx.reference["course"]
    rc, texte = lancer([sys.executable, "-I", "-X", "utf8", str(ctx.racine / DERIVE), str(ctx.racine / REG_REL), str(sortie)])
    m = re.search(r"^kept rows (\d+) \| output sha256 ([0-9a-f]{64}) bytes (\d+)\s*$", texte, re.M)
    brut = sortie.read_bytes() if sortie.is_file() else b""
    ok = (rc == 0 and m is not None and int(m.group(1)) == pin["lignes"]
          and m.group(2)[:16] == pin["sha16"] and conforme(brut, pin))
    return ("OK" if ok else "ECHEC"), "lignes=%s octets=%d/%d sha256=%s exit=%d" % (
        m.group(1) if m else "?", len(brut), pin["octets"], sha256(brut)[:16] if brut else "-", rc)


def porte_webconfig(ctx):
    brut = lire(ctx.config)
    if brut is None:
        return "ECHEC", "web.config absent ou illisible"
    st = ctx.config.stat()
    mtime = dt.datetime.fromtimestamp(st.st_mtime, dt.timezone.utc)
    age_h = (ctx.maintenant - mtime).total_seconds() / 3600
    mesure = "octets=%d/%s sha256=%s mtime=%s age_h=%.1f" % (
        st.st_size, ctx.webconfig_size, sha256(brut)[:16], mtime.strftime("%Y-%m-%dT%H:%M:%SZ"), age_h)
    if ctx.webconfig_size is None:
        return "NON MESURE", "--webconfig-size absent | " + mesure
    ok = st.st_size == ctx.webconfig_size and age_h >= AGE_MIN_CONFIG_H
    return ("OK" if ok else "ECHEC"), mesure


def porte_garde(ctx, lancer, attendu):
    rc, texte = lancer([sys.executable, "-X", "utf8", "-I", str(ctx.instruments / GARDE),
                        str(ctx.racine), str(ctx.config)])
    tete = verdict_de(texte).split(" --")[0]
    r = re.search(r"^RESUME: (\{[^}]*\}) \| cellules examinees: (\d+)", texte, re.M)
    veut = {"AVANT": ("GARDE OK", 105, 15), "POSEE": ("DEJA POSEE", 0, 120)}[attendu]
    comptes = {}
    if r:
        for cle in ("GARDE_OK", "IDENTIQUE", "HORS_GARDE", "ABSENT_BASE", "NULL_BASE", "HORS_REGISTRE"):
            m = re.search(r"'%s': (\d+)" % cle, r.group(1))
            if m:
                comptes[cle] = int(m.group(1))
    ok = (rc == 0 and tete == veut[0] and r is not None and r.group(2) == "120"
          and comptes.get("GARDE_OK", 0) == veut[1] and comptes.get("IDENTIQUE", 0) == veut[2]
          and sum(comptes.values()) == 120)
    return ("OK" if ok else "ECHEC"), "%s | %s sur %s cellules | exit=%d" % (
        tete or "sans verdict", r.group(1) if r else "sans resume", r.group(2) if r else "?", rc)


def porte_temoin(ctx, lancer, sortie, attendu="AVANT", bloquant=True):
    rc, texte = lancer([sys.executable, "-X", "utf8", "-I", str(ctx.instruments / HTTP),
                        str(ctx.racine), str(sortie)])
    m = re.search(r"^TEMOIN : (\w+)", texte, re.M)
    tete = m.group(1) if m else "absent"
    if not bloquant:
        # Apres la pose, les pages peuvent rester AVANT tant que le domaine d'application n'a
        # pas ete recycle ; ce recyclage exige une autorisation distincte. La mesure est
        # rapportee, et le temoin APRES se lit dans un tick dedie, pas ici.
        return "INFORMATIF", "%s (attendu %s apres recyclage autorise) | exit=%d" % (tete, attendu, rc)
    return ("OK" if rc == 0 and tete == attendu else "ECHEC"), "%s | exit=%d" % (tete, rc)


def porte_blanc(ctx, lancer, attendu):
    rc, texte = lancer(args_outil(ctx), cwd=ctx.dossier)
    lus = {k: int(v) for k, v in COMPTES.findall(texte)}
    verdict = verdict_de(texte)
    ok = rc == 0 and lus == PLAN_ATTENDU[attendu]
    if attendu == "AVANT":
        ok = ok and verdict == "plan coherent, pret pour --apply"
        m = re.search(r"^DRY-RUN: (\d+) ecriture\(s\).*\+ (\d+) REECRITURE\(S\) de base fr", texte, re.M)
        ok = ok and m is not None and m.groups() == ("105", "0")
    return ("OK" if ok else "ECHEC"), "comptes=%s attendu=%s | verdict=%s | exit=%d" % (
        lus, PLAN_ATTENDU[attendu], verdict[:48], rc)


def porte_autorisation(ctx, lancer):
    if ctx.autorisation is None:
        return "NON MESURE", "--autorisation absent"
    try:
        a = json.loads(ctx.autorisation.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return "NON MESURE", "fichier illisible (%s)" % type(e).__name__
    if str(a.get("lane", "")).lower() != ctx.lane.lower():
        return "ECHEC", "lane de l'autorisation = %r, attendu %s" % (a.get("lane"), ctx.lane)
    signe = "*" + str(a.get("par", "")).strip().strip("*").lower() + "*"
    lus, vus = [], {}
    for role in ("feu_vert", "ordre"):
        u = URL_COMMENTAIRE.match(str(a.get(role, "")))
        if not u:
            return "ECHEC", "%s : URL de commentaire attendue" % role
        depot, identifiant = u.group(1), u.group(2)
        if identifiant not in vus:
            rc, texte = lancer(["gh", "api", "repos/%s/issues/comments/%s" % (depot, identifiant)])
            if rc != 0:
                return "NON MESURE", "%s : gh exit %d -- un echec n'est pas un accord" % (role, rc)
            try:
                c = json.loads(texte)
            except ValueError:
                return "NON MESURE", "%s : sortie gh non JSON" % role
            corps = str(c.get("body") or "")
            lignes = [l.strip() for l in corps.splitlines() if l.strip()]
            vus[identifiant] = {"corps": corps.lower(), "signature": lignes[-1].lower() if lignes else "",
                                "cree": str(c.get("created_at") or "")}
        c = vus[identifiant]
        try:
            age_h = (ctx.maintenant - dt.datetime.fromisoformat(c["cree"].replace("Z", "+00:00"))).total_seconds() / 3600
        except ValueError:
            return "NON MESURE", "%s : date de creation illisible" % role
        ok = c["signature"] == signe and "w2-85" in c["corps"] and 0 <= age_h <= AGE_MAX_FEU_VERT_H
        lus.append("%s=%s#%s (%s, %.1fh)" % (role, "OK" if ok else "REFUSE", identifiant,
                                             c["signature"] or "sans signature", age_h))
        if not ok:
            return "ECHEC", " ; ".join(lus)
    return "OK", " ; ".join(lus)


def porte_journal(ctx):
    deja = sorted(p.name for p in ctx.dossier.glob("journal-apply-*.json"))
    return ("ECHEC" if deja else "OK"), ("pose deja journalisee : %s -- ne pas rejouer" % ", ".join(deja)
                                         if deja else "aucune pose journalisee ici")


def inventaire(dossier):
    """Noms, tailles, comptes et preservation ; aucune valeur d'avant n'est relue ici."""
    inv = {"fichiers": [], "presents": [], "force_prior": 0, "fr_prior": None, "preservation_intact": None}
    for p in sorted(dossier.glob("*.json")):
        brut = lire(p)
        if brut is None:
            inv["fichiers"].append("%s illisible" % p.name)
            continue
        inv["fichiers"].append("%s %do %s" % (p.name, len(brut), sha256(brut)[:16]))
        inv["presents"] += [prefixe for prefixe in PREFIXES if p.name.startswith(prefixe)]
        try:
            data = json.loads(brut.decode("utf-8"))
        except ValueError:
            continue
        if isinstance(data, list) and p.name.startswith("reinject-force-prior-"):
            inv["force_prior"] = sum(1 for e in data if e.get("prior_value") and e.get("new_value"))
        if isinstance(data, list) and p.name.startswith("reinject-fr-prior-"):
            # Le JSON vide est ecrit par l'outil pour 0 base fr reecrite. Sa presence seule ne
            # suffit pas : fr_prior vaut None tant que le fichier n'a pas ete lu.
            inv["fr_prior"] = len(data) if inv["fr_prior"] is None else inv["fr_prior"] + len(data)
        if isinstance(data, dict) and p.name.startswith("reinject-result-"):
            inv["preservation_intact"] = data.get("preservation_intact")
    inv["ok"] = (sorted(set(inv["presents"])) == sorted(PREFIXES) and inv["force_prior"] == 105
                 and inv["fr_prior"] == 0 and inv["preservation_intact"] is True)
    return inv


def porte_sauvegardes(dossier):
    inv = inventaire(dossier)
    absents = sorted(set(PREFIXES) - set(inv["presents"]))
    return ("OK" if inv["ok"] else "ECHEC"), \
        "fichiers=%d | valeurs d'avant : force=%d/105, fr=%s/0 | preservation_intact=%s | absents=%s" % (
            len(inv["fichiers"]), inv["force_prior"], inv["fr_prior"], inv["preservation_intact"], absents)


# ------------------------------------------------------------------ course

def courir(ctx, mode, lancer):
    """0 conforme ; 1 non conforme, rien a ecrire ; 2 refus, rien n'ecrit ;
    3 --apply lance, issue a qualifier -- ne rien rejouer."""
    stamp = ctx.maintenant.strftime("%Y%m%dT%H%M%SZ")
    J = {"mode": mode, "horloge": ctx.maintenant.isoformat(timespec="seconds"),
         "hote": ctx.hote.lower(), "lane": ctx.lane.lower(), "portes": []}
    lignes = []

    def porte(nom, resultat):
        etat, mesure = resultat
        J["portes"].append({"porte": nom, "etat": etat, "mesure": mesure})
        lignes.append("PORTE|%s|%s|%s" % (nom, etat, mesure))

    def faibles():
        return [p["porte"] for p in J["portes"] if p["etat"] != "OK" and p["porte"] in BLOQUANTES[mode]]

    def non_mesurees():
        emises = {p["porte"] for p in J["portes"]}
        return [nom for nom in BLOQUANTES[mode] if nom not in emises]

    def fin(code, verdict, nature):
        J["appels"] = list(getattr(ctx, "appels", []))
        J["verdict"] = verdict
        chemin = ctx.dossier / ("journal-%s-%s.json" % (nature, stamp))
        ecrire(chemin, json.dumps(J, ensure_ascii=False, indent=1))
        lignes.append("VERDICT: " + J["verdict"])
        if ctx.secret_vu:
            lignes.append("BALAYAGE : " + " ; ".join(
                "appel n° %d (%s)" % (a["n"], ", ".join(a["motifs_secret"]))
                for a in J["appels"] if a["motifs_secret"]) + " -- sorties non conservees, a relire a la source")
        lignes.append("JOURNAL : " + str(chemin))
        return code, J, lignes

    porte("hote", porte_hote(ctx))
    porte("dossier", porte_dossier(ctx, mode == "apply"))
    if "dossier" in faibles():
        J["verdict"] = "REFUS -- rien n'ecrit (%s) ; pas de journal : dossier refuse" % ", ".join(faibles())
        lignes.append("VERDICT: " + J["verdict"])
        return 2, J, lignes
    ctx.dossier.mkdir(parents=True, exist_ok=True)
    if mode == "apply":
        porte("go", porte_go(ctx))
        porte("fenetre", porte_fenetre(ctx))
        porte("autorisation", porte_autorisation(ctx, lancer))
        porte("journal", porte_journal(ctx))
    rc, texte = lancer(["git", "-C", str(ctx.racine), "rev-parse", "HEAD"])
    J["tete"] = texte.strip()[:40] if rc == 0 else None
    J["empreintes"] = {}
    for nom in FAMILLE:
        brut = lire(ctx.instruments / nom)
        J["empreintes"][nom] = sha256(normalise(brut))[:16] if brut is not None else None
    porte("fichiers", porte_fichiers(ctx, lancer))
    porte("versionnement", porte_versionnement(ctx, lancer))
    ctx.registre = ctx.dossier / ("registre-course-%s.csv" % stamp)
    porte("registre", porte_registre(ctx, lancer, ctx.registre))
    porte("webconfig", porte_webconfig(ctx))
    porte("garde", porte_garde(ctx, lancer, "POSEE" if mode == "apres" else "AVANT"))
    if mode == "apres":
        porte("temoin_apres", porte_temoin(ctx, lancer, ctx.dossier / ("temoin-http-apres-%s.json" % stamp),
                                          attendu="APRES", bloquant=False))
    else:
        porte("temoin", porte_temoin(ctx, lancer, ctx.dossier / ("temoin-http-%s.json" % stamp)))
    porte("blanc", porte_blanc(ctx, lancer, "POSEE" if mode == "apres" else "AVANT"))
    if mode == "apres":
        if ctx.backup_dir is None:
            porte("sauvegardes", ("NON MESURE", "--backup-dir absent : les valeurs d'avant n'ont pas ete regardees"))
        else:
            J["sauvegardes"] = inventaire(ctx.backup_dir)
            porte("sauvegardes", porte_sauvegardes(ctx.backup_dir))

    manquantes = non_mesurees() if mode != "apply" else []
    if faibles() or manquantes:
        motif = ", ".join(faibles() + manquantes)
        if mode == "apply":
            return fin(2, "REFUS -- rien n'ecrit (%s)" % motif, "refus")
        return fin(1, "NON CONFORME (%s) -- rien n'ecrit" % motif, mode)
    if mode == "check":
        return fin(0, "CHECK OK -- portes mesurables OK, rien n'ecrit", "check")
    if mode == "blanc":
        return fin(0, "BLANC OK -- 105 FORCE, 0 base fr, plan coherent ; rien n'ecrit", "blanc")
    if mode == "apres":
        return fin(0, "APRES OK -- garde DEJA POSEE, 105 SKIP_SAME, 0 base fr ; temoin HTTP informatif", "apres")

    sauvegardes = ctx.dossier / ("sauvegardes-" + stamp)
    sauvegardes.mkdir(parents=True, exist_ok=True)
    J["pose"] = {"sauvegardes": str(sauvegardes), "etat": "ENTAME"}
    journal_pose = ctx.dossier / ("journal-apply-%s.json" % stamp)
    ecrire(journal_pose, json.dumps(J | {"appels": list(getattr(ctx, "appels", []))}, ensure_ascii=False, indent=1))
    rc, texte = lancer(args_outil(ctx) + ["--apply", "--backup-dir", str(sauvegardes)], cwd=sauvegardes)
    m = re.search(r"COMMIT OK: INSERT=(\d+) UPDATE=(\d+) FORCE=(\d+) FR_UPDATE=(\d+)", texte)
    preservation = re.search(r"^preservation APRES identique a AVANT: (True|False)\s*$", texte, re.M)
    verdict = re.search(r"^VERDICT: apply termine — (.+)$", texte, re.M)
    J["pose"].update({
        "etat": "APPELE", "exit": rc,
        "comptes": dict(zip(("INSERT", "UPDATE", "FORCE", "FR_UPDATE"), (int(x) for x in m.groups()))) if m else None,
        "preservation": preservation.group(1) if preservation else None,
        "verdict": verdict.group(1).strip() if verdict else None,
        "rollback": "ROLLBACK" in texte})
    J["pose"]["conforme"] = (rc == 0 and J["pose"]["comptes"] == COMPTES_POSE
                             and J["pose"]["preservation"] == "True"
                             and J["pose"]["verdict"] == "preservation OK" and not J["pose"]["rollback"])
    if not J["pose"]["conforme"]:
        return fin(3, "POSE NON CONFORME -- ne rien rejouer : lire le journal", "apply")
    porte("garde_apres", porte_garde(ctx, lancer, "POSEE"))
    porte("blanc_apres", porte_blanc(ctx, lancer, "POSEE"))
    porte("temoin_apres", porte_temoin(ctx, lancer, ctx.dossier / ("temoin-http-apres-%s.json" % stamp),
                                      attendu="APRES", bloquant=False))
    J["sauvegardes"] = inventaire(sauvegardes)
    porte("sauvegardes", porte_sauvegardes(sauvegardes))
    if faibles() or non_mesurees():
        return fin(3, "POSE COMMITEE, CONTROLE APRES NON CONFORME (%s) -- ne rien rejouer : lire le journal"
                   % ", ".join(faibles() + non_mesurees()), "apply")
    return fin(0, "POSE OK -- COMMIT OK 0/0/105/0, preservation intacte, 105 valeurs d'avant + 0 fr, "
                  "garde DEJA POSEE ; recyclage et jugement des pages a part", "apply")


def faire_lancer(ctx):
    n = [0]
    ctx.appels = []

    def lancer(args, cwd=None):
        n[0] += 1
        p = subprocess.run([str(a) for a in args], cwd=None if cwd is None else str(cwd), capture_output=True)
        texte = (p.stdout + p.stderr).decode("utf-8", "replace")
        motifs = motifs_secrets(texte)
        sain = texte if not motifs else "<sortie non conservee : %d motif(s) secret>" % len(motifs)
        if motifs:
            ctx.secret_vu = True
        ctx.appels.append({"n": n[0], "argv": [str(a) for a in args], "exit": p.returncode, "octets": len(texte),
                           "motifs_secret": motifs, "sha256": sha256(sain.encode("utf-8"))[:16]})
        script = next((pathlib.Path(str(a)).name for a in args[1:] if str(a).endswith((".py", ".ps1"))),
                      pathlib.Path(str(args[0])).name)
        ecrire(ctx.dossier / ("%s-%02d-%s.log" % (ctx.maintenant.strftime("%Y%m%dT%H%M%SZ"), n[0], script)), sain)
        return p.returncode, texte
    return lancer


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(
        description="W2-85 (#2472) : lanceur borne des 105 cellules P24-112. Jamais de pose sans feu vert nomme.",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("check", "blanc", "apply", "apres", "selftest"))
    ap.add_argument("--config", help="web.config servi : l'outil et la garde y lisent la chaine de connexion")
    ap.add_argument("--hors-depot", dest="hors_depot", help="journal et sauvegardes ; jamais dans l'arbre servi")
    ap.add_argument("--lane", help="lane attendue sur ce siege")
    ap.add_argument("--webconfig-size", dest="webconfig_size", type=int, help="taille attendue du web.config servi")
    ap.add_argument("--autorisation", help="JSON : lane, feu_vert, ordre, par (apply)")
    ap.add_argument("--backup-dir", dest="backup_dir", help="dossier laisse par apply -- requis en apres")
    ap.add_argument("--go", action="store_true", help="autorise le lanceur a appeler --apply (apply)")
    ap.add_argument("--racine", help="racine du depot (defaut : le parent de tools/)")
    ap.add_argument("--instruments", help="dossier des instruments 2472-w285-*.py (defaut : celui de ce fichier)")
    a = ap.parse_args(argv)
    if a.mode == "selftest":
        return selftest()
    manques = [nom for nom, valeur in (("--config", a.config), ("--hors-depot", a.hors_depot), ("--lane", a.lane))
               if not valeur]
    if manques:
        ap.error("arguments requis : " + ", ".join(manques))
    ici = pathlib.Path(__file__).resolve().parent
    racine = pathlib.Path(a.racine).resolve() if a.racine else ici.parent
    try:
        perimetre_depuis_blobs(racine)
    except SystemExit as e:
        print(str(e))
        print("exit=2")
        return 2
    ctx = types.SimpleNamespace(
        racine=racine,
        instruments=pathlib.Path(a.instruments).resolve() if a.instruments else ici,
        config=pathlib.Path(a.config).resolve(), dossier=pathlib.Path(a.hors_depot).resolve(),
        lane=a.lane, webconfig_size=a.webconfig_size,
        autorisation=pathlib.Path(a.autorisation).resolve() if a.autorisation else None,
        backup_dir=pathlib.Path(a.backup_dir).resolve() if a.backup_dir else None,
        reference=REFERENCE, hote=socket.gethostname(),
        maintenant=dt.datetime.now(dt.timezone.utc), secret_vu=False, go=a.go, registre=None)
    if not ctx.config.is_file():
        print("PORTE|config|ECHEC|introuvable : %s" % ctx.config)
        return 2
    code, _, lignes = courir(ctx, a.mode, faire_lancer(ctx))
    print("\n".join(lignes))
    print("exit=%d" % code)
    return code


# ------------------------------------------------------------------ auto-test (simulacre)

def selftest():
    ok, total = [0], [0]

    def attendu(nom, cond):
        total[0] += 1
        ok[0] += int(bool(cond))
        print(("  OK    " if cond else "  ECHEC ") + nom)

    def h(heure, minute=0):
        return dt.datetime(2026, 12, 22, heure, minute, tzinfo=dt.timezone.utc)

    def epingle(brut):
        return {"sha16": sha256(brut)[:16], "octets": len(brut)}

    def bruts_registres(mutant=None):
        """Deux registres minimaux : 15 cles, 105 differences, 0 fr ; aucun texte recopie."""
        av, ac = {}, {}
        for i in range(15):
            g = "%08X-0000-4000-8000-%012d" % (i + 1, i + 1)
            f = "Text" if i < 8 else "Description"
            if i == 0:
                g, f = PRESERVE_2181
            for lang in LANGS:
                av[(g, f, lang)] = "avant-%d-%s" % (i, lang)
                ac[(g, f, lang)] = av[(g, f, lang)] if lang == "fr" else "actuel-%d-%s" % (i, lang)
        if mutant:
            mutant(av, ac)

        def rendre(cells):
            out = io.StringIO(newline="")
            w = csv.writer(out, lineterminator="\n")
            w.writerow(["entity_guid", "field"] + LANGS)
            for g, f in sorted({(g, f) for g, f, _ in cells}):
                w.writerow([g, f] + [cells[(g, f, lang)] for lang in LANGS])
            return out.getvalue().encode("utf-8")
        return rendre(av), rendre(ac)

    BRUT_AV, BRUT_AC = bruts_registres()
    BASE = {"outil": b"outil", "derive": b"derive", "export": b"export",
            "officiel": BRUT_AC, "course": b"course" * 7}
    URL_F = "https://github.com/Exemple/depot/issues/2472#issuecomment-111"
    URL_O = "https://github.com/Exemple/depot/issues/458#issuecomment-222"
    RESUMES = {"AVANT": "{'GARDE_OK': 105, 'IDENTIQUE': 15}", "POSEE": "{'IDENTIQUE': 120}"}
    TETES = {"AVANT": "GARDE OK -- la base vaut le registre d'avant",
             "POSEE": "DEJA POSEE -- les 120 cellule(s) valent le registre actuel"}
    BLANC_AVANT = (
        "registre: 676 lignes\n  FORCE: 105\nperimetre (--only-cell): 105 cellule(s)\n"
        "\nDRY-RUN: 105 ecriture(s) dimensionnees prevues (0 INSERT + 0 UPDATE + 105 ECRASEMENT(S) NOMME(S))"
        " + 0 REECRITURE(S) de base fr (FR_DRIFT non exclues). Aucune ecriture effectuee.\n"
        "VERDICT: plan coherent, pret pour --apply\n")
    BLANC_POSEE = (
        "  SKIP_SAME: 105\n\nDRY-RUN: 0 ecriture(s) dimensionnees prevues (0 INSERT + 0 UPDATE)"
        " + 0 REECRITURE(S) de base fr (FR_DRIFT non exclues). Aucune ecriture effectuee.\n"
        "VERDICT: plan coherent, pret pour --apply\n")
    POSE_OK = ("COMMIT OK: INSERT=0 UPDATE=0 FORCE=105 FR_UPDATE=0 ; relecture in-tx conforme ; #2181 identique ; #2182=7/7\n"
               "preservation APRES identique a AVANT: True\nVERDICT: apply termine — preservation OK\n")
    TEMOIN = {"AVANT": (0, "TEMOIN : AVANT (14 textes d'avant entiers, aucun nouveau)\n"),
              "APRES": (0, "TEMOIN : APRES (14 cles rendues, aucun ancien)\n"),
              "INCONCLU": (1, "TEMOIN : INCONCLU -- etat mixte\n")}

    def garde(phase):
        if phase == "ECHEC":
            return 1, "RESUME: {'GARDE_OK': 104, 'IDENTIQUE': 15, 'HORS_GARDE': 1} | cellules examinees: 120\nVERDICT: GARDE EN ECHEC\n"
        return 0, "RESUME: %s | cellules examinees: 120 | changees par P24-112: 105\nVERDICT: %s\n" % (
            RESUMES[phase], TETES[phase])

    def gh_corps(**changements):
        d = {"created_at": "2026-12-22T00:30:00Z", "body": "W2-85 : accord\n\n*ai-01*"}
        d.update(changements)
        return lambda args: (0, json.dumps(dict({"user": {"login": "compte-partage"}}, **d)))

    def gh_nominal(args):
        return 0, json.dumps({"user": {"login": "compte-partage"}, "created_at": "2026-12-22T00:30:00Z",
                              "body": "W2-85 : accord %s\n\n*ai-01*" % args[-1]})

    @contextlib.contextmanager
    def monde(etal=None, gh=None):
        e = {"phase": "AVANT", "http": TEMOIN["AVANT"], "http_apres": TEMOIN["AVANT"],
             "apply": (0, POSE_OK), "pose_reussie": True, "sauvegardes": True, "config_age_h": 3.0,
             "famille_modifiee": False, "journal_apply": False,
             "autr": {"lane": "myia-web2", "feu_vert": URL_F, "ordre": URL_O, "par": "ai-01"},
             "gh": gh or gh_nominal, "garde": garde, "blanc_avant": (0, BLANC_AVANT),
             "blanc_posee": (0, BLANC_POSEE), "absents": (), "sauvegardes_force": 105}
        e.update(etal or {})
        with tempfile.TemporaryDirectory(prefix="w285-simulacre-") as tmp:
            r = pathlib.Path(tmp)
            racine = r / "depot"
            (racine / "tools").mkdir(parents=True)
            (racine / "docs" / "dnn-localization").mkdir(parents=True)
            absents = set(e["absents"])
            for cle, rel in (("outil", OUTIL), ("derive", DERIVE), ("export", EXPORT), ("officiel", REG_REL)):
                if rel not in absents:
                    (racine / rel).write_bytes(e.get(cle + "_fichier", BASE[cle]))
            instruments = r / "instruments"
            instruments.mkdir()
            for nom in FAMILLE:
                if nom not in absents:
                    (instruments / nom).write_bytes(b"modifie" if (nom == MOI and e["famille_modifiee"])
                                                   else b"famille " + nom.encode("ascii"))
            config = r / "servi" / "DNNPlatform" / "web.config"
            config.parent.mkdir(parents=True)
            config.write_bytes(b"x" * 76373)
            vieux = (h(1) - dt.timedelta(hours=e["config_age_h"])).timestamp()
            os.utime(config, (vieux, vieux))
            dossier = r / "hors-depot"
            if e["journal_apply"]:
                dossier.mkdir()
                (dossier / "journal-apply-20260101T000000Z.json").write_text("{}", encoding="utf-8")
            autr = r / "autorisation.json"
            autr.write_text(json.dumps(e["autr"]), encoding="utf-8")
            reference = {"avant": epingle(BRUT_AV),
                         "fichiers": tuple((cle, rel, epingle(BASE[cle])) for cle, rel in
                                           (("outil", OUTIL), ("derive", DERIVE), ("export", EXPORT), ("officiel", REG_REL))),
                         "course": dict(epingle(BASE["course"]), lignes=676)}
            ctx = types.SimpleNamespace(
                racine=racine, instruments=instruments, config=config, dossier=dossier, lane="myia-web2",
                webconfig_size=76373, autorisation=autr, backup_dir=None, reference=reference,
                hote="myia-web2", maintenant=h(1), secret_vu=False, go=True, registre=None)
            yield ctx, e, []

    def ecrire_sauvegardes(d, force=105, fr=None):
        d.mkdir(parents=True, exist_ok=True)
        couple = [{"prior_value": "a", "new_value": "b"}]
        (d / "reinject-force-prior-s.json").write_text(json.dumps(couple * force), encoding="utf-8")
        if fr is not False:
            (d / "reinject-fr-prior-s.json").write_text(json.dumps([] if fr is None else couple * fr), encoding="utf-8")
        for nom in ("plan", "payload"):
            (d / ("reinject-%s-s.json" % nom)).write_text("{}", encoding="utf-8")
        (d / "reinject-result-s.json").write_text(json.dumps({"preservation_intact": True}), encoding="utf-8")
        return d

    def faux_lancer(e, appels):
        def lancer(args, cwd=None):
            args = [str(x) for x in args]
            appels.append(args)
            prog = pathlib.Path(args[0]).name
            noms = {pathlib.Path(x).name for x in args[1:]}
            if prog == "git":
                if "rev-parse" in args:
                    return 0, "0123456789abcdef0123456789abcdef01234567\n"
                if args[-1] == AVANT + ":" + REG_REL:
                    return 0, BRUT_AV.decode("utf-8")
                nom = args[-1].rsplit("/", 1)[-1]
                return (0, (b"famille " + nom.encode("ascii")).decode("ascii")) if nom in FAMILLE else (128, "")
            if prog == "gh":
                return e["gh"](args)
            if pathlib.Path(DERIVE).name in noms:
                sortie = pathlib.Path(args[-1])
                sortie.write_bytes(e.get("course_fichier", BASE["course"]))
                brut = sortie.read_bytes()
                return 0, "kept rows %d | output sha256 %s bytes %d\n" % (
                    e.get("course_lignes", 676), sha256(brut), len(brut))
            if GARDE in noms:
                return e["garde"](e["phase"])
            if HTTP in noms:
                nom = pathlib.Path(args[-1]).name
                return e["http_apres"] if "apres" in nom else e["http"]
            if pathlib.Path(OUTIL).name in noms:
                if "--apply" not in args:
                    return e["blanc_avant"] if e["phase"] == "AVANT" else e["blanc_posee"]
                d = pathlib.Path(args[args.index("--backup-dir") + 1])
                if e["sauvegardes"]:
                    ecrire_sauvegardes(d, e["sauvegardes_force"], e.get("sauvegardes_fr"))
                rc, texte = e["apply"]
                if e["pose_reussie"]:
                    e["phase"] = "POSEE"
                return rc, texte
            return 1, "programme inconnu : " + prog
        return lancer

    def appels_outil(appels):
        return [x for x in appels if pathlib.Path(OUTIL).name in {pathlib.Path(a).name for a in x[1:]}]

    def ecritures(appels):
        return [x for x in appels_outil(appels) if "--apply" in x]

    def une_pose(etal=None, muter=None, gh=None):
        with monde(etal, gh) as (ctx, e, appels):
            if muter:
                muter(ctx)
            code, J, _ = courir(ctx, "apply", faux_lancer(e, appels))
            J["journaux_apply"] = [json.loads(p.read_text(encoding="utf-8")).get("verdict")
                                   for p in sorted(ctx.dossier.glob("journal-apply-*.json"))] if ctx.dossier.is_dir() else []
            return code, J, ecritures(appels), ctx

    print("selftest 2472-w285-pose.py -- simulacre : aucune base, aucun reseau ; un depot git jetable")
    # Perimetre REEL, lu sur le depot de cet instrument.
    perimetre_depuis_blobs(pathlib.Path(__file__).resolve().parent.parent)
    REEL = (list(ONLY), list(FORCE))
    attendu("perimetre reel : 105 noms = 105 forces, 15 cles, 0 fr, 7 traductions #2181, aucun doublon",
            len(ONLY) == 105 and len(FORCE) == 105 and len(set(ONLY)) == 105 and set(FORCE) == set(ONLY)
            and len({x.split(":")[0] for x in ONLY}) == 15 and not any(x.endswith(":fr") for x in ONLY)
            and sum(x.startswith(PRESERVE_2181[0] + ":Text:") for x in ONLY) == 7)

    # Le perimetre lui-meme : chaque changement de forme refuse, sans qu'aucun nom ne soit derive.
    with tempfile.TemporaryDirectory(prefix="w285-perimetre-") as tmp:
        r = pathlib.Path(tmp)
        chemin = r / REG_REL
        chemin.parent.mkdir(parents=True)

        def git(*args_):
            return subprocess.run(["git", "-C", str(r), "-c", "init.defaultBranch=simulacre", "-c", "user.name=simulacre",
                                   "-c", "user.email=simulacre@example.invalid", "-c", "commit.gpgsign=false",
                                   "-c", "core.autocrlf=false", *args_], capture_output=True,
                                  env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
        git("init", "-q")

        def banc(nom, av, ac, attendu_refus, pin_avant=None):
            global ONLY, FORCE
            chemin.write_bytes(av)
            git("add", REG_REL)
            git("commit", "-q", "--allow-empty", "-m", "avant")
            chemin.write_bytes(ac)
            git("add", REG_REL)
            git("commit", "-q", "--allow-empty", "-m", "actuel")
            ref = {"avant": pin_avant or epingle(av),
                   "fichiers": (("outil", OUTIL, epingle(BASE["outil"])), ("derive", DERIVE, epingle(BASE["derive"])),
                                ("export", EXPORT, epingle(BASE["export"])), ("officiel", REG_REL, epingle(ac))),
                   "course": dict(epingle(BASE["course"]), lignes=676)}
            ONLY, FORCE = ["reste"], ["reste"]
            try:
                perimetre_depuis_blobs(r, ref, "HEAD^")
                err = ""
            except SystemExit as ex:
                err = str(ex)
            if attendu_refus is None:
                attendu(nom + " : 105 noms derives, 0 fr", not err and len(ONLY) == 105 and ONLY == FORCE and len(set(ONLY)) == 105)
            else:
                attendu(nom + " : REFUS (" + attendu_refus + ") et aucun nom", attendu_refus in err and ONLY == [] and FORCE == [])
            chemin.unlink()

        def change_fr(av, ac):
            ac[(PRESERVE_2181[0], "Text", "fr")] = "autre"

        def cle_en_plus(av, ac):
            for lang in LANGS:
                av[("99999999-0000-4000-8000-000000009999", "Text", lang)] = "a-" + lang
                ac[("99999999-0000-4000-8000-000000009999", "Text", lang)] = "n-" + lang

        def sans_2181(av, ac):
            for lang in LANGS:
                ac[(PRESERVE_2181[0], "Text", lang)] = av[(PRESERVE_2181[0], "Text", lang)]
            for lang in LANGS:
                av[("99999999-0000-4000-8000-000000009999", "Text", lang)] = "a-x-" + lang
                ac[("99999999-0000-4000-8000-000000009999", "Text", lang)] = "a-x-" + lang if lang == "fr" else "n-x-" + lang

        def vide(av, ac):
            ac[(PRESERVE_2181[0], "Text", "en")] = ""

        banc("nominal", BRUT_AV, BRUT_AC, None)
        banc("base fr changee", *bruts_registres(change_fr), "fr changees")
        banc("seizieme cle changee", *bruts_registres(cle_en_plus), "perimetre lu")
        banc("registres identiques", BRUT_AV, BRUT_AV, "perimetre lu 0 cles")
        banc("cellule videe au registre actuel", *bruts_registres(vide), "perimetre lu")
        banc("bloc #2181 hors perimetre", *bruts_registres(sans_2181), "bloc preserve #2181")
        banc("registre d'avant hors epingle", BRUT_AV, BRUT_AC, "epingle", pin_avant=epingle(BRUT_AV + b"\n"))
        ONLY[:], FORCE[:] = REEL

    code, J, ecrits, ctx = une_pose()
    attendu("pose nominale : exit 0, POSE OK", code == 0 and J["verdict"].startswith("POSE OK"))
    attendu("... l'outil est appele une seule fois avec --apply", len(ecrits) == 1)
    if ecrits:
        a = ecrits[0]
        attendu("... argv exact : 105 noms et 105 forces dans l'ordre, levier #2181 une fois, apply en fin",
                [a[i + 1] for i, x in enumerate(a) if x == "--only-cell"] == ONLY
                and [a[i + 1] for i, x in enumerate(a) if x == "--force"] == FORCE
                and a.count("--include-preserved-2181") == 1
                and a[a.index("--config") + 1] == str(ctx.config)
                and a[a.index("--registry") + 1].startswith(str(ctx.dossier))
                and a[-3] == "--apply" and a[-2] == "--backup-dir" and a[-1].startswith(str(ctx.dossier)))
        attendu("... aucun levier non prevu : fr-force, fr-exclude, fr-report, report-dir, app-map",
                not set(a) & INTERDITS)
    attendu("... journal : comptes 0/0/105/0, preservation True, verdict preservation OK",
            J["pose"]["comptes"] == COMPTES_POSE and J["pose"]["preservation"] == "True"
            and J["pose"]["verdict"] == "preservation OK" and J["pose"]["rollback"] is False)
    attendu("... sauvegardes : 105 valeurs d'avant nommees + 0 base fr (JSON vide present)",
            J["sauvegardes"]["force_prior"] == 105 and J["sauvegardes"]["fr_prior"] == 0
            and J["sauvegardes"]["preservation_intact"] is True and J["sauvegardes"]["ok"])
    etats = {p["porte"]: p["etat"] for p in J["portes"]}
    attendu("... controles d'apres : garde DEJA POSEE, 105 SKIP_SAME ; temoin AVANT informatif, pas bloquant",
            etats.get("garde_apres") == "OK" and etats.get("blanc_apres") == "OK"
            and etats.get("sauvegardes") == "OK" and etats.get("temoin_apres") == "INFORMATIF")
    attendu("... journal ecrit sur disque (journal-apply-*.json) et relu avec son verdict",
            len(J["journaux_apply"]) == 1 and str(J["journaux_apply"][0]).startswith("POSE OK"))

    with monde() as (ctx, e, appels):
        faux = faux_lancer(e, appels)
        c1, _, _ = courir(ctx, "apply", faux)
        n1 = len(ecritures(appels))
        c2, J2, _ = courir(ctx, "apply", faux)
        attendu("une seconde pose dans le meme dossier est refusee AVANT tout nouvel apply",
                c1 == 0 and c2 == 2 and n1 == 1 and len(ecritures(appels)) == 1
                and "journal" in [p["porte"] for p in J2["portes"] if p["etat"] != "OK"]
                and J2["verdict"].startswith("REFUS"))

    with monde() as (ctx, e, appels):
        faux = faux_lancer(e, appels)
        c1, J1, _ = courir(ctx, "blanc", faux)
        attendu("blanc seul : exit 0, BLANC OK, aucun apply", c1 == 0 and J1["verdict"].startswith("BLANC OK")
                and not ecritures(appels))
        n_avant = len(appels_outil(appels))
        c2, J2, _ = courir(ctx, "check", faux)
        attendu("check seul : exit 0, CHECK OK ; l'outil est appele une fois de plus, jamais --apply",
                c2 == 0 and J2["verdict"].startswith("CHECK OK") and len(appels_outil(appels)) == n_avant + 1
                and not ecritures(appels))

    for nom, etal, muter, porte_attendue, gh in (
        ("sans --go", None, lambda c: setattr(c, "go", False), "go", None),
        ("hote different", None, lambda c: setattr(c, "hote", "autre-siege"), "hote", None),
        ("dossier dans le depot", None, lambda c: setattr(c, "dossier", c.racine / ".tmp" / "journal"), "dossier", None),
        ("dossier dans l'arbre servi", None, lambda c: setattr(c, "dossier", c.config.parent / "journal"), "dossier", None),
        ("hors fenetre, 05:00Z", None, lambda c: setattr(c, "maintenant", h(5)), "fenetre", None),
        ("hors fenetre, 23:59Z", None, lambda c: setattr(c, "maintenant", h(23, 59)), "fenetre", None),
        ("autorisation absente", None, lambda c: setattr(c, "autorisation", None), "autorisation", None),
        ("autorisation d'une autre lane", {"autr": {"lane": "autre", "feu_vert": URL_F, "ordre": URL_O, "par": "ai-01"}},
         None, "autorisation", None),
        ("feu vert sans URL de commentaire", {"autr": {"lane": "myia-web2", "feu_vert": "oui", "ordre": URL_O, "par": "ai-01"}},
         None, "autorisation", None),
        ("gh en echec : refuse ferme", None, None, "autorisation", lambda args: (1, "gh: quota")),
        ("gh sans JSON", None, None, "autorisation", lambda args: (0, "pas du json")),
        ("commentaire non signe par la lane attendue", None, None, "autorisation", gh_corps(body="W2-85 : accord\n\n*autre*")),
        ("commentaire qui ne nomme pas le grain", None, None, "autorisation", gh_corps(body="Accord\n\n*ai-01*")),
        ("feu vert de plus de 48 h", None, None, "autorisation", gh_corps(created_at="2026-12-18T00:30:00Z")),
        ("feu vert date dans le futur", None, None, "autorisation", gh_corps(created_at="2026-12-22T03:00:00Z")),
        ("pose deja journalisee", {"journal_apply": True}, None, "journal", None),
        ("outil de reinjection modifie", {"outil_fichier": b"autre"}, None, "fichiers", None),
        ("registre officiel modifie", {"officiel_fichier": b"autre"}, None, "fichiers", None),
        ("registre derive different", {"course_fichier": b"autre course"}, None, "registre", None),
        ("famille modifiee depuis HEAD", {"famille_modifiee": True}, None, "versionnement", None),
        ("outil de reinjection absent du disque", {"absents": (OUTIL,)}, None, "fichiers", None),
        ("garde absente du disque", {"absents": (GARDE,)}, None, "versionnement", None),
        ("web.config : autre taille", None, lambda c: setattr(c, "webconfig_size", 76372), "webconfig", None),
        ("web.config : taille non fournie", None, lambda c: setattr(c, "webconfig_size", None), "webconfig", None),
        ("web.config touche il y a 10 minutes", {"config_age_h": 1 / 6}, None, "webconfig", None),
        ("garde en echec", {"phase": "ECHEC"}, None, "garde", None),
        ("garde : deja posee", {"phase": "POSEE"}, None, "garde", None),
        ("garde : exit 1", {"garde": lambda phase: (1, garde(phase)[1])}, None, "garde", None),
        ("temoin HTTP INCONCLU", {"http": TEMOIN["INCONCLU"]}, None, "temoin", None),
        ("temoin HTTP APRES", {"http": TEMOIN["APRES"]}, None, "temoin", None),
        ("blanc : 104 ecrasements", {"blanc_avant": (0, BLANC_AVANT.replace("FORCE: 105", "FORCE: 104"))}, None, "blanc", None),
        ("blanc : un conflit non arbitre", {"blanc_avant": (0, BLANC_AVANT.replace("FORCE: 105", "FORCE: 104\n  CONFLICT: 1"))},
         None, "blanc", None),
        ("blanc : verdict ECHEC", {"blanc_avant": (1, BLANC_AVANT.replace("plan coherent, pret pour --apply", "ECHEC"))},
         None, "blanc", None),
        ("blanc : 7 traductions ecartees faute du levier",
         {"blanc_avant": (1, BLANC_AVANT.replace("FORCE: 105", "FORCE: 98\n  SKIP_PRESERVED_2181: 7").replace(
             "plan coherent, pret pour --apply", "ECHEC (7 cellule(s) ecartee(s))"))}, None, "blanc", None),
        ("blanc : 105 forces et 1 base fr non prevue",
         {"blanc_avant": (0, BLANC_AVANT.replace("  FORCE: 105", "  FORCE: 105\n  FR_DRIFT: 1"))}, None, "blanc", None),
        ("blanc : une cellule sans entite resolue",
         {"blanc_avant": (0, BLANC_AVANT.replace("  FORCE: 105", "  FORCE: 105\n  MISSING_ENTITY_OR_FIELD: 1"))}, None, "blanc", None),
        ("registre derive : 675 lignes au lieu de 676", {"course_lignes": 675}, None, "registre", None),
    ):
        code, J, ecrits, _ = une_pose(etal, muter, gh)
        faibles = [p["porte"] for p in J["portes"] if p["etat"] != "OK"]
        attendu("refuse sans ecrire : " + nom,
                code == 2 and porte_attendue in faibles and not ecrits and J["verdict"].startswith("REFUS"))

    with monde() as (ctx, e, appels):
        ctx.dossier = ctx.config.parent / "journal"
        code, J, _ = courir(ctx, "check", faux_lancer(e, appels))
        attendu("check refuse d'ecrire dans l'arbre servi : exit 2 et rien de cree",
                code == 2 and not ctx.dossier.exists() and J["verdict"].startswith("REFUS"))

    for heure, minute in ((0, 0), (4, 59)):
        code, _, ecrits, _ = une_pose(muter=lambda c: setattr(c, "maintenant", h(heure, minute)),
                                     gh=gh_corps(created_at="2026-12-21T22:00:00Z"))
        attendu("dans la fenetre (%02d:%02dZ) la pose passe" % (heure, minute), code == 0 and len(ecrits) == 1)
    code, _, ecrits, _ = une_pose(gh=gh_corps(created_at="2026-12-20T02:00:00Z"))
    attendu("feu vert de 47 h : accepte (borne 48 h)", code == 0 and len(ecrits) == 1)

    for nom, sortie, pose_reussie in (
        ("COMMIT OK avec FORCE=104", (0, POSE_OK.replace("FORCE=105", "FORCE=104")), True),
        ("COMMIT OK avec FR_UPDATE=1", (0, POSE_OK.replace("FR_UPDATE=0", "FR_UPDATE=1")), True),
        ("ligne COMMIT OK absente", (0, "VERDICT: apply termine — preservation OK\n"), False),
        ("ROLLBACK", (1, "VERDICT: ECHEC apply (ROLLBACK)\n"), False),
        ("preservation non intacte", (0, POSE_OK.replace(": True", ": False")), True),
        ("verdict a qualifier", (0, POSE_OK.replace("preservation OK", "PRESERVATION A QUALIFIER")), True),
        ("exit 1 avec ligne COMMIT OK", (1, POSE_OK), True),
    ):
        code, J, ecrits, _ = une_pose({"apply": sortie, "pose_reussie": pose_reussie})
        attendu("pose lancee, issue non conforme, jamais rejouee : " + nom,
                code == 3 and len(ecrits) == 1 and J["verdict"].startswith("POSE NON CONFORME"))

    code, J, ecrits, _ = une_pose({"sauvegardes": False})
    attendu("COMMIT OK mais sauvegardes absentes : pose COMMITEE, controle apres non conforme, exit 3",
            code == 3 and len(ecrits) == 1 and J["verdict"].startswith("POSE COMMITEE"))
    code, J, ecrits, _ = une_pose({"sauvegardes_force": 104})
    attendu("COMMIT OK mais 104 valeurs d'avant au lieu de 105 : pose COMMITEE, controle apres non conforme",
            code == 3 and len(ecrits) == 1 and "sauvegardes" in J["verdict"])
    code, J, ecrits, _ = une_pose({"sauvegardes_fr": 1})
    attendu("COMMIT OK mais une base fr sauvegardee (alors que 0 etait attendue) : exit 3",
            code == 3 and len(ecrits) == 1 and "sauvegardes" in J["verdict"])
    code, J, ecrits, _ = une_pose({"sauvegardes_fr": False})
    attendu("COMMIT OK mais le JSON fr-prior vide est absent : exit 3, jamais 0 par defaut",
            code == 3 and len(ecrits) == 1 and "sauvegardes" in J["verdict"]
            and J["sauvegardes"]["fr_prior"] is None)
    code, J, ecrits, _ = une_pose({"blanc_posee": (0, BLANC_POSEE.replace("  SKIP_SAME: 105", "  SKIP_SAME: 104\n  CONFLICT: 1"))})
    attendu("COMMIT OK mais une operation demeure au controle d'apres : pose COMMITEE, exit 3",
            code == 3 and len(ecrits) == 1 and "blanc_apres" in J["verdict"])

    with monde() as (ctx, e, appels):
        e["phase"] = "POSEE"
        code, J, _ = courir(ctx, "apres", faux_lancer(e, appels))
        attendu("apres sans --backup-dir : exit 1, sauvegardes NON MESURE, jamais APRES OK",
                code == 1 and {p["porte"]: p["etat"] for p in J["portes"]}.get("sauvegardes") == "NON MESURE"
                and J["verdict"].startswith("NON CONFORME (sauvegardes)") and not ecritures(appels))
    with monde() as (ctx, e, appels):
        e["phase"] = "POSEE"
        ctx.backup_dir = ecrire_sauvegardes(ctx.dossier / "sauvegardes")
        code, J, _ = courir(ctx, "apres", faux_lancer(e, appels))
        attendu("apres, pose en place et --backup-dir : exit 0, APRES OK, temoin AVANT informatif, aucun apply",
                code == 0 and J["verdict"].startswith("APRES OK") and J["sauvegardes"]["ok"]
                and {p["porte"]: p["etat"] for p in J["portes"]}.get("temoin_apres") == "INFORMATIF"
                and not ecritures(appels))
    with monde() as (ctx, e, appels):
        e["phase"] = "POSEE"
        ctx.backup_dir = ecrire_sauvegardes(ctx.dossier / "sauvegardes", force=104)
        code, J, _ = courir(ctx, "apres", faux_lancer(e, appels))
        attendu("apres, 104 valeurs d'avant au lieu de 105 : exit 1, NON CONFORME (sauvegardes)",
                code == 1 and J["verdict"].startswith("NON CONFORME (sauvegardes)")
                and J["sauvegardes"]["force_prior"] == 104)
    with monde() as (ctx, e, appels):
        e["phase"] = "POSEE"
        ctx.backup_dir = ctx.dossier / "sauvegardes-absentes"
        code, J, _ = courir(ctx, "apres", faux_lancer(e, appels))
        attendu("apres, dossier --backup-dir absent : exit 1, NON CONFORME (sauvegardes)",
                code == 1 and J["verdict"].startswith("NON CONFORME (sauvegardes)") and J["sauvegardes"]["fichiers"] == [])
    with monde() as (ctx, e, appels):
        code, J, _ = courir(ctx, "apres", faux_lancer(e, appels))
        attendu("apres, rien pose : exit 1, NON CONFORME (garde)", code == 1 and "garde" in J["verdict"])
    with monde() as (ctx, e, appels):
        e["phase"] = "POSEE"
        code, J, _ = courir(ctx, "check", faux_lancer(e, appels))
        attendu("check : une garde deja posee n'est pas la garde attendue avant pose (exit 1)",
                code == 1 and "garde" in J["verdict"])
    with monde() as (ctx, e, appels):
        BLOQUANTES["check"] += ("porte_jamais_emise",)
        try:
            code, J, _ = courir(ctx, "check", faux_lancer(e, appels))
        finally:
            BLOQUANTES["check"] = BLOQUANTES["check"][:-1]
        attendu("lecture seule : une porte bloquante non emise est nommee, jamais un OK",
                code == 1 and J["verdict"].startswith("NON CONFORME (porte_jamais_emise)"))
    BLOQUANTES["apply"] += ("porte_jamais_emise",)
    try:
        code, J, ecrits, _ = une_pose()
    finally:
        BLOQUANTES["apply"] = BLOQUANTES["apply"][:-1]
    attendu("apply : une porte bloquante non emise apres commit -- pose COMMITEE, exit 3, nommee",
            code == 3 and len(ecrits) == 1 and "porte_jamais_emise" in J["verdict"])

    with monde({"famille_modifiee": True}) as (ctx, e, appels):
        code, J, _ = courir(ctx, "blanc", faux_lancer(e, appels))
        attendu("blanc : instruments non committees -> NON CONFORME (versionnement), aucun apply",
                code == 1 and "versionnement" in J["verdict"] and not ecritures(appels))

    attendu("le balayage ne se signale pas lui-meme : la source du lanceur ne porte aucun motif secret",
            motifs_secrets(pathlib.Path(__file__).read_text(encoding="utf-8")) == [])

    with monde() as (ctx, e, appels):
        ctx.appels = []
        lancer = faire_lancer(ctx)
        rc, _ = lancer([sys.executable, "-X", "utf8", "-c", "print('Pass' + 'word=zut')"])
        journaux = " ".join(p.read_text(encoding="utf-8") for p in ctx.dossier.glob("*.log"))
        attendu("balayage : une sortie qui porte un secret n'est pas conservee",
                ctx.secret_vu and "zut" not in journaux and ctx.appels[0]["motifs_secret"] == ["password"] and rc == 0)
        lancer([sys.executable, "-X", "utf8", "-c", "print('Data ' + 'Source=SERVEUR;User ' + 'ID=nom;Pass' + 'word=cle')"])
        attendu("balayage : une chaine de connexion est vue par ses mots-cles, jamais par ses valeurs",
                ctx.appels[1]["motifs_secret"] == ["data source", "password", "user id"])
        journal = json.dumps([a["motifs_secret"] for a in ctx.appels]) + journaux
        attendu("... aucune valeur de la chaine ne se retrouve dans les journaux conserves",
                not any(v in journal for v in ("SERVEUR", "ID=nom", "word=cle")))

    with tempfile.TemporaryDirectory(prefix="w285-git-") as tmp:
        g = pathlib.Path(tmp)
        racine = g / "depot"
        (racine / "tools").mkdir(parents=True)
        for nom in FAMILLE:
            (racine / "tools" / nom).write_bytes(b"famille " + nom.encode("ascii") + b"\n")

        def git(*args_):
            return subprocess.run(["git", "-C", str(racine), "-c", "init.defaultBranch=simulacre", "-c", "user.name=simulacre",
                                   "-c", "user.email=simulacre@example.invalid", "-c", "commit.gpgsign=false",
                                   "-c", "core.autocrlf=false", *args_], capture_output=True,
                                  env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
        git("init", "-q")
        git("add", "tools")
        git("commit", "-q", "-m", "simulacre")
        ctx = types.SimpleNamespace(racine=racine, instruments=racine / "tools", dossier=g / "journal",
                                    maintenant=h(1), secret_vu=False)
        lancer = faire_lancer(ctx)
        etat, mesure = porte_versionnement(ctx, lancer)
        attendu("versionnement par le lanceur REEL sur un depot committe : les trois instruments valent HEAD",
                etat == "OK" and mesure.count("=OK") == 3 and not ctx.secret_vu)
        (racine / "tools" / MOI).write_bytes(b"famille modifie\n")
        etat, mesure = porte_versionnement(ctx, lancer)
        attendu("... un instrument modifie apres le commit : ECHEC, l'instrument est nomme",
                etat == "ECHEC" and MOI + "=MODIFIE" in mesure and GARDE + "=OK" in mesure)
        (racine / "tools" / GARDE).unlink()
        etat, mesure = porte_versionnement(ctx, lancer)
        attendu("... un instrument absent du disque : ECHEC nomme, sans exception",
                etat == "ECHEC" and GARDE + "=ABSENT_DU_DISQUE" in mesure)

    print("SELFTEST: %d/%d OK" % (ok[0], total[0]))
    return 0 if ok[0] == total[0] else 1


if __name__ == "__main__":
    sys.exit(main())