# Q-MUFFIN — « Le muffin au cannabis » quitte « voisins et amis » pour « famille et enfance » (#2581)

**Grain du 01/01/2027 (décision du mainteneur du 29/12, relayée par ai-01).**

## 1. Ce que la décision dit

`Q-MUFFIN`, ouverte au registre le 29/12 et tranchée le 29/12 (réponse « a », même relais d'ai-01 que `Q-PROMOTION`) : « la carte 7.2.1 part dans “famille et enfance” ». Le registre fixe le grain : **chemin `7.1.8`, coordonnées `7,0108`**.

La décision porte sur **une carte**, mais la carte est un **nœud d'export** : son chemin, ses coordonnées et son rattachement à un groupe sont trois propriétés de la même rangée. C'est pourquoi ce grain change le chemin, les coordonnées **et** l'export — trois choses, sur décision d'une seule.

La condition posée par le registre — « il attend la fusion de la PR #2807 : même fichier de données, une PR à la fois » — est **remplie** : la PR **#2807** (Q-PROMOTION) est fusionnée le **2026-12-30T12:25:58Z** (`gh pr view 2807 --json state,mergedAt`).

## 2. Ce qui a été fait

### 2.1 Le CSV des scénarios

**Deux cellules, une seule rangée** : les colonnes `path` (`7.2.1` → `7.1.8`) et `coordonnées` (`7,0201` → `7,0108`). La rangée **reste à sa place physique** dans le fichier (entre `7.1.7` et `7.2.2`), l'ordre numérique du fichier est donc conservé ; c'est le contenu de la rangée qui change.

| | Avant | Après |
|---|---|---|
| `git diff --numstat` | — | **1 / 1** (une rangée) |
| Cellules modifiées | — | **2** (`path`, `coordonnées`), sur 167 rangées × 71 colonnes |
| Fichier | 564 361 o, sha256 `dd4197b3057b91ac6d208ffb97813b50c51770f83bd9860b64c36c00208518bc` | 564 361 o, sha256 `659f7ec1e0c51f32dc53434e35a36dfbb39e0c4885b22831871820897571e1c4` |
| Terminaisons | 168 CRLF, 0 LF nu, pas de BOM | 168 CRLF, 0 LF nu, pas de BOM |

Le `guid` de la rangée est **inchangé** : `37f56ea7-1808-4f78-8a9d-00126c01dc3e`. C'est l'**identité** de la carte qui décide de son nœud d'export, pas son chemin — donc une réimportation **met à jour** la carte au lieu de la dupliquer (voir §2.3).

**Les coordonnées restent uniques** : 167 rangées, **167 coordonnées distinctes**, 0 doublon (mesuré). La nouvelle `7,0108` est le huitième emplacement du groupe `7.1` (`7,0101` … `7,0108`), sans collision.

### 2.2 L'export 2sxc

L'export est un **artefact de pipeline** : il est régénéré, pas écrit à la main. La régénération rejoue `Dnn2sxcConfig.Apply()` pour la seule taxonomie « Scenarii », répertoire courant = celui du convertisseur (les chemins de la configuration y sont relatifs) — c'est ce que fait la sonde `TaxonomyProbe.ExportOnly` de la suite de tests (`Dnn2sxcCommonExportContractTests.cs`).

**9 lignes changent, rien d'autre** : les **8 titres de langue** du nœud de groupe `39d6c5c2-…` (il passe de « famille et enfance » à « voisins et amis ») et le pointeur `<Subcategory>` de la carte du muffin (de `39d6c5c2-…` vers `d66616e3-…`).

| | Avant | Après |
|---|---|---|
| `git diff --numstat` | — | **9 / 9** |
| Fichier | 1 048 646 o, sha256 `416a83de84e27d6d758eca1c1a890fd86e558ce397be11e383fec2f09a4d3bcd` | 1 048 650 o, sha256 `5ef499b5fd92df447832596057d7003bc47fb40da5c11970cdc02bf92f5e4cd3` |
| Blocs `Entity Type="Scenario"` | 1 568 | 1 568 |
| GUID distincts | 196 | 196 |

**L'export committé est reproductible à l'octet près** sur ce poste : la régénération rejouée sur le **CSV d'avant** (blob de `9236ba97`, le muffin en `7,0201`) redonne l'export d'avant — **sha256 `416a83de…`**, `git diff` vide. Rejouée sur le CSV modifié, elle redonne `5ef499b5…` — deux exécutions, mêmes octets. Le delta de 9 lignes est donc **attribuable au seul changement du CSV**, pas à un réglage de l'outil.

**Ce que le dépôt garde lui-même** : `Regeneration_Matches_The_Committed_Export_Byte_For_Byte` (une théorie par taxonomie câblée) régénère chaque export vers un fichier temporaire et le compare à l'export committé. **Rejouée avec l'export d'avant** — le blob de `9236ba97` posé par copie sur l'export régénéré, puis retiré par copie (sha256 identique avant/après) — elle **rougit** : « Scenarii : 9 écart(s) lu(s) entre la régénération et l'export committé », **1 cas non réussi sur 5**, `exit 1`. Sur l'export régénéré : **5 réussis sur 5**, `exit 0`. C'est le contrôle qui échoue sans la régénération : un CSV corrigé sans export régénéré ne passe pas la suite.

### 2.3 Ce que le déplacement produit dans l'export

Les **28 nœuds de groupe** sont synthétisés par l'exporteur : leur libellé est pris dans les **colonnes CSV de la première rangée du groupe** (`BuildScenariiRows` utilise `group.First()`), et leur GUID est **dérivé du chemin**.

Avant ce grain, le groupe `7.2` portait donc le libellé de la carte du muffin — « famille et enfance » — **identique** à celui du groupe `7.1` : l'export committé portait **deux nœuds « famille et enfance »** et **aucun « voisins et amis »** (mesuré sur le blob de la base : 29 nœuds, seul titre porté par deux nœuds), alors que 11 cartes de « voisins et amis » s'y rangeaient.

Après ce grain (mesuré sur l'export régénéré) :

| Nœud de groupe | GUID | Libellé (8 langues) | Cartes |
|---|---|---|---|
| Famille 7 | `1072c9c1-…` | « vie personnelle » (1 libellé) | 24 |
| Groupe 7.1 | `d66616e3-5752-20f5-e059-a3cda13f55ea` | « famille et enfance » (8 langues, 1 libellé chacune) | 8 |
| Groupe 7.2 | `39d6c5c2-3e49-77c3-0a4f-d96fc2dd0211` | « voisins et amis » (8 langues, 1 libellé chacune) | 11 |
| Groupe 7.3 | `b6ae860f-…` | « loisirs et espace public » (8 langues, 1 libellé chacune) | 5 |

Et la carte elle-même : 8 blocs, GUID `37f56ea7-1808-4f78-8a9d-00126c01dc3e` (**le même qu'avant**), `Category` → la famille 7, `Subcategory` → `d66616e3-…` (« famille et enfance »). Le compte d'entités est **inchangé** (196) : le déplacement **n'ajoute ni ne supprime** d'entité, il en change le rattachement.

## 3. Les questions que ce grain pose à ai-01

**(a) Que devient le numéro `7.2.1` ?** Il est **libéré** : le groupe `7.2` garde 11 cartes, numérotées `7.2.2` … `7.2.12` — **un trou** dans la numérotation. Refermer le trou (`7.2.1` … `7.2.11`) déplacerait **11 cartes** (chemin, coordonnées, export, PDF) et n'était **pas** dans la décision : c'est **demandé**, pas fait. Si le trou doit être fermé, c'est un grain à part.

**(b) Le groupe `7.2` disparaît-il ?** **Non.** Il garde 11 cartes ; ce qui change, c'est son **libellé** : il porte désormais « voisins et amis » dans les 8 langues, au lieu du libellé emprunté à la première de ses cartes. Une réimportation ne **duplique** rien (identité par `guid`), mais elle **réaffecte** les 11 cartes au bon groupe.

**(c) Une conséquence hors dépôt, à trancher : le classeur Google.** L'onglet `Cards` du classeur des scénarios portait la table `path;guid` du CSV au 19/12 ([rapport](2581-report-guid-feuille-google-2026-12-19.md)), et l'entrée « Scenarii Cards » de `GSheetSync` y prend **`path` pour clé** (`PrimaryKeyColumn = "path"`, mesuré dans `GSheetSyncRootConfig.cs`). La rangée du muffin y porte donc encore, **sauf pose contraire**, `7.2.1` et `7,0201` — **non mesuré** dans ce grain : l'onglet n'a été ni lu ni écrit. Rien ne rebascule tout seul dans le CSV : les entrées de `GSheetSync` ont `Enabled = false` et `DryRun = true` par défaut (mesuré dans `GSheetSyncConfig.cs`), et, d'après le rapport du 19/12, un téléchargement rouvert s'arrêterait sur la structure des colonnes (32 colonnes du CSV absentes de l'onglet — **non re-mesuré**). Mettre l'onglet à jour serait une **pose de cellules** sur la ligne du muffin (`A`, et `coordonnées` si l'onglet porte cette colonne — **non vérifié**) par la procédure du 19/12 ; elle n'est **pas faite** : c'est une écriture sur un service extérieur, elle attend un mandat.

## 4. Les gardes qui ont dû suivre

**La worklist du corpus** (`docs/corpus/scenarii-voix-en-71.py`) suit les coordonnées de la carte : `7,0201` y figurait en `context` et en `issue`. Mise à jour en `7,0108` — le contrôle qui **rougit sans le correctif** :

- sur le CSV d'avant (blob de `9236ba97`) : `exit=2` — `(a) worklist 71 paires : présentes 69/71, doublons de paire non -> FAIL [('context', '7,0108'), ('issue', '7,0108')]` ;
- sur le CSV corrigé : `exit=0` — `présentes 71/71, doublons de paire non -> PASS` ;
- `--self-test` : `PASS (4/4)`.

**Le test d'épinglage** (`Dnn2sxcScenariiExportContractTests`) :

- `The_Label_Is_Constant_On_Every_Path_Except_The_Pinned_Ones` → **`The_Label_Is_Constant_On_Every_Path`** : la rangée `7.2.1` étant corrigée, il ne reste **aucun chemin épinglé** ; le test épingle désormais **tous** les chemins. **Rejoué par copie** (le fichier de test de `master` posé sur le CSV corrigé, puis retiré par copie, sha256 du fichier identique avant/après) : il **rougit** — *« Expected PathsWhoseLabelsVary(groupRows, 2) to be equal to {"7.2"} … but found empty collection »* : l'ancien test attendait un défaut que la correction a fait disparaître.
- la **constante d'empreinte** `GuidTableFingerprint` (empreinte SHA-256 de la table entière `path;guid`) change : `cdccc7ec2c3c5f77dedb4213ea8cc7e77cb5dd10bbd7f55a12724298314316f9` → `26ac5bac8d5130193b17094fcf314988bb19f2540ae77a009cacfa6067bc3ac2`. Le delta a été **recompté hors du test** : 1 `path` disparu (`7.2.1`), 1 apparu (`7.1.8`), **0 `guid` modifié sur un `path` commun**, et le GUID `37f56ea7-…` qui portait `7.2.1` porte maintenant `7.1.8`. Avant la mise à jour de la constante, la garde rougissait : **8 cas rouges sur 19** dans la classe du test (filtre `FullyQualifiedName~Dnn2sxcScenariiExportContractTests` : 11 réussis, 8 non réussis, exit 1) — 7 fois la même violation d'empreinte, plus l'ancien test d'épinglage. C'est exactement ce que les deux gardes devaient voir.

## 5. Ce qui n'est **pas** fait

- **La régénération des cartes imprimées**. La carte est dans la sélection **« édition février 2022 »** (`édition février 2022` = `1` mesuré sur sa rangée) ; elle est rendue par les gabarits `Argumentum_Scenarii_Face_*` / `Back_*`, qui consomment `{{path}}` (le nom de la carte le porte : `Argumentum_Scenarii_{{path}}..{{catégorie}}_{{titre}}`) et **jamais** `coordonnées` (mesuré : aucune occurrence de `coordonnées` hors `csv` dans les gabarits). Après ce grain, la carte rendue s'appellera donc `…_7.1.8_…` au lieu de `…_7.2.1_…`. **SUPPOSÉ**, non mesuré : que la « position sur la planche imprimée » que documente `tools/2457-p24-78-proposition-pr.py` pour la colonne `coordonnées` suive la valeur de la colonne à l'impression — aucun code du convertisseur ne lit `coordonnees` (mesuré : `Scenario.cs` la déclare et la mappe, rien d'autre). La régénération demande CardPen et Chromium : **pas jouable** sur ce poste, **annoncée**, pas faite.
- **Le site** : rien n'y est posé. `DNNPlatform/` n'est pas touché ; l'export 2sxc est une copie de contenu à réimporter par la suite d'import.
- **`Cards/Scenarii/Archive/2022/`** : c'est la **référence imprimée**, elle n'est pas modifiée (elle porte encore `7.2.1` / `7,21`, l'état de 2022).
- **Les dossiers de re-stamp du 14/09** (`docs/release-dossier/994-…`) : ils mentionnent `7,0201` dans des **relevés datés** ; on ne réécrit pas un relevé daté.
- **La renumérotation du groupe `7.2`** : voir §3 (a).
- **Le classeur Google des scénarios** : voir §3 (c) — l'onglet `Cards` n'a été ni lu ni écrit.

## 6. Les commandes qui re-mesurent

```bash
mkdir -p .tmp   # ignoré par le dépôt : le fichier de travail de la recette

# le CSV : deux cellules, une rangée, terminaisons intactes
git diff --numstat -- "Cards/Scenarii/Argumentum Scenarii - Cards.csv"
python -I -X utf8 -c "import hashlib;print(hashlib.sha256(open(r'Cards/Scenarii/Argumentum Scenarii - Cards.csv','rb').read()).hexdigest())"

# l'export : neuf lignes, et rien d'autre
git diff --numstat -- "Generation/Converters/Argumentum.AssetConverter/Data/Dnn2sxc/2sxcContentExport_Argumentum_Scenarii_0.0.1.xml"

# le delta de l'empreinte path;guid, recompté hors du test (.tmp/ est ignoré par le dépôt).
# 9236ba97 = la base de la branche (origin/master au moment du grain) : la recette tient après la fusion.
git cat-file blob "9236ba97:Cards/Scenarii/Argumentum Scenarii - Cards.csv" > .tmp/head-scenarii.csv
python -I -X utf8 - <<'PY'
import csv, hashlib
CSV = "Cards/Scenarii/Argumentum Scenarii - Cards.csv"
def table(p):
    return [(r["path"].strip(), r["guid"].strip()) for r in csv.DictReader(open(p, encoding="utf-8", newline=""))]
def fp(t):
    return hashlib.sha256("\n".join(sorted(f"{a};{b}" for a, b in t)).encode()).hexdigest()
h = table(".tmp/head-scenarii.csv"); w = table(CSV)
hd, wd = dict(h), dict(w)
print(fp(h), fp(w))
print("paths disparus", sorted(set(hd) - set(wd)), "apparus", sorted(set(wd) - set(hd)))
print("guid modifies sur un path commun", [p for p in set(hd) & set(wd) if hd[p] != wd[p]])
PY

# la worklist du corpus : rouge sans le correctif, vert avec.
# La ligne rouge s'attend à un échec (exit 2) : c'est le contrôle qui échoue, pas la recette.
python -I -X utf8 docs/corpus/scenarii-voix-en-71.py --csv .tmp/head-scenarii.csv   # exit 2 (69/71)
python -I -X utf8 docs/corpus/scenarii-voix-en-71.py                               # exit 0 (71/71)

# les tests
dotnet test "Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj" \
  --filter "FullyQualifiedName~Dnn2sxc|FullyQualifiedName~Scenarii"           # 175/175, exit 0
dotnet test "Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj" \
  --filter "FullyQualifiedName~Regeneration_Matches_The_Committed_Export_Byte_For_Byte"  # 5/5, exit 0
```

**Suite complète mesurée le 01/01/2027** : `dotnet test` du projet de tests — **réussis 5 259, échecs 0, ignorés 6, total 5 265**, code de sortie **0**, deux fois : sur l'arbre du grain (2 min 18 s, après le rejoué par copie du §4), puis **après la fusion d'`origin/master`** (`dedaf623`, cinq PR fusionnées entre-temps : #2834, #2835, #2836, #2839, #2840 — mêmes comptes, 2 min 3 s). Les bancs Python du tableau ci-dessous ont été rejoués sur la tête fusionnée : mêmes verdicts.

**Bancs Python joués le 01/01/2027** — seuls comptent ceux qui **affirment** quelque chose ; la ligne de verdict est copiée de la sortie du banc :

| Banc | Verdict copié |
|---|---|
| `tools/test_1460-structure-charpente-pilot.py` | `Ran 8 tests` · `OK` · exit 0 |
| `tools/dnn_i18n/test_roundtrip.py` | `ROUND-TRIP DoD PASS` · exit 0 |
| `tools/test_458-eav-export-guards.py` | `Ran 23 tests` · `OK` · exit 0 |
| `tools/test_dataset-byte-contract.py` (lit les 5 CSV) | `Ran 29 tests` · `OK` · exit 0 |
| `tools/test_136-p23-60-counts.py` | `Ran 38 tests` · `OK` · exit 0 |
| `tools/test_136-p23-60-counts.py --self-test` | `22/22 mutants killed` · exit 0 |
| `tools/test_2457-p24-78-proposition-pr.py` | `Ran 65 tests` · `OK` · exit 0 |
| `tools/test_458-p24-97-insert.py` (l'index de `docs/dnn/` est touché) | `Ran 40 tests` · `OK` · exit 0 |
| `tools/458-p24-97-insert.py check docs/dnn/README.md` | `check : VERT` · exit 0 |

Deux outils joués le même jour **ne sont pas des contrôles** et ne sont pas comptés : `tools/812-template-stale-csv-audit.py` a **ignoré les 15 gabarits** (`skip 15`, « CSV source introuvable ») — il n'a rien mesuré ; `tools/bytecheck-datasets.py` est un inventaire en lecture seule, sans verdict.

## 7. Suite

Le grain `Q-REMARQUES` (b) — les trois dernières corrections de remarque — est un **grain séparé**, sur le CSV des sophismes ; il n'est pas touché par celui-ci.
