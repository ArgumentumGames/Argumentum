# W2-83 (#2642) — `MailChimp.cs` : le bon service de journal, et plus de données du visiteur dans le journal

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-24 · **Issue** : #2642 · **Portée** : préparation dans le dépôt ; **aucune pose**, aucun envoi vers Mailchimp, aucun envoi vers le formulaire vivant.
**Instrument** : `tools/test_2642-w283-mailchimp-journal.py` (banc std-lib, hors ligne ; 12 cas dont 2 de compilation contre les assemblages 2sxc servis).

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
| 1 | le service demandé | `GetService<ISystemLogService>()` présent, `GetService<ILogService>()` absent |
| 2 | journal de la requête | porte `method` et `logUrl` ; ne porte ni `body`, ni `url`, ni `r.Response`, ni `email`, ni `apiKey` |
| 3 | journal de la réponse | porte `r.StatusCode` ; ne porte ni `r.Response`, ni `body`, ni `url`, ni `email` |
| 4 | nom du visiteur | aucune écriture de journal ne porte `SenderName`, `SenderLastName` ou `SenderMail` |
| 5 | adresse journalisée | chaque appel à `MailchimpRequest` donne `baseUrl` (et non `subscriberUrl`) ; la déclaration porte `string logUrl` |
| 6 | appel intact | l'empreinte MD5 de l'adresse est toujours construite, la requête part toujours à `url` (pas à `logUrl`), `SendAsync` toujours présent |
| 7 | miroir | une fois la qualification `System.Net.Http.` retirée, les deux copies sont identiques |
| 8 | compilation | les deux copies compilent **sans erreur** contre les assemblages 2sxc servis (`.NET Framework 4`, `csc.exe`) ; un mutant (membre inexistant) **échoue** (`error CS0246`) |

Mesures du 24/12 :

- arbre courant : **12/12 OK** (dont les 2 cas de compilation, 2,4 s) ;
- **contrôle inverse** : chacun des 8 mutants (retour à `ILogService`, corps réintroduit, adresse du membre réintroduite, contenu réintroduit, nom réintroduit, adresse journalisée = adresse du membre, empreinte MD5 supprimée, requête détournée vers `logUrl`, copies divergentes) est tué par la règle qu'il vise ;
- **arbre antérieur** (les deux fichiers de master extraits dans un arbre de travail) : **ROUGE**, 24 défauts (règles 1 à 5 sur les deux copies) ;
- compilation : les deux copies **avant** compilent aussi → la compilation ne distingue pas l'ancien du nouveau ; c'est le contrat qui distingue, et il le fait.

**Câblage CI — écrit, non poussé.** Le job existe (`w283-mailchimp-journal`, slot `99`, section `ci-suites` de `python-tools-tests.yml`) et exige 10 cas joués + 2 sautés, pour qu'un saut de contrat ne passe pas inaperçu. Il **n'est pas** dans cette PR : le jeton `jsboige` de ce siège n'a pas la portée `workflow`, et Git refuse le push qui touche un workflow avec un jeton OAuth sans cette portée (refus mesuré le 24/12). Le câblage attend soit l'autorisation de portée sur ce compte, soit le push par une lane qui l'a. Le banc tourne en attendant, sur le poste de l'auteur.

## Constats voisins, non corrigés (hors grain)

- `DNNPlatform/Portals/1/2sxc/EventsAndCourses6/api/Parts/SendMail.cs:70` : `GetService<ILogService>().Add("SendMail", message);` — **autre application**, même appel. Signalé, non corrigé ici.
- Le journal DNN enregistre, pour chaque envoi, une ligne « Send Mail » (From / To / Reply / Subject) : l'adresse saisie par le visiteur atterrit donc dans la table `EventLog` du site. Comportement DNN, hors grain ; à dire au coordinateur.

## Ce qui n'est pas fait

- **Aucune pose**, aucun appel à Mailchimp, aucun envoi vers le formulaire vivant.
- **Le témoin de pose reste à trancher** (question fermée au § « État ») : l'outil de pose W2-89 exige, pour un fichier non rendu, une page témoin et les textes avant/après ; or `MailChimp.cs` **ne rend aucune page** — aucun texte de page ne change. Le témoin possible est un contrôle de contenu du fichier servi (sha256 + présence de `ISystemLogService`), que l'outil ne sait pas faire aujourd'hui, ou un témoin fonctionnel qui suppose de rallumer la connexion Mailchimp (décision owner).
- Le banc n'exécute pas 2sxc : il n'établit pas que `GetService<ISystemLogService>()` rend un enregistreur **sur le site** — il établit ce que le fichier demande et écrit.

## État

PR à ouvrir sur `fix/2642-w283-mailchimp-journal`, signée `*web2*`, contre-revue demandée à po-2024. Pose **suspendue** à un feu vert nommé d'ai-01, avec le témoin à trancher ci-dessous.

**Question au coordinateur (forme fermée)** — *attendu* : un témoin de pose pour un fichier non rendu. *Comment vérifier qu'elle est morte* : une pose sans témoin nommé, ou le retour « pose sans témoin, assumée et tracée ». *Conséquence sans réponse* : aucune pose ; le grain reste au dépôt. *Recommandation web2* : (a) witness de contenu du fichier servi (sha256 + `ISystemLogService`), si l'outil de pose l'accepte ; à défaut (b) témoin fonctionnel, qui suppose de rallumer la connexion Mailchimp — décision owner ; à défaut (c) pose sans témoin, tracée comme telle.
