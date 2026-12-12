# P24-118 — le dos des Règles parle la langue du deck, pas le français (#134)

**Date :** 2026-12-12 · **Lane :** po-2024 · **Grain :** P24-118 (pool #458, bloque le tag
`v2.0.0`) · **Fichiers :**
`Generation/Converters/Argumentum.AssetConverter/AssetConverterConfig.cs`,
`Generation/Converters/Argumentum.AssetConverter.Tests/Localization/CardSetLocalizationCoverageTests.cs`,
`docs/quality/134-p24-118-dos-regles-tagline-2026-12-12.md` (cette fiche),
`docs/quality/README.md` (rangée d'index, slot `a8`).

## 1. Ce que le grain demande

Le verdict visuel d'ai-01 sur P23-71 ([#134 c.7648331263](https://github.com/ArgumentumGames/Argumentum/issues/134#issuecomment-7648331263))
a nommé **deux** défauts qui bloquent le tag. Le second : *« Print&Play Tarot Light et
complet, dos des Règles avec l'accroche **française** dans 7 langues »*, avec la cause déjà
établie — le groupe de localisation Règles de `AssetConverterConfig.cs` ne portait
**aucune** `BackFieldConversions`.

La rangée du pool : ajouter `tagline_fr` → `tagline_<lang>` au groupe Règles, **généraliser**
la garde de `CardSetLocalizationCoverageTests` (elle ne couvrait que le groupe Vertus), prouver
les **deux mutations** rouges, contre-revue po-2023.

## 2. Le défaut, troisième membre d'une famille

`Argumentum_Fallacies_Back_fr.json` est le dos du deck — la décision (i) du 28/10/2026,
épinglée par `RulesPrintAndPlayBackContractTests`. **Neuf CardSets** le partagent (mesuré par la
garde elle-même, sur le nom de fichier de `BackCardSetInfo.JsonFilePathDebug`) : `Fallacies`,
`Fallacies-2`, `Fallacies-3`, `Fallacies-Print&Play`, `Fallacies-Print&Play-Light`, `Virtues`,
`Virtues-Print&Play-Light`, `Rules-Print&Play`, `Rules-Print&Play-Full`.

Son mustache ne vit que par **un** jeton : `<div class="footer footer-tagline">{{tagline_fr}}</div>`.
Son CSV **embarqué** est la source de données du dos (`DataSet = None`) et porte les **8**
colonnes `tagline_<lang>` (en-tête mesuré par parseur JSON, jamais par regex sur les octets —
le `csv` vit dans une chaîne JSON échappée) :

```text
tagline_fr,tagline_en,tagline_ru,tagline_pt,tagline_es,tagline_ar,tagline_fa,tagline_zh
```

`TranslateCardSetInfo(source, front: false, …)` choisit `BackFieldConversions` : sans entrée
`tagline_fr`, `ApplyFieldConversions` ne remplace rien, le jeton `{{tagline_fr}}` reste en place
et le dos rend l'accroche française dans **les 7 langues non-fr**. C'est exactement la famille
de #1141 : Fallacies avait son entrée, Virtues l'a reçue par #1141 — **le groupe Rules était le
troisième membre oublié**, et le seul des neuf partageants sans conversion de dos.

## 3. Le correctif : une entrée, copiée à l'identique

Le groupe Rules reçoit la **même entrée** que le groupe Vertus (bloc copié verbatim —
`("tagline_fr", … → tagline_en/_ru/_pt/_es/_ar/_fa/_zh)`), avec un commentaire qui dit le
défaut, la famille (#1141) et la provenance de la copie. Le groupe couvre
`Rules` (Tarot imprimé, **sans dos** — la décision (i) ne change pas le deck), `Rules-Print&Play`
et `Rules-Print&Play-Full` : l'entrée est silencieuse pour le premier, qui n'a aucun dos à
convertir, et agit pour les deux P&P.

**Diff mesuré :** `git diff --numstat` = **9/0** pour la config (le bloc + son commentaire ;
**aucune ligne retirée**), 223/15 pour le test. Aucun gabarit, aucun CSV modifié — le
`Argumentum_Fallacies_Back_fr.json` de départ est inchangé (sha256 `c2dd47b76d89f404`, 7 362 o ;
état git relu à la fin de chaque passe de la batterie).

## 4. La garde généralisée : une propriété du dos, plus un nom de groupe

L'ancienne garde nommait le groupe Vertus. La nouvelle nomme **une propriété du dos partagé**,
donc elle attrapera le quatrième membre de la famille le jour où il apparaîtra :

1. **`Every_CardSet_Sharing_The_Fallacies_Back_Converts_The_Tagline_In_Every_Non_Fr_Language`**
   — pour chaque CardSet dont le dos est le gabarit partagé : son groupe **existe** (sinon
   `TranslateCardSet` saute toute la localisation — le mode silencieux de #1141), porte une
   entrée `tagline_fr`, couvre **les 7 langues** non-fr, et chaque colonne de destination
   **existe dans le CSV embarqué** (sinon le mustache lierait une colonne absente : le rendu
   serait vide, pas traduit — un défaut différent et tout aussi silencieux).
2. **`The_Shared_Back_Embeds_A_Tagline_Column_For_Every_Non_Fr_Language`** — la prémisse : le
   CSV embarqué porte bien les 8 colonnes. Sans elle, la garde du point 1 vérifierait des
   colonnes imaginaires.
3. **`The_Tagline_Conversion_Reaches_The_Shared_Back_Through_The_Production_Path`** (Theory ×7)
   — la preuve du **mécanisme** : le vrai `TranslateCardSetInfo` est appelé sur le vrai gabarit
   sur disque (les **deux** chemins pointent le fichier local : Debug et Release lisent le même
   octet, le témoin est indépendant du mode), pour chaque langue. Le mustache rendu doit porter
   `{{tagline_<lang>}}` et **ne plus porter** `{{tagline_fr}}`.
   **Le témoin rouge vit dans le même test** : une `CardSetLocalization` nue (aucune
   `BackFieldConversions`) garde `{{tagline_fr}}` — c'est l'état d'avant #134 du groupe Rules,
   asserté pour que le vert du point 3 ne soit pas vide. Un test qui appellerait le helper pur
   `ApplyFieldConversions` serait resté **vert** sur le code d'avant le correctif (le helper
   marchait déjà ; c'est le groupe qui était vide).

Les deux Facts historiques (CardSet orphelins, groupes fantômes) restent telles quelles.
La classe rend **11** cas (4 Facts + 7 theories).

## 5. Les mutations : sept, dont les deux du pool, toutes tuées au motif attendu

Le harnais (scratch `.tmp/p24-118/mutants.py`, hors de tout commit) mute **un** fichier suivi
par remplacement octet-exact, joue la classe (`dotnet test --filter
FullyQualifiedName~CardSetLocalizationCoverageTests`, TRX parsé pour les noms et messages),
restaure la référence et **vérifie son sha256** — restauration par copie de la sauvegarde,
jamais `git checkout --`. Référence **verte 11/11** d'abord, et le gabarit suivi doit être
revenu à son état commité à la fin de chaque passe (contrôle `git status --porcelain` intégré).

| Mutant | Mutation | Attendu | Vu |
|---|---|---|---|
| M1 **(pool)** | l'entrée Rules est retirée | 8 rouges : garde + 7 langues, contrevenant `Rules-Print&Play` | **idem** |
| M2 **(pool)** | l'entrée Virtues est retirée | 8 rouges : garde + 7 langues, contrevenant `Virtues` | **idem** |
| M3 | le `zh` de l'entrée Rules est retiré | 2 rouges : garde + théorie `zh` | **idem** |
| M4 | le `en` de l'entrée Rules pointe `tagline_es` | 1 rouge : théorie `en` (la garde reste verte : la colonne existe) | **idem** |
| M5 | l'entrée Fallacies est retirée | 8 rouges : garde + 7 langues, contrevenant `Fallacies` | **idem** |
| M6 | le gabarit : colonne `tagline_zh` → `tagline_zz` | 2 rouges : garde (colonne visée absente) + prémisse | **idem** |
| M7 | le gabarit : jeton `{{tagline_fr}}` → `{{tagline}}` | 7 rouges : les 7 théories, contrevenant `Fallacies` | **idem** |

Chaque attendu est **pré-écrit** dans le harnais (comptes, contrevenants, langues, lignes
d'échec) : un mutant tué par un autre motif est un écart, pas une victoire. La passe de
restauration a été vérifiée deux fois : empreinte sha256 de la config relue après batterie
(`833693561bd0328b`, octets du correctif), zéro occurrence `MUTANT` résiduelle.

**Deux défauts du harnais, mesurés et corrigés pendant la campagne** (rapportés comme tels) :
le marqueur du bloc Fallacies vivait *dans* le bloc — la recherche « premier bloc après le
marqueur » tombait sur celui des Rules (corrigé : le bloc **le plus proche**, dans les deux
sens) ; et le rapport JSON plantait sur un `set` non sérialisable, après les passes mais avant
le bilan — une batterie qui plante n'a pas rendu de verdict, la campagne a donc été **rejouée
entière** sur les octets finaux (le rapport est désormais écrit passe par passe, un plantage
tardif ne perd plus les mesures).

## 6. Ce qui n'est pas démontré ici

- **Aucun PDF n'a été rendu.** La preuve visuelle (le dos des deux Tarot P&P dans les 7 langues)
  appartient à **P23-96** (po-2023, re-rendu des 15 PDF + témoin au pixel hors lot), après la
  fusion de P24-118 **et** P23-95 — c'est le plan de coordination d'ai-01.
- **La batterie n'est pas versionnée dans `tools/`**, contrairement à P24-106/P24-108 : la
  rangée du pool exige deux mutations, pas une campagne réutilisable. Un contre-reviseur les
  rejoue à la main (retirer l'entrée Rules ⇒ rouge, retirer celle des Vertus ⇒ rouge) ou par le
  harnais ; le diff de chaque mutant est conservé dans `.tmp/p24-118/mutant-M*.diff`.
- La preuve du chemin de production couvre le **dos** des partageants ; les faces Rules
  (`Text`/`Text_<lang>`) avaient déjà leurs conversions et leurs gardes (`RulesLocalizationTests`)
  — non re-testées ici, aucune modification de ce côté.
- La colonne `ar`/`fa`/`zh` du CSV embarqué porte des traductions qui ne sont pas relues ici :
  le grain porte la **liaison** du jeton, pas le contenu des cellules (corpus hors périmètre
  sans décision mainteneur).

## 7. Mesures

| Mesure | Valeur | Nature | Comment la re-mesurer |
|---|---|---|---|
| classe `CardSetLocalizationCoverageTests` | **11/11** verte | mesuré | `dotnet test Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj -c Debug --filter "FullyQualifiedName~CardSetLocalizationCoverageTests"` |
| partageants du dos | **9** CardSets | mesuré | le Fact §4.1 (la garde le compte via `sharers.Should().NotBeEmpty`) |
| batterie de mutants | **7 mutants, 7 tués au motif attendu**, référence 11/11, octets restaurés, exit 0 | mesuré | `python -I .tmp/p24-118/mutants.py` (scratch, non committé) |
| diff du grain | config **9/0**, test **223/15** | mesuré | `git diff --numstat` |
| compilation | 0 avertissement, 0 erreur | mesuré | `dotnet build Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj -c Debug` |
| suite complète Debug | **4 924 réussis, 6 ignorés, 0 échec** (4 930), 2 m 54 s | mesuré | `dotnet test Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj -c Debug` |
| suite complète Release | **4 924 réussis, 6 ignorés, 0 échec** (4 930), 3 m 20 s | mesuré | idem `-c Release` |
| classe rejouée après le fast-forward sur `origin/master` (`5e40004a`) | **11/11** verte (572 ms) | mesuré | `dotnet test … -c Debug --filter "FullyQualifiedName~CardSetLocalizationCoverageTests"` |
| contrat d'index | `insert check` VERT · docs-index **10/10** · agent-docs **13/13** | mesuré | `python -I tools/458-p24-97-insert.py check docs/quality/README.md` · `python -I tools/test_docs-index-contract.py` · `python -I tools/test_agent-docs-contract.py` |
| fusion avec `origin/master` (`5e40004a`, #2574) | fast-forward, **0 conflit** | mesuré | `git merge-tree --write-tree HEAD origin/master` (avant fusion) |

## 8. Suites

Contre-revue **po-2023** sur le commit de tête (une poussée l'annule). Après la fusion de
P24-118 **et** P23-95 : **P23-96** (re-rendu des 15 PDF, témoin au pixel) puis le **tag
`v2.0.0`** (ai-01 : CMYK, zips, tag).
