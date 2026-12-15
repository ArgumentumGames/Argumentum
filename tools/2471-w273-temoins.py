#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-73 (#2471) -- temoins du selftest de l'anatomie News (tools/2471-w271-news-anatomy.py).

Un selftest vert ne dit pas ce qu'il verrait sans le correctif qu'il couvre. Ce script le dit :
il ecrit des COPIES de l'outil dans un dossier jetable (sous <copie>/tools/, avec le
458-eav-content-export.py que `racine = parent.parent` attend), applique a chacune les
transformations nommees ci-dessous (retirer un refus, ou muter une ligne), y joue `selftest`
et compare ce que la copie a vu a ce qu'elle doit voir.

  sans-refus-commentaire   retire le refus des commentaires : un `DELETE` cache entre deux
                           apostrophes de commentaire atteint le lecteur
  sans-refus-serveur-lie   retire le refus d'OPENQUERY/OPENROWSET
  sans-refus-sequence      retire le refus de NEXT VALUE FOR (lire une sequence l'avance)
  sans-refus-go            retire le refus d'un `GO` seul sur sa ligne
  sans-clause-entree       n'exige plus que le lot commence par SELECT ou WITH : neuf lots
                           sans mot d'ecriture passent ; sur l'outil d'avant, le selftest
                           reste vert (c'etait le trou)
  erreur-rendue-vide       une section refusee rend [] au lieu de {"ERREUR": ...}
  sans-aucune-entite       sans ligne d'entite, le releve continue au lieu de s'arreter
  filtre-guid-sans-convert le filtre du GUID n'enveloppe plus EntityGuid dans CONVERT
  inner-join               le LEFT JOIN des valeurs devient un JOIN (une valeur sans dimension
                           disparait)
  sans-tri                 les attributs ne sont plus tries par SortOrder
  rollback-mort            dans le lecteur, `if ($false) { $tx.Rollback() }` : la transaction
                           n'est jamais annulee ; sur l'outil d'avant, le temoin textuel
                           (`"$tx.Rollback()" in PS_LECTEUR`) reste vert
  commit-au-lieu-de-rollback  le lecteur COMMIT au lieu d'annuler
  lecture-echec-vide       un lecteur en echec rend [] au lieu de s'arreter en le disant ;
                           sur l'outil d'avant, rien ne l'exerce
  sans-masque              masque_secret rend le texte tel quel (le mot de passe fuit)
  user-en-clair            reduit rend User/Owner en clair au lieu de leur forme

Deux lois. Une transformation qui ne s'applique pas EXACTEMENT une fois, ou qui ne change rien,
est une erreur (exit 2) : le temoin ne dit plus rien, il ne dit pas « tout va bien ». Une copie
qui voit autre chose que prevu rend exit 1 : un mutant qui ne rougit plus est une perte.

Aucune base, aucun reseau, aucun depot servi : chaque copie recoit un seul argument, selftest
(qui joue PowerShell sur une connexion factice pour le lecteur).

usage : 2471-w273-temoins.py --outil <2471-w271-news-anatomy.py a eprouver>
                                   [--avant <celui de master>] [--sortie <dossier des copies, conserve>]
"""
import argparse
import difflib
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

NOM = "2471-w271-news-anatomy.py"
EXPORT = "458-eav-content-export.py"

A_COM = '    ("un commentaire", re.compile(r"--|/\\*|\\*/")),\n'
A_SRV = '    ("un appel a un serveur lie", re.compile(r"\\bOPEN(?:QUERY|ROWSET|DATASOURCE|EXECUTE)\\b", re.I)),\n'
A_SEQ = '    ("la lecture d\'une sequence", re.compile(r"\\bNEXT\\s+VALUE\\s+FOR\\b", re.I)),\n'
A_GO = '    ("un separateur de lot", re.compile(r"(?im)^\\s*GO\\s*$")),\n'
A_ENTREE = '    if len(lots) != 1 or not re.match(r"(?is)^\\(*\\s*(SELECT|WITH)\\b", lots[0]):\n'
N_ENTREE = '    if len(lots) != 1:\n'
A_ERREUR = '            return {"ERREUR": str(e)[:200]}\n'
N_ERREUR = '            return []\n'
A_AUCUNE = ('    if not ents:\n'
            '        raise SystemExit("AUCUNE ENTITE: le GUID n\'a aucune ligne dans TsDynDataEntity")\n')
N_AUCUNE = '    if not ents:\n        return R\n'
A_FILTRE = '    return f"CONVERT(nvarchar(64), EntityGuid) = \'{guid}\'"\n'
N_FILTRE = '    return f"EntityGuid = \'{guid}\'"\n'
A_LJOIN = 'LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId\n'
N_LJOIN = 'JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId\n'
A_TRI = '            tri = " ORDER BY a.SortOrder, a.AttributeId"\n'
N_TRI = '            tri = ""\n'
A_ROLLBACK = '    if ($null -ne $tx) { $tx.Rollback() }\n'
N_ROLLBACK_MORT = '    if ($false) { $tx.Rollback() }\n'
N_COMMIT = '    if ($null -ne $tx) { $tx.Commit() }\n'
A_LECT_ERR = '            raise SystemExit(f"lecture SQL echouee (rc={proc.returncode}): {texte}")\n'
N_LECT_ERR = '            return []\n'
A_MASQUE = '        return texte.replace(m.group(1), "***")\n'
N_MASQUE = '        return texte\n'
A_USER = '        return {k: (forme(v) if k.lower() in ("user", "owner") else reduit(v, n))\n'
N_USER = '        return {k: (v if k.lower() in ("user", "owner") else reduit(v, n))\n'

# (nom, source, transformations dans l'ordre, nombre d'ECHEC attendu, un extrait du nom de chaque cas attendu)
_CLAUSE = ("UPDATE : refuse", "DELETE : refuse", "INSERT : refuse", "EXEC : refuse",
           "TRUNCATE : refuse", "MERGE : refuse", "DROP : refuse", "PRINT : refuse",
           "WAITFOR DELAY : refuse", "SET IDENTITY_INSERT : refuse", "DBCC CHECKIDENT : refuse",
           "KILL : refuse", "CHECKPOINT : refuse", "SHUTDOWN : refuse",
           "SET TRANSACTION ISOLATION LEVEL : refuse", "DECLARE @t TABLE : refuse",
           "n'atteint jamais le lecteur")
_ROLLBACK = ("une lecture qui echoue annule la transaction", "la transaction est annulee apres la lecture",
             "annulation dans le finally")
TEMOINS = (
    ("outil d'avant (master)", "avant", (), 0, ()),
    ("outil d'avant + sans-clause-entree : le trou, invisible pour lui", "avant", ("sans-clause-entree",), 0, ()),
    ("outil d'avant + rollback-mort : son temoin textuel reste vert", "avant", ("rollback-mort",), 0, ()),
    ("outil d'avant + lecture-echec-vide : un echec rendu liste vide", "avant", ("lecture-echec-vide",), 0, ()),
    ("outil eprouve", "outil", (), 0, ()),
    ("outil eprouve sans refus des commentaires", "outil", ("sans-refus-commentaire",), 3,
     ("commentaire de ligne", "commentaire encadre", "n'atteint jamais le lecteur")),
    ("outil eprouve sans refus du serveur lie", "outil", ("sans-refus-serveur-lie",), 3,
     ("OPENQUERY", "OPENROWSET", "n'atteint jamais le lecteur")),
    ("outil eprouve sans refus de NEXT VALUE FOR", "outil", ("sans-refus-sequence",), 2,
     ("NEXT VALUE FOR", "n'atteint jamais le lecteur")),
    ("outil eprouve sans refus du GO", "outil", ("sans-refus-go",), 2,
     ("GO seul sur sa ligne", "n'atteint jamais le lecteur")),
    ("outil eprouve sans clause d'entree", "outil", ("sans-clause-entree",), 17, _CLAUSE),
    ("outil eprouve : une section refusee rendue vide", "outil", ("erreur-rendue-vide",), 1,
     ("une section refusee est rendue ERREUR",)),
    ("outil eprouve sans arret sur zero entite", "outil", ("sans-aucune-entite",), 1,
     ("sans ligne d'entite",)),
    ("outil eprouve : filtre du GUID sans CONVERT", "outil", ("filtre-guid-sans-convert",), 1,
     ("CONVERT(nvarchar(64), EntityGuid), dans UN seul lot",)),
    ("outil eprouve : JOIN au lieu de LEFT JOIN", "outil", ("inner-join",), 1,
     ("les valeurs gardent leurs deux LEFT JOIN",)),
    ("outil eprouve : attributs sans tri", "outil", ("sans-tri",), 1,
     ("les attributs sont tries",)),
    ("outil eprouve : annulation morte (if $false)", "outil", ("rollback-mort",), 3, _ROLLBACK),
    ("outil eprouve : le lecteur COMMIT", "outil", ("commit-au-lieu-de-rollback",), 3, _ROLLBACK),
    ("outil eprouve : lecture en echec rendue liste vide", "outil", ("lecture-echec-vide",), 1,
     ("une lecture qui echoue est un arret qui le dit",)),
    ("outil eprouve : masque du mot de passe retire", "outil", ("sans-masque",), 2,
     ("une lecture qui echoue est un arret qui le dit", "la valeur du mot de passe est masquee")),
    ("outil eprouve : User/Owner en clair", "outil", ("user-en-clair",), 2,
     ("reduit : User et Owner par leur forme", "Owner et User rendus par leur forme")),
)
TRANSFORMATIONS = {
    "sans-refus-commentaire": ((A_COM, ""),),
    "sans-refus-serveur-lie": ((A_SRV, ""),),
    "sans-refus-sequence": ((A_SEQ, ""),),
    "sans-refus-go": ((A_GO, ""),),
    "sans-clause-entree": ((A_ENTREE, N_ENTREE),),
    "erreur-rendue-vide": ((A_ERREUR, N_ERREUR),),
    "sans-aucune-entite": ((A_AUCUNE, N_AUCUNE),),
    "filtre-guid-sans-convert": ((A_FILTRE, N_FILTRE),),
    "inner-join": ((A_LJOIN, N_LJOIN),),
    "sans-tri": ((A_TRI, N_TRI),),
    "rollback-mort": ((A_ROLLBACK, N_ROLLBACK_MORT),),
    "commit-au-lieu-de-rollback": ((A_ROLLBACK, N_COMMIT),),
    "lecture-echec-vide": ((A_LECT_ERR, N_LECT_ERR),),
    "sans-masque": ((A_MASQUE, N_MASQUE),),
    "user-en-clair": ((A_USER, N_USER),),
}


def transformer(texte, noms):
    """Applique chaque remplacement ; il doit tomber exactement une fois et changer le texte."""
    for nom in noms:
        for ancien, nouveau in TRANSFORMATIONS[nom]:
            fois = texte.count(ancien)
            if fois != 1:
                raise ValueError("la transformation %s ne s'applique pas exactement une fois (%d fois) : "
                                 "l'outil a change, le temoin ne dit plus rien" % (nom, fois))
            texte = texte.replace(ancien, nouveau)
    return texte


def jouer(copie):
    p = subprocess.run([sys.executable, "-X", "utf8", "-I", str(copie), "selftest"],
                       capture_output=True, timeout=900)
    sortie = (p.stdout + p.stderr).decode("utf-8", "replace")
    echecs = [l[len("  ECHEC "):].strip() for l in sortie.splitlines() if l.startswith("  ECHEC ")]
    m = re.search(r"^SELFTEST: (\d+)/(\d+) OK\s*$", sortie, re.M)
    return p.returncode, ("%s/%s" % m.groups() if m else "sans ligne SELFTEST"), echecs, "Traceback" in sortie


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(
        description="W2-73 (#2471) : temoins du selftest de l'anatomie News. Aucune base, aucun reseau.",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--outil", required=True, help="le 2471-w271-news-anatomy.py a eprouver")
    ap.add_argument("--avant", help="le meme fichier avant les correctifs (git show <ref>:tools/2471-w271-news-anatomy.py)")
    ap.add_argument("--export", help="le 458-eav-content-export.py a copier sous chaque copie (defaut : a cote de ce script)")
    ap.add_argument("--sortie", help="dossier des copies ; absent : un dossier jetable, supprime a la fin")
    a = ap.parse_args(argv)
    sources = {}
    for cle, chemin in (("outil", a.outil), ("avant", a.avant)):
        if chemin:
            try:
                sources[cle] = pathlib.Path(chemin).read_bytes().decode("utf-8").replace("\r\n", "\n")
            except (OSError, UnicodeDecodeError) as e:
                print("ERREUR : %s illisible (%s)" % (chemin, type(e).__name__))
                return 2
    export = pathlib.Path(a.export) if a.export else pathlib.Path(__file__).resolve().parent / EXPORT
    if not export.is_file():
        print("ERREUR : %s introuvable (le selftest copie le charge depuis <copie>/tools/)" % export)
        return 2
    dossier = pathlib.Path(a.sortie) if a.sortie else pathlib.Path(tempfile.mkdtemp(prefix="w273-temoins-"))
    dossier.mkdir(parents=True, exist_ok=True)
    vus, conformes, erreur = 0, 0, False
    try:
        for n, (nom, source, transformations, attendu, extraits) in enumerate(TEMOINS, 1):
            if source not in sources:
                continue
            vus += 1
            try:
                texte = transformer(sources[source], transformations)
            except ValueError as e:
                print("ERREUR : %s -- %s" % (nom, e))
                erreur = True
                continue
            original = sources[source].splitlines()
            changes = sum(1 for l in difflib.unified_diff(original, texte.splitlines(), lineterm="", n=0)
                          if l[:1] in "+-" and l[:3] not in ("+++", "---"))
            if transformations and not changes:
                print("ERREUR : %s -- la transformation ne change aucune ligne" % nom)
                erreur = True
                continue
            copie = dossier / ("%02d" % n) / "tools" / NOM
            copie.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(export, copie.parent / EXPORT)
            copie.write_bytes(texte.encode("utf-8"))
            code, compte, echecs, plante = jouer(copie)
            attendus = list(extraits)
            # Un ECHEC vu = un extrait attendu, un seul a un seul ; aucun ECHEC hors sujet.
            sans_pair = [x for x in echecs if not any(e in x for e in attendus)]
            for x in echecs:
                for e in list(attendus):
                    if e in x:
                        attendus.remove(e)
                        break
            bon = (not plante and code == (0 if attendu == 0 else 1) and compte != "sans ligne SELFTEST"
                   and len(echecs) == attendu and not attendus and not sans_pair)
            conformes += int(bon)
            print("%s %02d %s : %s, SELFTEST %s, %d ECHEC pour %d attendu(s), %d ligne(s) changee(s)" % (
                "  OK    " if bon else "  ECHEC ", n, nom, "plante" if plante else "exit %d" % code,
                compte, len(echecs), attendu, changes))
            for x in echecs:
                print("           ECHEC vu : " + x)
            for e in attendus + sans_pair:
                print("           %s : %s" % ("ECHEC attendu, non vu" if e in attendus else "ECHEC hors sujet", e))
    finally:
        if not a.sortie:
            shutil.rmtree(dossier, ignore_errors=True)
    print("TEMOINS: %d/%d conformes" % (conformes, vus))
    return 2 if erreur else (0 if conformes == vus and vus else 1)


if __name__ == "__main__":
    sys.exit(main())
