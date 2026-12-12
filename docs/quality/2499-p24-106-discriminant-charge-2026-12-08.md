# P24-106 — le discriminant de durée cède la place à un fait du banc (#2499)

**Date :** 2026-12-08 · **Lane :** po-2024 · **Grain :** P24-106 (pool #458) · **Fichier :**
`Generation/Converters/Argumentum.AssetConverter.Tests/Utility/TransportHardeningTests.cs`

## 1. Symptôme

`AssertNoAttemptExpired(elapsed, server)` exigeait `elapsed < UtilityExtensions.HttpDownloadTimeout`
(30 s). Son intention était juste — repérer une tentative que le serveur **lit et ne répond jamais**,
un cas que `RequestCount` ne voit pas. Son instrument ne l'était pas.

Run `47996378089`, tentative 1, jambe Debug — lu dans le journal du job, puis relu à la contre-revue
(§ 4 bis) :

- le test tombé est celui des 30 itérations, `RetriesDroppedConnection_…`, en **54 s** au total ; les
  deux tests des 503 sont passés (5 s et 232 ms) ;
- **un seul de ses appels a duré 32,142 s, et aucune tentative n'a expiré** : 90 requêtes sur
  90 connexions, 60 tentatives en échec, toutes `HttpRequestException`, aucun
  `TaskCanceledException` dans tout le journal ; la première tentative de cet appel est rendue
  27,659 s après le début de l'appel, la deuxième plus longue tentative des 29 autres appels dure
  4,423 s (dérivées de l'horloge du logger) ;
- la garde est donc rouge alors que sa prémisse — « l'appel est long parce qu'une tentative a
  expiré » — est fausse. C'est le défaut de l'instrument.

La cause de ces 27,659 s et la charge de l'agent à cet instant ne sont pas mesurées ; la suite est
dans #2499 (rouvert le 2026-12-08).

Formulé autrement : **une durée est une propriété de la machine ; elle ne peut pas témoigner d'une
propriété du code.**

## 2. Correctif

Le discriminant devient un **fait du banc, côté serveur** : `FlakyServer.AnsweredCount`, le nombre de
requêtes que le serveur s'est engagé à répondre.

- il est incrémenté **avant** l'envoi du premier octet. Le client tient sa réponse dès que les octets
  sont dans son socket ; un compteur incrémenté **après** `Send` peut retarder d'une tranche
  d'ordonnanceur sur ce retour — exactement la classe de course que #2499 avait retirée de ce banc.
  L'ordre inverse rouvrirait un test instable, dans l'autre sens ;
- une requête **à répondre**, que le banc lit et ne répond pas, laisse donc ce compteur **un cran
  sous** `RequestCount`, quelle que soit la charge. Une requête **à couper**, que le banc ferme en
  retard, n'est pas vue par lui : le client prend une expiration, le code de production rejoue, et le
  compteur garde sa valeur attendue (mesuré par la contre-revue, M3 au § 4 bis). C'est le
  comportement voulu : la garde juge le banc, pas la vitesse du runner ;
- fenêtre résiduelle déclarée dans le code : une réponse « engagée » dont l'écriture échoue ensuite.
  Elle est couverte par les assertions sur le payload et sur le nombre de requêtes, que le même
  incident déplace.
> **Erratum du 2026-12-09 (P24-108, revue de #2568).** Cette phrase est juste sur cinq des six sites,
> inexacte sur le sixième : dans `ReturnsNull_WhenTransientFailurePersistsAfterAllRetries`, un
> payload nul et trois requêtes sont les valeurs **attendues** — une écriture qui échoue après
> engagement y passe. La correction vit dans le code du banc (la doc de `AnsweredCount` la détaille
> depuis P24-108), pas dans cette mesure figée du 2026-12-08.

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

## 4 bis. Contre-revue (po-2023, 2026-12-08) — trois mutants sur une copie jetable

Mesuré par la contre-reviseur, non rejoué par moi :

| Mutant | Résultat |
|---|---|
| M1 — la 3ᵉ requête lue, jamais répondue (test des 503 persistants) | rouge : `AnsweredCount` 2 au lieu de 3 ; `RequestCount` = 3 et payload nul passent |
| M2 — le chemin de coupure ignoré (les six tests) | 2 échecs, 4 réussites (164 ms et 196 ms : l'ancienne garde les aurait laissés verts) |
| M3 — une requête **à couper** que le banc ferme 31 s plus tard (test des 30 itérations) | une expiration `HttpClient.Timeout`, rejeu réussi en 3ᵉ tentative, test **vert** : `AnsweredCount` = 30, `RequestCount` = 90 |

M3 est la forme de l'incident CI — même test, « 90 request(s) on 90 connection(s) », un appel au-dessus
de 30 s — **avec** une expiration cette fois. L'ancienne garde y aurait rougi ; la nouvelle est verte
parce que le code de production a rejoué jusqu'au payload. Le correctif couvre donc aussi la classe où
une tentative expire : c'est l'argument le plus fort de cette fiche, et il ne dépend pas de l'absence
d'expiration du §1.

## 5. Ce qui n'est pas démontré ici

- **L'indépendance à la charge n'est pas reproduite localement** : je ne sais pas fabriquer un runner
  affamé. L'argument est structurel (la garde ne lit plus d'horloge) et s'appuie sur la mesure du
  08/12 (un appel à 32,142 s sans expiration, §1). Le contrôle ci-dessus prouve l'autre moitié : la
  dent est intacte.
- **La cause de l'appel à 32,142 s n'est pas établie** : le journal dit qu'aucune tentative n'a
  expiré, pas pourquoi la première a mis 27,659 s. La charge de l'agent n'est pas mesurée. Les deux
  sont suivies dans #2499.
- Aucun changement de code de production ; le correctif est dans le banc.

## 6. Suites

`TransportHardeningTests` : **6/6** en Debug après restauration. La CI rejoue les deux jambes
(`build (Debug)`, `build (Release)`) sur chaque PR.
