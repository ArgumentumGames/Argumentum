# #2581 — la colonne `guid` du CSV des scénarios, reportée sur la feuille Google

Date : 2026-12-19 · Lane : `myia-po-2024:Argumentum` · Issue : #2581 (décision de coordination du 18/12, « second écrivain », révisable par l'owner) · Précède : [P24-122, la colonne dans le CSV](2581-p24-122-colonne-guid-scenarii-2026-12-17.md).

## Ce qui change

L'onglet `Cards` du classeur Google des scénarios — celui que lit l'entrée « Scenarii Cards » de
`GSheetSync` (entrée « Scenarii Cards », `GSheetSyncRootConfig.cs`, l. 22–26 : `Gid = 1376497878`,
clé `path`) — porte la colonne `guid` **en `AM`,
39ᵉ colonne, juste après `print_and_play`** : `guid` en `AM1`, puis une valeur par ligne, la ligne
étant retrouvée par son `path` (colonne `A`). Les 167 valeurs sont celles du CSV sur `master`
`c3b5ab2a` (colonne posée par #2628). Aucune autre cellule de l'onglet n'a changé ; les cinq autres
onglets n'ont pas été touchés.

La pose est additive : les 168 cellules étaient vides (mesuré ci-dessous). Elle a été faite par
l'API Sheets directement (`values:batchUpdate`, entrée `RAW`), en une requête.

## Mesures (reproductibles)

| Fait | Nature | Valeur | Instrument |
|---|---|---|---:|
| Onglet avant la pose | mesuré | grille 168 lignes × 43 colonnes, 1 ligne figée, 38 en-têtes nommés (`A`..`AL`) ; colonnes `AM`..`AQ` vides | `spreadsheets.get` (champs `sheets.properties`), puis `spreadsheets.values.get` sur `Cards!A1:AQ168` aux rendus `UNFORMATTED_VALUE` et `FORMULA` |
| Lignes de données, clé | mesuré | 167 lignes, 167 `path` distincts, mêmes valeurs et même ordre que le CSV ; 0 chemin d'un côté sans l'autre | même lecture, comparaison hors ligne |
| Formules | mesuré | 167 cellules, toutes en colonne `B` (`coordonnées`) ; 167 sur 167 identiques après la pose | rendu `FORMULA`, avant et après |
| Pose | mesuré | plage demandée `'Cards'!AM1` ; reçu `Cards!AM1:AM168`, 168 lignes × 1 colonne = 168 cellules, HTTP 200, 2026-12-19 11:46:18Z | reçu de l'API |
| Relecture (11:48Z) | mesuré | sur la grille 168 × 43, 168 cellules changées, toutes dans `AM` ; 167 `guid` égaux au CSV, 0 différent ; en-tête `guid` | comparaison avant/après, hors ligne |
| Empreinte de la table `path;guid` lue sur la feuille | mesuré | `cdccc7ec2c3c5f77dedb4213ea8cc7e77cb5dd10bbd7f55a12724298314316f9` — celle du CSV, et **la constante qu'épingle le test C#** | recette de la fiche du 17/12, appliquée aux colonnes `A` et `AM` |

Témoins `path → guid`, lisibles à l'œil sur la feuille (ceux de la fiche du 17/12) :

| Ligne | `path` (`A`) | `guid` (`AM`) |
|---|---|---|
| 2 | `1.1.1` | `e4d93cfd-9c3c-4beb-89cd-dd20d19c8d45` |
| 3 | `1.1.2` | `8f1fee5f-edd7-482c-b2c3-62b80eb71adf` |
| 82 | `4.1.1` | `e6c5a4b1-8f47-4053-bf81-5268ef8128c4` |
| 168 | `7.3.5` | `2f3fa8a4-29a4-4966-86e5-9521a699c556` |

Le vérificateur a été éprouvé avant d'être cru : l'état lu est vert, et quatre états altérés sont
rouges (un `guid` remplacé, deux `guid` échangés, une formule de `B` changée, la pose absente).

### Relire la pose (accès en lecture au classeur)

Lire les colonnes `A` et `AM` des lignes 2 à 168 — par l'API (`values.get` sur `Cards!A2:AM168`,
colonnes 0 et 38) ou par un export de ces deux colonnes en TSV, sans la ligne d'en-tête, nommé
`export.tsv` — puis, depuis la racine du dépôt (Python ≥ 3.10, stdlib seule) :

