# P24-128 — trois cellules `link_en` terminaient par un saut de ligne : nettoyées, garde durcie, total épinglé (#2616)

**Date :** 2026-12-16 · **Lane :** po-2024 · **Grain :** P24-128 (pool #458) · **Fichiers :**
`Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv`,
`Generation/Converters/Argumentum.AssetConverter.Tests/FallaciesLanguageLinkParityTests.cs`

## 1. Ce que le grain demande

Décision d'ai-01 sur #2614 ([c.7723601215](https://github.com/ArgumentumGames/Argumentum/issues/2614), 2026-12-15) :
« P3.2 (3 cellules `link_en` terminées par un saut de ligne, pk 755, 781, 1261) et P3.3 (compte de la
garde non épinglé) : non bloquants, hors de ce diff. Ils vont à **P24-128** (po-2024) : vérifier si
le lecteur de colonnes rogne ces sauts, nettoyer les 3 cellules ou durcir la garde, et épingler le
total lu. » Même périmètre dans la revue NanoClaw 6343958648 (P3.2, P3.3) et dans le corps de #2616.

## 2. Mesure sur `master` `f0af005c` (blob `285cbf04`) — mesuré

Lecture aux octets (machine à états : enregistrement = CRLF hors guillemets, champ = virgule hors
guillemets) croisée avec le module `csv` (RFC 4180, `newline=''`) : les deux grilles sont égales
cellule pour cellule (1 409 × 106, 0 écart — le BOM conservé des deux côtés). L'instrument de
mesure, la chirurgie par spans et les mutants vivaient en scratch (`.tmp/p24-128/`, git-ignoré).

| Grandeur | Valeur |
|---|---|
| Taille / sha256 du contenu | 4 191 513 o / `1be913b2e01976aa8a505b790d1741e38de0931e76f1c94363d21d1d44ddb6c2` |
| BOM UTF-8 / CRLF / LF nus / CR nus / CRLF final | oui / 1 409 / 114 / 0 / oui |
| Enregistrements / colonnes | 1 409 (en-tête + 1 408) / 106 champs par enregistrement |
| Cellules `link_*` non vides | **3 180** : fr 671, en 1 337, ru 179, pt 194, ar 211, es 208, zh 208, fa 172 |
| Cellules `link_*` avec blanc en bord | **3** : pk 755 `link_en` = `…/Deontic_logic\n`, pk 781 = `…/Kettle_logic\n`, pk 1261 = `…/Totalitarianism\n\n` |
| Blanc interne (après rognage) / cellule blanc seul | 0 / 0 |

Reproduire (module `csv`, depuis la racine — rend le total non vide et les cellules à blanc) :

```python
import csv
rows = list(csv.reader(open("Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv", newline="", encoding="utf-8-sig")))
h = rows[0]; pk = h.index("PK"); li = [i for i, c in enumerate(h) if c.lower().startswith("link_")]
faut = [(r[pk], h[i], r[i]) for r in rows[1:] for i in li if r[i] and any(ch.isspace() for ch in r[i])]
print(sum(1 for r in rows[1:] for i in li if r[i]), faut)   # corrigé : 3180 []
```

Les octets (BOM, CRLF, LF nus, sha256) se relisent sur le blob :
`git show origin/master:"Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv" | sha256sum`.

**Avant #2617** (`13f21868^`, même instrument) : 3 181 cellules non vides (fr 672), 5 cellules à saut
de ligne — pk 108 et 341 portaient **deux adresses** séparées par un LF (point 2 de #2616), plus
les 3 ci-dessus. **Sur `master`, pk 108 (`link_en` = `…/Appeal_to_nature`) et pk 341 (`link_en` =
`…/arguments.html#force`) n'ont plus qu'une adresse chacune** : P24-127 (#2617) a tranché le choix
éditorial, la baisse 3 181 → 3 180 vient de `link_fr` 672 → 671.

## 3. Le lecteur rogne-t-il ces sauts ? Non — lu dans le code, mesuré dans les fichiers dérivés

- **Test** : `HarvestCardIdsCsv.Extract` (`Generation/Converters/Argumentum.AssetConverter.Tests/HarvestCardIdsCsv.cs`)
  crée `new CsvConfiguration(CultureInfo.InvariantCulture)` sans `TrimOptions` → défaut CsvHelper
  `TrimOptions.None` → valeur brute. Le témoin `WhitespaceFaults_SeeEveryShape_ThroughTheUntrimmedReader`
  le fixe (valeur rendue = `…Saut_final\n`).
- **Production** : `CsvBase<T,TMap>.LoadFromContent` (`Entities/CsvBase.cs:62`) pose
  `PrepareHeaderForMatch` et `MissingFieldFound` seulement — pas de `TrimOptions` non plus →
  `Fallacy.LinkEn` garde le saut ; la cascade `LinkEnFallback => string.IsNullOrEmpty(LinkEn) ? LinkFr : LinkEn`
  (`Entities/Fallacy.cs:25-39`) sert la valeur brute aux langues dont la cellule est vide.
- **Dérivés suivis qui le portent (mesuré)** :
  - cartes mentales — 21 fichiers (`Cards/Fallacies/Mindmaps/<lang>/Fallacies_<lang>.content.svg`,
    `.html`, `.links.svg`, 7 langues), **39 occurrences** `&#xA;"` : en 3 par fichier, ar/es/pt/ru 2,
    fa/zh 1 ; `link="https://en.wikipedia.org/wiki/Kettle_logic&#xA;"` et `xlink:href="…&#xA;"` ;
  - OWL — `docs/ontology/argumentum.owl` 3 littéraux (`<Literal xml:lang="en">…` lignes 53536, 55032,
    82966) et `docs/ontology/v1.0.0/argumentum.owl` 3 aussi (autre fichier) ;
  - ni les gabarits de cartes ni `DNNPlatform/` ne portent ces adresses avec un saut (les
    `Cards/Fallacies/*.json` et `Cards/Memo/*.json` embarquent un instantané CSV ancien
    `…Kettle_logic\n` — référence imprimée, jamais modifiée).
- **Non vérifié** : ce que devient l'attribut dans une page servie (le parseur d'URL retire les fins
  de ligne en bord, supposé, non mesuré ici) ; les moteurs GSheetSync normalisent par
  `.Trim()` avant comparaison (`CellLevelDiffEngine.cs:235`, `CsvDiffEngine.cs:256`, lu dans le code,
  comportement non mesuré).

## 4. Le correctif — 3 cellules, chirurgie par spans d'octets

Retrait des LF finals seulement, **guillemets conservés** (« la quote est une borne de structure ») :
span brut attendu littéral `"…Deontic_logic\n"` → `"…Deontic_logic"`. Validations en mémoire avant
écriture (dans `.tmp/p24-128/apply.py`) : grille avant/après → 3 cellules changent, chacune
`nouveau == ancien.rstrip("\n")` seulement ; BOM, CRLF (1 409), CR (0), CRLF final inchangés ; LF nus
114 → 110 ; delta fichier −4 o = somme des deltas des cellules ; re-parse `csv` égale.

- Après : 4 191 509 o, sha256 `6cb16798376ad925f5b0a139970a557bb4465d2c38141d69737e3a4a63a348b8`.
- `git diff --numstat` = **`3 7`** (3 rangées touchées ; 4 lignes physiques fusionnées, 3 ajoutées).

## 5. La garde — critère d'hygiène et épingle

- **`NonEmptyLinkCells_CarryNoWhitespace`** (nouveau, même fichier de test) : toute cellule `link_*`
  non vide est **une adresse sans aucun caractère blanc** (`char.IsWhiteSpace`), ni en bord ni à
  l'intérieur. Formulation **plus large** que l'issue (« pas de blanc en bord ni saut de ligne
  final ») : elle couvrirait aussi les deux adresses en une cellule (pk 108/341 avant P24-127).
  La liste des cellules fautives est jointe en une chaîne (` ; `) pour que le message rouge les
  montre toutes, là où `BeEmpty()` n'en cite qu'une.
- **`WhitespaceFaults_SeeEveryShape_ThroughTheUntrimmedReader`** (nouveau) : témoin sur contenu
  littéral (8 rangées × 2 colonnes) passé par le lecteur réel — saut final, deux sauts, deux adresses,
  espace final, espace initial, tabulation seule, cellule vide. Sans lui, corpus nettoyé, retirer la
  ligne du critère laisserait la suite verte.
- **Épingle du total lu** (P3.3) : dans `NonEmptyLinkCells_CarryAnHttpScheme`, `vues` passe de
  `BeGreaterThan(0)` à `Be(NonEmptyLinkCellTotal)` avec `NonEmptyLinkCellTotal = 3180` ; le message
  rouge donne le compte lu et le décompte par colonne. Tout ajout ou retrait légitime d'une cellule
  de lien re-pince la constante.
- **Pas de planchers ajoutés pour `link_fr` et `link_en`** dans `NonEmptyLinkCoveragePerLanguage_MeetsMeasuredFloors` :
  l'épingle exacte du total couvre déjà la perte d'une colonne et signale aussi un gain inattendu ;
  deux règles pour le même défaut = deux endroits à re-pinçer. (Avis de l'issue, tranché dans le grain.)

## 6. Témoins mesurés

| Étape | Résultat |
|---|---|
| Rouge avant (CSV d'origine, `dotnet test --filter …FallaciesLanguageLinkParityTests`) | `Échoué! - échec : 1, réussite : 5, ignorée(s) : 0, total : 6, durée : 7 s` — `NonEmptyLinkCells_CarryNoWhitespace` : `pk 755 link_en=«…Deontic_logic\n» ; pk 781 link_en=«…Kettle_logic\n» ; pk 1261 link_en=«…Totalitarianism\n\n»` |
| Vert après (CSV corrigé) | `Réussi! - échec : 0, réussite : 6, ignorée(s) : 0, total : 6, durée : 6 s` |
| Mutants (`.tmp/p24-128/mutants.py`, restauration par copie + sha256 contrôlé) | **4/4 tués**, chacun rouge sur le seul test attendu : M1 critère neutralisé, M2 cellule blanche lue comme vide, M3 épingle 3181, M6 critère rétréci au bord (blanc interne invisible) |
| Suite xUnit complète (arbre corrigé) | `Réussi! - échec : 0, réussite : 4981, ignorée(s) : 6, total : 4987, durée : 2 m` — 4 985 la veille sur l'arbre de #2618, + les 2 tests neufs |
| Rejeu des commandes de `python-tools-tests.yml` | 49/49 `OK rc=0`, `echecs : 0` |

## 7. Ce qui reste après ce grain

- **Re-dérivation** : les cartes mentales suivies (39 occurrences) et l'OWL portent encore `&#xA;`
  jusqu'à la prochaine génération — P23-105 (po-2023, « séance FreeMind après P24-127 + P24-128 »)
  et la PR OWL à part.
- **Sonde du corpus Vertus** (hors grain) : `Cards/Fallacies/Argumentum Virtues - Taxonomy.csv`
  (931 520 o, 224 rangées, 0 LF nu), 1 338 cellules `link_*` non vides, **0** caractère blanc.
