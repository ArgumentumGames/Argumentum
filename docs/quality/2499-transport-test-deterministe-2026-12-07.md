# #2499 — `TransportHardeningTests` : retirer le non-déterminisme du banc, pas du contrat

**Date :** 2026-12-07 · **Grain :** P24-99 · **Lane :** po-2024 · **Branche :** `fix/2499-transport-test-deterministe`
**Fichier touché :** `Generation/Converters/Argumentum.AssetConverter.Tests/Utility/TransportHardeningTests.cs` (le serveur de test seulement ; aucune sémantique de production)
**Complétée le 2026-12-07** après la contre-revue de #2555 (C1–C3 : garde de durée, budget de reprise au même bord, chemin keep-alive déclaré), puis une seconde fois après la contre-revue de po-2023 sur la tête `ef37a086` : la garde de durée était **inerte sur le quatrième test** ; la durée s'y lit maintenant dans un `finally` (§ « Preuves mesurées », témoin 2).

## L'occurrence (mesures de po-2023, 2026-12-04 — reprises, pas re-mesurées ici)

- run `47296291768`, job `build (Release)`, tête `999ef391` : `Expected server.RequestCount to be 3 … but found 2`, durée du test **41 s** (ses deux délais totalisent 40 ms).
- La tentative 2 du même run et deux têtes précédentes (mêmes sources `.cs`) étaient vertes : la tête n'est pas la cause.

Relecture des journaux de ce run (mesuré le 2026-12-07 ; `gh api repos/…/actions/runs/47296291768/attempts/1/jobs` puis `…/jobs/<id>/logs` — l'API des jobs rend la **dernière** tentative, la tentative 1 se demande explicitement) :

| Tête | Banc | Configuration | Durées des quatre tests |
|---|---|---|---|
| `999ef391` | ancien | Release, tentative 1 (celle qui a échoué) | 10 s · 9 s · 3 s · **41 s** |
| `999ef391` | ancien | Debug, tentative 2 (verte) | 12 s · 5 s · 2 s · 3 s |
| `999ef391` | ancien | Release, tentative 2 (verte) | 20 s · 22 s · 11 s · 1 s |
| `6850d34c` | nouveau | Debug, run `47774086244` | 1 s · 3 s · 776 ms · 2 s |
| `6850d34c` | nouveau | Release, run `47774086244` | 5 s · 12 s · 1 s · 3 s |

**Dérivé** : l'agent CI ajoute plusieurs secondes à chaque test de cette classe, vert compris ; les 41 s ne se décomposent donc pas en 30 s d'expiration + 40 ms de délais. Les 11 s d'écart ne sont pas expliqués par la mesure — l'hypothèse « coût ordinaire de l'agent » est **supposée**, appuyée sur les 3 s à 10 s des trois voisins verts du même job. Conséquence pratique : une borne de durée « moins d'une seconde » tirée des 0,2 s locaux rougirait à faux sur l'agent.

## Ce qui reste non établi, et ce qui est établi

**Le mécanisme n'est pas établi** : pourquoi la troisième requête n'atteignait pas le serveur. Non reproduit — 10 itérations par po-2023, **50** par ce grain (Release, conditions ci-dessous).

Ce qui **est** établi, par lecture du code : le banc d'essai portait trois sources de non-déterminisme, chacune **compatible** avec le symptôme observé (un compteur figé à 2 et une expiration à 30 s).

| Axe | Avant | Après | Pourquoi c'est compatible avec le symptôme |
|---|---|---|---|
| Port | `GetFreeTcpPort()` liait puis fermait un port, `HttpListener` le rouvrait ensuite | `TcpListener` lie **le port 0**, le port effectif est relu | un autre processus qui prend le port entre les deux accepte la 3ᵉ connexion sans jamais répondre ⇒ expiration à 30 s, compteur inchangé |
| Threads | acceptation par `GetContextAsync` + `Task.Run` (pool partagé) | thread d'acceptation dédié + un thread par connexion | sur un runner chargé, la continuation après accept est retardée ; le compteur (incrémenté **après** l'`await`) reste à 2 pendant que le client expire |
| Socket | connexions réutilisables (aucun en-tête `Connection`) | chaque réponse dit `Connection: close` | le `HttpClient` partagé ne peut plus rejouer la 3ᵉ tentative sur une socket du pool que le serveur a fermée |

