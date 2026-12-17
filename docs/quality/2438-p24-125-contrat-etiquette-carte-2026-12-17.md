# P24-125 — contrat « l'étiquette d'une carte est une cellule du CSV » : porte sur les 17 cartes mentales committées (#2438)

**Date :** 2026-12-17 · **Lane :** po-2024 · **Grain :** P24-125 (pool #458) · **Fichier :**
`Generation/Converters/Argumentum.AssetConverter.Tests/MindmapGeneration/MindmapCardLabelSubstringContractTests.cs`

**Révision du 17/12, après la contre-revue de NanoClaw sur #2624** (3 P3 + 1 coquille, rien de
bloquant) : garde « cellule vide » et ses témoins (§ 3), chemins des cartes sans barre inversée
(§ 3), en-tête de classe corrigé, origine mesurée et rattachement des 31 badges (§ 5).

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
- **Garde « cellule vide »** (ajoutée à la contre-revue) : une cellule d'étiquette vide — ou
  réduite à des blancs — est une violation à elle seule. Sans elle, un nœud à étiquette vide
  passe (`"" == ""`), et une étiquette réduite à son badge aussi (`"" + badge`). Mesuré : 0 telle
  cellule sur les 16 colonnes d'étiquettes (sonde du § 5, compteur de la sonde C#).
