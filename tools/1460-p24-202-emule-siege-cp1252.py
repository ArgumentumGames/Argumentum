#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Emule, sur un poste UTF-8, la page de codes d'un poste Windows cp1252 pour les ENFANTS d'un banc
(#1460, P24-202).

    python tools/1460-p24-202-emule-siege-cp1252.py <banc> [arguments du banc]

L'EMULATEUR SE LANCE SANS `-I` ET SANS `-X utf8`. `-I` ferait ignorer `PYTHONPATH` aux enfants --
le `sitecustomize.py` qui les instrumente ne serait plus trouve -- et `-X utf8` mettrait le banc
lui-meme en mode UTF-8 : il n'y aurait plus de siege cp1252 a montrer. C'est la forme que donne la
CI a ces commandes sur un poste ou le mode UTF-8 n'est pas actif.

POURQUOI. Un enfant lance par `[sys.executable, "-I", ...]` est coupe de son environnement : `-I`
implique `-E`, qui ignore PYTHONIOENCODING et PYTHONUTF8. Il ecrit donc dans la page de codes ANSI
du poste, tandis que le banc peut le lire en UTF-8. Un enfant lance sans `-X utf8` fait de meme,
sauf si son appelant ecrit lui-meme la page dans son environnement. Ce defaut ne se voit que sur un
poste dont la page de codes n'est pas UTF-8 : ni en CI (`ubuntu-latest`), ni sur un poste a ACP
65001. Un poste qui ne voit pas le defaut ne peut pas mesurer sa correction.

CE QUE L'EMULATION FAIT. Elle joue le banc dans cet interprete, `subprocess.run` remplace. Un
enfant muet -- lance par `sys.executable` sans `-X utf8`, et dont l'environnement ne dit pas sa
page -- est relance a l'identique, sauf :
  - isole (`-I`) : l'option devient `-P -s` (meme isolation du chemin et du site utilisateur), les
    variables `PYTHON*` sont retirees de son environnement (`-I` les ignore) ;
  - PYTHONIOENCODING=cp1252 et PYTHONUTF8=0 : ses sorties standard sont en cp1252 strict, ce qu'un
    poste cp1252 fait de lui-meme ;
  - PYTHONPATH designe un dossier ne tenant qu'un `sitecustomize.py`, qui installe ce meme emulateur
    dans l'enfant : ses propres enfants sont emules, a tout niveau.
Un enfant portant `-X utf8` n'est pas force (il ecrit en UTF-8 sur tout poste) ; s'il est isole, il
est pourtant relance par `-P -s`, pour que ses enfants passent par l'emulateur. Un enfant dont
l'appelant ecrit PYTHONIOENCODING ou PYTHONUTF8 dans l'environnement n'est pas touche.
Dans un processus qui n'est pas en mode UTF-8 (un enfant muet, le banc s'il est lance sans
`-X utf8`) : `open` sans encodage lit et ecrit en cp1252, une lecture en mode texte sans `encoding`
lit en cp1252 -- la page de ce poste-la.

CE QU'ELLE NE FAIT PAS (bornes, dites) : `locale.getencoding()` rend encore la page du poste reel ;
`sys.flags.isolated` vaut 0 ; un enfant emule voit un PYTHONPATH ; `subprocess.Popen` appele
directement et `os.popen` ne sont pas vus ; une sortie sur console n'est pas emulee. Un verdict sous
emulation est un indice et un temoignage du mecanisme, jamais la mesure d'un vrai poste cp1252 :
celle-la se prend sur place.

Trois lignes sont ajoutees en fin de sortie : le nombre d'enfants forces en cp1252, le nombre
d'enfants isoles portant deja `-X utf8`, et la page de codes des fichiers ouverts sans encodage
dans le processus du banc. Un banc qui capture sa sortie avale ces lignes : le compte des enfants
est alors ecrit aussi dans le fichier nomme par la variable d'environnement
`P24_202_EMUL_EPILOGUE`. Apres la correction de P24-202, le premier est nul. Sortie : celle du
banc. Code de sortie : celui du banc.
"""
import builtins
import io
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

VRAI_RUN = subprocess.run
VRAI_OUVERT = builtins.open
NOM_JOURNAL = "P24_202_EMUL_JOURNAL"
NOM_EMULATEUR = "P24_202_EMULATEUR"
NOM_EPILOGUE = "P24_202_EMUL_EPILOGUE"
DOSSIER_SITE = None
COMPTEURS = {"forces": 0, "intacts": 0}

# Charge par chaque enfant emule au demarrage (site.py le trouve sur PYTHONPATH).
SITECUSTOMIZE = (
    "import importlib.util, os\n"
    "_s = importlib.util.spec_from_file_location('emule_p24_202', os.environ['P24_202_EMULATEUR'])\n"
    "_m = importlib.util.module_from_spec(_s)\n"
    "_s.loader.exec_module(_m)\n"
    "_m.installer()\n"
)


def porte_utf8(chaines):
    """La commande porte-t-elle `-X utf8` (forme collee et `utf8=1` comprises) ?"""
    if any(x.startswith("-Xutf8") for x in chaines):
        return True
    return "-X" in chaines and chaines[chaines.index("-X") + 1:chaines.index("-X") + 2] in (["utf8"], ["utf8=1"])


def maitrise(env):
    """L'appelant dit lui-meme la page de son enfant : on ne l'ecrase pas."""
    vu = os.environ if env is None else env
    return any(k.upper() in ("PYTHONIOENCODING", "PYTHONUTF8") for k in vu)


def environnement(env, mute, isole):
    """Celui que voit un enfant emule. Isole : `-I` ignore les variables PYTHON*, l'emulation les
    remplace. Nu : l'appelant garde les siennes."""
    vu = dict(os.environ if env is None else env)
    if isole:
        vu = {k: v for k, v in vu.items() if not k.upper().startswith("PYTHON")}
    if DOSSIER_SITE is not None:
        vu["PYTHONPATH"] = str(DOSSIER_SITE)
    if mute:
        vu["PYTHONIOENCODING"] = "cp1252"
        vu["PYTHONUTF8"] = "0"
    return vu


