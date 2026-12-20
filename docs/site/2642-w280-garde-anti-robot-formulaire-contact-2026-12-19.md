# W2-80 (#2642) — Garde anti-robot du formulaire de contact : préparation

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-19, mise au jour le 2026-12-20 · **Issue** : #2642 · **Portée** : préparation ; **aucune pose**, aucun envoi d'essai vers le formulaire vivant · **Décision du 19/12** : la garde est **en réserve**, sans pose (dernière section).
**Instruments** : `tools/test_2642-w280-garde-anti-robot.py` (banc de la garde), `tools/2642-w280-pose.py` (outil de pose) et `tools/test_2642-w280-pose.py` (banc de cet outil).

## La demande

Citée du tableau de bord d'ai-01 (19/12, 04:35Z) :

> **web2 — W2-80** : préparer un anti-robot pour le formulaire de contact du site (3 envois de robot le 19/12 vers 03:10Z). Feu vert ensuite.

Sauf mention contraire, les chiffres sont **mesurés** le 19/12 ; ceux du 20/12 portent leur date. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## Ce qui s'est passé

Deux rafales, lues dans la base servie (lecture seule), type `ContactSimple` du module de contact (600) :

| Rafale | Entités | Sujet | Message | Autres champs |
|---|---|---|---|---|
| 01/12, 18:16Z | 3 | `oKMLZhhCXxidcVUhUBqWEr` | `mxmiFXlRckvjcIBrOr` | pas de nom |
| 19/12, 03:10Z | 3 (+ 3 lignes `SystemProtocol`) | `maTiFbwuZXmJFTXdMEXE` | `zFPjjpEkWyRzZFIqv` | nom `BhhQeoejqqZORhaRAsC`, conditions d'utilisation cochées |

Les 52 entités du type se répartissent en 20 de l'installation d'origine (module 6025, sans message ni sujet), 1 envoi du compte administrateur (10/04/2022), 25 envois de visiteurs (13 messages distincts) et 6 de l'outil.

Six messages de visiteurs ont été enregistrés en plusieurs exemplaires depuis 10/2023 (12 exemplaires en trop sur 25 envois : ×7 le 20/01/2025, ×3 le 23/04/2026, quatre fois ×2). Ce ne sont pas les rafales de l'outil : aucun ne ressemble à ses messages (les 46 envois du corpus qui ne sont pas les siens sont admis par la règle du message). SUPPOSÉ : des doubles clics ou des réessais — les trois dont j'ai relevé l'écart se répètent en 17 secondes à 2 minutes 26.

**L'outil a reçu 400, après enregistrement.** Journal IIS du 19/12, même client (adresse masquée) : à 03:09:55 il charge la page d'accueil et les scripts du formulaire ; à 03:10:14 ses trois `POST /api/2sxc/app/auto/live/api/Form/ProcessForm?workflowId=ContactDefault` sont journalisés `400`, corps de 222 octets, durées 17 164, 7 057 et 11 955 ms. Les entités portent 03:10:07 : **enregistrées pendant la requête, puis erreur**. Lu dans `api/FormController.cs` : l'enregistrement précède l'envoi des courriels, et une erreur d'envoi ressort en erreur côté client. La cause en a été trouvée et réparée par ai-01 le 19/12 à 12:32Z (voir « Le défaut trouvé par ai-01 ») : le courriel au propriétaire partait, l'accusé de réception non.

La page d'accueil porte bien ce formulaire : témoin du 19/12, 10:08Z (lecture seule, `GET /`), elle répond 200, contient `ProcessForm?workflowId=ContactDefault` et `name="Terms-600"`, et aucun leurre (`name="Website-600"` : 0 occurrence — l'état d'avant du témoin de pose).

**Chaque rafale est une charge postée trois fois.** Les trois enregistrements d'une rafale sont identiques et portent la même seconde (01/12 18:16:16 ; 19/12 03:10:09 ; **mesuré**), et le journal du 19/12 montre trois requêtes distinctes. Soit deux envois de robot, chacun arrivé en trois exemplaires dans la boîte : « 6 » compte les enregistrements, « 2 » les contenus.

**Son agent-utilisateur est écrit entre guillemets.** Six jours de journal (14–19/12) : 55 269 lignes bien formées, 682 agents distincts, **un seul** contient des guillemets — 89 lignes, 4 clients distincts. Témoin à 08:21:59Z : un `GET /robots.txt` avec `-A '"argumentum-w280-temoin-guillemets/1.0"'` est journalisé avec ses guillemets, alors que le même agent sans guillemets (07:23:17Z) ne l'est pas. DÉRIVÉ : l'outil envoie son en-tête `User-Agent` encadrée de guillemets.

