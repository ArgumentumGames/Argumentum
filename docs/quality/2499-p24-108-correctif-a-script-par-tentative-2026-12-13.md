# P24-108 — le banc joue le script par numéro de tentative (correctif (a) de #2499)

**Date :** 2026-12-13 · **Lane :** po-2024 · **Grain :** correctif (a) de #2499 (pool #458, file po-2024, rattaché à P24-108)
**Arbitrage :** ai-01, 12/12 20:35Z ([c.7659293555](https://github.com/ArgumentumGames/Argumentum/issues/2499#issuecomment-7659293555)) — le
correctif **(a)**, en trois conditions ; le (b) (« pas de socket réelle / couture internal ») est écarté.

**Ce que ce grain est :** un **correctif du banc de test**, pas du code de production. `UtilityExtensions.cs` n'est pas dans le
diff. Il fait suite à l'instrument P24-119 (la sonde), dont il lit les relevés : ce que la sonde a montré de l'occurrence du
12/12 18:21Z — aucune connexion pour la tentative 1 — est la situation que le banc cesse de transformer en rouge.

---

## 1. De quoi le correctif est sorti

Quatre occurrences sur CI ont une seule et même forme : 2026-12-08 05:42Z et 17:56Z, 2026-12-12 16:05Z et 18:21Z. Le runner
cale ; une tentative arrive au banc en retard ou jamais ; le script, joué dans **l'ordre où le banc lit les requêtes**, se
décale d'une entrée ; la tentative qui devait être servie est coupée. Le témoin est rouge pour une raison qui n'est pas celle
qu'il teste : la reprise du client a fonctionné, c'est le banc qui a servi la mauvaise entrée.

Deux sièges, lus par la sonde : à 16:05Z, une connexion acceptée et une requête jamais lue ; à 18:21Z
([run 49009034308](https://github.com/ArgumentumGames/Argumentum/actions/runs/49009034308)), aucune connexion pour la
tentative 1. Dans les deux, le script par ordre de lecture ne sert plus la bonne entrée à la tentative qui arrive.

## 2. Ce que le banc joue désormais

- **Le script est indexé sur le numéro de tentative.** `FlakyServer.ReplayPerAttempt(Drop(), Drop(), Answer(200, …))` : l'entrée
  *n* pour la tentative *n*. Le client de production annonce chaque tentative **avant** de se connecter
  (`IDownloadObserver.OnAttemptStarted`) ; `AnnouncingObserver` transmet l'annonce au banc. Une tentative qui n'arrive pas
  **ne consomme rien**.
- **Une connexion est estampillée à son acceptation**, pas à la lecture de sa requête — et le banc la compte *après* l'avoir
  estampillée. Une requête lue en retard est jouée sur l'entrée de la tentative **de sa connexion**.
- **Un grand-livre par appel** (`CallLedger`) : les tentatives annoncées par le client, celles que le banc a lues (dans l'ordre
  de lecture), celles qui sont **absentes** — annoncées, et dont le banc n'a lu aucune requête pendant qu'elles étaient en vol.
- **Une absence est nommée** : `iteration 7, attempt #1 absent from the bench — announced by the client, of which the bench
  read no request while it was in flight (…)`, avec la trace de l'appel et le relevé de la sonde **de cet appel**.
- **Un plafond** : au plus `AbsentAttemptCeiling = 1` tentative absente par exécution du test. Une absence est un
  ralentissement du runner ; deux ne le sont plus. Au-delà, le témoin est rouge.
- **Chaque appel est jugé** (`JudgeCall`) sur ce que le **client** a annoncé : trois tentatives annoncées, une charge utile sur
  la dernière, tentatives lues = tentatives annoncées moins les absentes. Les verdicts sont collectés et assertés **après** la
  boucle, pour qu'un défaut de la première itération n'empêche pas les suivantes d'être jouées.
- **Réconciliation** : `RequestCount` (compteur brut du banc) `=` requêtes comptées au grand-livre `+ LateReads +
  UnscriptedReads`.

**Fichiers :** `Generation/Converters/Argumentum.AssetConverter.Tests/Utility/TransportHardeningTests.cs` (le corps du témoin
extrait dans `RunDroppedConnectionWitness`, `JudgeCall`, `AbsentAttemptsBeyondCeiling`, `AnnouncingObserver`, `CallLedger`,
`FlakyServer.ReplayPerAttempt` / `AttemptAnnounced` / `HoldUnread`), `…/Utility/AttemptProbe.cs` et `…/Utility/DownloadTrace.cs`
(suivent : `AttemptProbe.Stop()` ne prend plus de numéro de tentative — remarque de forme de po-2023 sur #2597).

## 3. Les contrôles provoqués

Les contrôles C1 à C10 et le garde de la patience du banc (P24-105 à P24-119) sont inchangés et restent verts. Quatre
contrôles nouveaux :

| Contrôle | Provocation | Ce qui est exigé |
|---|---|---|
| **C11** `FlakyServer_ScriptedByAttempt_NamesAnAttemptTheBenchNeverRead` | le banc accepte la connexion de la tentative 1, la retient **3 s sans lire un octet**, puis la ferme — le siège de 16:05Z | une absence, un nom : « the provoked call, attempt #1 absent from the bench », portant « call #1 attempt #1 at +2 s » (le relevé de la sonde de **cette** tentative) ; l'appel est jugé conforme ; annoncé `[1, 2, 3]`, lu `[2, 3]` : le script n'a pas bougé ; 3 connexions, 2 requêtes, 1 réponse |
| **C12** `AbsentAttemptCeiling_ToleratesOneAbsence_AndNamesTheSecondAsBeyondIt` | deux appels, une absence provoquée sur chacun | une absence : la phrase du plafond est `null` ; deux : elle existe et **nomme les deux**. Les figures sont des littéraux — un contrôle qui lirait la constante suivrait un changement de la constante |
| **C13** `DroppedConnectionWitness_RefusesASecondAttemptAbsentInTheSameRun` | **le corps du témoin** (3 appels), une absence provoquée par appel | le corps **lève** « at most 1 attempt(s) absent from the bench per run » et nomme les trois itérations ; `PlayedAbsent == 3` |
| **C14** `FlakyServer_BooksARequestToTheAttemptItsConnectionWasAcceptedFor` | deux connexions nues ouvertes sous les tentatives 1 puis 2 ; **la requête de la connexion 1 est écrite pendant que la tentative 2 est en vol** | la connexion 1 reçoit `first`, la connexion 2 `second` ; lu `[1, 2]` ; `LateReads == 0`, `UnscriptedReads == 0` |
| **C15** `ProbeReading_SeesOnlyTheBenchSeat_OnTheSlowRunnerReadings` | les deux relevés de l'occurrence du 2026-12-13 22:37Z, en **littéraux** : +2 s sans connexion, +5 s deux lignes TCP et une acceptation | chaque relevé est fidèle — celui de +2 s ne voit rien et ne contredit rien ; une tentative en vol pas encore acceptée l'est aussi (2 lignes `Established`, 0 acceptée ; 1 ligne `SynSent`) ; une table illisible (−1) ne change rien ; **refusé** : une tentative antérieure à celle en vol, que le banc n'a jamais acceptée (voir §8) |

C12 et C13 ne disent pas la même chose. C12 lit la phrase du plafond **par la fonction**, sur une liste qu'il construit
lui-même ; C13 fait lire le plafond **par le témoin**. Un témoin qui cesserait d'appeler le plafond resterait vert sous C12, et
laisserait passer vert un défaut qui retient **la première tentative hors du réseau à chaque appel**.

## 4. Le mutant que l'arbitrage exige

ai-01 demande un mutant « la première tentative n'est jamais émise », **tué par le plafond**. C'est **M14** : sur lui, le témoin
des 30 itérations est rouge par `AbsentAttemptsBeyondCeiling(…)`, qui rend la phrase du plafond au lieu de `null` (message du
journal : 60 requêtes sur 60 connexions pour 30 itérations). Neuf contrôles et quatre tests préexistants sont rouges sur lui.

Les mutants de la logique de reprise restent tués : M15 (`>=` devient `>` sur la branche des exceptions — `IndexOutOfRange` sur
la dernière tentative du témoin de l'abandon, et C2 rouge) et M16 (une reprise de moins — C11, C12, C13 et deux tests
préexistants rouges).

## 5. Mesuré

| Mesure | Commande | Résultat |
|---|---|---|
| Build Debug et Release | `dotnet build …Tests.csproj -v q --nologo` (puis `-c Release`) | **0 avertissement, 0 erreur** sur les deux |
| Classe en Debug | `dotnet test … --no-build --filter "FullyQualifiedName~TransportHardeningTests"` | **20 tests, 0 échec** (6 préexistants + C1 à C14), 35 s |
| Classe en Release | idem, `-c Release` | **20 tests, 0 échec**, 34 s |
| Suites complètes | `dotnet test` des deux configurations | **4 940 réussies, 0 échec, 6 ignorées** en Debug (2 m 3 s) et en Release (2 m 15 s) |
| Contrat de la batterie | `python -I tools/test_2499-p24-108-mutant-battery.py` | **65 cas, OK** (35 sur `master` : +22 au commit `067ae16c`, +8 au commit `84007cd6`) |
| Falsification du contrat | 19 mutations du contrat, une par cas censé le voir | **19 tuées** |
| Campagne 1 — `067ae16c` | `python -I tools/2499-p24-108-mutant-battery.py` | témoin **20 tests, 0 rouge** ; **22 mutants joués, 22 tués** ; 1 140 s |
| Campagne 2 — `84007cd6` (les octets de la PR) | idem | témoin **20 tests, 0 rouge** ; **22 mutants joués, 22 tués** ; 1 136 s ; « miroir retiré », le dossier est absent après (mesuré) |

Les deux campagnes jouent la même classe (empreinte `d6797f26…` du fichier de test dans les deux en-têtes) et rendent **les 22 mêmes
lignes de verdict** : `diff` vide entre les deux journaux, marques de M14 et M16 vues deux fois.

Les 22 mutants (campagnes 1 et 2, verdicts identiques ; « marque » = la marque exigée dans le message du test nommé, `vue` quand
elle y est) :

| Mutant | Famille | Le mensonge | Test nommé | Contrôles rouges | Marque |
|---|---|---|---|---|---|
| M1 | instrument | la tentative qui s'achève sur un code de statut ne laisse aucune trace | C1 | C1, C3, C4 | — |
| M2 | instrument | l'attente du sémaphore est déclarée nulle | C3 | C3 | — |
| M3 | instrument | l'exception interne attrapée n'est pas remise à l'observateur | C2 | C2 | — |
| M4 | instrument | la lecture du pool à la FIN est une copie de la lecture du DÉBUT | C4 | C4 | — |
| M5 | instrument | la tentative est enregistrée avec son instant de début pour fin | C1 | C1 | — |
| M6 | instrument | l'instant d'acquittement côté serveur n'est pas enregistré | C1 | C1 | — |
| M7 | instrument | la pire tentative est la première, pas la plus longue | C1 | C1 | — |
| M8 | instrument | le banc renonce à une connexion avant le budget du client | C5 | C5, C7 | — |
| M9 | instrument | une connexion fermée sans requête ne laisse aucune trace | C6 | C6 | — |
| M10 | instrument | le banc renonce à une connexion avant le budget du client (7 s) | C7 | C7 | — |
| M11 | instrument | la sonde ne regarde aucune connexion | C9 | C9 | — |
| M13 | instrument | une connexion qui se ferme compte comme une connexion vivante | C10 | C10 | — |
| M14 | logique | la première tentative n'est jamais émise | témoin des 30 itérations | C1, C2, C3, C4, C8, C10, C11, C12, C13 + 4 tests préexistants | vue |
| M15 | logique | la branche des exceptions renonce un essai trop tard (`>=` devient `>`) | témoin de l'abandon | C2 + le témoin de l'abandon | — |
| M16 | logique | le client a une reprise de moins | témoin des 30 itérations | C11, C12, C13 + 2 tests préexistants | vue |
| M17 | grand-livre | le plafond des tentatives absentes est repoussé d'une | C12 | C12, C13 | — |
| M18 | grand-livre | le banc déclare absentes les tentatives qu'il a lues | C11 | C11, C12, C13 + le témoin des 30 itérations | — |
| M19 | grand-livre | le script est de nouveau joué dans l'ordre des lectures | C11 | C11, C12, C13 | — |
| M20 | grand-livre | aucune tentative n'est annoncée au banc | C11 | C11, C12, C13 + le témoin des 30 itérations | — |
| M21 | grand-livre | une tentative absente du banc n'est pas nommée | C11 | C11, C12, C13 | — |
| M22 | grand-livre | le témoin n'applique plus le plafond | C13 | C13 (« no exception was thrown ») | — |
| M23 | grand-livre | une connexion est estempillée à la lecture de sa requête, pas à son acceptation | C14 | C14 (« booked to attempts [2] ») | — |

M12 est retiré depuis P24-119 : équivalent sur la plateforme (la table TCP de Windows n'expose aucune ligne `Listen`).

**Aucune absence tolérée dans le témoin.** Le TRX du témoin de la campagne 1 (lu avec `xml.etree`, par `testName`, en comptant
les lignes de `StdOut` qui contiennent « absent from the bench ») : 20 tests exécutés, 20 réussis ; **3** lignes, toutes dans la
sortie de C13, qui en provoque trois ; le témoin des 30 itérations n'en a aucune — ni aucun autre test. Le TRX de la campagne 2
a été retiré avec son miroir (c'est le comportement voulu d'une campagne verte) : ce compte se lit donc sur celui de la campagne 1.

**Un défaut trouvé en mesurant, et corrigé (commit `84007cd6`).** Le miroir de campagne n'était jamais retiré. Mesuré dans le
répertoire temporaire du poste : 123 dossiers `p24-108-batterie-*` (91 vides, 23 copiés, 9 bâtis — ~843 Mo bâti, ~71 Mo copié),
et chaque lancement du contrat en laissait deux. Désormais la campagne retire son miroir quand elle est verte ou quand elle
s'arrête avant toute construction, le garde quand elle échoue après un build (ses sorties de build et ses TRX sont le
diagnostic) et sur `--garder-miroir`, et **dit** un retrait impossible ; le contrat naît tout entier sous un dossier
temporaire par exécution. Huit cas au contrat, falsifiés (six mutations nouvelles, toutes tuées). Après le correctif : la
campagne 2 retire son miroir (dossier absent, mesuré), le contrat n'en laisse aucun, et le compte de `p24-108-*` du répertoire
temporaire reste à 126 avant et après.

## 6. Ce que ce grain ne fait pas

- **Le code de production n'est pas touché.** `UtilityExtensions.cs` n'est pas dans le diff ; son empreinte au commit est celle
  de `origin/master`.
- **La lenteur du runner n'est pas expliquée, et l'occurrence n'est pas reproduite.** Le correctif retire le rouge ; il ne dit
  pas pourquoi le runner cale. Un seul siège est provoqué (la connexion acceptée et non lue) ; « aucune connexion » ne se
  provoque pas depuis un test unitaire.
- **Une absence reste tolérée.** Au plus une par exécution, quel que soit son rang : elle est nommée dans la sortie du test,
  pas rouge. C'est l'arbitrage ; le plafond, lui, est rouge.
- **`LateReads` et `UnscriptedReads` sont informatifs dans le témoin** : réconciliés avec le compteur brut, nommés dans le
  message, pas assertés à zéro (ils le sont dans C14 seul).
- **Le (b) n'est pas fait** : pas de socket réelle, pas de couture `internal`.
- **La campagne ne tourne pas sur CI** : CI joue le contrat (std-lib, hors .NET) ; les mutants sont joués sur un poste, en
  Debug.

## 7. Suite

1. **Contre-revue** : po-2023, comme convenu pour les PR de po-2024 ; ai-01 si po-2023 n'a rien posté.
2. **Sur CI** : si une occurrence revient, le message nomme la tentative absente et le relevé de la sonde de son appel — c'est
   ce relevé qui décide de la suite. **Elle est revenue le 2026-12-13 à 22:37Z** (voir §8) : le relevé était fidèle, la ligne
   de C11 sur-promettait.

## 8. Occurrence du 2026-12-13 22:37Z — la ligne C11 sur-promettait (suite du 2026-12-14)

**Le fait.** La tête `a835e152` de #2591 (PR de po-2023, un seul fichier Python, aucun rapport avec ce banc) a rougi
`build (Release)` : [run 49173020519](https://github.com/ArgumentumGames/Argumentum/actions/runs/49173020519), job 151267990736,
13/12 22:32:15Z → 22:37:39Z ; 4 946 tests, 4 939 réussis, **1 échec** : `FlakyServer_ScriptedByAttempt_NamesAnAttemptTheBenchNeverRead`
à la ligne 1142. Étendue mesurée le 14/12 06:39Z sur les 80 derniers runs : **11 exécutions Build depuis la fusion de #2598
(`7454b046`), 10 vertes, 1 rouge** — l'intermittence est réelle, pas une régression de la branche.

**Ce que la sonde a lu sur ce runner** (journal, message d'échec, copié tel quel) :

| Relevé | Connexions sur le port 57820 | Acceptées par le banc | Pool |
|---|---|---|---|
| `call #1 attempt #1 at +2 s (2009 ms)` | **0** — « no connection to port 57820 in the TCP table » | **0** | 20 threads, 3 work items en attente |
| `call #1 attempt #1 at +5 s (5010 ms)` | **2** — `57820->57821` et `57821->57820`, `Established` | **1** | 18 threads, 0 en attente |

Les deux relevés sont **fidèles** : la tentative 1 était en vol aux deux instants, mais à +2 s le client n'avait pas encore joint
le banc (pool saturé), et à +5 s la connexion existait — **deux lignes TCP pour une seule acceptation**, ses deux extrémités.
La ligne 1142 exigeait `r.Attempt == 1 && r.BenchAccepted == 1` sur **chaque** prélèvement : elle demandait à la machine que le
client eût toujours joint le banc dès +2 s. C'était une non-vacuité déclarée par l'ordonnanceur, pas par construction — le
siège, lui, est déjà déclaré par construction dans C11 (`server.ConnectionCount.Should().Be(3)`).

**Le correctif.**

- `ProbeReading.SeesOnlyTheBenchSeat` (`AttemptProbe.cs`) : `BenchAccepted >= Attempt - 1`. Une lecture prise pendant la tentative N
  est fidèle quand le banc a déjà accepté les N−1 tentatives précédentes ; celle en vol est acceptée ou pas encore — non connectée,
  poignée de main en vol, ou `Established` en attendant que le fil d'acceptation du banc revienne de `accept()`. Le siège qu'un nom
  d'absence décrit (une connexion acceptée et non lue) n'existe que pour une tentative acceptée.
- **La règle ne lit aucune ligne de la table TCP.** Jusqu'à l'acceptation, la table montre la connexion du client exactement
  comme une autre : une ligne n'attribue rien. Elle lit le compte d'acceptations du banc, qui ne fait que croître (`_connectionCount`
  : un seul `Interlocked.Increment`, aucune remise à zéro — `grep -n _connectionCount` sur `TransportHardeningTests.cs`).
- **Vrai par construction dans C11.** Chaque tentative s'y termine par ce que le banc a fait de la connexion qu'il a acceptée :
  retenue puis fermée pour la tentative 1, coupée après lecture pour la tentative 2. L'acceptation précède la fin de la
  tentative, donc une lecture prise pendant la tentative N trouve au moins N−1 acceptations.
- C11 lit cette règle au lieu de la forme universelle. Rien d'autre n'y change : le nom porte toujours `call #1 attempt #1 at
  +2 s`, et `ConnectionCount == 3` porte l'acceptation par construction.
- **C15** lit la règle sur les deux littéraux du tableau ci-dessus, sur les états d'une tentative en vol pas encore acceptée
  (`Established` sans acceptation, `SynSent` seule), sur une table illisible, sur les deux côtés de la frontière, et sur son
  **refus** — c'est le contrôle qui **échoue sans le correctif**, sans dépendre d'un ordonnanceur.
- **M24**, mutant d'instrument dans la batterie : il rétablit la forme d'avant (`Attempt == 1 && BenchAccepted == 1` sur chaque
  lecture) et doit être tué par C15, sans qu'aucun test préexistant ne rougisse.

**Première forme, retirée** (poussée le 14/12, têtes `5f9d4144` à `e8fc838b`). `ActiveConnections <= 0 || BenchAccepted >= 1` : une
lecture qui voit une connexion sur le port voit une connexion que le banc a acceptée. Elle acceptait la lecture de +2 s mais
**refusait encore** la lecture « 2 lignes `Established`, 0 acceptée » — le siège que C9 provoque (`holdAccepts`) et que la fiche
P24-119 nomme (ligne 36). Revue de NanoClaw du 14/12 11:50Z sur #2606 (P2) ; relu dans les sources par web2 à 15:09Z : C9 établit
que la sonde voit cet état, aucune mesure ne dit sa fréquence sans provocation. Ma réponse de 11:45Z (corps et commentaire de la
PR) disait « aucune forme ne la ferme sans vider le contrôle : c'est le refus d'une connexion sans acceptation qui tue M24 » —
**faux** : M24 meurt sur la lecture de +2 s, et ce refus ne tuait rien.

**Mesuré sur la règle corrigée** (commit `9a0bb462`, branche `fix/2499-probe-seat-attribution`) :

| Mesure | Commande | Résultat |
|---|---|---|
| Build Debug | `dotnet build …Tests.csproj -v q --nologo` | 0 avertissement, 0 erreur |
| Classe en Debug | `dotnet test … --no-build --filter "FullyQualifiedName~TransportHardeningTests"` | **21 tests, 0 échec** (6 préexistants + C1 à C15), 34 s |
| Classe en Release | idem, `-c Release` | **21 tests, 0 échec**, 34 s |
| Contrat de la batterie | `python -I tools/test_2499-p24-108-mutant-battery.py` | **65 cas, OK** |
| Campagne (témoin + 23 mutants) | `python -I tools/2499-p24-108-mutant-battery.py` | témoin **21 tests, 0 rouge** ; **23 mutants joués, 23 tués** ; **1 085 s** ; miroir retiré (absence mesurée) |
| Variantes de la règle posées à la main (six) | hors dépôt : la ligne de la règle remplacée octet pour octet, build, C15 seul, restauration vérifiée | **6 rouges sur 6** ; fichier rendu identique, octet pour octet |

**M24 est tué par C15 seul**, sans aucun test préexistant rouge : la forme d'avant le correctif rend C15 rouge sur la lecture de
+2 s (`Attempt == 1`, `BenchAccepted = 0`, message de la campagne), et la campagne imprime le message qui le dit — c'est le contrôle
qui échoue **sans** le correctif, reproductible par une commande. Les 22 autres mutants gardent leur verdict : les contrôles C11 à
C14 et les tests préexistants n'ont pas perdu leur pouvoir d'arrêt.

**Les six variantes à la main** — le littéral rouge est **mesuré** (lu dans le journal de chaque passage) ; le test s'arrête au
premier littéral en défaut :

| Variante de la règle | Littéral rouge |
|---|---|
| `true` | « attempt #2 is in flight and the bench accepted nothing » |
| `BenchAccepted >= Attempt` (trop stricte) | la lecture de +2 s, dans le `OnlyContain` |
| `BenchAccepted >= Attempt - 2` (trop lâche) | « attempt #2 is in flight and the bench accepted nothing » |
| `BenchAccepted >= 1` | la lecture de +2 s, dans le `OnlyContain` |
| **première forme** `ActiveConnections <= 0 \|\| BenchAccepted >= 1` | **« the kernel completed the handshake and the bench's accept thread has not returned »** |
| forme d'avant le correctif (= M24) | la lecture de +2 s, dans le `OnlyContain` |

Pour les trois variantes qui rougissent dans le `OnlyContain`, les littéraux nommés ensuite ne sont pas joués : leur pouvoir est
**dérivé** (table de vérité des littéraux de C15 sur chaque variante), pas mesuré un par un.

**Ce qui n'est pas vérifié.** Pourquoi le client de ce runner n'avait pas joint le banc à +2 s (même limite que §6 : la
saturation du pool est lue, pas expliquée). Les littéraux de C15 sont recopiés du message d'échec, pas relus d'un TRX. Le
rapport exact entre les deux lignes TCP et l'acceptation unique est lu dans le journal (2 lignes, 1 acceptée), pas re-mesuré.
La **fréquence**, sans provocation, de l'état « `Established` sans acceptation » : aucune mesure. Les six variantes à la main ne
sont pas dans la batterie (seule M24 l'est) : elles ne rejouent pas à chaque campagne. Une lecture prise à cheval sur deux
tentatives (le releveur préempté entre la fin d'une tentative et la lecture du compteur) n'est pas exercée : la règle n'a pas de
borne supérieure, donc elle ne la refuse pas.

*po-2024*
