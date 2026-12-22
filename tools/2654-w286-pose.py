#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web2 - W2-86 (#2654) : variante bornee de l'instrument W2-74 pour poser le correctif des 8 pages
Sophismes (fallacies_<lang>.html) aux blobs avant/cible deja nommes par le feu vert c.7925904262.

DERIVE de l'instrument W2-74 (w274-apply.py, 23 486 o, sha256[:16] cb99bdc4043725a6, archive hors
depot), meme geste : REECRIRE LE FICHIER SERVI EN PLACE (meme fichier => memes ACE herites, meme
proprietaire ; jamais de fichier temporaire renomme, jamais File.Replace). Ce qui change avec W2-86 :
  * PERIMETRE BORNE aux 8 pages canon Sophismes `fallacies_<lang>.html` (plus de perimetre 8|32|48,
    plus de Vertus, plus de `_ext`, plus de `.content.svg`) ; chaque page porte son blob avant et son
    blob cible epingles (BORNE, oid + sha256) ; un blob servi ou cible hors de ces epingles est refuse ;
  * TEMOIN STRUCTUREL : #2659 ne change aucun lien (568/568 avant comme apres), le critere de W2-74
    « moins de liens apres » ne peut plus discriminer. Le selecteur exact `card .texte + .relations:not(.hidden) {`
    doit valoir 0 dans le servi et 1 dans la cible, et le compte de liens `data-crosslink-source=`
    doit rester egal (ATTENDU_LIENS) ; une cible sans le selecteur, un servi qui porte deja le
    selecteur ou des liens changes sont refuses par `check` ;
  * le reste des controles est celui de W2-74 : servi disque = blob avant, HTTP 200 = disque,
    blob cible relu sur origin/master au moment du geste, sauvegarde hors depot et hors arbre servi
    relue avant ecriture, droits avant/apres (icacls + SDDL), HTTP apres ecriture (6 essais),
    remise de la sauvegarde sur un HTTP non 200, `retour` du lot, `restore` par fiche ;
  * `check` en echec INVALIDE le plan present (renomme en w286-plan.json.refuse-<stamp>) : un check
    rejoue ne laisse jamais un ancien plan utilisable par `pose` ;
  * fenetre 00:00-05:00Z pour `apply` et `pose` ; `restore`, `retour`, `http` et `temoin` marchent a
    toute heure.

Modes (std-lib only) :
  check                 lecture seule (hors plan) : servi disque + servi HTTP + blobs + temoins ;
                        ecrit w286-plan.json dans --hors-depot ; exit 0 si les 8 sont posables
  apply <nom servi>     une fiche : pre-controle, sauvegarde, ecriture en place, controles
  pose                  le lot du plan (les 8 pages) ; arret au premier ecart
  http <nom servi>      lecture seule : etat du fichier servi par HTTP (AVANT / CIBLE / AUTRE)
  temoin                lecture seule : etat des 8 pages sur disque et par HTTP (--attendu avant|cible)
  restore <nom servi>   geste inverse d'une fiche ; refuse si le servi n'est ni l'avant ni la cible
  retour                geste inverse du lot, a toute heure

Usage :
  2654-w286-pose.py check|pose|retour|temoin --servi <racine servie> --hors-depot <hors depot> [--depot <depot git>]
  2654-w286-pose.py apply|restore|http <nom servi> --servi <racine servie> [--hors-depot <hors depot>] [--depot <depot git>]

