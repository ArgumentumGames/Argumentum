# #2586 — P24-124 : une description propre à chacune des 5 sous-pages, au registre, dans les 8 langues

**Date** : 2026-12-18 · **Grain** : P24-124 (po-2024) · **Issue** : [#2586](https://github.com/ArgumentumGames/Argumentum/issues/2586) · **Contre-revue** : po-2023 (demandée) · **Pose** : web2 (hors de ce grain) · **Passes de la chaîne de #2182** : 18/12, `gpt-5.6-sol`, 5 appels facturés (§ 4)
**Objet** : créer le registre `docs/dnn-localization/page-descriptions.csv` — les descriptions propres aux 5 sous-pages (`/Argumentation`, `/Règles`, `/Téléchargements`, `/Amis`, `/Actus`) dans les 8 langues, 5 rangées, 40 cellules — et le câbler sur la chaîne habituelle : `fr` écrit en séance depuis le texte des pages, 7 traductions par la chaîne de #2182, contre-lecture, contrat hors ligne.
**Ce que ce grain ne fait pas** : aucune écriture en base, aucune écriture sur le site, aucune pose. La pose est celle de web2 (délégation) ; la sonde de clôture de l'issue (`0 écart N12 et N20`) se mesure après elle.

Trace de la chaîne : [`2586-p24-124-chaine-2182/`](2586-p24-124-chaine-2182/) (5 CSV, lecture seule).

---

## 1. État de départ, mesuré

Sonde `tools/2586-seo-sondes.py --routes / /Argumentation /Règles /Téléchargements /Amis /Actus --json <sortie.json>` (lecture seule ; la sonde interroge les 8 langues d'elle-même ; sous Git Bash, `MSYS_NO_PATHCONV=1`, sinon `/Argumentation` devient un chemin Windows), le 18/12 vers 07:40Z :

- **48 mesures** (6 routes — `/` plus les 5 sous-pages — × 8 langues), **48 réponses 200**, une description non vide par page.
- **9 descriptions distinctes** sur 48 pages.
- En `fr`, **2** textes : l'accueil (`/`) porte
  « Argumentum est un jeu de cartes sur l'argumentation et l'apprentissage des arguments fallacieux » (apostrophe droite ; 95 caractères) ;
  les **5 sous-pages** partagent un autre texte, plus ancien :
  « Argumentum est un jeu de cartes d'éducation à l'argumentation et de découverte des arguments fallacieux » (103 caractères).
- Dans les **7 autres langues**, les **6 routes** (accueil compris) portent la description de l'accueil — un seul texte par langue. C'est l'écart **N12, sous-pages** de #2586.

| Langue | Description servie sur les 6 routes (mesuré, 18/12) |
|---|---|
| `en` | Argumentum is a card game about argumentation and learning to spot fallacious arguments |
| `ru` | Argumentum — карточная игра об аргументации, которая учит распознавать софизмы и некорректные аргументы. |
| `pt` | Argumentum é um jogo de cartas sobre argumentação que ensina a reconhecer argumentos falaciosos. |
| `es` | Argumentum es un juego de cartas sobre argumentación que enseña a reconocer argumentos falaces. |
| `ar` | أرغومنتوم لعبة ورق عن الحِجاج وتعلّم اكتشاف الحجج المغالطة. |
| `fa` | آرگومنتوم یک بازی کارتی درباره استدلال‌ورزی و یادگیری تشخیص استدلال‌های مغالطه‌آمیز است. |
| `zh` | Argumentum 是一款卡牌游戏，帮助玩家学习论证，并学会识别谬误论证。 |

### La description de page n'avait pas de registre au dépôt

- L'en-tête de `docs/dnn-localization/eav-content.csv` (679 enregistrements, 108 champs distincts) porte un champ `Description` pour **15** rangées seulement : `Link` (11), `Location` (2), `Person` (1), `ImageMetadata` (1). **Aucune** ne porte la description d'une page.
- `git grep -l "apprentissage des arguments fallacieux"` → 4 fichiers, tous des **exports figés** du 09/10 (`release-validation/exports/DNN-Argumentum-export-app33-2026-10-09/…`) ; les occurrences y sont de la **prose** d'un `Content.Text`, pas une description de page. Les deux phrases servies (`…sur l'argumentation et l'apprentissage…`, `…d'éducation à l'argumentation et de découverte…`) sont **absentes** de `eav-content.csv` et du reste du dépôt suivi (0 fichier).
- Ce que la page servie porte, c'est un `<meta id="MetaDescription" name="description" ...>` dont `DNNPlatform/Default.aspx:10` déclare le skin object (`<meta id="MetaDescription" runat="Server" name="description" Visible="False"/>`) : la description est un réglage de l'onglet DNN, hors dépôt (**dérivé** de l'export et de la page servie ; non lu en base ici).

**Conséquence** : le grain **crée** le registre ; il ne touche pas `eav-content.csv`.

## 2. Le registre créé — `docs/dnn-localization/page-descriptions.csv`

- En-tête : `key,field,fr,en,ru,pt,es,ar,fa,zh`. **5 rangées** (lignes 2 à 6 du fichier ; en-tête en ligne 1), une par sous-page ; `key` = la route canonique servie (avec ses accents : `/Règles`, `/Téléchargements`), `field` = `Description` (déjà admis par l'allowlist `TRANSLATABLE` du traducteur).
- **Sans BOM, sans CR**, 6 LF, UTF-8 ; **7 866 octets**, sha256 `4ed430bd219be9d419593714d4a224dd8e1ad3756e9085573d217316f50c2c5d` (mesuré).
- Cette forme est celle d'une entrée de la chaîne #2182 : `tools/458-eav-translate.py` et `tools/458-eav-counterreview.py` lisent le fichier **sans autre changement** qu'une ligne dans le traducteur (§ 3).

| `key` | fr | en | ru | pt | es | ar | fa | zh |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `/Argumentation` | 157 | 157 | 165 | 157 | 165 | 129 | 145 | 56 |
| `/Règles` | 154 | 145 | 151 | 159 | 165 | 120 | 129 | 54 |
| `/Téléchargements` | 158 | 149 | 158 | 146 | 151 | 123 | 140 | 53 |
| `/Amis` | 158 | 183 | 196 | 171 | 174 | 130 | 181 | 98 |
| `/Actus` | 142 | 143 | 136 | 144 | 152 | 115 | 131 | 50 |

Longueurs en caractères, mesurées sur le registre final.

- **`fr` écrit en séance** depuis le texte **servi** de chaque page (GET lecture seule, 18/12, réponse 200 ; aucun texte recopié de l'ancienne description ni de la description de l'accueil) :
  - `/Argumentation` — l'argumentation et ce qui rend un argument solide, la taxonomie Argumentum en sept familles, la carte mentale et l'ontologie OWL ;
  - `/Règles` — les cinq façons de jouer avec les mêmes cartes, règles/matériel/déroulé de chaque jeu, dont l'école des menteurs ;
  - `/Téléchargements` — versions Print and Play allégée et complète, cartes numériques, affiche A0, carte mentale de la taxonomie ;
  - `/Amis` — Chiasma, Le Drenche, Les Petits Débrouillards : associations et médias qui aident, diffusent et stimulent le projet depuis sa genèse ;
  - `/Actus` — articles de fond, sorties, événements et vidéos sur le jeu, la taxonomie et ses usages.
- Typographie `fr` : apostrophe typographique U+2019, U+00A0 avant `:` (aucune apostrophe droite, aucune espace ordinaire avant `:?!;`) — vérifié par la règle `[typo]` du contrat (règle 6). **Aucune U+202F** : c'est une **mesure** sur le registre (0 occurrence dans `page-descriptions.csv`, 7 866 octets, mesuré le 2026-12-20), pas un contrôle de la règle `[typo]`, qui ne lit pas ce caractère (contre-revue po-2023 du 18/12).
- Chaque `fr` est épinglé par sha256 du texte (16 premiers chiffres) : `/Argumentation` `3949c6058e49ec2b`, `/Règles` `25dd59cb9ee010a6`, `/Téléchargements` `640b679caccedbb1`, `/Amis` `46e594f11efa7556`, `/Actus` `2d9d116eb898b46b`.

## 3. Le traducteur, une ligne : `08f2ada1`

`tools/458-eav-translate.py` listait, en `--dry-run`, `r['app_id']` et `r['content_type']` directement — deux colonnes qu'un registre de descriptions de pages n'a pas. `select()` et `site_terms_for()` les lisaient déjà par `.get`. Le correctif remplace les deux accès de la liste par `r.get(...)`, et documente la nouvelle forme d'entrée dans l'en-tête du fichier (usage + paragraphe « Second input shape (#2586, P24-124) »). Le reste de la chaîne est inchangé.

- `python -I tools/458-eav-translate.py --apps 59 --dry-run --self-test` → **exit 0** (auto-test complet du traducteur, `679 rows, 0 to translate`).
- `MSYS_NO_PATHCONV=1 python -I tools/458-eav-translate.py --in docs/dnn-localization/page-descriptions.csv --dry-run` → `selection: 0 rows, 0 cells` après remplissage (avant : **5 rangées, 35 cellules**).

## 4. Les 35 traductions par la chaîne #2182 — et son coût

Mandat : ligne du pool #458 (P24-124, ai-01) — « 7 traductions par la chaîne de #2182 (`gpt-5.6-sol`), coût dit dans la PR ». `gpt-5.6-sol`, prix publiés appliqués par l'outil : **4 $/MTok** en entrée, **20 $/MTok** en sortie. La clé est lue dans `.keys/openai-key.txt`, jamais imprimée.

| Appel | Cellules | tokens in | tokens out | Coût | Sortie |
|---|---:|---:|---:|---:|---|
| 1. appel-sonde (une rangée, 7 cellules) | 7 | 837 | 322 | 0,0098 $ | `.tmp` — modèle, clé, format |
| 2. passe complète (5 rangées) | 35 | 2 285 | 1 628 | 0,0417 $ | `sortie-chaine.csv` |
| 3. contre-lecture, passe 1 | 35 | 5 536 | 5 656 | 0,1353 $ | `contre-lecture.csv` — 29 OK · 6 FIX · 0 REJECTED |
| 4. contre-lecture, passe 2 | 35 | 5 546 | 3 193 | 0,0860 $ | `contre-lecture-passe2.csv` — 34 OK · 1 FIX |
| 5. contre-lecture, passe 3 (la rangée `/Téléchargements`) | 7 | 1 105 | 962 | 0,0237 $ | `contre-lecture-passe3.csv` — 7 OK · 0 FIX |
| **Total** | | **15 309** | **11 761** | **0,2965 $** | 5 appels facturés |

Coûts = somme des journaux des 5 appels, arrondis au 1/10 000 $ (0,0098 + 0,0417 + 0,1353 + 0,0860 + 0,0237 = 0,2965). Nature : **mesuré** par l'outil (tokens et `spend` imprimés à chaque appel) ; le prix unitaire est celui publié.

Commandes (copies uniquement, le registre n'est jamais écrit en place) :
```
python -I tools/458-eav-translate.py --in docs/dnn-localization/page-descriptions.csv \
    --model gpt-5.6-sol --base https://api.openai.com/v1 --key-path .keys/openai-key.txt \
    --out <copie>
python -I tools/458-eav-counterreview.py --in <copie> --rev 11f4caab \
    --model gpt-5.6-sol --base https://api.openai.com/v1 --key-path .keys/openai-key.txt \
    --out <copie-contre-lecture>
```
(`--rev 11f4caab` = le commit du registre `fr` seul ; `--only 'chargements'` pour la passe 3 : le `é` de `/Téléchargements` ne traverse pas le shell Windows.) Le résultat de la chaîne a été recopié dans le registre, cellules revues appliquées ; `sortie-chaine.csv` garde la sortie brute.

## 5. Contre-lecture, cellules revues, et le trou qu'elle a montré

- **Passe 1** : 29 OK, **6 FIX**, 0 REJECTED. Les 6 FIX (appliqués) : `/Argumentation` `ru` (la contre-lecture retirait un ajout « critères » ; son « логически » a été retiré aussi — ajout absent de la source, règle 5) et `zh` (论点 rendait « argument » par « point ») ; `/Règles` `zh` (畅玩 ajoutait un sens promotionnel) ; `/Téléchargements` `ar` (accusatif duel après نزّل) ; `/Amis` `fa` et `zh` (tournures peu naturelles, coordination fautive de 推广).
- **Passe 2** : 34 OK, **1 FIX** (`/Téléchargements` `ar` : modificateur « Print and Play » mal placé), appliqué ; **passe 3** : la rangée `/Téléchargements` relue → **7 OK**. État final : 34 cellules jugées OK en passe 2, la 35e corrigée puis jugée OK en passe 3.
- **13 cellules revues en séance**, chacune avec sa raison et sa source dans [`cellules-revues.csv`](2586-p24-124-chaine-2182/cellules-revues.csv) (14 lignes : la cellule `ar` de `/Téléchargements` en porte deux) : les **6 FIX** ci-dessus, et **7 cellules** où la sortie de la chaîne divergeait d'un **terme déjà établi au registre EAV** (`eav-content.csv`), que la contre-lecture ne voit pas (elle ne reçoit pas le glossaire EAV) :
  - `/Règles` : titre du jeu « L’école des menteurs » — `en` *The school of liars* (la chaîne écrivait « School for Liars »), `pt` *A escola dos mentirosos* (casse), `es` *La escuela de los mentirosos* (casse), `fa` *مدرسهٔ دروغ‌پردازان* (la chaîne écrivait « مدرسه دروغگوها ») ; le `ru` (Школа лжецов, fléchi en « Школу лжецов ») et le `zh` (说谎者学校) étaient déjà justes. Source : `Game Rule.Title` et `Content.Text`.
  - `/Téléchargements` : libellé « Print and Play » — `ru` *Распечатай и играй* (la chaîne : « версии для самостоятельной печати »), `fa` *چاپ کن و بازی کن*, `zh` “打印即玩” (la chaîne : « 即印即玩 »), `ar` *اطبع والعب* ; `en`, `pt`, `es` gardent « Print and Play » dans les deux versions. Source : `Link.Title` avec « Print and Play ».
- **Le trou mesuré de la chaîne** : `site_terms_for()` tire du dépôt les verbes de légende de la carte mentale et les noms de sophismes de la taxonomie ; il **ne tire pas** les titres de jeux ni les libellés de liens EAV (`Game Rule.Title`, `Link.Title`). D'où 7 cellules divergentes sur 35, rattrapées en séance. **Proposition à la coordination** (non faite ici, hors grain) : étendre `site_terms` aux titres de jeux et libellés de liens du registre EAV, en une passe ultérieure de la chaîne.
- La contre-lecture par `gpt-5.6-sol` n'est pas une lecture indépendante (même modèle que le producteur) ; la contre-revue indépendante est celle de po-2023.

## 6. Le contrat hors ligne — `tools/test_2586-page-descriptions.py`

Stdlib seule, hors ligne, sans artefact. Deux modes :

```
python -I tools/test_2586-page-descriptions.py             # contrat → exit 0
python -I tools/test_2586-page-descriptions.py --self-test # 23 mutants + témoin sain → exit 0
```
Résultats mesurés sur le registre final :
```
contrat : VERT (5 routes x 8 langues, 40 cellules)
auto-test : VERT (23 mutants + témoin sain)
```

Règles (chaque échec nomme sa règle) :
- `[bytes]` — sans BOM, sans CR, 6 lignes, UTF-8, en-tête exact ;
- `[routes]` — les 5 `key` dans l'ordre, `field` = `Description` ;
- `[cell]` — cellule non vide, sans espace en bord (y compris U+00A0), sans `\n\r\t`, sans `<` `>` ;
- `[len]` — `fr` 100–160 caractères, les autres langues 40–200 ;
- `[unique]` — aucun texte en double dans une même langue (les 5 sous-pages ne partagent plus une description) ;
- `[n12]` — aucune cellule n'égale une des 8 descriptions d'accueil mesurées le 18/12 (`HOME`, verbatim dans le test) ni, en `fr`, l'ancien texte commun `OLD_FR_SHARED` ;
- `[typo]` — typographie `fr` (pas d'apostrophe droite, pas d'espace ordinaire avant `:?!;`, pas d'espace après « ni avant ») ;
- `[fr-pin]` — les 5 sha256 `fr` ci-dessus (§ 2) ;
- `[term]` — les termes du registre EAV relus dans `eav-content.csv` : titre du jeu porté par `/Règles` (verbe `en`, `pt`, `es`, `ar`, `fa`, `zh` ; `ru` exclu, fléchi), libellé « Print and Play » porté par `/Téléchargements` dans les 7 langues.

L'auto-test joue 23 mutants (un par défaut injecté, chacun attendu rouge sur la règle nommée) plus un témoin sain qui doit rester vert.

### Révision du 19/12 — réponse à la contre-revue structurelle du 18/12 (CONCERNS, 0 P1 / 0 P2 / 3 P3)

- **P3 1 (casse du titre en fr) — décision déclarée et épinglée.** La cellule `/Règles` fr écrit « … dont l’école des menteurs. » quand `Game Rule.Title` porte « L’école des menteurs ». C'est la typographie française du titre intégré en phrase : l’article initial d’un titre en casse de phrase passe en minuscule à l’intérieur de la phrase ; la majuscule vaut pour une position de titre. La règle 7 porte maintenant ce choix et le contrôle (règle 7, cas `fr`) ; **mutant M23** (« dont L’école ») : rouge sur `[term]`.
- **P3 2 (deux clauses typographiques sans mutant) — corrigé.** Aucune cellule `fr` ne porte de guillemet, et retirer les deux clauses `«`/`»` de la règle 6 laissait l'auto-test vert (reproduit : M21 et M22 échouent sans elles). Deux mutants ajoutés, chacun portant **un seul** des deux défauts : **M21** (`«` suivi d’une espace simple), **M22** (espace simple avant `»`).
- **P3 3 (unicité et N12 par égalité exacte) — déclaré, non élargi.** `[unique]` ne détecte que la copie exacte dans une langue ; `[n12]` ne compare qu'à l'égalité stricte. Suffisant pour le défaut mesuré (cinq sous-pages servant la même description) ; une comparaison approchée ou inter-langues serait une règle nouvelle, à ouvrir avec son propre défaut mesuré.
- **Déclaré aussi** : la règle 6 ne contrôle ni l'espace simple **avant** `«` (asymétrie : 4 clauses — apostrophe droite, espace avant `:?!;`, après `«`, avant `»`) ni U+202F. Aucune cellule `fr` ne porte de guillemet ; la forme retenue est U+00A0 (relevé du registre EAV).
- Mesuré le 19/12 : `contrat : VERT (5 routes x 8 langues, 40 cellules)` ; `auto-test : VERT (23 mutants + témoin sain)` ; sans les deux clauses `«»` : `ROUGE (2)` (M21, M22) ; sans le cas `fr` de la règle 7 : `ROUGE (1)` (M23). Le registre `page-descriptions.csv` n'est pas modifié par cette révision.

## 7. Ce qui n'est pas vérifié

- **La pose** — web2, hors de ce grain : aucune écriture en base ni sur le site. Le registre est prêt à être lu par l'outil de pose ; quel outil la portera est à convenir avec web2.
- **Le rendu servi après pose** et la sonde de clôture (`0 écart N12 et N20` sur les routes principales et les articles, 8 langues) : se mesurent **après** la pose. Ce grain ne les déclare pas acquis ; il ne traite que N12 sous-pages (N12 articles et N20 sont P23-100).
- Que la description soit bien un réglage d'onglet DNN (dérivé de `Default.aspx` et de la page servie, pas lu en base).
- La qualité des 7 traductions au-delà de la contre-lecture du même modèle et des 13 cellules revues : la contre-revue po-2023 a été **faite le 18/12, sur le delta de la PR** (contre-revue structurelle, 3 P3 — réponse et révision du 19/12, § 6) ; une relecture des sept langues par un autre instrument n'a pas été faite.

## 8. Rejeu

```
MSYS_NO_PATHCONV=1 python -I tools/2586-seo-sondes.py --routes / /Argumentation /Règles /Téléchargements /Amis /Actus \
    --json <sortie.json>
python -I tools/test_2586-page-descriptions.py
python -I tools/test_2586-page-descriptions.py --self-test
python -I tools/458-eav-translate.py --apps 59 --dry-run --self-test
MSYS_NO_PATHCONV=1 python -I tools/458-eav-translate.py --in docs/dnn-localization/page-descriptions.csv --dry-run
python -I tools/test_docs-index-contract.py
```
Les empreintes et longueurs se re-mesurent par les règles du contrat.

## 9. Ce que le grain change dans le dépôt

- **Nouveau** : `docs/dnn-localization/page-descriptions.csv` (le registre) ;
- **Nouveau** : `tools/test_2586-page-descriptions.py` (contrat + auto-test), câblé en CI (`python-tools-tests.yml`) ;
- **Modifié** : `tools/458-eav-translate.py` — une ligne `.get` dans la liste du `--dry-run` + paragraphe d'en-tête ;
- **Nouveau** : `docs/dnn-localization/2586-p24-124-chaine-2182/` — la trace de la chaîne (5 CSV) ;
- **Nouveau** : cette fiche ; deux lignes d'index dans `docs/dnn-localization/README.md` (§ 5 et table par slot) ;
- **Non touché** : `eav-content.csv`, `dnn-ui-strings.csv`, tout autre registre.

## 10. Nature des chiffres

| Chiffre | Nature |
|---|---|
| 48 mesures, 48 × 200, 9 descriptions distinctes, `fr` 2 textes / 7 langues 1 texte | **mesuré** (sonde 18/12, JSON conservé en scratch du cycle) |
| 0 occurrence des deux descriptions servies dans le dépôt suivi ; 679 lignes / 15 `Description` dans `eav-content.csv` | **mesuré** (`git grep`, lecture CSV) |
| 5 rangées, 40 cellules, longueurs, sha256, 7 866 octets | **mesuré** (contrat + lecture binaire) |
| 15 309 / 11 761 tokens, 0,2965 $ sur 5 appels | **mesuré** par l'outil (prix publiés 4/20 $ par MTok) |
| 29 OK / 6 FIX → 34 OK / 1 FIX → 7 OK ; 13 cellules revues | **mesuré** (CSV de trace) |
| La description est un réglage d'onglet DNN | **dérivé** (`Default.aspx:10`, page servie) |
