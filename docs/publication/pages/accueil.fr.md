# Accueil du site — texte français

**Épic :** #2173 · **Grain :** P24-83 · **Issue :** #2472 · **Lane :** po-2024 · **Date :** 2026-12-03
**Cible :** app 33 du registre `docs/dnn-localization/eav-content.csv` · **Page servie :** `https://www.argumentum.games/`
**Révisé :** 2026-12-04 — deux corrections de la contre-lecture po-2023 : **treize** profils servis (et non douze), et le titre **servi** du profil n° 3 (§2.2) ; puis seconde lecture du même retour : le doublon n'est exact **qu'en français**, le compte des items se fait par `app-accordion4-title`, et la taille de la page servie varie d'une requête à l'autre ; puis troisième lecture du même retour : « Citoyen concerné » est le **cinquième** profil servi (et non le treizième), le doublon n'est exact qu'au champ `Text` — au champ `Title`, seuls `ru` et `zh` diffèrent — et une désactivation perdrait **7 textes et 2 titres** ; puis quatrième lecture du même retour : la répartition **13 + 2** des items d'accordéon sur la page entière (13 dans le panneau du module 578, 2 dans le module 600 — « Contactez-nous », « Inscription à la Newsletter ») est écrite au §1, et la **taille de la page** y est datée plutôt que présentée comme une mesure stable ; puis lecture du fusionneur (ai-01, c.7411673522) : la correction du texte resté hors de sa balise est étendue aux **cinq autres langues** (35 cellules de plus, **42** au total) et la taille de la page servie **suit l'agent HTTP** — 82 508 o sans agent navigateur, 83 233 o avec — au lieu de « varier d'une requête à l'autre ».

Ce fichier est la source française de la page d'accueil. Il ne part pas en ligne : l'owner le lit, puis le texte entre dans le registre, passe dans la chaîne de traduction de #2182, et web2 l'injecte après un essai à blanc publié et le feu vert d'ai-01. **Le texte des règles et le contenu des cartes ne sont pas touchés** (`AGENTS.md` §7).

## 1. Ce que la page sert aujourd'hui (mesuré)

Relevé du 2026-12-03 sur la page publique, en lecture seule (`curl -sS -L https://www.argumentum.games/`) : **la taille suit l'agent HTTP, pas l'instant** — **82 508 octets** sans agent navigateur (`curl`, `Wget`, `Python-urllib`, `Python-requests` : 9 requêtes sur 9), **83 233 octets** avec (`Mozilla/5.0`, Chrome 131, Firefox 133, HeadlessChrome : 9 sur 9), **82 401 octets** sans `User-Agent` du tout (2 sur 2), et une autre taille encore quand l'URL porte un paramètre (82 754 octets pour `?nocache=t241`, 1 requête ; 81 996 pour celui de po-2023, rapporté) — mesuré le 2026-12-04 en octets bruts du corps HTTP, 21 requêtes. *Corrigé :* une première version écrivait que la taille « n'est pas une mesure stable » (82 431, 82 508 et 83 233 lus comme une variation d'une requête à l'autre). **82 974** est le nombre de **caractères** de la page à agent navigateur (83 233 octets), pas une taille ; **82 431** n'a été revu par aucune des 21 requêtes — il est retiré. **Ce qui ne varie pas**, quel que soit l'agent, est le panneau des profils : **13** items (module 578), mêmes titres, et **15** marqueurs `font-weight: 400;">` sur la page entière :

- une introduction « **Bienvenue** » de **trois phrases**, puis un bouton « Acheter le jeu » ;
- le panneau « **À qui s'adresse Argumentum ?** Cliquez pour en savoir plus : » et **treize** profils d'une à quatre phrases ;
- la liste des Actus, qui relève d'un autre grain.

Trois constats mesurés :

