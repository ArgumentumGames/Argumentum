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
témoins ci-dessous sont épinglés par le test ; la PR ne contient que la colonne (plus la mise à
jour du compte de colonnes de `ScenariiIntellectualPropertyTests`, 70 → 71).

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
dernière colonne et `path` la première ; une ligne par feuille (`Scenario.Load` = 167) ; chaque
valeur est un GUID canonique minuscule (format `D`) ; 167 distincts, aucun vide ; les 167 `path`
distincts ; quatre témoins `path → guid` épinglés. Contrôle mutant mesuré : un GUID dupliqué rend
la garde rouge (« to be 167 … but found 166 »), restaurée elle repasse verte.

`ScenariiIntellectualPropertyTests.ExpectedColumnCount` passe de 70 à 71, télescopant la nouvelle
colonne ; les 4 tests rouges de la première pose sont verts.

Suite complète `dotnet test` Debug : **4 982 réussis, 0 échec, 6 ignorés** (exit 0), mesuré le 17/12.

## Non vérifié

- Aucun import 2sxc exécuté (critère 5 de #2581).
- Le câblage `ScenarioGuid` de l'export était hors de ce grain : `Dnn2sxcConfig.Scenarii`
  garde `KeyFieldName` vide ; `Scenario.Load` ignore la colonne supplémentaire (mesuré : tests
  Scenarii et communs verts). La clé `ScenarioGuid` de l'export suit dans le grain dédié.
- La relecture de la table complète `path → guid` : elle est dans le CSV committé, pas recopiée ici.