```python
import csv, hashlib
with open("Cards/Scenarii/Argumentum Scenarii - Cards.csv", newline="", encoding="utf-8") as f:
    table = {r["path"]: r["guid"] for r in csv.DictReader(f)}
with open("export.tsv", newline="", encoding="utf-8") as f:
    rows = list(csv.reader(f, delimiter="\t"))
sheet = dict(rows)
lines = sorted((p + ";" + g for p, g in sheet.items()), key=str.encode)
print(len(rows), len(sheet), sheet == table,
      hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest())
```

Attendu : `167 167 True cdccc7ec2c3c5f77dedb4213ea8cc7e77cb5dd10bbd7f55a12724298314316f9`.

## Ce que ferait une synchronisation rouverte (lu dans le code et sur les en-têtes, non exécuté)

Après la pose, les 39 en-têtes de l'onglet sont tous des en-têtes du CSV ; le CSV en a 32 que
l'onglet n'a pas (mesuré) : les 8 colonnes de chacune des langues `es`, `ar`, `fa` et `zh`.

- **Téléchargement (feuille → CSV).** `CsvDiffEngine.Compare(localCsv, downloadedCsv)` range ces
  32 noms dans `ColumnsRemoved` (`CsvDiffEngine.cs`, l. 65) ; `SyncSafetyChecker` refuse alors,
  puisque `AbortOnColumnStructureChange` vaut `true` par défaut (`GSheetSyncConfig.cs`, l. 47 ;
  `SyncSafetyChecker.cs`, l. 20), et le téléchargement s'arrête à « Safety check FAILED — download
  aborted », **avant** l'essai à blanc et avant l'écriture (`GSheetSyncRunner.cs`, l. 87–113).
  La fiche du 17/12 écrivait « la colonne disparaît » : ce cas suppose un onglet qui porte les
  autres colonnes du CSV, ce qui n'est pas l'état mesuré.
- **Rouvrir le téléchargement** suppose donc d'abord de décider du sort de ces 32 colonnes : ce
  n'est pas l'objet de ce grain. Les quatre entrées restent `Enabled = false` et `DryRun = true`
  (`GSheetSyncConfig.cs`, l. 14 et 36), avec confirmation (l. 38).

## Retour arrière

Effacer `Cards!AM1:AM168` : ces 168 cellules étaient vides avant la pose, l'onglet revient à son
état d'avant.

## Non vérifié

- Aucune synchronisation n'a été jouée : le comportement du téléchargement est déduit du code et
  des en-têtes mesurés, pas observé.
- `CellLevelDiffEngine` (envoi niveau cellule, CSV → feuille) n'a pas été lu pour le cas d'une
  colonne du CSV absente de l'onglet : on ne sait pas s'il la crée.
- Les cinq autres onglets (`Propositions`, `Print and Play`, `Cards fevrier 2022`, `Print and Play
  fevrier 2022`, `temp`) n'ont pas été lus au-delà de leur nom et de leurs dimensions.
- L'accès au classeur a utilisé le jeton du connecteur Google du poste de travail (hors dépôt) :
  aucun identifiant ni jeton n'est consigné ici.

## Annexe du 01/01/2027 — le CSV a changé sous l'onglet

Sur décision du mainteneur (`Q-MUFFIN`, 29/12), la carte « Le muffin au cannabis » a changé de
chemin (`7.2.1` → `7.1.8`) et de coordonnées (`7,0201` → `7,0108`) dans le CSV
([fiche du grain](2581-q-muffin-deplacement-carte-2027-01-01.md), branche `fix/2581-p24-209-carte-muffin`) ; son guid n'a pas
bougé.

- **L'onglet `Cards` n'a été ni lu ni écrit** par ce grain. **SUPPOSÉ** : sa ligne porte encore
  `7.2.1` en colonne `A`. L'empreinte « lue sur la feuille » du tableau ci-dessus
  (`cdccc7ec…`) **n'est donc plus garantie égale à celle du CSV**, qui vaut désormais
  `26ac5bac8d5130193b17094fcf314988bb19f2540ae77a009cacfa6067bc3ac2`.
- La ligne y est retrouvée **par son `path`** : tant que l'onglet n'est pas aligné, la table de
  l'onglet et celle du CSV diffèrent d'un couple — un lecteur qui les confronte verrait un `path`
  disparu et un `path` apparu portant le **même** guid.
- Rien ne rebascule tout seul dans le CSV : les entrées de `GSheetSync` sont `Enabled = false` et
  `DryRun = true`, et le téléchargement s'arrête sur la structure des colonnes (ci-dessus).
- Aligner l'onglet serait une **pose de deux cellules** (`A` et `coordonnées` de la ligne du
  muffin), par la procédure de ce rapport (mesure avant, pose, relecture). **Non faite** :
  écriture sur un service extérieur, elle attend un mandat de coordination.