`--hors-depot` porte le plan (w286-plan.json) et les sauvegardes (w286-backups/w286-<horodate>/), hors
depot et hors arbre servi (refuse sinon). Un HTTP non 200 (ou illisible) juste apres une pose remet la
sauvegarde et la RELIT (exit 3) ; une remise que la relecture ne confirme pas vaut exit 5. Un 200 qui
porte encore les anciens octets apres 6 essais est un temoin de cache : arret (exit 4), le disque est
la cible. `git fetch origin` avant `check` : le blob cible est relu sur origin/master tel que le depot
le connait.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
# Temoin de liens : un lien transversal d'une page porte `data-crosslink-source=`.
MARK = b"data-crosslink-source="
# Selecteur exact du correctif #2654 : 0 dans le servi, 1 dans la cible (mesure sur les 8 paires).
SELECTEUR = b"card .texte + .relations:not(.hidden) {"
ATTENDU_LIENS = 568
# Blobs avant (16ac3d12) et cible (46c7a3cd) epingles, langue par langue : oid + sha256 des octets.
BORNE = {
    "fr": {"path": "Cards/Fallacies/Mindmaps/fr/Fallacies_fr.html",
           "avant": "499959123ba2e8ac12cff3111072bf0c4e62a520",
           "avant_sha256": "a69864aa1c6c790db0c7b6979dbc57115e5ec928729a2322702a4e23b52094f4",
           "cible": "97137ea4c4dd7f4bd2d04445c334b2e60df8f1a2",
           "cible_sha256": "e8f056606820ae62ed8cef4ecbdbc39610d7dad92997c36087b178036043beb9"},
    "en": {"path": "Cards/Fallacies/Mindmaps/en/Fallacies_en.html",
           "avant": "7ddec0201bcd8c5c96ad697166e6dd5f64bedb78",
           "avant_sha256": "192556c7bdb44be73c124f5e750521d63f1bf696abf641128a2d075cb070eb76",
           "cible": "bfaa4a81e7c691c60228f880720616ff89d12740",
           "cible_sha256": "0504bc3e185b1f6a8d2173d8eba51901de59a989e69d8c0eabecbe54363554cc"},
    "ru": {"path": "Cards/Fallacies/Mindmaps/ru/Fallacies_ru.html",
           "avant": "a8e6c670fa585827985f922ebd95e1d16dcbf356",
           "avant_sha256": "6431c91c12835759688b2c6c9d39b7e830cfbfa776a752fe73c2b1cc7261a12f",
           "cible": "df6a682530127a5d41f5133581e7584d84471ba1",
           "cible_sha256": "41676859be7d99ed81626e88fe12d3d46d6ddf3dced694de09a44fa09c1bd630"},
    "pt": {"path": "Cards/Fallacies/Mindmaps/pt/Fallacies_pt.html",
           "avant": "dc140d59fd4321360a31787c22bf325a1d46e19a",
           "avant_sha256": "ad5531e2dc04ed6b86cbfd17737cd894e860791c1f083f54e2717d7160639ce8",
           "cible": "113a5e54c787676253aec15c27784dd9da5ac4d4",
           "cible_sha256": "05bf5eaa99bcc55a4f7265e94ab76fd274887ece871eb10fef6d781b9c2f137d"},
    "es": {"path": "Cards/Fallacies/Mindmaps/es/Fallacies_es.html",
           "avant": "ee54016d2a68aeee1da1dacb227dca30ae84fb41",
           "avant_sha256": "966da365f7be79bafef092c7eb9ac39e770fdbe8537b9edf90518cb3427886af",
           "cible": "5536d81fa33591ef99604ae7d323443d06f60f73",
           "cible_sha256": "f1d5b88b0ef46248033441d22e3b2312dcfef0313e2c7d0976edae51a05456ef"},
    "ar": {"path": "Cards/Fallacies/Mindmaps/ar/Fallacies_ar.html",
           "avant": "3713be92e915b55e3a2103ae7a473ea0968a97b1",
           "avant_sha256": "e6ee13d0b654d29d316aae22eaebda23266537eb214773a54613dcfa6f722aab",
           "cible": "e07b03c90fb8947b452c476701baf2c32267eafb",
           "cible_sha256": "2fb08ee92b7b1a27164d1f182af8382727bc4de180e6e7926953ce9f65f38c42"},
    "fa": {"path": "Cards/Fallacies/Mindmaps/fa/Fallacies_fa.html",
           "avant": "a8d81cb04a39b0ca70a2f4444ba4b4178fa93c6f",
           "avant_sha256": "e712eb60a16343f081516a03e6db0c5b94aeb8da7e2497d0063fcef55999dc15",
           "cible": "6c62ee473e0621144c022f2139c42ea7500ddf34",
           "cible_sha256": "86878df5620dbd331ce2b12116d41c7c70410683799b951fa05e32412c7d95aa"},
    "zh": {"path": "Cards/Fallacies/Mindmaps/zh/Fallacies_zh.html",
           "avant": "cc98a7e3a92aba98dae33270b3a6beb0362c53f5",
           "avant_sha256": "ceddfe9c45472ffc56eca019f484228a444efbf049dc03b813fb9cf089ed1c49",
           "cible": "e5cfc6328e157ea5017958897b3a9d2fa1aa11b6",
           "cible_sha256": "7c4b5d4956c62f7da97f8bed62d022deaf23ab95da857aed1800d9d8d14af2ea"},
}
FICHES = [("fallacies_%s.html" % l, BORNE[l]["path"], l) for l in LANGS]
FENETRE = (0, 5)  # heures UTC : la pose n'a lieu qu'entre 00:00 et 05:00Z
REF = "origin/master"
BASE = "https://www.argumentum.games/"
HERE = os.path.dirname(os.path.abspath(__file__))
LOT_DIR = [None]  # dossier de sauvegarde du lot en cours : tous ses fichiers y vont

