# #2581 — P24-122 : colonne `guid` du CSV des scénarios, frappée une fois

Date : 2026-12-17 · Lane : `myia-po-2024:Argumentum` · Issue : #2581 (critère 2) · Suite : P24-121 (`Pk` des sophismes/vertus, PR #2627).

## Ce qui change

`Cards/Scenarii/Argumentum Scenarii - Cards.csv` gagne une **colonne `guid` en dernière
position** (71ᵉ colonne) : un UUID v4 frappé une fois, distinct par feuille (167 lignes), écrit dans
le CSV pour que la correspondance `path → guid` soit relue en revue et pas seulement en base (#136,
note de modèle § 3.1).

Pourquoi en dernier et non en tête (comme `PK`/`pk` des trois autres corpus) : `path` doit rester
la première colonne. Mesuré sur une première pose en tête : 4 tests rouges, parce que des
instruments de test lisent `csv.GetField(0)` comme clé du fichier (`PtFatosOrthographyTests`,
`PtBrazilianConstructionTests` ×3) — ils prenaient le GUID pour le `path`. En dernière position,
aucun index existant (0 à 69) ne bouge.

L'écriture est chirurgicale : suffixe `,guid` sur l'en-tête et `,<uuid>` sur chaque ligne, octets
d'origine conservés au reste (pas de BOM, fins de ligne CRLF, aucun ré-encodage). Les 167 GUID sont
tirés par `uuid.uuid4()` en ordre de fichier et consignés dans la table `path → guid` ; les quatre
témoins ci-dessous sont épinglés par le test. La PR ne touche au corpus que par cette colonne ;
le reste est la garde qui la fige (section « Garde »), le compte de colonnes de
`ScenariiIntellectualPropertyTests` (70 → 71) et un outil du dépôt qui lisait ce CSV à 70 colonnes
(section « Un outil du dépôt figé à 70 colonnes »).

## Mesures (reproductibles)

| Fait | Nature | Valeur | Commande |
|---|---|---:|---|
| Lignes avant / après | mesuré | 168 / 168 (en-tête + 167 feuilles), CRLF partout, pas de BOM | `git diff --numstat -- "Cards/Scenarii/Argumentum Scenarii - Cards.csv"` |
| Colonnes avant / après | mesuré | 70 / 71, `guid` en position 70 (dernière), `path` en position 0 | `python -I -X utf8 -c "…"` (lecture `csv.DictReader`) |
| Octets avant / après | mesuré | 557 930 → 564 114 (+6 184 = 5 + 167 × 37) | idem |
| GUID : lignes / distincts / vides / non canoniques | mesuré | 167 / 167 / 0 / 0 | test ci-dessous, lecture `HarvestCardIdsCsv` |
| Reste du fichier identique | mesuré | en retirant le suffixe `,guid`/`,<uuid>`, les 168 lignes sont octet pour octet l'original | script de pose (hors dépôt) |

Témoins `path → guid` (écrits dans le test depuis le fichier) :

| path | guid |
|---|---|
| `1.1.1` | `e4d93cfd-9c3c-4beb-89cd-dd20d19c8d45` |
| `1.1.2` | `8f1fee5f-edd7-482c-b2c3-62b80eb71adf` |
| `4.1.1` | `e6c5a4b1-8f47-4053-bf81-5268ef8128c4` |
| `7.3.5` | `2f3fa8a4-29a4-4966-86e5-9521a699c556` |

## Garde

`Dnn2sxcScenariiExportContractTests.The_Csv_Carries_A_Unique_Stable_Guid_Column` : `guid` est la
dernière colonne et `path` la première ; une ligne par feuille (`Scenario.Load` = 167) ; 167
`path` distincts ; 167 guid distincts, aucun vide ; chaque valeur un GUID canonique minuscule
(format `D`), en version 4, dans la variante RFC 4122, non nul ; quatre témoins `path → guid`
épinglés (tableau ci-dessus) ; et l'empreinte de la table entière (ci-dessous).

`ScenariiIntellectualPropertyTests.ExpectedColumnCount` passe de 70 à 71, télescopant la nouvelle
colonne ; les 4 tests rouges de la première pose sont verts.

### La table entière est figée (révision du 17/12, revue `6397584833`)

Quatre témoins épinglés gardent quatre lignes : échanger ou re-tirer l'un des 163 autres guid
laissait la garde verte (mesuré ci-dessous). « Frappée une fois » porte sur la table entière, pas
sur un échantillon. La garde calcule donc l'**empreinte SHA-256 des 167 lignes `path;guid`** —
triées dans l'ordre des octets, jointes par un saut de ligne, sans saut final — et la compare à
une constante écrite dans le test :

