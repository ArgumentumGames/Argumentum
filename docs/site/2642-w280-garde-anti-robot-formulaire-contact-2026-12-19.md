# W2-80 (#2642) — Garde anti-robot du formulaire de contact : préparation

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-19 · **Issue** : #2642 · **Portée** : préparation ; **aucune pose**, aucun envoi d'essai vers le formulaire vivant.
**Instruments** : `tools/test_2642-w280-garde-anti-robot.py` (banc de la garde), `tools/2642-w280-pose.py` (outil de pose) et `tools/test_2642-w280-pose.py` (banc de cet outil).

## La demande

Citée du tableau de bord d'ai-01 (19/12, 04:35Z) :

> **web2 — W2-80** : préparer un anti-robot pour le formulaire de contact du site (3 envois de robot le 19/12 vers 03:10Z). Feu vert ensuite.

Sauf mention contraire, les chiffres sont **mesurés** le 19/12. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## Ce qui s'est passé

Deux rafales, lues dans la base servie (lecture seule), type `ContactSimple` du module de contact (600) :

| Rafale | Entités | Sujet | Message | Autres champs |
|---|---|---|---|---|
| 01/12, 18:16Z | 3 | `oKMLZhhCXxidcVUhUBqWEr` | `mxmiFXlRckvjcIBrOr` | pas de nom |
| 19/12, 03:10Z | 3 (+ 3 lignes `SystemProtocol`) | `maTiFbwuZXmJFTXdMEXE` | `zFPjjpEkWyRzZFIqv` | nom `BhhQeoejqqZORhaRAsC`, conditions d'utilisation cochées |

Les 52 entités du type se répartissent en 20 de l'installation d'origine (module 6025, sans message ni sujet), 1 envoi du compte administrateur (10/04/2022), 25 envois de visiteurs (13 messages distincts) et 6 de l'outil.

Six messages de visiteurs ont été enregistrés en plusieurs exemplaires depuis 10/2023 (12 exemplaires en trop sur 25 envois : ×7 le 20/01/2025, ×3 le 23/04/2026, quatre fois ×2). Ce ne sont pas les rafales de l'outil : aucun ne ressemble à ses messages (les 46 envois du corpus qui ne sont pas les siens sont admis par la règle du message). SUPPOSÉ : des doubles clics ou des réessais — les trois dont j'ai relevé l'écart se répètent en 17 secondes à 2 minutes 26.

**L'outil a reçu 400, après enregistrement.** Journal IIS du 19/12, même client (adresse masquée) : à 03:09:55 il charge la page d'accueil et les scripts du formulaire ; à 03:10:14 ses trois `POST /api/2sxc/app/auto/live/api/Form/ProcessForm?workflowId=ContactDefault` sont journalisés `400`, corps de 222 octets, durées 17 164, 7 057 et 11 955 ms. Les entités portent 03:10:07 : **enregistrées pendant la requête, puis erreur**. Lu dans `api/FormController.cs` : l'enregistrement précède l'envoi des courriels, et une erreur d'envoi ressort en erreur côté client. La cause de l'erreur n'est pas établie ; on ne sait pas si un courriel est parti.

La page d'accueil porte bien ce formulaire : témoin du 19/12, 10:08Z (lecture seule, `GET /`), elle répond 200, contient `ProcessForm?workflowId=ContactDefault` et `name="Terms-600"`, et aucun leurre (`name="Website-600"` : 0 occurrence — l'état d'avant du témoin de pose).

**Chaque rafale est une charge postée trois fois.** Les trois enregistrements d'une rafale sont identiques et portent la même seconde (01/12 18:16:16 ; 19/12 03:10:09 ; **mesuré**), et le journal du 19/12 montre trois requêtes distinctes. Soit deux envois de robot, chacun arrivé en trois exemplaires dans la boîte : « 6 » compte les enregistrements, « 2 » les contenus.

**Son agent-utilisateur est écrit entre guillemets.** Six jours de journal (14–19/12) : 55 269 lignes bien formées, 682 agents distincts, **un seul** contient des guillemets — 89 lignes, 4 clients distincts. Témoin à 08:21:59Z : un `GET /robots.txt` avec `-A '"argumentum-w280-temoin-guillemets/1.0"'` est journalisé avec ses guillemets, alors que le même agent sans guillemets (07:23:17Z) ne l'est pas. DÉRIVÉ : l'outil envoie son en-tête `User-Agent` encadrée de guillemets.

