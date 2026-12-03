# Accueil du site — texte français

**Épic :** #2173 · **Grain :** P24-83 · **Issue :** #2472 · **Lane :** po-2024 · **Date :** 2026-12-03
**Cible :** app 33 du registre `docs/dnn-localization/eav-content.csv` · **Page servie :** `https://www.argumentum.games/`

Ce fichier est la source française de la page d'accueil. Il ne part pas en ligne : l'owner le lit, puis le texte entre dans le registre, passe dans la chaîne de traduction de #2182, et web2 l'injecte après un essai à blanc publié et le feu vert d'ai-01. **Le texte des règles et le contenu des cartes ne sont pas touchés** (`AGENTS.md` §7).

## 1. Ce que la page sert aujourd'hui (mesuré)

Relevé du 2026-12-03 sur la page publique, en lecture seule (`curl -sS -L https://www.argumentum.games/`, 83 233 octets) :

- une introduction « **Bienvenue** » de **trois phrases**, puis un bouton « Acheter le jeu » ;
- le panneau « **À qui s'adresse Argumentum ?** Cliquez pour en savoir plus : » et **douze** profils d'une à quatre phrases ;
- la liste des Actus, qui relève d'un autre grain.

Trois constats mesurés :

1. **Douze profils, pas treize.** Le registre porte quatorze textes qui commencent par « Vous » ou « On » : deux ne sont pas sur l'accueil — `39622E28-…` est un **doublon** exact de `22735AB5-…` (même titre, même texte, 642 caractères), et `F94D9E30-…` (« Les amis d'Argumentum ») appartient à la page Amis. Le panneau affiche donc **12** profils servis (`grep -c 'font-weight: 400;">'` → 15 = 3 paragraphes d'introduction + 12 profils).
2. **Sept profils sur douze portent un « V » hors de sa balise.** Dans le HTML servi, le texte commence par `<p>V<span style="font-weight: 400;">ous…` : le « V » initial est rejeté hors du `<span>` qui porte le reste du mot. C'est un reste de copier-coller. **Le registre porte exactement la même forme** — la correction appartient donc au registre, et elle est faite dans cette PR (§3).
3. **Deux profils ne parlent pas à leur public.** Le profil « Étudiant ou passionné de philosophie » porte la phrase d'un formateur (« Vous voulez familiariser **vos élèves** à une lecture critique… ») ; et le texte du profil « Formateur, lycéen, jeune adulte » est le même que celui du doublon.

## 2. Les cellules cibles

| Section | Cellule (app 33) | Champ | Ce que cette PR propose |
|---|---|---|---|
| L'introduction | `3D017BC3-9694-4E2B-B86D-6020B293B24D` | `Text` | **réécrite** (§2.1) — le bouton « Acheter le jeu » reste dans la même cellule |
| Le titre du panneau | `CB214139-9A8B-4BA7-939D-EEEC99D6D606` | `Title` | **inchangé** — c'est bien ce texte qui est servi, et non la variante `BEB4C155-…` |
| Les douze profils | voir le tableau du §2.2 | `Title` + `Text` | **garder, réécrire, fusionner ou retirer** — l'owner tranche |

Ce qui n'est pas dans cette PR : le contenu de la liste des Actus, le menu, le pied de page, et les textes des pages Téléchargements, Règles, Acheter le jeu et Amis (P24-84 à P24-86).

### 2.1 L'introduction, proposée

> Argumentum est un jeu de cartes qui apprend à reconnaître les arguments trompeurs — les sophismes — en jouant.
>
> Une partie est une suite de scènes. À chaque tour, un joueur tient le rôle du **baratineur**, un autre celui de l'**interlocuteur**, les autres forment le **public** ; un scénario tiré au hasard donne la situation, et la scène se joue. On apprend sans s'en apercevoir : à force de défendre une cause par des arguments douteux puis de les démasquer, les procédés deviennent familiers — et reconnaissables ailleurs, dans un débat, un article, une réunion.
>
> La version 2.0 rassemble le jeu en huit langues, un second paquet de cartes consacré aux vertus de l'argumentation, et les fichiers qui permettent d'y jouer sans la boîte : cartes à imprimer, affiche, cartes numériques. Le corpus lui-même — la taxonomie des sophismes et celle des vertus — est publié dans un dépôt public, avec les cartes mentales qui le dessinent et une ontologie qui le rend lisible par une machine.
>
> Sur ce site, vous pouvez lire les règles, télécharger les fichiers, explorer la carte mentale des sophismes dans votre langue, et suivre les actualités du projet.

*(Le bouton « Acheter le jeu » et le bloc `div` qui le porte restent tels quels, à la fin de la cellule.)*

### 2.2 Le panneau des profils — proposition, profil par profil

L'ordre est celui de la page servie. « Garder » veut dire : le texte est déjà propre à son public, on n'y touche pas (au-delà du « V »). « Réécrire » : le texte est générique ou ne parle pas à son public ; la proposition est en §2.3.

| # | Cellule | Titre servi | Proposition |
|---:|---|---|---|
| 1 | `5451FB78-16F8-4653-B602-8890F81439BE` | Amateur de jeux de société, de rôles | **réécrire** — quatre phrases qui racontent le jeu avant de dire ce qu'on y apprend ; à raccourcir |
| 2 | `22735AB5-C812-4F51-8EC6-D6D361F26562` | Formateur, lycéen, jeune adulte | **réécrire** — trois publics en un seul titre ; la proposition sépare l'usage du formateur de celui de l'élève |
| 3 | `89A1007F-D665-4EAE-8BF5-F46D142E1258` | Étudiant ou professionnel en droit | **réécrire** — la phrase porte une coquille (« faire face à aux discours ») et deux questions mal ponctuées |
| 4 | `3B1B930B-E312-4D08-96CA-BA9E948BBCA6` | Acteur de théâtre, d'improvisation, metteur en scène | **garder** — le propos est déjà propre à ce public |
| 5 | `BD9C25CE-07D7-48A8-8D63-C0A1E1F8B9BC` | Étudiant ou passionné de philosophie | **réécrire** — le texte parle à un professeur (« vos élèves »), pas à l'étudiant annoncé par le titre |
| 6 | `A4E2C6C3-6F8C-49F8-AC5A-6E6C274ADF2E` | Étudiant en sciences politiques | **garder** — le propos est propre à ce public |
| 7 | `F26B93ED-F4EF-4DB8-B34A-141FA5E4461A` | Journaliste | **garder** — le propos est propre à ce public |
| 8 | `DF500297-38C0-4817-AC59-EADEE2EA9B60` | Étudiant en sciences cognitives | **garder** — le propos est propre à ce public |
| 9 | `FDC308CB-D254-4BDE-A27F-BFB3C5F79DCE` | Psychologue | **garder** — le propos est propre à ce public |
| 10 | `C6429689-9036-43E0-AE71-265661FE5313` | Sociologue | **garder** — le propos est propre à ce public |
| 11 | `0BC8950D-60CD-43C2-B9D1-06A0878F2CBD` | Zététicien | **garder** — le propos est propre à ce public |
| 12 | `8B35E162-3233-4318-923C-6575AE03452D` | Syndicaliste | **garder** — le propos est propre à ce public |

**Hors page** : `39622E28-…` (doublon exact de `22735AB5-…`, jamais servi) est un contenu mort — sa désactivation est une décision de l'owner, et le geste appartient à web2 (base).

### 2.3 Les quatre textes proposés

**1. Amateur de jeux de société, de rôles** — `5451FB78-16F8-4653-B602-8890F81439BE`

> Vous cherchez un jeu qui ne ressemble pas aux autres ? Argumentum tient du jeu de rôle et de la scène : on y joue des saynètes pour défendre une cause, puis pour démasquer les procédés des autres joueurs. Les règles s'apprennent en une partie, les fous rires viennent vite — et l'on repart en sachant nommer ce qui, dans un discours, cherche à vous convaincre sans preuve.

**2. Formateur, lycéen, jeune adulte** — `22735AB5-C812-4F51-8EC6-D6D361F26562`

> Vous formez un public — classe, atelier, groupe de pairs — et vous cherchez un support qui fasse discuter plutôt que réciter ? Argumentum met les participants en situation : chacun défend une cause, chacun apprend à repérer les sophismes de l'autre. Le jeu sert de prétexte à une séance d'argumentation, et se range en fin d'heure sans laisser de matériel à corriger.

*(Si l'owner préfère garder « lycéen, jeune adulte » comme public distinct, ce profil peut être scindé en deux — le doublon `39622E28-…` fournit la cellule libre.)*

**3. Étudiant ou professionnel en droit** — `89A1007F-D665-4EAE-8BF5-F46D142E1258`

> Vous voulez apprendre l'éloquence autrement qu'en l'apprenant par cœur, et savoir repérer, dans la plaidoirie adverse ou dans une décision, l'argument qui ne tient pas ? Argumentum met en scène des situations burlesques où le raisonnement fautif devient visible : le jeu donne le réflexe avant que le cas réel ne se présente.

**5. Étudiant ou passionné de philosophie** — `BD9C25CE-07D7-48A8-8D63-C0A1E1F8B9BC`

> Vous lisez de la philosophie et voulez aiguiser votre lecture critique — distinguer l'argument de la formule, l'objection de la manœuvre ? Argumentum rend familiers les procédés qui font passer un raisonnement faux pour un raisonnement juste : les textes s'en lisent ensuite avec un œil plus sûr.

## 3. La correction du « V » — faite dans cette PR

Les sept cellules concernées, mesurées sur le registre et sur la page servie :

| Cellule | Titre |
|---|---|
| `5451FB78-16F8-4653-B602-8890F81439BE` | Amateur de jeux de société, de rôles |
| `89A1007F-D665-4EAE-8BF5-F46D142E1258` | Étudiant ou professionnel en droit |
| `3B1B930B-E312-4D08-96CA-BA9E948BBCA6` | Acteur de théâtre, d'improvisation, metteur en scène |
| `A4E2C6C3-6F8C-49F8-AC5A-6E6C274ADF2E` | Étudiant en sciences politiques |
| `F26B93ED-F4EF-4DB8-B34A-141FA5E4461A` | Journaliste |
| `DF500297-38C0-4817-AC59-EADEE2EA9B60` | Étudiant en sciences cognitives |
| `8B35E162-3233-4318-923C-6575AE03452D` | Syndicaliste |

Le registre porte sept fois la forme `<p>V<span style="font-weight: 400;">ous…` ; la correction la remplace par `<p><span style="font-weight: 400;">Vous…`, **dans ces sept cellules et nulle part ailleurs** (le motif n'apparaît que sept fois dans le fichier, mesuré en binaire). C'est une correction typographique : elle ne demande pas d'arbitrage (`AGENTS.md` §7), et elle vaut dans les huit langues le jour où les cellules sont réinjectées.

## 4. Ce qui n'est pas vérifié, et ce que l'owner doit décider

**À décider par l'owner** (rien ne part en ligne sans sa lecture) :

1. L'introduction du §2.1 convient-elle, et dit-elle ce qu'il veut dire de la version 2.0 ?
2. Pour chacun des douze profils : garder, réécrire comme proposé, ou fusionner ? Les quatre textes du §2.3 sont des propositions, pas des décisions.
3. Le doublon `39622E28-…` doit-il être désactivé (geste de web2, base) ?

**Non vérifié par cette lane :**

- **Aucune base n'a été lue ni écrite** : la page publique l'a été en lecture seule, et le registre en lecture locale.
- **Le rendu visuel n'est pas vérifié** : le `div` du bouton « Acheter le jeu » est conservé tel quel dans la cellule proposée, mais son rendu après injection n'est pas mesuré ici.
- **Les chiffres de la version 2.0 ne sont pas affirmés** : le texte du §2.1 décrit ce qui est servi et téléchargeable sans avancer de nombre de cartes ; si l'owner veut un chiffre, il se mesure puis se date (`AGENTS.md` §4).
- La liste des Actus, le menu et le pied de page ne sont pas traités ici.

## 5. Sources

- Page d'accueil publique, relevée le 2026-12-03 en lecture seule ; panneau « À qui s'adresse Argumentum ? ».
- Registre `docs/dnn-localization/eav-content.csv`, app 33 : entité `3D017BC3-…` (« Bienvenue »), `CB214139-…` (titre du panneau), et les quatorze textes qui commencent par « Vous » ou « On ».
- Règles communes d'écriture : [`docs/publication/articles/README.md`](../articles/README.md).
- Issue #2472 (état et chemin de clôture), Epic #2173.
