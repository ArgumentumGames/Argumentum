#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Le portage de la galerie 2sxc : trois arbres, un verdict par retouche.

Grain P24-207 du registre #458, issue #2815. Ce que l'outil prouve, hors ligne :

1. l'application installee (``Gallery7``) est l'amont 7.1.2 de ``2sic/app-gallery``
   **plus exactement deux retouches locales** (``package.json`` et
   ``package-lock.json``) ;
2. le portage (``Gallery7_7_21_2``) est l'amont 7.21.2 **a l'octet pres**, sauf la
   ligne du GUID de l'application, remise pour une installation a cote ;
3. chaque retouche locale est **a reporter** ou **a abandonner** : la decision est
   deduite des manifestes, pas ecrite en dur.

Les deux manifestes d'amont (``tools/2815-p24-208-amont-7-1-2.json`` et
``tools/2815-p24-208-amont-7-21-2.json``) portent, pour chaque fichier, son
sha256 et sa taille : ils sont la temoin du contenu amont, releve sur l'archive
publique du tag. Aucune reponse de GitHub n'est lue, aucun reseau n'est
utilise, aucune ecriture n'est faite.

Les fichiers sont lus dans les **blobs** (``git cat-file blob HEAD:<chemin>``) et
non dans l'arbre de travail : l'arbre de travail peut porter CRLF, le blob
jamais, et c'est le blob qui est versionne.

Sorties : 0 quand toutes les invariantes tiennent, 1 sinon (tous les fautifs
sont nommes, pas seulement le premier), 2 pour un usage faux.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

# Les deux arbres deposes au depot, et les deux manifestes d'amont.
DOSSIER_INSTALLE = "DNNPlatform/Portals/1/2sxc/Gallery7"
DOSSIER_PORTE = "DNNPlatform/Portals/1/2sxc/Gallery7_7_21_2"
MANIFESTE_712 = "tools/2815-p24-208-amont-7-1-2.json"
MANIFESTE_7212 = "tools/2815-p24-208-amont-7-21-2.json"

# Les deux seuls fichiers ou notre arbre installe s'ecarte de l'amont 7.1.2.
RETOUCHES_ATTENDUES = ("package.json", "package-lock.json")

# Le seul fichier ou le portage s'ecarte de l'amont 7.21.2.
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


def retouches_locales(contenu_amont, contenu_notre):
    """Les dependances dont la version change entre l'amont et notre arbre."""
    amont = dependances(contenu_amont)
    notre = dependances(contenu_notre)
    changes = []
    for nom in sorted(set(amont) | set(notre)):
        if amont.get(nom) != notre.get(nom):
            changes.append((nom, amont.get(nom), notre.get(nom)))
    return changes


def decider(changes, contenu_7212):
    """Pour chaque retouche : a reporter, ou a abandonner.

    Une retouche est **a abandonner** quand la dependance qu'elle touche
    n'existe plus dans la version cible : la porter n'aurait aucun effet.
    Elle est **a reporter** quand la dependance existe encore mais que la
    version differe : la version locale est alors a revoir.
    """
    cible = dependances(contenu_7212)
    verdicts = []
    for nom, version_amont, version_notre in changes:
        if nom not in cible:
            verdicts.append((nom, version_amont, version_notre, None,
                             "a abandonner", "la dependance n'existe plus dans 7.21.2"))
        else:
            verdicts.append((nom, version_amont, version_notre, cible[nom],
                             "a reporter", "la dependance existe encore, version a revoir"))
    return verdicts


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
    restaure = blob_porte.replace(nouveau.encode("utf-8"), ancien.encode("utf-8"))
    attendu = manifeste["fichiers"].get(ECART_ATTENDU_PORTE)
    if attendu is None:
        return False, nouveau, "le manifeste amont ne porte pas App_Data/app.xml"
    if sha256(restaure) != attendu["sha256"]:
        return False, nouveau, ("le app.xml du portage differe de l'amont par autre "
                                "chose que le GUID")
    return True, nouveau, "la seule difference est le GUID de l'application"


# ---------------------------------------------------------------- le rapport


