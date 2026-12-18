#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Batterie de mutants de l'instrumentation transport (P24-108, #2499).

    python -I tools/2499-p24-108-mutant-battery.py                # les vingt-quatre mutants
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

EXTENSION DU 2026-12-12 (suite de P24-108, #2499)
------------------------------------------------
La campagne liste la classe PAR NOM : un test qu'elle ne connaît pas la fait refuser. La
suite du grain lui ajoute donc ses deux tests et ses deux mutants, plutôt que de la
laisser refuser sur `master`. M8 ramène la patience du banc à ses 5 s d'avant le
correctif — tué par C5, le témoin d'une requête écrite en retard ; M9 ne prend pas
l'enregistrement d'une connexion expirée — tué par C6, le contrôle de cet
enregistrement. Les six tests préexistants restent six ; les dix tests deviennent douze
et les sept mutants neuf.

EXTENSION DU 2026-12-12 (P24-119, #2499 — la sonde)
---------------------------------------------------
La sonde lit la table TCP du poste pendant qu'une tentative est en vol, et deux contrôles
provoqués prouvent qu'elle voit ce qu'elle nomme. Trois mutants s'y ajoutent :
M10 ramène la patience du banc à 7 s — sous le budget du client (30 s) — et doit être tué
par le SEUL garde `FlakyServer_PatienceOutlivesTheClientBudget` (C7) : il laisse tous les
autres tests de la classe verts, c'est ce que la contre-revue d'ai-01 a mesuré sur
`9ff40f54` ; M11 fait regarder la sonde ailleurs (`Where(c => false)`) — tué par C9, le
contrôle du portillon, qui exige une connexion `Established` ; M13 compte une connexion
qui se ferme comme une connexion vivante — tué par C10, le contrôle de la fermeture, qui
exige qu'aucune ligne `TIME_WAIT` ne soit comptée pendant la tentative.

M12 (compter l'écoute du banc) a été RETIRÉ après mesure : sur la plateforme des tests
(Windows, 2026-12-12), `GetActiveTcpConnections()` n'expose AUCUNE ligne `Listen` — un
socket qui écoute n'est pas une connexion active (mesuré : 0 ligne pour le port d'un
listener, états présents = CloseWait, Established, FinWait2, SynSent, TimeWait). La
mutation était donc ÉQUIVALENTE ici : aucun contrôle ne pouvait la tuer, et la campagne
l'a correctamente classée « PAS TUÉ ». La clause `Listen` reste dans la sonde : elle
protège les plateformes dont la table liste les listeners ; elle n'est pas testable ici.
À l'issue de cette extension, la campagne connaissait seize tests de la classe et douze
mutants.

EXTENSION DU 2026-12-13 (correctif a, #2499 — le script par tentative)
---------------------------------------------------------------------
Le témoin des 30 itérations ne lit plus ses comportements dans l'ordre des requêtes : le
banc les joue par NUMÉRO DE TENTATIVE, celui que le client annonce avant de se connecter.
Une tentative qui n'arrive pas est ABSENTE — nommée, avec le relevé de la sonde — et le
témoin tolère au plus une absence par exécution (le plafond). Quatre contrôles provoqués en
portent la preuve : C11, une tentative jouée absente, nommée avec la lecture de la sonde ;
C12, le plafond, qui tolère une absence et nomme la seconde ; C13, le corps du témoin lancé
sous une absence provoquée à chaque appel — c'est le TÉMOIN qui refuse, pas seulement la
fonction du plafond ; C14, une requête lue en retard est jouée sur l'entrée de la tentative
de SA connexion, pas sur celle de la tentative en vol au moment de la lecture. Dix mutants
s'y ajoutent, en deux familles nouvelles :
  - LOGIQUE (le téléchargement sous test) : M14, la première tentative n'est jamais émise —
    tué par le plafond du témoin des 30 itérations (E2), et la campagne exige la MARQUE du
    plafond dans le message du témoin ; M15, `>=` → `>` sur la branche des exceptions — tué
    par le test des connexions toutes coupées (E1) ; M16, une reprise de moins — tué par E2.
    Ici un test préexistant rouge EST la mise à mort : le mutant change le code sous test.
  - GRAND-LIVRE (la logique propre du témoin) : M17, le plafond repoussé — tué par C12 ;
    M18, le banc déclare absentes les tentatives qu'il a lues ; M19, le script est de nouveau
    joué dans l'ordre des lectures ; M20, aucune tentative n'est annoncée au banc ; M21, une
    absence n'est pas nommée — tués par C11. M22, le témoin n'appelle plus le plafond — tué
    par C13 ; M23, une connexion est estampillée au moment de la LECTURE de sa requête, non
    de son acceptation — tué par C14. Le témoin LIT le grand-livre : son rouge est attendu.
Les mutants d'INSTRUMENT (M1 à M13) gardent leur règle entière — contrôle nommé rouge ET
aucun test préexistant rouge —, et la campagne la rejoue sur chacun : le témoin ne doit pas
avoir appris à dépendre d'un instrument pour son verdict. À l'issue de cette extension, la
campagne connaissait vingt tests de la classe et vingt-deux mutants.

EXTENSION DU 2026-12-14 (occurrence du 2026-12-13 22:37Z, #2499 — l'attribution d'une lecture)
----------------------------------------------------------------------------------------------
La tête `a835e152` de #2591 a rougi `build (Release)` sur un runner où le client n'avait pas
encore joint le banc à +2 s : C11 exigeait une acceptation dans CHAQUE prélèvement de la sonde,
et la lecture de +2 s (« no connection to port 57820 … 0 connection(s) accepted ») l'a fait
rougir alors qu'elle était fidèle — la tentative était en vol, la connexion n'existait pas
encore. Le siège est déclaré PAR CONSTRUCTION par `server.ConnectionCount` dans C11 ; la règle
(`ProbeReading.SeesOnlyTheBenchSeat`) ne lit AUCUNE ligne de la table TCP : entre la poignée de
main, que le noyau conclut, et le retour de l'`accept()` du banc, la connexion du client y est
`Established` sans acceptation (C9 provoque cet état), identique à toute autre — une ligne
n'attribue rien. Elle lit le compte d'acceptations du banc, qui ne fait que croître : toute
tentative antérieure à celle en vol a été acceptée ; celle en vol est acceptée ou pas encore.
C15 la lit sur les littéraux exacts de l'occurrence (+2 s : 0 connexion, 0 acceptée ; +5 s : 2
lignes TCP, 1 acceptée — les deux extrémités d'UNE connexion), sur les états d'une tentative en
vol pas encore acceptée (poignée de main en cours, `Established` sans acceptation) et sur son
refus (une tentative antérieure jamais acceptée). M24 rétablit la forme qui sur-promettait
(`Attempt == 1 && BenchAccepted == 1` sur chaque lecture) — tué par C15, sans qu'aucun test
préexistant ne rougisse : l'instrument ne change pas le téléchargement sous test. À l'issue de
cette extension, la campagne compte vingt et un tests de la classe et vingt-trois mutants.

EXTENSION DU 2026-12-17 (P24-123, #2499 — la garde de double réservation)
-------------------------------------------------------------------------
La mutation A1 d'ai-01 sur #2598 a survécu à la classe : la garde qui refuse une seconde
requête pour une tentative déjà lue (`_readAttempts.Contains(announcedAttempt)`) neutralisée,
les vingt et un tests restaient verts — aucun ne provoque deux lectures pour une même
tentative annoncée. C16 comble ce trou : deux connexions acceptées sous la tentative 1, la
requête de la première est servie, celle de la seconde est fermée sans réponse
(`UnscriptedReads == 1`, `ReadAttempts == [1]`), puis la tentative 2 reçoit sa propre entrée.
M25 neutralise la garde (elle ne se déclenche jamais) — tué par C16 seul, sans aucun test
préexistant rouge. À l'issue de cette extension, la campagne compte vingt-deux tests de la
classe et vingt-quatre mutants.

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
   campagne plutôt que de muter le mauvais endroit. Le compte se fait sur une version
   NORMALISÉE des fins de ligne : l'ancre M4 est la seule multi-lignes de la campagne,
   et un compte brut la perdait dès la première ligne CRLF — le miroir étant copié
   depuis l'ARBRE DE TRAVAIL, un checkout `core.autocrlf=true` (le défaut du cluster)
   matérialisait le blob commité en LF de `DownloadTrace.cs` avec des CRLF, et la
   campagne refusait (exit 2) avant tout build, pour une raison étrangère au code
   sous test. Défaut mesuré le 2026-12-09 (contre-revue po-2023 sur la PR #2573).
4. L'arbre de travail doit être celui de l'état commité sur les quatre fichiers joués :
   le miroir en est une copie, donc un écart y ferait jouer des octets qui ne sont pas
   ceux qui seront mergés. La campagne refuse (exit 2) quand elle le voit ; si git est
   absent ou échoue, elle le dit et continue — un instrument incapable de mesurer
   n'invente pas de refus.
5. Témoin : la copie NON mutée est construite et jouée. Le TRX doit porter exactement les
   vingt-deux tests que la batterie connaît par leur nom — un test inconnu, un test attendu
   absent, ou un seul rouge, et la campagne s'arrête. Un banc rouge ne prouve rien.
6. Chaque mutant est un remplacement d'octets exact : il remplace la RÉGION octet-exacte
   de l'origine désignée par l'ancre, et prend les fins de ligne de cette région. Après
   son build, la DLL qui PORTE le mutant doit être plus récente que la source mutée,
   sinon le mutant n'a jamais quitté le fichier source.
7. Un mutant est TUÉ quand le test nommé est rouge, et :
     - INSTRUMENT (M1 à M13, M24) : quand aucun test préexistant ne l'est — les rappels de
       l'observateur sont de la déclaration, ils ne peuvent pas changer le téléchargement
       sous test ;
     - LOGIQUE (M14 à M16) : le test nommé est un test préexistant, son rouge EST la mise
       à mort — le mutant change le code sous test ;
     - GRAND-LIVRE (M17 à M23, M25) : le contrôle nommé est rouge — le témoin lit le grand-livre,
       son rouge est attendu.
   Un mutant qui déclare une MARQUE (`marque`) ne meurt que si le message d'échec du test
   nommé la porte : rouge pour une autre raison n'est pas la mise à mort demandée (M14 doit
   mourir du plafond, pas d'une charge utile manquante). Un build de mutant en échec n'est
   pas une mise à mort : c'est le compilateur qui a tué, pas le contrôle. Une `famille`
   inconnue est un REFUS : une famille mal orthographiée ferait la règle la plus lâche.
8. La restauration réécrit les octets sains entre chaque mutant et revérifie l'empreinte
   à la fin de la campagne : un mutant ne fuit jamais dans le suivant.
9. Le miroir ne survit pas à la campagne : ~843 Mo une fois bâti, ~71 Mo copié. Il est
   RETIRÉ quand la campagne est verte, et quand elle s'arrête avant d'avoir rien bâti
   (identifiant inconnu, arbre de travail divergent, ancre fausse). Il se CONSERVE quand
   elle échoue après avoir bâti — sa sortie de build et ses TRX sont le diagnostic — et
   sur `--garder-miroir`. Un miroir qu'on ne parvient pas à retirer est DIT, jamais passé
   sous silence. Défaut mesuré le 2026-12-13 : 123 dossiers `p24-108-batterie-*` dans le
   répertoire temporaire du poste (91 vides, 23 copiés, 9 bâtis), laissés par chaque
   campagne et par chaque lancement du contrat.

CODES DE SORTIE
---------------
0 = campagne verte (témoin vert, tous les mutants joués tués par leur contrôle nommé) ;
1 = un mutant joué n'est pas tué (survécu, ou build en échec) ;
2 = REFUS — identifiant inconnu, ancre fausse, arbre de travail divergent de l'état
    commité, témoin rouge ou banc muet : le périmètre d'un mutant ne se déduit pas
    d'une lecture absente, la campagne ne classe rien.

CONDITION D'EXÉCUTION
---------------------
Locale, SDK .NET 9 requis. Durée mesurée : ~20 min (1 140 s le 2026-12-13 : témoin +
vingt-deux mutants, soit 19 min ; 1 128 s le 2026-12-14 : témoin + vingt-trois mutants ;
1 210 s le 2026-12-17 : témoin + vingt-quatre mutants — un build incrémental et un passage
de la classe chacun, mesure prise avant que la campagne ne retire son miroir). Non câblée en CI :
le workflow Python
n'exécute que du std-lib sans artefact, et `build.yml` joue déjà la classe non mutée à
chaque PR — la campagne complète est une commande locale, comme #2173 W2-44.

Son CONTRAT (66 cas, std-lib, hors ligne, aucun .NET) est câblé en CI depuis le
2026-12-10 : c'est lui qui rejoue le compte des ancres, la restauration et le refus sur
écart — le défaut qu'il corrige (l'ancre M4 perdue sur un checkout CRLF) était
justement invisible parce que rien ne rejouait ce harnais automatiquement.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import stat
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

# Chemins des fichiers joues, RELATIFS AU MIROIR (le miroir est la racine).
FICHIERS = {
    "prod": CONVERTISSEUR + "/UtilityExtensions.cs",
    "trace": BANC + "/Utility/DownloadTrace.cs",
    "banc": BANC + "/Utility/TransportHardeningTests.cs",
    # P24-119 : la sonde — l'instrument qui lit la table TCP pendant la tentative.
    "sonde": BANC + "/Utility/AttemptProbe.cs",
}

# Les six tests que la branche n'a pas écrits : ils doivent rester verts sur chaque mutant
# D'INSTRUMENT. Un mutant de LOGIQUE les fait rougir, c'est sa mise à mort ; un mutant du
# GRAND-LIVRE peut faire rougir le témoin, qui le lit.
PREEXISTANTS = {
    "GetDocumentPayload_RetriesDroppedConnection_AndSucceedsOnLastAuthorisedAttempt",
    "GetDocumentPayload_ReturnsNull_WhenEveryConnectionDrops",
    "GetDocumentPayload_RetriesTransient503_AndSucceeds",
    "GetDocumentPayload_ReturnsNull_WhenTransientFailurePersistsAfterAllRetries",
    "GetDocumentPayload_DoesNotRetry_Permanent404",
    "GetCardSetDocument_FailedDownload_ThrowsNamingCardSetAndUrl",
}

# Les quatre contrôles provoqués de P24-108, sous l'étiquette que la fiche leur donne,
# plus les deux de sa suite du 2026-12-12 (C5, C6 — voir l'extension en tête de fichier),
# plus les trois de P24-119 (C7 le garde de la patience, C8, C9 et C10 les contrôles de la sonde),
# plus les quatre du correctif a (C11 la tentative absente nommée, C12 le plafond, C13 le témoin
# qui applique le plafond, C14 la requête lue en retard jouée sur l'entrée de sa tentative),
# plus C15, l'attribution d'une lecture : toute tentative antérieure à celle en vol a été
# acceptée par le banc ; celle en vol est acceptée ou pas encore (l'occurrence du 2026-12-13
# 22:37Z, lue sur ses littéraux), plus C16 (P24-123) : une seconde requête pour une tentative
# déjà lue est fermée sans réponse et ne consomme aucune entrée (la garde de double réservation).
CONTROLES = {
    "DownloadTrace_ProvokedHold_ShowsWhereTheTimeWent": "C1",
    "DownloadTrace_ProvokedFailures_CarryTheInnerException": "C2",
    "DownloadTrace_ProvokedSlotContention_ShowsTheWaitForTheSlot": "C3",
    "DownloadTrace_ProvokedPoolSaturation_IsReadAtTheEndOfTheAttempt": "C4",
    "FlakyServer_ReadsARequestThatArrivesLate_AndKeepsTheScriptAligned": "C5",
    "FlakyServer_RecordsAConnectionThatExpiresBeforeAnyRequest": "C6",
    "FlakyServer_PatienceOutlivesTheClientBudget": "C7",
    "AttemptProbe_ProvokedObserverHold_SeesNoConnectionInTheTcpTable": "C8",
    "AttemptProbe_ProvokedAcceptGate_SeesAnEstablishedButUnacceptedConnection": "C9",
    "AttemptProbe_DoesNotCount_AClosingConnection_AsALiveOne": "C10",
    "FlakyServer_ScriptedByAttempt_NamesAnAttemptTheBenchNeverRead": "C11",
    "AbsentAttemptCeiling_ToleratesOneAbsence_AndNamesTheSecondAsBeyondIt": "C12",
    "DroppedConnectionWitness_RefusesASecondAttemptAbsentInTheSameRun": "C13",
    "FlakyServer_BooksARequestToTheAttemptItsConnectionWasAcceptedFor": "C14",
    "ProbeReading_SeesOnlyTheBenchSeat_OnTheSlowRunnerReadings": "C15",
    "FlakyServer_SecondRequestForASeenAttempt_IsClosedWithoutAnswer_AndConsumesNoEntry": "C16",
}

# Les tests préexistants qui TUENT, sous l'étiquette que la fiche du correctif a leur donne.
EXISTANTS_TUEURS = {
    "GetDocumentPayload_ReturnsNull_WhenEveryConnectionDrops": "E1",
    "GetDocumentPayload_RetriesDroppedConnection_AndSucceedsOnLastAuthorisedAttempt": "E2",
}

ATTENDUS = PREEXISTANTS | set(CONTROLES)
NOM_CONTROLE = {etiquette: nom for nom, etiquette in CONTROLES.items()}
NOM_TUEUR = {etiquette: nom for nom, etiquette in {**CONTROLES, **EXISTANTS_TUEURS}.items()}

# Les trois familles de mutants — la règle de mise à mort de chacune est dans `tuer_ou_pas`,
# qui REFUSE toute autre valeur.
INSTRUMENT = "instrument"   # l'instrument ment ; défaut d'un mutant sans `famille`
LOGIQUE = "logique"         # le téléchargement sous test change
GRAND_LIVRE = "grand-livre"  # la logique propre du témoin change
FAMILLES = (INSTRUMENT, LOGIQUE, GRAND_LIVRE)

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
    # --- suite du 2026-12-12 : la patience du banc (C5) et l'enregistrement d'expiration (C6).
    {"id": "M8", "fichier": "banc", "controle": "C5",
     "mensonge": "le banc renonce à une connexion avant le budget du client",
     "ancre": b"private static readonly TimeSpan ServerPatience = UtilityExtensions.HttpDownloadTimeout + TimeSpan.FromSeconds(5);",
     "mutant": b"private static readonly TimeSpan ServerPatience = TimeSpan.FromSeconds(5); // M8"},
    {"id": "M9", "fichier": "banc", "controle": "C6",
     "mensonge": "une connexion fermée sans requête ne laisse aucune trace",
     "ancre": b"RecordExpiry(connectionNumber, acceptedAtUtc);",
     "mutant": b"_ = (connectionNumber, acceptedAtUtc); // M9: the expiry is not recorded"},
    # --- P24-119 : la sonde (P24-119) et le garde de la patience.
    {"id": "M10", "fichier": "banc", "controle": "C7",
     "mensonge": "le banc renonce a une connexion avant le budget du client (7 s)",
     "ancre": b"private static readonly TimeSpan ServerPatience = UtilityExtensions.HttpDownloadTimeout + TimeSpan.FromSeconds(5);",
     "mutant": b"private static readonly TimeSpan ServerPatience = TimeSpan.FromSeconds(7); // M10"},
    {"id": "M11", "fichier": "sonde", "controle": "C9",
     "mensonge": "la sonde ne regarde aucune connexion",
     "ancre": b".Where(c => c.LocalEndPoint.Port == port || c.RemoteEndPoint.Port == port)",
     "mutant": b".Where(c => false) // M11: the probe looks nowhere"},
    {"id": "M13", "fichier": "sonde", "controle": "C10",
     "mensonge": "une connexion qui se ferme compte comme une connexion vivante",
     "ancre": b"c.State != TcpState.TimeWait && c.State != TcpState.DeleteTcb)",
     "mutant": b"c.State != TcpState.DeleteTcb) // M13: a closing connection counts as a live one"},
    # --- correctif a : la LOGIQUE DE REPRISE, tuée par des tests préexistants (E1, E2).
    # M14 est le mutant demandé par l'arbitrage d'ai-01 sur #2499 : sans plafond, il passerait
    # VERT — le client épuiserait son budget puis réussirait sur les tentatives suivantes. La
    # marque dit qu'il meurt DU PLAFOND : le message du témoin doit le nommer.
    {"id": "M14", "fichier": "prod", "controle": "E2", "famille": LOGIQUE,
     "mensonge": "la première tentative n'est jamais émise",
     "ancre": b"using var response = await client.GetAsync(urlFile);",
     "mutant": b'if (attempt == 1) throw new HttpRequestException("M14: the first attempt is never sent"); using var response = await client.GetAsync(urlFile);',
     "marque": "at most 1 attempt(s) absent from the bench per run"},
    {"id": "M15", "fichier": "prod", "controle": "E1", "famille": LOGIQUE,
     "mensonge": "la branche des exceptions renonce un essai trop tard (>= devient >)",
     "ancre": b"if (retryIndex >= retryDelays.Length)",
     "mutant": b"if (retryIndex > retryDelays.Length) // M15"},
    {"id": "M16", "fichier": "prod", "controle": "E2", "famille": LOGIQUE,
     "mensonge": "le client a une reprise de moins",
     "ancre": b"if (retryIndex >= retryDelays.Length)",
     "mutant": b"if (retryIndex >= retryDelays.Length - 1) // M16",
     "marque": "2 attempt(s) announced by the client, expected 3"},
    # --- correctif a : le GRAND-LIVRE du banc et le plafond, tués par les contrôles C11 et C12.
    {"id": "M17", "fichier": "banc", "controle": "C12", "famille": GRAND_LIVRE,
     "mensonge": "le plafond des tentatives absentes est repoussé d'une",
     "ancre": b"private const int AbsentAttemptCeiling = 1;",
     "mutant": b"private const int AbsentAttemptCeiling = 2; // M17"},
    {"id": "M18", "fichier": "banc", "controle": "C11", "famille": GRAND_LIVRE,
     "mensonge": "le banc déclare absentes les tentatives qu'il a lues",
     "ancre": b"public IReadOnlyList<int> Absent => Announced.Where(a => !ReadAttempts.Contains(a)).ToArray();",
     "mutant": b"public IReadOnlyList<int> Absent => Announced.Where(a => ReadAttempts.Contains(a)).ToArray(); // M18"},
    {"id": "M19", "fichier": "banc", "controle": "C11", "famille": GRAND_LIVRE,
     "mensonge": "le script est de nouveau joué dans l'ordre des lectures",
     "ancre": b"scripted = _scriptByAttempt[announcedAttempt - 1];",
     "mutant": b"scripted = _scriptByAttempt[Math.Min(_readAttempts.Count, _scriptByAttempt.Length) - 1]; // M19: read order again"},
    {"id": "M20", "fichier": "banc", "controle": "C11", "famille": GRAND_LIVRE,
     "mensonge": "aucune tentative n'est annoncée au banc",
     "ancre": b"_bench.AttemptAnnounced(attempt);",
     "mutant": b"_ = attempt; // M20: the attempt is never announced to the bench"},
    {"id": "M21", "fichier": "banc", "controle": "C11", "famille": GRAND_LIVRE,
     "mensonge": "une tentative absente du banc n'est pas nommée",
     "ancre": b"foreach (var attempt in ledger.Absent)",
     "mutant": b"foreach (var attempt in Enumerable.Empty<int>()) // M21: an absent attempt is not named"},
    {"id": "M22", "fichier": "banc", "controle": "C13", "famille": GRAND_LIVRE,
     "mensonge": "le témoin n'applique plus le plafond",
     "ancre": b'AbsentAttemptsBeyondCeiling(absent, $"{iterations} iterations ({report})").Should().BeNull();',
     "mutant": b"// M22: the witness no longer applies the ceiling"},
    {"id": "M23", "fichier": "banc", "controle": "C14", "famille": GRAND_LIVRE,
     "mensonge": "une connexion est estampillée à la lecture de sa requête, pas à son acceptation",
     "ancre": b"if (_scriptByAttempt.Length > 0)",
     "mutant": b"if ((announcedAttempt = _announcedAttempt) >= 0 && _scriptByAttempt.Length > 0) "
               b"// M23: stamped when the request is read, not when the connection was accepted"},
    # --- occurrence du 2026-12-13 22:37Z (#2591, build (Release) rouge) : la lecture d'un
    # relevé antérieur à la connexion était déclarée infidèle. C15 lit les littéraux exacts de
    # cette occurrence ; M24 rétablit la forme d'avant le correctif, qui exigeait une
    # acceptation dans CHAQUE prélèvement.
    {"id": "M24", "fichier": "sonde", "controle": "C15",
     "mensonge": "une lecture qui voit la tentative encore sans connexion est déclarée infidèle",
     "ancre": b"public bool SeesOnlyTheBenchSeat => BenchAccepted >= Attempt - 1;",
     "mutant": b"public bool SeesOnlyTheBenchSeat => Attempt == 1 && BenchAccepted == 1; // M24: every sample must carry an acceptance"},
    # --- P24-123 (#2499) : la garde de double réservation, qui a survécu à la mutation A1
    # d'ai-01 sur #2598. M25 la neutralise (elle ne se déclenche jamais : la tentative annoncée
    # est positive, la négation n'est jamais dans le livre) et C16 doit la tuer.
    {"id": "M25", "fichier": "banc", "controle": "C16", "famille": GRAND_LIVRE,
     "mensonge": "une seconde requête pour une tentative déjà lue consomme de nouveau son entrée",
     "ancre": b"else if (_readAttempts.Contains(announcedAttempt))",
     "mutant": b"else if (_readAttempts.Contains(-announcedAttempt)) // M25: the double-reservation guard never fires"},
]


class Refus(Exception):
    """La campagne ne classe rien (code de sortie 2)."""


class Defaut(Exception):
    """La campagne a classé, et le verdict est rouge (code de sortie 1)."""


def empreinte(donnees: bytes) -> str:
    return hashlib.sha256(donnees).hexdigest()


def normaliser(donnees: bytes) -> bytes:
    """Toute fin de ligne devient LF : CRLF et CR nus compris.

    Le compte d'une ancre ne doit pas dependre de la maniere dont le CHECKOUT a
    materialise les fins de ligne. L'ancre M4 est la SEULE multi-lignes de la
    campagne : un `bytes.count` brut la perdait des la premiere ligne CRLF, et
    la campagne refusait (exit 2) avant tout build, pour une raison etrangere
    au code sous test. Defaut mesure le 2026-12-09 (contre-revue po-2023 sur la
    PR #2573) : le blob commitE de `DownloadTrace.cs` est en LF, un checkout
    `core.autocrlf=true` le materialise en CRLF.
    """
    return donnees.replace(b"\r\n", b"\n").replace(b"\r", b"\n")


def _origines(donnees: bytes) -> list:
    """Pour chaque offset de la version normalisee, l'offset ORIGINAL correspondant.

    Le couple (version normalisee, origines) permet de retrouver la region
    d'ORIGINE d'une ancre trouvee dans la version normalisee : c'est cette
    region, en octets d'origine, que le mutant remplace.
    """
    origines = []
    i = 0
    while i < len(donnees):
        origines.append(i)
        if donnees[i:i + 2] == b"\r\n":
            i += 2
        elif donnees[i] == b"\r":
            i += 1
        else:
            i += 1
    origines.append(len(donnees))
    return origines


def regions_ancre(donnees: bytes, ancre: bytes) -> list:
    """Les regions de `donnees` ou l'ancre apparait, en octets ORIGINAUX.

    La recherche se fait sur la version normalisee (insensible aux fins de
    ligne) ; chaque trouvaille est rendue comme la region d'origine
    [(debut, fin), ...] que le mutant doit remplacer exactement.
    """
    norm = normaliser(donnees)
    ancre_norm = normaliser(ancre)
    if not ancre_norm:
        raise Refus("l'ancre est vide")
    origines = _origines(donnees)
    regions = []
    depart = 0
    while True:
        trouve = norm.find(ancre_norm, depart)
        if trouve < 0:
            break
        fin = trouve + len(ancre_norm)
        regions.append((origines[trouve], origines[fin]))
        depart = trouve + 1
    return regions


def aligner(mutant: bytes, region: bytes) -> bytes:
    """Le mutant prend les fins de ligne de la region qu'il remplace.

    Les ancres et les mutants sont ecrits en LF ; la region peut etre en CRLF.
    On reconcilie les deux : le texte du mutant garde ses mots, ses fins de
    ligne deviennent celles de la region remplacee.
    """
    morceaux_mutant = re.split(rb"(\r\n|\r|\n)", mutant)
    morceaux_region = re.split(rb"(\r\n|\r|\n)", region)
    textes_mutant = morceaux_mutant[0::2]
    fins_region = morceaux_region[1::2]
    if len(textes_mutant) != len(morceaux_region[0::2]):
        raise Refus(
            "le mutant et la region remplacee n'ont pas le meme nombre de lignes "
            "(%d contre %d)" % (len(textes_mutant), len(morceaux_region[0::2]))
        )
    sortie = bytearray()
    for index, texte in enumerate(textes_mutant):
        sortie += texte
        if index < len(fins_region):
            sortie += fins_region[index]
    return bytes(sortie)


def sous_un_depot(chemin: Path) -> bool:
    """Vrai si un `.git` (dossier OU fichier de worktree) siège dans un ancêtre."""
    return any((p / ".git").exists() for p in (chemin, *chemin.parents))


def ecarts_commites(repo: Path, chemins: tuple) -> list:
    """Les ecarts entre l'arbre de travail et l'etat commite, sous `chemins`.

    Rend None si git est absent ou s'il echoue : un instrument incapable de
    mesurer n'invente pas de verdict, la campagne continue et le dit. Une
    liste vide = l'arbre de travail EST celui de l'etat commite.

    Le miroir est copie depuis l'ARBRE DE TRAVAIL : sans cette garde, la
    campagne jouerait des octets qui ne sont pas ceux qui seront merges
    (defaut mesure le 2026-12-09, contre-revue po-2023 sur la PR #2573).
    """
    commande = ["git", "-C", str(repo), "status", "--porcelain", "--"] + list(chemins)
    try:
        resultat = subprocess.run(commande, capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    if resultat.returncode != 0:
        return None
    texte = resultat.stdout.decode("utf-8", "replace")
    return [ligne for ligne in texte.splitlines() if ligne.strip()]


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


def lire_trx(trx: Path) -> tuple:
    """D'un TRX : ({nom de test court: outcome}, {nom de test court: message d'échec}).

    Le message d'échec est vide pour un test vert. C'est lui qui porte la MARQUE qu'un
    mutant peut exiger du test qui le nomme (voir `tuer_ou_pas`) : un test rouge ne dit
    pas, à lui seul, POURQUOI il est rouge.
    """
    ns = {"t": "http://microsoft.com/schemas/VisualStudio/TeamTest/2010"}
    verdicts = {}
    messages = {}
    for r in ET.parse(trx).getroot().findall("t:Results/t:UnitTestResult", ns):
        nom_long = r.get("testName") or ""
        court = nom_long.split(".")[-1] if "." in nom_long else nom_long
        verdicts[court] = r.get("outcome") or ""
        noeud = r.find("t:Output/t:ErrorInfo/t:Message", ns)
        messages[court] = "" if noeud is None or noeud.text is None else noeud.text
    return verdicts, messages


def jouer_classe(miroir: Path, etiquette: str) -> tuple:
    """Joue la classe sans reconstruire ; rend ce que `lire_trx` lit de son TRX.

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
    return lire_trx(trx)


def perimetre(verdicts: dict, etiquette: str) -> dict:
    """Réconcilie le TRX avec les vingt-deux tests que la batterie connaît, un à un."""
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

    La recherche est INSENSIBLE aux fins de ligne (voir `normaliser`) : ce qui
    compte est que l'ancre nomme UN point du fichier, pas la manière dont le
    checkout a materialise les CRLF.
    """
    for m in joues:
        vues = len(regions_ancre(sains[m["fichier"]], m["ancre"]))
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


def tuer_ou_pas(m: dict, rouges_mesures: list, messages: dict | None = None) -> bool:
    """Vrai quand le mutant est TUÉ par le test qui le nomme.

    Trois familles, une règle chacune (en tête de fichier, point 7) :
      - INSTRUMENT (défaut d'un mutant sans `famille`) : le contrôle nommé est rouge ET aucun
        test préexistant ne l'est ;
      - LOGIQUE : le téléchargement sous test a changé — le test nommé est rouge ;
      - GRAND_LIVRE : la logique propre du témoin a changé — le contrôle nommé est rouge.
    Dans les trois, un mutant qui déclare une MARQUE ne meurt que si le message d'échec du
    test nommé la porte. Sans message (None), une marque déclarée n'est jamais vue : un
    instrument incapable de lire ne dit pas « vu ». Une famille inconnue est un REFUS : la
    lecture se fait AVANT tout classement, même quand le test nommé est vert.
    """
    famille = m.get("famille", INSTRUMENT)
    if famille not in FAMILLES:
        raise Refus(
            "%s : famille « %s » inconnue (connues : %s) — la règle de mise à mort ne se déduit pas"
            % (m.get("id", "?"), famille, ", ".join(FAMILLES))
        )
    nom = NOM_TUEUR[m["controle"]]
    if nom not in rouges_mesures:
        return False
    marque = m.get("marque")
    if marque and marque not in (messages or {}).get(nom, ""):
        return False
    if famille == INSTRUMENT:
        return not any(r in PREEXISTANTS for r in rouges_mesures)
    return True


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
        sain = sains[m["fichier"]]
        regions = regions_ancre(sain, m["ancre"])
        if len(regions) != 1:
            raise Refus(
                "%s : l'ancre apparaît %d fois dans le fichier sain (attendu 1) — le "
                "mutant ne peut pas être posé (aucun mutant n'est joué)"
                % (m["id"], len(regions))
            )
        debut, fin = regions[0]
        mutant = aligner(m["mutant"], sain[debut:fin])
        chemin.write_bytes(sain[:debut] + mutant + sain[fin:])

        if lancer(["dotnet", "build", PROJ_BANC, "-v", "q", "--nologo"],
                  miroir, miroir / (m["id"] + ".build.out")) != 0:
            # Un build en échec n'est pas une mise à mort : c'est le compilateur qui a
            # tué, pas le contrôle nommé.
            return {"id": m["id"], "mensonge": m["mensonge"], "controle": m["controle"],
                    "famille": m.get("famille", INSTRUMENT), "etiquettes": [], "preexistants": [],
                    "marque": m.get("marque"), "marque_vue": False, "message": "",
                    "tue": False, "build": False}

        porteur = (miroir / BIN_BANC /
                   ((CONVERTISSEUR + ".dll") if m["fichier"] == "prod" else (BANC + ".dll")))
        if not porteur.exists() or porteur.stat().st_mtime <= chemin.stat().st_mtime:
            raise Refus(
                "%s : le build n'a pas porté le mutant (%s plus ancienne que la source mutée)"
                % (m["id"], porteur.name)
            )

        verdicts, messages = jouer_classe(miroir, m["id"])
        rouges_mesures = rouges(perimetre(verdicts, m["id"]))
        return {
            "id": m["id"],
            "mensonge": m["mensonge"],
            "controle": m["controle"],
            "famille": m.get("famille", INSTRUMENT),
            "etiquettes": sorted(CONTROLES[nom] for nom in rouges_mesures if nom in CONTROLES),
            "preexistants": [nom for nom in rouges_mesures if nom in PREEXISTANTS],
            "marque": m.get("marque"),
            "marque_vue": bool(m.get("marque")) and m["marque"] in messages.get(NOM_TUEUR[m["controle"]], ""),
            "message": " ".join(messages.get(NOM_TUEUR[m["controle"]], "").split()),
            "tue": tuer_ou_pas(m, rouges_mesures, messages),
            "build": True,
        }
    finally:
        # Inconditionnelle : une exception au milieu du mutant ne doit jamais le laisser
        # dans le miroir.
        chemin.write_bytes(sains[m["fichier"]])


def quelque_chose_a_lire(miroir: Path) -> bool:
    """Vrai quand le miroir porte de quoi lire un échec : une sortie de build ou un TRX."""
    return any(miroir.glob("*.build.out")) or (miroir / "resultats").is_dir()


def retirer_miroir(miroir: Path) -> bool:
    """Retire le miroir ; rend FAUX s'il en reste quelque chose (dit, jamais tu).

    Une seconde passe réouvre en écriture ce qui était en lecture seule — des sorties
    d'outils le sont parfois. `rmtree(ignore_errors=True)` rendrait « retiré » sur un
    dossier à moitié là.
    """
    try:
        shutil.rmtree(miroir)
    except OSError:
        for racine, dossiers, fichiers in os.walk(miroir):
            for nom in dossiers + fichiers:
                chemin = os.path.join(racine, nom)
                try:
                    os.chmod(chemin, os.stat(chemin).st_mode | stat.S_IWRITE)
                except OSError:
                    pass
        try:
            shutil.rmtree(miroir)
        except OSError:
            pass
    return not miroir.exists()


def campagne(argv=None) -> int:
    parseur = argparse.ArgumentParser(description="Batterie de mutants P24-108 (#2499).")
    parseur.add_argument("--ids", default="", help="identifiants séparés par des virgules (défaut : tous)")
    parseur.add_argument(
        "--garder-miroir", action="store_true",
        help="conserve le miroir d'une campagne verte (ses TRX restent lisibles)",
    )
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
    reussie = False
    try:
        code = jouer_sur_miroir(miroir, joues)
        reussie = code == 0
        return code
    finally:
        # En tête de fichier, point 9 : le miroir pèse, il ne se garde que s'il porte de
        # quoi lire un échec, ou sur demande explicite.
        if arguments.garder_miroir:
            print("BATTERIE: miroir conservé (--garder-miroir) = %s" % miroir, flush=True)
        elif not reussie and quelque_chose_a_lire(miroir):
            print("BATTERIE: miroir conservé (la campagne n'a pas réussi : ses sorties de "
                  "build et ses TRX y sont) = %s" % miroir, flush=True)
        elif retirer_miroir(miroir):
            print("BATTERIE: miroir retiré = %s" % miroir, flush=True)
        else:
            print("BATTERIE: miroir NON retiré, des fichiers y sont restés = %s" % miroir,
                  file=sys.stderr, flush=True)


def jouer_sur_miroir(miroir: Path, joues: list) -> int:
    """La campagne proprement dite, sur un miroir déjà créé : 0 si tout est tué, 1 sinon."""
    if sous_un_depot(miroir):
        raise Refus("le miroir est sous un dépôt git : %s" % miroir)

    # Le miroir est copie depuis l'ARBRE DE TRAVAIL. Si l'arbre de travail
    # differe de l'etat commite, la campagne jouerait des octets qui ne sont
    # pas ceux qui seront merges : elle le dit et s'arrete (aucun mutant joue).
    ecarts = ecarts_commites(
        REPO, tuple("Generation/Converters/" + rel for rel in FICHIERS.values())
    )
    if ecarts is None:
        print(
            "BATTERIE: AVERTISSEMENT — git n'a pas pu mesurer l'ecart entre l'arbre de "
            "travail et l'etat commite ; la campagne joue l'arbre de travail tel quel",
            flush=True,
        )
    elif ecarts:
        raise Refus(
            "l'arbre de travail differe de l'etat commite sur %d fichier(s) joue(s) :\n  %s\n"
            "la campagne jouerait des octets qui ne sont pas ceux qui seront merges "
            "(aucun mutant n'est joue)"
            % (len(ecarts), "\n  ".join(ecarts))
        )

    construire_miroir(miroir)

    sains = {cle: (miroir / rel).read_bytes() for cle, rel in FICHIERS.items()}
    for cle, rel in sorted(FICHIERS.items()):
        print("BATTERIE: %s = %s" % (rel, empreinte(sains[cle])), flush=True)

    verifier_ancres(sains, joues)

    # --- témoin : la copie NON mutée doit être verte -------------------------
    if lancer(["dotnet", "build", PROJ_BANC, "-v", "q", "--nologo"], miroir, miroir / "temoin.build.out") != 0:
        raise Refus("le build du témoin a échoué — voir %s" % (miroir / "temoin.build.out"))
    temoin, _ = jouer_classe(miroir, "temoin")
    print("BATTERIE: témoin = %d tests, %d rouge(s)" % (len(temoin), len(rouges(temoin))), flush=True)
    verifier_temoin(temoin)

    # --- les mutants, un par un ----------------------------------------------
    lignes = [
        "| mutant | famille | le mensonge | test nommé | contrôles rouges | préexistants rouges | marque | verdict |",
        "|---|---|---|---|---|---|---|---|",
    ]
    vert = True
    for m in joues:
        v = jouer_mutant(m, miroir, sains)
        vert = vert and v["tue"]
        marque = "—" if v["marque"] is None else ("vue" if v["marque_vue"] else "ABSENTE")
        if not v["build"]:
            print("%s [%s] -> BUILD EN ÉCHEC (un mutant cassé, pas une mise à mort)"
                  % (v["id"], v["mensonge"]), flush=True)
            lignes.append("| %s | %s | %s | %s | — | — | %s | build en échec |"
                          % (v["id"], v["famille"], v["mensonge"], v["controle"], marque))
            continue
        print("%s [%s] test=%s famille=%s rouges=%s préexistants-rouges=%s marque=%s -> %s"
              % (v["id"], v["mensonge"], v["controle"], v["famille"],
                 ", ".join(v["etiquettes"]) or "—",
                 ", ".join(v["preexistants"]) or "—",
                 marque,
                 "TUÉ" if v["tue"] else "PAS TUÉ"), flush=True)
        if v["message"]:
            # Le début du message du test nommé : la raison du rouge se lit, elle ne se déduit pas.
            print("  message de %s : %s" % (v["controle"], v["message"][:600]), flush=True)
        lignes.append("| %s | %s | %s | %s | %s | %s | %s | %s |"
                      % (v["id"], v["famille"], v["mensonge"], v["controle"],
                         ", ".join(v["etiquettes"]) or "—",
                         ", ".join(v["preexistants"]) or "—",
                         marque,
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
