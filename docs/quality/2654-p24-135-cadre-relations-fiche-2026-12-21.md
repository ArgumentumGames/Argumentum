# P24-135 (#2654) — le cadre des relations à la largeur du texte : deux gabarits, 34 pages ré-enveloppées sans FreeMind

> **Lane** po-2024, 2026-12-21. **Branche** `fix/2654-p24-135-cadre-relations`, depuis `origin/master` `88e93963`. **Demande d'origine** : ai-01, post du 20/12 (issue #2654 ; entrée P24-135 du pool #458 ; condition du premier post Facebook). **Contre-revue** : po-2023. **Verdict visuel et pose** : ai-01.
>
> **Ce que le grain touche** : les deux gabarits `Cards/Fallacies/Mindmaps/included.html` et `external.html` (+24 / −1 lignes chacun), les 34 pages committées sous `Cards/Fallacies/Mindmaps/<lang>/` (+24 / −0 chacune), `tools/2654-rewrap-mindmap-wrappers.py` (nouveau, 189 lignes) et son banc `tools/test_2654-rewrap-mindmap-wrappers.py` (nouveau, 291 lignes), le job `p24-135-wrapper-rederivation` de `.github/workflows/python-tools-tests.yml` (+11 lignes), deux méthodes de `MindmapWrapperCapabilitiesTests.cs` (+248 lignes, 14 cas), deux paragraphes de compte dans `visual-tests-release-gate.md`, cette fiche et sa rangée d'index.
> **Ce qu'il ne touche pas** : aucun SVG, aucun CSV, rien sous `Cards/*/Archive/`, aucun code C# de production.

## 1. Le défaut et la règle posée

Depuis #2190 lot 2, la fiche d'un nœud peut porter un cadre de relations : `<div class="relations">` suit `card .texte` dans le DOM, affiché quand le nœud est l'extrémité d'au moins une relation. Le texte garde la règle du gabarit des cartes imprimées, où il est le **dernier** élément de la carte : `.texte { … margin: 0% -1% -1% -1%; }` (`included.html` l. 413–418, `external.html` l. 397–402). Les trois marges négatives le collent à la bordure — mais dans la fiche il n'est plus le dernier : il dépasse le cadre de chaque côté, et sa marge basse négative tire le cadre vers le haut sur sa dernière ligne.

Le défaut, deux mesures :

| Où | Lecture | Nature |
|---|---|---|
| page servie `https://www.argumentum.games/fallacies_fr.html#pk=469`, 1124×990 (ai-01) | `card .imageSection` 368,1 → 802,9 ; `card .texte` 363,8 → 807,2 ; `card .relations` 368,1 → 802,9 → **4,3 px** de dépassement de chaque côté, **4,4 px** sur le bord haut du cadre | rapportée, non rejouée ici |
| fiche médiane de Cap26, `#pk=71`, `fr`, 512×360, page composée par le banc (po-2024) | texte 181,1796875 → 330,8203125 × 111,265625 → 257,109375 (146 / 146 px) ; cadre 182,6328125 → 329,3671875 × 255,65625 → 300,03125 (44 / 44 px) → **1,453125 px** de chaque côté et sur le haut | mesurée (sonde du balayage, `.tmp` de session) |

Même défaut à 640×450 (`fr` 1,84 px) et à 1400×900 (`fr` 3,66 px) : la marge étant un pourcentage de la largeur de la fiche, l'écart suit cette largeur (mesuré).

La règle posée dans les deux gabarits — bloc `#2654`, juste après le bloc `.relations` de la fiche (`included.html` l. 759–777, règle l. 772–776 ; `external.html` l. 740–758, règle l. 753–757) :

```css
card .texte + .relations:not(.hidden) {
    margin-left: -1%;
    margin-right: -1%;
    margin-top: 1%;
}
```

et, dans le premier bloc `card .relations` (`included.html` l. 687–695, `external.html` l. 668–676), la marge intérieure basse ramenée de 4 px à 2 px :

```css
padding: 4px 10px 2px;   /* était : padding: 4px 10px; */
```

Ce que chaque déclaration fait, et ce qui l'a mesuré :

