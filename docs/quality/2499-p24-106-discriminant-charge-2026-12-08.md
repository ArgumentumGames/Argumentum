# P24-106 — le discriminant de durée cède la place à un fait du banc (#2499)

**Date :** 2026-12-08 · **Lane :** po-2024 · **Grain :** P24-106 (pool #458) · **Fichier :**
`Generation/Converters/Argumentum.AssetConverter.Tests/Utility/TransportHardeningTests.cs`

## 1. Symptôme

`AssertNoAttemptExpired(elapsed, server)` exigeait `elapsed < UtilityExtensions.HttpDownloadTimeout`
(30 s). Son intention était juste — repérer une tentative que le serveur **lit et ne répond jamais**,
seul cas où le client attend tout le timeout alors que `RequestCount` reste à 3. Son instrument ne
l'était pas : sur un agent CI chargé, le test du 503 persistant a pris **32,142 s sans qu'aucune
tentative n'expire** (run `47996378089`). La lenteur venait du runner, pas du code de production, et
la garde a transformé un retard d'ordonnancement en test rouge.

Formulé autrement : **une durée est une propriété de la machine ; elle ne peut pas témoigner d'une
propriété du code.**

## 2. Correctif

Le discriminant devient un **fait du banc, côté serveur** : `FlakyServer.AnsweredCount`, le nombre de
requêtes que le serveur s'est engagé à répondre.

- il est incrémenté **avant** l'envoi du premier octet. Le client tient sa réponse dès que les octets
  sont dans son socket ; un compteur incrémenté **après** `Send` peut retarder d'une tranche
  d'ordonnanceur sur ce retour — exactement la classe de course que #2499 avait retirée de ce banc.
  L'ordre inverse rouvrirait un test instable, dans l'autre sens ;
- une requête lue et jamais répondue laisse donc ce compteur **un cran sous** `RequestCount`, quelle
  que soit la charge ;
- fenêtre résiduelle déclarée dans le code : une réponse « engagée » dont l'écriture échoue ensuite.
  Elle est couverte par les assertions sur le payload et sur le nombre de requêtes, que le même
  incident déplace.

`elapsed` reste passé à la garde **pour le message d'échec seulement** ; il n'est plus asserté.
`UtilityExtensions.HttpDownloadTimeout` ne figure plus dans le fichier.

## 3. Les six points d'appel

| Test | Réponse attendue |
|---|---:|
| `RetriesDroppedConnection_…` (30 itérations) | `ExceptionWitnessIterations` (une réponse par itération : la dernière tentative autorisée) |
| `ReturnsNull_WhenEveryConnectionDrops` | 0 (toutes les tentatives sont coupées par construction) |
| `RetriesTransient503_AndSucceeds` | 3 (503, 503, 200) |
| `ReturnsNull_WhenTransientFailurePersistsAfterAllRetries` | 3 |
| `DoesNotRetry_Permanent404` | 1 |
| `GetCardSetDocument_FailedDownload_…` | 1 |

## 4. Contrôle : le témoin garde ses dents

Le scénario C1 (troisième requête lue, jamais répondue) a été **rejoué** : une bascule temporaire,
gardée par une variable d'environnement et **jamais commitée**, fait dormir le worker 45 s sur la
troisième requête ; le client prend son timeout à 30 s.

| Mesure | Valeur |
|---|---|
| Sortie | **ÉCHEC** — `Expected server.AnsweredCount to be 3 … but found 2` |
| Message | `3 request(s) on 3 connection(s) to http://127.0.0.1:…/, 30292 ms` |
| `RequestCount` | 3 (la requête a bien été lue et comptée) |
| `payload` | `null` — l'assertion existante **passe** |

C'est la démonstration que le témoin n'est pas affaibli : les deux assertions d'avant (payload nul,
trois requêtes) laissent passer le défaut ; seule la nouvelle garde le voit, et elle le nomme par un
compteur au lieu d'une durée.

Restauration par `cp` depuis une sauvegarde (jamais `git checkout --`), vérifiée par empreinte :
`7afc641a…` avant et après, `P24106_SILENT_THIRD` : 0 occurrence.

## 5. Ce qui n'est pas démontré ici

- **L'indépendance à la charge n'est pas reproduite localement** : je ne sais pas fabriquer un runner
  affamé. L'argument est structurel (la garde ne lit plus d'horloge) et s'appuie sur la mesure du
  08/12 (32,142 s sans expiration). Le contrôle ci-dessus prouve l'autre moitié : la dent est intacte.
- Aucun changement de code de production ; le correctif est dans le banc.

## 6. Suites

`TransportHardeningTests` : **6/6** en Debug après restauration. La CI rejoue les deux jambes
(`build (Debug)`, `build (Release)`) sur chaque PR.
