# #136 — L'explorateur de sophismes lit les entités de l'application (grain P23-55)

**Date :** 2026-11-30 · **Lane :** po-2023 · **Décision appliquée :** commentaire d'ai-01 sur #136 (30/11) — « réécrire `_FallacyExplorer_Root.cshtml` pour lire `App.Data["Fallacy"]` au lieu de `App.Query["FallaciesFromCSV"]`, avec la langue lue par les dimensions 2sxc et la cascade `lang` → `en` → `fr` déjà écrite. Plus un test de contrat. »

Chaque affirmation est qualifiée **MESURÉ** (lu dans le dépôt ou dans une base en lecture seule), **RAPPORTÉ** (lu dans un document, non re-mesuré) ou **SUPPOSÉ**.

## 1. Ce qui change

| | Avant | Après |
|---|---|---|
| Source | `App.Query["FallaciesFromCSV"]` (une requête sur CSV) | `App.Data["Fallacy"]` (les entités du type `Fallacy`) |
| Champs | `text`, `desc`, `link`, `path` — noms du CSV, **absents du type** | `Name`, `Description`, `Link` |
| Langue | colonnes `text_<lang>`, `desc_<lang>` | les **dimensions 2sxc** de chaque valeur |
| Lien interne | `fallacy/<EntityId>` — aucune vue de détail n'existe dans l'application | retiré |
| Lien externe | écrit même quand la valeur est vide | écrit seulement si `Link` existe et est non vide |
| Ordre | celui de la requête | nom, puis identifiant |

## 2. Ce que la base contient (MESURÉ, préproduction, SELECT seul)

Type `Fallacy`, application 60 : **1 013 entités**, toutes publiées, 1 013 GUID distincts.

| Attribut | Type | Entités porteuses |
|---|---|---:|
| `Name` | String (titre) | 1 013 |
| `Description` | String | 1 013 |
| `Example` | String | 1 013 |
| `Card`, `Date`, `Difficulty` | Boolean, DateTime, Number | 3 |
| `Parent`, `Order`, `Original`, `Family`, `Subfamily`, `SubsubFamily`, `Author`, `Licence` | Number ou Entity | 0 |

**Aucune valeur ne porte de dimension de langue** : chacune n'a que sa ligne de base. Les 7 dimensions de langue existent dans la table (`en-US`, `ru-RU`, `pt-BR`, `es-ES`, `ar-SA`, `fa-IR`, `zh-CN`, zone 3) mais ne sont reliées à aucune valeur de ce type.

Conséquences sur l'import courant : la vue affiche **du français dans les 8 langues**, **aucun lien externe** (l'attribut `Link` n'existe pas), et ni famille ni ordre sur 1 010 entités.

## 3. La cascade

Une valeur porte soit une langue (clé telle que `en-US`), soit aucune. Le français de source est stocké **sans langue**. La vue lit donc, dans cet ordre : la valeur portant la langue demandée, puis celle portant l'anglais, puis celle qui n'en porte aucune. Un attribut absent rend `null`, jamais une exception.

## 4. Ce qui est éprouvé, et par quoi

| Épreuve | Instrument | Résultat (30/11) |
|---|---|---|
| Contrat du texte de la vue | `tools/test_136-fallacy-explorer-contract.py` — 5 règles, 5 mutants, stdlib, hors ligne | OK |
| Compilation à blanc | `136-compilation-vue-hors-ligne.ps1` — moteur Razor du site, Roslyn du site, 259 références réelles | témoin et vue compilent ; 4 mutants échouent |
| Affichage sur la préproduction | — | **NON EXÉCUTÉ** : la vue réécrite n'a pas été servie |

Le banc de compilation généralise celui de #2398 : il génère le C# d'une vue **non publiée** et le compile hors du site. Son témoin est la source générée par le site pour `_RulesExplorer_RuleList`. Il voit les erreurs de type sur l'API ; il ne voit ni l'affichage, ni les valeurs, ni le nom d'un attribut.

Le contrat a attrapé une erreur de sa propre rédaction : la règle « tout attribut lu est dans les 14 mesurés » refusait `Link`, qui est précisément l'attribut attendu et absent. La règle admet désormais `Link` seul.

Deux pièges mesurés en route, dans le banc : PowerShell est insensible à la casse, une variable locale `$batch` écrase le paramètre `$Batch` ; et une classe de caractères « non ASCII » qui omet `:` refuse `D:\`.

## 5. Liste exacte de ce qui manque

1. **L'attribut `Link`** (0 valeur) et **les dimensions de langue** (0 valeur concernée) : apportés par l'import multilingue du type `Fallacy` — c'est l'objet du plan P23-60, en écriture par web2 seulement.
2. **Un module sur `/Argumentation`** rendant cette vue. MESURÉ (document du 16/11) : seul le module 602 (page `/Règles`) porte l'application 60 ; aucune entité `ViewConfiguration` ni gabarit en base pour cette application, donc la liaison module → vue n'est pas en base. Le mécanisme exact de liaison n'a **pas été localisé** (RAPPORTÉ). La vue figure dans le lot compilé de son dossier, ce qui ne prouve pas qu'une page la rend. Créer ou lier un module est un geste de déploiement : web2.
3. **Une vue de détail**, si l'on veut cliquer sur un sophisme : elle n'existe pas dans l'application (MESURÉ : 10 fichiers suivis, aucune vue de détail des sophismes).
4. **Famille et ordre** sur 1 010 entités, si l'on veut regrouper ou trier autrement que par nom.

**Correction du 02/12 (P23-60, MESURÉ)** : contrairement au point 1, l'export committé ne contient aucun élément `Link` (0 bloc sur 11 264). Le type n'a pas cet attribut (RAPPORTÉ). Cet import ne fournit donc pas de lien externe ; voir le [plan d'import](136-p23-60-import-plan.md).

## 6. Fichiers

- `DNNPlatform/Portals/1/2sxc/Argumentum/_FallacyExplorer_Root.cshtml` — la vue réécrite
- `tools/test_136-fallacy-explorer-contract.py` — le contrat, appelé par le workflow Python
- `tools/test_136-contract-exit.py` — le code de sortie du contrat et le compte de ses contrôles, appelé par le même job

Le 2026-12-01, deux mesures adverses ont durci le contrat. ai-01 : un mutant qui survive imprime « ECHEC » puis « OK » et sort en 0 — un verdict n'est une porte que par son code de sortie. po-2024 : le `--self-test` éprouve sa propre fonction et ne peut pas voir un contrat qui sort en 0 quoi qu'il arrive, ni un self-test qui ne joue plus rien. D'où deux étages : `--self-test` (chaque règle aveuglée laisse survivre son mutant, code 1) et, hors du contrat, `test_136-contract-exit.py` (sur une copie cassée de la vue, le processus sort en 1 ; le self-test joue exactement 8 contrôles). La règle « cascade » exige aussi que le préfixe soit utilisé.

- `docs/dnn/136-compilation-vue-hors-ligne.ps1` — le banc de compilation
