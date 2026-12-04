# Les amis d'Argumentum — texte français

**Épic :** #2173 · **Grain :** P24-86 · **Issue :** #2472 · **Lane :** po-2024 · **Date :** 2026-12-04
**Cible :** app 33 (cellule d'introduction) et app 59 (glossaire « Amis »), registre `docs/dnn-localization/eav-content.csv` · **Page servie :** `https://www.argumentum.games/Amis`

Ce fichier est la source française de la page Amis. Il ne part pas en ligne : l'owner le lit, puis le texte entre dans le registre, passe dans la chaîne de traduction de #2182, et web2 l'injecte après un essai à blanc publié et le feu vert d'ai-01. **Le texte des règles et le contenu des cartes ne sont pas touchés** (`AGENTS.md` §7).

## 1. Ce que la page sert aujourd'hui (mesuré)

Relevé du 2026-12-04 sur la page publique, en lecture seule (`curl -sS -L https://www.argumentum.games/Amis`) : **34 365 octets** avec un agent navigateur (`-A "Mozilla/5.0"`), **33 640 octets** avec l'agent par défaut de `curl` — l'écart de **725 octets** est le bloc de postback du site (deux champs cachés `__EVENTTARGET` / `__EVENTARGUMENT`, le script `__doPostBack`, un appel `WebResource.axd` : 3 / 3 / 1 / 1 occurrences avec l'agent navigateur, 0 avec l'autre ; 22 scripts contre 20), **pas** une variation d'une requête à l'autre ; **quatre modules** délimités (604, 597, 587, 600), **1 921 caractères** de texte visible (scripts et styles retirés, balises retirées, entités décodées, espaces réduits), **identiques sur les deux rendus** (même empreinte du texte extrait).

- le module **604** rend le titre **« Les amis d'Argumentum »** et un paragraphe d'introduction ;
- le module **597** rend le glossaire `<div class="app-glossary3">` : l'intitulé **« Annuaire des amis d'Argumentum »**, un index de lettres (**C**, **D**, **P**), puis les entrées ;
- le pied de page (contact, newsletter, réseaux) est porté par les modules 587 et 600 et ne relève pas de ce grain.

| # | Entité (app 59) | Titre servi | Résumé servi (registre, cellule `Summary`) | Ce que l'entrée montre |
|---:|---|---|---|---|
| C | `6CEAD752-8F86-4C1C-BF9F-266FF22236D2` | Chiasma | « Chiasma est une association d'éducation en sciences cognitives qui organise des débats, conférences et ateliers afin de mieux comprendre et expliquer les mécanismes qui sous-tendent la formation et le développement de nos croyances. » | logo cliquable vers `https://www.chiasma.co/` (**HTTP 200** le 2026-12-04) |
| D | `BB66F63A-C403-4DA7-A62D-65BBF2AA418F` | Drenche (le) | « Le Drenche est un journal visant à aider les citoyens à se forger leur opinion. » | logo **sans lien** : aucune cible dans l'entrée |
| P | `3FEDE42F-E494-4BE6-BFB6-08C1CE79F910` | Petits Débrouillards (les) | « Les petits débrouillards sont un réseau national pour l'éducation populaire aux sciences. » | logo cliquable vers `https://www.lespetitsdebrouillards.org/index.php` (**HTTP 200** le 2026-12-04) |

Cinq constats mesurés :

1. **Le registre et la page portent la même liste : trois amis, pas plus.** L'app 59 compte **3 entités `Term`** (champs `Title`, `Summary`, `Details`, plus `UrlKey` et `Abbreviation` vides ou techniques) et **5 cellules `App-Resources`** : le glossaire en sert **les trois, pas une de plus**. Les « 9 termes » que d'autres notes comptent sont **3 termes × 3 champs**, pas neuf amis — l'écart de périmètre est nul.
2. **Le glossaire n'a pas de page de terme.** `https://www.argumentum.games/Amis/chiasma` et `https://www.argumentum.games/Amis/zz-introuvable-2486` rendent **le même contenu visible** que `/Amis` : **1 921 caractères** chacun, les mêmes quatre modules, le même glossaire — aucune ne sert de fiche de terme, aucune ne redirige (HTTP 200 direct). Elles ne diffèrent que dans l'en-tête : la balise `canonical` répercute l'URL demandée, et le bloc des liens `alternate hreflang` des huit langues, présent sur `/Amis`, manque sur la page de terme (33 619 et 33 655 octets, contre 34 365 pour `/Amis`). Le contenu est rendu côté client (`window.appGlossary3.init()`).
3. **Quatre des cinq cellules `App-Resources` ne sont servies nulle part.** `MoreText` (« en savoir plus »), `GoBackText` (« Retour à la liste »), `TermNotFoundTitle` (« Term not found ») et `TermNotFoundText` (« The requested term was not found. ») comptent **0 occurrence** sur les trois URL ci-dessus. Seule `GlossaryMenu` (« Annuaire des amis d'Argumentum ») est visible.
4. **Les deux dernières cellules sont en anglais dans la colonne française** (`Term not found`, `The requested term was not found.`). Elles sont **invisibles aujourd'hui** (constat 2) et le resteraient tant qu'aucune page de terme n'est branchée ; elles ne le deviennent qu'au jour où une fiche de terme est ouverte.
5. **Deux titres portent l'article d'alphabetisation et un résumé écrit le nom en minuscules** : « Drenche (le) », « Petits Débrouillards (les) », et « Les petits débrouillards » dans le résumé. Les titres sont des clés de tri : corriger l'article change la lettre de classement (voir §2).

## 2. Les cellules cibles

| Section | Cellule (app 33 / app 59) | Champ | Ce que cette PR propose |
|---|---|---|---|
| Titre de page | `F94D9E30-C4B6-4A5C-98D1-3C14F369BE50` (app 33) | `Title` | **inchangé** — « Les amis d'Argumentum » |
| Introduction | `F94D9E30-…` (app 33) | `Text` | **inchangée**, ou réécrite (§3.1) — l'owner tranche |
| Intitulé de l'annuaire | `D4D9773B-3131-4656-BF5C-B047E0AE5566` (app 59) | `GlossaryMenu` | **inchangé** — « Annuaire des amis d'Argumentum » |
| C — Chiasma | `6CEAD752-…` | `Title`, `Summary`, `Details` | **inchangés** ; le lien répond (200) |
| D — Drenche | `BB66F63A-…` | `Title` | **« Le Drenche »** si l'owner accepte la nouvelle lettre de classement (§3.2) |
| D — Drenche | `BB66F63A-…` | `Details` | **lien à fournir par l'owner** : l'entrée n'a aujourd'hui qu'un logo sans cible |
| P — Petits Débrouillards | `3FEDE42F-…` | `Title` | **« Les Petits Débrouillards »** si l'owner accepte la nouvelle lettre de classement (§3.2) |
| P — Petits Débrouillards | `3FEDE42F-…` | `Summary` | **capitalisation corrigée** : « Les Petits Débrouillards » (§3.3) |
| P — Petits Débrouillards | `3FEDE42F-…` | `Details` | **inchangé** ; le lien répond (200) |
| Cellules non servies | `D4D9773B-…` (app 59) | `MoreText`, `GoBackText`, `TermNotFoundTitle`, `TermNotFoundText` | **aucun geste** ; les deux dernières sont à traduire **seulement** si une page de terme est branchée (§4, point 6) |
| Nouveaux amis | *(entité `Term` à créer)* | `Title`, `Summary`, `Details` | **l'owner donne les noms**, un résumé et un logo par ami (§4, point 1) |

## 3. Les textes proposés

### 3.1 L'introduction — deux versions

*Version actuelle, laissée telle quelle :*

> Ils nous ont gratifiés de leur bienveillance, depuis la genèse de notre projet ou plus récemment, ils nous aident, ils nous diffusent, ils nous corrigent, ils nous stimulent, les amis d'Argumentum sont une vraie famille.

*Version réécrite, deux phrases :*

> Ils nous ont gratifiés de leur bienveillance, depuis la genèse de notre projet ou plus récemment. Ils nous aident, ils nous diffusent, ils nous corrigent, ils nous stimulent : les amis d'Argumentum sont une vraie famille.

*(La réécriture ne change aucun mot ; elle coupe seulement la phrase en deux, à l'endroit où la virgule unique fait porter quatre propositions coordonnées à la fois.)*

### 3.2 Les titres d'entrée et la lettre de classement

| Actuel | Proposé | Conséquence si l'owner accepte |
|---|---|---|
| « Drenche (le) » | « Le Drenche » | l'entrée passe de la lettre **D** à la lettre **L** : l'index de lettres devient **C**, **L**, **P** au lieu de C, D, P |
| « Petits Débrouillards (les) » | « Les Petits Débrouillards » | l'entrée passe de la lettre **P** à la lettre **L** : l'index devient **C**, **L**, **L**, **P** — deux entrées sous la même lettre |

Les parenthèses sont un artefact d'alphabetisation (le nom est rangé sous son nom propre, pas sous l'article), mais elles sont **visibles par les visiteurs**. L'arbitrage a déjà été posé une fois : l'issue #1924 a statué que l'app 59 est **conservée telle quelle**. Ce grain ne tranche pas à la place de l'owner : il mesure la conséquence, qui n'est pas neutre — corriger les deux titres **déplace deux entrées de lettre**.

### 3.3 Le résumé des Petits Débrouillards

*Actuel :* « Les petits débrouillards sont un réseau national pour l'éducation populaire aux sciences. »

*Proposé :* « Les Petits Débrouillards sont un réseau national pour l'éducation populaire aux sciences. »

*(Le nom propre s'écrit avec une majuscule ; le résumé est le seul endroit du site où il ne le fait pas. Correction typographique, sans changement de sens.)*

## 4. Ce qui n'est pas vérifié, et ce que l'owner doit décider

**À décider par l'owner** (rien ne part en ligne sans sa lecture) :

1. **La liste des amis.** Trois aujourd'hui. Quels amis ajouter, pour chacun : le nom, une phrase de résumé, un logo et un lien. Cette lane n'invente ni nom ni lien.
2. **Les articles « (le) » / « (les) »** : est-ce que le titre servi doit porter l'article d'alphabetisation devant le visiteur, au prix d'une lettre de classement qui change (§3.2) ?
3. **Le lien du Drenche** : l'entrée n'affiche qu'un logo, sans cible. L'owner donne l'adresse, ou confirme que l'absence de lien est voulue.
4. **La capitalisation de « Petits Débrouillards »** dans le résumé (§3.3).
5. **L'introduction** : version actuelle ou version réécrite (§3.1) ?
6. **Une page de terme par ami, ou non.** Tant qu'elle n'existe pas, quatre cellules de l'app 59 sont inobservables et les deux messages d'erreur sont en anglais dans la colonne française. Si l'owner veut un jour une page par ami, ces quatre cellules sont à traduire en même temps que la page est branchée.
7. **Le titre de l'annuaire** : la page porte deux titres voisins — « Les amis d'Argumentum » (module 604) et « Annuaire des amis d'Argumentum » (module 597). Les garder tous les deux, ou n'en garder qu'un ?

**Non vérifié par cette lane :**

- **Aucune base n'a été lue ni écrite** : la page publique l'a été en lecture seule, le registre en lecture locale. L'injection et la publication appartiennent à web2.
- **Le rendu après injection n'est pas mesuré** : la mise en page des entrées (logo, lien, index de lettres) n'est pas vérifiée ici ; le classement sous la lettre dépend du tri du glossaire, que je n'ai pas testé.
- **Les sept autres langues ne sont pas servies ici.** Le registre porte les traductions de l'app 59 (sept langues, 98 cellules écrites le 2026-10-24) et celles de l'introduction (app 33) ; **leur rendu n'a été mesuré que sur la version française** de ce grain.
- **Les liens externes ont été testés le 2026-12-04** (`chiasma.co` et `lespetitsdebrouillards.org` répondent 200) ; un lien qui répond aujourd'hui peut ne plus répondre demain.

## 5. Sources

- Page Amis publique, relevée le 2026-12-04 en lecture seule ; les deux URL de terme (`/Amis/chiasma`, `/Amis/zz-introuvable-2486`) relevées le même jour ; les deux liens externes testés le même jour.
- Registre `docs/dnn-localization/eav-content.csv` : app 59 (4 entités : 1 `App-Resources`, 3 `Term`) et app 33 (cellule `F94D9E30-C4B6-4A5C-98D1-3C14F369BE50`).
- [`458-24b-4-app59-injection-2026-10-24.md`](../../dnn-localization/458-24b-4-app59-injection-2026-10-24.md) — l'injection des 98 cellules de l'app 59 et les deux constats repris ici (articles, instruments).
- [`2398-compilation-glossary3-2026-11-28.md`](../../dnn/2398-compilation-glossary3-2026-11-28.md) — le module 597 de `/Amis` et sa compilation 2sxc.
- [`131-apps-2sxc-servees-2026-11-30.md`](../../dnn/131-apps-2sxc-servees-2026-11-30.md) — le glossaire rendu par un module, et non par une feuille de style.
- Règles communes d'écriture : [`docs/publication/articles/README.md`](../articles/README.md).
- Issue #2472 (état et chemin de clôture), Épic #2173.
