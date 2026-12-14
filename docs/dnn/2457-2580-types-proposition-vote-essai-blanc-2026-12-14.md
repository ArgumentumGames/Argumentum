# #2580 — les deux types 2sxc « proposition » et « vote » : dessin, essai à blanc, retour arrière

**Issue :** #2580 · **Ordre :** corps de #458, ligne 46, item 6 · **Lane :** myia-po-2023 · **Date :** 2026-12-14
**Instrument :** [`tools/2580-types-proposition-vote.py`](../../tools/2580-types-proposition-vote.py) — sha256 `f560dc4c2964c993e5191dfb2ba3480ab2af7987df3d5697a0b9dc6cf72882a3`
**Suite :** [`tools/test_2580-types-proposition-vote.py`](../../tools/test_2580-types-proposition-vote.py) — sha256 `88462c52c70d2436eb5e52743b50d34f0ac34d36c10f463ee74ea3fb2cd05176`
**Lecteur :** [`tools/2457-p23-69-app60-schema.py`](../../tools/2457-p23-69-app60-schema.py) — sha256 `41311f530cfdae95075234e7eef2e48ed0968b32cdfcadaaf8bfa534b1062b0b`

Les trois empreintes sont celles du **contenu git** (blob, fins de ligne LF), reproductibles par `git cat-file -p <rev>:<chemin> | sha256sum`. Un fichier extrait en CRLF (`core.autocrlf=true` sur Windows) hache autrement : l'outil, lui, hache le fichier **sur disque** (`empreintes()`), donc les valeurs qu'il inscrit dans ses documents sont celles de l'arbre d'exécution, pas celles du dépôt.

## 1. Objet

Créer **deux types 2sxc vides** dans l'application 60 : `ChangeProposal` (une proposition de modification d'une cellule de registre) et `Vote` (un vote sur une proposition). Aucune entité, aucun formulaire, aucune page, aucun vote : l'issue #2580 le dit hors périmètre.

Ce document porte le **dessin** (17 lignes), les **mesures de l'essai à blanc en préproduction** du 2026-12-14, le **retour arrière écrit** et ce que l'essai **ne prouve pas**. Il ne pose rien : la pose est réservée à la lane qui détient la base servie, sur feu vert nommé d'ai-01, après export.

## 2. Ce qu'un type 2sxc est en base — mesuré

Un type = **1 ligne `TsDynDataContentType`** ; un champ = **1 ligne `TsDynDataAttribute`**. L'application 60 porte, au 2026-12-14, **13 types vivants et 73 champs** (dont `Fallacy` : 14 champs, 1 013 entités ; `Scenario` : 9 champs, 0 entité). Le méta-type `ContentType` a **2 entités dans toute la base, 0 dans l'app 60** : aucun type de l'application n'est une entité.

⇒ la pose des deux types est **un lot de 17 lignes en une seule transaction** : 1 ligne de transaction, 2 types, 14 champs. Compteurs attendus, à la ligne : `[371, 1893, 866]` → `[373, 1907, 867]`.

Le type `Vote` porte un champ **`Entity`** (`Proposal`) : dans ces tables, une relation est un champ, pas une table — elle n'a de lignes dans `TsDynDataRelationship` qu'une fois des valeurs posées. Ici : zéro.

## 3. Forme à créer

Conventions retenues, alignées sur l'existant : noms internes (`StaticName`) **lisibles** plutôt que des GUID comme les types de 2021 ; **exactement un champ titre** par type, comme tous les types existants qui ont des champs.

`ChangeProposal` — nom affiché « Change Proposal » (10 champs) :

| Ordre | StaticName | Type | Titre |
|---|---|---|---|
| 0 | `Dataset` | String | |
| 1 | `Pk` | String | |
| 2 | `Column` | String | |
| 3 | `CurrentValue` | String | |
| 4 | `ProposedValue` | String | **oui** |
| 5 | `Reason` | String | |
| 6 | `State` | String | |
| 7 | `PrUrl` | Hyperlink | |
| 8 | `Author` | String | |
| 9 | `CreatedAt` | DateTime | |

`Vote` — nom affiché « Vote » (4 champs) :

| Ordre | StaticName | Type | Titre |
|---|---|---|---|
| 0 | `Proposal` | Entity | |
| 1 | `Voter` | String | **oui** |
| 2 | `Value` | Number | |
| 3 | `CreatedAt` | DateTime | |

Le plan ne fixe **aucun identifiant numérique** : les ids sont ceux que le serveur attribue, et le retour arrière résout tout par `AppId` + `StaticName`. Le lot de pose ne porte **aucune valeur littérale** : tout est paramètre.

