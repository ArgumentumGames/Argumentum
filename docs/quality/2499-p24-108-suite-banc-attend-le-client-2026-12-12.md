# P24-108, suite — le banc attend le budget du client : une requête lue en retard ne décale plus le script (#2499)

**Date :** 2026-12-12 · **Lane :** po-2024 · **Grain :** suite de P24-108 (pool #458) — le correctif
que #2499 attendait d'une occurrence instrumentée · **Fichiers :**
`Generation/Converters/Argumentum.AssetConverter.Tests/Utility/TransportHardeningTests.cs`,
`Generation/Converters/Argumentum.AssetConverter.Tests/Utility/DownloadTrace.cs`,
`tools/2499-p24-108-mutant-battery.py` (campagne de mutants),
`tools/test_2499-p24-108-mutant-battery.py` (contrat de la campagne)

## 1. Ce que le grain demande

Le corps de #2499 donne à po-2024 deux pas : « à toute occurrence rouge de
`TransportHardeningTests` en CI, relever le message instrumenté du job (lien, tête, tentative
fautive) dans un commentaire ici, puis proposer le correctif qui fait rougir un témoin la
reproduisant ». La décision d'ai-01 du 08/12 ajoute : « le correctif viendra quand une
occurrence instrumentée aura nommé la cause ».

Le relevé est publié : [#2499, c.7655938397](https://github.com/ArgumentumGames/Argumentum/issues/2499#issuecomment-7655938397).
Cette fiche porte le correctif, son témoin et ses mesures.

## 2. L'occurrence — mesuré (journal du job)

- Run `48994990627`, **tentative 1**, job `build (Release)` `150697945679`, tête `843c473c`
  (PR #2593, dont aucun fichier ne touche ce banc), étape `Test` de 16:04:10Z à 16:06:19Z.
- `GetDocumentPayload_RetriesDroppedConnection_AndSucceedsOnLastAuthorisedAttempt`, rouge en
  **1 min 35 s**, à `TransportHardeningTests.cs:line 155`. Totaux du job : 4 930 tests,
  **4 923 réussis, 1 échec**, 6 ignorés. Même tête, jambe `build (Debug)` verte.
- **Les deux jambes ont tourné en parallèle** (Debug 16:01:54Z → 16:07:45Z, Release
  16:01:51Z → 16:06:19Z), **sur deux runners distincts** — `1000031611` et `1000031612`
  (mesuré le 12/12 à 19:30Z sur `actions/runs/48994990627/attempts/1/jobs`, colonne
  `runner_name`). Relance du job rouge sans push : verte (16:33:13Z → 16:37:48Z) —
  vert après relance ne dit rien de la stabilité.

Message d'assertion, extrait verbatim :

```text
Expected iterations.Where(s => s.Length > 0) to be empty because 30 iterations of
drop, drop, answer-on-the-last-authorised-attempt (89 request(s) on 90 connection(s)
to http://127.0.0.1:61860/, 21277 ms) … but found at least one item
{"iteration 18: expected a payload on the 3rd (last authorised) attempt, got no
exception, payload null, 2 request(s), 3 connection(s) (53 request(s) on 54
connection(s) to http://127.0.0.1:61860/, 6841 ms) …"}
```

**L'itération rouge (18)** — trois tentatives, et l'horloge du serveur pour ce qu'il a lu :

| tentative | fenêtre client (UTC) | durée | exception interne | lu par le serveur |
|---|---|---|---|---|
| 1 | 16:05:27.751 → 16:05:33.439 | **5 688 ms** | `An established connection was aborted by the software in your host machine` | **rien** |
| 2 | 16:05:33.477 → 16:05:33.621 | 144 ms | `…forcibly closed by the remote host` | #52, lue à 16:05:33.550, `dropped` |
| 3 | 16:05:33.665 → 16:05:34.044 | 378 ms | `…forcibly closed by the remote host` | #53, lue à 16:05:34.043, `dropped` |

Attente du sémaphore par hôte : 0 ms. Pool au début de la tentative 1 : 24 fils, 13 éléments
en attente ; à sa fin : 28 fils, 11 en attente. Sur l'horloge du serveur, #51 est servie à
16:05:27.530Z et #52 n'est lue qu'à 16:05:33.550Z.

**L'itération la plus lente (verte, deux itérations plus tôt)** — le serveur répond tout de
suite, le client voit l'échec des secondes plus tard :

| tentative | fenêtre client (UTC) | durée client | serveur |
|---|---|---|---|
| 1 | 16:05:02.654 → 16:05:05.932 | 3 278 ms | #46 lue et fermée à 16:05:02.668 (**+14 ms**) |
| 2 | 16:05:06.853 → 16:05:22.938 | **16 085 ms** | #47 lue et fermée à 16:05:07.004 (**+151 ms**) |
| 3 | 16:05:23.020 → 16:05:23.148 | 128 ms | #48, `answered` |

**Les comptes.** 89 requêtes lues pour 90 connexions acceptées sur tout le test ; 53 pour 54 à
la fin de l'itération 18. Une seule tentative du banc n'a pas été lue, et sa connexion avait
été acceptée.

**Deux faits nouveaux** devant les deux occurrences en CI du 08/12 : ce n'est pas la première
itération, et la connexion manquante a été acceptée (3 connexions pour 2 requêtes ; le 08/12 à
17:56Z, 2 pour 2).

## 3. La lecture, et ce que le témoin en établit

**Lu dans le code.** `FlakyServer.Serve` fixait `socket.ReceiveTimeout = 5000`, valeur
introduite par P24-99 (`1775cdc9`) sans justification écrite (mesuré : `git log -S"ReceiveTimeout
= 5000"` ne rend que ce commit ; aucune fiche de `docs/quality/` ne la mentionne sur `master`).
Une connexion acceptée dont la tête de requête n'arrive pas en 5 s lève une `SocketException`
dans `Receive`, avalée par le `catch` général. La connexion est fermée **sans incrémenter
`RequestCount` et sans consommer d'entrée du script `Replay`**, et sans laisser de ligne dans
l'instrument de P24-108, qui n'enregistre que des requêtes lues.

**Ce que l'occurrence laisse supposer.** 5 688 ms valent 5 000 + 688 (*dérivé*) : le banc a
renoncé à la connexion pendant que le client écrivait encore. Les tentatives 2 et 3 sont alors
tombées sur les deux `Drop`, et la réponse 200 n'a jamais été servie — ce que disent #52 et
#53, toutes deux `dropped`. Le code de production a fait ses trois tentatives.

**Ce que le témoin établit.** Que le banc *pouvait* fermer une connexion avant que la requête
n'arrive, et que la file se décale alors d'un cran : c'est **reproduit**, de façon
déterministe (section 5). Que c'est bien ce qui s'est produit sur le run `48994990627` reste une
**lecture** de ses horodatages : l'instrument d'alors n'enregistrait pas l'événement. C'est
pourquoi le correctif l'enregistre.

## 4. Le correctif

| Élément | Avant | Après |
|---|---|---|
| patience du banc sur une connexion acceptée | 5 s, en dur | `UtilityExtensions.HttpDownloadTimeout` (30 s) + 5 s, propriété `ReceiveTimeout` réglable |
| connexion acceptée puis fermée sans requête | invisible | `ExpiryRecord` (numéro de connexion, instant d'acceptation, instant d'expiration), `ExpiredConnectionCount`, ligne `expired:` du rapport d'échec |
| `Describe()` | « N request(s) on M connection(s) » | même texte, plus « , K connection(s) expired before any request » quand K > 0 |

La patience se lit dans le budget du client plutôt que dans une constante du banc : les deux
ne peuvent plus diverger sans que le témoin rougisse. **Aucune assertion de la classe ne
change** ; aucun appel d'échauffement n'est ajouté devant les 30 itérations.

**Écarté** : consommer une entrée de script à l'expiration. Cela changerait le sens (une
connexion sans requête deviendrait un « drop » du scénario) et ferait échouer
`requests == 3`.

## 5. Le témoin, le contrôle, et les deux mutants

**C5 — `FlakyServer_ReadsARequestThatArrivesLate_AndKeepsTheScriptAligned`.** Un client brut se
connecte, attend 6 s, écrit sa requête ; deux autres requêtes suivent. Le script est
`Drop, Drop, Answer(200)`. Chaque requête n'est écrite qu'après la lecture de la précédente :
l'ordre ne dépend pas de la vitesse de la machine. Attendu avec le correctif : 3 requêtes lues,
1 réponse, et la troisième tentative reçoit `200 OK`.

**C6 — `FlakyServer_RecordsAConnectionThatExpiresBeforeAnyRequest`.** La patience est ramenée à
1 s, un client se connecte et n'écrit rien. Attendu : une expiration enregistrée, portant le
numéro de connexion 1 et une attente d'au moins 1 s.

Mesuré à la main (build Debug puis `--no-build`), puis par la campagne sur l'arbre du commit
`a939e9aa` (section 6) ; entre les deux, seuls des commentaires ont changé :

| mutant | le mensonge | C5 | C6 | verdict |
|---|---|---|---|---|
| M8 | la patience du banc revient à 5 s | **rouge** (16 s, l. 208) | verte | tué par C5 |
| M9 | l'enregistrement d'expiration n'est pas pris | verte | **rouge** (3 s) | tué par C6 |

Message de M8, verbatim (port elidé) : « Expected WaitUntil(() => server.RequestCount >= 1,
TimeSpan.FromSeconds(10)) to be True because a request written 6 s after the connection was
accepted is read like any other (**0 request(s) on 1 connection(s)** to http://127.0.0.1:…/,
**1 connection(s) expired before any request**; written on the wire: True), but found False. »
Le message rouge nomme l'événement que l'occurrence de CI avait demandé plusieurs minutes de
lecture pour identifier. Message de M9 : « Expected server.ExpiredConnectionCount to be 1 … but
found 0 (difference of -1). »

## 6. La campagne de mutants

La campagne de P24-108 **liste la classe par nom** et refuse un test inconnu (code de sortie 2) :
laissé tel quel, ce grain l'aurait fait refuser sur `master`. Elle porte donc les deux tests
(C5, C6) et les deux mutants (M8, M9) ; les six tests préexistants restent six, les dix tests
deviennent douze, les sept mutants neuf. Son contrat, joué en CI, suit : 32 cas.

| mesure | valeur | nature | commande |
|---|---|---|---|
| contrat de la campagne | **32 cas** OK (0,8 s) | mesuré | `python -I tools/test_2499-p24-108-mutant-battery.py` |
| contrat d'index des fiches | 10 tests OK | mesuré | `python -I tools/test_docs-index-contract.py` |
| campagne complète, commit `a939e9aa` | témoin **12 tests, 0 rouge** ; **9 mutants, 9 tués** ; aucun test préexistant rouge ; **301 s** ; exit 0 | mesuré | `python -I tools/2499-p24-108-mutant-battery.py` |

Le commit qui suit `a939e9aa` ne touche que cette fiche, sa ligne d'index et la durée
annotée dans l'en-tête de la campagne — aucun des trois fichiers joués.

| mutant | le mensonge | contrôle nommé | contrôles rouges | préexistants rouges | verdict |
|---|---|---|---|---|---|
| M1 | la tentative qui s'achève sur un code de statut ne laisse aucune trace | C1 | C1, C3, C4 | — | tué |
| M2 | l'attente du sémaphore est déclarée nulle | C3 | C3 | — | tué |
| M3 | l'exception interne attrapée n'est pas remise à l'observateur | C2 | C2 | — | tué |
| M4 | la lecture du pool à la FIN est une copie de la lecture du DÉBUT | C4 | C4 | — | tué |
| M5 | la tentative est enregistrée avec son instant de début pour fin | C1 | C1 | — | tué |
| M6 | l'instant d'acquittement côté serveur n'est pas enregistré | C1 | C1 | — | tué |
| M7 | la pire tentative est la première, pas la plus longue | C1 | C1 | — | tué |
| M8 | le banc renonce à une connexion avant le budget du client | C5 | C5 | — | tué |
| M9 | une connexion fermée sans requête ne laisse aucune trace | C6 | C6 | — | tué |

M8 et M9 sont tués par **leur seul contrôle nommé** : ce sont deux discriminants nets.

## 7. Mesures

Arbre du commit `a939e9aa`, build puis `--no-build`.

| mesure | valeur | nature | commande |
|---|---|---|---|
| suite Debug | **4 918 réussis, 0 échec, 6 ignorés** (4 924), 3 m 41 s | mesuré | `dotnet test …AssetConverter.Tests.csproj -c Debug` |
| suite Release | **4 918 réussis, 0 échec, 6 ignorés** (4 924), 3 m 19 s | mesuré | idem, `-c Release` |
| la classe seule, Release, trois passages de suite | 12/12 trois fois, 18 s · 19 s · 21 s | mesuré | `--filter "FullyQualifiedName~TransportHardeningTests"` |
| les deux jambes **en parallèle** sur ce poste | Debug 4 918 / 0 / 6 (4 m 23 s), Release 4 918 / 0 / 6 (4 m 20 s) | mesuré | deux `dotnet test` lancés simultanément |
| la classe seule pendant que la suite Debug tourne | 12/12 ; le témoin des 30 itérations à **5 s**, C5 à 6 s, C6 à 3 s | mesuré | `--logger "console;verbosity=normal"` |

**Portée du dernier passage.** Le témoin des 30 itérations est resté à 5 s sous charge, comme
sans elle : la condition « client lent » ne s'est **pas produite** sur ce poste. Les passages
sous charge montrent que le correctif ne casse rien ; ils ne **reproduisent pas** l'occurrence.
La reproduction est celle de C5, déterministe.

## 8. Ce que ce correctif ne traite pas

- **La lenteur du client.** Pourquoi le client met 3,3 s, 5,7 s ou 16,1 s à écrire ou à lire
  n'est **pas établi**. Élément relevé sans lien de causalité démontré : 11 à 13 éléments en
  attente dans le pool pendant les fenêtres lentes. **Écarté depuis** : la compétition des
  deux jambes de la CI sur un même poste — elles tournent sur deux runners distincts (§ 2),
  et le motif observé localement le 07/12 à 23:31Z (suite Release rouge pendant que la suite
  Debug tournait sur le même poste) ne lui correspond pas.
- **Le mode « jamais acceptée », mesuré depuis sur la CI de cette PR.** Occurrence du 12/12 à
  18:21Z (run `49009034308`, tentative 1, job `build (Debug)` `150743434161`, première
  exécution de cette PR) : première tentative de l'itération 12 de **30 839 ms**, close par
  le délai de 30 s du client ; **35 requêtes pour 35 connexions** en fin d'itération, 89 pour
  89 en fin de test, aucune expiration — la connexion n'a pas atteint l'écoute du banc.
  Pendant les 30 s, l'hôte de test écrivait (47 à 246 lignes par tranche de 5 s). Relevé,
  lecture et proposition sur #2499 (c.7658562705). Relance du job sans push : verte
  (19:26Z → 19:32Z).
- **Le mode « expiration ».** L'occurrence du 08/12 à 17:56Z (tentative de 46,959 s, délai de
  30 s dépassé, connexion jamais acceptée) reste rouge avec ce correctif : la requête n'arrive
  jamais, la patience du banc n'y peut rien.
- **Une version plus forte**, soumise à l'arbitrage d'ai-01 sur #2499 et non implémentée :
  indexer le script sur le **numéro de tentative** porté par la requête plutôt que sur l'ordre
  des lectures. Le banc deviendrait insensible à la latence du client, au prix d'un changement
  de conception du banc.

## 9. Non vérifié

- Le comportement de la CI après fusion : il se lira sur l'historique des runs. Si l'occurrence
  revient, le message d'échec portera `K connection(s) expired before any request` et la ligne
  `expired:` — ou n les portera pas, ce qui désignera un autre mode.
- Le mode « expiration » (section 8) : non reproduit ici.

## 10. Suites

La contre-revue demandée est **po-2023**, sur le commit de tête : une poussée ultérieure annule
la contre-revue. Le réexamen d'ai-01 est annoncé dans le corps de #2499.
