#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Batterie de mutants de l'instrumentation transport (P24-108, #2499).

    python -I tools/2499-p24-108-mutant-battery.py                # les sept mutants
    python -I tools/2499-p24-108-mutant-battery.py --ids M1,M4    # une sélection

CE QUE C'EST
------------
La fiche `docs/quality/2499-p24-108-instrumentation-transport-2026-12-09.md` (section 5)
annonce « 7 mutants, 7 tués ». #2499 (P24-108) demande « un contrôle provoqué qui prouve
que l'instrument voit ce qu'il nomme » : un contrôle n'a ce pouvoir que s'il peut tuer.
On plante donc, un par un, le mensonge exact que l'instrument pourrait raconter, et le
contrôle qui NOMME ce mensonge doit rougir. Symétriquement, les six tests préexistants de
la classe doivent rester verts sur chaque mutant : les rappels de l'observateur sont de la
déclaration, ils ne peuvent pas changer le téléchargement sous test.

Un compte annoncé sans l'outil qui le recalcule est un compte que personne ne peut
vérifier (même motif que `tools/2173-w242-mutant-campaign.py`, #2173 W2-44). Ce script
est le harnais de ce compte.

COMMENT ÇA JOUE
---------------
1. Le dépôt n'est JAMAIS touché. Les deux projets (convertisseur et banc) sont COPIÉS
   dans un temporaire hors de tout dépôt git — `tempfile.mkdtemp`, avec refus si un
   `.git` apparaît parmi les ancêtres du miroir. La batterie a d'abord muté l'arbre de
   travail puis restitué ; trois défauts mesurés ont suffi à abandonner cette forme : une
   restauration qui conservait l'horodatage (le mutant N jouait contre la DLL du mutant
   N-1), une sauvegarde dite saine prise sur un fichier déjà muté, et une assertion qui a
   laissé un mutant dans l'arbre. Dans le miroir, aucun de ces défauts n'a de prise :
   l'original est lu, jamais écrit.
2. Le bruit de découverte hors dépôt est attendu : les classes qui cherchent la racine du
   dépôt (`TestRepoRoot`, marqueur `Cards\Fallacies`) impriment une exception pendant la
   découverte depuis le miroir. Elles ne font pas partie du filtre — seul
   `TransportHardeningTests` est joué — et n'écrivent rien dans le TRX, seule source du
   verdict.
3. Toutes les ancres sont vérifiées AVANT le premier build : chacune doit apparaître
   EXACTEMENT une fois dans le fichier sain du miroir. Une ancre fausse avorte la
   campagne plutôt que de muter le mauvais endroit.
4. Témoin : la copie NON mutée est construite et jouée. Le TRX doit porter exactement les
   dix tests que la batterie connaît par leur nom — un test inconnu, un test attendu
   absent, ou un seul rouge, et la campagne s'arrête. Un banc rouge ne prouve rien.
5. Chaque mutant est un remplacement d'octets exact. Après son build, la DLL qui PORTE le
   mutant doit être plus récente que la source mutée, sinon le mutant n'a jamais quitté
   le fichier source.
6. Un mutant est TUÉ quand le contrôle nommé est rouge ET qu'aucun test préexistant ne
   l'est. Un build de mutant en échec n'est pas une mise à mort : c'est le compilateur qui
   a tué, pas le contrôle.
7. La restauration réécrit les octets sains entre chaque mutant et revérifie l'empreinte
   à la fin de la campagne : un mutant ne fuit jamais dans le suivant.

CODES DE SORTIE
---------------
0 = campagne verte (témoin vert, tous les mutants joués tués par leur contrôle nommé) ;
1 = un mutant joué n'est pas tué (survécu, ou build en échec) ;
2 = REFUS — identifiant inconnu, ancre fausse, témoin rouge ou banc muet : le périmètre
    d'un mutant ne se déduit pas d'une lecture absente, la campagne ne classe rien.

