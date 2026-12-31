# La page « Confidentialité » : ce qu'elle dit, et sur quoi chaque phrase repose (#2829, A01-25)

**31/12/2026, ai-01. Le texte est dans le dépôt. Rien n'est posé sur le site.**

La page servie jusqu'ici est un modèle général, daté du 30/01/2005 jusqu'à ce mois-ci. Elle annonce des
informations « sur votre carte de crédit », des recoupements avec des données démographiques, et un
accord donné du seul fait d'entrer. Elle ne nomme ni Google, ni Brevo, ni Stripe. Le nouveau texte dit
ce que le site garde dans chaque cas, à quoi cela sert, qui d'autre le reçoit et comment le faire
corriger ou effacer. Il est écrit en huit
langues, dans la clé `MESSAGE_PORTAL_PRIVACY.Text` des huit `GlobalResources`. Aucune autre clé ne bouge.

## Quand un service change, la page change

Cette table sert à cela : si la colonne de droite n'est plus vraie, la phrase de gauche est à reprendre
dans les huit langues, avec la date du haut de la page.

| La page dit | Ce qui l'appuie | Nature |
|---|---|---|
| Google Analytics ne compte que les visiteurs d'accord ; réponse gardée 180 jours ; cookies de 400 jours au plus | le bandeau de #2830. **Faux tant qu'il n'est pas posé** | lu dans le modèle du bandeau |
| une copie du message reste sur le site, avec la date et l'adresse IP | `Portals/1/2sxc/MobiusForms5/live/api/FormController.cs`, champs `Timestamp` et `SenderIP` | lu dans le code |
| le formulaire de contact passe par Google reCAPTCHA ; son cookie reste 180 jours | page servie, relevée le 31/12 | mesuré |
| Google, Cloudflare, jsDelivr, GitHub, CDNFonts, Brevo et Facebook reçoivent l'adresse IP | relevés de la politique de sécurité (#2826) | mesuré |
| Brevo garde la liste des abonnés ; Stripe encaisse | formulaire d'abonnement servi ; module de paiement de la boutique. Aucun achat essayé | lu, pas éprouvé |
| inscription possible avec Facebook, Google ou Microsoft | page d'inscription ; aucune inscription essayée | lu, pas éprouvé |
| Brevo peut dire si une lettre a été ouverte | fonctionnement habituel de Brevo ; réglage du compte non ouvert | supposé |
| le numéro de carte n'est pas enregistré chez nous | paiement confié à Stripe ; la base n'a pas été fouillée | supposé |

Trois modules sont dans l'arbre du site **sans être posés sur une page** ; en poser un oblige à reprendre
le texte : l'inscription aux stages (`EventsAndCourses6` : nom, adresse, téléphone, courriel),
l'abonnement Mailchimp (`MobiusForms5`, un service que la page ne nomme pas), les commentaires (`disqus3`).
| l'éditeur, l'hébergeur et leur adresse | mentions légales du site, inchangées | recopié |
| factures gardées dix ans, réponse sous un mois, plainte à la CNIL, accord d'un parent avant 15 ans | la loi | à relire par une personne compétente |

## Ce que la page ne promet pas

Le site n'efface rien tout seul : ni les messages, ni les journaux du serveur. La page donne donc le
critère (« tant que le compte existe », « jusqu'à ce que vous nous demandiez de les effacer ») et aucun
délai que rien n'applique. Le jour où un effacement automatique existera, la page donnera le délai.

## Les liens

Les liens vers les mentions légales et vers le formulaire (page d'accueil) partent de la racine du
site et portent la langue : `/ar/terms` et `/ar/` dans le fichier arabe, `/en/…` dans le fichier
neutre, `/terms` et `/` en français, qui n'a pas de forme préfixée (`/fr/terms` répond 404). Relevé
sur le site le 31/12 par po-2024 : une adresse sans préfixe est servie en français, même juste après
une page arabe. Le jeton `[Portal:FULLURL]`, essayé d'abord, rend le domaine **sans langue** : il
ramenait sept langues sur huit au français. Un lien sans barre initiale casserait à l'adresse longue
de la page (`…/ctl/Privacy/PortalId/1`).

Les gardes `DnnLegal*GuardTests` déduisent ces liens du français : un préfixe oublié ou faux est rouge.

## Poser

1. **Avec le bandeau ou après lui, jamais avant** : la page affirme qu'il existe.
2. Préproduction d'abord. Regarder `/privacy` dans les huit langues, cliquer le lien des mentions
   légales et celui du formulaire : ils doivent garder la langue du lecteur.
3. Production, sur feu vert nommé.
4. **Une montée de DNN réécrit le fichier neutre `GlobalResources.resx`**, donc la page anglaise :
   le reposer après chaque montée (#2815).

## L'ancien contrôle

La suite du grain P24-111 (#2572) lisait l'ancien texte de `/privacy` dans le dépôt. Elle compare
maintenant le rejeu aux empreintes des huit fichiers livrés en décembre, et surveille toujours les
corrections de `/terms`. L'outil `2572-p24-111-typo-portal.py`, lancé sur le dépôt d'aujourd'hui,
refuse d'écrire : c'est attendu.

## Ce qui n'est pas vérifié

- Les liens cliqués depuis la nouvelle page, sur un vrai serveur. Les adresses, elles, répondent :
  `/<langue>/terms` et `/<langue>/` sont servies dans leur langue pour les sept autres langues, et les
  huit accueils portent le formulaire (relevé du 31/12).
- Les traductions n'ont été relues par aucun lecteur natif.
- La valeur juridique du texte : c'est une description honnête du site, pas un avis de juriste.

*ai-01*
