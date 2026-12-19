#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-80 (#2642) -- poser la garde anti-robot du formulaire de contact dans l'application servie.

La garde vit dans quatre fichiers de l'application Mobius Forms 5, sous PREFIXE : deux modifies
(api/FormController.cs, _Contact Form.cshtml) et deux nouveaux (api/Parts/AntiRobot.cs,
shared/_PotDeMiel.cshtml). L'outil les lit dans git, compare l'arbre servi a l'etat attendu, puis les
ecrit. Il ne touche a rien d'autre : ni base, ni web.config, ni recyclage, ni reseau.

MODES
  plan              lecture seule : pour chaque fichier change entre --base et --tete, l'etat servi
                    (avant / apres / absent / derogent), les fins de ligne, les tailles
  pose              ecrit : gardes --go, --autorisation, fenetre 00:00-05:00Z, siege, etat attendu
                    (tout a l'etat d'avant), taille du web.config servi, journal. Ajoute d'abord les
                    fichiers nouveaux, puis modifie les autres ; chaque fichier est relu et compare
  retour-arriere    ecrit le plan du retour ; `--appliquer --go --motif ...` l'execute depuis le
                    journal : fichiers modifies remis octet pour octet, fichiers nouveaux retires
  selftest          hors ligne, sur une fixture sous .tmp (faux depot git, arbre servi synthetique)

LECTURE SEULE PAR CONSTRUCTION (mode plan, retour-arriere sans --appliquer) : aucun fichier n'est
ouvert en ecriture, aucun processus PowerShell n'est lance.

ECRITURE (mode pose) : un fichier MODIFIE est reecrit en place -- son contenu seul change, ses droits
et son proprietaire restent -- apres une sauvegarde octet pour octet dans le journal, relue et
comparee. Un fichier NOUVEAU est cree en mode exclusif. Les fins de ligne sont celles du fichier
modifie, ou de son voisin pour un fichier nouveau.

CE QUE CET OUTIL NE FAIT PAS : il ne recompile rien et ne vide aucun cache -- l'application servie
relit-elle ces fichiers sans recyclage est a ETABLIR par le temoin de pose (voir la fiche) ; il
n'appelle pas la page ni le formulaire ; il ne corrige jamais les droits : un fichier nouveau dont
les droits different de son voisin est un ECART rapporte.
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile

SOURCE = None   # texte charge par un banc ; None en execution reelle (l'outil se lit lui-meme)

PREFIXE = "DNNPlatform/Portals/1/2sxc/MobiusForms5/live/"
FENETRE = (0, 5)                # heures UTC, borne finale exclue
LANE = "myia-web2"
MAX_FICHIERS = 8                # cette pose en compte 4 ; au-dela, ce n'est plus ce geste
JOURNAL = "journal.json"
PRIORITE = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)

_RE_FEU_VERT = re.compile(r"^https://github\.com/ArgumentumGames/Argumentum/(?:issues|pull)/\d+#issuecomment-\d+$")
_RE_SHA = re.compile(r"^[0-9a-f]{40}$")
_RE_COMPOSANT = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9 ._-]*$")   # un nom de fichier : pas de `:` (flux NTFS), pas de point initial

# Droits d'une liste de chemins : la ligne `D:` du SDDL (le DACL seul -- le proprietaire d'un
# fichier cree par la pose peut differer ; ses droits, eux, doivent etre ceux de son voisin).
PS_DACL = r"""
$ErrorActionPreference = 'Stop'
$chemins = [Console]::In.ReadToEnd() | ConvertFrom-Json
$i = 0
foreach ($c in $chemins) {
  try {
    $s = (Get-Acl -LiteralPath $c).Sddl
    if ($s -match 'D:(.*?)(S:.*)?$') { if ($Matches[1]) { "$i`t$($Matches[1])" } else { "$i`t" } } else { "$i`t" }
  } catch { "$i`t" }
  $i++
}
"""