# Contexte, pose par configurer() (ou par le banc).
REPO = None
ROOT = None
HORS_DEPOT = None
BACKUP_ROOT = None
PLAN = None


def configurer(depot=None, servi=None, hors_depot=None):
    global REPO, ROOT, HORS_DEPOT, BACKUP_ROOT, PLAN
    if depot:
        REPO = os.path.abspath(depot)
    if servi:
        ROOT = os.path.abspath(servi)
    if hors_depot:
        HORS_DEPOT = os.path.abspath(hors_depot)
        BACKUP_ROOT = os.path.join(HORS_DEPOT, "w286-backups")
        PLAN = os.path.join(HORS_DEPOT, "w286-plan.json")


def sous(chemin, racine):
    a = os.path.normcase(os.path.realpath(chemin))
    b = os.path.normcase(os.path.realpath(racine))
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


def porte_dossiers():
    if not ROOT:
        die("--servi <racine servie> requis")
    if HORS_DEPOT is None:
        return  # modes sans plan ni sauvegarde (http, temoin)
    if not REPO:
        die("--depot <depot git> requis")
    if sous(HORS_DEPOT, ROOT):
        die("hors-depot dans l'arbre servi")
    if sous(HORS_DEPOT, REPO):
        die("hors-depot dans le depot")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def git(*args, binary=False):
    p = subprocess.run(["git", "-C", REPO] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SystemExit("ARRET: git %s : %s" % (" ".join(args[:3]), p.stderr.decode(errors="replace")[:300]))
    return p.stdout if binary else p.stdout.decode("utf-8", errors="replace").strip()


def blob(rev, path):
    return git("cat-file", "blob", "%s:%s" % (rev, path), binary=True)


def blob_id_of(data):
    # --no-filters : l'identifiant du blob SERVI, octets bruts (core.autocrlf ne doit pas convertir).
    p = subprocess.run(["git", "-C", REPO, "hash-object", "--no-filters", "--stdin"],
                       input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SystemExit("ARRET: hash-object : %s" % p.stderr.decode(errors="replace")[:200])
    return p.stdout.decode().strip()


def origin_of(path, blob_id):
    """Commits de master (plus recent en tete) qui portent ce blob a ce chemin."""
    commits = git("rev-list", REF, "--", path).splitlines()
    if not commits:
        return None
    p = subprocess.run(["git", "-C", REPO, "cat-file", "--batch-check"],
                       input="".join("%s:%s\n" % (c, path) for c in commits).encode("utf-8"),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise SystemExit("ARRET: cat-file --batch-check : %s" % p.stderr.decode(errors="replace")[:200])
    hits = [c for c, ln in zip(commits, p.stdout.decode("utf-8", errors="replace").splitlines())
            if ln.split()[:1] == [blob_id]]
    if not hits:
        return None
    return {"dernier": hits[0][:8], "introduit": hits[-1][:8], "nb_commits": len(hits)}


def http(name):
    """(status, headers, bytes). Jamais d'exception : status 0 = illisible (reseau, delai, DNS)."""
    req = urllib.request.Request(BASE + name, headers={
        "Accept-Encoding": "identity", "Cache-Control": "no-cache", "Pragma": "no-cache",
        "User-Agent": "web2-w286"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, b""
    except Exception as e:  # reseau, DNS, delai : jamais une exception nue au milieu d'un geste
        return 0, {"X-W286-Erreur": (type(e).__name__ + ": " + str(e))[:120]}, b""


def libelle_http(st, hdrs):
    if st:
        return "HTTP %d" % st
    return "HTTP illisible (%s)" % hdrs.get("X-W286-Erreur", "erreur")


def acl(path):
    p = subprocess.run(["icacls", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    lines = [ln.strip() for ln in p.stdout.decode("mbcs", errors="replace").splitlines() if ln.strip()]
    return "\n".join(lines[1:])


def sddl(path):
    p = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-Acl -LiteralPath '%s').Sddl" % path],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out = p.stdout.decode(errors="replace").strip()
    return out if p.returncode == 0 and out else None


def lecture_seule(path):
    # Attribut lecture seule (Windows) ; 0 hors Windows (le banc hors ligne tourne aussi ailleurs).
    attrs = getattr(os.stat(path), "st_file_attributes", 0)
    return bool(attrs & 1)


def die(msg, code=2):
    print("ARRET: %s" % msg)
    raise SystemExit(code)


def read_disk(name):
    with open(os.path.join(ROOT, name), "rb") as f:
        return f.read()


def dans_fenetre():
    return FENETRE[0] <= time.gmtime().tm_hour < FENETRE[1]


def garde_fenetre():
    if not dans_fenetre():
        die("hors fenetre %02d:00-%02d:00Z (heure UTC %02d) - aucune pose" % (
            FENETRE[0], FENETRE[1], time.gmtime().tm_hour))


def etat(donnees, lang):
    """AVANT, CIBLE ou AUTRE : par sha256 epingle (aucun git, aucun plan)."""
    h = sha(donnees)
    b = BORNE[lang]
    if h == b["avant_sha256"]:
        return "AVANT"
    if h == b["cible_sha256"]:
        return "CIBLE"
    return "AUTRE"


def invalider_plan():
    """Un check en echec ne laisse pas un ancien plan utilisable : il est renomme, jamais supprime."""
    if PLAN and os.path.exists(PLAN):
        dest = "%s.refuse-%s" % (PLAN, time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
        os.replace(PLAN, dest)
        print("plan precedent invalide : %s" % dest)


def check():
    porte_dossiers()
    cible_commit = git("rev-parse", REF)
    rows, bad = {}, 0
    print("cible = %s (%s) ; perimetre = les 8 pages Sophismes de W2-86" % (REF, cible_commit[:8]))
    print("fiche | servi disque o/sha12 | blob servi (origine) | servi HTTP o/sha12 cache | "
          "cible o/sha12 | selecteur servi/cible | liens servi/cible | verdict")
    for name, path, lang in FICHES:
        b = BORNE[lang]
        disk = read_disk(name)
        oid = blob_id_of(disk)
        orig = origin_of(path, oid)
        st, hdrs, net = http(name)
        cible_oid = git("rev-parse", "%s:%s" % (cible_commit, path))
        new = blob(cible_commit, path)
        lk_disk, lk_new = disk.count(MARK), new.count(MARK)
        sel_disk, sel_new = disk.count(SELECTEUR), new.count(SELECTEUR)
        enc = hdrs.get("Content-Encoding")
        # Chaque garde est nommee : un ecart dit pourquoi, sans seconde enquete.
        why = []
        if st != 200:
            why.append(libelle_http(st, hdrs))
        if sha(net) != sha(disk):
            why.append("HTTP != disque")
        if oid != b["avant"] or sha(disk) != b["avant_sha256"]:
            why.append("blob servi inattendu %s (attendu avant %s)" % (oid[:8], b["avant"][:8]))
        if orig is None:
            why.append("blob servi d'aucun commit de master")
        if cible_oid != b["cible"] or sha(new) != b["cible_sha256"]:
            why.append("blob cible inattendu %s (attendu cible %s)" % (cible_oid[:8], b["cible"][:8]))
        if sha(disk) == sha(new):
            why.append("deja egale a la cible")
        if enc not in (None, "identity"):
            why.append("corps HTTP encode %s" % enc)
        if sel_disk != 0:
            why.append("servi porte deja le selecteur (%d)" % sel_disk)
        if sel_new == 0:
            why.append("cible sans le selecteur (compte 0, attendu 1)")
        elif sel_new != 1:
            why.append("cible : selecteur compte %d (attendu 1)" % sel_new)
        if lk_disk != lk_new:
            why.append("liens changes servi/cible %d/%d" % (lk_disk, lk_new))
        if lk_new != ATTENDU_LIENS:
            why.append("liens cible %d != %d" % (lk_new, ATTENDU_LIENS))
        posable = not why
        bad += 0 if posable else 1
        rows[name] = {"path": path, "langue": lang, "servi_o": len(disk), "servi_sha256": sha(disk),
                      "servi_blob": oid, "origine": orig, "cible_o": len(new), "cible_sha256": sha(new),
                      "cible_blob": cible_oid, "selecteur_servi": sel_disk, "selecteur_cible": sel_new,
                      "liens_servi": lk_disk, "liens_cible": lk_new, "http_status": st,
                      "http_cache_control": hdrs.get("Cache-Control"),
                      "http_last_modified": hdrs.get("Last-Modified")}
        o = ("%s, %s" % (orig["dernier"], orig["introduit"])) if orig else "AUCUN commit de master"
        print("%s | %d/%s | %s (%s) | %d %d/%s %s | %d/%s | %d/%d | %d/%d | %s" % (
            name, len(disk), sha(disk)[:12], oid[:8], o, st, len(net), sha(net)[:12],
            hdrs.get("Cache-Control"), len(new), sha(new)[:12], sel_disk, sel_new, lk_disk, lk_new,
            "POSABLE" if posable else "ECART (%s)" % "; ".join(why)))
    lot = [n for n, _, _ in FICHES]
    delta = sum(r["cible_o"] - r["servi_o"] for r in rows.values())
    print("fiches=%d ecarts=%d lot=%d delta_total=%d o" % (len(FICHES), bad, len(lot), delta))
    print("temoin selecteur : servi=%s cible=%s | liens servi=%s cible=%s (attendu %d)" % (
        sorted({r["selecteur_servi"] for r in rows.values()}),
        sorted({r["selecteur_cible"] for r in rows.values()}),
        sorted({r["liens_servi"] for r in rows.values()}),
        sorted({r["liens_cible"] for r in rows.values()}), ATTENDU_LIENS))
    if bad == 0:
        os.makedirs(HORS_DEPOT, exist_ok=True)
        with open(PLAN, "w", encoding="utf-8") as f:
            json.dump({"ref": REF, "cible_commit": cible_commit, "marqueur": SELECTEUR.decode("ascii"),
                       "liens_attendus": ATTENDU_LIENS, "perimetre": "W2-86 : 8 pages Sophismes",
                       "lot": lot, "heure_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                       "fiches": rows}, f, indent=1, ensure_ascii=True)
        print("plan ecrit : %s" % PLAN)
    else:
        invalider_plan()
    raise SystemExit(0 if bad == 0 else 2)


def load_plan_any():
    if not PLAN or not os.path.exists(PLAN):
        die("aucun plan : jouer `check` d'abord")
    with open(PLAN, encoding="utf-8") as f:
        plan = json.load(f)
    if not isinstance(plan.get("fiches"), dict) or not isinstance(plan.get("lot"), list):
        die("plan illisible")
    return plan


def load_plan(name):
    plan = load_plan_any()
    row = plan["fiches"].get(name)
    if row is None:
        die("nom inconnu %s" % name)
    return plan, row


def lot_du_plan():
    """Plan + son lot, apres controle de forme : un plan falsifie ou tronque s'arrete AVANT toute ecriture."""
    plan = load_plan_any()
    lot = plan["lot"]
    noms = [f[0] for f in FICHES]
    if sorted(lot) != sorted(noms) or sorted(plan["fiches"]) != sorted(noms):
        die("plan illisible : le lot doit etre exactement les 8 pages Sophismes de W2-86")
    if plan.get("marqueur") != SELECTEUR.decode("ascii"):
        die("plan illisible : marqueur different du selecteur W2-86")
    return plan, lot


def write_in_place(dest, data):
    # Ecriture EN PLACE : meme fichier, donc memes ACE herites et meme proprietaire.
    with open(dest, "r+b") as f:
        f.write(data)
        f.truncate(len(data))
        f.flush()
        os.fsync(f.fileno())


def backup_dir():
    if LOT_DIR[0] is not None:
        return LOT_DIR[0]
    d = os.path.join(BACKUP_ROOT, "w286-%s" % time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))
    if not os.path.isdir(d):
        os.makedirs(d)
    LOT_DIR[0] = d
    return d


def existing_backup_dir(name):
    if not BACKUP_ROOT or not os.path.isdir(BACKUP_ROOT):
        return None
    hits = []
    for d in sorted(os.listdir(BACKUP_ROOT)):
        p = os.path.join(BACKUP_ROOT, d, name)
        if d.startswith("w286-") and os.path.isfile(p):
            hits.append(os.path.dirname(p))
    return hits[-1] if hits else None


def rights(dest):
    return acl(dest), sddl(dest)


def rights_same(before, after):
    a_ok = before[0] == after[0]
    s_ok = (before[1] is None and after[1] is None) or (before[1] is not None and before[1] == after[1])
    return a_ok and s_ok, {"icacls_identique": a_ok, "sddl": after[1] is not None and s_ok}


def sauvegarder(dest, bdir, name, servi_sha256):
    """Copie la fiche servie dans bdir/name (copy2) et RELIT la copie : elle doit egaler le servi."""
    os.makedirs(bdir, exist_ok=True)
    bk = os.path.join(bdir, name)
    if os.path.exists(bk):
        with open(bk, "rb") as f:
            if sha(f.read()) != servi_sha256:
                die("sauvegarde deja presente et differente du servi : %s" % bk)
    else:
        shutil.copy2(dest, bk)
    with open(bk, "rb") as f:
        if sha(f.read()) != servi_sha256:
            die("sauvegarde differente du servi")
    return bk


def _restore(name):
    """Geste inverse d'une fiche : remet la sauvegarde en place, par la meme methode (ecriture en place)."""
    porte_dossiers()
    plan, row = load_plan(name)
    dest = os.path.join(ROOT, name)
    disk = read_disk(name)
    # Une fiche du lot qui n'a jamais ete posee n'a pas de sauvegarde : c'est un DEJA, pas un ecart.
    if sha(disk) == row["servi_sha256"]:
        print("DEJA %s: servi = avant %d/%s, rien a faire" % (name, len(disk), sha(disk)[:12]))
        return 0
    bdir = existing_backup_dir(name)
    if not bdir:
        die("aucune sauvegarde de %s sous %s" % (name, BACKUP_ROOT))
    bk = os.path.join(bdir, name)
    with open(bk, "rb") as f:
        old = f.read()
    if sha(old) != row["servi_sha256"]:
        die("sauvegarde %s differente du servi de l'essai a blanc %s" % (sha(old)[:12], row["servi_sha256"][:12]))
    if sha(disk) != row["cible_sha256"]:
        die("servi %s ni l'avant ni la cible posee - arret, rien ecrit" % sha(disk)[:12])
    if lecture_seule(dest):
        die("attribut lecture seule sur la fiche servie")
    before = rights(dest)
    write_in_place(dest, old)
    after = read_disk(name)
    same, detail = rights_same(before, rights(dest))
    line = {"fiche": name, "geste": "restore", "avant_o": len(disk), "avant_sha256": sha(disk),
            "apres_o": len(after), "apres_sha256": sha(after), "droits": detail, "sauvegarde": bk,
            "heure_epoch": time.time()}
    if len(after) != len(old) or sha(after) != row["servi_sha256"]:
        line["verdict"] = "ARRET disque != sauvegarde"
        log(bdir, line)
        die("disque apres restore %d/%s != sauvegarde" % (len(after), sha(after)[:12]))
    if not same:
        line["verdict"] = "ARRET droits changes"
        log(bdir, line)
        die("droits changes apres restore : %s" % detail)
    line["verdict"] = "OK"
    log(bdir, line)
    print("OK restore %s: %d/%s -> %d/%s ; droits %s" % (
        name, len(disk), sha(disk)[:12], len(after), sha(after)[:12], detail))
    return 0


def _apply(name):
    porte_dossiers()
    plan, row = load_plan(name)
    if name not in plan["lot"]:
        die("hors perimetre : le plan W2-86 ne pose que les 8 pages Sophismes")
    if row.get("langue") not in BORNE:
        die("langue hors bornes dans le plan : %s" % row.get("langue"))
    b = BORNE[row["langue"]]
    garde_fenetre()
    dest = os.path.join(ROOT, name)
    disk = read_disk(name)
    if sha(disk) != row["servi_sha256"] or row["servi_blob"] != b["avant"]:
        die("servi disque %s n'est pas le blob avant epingle %s - rejouer check" % (
            sha(disk)[:12], b["avant"][:8]))
    st, hdrs, net = http(name)
    if st != 200 or sha(net) != row["servi_sha256"]:
        die("servi %s n'est pas celui de l'essai a blanc (%s)" % (libelle_http(st, hdrs), sha(net)[:12]))
    new = blob(plan["cible_commit"], row["path"])
    if sha(new) != row["cible_sha256"] or sha(new) != b["cible_sha256"] or row["cible_blob"] != b["cible"]:
        die("cible %s differente du blob cible epingle %s" % (sha(new)[:12], b["cible"][:8]))
    if git("rev-parse", "%s:%s" % (REF, row["path"])) != row["cible_blob"]:
        die("master ne porte plus ce blob a ce chemin - rejouer check")
    if disk.count(SELECTEUR) != 0 or new.count(SELECTEUR) != 1:
        die("selecteur servi %d / cible %d : attendu 0 / 1" % (disk.count(SELECTEUR), new.count(SELECTEUR)))
    if (disk.count(MARK) != row["liens_servi"] or new.count(MARK) != row["liens_cible"]
            or disk.count(MARK) != new.count(MARK)):
        die("liens servi %d / cible %d : l'essai a blanc disait %d / %d" % (
            disk.count(MARK), new.count(MARK), row["liens_servi"], row["liens_cible"]))
    if lecture_seule(dest):
        die("attribut lecture seule sur la fiche servie")
    before = rights(dest)
    # Sauvegarde hors depot et hors arbre servi, relue et comparee AVANT d'ouvrir en ecriture.
    bdir = existing_backup_dir(name) or backup_dir()
    bk = sauvegarder(dest, bdir, name, row["servi_sha256"])
    write_in_place(dest, new)
    after = read_disk(name)
    same, detail = rights_same(before, rights(dest))
    line = {"fiche": name, "geste": "pose", "avant_o": len(disk), "avant_sha256": sha(disk),
            "apres_o": len(after), "apres_sha256": sha(after), "droits": detail,
            "sauvegarde": bk, "heure_epoch": time.time()}
    if len(after) != len(new) or sha(after) != sha(new):
        line["verdict"] = "ARRET disque != cible"
        log(bdir, line)
        die("disque apres %d/%s != cible %d/%s" % (len(after), sha(after)[:12], len(new), sha(new)[:12]))
    if not same:
        line["verdict"] = "ARRET droits changes"
        log(bdir, line)
        die("droits changes apres ecriture : %s" % detail)
    line["selecteur_apres"] = after.count(SELECTEUR)
    line["liens_apres"] = after.count(MARK)
    res = None
    for i in range(6):
        st, hdrs, net = http(name)
        if st == 200 and sha(net) == sha(new):
            res = (i, st, len(net), sha(net), hdrs.get("Cache-Control"))
            break
        if st != 200:
            break
        time.sleep(15)
    if res is None:
        # Un 5xx (ou un HTTP illisible) apres une pose de fichier statique est une casse : on remet la
        # sauvegarde, et on RELIT le remis : une remise non verifiee vaut pire (exit 5) qu'une remise
        # constatee (exit 3). Un 200 qui porte encore les anciens octets est un temoin de cache, pas
        # une casse : le disque est cible (exit 4).
        if st != 200:
            write_in_place(dest, disk)
            back = read_disk(name)
            verif = len(back) == len(disk) and sha(back) == sha(disk)
            line["remise_verifiee"] = verif
            line["verdict"] = "ARRET %s - sauvegarde remise en place%s" % (
                libelle_http(st, hdrs), "" if verif else " NON VERIFIEE")
            log(bdir, line)
            if not verif:
                die("%s apres la pose ; remise en place NON VERIFIEE : disque %d/%s, avant %d/%s" % (
                    libelle_http(st, hdrs), len(back), sha(back)[:12], len(disk), sha(disk)[:12]), 5)
            die("%s apres la pose : sauvegarde remise en place" % libelle_http(st, hdrs), 3)
        line["verdict"] = "ARRET HTTP != cible apres 6 essais (disque = cible)"
        log(bdir, line)
        die("HTTP apres %d %d/%s != cible (6 essais) ; disque = cible" % (st, len(net), sha(net)[:12]), 4)
    line.update({"verdict": "OK", "http_essai": res[0] + 1, "http_o": res[2], "http_sha256": res[3],
                 "cache_control": res[4]})
    log(bdir, line)
    print("OK %s: avant %d/%s -> apres %d/%s ; HTTP 200 %d/%s (essai %d) ; selecteur %d -> %d ; liens %d -> %d ; "
          "droits %s ; sauvegarde %s" % (name, len(disk), sha(disk)[:12], len(after), sha(after)[:12],
                                         res[2], res[3][:12], res[0] + 1, disk.count(SELECTEUR),
                                         after.count(SELECTEUR), disk.count(MARK), after.count(MARK), detail, bk))
    return 0


def apply(name):
    raise SystemExit(_apply(name))


def restore(name):
    raise SystemExit(_restore(name))


def pose():
    plan, lot = lot_du_plan()
    porte_dossiers()
    garde_fenetre()
    LOT_DIR[0] = None
    poses, deja = 0, 0
    for i, name in enumerate(lot, 1):
        row = plan["fiches"][name]
        try:
            disk = read_disk(name)
            if sha(disk) == row["cible_sha256"]:
                st, hdrs, net = http(name)
                if st != 200 or sha(net) != row["cible_sha256"]:
                    die("deja pose sur le disque mais servi %s %s - arret" % (
                        libelle_http(st, hdrs), sha(net)[:12]))
                deja += 1
                print("DEJA %s (%d/%d)" % (name, i, len(lot)))
                continue
            _apply(name)
            poses += 1
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 2
            print("LOT ARRETE sur %s (%d/%d) : poses %d, deja %d, non posees %d" % (
                name, i, len(lot), poses, deja, len(lot) - poses - deja))
            return code
    print("LOT OK : %d pose(s), %d deja, %d/%d" % (poses, deja, len(lot), len(lot)))
    return 0


def retour():
    porte_dossiers()
    plan, lot = lot_du_plan()
    code, remis, deja, echecs = 0, 0, 0, []
    for name in reversed(lot):
        try:
            etait_deja = sha(read_disk(name)) == plan["fiches"][name]["servi_sha256"]
            _restore(name)
            if etait_deja:
                deja += 1
            else:
                remis += 1
        except SystemExit as e:
            echecs.append(name)
            code = max(code, e.code if isinstance(e.code, int) else 2)
    print("RETOUR : %d remis, %d deja, %d echec(s)%s, exit %d" % (
        remis, deja, len(echecs), (" [" + ", ".join(echecs) + "]") if echecs else "", code))
    return code


def log(bdir, line):
    with open(os.path.join(bdir, "manifest.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=True) + "\n")


def httponly(name):
    porte_dossiers()
    chemins = {n: l for n, _, l in FICHES}
    if name not in chemins:
        die("nom inconnu %s" % name)
    st, hdrs, net = http(name)
    e = etat(net, chemins[name]) if st == 200 else "SANS CORPS"
    print("%s: %s %d/%s -> %s cache=%s enc=%s" % (
        name, libelle_http(st, hdrs), len(net), sha(net)[:12], e, hdrs.get("Cache-Control"),
        hdrs.get("Content-Encoding")))
    raise SystemExit(0 if e == "CIBLE" else 2)


def temoin(attendu):
    """Lecture seule : etat des 8 pages (disque + HTTP) contre les sha256 epingles. N'ecrit rien."""
    porte_dossiers()
    att = attendu.upper()
    ok = 0
    for name, _, lang in FICHES:
        disk = read_disk(name)
        ed = etat(disk, lang)
        st, hdrs, net = http(name)
        eh = etat(net, lang) if st == 200 else "SANS CORPS"
        bon = ed == att and eh == att
        ok += 1 if bon else 0
        print("%s | disque %d/%s %s sel=%d liens=%d | HTTP %s %d/%s %s cache=%s | %s" % (
            name, len(disk), sha(disk)[:12], ed, disk.count(SELECTEUR), disk.count(MARK),
            libelle_http(st, hdrs), len(net), sha(net)[:12], eh, hdrs.get("Cache-Control"),
            "OK" if bon else "ECART"))
    print("TEMOIN (%s) : %d/%d" % (att, ok, len(FICHES)))
    raise SystemExit(0 if ok == len(FICHES) else 2)


def main(argv=None):
    parser = argparse.ArgumentParser(description="W2-86 : pose bornee du correctif #2654 sur les 8 pages Sophismes")
    parser.add_argument("mode", choices=["check", "apply", "pose", "retour", "restore", "http", "temoin"])
    parser.add_argument("nom", nargs="?")
    parser.add_argument("--servi", default=None, help="racine de l'arbre servi (pages fallacies_<lang>.html)")
    parser.add_argument("--hors-depot", dest="hors_depot", default=None,
                        help="dossier hors depot et hors arbre servi (plan + sauvegardes)")
    parser.add_argument("--depot", default=None, help="depot git (defaut : dossier parent de l'outil)")
    parser.add_argument("--attendu", choices=["avant", "cible"], default="cible", help="mode temoin")
    a = parser.parse_args(argv)
    if a.mode in ("apply", "restore", "http") and not a.nom:
        die("nom servi requis pour %s" % a.mode)
    if a.mode in ("check", "pose", "retour", "temoin") and a.nom:
        die("aucun nom attendu pour %s" % a.mode)
    if not a.servi:
        die("option requise : --servi <racine servie>")
    if a.mode in ("check", "apply", "pose", "retour", "restore") and not a.hors_depot:
        die("option requise : --hors-depot <dossier hors depot>")
    configurer(depot=a.depot or os.path.dirname(HERE), servi=a.servi, hors_depot=a.hors_depot)
    if a.mode == "check":
        check()
    elif a.mode == "apply":
        raise SystemExit(_apply(a.nom))
    elif a.mode == "pose":
        raise SystemExit(pose())
    elif a.mode == "retour":
        raise SystemExit(retour())
    elif a.mode == "restore":
        raise SystemExit(_restore(a.nom))
    elif a.mode == "http":
        httponly(a.nom)
    elif a.mode == "temoin":
        temoin(a.attendu)


if __name__ == "__main__":
    main()