1. **Treize profils servis.** Le panneau du module 578 porte **13** items d'accordéon, comptés par le sélecteur `app-accordion4-title` (13 occurrences dans le panneau) : le compte par `data-accordion-parent` en donne **14**, parce qu'il compte aussi la déclaration de l'option (`"attrParent":"data-accordion-parent"`). Sur la **page entière**, les items se répartissent **13 + 2** : les treize du panneau (module 578) et deux dans le module 600 — « Contactez-nous » et « Inscription à la Newsletter » ; le compte par `data-accordion-parent` y donne **17**, dont **2** déclarations. Le registre porte **quatorze** textes qui commencent par « Vous » : un seul n'est pas servi — `39622E28-…`, **doublon exact en français** de `22735AB5-…` (même titre, même texte, 642 caractères) ; **les sept autres traductions du champ `Text` diffèrent** (en 554/559, ru 557/547, pt 545/544, es 597/601, ar 418/412, fa 499/506, zh 185/185 — pour le chinois, la même longueur mais un contenu différent) ; au champ `Title`, en revanche, `en`, `pt`, `es`, `ar` et `fa` sont **identiques** et seuls `ru` et `zh` diffèrent. `F94D9E30-…` (« Les amis d'Argumentum ») appartient à la page Amis et son texte commence par « Ils » : il n'a jamais fait partie des quatorze. **Le compte par le motif `font-weight: 400;">` trompe** : il en trouve 15 — 3 paragraphes d'introduction et 12 profils — parce que le **cinquième servi**, « Citoyen concerné » (`FB989A3B-…`), ne porte **aucun `<span>`** dans son texte (`<p>Vous essayez de prendre vos responsabilités…`). Un `grep` de ce motif ne peut pas le voir ; le comptage par les items d'accordéon, oui. *(Corrigé le 2026-12-04 après la contre-lecture de la PR.)*
2. **Sept profils sur treize portent leur première lettre hors de sa balise.** Dans le HTML servi, le texte commence par `<p>V<span style="font-weight: 400;">ous…` : le « V » initial est rejeté hors du `<span>` qui porte le reste du mot. C'est un reste de copier-coller. **Le registre porte exactement la même forme dans les six langues qui la portent** — « W » ou « D » ou « Y » en anglais, « В », « С » ou « Х » en russe, « V » ou « Q » en portugais, « ¿Q », « ¿T », « ¿ » ou « C » en espagnol, « 您 » ou « 你 » en chinois ; l'arabe et le perse n'ont pas cette balise dans ces cellules — la correction appartient donc au registre, et elle est faite **dans les 42 cellules** dans cette PR (§3). *Corrigé le 2026-12-04 : la première version ne voyait que la colonne française.*
3. **Deux profils ne parlent pas à leur public.** Le profil « Étudiant ou passionné de philosophie » porte la phrase d'un formateur (« Vous voulez familiariser **vos élèves** à une lecture critique… ») ; et le texte du profil « Formateur, lycéen, jeune adulte » est le même que celui du doublon.

## 2. Les cellules cibles

| Section | Cellule (app 33) | Champ | Ce que cette PR propose |
|---|---|---|---|
| L'introduction | `3D017BC3-9694-4E2B-B86D-6020B293B24D` | `Text` | **réécrite** (§2.1) — le bouton « Acheter le jeu » reste dans la même cellule |
| Le titre du panneau | `CB214139-9A8B-4BA7-939D-EEEC99D6D606` | `Title` | **inchangé** — c'est bien ce texte qui est servi, et non la variante `BEB4C155-…` |
| Les treize profils | voir le tableau du §2.2 | `Title` + `Text` | **garder, réécrire, fusionner ou retirer** — l'owner tranche |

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

L'ordre est celui de la page servie. « Garder » veut dire : le texte est déjà propre à son public, on n'y touche pas (au-delà de la lettre hors balise). « Réécrire » : le texte est générique ou ne parle pas à son public ; la proposition est en §2.3. Les titres sont ceux que la page **sert** ; pour un profil, le registre dit autre chose (note sous le tableau).

| # | Cellule | Titre servi | Proposition |
|---:|---|---|---|
| 1 | `5451FB78-16F8-4653-B602-8890F81439BE` | Amateur de jeux de société, de rôles | **réécrire** — quatre phrases qui racontent le jeu avant de dire ce qu'on y apprend ; à raccourcir |
| 2 | `22735AB5-C812-4F51-8EC6-D6D361F26562` | Formateur, lycéen, jeune adulte | **réécrire** — trois publics en un seul titre ; la proposition sépare l'usage du formateur de celui de l'élève |
| 3 | `89A1007F-D665-4EAE-8BF5-F46D142E1258` | Étudiant ou professionnel du droit | **réécrire** — la phrase porte une coquille (« faire face à aux discours ») et deux questions mal ponctuées ; le titre servi et celui du registre divergent (« du » / « en », note ci-dessous) |
| 4 | `3B1B930B-E312-4D08-96CA-BA9E948BBCA6` | Acteur de théâtre, d'improvisation, metteur en scène | **garder** — le propos est déjà propre à ce public |
| 5 | `FB989A3B-9EB8-476D-8489-646CA3F1EEB1` | Citoyen concerné | **garder** — le propos est propre à son public (démocratie, désinformation), et ce texte ne porte pas de lettre hors balise |
| 6 | `BD9C25CE-07D7-48A8-8D63-C0A1E1F8B9BC` | Étudiant ou passionné de philosophie | **réécrire** — le texte parle à un professeur (« vos élèves »), pas à l'étudiant annoncé par le titre |
| 7 | `A4E2C6C3-6F8C-49F8-AC5A-6E6C274ADF2E` | Étudiant en sciences politiques | **garder** — le propos est propre à ce public |
| 8 | `F26B93ED-F4EF-4DB8-B34A-141FA5E4461A` | Journaliste | **garder** — le propos est propre à ce public |
| 9 | `DF500297-38C0-4817-AC59-EADEE2EA9B60` | Étudiant en sciences cognitives | **garder** — le propos est propre à ce public |
| 10 | `FDC308CB-D254-4BDE-A27F-BFB3C5F79DCE` | Psychologue | **garder** — le propos est propre à ce public ; voir la note sur sa collision avec « Syndicaliste » |
| 11 | `C6429689-9036-43E0-AE71-265661FE5313` | Sociologue | **garder** — le propos est propre à ce public |
| 12 | `0BC8950D-60CD-43C2-B9D1-06A0878F2CBD` | Zététicien | **garder** — le propos est propre à ce public |
| 13 | `8B35E162-3233-4318-923C-6575AE03452D` | Syndicaliste | **garder** — le propos est propre à ce public |

**Deux remarques de la contre-lecture, prises ici.** (1) Le titre du profil n° 3 est celui que la page **sert** : « Étudiant ou professionnel **du** droit » (le HTML porte `&#201;tudiant ou professionnel du droit`), alors que la cellule `Title` du registre dit « **en** droit ». La colonne de ce tableau est donc celle de la page servie ; la divergence entre la base et le registre n'est pas réparée par cette PR (écrire en base appartient à web2), et l'owner peut vouloir aligner l'un sur l'autre. (2) « Psychologue » et « Syndicaliste » partagent leurs **onze premiers mots** — « Vous voulez redonner du pouvoir d'agir aux gens dans leurs rapports … », 68 caractères — avant de diverger : ce n'est pas un défaut de la page, mais une collision que l'owner peut vouloir traiter dans les réécritures.

**Hors page** : `39622E28-…` (doublon **exact en français** de `22735AB5-…` — les sept autres traductions du champ `Text` diffèrent ; au champ `Title`, seuls `ru` et `zh` diffèrent —, jamais servi) est un contenu mort : sa désactivation est une décision de l'owner, et le geste appartient à web2 (base). `F94D9E30-…` (« Les amis d'Argumentum ») est servi sur la page Amis, pas sur l'accueil.