```text
cdccc7ec2c3c5f77dedb4213ea8cc7e77cb5dd10bbd7f55a12724298314316f9
```

Mesurée par des instruments distincts sur le blob committé : le script du relecteur, la recette
ci-dessous et le test C# lui-même (vert) ; les 167 lignes sont en ASCII, donc l'ordre des octets
et l'ordre ordinal du test C# sont le même ordre. Tout échange, re-tirage ou réécriture de la
table la fait changer, quel que soit l'écrivain. Un changement délibéré se paie d'une constante à
recalculer — la valeur lue est dans le message d'échec — et se dit dans la PR. La recette
(Python ≥ 3.10, stdlib seule) :

```python
import csv, hashlib
with open("Cards/Scenarii/Argumentum Scenarii - Cards.csv", newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
lines = sorted((r["path"] + ";" + r["guid"] for r in rows), key=str.encode)
print(hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest())
```

**Changement délibéré du 01/01/2027** (P24-209, `Q-MUFFIN` — [fiche du grain](2581-q-muffin-deplacement-carte-2027-01-01.md),
branche `fix/2581-p24-209-carte-muffin`) : la carte « Le muffin au cannabis » a changé de chemin (`7.2.1` → `7.1.8`) et de
coordonnées ; son guid n'a pas bougé. Un couple `path;guid` change, l'empreinte change, et la
constante du test est désormais :

```text
26ac5bac8d5130193b17094fcf314988bb19f2540ae77a009cacfa6067bc3ac2
```

La valeur `cdccc7ec…` ci-dessus est celle du 17/12 : elle décrit la table **d'avant** ce
déplacement. Delta recompté hors du test, sur les deux blobs : 1 `path` disparu (`7.2.1`),
1 apparu (`7.1.8`), **0 guid modifié sur un `path` commun** — et le guid `37f56ea7-…` qui
portait `7.2.1` porte `7.1.8`.

La forme est gardée aussi. « UUID v4 » était vrai du fichier, pas de la garde :
`Guid.TryParseExact(…, "D")` accepte toute version, toute variante et le GUID nul. Mesuré sur le
blob : 167 GUID sur 167 en version 4 ; variantes `8` (47), `b` (47), `9` (39), `a` (34) ; aucun
nul.

Ce que la garde voit, mesuré le 17/12 (scripts hors dépôt ; CSV restauré depuis une copie à
chaque mutant, empreinte du fichier identique avant et après) :

| Témoin | Mesuré |
| --- | --- |
| 7 mutants du vrai fichier, de même longueur en octets | 7 vus, exit 1 chacun |
| garde d'avant (tête `aacbbb55`) sur les mêmes 7 | verte 6 fois, rouge 1 fois (guid dupliqué) |
| garde neutralisée (empreinte, version, variante et GUID nul débranchés) | la théorie tombe rouge 6 fois sur 6 ; le test qui lit le fichier reste vert |
| suite ciblée Debug, Dnn2sxc Scenarii + Common | 46 réussis sur 46 |

Détail des 7 mutants. Échange de deux guid non témoins (`1.3.1` ↔ `3.1.9`), re-tirage d'un guid
non témoin, re-tirage des 163 guid non témoins : l'empreinte, elle seule. Nibble de version →
`empreinte` + `version 4` ; nibble de variante → `empreinte` + `variante` ; GUID nul →
`empreinte` + `version 4` + `variante` + `GUID nul` ; guid dupliqué → `empreinte` +
`distincts seulement`.

La théorie `The_Guid_Guard_Sees_Every_Row_Not_Only_Its_Witnesses` (6 cas) travaille sur des copies
en mémoire de la vraie table, mutées hors des quatre témoins, et exige à chaque fois la famille
attendue ; elle ne dépend d'aucun fichier écrit.

Suite complète `dotnet test` Debug après la révision : **4 988 réussis, 0 échec, 6 ignorés**
(exit 0 ; 4 982 avant, plus les 6 cas de la théorie). `dotnet build "Argumentum Converters.sln"
-c Release` : 0 avertissement, 0 erreur.

## Deux noms pour une clé : `guid` dans le CSV, `ScenarioGuid` dans l'export

La colonne s'appelle `guid` ; la clé de l'export et du modèle s'appelle `ScenarioGuid` (critère 1
de #2581, décision de coordination du 13/12 : « jamais `path` »). Le grain suivant (câblage
`ScenarioGuid` de l'export) **lit la colonne `guid` et écrit l'élément `ScenarioGuid`** : il ne
renomme pas la colonne et ne frappe rien. Les trois autres corpus n'ont qu'un nom (`PK`, `pk`)
parce que leur clé d'export porte le même nom que leur colonne ; ici le nom d'export a été décidé
avant que la colonne existe.

