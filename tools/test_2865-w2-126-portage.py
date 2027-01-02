#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Le banc du portage W2-126 (trois mini-applications 2sxc).

Std-lib seule, hors ligne, aucun artefact, aucun reseau. Le banc joue un petit depot
de synthese -- une application installee, un portage, deux manifestes -- versionne
dans un depot git jetable : l'outil y lit les blobs, comme en CI.

Le banc est un **controle du controle** : chaque cas pose une faute connue et verifie
que l'outil la nomme et sort en 1 ; la campagne de mutants desactive une regle a la
fois, sur une copie en memoire de l'outil (le fichier du depot n'est jamais ecrit), et
verifie que le cas prevu tue le mutant.

Sortie : 0 si tout est vert, 1 sinon ; `--mutants` ajoute la campagne.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

ICI = os.path.dirname(os.path.abspath(__file__))
OUTIL = os.path.join(ICI, "2865-w2-126-portage.py")
RACINE = os.path.dirname(ICI)

APP = "image-compare"
DOSSIER_INSTALLE = "DNNPlatform/Portals/1/2sxc/ImageCompare2"
DOSSIER_PORTE = "DNNPlatform/Portals/1/2sxc/ImageCompare2_2_21_2"
MANIFESTE_ORIGINE = "tools/2865-w2-126-amont-image-compare-02-00-01.json"
MANIFESTE_CIBLE = "tools/2865-w2-126-amont-image-compare-02-21-02.json"

GUID_AMONT = "6676ab99-e22f-4cab-a0ba-394f15e5d6c8"
GUID_PORTE = "82dfdaa1-13a4-4c57-853a-1c26a26c23cd"

AMONT_APP_XML = (
    '<?xml version="1.0" encoding="utf-8" standalone="yes"?>\n'
    '<SexyContent FileVersion="07.00.00" MinimumRequiredVersion="07.04.02" '
    'ModuleVersion="22.01.00">\n'
    '  <Header>\n'
    '    <App Guid="%s" />\n'
    '  </Header>\n'
    '</SexyContent>\n'
) % GUID_AMONT

# L'application installee : l'amont d'origine, plus deux retouches locales.
PKG_ORIGINE = json.dumps({
    "name": "2sxc-image-compare-app", "version": "02.00.00",
    "devDependencies": {"optimize-css-assets-webpack-plugin": "^5.0.4",
                        "webpack": "^5.36.2"},
}, indent=2) + "\n"
PKG_INSTALLE = json.dumps({
    "name": "2sxc-image-compare-app", "version": "02.00.00",
    "devDependencies": {"optimize-css-assets-webpack-plugin": "^6.0.1",
                        "webpack": "^5.36.2"},
}, indent=2) + "\n"
PKG_CIBLE = json.dumps({
    "name": "2sxc-image-compare-app", "version": "02.00.00",
    "devDependencies": {"vite": "^8.1.5"},
}, indent=2) + "\n"
VERROU_ORIGINE = json.dumps({
    "name": "2sxc-image-compare-app", "lockfileVersion": 1,
    "packages": {"": {"version": "02.00.00"},
                 "node_modules/optimize-css-assets-webpack-plugin": {"version": "5.0.4"},
                 "node_modules/webpack": {"version": "5.36.2"}},
}, indent=2) + "\n"
VERROU_INSTALLE = json.dumps({
    "name": "2sxc-image-compare-app", "lockfileVersion": 3,
    "packages": {"": {"version": "02.00.00"},
                 "node_modules/optimize-css-assets-webpack-plugin": {"version": "6.0.1"},
                 "node_modules/webpack": {"version": "5.36.2"}},
}, indent=2) + "\n"
VERROU_CIBLE = json.dumps({
    "name": "2sxc-image-compare-app", "lockfileVersion": 2,
    "packages": {"": {"version": "02.00.00"},
                 "node_modules/vite": {"version": "8.1.5"}},
}, indent=2) + "\n"
README = "image compare app\n"


def sha256_octets(b):
    import hashlib
    if isinstance(b, str):
        b = b.encode("utf-8")
    return hashlib.sha256(b).hexdigest()