Une **quatrième** différence, relevée par la contre-revue : l'URL passe de `localhost` à `127.0.0.1`. Le `HttpClient` partagé sérialise les téléchargements **par hôte** (`_semaphores.GetOrAdd(urlFile.Host, …)`, `UtilityExtensions.cs:245`) : les deux bancs ne partagent donc pas la même clé de sémaphore. Mesuré sur les deux assemblages de test (`git grep -n -E "GetDocumentPayload\(|GetCardSetDocument\(|localhost|127\.0\.0\.1|HttpListener"`) : aucun autre test ne télécharge sur une URL http de bouclage — les cinq autres appels de `CardSetInfoTests.cs` (lignes 67, 111, 155, 196, 237) lisent des chemins de fichiers, et aucun test n'instancie de client HTTP — donc aucun des deux bancs ne pouvait attendre le créneau d'un autre test. La piste « contention de sémaphore » reste ouverte pour la production, close pour ce banc.

## Ce que le test continue de prouver (inchangé)

- trois tentatives puis abandon : `RequestCount == 3` sur un 503 persistant ;
- un 503 qui se résorbe est traversé (3 requêtes, contenu lu) — il réussit à sa **dernière** tentative autorisée ;
- un 404 est définitif : **une** requête, pas de reprise ;
- un téléchargement de CardSet en échec lève une erreur qui nomme le DataSet et l'URL.

Le compteur garde le même sens (une unité par requête acceptée). Trois propriétés s'ajoutent :

1. `ConnectionCount` (connexions acceptées) et un message d'échec qui dit « N requête(s) sur M connexion(s), X ms » ;
2. une **garde de durée** par appel (`AssertNoAttemptExpired`) : un appel dont une tentative expire ne peut pas rendre la main avant `HttpDownloadTimeout` (30 s) — le `Task.Delay(100)` de libération du créneau s'ajoute derrière. La borne est la constante de production elle-même, pas un chiffre local. Elle lit la durée sur les **quatre** appels : sur le quatrième, dont l'appel doit lever, elle la lit dans un `finally` — une durée prise après un `await` réussi y restait à zéro ;
3. `FastDelays` porte **deux** délais, exactement le budget du test du 503 persistant : le test du 503 qui se résorbe réussit sur la dernière tentative autorisée, donc les deux tests se tiennent au même bord.

L'angle mort de C1, mesuré : un témoin temporaire fait répondre le serveur aux 1ʳᵉ et 2ᵉ requêtes et laisse la 3ᵉ acceptée sans réponse. Avant la garde, il restait **vert en 32 s** (le compte dit 3, la charge utile est nulle) ; après la garde, il **rougit** : `Expected elapsed to be less than 30s because 3 request(s) on 3 connection(s) to http://127.0.0.1:51479/, 30270 ms … but found 30s, 269ms and 829.7µs.`

