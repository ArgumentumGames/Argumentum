# #2499 — `TransportHardeningTests` : retirer le non-déterminisme du banc, pas du contrat

**Date :** 2026-12-07 · **Grain :** P24-99 · **Lane :** po-2024 · **Branche :** `fix/2499-transport-test-deterministe`
**Fichier touché :** `Generation/Converters/Argumentum.AssetConverter.Tests/Utility/TransportHardeningTests.cs` (le serveur de test seulement ; aucune sémantique de production)

## L'occurrence (mesures de po-2023, 2026-12-04 — reprises, pas re-mesurées ici)

- run `47296291768`, job `build (Release)`, tête `999ef391` : `Expected server.RequestCount to be 3 … but found 2`, durée du test **41 s** (ses deux délais totalisent 40 ms).
- La tentative 2 du même run et deux têtes précédentes (mêmes sources `.cs`) étaient vertes : la tête n'est pas la cause.

## Ce qui reste non établi, et ce qui est établi

**Le mécanisme n'est pas établi** : pourquoi la troisième requête n'atteignait pas le serveur. Non reproduit — 10 itérations par po-2023, **50** par ce grain (Release, conditions ci-dessous).

Ce qui **est** établi, par lecture du code : le banc d'essai portait trois sources de non-déterminisme, chacune **compatible** avec le symptôme observé (un compteur figé à 2 et une expiration à 30 s).

| Axe | Avant | Après | Pourquoi c'est compatible avec le symptôme |
|---|---|---|---|
| Port | `GetFreeTcpPort()` liait puis fermait un port, `HttpListener` le rouvrait ensuite | `TcpListener` lie **le port 0**, le port effectif est relu | un autre processus qui prend le port entre les deux accepte la 3ᵉ connexion sans jamais répondre ⇒ expiration à 30 s, compteur inchangé |
| Threads | acceptation par `GetContextAsync` + `Task.Run` (pool partagé) | thread d'acceptation dédié + un thread par connexion | sur un runner chargé, la continuation après accept est retardée ; le compteur (incrémenté **après** l'`await`) reste à 2 pendant que le client expire |
| Socket | connexions réutilisables (aucun en-tête `Connection`) | chaque réponse dit `Connection: close` | le `HttpClient` partagé ne peut plus rejouer la 3ᵉ tentative sur une socket du pool que le serveur a fermée |

L'URL passe aussi de `localhost` à `127.0.0.1` : plus de résolution IPv6 d'abord contre un écouteur IPv4.

## Ce que le test continue de prouver (inchangé)

- trois tentatives puis abandon : `RequestCount == 3` sur un 503 persistant ;
- un 503 qui se résorbe est traversé (3 requêtes, contenu lu) ;
- un 404 est définitif : **une** requête, pas de reprise ;
- un téléchargement de CardSet en échec lève une erreur qui nomme le DataSet et l'URL.

Le compteur garde le même sens (une unité par requête acceptée). Deux propriétés s'ajoutent, pour le diagnostic : `ConnectionCount` (connexions acceptées) et un message d'échec qui dit « N requête(s) sur M connexion(s) » — c'est ce qui distinguera, à la prochaine occurrence, « la connexion n'a jamais été faite » de « la requête n'est jamais arrivée ».

## Preuves mesurées (2026-12-07, po-2024)

| Mesure | Résultat | Commande |
|---|---|---|
| Classe réécrite, Release | **4/4**, 697–708 ms | `dotnet test …/Argumentum.AssetConverter.Tests.csproj -c Release --filter FullyQualifiedName~TransportHardeningTests` |
| 50 itérations Release | **50/50**, 0 échec | même commande avec `--no-build`, boucle de 50 |
| Contrôle falsifiant : une tentative de moins | **rouge** sur le seul test ciblé : `Expected server.RequestCount to be 3 … — 2 request(s) on 2 connection(s) … but found 2` | `retryIndex < retryDelays.Length` → `retryIndex < retryDelays.Length - 1` |
| Restauration du code de production | `git diff` vide, classe **4/4** | — |
| Suite complète Release | **4 900 réussis / 0 échec / 6 ignorés** (4 906 au total, 2 min 8 s) | `dotnet test … -c Release --no-build` |

Le mutant n'allume que le test du 503 **persistant** : celui du 503 qui se résorbe réussit à sa 3ᵉ tentative (200), que le mutant atteigne ou non son garde de reprise. La portée du contrôle est donc exacte, pas un feu d'artifice.

## Ce que ce grain ne fait pas

- Il ne prouve pas que l'occurrence CI venait de l'un des trois axes : non reproduite. Il retire les trois axes qui rendaient le banc dépendant de la machine, et instrumente le prochain échec.
- Il ne touche pas au `HttpClient` partagé ni au budget d'essais de production. La question produit — un budget exprimé en **nombre** peut être consommé par une seule attente de 30 s — appartient au propriétaire de #1296, avec une mesure.
- Il n'ajoute pas d'horodatage par requête côté serveur (proposition 3 de #2499, seconde moitié) : le type d'exception côté client reste dans le journal de production. Le message d'échec porte désormais le rapport requêtes/connexions, qui suffit à séparer les deux familles de cause.

*po-2024*