def ecrire(racine, chemin, donnees):
    p = os.path.join(racine, chemin.replace("/", os.sep))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(donnees if isinstance(donnees, bytes) else donnees.encode("utf-8"))


def manifeste(fichiers, guid, tag, version, contenus=None, exclus=None):
    return {
        "archive": "codeload.github.com/2sic/app-image-compare/tar.gz/refs/tags/%s" % tag,
        "contenus": contenus or {},
        "exclus": exclus or [".git", "node_modules", ".data"],
        "fichiers": {k: {"sha256": sha256_octets(v),
                         "taille": len(v.encode("utf-8") if isinstance(v, str) else v)}
                     for k, v in fichiers.items()},
        "guid_application": guid,
        "source": "2sic/app-image-compare",
        "tag": tag,
        "version": version,
    }


def construire_depot(base, fautes=()):
    """Un depot git jetable : l'application installee, le portage, les deux manifestes.

    ``fautes`` nomme les alterations a poser : "fichier_manquant",
    "fichier_en_trop", "fichier_change", "meme_guid", "app_xml_change",
    "retouche_en_plus", "manifeste_illisible".
    """
    racine = os.path.join(base, "depot")
    os.makedirs(racine, exist_ok=True)
    fichiers_o = {
        "package.json": PKG_ORIGINE,
        "package-lock.json": VERROU_ORIGINE,
        "readme.md": README,
    }
    fichiers_i = {
        "package.json": PKG_INSTALLE,
        "package-lock.json": VERROU_INSTALLE,
        "readme.md": README,
    }
    if "retouche_en_plus" in fautes:
        fichiers_o["dist/styles.min.css"] = "corps{}\n"
        fichiers_i["dist/styles.min.css"] = "corps{} retouche\n"
    pkg_cible = PKG_CIBLE
    if "dependance_vivante" in fautes:
        # la dependance montee par la retouche existe encore dans l'amont cible :
        # le verdict doit alors etre "a reporter", et la fiche le refuse.
        pkg_cible = json.dumps({
            "name": "2sxc-image-compare-app", "version": "02.00.00",
            "devDependencies": {"optimize-css-assets-webpack-plugin": "^6.0.1",
                                "vite": "^8.1.5"},
        }, indent=2) + "\n"
    ecrire(racine, DOSSIER_INSTALLE + "/package.json", fichiers_i["package.json"])
    ecrire(racine, DOSSIER_INSTALLE + "/package-lock.json", fichiers_i["package-lock.json"])
    ecrire(racine, DOSSIER_INSTALLE + "/readme.md", fichiers_i["readme.md"])
    if "retouche_en_plus" in fautes:
        ecrire(racine, DOSSIER_INSTALLE + "/dist/styles.min.css",
               fichiers_i["dist/styles.min.css"])

    guid_porte = GUID_AMONT if "meme_guid" in fautes else GUID_PORTE
    app_xml = AMONT_APP_XML.replace(GUID_AMONT, guid_porte)
    if "app_xml_change" in fautes:
        app_xml = app_xml.replace("ModuleVersion", "ModuleVersion ")
    # le manifeste porte l'amont ; l'arbre porte l'amont, sauf les fautes posees
    fichiers_c = {
        "App_Data/app.xml": AMONT_APP_XML,
        "package.json": pkg_cible,
        "package-lock.json": VERROU_CIBLE,
        "readme.md": README,
    }
    arbre_c = dict(fichiers_c)
    arbre_c["App_Data/app.xml"] = app_xml
    if "fichier_change" in fautes:
        arbre_c["readme.md"] = "image compare app, modifie\n"
    if "fichier_manquant" in fautes:
        arbre_c.pop("readme.md")
    if "fichier_en_trop" in fautes:
        arbre_c["en_trop.txt"] = "en trop\n"
    for rel, contenu in sorted(arbre_c.items()):
        ecrire(racine, DOSSIER_PORTE + "/" + rel, contenu)

    ecrire(racine, MANIFESTE_ORIGINE,
           json.dumps(manifeste(fichiers_o, GUID_AMONT, "v02.00.01", "2.0.1",
                                {"package.json": PKG_ORIGINE}), indent=2) + "\n")
    if "manifeste_illisible" in fautes:
        ecrire(racine, MANIFESTE_CIBLE, "{ ceci n'est pas du json\n")
    else:
        ecrire(racine, MANIFESTE_CIBLE,
               json.dumps(manifeste(fichiers_c, GUID_AMONT, "v02.21.02", "2.21.2",
                                    {"package.json": pkg_cible}), indent=2) + "\n")

    env = dict(os.environ, GIT_AUTHOR_NAME="banc", GIT_AUTHOR_EMAIL="banc@localhost",
               GIT_COMMITTER_NAME="banc", GIT_COMMITTER_EMAIL="banc@localhost")
    for cmd in (["init", "-q", "-b", "master"],
                ["config", "user.name", "banc"],
                ["config", "user.email", "banc@localhost"],
                ["add", "-A"], ["commit", "-q", "-m", "depot de synthese"]):
        subprocess.run(["git", "-C", racine] + cmd, check=True, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return racine


def jouer(depot, source_outil=None, args=None):
    """Joue l'outil sur le depot ; rend (code de sortie, sortie standard)."""
    outil = OUTIL
    if source_outil is not None:
        outil = os.path.join(os.path.dirname(depot), "outil_mutant.py")
        with open(outil, "w", encoding="utf-8") as f:
            f.write(source_outil)
    commande = [sys.executable, "-I", "-X", "utf8", outil, "--racine", depot, "--app", APP]
    if args:
        commande += args
    res = subprocess.run(commande, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return res.returncode, res.stdout.decode("utf-8", "replace"), \
        res.stderr.decode("utf-8", "replace")


# ------------------------------------------------------------------ les cas

CAS = []


def cas(nom, fautes, attendu_rc, attendu_dans_sortie, args=None):
    CAS.append({"nom": nom, "fautes": fautes, "rc": attendu_rc,
                "dans": attendu_dans_sortie, "args": args})


cas("sain", (), 0, [])
cas("fichier_manquant", ("fichier_manquant",), 1, ["manquent"])
cas("fichier_en_trop", ("fichier_en_trop",), 1, ["qui ne sont pas dans l'amont"])
cas("fichier_change", ("fichier_change",), 1, ["s'ecartent de l'amont"])
cas("meme_guid", ("meme_guid",), 1, ["GUID de l'amont"])
cas("app_xml_change", ("app_xml_change",), 1, ["autre chose que le GUID"])
cas("retouche_en_plus", ("retouche_en_plus",), 1, ["ne sont pas celles annoncees"])
cas("manifeste_illisible", ("manifeste_illisible",), 2, ["ANOMALIE"])
cas("dependance_vivante", ("dependance_vivante",), 1, ["est a reporter"])
cas("deux_fautes", ("fichier_manquant", "fichier_en_trop"), 1,
    ["manquent", "qui ne sont pas dans l'amont"])


# ------------------------------------------------------------------ les mutants

MUTANTS = [
    ("le sha256 des fichiers n'est pas compare", "sain",
     'if data is None or sha256(data) != attendu["sha256"]:',
     'if False:'),
    ("les fichiers manquants ne sont pas vus", "fichier_manquant",
     "            manquants.append(rel)\n            continue",
     "            continue"),
    ("les fichiers en trop ne sont pas vus", "fichier_en_trop",
     'en_trop = sorted(rel for rel in relative if rel not in attendus)',
     'en_trop = []'),
    ("le GUID amont passe", "meme_guid",
     "    if nouveau == ancien:",
     "    if False:"),
    ("la restauration du GUID n'est pas verifiee", "app_xml_change",
     '    if sha256(restaure) != attendu["sha256"]:',
     "    if False:"),
    ("la liste des retouches annoncees n'est pas verifiee", "retouche_en_plus",
     "    if sorted(differents) != attendus:",
     "    if False:"),
    ("le verdict n'est pas verifie", "dependance_vivante",
     '        if v["verdict"] != "a abandonner":',
     "        if False:"),
    ("seule la premiere faute est nommee", "deux_fautes",
     "    toutes = [f for r in rapports for f in r[\"fautes\"]]",
     "    toutes = [f for r in rapports for f in r[\"fautes\"][:1]]"),
    ("le portage n'est pas compare au manifeste cible", "fichier_change",
     "    ecarts = [f for f in differents_p if f != ECART_ATTENDU_PORTE]",
     "    ecarts = []"),
]


def muter(source, avant, apres):
    if avant not in source:
        raise AssertionError("le mutant ne s'applique pas : %r" % avant[:60])
    return source.replace(avant, apres, 1)


def lire_source_outil():
    with open(OUTIL, "r", encoding="utf-8") as f:
        return f.read()


# ------------------------------------------------------------------ l'execution


def jouer_cas(c):
    base = tempfile.mkdtemp(prefix="w2-126-cas-")
    try:
        depot = construire_depot(base, c["fautes"])
        rc, sortie, err = jouer(depot)
        if rc != c["rc"]:
            return False, "rc %d (attendu %d) : %s%s" % (rc, c["rc"], sortie[-400:], err[-200:])
        if c["dans"]:
            if c["dans"][0] == "ANOMALIE":
                if "ANOMALIE" not in err:
                    return False, "l'anomalie n'est pas nommee : %r" % err[-200:]
            else:
                for attendu in c["dans"]:
                    if attendu not in sortie:
                        return False, ("la faute %r n'est pas nommee : %r"
                                       % (attendu, sortie[-400:]))
        return True, ""
    finally:
        shutil.rmtree(base, ignore_errors=True)


def jouer_mutants():
    source = lire_source_outil()
    par_nom = {c["nom"]: c for c in CAS}
    resultats = []
    for nom, cas_tueur, avant, apres in MUTANTS:
        mutant = muter(source, avant, apres)
        c = par_nom[cas_tueur]
        base = tempfile.mkdtemp(prefix="w2-126-mut-")
        try:
            depot = construire_depot(base, c["fautes"])
            rc, sortie, err = jouer(depot, source_outil=mutant)
            tue = (rc != c["rc"])
            if not tue and c["dans"]:
                if c["dans"][0] == "ANOMALIE":
                    tue = "ANOMALIE" not in err
                else:
                    tue = any(attendu not in sortie for attendu in c["dans"])
            resultats.append((nom, cas_tueur, tue,
                              "le cas %s ne voit plus la faute" % cas_tueur if tue
                              else "le cas %s reste vert : le mutant survit" % cas_tueur))
        finally:
            shutil.rmtree(base, ignore_errors=True)
    return resultats


def main(argv=None):
    analyseur = argparse.ArgumentParser(description="Le banc du portage W2-126.")
    analyseur.add_argument("--mutants", action="store_true",
                           help="joue la campagne de mutants")
    args = analyseur.parse_args(argv)

    echecs = []
    joues = 0
    for c in CAS:
        ok, pourquoi = jouer_cas(c)
        joues += 1
        if not ok:
            echecs.append("cas %s : %s" % (c["nom"], pourquoi))

    if args.mutants:
        resultats = jouer_mutants()
        tues = 0
        for nom, cas_tueur, tue, comment in resultats:
            if tue:
                tues += 1
            else:
                echecs.append("mutant %s (%s) : %s" % (nom, cas_tueur, comment))
        print("BATTERIE : %d mutants joues, %d tues, %d non vus, %d casses"
              % (len(resultats), tues, len(resultats) - tues, 0))

    print("CAS : %d joues, %d OK, %d rouges" % (joues, joues - len([e for e in echecs
                                                                   if e.startswith("cas")]),
                                                len([e for e in echecs if e.startswith("cas")])))
    for e in echecs:
        print(" - " + e)
    if echecs:
        print("VERDICT : ROUGE")
        return 1
    print("VERDICT : VERT")
    return 0


if __name__ == "__main__":
    sys.exit(main())
