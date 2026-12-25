# W2-83 (#2642) — `MailChimp.cs` : le bon service de journal, et plus de données du visiteur dans le journal

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-24 · **Issue** : #2642 · **Portée** : préparation dans le dépôt ; **aucune pose**, aucun envoi vers Mailchimp, aucun envoi vers le formulaire vivant.
**Instrument** : `tools/test_2642-w283-mailchimp-journal.py` (banc std-lib, hors ligne ; **28 cas** depuis le complément du 25/12 — 24 cas à la fusion — dont 2 de compilation contre les assemblages 2sxc servis).

## La demande

Ordre d'ai-01 du 21/12 04:35Z (#2642, c.7901697779) :

> **W2-83 — `MailChimp.cs`, la même correction que `SendMail.cs` le 19/12.**
> - Où : `api/Parts/MailChimp.cs`, ligne 113, dans `live/` et `staging/`. `GetService<ILogService>()` devient `GetService<ISystemLogService>()` : `ILogService` a été retiré de 2sxc 22, et l'appel jetterait.
> - Pourquoi maintenant : la relectrice des contenus l'a demandé sur #2630. La connexion Mailchimp est éteinte aujourd'hui, mais la case « nouvelles » du futur formulaire de contribution passera par elle.
> - À trancher dans le grain : la ligne 116 journalise le corps de la requête, donc l'adresse duvisitor. Proposer de ne journaliser que la méthode et l'URL, et le dire.
> - Une PR signée `*web2*` (miroir dans l'export), puis une pose sur feu vert nommé.
> - Ce grain est **après** W2-55, W2-82 et W2-77. Aucun ne touche le `web.config`, mais ne pas partager leur nuit.

Sauf mention contraire, les chiffres sont **mesurés** le 24/12. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi ; RAPPORTÉ = constaté par un tiers, non re-mesuré ici.

## Ce que le code faisait (master `dd070d75`)

### Le fichier et son chemin

- `DNNPlatform/Portals/1/2sxc/MobiusForms5/{live,staging}/api/Parts/MailChimp.cs` — 142 lignes ; les deux copies sont identiques **sauf la ligne 89** (`System.Net.Http.HttpClient` en live, `HttpClient` en staging), ce que le banc épingle (règle 7).
- Le chemin d'appel : `api/FormController.cs` l. 85 appelle `CreateInstance("Parts/MailChimp.cs").SubscribeIfEnabled(contactFormRequest)` — **inconditionnellement**, avant `CreateInstance("Parts/SendMail.cs")` (l. 98). `SubscribeIfEnabled` (l. 13–32) n'appelle `Subscribe` que si `contactFormRequest["MailChimp"] == "True"` (l. 18).
- Cette valeur n'est **pas** un choix du visiteur : `src/ts/index.ts` l. 71–72 fait `formValues.MailChimp = mobiusWrapper.classList.contains('app-mobius5-mailchimp')`, et la classe est posée par `shared/Helpers.cs` l. 6 selon `Content.Mailchimp` du module. C'est donc un réglage de module : aujourd'hui, rien n'atteint `MailChimpRequest` (RÉSOLU par lecture du code, la valeur effective du module n'a pas été mesurée).

### Les trois défauts de la copie de master

| Ligne | Ce que master fait | Ce que ça écrit |
|---|---|---|
| 113 | `var platformLogService = GetService<ILogService>();` | l'interface demandée n'est plus dans le graphe du site (voir plus bas) |
| 116 | journalise `… + " request to " + url + " with body " + body` | le **corps** de la requête : `{email_address, status, merge_fields:{FNAME,LNAME}}` → l'adresse et le nom du visiteur ; et `url` = l'adresse du membre, dont le segment final est l'empreinte MD5 de l'adresse du visiteur |
| 139 | journalise `… + " with content " + r.Response` | le **contenu** de la réponse : l'enregistrement de l'abonné (adresse, nom) |
| 41 | `Log.Add("Name:" + SenderName + ", LastName:" + SenderLastName);` | le prénom et le nom du visiteur, dans le log 2sxc (canal différent du journal de la plateforme) |

### Ce que dit l'assemblage servi (MESURÉ, 24/12)

Lecture des métadonnées des DLL servies (2sxc **22.1.0.0**), sans charger le code :

- `ToSic.Sxc.Services.dll` définit `ToSic.Sxc.Services.ISystemLogService` — un seul membre, `Add` — et `SystemLogServiceUnknown` ;
- `ToSic.Sxc.Dnn.Core.dll` définit `ToSic.Sxc.Services.ILogService` (**dérive** de `ISystemLogService`, marqué `EditorBrowsable(Never)`), `ToSic.Sxc.Services.LogServiceUsingOldInterface` (un seul constructeur, n'implémente aucune interface) et `ToSic.Sxc.Dnn.Services.DnnSystemLogService` (implémente `ISystemLogService` **et** `ILogService`) ;
- **aucun assemblage servi ne référence `ILogService`**, alors que `ToSic.Sxc.Custom.dll` et `ToSic.Sxc.Dnn.Core.dll` référencent `ISystemLogService`.

Conséquences, à ne pas confondre :

- **le type existe encore** : le fichier **compile** — mesuré, les deux fichiers (avant et après) compilent sans erreur contre les assemblages servis (voir « Le banc ») ;
- **mais l'interface n'est dans le graphe de dépendances d'aucun assemblage servi** : l'appel `GetService<ILogService>()` ne peut pas rendre d'enregistreur. La levée elle-même est **RAPPORTÉ** : c'est le constat d'ai-01 du 19/12 sur `SendMail.cs` de la **même application**, même appel, corrigé de la même façon (commit `5a306840`, #2645, l. 82 : `GetService<ISystemLogService>().Add("SendMail", message);`).

La formulation de l'ordre — « `ILogService` a été retiré de 2sxc 22 » — est donc à nuancer : l'interface **subsiste** dans `ToSic.Sxc.Dnn.Core.dll` ; ce qui manque, c'est sa résolution par le conteneur de services du site. Le commentaire de `SendMail.cs` du 19/12 porte la même formulation ; la présente fiche la rectifie.

## Le changement (branche `fix/2642-w283-mailchimp-journal`)

`live/api/Parts/MailChimp.cs` et `staging/api/Parts/MailChimp.cs`, à l'identique :

| Lignes (avant) | Ce qui change |
|---|---|
| 41 | l'écriture `Log.Add("Name:" + SenderName + …)` **disparaît** (remplacée par un commentaire) — le prénom et le nom du visiteur ne sont plus écrits dans le log 2sxc |
| 113 | `GetService<ILogService>()` → `GetService<ISystemLogService>()` — l'interface que le site sait fournir |
| 111 | la signature gagne un cinquième paramètre `string logUrl` : l'adresse **journalisée**, distincte de l'adresse **requêtée** |
| 116 | journalise la **méthode** et `logUrl` (l'adresse de la liste : `https://<srv>.api.mailchimp.com/3.0/lists/<listId>/members`), **jamais** le corps, **jamais** l'adresse du membre (donc jamais l'empreinte MD5 de l'adresse du visiteur) |
| 139 | journalise le **code de statut seul**, plus le contenu de la réponse |
| 66, 75, 79 | les trois appels à `MailchimpRequest` passent `baseUrl` comme adresse journalisée ; la **requête** part toujours à `subscriberUrl` (l'adresse du membre, empreinte MD5 comprise) |

**Choix explicites, demandés par l'ordre (« à trancher dans le grain »)** :

1. *méthode + URL* → retenu, mais l'URL journalisée est celle de la **liste** et non celle du membre : l'URL du membre porte l'empreinte MD5 de l'adresse du visiteur, et l'empreinte d'une adresse se retrouve par force brute. La requête, elle, continue de partir à l'adresse du membre : c'est l'API Mailchimp qui l'exige.
2. *ligne 139* → elle n'était pas nommée dans l'ordre ; elle est corrigée quand même, pour la même raison que la 116 (elle portait l'enregistrement de l'abonné, donc son adresse). Dit ici pour que la relecture puisse le contester.
3. *ligne 41* → idem : elle porte le nom du visiteur, dans un canal différent (le log 2sxc, pas le journal de la plateforme). Corrigée dans le même fichier, donc dans le même grain.

## Le banc

`tools/test_2642-w283-mailchimp-journal.py` — std-lib seule, hors ligne, aucun réseau, aucune base. Il porte sur le **texte source** des deux copies : le fichier est compilé à la volée par 2sxc, et nul banc hors ligne ne rejoue le conteneur de services du site.

| # | Vérification | Attendu |
|---|---|---|
| 1 | le service demandé | **une seule** déclaration `var x = GetService<ISystemLogService>();` ; `ILogService` banni du code, sous **tout** nom (qualifié compris) ; les commentaires ne comptent pas |
| 2 | journal de la requête (« will send ») | **liste fermée** : `logTimeStamp`, `method`, `logUrl` et rien d'autre ; `method` et `logUrl` doivent y être |
| 3 | journal de la réponse (« got response ») | **liste fermée** : `logTimeStamp` et `r.StatusCode`, rien d'autre ; `r.StatusCode` doit y être |
| 4 | toute autre écriture de journal | **constantes seules** ; est une écriture de journal tout appel d'une méthode sur un enregistreur : `Log`, une variable issue de `GetService<...>()`, et leurs alias (`var journal = ...`) |
| 5 | adresse journalisée | chaque appel à `MailchimpRequest` donne `baseUrl` (et non `subscriberUrl`) ; la déclaration porte `string logUrl` |
| 6 | appel intact | l'empreinte MD5 de l'adresse est toujours construite, la requête part toujours à `url` (pas à `logUrl`), `SendAsync` toujours présent ; les appels **PUT et POST** rendent le code de statut seul — c'est `msg`, qui part dans le message de l'exception |
| 7 | miroir | une fois la qualification `System.Net.Http.` retirée, les deux copies sont identiques |
| 8 | **périmètre des données** | l'adresse, les noms, le corps, l'adresse du membre, le contenu de la réponse, la clé et `msg` ne figurent que dans les lignes listées dans `LIGNES_AUTORISEES`, et **chacune de ces lignes est dans le code** : une ligne nouvelle qui touche une de ces données est un défaut, où qu'elle aille ensuite |
| C | compilation (hors règles numérotées) | les deux copies compilent **sans erreur** contre les assemblages 2sxc servis (`.NET Framework 4`, `csc.exe`) ; un mutant (membre inexistant) **échoue** (`error CS0246`) |

Pourquoi des listes fermées : le banc d'avant épinglait des **orthographes** (`body`, `url`,
`r.Response`, `SenderName`…). Une régression qui remet la même donnée sous un autre nom
passait : **huit mutants sur huit survivaient** (contre-revue po-2024 du 24/12, c.8037912183).
Les listes fermées et le périmètre (règles 1 à 4 et 8) jugent le **contenu** de l'écriture, plus
son nom. Le banc lit le code source : une chaîne littérale n'y est qu'une chaîne, un
commentaire n'y est qu'un commentaire, et une **chaîne interpolée** (`$"…{x}…"`) y est
refusée dans une écriture de journal (elle porte des données sans les écrire en arguments).

Mesures du 24/12 (banc resserré, 21:00–21:03Z, poste web2, Python 3.14.7) :

- **arbre courant** : **24 cas, 22 joués, 2 sautés** (les 2 de compilation) → **exit 0** ;
  avec `--bin-2sxc` pointé sur les assemblages **servis** (le dossier `bin` de l'arbre servi) :
  **24 joués, 0 saut, exit 0**, 13,0 s (unittest), priorité `BELOW_NORMAL` ;
- **contrôle inverse** : **21 mutants** sont tués par la règle qu'ils visent — et **par elle
  seule** : le banc exige que les défauts nouveaux soient exactement ceux des règles attendues
  (ni une de moins : le mutant aurait survécu ; ni une de plus : une règle tirerait à côté) ;
  les 9 mutants de l'auteur, les **9 de la contre-revue po-2024** (les huit qui survivaient au
  banc d'avant, et la variante POST de M-I) et **3 ajouts de web2** (enregistreur sous un alias ;
  chaîne interpolée dans une écriture de journal ; donnée dans une chaîne interpolée) ;
- **arbre antérieur** (master `0b3d28b5`, mesuré par `--racine`) : **ROUGE**, **48 défauts**
  (24 par copie : règle 1 ×3, 2 ×2, 3 ×1, 4 ×1, 5 ×4, 6 ×2, 8 ×11) ; le banc **d'avant**
  (`99d6dbc4`) y donne **22 défauts** (11 par copie) — le « 24 » de la première version de
  cette fiche n'est pas reproduit, c'est **22** qu'il faut lire ;
- **preuve géométrique** : chaque garde neuve a été **neutralisée dans une copie du banc**, puis
  la copie rejouée (`w283-preuve-geometrique.py`) — témoin vert ; règle 8 neutralisée → **17 cas
  rouges** dont celui dont le mutant **survit** ; alias d'enregistreur non suivis → 1 cas rouge ;
  règle 1 remise à sa forme d'avant (chaînes exactes, commentaires compris) → le cas de
  l'interface ancienne sous son nom qualifié **survit** ; règles 2 et 3 remises à leurs listes
  de mots interdits → **9 cas rouges**, dont le corps sous un alias, le contenu par autre nom et
  la chaîne interpolée. Une garde neutralisée qui laisserait la suite verte ne prouverait rien ;
- compilation : les deux copies **avant** compilent aussi → la compilation ne distingue pas l'ancien du nouveau ; c'est le contrat qui distingue, et il le fait.

**Câblage CI — écrit, non poussé (P2-1 de la revue NanoClaw : reste ouvert).** Le job existe (`w283-mailchimp-journal`, slot `99`, section `ci-suites` de `python-tools-tests.yml`) et exige **10 cas joués + 2 sautés**, pour qu'un saut de contrat ne passe pas inaperçu. Il **n'est pas** dans cette PR : le jeton `jsboige` de ce siège n'a pas la portée `workflow`, et Git refuse le push qui touche un workflow avec un jeton OAuth sans cette portée (refus mesuré le 24/12). Le câblage attend soit l'autorisation de portée sur ce compte, soit le push par une lane qui l'a.

Ce que le banc resserré change pour ce job :

- **les compteurs** : 24 cas au total, dont les 2 de compilation — **22 joués + 2 sautés** en CI (les assemblages 2sxc servis ne sont pas sur le poste de CI). Le job exige encore 10 + 2 : il faut le mettre à jour **avant** le câblage, sinon le job échoue sur son propre compteur ;
- **les 2 cas de compilation resteront sautés en CI** (P2-1) : c'est pourtant le seul cas qui attrape un membre inexistant. Sur le poste de l'auteur, ils ont été joués **contre les assemblages servis** (le dossier `bin` de l'arbre servi, par `--bin-2sxc`) : 24 joués, 0 saut, exit 0. Une option est de pointer `--bin-2sxc` sur des assemblages 2sxc mis en cache par le job ;
- tant que le job n'est pas poussé, **le contrat ne vit que sur le poste de l'auteur** : une réédition qui remettrait `with body` ou l'URL du membre passerait verte. C'est le point à traiter avant fusion.

## Constats voisins, non corrigés (hors grain)

- `DNNPlatform/Portals/1/2sxc/EventsAndCourses6/api/Parts/SendMail.cs:70` : `GetService<ILogService>().Add("SendMail", message);` — **autre application**, même appel, la correction tient en une ligne. Signalé par les deux revues du 24/12 (P3-2 de la revue NanoClaw) ; **non corrigé ici** : c'est un lot distinct, à nommer par ai-01.
- Le journal DNN enregistre, pour chaque envoi, une ligne « Send Mail » (From / To / Reply / Subject) : l'adresse saisie par le visiteur atterrit donc dans la table `EventLog` du site. Comportement DNN, hors grain ; à dire au coordinateur. **Le titre de la présente fiche vaut pour ce fichier seulement** (P3-1 de la revue NanoClaw) : si #2642 doit être close côté vie privée, il faut un lot distinct.
- **Observation d'owner** (po-2024, 24/12) : `msg` — qui part dans le message de l'exception, donc dans l'`EventLog` — n'est plus que le code de statut. Mailchimp renvoie un `title` et un `detail` dans son corps d'erreur, qui ne contiennent pas l'enregistrement de l'abonné : les journaliser **à la place** du corps entier garderait la cause de l'échec sans la donnée du visiteur. C'est un **choix d'owner** (le même arbitrage que pour le journal d'événements DNN), pas une correction : **rien n'est fait ici**.

## Ce qui n'est pas fait

- **Aucune pose**, aucun appel à Mailchimp, aucun envoi vers le formulaire vivant.
- **Le témoin de pose est tranché par W2-97 (#2715)** : la liste de l'outil de pose W2-89 accepte **`| INCHANGE`** — la pose exige que la page témoin soit **inchangée** avant et après, ce qui est le résultat attendu pour un fichier qui ne rend aucune page. La pose, elle, reste **suspendue** à un feu vert nommé d'ai-01.
- **Ce que le témoin n'établit pas** (P3-3 de la revue NanoClaw) : le témoin atteste le **contenu du fichier servi**, pas que `GetService<ISystemLogService>()` rend un enregistreur sur le site. Mailchimp étant éteinte, `MailchimpRequest` n'est jamais atteinte : rien n'observe le service rendu. À écrire dans la **trace de pose**, pour que « posé » ne se lise pas « vérifié ».
- Le banc n'exécute pas 2sxc : il n'établit pas que `GetService<ISystemLogService>()` rend un enregistreur **sur le site** — il établit ce que le fichier demande et écrit.

## État

PR **#2712** ouverte sur `fix/2642-w283-mailchimp-journal`, signée `*web2*`, contre-revue demandée à po-2024. Les deux revues du 24/12 (revue NanoClaw 15:14Z, contre-revue po-2024 15:29Z) sont **répondues point par point** dans le fil de la PR ; les deux chiffres erronés de la fiche (22 défauts, pas 24 ; 9 tests de mutation) sont corrigés ci-dessus. Le banc resserré (**24 cas**) est poussé dans cette PR ; **le câblage CI reste à faire** (P2-1 : le job attend une lane ayant la portée `workflow`, et ses compteurs passent de 10 + 2 à **22 + 2**). Pose **suspendue** à un feu vert nommé d'ai-01.

**Question au coordinateur (forme fermée) — répondue par W2-97 (#2715).** *Attendu* : un témoin de pose pour un fichier non rendu. *Réponse (W2-97, PR #2715)* : la liste de l'outil de pose W2-89 accepte **`| INCHANGE`** — la pose exige que la page témoin soit **inchangée** avant et après, ce qui est le résultat attendu pour un fichier qui ne rend aucune page. *Recommandation web2* : poser sous W2-97 avec le témoin `| INCHANGE`, **en écrivant dans la trace de pose** ce que ce témoin n'établit pas (ni que le service est rendu, ni que l'appel est atteint).

## Complément du 25/12 — le banc ferme les quatre mutants du P3 (W2-99, grain voisin)

La contre-revue de po-2024 sur #2712 (c.8047730223) avait nommé, **sans rien bloquer**, quatre mutants valides qui survivaient au banc fusionné : un nom d'enregistreur déclaré hors de `var` n'était pas un enregistreur. Le grain voisin de W2-99 reprend ses variantes A et B et les quatre cas qu'il proposait.

| variante | ce qui change dans `tools/test_2642-w283-mailchimp-journal.py` |
|---|---|
| A | `enregistreurs()` suit un alias quelle que soit la forme de sa déclaration — `var`, `dynamic`, type écrit |
| B | `SENSIBLES` épingle aussi `responseMessage` et `requestMessage` (contenu de la réponse, corps de la requête) et `currentStatus` (statut de l'abonné) ; `LIGNES_AUTORISEES` gagne les cinq lignes saines qui les portent |
| cas | quatre contrôles inverses de plus : alias de type écrit, alias `dynamic`, enregistreur passé en argument, `dynamic journal = Log` |

| mesure | résultat | nature |
|---|---|---|
| banc sur l'arbre sain | **28 cas, 26 joués + 2 sautés**, exit 0 | mesuré |
| banc avec les assemblages 2sxc servis | **28 joués, 0 saut**, exit 0 | mesuré |
| arbre d'avant (`0b3d28b5` et `51a6469f`, tous deux avant la fusion de #2712) | exit 1 — **48 défauts** (24 par copie) : règle 1 ×6, 2 ×4, 3 ×2, 4 ×2, 5 ×8, 6 ×4, 8 ×22 ; règle 7 : 0 | mesuré |
| les quatre mutants | alias de type écrit, alias `dynamic`, `dynamic journal = Log` → règles **4 et 8** ; enregistreur passé en argument → règle **8** | mesuré |
| témoins : les mêmes quatre mutants contre le banc **fusionné** (celui de `master`) | les quatre **survivent** — aucun défaut nouveau | mesuré |
| preuve géométrique | règle 4 neutralisée → **9** tests rouges, ceux qui l'attendent (9) ; règle 8 neutralisée → **21**, ceux qui l'attendent (21) ; témoin sans neutralisation → 0 | mesuré |

**Limites mesurées** (écrites dans l'en-tête du banc) : un alias **déclaré puis affecté** (`ISystemLogService journal2; journal2 = platformLogService;`) n'est pas suivi par la règle 4 — avec une donnée sensible, la règle 8 le voit ; avec un horodatage, il **survit**. Un enregistreur passé en argument avec une donnée non sensible **survit** aussi. C'est la limite d'un contrat textuel.

**Compteur CI** : le job `w283-mailchimp-journal` passe de 22 + 2 à **26 + 2** (28 cas dont 2 de compilation) — à porter par la lane qui câble le job.