# ------------------------------------------------------------------ empreinte, horloge, siege
def empreinte(texte):
    """sha256 du texte, fins de ligne ramenees a LF : celle du BLOB sous git."""
    return hashlib.sha256(texte.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def empreinte_octets(bruts):
    return hashlib.sha256(bruts).hexdigest()


def empreinte_outil():
    if SOURCE is not None:
        return empreinte(SOURCE)
    return empreinte(pathlib.Path(__file__).read_text(encoding="utf-8"))


def maintenant():
    return datetime.datetime.now(datetime.timezone.utc)


def hote():
    return socket.gethostname().strip().lower()


def dans_fenetre(heure):
    return FENETRE[0] <= heure < FENETRE[1]


# ------------------------------------------------------------------ gardes
def garde_autorisation(doc, blob, tete, chemins):
    """Rend la liste des ecarts ; vide = l'autorisation cite ce feu vert, CET outil, CE commit, CES fichiers."""
    if not isinstance(doc, dict):
        return ["autorisation : objet JSON attendu, %s" % ("absent" if doc is None else "lu : %r" % (doc,))]
    ecarts = []
    if doc.get("lane") != LANE:
        ecarts.append("autorisation.lane: %r lu, %r attendu" % (doc.get("lane"), LANE))
    if not _RE_FEU_VERT.match(doc.get("feu_vert") or ""):
        ecarts.append("autorisation.feu_vert : adresse d'un commentaire de l'issue attendue")
    if doc.get("par") != "ai-01":
        ecarts.append("autorisation.par: %r lu, 'ai-01' attendu" % (doc.get("par"),))
    if doc.get("blob") != blob:
        ecarts.append("autorisation.blob : l'empreinte nommee par le feu vert n'est pas celle de l'outil execute")
    if doc.get("tete") != tete:
        ecarts.append("autorisation.tete : le commit nomme par le feu vert n'est pas --tete")
    if doc.get("fichiers") != chemins:
        ecarts.append("autorisation.fichiers : la liste nommee par le feu vert n'est pas celle du commit (%s)"
                      % ", ".join(chemins))
    return ecarts


def charger_autorisation(valeur):
    if not valeur:
        return None
    try:
        if valeur.startswith("@"):
            valeur = pathlib.Path(valeur[1:]).read_text(encoding="utf-8-sig")
        return json.loads(valeur)
    except (OSError, ValueError) as e:
        return {"erreur": str(e)[:120]}


def garde_journal(chemin, racine=None):
    """La trace de pose : un DOSSIER nomme, a creer, hors de tout depot git et hors de l'arbre servi."""
    if not chemin:
        return ["--journal absent : aucune trace de pose ecrite"]
    p = pathlib.Path(chemin)
    ecarts = []
    if p.exists():
        ecarts.append("journal deja present : rien n'est ecrase dans %s" % p.name)
    if any((a / ".git").exists() for a in p.resolve().parents):
        ecarts.append("journal dans un depot git : %s" % p.name)
    if racine is not None:
        r = pathlib.Path(racine).resolve()
        if p.resolve() == r or r in p.resolve().parents:
            ecarts.append("journal dans l'arbre servi : %s" % p.name)
    return ecarts


def gardes_production(args, plan, doc, blob, siege, heure):
    """Gardes SANS ecriture d'une pose sur le site servi ; rend les ecarts (vide = autorisee)."""
    ecarts = []
    if not args.go:
        ecarts.append("--go absent")
    if args.lane != LANE:
        ecarts.append("--lane %r : seule la lane %r pose" % (args.lane, LANE))
    if siege != args.lane:
        ecarts.append("siege %r : la pose se fait depuis %r" % (siege, args.lane))
    if not dans_fenetre(heure):
        ecarts.append("hors fenetre %02d:00-%02d:00Z" % FENETRE)
    ecarts += garde_autorisation(doc, blob, plan["tete"], [f["chemin"] for f in plan["fichiers"]])
    if not args.config:
        ecarts.append("--config absent : taille du web.config servi non verifiee")
    else:
        try:
            lue = os.path.getsize(args.config)
        except OSError as e:
            ecarts.append("web.config servi : non lu (%s)" % type(e).__name__)
        else:
            if args.webconfig_size is None or lue != args.webconfig_size:
                ecarts.append("web.config servi : %d o lus, %s epinglees (--webconfig-size)" % (lue, args.webconfig_size))
    ecarts += garde_journal(args.journal, plan["racine"])
    return ecarts


def gardes_retour(args, siege):
    """Gardes d'un retour arriere EXECUTE. Un retour se motive toujours ; il n'attend ni fenetre ni
    feu vert : une pose qui casse se repare sans delai -- le motif reste dans la trace."""
    ecarts = []
    if not args.go:
        ecarts.append("--go absent")
    if args.lane != LANE:
        ecarts.append("--lane %r : seule la lane %r revient en arriere" % (args.lane, LANE))
    if siege != args.lane:
        ecarts.append("siege %r : le retour se fait depuis %r" % (siege, args.lane))
    if not (args.motif or "").strip():
        ecarts.append("--motif absent : le retour arriere est motive dans la trace")
    if not args.journal or not (pathlib.Path(args.journal) / JOURNAL).is_file():
        ecarts.append("--journal : dossier de la trace de pose absent, ou sans %s" % JOURNAL)
    return ecarts


# ------------------------------------------------------------------ lecture : git, arbre servi, droits
def git(depot, *args):
    p = subprocess.run(["git", "-C", str(depot)] + list(args), capture_output=True, creationflags=PRIORITE)
    if p.returncode != 0:
        raise SystemExit("REFUS: git %s a echoue (rc=%s) : %s" % (
            args[0], p.returncode, p.stderr.decode("utf-8", "replace").strip()[:240]))
    return p.stdout


def resoudre(depot, ref):
    sha = git(depot, "rev-parse", "--verify", "--quiet", ref + "^{commit}").decode("ascii").strip()
    if not _RE_SHA.match(sha):
        raise SystemExit("REFUS: %r n'est pas une revision du depot" % ref)
    return sha


def nom_valide(chemin):
    """Chaque composant : lettres, chiffres, `_`, espace, point, tiret ; jamais de point ni d'espace
    final (sous Windows « x. » et « x  » designent « x »), jamais de composant vide."""
    return all(_RE_COMPOSANT.match(c) and c.rstrip(" .") == c for c in chemin.split("/"))


def fichiers_changes(depot, base, tete):
    """Les fichiers changes sous PREFIXE, ajouts d'abord ; tout le reste est refuse."""
    brut = git(depot, "diff", "--name-status", "--no-renames", base, tete, "--", PREFIXE).decode("utf-8")
    entrees = []
    for ligne in brut.splitlines():
        if not ligne.strip():
            continue
        champs = ligne.split("\t")
        statut, chemin = champs[0], champs[-1]
        if statut not in ("A", "M"):
            raise SystemExit("REFUS: %s %s : la pose ne sait qu'ajouter ou modifier" % (statut, chemin))
        if not chemin.startswith(PREFIXE):
            raise SystemExit("REFUS: %s est hors de %s" % (chemin, PREFIXE))
        rel = chemin[len(PREFIXE):]
        if not nom_valide(rel):
            raise SystemExit("REFUS: nom de fichier inattendu : %s" % chemin)
        entrees.append({"statut": "ajoute" if statut == "A" else "modifie", "chemin": rel})
    if len(entrees) > MAX_FICHIERS:
        raise SystemExit("REFUS: %d fichiers changes, %d au plus attendus" % (len(entrees), MAX_FICHIERS))
    # les fichiers nouveaux d'abord : le code et le gabarit existent avant d'etre references
    entrees.sort(key=lambda e: (e["statut"] != "ajoute", e["chemin"]))
    return entrees


def lire_blob(depot, ref, chemin):
    bruts = git(depot, "cat-file", "blob", "%s:%s" % (ref, chemin))
    try:
        return bruts.decode("utf-8")
    except UnicodeDecodeError:
        raise SystemExit("REFUS: %s n'est pas de l'UTF-8 ; la pose ne le reecrit pas a l'aveugle" % chemin)


def lire_servi(racine, chemin):
    """Les octets du fichier servi, ou None s'il est absent."""
    p = pathlib.Path(racine) / chemin
    if p.is_symlink() or (p.exists() and not p.is_file()):
        raise SystemExit("REFUS: %s n'est pas un fichier ordinaire de l'arbre servi" % chemin)
    return p.read_bytes() if p.is_file() else None


def fins_du(texte):
    return "\r\n" if "\r\n" in texte else "\n"


def en_fins(texte, fins):
    return texte.replace("\r\n", "\n").replace("\n", fins).encode("utf-8")


def voisin(racine, chemin):
    """Un fichier ordinaire du meme dossier : fins de ligne et droits a emprunter pour un fichier nouveau."""
    nom = pathlib.PurePosixPath(chemin).name
    dossier = pathlib.Path(racine) / pathlib.PurePosixPath(chemin).parent
    candidats = sorted((q for q in dossier.iterdir()
                        if q.is_file() and not q.is_symlink() and q.name != nom), key=lambda q: q.name)
    return candidats[0] if candidats else None


def qualifie(bruts, source, cible):
    """'absent' | 'avant' | 'apres' | 'deroge' ; fins de ligne a part."""
    if bruts is None:
        return "absent"
    try:
        texte = bruts.decode("utf-8")
    except UnicodeDecodeError:
        return "deroge"
    e = empreinte(texte)
    if source is not None and e == empreinte(source):
        return "avant"
    return "apres" if e == empreinte(cible) else "deroge"


def etablir_plan(depot, racine, base, tete):
    depot, racine = str(pathlib.Path(depot)), str(pathlib.Path(racine))
    if not pathlib.Path(racine).is_dir():
        raise SystemExit("REFUS: --racine %s n'est pas un dossier" % racine)
    base, tete = resoudre(depot, base), resoudre(depot, tete)
    entrees = fichiers_changes(depot, base, tete)
    if not entrees:
        raise SystemExit("RIEN A POSER: aucun fichier change sous %s entre ces deux revisions" % PREFIXE)
    fichiers = []
    for e in entrees:
        complet = PREFIXE + e["chemin"]
        cible = lire_blob(depot, tete, complet)
        source = lire_blob(depot, base, complet) if e["statut"] == "modifie" else None
        brut = lire_servi(racine, e["chemin"])
        f = dict(e, cible=cible, source=source, brut=brut, etat=qualifie(brut, source, cible),
                 fins="\r\n", reference="defaut")
        if f["etat"] == "absent" and e["statut"] == "modifie":
            f["etat"] = "absent-inattendu"
        if e["statut"] == "modifie" and brut is not None:
            f["reference"] = "lui-meme"
            try:
                f["fins"] = fins_du(brut.decode("utf-8"))
            except UnicodeDecodeError:
                pass
        else:
            v = voisin(racine, e["chemin"])
            if v is not None:
                f["reference"] = v.relative_to(racine).as_posix()
                try:
                    f["fins"] = fins_du(v.read_bytes().decode("utf-8"))
                except UnicodeDecodeError:
                    pass
        fichiers.append(f)
    return {"depot": depot, "racine": racine, "base": base, "tete": tete, "fichiers": fichiers}


def verdict(plan):
    etats = [f["etat"] for f in plan["fichiers"]]
    if all(e in ("avant", "absent") for e in etats):
        return "avant"
    return "apres" if all(e == "apres" for e in etats) else "deroge"


def imprime_plan(plan):
    print("PLAN (lecture seule) -- %s" % maintenant().strftime("%Y-%m-%d %H:%M:%SZ"))
    print("depot         : %s" % plan["depot"])
    print("racine servie : %s" % plan["racine"])
    print("base %s -> tete %s : %d fichier(s)" % (plan["base"][:12], plan["tete"][:12], len(plan["fichiers"])))
    for n, f in enumerate(plan["fichiers"], 1):
        print(" %d. %-8s %-32s servi=%-16s fins=%-4s (comme %-22s) %6d -> %6d octets" % (
            n, f["statut"], f["chemin"], f["etat"], "CRLF" if f["fins"] == "\r\n" else "LF", f["reference"],
            len(f["brut"] or b""), len(en_fins(f["cible"], f["fins"]))))
    v = verdict(plan)
    print("verdict       : %s" % {"avant": "TOUT A L'ETAT D'AVANT : posable",
                                  "apres": "DEJA POSEE : les fichiers servis sont ceux de la tete"}.get(
                                      v, "REFUS : etat inattendu ; rien ne sera ecrit"))
    return v


def lire_dacls(chemins):
    """Le DACL de chaque chemin, dans l'ordre ; None quand il ne peut pas etre lu."""
    chemins = [str(c) for c in chemins]
    if not chemins:
        return []
    exe = shutil.which("powershell") or shutil.which("pwsh")
    if not exe:
        return [None] * len(chemins)
    try:
        p = subprocess.run([exe, "-NoProfile", "-NonInteractive", "-Command", PS_DACL],
                           input=json.dumps(chemins), capture_output=True, text=True, timeout=120,
                           creationflags=PRIORITE)
    except (OSError, subprocess.SubprocessError):
        return [None] * len(chemins)
    resultat = [None] * len(chemins)
    for ligne in p.stdout.splitlines():
        champs = ligne.rstrip("\r").split("\t", 1)
        if len(champs) == 2 and champs[0].isdigit() and int(champs[0]) < len(chemins) and champs[1]:
            resultat[int(champs[0])] = champs[1]
    return resultat


# ------------------------------------------------------------------ ecriture
def ecrire_journal(dossier, trac):
    tmp = dossier / (JOURNAL + ".tmp")
    tmp.write_text(json.dumps(trac, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, dossier / JOURNAL)


def ecrire_en_place(chemin, bruts):
    """Change le CONTENU d'un fichier existant sans le remplacer : droits et proprietaire inchanges.
    Ouvert sans troncature : un echec a l'ouverture laisse le fichier intact."""
    with open(chemin, "r+b") as f:
        f.seek(0)
        f.write(bruts)
        f.truncate()
        f.flush()
        os.fsync(f.fileno())


def creer(chemin, bruts):
    """Cree un fichier qui ne doit pas exister (mode exclusif)."""
    with open(chemin, "xb") as f:
        f.write(bruts)
        f.flush()
        os.fsync(f.fileno())


def rattraper(racine, f):
    """Apres un echec d'ecriture : remet CE fichier a son etat d'avant."""
    p = racine / f["chemin"]
    if f["statut"] == "modifie":
        ecrire_en_place(p, f["brut"])
    elif p.exists():
        os.unlink(p)


def poser(plan, journal, simuler_arret=None, lecteur_dacls=lire_dacls):
    """ECRIT. Rend 0 (pose faite, ou deja faite) ou 2 (pose faite, ecarts a lire) ; refuse avant toute
    ecriture si l'arbre servi n'est pas a l'etat d'avant."""
    v = verdict(plan)
    if v != "avant":
        imprime_plan(plan)
        if v == "apres":
            print("RIEN ECRIT.")
            return 0
        raise SystemExit("REFUS: l'arbre servi n'est pas a l'etat d'avant ; rien n'est ecrit")
    racine, dossier = pathlib.Path(plan["racine"]), pathlib.Path(journal)
    try:
        dossier.mkdir()
    except FileExistsError:
        raise SystemExit("REFUS: journal deja present : rien n'est ecrase dans %s" % dossier)
    (dossier / "avant").mkdir()
    trac = {"outil": {"nom": pathlib.Path(__file__).name, "empreinte": empreinte_outil()},
            "date": maintenant().strftime("%Y-%m-%dT%H:%M:%SZ"), "lane": LANE, "hote": hote(),
            "depot": plan["depot"], "racine": plan["racine"], "base": plan["base"], "tete": plan["tete"],
            "statut": "en-cours", "droits": "non lus", "ecarts": [], "fichiers": []}
    # 1. sauvegarde octet pour octet de chaque fichier modifie, relue et comparee
    for f in plan["fichiers"]:
        e = {"chemin": f["chemin"], "statut": f["statut"], "fins": f["fins"],
             "empreinte_apres": empreinte(f["cible"]), "ecrit": False}
        if f["statut"] == "modifie":
            copie = dossier / "avant" / f["chemin"]
            copie.parent.mkdir(parents=True, exist_ok=True)
            creer(copie, f["brut"])
            if empreinte_octets(copie.read_bytes()) != empreinte_octets(f["brut"]):
                raise SystemExit("ECHEC: la sauvegarde de %s relue differait ; rien n'est ecrit dans l'arbre servi"
                                 % f["chemin"])
            e.update(sha256_avant=empreinte_octets(f["brut"]), taille_avant=len(f["brut"]),
                     copie=copie.relative_to(dossier).as_posix())
        trac["fichiers"].append(e)
    # 2. droits avant ecriture : ceux des fichiers modifies, ceux des voisins des fichiers nouveaux
    demandes, clefs = [], []
    for f in plan["fichiers"]:
        if f["statut"] == "modifie":
            demandes.append(racine / f["chemin"])
            clefs.append(f["chemin"])
        elif f["reference"] != "defaut":
            demandes.append(racine / f["reference"])
            clefs.append(f["chemin"])
    attendus = dict(zip(clefs, lecteur_dacls(demandes)))
    ecrire_journal(dossier, trac)
    # 3. ecriture, une par une, relue et comparee
    try:
        for n, (f, e) in enumerate(zip(plan["fichiers"], trac["fichiers"]), 1):
            if simuler_arret is not None and n > simuler_arret:
                raise SystemExit("BANC: arret simule avant le fichier %d" % n)
            bruts = en_fins(f["cible"], f["fins"])
            p = racine / f["chemin"]
            try:
                if f["statut"] == "ajoute":
                    creer(p, bruts)
                else:
                    ecrire_en_place(p, bruts)
                if empreinte_octets(p.read_bytes()) != empreinte_octets(bruts):
                    raise OSError("relu different")
            except (OSError, ValueError) as ex:
                rattraper(racine, f)
                raise SystemExit("ECHEC: %s non ecrit correctement (%s) ; ce fichier est remis a l'etat d'avant ; "
                                 "les precedents restent poses : retour-arriere sur %s" % (f["chemin"], ex, dossier))
            e.update(ecrit=True, sha256_ecrit=empreinte_octets(bruts), taille_apres=len(bruts))
            ecrire_journal(dossier, trac)
            print("ecrit %-8s %s : %d octets" % (f["statut"], f["chemin"], len(bruts)))
    finally:
        ecrire_journal(dossier, trac)
    # 4. droits apres ecriture : inchanges pour un fichier modifie, ceux du voisin pour un fichier nouveau
    demandes, clefs = [], []
    for f in plan["fichiers"]:
        demandes.append(racine / f["chemin"])
        clefs.append(("apres", f["chemin"]))
        if f["statut"] == "ajoute" and f["reference"] != "defaut":
            demandes.append(racine / f["reference"])
            clefs.append(("voisin", f["chemin"]))
    lus = dict(zip(clefs, lecteur_dacls(demandes)))
    if lus and all(d is not None for d in lus.values()):
        trac["droits"] = "verifies"
    for e in trac["fichiers"]:
        e["dacl"] = lus.get(("apres", e["chemin"]))
        attendu = attendus.get(e["chemin"]) if e["statut"] == "modifie" else lus.get(("voisin", e["chemin"]))
        if attendu is not None and e["dacl"] != attendu:
            trac["ecarts"].append("droits de %s differents de ceux d'avant ou de son voisin" % e["chemin"])
    # 5. etat final relu
    for f in plan["fichiers"]:
        if qualifie(lire_servi(racine, f["chemin"]), f["source"], f["cible"]) != "apres":
            trac["ecarts"].append("%s relu different de la tete" % f["chemin"])
    trac["statut"] = "pose" if not trac["ecarts"] else "pose-avec-ecarts"
    ecrire_journal(dossier, trac)
    print("POSE %s -- %s : %d fichier(s), droits %s ; trace : %s" % (
        "FAITE" if not trac["ecarts"] else "FAITE AVEC ECARTS", trac["date"], len(trac["fichiers"]),
        trac["droits"], dossier))
    for ecart in trac["ecarts"]:
        print("  ECART : %s" % ecart)
    print("TEMOIN DE POSE a jouer tout de suite (hors outil, voir la fiche) : la page du formulaire repond 200 "
          "et porte le champ leurre ; un envoi dont le leurre est rempli recoit 400 SANS corps et laisse une trace "
          "\"Refus anti-robot\", aucune entite. Un 400 AVEC un corps est le defaut actuel, pas un refus : retour-arriere.")
    return 0 if not trac["ecarts"] else 2


def retour(dossier, racine, motif, appliquer=False):
    """Retour arriere depuis la trace de pose. Sans `appliquer` : le plan, rien n'est ecrit.
    Rend 0 quand l'arbre servi est revenu a l'etat d'avant."""
    dossier, racine = pathlib.Path(dossier), pathlib.Path(racine)
    trac = json.loads((dossier / JOURNAL).read_text(encoding="utf-8"))
    if trac.get("statut") == "retour":
        print("RIEN A FAIRE: retour arriere deja joue le %s (%s)." % (trac["retour"]["date"], trac["retour"]["motif"]))
        return 0
    actions = []
    for e in trac["fichiers"]:
        brut = lire_servi(racine, e["chemin"])
        h = empreinte_octets(brut) if brut is not None else None
        if e["statut"] == "modifie":
            suite = ("deja-revenu" if h == e.get("sha256_avant")
                     else "remettre" if e.get("ecrit") and h == e.get("sha256_ecrit") else "deroge")
        else:
            suite = ("deja-retire" if brut is None
                     else "retirer" if e.get("ecrit") and h == e.get("sha256_ecrit") else "deroge")
        actions.append((e, suite))
    print("RETOUR ARRIERE (%s) -- %s" % ("APPLIQUE" if appliquer else "plan, rien n'est ecrit",
                                          maintenant().strftime("%Y-%m-%d %H:%M:%SZ")))
    for e, suite in actions:
        print("  %-8s %-32s %s" % (e["statut"], e["chemin"], suite))
    derogents = [e["chemin"] for e, suite in actions if suite == "deroge"]
    if derogents:
        raise SystemExit("REFUS: ni poses ni a l'etat d'avant : %s ; rien n'est ecrit" % ", ".join(derogents))
    if all(suite.startswith("deja") for _, suite in actions):
        print("RIEN A FAIRE: deja revenu a l'etat d'avant.")
        return 0
    if not appliquer:
        print("A executer avec --appliquer --go --motif \"...\".")
        return 0
    reste = [(e, suite) for e, suite in reversed(actions) if not suite.startswith("deja")]
    trac["retour"] = {"date": maintenant().strftime("%Y-%m-%dT%H:%M:%SZ"), "motif": motif.strip(), "actions": []}
    while reste:
        e, suite = reste[0]
        p = racine / e["chemin"]
        try:
            if suite == "remettre":
                bruts = (dossier / e["copie"]).read_bytes()
                if empreinte_octets(bruts) != e["sha256_avant"]:
                    raise OSError("la sauvegarde ne correspond plus a la trace")
                ecrire_en_place(p, bruts)
                if empreinte_octets(p.read_bytes()) != e["sha256_avant"]:
                    raise OSError("relu different")
            else:
                os.unlink(p)          # contenu compare a la trace a l'instant, au plan
                if p.exists():
                    raise OSError("toujours present")
        except (OSError, ValueError) as ex:
            trac["statut"] = "retour-partiel"
            ecrire_journal(dossier, trac)
            raise SystemExit("ECHEC: retour de %s (%s) ; reste a faire : %s ; trace : %s"
                             % (e["chemin"], ex, ", ".join(x["chemin"] for x, _ in reste), dossier))
        trac["retour"]["actions"].append({"chemin": e["chemin"], "action": suite})
        reste.pop(0)
        ecrire_journal(dossier, trac)
    trac["statut"] = "retour"
    ecrire_journal(dossier, trac)
    print("RETOUR ARRIERE FAIT : %d fichier(s) ; trace : %s" % (len(trac["retour"]["actions"]), dossier))
    return 0


# ------------------------------------------------------------------ banc
def fabriquer_fixture(banc_dir):
    """Un faux depot git (base, puis tete) et un arbre servi synthetique en CRLF : rien de servi."""
    banc_dir = pathlib.Path(banc_dir)
    banc_dir.mkdir(parents=True, exist_ok=True)
    d = pathlib.Path(tempfile.mkdtemp(prefix="w280-", dir=str(banc_dir)))
    depot, servi = d / "depot", d / "servi"
    identite = ["-c", "core.autocrlf=false", "-c", "user.name=banc", "-c", "user.email=banc@example.invalid",
                "-c", "commit.gpgsign=false"]

    def ecrire(racine, chemin, texte, fins):
        p = (racine / PREFIXE / chemin) if racine is depot else (racine / chemin)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(en_fins(texte, fins))

    base = {"api/FormController.cs": "ligne 1\nligne 2\n", "_Contact Form.cshtml": "<div>a</div>\n",
            "api/Parts/Recaptcha.cs": "class Recaptcha {}\n", "shared/_Terms.cshtml": "<input>\n"}
    for chemin, texte in base.items():
        ecrire(depot, chemin, texte, "\n")
        ecrire(servi, chemin, texte, "\r\n")
    git(depot, "init", "-q")
    git(depot, *(identite + ["add", "-A"]))
    git(depot, *(identite + ["commit", "-q", "-m", "base"]))
    tete = {"api/FormController.cs": "ligne 1\nligne 0\nligne 2\n",
            "_Contact Form.cshtml": "<div>a</div>\n<div>b</div>\n",
            "api/Parts/AntiRobot.cs": "class AntiRobot {}\n", "shared/_PotDeMiel.cshtml": "<input leurre>\n"}
    for chemin, texte in tete.items():
        ecrire(depot, chemin, texte, "\n")
    git(depot, *(identite + ["add", "-A"]))
    git(depot, *(identite + ["commit", "-q", "-m", "tete"]))
    return {"dossier": d, "depot": str(depot), "servi": str(servi), "base": resoudre(str(depot), "HEAD~1"),
            "tete": resoudre(str(depot), "HEAD"),
            "attendu": ["api/Parts/AntiRobot.cs", "shared/_PotDeMiel.cshtml", "_Contact Form.cshtml",
                        "api/FormController.cs"]}


def selftest(banc_dir=None):
    total, ok = [0], [0]

    def verifie(nom, condition):
        total[0] += 1
        ok[0] += 1 if condition else 0
        print("  [%s] %s" % ("ok" if condition else "ECHEC", nom))

    def refuse(fonction, *args, **kw):
        """Vrai si la fonction leve SystemExit portant REFUS, RIEN ou ECHEC."""
        try:
            fonction(*args, **kw)
        except SystemExit as e:
            return any(mot in str(e) for mot in ("REFUS", "RIEN", "ECHEC", "BANC"))
        return False

    def passe(fonction, *args, **kw):
        """Vrai si la fonction ne leve rien."""
        try:
            fonction(*args, **kw)
        except SystemExit as e:
            print("    leve : %s" % str(e)[:160])
            return False
        return True

    def etat_servi(servi):
        return {p.relative_to(servi).as_posix(): p.read_bytes() for p in servi.rglob("*") if p.is_file()}

    nom_accepte = nom_valide

    texte = "a\r\nb\nC"
    verifie("empreinte : CRLF et LF donnent la meme valeur", empreinte(texte) == empreinte("a\nb\nC"))
    verifie("en_fins : CRLF puis LF", en_fins(texte, "\r\n") == b"a\r\nb\r\nC" and en_fins(texte, "\n") == b"a\nb\nC")
    verifie("fins_du : CRLF si presente, sinon LF", fins_du("a\r\nb") == "\r\n" and fins_du("a\nb") == "\n")
    verifie("fenetre : bornes", dans_fenetre(0) and dans_fenetre(4) and not dans_fenetre(5) and not dans_fenetre(23))
    verifie("noms acceptes", all(nom_accepte(c) for c in ("api/Parts/AntiRobot.cs", "_Contact Form.cshtml",
                                                          "shared/_PotDeMiel.cshtml")))
    verifie("noms refuses", not any(nom_accepte(c) for c in ("../x.cs", "a/../b.cs", "a\\b.cs", "C:x.cs", ".cache/x.cs",
                                                              "a/ b.cs", "a./b.cs", "a//b.cs")))
    verifie("qualifie : absent, avant, apres, deroge, non UTF-8",
            qualifie(None, "a\n", "b\n") == "absent" and qualifie(b"a\r\n", "a\n", "b\n") == "avant"
            and qualifie(b"b\n", "a\n", "b\n") == "apres" and qualifie(b"c", "a\n", "b\n") == "deroge"
            and qualifie(b"\xff", "a\n", "b\n") == "deroge")

    fx = fabriquer_fixture(banc_dir or (pathlib.Path(__file__).resolve().parents[1] / ".tmp" / "w280-pose-banc"))
    servi = pathlib.Path(fx["servi"])
    originaux = etat_servi(servi)
    en_depot = any((a / ".git").exists() for a in fx["dossier"].resolve().parents)
    ailleurs = os.path.join(tempfile.gettempdir(), "w280-journal-inexistant-%d" % os.getpid())
    verifie("journal : refuse absent, present, dans l'arbre servi ; accepte ailleurs",
            len(garde_journal(None)) == 1 and garde_journal(ailleurs) == []
            and any("deja present" in x for x in garde_journal(str(fx["dossier"])))
            and any("arbre servi" in x for x in garde_journal(str(servi / "j"), str(servi))))
    verifie("journal : refuse en depot", not en_depot or any(
        "depot git" in x for x in garde_journal(str(fx["dossier"] / "j")))
        and any("depot git" in x for x in garde_journal(str(servi / "j"), str(servi))))

    plan = etablir_plan(fx["depot"], fx["servi"], fx["base"], fx["tete"])
    verifie("plan : quatre fichiers, ajouts d'abord", [f["chemin"] for f in plan["fichiers"]] == fx["attendu"]
            and [f["statut"] for f in plan["fichiers"]] == ["ajoute", "ajoute", "modifie", "modifie"])
    verifie("plan : etats d'avant, fins CRLF, references nommees",
            [f["etat"] for f in plan["fichiers"]] == ["absent", "absent", "avant", "avant"]
            and all(f["fins"] == "\r\n" for f in plan["fichiers"])
            and [f["reference"] for f in plan["fichiers"]] == ["api/Parts/Recaptcha.cs", "shared/_Terms.cshtml",
                                                                 "lui-meme", "lui-meme"]
            and verdict(plan) == "avant" and etat_servi(servi) == originaux)
    verifie("plan : base par defaut tete~1, meme resultat",
            etablir_plan(fx["depot"], fx["servi"], fx["tete"] + "~1", fx["tete"])["fichiers"] == plan["fichiers"])

    webconfig = fx["dossier"] / "web.config"
    webconfig.write_bytes(b"<configuration />\n")
    args = argparse.Namespace(go=True, lane=LANE, autorisation=None, config=str(webconfig),
                              webconfig_size=webconfig.stat().st_size, journal=ailleurs)
    blob = "b" * 64
    bon = {"lane": LANE, "feu_vert": "https://github.com/ArgumentumGames/Argumentum/issues/2642#issuecomment-1",
           "par": "ai-01", "blob": blob, "tete": plan["tete"], "fichiers": [f["chemin"] for f in plan["fichiers"]]}

    def ecarts_de(**mutation):
        a = argparse.Namespace(**dict(vars(args), **{k: v for k, v in mutation.items() if k in vars(args)}))
        return gardes_production(a, plan, mutation.get("doc", bon), mutation.get("blob", blob),
                                 mutation.get("siege", LANE), mutation.get("heure", 2))

    verifie("gardes pose : toutes levees", ecarts_de() == [])
    refus = {"--go absent": dict(go=False), "--lane": dict(lane="autre"), "siege": dict(siege="autre-hote"),
             "hors fenetre": dict(heure=12), "objet JSON attendu": dict(doc=None),
             "autorisation.lane": dict(doc=dict(bon, lane="autre")),
             "autorisation.feu_vert": dict(doc=dict(bon, feu_vert="https://example.com/x")),
             "autorisation.par": dict(doc=dict(bon, par="web2")),
             "autorisation.blob": dict(blob="0" * 64), "autorisation.tete": dict(doc=dict(bon, tete="d" * 40)),
             "autorisation.fichiers": dict(doc=dict(bon, fichiers=list(reversed(bon["fichiers"])))),
             "--config absent": dict(config=None), "web.config servi": dict(webconfig_size=1),
             "epinglees": dict(webconfig_size=None), "--journal absent": dict(journal=None),
             "journal deja present": dict(journal=str(fx["dossier"])),
             "arbre servi": dict(journal=str(servi / "journal"))}
    for mot, mutation in refus.items():
        verifie("gardes pose : %s refuse" % mot, any(mot in x for x in ecarts_de(**mutation)))
    args_retour = argparse.Namespace(go=True, lane=LANE, motif="banc", journal=str(fx["dossier"] / "journal"))
    for mot, mutation, siege in (("--go absent", dict(go=False), LANE), ("--lane", dict(lane="autre"), LANE),
                                 ("siege", dict(), "autre-hote"), ("--motif absent", dict(motif=" "), LANE),
                                 ("--journal", dict(journal=str(fx["dossier"] / "absent")), LANE)):
        verifie("gardes retour : %s refuse" % mot, any(
            mot in x for x in gardes_retour(argparse.Namespace(**dict(vars(args_retour), **mutation)), siege)))

    journal = fx["dossier"] / "journal"
    verifie("pose : rendu 0", poser(plan, journal) == 0)
    octets_tete = {f["chemin"]: en_fins(f["cible"], "\r\n") for f in plan["fichiers"]}
    poses = etat_servi(servi)
    verifie("pose : quatre fichiers ecrits en CRLF, octets de la tete, rien d'autre",
            poses == dict(originaux, **octets_tete))
    trac = json.loads((journal / JOURNAL).read_text(encoding="utf-8"))
    verifie("pose : trace complete, sauvegardes octet pour octet",
            trac["statut"] == "pose" and trac["tete"] == fx["tete"] and len(trac["fichiers"]) == 4
            and all(e["ecrit"] and e["sha256_ecrit"] for e in trac["fichiers"])
            and all(e.get("copie") and (journal / e["copie"]).read_bytes() == originaux[e["chemin"]]
                    for e in trac["fichiers"] if e["statut"] == "modifie"))
    verifie("gardes retour : toutes levees", gardes_retour(args_retour, LANE) == [])
    if sys.platform == "win32":
        verifie("pose : droits lus et conformes (modifies inchanges, nouveaux comme leur voisin)",
                trac["droits"] == "verifies" and not trac["ecarts"])
    plan = etablir_plan(fx["depot"], fx["servi"], fx["base"], fx["tete"])
    verifie("plan apres pose : deja posee ; poser de nouveau n'ecrit rien",
            verdict(plan) == "apres" and poser(plan, journal) == 0 and not (fx["dossier"] / "journal2").exists()
            and etat_servi(servi) == poses)
    verifie("retour : plan sans ecriture", retour(journal, servi, "banc") == 0 and etat_servi(servi) == poses)
    verifie("retour : applique rendu 0", retour(journal, servi, "banc", appliquer=True) == 0)
    verifie("retour : arbre revenu octet pour octet a l'avant, fichiers nouveaux retires", etat_servi(servi) == originaux)
    trac = json.loads((journal / JOURNAL).read_text(encoding="utf-8"))
    verifie("retour : trace, ordre inverse de la pose", trac["statut"] == "retour" and trac["retour"]["motif"] == "banc"
            and [a["chemin"] for a in trac["retour"]["actions"]] == [
                "api/FormController.cs", "_Contact Form.cshtml", "shared/_PotDeMiel.cshtml", "api/Parts/AntiRobot.cs"])
    verifie("retour : deja joue, rien ecrit", retour(journal, servi, "encore") == 0 and etat_servi(servi) == originaux)
    plan = etablir_plan(fx["depot"], fx["servi"], fx["base"], fx["tete"])
    verifie("pose : journal deja present refuse, rien ecrit",
            refuse(poser, plan, journal) and etat_servi(servi) == originaux)
    if sys.platform == "win32":
        journal_ecart = fx["dossier"] / "journal-ecart"

        def lecteur_faux(chemins):
            # droits conformes pour tout, sauf les VOISINS lus autrement : le fichier nouveau doit en heriter
            return ["lu" if pathlib.Path(c).relative_to(servi).as_posix() in octets_tete else "autre" for c in chemins]

        verifie("pose : droits d'un fichier nouveau differents de son voisin = pose faite, rendu 2, ecart nomme",
                poser(plan, journal_ecart, lecteur_dacls=lecteur_faux) == 2
                and [x for x in json.loads((journal_ecart / JOURNAL).read_text(encoding="utf-8"))["ecarts"]
                     if "droits de" in x] == ["droits de %s differents de ceux d'avant ou de son voisin" % c
                                              for c in fx["attendu"][:2]]
                and etat_servi(servi) == dict(originaux, **octets_tete))
        verifie("retour apres un ecart de droits : arbre revenu", passe(retour, journal_ecart, servi, "banc", True)
                and etat_servi(servi) == originaux)

    cible = servi / "api/FormController.cs"
    bon_etat = cible.read_bytes()
    cible.write_bytes(b"autre chose\r\n")
    plan = etablir_plan(fx["depot"], fx["servi"], fx["base"], fx["tete"])
    verifie("deroge : fichier modifie ailleurs = REFUS, rien ecrit, pas de journal",
            verdict(plan) == "deroge" and refuse(poser, plan, fx["dossier"] / "j3")
            and not (fx["dossier"] / "j3").exists() and cible.read_bytes() == b"autre chose\r\n")
    os.unlink(cible)
    plan = etablir_plan(fx["depot"], fx["servi"], fx["base"], fx["tete"])
    verifie("absent-inattendu : fichier a modifier manquant = REFUS, rien ecrit",
            {f["chemin"]: f["etat"] for f in plan["fichiers"]}["api/FormController.cs"] == "absent-inattendu"
            and verdict(plan) == "deroge"
            and refuse(poser, plan, fx["dossier"] / "j3") and not (fx["dossier"] / "j3").exists())
    cible.write_bytes(bon_etat)
    nouveau = servi / "shared/_PotDeMiel.cshtml"
    nouveau.write_bytes(b"deja la\r\n")
    plan = etablir_plan(fx["depot"], fx["servi"], fx["base"], fx["tete"])
    verifie("deroge : fichier nouveau deja present autre = REFUS, rien ecrit",
            verdict(plan) == "deroge" and refuse(poser, plan, fx["dossier"] / "j3")
            and nouveau.read_bytes() == b"deja la\r\n" and not (fx["dossier"] / "j3").exists())
    os.unlink(nouveau)

    journal4 = fx["dossier"] / "journal4"
    plan = etablir_plan(fx["depot"], fx["servi"], fx["base"], fx["tete"])
    arrete = refuse(poser, plan, journal4, 2) and (journal4 / JOURNAL).is_file()
    trac = json.loads((journal4 / JOURNAL).read_text(encoding="utf-8"))
    etat_mi_pose = etat_servi(servi)
    verifie("pose interrompue : deux fichiers poses, trace en-cours, plan du retour sans ecriture",
            arrete and trac["statut"] == "en-cours" and [e["ecrit"] for e in trac["fichiers"]] == [True, True, False, False]
            and (servi / "api/Parts/AntiRobot.cs").exists()
            and etat_mi_pose["api/FormController.cs"] == originaux["api/FormController.cs"]
            and passe(retour, journal4, servi, "banc") and etat_servi(servi) == etat_mi_pose)
    verifie("pose interrompue : le retour defait le pose, rien d'autre",
            retour(journal4, servi, "banc", appliquer=True) == 0 and etat_servi(servi) == originaux)
    trac = json.loads((journal4 / JOURNAL).read_text(encoding="utf-8"))
    verifie("pose interrompue : retour trace", trac["statut"] == "retour" and len(trac["retour"]["actions"]) == 2)

    journal5 = fx["dossier"] / "journal5"
    plan = etablir_plan(fx["depot"], fx["servi"], fx["base"], fx["tete"])
    poser(plan, journal5)
    poses = etat_servi(servi)
    sauvegarde = journal5 / "avant" / "api/FormController.cs"
    sauvegarde.write_bytes(b"corrompu\r\n")
    verifie("retour : sauvegarde corrompue = ECHEC avant d'ecrire, trace en retour-partiel, arbre intact",
            refuse(retour, journal5, servi, "banc", True)
            and json.loads((journal5 / JOURNAL).read_text(encoding="utf-8"))["statut"] == "retour-partiel"
            and etat_servi(servi) == poses)
    sauvegarde.write_bytes(originaux["api/FormController.cs"])
    verifie("retour : sauvegarde remise, retour applique", passe(retour, journal5, servi, "banc", True)
            and etat_servi(servi) == originaux)

    git(fx["depot"], "-c", "core.autocrlf=false", "rm", "-q", "--cached", PREFIXE + "shared/_Terms.cshtml")
    git(fx["depot"], *(["-c", "user.name=banc", "-c", "user.email=banc@example.invalid", "-c", "commit.gpgsign=false",
                        "commit", "-q", "-m", "retrait"]))
    verifie("retrait d'un fichier sous le prefixe : REFUS", refuse(fichiers_changes, fx["depot"], fx["tete"], "HEAD"))
    retrait = resoudre(fx["depot"], "HEAD")
    os.unlink(os.path.join(fx["depot"], PREFIXE, "shared", "_Terms.cshtml"))
    (pathlib.Path(fx["depot"]) / "hors-prefixe.txt").write_bytes(b"x\n")
    git(fx["depot"], *(["-c", "core.autocrlf=false", "-c", "user.name=banc", "-c", "user.email=banc@example.invalid",
                        "-c", "commit.gpgsign=false", "add", "-A"]))
    git(fx["depot"], *(["-c", "user.name=banc", "-c", "user.email=banc@example.invalid", "-c", "commit.gpgsign=false",
                        "commit", "-q", "-m", "hors prefixe"]))
    verifie("seul un fichier hors du prefixe change : RIEN A POSER",
            refuse(etablir_plan, fx["depot"], fx["servi"], retrait, "HEAD") and etat_servi(servi) == originaux)
    print("fixture : %s" % fx["dossier"])
    return total[0], ok[0]


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="W2-80 (#2642) : poser la garde anti-robot du formulaire de contact dans l'application servie.")
    ap.add_argument("mode", choices=("selftest", "plan", "pose", "retour-arriere"))
    ap.add_argument("--racine", help="dossier SERVI de l'application (Portals/1/2sxc/MobiusForms5/live)")
    ap.add_argument("--depot", default=str(pathlib.Path(__file__).resolve().parents[1]),
                    help="depot git ou lire les fichiers (defaut : celui de l'outil)")
    ap.add_argument("--base", help="revision d'avant (defaut : tete~1)")
    ap.add_argument("--tete", help="revision qui porte les fichiers : le commit fusionne sur master")
    ap.add_argument("--go", action="store_true", help="autorise l'ecriture (pose, retour-arriere --appliquer)")
    ap.add_argument("--autorisation", help="JSON (ou @fichier) : lane, feu_vert, par, blob de l'outil, tete, fichiers")
    ap.add_argument("--lane", default=LANE, help="siege attendu pour une ecriture (defaut : %s)" % LANE)
    ap.add_argument("--config", help="web.config servi : seule sa TAILLE est lue")
    ap.add_argument("--webconfig-size", dest="webconfig_size", type=int,
                    help="taille epinglee du web.config servi (octets)")
    ap.add_argument("--journal", help="DOSSIER de la trace de pose, cree par elle, jamais ecrase")
    ap.add_argument("--appliquer", action="store_true", help="retour-arriere : EXECUTE")
    ap.add_argument("--motif", help="retour-arriere --appliquer : la raison, ecrite dans la trace")
    ap.add_argument("--banc-dir", dest="banc_dir",
                    help="selftest : dossier de la fixture (defaut : <depot>/.tmp/w280-pose-banc)")
    args = ap.parse_args(argv)
    if args.mode == "selftest":
        total, ok = selftest(args.banc_dir)
        print("SELFTEST W280: %d/%d OK" % (ok, total))
        return 0 if ok == total else 1
    if not args.racine:
        raise SystemExit("REFUS: --racine <dossier servi de l'application> est requis pour %s" % args.mode)
    if args.mode == "retour-arriere":
        if args.appliquer:
            ecarts = gardes_retour(args, hote())
            if ecarts:
                raise SystemExit("REFUS (retour-arriere) :\n  - %s" % "\n  - ".join(ecarts))
        return retour(args.journal, args.racine, args.motif, args.appliquer)
    if not args.tete:
        raise SystemExit("REFUS: --tete <revision> est requis pour %s" % args.mode)
    plan = etablir_plan(args.depot, args.racine, args.base or args.tete + "~1", args.tete)
    if args.mode == "plan":
        return 0 if imprime_plan(plan) != "deroge" else 1
    ecarts = gardes_production(args, plan, charger_autorisation(args.autorisation), empreinte_outil(),
                               hote(), maintenant().hour)
    if ecarts:
        imprime_plan(plan)
        raise SystemExit("REFUS (%s) :\n  - %s" % (args.mode, "\n  - ".join(ecarts)))
    return poser(plan, args.journal)


if __name__ == "__main__":
    sys.exit(main())