CONDITION D'EXÉCUTION
---------------------
Locale, SDK .NET 9 requis. Durée mesurée : ~4 min (témoin + sept mutants, un build
incrémental et un passage de la classe chacun). Non câblée en CI : le workflow Python
n'exécute que du std-lib sans artefact, et `build.yml` joue déjà la classe non mutée à
chaque PR — la campagne complète est une commande locale, comme #2173 W2-44.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SOURCES = REPO / "Generation" / "Converters"  # racine des sources, sous le miroir
CONVERTISSEUR = "Argumentum.AssetConverter"
BANC = "Argumentum.AssetConverter.Tests"
PROJ_BANC = BANC + "/" + BANC + ".csproj"
FILTRE = "FullyQualifiedName~TransportHardeningTests"
BIN_BANC = BANC + "/bin/Debug/net9.0-windows"
DELAI = 900  # secondes, par build et par passage

# Chemins des trois fichiers joues, RELATIFS AU MIROIR (le miroir est la racine).
FICHIERS = {
    "prod": CONVERTISSEUR + "/UtilityExtensions.cs",
    "trace": BANC + "/Utility/DownloadTrace.cs",
    "banc": BANC + "/Utility/TransportHardeningTests.cs",
}

# Les six tests que la branche n'a pas écrits : ils doivent rester verts sur chaque mutant.
PREEXISTANTS = {
    "GetDocumentPayload_RetriesDroppedConnection_AndSucceedsOnLastAuthorisedAttempt",
    "GetDocumentPayload_ReturnsNull_WhenEveryConnectionDrops",
    "GetDocumentPayload_RetriesTransient503_AndSucceeds",
    "GetDocumentPayload_ReturnsNull_WhenTransientFailurePersistsAfterAllRetries",
    "GetDocumentPayload_DoesNotRetry_Permanent404",
    "GetCardSetDocument_FailedDownload_ThrowsNamingCardSetAndUrl",
}

# Les quatre contrôles provoqués de P24-108, sous l'étiquette que la fiche leur donne.
CONTROLES = {
    "DownloadTrace_ProvokedHold_ShowsWhereTheTimeWent": "C1",
    "DownloadTrace_ProvokedFailures_CarryTheInnerException": "C2",
    "DownloadTrace_ProvokedSlotContention_ShowsTheWaitForTheSlot": "C3",
    "DownloadTrace_ProvokedPoolSaturation_IsReadAtTheEndOfTheAttempt": "C4",
}

ATTENDUS = PREEXISTANTS | set(CONTROLES)
NOM_CONTROLE = {etiquette: nom for nom, etiquette in CONTROLES.items()}

# Chaque mutant : un remplacement d'octets exact, le contrôle qui NOMME le mensonge,
# et le mensonge lui-même (la fiche cite ce texte tel quel).
MUTANTS = [
    {"id": "M1", "fichier": "prod", "controle": "C1",
     "mensonge": "la tentative qui s'achève sur un code de statut ne laisse aucune trace",
     "ancre": b"observer?.OnAttemptEnded(attempt, docPath, attemptStartedAtUtc, DateTimeOffset.UtcNow, (int)response.StatusCode, null);",
     "mutant": b"_ = attemptStartedAtUtc; // M1: the attempt-end callback is not called on the status branch"},
    {"id": "M2", "fichier": "prod", "controle": "C3",
     "mensonge": "l'attente du sémaphore est déclarée nulle",
     "ancre": b"observer?.OnSlotWaitEnded(urlFile.Host, slotWaitStartedAtUtc, DateTimeOffset.UtcNow, slotAcquired);",
     "mutant": b"observer?.OnSlotWaitEnded(urlFile.Host, slotWaitStartedAtUtc, slotWaitStartedAtUtc, slotAcquired);"},
    {"id": "M3", "fichier": "prod", "controle": "C2",
     "mensonge": "l'exception interne attrapée n'est pas remise à l'observateur",
     "ancre": b"observer?.OnAttemptEnded(attempt, docPath, attemptStartedAtUtc, DateTimeOffset.UtcNow, null, ex);",
     "mutant": b"observer?.OnAttemptEnded(attempt, docPath, attemptStartedAtUtc, DateTimeOffset.UtcNow, null, null);"},
    {"id": "M4", "fichier": "trace", "controle": "C4",
     "mensonge": "la lecture du pool à la FIN est une copie de la lecture du DÉBUT",
     "ancre": b"PoolThreadsAtEnd = poolThreads,\n\t\t\t\t\tPoolPendingAtEnd = poolPending",
     "mutant": b"PoolThreadsAtEnd = _poolThreadsAtStart,\n\t\t\t\t\tPoolPendingAtEnd = _poolPendingAtStart"},
    {"id": "M5", "fichier": "prod", "controle": "C1",
     "mensonge": "la tentative est enregistrée avec son instant de début pour fin",
     "ancre": b"observer?.OnAttemptEnded(attempt, docPath, attemptStartedAtUtc, DateTimeOffset.UtcNow, (int)response.StatusCode, null);",
     "mutant": b"observer?.OnAttemptEnded(attempt, docPath, attemptStartedAtUtc, attemptStartedAtUtc, (int)response.StatusCode, null);"},
    {"id": "M6", "fichier": "banc", "controle": "C1",
     "mensonge": "l'instant d'acquittement côté serveur n'est pas enregistré",
     "ancre": b"RecordAcceptance(requestNumber, readAtUtc, committedAtUtc);",
     "mutant": b"RecordAcceptance(requestNumber, readAtUtc, null); /* M6 */"},
    {"id": "M7", "fichier": "trace", "controle": "C1",
     "mensonge": "la pire tentative est la première, pas la plus longue",
     "ancre": b"return _attempts.Count == 0 ? null : _attempts.OrderByDescending(a => a.Duration).First();",
     "mutant": b"return _attempts.Count == 0 ? null : _attempts[0];"},
]


