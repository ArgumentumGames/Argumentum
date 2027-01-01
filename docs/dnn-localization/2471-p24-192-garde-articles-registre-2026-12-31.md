# P24-192 (#2471) — le contrat entre les articles du dépôt et le registre, l'épingle par cellule, et les trois bornes de la règle d'URL

**Lane** : po-2024 (`myia-po-2024:Argumentum`) · **Date** : 2026-12-31 · **Issue** : #2471 (pool #458) · **Portée** : `tools/test_2471-p24-192-articles-registre.py` (nouveau), `tools/458-eav-translate.py` (bloc de contrôles), `tools/2495-six-pages-fr-check.py` (ré-épinglage d'un digest), `docs/dnn-localization/eav-content.csv` (une cellule chinoise), `.github/workflows/python-tools-tests.yml` (un job). **Aucun appel payant, aucune sonde HTTP, aucune écriture sur le site.**
**Origine du grain** : le pool d'ai-01 du 29/12 sur #2471 — « une épingle par cellule, et un contrat entre les articles du dépôt et la colonne `fr` », « les trois bornes que ta fiche de #2768 signale : adresse sans protocole, hôte sans `www`, casse de la langue » — et, dans le même message, la cellule chinoise de l'article 6.

Tous les chiffres sont **mesurés** le 31/12 sur ce siège, sauf mention RAPPORTÉ.

## En bref