- **`card .texte + .relations:not(.hidden)`** — le cadre est ciblé directement (frère immédiat du texte dans le DOM), et seulement s'il est **affiché**. Une fiche sans relations garde son rendu : la règle ne la matche pas (mesuré, `lonelyRule == false`, cadre masqué). Pas de `:has()` : rien n'est demandé au texte.
- **`margin-left: -1%; margin-right: -1%`** — le cadre prend les marges négatives que le texte porte de l'autre côté : le bord gauche et le bord droit du cadre sont ceux du texte. Le texte **ne change pas de largeur** (voir §2 pour ce que coûtait l'autre choix).
- **`margin-top: 1%`** — la marge basse du texte est −1 % ; la marge haute de 1 % du cadre la neutralise (marges adjacentes qui se collent : +1 % − 1 % = 0). Le cadre commence exactement où le texte finit (mesuré : `frame.top − text.bottom` min 0,00).
- **`padding: 4px 10px 2px`** — 2 px de marge intérieure basse rendus à la fiche. Sans eux — variante `b` ci-dessous —, à la fiche médiane de Cap26 (`#pk=71`, `fr`, 512×360), la marge haute de 1 % prise sur la fiche laisse le cadre à 42 px pour 44 px de contenu (`max-height` 34,375 px après la passe de cession #2403) ; avec eux, il rend 42 px pour 42 px. Le contrôle inverse de ces 2 px est au §6.

Les commentaires des deux gabarits portent ces faits dans le style des blocs `#2400` / `#2406` / `#2407` qui les entourent : français sans accents, chiffres mesurés avec leurs conditions.

## 2. Écart au corps de l'issue : la règle essayée « A » contre la règle livrée « B2 »

Le corps de l'issue ne porte pas la règle livrée. ai-01 y avait essayé en direct, sur `#pk=469` :

```css
card .texte:has(+ .relations:not(.hidden)) {
    margin-left: 0;
    margin-right: 0;
    margin-bottom: 0;
}
```

C'est la règle **A** : elle annule les marges négatives du **texte**, qui rétrécit donc de 2 % dès qu'il a des relations et se ré-enroule. La lane a essayé A, puis deux variantes de « donner les marges au cadre » (sans puis avec la marge intérieure de 2 px), et livré la dernière, **B2** (§1).

**Le fait décisif** (mesuré) : la règle A, jouée contre la suite `behaviour` complète, la rend **rouge** —

```
#2403 [fr/inline 512x360] median pk=71: only the busiest sheet may keep a scrolling frame, got 'div.relations:44/30'
#2403 [fr/ext 512x360] median pk=71: only the busiest sheet may keep a scrolling frame, got 'div.relations:44/30'
```

— 2 échecs sur 135 cas ; le texte ré-enroulé plus haut pousse le cadre de la fiche médiane à 30 px montrés pour 44 px de contenu. B2 laisse la suite complète **verte** (135 / 135, §6). Continuer avec A demanderait d'amender Cap26 dans le même grain — c'est-à-dire d'affaiblir le témoin `#pk=71` ; la lane ne l'a pas fait.

**Le balayage du corpus** (mesuré ; instrument de session `Tmp2654_CorpusSweep`, non commité : 1408 fiches ouvertes par `__mmNav.focusNode`, 702 avec relations et 706 sans, quatre variantes du CSS, deux langues `fr` et `ar`, trois fenêtres : 1280×900, 640×450, 512×360). Classes d'une fiche **avec relations** : `W` texte entier et cadre entier ; `N` cadre qui défile à son `max-height` naturel (12 vh) ; `Y` cadre réduit par la passe de cession #2403 (le `max-height` a été abaissé) ; `C` texte coupé. `pre` = `master` (marges d'avant, via `margin: 0` forcé et `padding-bottom: 4px`) ; `a` = règle A ; `b` = B2 sans les 2 px ; `b2` = livrée.