class Refus(Exception):
    """La campagne ne classe rien (code de sortie 2)."""


class Defaut(Exception):
    """La campagne a classé, et le verdict est rouge (code de sortie 1)."""


def empreinte(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def sous_un_depot(chemin: Path) -> bool:
    """Vrai si un `.git` (dossier OU fichier de worktree) siège dans un ancêtre."""
    return any((p / ".git").exists() for p in (chemin, *chemin.parents))


def construire_miroir(miroir: Path) -> None:
    for nom in (CONVERTISSEUR, BANC):
        shutil.copytree(
            REPO / "Generation" / "Converters" / nom,
            miroir / nom,
            ignore=shutil.ignore_patterns("bin", "obj", "TestResults"),
        )


def lancer(commande, miroir: Path, sortie: Path) -> int:
    with open(sortie, "wb") as fh:
        return subprocess.run(
            commande, cwd=miroir, stdout=fh, stderr=subprocess.STDOUT, timeout=DELAI
        ).returncode


def jouer_classe(miroir: Path, etiquette: str) -> dict:
    """Joue la classe sans reconstruire ; rend {nom de test court: outcome}.

    Le TRX est la seule source du verdict : la sortie console est en français sur ce
    poste et en anglais ailleurs, et le bruit de découverte des classes qui cherchent la
    racine du dépôt s'y imprime sans jamais écrire dans le TRX.
    """
    resultats = miroir / "resultats"
    resultats.mkdir(exist_ok=True)
    trx = resultats / (etiquette + ".trx")
    if trx.exists():
        trx.unlink()
    code = lancer(
        [
            "dotnet", "test", PROJ_BANC, "--no-build", "--filter", FILTRE,
            "--logger", "trx;LogFileName=" + trx.name,
            "--results-directory", str(resultats),
        ],
        miroir,
        resultats / (etiquette + ".out"),
    )
    if not trx.exists():
        raise Refus(
            "%s : le banc n'a pas rendu de bilan TRX (code %d) — voir %s"
            % (etiquette, code, resultats / (etiquette + ".out"))
        )
    ns = {"t": "http://microsoft.com/schemas/VisualStudio/TeamTest/2010"}
    verdicts = {}
    for r in ET.parse(trx).getroot().findall("t:Results/t:UnitTestResult", ns):
        nom_long = r.get("testName") or ""
        court = nom_long.split(".")[-1] if "." in nom_long else nom_long
        verdicts[court] = r.get("outcome") or ""
    return verdicts


def perimetre(verdicts: dict, etiquette: str) -> dict:
    """Réconcilie le TRX avec les dix tests que la batterie connaît, un à un."""
    inconnus = sorted(set(verdicts) - ATTENDUS)
    absents = sorted(ATTENDUS - set(verdicts))
    if inconnus or absents:
        raise Refus(
            "%s : le périmètre du TRX n'est pas celui de la batterie — "
            "inconnu(s) : %s ; absent(s) : %s (aucun mutant n'est classé)"
            % (etiquette, ", ".join(inconnus) or "—", ", ".join(absents) or "—")
        )
    return verdicts


def rouges(verdicts: dict) -> list:
    return sorted(nom for nom, issue in verdicts.items() if issue != "Passed")


def verifier_ancres(sains: dict, joues: list) -> None:
    """Chaque ancre doit apparaître EXACTEMENT une fois dans le fichier sain.

    Zéro ou deux fois : le fichier a bougé depuis la mesure, et le remplacement
    muterait le mauvais endroit. La campagne refuse (aucun mutant n'est joué).
    """
    for m in joues:
        vues = sains[m["fichier"]].count(m["ancre"])
        if vues != 1:
            raise Refus(
                "%s : l'ancre apparaît %d fois dans le fichier sain (attendu 1) — le fichier "
                "a bougé depuis la mesure, l'ancre doit être réancrée (aucun mutant n'est joué)"
                % (m["id"], vues)
            )


def verifier_temoin(verdicts_temoin: dict) -> None:
    """Le témoin (copie NON mutée) doit être vert : un banc rouge ne classe rien."""
    if rouges(verdicts_temoin):
        raise Refus("le témoin est rouge : %s (aucun mutant n'est joué)"
                    % ", ".join(rouges(verdicts_temoin)))


def tuer_ou_pas(m: dict, rouges_mesures: list) -> bool:
    nom = NOM_CONTROLE[m["controle"]]
    return nom in rouges_mesures and not any(r in PREEXISTANTS for r in rouges_mesures)


def jouer_mutant(m: dict, miroir: Path, sains: dict) -> dict:
    """Applique un mutant dans le miroir, le joue, le classe, le restaure.

    Le mutant est TOUJOURS restauré, même si une exception survient au milieu (le
    défaut mesuré sur la forme in-place : une assertion levée laissait le mutant dans
    l'arbre de travail). Rend le verdict du mutant.
    """
    chemin = miroir / FICHIERS[m["fichier"]]
    try:
        if empreinte(chemin.read_bytes()) != empreinte(sains[m["fichier"]]):
            raise Refus("%s : le fichier n'est pas sain avant la mutation" % m["id"])
        chemin.write_bytes(sains[m["fichier"]].replace(m["ancre"], m["mutant"]))

        if lancer(["dotnet", "build", PROJ_BANC, "-v", "q", "--nologo"],
                  miroir, miroir / (m["id"] + ".build.out")) != 0:
            # Un build en échec n'est pas une mise à mort : c'est le compilateur qui a
            # tué, pas le contrôle nommé.
            return {"id": m["id"], "mensonge": m["mensonge"], "controle": m["controle"],
                    "etiquettes": [], "preexistants": [], "tue": False, "build": False}

        porteur = (miroir / BIN_BANC /
                   ((CONVERTISSEUR + ".dll") if m["fichier"] == "prod" else (BANC + ".dll")))
        if not porteur.exists() or porteur.stat().st_mtime <= chemin.stat().st_mtime:
            raise Refus(
                "%s : le build n'a pas porté le mutant (%s plus ancienne que la source mutée)"
                % (m["id"], porteur.name)
            )

        rouges_mesures = rouges(perimetre(jouer_classe(miroir, m["id"]), m["id"]))
        return {
            "id": m["id"],
            "mensonge": m["mensonge"],
            "controle": m["controle"],
            "etiquettes": sorted(CONTROLES[nom] for nom in rouges_mesures if nom in CONTROLES),
            "preexistants": [nom for nom in rouges_mesures if nom in PREEXISTANTS],
            "tue": tuer_ou_pas(m, rouges_mesures),
            "build": True,
        }
    finally:
        # Inconditionnelle : une exception au milieu du mutant ne doit jamais le laisser
        # dans le miroir.
        chemin.write_bytes(sains[m["fichier"]])


def campagne(argv=None) -> int:
    parseur = argparse.ArgumentParser(description="Batterie de mutants P24-108 (#2499).")
    parseur.add_argument("--ids", default="", help="identifiants séparés par des virgules (défaut : tous)")
    arguments = parseur.parse_args(argv)

    demandes = [i.strip() for i in arguments.ids.split(",") if i.strip()]
    joues = [m for m in MUTANTS if not demandes or m["id"] in demandes]
    if demandes and len(joues) != len(set(demandes)):
        raise Refus(
            "identifiant de mutant inconnu (connus : %s)"
            % ", ".join(m["id"] for m in MUTANTS)
        )

    miroir = Path(tempfile.mkdtemp(prefix="p24-108-batterie-"))
    print("BATTERIE: miroir = %s" % miroir, flush=True)
    if sous_un_depot(miroir):
        raise Refus("le miroir est sous un dépôt git : %s" % miroir)
    construire_miroir(miroir)

    sains = {cle: (miroir / rel).read_bytes() for cle, rel in FICHIERS.items()}
    for cle, rel in sorted(FICHIERS.items()):
        print("BATTERIE: %s = %s" % (rel, empreinte(sains[cle])), flush=True)

    verifier_ancres(sains, joues)

    # --- témoin : la copie NON mutée doit être verte -------------------------
    if lancer(["dotnet", "build", PROJ_BANC, "-v", "q", "--nologo"], miroir, miroir / "temoin.build.out") != 0:
        raise Refus("le build du témoin a échoué — voir %s" % (miroir / "temoin.build.out"))
    temoin = perimetre(jouer_classe(miroir, "temoin"), "témoin")
    print("BATTERIE: témoin = %d tests, %d rouge(s)" % (len(temoin), len(rouges(temoin))), flush=True)
    verifier_temoin(temoin)

    # --- les mutants, un par un ----------------------------------------------
    lignes = [
        "| mutant | le mensonge | contrôle nommé | contrôles rouges | préexistants rouges | verdict |",
        "|---|---|---|---|---|---|",
    ]
    vert = True
    for m in joues:
        v = jouer_mutant(m, miroir, sains)
        vert = vert and v["tue"]
        if not v["build"]:
            print("%s [%s] -> BUILD EN ÉCHEC (un mutant cassé, pas une mise à mort)"
                  % (v["id"], v["mensonge"]), flush=True)
            lignes.append("| %s | %s | %s | — | — | build en échec |"
                          % (v["id"], v["mensonge"], v["controle"]))
            continue
        print("%s [%s] contrôle=%s rouges=%s préexistants-rouges=%s -> %s"
              % (v["id"], v["mensonge"], v["controle"],
                 ", ".join(v["etiquettes"]) or "—",
                 ", ".join(v["preexistants"]) or "—",
                 "TUÉ" if v["tue"] else "PAS TUÉ"), flush=True)
        lignes.append("| %s | %s | %s | %s | %s | %s |"
                      % (v["id"], v["mensonge"], v["controle"],
                         ", ".join(v["etiquettes"]) or "—",
                         ", ".join(v["preexistants"]) or "—",
                         "tué" if v["tue"] else "PAS TUÉ"))

    for cle, rel in sorted(FICHIERS.items()):
        if empreinte((miroir / rel).read_bytes()) != empreinte(sains[cle]):
            raise Refus("le miroir n'a pas été restitué : %s" % rel)

    print()
    print("\n".join(lignes), flush=True)
    return 0 if vert else 1


def main(argv=None) -> int:
    debut = time.time()
    try:
        return campagne(argv)
    except Defaut as exc:
        print("BATTERIE: DÉFAUT — %s" % exc, file=sys.stderr, flush=True)
        return 1
    except Refus as exc:
        print("BATTERIE: REFUS — %s" % exc, file=sys.stderr, flush=True)
        return 2
    finally:
        print("BATTERIE: durée = %d s" % (time.time() - debut), flush=True)


if __name__ == "__main__":
    sys.exit(main())