### 2.3 Les quatre textes proposés

**1. Amateur de jeux de société, de rôles** — `5451FB78-16F8-4653-B602-8890F81439BE`

> Vous cherchez un jeu qui ne ressemble pas aux autres ? Argumentum tient du jeu de rôle et de la scène : on y joue des saynètes pour défendre une cause, puis pour démasquer les procédés des autres joueurs. Les règles s'apprennent en une partie, les fous rires viennent vite — et l'on repart en sachant nommer ce qui, dans un discours, cherche à vous convaincre sans preuve.

**2. Formateur, lycéen, jeune adulte** — `22735AB5-C812-4F51-8EC6-D6D361F26562`

> Vous formez un public — classe, atelier, groupe de pairs — et vous cherchez un support qui fasse discuter plutôt que réciter ? Argumentum met les participants en situation : chacun défend une cause, chacun apprend à repérer les sophismes de l'autre. Le jeu sert de prétexte à une séance d'argumentation, et se range en fin d'heure sans laisser de matériel à corriger.

*(Si l'owner préfère garder « lycéen, jeune adulte » comme public distinct, ce profil peut être scindé en deux — le doublon `39622E28-…` fournit la cellule libre.)*

**3. Étudiant ou professionnel en droit** — `89A1007F-D665-4EAE-8BF5-F46D142E1258`

> Vous voulez apprendre l'éloquence autrement qu'en l'apprenant par cœur, et savoir repérer, dans la plaidoirie adverse ou dans une décision, l'argument qui ne tient pas ? Argumentum met en scène des situations burlesques où le raisonnement fautif devient visible : le jeu donne le réflexe avant que le cas réel ne se présente.

**6. Étudiant ou passionné de philosophie** — `BD9C25CE-07D7-48A8-8D63-C0A1E1F8B9BC`

> Vous lisez de la philosophie et voulez aiguiser votre lecture critique — distinguer l'argument de la formule, l'objection de la manœuvre ? Argumentum rend familiers les procédés qui font passer un raisonnement faux pour un raisonnement juste : les textes s'en lisent ensuite avec un œil plus sûr.

## 3. La correction du texte resté hors de sa balise — faite dans cette PR

Les sept profils concernnés — leur cellule `Text`, dans chaque langue qui porte la balise —, mesurés sur le registre et sur la page servie :

| Cellule | Titre |
|---|---|
| `5451FB78-16F8-4653-B602-8890F81439BE` | Amateur de jeux de société, de rôles |
| `89A1007F-D665-4EAE-8BF5-F46D142E1258` | Étudiant ou professionnel en droit |
| `3B1B930B-E312-4D08-96CA-BA9E948BBCA6` | Acteur de théâtre, d'improvisation, metteur en scène |
| `A4E2C6C3-6F8C-49F8-AC5A-6E6C274ADF2E` | Étudiant en sciences politiques |
| `F26B93ED-F4EF-4DB8-B34A-141FA5E4461A` | Journaliste |
| `DF500297-38C0-4817-AC59-EADEE2EA9B60` | Étudiant en sciences cognitives |
| `8B35E162-3233-4318-923C-6575AE03452D` | Syndicaliste |

Le registre porte **quarante-deux cellules** où le texte commence par une lettre — ou, en espagnol, par le « ¿ » d'ouverture — restée **hors** du `<span style="font-weight: 400;">` qui porte le reste du paragraphe :

| Langue | Cellules | Forme (registre, colonne analysée) |
|---|---:|---|
| `fr` | 7 | `<p>V<span style="font-weight: 400;">ous…` |
| `en` | 7 | `<p>W<span …>ould…`, `<p>D<span …>o…`, `<p>Y<span …>ou…` |
| `ru` | 7 | `<p>В<span …>ы…`, `<p>С<span …>читаете…`, `<p>Х<span …>отите…` |
| `pt` | 7 | `<p>V<span …>ocê…`, `<p>Q<span …>uer…` |
| `es` | 7 | `<p>¿Q<span …>uiere…`, `<p>¿T<span …>e…`, `<p>¿<span …>Quieres…`, `<p>C<span …>onoces…` |
| `zh` | 7 | `<p>您<span …>想…`, `<p>你<span …>是否…` |
| `ar`, `fa` | 0 | ces cellules ne portent pas la balise |

La correction déplace ce texte **dans** la balise (`<p>V<span style="font-weight: 400;">ous…` → `<p><span style="font-weight: 400;">Vous…`), **dans ces 42 cellules et nulle part ailleurs** : après correction, la forme n'a plus **aucune** occurrence dans le registre, et le fichier garde sa taille — **1 092 426 octets** avant et après, mesuré sur les blobs git, les 42 remplacements ayant la même longueur ; ses 216 CRLF et ses 5 333 LF sont inchangés.

**Le périmètre, mesuré et non supposé.** Les **128** balises `font-weight: 400;">` du registre suivent toutes un `<p>` : 93 sont bien placées, 31 portent **une** lettre hors d'elles et 4 en portent **deux** (« ¿Q », « ¿T ») — soit **35** cellules défectueuses dans les cinq autres langues, plus les **7** de la colonne française. La sonde `<p>\w<span` n'en voit que **29** : le « ¿ » espagnol n'est pas un caractère de mot (`\w`), et les six cellules qu'elle ne voit pas portent le défaut comme les autres. C'est un invariant de **colonne**, pas de langue (`AGENTS.md` §4 : un invariant sur un champ texte vaut pour les huit colonnes ; le défaut signalé est une sonde, pas un périmètre) ; et une correction typographique ne demande pas d'arbitrage (`AGENTS.md` §7) — elle est faite dans les six langues.

**Attention au motif nu.** Un `grep` du motif sur le fichier **brut** n'en trouve **aucune** : l'échappement CSV y double ses guillemets, la forme brute est `<p>V<span style=""font-weight: 400;"">`. Le compte se fait après analyse CSV, cellule par cellule ; sur le fichier brut, les 128 balises se comptent avec la forme échappée.

Le titre de la rangée `89A1007F-…` de ce tableau est celui du registre (« en droit ») ; la page sert « du droit » (§2.2). C'est une correction typographique : elle ne demande pas d'arbitrage (`AGENTS.md` §7), et elle vaut dans les huit langues le jour où les cellules sont réinjectées.

## 4. Ce qui n'est pas vérifié, et ce que l'owner doit décider

**À décider par l'owner** (rien ne part en ligne sans sa lecture) :

1. L'introduction du §2.1 convient-elle, et dit-elle ce qu'il veut dire de la version 2.0 ?
2. Pour chacun des treize profils : garder, réécrire comme proposé, ou fusionner ? Les quatre textes du §2.3 sont des propositions, pas des décisions.
3. Le doublon `39622E28-…` doit-il être désactivé (geste de web2, base) ? Attention : il est **exact en français seulement** — les sept autres traductions du champ `Text` diffèrent de celle de `22735AB5-…`, et au champ `Title` seuls `ru` et `zh` diffèrent ; une désactivation perdrait **7 textes et 2 titres**.

**Non vérifié par cette lane :**

- **Aucune base n'a été lue ni écrite** : la page publique l'a été en lecture seule, et le registre en lecture locale.
- **Le rendu visuel n'est pas vérifié** : le `div` du bouton « Acheter le jeu » est conservé tel quel dans la cellule proposée, mais son rendu après injection n'est pas mesuré ici.
- **La divergence de titre du profil n° 3** (« du droit » servi, « en droit » au registre) n'est pas réparée ici : la page vient de la base, et l'écriture en base appartient à web2.
- **Les chiffres de la version 2.0 ne sont pas affirmés** : le texte du §2.1 décrit ce qui est servi et téléchargeable sans avancer de nombre de cartes ; si l'owner veut un chiffre, il se mesure puis se date (`AGENTS.md` §4).
- La liste des Actus, le menu et le pied de page ne sont pas traités ici.

## 5. Sources

- Page d'accueil publique, relevée le 2026-12-03 et recontrôlée le 2026-12-04 en lecture seule ; panneau « À qui s'adresse Argumentum ? » (module 578) ; module 600 (« Contactez-nous », « Inscription à la Newsletter »).
- Registre `docs/dnn-localization/eav-content.csv`, app 33 : entité `3D017BC3-…` (« Bienvenue »), `CB214139-…` (titre du panneau), et les quatorze textes qui commencent par « Vous » (aucun ne commence par « On » : 0).
- Règles communes d'écriture : [`docs/publication/articles/README.md`](../articles/README.md).
- Issue #2472 (état et chemin de clôture), Epic #2173.