- **Ce que le grain change** : (1) une **garde** à deux règles qui lie les neuf articles du dépôt à la colonne `fr` du registre et qui épingle **une par une** les 294 cellules traduites des 14 entités `News` de l'application 52 ; (2) **quatre contrôles inverses** ajoutés à l'auto-test de la règle d'URL, qui épinglent les **trois bornes** que la fiche de #2768 signalait comme ni prouvées ni corrigées ; (3) **une cellule chinoise** du registre, dont le titre d'article passe des guillemets `“ ”` aux chevrons `《 》` (demande d'ai-01 du 29/12) ; (4) le **ré-épinglage** du digest des colonnes hors `fr`, que (3) déplace.
- **Ce qui est vert** : la garde (auto-test 23 contrôles, puis VERT sur le dépôt : 9 articles, 294 cellules épinglées) ; l'auto-test de la règle d'URL (25 → **29** contrôles, exit 0) ; les six suites CI jouées ; le contrat du registre (685 enregistrements, VERT).
- **Ce qui est nouveau, en preuve** : les trois bornes sont **épinglées**, chacune par un contrôle nommé ; quatre mutants qui élargissent la règle sont **rouges** sur l'outil du grain et **verts** sur la base `cfc40143` — le VERT de la base est la preuve que le contrôle manquait.
- **Ce que le grain ne fait pas** : il ne corrige pas les bornes (il les prouve), il ne traduit rien, il n'appelle aucune clé, il ne touche pas au site, et les **deux témoins de po-2023 sur #2766** ne sont pas de son ressort : ils portent sur la garde du grain **P24-188** (fusionné le 28/12), et ai-01 les a renvoyés « à reprendre dans un autre grain ».

## 1. Le contrat : ce qu'un article du dépôt doit être dans le registre

### 1.1 La correspondance, mesurée

Les neuf articles de `docs/publication/articles/` (fichiers `<n>-<slug>.fr.md`) et les cellules du registre (`docs/dnn-localization/eav-content.csv`, application 52, type `News`) se correspondent ainsi :

| Ce qui est dans l'article du dépôt | Ce qui est dans le registre |
|---|---|
| la ligne `# …` (le titre) | la cellule `Title` |
| le premier paragraphe (le chapô) | la cellule `Teaser` |
| le reste — légende comprise — | la cellule `Content` (HTML) |

Les neuf entités de l'application 52 qui portent ces neuf textes sont : `D6A2A0CF…` (1), `39355C1D…` (2), `F2D87598…` (3), `84094BAE…` (4), `3F913BF3…` (5), `8EC968E1…` (6), `2E10F534…` (7), `B9492027…` (8), `8241F383…` (9). L'entité est retrouvée par l'égalité de son `Title` avec le titre du dépôt : un article sans entité, ou une entité sans article, est un défaut nommé.

La comparaison se fait **en jetons de texte visible**, après réduction des deux markups (markdown d'un côté, HTML de l'autre) à ce qu'un lecteur voit : titres de section, listes, citations, séparateurs de tableau, fences de code, liens et images disparaissent ; `*` disparaît, `_` non (il porte des noms de fichiers) ; les espaces insécables valent un espace. C'est cette réduction qui rend la comparaison possible — et c'est sa limite, dite plus bas.

**Mesuré** : les neuf articles sont **aujourd'hui** en phase avec la colonne `fr` — aucun écart de jeton sur les 9 × 3 champs. La règle n'est donc pas un constat de dérive : elle **verrouille** un état qui tient, et le rouge qu'elle produira demain nommera l'article et le champ.

### 1.2 L'épingle par cellule

Les 294 cellules traduites (42 clés × 7 langues) des 14 entités `News` de l'application 52 n'étaient nommées nulle part : le contrat du registre (`tools/2495-six-pages-fr-check.py`) les couvre d'un **seul digest agrégé** (`DIGEST_OTHER`), où une dérive serait absorbée à la première ré-épingle — c'est-à-dire **sans témoin** au moment où elle naît. La règle 2 de la garde épingle **chaque cellule** par son `sha256[:16]` : un écart nomme la cellule fautive (`GUID|Field|langue`), pas un digest à recalculer.

## 2. La garde : `tools/test_2471-p24-192-articles-registre.py`

Trois sorties : `0` VERT, `1` ROUGE (un écart par ligne), `2` **instrument sans verdict** (registre illisible, colonne absente) — jamais « rien à signaler ».

| Règle | Ce qu'elle vérifie | Sortie rouge, mesurée |
|---|---|---|
| 1 — le contrat | pour chaque article du dépôt, la cellule `fr` de l'entité correspondante porte le même texte | `9-version-2.fr.md : Content — la colonne \`fr\` ne porte pas le texte du dépôt (533 jetons dans le registre, 535 dans le dépôt ; premier écart : « et » contre « 2.0 » (jeton 421))` |
| 1 — les adresses | les adresses des liens, champ par champ et dans l'ordre : le texte d'un lien peut rester le même quand son adresse change | `6-ict-strate-discours.fr.md : Content — les adresses des liens ne sont pas celles du dépôt (11 dans le registre, 11 dans le dépôt ; premier écart : « https://…/CoursIA-v2 » contre « https://…/CoursIA » (jeton 0))` |
| 1 — le nombre d'articles | le dépôt porte les neuf articles attendus : un article retiré du dépôt est un écart, pas un silence | `le dépôt porte 8 article(s) ; 9 attendu(s)` |
| 2 — l'épingle | chaque cellule traduite porte l'empreinte attendue | `8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF\|Content\|zh : empreinte d14a791ee2f3aeae (attendue 7f6efc3fb72b6470)` |
| 2 — la couverture | les cellules du registre et les épingles se répondent dans les deux sens : une entité `News` neuve n'entre pas sans bruit | `11111111-2222-3333-4444-555555555555\|Title : cellule du registre sans épingle` |

Les messages ci-dessus sont **la sortie mesurée d'un contrôle négatif** : des fautes injectées dans une **copie hors dépôt** du registre et du dépôt (le dépôt lui-même n'a jamais été touché). Le banc rouge de la garde **nomme** les fautes ; c'est le contrôle qui manque si la garde est désarmée, pas un « le banc est rouge ».

L'auto-test joue **23 contrôles** sur données synthétiques : vert au départ ; rouge sur un `Teaser` divergent, sur un `Content` divergent, sur un article sans entité, sur un article sans titre, sur un article **retiré du dépôt**, sur une **adresse de lien** changée, sur une cellule traduite déplacée, sur une épingle périmée, sur une cellule absente, sur une **cellule sans épingle** ; **instrument sans verdict** sur un registre sans la colonne `fr` et sur un registre illisible ; et quatre équivalences de normalisation (fence, citation, séparateur de tableau, insécable) plus trois contrôles de forme des épingles.