Écartés après mesure : les `+` du journal sont l'encodage des espaces par IIS (une première lecture y voyait un indice — retiré) ; les appels `NBrightBuy/…/XmlConnector.ashx cmd=itemlist_getpopup` sont l'AJAX normal de la page boutique (le script du thème l'émet).

## Les protections en place n'en sont pas

Lu dans la configuration de l'application servie (entités 10185 et 9168) et dans le code :

- reCAPTCHA : **désactivé** (`Recaptcha` à faux sur les sept configurations de formulaire, aucune clé `GoogleRecaptcha` dans les réglages) ;
- conditions d'utilisation : case obligatoire — l'outil l'a cochée (`Terms-600` à vrai) ;
- aucun champ leurre, aucune limite de débit ;
- **une copie part vers l'adresse saisie** : `OwnerSend` et `CustomerSend` à vrai sur les sept configurations (lu à 12:15Z). Le site écrit donc aussi à l'adresse donnée par un robot : le formulaire est un relais vers des tiers.

Les trois exemplaires ne viennent pas de copies cachées : sur la configuration 10185, `OwnerMail` porte une seule adresse, `OwnerMailCC` et `CustomerMailCC` sont vides. Je n'ai pas mesuré laquelle des sept configurations est celle du module 600 ; 10185 est la seule d'identifiant récent, et les trois drapeaux sont les mêmes partout.

Toute requête bien formée est donc enregistrée et expédie jusqu'à deux courriels (propriétaire, expéditeur).

## L'option reCAPTCHA de l'application, lue sur l'arbre servi

Mesures du 19/12 (12:09Z, 12:35Z, 12:39Z, 12:40Z ; lecture seule : trois fichiers de l'application servie, les en-têtes de la page d'accueil, le script public de Google). **Elles corrigient une lecture de web2, retirée** : le gabarit servi porte les deux classes (`class="app-mobius5-recaptcha recaptcha"`), donc le script trouve son élément — activer l'option ne bloque pas les envois pour un décalage de classe.

**Ce que la pose demanderait** : la clef de site et la clef secrète dans les réglages de l'application (lues par `Settings.GoogleRecaptcha.SiteKey` et `.PrivateKey` — aucun réglage n'en porte aujourd'hui), puis l'option `Recaptcha` cochée sur la configuration du formulaire, dans cet ordre : le gabarit lit la clef dès que l'option est cochée (**dérivé**). Deux écritures dans l'application, aucun fichier, aucun recyclage. Retour arrière : décocher l'option.

**Ce que le code fait alors** (**lu**) :

- un envoi sans jeton est refusé **avant tout enregistrement** : la vérification ouvre le contrôleur (lignes 25 à 28), les enregistrements viennent après (lignes 57 et 63). DÉRIVÉ : rien n'est gardé et aucune trace ne reste de la demande ;
- le serveur demande son avis à Google et ne contrôle que le succès et le nom d'hôte : `RecaptchaResponse` n'a pas de score. DÉRIVÉ : un outil qui exécute le JavaScript de la page obtient un jeton et passe, quel que soit son score ;
- si la bibliothèque de Google manque dans le navigateur (pas encore chargée, ou bloquée par un filtre), l'envoi échoue sans message (DÉRIVÉ du script minifié, non essayé).

**Ce qui n'est pas mesuré** :

- si l'outil observé enverrait un jeton, option active. La requête enregistrée ne le dit pas : la clef du jeton est retirée du paquet avant enregistrement (ligne 31), et la page ne la demande pas tant que l'option est décochée ;
- le nom d'hôte : la page est servie sur `www.argumentum.games` (le domaine nu répond 301 vers lui), la clef a été déclarée pour le domaine nu (consigne d'ai-01). Si la comparaison du code échoue, tout envoi est refusé ;
- l'appel de vérification : l'hôte atteint le serveur de Google (200 en 0,4 s sur le script public), mais `siteverify` n'a pas été appelé ;
- l'effet chez un visiteur réel : seul un envoi réel le montre.

La politique de sécurité du contenu est en mode rapport seul (`Content-Security-Policy-Report-Only`) et n'y autorise ni `www.google.com` ni `www.gstatic.com` : elle ne gêne pas l'option aujourd'hui, et devra les autoriser avant d'être appliquée.

