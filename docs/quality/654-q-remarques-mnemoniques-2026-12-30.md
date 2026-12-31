# Q-REMARQUES (#654, #458) — Quatre cellules de remarque corrigées en brouillon, l'export régénéré, le banc élargi

## En bref

La question **Q-REMARQUES**, posée au mainteneur le 29/12, portait sur **dix cellules de remarque** du corpus des Vertus qui contredisent la règle R1 de la fiche P24-199 (#654) — plus **une** que la règle ne voyait pas. **Ma recommandation est (b)** : *corriger les trois dernières et laisser les sept*. Elle a été remise au mainteneur le **29/12 à 23:13:00Z**, par le relais d'ai-01:CoursIA, qui indique que la question n'était pas encore sur la feuille du mainteneur et qu'il l'y ajoutait dans la soirée. **Aucune réponse du mainteneur sur Q-REMARQUES n'est revenue** au moment où cette fiche est écrite (30/12 à 00:23:56Z : boîte de réception de la lane, 391 messages ; intercom du `global`, 8 messages ; intercom du tableau de bord du workspace, 18 messages — aucun n'en porte). **La PR est donc en brouillon : rien ne se fusionne avant la réponse.**

Ce grain **prépare** cette réponse, et rien d'autre :

- **quatre cellules** du CSV des Vertus changent (les trois nommées, plus une que la recommandation couvre par lecture — § 1) ;
- l'**export 2sxc committé** des Vertus est régénéré par l'exporteur de production : **4 éléments `<Example>`** sur 1 784 ;
- le **banc** gagne une section **6c** qui lit **tout le corpus sur les huit langues** (35 → **40 cas**) ;
- le **plancher** du job CI passe de **35 à 40**.

Un grain, une PR, sept fichiers : le corpus, son export, le banc, le job, deux fiches et l'index.

## 1. La question, la recommandation, et les quatre cellules

La question, telle que posée (registre, bloc épinglé du `global`) :

> *Ce qui est demandé* : (a) ne rien changer ; (b) corriger les trois dernières (Darapti en lettres latines, russe et persan ; « Ferison » retiré) et laisser les sept ; (c) corriger les trois **et** retirer le nom des sept ?

Réponse du mainteneur : **pas encore revenue**. Ma recommandation est **(b)** ; elle lui a été remise le 29/12 à 23:13:00Z par le relais d'ai-01:CoursIA, qui indique que la question n'était pas encore sur la feuille du mainteneur et qu'il l'y ajoutait dans la soirée. Au moment où cette fiche est écrite (30/12 à 00:23:56Z), aucune réponse n'est arrivée : tout ce qui suit est **préparé, pas décidé**, et la PR est **en brouillon**. Si la réponse est (a), la PR se ferme sans rien changer ; si elle est (c), les sept cellules laissées demandent un second grain.

Les « trois dernières » sont les trois dernières des dix cellules nommées au § 6 de la fiche P24-199 (`docs/quality/654-p24-199-jetons-latlins-mnemoniques-2026-12-29.md`) :

| pk | carte | cellule | avant | après |
|---|---|---|---|---|
| 115 | `Syllogisme de 3e figure` | `remark_ru` | translittération cyrillique du jeton `Darapti` | le jeton **`Darapti`**, en latin |
| 115 | `Syllogisme de 3e figure` | `remark_fa` | translittération perso-arabe du même jeton | le jeton **`Darapti`**, en latin |
| 126 | `Syllogisme Fresison` | `remark_es` | le faux nom **`Ferison`**, le jeton d'un *autre* pk | **retiré** |

**Une cellule de plus, que la recommandation couvre par lecture — à dire au mainteneur.** La `remark_ru` du **pk 126** portait la **forme cyrillique** du même faux nom (`Ферисон`) : c'est « la cellule, dans le périmètre, qui porte le même faux nom en translittération et qu'aucun contrôle ne voit » (§ 6 de la fiche P24-199). Elle est corrigée dans ce grain, **au même titre** : même carte, même faux nom, autre script. Si le mainteneur veut la laisser, il le dit : **la cellule est seule dans son hunk** (ligne physique 128 du CSV), et le banc perd alors son contrôle sur le faux nom cyrillique.

Les **sept** autres cellules — `remark_es`, `remark_pt`, `remark_ru` du pk 107 (Celarent), `remark_en`, `remark_es`, `remark_pt`, `remark_ru` du pk 109 (Ferio) — sont **laissées** par la recommandation, et **épinglées comme détecteurs de changement** : elles nomment le jeton de leur propre carte sans que leur source FR en nomme un ; le banc vérifie qu'elles sont **exactement** ces sept-là, et pas une de plus.

## 2. Ce qui est fait

### 2.1 Les quatre cellules du CSV (corpus des Vertus)

**Méthode :** édition **chirurgicale dans la ligne physique** (le fichier a une rangée par ligne), **pas** de re-sérialisation globale. Le témoin de round-trip du fichier **échoue** sur le corpus d'aujourd'hui : une cellule vide `""` (ligne physique 9) perd ses guillemets à la re-sérialisation, et le fichier ressort à **932 035 octets** au lieu de **932 041**. Les quatre cellules sont donc remplacées dans leur ligne, puis le fichier est relu et comparé **cellule à cellule**.

*Mesuré : « avant » = le blob de `master` `d712e60f`, « après » = l'arbre corrigé.*

| | octets | sha256 | BOM | CRLF | LF nu | enregistrements csv | colonnes |
|---|---:|---|---|---:|---:|---:|---:|
| avant | 932 041 | `1795301f008d2753275c0f00146097d39ac8713e3caa04f69d3fda6922f0e15d` | oui | 224 | 0 | 224 (1 en-tête + 223 rangées) | 82 |
| après | 932 004 | `f7becb1e011b863b85b671840c5f58374110421cbe6784c6f66b07792da383b4` | oui | 224 | 0 | 224 (1 en-tête + 223 rangées) | 82 |

La comparaison **cellule à cellule** (tous les pks, toutes les colonnes) donne **exactement 4 cellules différentes** — les quatre du § 1, sur les lignes physiques **117** et **128** (`git diff --numstat` : **2 / 2**).

### 2.2 L'état de la règle R1, avant et après

*Mesuré sur les huit langues, tous les pks :*

| | avant | après |
|---|---:|---:|
| cellules dont la source FR nomme un jeton | **40**, sur **5** pks | **40**, sur **5** pks |
| …qui ne portent pas leur jeton | **2** (`remark_ru` et `remark_fa` du pk 115) | **0** |
| cellules qui nomment un jeton sans que la source FR en nomme un | **8** | **7** (les sept laissées) |
| cellules porteuses d'un jeton latin | **46** | **47** |
| cellules porteuses du faux nom cyrillique | **1** (`remark_ru` du pk 126) | **0** |

Les jetons translittérés ont été **vérifiés contre le corpus d'avant la conversion** (blob `30f33429^` : `title_ru` et `title_fa` des pk 116 et 121) : `Дарапти`, `داراپتی`, `Ферисон`. Une translittération n'est pas un jeton latin : le banc le vérifie lui-même (§ 2.4).

### 2.3 L'export 2sxc committé, régénéré

Aucun script de `tools/` ni de `scripts/` ne réécrit un export committé (*mesuré à `d712e60f`* : les cinq qui citent l'exporteur, l'export ou son dossier — `136-p23-60-counts.py`, `dnn_i18n/site_content_pipeline.py`, `large-blob-guard.py`, `test_136-p23-60-counts.py`, `test_dataset-byte-contract.py` — les lisent seulement). La régénération passe donc par l'exporteur de production, piloté par la configuration réelle (`Dnn2sxcConfig`). Elle a été faite par un **fichier de test temporaire** (non committé, supprimé ensuite) qui appelle l'exporteur sur le chemin de l'artefact committé.

*Mesuré :* **1 784 entités** avant et après, **1 784 éléments `<Example>`** avant et après, **4 entités** différentes :

| pk | langue | guid | `<Example>` |
|---|---|---|---|
| 115 | `ru-RU` | `2e5852bf-1ee2-bc70-be81-ada345122264` | translittération → `Darapti` |
| 115 | `fa-IR` | `2e5852bf-1ee2-bc70-be81-ada345122264` | translittération → `Darapti` |
| 126 | `es-ES` | `29ba2a2d-7c6c-93b0-4bda-fb963c3026d2` | `Ferison` retiré |
| 126 | `ru-RU` | `29ba2a2d-7c6c-93b0-4bda-fb963c3026d2` | forme cyrillique retirée |

Octets : 1 162 776 → **1 162 739** (−37) ; sha256 `628f70f972bc643702762f00940e2592f02ee20536f2c442dbc93fbeafb108b6` → `beaa7688ad09b36accdad5b16af860b38b66eedfb96e7157882fd7b7396a7bd2` ; `git diff --numstat` : **4 / 4**. Le contrôle qui dit que l'export **suit** le CSV est explicite : pour les quatre entités, le `<Example>` exporté **est** la cellule `remark_<langue>` du CSV après correction (**4 sur 4**).

### 2.4 Le banc, et son contrôle inverse

La section **6c** du banc (`tools/test_mnemonics_to_latin.py`) lit **tout le corpus sur les huit langues** — plus la restriction « 19 pks × 4 langues » de la section 6b — et tient trois contrôles :

| contrôle | ce qu'il épingle |
|---|---|
| `test_la_source_fr_est_portee_dans_les_huit_langues` | les **40** cellules dérivées de `remark_fr` (sur 5 pks) portent leur jeton latin, et l'ensemble dérivé ne bouge pas |
| `test_les_seules_remarques_sans_source_sont_les_sept_laissees` | les cellules qui nomment un jeton sans source FR sont **exactement** les sept laissées, chacune nommant le jeton de sa propre carte |
| `test_aucune_remarque_ne_porte_le_faux_nom_cyrillique` | **aucune** cellule ne porte la forme cyrillique du faux nom |

Un **quatrième** contrôle est l'inverse : il **remet** chaque cellule corrigée dans son état d'avant, et vérifie que le contrôle correspondant **rougit**. Le cinquième vérifie que les trois translittérations ne se ressemblent pas et ne portent pas de lettre latine.

*Mesuré :* sur le corpus corrigé, `Ran 40 tests` puis `OK` (rc 0) ; sur le **corpus de `master` `d712e60f`** (arbre de relecture, même banc — sha256 `f49d87172f7d1c5779cced6a5cf1f182d74947f28c130432fffbe47b00f51fab` pour les deux copies), `Ran 40 tests` puis `FAILED (failures=4)` : **les quatre nouveaux contrôles** rougissent, et eux seuls. Le plancher du job CI passe de **35 à 40** (le banc en a 40).

### 2.5 La suite xUnit

*Mesuré sur le worktree, corpus corrigé et export régénéré :* **réussis 5 230, échecs 0, ignorés 6, total 5 236**, code de sortie 0 (2 min 34 s).

Avant la régénération de l'export, le même worktree donnait **échecs 1, réussis 5 229, ignorés 6, total 5 236** — un seul rouge, `Dnn2sxcCommonExportContractTests.Regeneration_Matches_The_Committed_Export_Byte_For_Byte(taxonomy: "Virtues")`, qui nommait **4 écarts**, les quatre `<Example>` du § 2.3. Le contrat d'octets est donc tenu **dans les deux sens** : il voit la dérive de l'artefact committé, et il est vert quand l'artefact est régénéré.

## 3. Ce qui n'est pas fait, et les limites

- **La décision elle-même** : la réponse du mainteneur à Q-REMARQUES n'est pas encore arrivée (§ 1) ; la PR est en brouillon, et tout ce que cette fiche décrit est préparé, pas appliqué à `master`.
- **Les rendus** (PDF, HTML) ne sont **pas** régénérés : leur régénération demande la station de maintenance (CardPen local, Chromium, Ghostscript). L'artefact committé qui portait ces quatre cellules — l'export 2sxc — l'est. *Mesuré, blob par blob, sur les **13 468** fichiers suivis de `master` `d712e60f` (dont **3 224** hors `DNNPlatform/` et **10 244** dessous)* : le texte fautif (cyrillique, perso-arabe, « El silogismo Ferison ») est porté par **le CSV et son export**, plus par des documents datés (`docs/investigations/…`, la fiche P24-199) et par le banc lui-même ; **rien sous `DNNPlatform/` ne le porte**. La suite xUnit rejoue les contrats de l'OWL et des cartes mentales, verte.
- **`tools/mnemonics_to_latin.py --apply` n'est pas exact au bit près sur le corpus d'aujourd'hui** : l'outil re-sérialise le fichier entier, et le témoin de round-trip échoue (la cellule `""` de la ligne physique 9 perd ses guillemets : 932 035 octets au lieu de 932 041). **Signalé, non corrigé** : c'est un autre grain, qui touche l'outil et pas ce corpus.
- **Une seule forme translittérée a été mesurée** : le faux nom cyrillique du pk 126. Le banc en épingle **une** entrée : une autre forme translittérée du même nom, ou un autre nom faux, ne serait pas vue. C'est la limite (b) du § 6 de la fiche P24-199, qui tient toujours.
- **Le texte des sept cellules laissées** n'est pas relu : elles sont épinglées, pas corrigées.
- **Le contenu des 14 cellules de remarque converties** par #2328 (21/11) n'est pas relu par ce grain : il ne les touche pas.

## 4. L'ordre de fusion

Ce grain touche le **CSV des Vertus** ; le grain Q-PROMOTION (#2807) touche le **CSV des Scénarii**. La PR de ce grain (#2808) est **autonome** : elle ne dépend d'aucune autre PR. Elle est **en brouillon** : sa fusion attend la réponse du mainteneur à Q-REMARQUES.

*Mesuré : liste des PR ouvertes lue le 29/12 à 23:59:45Z — **13 PR** ; pour chacune, `git diff --name-only origin/master...<tête>` :*

- **aucune PR ouverte ne touche le CSV des Vertus** ni son export ; la seule qui touche un CSV de `Cards/` est #2807, sur celui des Scénarii — un CSV par PR ouverte ;
- **#2800** touche le même fichier de workflow (un autre job) et **#2804** le même index (`docs/quality/README.md`) : les zones sont éloignées, la fusion automatique devrait suffire ; si elle ne suffit pas, `master` sera fusionné dans la branche, jamais rebasée.

## 5. Re-mesurer

La recette ci-dessous se joue **depuis la racine du dépôt**, sur la branche de la PR ; elle a été jouée telle quelle, avant le commit. Chaque commande porte son résultat attendu.

```bash
# 1. les quatre cellules du CSV, et rien d'autre -- attendu : « 2 2 »
git diff --numstat origin/master -- "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv"

# 2. lesquelles -- attendu : « rangees 223 | cellules differentes 4 »
python -I - <<'PY'
import csv, io, subprocess
P = "Cards/Fallacies/Argumentum Virtues - Taxonomy.csv"
def lignes(brut):
    return {int(r["pk"]): r for r in csv.DictReader(io.StringIO(brut.decode("utf-8-sig"), newline=""))}
avant = lignes(subprocess.run(["git", "show", "origin/master:" + P], capture_output=True, check=True).stdout)
apres = lignes(open(P, "rb").read())
ecarts = sorted((pk, c) for pk in avant for c in avant[pk] if avant[pk][c] != apres[pk][c])
print("rangees", len(avant), "| cellules differentes", len(ecarts), ecarts)
PY

# 3. l'export -- attendu : « 4 4 » ; et le contrat qui le rejoue -- attendu : 48 reussis, 0 echec
git diff --numstat origin/master -- "Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/2sxcContentExport_Argumentum_Virtues_0.0.1.xml"
dotnet test "Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj" --filter "FullyQualifiedName~Dnn2sxcCommonExportContractTests"

# 4. le banc sur le corpus corrige -- attendu : « Ran 40 tests », « OK »
python -I -X utf8 tools/test_mnemonics_to_latin.py

# 5. le meme banc sur le corpus de master -- attendu : « Ran 40 tests », « FAILED (failures=4) »
mkdir -p .tmp && d=$(mktemp -d .tmp/banc-sur-master-XXXX) && mkdir -p "$d/tools" "$d/Cards/Fallacies"
git show "origin/master:Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" > "$d/Cards/Fallacies/Argumentum Virtues - Taxonomy.csv"
cp tools/test_mnemonics_to_latin.py tools/mnemonics_to_latin.py "$d/tools/"
python -I -X utf8 "$d/tools/test_mnemonics_to_latin.py"

# 6. la suite entiere -- attendu : 5 230 reussis, 0 echec, 6 ignores
dotnet test "Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj"
```

## 6. Le lien

- Question : **Q-REMARQUES**, posée le 29/12 ; recommandation (b) remise au mainteneur le 29/12 à 23:13:00Z ; **réponse attendue** (PR #2808, en brouillon).
- Fiche de référence : `docs/quality/654-p24-199-jetons-latlins-mnemoniques-2026-12-29.md` (§ 3.4, § 6) ; règle R1 : une remarque nomme le jeton latin **si et seulement si** sa source FR le nomme.
- Grain de #458 ; banc `tools/test_mnemonics_to_latin.py`, job CI `mnemonics-to-latin`.

*po-2024*
