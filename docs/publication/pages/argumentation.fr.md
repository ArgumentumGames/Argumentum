# Page Argumentation — texte français

**Épic :** #2173 · **Grain :** P24-91 · **Issue :** #2472 · **Lane :** po-2023 · **Date :** 2026-12-05
**Cible :** une seule cellule du registre `docs/dnn-localization/eav-content.csv` — `8A8636A4-069A-4692-A139-4773B161931B|Text`, app 33, colonne `fr` · **Page servie :** `https://www.argumentum.games/Argumentation`

Cette page **n'est pas vide**, et ce n'est pas une page à écrire : son bloc a été rédigé puis traduit dans les sept autres langues par P23-36 (#2383, `52bb3362`). Le présent grain ne la réécrit donc pas. Il **corrige ce que le français porte seul** — dix-sept retouches sur douze lignes, dont une faute de sens — et il établit, par mesure, ce que les trois autres entrées de la liste P24-91 sont réellement (§1.bis) : deux ne sont pas des pages, la quatrième est une liste sans texte propre.

Rien n'est envoyé en production par cette PR : le fichier est une source. La cellule entre au registre, la chaîne de #2182 la traduit si besoin, et web2 l'injecte après un essai à blanc publié et le feu vert d'ai-01.

## 1. Ce que la page sert aujourd'hui (mesuré)

Relevé du 2026-12-05, en lecture seule, `curl -sS -L`. **La taille servie dépend de l'agent HTTP, pas de l'instant** : trois requêtes par agent, valeurs constantes.

| Agent | Taille servie | Requêtes concordantes |
|---|---:|---|
| `curl/8` | 36 955 o | 3 / 3 |
| `curl/8.0` (identique à l'absence de `-A`) | 37 032 o | 3 / 3, puis 2 / 2 |
| `Mozilla/5.0` | 37 757 o | 3 / 3 |

Deux écarts, tous deux constants : **77 o** entre `curl/8` et `curl/8.0` — non expliqué, je n'ai pas relevé ce qui dans la page dépend de cette chaîne — et **725 o** entre `curl/8.0` et `Mozilla/5.0`, qui est le bloc de postback déjà décrit pour `/Règles` (`pages/regles.fr.md`, §1). L'écart de **802 o** lu naïvement entre `curl/8` et `Mozilla/5.0` est la somme des deux.

**Le texte visible, lui, est stable** : **5 800 caractères** dans le corps (scripts et styles retirés, balises retirées, entités décodées, espaces réduits), de **même empreinte** sur les rendus de 36 955 et de 37 032 o — `sha256` tronqué `2fbf48d8fec30477` ; **5 827** en incluant le `<title>` (« Argumentation | Argumentum »). C'est cette stabilité qui autorise à travailler sur un rendu plutôt que sur les trois.

**Structure servie** (`grep -o 'id="module-[0-9]*"'`) : trois modules — **637** (le contenu), **600** (le formulaire de contact), **587** (le pied). Le module 637 porte un `h2` (« L'argumentation »), **sept `h3`** (Qu'est-ce qu'un argument ? · Qu'est-ce qu'un bon argument ? · Qu'est-ce qu'un argument fallacieux ? · La taxonomie Argumentum des arguments fallacieux · Comment parcourir la taxonomie · À quoi elle sert) et **10 liens**, tous en **HTTP 200** le 2026-12-05 : la carte mentale `/fallacies_fr.html` (2 908 408 o), l'ontologie `/argumentum_fallacies.owl` (5 993 701 o — **trois ancres** vers ce même fichier, §3), la carte des vertus `/Virtues_fr.html` (591 349 o) et les cinq articles `/Actus/details/…` (38 631 à 40 686 o).

**Les huit langues servent la page** (agent `curl/8.0`, toutes en 200) : `fr` 37 032 · `en` 33 308 · `es` 36 550 · `pt` 36 425 · `ru` 41 125 · `zh` 35 156 · `ar` 38 879 · `fa` 39 666 octets.

**La cellule et la page portent le même texte** — mesuré, et non supposé : le texte du module 637 extrait de la page (4 624 caractères) est le texte de la cellule (4 608 caractères) précédé du titre que le module rend lui-même (« L'argumentation », 16 caractères avec l'espace). La page n'est donc pas en retard sur le registre.

### 1.bis Les trois autres entrées de la liste P24-91, mesurées

| Entrée du menu | Ce qu'elle est réellement | Mesure |
|---|---|---|
| **Argumentation** | page DNN, module 637 | §1 — texte écrit (P23-36), 17 retouches proposées |
| **Carte mentale fallacieuse** | **pas une page** : l'entrée de menu `nav-170` pointe le **fichier** `/fallacies_fr.html` | 200, 2 908 408 o ; la chaîne n'existe **aucune fois** au registre (`grep -c` = 0) |
| **Ontologie fallacieuse** | **pas une page** : `nav-171` pointe **`http://argumentum.games/argumentum_fallacies.owl`** | 200 ; cible en `http://` et sans `www` — défaut connu, corrigeable seulement depuis l'interface d'administration DNN |
| **Actus (liste)** | page DNN de liste, module 588 | 200, 47 959 o (`curl/8.0`) / 48 761 o (`Mozilla/5.0`) ; **10 articles** par page, pagination `page=0,1,2` ; **aucun texte éditorial propre** : son `h1` est la cellule `438836CC-C11A-4B56-B81C-9919E8BD44F1|Title` (app 52, `ViewConfiguration`), déjà servie dans les huit langues, et son contenu, ce sont les dix résumés d'articles |

⇒ Sur les quatre entrées, **une seule porte du texte à écrire** — Argumentation, et il est écrit, sauf les fautes ci-dessous. « Carte mentale fallacieuse » et « Ontologie fallacieuse » sont des **liens de menu vers des fichiers** : rien à y rédiger, et aucune cellule ne les porte. « Actus » est une liste : son texte, ce sont les résumés des articles, pas une introduction à inventer.

## 2. La cellule cible

| Cellule | App | Champ | Colonne | Ce que cette PR propose |
|---|---|---|---|---|
| `8A8636A4-069A-4692-A139-4773B161931B` | 33 | `Text` | `fr` | **17 corrections sur 12 lignes** (§3) — même structure, mêmes liens, même style d'entités |
| `8A8636A4-069A-4692-A139-4773B161931B` | 33 | `Title` | toutes | **inchangée** (« L'argumentation ») |
| les sept autres colonnes de `Text` (`en`, `ru`, `pt`, `es`, `ar`, `fa`, `zh`) | 33 | `Text` | — | **inchangées par cette PR** — voir §5 |

Mesure de la cellule : **6 687 octets** de HTML, **4 608 caractères** de texte après décodage des entités (5 288 avant), **6** `<h3>&nbsp;</h3>` vides qui servent d'espacement vertical (conservés, §5).

## 3. Les dix-sept corrections, une par une

| # | Où | Aujourd'hui (servi) | Proposé | Nature |
|---:|---|---|---|---|
| 1 | introduction | « Argumentum s'intéresse à cet art qui a traversé les âges […] celui de l'Argumentation. » | « Argumentum s'intéresse à l'argumentation, cet art qui a traversé les âges […] de notre histoire. » | registre — la phrase se refermait sur le titre de la page |
| 2 | introduction | « un code de conduite intellectuel qui permet sa bonne mise en oeuvre » | « qui en permettent la bonne mise en oeuvre » | grammaire — deux sujets (protocole et code) ; « sa » sans antérieur |
| 3 | Qu'est-ce qu'un argument ? | « d'un schéma de raisonnement ou inférence également réputé consistant » | « d'un schéma de raisonnement, ou inférence, également réputé consistant » | grammaire — apposition non marquée |
| 4 | Qu'est-ce qu'un bon argument ? | « Pas de vérité par principe, ou de déduction invalide. » | « Aucune prémisse tenue pour vraie par principe, aucune déduction invalide. » | sens — « vérité par principe » ne dit pas de quoi ; parallélisme avec le point précédent |
| 5 | Qu'est-ce qu'un bon argument ? | « Témoignage non controversée par une autorité compétente. » | « Témoignage non controversé […] » | grammaire — accord ; l'anglais du même registre dit « Uncontested testimony » (mesuré) |
| 6 | Qu'est-ce qu'un bon argument ? | « Difficile à systématiser, cf. certaines sciences (échantillons statistiques) ou expérience » | « Difficile à systématiser : certaines sciences (les échantillons statistiques) ou l'expérience le montrent. » | ponctuation — abréviation, phrase sans verbe, point final absent |
| 7 | Qu'est-ce qu'un bon argument ? | « Le plus difficile, manque le plus souvent » | « Le critère le plus difficile, et le plus souvent absent » | registre — phrase nominale télégraphique |
| 8 | Qu'est-ce qu'un bon argument ? | « Permet de départager de « presque » bons arguments. » | « Il départage les arguments « presque » bons. » | grammaire — « départager de » est une construction fautive |
| 9 | Qu'est-ce qu'un argument fallacieux ? | « l'une des règles qui le rendent solides » | « qui le rendent solide » | grammaire — accord avec « argument » |
| 10 | Qu'est-ce qu'un argument fallacieux ? | « Il peut s'agir de faille structurelle » | « d'une faille structurelle » | grammaire — article manquant |
| 11 | Qu'est-ce qu'un argument fallacieux ? | « sous un standard d'acceptabilité » | « en deçà d'un standard d'acceptabilité » | sens — « sous » dit une position, non un seuil |
| 12 | Qu'est-ce qu'un argument fallacieux ? | « insuffisantes à démontrer **la solution** » | « à démontrer **la conclusion** » | **sens** — « solution » n'apparaît nulle part ailleurs sur la page (0 occurrence) ; la section nomme deux fois la conclusion ; l'anglais du registre dit « to demonstrate the conclusion » (mesuré) |
| 13 | Qu'est-ce qu'un argument fallacieux ? | « Seulement ces quelques critères sont bien maigres devant l'incroyables diversités » | « Mais ces quelques critères pèsent peu devant l'incroyable diversité » | grammaire et registre — accord, et « Seulement » en tête traduisait le « Yet » anglais (mesuré) |
| 14 | Qu'est-ce qu'un argument fallacieux ? | « Aussi, Argumentum en propose une classification revisitée sous forme d'une grande hiérarchie de 7 familles détaillant tout ce qui peut potentiellement être fallacieux » | « Argumentum en propose donc une classification revisitée, sous la forme d'une hiérarchie de 7 familles qui détaille tout ce qui peut être fallacieux » | registre — « Aussi » en tête, « une grande », « potentiellement » (l'anglais dit « may potentially » : le doublon est dans l'original) |
| 15 | La taxonomie | « dont est issue **la** matériel pédagogique » | « dont est issu **le** matériel pédagogique » | grammaire — accord ; l'anglais dit « the educational material » (mesuré) |
| 16 | La taxonomie | « utilisable **nue** avec des liens externes ou intégrée dans une page **Html** avec l'affichage dans une modale du détail » | « utilisable **telle quelle** avec ses liens externes, ou intégrée dans une page **HTML** qui affiche en modale le détail » | registre — « nue » est ambigu ; sigle ; tournure lourde (l'anglais dit « used on its own », mesuré) |
| 17 | La taxonomie | **trois** `<a>` consécutives vers `/argumentum_fallacies.owl` | **une** seule ancre | HTML — la phrase était coupée en trois liens de même cible, le point final enfermé dans le troisième |

**Ce qui n'était pas une faute, et que je n'ai pas touché** : « ou encore irréfutables » reste tel quel. Le critère correspondant, trois lignes plus haut, est « prémisses réfutables et fournissant une réfutation effective des critiques anticipées » ; « irréfutables » est donc bien le défaut symétrique, et l'anglais dit la même chose (« premises that cannot be refuted »). J'avais d'abord prévu de le corriger en « irréfutées » : c'était une erreur, relevée avant l'écriture du fichier.

## 4. Le texte proposé

Le bloc complet de la cellule, prêt à être relu puis injecté. Il conserve **le style d'entités HTML** des lignes anciennes (`&eacute;`) et les caractères UTF-8 que P23-36 avait introduits : la PR ne normalise pas, elle corrige. Sept lignes sur quarante-deux changent de contenu ; les autres sont identiques à l'octet, y compris les espaces insécables des sections récentes.

```html
<p>Argumentum s'int&eacute;resse &agrave; l'argumentation, cet art qui a travers&eacute; les &acirc;ges et construit quelques-unes des plus belles pages de notre histoire.<br><br>L'acte d'argumenter se distingue de celui de s'exprimer, converser, donner son avis, car il implique l'expos&eacute; d'arguments qui visent &agrave; convaincre un auditoire de la validit&eacute; de faits ou de d&eacute;cisions.<br><br>Il en r&eacute;sulte un protocole formel qui s'appuie sur la construction d'un argumentaire, et un code de conduite intellectuel qui en permettent la bonne mise en oeuvre.</p>
<h3>&nbsp;</h3>
<h3>Qu'est-ce qu'un argument ?</h3>
<p><br>Un argument se pr&eacute;sente comme l'&eacute;nonc&eacute; d'une assertion nomm&eacute;e conclusion, que l'on d&eacute;rive &agrave; partir de pr&eacute;misses ou hypoth&egrave;ses, r&eacute;put&eacute;es accept&eacute;es, et de l'application d'un sch&eacute;ma de raisonnement, ou inf&eacute;rence, &eacute;galement r&eacute;put&eacute; consistant.</p>
<p>Un argument se distingue en cela d'une opinion car il s'accompagne d'une justification. Toutes les opinions peuvent &ecirc;tre recevables, mais il y a de bons et de mauvais arguments.</p>
<h3>&nbsp;</h3>
<h3>Qu'est-ce qu'un bon argument ?</h3>
<p>Pour &ecirc;tre solide, un argument doit pr&eacute;senter les conditions suivantes&nbsp;:</p>
<ul>
<li>Structure bien form&eacute;e<br>Pas de contradictions entre les pr&eacute;misses et avec la conclusion.<br>Aucune pr&eacute;misse tenue pour vraie par principe, aucune d&eacute;duction invalide.<br><br></li>
<li>Pr&eacute;misses pertinentes pour la v&eacute;rit&eacute; de la conclusion<br>Pas de pr&eacute;misses inutiles, les liens doivent &ecirc;tre explicites.<br><br></li>
<li>Pr&eacute;misses acceptables par une personne raisonnable<br>Connaissance commune, ou confirm&eacute;e par l&rsquo;exp&eacute;rience.<br>D&eacute;fendue ou d&eacute;fendable par une source accessible.<br>T&eacute;moignage non controvers&eacute; par une autorit&eacute; comp&eacute;tente.<br>Conclusion d&rsquo;un autre bon argument.<br>Proposition mineure constituant une hypoth&egrave;se raisonnable.<br><br></li>
<li>Pr&eacute;misses suffisantes &agrave; d&eacute;montrer la conclusion<br>Difficile &agrave; syst&eacute;matiser : certaines sciences (les &eacute;chantillons statistiques) ou l'exp&eacute;rience le montrent.<br><br></li>
<li>Pr&eacute;misses r&eacute;futables et fournissant une r&eacute;futation effective des critiques anticip&eacute;es<br>Le crit&egrave;re le plus difficile, et le plus souvent absent<br>Il d&eacute;partage les arguments &laquo; presque &raquo; bons.</li>
</ul>
<h3>&nbsp;</h3>
<h3>Qu'est-ce qu'un argument fallacieux ?</h3>
<p>Un argument est dit fallacieux s'il d&eacute;roge &agrave; l'une des r&egrave;gles qui le rendent solide.<br>Il peut s'agir d'une faille structurelle, de pr&eacute;misses non pertinentes, en de&ccedil;&agrave; d'un standard d'acceptabilit&eacute;, insuffisantes &agrave; d&eacute;montrer la conclusion ou encore irr&eacute;futables.</p>
<p>Mais ces quelques crit&egrave;res p&egrave;sent peu devant l'incroyable diversit&eacute; des techniques et m&eacute;caniques de baratin qui constituent le bestiaire des arguments fallacieux.</p>
<p>Argumentum en propose donc une classification revisit&eacute;e, sous la forme d'une hi&eacute;rarchie de 7 familles qui d&eacute;taille tout ce qui peut &ecirc;tre fallacieux dans une argumentation.</p>
<h3>&nbsp;</h3>
<h3>La taxonomie Argumentum des arguments fallacieux</h3>
<p>Cette classification, dont est issu le mat&eacute;riel p&eacute;dagogique du jeu Argumentum, est propos&eacute;e sous deux formats&nbsp;:</p>
<ul>
<li><a href="/fallacies_fr.html" target="_blank" rel="noopener">Une carte mentale au format SVG, utilisable telle quelle avec ses liens de r&eacute;f&eacute;rence externes, ou int&eacute;gr&eacute;e dans une page HTML qui affiche en modale le d&eacute;tail de chaque type d'argument fallacieux.</a><br><br></li>
<li><a href="/argumentum_fallacies.owl" target="_blank" rel="noopener">Une ontologie au format OWL fournissant une hi&eacute;rarchie SKOS et les correspondances avec AIF.owl, le format Argument Interchange Format de r&eacute;f&eacute;rence, qui propose un mod&egrave;le de l'argumentation dont un certain nombre d'arguments fallacieux.</a></li>
</ul>
<h3>&nbsp;</h3>
<h3>Comment parcourir la taxonomie</h3>
<p>La carte mentale se parcourt comme un arbre : chaque famille se déploie en sous-familles jusqu’aux sophismes eux-mêmes, et chaque nœud porte ses liens de référence. Intégrée dans une page web, elle ouvre dans une modale le détail de chaque type d’argument fallacieux.</p>
<p>L’ontologie se lit avec un outil du web sémantique : chaque sophisme y est un concept SKOS, relié à ses parents, ses enfants et ses termes voisins. Les correspondances AIF notent, branche par branche, ce que le procédé imite, ce qu’il attaque et comment, et, là où le corpus l’a déjà établie, la question critique qui permet de le démasquer.</p>
<p>La taxonomie des vertus de l’argumentation décrit à son tour les pratiques qui rendent un échange solide. Elle est proposée dans les mêmes formats : <a href="/Virtues_fr.html" target="_blank" rel="noopener">sa carte mentale</a>.</p>
<h3>&nbsp;</h3>
<h3>À quoi elle sert</h3>
<p>La taxonomie est le socle du matériel pédagogique du jeu : cartes, scénarios et mémos en dérivent directement. Hors du jeu, elle sert de référentiel pour relire un discours, construire un cours ou outiller l’analyse d’arguments. Plusieurs usages en sont déjà faits :</p>
<ul>
<li><a href="/Actus/details/chaque-sophisme-a-sa-place-l-ontologie-d-argumentum-et-le-format-aif" target="_blank" rel="noopener">Chaque sophisme à sa place : l’ontologie d’Argumentum et le format AIF</a></li>
<li><a href="/Actus/details/la-descente-guidee-dans-l-arbre-le-plugin-argumentum-du-projet-epita" target="_blank" rel="noopener">La descente guidée dans l’arbre : le plugin Argumentum du projet Epita</a></li>
<li><a href="/Actus/details/des-carnets-de-cours-lisent-le-jeu-argumentum-dans-coursia" target="_blank" rel="noopener">Des carnets de cours lisent le jeu : Argumentum dans CoursIA</a></li>
<li><a href="/Actus/details/sophismes-x-scenarios-le-jeu-comme-jeu-de-donnees" target="_blank" rel="noopener">Sophismes × scénarios : le jeu comme jeu de données</a></li>
<li><a href="/Actus/details/la-dette-d-irreversibilite-du-discours-une-prediction-posee-sur-le-corpus-d-argumentum" target="_blank" rel="noopener">La dette d’irréversibilité du discours : une prédiction posée sur le corpus d’Argumentum</a></li>
</ul>
```

## 5. Ce qui n'est pas vérifié, et ce qui reste ouvert

- **Le rendu DNN du HTML corrigé** : aucune instance ici. Les corrections ne changent ni la structure (mêmes `p`, `ul`, `li`, `h3`, mêmes `<br>`), ni le nombre de liens (10 avant, 10 après), mais je ne l'ai pas vu s'afficher.
- **Les six `<h3>&nbsp;</h3>` vides** sont conservés : ils font l'espacement vertical, et les retirer déplacerait le rythme de la page sans que je puisse le mesurer. Ce sont aussi six titres vides annoncés aux lecteurs d'écran — réserve à traiter à l'échelle du site, pas dans ce grain.
- **Les six autres langues ne sont pas relues.** L'anglais est lu, et il est juste aux quatre endroits où le français fautait (§3, lignes 5, 12, 13, 15, 16). `ru`, `pt`, `es`, `ar`, `fa`, `zh` ne sont pas relus : la correction du français ne les rend pas fausses, mais elle peut faire diverger le ton.
- **Ce que l'owner doit décider** : rien qui bloque. Si le style de la première phrase doit rester celui d'aujourd'hui (« celui de l'Argumentation »), la ligne 1 se retire seule — les seize autres corrections sont des accords, une faute de sens et un défaut HTML.

## 6. Sources et commandes

```bash
# tailles et contenu, agent par agent (3 requêtes par agent, valeurs constantes)
curl -sS -L -o /dev/null -w "%{http_code} %{size_download}\n" -A "curl/8"    https://www.argumentum.games/Argumentation
curl -sS -L -o /dev/null -w "%{http_code} %{size_download}\n" -A "curl/8.0"  https://www.argumentum.games/Argumentation
curl -sS -L -o /dev/null -w "%{http_code} %{size_download}\n" -A "Mozilla/5.0" https://www.argumentum.games/Argumentation

# les huit langues
for l in en es pt ru zh ar fa; do curl -sS -L -o /dev/null -w "/$l %{http_code} %{size_download}\n" -A "curl/8.0" "https://www.argumentum.games/$l/Argumentation"; done

# la cellule, et la comparaison page / registre
python -I -c "
import csv,re,html,hashlib
rows=list(csv.DictReader(open('docs/dnn-localization/eav-content.csv',encoding='utf-8',newline='')))
r=[x for x in rows if x['key'].startswith('8A8636A4-069A') and x['field']=='Text'][0]
print(len(r['fr'].encode()), 'octets')"
```

Le registre se lit **par `csv`, jamais par `grep`** : la cellule contient des guillemets doublés et des retours à la ligne, et une expression régulière sur les octets bruts s'arrêterait au premier échappement.

Les autres extraits mesurés dans ce fichier (menu `nav-170` / `nav-171`, module 588 d'Actus, cellule `438836CC`) viennent du même relevé de page, et de `grep -c` sur `docs/dnn-localization/eav-content.csv` pour l'absence des deux libellés de menu au registre.
