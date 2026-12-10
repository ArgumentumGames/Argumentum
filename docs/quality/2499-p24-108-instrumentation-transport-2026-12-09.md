# P24-108 — l'instrument du transport : ce que le banc sait du temps qu'il perd (#2499)

**Date :** 2026-12-09 · **Lane :** po-2024 · **Grain :** P24-108 (pool #458) · **Fichiers :**
`Generation/Converters/Argumentum.AssetConverter/UtilityExtensions.cs`,
`Generation/Converters/Argumentum.AssetConverter/DownloadObserver.cs`,
`Generation/Converters/Argumentum.AssetConverter/WebBasedGenerator/Cardpen/CardSetInfo.cs`,
`Generation/Converters/Argumentum.AssetConverter.Tests/Utility/DownloadTrace.cs`,
`Generation/Converters/Argumentum.AssetConverter.Tests/Utility/TransportHardeningTests.cs`,
`tools/2499-p24-108-mutant-battery.py` (campagne de mutants),
`tools/test_2499-p24-108-mutant-battery.py` (contrat de la campagne)

## 1. Ce que le grain demande

Le « prochain pas » de #2499, formulé par ai-01 : **instrumenter avant de corriger**. Une PR,
contre-revue po-2023, portant :

- par tentative : l'heure de début et de fin, et l'exception interne ;
- l'attente du sémaphore ;
- les heures d'acceptation côté serveur ;
- l'état du pool de threads au pire moment ;
- un contrôle provoqué qui prouve que l'instrument voit ce qu'il nomme ;
- aucune assertion affaiblie, aucun appel d'échauffement ;
- plus les trois points de forme laissés ouverts sur #2568.

Le fil rouge de P24-106 : **une durée est une propriété de la machine ; elle ne peut pas
témoigner d'une propriété du code.** Ce grain n'affaiblit rien — il ajoute un instrument
**rapporteur** et quatre contrôles qui prouvent qu'il dit vrai.

## 2. Le contrat de production

Un observateur interne, passé explicitement, jamais global :

```csharp
internal interface IDownloadObserver
{
    void OnSlotWaitEnded(string host, DateTimeOffset startedAtUtc, DateTimeOffset endedAtUtc, bool acquired);
    void OnAttemptStarted(int attempt, string url, DateTimeOffset startedAtUtc);
    void OnAttemptEnded(int attempt, string url, DateTimeOffset startedAtUtc, DateTimeOffset endedAtUtc, int? statusCode, Exception exception);
}
```

Trois décisions, et pourquoi :

| Décision | Raison |
|---|---|
| `IDownloadObserver` est **interne**, passé en argument | #1192 : un static de process serait lisible par tout le monde et réintroduirait le couplage que la lane avait supprimé. Un argument explicite est visible à la lecture du site d'appel. |
| la signature **publique** de `GetDocumentPayload` ne change pas | le jumeau instrumenté porte les deux instants, la durée et l'exception ; le wrapper public délègue à `null`. Aucun appelant existant n'a vu de changement de comportement. |
| l'attente du sémaphore est rapportée **par ses deux instants**, pas par une durée | les deux instants se placent sur la même horloge que les tentatives : un message d'échec peut alors dire « le client a attendu le slot de 10:00:01 à 10:00:04, puis sa tentative #1 a couru de 10:00:04 à 10:00:09 ». Une durée seule ne se compare à rien. |

Le chemin CardSet passe par une propriété interne `CardSetInfo.DownloadObserver` : la méthode
publique `GetCardSetDocument` garde sa signature, et le banc atteint le téléchargeur par cette
propriété.

**Le pool est lu deux fois par tentative** — à son **début** et à sa **fin**. « L'état du pool de
threads au pire moment » se lit à la fin de la tentative **la plus longue**
(`WorstAttempt`), pas à la fin de la dernière : l'ordre des tentatives n'est pas garanti, et la
dernière n'est pas la pire.

## 3. Les heures d'acceptation côté serveur

`FlakyServer` enregistre, par requête : l'instant où sa tête a été **lue** (`ReadAtUtc`) et
l'instant où il s'est **engagé** à répondre (`AnsweredAtUtc`, nul pour une coupure). C'est la
contrepartie serveur de l'horloge client : les deux lisent l'horloge système, et l'ordre « la
requête #2 n'est lue qu'après que la #1 a été répondue » devient vérifiable.

La lecture se fait **avant** l'incrément du compteur P24-106, et l'engagement **après** — les
deux instants ne peuvent donc pas se contredire.

## 4. Les quatre contrôles provoqués

Chaque contrôle **provoque** son phénomène, puis n'asserte que ce que la provocation force : un
plancher, un ordre de cause à effet sur une horloge, ou une logique pure sur les enregistrements
de la trace. Aucun ne lit une durée que le runner décide (P24-106).

| Contrôle | Provocation | Ce qu'il force |
|---|---|---|
| `DownloadTrace_ProvokedHold_ShowsWhereTheTimeWent` | le serveur tient la requête #2 pendant 300 ms entre la lecture et l'engagement | la tentative #2 dure au moins le hold ; l'acceptation #2 aussi ; l'ordre des deux horloges ; le « pire moment » est la tentative longue, pas la première |
| `DownloadTrace_ProvokedFailures_CarryTheInnerException` | port refusé (listener fermé) puis connexion coupée | l'exception interne est un `SocketException` distincte de l'outer `HttpRequestException` ; le message de la trace nomme le type et le texte |
| `DownloadTrace_ProvokedSlotContention_ShowsTheWaitForTheSlot` | un autre serveur tient le slot de `127.0.0.1` pendant 300 ms | l'attente du slot est rapportée, son hôte nommé, et la requête observée n'est lue par le serveur **qu'après** la fin de l'attente |
| `DownloadTrace_ProvokedPoolSaturation_IsReadAtTheEndOfTheAttempt` | le serveur, **après avoir lu** la requête, enfile des bloqueurs sur le pool | la lecture de « pending » à la fin de la tentative est au moins 8 ; une trace qui recopierait sa lecture de début en échouerait |

Les contrôles ne s'échauffent pas : chacun tourne contre **son propre** serveur, et l'ordre
d'exécution à l'intérieur d'une classe n'est pas garanti.

### 4 bis. La taille de la provocation du pool

La première version enfilait `maxWorkerThreads + 8` bloqueurs — **32 775** sur cette machine.
Mesuré dans le contrôle lui-même : la tentative durait **979 ms** et la lecture de « pending »
valait 32 762. Un pool ne possède pas 32 767 threads : il en a 6 ici, 16 au minimum qu'il crée
à la demande. Les 32 767 premiers bloqueurs n'étaient que du poids — et le poids se paie : la
continuation du client attendait que le runtime injecte un thread.

La version livrée enfile **un bloqueur par thread que le pool possède, plus 32**
(`ThreadPool.ThreadCount` au moment de l'appel, ou son minimum de 16 si le pool en a moins) :
**48 bloqueurs** sur cette machine. Mesuré, gate fermé :

| Mesure | Valeur |
|---|---|
| bloqueurs enfilés | 48 (16 threads + 32) |
| durée de l'enfilement | 0,2 ms |
| durée de la tentative | **3,2 ms** (contre 979 ms) |
| `PoolPendingAtStart` | 0 |
| `PoolPendingAtEnd` | **34** (plancher asserté : 8) |
| threads du pool | 6 au début, 17 à la fin (le runtime en a injecté 11) |

Le plancher (8) est un quart de la marge (32) : il ne peut casser que si le pool démarre 24 des
32 bloqueurs supplémentaires avant la lecture — impossible, le pool n'a que 16 threads et le
gate est fermé.

## 5. La preuve que l'instrument voit ce qu'il nomme

Un contrôle ne prouve que s'il peut **tuer**. Sept mutants ont été plantés un par un, chacun
le mensonge exact que l'instrument pourrait porter ; chaque mutant est une substitution
octet-exacte, vérifiée unique avant l'écriture.

Le harnais est **versionné** : [`tools/2499-p24-108-mutant-battery.py`](../../tools/2499-p24-108-mutant-battery.py),
avec son contrat [`tools/test_2499-p24-108-mutant-battery.py`](../../tools/test_2499-p24-108-mutant-battery.py)
(32 cas, std-lib, hors ligne, **sans .NET**). Même motif que #2173 W2-44 : un compte annoncé
dans une fiche sans l'outil qui le recalcule n'est vérifiable par personne.

Le **contrat** du harnais (32 cas) est jouable partout et **câblé dans le workflow Python**
depuis le 2026-12-10 ; la **campagne** elle-même exige le SDK
.NET 9 et n'est donc pas branchée dans le workflow Python (voir §8).

**Le dépôt n'est jamais touché.** Les deux projets sont copiés dans un temporaire hors de
tout dépôt git (`tempfile.mkdtemp`, refus explicite si un `.git` apparaît parmi les ancêtres
du miroir) ; le TRX est la seule source du verdict, la sortie console étant en français sur
ce poste et en anglais ailleurs.

| Mutant | Le mensonge | Contrôle nommé | Contrôles rouges | Tests préexistants rouges | Verdict |
|---|---|---|---|---|---|
| M1 | la tentative qui s'achève sur un code de statut ne laisse aucune trace | C1 | C1, C3, C4 | aucun | tué |
| M2 | l'attente du sémaphore est déclarée nulle | C3 | C3 | aucun | tué |
| M3 | l'exception interne attrapée n'est pas remise à l'observateur | C2 | C2 | aucun | tué |
| M4 | la lecture du pool à la FIN est une copie de la lecture du DÉBUT | C4 | C4 | aucun | tué |
| M5 | la tentative est enregistrée avec son instant de début pour fin | C1 | C1 | aucun | tué |
| M6 | l'instant d'acquittement côté serveur n'est pas enregistré | C1 | C1 | aucun | tué |
| M7 | la pire tentative est la première, pas la plus longue | C1 | C1 | aucun | tué |

Les six tests préexistants sont **verts sur les sept mutants** : les callbacks ne rapportent
rien d'autre que des faits, ils ne peuvent pas changer le comportement du téléchargeur.

### 5 bis. Trois défauts du harnais, tous mesurés, tous corrigés

La première forme de la batterie mutait l'**arbre de travail** puis restituait. Elle a
produit trois défauts, tous visibles seulement parce qu'un mutant se jouait contre le
mutant précédent :

| Défaut | Symptôme | Cause | Correction |
|---|---|---|---|
| le mutant N jouait contre la DLL du mutant N-1 | M4 « tué » par C2, c'est-à-dire par la signature de M3 | la restauration copiait les octets mais **gardait l'horodatage** de la sauvegarde : MSBuild voyait la DLL à jour | l'horodatage est forcé à l'instant de la restauration ; le harnais vérifie ensuite que la DLL **qui porte** le mutant est plus récente que la source mutée |
| la sauvegarde « saine » était déjà mutée | le témoin partait muté | le run interrompu avait laissé M1 dans le fichier, et le run suivant l'a pris comme référence | le **témoin** joue la copie non mutée avant tout mutant ; chaque mutation est précédée de la vérification de l'empreinte du fichier sain ; les empreintes sont imprimées avant tout jeu |
| un mutant restait dans l'arbre de travail | l'arbre de travail divergé après une assertion levée au milieu de la boucle | la restauration était en fin de boucle, pas dans un `finally` | la restauration est **inconditionnelle** (un `finally`) — et, dans le miroir, il n'y a plus rien à restaurer : l'original n'est jamais écrit |

Le passage au miroir hors dépôt **supprime la classe entière de ces défauts** : l'original
est lu, jamais écrit, et il n'y a rien à restituer.

### 5 ter. Ce que le harnais refuse

Une campagne qui classe sur une lecture absente annonce un compte qu'elle n'a pas mesuré.
Le harnais refuse (code 2) — et ne classe aucun mutant — quand :

- le **périmètre** du TRX n'est pas celui que la batterie connaît (un test inconnu, un
  test attendu absent) ;
- une **ancre** n'apparaît pas exactement une fois dans le fichier sain ;
- le **témoin** (copie non mutée) est rouge ;
- le **banc** ne rend pas de TRX.

Un **build de mutant en échec** n'est pas une mise à mort : c'est le compilateur qui a
tué, pas le contrôle. Il est classé « build en échec » et la campagne rend 1.

### 5 quater. Un quatrième défaut du harnais, mesuré par la contre-revue (2026-12-10)

La contre-revue po-2023 sur la PR #2573 a rejoué la campagne et a trouvé un refus :
`REFUS — M4 : l'ancre apparaît 0 fois dans le fichier sain`. Le compte était **le bon
compte, sur les mauvais octets**.

**Cause mesurée.** Le harnais compare l'ancre aux octets du **miroir**, et le miroir est
copié depuis l'**arbre de travail** — pas depuis les octets commités. `verifier_ancres`
faisait un `bytes.count` brut. Or :

| Fichier joué | Blob commité | Fin de ligne de l'ancre | Ancre |
|---|---|---|---|
| `UtilityExtensions.cs` | CRLF (397 CRLF / 0 LF) | mono-ligne | M1, M2, M3, M5 |
| `DownloadTrace.cs` | **LF** (0 CRLF / 264 LF) | **multi-ligne** | **M4**, M7 |
| `TransportHardeningTests.cs` | LF | mono-ligne | M6 |

M4 est la **seule** ancre multi-lignes de la campagne, et la seule qui traverse une fin de
ligne. Les six autres sont insensibles à la convention : c'est pourquoi **seule M4** a
rompu, et pourquoi le défaut était invisible sur le poste de l'auteur.

Le blob commité de `DownloadTrace.cs` est en LF ; `git check-attr text eol` ne renvoie
`unspecified` pour aucun des trois fichiers (aucune règle `.gitattributes`). Sur un poste
en `core.autocrlf=true` — **le défaut du cluster** — le checkout matérialise ce blob en
**CRLF**, et l'ancre M4, écrite en LF, ne se trouvait alors plus dans le fichier : le
`bytes.count` rendait 0 et la campagne refusait **avant tout build**, pour une raison
étrangère au code sous test.

**Preuve inverse, jouée sur les deux conventions** (mesurée, le 2026-12-10) :

| Compte | LF | CRLF |
|---|---:|---:|
| ancien — `bytes.count` brut | 1 | **0** ← le refus de la contre-revue |
| nouveau — `regions_ancre` (normalisation LF) | 1 | 1 |

**Le correctif.** Le compte d'une ancre se fait désormais sur une version **normalisée**
(CRLF et CR nus ramenés à LF), et la mutation remplace la **région octet-exacte** de
l'origine — le mutant y prend les fins de ligne de la région remplacée, donc le fichier
muté reste dans la convention du dépôt. Compter seul n'aurait suffi à rien : l'ancre
passerait le compte, la substitution brute ne trouverait rien.

**Une seconde garde, de la même famille.** Le miroir étant copié depuis l'arbre de travail,
la campagne **refuse** maintenant (exit 2) si l'arbre de travail diffère de l'état commité
sur l'un des trois fichiers joués : sans elle, elle jouerait des octets qui ne sont pas
ceux qui seront mergés. L'écart est mesuré par `git status --porcelain` sur ces trois
chemins ; si git est absent ou échoue, la campagne **le dit** et continue — un instrument
incapable de mesurer n'invente pas de refus.

Le contrat est passé de **23 à 32 cas** : sept cas d'insensibilité aux fins de ligne
(compte, duplicata, absence, région désignée, héritage des fins de ligne, mutant posé
dans un fichier CRLF) et deux cas d'écart arbre de travail / état commité.

## 6. Aucune assertion affaiblie, aucun échauffement

Comparaison mécanique, `origin/master` contre la branche, test par test : les lignes
d'assertion des six tests préexistants sont **identiques** — seul le texte du message d'échec
gagne la trace (`Report(server, elapsed, trace)`), et `AssertNoAttemptLeftUnanswered` gagne un
paramètre optionnel qui n'ajoute aucune assertion.

| Test | assertions (master → branche) | appels de téléchargement |
|---|---:|---:|
| `RetriesDroppedConnection_…` | 3 → 3 | 1 → 1 |
| `ReturnsNull_WhenEveryConnectionDrops` | 4 → 4 | 1 → 1 |
| `RetriesTransient503_AndSucceeds` | 4 → 4 | 1 → 1 |
| `ReturnsNull_WhenTransientFailurePersistsAfterAllRetries` | 3 → 3 | 1 → 1 |
| `DoesNotRetry_Permanent404` | 3 → 3 | 1 → 1 |
| `GetCardSetDocument_FailedDownload_…` | 2 → 2 | 1 → 1 |

Aucun appel d'échauffement : les compteurs d'appels sont **identiques** au master. La boucle
des 30 itérations existe déjà dans le master ; elle n'est ni ajoutée ni accélérée ici.

## 7. Les trois points de forme de #2568

| Point | Traitement |
|---|---|
| §2, phrase l. 45-47 de la fiche P24-106 — « la fenêtre résiduelle est couverte par les assertions sur le payload et sur le nombre de requêtes » | **inexacte sur un site** : dans `ReturnsNull_WhenTransientFailurePersistsAfterAllRetries`, un payload nul et trois requêtes sont les valeurs **attendues** — une écriture qui échoue après engagement y passe. La phrase du code du banc dit désormais « couverte partout **sauf là** » ; la fiche figée du 2026-12-08 reçoit un **erratum daté** du 2026-12-09 sous la phrase (mesure figée : jamais mutée). |
| §2, l. 49 — « in milliseconds — measured below », une mesure non assertée | corrigé dans le code (le message d'échec porte la mesure, l'assertion ne porte pas de durée) |
| index `docs/quality/README.md`, l. 153 — une rangée de **2 524 caractères** en anglais, ses voisines en font 263 et 308 | rangée **réécrite en français**, 364 caractères |

## 8. Ce qui n'est pas démontré ici

- **Le pouvoir de tuer de M4 dépend du runner** : une trace qui recopie sa lecture de début en
  sa lecture de fin n'est démasquée que si moins de 8 éléments de travail tiers pendaient à
  l'instant de départ. Sur un instrument correct, le contrôle ne peut pas rougir ; son pouvoir
  de tuer, lui, dépend de la charge du runner. C'est le seul des quatre contrôles dans ce cas.
- **La saturation du pool est une lecture d'instantané** (`ThreadPool.ThreadCount`,
  `ThreadPool.PendingWorkItemCount`), pas une mesure de débit : rien ici ne dit combien de
  temps le pool met à servir un élément.