def verifier(racine, dossier_installe, dossier_porte, manifeste_712, manifeste_7212):
    """Toutes les mesures et tous les verdicts. Rend un dictionnaire."""
    rapport = {"fautes": [], "mesures": {}}

    manquants, differents, en_trop = comparer_arbre(racine, dossier_installe, manifeste_712)
    rapport["mesures"]["installe"] = {
        "dossier": dossier_installe, "amont": manifeste_712["tag"],
        "manquants": manquants, "differents": differents, "en_trop": en_trop,
        "nb_amont": len(manifeste_712["fichiers"]),
    }
    if manquants:
        rapport["fautes"].append(
            "%s : %d fichier(s) de l'amont %s manquent : %s"
            % (dossier_installe, len(manquants), manifeste_712["tag"], ", ".join(manquants)))
    if en_trop:
        rapport["fautes"].append(
            "%s : %d fichier(s) qui ne sont pas dans l'amont %s : %s"
            % (dossier_installe, len(en_trop), manifeste_712["tag"], ", ".join(en_trop)))
    ecarts_installes = [f for f in differents if f not in RETOUCHES_ATTENDUES]
    if ecarts_installes:
        rapport["fautes"].append(
            "%s : %d fichier(s) s'ecartent de l'amont %s sans etre une retouche attendue : %s"
            % (dossier_installe, len(ecarts_installes), manifeste_712["tag"],
               ", ".join(ecarts_installes)))

    manquants_p, differents_p, en_trop_p = comparer_arbre(racine, dossier_porte, manifeste_7212)
    rapport["mesures"]["porte"] = {
        "dossier": dossier_porte, "amont": manifeste_7212["tag"],
        "manquants": manquants_p, "differents": differents_p, "en_trop": en_trop_p,
        "nb_amont": len(manifeste_7212["fichiers"]),
    }
    if manquants_p:
        rapport["fautes"].append(
            "%s : %d fichier(s) de l'amont %s manquent : %s"
            % (dossier_porte, len(manquants_p), manifeste_7212["tag"], ", ".join(manquants_p)))
    if en_trop_p:
        rapport["fautes"].append(
            "%s : %d fichier(s) qui ne sont pas dans l'amont %s : %s"
            % (dossier_porte, len(en_trop_p), manifeste_7212["tag"], ", ".join(en_trop_p)))
    ecarts_portes = [f for f in differents_p if f != ECART_ATTENDU_PORTE]
    if ecarts_portes:
        rapport["fautes"].append(
            "%s : %d fichier(s) s'ecartent de l'amont %s sans etre le GUID : %s"
            % (dossier_porte, len(ecarts_portes), manifeste_7212["tag"], ", ".join(ecarts_portes)))

    # les verdicts sur nos retouches
    contenu_712_amont = manifeste_712["contenus"].get("package.json")
    contenu_7212 = manifeste_7212["contenus"].get("package.json")
    blob_notre = contenu_blob(racine, dossier_installe + "/package.json")
    if contenu_712_amont is None or contenu_7212 is None or blob_notre is None:
        rapport["fautes"].append("package.json illisible : le verdict des retouches est impossible")
        rapport["mesures"]["verdicts"] = []
    else:
        changes = retouches_locales(contenu_712_amont, blob_notre.decode("utf-8"))
        verdicts = decider(changes, contenu_7212)
        rapport["mesures"]["verdicts"] = verdicts
        rapport["mesures"]["retouches"] = [c[0] for c in changes]
        noms = sorted(differents)
        if noms != sorted(RETOUCHES_ATTENDUES):
            rapport["fautes"].append(
                "les retouches locales ne sont pas celles annoncees : %s (annonce : %s)"
                % (", ".join(noms) or "aucune", ", ".join(RETOUCHES_ATTENDUES)))
        for nom, _, _, _, verdict, _ in verdicts:
            if verdict != "a abandonner":
                rapport["fautes"].append(
                    "la retouche %s est %s : la fiche dit qu'elle est a abandonner" % (nom, verdict))

    # le GUID du portage
    blob_app_xml = contenu_blob(racine, dossier_porte + "/" + ECART_ATTENDU_PORTE)
    ok, nouveau, explication = controler_guid(blob_app_xml, manifeste_7212)
    rapport["mesures"]["guid"] = {"ok": ok, "nouveau": nouveau, "explication": explication,
                                  "amont": manifeste_7212["guid_application"]}
    if not ok:
        rapport["fautes"].append("%s : %s" % (dossier_porte, explication))
    return rapport


