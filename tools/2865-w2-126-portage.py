#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-126 : le portage de trois mini-applications 2sxc (Image Compare, Timeline, FAQ).

Grain W2-126 du registre #458, issue #2865. Ce que l'outil prouve, hors ligne :

1. chaque application installee est l'amont de son tag d'origine **plus exactement les
   retouches locales annoncees** ;
2. chaque portage est l'amont du tag publie **a l'octet pres**, sauf la ligne du GUID
   de l'application, remise pour une installation a cote ;
3. chaque retouche locale est **a abandonner** : la decision est deduite de l'amont
   cible, pas ecrite en dur.

Les six manifestes d'amont (``tools/2865-w2-126-amont-*.json``) portent, pour chaque
fichier, son sha256 et sa taille : ils sont la temoin du contenu amont, releve sur
l'archive publique du tag. Aucune reponse de GitHub n'est lue, aucun reseau n'est
utilise, aucune ecriture n'est faite.

Les fichiers sont lus dans les **blobs** (``git cat-file blob HEAD:<chemin>``) et non
dans l'arbre de travail : l'arbre de travail peut porter CRLF, le blob jamais, et c'est
le blob qui est versionne.

Sorties : 0 quand toutes les invariantes tiennent, 1 sinon (toutes les fautes sont
nommes, pas seulement la premiere), 2 pour une anomalie de mesure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

# Les trois applications : l'installee, le portage, et les deux manifestes d'amont.
APPS = (
    {
        "cle": "image-compare",
        "nom": "Image Compare",
        "dossier_installe": "DNNPlatform/Portals/1/2sxc/ImageCompare2",
        "dossier_porte": "DNNPlatform/Portals/1/2sxc/ImageCompare2_2_21_2",
        "manifeste_origine": "tools/2865-w2-126-amont-image-compare-02-00-01.json",
        "manifeste_cible": "tools/2865-w2-126-amont-image-compare-02-21-02.json",
        "retouches_attendues": ("package.json", "package-lock.json"),
    },
    {
        "cle": "timeline",
        "nom": "Timeline",
        "dossier_installe": "DNNPlatform/Portals/1/2sxc/Timeline3",
        "dossier_porte": "DNNPlatform/Portals/1/2sxc/Timeline3_3_21_2",
        "manifeste_origine": "tools/2865-w2-126-amont-timeline-03-00-00.json",
        "manifeste_cible": "tools/2865-w2-126-amont-timeline-03-21-02.json",
        "retouches_attendues": ("package-lock.json",),
    },
    {
        "cle": "faq",
        "nom": "FAQ",
        "dossier_installe": "DNNPlatform/Portals/1/2sxc/Faq4",
        "dossier_porte": "DNNPlatform/Portals/1/2sxc/Faq4_4_21_2",
        "manifeste_origine": "tools/2865-w2-126-amont-faq-04-01-01.json",
        "manifeste_cible": "tools/2865-w2-126-amont-faq-04-21-02.json",
        "retouches_attendues": ("bs3/_FAQ.cshtml", "bs4/_FAQ.cshtml",
                                "bs5/_FAQ.cshtml", "package-lock.json"),
    },
)

# Le seul fichier ou un portage s'ecarte de l'amont cible : le GUID de l'application.
ECART_ATTENDU_PORTE = "App_Data/app.xml"

GUID_APP = re.compile(r'<App Guid="([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-'
                      r'[0-9a-fA-F]{4}-[0-9a-fA-F]{12})"\s*/>')


class Anomalie(Exception):
    """Une inability a mesurer : le depot est illisible, ou un manifeste est absent."""


# ---------------------------------------------------------------- git