- **La cause des appels lents du 2026-12-04 n'est pas établie** : la trace donne désormais les
  heures ; elle n'explique pas encore les 32 s du run `47996378089` (P24-106 § 1).
- La suite de tests locale tourne sur **Windows / .NET 9** ; les deux jambes CI
  (`build (Debug)`, `build (Release)`) rejouent la classe sur `windows-latest`, mais **la
  campagne de mutants n'est pas rejouée en CI** — elle demande un SDK .NET et ~2 min 40 s,
  et son coût n'a pas sa place dans le workflow Python (qui n'exécute que du std-lib sans
  artefact). Elle est **versionnée** et rejouable par la contre-revue :
  `python -I tools/2499-p24-108-mutant-battery.py`. Son **contrat** (32 cas, std-lib,
  hors ligne, aucun .NET) est, lui, **câblé dans le workflow Python** depuis le 2026-12-10
  (job « Mutant campaign contract (#2499, P24-108) ») : le défaut de la §5 quater était
  justement invisible parce que rien ne rejouait ce harnais automatiquement.
- Le harnais fait confiance à `dotnet` et à la présence du SDK .NET 9 : sur une machine
  sans SDK, la campagne **refuse** (le témoin ne rend pas de TRX) au lieu d'annoncer un
  compte.
- Les mutants M1 et M7 font rougir **d'autres** contrôles que le leur (C3 et C4 pour M1) :
  c'est attendu — la trace est une chaîne, une de ses maillons manquants fait rougir
  plusieurs contrôles. Le verdict ne retient que le contrôle **nommé**, les autres sont
  rapportés.
- **Le verdict de la campagne repose sur le NOM du test dans le TRX.** Un contrôle renommé
  entre le commit et la campagne ne serait plus reconnu : le harnais le refuse alors (le
  périmètre du TRX ne correspond plus à celui qu'il connaît), jamais il ne classera un
  mutant sous un nom inconnu. Le renommage du banc et celui de la campagne sont donc un
  même geste.
- **Le harnais ne vérifie pas que l'observateur ne modifie pas le téléchargement** — il
  vérifie que les six tests préexistants restent verts sur chaque mutant. C'est une preuve
  **par le comportement observable**, pas par la lecture du code : la garantie forte (les
  callbacks ne font que rapporter) tient au fait qu'ils ne sont appelés que sur des
  chemins de rapport.
- La **saturation du pool** est provoquée sur cette machine (6 threads, 16 au minimum
  Créé) ; sur une machine dont le pool aurait beaucoup plus de threads, la marge (32) ne
  suffirait pas à la provocation. Le contrôle resterait vert (plancher 8), mais sa
  provocation deviendrait inopérante : c'est le seul des quatre contrôles dépendant de la
  machine.

## 9. Mesures

| Mesure | Valeur | Nature | Comment la re-mesurer |
|---|---|---|---|
| classe `TransportHardeningTests` | **10/10** verte | mesuré | `dotnet test Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj --filter "FullyQualifiedName~TransportHardeningTests"` |
| suite complète | **4 916 réussis, 6 ignorés, 0 échec**, 1 m 40 s | mesuré | `dotnet test Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj` |
| compilation | 0 avertissement, 0 erreur | mesuré | `dotnet build Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj` |
| campagne de mutants | **7 mutants, 7 tués** par le contrôle nommé, 156 s | mesuré | `python -I tools/2499-p24-108-mutant-battery.py` |
| contrat de la campagne | **23 tests** verts (1 s) | mesuré | `python -I tools/test_2499-p24-108-mutant-battery.py` |
| contrat de la campagne (après le correctif EOL du 2026-12-10) | **32 tests** verts (1 s) | mesuré | `python -I tools/test_2499-p24-108-mutant-battery.py` |
| campagne rejouée après le correctif EOL | **7 mutants, 7 tués**, témoin 10/10, 163 s, exit 0 | mesuré | `python -I tools/2499-p24-108-mutant-battery.py` |
| compte de l'ancre M4 selon la convention | LF : 1 · CRLF : 1 (l'ancien compte brut : LF 1, **CRLF 0**) | mesuré | `python -I` — `regions_ancre` contre `bytes.count` sur `DownloadTrace.cs` |
| contrat du workflow (job CI inséré) | 11 tests OK | mesuré | `python -I tools/test_458-p24-97-insert.py` |
| contrat d'index des fiches | 10 tests OK | mesuré | `python -I tools/test_docs-index-contract.py` |
| indentation des cinq fichiers C# de la branche | 0 anomalie (le master en a 0 aussi) | mesuré | `python -I` sur les fichiers de la branche et `origin/master:` |

## 10. Suites

Le grain suivant est **P24-109** (ordre d'ai-01 du 2026-12-09). La contre-revue demandée est
**po-2023**, sur le commit de tête : une poussée ultérieure annule la contre-revue.
