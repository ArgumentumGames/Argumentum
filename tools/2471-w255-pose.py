#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-55 (#2471) -- lanceur borne de la pose de l'article 6 par l'outil de reinjection (#2181).

La pose ecrit 16 cellules de l'entite 8EC968E1 dans la base servie : les 7 traductions de
`Teaser` et les 7 de `Content` (ecrasements nommes, `--force`) et les 2 bases `fr` qu'elles
suivent (`FR_DRIFT`). Ce lanceur ne decide rien et n'ecrit jamais lui-meme : il REFUSE tant
qu'une porte n'est pas mesuree OK ; l'outil ecrit, seul, en une transaction, apres avoir
sauvegarde les valeurs d'avant.

  check     lecture seule -- les portes mesurables et l'essai a blanc de l'outil (--only-cell x16,
            --force x14, sans --apply : des SELECT sur la base servie)
  blanc     les memes portes ; versionnement, temoin et essai a blanc y sont bloquants aussi
  apply     toutes les portes, l'essai a blanc, puis --apply ; exige --go, --autorisation et
            --webconfig-size ; journalise ; une seule pose par dossier de journal
  apres     lecture seule -- garde, essai a blanc, sauvegardes, temoin HTTP ; exige --backup-dir
  selftest  hors ligne -- un simulacre exerce chaque porte et le chemin d'ecriture

Une porte bloquante du mode qui n'est pas mesuree -- emise NON MESURE, ou pas emise du tout --
vaut un verdict NON CONFORME : une mesure absente ne vaut jamais un OK.

Le lanceur verifie la FORME du feu vert (deux commentaires qui existent, signes par la lane
attendue, qui nomment le grain, de moins de 48 h) ; la lane lit le FOND. La chaine de
connexion n'est jamais lue ici : l'outil et la garde la lisent dans le web.config servi.
Chaque sortie est balayee avant d'etre conservee ; seuls comptes, longueurs et empreintes
s'impriment.

usage : 2471-w255-pose.py <check|blanc|apply> --config <web.config servi>
        --hors-depot <dossier de journal> --lane <myia-web2> [--webconfig-size N]
        [--autorisation <json> --go]
        2471-w255-pose.py apres <meme arguments> --backup-dir <dossier laisse par apply>
        2471-w255-pose.py selftest
"""
import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import socket
import subprocess
import sys
import tempfile
import types

GUID6 = "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF"
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
ONLY = [f"{GUID6}:{champ}:{lang}" for lang in LANGS for champ in ("Teaser", "Content")]
FORCE = [cle for cle in ONLY if not cle.endswith(":fr")]
OUTIL = "tools/458-eav-reinject.py"
DERIVE = "tools/458-derive-run-registry.py"
EXPORT = "tools/458-eav-content-export.py"
REG_REL = "docs/dnn-localization/eav-content.csv"
GARDE, HTTP, MOI = "2471-w255-garde.py", "2471-w255-http.py", "2471-w255-pose.py"
FAMILLE = (GARDE, HTTP, MOI)
PREFIXES = ("reinject-force-prior-", "reinject-fr-prior-", "reinject-plan-",
            "reinject-payload-", "reinject-result-")
ATTENDU = {"AVANT": {"FORCE": 14, "FR_DRIFT": 2}, "POSEE": {"SKIP_SAME": 14, "FR_SAME": 2}}
COMPTES_POSE = {"INSERT": 0, "UPDATE": 0, "FORCE": 14, "FR_UPDATE": 2}
FENETRE = (0, 5)             # heures UTC, borne finale exclue
AGE_MIN_CONFIG_H = 2         # le web.config n'a pas ete touche dans ce tick
AGE_MAX_FEU_VERT_H = 48
# Un MOT-CLE suivi de « = » (syntaxe d'une chaine de connexion), ou la balise machineKey du
# web.config. Seul le mot-cle est nomme dans le journal, jamais ce qui suit le signe egal.
SECRET = re.compile(r"(?i)\b(password|pwd|user\s*id|uid|data\s*source)\s*=|<machine\s*key")
COMPTES = re.compile(r"^  ([A-Z][A-Z_0-9]*): (\d+)\s*$", re.M)   # une ligne `  <OPERATION>: <n>` de l'outil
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
# Empreintes des BLOBS (git show HEAD:<chemin>) et du registre de course derive, lues sur
# fbae47ec le 2026-12-13, puis re-lues sur 981b126f le 2026-12-18, apres la fusion de P24-120
# (#2618), puis sur ffc6261d le 2026-12-20, apres la fusion de P24-112 (#2639) : derive, officiel
# et course ont bouge a chaque fois, outil et export sont inchanges. Un outil, un registre ou une
# derivation qui change est un nouveau plan : la porte refuse, l'essai a blanc se republie.
REFERENCE = {
    "fichiers": (
        ("outil", OUTIL, {"sha16": "dedc48d5d48e8c46", "octets": 108740}),
        ("derive", DERIVE, {"sha16": "3ad4d9463ca14b5e", "octets": 20988}),
        ("export", EXPORT, {"sha16": "1719ac7c02f968bc", "octets": 36317}),
        ("officiel", REG_REL, {"sha16": "eb0800b4a1db0a1f", "octets": 1195433}),
    ),
    "course": {"sha16": "02bef4584974a376", "octets": 1192822, "lignes": 676},
}


# ------------------------------------------------------------------ communs

def sha256(brut):
    return hashlib.sha256(brut).hexdigest()


def normalise(brut):
    return brut.replace(b"\r\n", b"\n")


def conforme(brut, pin):
    """Vrai si empreinte ET taille valent l'epingle, octets bruts ou retour a la ligne pres."""
    return any(sha256(b)[:16] == pin["sha16"] and len(b) == pin["octets"]
               for b in (brut, normalise(brut)))


