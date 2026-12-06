# P23-86 — la colonne qui porte la culture d'une dimension en 2sxc 22 (#2457)

**Grain** P23-86 (#458), pour le site collaboratif #2457. **Livré le 2026-12-06** — auteur `po-2023`,
contre-revue `po-2024`. **Rien n'a été joué en production par ce grain** : la requête corrigée sera
rejouée par W2-53 (web2), en lecture seule. Le grain précédent (P23-69) avait livré la requête
`dimensions` avec `CultureCode` ; W2-35 l'a refusée sur la base servie, la colonne n'existe pas.

## 1. Le fait de départ — le refus de W2-35

W2-35 (web2, 2026-12-06, commentaire 7449090451 sur #2457) a joué les cinq relevés qui passent leur
porte, puis buté sur le sixième :

```text
REFUS: colonne(s) requise(s) absente(s) pour «dimensions» : TsDynDataDimension.CultureCode
```

La porte des colonnes a fait son travail : elle **nomme** au lieu de rendre un zéro. La table réelle
porte **sept colonnes** — `Active, DimensionId, ExternalKey, Name, Parent, SystemKey, ZoneId` — et
**pas de `CultureCode`**. La ligne `== langues declarees : 0 dimension(s) ==` du document est
l'artefact du fichier absent, **pas une mesure** de zéro langue.

Le grain de web2 nommait trois candidates sans trancher (`SystemKey` / `ExternalKey` / `Name`) :
cette note tranche, et la requête suit.

## 2. L'établissement — quelle colonne porte la culture

### 2.1 La source qui a construit les assemblies installées

Les assemblies chargées par le site déclarent toutes `22.01.00` (mesuré 2026-10-27 sur
`DNNPlatform/bin/`, `ToSic.Eav.*` et `ToSic.Sxc.*`).

- Le tag `v22.01.00` du dépôt `2sic/2sxc` est le commit **`0beee468`**, daté **2026-10-29 17:06:43
  +0100**.
- Ce dépôt ne porte **pas** la couche EAV : ses csproj la référencent en dehors de l'arbre
  (`..\..\..\..\eav-server\ToSic.Eav.Apps\ToSic.Eav.Apps.csproj`). La moitié EAV est le dépôt
  `2sic/eav-server`.
- Dans `2sic/eav-server`, **aucun tag v22** ; le commit qui correspond au tag est **`c8f31852`**
  (« Merge pull request #224 from 2sic/develop »), daté **2026-10-29 17:06:47 +0100** — **quatre
  secondes** après le tag 2sxc.
- ⚠️ **`master` n'est pas la source de 22.01.00.** Trois des fichiers de dimensions ont changé
  **après** ce commit (`DimensionDefinition.cs`, `TsDynDataDimension.AddOns.cs`,
  `DbDimensions.cs` — `git diff --stat c8f31852 master`). Les citations ci-dessous sont lues **à
  `c8f31852`**, pas à la tête du dépôt.

### 2.2 Ce que dit le code, à cette version

| Fait | Où |
|---|---|
| la propriété `EnvironmentKey` **est** la colonne `ExternalKey` ; la propriété `Key` **est** la colonne `SystemKey` | `ToSic.Eav.Persistence.Efc/Sys.DbContext/EavDbContext.cs`, `dimension.Property(e => e.EnvironmentKey).HasColumnName("ExternalKey")` et `dimension.Property(e => e.Key).HasColumnName("SystemKey")` ; la table est `ToTable("TsDynDataDimension")` |
| une langue s'écrit avec `EnvironmentKey = cultureCode`, et **`Key` n'est pas posé** | `ToSic.Eav.Repository.Efc/Sys.DbParts/DbDimensions.cs`, `AddZoneDimension(name, externalKey)` → `EnvironmentKey = externalKey` ; appelé par `AddOrUpdateZoneDimension(cultureCode, cultureText, active)` |
| une langue se **résout** par comparaison de `EnvironmentKey`, sans tenir compte de la casse | même fichier, `GetLanguagesUntracked(...).FirstOrDefault(l => l.Matches(cultureCode))` ; `DimensionDefinition.Matches` compare `EnvironmentKey` (`StringComparison.InvariantCultureIgnoreCase`) |
| une **langue** est une ligne dont le parent est la ligne `SystemKey = 'Culture'` | même fichier, `d.ParentNavigation!.Key == EavConstants.CultureSystemKey` ; `EavConstants.CultureSystemKey = "Culture"` |
| le nœud racine porte `Key = 'Culture'` et **pas** d'environnement | même fichier, `AddRootCultureNode(systemKey, name, zone)` → `Key = systemKey` ; appelé avec `EavConstants.CultureSystemKey`, `ParentNavigation = null` |

⇒ **La culture d'une dimension se lit dans `ExternalKey`.** `SystemKey` sert à **reconnaître** la
racine (`'Culture'`), `Name` est le nom d'affichage (« French »), pas un code.

⚠️ **Une incohérence interne à la source, consignée telle quelle** :
`TsDynDataDimension.AddOns.cs` commente `Key = Key!` par *« is never null on a non-root culture »*,
alors que le seul chemin d'écriture d'une langue (`AddZoneDimension`) ne pose pas `Key`. Les deux
ne peuvent pas être vrais de la même base. Cela ne change **pas** la conclusion : le lecteur
d'exécution (`Matches`) compare `EnvironmentKey`, et c'est lui qui décide quelle langue une valeur
suit. Ce que la base servie porte réellement dans `SystemKey` sur les lignes de langue n'est **pas
mesuré** ici (§5).

### 2.3 Le dépôt le savait déjà, ailleurs

Deux outils du dépôt résolvent les cultures par `ExternalKey`, et l'un tourne contre la base :

- [`tools/458-eav-content-export.py`](../../tools/458-eav-content-export.py) —
  `SELECT DimensionId AS id, ExternalKey AS ext FROM TsDynDataDimension WHERE ExternalKey IN (...) AND Active = 1`,
  sous le commentaire *« Resolve culture dimensions by ExternalKey (ids differ across installs) »* ;
  c'est ce qui attestait `fr-FR` = dimension 6 et `en-US` = dimension 7 (zone 3), mesuré le
  2026-10-09.
- [`tools/dnn_i18n/site_content_pipeline.py`](../../tools/dnn_i18n/site_content_pipeline.py) —
  *« the culture code lives in ExternalKey — there is NO CultureCode column »*, mesuré le 2026-10-10
  après un `invalid column name`.

Le défaut de P23-69 n'était donc pas une ignorance du dépôt : l'outil de schéma a recopié le
**dessin** de 2021 au lieu de la table.

## 3. La correction

Une ligne de `REQUIRED` et une colonne de la requête :

```sql
SELECT DimensionId AS dimension_id, ZoneId AS zone_id, Name AS name,
       ExternalKey AS culture_code, Active AS active
FROM TsDynDataDimension
ORDER BY DimensionId
```

La porte des colonnes est **conservée** : elle exige désormais `ExternalKey` sur
`TsDynDataDimension`, et un relevé qui porterait encore `CultureCode` est refusé en **nommant les
deux** :

```text
REFUS: colonne(s) requise(s) absente(s) pour «dimensions» : TsDynDataDimension.ExternalKey -- vu: 'CultureCode' (colonne d'un autre dessin): la culture d'une dimension se lit dans ExternalKey, jamais dans CultureCode (P23-86)
```

Le rapport ne change pas de forme : une ligne sans `ExternalKey` (la racine `Culture` de la zone)
s'affiche avec `-` et **n'est pas une langue**. C'est un fait à lire, pas un défaut : sur la base
servie, les lignes valeur-dimension portent **10 dimensions distinctes** (mesure W2-35) alors qu'un
champ donné en porte au plus **7** — la liste imprimée pourra donc contenir la racine, voire une
dimension inactive, et c'est attendu.

## 4. Le banc, après la correction

`python -I tools/2457-p23-69-app60-schema.py --self-test` — **PASS 44/0** (40 → 44 ; mesuré
2026-12-06, Windows, Python 3.13.16). La fixture porte maintenant les **sept colonnes réelles** :
une racine `Culture` (`SystemKey = 'Culture'`, `ExternalKey` nul) et deux langues dont le `Name`
(« French », « English ») diffère du code (`fr-FR`, `en-US`).

Contrôles ajoutés :

1. **les codes sont lus dans `ExternalKey`** — la fixture rend `fr-FR`/`en-US` alors que les noms
   sont « French »/« English » : un alias sur `Name` ferait disparaître les codes ;
2. **la racine est rendue sans code** (` - ` sur sa ligne, aucun code de culture) ;
3. **mutant F, joué** — un jeu de lignes où `Name` est aliasé comme `culture_code`, c'est-à-dire la
   lecture qu'induisait le dessin 2021 : le rapport reste rempli mais **aucun code** n'apparaît ;
4. **la porte sur la liste 2021** — `CultureCode` à la place de `ExternalKey` : refus, et le message
   nomme les deux colonnes ;
5. **le même refus par la CLI** — `sql --columns-json` sort en **2** et nomme `ExternalKey` et
   `CultureCode`.

Le harnais `tools/test_2457-p23-85-schema-mutations.py` est mis à jour : M1 (« porte désactivée »)
attend maintenant **quatre** rouges (les deux nouveaux contrôles de porte en font partie), et M4
(« `UPDATE` derrière le SELECT de `dimensions` ») attend les **deux** contrôles de langues renommés.

| Commande | Sortie | Exit |
|---|---|---|
| `--self-test` du lecteur | `AUTOTEST: PASS (44 controles, 0 rouges)` | 0 |
| harnais, six mutations | `MUTATIONS: PASS (6 mutants, 0 non rouges)` | 0 |
| harnais `--self-test` | `AUTOTEST: PASS (10 controles, 0 rouges)` | 0 |
| `sql --columns-json <fixture> --only dimensions` | `ExternalKey AS culture_code` imprimé, terminateur unique | 0 |

## 5. Ce que rien ici ne prouve

- **Ce que la base servie porte dans `SystemKey` sur les lignes de langue.** Le seul chemin
  d'écriture de la source ne le pose pas ; une base ancienne peut en porter. Aucun accès base
  depuis cette lane : c'est W2-53 qui le lira, et la requête imprimée ne dépend pas de cette
  réponse.
- **Que chaque zone suit la même convention.** Attesté : zone 3, dimensions 6 et 7 (outil 458,
  2026-10-09). Les autres zones ne sont pas mesurées.
- **Que le T-SQL s'exécute sur SQL Server.** Le banc joue le texte sur SQLite ; `ExternalKey` est
  un identifiant ordinaire, rien dans la requête n'est spécifique au dialecte.
- **Le nombre de langues de la zone 3.** Les 10 dimensions distinctes de W2-35 sont comptées sur
  les lignes valeur-dimension, pas sur `TsDynDataDimension` : la liste imprimée par W2-53 tranchera.

## 6. État

| Élément | État |
|---|---|
| Outil corrigé + banc (44 contrôles, six mutants de données) + harnais mis à jour | PR ouverte (voir le fil #2457) |
| Rejeu en production | **non fait** — W2-53 (web2), lecture seule, après fusion |
| Contre-revue | `po-2024` |