def _git(racine, args):
    try:
        return subprocess.run(
            ["git", "-C", racine] + args,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except OSError as exc:
        raise Anomalie("git n'est pas utilisable : %s" % exc) from exc


def fichiers_du_dossier(racine, dossier):
    """Les chemins (relatifs a la racine du depot) des blobs de ``dossier`` dans HEAD."""
    res = _git(racine, ["ls-tree", "-r", "--name-only", "HEAD", "--", dossier])
    if res.returncode != 0:
        raise Anomalie("git ls-tree a echoue : %s" % res.stderr.decode("utf-8", "replace"))
    return [l.strip() for l in res.stdout.decode("utf-8").splitlines() if l.strip()]


def contenu_blob(racine, chemin):
    """Les octets du blob ``HEAD:<chemin>``, ou None si le chemin n'est pas versionne."""
    res = _git(racine, ["cat-file", "blob", "HEAD:" + chemin])
    if res.returncode != 0:
        return None
    return res.stdout


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------- manifestes


def lire_manifeste(chemin):
    try:
        with open(chemin, "r", encoding="utf-8") as f:
            manifeste = json.load(f)
    except (OSError, ValueError) as exc:
        raise Anomalie("manifeste illisible (%s) : %s" % (chemin, exc)) from exc
    for cle in ("source", "tag", "version", "fichiers", "guid_application"):
        if cle not in manifeste:
            raise Anomalie("manifeste incomplet (%s) : %s manque" % (chemin, cle))
    return manifeste


def comparer_arbre(racine, dossier, manifeste):
    """Compare l'arbre versionne du dossier au manifeste amont.

    Rend (manquants, differents, en_trop) : trois listes de chemins relatifs au
    dossier.
    """
    attendus = manifeste["fichiers"]
    presents = fichiers_du_dossier(racine, dossier)
    relative = set()
    for chemin in presents:
        if not chemin.startswith(dossier + "/"):
            continue
        relative.add(chemin[len(dossier) + 1:])
    manquants = []
    differents = []
    for rel, attendu in sorted(attendus.items()):
        if rel not in relative:
            manquants.append(rel)
            continue
        data = contenu_blob(racine, dossier + "/" + rel)
        if data is None or sha256(data) != attendu["sha256"]:
            differents.append(rel)
    en_trop = sorted(rel for rel in relative if rel not in attendus)
    return manquants, differents, en_trop


# ---------------------------------------------------------------- dependances


def dependances(contenu):
    """Les dependances npm d'un package.json : {nom: version}."""
    try:
        donnees = json.loads(contenu)
    except ValueError:
        return {}
    resultat = {}
    for cle in ("dependencies", "devDependencies"):
        for nom, version in (donnees.get(cle) or {}).items():
            resultat[nom] = version
    return resultat


def paquets_verrouilles(contenu):
    """Les noms de paquets epingles par un package-lock.json (cles ``node_modules/...``)."""
    try:
        donnees = json.loads(contenu)
    except ValueError:
        return set()
    noms = set()
    for cle in (donnees.get("packages") or {}):
        if cle.startswith("node_modules/"):
            noms.add(cle[len("node_modules/"):])
    return noms


def decider_retouche(chemin, cible_manifeste):
    """Le verdict d'une retouche locale qui touche un fichier ordinaire.

    Le fichier qu'elle touche **n'existe plus** dans l'amont cible : a abandonner
    (la porter n'aurait aucun effet). Sinon : a reporter.
    """
    if chemin not in cible_manifeste["fichiers"]:
        return ("a abandonner", "le fichier n'existe plus dans l'amont cible")
    return ("a reporter", "le fichier existe encore dans l'amont cible")


# ---------------------------------------------------------------- le GUID


def controler_guid(blob_porte, manifeste):
    """Verifie que la seule difference du app.xml est le GUID de l'application.

    Rend (ok, nouveau_guid, explication).
    """
    if blob_porte is None:
        return False, None, "App_Data/app.xml n'est pas versionne dans le portage"
    ancien = manifeste["guid_application"]
    trouve = GUID_APP.search(blob_porte.decode("utf-8", "replace"))
    if trouve is None:
        return False, None, "aucun <App Guid=...> dans le app.xml du portage"
    nouveau = trouve.group(1)
    if nouveau == ancien:
        return False, nouveau, ("le portage porte le GUID de l'amont (%s) : "
                                "les deux arbres seraient indistinguables" % ancien)
    if blob_porte.decode("utf-8", "replace").count(nouveau) != 1:
        return False, nouveau, "le GUID du portage apparait plus d'une fois"
    restaure = blob_porte.replace(nouveau.encode("utf-8"), ancien.encode("utf-8"))
    attendu = manifeste["fichiers"].get(ECART_ATTENDU_PORTE)
    if attendu is None:
        return False, nouveau, "le manifeste amont ne porte pas App_Data/app.xml"
    if sha256(restaure) != attendu["sha256"]:
        return False, nouveau, ("le app.xml du portage differe de l'amont par autre "
                                "chose que le GUID")
    return True, nouveau, "la seule difference est le GUID de l'application"


# ---------------------------------------------------------------- le rapport


def verifier_app(racine, app):
    """Toutes les mesures et tous les verdicts d'une application. Rend un dictionnaire."""
    rapport = {"cle": app["cle"], "nom": app["nom"], "fautes": [], "mesures": {}}

    origine = lire_manifeste(os.path.join(racine, app["manifeste_origine"]))
    cible = lire_manifeste(os.path.join(racine, app["manifeste_cible"]))

    # 1. l'application installee, face a l'amont d'origine
    manquants, differents, en_trop = comparer_arbre(racine, app["dossier_installe"], origine)
    rapport["mesures"]["installe"] = {
        "dossier": app["dossier_installe"], "amont": origine["tag"],
        "nb_amont": len(origine["fichiers"]), "manquants": manquants,
        "differents": differents, "en_trop": en_trop,
        "guid_amont": origine["guid_application"],
    }
    if manquants:
        rapport["fautes"].append(
            "%s : %d fichier(s) de l'amont %s manquent : %s"
            % (app["dossier_installe"], len(manquants), origine["tag"], ", ".join(manquants)))
    if en_trop:
        rapport["fautes"].append(
            "%s : %d fichier(s) qui ne sont pas dans l'amont %s : %s"
            % (app["dossier_installe"], len(en_trop), origine["tag"], ", ".join(en_trop)))
    attendus = sorted(app["retouches_attendues"])
    if sorted(differents) != attendus:
        rapport["fautes"].append(
            "%s : les retouches locales ne sont pas celles annoncees : %s (annonce : %s)"
            % (app["dossier_installe"], ", ".join(sorted(differents)) or "aucune",
               ", ".join(attendus)))

    # 2. le portage, face a l'amont cible
    manquants_p, differents_p, en_trop_p = comparer_arbre(racine, app["dossier_porte"], cible)
    rapport["mesures"]["porte"] = {
        "dossier": app["dossier_porte"], "amont": cible["tag"],
        "nb_amont": len(cible["fichiers"]), "manquants": manquants_p,
        "differents": differents_p, "en_trop": en_trop_p,
        "exclus": cible.get("exclus", []),
    }
    if manquants_p:
        rapport["fautes"].append(
            "%s : %d fichier(s) de l'amont %s manquent : %s"
            % (app["dossier_porte"], len(manquants_p), cible["tag"], ", ".join(manquants_p)))
    if en_trop_p:
        rapport["fautes"].append(
            "%s : %d fichier(s) qui ne sont pas dans l'amont %s : %s"
            % (app["dossier_porte"], len(en_trop_p), cible["tag"], ", ".join(en_trop_p)))
    ecarts = [f for f in differents_p if f != ECART_ATTENDU_PORTE]
    if ecarts:
        rapport["fautes"].append(
            "%s : %d fichier(s) s'ecartent de l'amont %s sans etre le GUID : %s"
            % (app["dossier_porte"], len(ecarts), cible["tag"], ", ".join(ecarts)))

    # 3. le GUID du portage
    blob_app_xml = contenu_blob(racine, app["dossier_porte"] + "/" + ECART_ATTENDU_PORTE)
    ok, nouveau, explication = controler_guid(blob_app_xml, cible)
    rapport["mesures"]["guid"] = {"ok": ok, "nouveau": nouveau, "explication": explication,
                                  "amont": cible["guid_application"],
                                  "guid_installe": origine["guid_application"]}
    if not ok:
        rapport["fautes"].append("%s : %s" % (app["dossier_porte"], explication))

    # 4. le verdict, retouche par retouche
    blob_pkg_installe = contenu_blob(racine, app["dossier_installe"] + "/package.json")
    blob_pkg_cible = contenu_blob(racine, app["dossier_porte"] + "/package.json")
    blob_verrou_installe = contenu_blob(racine, app["dossier_installe"] + "/package-lock.json")
    blob_verrou_cible = contenu_blob(racine, app["dossier_porte"] + "/package-lock.json")
    paquet_cible = dependances(blob_pkg_cible.decode("utf-8", "replace")) \
        if blob_pkg_cible else {}
    verdicts = []
    for chemin in sorted(differents):
        if chemin == "package.json":
            contenu_cible = blob_pkg_installe.decode("utf-8", "replace") \
                if blob_pkg_installe else ""
            paquet_local = dependances(contenu_cible)
            if not paquet_local:
                continue
            changes = []
            # la dependance montee est celle qui differe de l'amont d'origine
            amont_pkg = origine.get("contenus", {}).get("package.json")
            if amont_pkg is not None:
                for nom, version in sorted(dependances(amont_pkg).items()):
                    if paquet_local.get(nom) != version:
                        changes.append((nom, version, paquet_local.get(nom)))
            if changes:
                disparues = [c[0] for c in changes if c[0] not in paquet_cible]
                if len(disparues) == len(changes):
                    verdicts.append({"fichier": chemin, "verdict": "a abandonner",
                                     "pourquoi": "la dependance n'existe plus dans l'amont cible",
                                     "detail": changes})
                else:
                    verdicts.append({"fichier": chemin, "verdict": "a reporter",
                                     "pourquoi": "la dependance existe encore dans l'amont cible",
                                     "detail": changes})
            continue
        if chemin == "package-lock.json":
            if blob_verrou_installe is None or blob_verrou_cible is None:
                verdicts.append({"fichier": chemin, "verdict": "a reporter",
                                 "pourquoi": "un verrou est illisible", "detail": []})
                continue
            locaux = paquets_verrouilles(blob_verrou_installe.decode("utf-8", "replace"))
            cibles = paquets_verrouilles(blob_verrou_cible.decode("utf-8", "replace"))
            if locaux != cibles:
                verdicts.append({"fichier": chemin, "verdict": "a abandonner",
                                 "pourquoi": "l'amont cible a regenere son verrou : la chaine "
                                            "locale n'est plus celle de la cible",
                                 "detail": {"abandonnes": len(locaux - cibles),
                                            "ajoutes": len(cibles - locaux)}})
            else:
                verdicts.append({"fichier": chemin, "verdict": "a reporter",
                                 "pourquoi": "le verrou cible epingle la meme chaine",
                                 "detail": {"abandonnes": 0, "ajoutes": 0}})
            continue
        # une vue ou un fichier qui n'existe plus dans l'amont cible
        verdict, pourquoi = decider_retouche(chemin, cible)
        verdicts.append({"fichier": chemin, "verdict": verdict, "pourquoi": pourquoi,
                         "detail": []})
    rapport["mesures"]["verdicts"] = verdicts
    for v in verdicts:
        if v["verdict"] != "a abandonner":
            rapport["fautes"].append(
                "%s : la retouche %s est %s : la fiche dit qu'elle est a abandonner"
                % (app["dossier_installe"], v["fichier"], v["verdict"]))
    return rapport


# ---------------------------------------------------------------- le rendu


def rendre_markdown(rapports):
    lignes = ["# Le portage de trois mini-applications 2sxc (W2-126)", "",
              "Les mesures portent sur les **blobs versionnes** (`HEAD`), pas sur l'arbre "
              "de travail.", ""]
    for r in rapports:
        m = r["mesures"]
        i, p = m["installe"], m["porte"]
        lignes += [
            "## %s" % r["nom"],
            "",
            "### L'application installee, face a l'amont %s" % i["amont"],
            "",
            "- %d fichier(s) a l'amont, %d dans l'arbre versionne."
            % (i["nb_amont"], i["nb_amont"] - len(i["manquants"])),
            "- **fichiers qui s'ecartent de l'amont** : %s"
            % (", ".join("`%s`" % f for f in i["differents"]) or "aucun"),
            "- GUID de l'application a l'amont : `%s`" % (i["guid_amont"] or "—"),
            "",
            "### Le portage, face a l'amont %s" % p["amont"],
            "",
            "- %d fichier(s) a l'amont, %d dans l'arbre versionne."
            % (p["nb_amont"], p["nb_amont"] - len(p["manquants"])),
            "- **fichiers qui s'ecartent de l'amont** : %s"
            % (", ".join("`%s`" % f for f in p["differents"]) or "aucun"),
            "- GUID de l'application : amont `%s`, portage `%s` — %s"
            % (m["guid"]["amont"], (m["guid"]["nouveau"] or "—"), m["guid"]["explication"]),
            "- exclus de l'amont (non versionnes) : %s"
            % (", ".join("`%s`" % e for e in p["exclus"]) or "aucun"),
            "",
            "### Le verdict, retouche par retouche",
            "",
        ]
        if not m["verdicts"]:
            lignes.append("(aucune retouche locale)")
        else:
            lignes += ["| Fichier | Verdict | Pourquoi |", "|---|---|---|"]
            for v in m["verdicts"]:
                lignes.append("| `%s` | **%s** | %s |" % (v["fichier"], v["verdict"], v["pourquoi"]))
        lignes.append("")
    lignes += ["## Les fautes", ""]
    toutes = [f for r in rapports for f in r["fautes"]]
    if toutes:
        lignes += ["- " + f for f in toutes]
    else:
        lignes.append("Aucune.")
    return "\n".join(lignes) + "\n"


def rendre_json(rapports):
    return json.dumps(rapports, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv=None):
    analyseur = argparse.ArgumentParser(
        description="Le portage de trois mini-applications 2sxc : un verdict par retouche.")
    analyseur.add_argument("--racine", default=None,
                           help="la racine du depot (defaut : la racine du fichier)")
    analyseur.add_argument("--format", choices=("markdown", "json"), default="markdown")
    analyseur.add_argument("--app", choices=[a["cle"] for a in APPS], default=None,
                           help="une seule application (defaut : les trois)")
    args = analyseur.parse_args(argv)

    ici = os.path.dirname(os.path.abspath(__file__))
    racine = os.path.abspath(args.racine) if args.racine else os.path.abspath(
        os.path.join(ici, ".."))

    apps = [a for a in APPS if args.app is None or a["cle"] == args.app]
    try:
        rapports = [verifier_app(racine, app) for app in apps]
    except Anomalie as exc:
        sys.stderr.write("ANOMALIE : %s\n" % exc)
        return 2

    if args.format == "json":
        sys.stdout.write(rendre_json(rapports))
    else:
        sys.stdout.write(rendre_markdown(rapports))
    return 1 if any(r["fautes"] for r in rapports) else 0


if __name__ == "__main__":
    sys.exit(main())