**Commandes** :

```bash
python -I -X utf8 tools/test_2471-p24-192-articles-registre.py --self-test   # auto-test : VERT (23 contrôles)
python -I -X utf8 tools/test_2471-p24-192-articles-registre.py                # garde : VERT (articles : 9 ; cellules épinglées : 294)
```

Le job CI `p24-192-articles-registre` (`python-tools-tests.yml`, slot 86) joue **les deux** : un vert de l'un ne prouve pas l'autre.

**Condition de lecture des empreintes** : la règle 2 hache les **octets de la valeur** tels que le fichier est lu sur le disque — la même convention que le digest du contrat 2495. Le blob du registre fait 1 239 795 octets et la CI (Linux, `core.autocrlf=false`) le relit octet pour octet ; un poste Windows qui **bascule les fins de ligne** au checkout (216 CRLF à l'intérieur de cellules citées) relirait d'autres octets et la règle 2 rougirait à tort. La règle 1, elle, compare des jetons et ne dépend pas de la machine.

## 3. Les trois bornes de `_norm_url`, épinglées

La fiche de #2768 (§ 4) signalait trois bornes de la règle d'URL comme **ni prouvées ni corrigées** : l'adresse **proto-relative** (`//www.argumentum.games/ru/…`), l'hôte **sans `www`** (`https://argumentum.games/…`) et la **casse** de la langue (`/RU/…`). Le code de `_norm_url` reste **borné** ; ce sont désormais les **preuves** qui manquent, et le banc les porte.

Quatre contrôles inverses ont été ajoutés au bloc `controls` de `main()` (`tools/458-eav-translate.py`), dans la même veine que les trois de P24-190 : le contrôle porte sur la **normalisation** (`_norm_url` laisse-t-il l'adresse telle quelle ?), pas sur le verdict du validateur — il tient donc quel que soit ce que le validateur dit ensuite de la cellule.

| Forme | Contrôle ajouté | Attendu |
|---|---|---|
| `//www.argumentum.games/ru/Règles` | un segment de langue sur une adresse sans protocole | la règle **ne touche pas** l'adresse |
| `https://argumentum.games/ru/Règles` | l'hôte sans `www` | la règle **ne touche pas** l'adresse |
| `https://www.argumentum.games/RU/Règles` | la casse du segment de langue | la règle **ne touche pas** l'adresse |
| `https://www.argumentum.games/fallacies_RU.html` | la casse du nom de page | la règle **ne touche pas** l'adresse |

L'auto-test passe de **25 à 29 contrôles**, exit 0 ; le message de résumé nomme désormais les trois bornes.

### 3.1 La campagne de mutants : la preuve que les contrôles manquaient

Chaque mutant est une **substitution de texte** dans une copie de l'outil, jouée dans un miroir de scratch (copie de l'outil + jonctions vers `Cards` et `docs` du worktree) : le dépôt n'est jamais modifié. Un mutant est **TUÉ** quand l'auto-test sort en non-zéro **et** que le message d'assertion nomme le contrôle attendu ; une sortie non-zéro sans contrôle nommé est un **PLANTAGE**, pas une mort.

| Mutant | Base `cfc40143` (avant) | Base du grain |
|---|---|---|
| l'hôte du site accepte l'hôte sans `www` | **VERT (survit)** | **TUÉ** par « the host without www stays outside the language segment » |
| l'hôte du site accepte l'adresse sans protocole | **VERT (survit)** | **TUÉ** par « an address without a protocol stays outside the language segment » |
| le segment de langue, insensible à la casse | **VERT (survit)** | **TUÉ** par « the language case stays outside the language segment » |
| le nom de page, insensible à la casse | **VERT (survit)** | **TUÉ** par « the language case of a page name stays outside the language segment » |
| témoin : l'outil du grain | — | VERT |
| témoin : l'outil d'avant | — | VERT |

Les quatre mutants sont donc **verts sur la base** et **rouges sur le grain** : les contrôles ajoutés sont bien ceux qui manquaient. Aucun mutant n'est un plantage.

**Un mutant qui ne change rien ressemble à un mutant qui survit** : la première forme écrite du mutant « adresse sans protocole » (`(?:https?://)?www\.argumentum\.games`) ne pouvait pas matcher une adresse qui commence par `//` — le groupe optionnel matche vide, et `www.` ne se trouve pas en position 0. Elle a **survécu sur les deux bases**, ce qui disait la vérité : ce mutant **n'élargissait** rien. La forme corrigée (`(?:https?://|//)www\.argumentum\.games`) élargit vraiment, et c'est elle que le tableau ci-dessus mesure. Un banc qui ne distingue pas « le mutant est mort » de « le mutant n'existait pas » est un banc qui ment.

### 3.2 Les bornes n'ont jamais mordu le corpus

**Mesuré** sur le registre (685 enregistrements, huit colonnes de langue) : **1 202 URL**, et **0 occurrence** des trois formes — aucune adresse proto-relative, aucun hôte sans `www`, aucun segment ou nom de page en majuscules. Les bornes sont donc des limites **assumées** et **inertes** sur le corpus actuel : le grain les épingle, il ne les corrige pas.

## 4. La cellule chinoise de l'article 6

Demande d'ai-01 du 29/12 : le corps **chinois** de l'article 6 (`8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF|Content`) citait le titre de l'article 8 entre guillemets `“ ”` ; en chinois, les chevrons `《 》` sont ceux des **titres d'ouvrage**. La cellule porte désormais :

```text
《树形之外：谬误之间的横向链接》
```

**Mesuré** : dans la même cellule, les **7** autres titres d'articles sont déjà entre `《 》` (avant : 7 paires `《 》` et 8 paires `“ ”` ; après : 8 et 7) — la correction ne crée pas une convention, elle rejoint celle qui existe ; les 7 paires `“ ”` restantes sont des citations, où le chinois garde les guillemets anglais. Le fichier fait 1 239 795 octets **avant et après** ; **4 octets** diffèrent ; `git diff --numstat` affiche **1 ligne modifiée, 1 ajoutée** (aucune réécriture de fin de ligne) ; le fichier n'a pas de BOM.

Conséquence sur le contrat du registre : `DIGEST_OTHER` (les sept colonnes autres que `fr`) passe de `bc4286a2…` à `f6b32252…` ; **`DIGEST_FR_KEPT` est inchangé** (`168f4226…`) — aucune valeur `fr` n'a bougé. Le ré-épinglage est fait, avec le motif écrit à côté de la constante.

## 5. La contre-revue du 01/01/2027, et ce qu'elle change

La contre-revue d'ai-01 (c. 8269302252) a joué quatre fautes dans des copies : la garde les tenait **toutes** vertes. Trois sont maintenant rouges ; la quatrième est **assumée et dite**.

| Faute posée dans une copie | Garde d'avant | Garde d'après |
|---|---|---|
| l'article 6 est retiré du dépôt | VERT (articles : 8) | **ROUGE** — `le dépôt porte 8 article(s) ; 9 attendu(s)` |
| une entité `News` neuve, avec ses sept traductions, sans épingle | VERT | **ROUGE** — trois cellules « sans épingle » |
| l'adresse d'un lien de l'article 6 est changée dans le dépôt | VERT | **ROUGE** — « les adresses des liens ne sont pas celles du dépôt », avec le premier écart |
| un point devient un point d'interrogation | VERT | VERT — **assumé** : la ponctuation de bord d'un jeton est retirée |

**Mesuré** : la même commande (`python -I -X utf8 tools/test_2471-p24-192-articles-registre.py --registry … --articles …`), les mêmes copies, deux outils : l'outil d'avant (tête `1a58e900`) rend VERT sur les quatre ; l'outil de cette passe rend ROUGE sur les trois premières. Les quatre fautes sont posées dans des **copies hors dépôt** ; le dépôt n'a pas été touché.

**Le compte de l'auto-test.** Il annonçait 22 contrôles et en jouait **20** : deux cas comptaient deux fois (`checks += 1` après un `ok(…)` qui compte déjà). Les deux comptes parasites sont retirés, trois contrôles neufs sont ajoutés (article retiré du dépôt, adresse de lien changée, cellule du registre sans épingle) : l'auto-test joue et annonce **23**.

**La ponctuation.** `tokens()` retire la ponctuation de bord d'un jeton : un point qui devient un point d'interrogation n'est pas vu. C'est un choix assumé — le balisage disparaît aussi, et le dépôt est en markdown contre un registre en HTML — mais il est désormais dit dans le docstring de l'outil et dans celui de la règle 1.

**Ce que la comparaison des adresses ne couvre pas.** L'adresse d'une **image** vit dans le champ `Image` du registre, pas dans le texte `fr` : elle n'est pas comparée ici. Les adresses des **liens** le sont, champ par champ (`Teaser` d'un côté, `Content` de l'autre). **Mesuré** : les neuf articles portent **75** adresses de liens, et les deux côtés sont identiques, dans le même ordre, pour les neuf.

## 6. Ce qui a été fait, et ce qui ne l'a pas été

**Fait** : la garde et son auto-test ; les quatre contrôles inverses des trois bornes et la campagne de mutants sur deux bases ; la correction de la cellule chinoise ; le ré-épinglage du digest ; le job CI ; cette fiche.

**Pas fait, et dit** :

- les **bornes ne sont pas corrigées** : `_norm_url` reste borné à l'hôte `www.argumentum.games`, à la forme absolue et à la casse du registre. Les épingler dit « voici la limite » ; l'élargir dirait « voici une autre limite ». Aucun mutant de la campagne ne touche au code de la règle : **le code de `_norm_url` n'est pas modifié**.
- **aucune sonde HTTP**, **aucun appel payant**, aucune écriture sur le site, aucune cellule traduite.
- le **contrat compare des jetons**, pas des octets : une différence de balisage qui ne change pas le texte visible n'est pas vue. C'est ce que veut le grain (le dépôt est en markdown, le registre en HTML), mais c'est une limite.
- les **épingles par cellule sont un instantané** : une retraduction légitime d'une cellule fera rougir la garde, et le ré-épinglage sera un acte — c'est le but, pas un accident.
- la **contre-lecture** n'est pas rejouée sur le contenu des traductions : le grain vérifie des empreintes et des contrats, pas la qualité des textes.
- les **deux témoins de po-2023 sur #2766** (un jeu `Game Rule` retiré, un nom de jeu rallongé) portent sur la garde du grain **P24-188**, pas sur celle-ci : la garde de ce grain ne vérifie ni la présence des noms de jeux ni leur exactitude littérale (elle porte le contrat articles ↔ `fr` et l'épingle des 294 cellules). ai-01 les a renvoyés « à reprendre dans un autre grain » ; ils sont **relus ici** et laissés à ce grain-là. Aucun titre de jeu actuel n'est faux.

## 7. Reproduire

```bash
# la garde : auto-test puis garde sur le dépôt
python -I -X utf8 tools/test_2471-p24-192-articles-registre.py --self-test
python -I -X utf8 tools/test_2471-p24-192-articles-registre.py

# la règle d'URL : les trois bornes épinglées (29 contrôles)
python -I -X utf8 tools/458-eav-translate.py --apps 59 --dry-run --self-test

# le contrat du registre, après ré-épinglage
python -I -X utf8 tools/2495-six-pages-fr-check.py

# les suites que la CI joue
python -I tools/test_1460-structure-charpente-pilot.py
python -I tools/dnn_i18n/test_roundtrip.py
python -I tools/test_458-eav-export-guards.py
```

La campagne de mutants vit dans le scratch du cycle 31/12 ; elle n'est pas committée, parce qu'elle recopie l'outil et écrit dans un miroir de scratch — le dépôt ne porte que le correctif, la garde et cette fiche.