def sous(chemin, racine):
    """Vrai quand `chemin` est dans `racine` -- ou ne peut pas etre resolu : on ne sait pas."""
    try:
        pathlib.Path(chemin).resolve().relative_to(pathlib.Path(racine).resolve())
    except ValueError:
        return False
    except OSError:
        return True
    return True


def lire(chemin):
    """Octets du fichier, ou None s'il est absent ou illisible : la porte refuse, elle ne plante pas."""
    try:
        return chemin.read_bytes()
    except OSError:
        return None


def motifs_secrets(texte):
    """Les mots-cles vus, jamais ce qui suit le signe egal."""
    return sorted({(m.group(1) or "machineKey").lower() for m in SECRET.finditer(texte)})


def ecrire(chemin, texte):
    """En deux temps : un echec apres l'ouverture ne laisse pas un fichier vide."""
    chemin.parent.mkdir(parents=True, exist_ok=True)
    tmp = chemin.with_name(chemin.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(texte.encode("utf-8"))
    os.replace(tmp, chemin)


def verdict_de(texte):
    m = VERDICT.search(texte)
    return m.group(1).strip() if m else ""


def args_outil(ctx):
    """La ligne EXACTE de l'outil : config, registre derive, 16 noms, 14 forces. Rien d'autre."""
    args = [sys.executable, "-X", "utf8", "-I", str(ctx.racine / OUTIL),
            "--config", str(ctx.config), "--registry", str(ctx.registre)]
    for cle in ONLY:
        args += ["--only-cell", cle]
    for cle in FORCE:
        args += ["--force", cle]
    return args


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
    """Les trois fichiers de la famille valent HEAD, retour a la ligne pres."""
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
    """Le registre de course derive A L'INSTANT vaut l'epingle : lignes, taille, empreinte."""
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
    sha = sha256(brut)[:16]
    mtime = dt.datetime.fromtimestamp(st.st_mtime, dt.timezone.utc)
    age_h = (ctx.maintenant - mtime).total_seconds() / 3600
    mesure = "octets=%d/%s sha256=%s mtime=%s age_h=%.1f" % (
        st.st_size, ctx.webconfig_size, sha, mtime.strftime("%Y-%m-%dT%H:%M:%SZ"), age_h)
    if ctx.webconfig_size is None:
        return "NON MESURE", "--webconfig-size absent | " + mesure
    ok = st.st_size == ctx.webconfig_size and age_h >= AGE_MIN_CONFIG_H
    return ("OK" if ok else "ECHEC"), mesure


def porte_garde(ctx, lancer, attendu):
    """attendu : AVANT (GARDE OK, 16 + 11) ou POSEE (DEJA POSEE, 27)."""
    rc, texte = lancer([sys.executable, "-X", "utf8", "-I", str(ctx.instruments / GARDE),
                        str(ctx.racine), str(ctx.config)])
    tete = verdict_de(texte).split(" --")[0]
    r = re.search(r"^RESUME: (\{[^}]*\}) \| cellules examinees: (\d+)", texte, re.M)
    veut = {"AVANT": ("GARDE OK", 16, 11), "POSEE": ("DEJA POSEE", 0, 27)}[attendu]
    comptes = {}
    if r:
        for cle in ("GARDE_OK", "IDENTIQUE", "HORS_GARDE", "ABSENT_BASE", "NULL_BASE", "HORS_REGISTRE"):
            m = re.search(r"'%s': (\d+)" % cle, r.group(1))
            if m:
                comptes[cle] = int(m.group(1))
    ok = (rc == 0 and tete == veut[0] and r is not None and r.group(2) == "27"
          and comptes.get("GARDE_OK", 0) == veut[1] and comptes.get("IDENTIQUE", 0) == veut[2]
          and sum(comptes.values()) == 27)
    return ("OK" if ok else "ECHEC"), "%s | %s sur %s cellules | exit=%d" % (
        tete or "sans verdict", r.group(1) if r else "sans resume", r.group(2) if r else "?", rc)


def porte_temoin(ctx, lancer, sortie):
    rc, texte = lancer([sys.executable, "-X", "utf8", "-I", str(ctx.instruments / HTTP),
                        str(ctx.racine), str(sortie)])
    m = re.search(r"^TEMOIN : (\w+)", texte, re.M)
    tete = m.group(1) if m else "absent"
    return ("OK" if rc == 0 and tete == "AVANT" else "ECHEC"), "%s | exit=%d" % (tete, rc)


def porte_blanc(ctx, lancer, attendu):
    """L'essai a blanc de l'outil sur le perimetre EXACT (SELECT seulement).

    L'outil imprime une ligne `  <OPERATION>: <n>` par operation de son plan, et aucune
    pour une operation absente : la porte exige l'EGALITE du dictionnaire entier. Une
    operation non prevue (INSERT, CONFLICT, cellule sans entite resolue) se lit ici,
    avant toute ecriture.
    """
    rc, texte = lancer(args_outil(ctx), cwd=ctx.dossier)
    lus = {k: int(v) for k, v in COMPTES.findall(texte)}
    verdict = verdict_de(texte)
    ok = rc == 0 and lus == ATTENDU[attendu]
    if attendu == "AVANT":
        ok = ok and verdict == "plan coherent, pret pour --apply"
    return ("OK" if ok else "ECHEC"), "comptes=%s attendu=%s | verdict=%s | exit=%d" % (
        lus, ATTENDU[attendu], verdict[:48], rc)


def porte_autorisation(ctx, lancer):
    """FORME du feu vert ; le fond se lit. Un echec de gh n'est pas un accord."""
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
        ok = c["signature"] == signe and "w2-55" in c["corps"] and 0 <= age_h <= AGE_MAX_FEU_VERT_H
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
    """Ce que l'outil a laisse dans --backup-dir ; les valeurs d'avant ne sont jamais lues ici."""
    inv = {"fichiers": [], "presents": [], "force_prior": 0, "fr_prior": 0, "preservation_intact": None}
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
            inv["fr_prior"] = sum(1 for e in data if e.get("prior_value") and e.get("new_value"))
        if isinstance(data, dict) and p.name.startswith("reinject-result-"):
            inv["preservation_intact"] = data.get("preservation_intact")
    inv["ok"] = (sorted(set(inv["presents"])) == sorted(PREFIXES) and inv["force_prior"] == 14
                 and inv["fr_prior"] == 2 and inv["preservation_intact"] is True)
    return inv


def porte_sauvegardes(dossier):
    inv = inventaire(dossier)
    absents = sorted(set(PREFIXES) - set(inv["presents"]))
    return ("OK" if inv["ok"] else "ECHEC"), \
        "fichiers=%d | valeurs d'avant : force=%d/14, fr=%d/2 | preservation_intact=%s | absents=%s" % (
            len(inv["fichiers"]), inv["force_prior"], inv["fr_prior"], inv["preservation_intact"], absents)


# ------------------------------------------------------------------ course

def courir(ctx, mode, lancer):
    """Rend (code, journal, lignes). 0 : conforme ; 1 : non conforme (rien a ecrire) ;
    2 : refus, rien n'ecrit ; 3 : --apply lance, issue a qualifier -- ne rien rejouer."""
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
        """Portes bloquantes du mode que la passe n'a pas emises : faibles() ne voit que les portes emises."""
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
    porte("temoin", porte_temoin(ctx, lancer, ctx.dossier / ("temoin-http-%s.json" % stamp)))
    porte("blanc", porte_blanc(ctx, lancer, "POSEE" if mode == "apres" else "AVANT"))
    if mode == "apres":
        if ctx.backup_dir is None:
            porte("sauvegardes", ("NON MESURE", "--backup-dir absent : les valeurs d'avant n'ont pas ete regardees"))
        else:
            J["sauvegardes"] = inventaire(ctx.backup_dir)
            porte("sauvegardes", porte_sauvegardes(ctx.backup_dir))

    # En apply, garde_apres, blanc_apres et sauvegardes ne sont emises qu'apres l'ecriture.
    manquantes = non_mesurees() if mode != "apply" else []
    if faibles() or manquantes:
        motif = ", ".join(faibles() + manquantes)
        if mode == "apply":
            return fin(2, "REFUS -- rien n'ecrit (%s)" % motif, "refus")
        return fin(1, "NON CONFORME (%s) -- rien n'ecrit" % motif, mode)
    if mode == "check":
        return fin(0, "CHECK OK -- portes mesurables OK, rien n'ecrit", "check")
    if mode == "blanc":
        return fin(0, "BLANC OK -- plan coherent, pret pour --apply ; rien n'ecrit", "blanc")
    if mode == "apres":
        return fin(0, "APRES OK -- garde DEJA POSEE, plus rien a ecrire ; rien n'ecrit", "apres")

    # apply : toutes les portes sont OK, l'outil est appele une fois, seul.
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
    J["sauvegardes"] = inventaire(sauvegardes)
    porte("sauvegardes", porte_sauvegardes(sauvegardes))
    if faibles() or non_mesurees():
        return fin(3, "POSE COMMITEE, CONTROLE APRES NON CONFORME (%s) -- ne rien rejouer : lire le journal"
                     % ", ".join(faibles() + non_mesurees()), "apply")
    return fin(0, "POSE OK -- COMMIT OK 0/0/14/2, preservation intacte, valeurs d'avant 14 + 2, garde DEJA POSEE", "apply")


def faire_lancer(ctx):
    """Le lanceur reel : chaque sortie est balayee AVANT d'etre conservee."""
    n = [0]
    ctx.appels = []

    def lancer(args, cwd=None):
        n[0] += 1
        p = subprocess.run([str(a) for a in args], cwd=None if cwd is None else str(cwd), capture_output=True)
        # Rien n'est insere entre les deux flux : une porte compare ces octets a un fichier.
        texte = (p.stdout + p.stderr).decode("utf-8", "replace")
        motifs = motifs_secrets(texte)
        sain = texte if not motifs else "<sortie non conservee : %d motif(s) secret>" % len(motifs)
        if motifs:
            ctx.secret_vu = True
        ctx.appels.append({"n": n[0], "argv": [str(a) for a in args], "exit": p.returncode, "octets": len(texte),
                           "motifs_secret": motifs, "sha256": sha256(sain.encode("utf-8"))[:16]})
        # Nomme par le script appele, pas par l'interpreteur : tous sont python.exe.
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
        description="W2-55 (#2471) : lanceur borne de la pose de l'article 6. Aucune porte, aucune ecriture.",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("check", "blanc", "apply", "apres", "selftest"))
    ap.add_argument("--config", help="web.config servi : l'outil et la garde y lisent la chaine de connexion")
    ap.add_argument("--hors-depot", dest="hors_depot",
                    help="dossier du journal, du registre derive et des sauvegardes ; jamais dans l'arbre servi")
    ap.add_argument("--lane", help="lane attendue sur ce siege")
    ap.add_argument("--webconfig-size", dest="webconfig_size", type=int,
                    help="taille attendue du web.config servi, en octets (apply)")
    ap.add_argument("--autorisation", help="JSON : lane, feu_vert, ordre, par (apply)")
    ap.add_argument("--backup-dir", dest="backup_dir",
                    help="dossier laisse par apply -- requis en apres : sans lui, la porte sauvegardes n'est "
                         "pas mesuree et le verdict n'est pas APRES OK")
    ap.add_argument("--go", action="store_true", help="autorise le lanceur a appeler --apply (apply)")
    ap.add_argument("--racine", help="racine du depot (defaut : le parent de tools/)")
    ap.add_argument("--instruments", help="dossier des instruments 2471-w255-*.py (defaut : celui de ce fichier)")
    a = ap.parse_args(argv)
    if a.mode == "selftest":
        return selftest()
    manques = [nom for nom, valeur in (("--config", a.config), ("--hors-depot", a.hors_depot), ("--lane", a.lane))
               if not valeur]
    if manques:
        ap.error("arguments requis : " + ", ".join(manques))
    ici = pathlib.Path(__file__).resolve().parent
    ctx = types.SimpleNamespace(
        racine=pathlib.Path(a.racine).resolve() if a.racine else ici.parent,
        instruments=pathlib.Path(a.instruments).resolve() if a.instruments else ici,
        config=pathlib.Path(a.config).resolve(),
        dossier=pathlib.Path(a.hors_depot).resolve(),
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
        return dt.datetime(2026, 12, 14, heure, minute, tzinfo=dt.timezone.utc)

    def epingle(brut):
        return {"sha16": sha256(brut)[:16], "octets": len(brut)}

    BASE = {"outil": b"outil", "derive": b"derive", "export": b"export",
            "officiel": b"officiel", "course": b"course" * 7}
    URL_F = "https://github.com/Exemple/depot/issues/2471#issuecomment-111"
    URL_O = "https://github.com/Exemple/depot/issues/458#issuecomment-222"
    RESUMES = {"AVANT": "{'GARDE_OK': 16, 'IDENTIQUE': 11}", "POSEE": "{'IDENTIQUE': 27}"}
    TETES = {"AVANT": "GARDE OK -- la base vaut le registre d'avant",
             "POSEE": "DEJA POSEE -- les 27 cellule(s) valent le registre actuel"}
    BLANC_AVANT = (
        "registre: 670 lignes\n  FORCE: 14\n  FR_DRIFT: 2\nperimetre (--only-cell): 16 cellule(s)\n"
        "\nDRY-RUN: 14 ecriture(s) dimensionnees prevues (0 INSERT + 0 UPDATE + 14 ECRASEMENT(S) NOMME(S))"
        " + 2 REECRITURE(S) de base fr (FR_DRIFT non exclues). Aucune ecriture effectuee.\n"
        "VERDICT: plan coherent, pret pour --apply\n")
    BLANC_POSEE = (
        "  SKIP_SAME: 14\n  FR_SAME: 2\n\nNOTE: 14 cellule(s) nommee(s) par --force ne sont PAS en conflit"
        " (SKIP_SAME)\n\nDRY-RUN: 0 ecriture(s) dimensionnees prevues (0 INSERT + 0 UPDATE) + 0 REECRITURE(S)"
        " de base fr (FR_DRIFT non exclues). Aucune ecriture effectuee.\n"
        "VERDICT: plan coherent, pret pour --apply\n")
    POSE_OK = ("COMMIT OK: INSERT=0 UPDATE=0 FORCE=14 FR_UPDATE=2 ; relecture in-tx conforme ; #2181 intact ; #2182=7/7\n"
               "preservation APRES identique a AVANT: True\nVERDICT: apply termine — preservation OK\n")
    TEMOIN = {"AVANT": (0, "TEMOIN : AVANT (les 8 pages de detail servent le texte d'avant P24-100, aucun texte nouveau)\n"),
              "APRES": (0, "TEMOIN : APRES (les 8 pages de detail servent le texte de P24-100, aucun texte ancien)\n"),
              "INCONCLU": (1, "TEMOIN : INCONCLU -- instrument a corriger ou etat mixte : rien n'est etabli\n")}

    def garde(phase):
        if phase == "ECHEC":
            return 1, ("RESUME: {'GARDE_OK': 15, 'IDENTIQUE': 11, 'HORS_GARDE': 1} | cellules examinees: 27\n"
                       "VERDICT: GARDE EN ECHEC -- ne pas poser\n")
        return 0, "RESUME: %s | cellules examinees: 27 | changees par P24-100: 16\nVERDICT: %s\n" % (
            RESUMES[phase], TETES[phase])

    def gh_corps(**changements):
        d = {"created_at": "2026-12-14T00:30:00Z", "body": "W2-55 : accord\n\n*ai-01*"}
        d.update(changements)

        def gh(args):
            return 0, json.dumps(dict({"user": {"login": "compte-partage"}}, **d))
        return gh

    def gh_nominal(args):
        return 0, json.dumps({"user": {"login": "compte-partage"}, "created_at": "2026-12-14T00:30:00Z",
                              "body": "W2-55 : accord %s\n\n*ai-01*" % args[-1]})

    @contextlib.contextmanager
    def monde(etal=None, gh=None):
        e = {"phase": "AVANT", "http": TEMOIN["AVANT"], "apply": (0, POSE_OK), "pose_reussie": True,
             "sauvegardes": True, "config_age_h": 3.0, "famille_modifiee": False, "journal_apply": False,
             "autr": {"lane": "myia-web2", "feu_vert": URL_F, "ordre": URL_O, "par": "ai-01"},
             "gh": gh or gh_nominal, "garde": garde,
             "blanc_avant": (0, BLANC_AVANT), "blanc_posee": (0, BLANC_POSEE), "absents": (),
             "sauvegardes_force": 14}
        e.update(etal or {})
        with tempfile.TemporaryDirectory(prefix="w255-simulacre-") as tmp:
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
                if nom in absents:
                    continue
                brut = b"modifie" if (nom == MOI and e["famille_modifiee"]) else b"famille " + nom.encode("ascii")
                (instruments / nom).write_bytes(brut)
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
            reference = {
                "fichiers": tuple((cle, rel, epingle(BASE[cle])) for cle, rel in
                                  (("outil", OUTIL), ("derive", DERIVE), ("export", EXPORT), ("officiel", REG_REL))),
                "course": dict(epingle(BASE["course"]), lignes=670)}
            ctx = types.SimpleNamespace(
                racine=racine, instruments=instruments, config=config, dossier=dossier, lane="myia-web2",
                webconfig_size=76373, autorisation=autr, backup_dir=None, reference=reference,
                hote="myia-web2", maintenant=h(1), secret_vu=False, go=True, registre=None)
            yield ctx, e, []

    def ecrire_sauvegardes(d, force=14):
        """Ce que l'outil laisse dans --backup-dir : cinq fichiers, `force` valeurs d'avant, 2 bases fr."""
        d.mkdir(parents=True, exist_ok=True)
        couple = [{"prior_value": "a", "new_value": "b"}]
        (d / "reinject-force-prior-s.json").write_text(json.dumps(couple * force), encoding="utf-8")
        (d / "reinject-fr-prior-s.json").write_text(json.dumps(couple * 2), encoding="utf-8")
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
                nom = args[-1].rsplit("/", 1)[-1]
                return (0, (b"famille " + nom.encode("ascii")).decode("ascii")) if nom in FAMILLE else (128, "")
            if prog == "gh":
                return e["gh"](args)
            if pathlib.Path(DERIVE).name in noms:
                sortie = pathlib.Path(args[-1])
                sortie.write_bytes(e.get("course_fichier", BASE["course"]))
                brut = sortie.read_bytes()
                return 0, "kept rows %d | output sha256 %s bytes %d\n" % (
                    e.get("course_lignes", 670), sha256(brut), len(brut))
            if GARDE in noms:
                return e["garde"](e["phase"])
            if HTTP in noms:
                return e["http"]
            if pathlib.Path(OUTIL).name in noms:
                if "--apply" not in args:
                    return e["blanc_avant"] if e["phase"] == "AVANT" else e["blanc_posee"]
                d = pathlib.Path(args[args.index("--backup-dir") + 1])
                if e["sauvegardes"]:
                    ecrire_sauvegardes(d, e["sauvegardes_force"])
                rc, texte = e["apply"]
                if e["pose_reussie"]:
                    e["phase"] = "POSEE"
                return rc, texte
            return 1, "programme inconnu : " + prog
        return lancer

    def appels_outil(appels):
        """Les appels qui nomment l'outil de reinjection. L'interprete est en tete de argv (x[0])."""
        return [x for x in appels if pathlib.Path(OUTIL).name in {pathlib.Path(a).name for a in x[1:]}]

    def ecritures(appels):
        return [x for x in appels_outil(appels) if "--apply" in x]

    def une_pose(etal=None, muter=None, gh=None):
        with monde(etal, gh) as (ctx, e, appels):
            if muter:
                muter(ctx)
            code, J, _ = courir(ctx, "apply", faux_lancer(e, appels))
            # Lu ICI : le dossier du simulacre disparait a la sortie du contexte.
            J["journaux_apply"] = [
                json.loads(p.read_text(encoding="utf-8")).get("verdict")
                for p in sorted(ctx.dossier.glob("journal-apply-*.json"))] if ctx.dossier.is_dir() else []
            return code, J, ecritures(appels), ctx

    print("selftest 2471-w255-pose.py -- simulacre : aucune base, aucun reseau ; un depot git jetable pour le lanceur reel")
    attendu("perimetre : 16 cellules nommees, 14 forcees, les 14 parmi les 16, aucune fr forcee, aucun doublon",
           len(ONLY) == 16 and len(FORCE) == 14 and len(set(ONLY)) == 16 and set(FORCE) <= set(ONLY)
           and all(k.endswith(":fr") == (k not in FORCE) for k in ONLY)
           and all(re.fullmatch(r"[0-9A-F-]{36}:(Teaser|Content):[a-z]{2}", k) for k in ONLY))

    code, J, ecrits, ctx = une_pose()
    attendu("pose nominale : exit 0, POSE OK", code == 0 and J["verdict"].startswith("POSE OK"))
    attendu("... l'outil est appele une seule fois avec --apply", len(ecrits) == 1)
    if ecrits:
        a = ecrits[0]
        attendu("... argv exact : 16 noms et 14 forces dans l'ordre, --apply et --backup-dir en fin, aucun autre levier",
                [a[i + 1] for i, x in enumerate(a) if x == "--only-cell"] == ONLY
                and [a[i + 1] for i, x in enumerate(a) if x == "--force"] == FORCE
                and a[a.index("--config") + 1] == str(ctx.config)
                and a[a.index("--registry") + 1].startswith(str(ctx.dossier))
                and a[-3] == "--apply" and a[-2] == "--backup-dir")
    attendu("... la ligne de commande se termine par --apply <backup-dir du journal>",
           bool(ecrits) and ecrits[0][-3] == "--apply" and ecrits[0][-2] == "--backup-dir"
           and ecrits[0][-1].startswith(str(ctx.dossier)))
    attendu("... aucun levier non prevu (--fr-force, --fr-exclude, --include-preserved-2181, --report-dir, --app-map)",
           bool(ecrits) and not set(ecrits[0]) & {"--fr-force", "--fr-exclude", "--include-preserved-2181",
                                                  "--report-dir", "--app-map"})
    attendu("... journal : comptes 0/0/14/2, preservation True, verdict preservation OK",
           J["pose"]["comptes"] == COMPTES_POSE and J["pose"]["preservation"] == "True"
           and J["pose"]["verdict"] == "preservation OK" and J["pose"]["rollback"] is False)
    attendu("... sauvegardes : 14 valeurs d'avant nommees + 2 bases fr, preservation_intact True",
           J["sauvegardes"]["force_prior"] == 14 and J["sauvegardes"]["fr_prior"] == 2
           and J["sauvegardes"]["preservation_intact"] is True and J["sauvegardes"]["ok"])
    etats = {p["porte"]: p["etat"] for p in J["portes"]}
    attendu("... controles d'apres : garde DEJA POSEE et essai a blanc SKIP_SAME 14 / FR_SAME 2",
           etats.get("garde_apres") == "OK" and etats.get("blanc_apres") == "OK" and etats.get("sauvegardes") == "OK")
    attendu("... journal ecrit sur disque (journal-apply-*.json) et relu avec son verdict",
           len(J["journaux_apply"]) == 1 and str(J["journaux_apply"][0]).startswith("POSE OK"))

    with monde() as (ctx, e, appels):
        faux = faux_lancer(e, appels)
        c1, J1, _ = courir(ctx, "apply", faux)
        n1 = len(ecritures(appels))
        c2, J2, _ = courir(ctx, "apply", faux)
        n2 = len(ecritures(appels))
        faibles2 = [p["porte"] for p in J2["portes"] if p["etat"] != "OK"]
        attendu("une seconde pose dans le meme dossier est refusee AVANT tout appel (journal de la premiere)",
               c1 == 0 and c2 == 2 and n1 == 1 and n2 == 1 and "journal" in faibles2
               and J2["verdict"].startswith("REFUS"))

    with monde() as (ctx, e, appels):
        faux = faux_lancer(e, appels)
        c3, J3, _ = courir(ctx, "blanc", faux)
        attendu("blanc seul : exit 0, BLANC OK, aucun appel de l'outil en ecriture",
               c3 == 0 and J3["verdict"].startswith("BLANC OK") and not ecritures(appels))
        # Jusqu'au 13/12 le cas affirmait « l'outil n'est pas appele du tout » en cherchant le script
        # en x[0], l'interprete : l'assertion ne pouvait rien voir. check appelle l'outil, en essai a blanc.
        n_avant = len(appels_outil(appels))
        c4, J4, _ = courir(ctx, "check", faux)
        attendu("check seul : exit 0, CHECK OK ; l'outil est appele une fois de plus, jamais --apply",
               c4 == 0 and J4["verdict"].startswith("CHECK OK") and len(appels_outil(appels)) == n_avant + 1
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
        ("commentaire non signe par la lane attendue", None, None, "autorisation", gh_corps(body="W2-55 : accord\n\n*autre*")),
        ("commentaire qui ne nomme pas le grain", None, None, "autorisation", gh_corps(body="Accord\n\n*ai-01*")),
        ("feu vert de plus de 48 h", None, None, "autorisation", gh_corps(created_at="2026-12-10T00:30:00Z")),
        ("feu vert date dans le futur (horloges discordantes)", None, None, "autorisation",
         gh_corps(created_at="2026-12-14T03:00:00Z")),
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
        ("blanc : 13 ecrasements", {"blanc_avant": (0, BLANC_AVANT.replace("FORCE: 14", "FORCE: 13"))}, None, "blanc", None),
        ("blanc : un conflit non arbitre", {"blanc_avant": (0, BLANC_AVANT.replace("FORCE: 14", "FORCE: 13\n  CONFLICT: 1"))},
         None, "blanc", None),
        ("blanc : verdict ECHEC", {"blanc_avant": (1, BLANC_AVANT.replace("plan coherent, pret pour --apply",
                                                                          "ECHEC (conflits ou cibles manquantes a arbitrer)"))},
         None, "blanc", None),
        ("blanc : la base fr ne derive plus", {"blanc_avant": (0, BLANC_AVANT.replace("FR_DRIFT: 2", "FR_DRIFT: 1"))},
         None, "blanc", None),
        ("blanc : 14 et 2 justes, plus 2 UPDATE non prevus",
         {"blanc_avant": (0, BLANC_AVANT.replace("  FR_DRIFT: 2", "  FR_DRIFT: 2\n  UPDATE: 2"))}, None, "blanc", None),
        ("blanc : une cellule sans entite resolue",
         {"blanc_avant": (0, BLANC_AVANT.replace("  FORCE: 14", "  FORCE: 14\n  MISSING_ENTITY_OR_FIELD: 1"))},
         None, "blanc", None),
        ("registre derive : 669 lignes au lieu de 670", {"course_lignes": 669}, None, "registre", None),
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
        code, J, ecrits, _ = une_pose(muter=lambda c: setattr(c, "maintenant", h(heure, minute)),
                                      gh=gh_corps(created_at="2026-12-13T22:00:00Z"))
        attendu("dans la fenetre (%02d:%02dZ) la pose passe" % (heure, minute), code == 0 and len(ecrits) == 1)
    code, J, ecrits, _ = une_pose(gh=gh_corps(created_at="2026-12-12T02:00:00Z"))
    attendu("feu vert de 47 h : accepte (borne 48 h)", code == 0 and len(ecrits) == 1)

    for nom, sortie, pose_reussie in (
        ("COMMIT OK avec FORCE=13", (0, POSE_OK.replace("FORCE=14", "FORCE=13")), True),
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
    code, J, ecrits, _ = une_pose({"sauvegardes_force": 13})
    attendu("COMMIT OK mais 13 valeurs d'avant sauvegardees au lieu de 14 : pose COMMITEE, controle apres non conforme",
           code == 3 and len(ecrits) == 1 and "sauvegardes" in J["verdict"])
    code, J, ecrits, _ = une_pose({"blanc_posee": (0, BLANC_POSEE.replace("  FR_SAME: 2", "  FR_SAME: 2\n  CONFLICT: 1"))})
    attendu("COMMIT OK mais une operation demeure au controle d'apres : pose COMMITEE, controle apres non conforme",
           code == 3 and len(ecrits) == 1 and "blanc_apres" in J["verdict"])

    with monde() as (ctx, e, appels):
        e["phase"] = "POSEE"
        code, J, _ = courir(ctx, "apres", faux_lancer(e, appels))
        etats = {p["porte"]: p["etat"] for p in J["portes"]}
        attendu("apres sans --backup-dir : exit 1, NON CONFORME (sauvegardes), la porte se lit NON MESURE -- jamais APRES OK",
               code == 1 and etats.get("sauvegardes") == "NON MESURE"
               and J["verdict"].startswith("NON CONFORME (sauvegardes)") and not ecritures(appels))
    with monde() as (ctx, e, appels):
        e["phase"] = "POSEE"
        ctx.backup_dir = ecrire_sauvegardes(ctx.dossier / "sauvegardes")
        code, J, _ = courir(ctx, "apres", faux_lancer(e, appels))
        etats = {p["porte"]: p["etat"] for p in J["portes"]}
        attendu("apres, pose en place et --backup-dir : exit 0, APRES OK, sauvegardes OK, aucun --apply",
               code == 0 and J["verdict"].startswith("APRES OK") and etats.get("sauvegardes") == "OK"
               and J["sauvegardes"]["ok"] and not ecritures(appels))
    with monde() as (ctx, e, appels):
        e["phase"] = "POSEE"
        ctx.backup_dir = ecrire_sauvegardes(ctx.dossier / "sauvegardes", force=13)
        code, J, _ = courir(ctx, "apres", faux_lancer(e, appels))
        attendu("apres, 13 valeurs d'avant au lieu de 14 dans --backup-dir : exit 1, NON CONFORME (sauvegardes)",
               code == 1 and J["verdict"].startswith("NON CONFORME (sauvegardes)")
               and J["sauvegardes"]["force_prior"] == 13)
    with monde() as (ctx, e, appels):
        e["phase"] = "POSEE"
        ctx.backup_dir = ctx.dossier / "sauvegardes-absentes"
        code, J, _ = courir(ctx, "apres", faux_lancer(e, appels))
        attendu("apres, dossier --backup-dir absent du disque : exit 1, NON CONFORME (sauvegardes)",
               code == 1 and J["verdict"].startswith("NON CONFORME (sauvegardes)") and J["sauvegardes"]["fichiers"] == [])
    with monde() as (ctx, e, appels):
        code, J, _ = courir(ctx, "apres", faux_lancer(e, appels))
        attendu("apres, rien pose : exit 1, NON CONFORME (garde)",
               code == 1 and J["verdict"].startswith("NON CONFORME") and "garde" in J["verdict"])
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
        attendu("lecture seule : une porte bloquante que la passe n'a pas emise ne vaut pas un OK -- exit 1, elle est nommee",
               code == 1 and J["verdict"].startswith("NON CONFORME (porte_jamais_emise)"))
    BLOQUANTES["apply"] += ("porte_jamais_emise",)
    try:
        code, J, ecrits, _ = une_pose()
    finally:
        BLOQUANTES["apply"] = BLOQUANTES["apply"][:-1]
    attendu("apply : une porte bloquante que le controle d'apres n'a pas emise -- pose COMMITEE, exit 3, elle est nommee",
           code == 3 and len(ecrits) == 1 and "porte_jamais_emise" in J["verdict"])

    with monde({"famille_modifiee": True}) as (ctx, e, appels):
        code, J, _ = courir(ctx, "blanc", faux_lancer(e, appels))
        attendu("blanc : instruments non committees -> NON CONFORME (versionnement), essai a blanc non publiable",
               code == 1 and "versionnement" in J["verdict"] and not ecritures(appels))

    attendu("le balayage ne se signale pas lui-meme : la source du lanceur ne porte aucun motif secret",
           motifs_secrets(pathlib.Path(__file__).read_text(encoding="utf-8")) == [])

    with monde() as (ctx, e, appels):
        ctx.appels = []
        lancer = faire_lancer(ctx)
        rc, _ = lancer([sys.executable, "-X", "utf8", "-c", "print('Pass' + 'word=zut')"])
        journaux = " ".join(p.read_text(encoding="utf-8") for p in ctx.dossier.glob("*.log"))
        attendu("balayage : une sortie qui porte un secret n'est pas conservee (motif signale, lane avertie)",
               ctx.secret_vu and "zut" not in journaux and ctx.appels[0]["motifs_secret"] == ["password"] and rc == 0)
        lancer([sys.executable, "-X", "utf8", "-c", "print('Data ' + 'Source=SERVEUR;User ' + 'ID=nom;Pass' + 'word=cle')"])
        motifs = ctx.appels[1]["motifs_secret"]
        attendu("balayage : une chaine de connexion est vue par ses mots-cles, jamais par ses valeurs",
               motifs == ["data source", "password", "user id"])
        journal = json.dumps([a["motifs_secret"] for a in ctx.appels]) + journaux
        attendu("... aucune valeur de la chaine ne se retrouve dans les journaux conserves",
               not any(v in journal for v in ("SERVEUR", "ID=nom", "word=cle")))

    # Le lanceur REEL, sur un depot git jetable : c'est lui que la porte de versionnement lit.
    with tempfile.TemporaryDirectory(prefix="w255-git-") as tmp:
        g = pathlib.Path(tmp)
        racine = g / "depot"
        (racine / "tools").mkdir(parents=True)
        for nom in FAMILLE:
            (racine / "tools" / nom).write_bytes(b"famille " + nom.encode("ascii") + b"\n")

        def git(*args_):
            return subprocess.run(
                ["git", "-C", str(racine), "-c", "init.defaultBranch=simulacre", "-c", "user.name=simulacre",
                 "-c", "user.email=simulacre@example.invalid", "-c", "commit.gpgsign=false",
                 "-c", "core.autocrlf=false", *args_], capture_output=True, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))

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