**Un second angle mort, relevé par la contre-revue de po-2023 et mesuré** : sur le quatrième test (`GetCardSetDocument_FailedDownload_ThrowsNamingCardSetAndUrl`), l'appel doit lever, et la durée n'était lue qu'après un `await` réussi. La garde y passait donc toujours. C'est le test où une expiration est la plus discrète : un 404 attend **une** requête, et aucun compte de reprise ne la trahirait. Témoin temporaire (une ligne du test, rien d'autre) : le répondeur du serveur dort 95 s avant de répondre, soit plus que le délai du client — chaque requête est comptée, aucune n'est répondue à temps. **Avant** la correction, le test restait **vert en 2 min 39 s**, et la garde de 30 s n'a rien dit. Deux précisions de nature : la durée de l'appel dans cette exécution, 155 s, est **dérivée** de la mesure « après » (même témoin, même serveur) ; la durée que la garde a lue, zéro, est **dérivée** du code — la durée ne s'imprime que dans un message d'échec, et il n'y en a pas eu. **Après** — la durée prise dans un `finally` —, il **rougit** : `Expected elapsed to be less than 30s because 4 request(s) on 4 connection(s) to http://127.0.0.1:56113/, 155232 ms … but found 2m, 35s, 231ms and 887.7µs.` **Dérivé** : 4 tentatives × 30 s + reprises 5 + 10 + 20 s + 100 ms de libération = 155,1 s, pour **155 232 ms mesurés**.

**Le témoin que la contre-revue proposait de jouer sur ce test ne s'y applique pas — joué, il reste vert en 252 ms.** « 3ᵉ requête acceptée sans réponse » suppose trois requêtes ; sur un 404, le chemin CardSet n'en fait qu'**une** : `GetDocumentPayload` rend `null` dès un statut non transitoire (`UtilityExtensions.cs`, l. 277-286), et seules les exceptions — dont l'expiration — sont reprises (l. 288-302). Le témoin minimal de ce test est donc « 1ʳᵉ requête acceptée sans réponse » : **rouge** — `Expected elapsed to be less than 30s because 2 request(s) on 2 connection(s) to http://127.0.0.1:53054/, 35204 ms … but found 35s, 203ms and 885.3µs.` **Dérivé** : une tentative expirée 30 s + la reprise 5 s + 100 ms de libération = 35,1 s, pour **35 204 ms mesurés**. Une seule tentative expirée suffit donc à rougir.

## Preuves mesurées (2026-12-07, po-2024)

Les lignes non marquées sont prises sur la tête `ef37a086`. Les lignes **« corrigé »** sont prises sur l'arbre où la durée du quatrième test se lit dans un `finally`. Les durées des quatre tests sont données dans l'ordre du fichier : 503 qui se résorbe · 503 persistant · 404 · CardSet. Une durée prise sur une seule exécution varie d'une fois sur l'autre (le premier test : 286 puis 656 ms en Debug sur le même arbre) ; les paliers des 30 itérations sont la mesure qui se tient.

| Mesure | Résultat | Commande |
|---|---|---|
| Classe, Debug | **4/4** — 272 / 123 / 109 / 157 ms | `dotnet test …/Argumentum.AssetConverter.Tests.csproj -c Debug --filter FullyQualifiedName~TransportHardeningTests --logger "console;verbosity=normal"` |
| 50 itérations Release | **50/50**, 0 échec, 200 exécutions ; par test : 245–315 ms (503 qui se résorbe), 148–176 ms (503 persistant), 94–117 ms (404), 105–144 ms (CardSet) | même commande, `-c Release --no-build`, boucle de 50 |
| Témoin angle mort, **avant** garde | **vert en 32 s** (compte 3, charge utile nulle) | témoin temporaire, Release |
| Témoin angle mort, **après** garde | **rouge** — `… but found 30s, 269ms …` | témoin temporaire, Release puis Debug |
| **Corrigé** — témoin 2 (quatrième test, répondeur endormi 95 s), **avant** la lecture dans un `finally` | **vert en 2 min 39 s** — l'appel dure environ 155 s, la garde de 30 s n'a rien dit | témoin temporaire sur la seule ligne du serveur de ce test, Debug |
| **Corrigé** — témoin 2, **après** | **rouge** — `… 4 request(s) on 4 connection(s) to http://127.0.0.1:56113/, 155232 ms … but found 2m, 35s, 231ms …` | même témoin, Debug |
| **Corrigé** — témoin « 3ᵉ requête acceptée sans réponse » sur le quatrième test (celui que la contre-revue proposait d'y jouer) | **vert en 252 ms** — il ne s'applique pas à ce test : un 404 n'y fait qu'une requête | témoin temporaire, Debug |
| **Corrigé** — témoin « 1ʳᵉ requête acceptée sans réponse » sur le quatrième test | **rouge** — `… 2 request(s) on 2 connection(s) to http://127.0.0.1:53054/, 35204 ms … but found 35s, 203ms …` | témoin temporaire, Debug |
| **Corrigé** — témoin 1 (3ᵉ requête acceptée sans réponse) rejoué | **rouge** — `… 3 request(s) on 3 connection(s) to http://127.0.0.1:53826/, 30300 ms … but found 30s, 299ms …` | témoin temporaire, Debug |
| **Corrigé** — classe, Debug | **4/4** — 656 / 172 / 114 / 234 ms | `dotnet test … -c Debug --filter FullyQualifiedName~TransportHardeningTests --logger "console;verbosity=detailed"` |
| **Corrigé** — classe, Release | **4/4** — 259 / 166 / 118 / 125 ms | même commande, `-c Release` |
| **Corrigé** — 30 itérations Release | **30/30**, 0 échec, 120 exécutions ; par test : 257–392 / 167–179 / 110–125 / 123–139 ms | même commande, `-c Release --no-build`, boucle de 30 |
| Contrôle falsifiant C2 : une reprise de moins (`retryIndex < retryDelays.Length` → `- 1`) | **rouge sur les DEUX tests de reprise** — `Expected payload not to be <null> … (2 request(s) on 2 connection(s) …)` et `Expected server.RequestCount to be 3 … but found 2` | mutant joué en Debug, restauré par copie |
| Contrôle de la branche « exception » (`retryIndex >= retryDelays.Length` → `>`) | **vert, 4/4** — aucun test ne produit d'expiration côté client | même méthode |
| Restauration du code de production | sha256 `36d1c81b…` identique à la copie d'avant mutation ; `git diff` vide sur `UtilityExtensions.cs` ; classe **4/4** | `sha256sum` avant/après, `git status --short` |
| Suite complète Debug | **4 900 réussis / 0 échec / 6 ignorés** (4 906, 2 min 58 s) | `dotnet test … -c Debug` |
| Suite complète Release | **4 900 / 0 / 6** (4 906, 2 min 37 s), aucun `TmpWitness` compilé | `dotnet test … -c Release` |
| **Corrigé** — suite complète Debug | **4 900 réussis / 0 échec / 6 ignorés** (4 906, 1 min 55 s), exit 0 | `dotnet test … -c Debug` |
| **Corrigé** — suite complète Release | **4 900 / 0 / 6** (4 906, 1 min 55 s), exit 0 | `dotnet test … -c Release` |
| Contrat de l'index docs | **10/10** ; rejoué sur l'arbre corrigé : **10/10**, exit 0 | `python -I tools/test_docs-index-contract.py` |

Le mutant de C2 allume maintenant les **deux** tests de reprise : avec trois délais, le test du 503 qui se résorbe gardait un délai de marge et restait vert sous cette mutation — c'était l'observation de la contre-revue. L'ancienne phrase de cette fiche (« que le mutant atteigne ou non son garde de reprise ») était fausse.

## Ce que ce grain ne fait pas

- Il ne prouve pas que l'occurrence CI venait de l'un des trois axes : non reproduite. Il retire les trois axes qui rendaient le banc dépendant de la machine, et instrumente le prochain échec.
- Il ne touche pas au `HttpClient` partagé ni au budget d'essais de production. La question produit — un budget exprimé en **nombre** peut être consommé par une seule attente de 30 s — appartient au propriétaire de #1296, avec une mesure. La branche « exception » du budget (expiration, reset) n'est couverte par **aucun** test, avant comme après ce grain : le mutant `>=` → `>` y reste vert (mesuré). Le témoin 2 ne le discrimine pas davantage — dans les deux issues l'appel dépasse la borne, et le quatrième test n'asserte aucun compte de requêtes.
- Il n'ajoute pas d'horodatage par requête côté serveur (proposition 3 de #2499, seconde moitié) : le type d'exception côté client reste dans le journal de production. Le message d'échec porte désormais requêtes/connexions **et durée** — la durée sépare « a expiré » de « est revenu trop tôt ou trop souvent ».
- Il ne rejoue pas une reprise sur une connexion **maintenue ouverte** (`Connection: close` sur chaque réponse) : le chemin de production (délais 5/10/20 s, connexions réutilisées) n'est plus exercé par le banc. Rétrécissement de périmètre assumé, pas une régression de contrat.
- La garde de durée tolère jusqu'à 30 s par appel : un agent si chargé qu'un aller-retour local dépasserait le délai du `HttpClient` rougirait — au même point où la production échouerait. La durée est dans le message d'échec.

*po-2024*