L'outil « proposition → PR » (`tools/2457-p24-78-proposition-pr.py`) cherche encore une colonne
`ScenarioGuid` pour ce jeu (l. 98), et sa note l. 54 dit que le corpus ne la porte pas : il
refusera donc le jeu Scenarii aussi longtemps que sa clé ne sera pas rebaptisée en `guid` — c'est
un grain à part (l'outil a sa suite et ses mutants), pas un changement de cette PR.

**Levée le 22/12** (P24-139, [fiche 2457](2457-p24-78-proposition-pr-2026-12-08.md) § 14) :
l'outil se cle désormais sur `guid` (`DATASETS["Scenarii"]`, et `guid` → « cle de jointure »
dans `STRUCTURAL`). Mesuré sur l'en-tête réel : `== Scenarii (cle : guid)`,
`en-tete : 71 colonnes | ecrivables 48 | refusees avec leur raison 23 | sans raison 0`
(1 sans raison avant : `guid`). Le rejeu du corpus réel nomme 0 jeu non rejouable.

## Second écrivain du même fichier : la synchro feuille → CSV

Mesuré dans le code le 17/12 (le code est la vérité : `SkipConfigFile = true`) :

- l'entrée « Scenarii Cards » existe (`GSheetSyncRootConfig.cs`, l. 20–27), vise ce CSV, clé `path` ;
- elle ne tourne que derrière le drapeau `ConverterMode.GSheetSync` (`AssetConverterConfig.cs`, l. 796) ;
- chaque entrée est **désactivée par défaut** (`GSheetSyncConfig.Enabled = false`, l. 14), en
  **essai à blanc** (`DryRun = true`, l. 36 : « No local files modified ») et **avec confirmation**
  (`RequireConfirmation = true`, l. 38) ; aucun code de production ne retourne ces trois
  interrupteurs (`git grep` : seuls des tests le font).

Aucun appel d'API n'a été fait : **la feuille n'a pas été lue**. Si la synchro était rouverte en
téléchargement, deux cas : la feuille ne porte pas `guid` — la colonne disparaît, et le rouge tombe
au `dotnet test` suivant (`ExpectedColumnCount` = 71, la garde) ; la feuille la porte et diverge —
l'empreinte de la table entière le voit (section « Garde »). Tant que la colonne n'est pas reportée
sur la feuille avec les mêmes valeurs, rouvrir cette entrée réécrit le CSV sans sa clé.

## Un outil du dépôt figé à 70 colonnes

`tools/1226-scenarii-ccby-fill.py` (remplissage unique des 74 cellules `CCby` vides, août 2026)
assertait 70 colonnes sur ce même CSV (l. 89 et 97) : sur l'arbre de la PR il s'arrêtait en
« expected 70 header cols, got 71 ». Mesuré en essai à blanc (l'outil n'écrit que avec `--write`),
avant la correction : arbre de la PR → arrêt sur le nombre de colonnes ; fichier de `master` →
arrêt sur le recensement (« fill census drift: fills=0, already=167 ») ; fichier d'avant le
remplissage (`e59ddf26`, 74 cellules vides) → sortie 0. C'est un instrument consommé, qui refusait
déjà une seconde course : la 71ᵉ colonne ne faisait que déplacer l'arrêt et remplacer le vrai motif
par un autre. Correction (4 lignes ajoutées, 2 modifiées) : le nombre de colonnes se lit dans
l'en-tête. Après : arbre
de la PR et fichier de `master` → même arrêt sur le recensement ; fichier d'avant remplissage →
sortie 0, les trois lignes de sortie identiques à celles d'avant la correction.

## Non vérifié

- Aucun import 2sxc exécuté (critère 5 de #2581).
- Le câblage `ScenarioGuid` de l'export était hors de ce grain : `Dnn2sxcConfig.Scenarii`
  garde `KeyFieldName` vide ; `Scenario.Load` ignore la colonne supplémentaire (mesuré : tests
  Scenarii et communs verts). La clé `ScenarioGuid` de l'export suit dans le grain dédié.
- La feuille Google Sheet des scénarios n'a pas été lue (aucun appel d'API) : on ne sait pas si
  elle porte `guid` — voir « Second écrivain ».
- **Levée le 19/12** ([fiche du report](2581-report-guid-feuille-google-2026-12-19.md)) :
  l'onglet `Cards` porte désormais `guid`, avec la même table `path;guid` ; et un téléchargement
  rouvert s'arrête aujourd'hui sur la structure des colonnes, l'onglet n'ayant pas les 32 colonnes
  de `es`, `ar`, `fa` et `zh`.
