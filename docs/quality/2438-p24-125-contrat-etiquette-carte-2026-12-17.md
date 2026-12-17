# P24-125 — contrat « l'étiquette d'une carte est une cellule du CSV » : porte sur les 17 cartes mentales committées (#2438)

**Date :** 2026-12-17 · **Lane :** po-2024 · **Grain :** P24-125 (pool #458) · **Fichier :**
`Generation/Converters/Argumentum.AssetConverter.Tests/MindmapGeneration/MindmapCardLabelSubstringContractTests.cs`

## 1. Ce que le grain demande

#2438, reste du 14/12 (après P24-94 / #2546) : « un contrat "l'étiquette d'une carte est une
sous-chaîne d'une cellule du CSV" (P24-125, proposition de po-2024) ». Le constat de #2546 : les
cartes Vertus portaient encore des libellés réécrits au CSV le 18/11 (#2303) et `Fallacies_fa`
depuis #2547 — 58 étiquettes périmées, rattrapées seulement à la re-dérivation ; les modes
« patch » du pipeline réécrivent un `*.content.svg` existant sans re-dériver son texte depuis le
CSV — aucun organe ne comparait le texte des cartes au CSV.

## 2. Mesure sur `master` `a4371887` (17/12) — mesuré

17 cartes `*.content.svg` : 9 Sophismes (`Fallacies_<lang>` pour les 8 langues +
`Argumentum_Fallacies_MindMap_cards_fr`) et 8 Vertus (`Argumentum_Virtues_MindMap_<lang>`).
1 408 nœuds `class="node"` par carte Sophismes (id = PK, égal à `pk` partout), 223 par carte
Vertus. **14 456 étiquettes** (9 × 1 408 + 8 × 223).

| Grandeur | Valeur |
|---|---|
| Étiquettes ≠ cellule CSV de leur rangée (`text_<lang>` Sophismes, `title_<lang>` Vertus) | **0** |
| Étiquettes = cellule + badge de repli ` (en)` / ` (fr)` | voir comptes ci-dessous |
| Cellules CSV qui se terminent par `(en)` / `(fr)` | 0 (le badge n'est jamais dans le CSV) |
| Badges présents, Sophismes fr / en / ru / pt / es / ar / fa / zh | 689 / 23 / 1 182 / 1 167 / 1 153 / 1 150 / 1 189 / 1 153 (`cards_fr` = fr) |
| Badges présents, Vertus fr / en / ru / pt / es / ar / fa / zh | 11 / 14 / 25 / 30 / 25 / 41 / 39 / 41 |
| Nœuds dont le badge diffère de ce que `MindMapLinkBadge.GetBadge` rend sur le CSV d'aujourd'hui | **31** couples nœud×carte (§ 5) |

**Règle de lecture de l'étiquette.** Concaténation SANS séparateur des `<text>` directs du groupe
`<g class="node">` — la règle de `MindMapSvgItemPairing` : Batik coupe une longue étiquette en
plusieurs lignes (fr PK 1354 : « … l’ » + « adversaire » ; ru PK 697 : « Сомнительная » +
« причинно- » + « следственная связь » ; 15 groupes multi-`<text>` en fr, 66 en ru). Joindre avec
une espace inventerait un blanc absent de la cellule (c'est ce que faisait une première sonde :
4 faux écarts, tous des espaces après apostrophe ou trait d'union).

**Reproduire** (module `csv` + `html`, depuis la racine) :

```python
import csv, html, re
rows = {r["PK"]: r for r in csv.DictReader(open("Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv", encoding="utf-8-sig", newline=""))}
for lang in ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh"):
    s = open(f"Cards/Fallacies/Mindmaps/{lang}/Fallacies_{lang}.content.svg", encoding="utf-8").read()
    bad = 0
    for m in re.finditer(r'<g\b[^>]*class="node"[^>]*>.*?</g>', s, re.S):
        pk = re.search(r'\bpk="([^"]*)"', m.group(0)).group(1)
        lab = "".join(html.unescape(t) for t in re.findall(r'<text\b[^>]*>(.*?)</text>', m.group(0), re.S))
        cell = rows[pk]["text_" + lang]
        if lab not in (cell, cell + " (en)", cell + " (fr)"):
            bad += 1
    print(lang, bad)   # 0 sur les 8 langues ; même mesure sur les Vertus avec title_<lang>
```

## 3. La porte

`MindmapCardLabelSubstringContractTests` (xUnit, `MindmapGeneration/`) :

- `[Theory]` sur les 9 cartes Sophismes et les 8 cartes Vertus : chaque nœud doit porter
  l'étiquette = cellule CSV de sa rangée, suivie d'un badge de repli **facultatif** ;
  comparaison ordinale (l'égalité est plus forte que la « sous-chaîne » nommée par l'issue).
- Le titre vient de `TitleFunc` du config localisé de production (mêmes `MindMapLocalization`
  que le pipeline) et il est comparé à la **cellule brute** du CSV (`text_<lang>` / `title_<lang>`)
  — une dérive entre `TitleFunc` et la colonne ferait comparer à autre chose qu'une cellule.
- Les formes de badge admises ne sont pas recopiées : `AllowedFallbackBadges()` lit
  `MindMapLinkBadge.GetBadge` sur trois items fabriqués (lien natif servi, repli `en`, repli
  `fr`) et rend `""`, `" (en)"`, `" (fr)"` — seuls badges que `GetBadgeSourceLanguage` peut
  rendre (l. 61 et 69).
- **Anti-vacuité** : compte épinglé 1 408 / 223 par carte, bijection id ↔ PK (un id du SVG
  inconnu du CSV est une violation ; une rangée sans nœud aussi).
- **Témoin fabriqué** dans la classe : carte de 6 nœuds, 4 écarts vus (texte périmé, badge hors
  production `(de)`, id inconnu, rangée sans nœud), 3 verts (étiquette coupée en deux `<text>` +
  badge `(en)`, titre nu, badge `(fr)` d'un autre hop toléré).
- **Témoins sur le corpus réel** (mutation temporaire d'une carte, restaurée par `cp`, jamais
  `git checkout --`) :
  - `Fallacies_fr.content.svg` PK 1354 `adversaire` → `adversaires` : la porte rougit en nommant
    `pk 1354 : étiquette « … l’adversaires » n'est pas la cellule CSV « … l’adversaire »` ;
  - `Fallacies_ru.content.svg` PK 1280 badge ` (en)` → ` (de)` : rouge `pk 1280 : étiquette
    « Обструкция (de) » n'est pas la cellule CSV « Обструкция » (ni … « (en) » / « (fr) »)`.

Sur la tête du grain : `dotnet test … --filter "FullyQualifiedName~MindmapCardLabelSubstringContractTests"`
→ 18/18 verts (17 cartes + témoin), en 4 s.

## 4. Portée

- Les wrappers `.html` inlinent le SVG (ils portent aussi les 1 408 étiquettes, mesuré : même
  résultat que leur `.content.svg`) ; leur fraîcheur est tenue par
  `MindmapWrapperFreshnessGateTests`, et la porte lit la source `*.content.svg`.
- La carte `cards_fr` partage le texte du CSV français (`text_fr`, langue `fr`).
- **Non vérifié** : CI GitHub sur la tête du grain ; aucune re-dérivation de carte n'a été
  lancée (pas de FreeMind ici).

## 5. Observation hors contrat : 31 badges de repli calculés sur le CSV d'avant les corrections `link_*` du 16–17/12

Le badge est un **état dérivé** des cellules `link_*` au moment de la dérivation, pas le texte de
la carte : le contrat tolère un badge de forme production, jamais un texte hors cellule. Mesuré
le 17/12 : 31 couples nœud×carte portent un badge différent de `MindMapLinkBadge.GetBadge` sur le
CSV du jour — Sophismes PK 946 (fr, `cards_fr`) et PK 816 (en, ru, pt, es, ar, fa, zh) ; Vertus
PK 220, 195, 181 (en, pt, es, ar, fa, zh ; 220 aussi en ru) et PK 55 (fr, ru, es). Origine
probable : les corrections d'adresses `link_*` de #2608/#2611/#2617/#2620 (16–17/12) ont déplacé
la source du repli après la dernière dérivation. Ils se rafraîchissent à la prochaine dérivation
des cartes (P23-105) ; aucun texte n'est en cause.

*po-2024*