def tableau_verdicts(verdicts):
    if not verdicts:
        return ["(aucune retouche locale)"]
    lignes = ["| Dependance | Version amont 7.1.2 | Version notre arbre | Version 7.21.2 | Verdict | Pourquoi |",
              "|---|---|---|---|---|---|"]
    for nom, v_amont, v_notre, v_cible, verdict, pourquoi in verdicts:
        lignes.append("| `%s` | %s | %s | %s | **%s** | %s |" % (
            nom, v_amont or "—", v_notre or "—", v_cible or "absente", verdict, pourquoi))
    return lignes


def rendre_markdown(rapport):
    mesures = rapport["mesures"]
    lignes = ["# Le portage de la galerie 2sxc", ""]
    installe = mesures["installe"]
    porte = mesures["porte"]
    lignes += [
        "Les mesures portent sur les **blobs versionnes** (`HEAD`), pas sur l'arbre de travail.",
        "",
        "## 1. L'application installee, face a l'amont %s" % installe["amont"],
        "",
        "- %d fichier(s) a l'amont, %d dans l'arbre versionne." % (
            installe["nb_amont"], installe["nb_amont"] - len(installe["manquants"])),
        "- ** fichiers qui s'ecartent de l'amont** : %s" % (
            ", ".join("`%s`" % f for f in installe["differents"]) or "aucun"),
        "- fichiers en trop : %s" % (", ".join("`%s`" % f for f in installe["en_trop"]) or "aucun"),
        "",
        "## 2. Le portage, face a l'amont %s" % porte["amont"],
        "",
        "- %d fichier(s) a l'amont, %d dans l'arbre versionne." % (
            porte["nb_amont"], porte["nb_amont"] - len(porte["manquants"])),
        "- ** fichiers qui s'ecartent de l'amont** : %s" % (
            ", ".join("`%s`" % f for f in porte["differents"]) or "aucun"),
        "- GUID de l'application : amont `%s`, portage `%s` — %s" % (
            mesures["guid"]["amont"], (mesures["guid"]["nouveau"] or "—"), mesures["guid"]["explication"]),
        "",
        "## 3. Le verdict, retouche par retouche",
        "",
    ]
    lignes += tableau_verdicts(mesures.get("verdicts", []))
    lignes += ["", "## 4. Les fautes", ""]
    if rapport["fautes"]:
        lignes += ["- " + f for f in rapport["fautes"]]
    else:
        lignes.append("Aucune.")
    return "\n".join(lignes) + "\n"


def rendre_json(rapport):
    return json.dumps(rapport, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main(argv=None):
    analyseur = argparse.ArgumentParser(
        description="Le portage de la galerie 2sxc : trois arbres, un verdict par retouche.")
    analyseur.add_argument("--racine", default=None,
                           help="la racine du depot (defaut : la racine du fichier)")
    analyseur.add_argument("--manifeste-712", default=None, help="le manifeste d'amont 7.1.2")
    analyseur.add_argument("--manifeste-7212", default=None, help="le manifeste d'amont 7.21.2")
    analyseur.add_argument("--dossier-installe", default=DOSSIER_INSTALLE,
                           help="le dossier de l'application installee, dans le depot")
    analyseur.add_argument("--dossier-porte", default=DOSSIER_PORTE,
                           help="le dossier du portage, dans le depot")
    analyseur.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = analyseur.parse_args(argv)

    ici = os.path.dirname(os.path.abspath(__file__))
    racine = os.path.abspath(args.racine) if args.racine else os.path.abspath(os.path.join(ici, ".."))
    manifeste_712 = args.manifeste_712 or os.path.join(racine, MANIFESTE_712)
    manifeste_7212 = args.manifeste_7212 or os.path.join(racine, MANIFESTE_7212)

    try:
        m712 = lire_manifeste(manifeste_712)
        m7212 = lire_manifeste(manifeste_7212)
        rapport = verifier(racine, args.dossier_installe, args.dossier_porte, m712, m7212)
    except Anomalie as exc:
        sys.stderr.write("ANOMALIE : %s\n" % exc)
        return 2

    if args.format == "json":
        sys.stdout.write(rendre_json(rapport))
    else:
        sys.stdout.write(rendre_markdown(rapport))
    return 1 if rapport["fautes"] else 0


if __name__ == "__main__":
    sys.exit(main())