**Comparaison.** L'option est le geste le plus léger et arrête tout envoi sans jeton, d'où qu'il vienne. Son effet sur l'outil observé n'est pas établi, et un refus ou un échec de vérification ne laisse aucune trace. La garde maison est plus lourde à poser (quatre fichiers) ; elle refuse les six envois de l'outil mesurés au banc, n'appelle personne, et garde la demande entière de chaque refus.

**Le seul levier sans code contre le relais** est de mettre `CustomerSend` à faux : cela coupe l'envoi vers l'adresse saisie, pas les courriels au propriétaire, et les acheteurs perdent la copie de leur message. Je ne le recommande pas d'ici à ce que le relais soit jugé ; c'est un arbitrage du propriétaire.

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

`python -X utf8 -I tools/2642-w280-pose.py selftest` — `SELFTEST W280: 59/59 OK`.
`python -X utf8 -I tools/test_2642-w280-pose.py` — `BANC VERT` : 29/29 gardes de l'outil retirées l'une après l'autre font rougir le selftest.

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

Un « 400 » seul ne prouve rien : l'outil a lui-même reçu 400 **avec** enregistrement.

1. La page d'accueil répond 200 et porte le champ leurre `name="Website-600"`. Sinon : `retour-arriere --appliquer`.
2. Un envoi dont le leurre est rempli (agent sans guillemets, message en français, expéditeur = l'adresse d'envoi du site) doit recevoir **400 sans corps**, vite. Un 200, ou un 400 avec un corps après plusieurs secondes : la garde n'est pas active, l'envoi a été enregistré — `retour-arriere --appliquer`, et le signaler.
3. Lecture seule en base : une ligne `SystemProtocol` « Refus anti-robot (pot-de-miel) … », aucune entité `ContactSimple` de plus (52).

Coût du témoin si la garde n'est pas active : un enregistrement et jusqu'à deux courriels, adressés au site.

## Ce que la préparation n'établit pas

1. Les règles `pot-de-miel` et `agent-utilisateur` ne peuvent pas être rejouées sur l'historique (champs absents des entités). Elles reposent sur le banc et, pour l'agent, sur le témoin et le journal.
2. `api/FormController.cs` n'est pas compilé hors ligne (dépend de 2sxc et de DNN) ; la garde seule l'est, en C# 5.
3. Que l'application servie relise ces fichiers sans recyclage est **SUPPOSÉ**. Le témoin de pose l'établit ; sinon il faut un recyclage d'application, qui n'est couvert par aucun feu vert.
4. La branche Oqtane (`NETCOREAPP`) n'est ni compilée ni testée.
5. Un spam rédigé en langue naturelle passe. Une règle « envois répétés » n'est pas incluse — suite possible.
6. Défaut annexe, hors de ce grain : le bouton reste actif pendant l'envoi (`src/ts/index.ts`), et une erreur d'envoi ressort après enregistrement. Des visiteurs ont renvoyé le même message — mesuré : sept entités identiques en 2 min 26 s le 20/01/2025, trois le 23/04/2026.

## Demande à ai-01, en forme fermée

1. **Poser la garde : oui / non ?** Recommandation : oui — rien ne protège le formulaire aujourd'hui.
2. **Quelle version :** (a) les trois règles ; (b) sans la règle de l'agent-utilisateur ; (c) le seul champ leurre. Recommandation : (a). Autre voie, à décider par le propriétaire : l'option reCAPTCHA de l'application (clés créées le 19/12, rangées au coffre, non lues par web2) — deux réglages, aucun fichier, retour arrière en décochant ; elle arrête tout envoi sans jeton, pas un outil qui exécute le JavaScript (section ci-dessus).
3. **Un envoi refusé :** (a) une trace dans `SystemProtocol` et un 400, rien d'autre ; (b) enregistré quand même dans le type de contenu, sans courriel. Recommandation : (a).
4. **Si la relecture à chaud ne prend pas :** recycler l'application dans la même fenêtre, oui / non ? À décider avant la pose.
5. **Le défaut annexe (bouton actif, erreur après enregistrement) :** grain séparé, oui / non ? Recommandation : oui, plus tard.

Sans réponse, rien n'est posé ; les prochains envois de l'outil continueront d'être enregistrés et expédiés.