def journal(ligne):
    """Un compteur par processus : chaque processus emule ajoute une ligne au meme fichier."""
    chemin = os.environ.get(NOM_JOURNAL)
    if chemin:
        with VRAI_OUVERT(chemin, "ab") as f:
            f.write((ligne + "\n").encode("ascii"))


def ouvert_cp1252(fichier, mode="r", *suite, **cles):
    """`open` d'un processus qui n'est pas en mode UTF-8, sur un poste cp1252 : sans encodage, cp1252."""
    if "b" not in mode and len(suite) < 2 and cles.get("encoding") is None:
        cles["encoding"] = "cp1252"
    return VRAI_OUVERT(fichier, mode, *suite, **cles)


def run_emule(commande, *args, **kwargs):
    """`subprocess.run` vu par un banc emule."""
    if ((kwargs.get("text") or kwargs.get("universal_newlines")) and kwargs.get("encoding") is None
            and not sys.flags.utf8_mode):
        kwargs["encoding"] = "cp1252"
    if not (isinstance(commande, (list, tuple)) and commande and isinstance(commande[0], str)
            and commande[0] == sys.executable):
        return VRAI_RUN(commande, *args, **kwargs)
    isole = "-I" in commande
    mute = not porte_utf8([x for x in commande if isinstance(x, str)])
    if not isole and (not mute or maitrise(kwargs.get("env"))):
        return VRAI_RUN(commande, *args, **kwargs)
    COMPTEURS["forces" if mute else "intacts"] += 1
    journal("force" if mute else "intact")
    if isole:
        commande = ["-P" if x == "-I" else x for x in commande]
    kwargs["env"] = environnement(kwargs.get("env"), mute, isole)
    return VRAI_RUN(commande, *args, **kwargs)


def installer():
    """Dans le processus courant : les enfants passes par `subprocess.run`, et la page de codes s'il
    n'est pas en mode UTF-8."""
    subprocess.run = run_emule
    if not sys.flags.utf8_mode:
        builtins.open = ouvert_cp1252
        io.open = ouvert_cp1252
        for flux in (sys.stdout, sys.stderr):
            if flux is not None and hasattr(flux, "reconfigure"):
                flux.reconfigure(encoding="cp1252")


def compter(chemin):
    forces = intacts = 0
    if chemin.exists():
        for ligne in chemin.read_bytes().split(b"\n"):
            forces += ligne == b"force"
            intacts += ligne == b"intact"
    return forces, intacts


def main(argv):
    global DOSSIER_SITE
    if len(argv) < 2:
        print("usage : %s <banc> [arguments]" % argv[0])
        return 2
    if sys.version_info < (3, 11):
        print("l'emulation a besoin de Python 3.11 au moins (option -P)", file=sys.stderr)
        return 2
    banc = argv[1]
    DOSSIER_SITE = Path(tempfile.mkdtemp(prefix="p24-202-emule-"))
    chemin_journal = DOSSIER_SITE / "journal"
    (DOSSIER_SITE / "sitecustomize.py").write_text(SITECUSTOMIZE, encoding="utf-8")
    os.environ[NOM_EMULATEUR] = str(Path(__file__).resolve())
    os.environ[NOM_JOURNAL] = str(chemin_journal)
    installer()
    sys.argv = [banc] + argv[2:]
    print("EMULATION cp1252 : %s ; page des fichiers ouverts sans encodage dans ce processus : %s"
          % (banc, "cp1252" if not sys.flags.utf8_mode else "celle du poste (mode UTF-8)"),
          file=sys.stderr, flush=True)
    code = 0
    try:
        runpy.run_path(banc, run_name="__main__")
    except SystemExit as fin:
        code = fin.code if isinstance(fin.code, int) else (0 if fin.code is None else 1)
    finally:
        forces, intacts = compter(chemin_journal)
        epilogue = ("EMULATION : enfants forces en cp1252 = %d ; enfants isoles portant deja -X utf8 = %d"
                    % (forces, intacts))
        print(epilogue, file=sys.stderr, flush=True)
        # Un banc qui capture sa sortie standard avale cette ligne : le compte est ecrit aussi dans
        # un fichier, que le lanceur de la campagne lit (variable d'environnement `NOM_EPILOGUE`).
        cible = os.environ.get(NOM_EPILOGUE)
        if cible:
            try:
                with open(cible, "a", encoding="utf-8") as f:
                    f.write(epilogue + "\n")
            except OSError:
                pass
        shutil.rmtree(DOSSIER_SITE, ignore_errors=True)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