| langue, fenêtre | `pre` (master) W/N/Y/C | `a` (règle de l'issue) | `b` (B2 sans les 2 px) | **`b2` (livrée)** |
|---|---|---|---|---|
| `fr` 1280×900 | 694 / 8 / 0 / 0 | 694 / 8 / 0 / 0 | 694 / 8 / 0 / 0 | **694 / 8 / 0 / 0** |
| `fr` 640×450 | 465 / 222 / 12 / 3 | 465 / 218 / 15 / 4 | 467 / 216 / 15 / 4 | **467 / 220 / 12 / 3** |
| `fr` 512×360 | 63 / 21 / 99 / 519 | 50 / 17 / 97 / 538 | 62 / 21 / 100 / 519 | **67 / 26 / 93 / 516** |
| `ar` 1280×900 | 694 / 8 / 0 / 0 | 694 / 8 / 0 / 0 | 694 / 8 / 0 / 0 | **694 / 8 / 0 / 0** |
| `ar` 640×450 | 543 / 158 / 1 / 0 | 543 / 158 / 1 / 0 | 550 / 151 / 1 / 0 | **550 / 151 / 1 / 0** |
| `ar` 512×360 | 352 / 194 / 95 / 61 | 346 / 187 / 102 / 67 | 358 / 188 / 95 / 61 | **358 / 191 / 104 / 49** |
| fiches sans relations (entier / coupé) | `fr` 1280 : 706 / 0 ; `fr` 640 : 706 / 0 ; `fr` 512 : 634 / 72 ; `ar` 1280 : 706 / 0 ; `ar` 640 : 706 / 0 ; `ar` 512 : 702 / 4 | identiques | identiques | **identiques** |

Lecture : A perd 13 fiches entières en `fr` 512×360 (63 → 50) et en coupe 19 de plus (519 → 538), 6 de plus en `ar` 512×360 ; B2 ne perd aucune fiche entière dans aucune fenêtre mesurée — il en gagne 4 en `fr` 512×360 (63 → 67) et 6 en `ar` 512×360 (352 → 358), et le texte coupé baisse de 519 à 516 (`fr`) et de 61 à 49 (`ar`). Les fiches sans relations sont identiques dans les quatre variantes (la règle ne les touche pas).

**Arbitrage demandé à ai-01** (forme fermée) : (1) livrer B2 telle quelle — suite complète verte, Cap26 intact, aucun témoin affaibli ; ou (2) livrer A et amender Cap26 dans le même grain (le témoin `#pk=71` devrait accepter le cadre coupé 44/30). La lane recommande (1).

## 3. La mesure préalable : la ré-enveloppe demande-t-elle FreeMind ? Non

La demande d'ai-01 conditionnait le grain : « mesurer d'abord si la ré-enveloppe exige FreeMind ; si oui, s'arrêter et le dire ». Mesure du 21/12 sur un arbre propre à `master` `88e93963`, gabarits **inchangés**, convertisseur en Debug (cwd = `bin/Debug/net9.0-windows/`) :

| Voie | Ce qu'elle fait | Résultat sur l'arbre du 21/12 | Nature |
|---|---|---|---|
| Passage Mindmapper complet | redérive les SVG, **puis** enroule | exige FreeMind ; saute en silence chaque page existante tant que `OverwriteExistingHtmlMaps` n'est pas forcé (`docs/agents/pipeline.md`) | lu, non joué |
| `--regen-virtue-mindmap-html` | réécrit les 16 pages Virtues depuis les gabarits + les SVG committés | RC 0 ; `regenerated 2 wrappers (included + external)` pour chacune des 8 langues ; arbre **octet pour octet identique** après le passage | mesuré |
| `--regen-fallacy-mindmap-nodes` | force l'écriture, mais **ré-injecte avant cela les attributs des nœuds depuis le CSV** dans les `.content.svg` | RC 0 ; gabarits inchangés, **18 fichiers suivis modifiés** : les 9 `Fallacies_<lang>.content.svg` et leurs 9 pages `Fallacies_<lang>.html` qui les inlinent ; dans le SVG `fr`, 21 lignes diffèrent, toutes des attributs `link` (URLs) | mesuré |

Donc : **aucune voie C# ne fait « gabarit → pages » pour les Fallacies sans toucher aux SVG.** La voie Virtues prouve que l'enroulement lui-même ne demande pas FreeMind ; la voie Fallacies sort du périmètre du grain, qui est un diff CSS seul. L'arbre a été restauré depuis une sauvegarde par `cp` (80 fichiers, jamais `git checkout --`).

**Conséquence hors grain, à porter à ai-01** : les cellules `link` du CSV des Fallacies et les attributs `link` des 9 `.content.svg` committés ne disent plus la même chose. La prochaine exécution de `--regen-fallacy-mindmap-nodes` (ou du passage complet) modifiera ces URLs : ce n'est ni un défaut de ce grain ni une décision de cette lane.

## 4. La ré-enveloppe : un jumeau de `FormatWrapper`, prouvé sur l'arbre commité

`tools/2654-rewrap-mindmap-wrappers.py` refait pour chaque page ce que `MindMapHtmlWrapper.FormatWrapper` a fait : le gabarit courant, cinq remplacements dans le même ordre (`[LANGUAGE]`, `[DIRECTION]`, `[TITLE]`, `[SVGPATH]`, `[SVGCONTENT]`), la déclaration `<?xml … ?>` du SVG retirée comme le C#, l'écriture en UTF-8 avec BOM (l'encodage de `Encoding.UTF8`). Trois faits sont lus sur la page existante et jamais recopiés dans l'outil — la langue (nom du dossier), le titre (le `<title>` de la page), le SVG (l'attribut `data` de l'`<object>` de la page `_ext`) — parce qu'ils sont déclarés côté C# : les recopier serait une seconde source.

Par défaut l'outil **contrôle** et n'écrit rien ; `--write` réécrit les pages qui dérivent. Codes de sortie : `0` aucune dérive, `1` au moins une page dérive, `2` outil aveugle (gabarit, page `_ext` sœur, SVG ou `<title>` manquant : rien n'est écrit).

| Étape | Commande | Résultat | Nature |
|---|---|---|---|
| Jumeau sur l'arbre de `master`, gabarits inchangés | `--check --root <sauvegarde de master 88e93963>` | `wrappers=34 identical=34 drifted=0`, rc 0 | mesuré |
| Gabarits corrigés, pages non ré-enveloppées | `python -I tools/2654-rewrap-mindmap-wrappers.py` | 34 lignes `DRIFT`, `wrappers=34 identical=0 drifted=34`, rc 1 | mesuré |
| Ré-enveloppe | `… --write` | `wrappers=34 identical=0 drifted=34 rewritten=34`, rc 0 | mesuré |
| Second contrôle | `python -I tools/2654-rewrap-mindmap-wrappers.py` | `wrappers=34 identical=34 drifted=0`, rc 0 | mesuré |
| Étendue du diff | `git diff --numstat -- Cards/Fallacies/Mindmaps` | 36 fichiers à `24 1` (2 gabarits + 34 pages) ; aucun SVG | mesuré |
| Forme du diff | `git diff -U0 -- Cards/Fallacies/Mindmaps` | 72 hunks, 2 par fichier (`@@ -690 +690,5 @@` et `@@ -754,0 +759,19 @@` dans `included.html`, `@@ -671 +671,5 @@` et `@@ -735,0 +740,19 @@` dans `external.html`, mêmes décalages dans chaque page) ; 24 lignes ajoutées distinctes, chacune dans exactement 36 fichiers | mesuré |

Les 34 pages portent toutes le bloc `mm-relation` (mesuré : `grep -l 'mm-relation' Cards/Fallacies/Mindmaps/*/*.html | wc -l` → 34, sur 34 pages suivies) : la règle étant dans la partie commune du gabarit, les 34 pages sont ré-enveloppées, Virtues compris, où elle est inerte par construction (aucune relation, `Cap17`).

**Le banc** (`python -I tools/test_2654-rewrap-mindmap-wrappers.py`, std-lib, hors ligne) : `BANC: 10/10 verifications OK | mutants tues 6/6`, rc 0. Sur l'arbre commité : aucune dérive, plancher anti-effondrement de 34 pages lues (un outil qui en lirait 0 ne passerait pas). Sur un arbre synthétique dont les pages attendues sont écrites **à la main**, jamais par l'outil : arbre sain, octets (BOM, déclaration XML retirée, DOCTYPE gardé, CRLF conservé), sens de lecture (`ar` en `rtl`, `fr` en `ltr`), seconde dérivation identique ; six mutants — gabarit modifié sans ré-enveloppe, SVG modifié sans ré-enveloppe, page altérée, page `_ext` absente, SVG absent, gabarit absent — tous vus.

## 5. La mesure dans les 8 langues et le contrôle inverse

`Cap31_RelationsFrame_HasTheWidthOfTheText_SheetWithoutRelationsIsUntouched` (`MindmapWrapperCapabilitiesTests.cs` l. 3785) balaie **toutes les fiches** de la carte par l'index de navigation de la page (`__mmNav.focusNode`), sur les gabarits committés composés avec le `.content.svg` committé par le `FormatWrapper` de production. Dix cas : les 8 langues en `inline`, plus `fr` et `ar` en `_ext`, à 1400×900. Le contrôle interne de l'outil : `opened >= 100`.

**Avec relations** — pour chaque cas, sur les **702 fiches qui portent des relations** (sur 1408 nœuds) :

| Lecture | Attendu | Mesure (10 cas sur 10) |
|---|---|---|
| `frame.left − text.left` | ∈ [−0,5 ; +0,5] px | max **0,00** |
| `text.right − frame.right` | ∈ [−0,5 ; +0,5] px | max **0,00** |
| `frame.top − text.bottom` | ≥ −0,5 px (le haut du cadre ne mord pas le texte) | min **0,00** |
| fiches hors bornes (`outOfBounds`) | 0 | **0** |
| fiches dont le cadre est resté masqué bien qu'extrémité d'une relation (`hiddenThoughEndpoint`) | 0 | **0** |

Les bords gauche et droit du texte sont ceux du cadre, et le haut du cadre est exactement le bas du texte. Première fiche (`#pk=2`, 7 rangées, carte de 416,83 px) : en `fr` inline, texte 512,9296875 → 887,0703125 × 298,328125 → 608,984375, cadre 512,9296875 → 887,0703125 × 608,984375 → 722,984375 ; en `ar` inline, texte × 342,078125 → 637,734375, cadre × 637,734375 → 751,734375 ; en `fa` inline, texte × 332,78125 → 608,4375, cadre × 608,4375 → 722,4375.

**Sans relations** (même méthode) : chaque cas exige qu'il existe une fiche sans relations, que la règle ne la matche **pas** (`rel.matches('card .texte + .relations:not(.hidden)')` → faux) et que son cadre reste masqué. Mesuré : la fiche de niveau 1 (`#pk=0`) dans les 10 cas.

**Contrôle inverse** — `Cap31Inverse_WithoutTheRule_TheSameMeasureSeesTheOffset` (l. 3844 ; 4 cas : `fr`, `ar`, `fa` en `inline`, `fr` en `_ext`). Il ne retire pas la ligne du gabarit : il réinjecte par style les marges d'avant sur le cadre (`P2654RevertedMarginsCss = "card .texte + .relations:not(.hidden) { margin-left: 0 !important; margin-right: 0 !important; margin-top: 0 !important; }"`), puis rejoue **la même mesure** :

| Lecture | Attendu | Mesure (4 cas sur 4) |
|---|---|---|
| fiches avec relations hors bornes | toutes | **702 / 702** |
| `frame.left − text.left` (max) | ≥ 1 px | **3,66 px** |
| `text.right − frame.right` (max) | ≥ 1 px | **3,66 px** |
| `frame.top − text.bottom` (min) | ≤ −1 px | **−3,66 px** |
| fiche sans relations : 7 lectures de rectangles, règle annulée contre règle présente | identiques à 0,01 px | identiques (`fr` : 512,9296875 / 887,0703125 / 410,015625 / 781,671875 / 491,5859375 / 908,4140625 / 416,828125 dans les deux lectures) |

Nature des chiffres : **3,66 px** est la mesure de ce banc à 1400×900 (1 % de 366,83 px, la largeur du bloc conteneur) ; les **4,3 px et 4,4 px** de l'issue sont la mesure d'ai-01 sur `#pk=469`, `fr`, 1124×990 — rapportée, non rejouée ici. La marge étant en pourcentage, la valeur suit la largeur de la fiche.

Ce contrôle ne révoque que les **marges** : la marge intérieure de 2 px reste en place dans ses deux lectures.

## 6. La suite complète, Cap26, et le contrôle inverse des 2 px

**Suite `behaviour` complète** (filtre CI `FullyQualifiedName~MindmapWrapper`, `--no-build -c Debug`, TRX lu) sur B2 avant la réécriture des seuls commentaires des gabarits : **135 tests, 135 réussis, 0 échec, 0 ignoré, rc 0, 11 min 57 s** (06:19:27Z → 06:31:24Z). Attribution mécanique, lue au TRX : `MindmapWrapperTests` 28 + `MindmapWrapperCapabilitiesTests` 107 (Cap26 4, Cap28 3, Cap29 4, Cap29Inverse 2, Cap30 3, Cap30Inverse 1, Cap31 10, Cap31Inverse 4). Sur `master` avant ce grain : 121 cas (28 + 93).

**Re-tir borné après la réécriture des commentaires** (même arbre, seuls les textes des commentaires ont changé ; filtre `FullyQualifiedName~MindmapWrapperTests|FullyQualifiedName~Cap31`) : **42 tests, 42 réussis, 0 échec, rc 0, 2 min 26 s** (06:33:40Z → 06:36:06Z). C'est ce tir qui porte sur les octets finaux des gabarits et des pages.

**Cap26 sur B2** (4 cas : `fr` et `ar`, `inline` et `_ext`) : la fiche médiane `fr` (`#pk=71`) aux trois fenêtres lit `textFits frames=''` (rien ne défile) ; la plus chargée (`#pk=2`) à 512×360 lit `textCut frames='div.texte.mm-scroll:170/140,div.relations:309/49' hidden=30px` (sur `master` : `170/139`, `div.relations:311/51`, `hidden=31px`) ; la passe de cession sauve 93 fiches en `fr` 512×360 (`#pk=1085`, 6 relations, cadre 41,1875 px ; `master` : 99) ; 12 fiches sauvées en `fr` 640×450 (`#pk=455`), 1 en `ar` 640×450 (`#pk=460`), 104 en `ar` 512×360 (`#pk=34`) ; la plus chargée `ar` 512×360 lit `div.relations:261/49`.

**Contrôle inverse de la marge intérieure de 2 px** (script de session `inverse-padding.py`, non commité) : `padding: 4px 10px;` rétabli dans les deux gabarits le temps d'un tir `--no-build` de Cap26, puis restauré par copie (`RESTORE included.html same=True`, `RESTORE external.html same=True`, SHA-256 avant = après : `f38c20cc92fd55229283472e90844f7395a486806d5f607eb25b9d437dcbbdb5` et `4719a3fd709a38d8975c6a9b0aed84b7f60a002deb85166074946eb76acaf9e7` ; `--check` après : `wrappers=34 identical=34 drifted=0`, `git diff --numstat` : 36 fichiers à `24 1`). Résultat : **4 cas, 2 échecs, 2 réussis** —

```
#2403 [fr/inline 512x360] median pk=71: only the busiest sheet may keep a scrolling frame, got 'div.relations:44/42'
#2403 [fr/ext 512x360] median pk=71: only the busiest sheet may keep a scrolling frame, got 'div.relations:44/42'
```

Les deux cas `ar` restent verts (leur fiche médiane, `#pk=1402`, n'a **aucune** relation : elle ne porte pas la règle). Sans les 2 px, le cadre de la fiche médiane `fr` montre 42 px de son contenu de 44 px ; c'est ce que la marge intérieure rend.

## 7. Les portes

| Porte | Commande | Résultat | Nature |
|---|---|---|---|
| Suite `behaviour` complète (B2, avant réécriture des commentaires) | `dotnet test … VisualTests.csproj –-no-build -c Debug --filter "FullyQualifiedName~MindmapWrapper"` | **135 / 135**, 0 échec, 0 ignoré, rc 0, 11 min 57 s | mesuré |
| Re-tir borné (arbre final) | même projet, `--filter "FullyQualifiedName~MindmapWrapperTests\|FullyQualifiedName~Cap31"` | **42 / 42**, rc 0, 2 min 26 s | mesuré |
| Tests unitaires des cartes mentales | `dotnet test … Tests.csproj --filter "FullyQualifiedName~Mindmap"` | **291 total, 290 réussis, 1 ignoré, 0 échec**, rc 0, 16,4 s | mesuré |
| Suites Python (27) | `run_py_suites_2654.py` (`.tmp` de session) | **27 / 27 vertes** (inclut `test_2654-rewrap-mindmap-wrappers.py` et `test_2652-reponse-due.py`) | mesuré |
| Banc de ré-enveloppe | `python -I tools/test_2654-rewrap-mindmap-wrappers.py` | `BANC: 10/10 verifications OK \| mutants tues 6/6`, rc 0 | mesuré |
| Dérive des pages | `python -I tools/2654-rewrap-mindmap-wrappers.py` | `wrappers=34 identical=34 drifted=0`, rc 0 | mesuré |
| Contrat d'insertion du workflow | `python -I tools/458-p24-97-insert.py check .github/workflows/python-tools-tests.yml` | `check : VERT` | mesuré |
| Banc du contrat d'insertion | `python -I tools/test_458-p24-97-insert.py` | 12 tests, OK | mesuré |
| Contrats de documentation | `test_docs-index-contract.py`, `test_agent-docs-contract.py` | verts | mesuré |

L'ignoré unique des tests unitaires est `MindmapGeneration.SvgConversionIntegrationTests.TryAutomateSvgConversion_WithValidMmFile_ShouldReturnTrueAndCreateSvgFile`, ignoré en source « pour isoler le crash Magick.NET » (même cas qu'au registre `visual-tests-release-gate.md`).

## 8. Le câblage CI

**Job `p24-135-wrapper-rederivation`** (« Wrapper re-derivation (#2654, P24-135) »), posé par l'outil de slot (`python -I tools/458-p24-97-insert.py ci-job …`, slot `de`), sur `ubuntu-latest`, `timeout-minutes: 5`, deux pas : checkout puis `python -I tools/test_2654-rewrap-mindmap-wrappers.py`. Il joue le banc seul (aucun réseau). Le commentaire du pas dit ce que le job garde : un gabarit modifié sans ré-enveloppe met le job en rouge.

À quoi sert ce job : le piège d'`OverwriteExistingHtmlMaps` saute en silence toute page existante. Désormais un gabarit modifié sans ré-enveloppe met la PR en rouge sur les 34 pages qui le portent.

## 9. Ce que ce grain n'établit pas

- **Le tir CI de la PR n'a pas encore tourné.** Le banc et la suite ont été mesurés sous Windows ; le tir `ubuntu-latest` fera foi.
- **Le verdict visuel n'est pas posé** : il appartient à ai-01. Les chiffres de §5 sont une mesure de géométrie dans le Chromium du banc à 1400×900 ; le balayage de §2 en ajoute deux autres fenêtres (640×450, 512×360) avec un instrument de session non commité ; la page servie à 1124×990 (`#pk=469`) n'est pas re-mesurée ici — les 4,3 / 4,4 px sont la mesure rapportée d'ai-01.
- **Aucune fiche Virtues n'a été ouverte par Cap31** : les 16 pages Virtues portent la règle (gabarit commun) et n'ont aucune relation (`Cap17` l'épingle), la règle n'y matche rien par construction — lu, non mesuré.
- **La règle livrée n'est pas celle du corps de l'issue** (A) ; l'arbitrage est demandé à ai-01 (§2). Les chiffres du balayage sont ceux de l'instrument de session ; le fait décisif (A rougit Cap26, B2 non) se rejoue avec la suite commitée.
- **Les contrôles inverses sont partiels par construction** : `Cap31Inverse` ne rétablit que les marges (la marge intérieure de 2 px reste posée), et le contrôle des 2 px ne joue que Cap26 (4 cas, 2 rouges attendus sur `fr`, `ar` vert). Aucun des deux ne rejoue la suite complète.
- **La dérive des URLs `link` entre le CSV des Fallacies et les 9 `.content.svg`** est constatée (§3), pas corrigée : elle demande une décision d'ai-01 et un grain à part.
- **L'outil n'est pas un juge** d'un titre, d'une langue ou d'un `data` changés dans une page : il les reporte. Les gardes C# des pages committées (`MindmapWrapper*`) restent les juges de ces faits.

## 10. Reproduire

```bash
python -I tools/2654-rewrap-mindmap-wrappers.py                       # contrôle : wrappers=34 identical=34 drifted=0, rc 0
python -I tools/2654-rewrap-mindmap-wrappers.py --write               # après un changement de gabarit uniquement
python -I tools/test_2654-rewrap-mindmap-wrappers.py                  # banc : 10/10, 6/6 mutants
dotnet test Generation/Converters/Argumentum.AssetConverter.VisualTests/Argumentum.AssetConverter.VisualTests.csproj --filter "FullyQualifiedName~Cap31"   # 14 cas
python -I tools/458-p24-97-insert.py check .github/workflows/python-tools-tests.yml   # VERT
git diff --numstat -- Cards/Fallacies/Mindmaps                       # 36 fichiers : 24 1
```

*po-2024*