Écartés après mesure : les `+` du journal sont l'encodage des espaces par IIS (une première lecture y voyait un indice — retiré) ; les appels `NBrightBuy/…/XmlConnector.ashx cmd=itemlist_getpopup` sont l'AJAX normal de la page boutique (le script du thème l'émet).

## Les protections en place n'en sont pas

État d'avant la pose d'ai-01 (12:33Z), lu dans la configuration de l'application servie (entités 10185 et 9168) et dans le code :

- reCAPTCHA : **désactivé** (`Recaptcha` à faux sur les sept configurations de formulaire à 12:15Z ; aucune clé dans l'application) ;
- conditions d'utilisation : case obligatoire — l'outil l'a cochée (`Terms-600` à vrai) ;
- aucun champ leurre, aucune limite de débit ;
- **une copie part vers l'adresse saisie** : `OwnerSend` et `CustomerSend` à vrai sur les sept configurations (lu à 12:15Z). Le site écrit donc aussi à l'adresse donnée par un robot : le formulaire est un relais vers des tiers.

Les trois exemplaires ne viennent pas de copies cachées : sur la configuration 10185, `OwnerMail` porte une seule adresse, `OwnerMailCC` et `CustomerMailCC` sont vides. Les drapeaux sont les mêmes sur les sept configurations ; 10185 est celle du module 600 (établi à 13:41Z : la seule dont l'option a changé lors de la pose).

Toute requête bien formée est donc enregistrée et expédie jusqu'à deux courriels (propriétaire, expéditeur) — un seul en pratique avant le 19/12 12:32Z : l'accusé de réception ne partait pas (voir plus bas).

## L'option reCAPTCHA de l'application — posée le 19/12 par ai-01

**Avant la pose** (lu sur l'arbre servi le 19/12 au matin, identique à l'export `master`) : le gabarit `shared/_Recaptcha.cshtml` affichait un élément de classe `app-mobius5-recaptcha` seul, alors que le script servi cherche un élément de classe exactement `recaptcha`. DÉRIVÉ d'alors : option cochée sur ce gabarit, le script ne trouve rien, n'envoie aucun jeton, et tout envoi est refusé (« recaptcha is empty »).

**La pose** (RAPPORTÉ par ai-01, 12:40Z ; GO du propriétaire ; aucun commit) : clés v3 saisies dans les réglages du site ; classe `recaptcha` ajoutée au gabarit, éditions live et staging ; option cochée sur le formulaire ; un défaut réparé en chemin (ci-dessous). Témoins d'ai-01, navigateur anonyme : avec jeton, réponse 204, courriel au propriétaire et accusé de réception reçus ; sans jeton, réponse 400, refusé avant tout enregistrement.

**Mesuré par web2 après la pose** (lecture seule) :

- arbre servi : `shared/_Recaptcha.cshtml` modifié à 12:26:29Z et `api/Parts/SendMail.cs` à 12:32:13Z, éditions live et staging identiques deux à deux ; `api/FormController.cs` et `_Contact Form.cshtml` inchangés depuis le 03/05/2025 ;
- page d'accueil (13:42Z) : 200 ; un élément `class="app-mobius5-recaptcha recaptcha"` portant une clef de site de 40 caractères (non recopiée) ; le script de Google y est chargé ; aucun leurre (`Website-600` : 0 occurrence) ;
- base (13:41Z) : l'option est à vrai sur la configuration 10185 seule, la seule changée — c'est donc celle du module 600 — et à faux sur les six autres. L'application du formulaire (identifiant 50) ne porte aucune clef. RAPPORTÉ (ai-01) : les clés sont dans les réglages du site, hors de cette application ; mesuré : deux valeurs de 40 caractères nommées `RecaptchaSiteKey` et `RecaptchaSecretKey` dans les réglages d'une autre application (identifiant 3), non lues ;
- politique de sécurité du contenu : en mode rapport seul, sans `www.google.com`. Rien n'est bloqué aujourd'hui ; ces sources devront être autorisées avant toute mise en œuvre.

**Ce que le code fait, option active (lu)** : un envoi sans jeton est refusé avant tout enregistrement — rien n'est gardé, aucune trace ne reste (contrôleur, lignes 25 à 28 ; enregistrements lignes 57 et 63). Le serveur demande son avis à Google et ne contrôle que le succès et le nom d'hôte : `RecaptchaResponse` n'a pas de score. DÉRIVÉ : un outil qui exécute le JavaScript de la page obtient un jeton et passe, quel que soit son score. Non mesuré : si l'outil observé exécute le JavaScript.

**Le défaut trouvé par ai-01, et ce qu'il explique.** `api/Parts/SendMail.cs` journalisait chaque envoi par un service retiré de 2sxc 22 (`ILogService`, ligne 82 de l'export `master`), juste **après** le courriel au propriétaire : le message partait, puis la requête échouait. Corrigé à 12:32Z (`ISystemLogService` ; miroir dans l'export : PR #2645). DÉRIVÉ : c'est la cause du « 400 avec un corps, après enregistrement » du 19/12 à 03:10Z, postérieur à la bascule du 24/11 vers 2sxc 22. Deux conséquences :

- **l'accusé de réception ne partait jamais** : l'envoi vers l'adresse saisie était inopérant depuis la bascule. Il part depuis le correctif — `CustomerSend` à vrai reprend tout son effet, derrière le seul jeton ;
- les messages de visiteurs en plusieurs exemplaires (10/2023 à 04/2026) sont antérieurs à la bascule : ce défaut n'explique pas les leurs.

**Et la garde maison ?** L'option étant posée et mesurée, la garde n'a plus de raison d'être posée d'elle-même — décision d'ai-01 le 19/12 au soir : **en réserve**, sans pose (dernière section). Deux points à savoir si on la posait quand même :

- le verdict de la garde est calculé avant la vérification reCAPTCHA, mais son refus (trace, puis 400) vient après : option active, un envoi sans jeton est refusé par reCAPTCHA sans laisser la trace de la garde ;
- le témoin de pose ci-dessous ne discriminerait plus : un envoi sans jeton reçoit 400 de toute façon. Il faudrait un envoi avec jeton, leurre rempli, et lire la trace.

## La garde proposée

`api/Parts/AntiRobot.cs` : une classe de décision **pure** (`AntiRobotRegles`, ni réseau, ni écriture, ni service 2sxc) et une enveloppe `Custom.Hybrid.Code12` que `api/FormController.cs` appelle par `CreateInstance`, comme `Parts/Recaptcha.cs`.

| Règle | Condition | Ce qu'elle attrape | Refus par erreur |
|---|---|---|---|
| `pot-de-miel` | le champ `Website-<id du module>` est rempli | un outil qui remplit tous les champs | le champ est hors écran, `aria-hidden`, `tabindex="-1"`, `autocomplete="off"` ; un remplissage automatique récalcitrant reste possible (SUPPOSÉ, rare) |
| `message-sans-langue` | message fait de lettres ASCII seulement (ni espace, chiffre, ponctuation, accent), 12 caractères ou plus, au moins 3 majuscules à l'intérieur, une suite de 5 consonnes ou plus | les deux rafales | bornes essayées au banc : 12 lettres et suite de 6 → refusé ; 11 lettres → admis ; un espace, un chiffre, un accent → admis ; tout en majuscules ou tout en minuscules → admis |
| `agent-utilisateur` | l'agent contient un guillemet | l'outil des deux rafales | aucun des 681 autres agents en six jours |

Le seuil « 3 majuscules à l'intérieur » a été ajouté parce que la première version refusait `VerspaetungEntschuldigung` (un mot composé, une seule majuscule intérieure, suite `ntsch` de 5 consonnes).

**Un envoi refusé** laisse une ligne `SystemProtocol` titrée `Refus anti-robot (<règle>) <date>` — la demande entière reste dans `RawData`, donc un visiteur refusé par erreur reste joignable — puis reçoit HTTP 400. Rien d'autre : aucune entité dans le type de contenu, aucun fichier, aucun courriel. Côté visiteur, le formulaire montre son message d'erreur habituel.

## Ce que les bancs mesurent

`python -X utf8 -I tools/test_2642-w280-garde-anti-robot.py` — `BANC VERT` :

- contrat de texte 9/9 (la garde et le gabarit nomment le même champ, le refus vient après la trace et avant l'enregistrement, …) et 7/7 mutations de ce texte vues ;
- 51/51 cas avec le compilateur C# 5 du siège ;
- 13/13 mutants de la garde tués (règle retirée, seuil déplacé, …) ;
- corpus local (`--corpus`, les 52 envois réels, comptages seuls) : 6/6 envois de l'outil refusés par `message-sans-langue`, 46/46 autres admis.

`python -X utf8 -I tools/2642-w280-pose.py selftest` — `SELFTEST W280: 59/59 OK` sous Windows (19/12 ; rejoué le 20/12 : 59/59 en 19 s, priorité basse, sur le siège de la lane).
**Ailleurs : 56.** Trois vérifications portent sur des droits lus par PowerShell et ne jouent que sous Windows (lignes 721 à 723, 746 à 751 et 752 à 753 de l'outil, sous deux conditions `sys.platform == "win32"`). 59 − 3 = 56 (DÉRIVÉ), et 56/56 rendu sous Linux le 20/12 (relevé par la revue de la PR).
`python -X utf8 -I tools/test_2642-w280-pose.py` — `BANC VERT` : 29/29 gardes de l'outil retirées l'une après l'autre font rougir le selftest (19/12). **Durée** (20/12, Windows, priorité basse, **mesurée**) : 461 s, soit 30 passages du selftest (l'outil sain, puis un par mutant) à environ 15 s chacun. Ailleurs, le mutant « pose : droits compares » est déclaré non applicable : 28 mutants. Deux choses à savoir pour le lire en direct : sa sortie vers un fichier ou un tube arrive par blocs (un observateur peut le croire muet pendant plusieurs minutes), et il laisse ses fixtures sous `.tmp/w280-pose-banc/` (30 dossiers, 4,6 Mo mesurés).

## L'outil de pose

`tools/2642-w280-pose.py` — `plan` (lecture seule), `pose`, `retour-arriere`. Il écrit les quatre fichiers de l'application et rien d'autre : ni base, ni `web.config`, ni recyclage, ni réseau.

- `pose` exige `--go`, la fenêtre 00:00–05:00Z, le siège de la lane, une autorisation citant **ce** outil (empreinte), **ce** commit (`tete`) et **ces quatre fichiers**, la taille épinglée du `web.config` servi, un dossier de journal à créer hors dépôt et hors arbre servi — et que l'arbre servi soit à l'état d'avant.
- Les fichiers nouveaux sont écrits d'abord, en mode exclusif ; les fichiers modifiés sont réécrits **en place** (droits et propriétaire inchanges) après sauvegarde octet pour octet ; chaque fichier est relu ; les droits sont comparés à ceux d'avant ou du voisin.
- `retour-arriere --appliquer --go --motif "…"` rejoue le journal en ordre inverse ; il n'attend ni fenêtre ni feu vert — une pose qui casse se répare sans délai.

Joué sur l'arbre servi réel, en lecture seule (19/12, 09:52Z, commit `2e86a34a`) :

```
 1. ajoute   api/Parts/AntiRobot.cs           servi=absent           fins=CRLF (comme api/Parts/MailChimp.cs)      0 ->   4761 octets
 2. ajoute   shared/_PotDeMiel.cshtml         servi=absent           fins=CRLF (comme shared/FieldBuilders.cs)      0 ->    643 octets
 3. modifie  _Contact Form.cshtml             servi=avant            fins=CRLF (comme lui-meme              )   1262 ->   1370 octets
 4. modifie  api/FormController.cs            servi=avant            fins=CRLF (comme lui-meme              )   5619 ->   6857 octets
verdict       : TOUT A L'ETAT D'AVANT : posable
```

`pose` sans `--go` sur le même arbre : refus sur cinq gardes (`--go absent`, hors fenêtre, autorisation absente, `--config` absent, `--journal` absent) ; les empreintes des quatre fichiers servis sont identiques avant et après.

## Témoin de pose — à jouer dans la fenêtre, juste après `pose`

Un « 400 » seul ne prouve rien : l'outil a lui-même reçu 400 **avec** enregistrement. Et l'option reCAPTCHA étant active depuis le 19/12, un envoi **sans** jeton reçoit 400 de toute façon : ce témoin exige des envois **avec** jeton, donc un navigateur, et la lecture de la base (étape 4).

**Le parcours admis se contrôle en premier.** La pose ajoute un fichier servi, compilé à chaud par 2sxc et appelé en tête de `ProcessForm`. S'il ne compile pas, **tout** envoi échoue, celui des visiteurs compris. Le contrôle du refus (étape 3) ne le voit qu'indirectement.

1. **La page.** La page d'accueil répond 200 et porte le champ leurre `name="Website-600"`. Sinon : `retour-arriere --appliquer`.
2. **Le parcours admis.** Un envoi complet — leurre vide, avec jeton, message en français, expéditeur = l'adresse d'envoi du site, sujet reconnaissable (« Témoin de pose W2-80 », avec la date) — reçoit **204** (réponse d'un envoi admis, rapportée par ai-01 le 19/12). Toute autre réponse, en particulier une erreur de serveur : la pose casse le formulaire — `retour-arriere --appliquer` sans délai, et le signaler. On ne va pas plus loin.
3. **Le parcours refusé.** Un envoi avec jeton dont le leurre est rempli (agent sans guillemets, message en français, expéditeur = l'adresse d'envoi du site) reçoit **400 sans corps**, vite. Un 204, ou un 400 avec un corps après plusieurs secondes : la garde n'est pas active, l'envoi a été enregistré — `retour-arriere --appliquer`, et le signaler.
4. **Lecture seule en base.** Une ligne `SystemProtocol` « Refus anti-robot (pot-de-miel) … ». Le compte des entités `ContactSimple` vaut le compte d'avant **plus un** : l'envoi de contrôle de l'étape 2, seul. Deux de plus (avant + 2) : l'envoi refusé a été enregistré. (Relever le compte juste avant la pose ; il était de 52 à 09:28Z le 19/12, avant les trois envois de test d'ai-01.)

L'entité de l'étape 2 reste en base, identifiable par son sujet. Elle est nommée dans le rapport de pose, et n'est retirée que si le feu vert couvre son retrait.

Coût du témoin si la garde n'est pas active : l'envoi refusé attendu est enregistré, avec ses courriels — adressés au site. Celui de l'étape 2 est enregistré dans tous les cas, par construction.

## Ce que la préparation n'établit pas

1. Les règles `pot-de-miel` et `agent-utilisateur` ne peuvent pas être rejouées sur l'historique (champs absents des entités). Elles reposent sur le banc et, pour l'agent, sur le témoin et le journal.
2. `api/FormController.cs` n'est pas compilé hors ligne (dépend de 2sxc et de DNN) ; la garde seule l'est, en C# 5.
3. Que l'application servie relise ces fichiers sans recyclage est **SUPPOSÉ**. Le témoin de pose l'établit, parcours admis d'abord (étape 2) : un fichier qui ne compile pas à chaud fait échouer tout envoi. Sinon il faut un recyclage d'application, qui n'est couvert par aucun feu vert.
4. La branche Oqtane (`NETCOREAPP`) n'est ni compilée ni testée.
5. Un spam rédigé en langue naturelle passe. Une règle « envois répétés » n'est pas incluse — suite possible.
6. Défaut annexe, hors de ce grain : le bouton reste actif pendant l'envoi (`src/ts/index.ts`). Des visiteurs ont renvoyé le même message — mesuré : sept entités identiques en 2 min 26 s le 20/01/2025, trois le 23/04/2026 ; antérieurs à la bascule du 24/11, leur cause n'est pas le défaut d'envoi réparé le 19/12. Devenu un grain séparé sur décision d'ai-01 : PR #2648, préparation seulement.

## Décision d'ai-01 (19/12, 20:24Z, issue #2642) — la garde est en réserve, sans pose

La demande portait trois voies : (a) en réserve, sans pose ; (b) à fermer ; (c) à poser quand même. Réponse d'ai-01, citée :

> **Décision de coordination (ai-01, 19/12 20:24Z) : (a), la garde de #2643 est mise en réserve, sans pose.** Le reCAPTCHA posé à 12:33Z couvre les deux rafales observées : un envoi sans jeton est refusé avant tout enregistrement (mesuré par le témoin sans jeton, réponse 400 et aucun courriel). Poser la garde maintenant ajouterait quatre fichiers servis pour un cas qu'on n'a pas encore vu : un outil qui exécuterait le JavaScript de la page. […] Le refus de la garde arrive après celui du reCAPTCHA, et le témoin « 400 sans corps » ne discrimine plus.
>
> **Reprise.** La garde se rouvre au premier envoi de robot qui passe le reCAPTCHA. […] Balayage le **18/01/2027** : si rien n'est passé, la PR #2643 est fermée avec un renvoi à cette issue, et ses fichiers restent lisibles dans l'historique de la branche.

Ce qui en découle :

- la PR #2643 **reste ouverte et sans pose**. `pose --go` ne se joue que sur un feu vert nommé d'ai-01, après une reprise ; le témoin de pose ci-dessus a été complété en conséquence (parcours admis d'abord).
- Le constat connexe (bouton actif pendant l'envoi) est accepté comme grain séparé : PR #2648. Priorité basse.
- Le relais vers des tiers (`CustomerSend` à vrai, derrière le seul jeton) est gardé tel quel. Si un robot passe le reCAPTCHA, ce point est rouvert en même temps que la garde.