## 4. Mesures du 2026-12-14 — préproduction de ce siège

Commande type (le `web.config` est un argument, jamais une constante) :

```
python -I tools/2580-types-proposition-vote.py <mode> --config <web.config de la base visée> --dir <sortie>
```

| Étape | Résultat mesuré |
|---|---|
| Auto-test hors ligne (`selftest`) | **111/111** contrôles |
| Suite (26 cas, hors ligne) | **26/26** — 3,7 s sous Linux (WSL, Python 3.12.3), ~8 s sous Windows |
| Batterie de mutants (`--mutants`) | **43 joués, 43 tués**, **61** lignes de cas rouge — même compte sous Windows (54 s) et sous Linux (18 s) |
| Inventaire lecture seule | compteurs `{"entities": 11550, "n_values": 16257, "n_dimensions": 6987, "n_relationships": 2403, "n_history": 12260, "n_transactions": 866, "n_types": 371, "n_attributes": 1893}` · graines `394 / 2144 / 896` · **13** types vivants · **0** type du plan présent · 8 types de champ déclarés · **0** déclencheur sur les tables écrites · **27 colonnes sur 27** présentes · garde avant pose : **PASSE** |
| Répétition nº 1 | **interrompue** : alias `AS Transaction`, mot réservé du T-SQL, refusé par le serveur à la compilation ; transaction annulée, compteurs identiques, graines `390/2116/894` → `392/2130/895` |
| Répétition nº 2 | **VERTE** : ids `896 / 393 / 394`, 14 champs, 13 → 15 types, documents identiques après retour arrière, compteurs identiques |
| **Répétition nº 3 (outil committé)** | **VERTE** — marque `p2580-repetition-20261214T034019Z` : transaction `897`, types `395` et `396`, **14** champs (14 identités distinctes) ; retour arrière dans la même transaction : 14 champs, 1 transaction ; **13 → 15** types ; `Change Proposal` 10 champs, `Vote` 4 champs ; document après retour arrière **identique** à l'avant ; document hors transaction **identique** à l'avant ; compteurs **identiques** ; graines `394/2144/896` → `396/2158/897` ; les deux lots compilés par le serveur (`SET NOEXEC ON`) avant le premier `INSERT` |
| Comparateur, pose (`avant` vs `apres-pose`) | **VERT** — `[0, 0]` côté lecteur ; 13 → 15 types ; seuls les deux types sont nouveaux ; diff brut : **43 lignes**, soit **1 ligne changée** (l'en-tête 13 → 15) et **18 lignes ajoutées** (les deux blocs, en-tête et champs) |
| Comparateur, retour arrière (`avant` vs `apres-retour`) | **ROUGE**, et c'est le contrôle inverse de l'instrument : `NOUVEAUX TYPES : [], attendu ['ChangeProposal', 'Vote']` — le même comparateur qui dit vert sur la pose refuse de dire vert sur un document où les types ont disparu |
| Retour arrière à blanc | types du plan présents : `[]` ; ce qui en dépend : `{"entities": 0, "n_values": 0, "n_relationships": 0}` ; lot **compilé** sur le serveur, rien exécuté |
| Empreintes des documents | cinq documents d'avant (inventaire, avant, après-retour, hors-transaction) **identiques** : `a17f940f86e4f0bd2ce4a92baf26e4399ad7048b00f2ba5b29de86a1dc72cbc5` ; après pose : `938cafd25a221af19f327c4fba39207edbaf3952c00a6fbc95ceb4fc92129d27` |

Coût en graines d'identité des **trois** répétitions (la nº 1 interrompue comprise) : `390/2116/894` → `396/2158/897`, soit **6 ids de type, 42 d'attribut, 3 de transaction**. C'est cosmétique — aucune ligne ne persiste — mais c'est un effet réel et il est dit ici.

## 5. Gardes de l'instrument

- **Lecture seule par construction** : `inventaire`, `plan` et `comparer` n'émettent que des `SELECT` ; tout mot d'écriture est refusé **avant** la base (liste fermée de 144 mots, dont `TRANSACTION` — le témoin que l'instrument peut voir un 1) ; la connexion ouvre une transaction `READ UNCOMMITTED` toujours annulée.
- **Un seul lot, une seule transaction** pour la pose comme pour le retour arrière.
- **Compilation préalable** : les deux lots sont compilés par le serveur (`SET NOEXEC ON`) avant le premier `INSERT` — c'est la leçon de la répétition nº 1.
- **Aucune valeur dans le SQL** : tout passe par des paramètres ; la garde refuse un lot où une valeur de paramètre apparaît dans le texte SQL, et l'auto-test le prouve avec une valeur piégée.
- **Six `THROW`** dans le lot de pose : compte de chaque `INSERT`, présence et ambiguïté des noms.
- **Feu vert nommé** : `pose` refuse **avant de chercher une base** sans `--feu-vert` (cas de la suite : `web.config` factice, port fermé) ; avec `--feu-vert` mais sans `--appliquer`, il imprime « rien fait » et ne contacte rien — la suite le prouve par le témoin inverse (le même cas avec `--appliquer` atteint bien une base et échoue).
- **Retour arrière** : ids résolus par `AppId` + `StaticName`, gardes d'ambiguïté, refus sur toute entité, valeur, relation ou historique. Les gardes d'usage sont des mises à jour conditionnelles à `@@ROWCOUNT` exact, parce que `TsDynDataValue.AttributeId` et `TsDynDataRelationship.AttributeId` sont des clés étrangères **`ON DELETE CASCADE`** : un `DELETE` d'attribut emporterait silencieusement ses valeurs.
- **Plancher d'alias** : aucun `AS <mot>` du lot ne peut heurter la liste fermée du lecteur (contrôle hors ligne dans la suite).

## 6. Retour arrière écrit

Le lot supprime les **14 champs**, puis les **2 types**, puis la ligne de transaction **si plus rien ne la référence** ; il refuse sur toute entité, valeur, relation ou historique. Il est écrit avant la pose et il est exercé : la répétition nº 3 le joue dans la même transaction et la base revient au document près.

```
python -I tools/2580-types-proposition-vote.py retour-arriere --config <web.config de la base visée> --dir <sortie>
python -I tools/2580-types-proposition-vote.py retour-arriere --config <web.config de la base visée> --dir <sortie> --appliquer
```

Sans `--appliquer` : présence, usage et compilation seulement — c'est ce qui a été mesuré ici. Sur la base servie, les identifiants sont **lus** dans la base, jamais recopiés.

## 7. Ce que l'essai ne prouve pas

- **Le gestionnaire 2sxc et son cache** : que l'interface 2sxc voie les deux types sans purge de cache n'est **pas mesuré** — l'essai est en SQL, et le lecteur lit le SQL. C'est la première chose à vérifier après la pose.
- **La base servie** : schéma et compteurs de la préproduction seulement ; l'outil résout tout par nom mais n'a pas tourné contre elle.
- **La restriction « un vote vise une proposition »** : le schéma ne l'exprime pas. Le champ `Proposal` est de type `Entity` ; aucune contrainte de type cible n'est écrite dans les lignes posées. La restriction restera une convention d'usage (formulaire, API), à porter là où elle sera appliquée.
- **Le comportement de l'interface** : aucun formulaire, aucune page, aucun vote rendu.
- **L'interaction avec #2581 / P23-98** : si un type `Virtue` est posé dans la même application avant ces deux-là, les ids et les compteurs bougeront. Rien n'est épinglé — le plan et le retour arrière suivent les noms — mais les chiffres de §4 sont datés.
- **Une sauvegarde de la base** : l'instrument ne la produit pas ; son export est le document du lecteur et les jeux JSONL écrits dans `--dir` (types, attributs, colonnes, traductions, dimensions, relations).

## 8. Reste à faire

1. **ai-01** : feu vert nommé (fenêtre 00:00–05:00Z) et fusion de la PR qui porte cet instrument.
2. **web2** (détentrice de la base servie) : rejouer `inventaire` (lecture seule) puis `repetition` sur la base servie avec son `web.config` — `repetition` **écrit puis annule** dans une seule transaction : aucune ligne ne persiste, mais elle consomme des graines d'identité (mesuré en préproduction : 6 ids de type, 42 d'attribut, 3 de transaction pour trois répétitions, §4) —, puis poser avec `--feu-vert` et `--appliquer`, **après export** (`inventaire --dir`).
3. **Après la pose** : rejouer le lecteur P23-69 (15 types vivants, les deux nouveaux avec leurs champs, 0 entité chacun), publier les deux documents sur #2457 avec l'empreinte de l'outil ; exercer le retour arrière de §6 seulement si un défaut apparaît.
4. **Lecteur P23-69** : sa marque « relation, aucune valeur » est **structurelle** sur cette base — sa requête de relations lit les valeurs de type `Entity` de `TsDynDataValue` (0 ligne) et non la table `TsDynDataRelationship` (2 403 lignes). Constat rapporté, lecteur non modifié ici : `Vote.Proposal` continuera d'afficher cette marque après la pose, et ce ne sera pas un défaut des types.