- **Témoin fabriqué** dans la classe : carte de 8 nœuds, 6 écarts vus (texte périmé, badge hors
  production `(de)`, id inconnu, rangée sans nœud, cellule CSV vide, cellule CSV réduite à un
  blanc insécable), 3 verts (étiquette coupée en deux `<text>` + badge `(en)`, titre nu, badge
  `(fr)` d'un autre hop toléré).
- **Deux mutants du détecteur**, appliqués puis retirés (jamais committés) : garde rétrécie à
  `IsNullOrEmpty` → témoin rouge, « Expected violations to contain 6 item(s) … but found 5 »
  (la cellule à blanc insécable n'est plus vue) ; garde retirée → « … but found 4 » (les
  cellules vide et blanche passent).
- **Chemins des 17 cartes** assemblés par `Path.Combine(langue, nom)` au lieu de barres
  inversées en dur (contre-revue) ; contrôle : la porte elle-même, qui lit les 17 cartes.
- **Témoins sur le corpus réel** (mutation temporaire d'une carte, restaurée par `cp`, jamais
  `git checkout --`) :
  - `Fallacies_fr.content.svg` PK 1354 `adversaire` → `adversaires` : la porte rougit en nommant
    `pk 1354 : étiquette « … l’adversaires » n'est pas la cellule CSV « … l’adversaire »` ;
  - `Fallacies_ru.content.svg` PK 1280 badge ` (en)` → ` (de)` : rouge `pk 1280 : étiquette
    « Обструкция (de) » n'est pas la cellule CSV « Обструкция » (ni … « (en) » / « (fr) »)`.

Sur la tête issue de la contre-revue (mesuré) :
`dotnet test "Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj"
-c {Debug|Release} --filter "FullyQualifiedName~MindmapCardLabelSubstringContractTests"` → 18/18
verts (17 cartes + témoin) dans les deux configurations, en 6 s ; suite complète du projet en
Debug → 4 999 réussis, 0 échec, 6 ignorés (5 005), en 2 min 53 s. Sur la tête `96e0b556` :
CI GitHub 41/41 (relevé le 17/12 à 01:55Z, commentaire de la PR). La CI de la tête issue de la
contre-revue est relevée dans le commentaire de la PR.

## 4. Portée

- Les wrappers `.html` inlinent le SVG (ils portent aussi les 1 408 étiquettes, mesuré : même
  résultat que leur `.content.svg`) ; leur fraîcheur est tenue par
  `MindmapWrapperFreshnessGateTests`, et la porte lit la source `*.content.svg`.
- La carte `cards_fr` partage le texte du CSV français (`text_fr`, langue `fr`).
- **Non vérifié** : la CI GitHub de la tête issue de la contre-revue au moment d'écrire ces
  lignes (relevée ensuite dans le commentaire de la PR) ; la suite complète en Release
  (seule la classe l'est, en Release) ; aucune re-dérivation de carte n'a été lancée
  (P23-105, § 5) ; l'état des **adresses** portées par les 31 nœuds du § 5 n'est pas mesuré
  ici — c'est l'objet de la porte de #2615 (pool #458, état lu le 17/12 : rouge sur `master`
  jusqu'à P23-105).

## 5. Observation hors contrat : 31 badges de repli calculés sur le CSV d'avant les corrections `link_*`

Le badge est un **état dérivé** des cellules `link_*` au moment de la dérivation, pas le texte de
la carte : le contrat tolère un badge de forme production, jamais un texte hors cellule. Mesuré
le 17/12 à 15:33Z sur `a4371887` : **31 couples nœud×carte** portent un badge différent de celui
que `MindMapLinkBadge.GetBadge` rend sur le CSV du jour.

| PK | Cartes concernées | Badge affiché | Badge rendu aujourd'hui | Couples |
|---|---|---|---|---|
| Sophismes 816 | en | — | ` (fr)` | 1 |
| Sophismes 816 | ru, pt, es, ar, fa, zh | ` (en)` | ` (fr)` | 6 |
| Sophismes 946 | fr, `cards_fr` | — | ` (en)` | 2 |
| Vertus 220 | en, ru, pt, es, ar, fa, zh | ` (fr)` | — | 7 |
| Vertus 195 | en, pt, es, ar, fa, zh | ` (fr)` | — | 6 |
| Vertus 181 | en, pt, es, ar, fa, zh | ` (fr)` | — | 6 |
| Vertus 55 | fr, ru, es | — | ` (en)` | 3 |

Total dérivé de la table : 1 + 6 + 2 + 7 + 6 + 6 + 3 = **31** (mesuré : 31). Trois formes : 19
nœuds Vertus affichent « (fr) » pour une rangée qui n'a plus aucun lien ; 6 nœuds Sophismes 816
affichent « (en) » alors que le repli rendu aujourd'hui est « (fr) » ; 6 nœuds n'affichent rien
alors que leur lien natif a disparu.

**Deux instruments, même mesure.** (1) Sonde jetable dans la classe de test, jamais committée :
badge affiché lu par le détecteur de la porte, badge attendu rendu par la fonction de production
sur la rangée chargée par `FallacyClassMap` / `VirtueClassMap`. (2) Rejeu indépendant en Python
(std-lib, depuis la racine du dépôt) : la cascade `link_<lang> ?? link_en ?? link_fr` relue sur
les cellules brutes du CSV, les SVG lus par expression régulière — même total, même répartition
par carte (`fr [1, 1, 1]`, `en [1, 3]`, `ru [1, 2]`, `pt [1, 3]`, `es [1, 4]`, `ar [1, 3]`,
`fa [1, 3]`, `zh [1, 3]` ; dans l'ordre Sophismes, `cards_fr`, Vertus) :

```python
import csv, html, re
F = "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv"; V = "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv"
L = ("fr", "en", "ru", "pt", "es", "ar", "fa", "zh")
def rows(path, pk):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return {r[pk].strip(): r for r in csv.DictReader(f)}
def badge(row, lang):                                   # MindMapLinkBadge.GetBadgeSourceLanguage, relu sur le CSV brut
    hop = next((h for h in (lang, "en", "fr") if (row.get("link_" + h) or "").strip()), None)
    return "" if hop is None or hop == lang else f" ({hop})"
def stale(table, pk, lang, title, svg):
    with open(f"Cards/Fallacies/Mindmaps/{svg}", encoding="utf-8") as f:
        source = f.read()
    n = 0
    for m in re.finditer(r'<g\b[^>]*class="node"[^>]*>.*?</g>', source, re.S):
        key = re.search(r'\bpk="([^"]*)"', m.group(0)).group(1)
        label = "".join(html.unescape(t) for t in re.findall(r"<text\b[^>]*>(.*?)</text>", m.group(0), re.S))
        n += label != table[key][title] + badge(table[key], lang)
    return n
fallacies, virtues = rows(F, "PK"), rows(V, "pk")
for lang in L:
    maps = [f"{lang}/Fallacies_{lang}.content.svg"] + ([f"{lang}/Argumentum_Fallacies_MindMap_cards_fr.content.svg"] if lang == "fr" else [])
    maps.append(f"{lang}/Argumentum_Virtues_MindMap_{lang}.content.svg")
    counts = [stale(fallacies, "PK", lang, "text_" + lang, maps[0])] + [stale(fallacies, "PK", lang, "text_" + lang, svg) for svg in maps[1:-1]]
    counts.append(stale(virtues, "pk", lang, "title_" + lang, maps[-1]))
    print(lang, counts)   # fr [1, 1, 1] … zh [1, 3]
```

**Origine (mesurée).** Les 17 `*.content.svg` ont toutes été touchées pour la dernière fois par
le même commit, `16ac3d12` (P24-94, 14/12 12:34Z) — `git log -1 --format="%H %cI" -- <carte>`.
Depuis, quatre commits de `master` touchent les deux CSV de taxonomie — `git log --format="%h %cI
%s" 16ac3d12..origin/master -- <les deux CSV>` : #2614 `8b40146b` et #2611 `0f6c5851` (15/12
04:34Z), #2617 `13f21868` (15/12 20:21Z), #2620 `a4371887` (16/12 12:23Z). Sur les 6 PK du
tableau, **10 cellules `link_*` ont changé** (CSV lu à `16ac3d12` par `git show`, comparé cellule
à cellule au CSV de `HEAD` ; témoin de l'instrument : 26 cellules `link_*` des Sophismes diffèrent
entre les deux états — il voit un changement) :

| PK | Cellules changées depuis `16ac3d12` | Effet sur le badge |
|---|---|---|
| Sophismes 946 | `link_fr` vidée | lien natif disparu : repli `en`, badge manquant (2 cartes) |
| Sophismes 816 | `link_en` vidée ; adresse de `link_fr` corrigée | repli passé de `en` à `fr` : ` (en)` faux sur 6 cartes, ` (fr)` manquant sur `en` |
| Vertus 220 | `link_fr` vidée | plus aucun lien : ` (fr)` orphelin sur 7 cartes |
| Vertus 195 | `link_fr`, `link_ru` vidées | plus aucun lien : ` (fr)` orphelin sur 6 cartes (la carte ru servait son lien natif, sans badge) |
| Vertus 181 | `link_fr` vidée | plus aucun lien, sauf `link_ru` : ` (fr)` orphelin sur 6 cartes |
| Vertus 55 | `link_fr`, `link_ru`, `link_es` vidées | lien natif disparu : repli `en`, badge manquant (3 cartes) |

**Erratum.** L'en-tête de la classe disait « Vertus pk 220, 195, 181 (7 langues) » — suivi, ce
total ferait 33. Seul 220 couvre 7 langues (ru compris) ; 195 et 181 en couvrent 6. Elle datait
aussi les corrections de « 16–17/12 » et citait #2608 (l'issue) : les quatre commits sont du
15–16/12 et le correctif de PK 816 est #2614. Corrigé dans le même commit (coquille relevée par
la contre-revue ; dates et commits mesurés ici).

**Rattachement.** Ces 31 badges se rafraîchissent à la re-dérivation des cartes, grain **P23-105**
(pool #458 : « Re-dériver les cartes mentales committées après #2614, #2611, #2617 et #2620 ;
FreeMind exige une fenêtre au premier plan ; la branche intègre #2615 » ; état lu le 17/12 :
READY depuis #2620, lane po-2024). Une porte stricte (étiquette = cellule + `GetBadge`, aucune
exception) serait rouge sur `master` aujourd'hui, et le resterait sur toute branche issue de
`master` tant que P23-105 n'est pas fusionnée : elle n'est **pas** ajoutée ici ; elle est proposée
comme grain à part, à fusionner juste après P23-105.

*po-2024*
