# #2580 — les deux types 2sxc « proposition » et « vote » : dessin, essai à blanc, retour arrière

**Issue :** #2580 · **Ordre :** corps de #458, ligne 46, item 6 · **Lane :** myia-po-2023 · **Date :** 2026-12-14
**Instrument :** [`tools/2580-types-proposition-vote.py`](../../tools/2580-types-proposition-vote.py) — sha256 `abaec174e64ed7806fcc7fd5fd7fc571bcd0fcdc640b6f457e7b2f7beca561fe` (version P23-99, §9 ; la version de l'essai à blanc, commit `cffc320d`, hache `f560dc4c2964c993e5191dfb2ba3480ab2af7987df3d5697a0b9dc6cf72882a3`)
**Suite :** [`tools/test_2580-types-proposition-vote.py`](../../tools/test_2580-types-proposition-vote.py) — sha256 `6200614548dfb4d1b287632cc2e4cd23618fe7d78ab6150ef92e81523b42b3c0` (version P23-99 ; l'essai à blanc : `88462c52c70d2436eb5e52743b50d34f0ac34d36c10f463ee74ea3fb2cd05176`)
**Lecteur :** [`tools/2457-p23-69-app60-schema.py`](../../tools/2457-p23-69-app60-schema.py) — sha256 `41311f530cfdae95075234e7eef2e48ed0968b32cdfcadaaf8bfa534b1062b0b`

Les empreintes sont celles du **contenu git** (blob, fins de ligne LF), reproductibles par `git cat-file -p <rev>:<chemin> | sha256sum`. Un fichier extrait en CRLF (`core.autocrlf=true` sur Windows) hache autrement : l'outil, lui, hache le fichier **sur disque** (`empreintes()`), donc les valeurs qu'il inscrit dans ses documents sont celles de l'arbre d'exécution, pas celles du dépôt. **Les mesures de §4 sont celles de l'essai à blanc (version `cffc320d`), elles ne sont pas réécrites ; celles de la version P23-99 sont en §9.**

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
- **Aucune valeur dans le SQL** : tout passe par des paramètres ; la garde refuse un lot où une valeur de paramètre apparaît dans le texte SQL — **à toute longueur** (P23-99 : plus de seuil ; une valeur de 1, 2 ou 3 caractères est vue comme une longue) — et refuse un paramètre **sans valeur** ; l'auto-test le prouve par une valeur piégée de chaque longueur, chacune avec son jumeau sain.
- **Six `THROW`** dans le lot de pose : compte de chaque `INSERT`, présence et ambiguïté des noms.
- **Feu vert nommé** : `pose` **et le retour arrière appliqué** (`--appliquer`) refusent **avant de chercher une base** sans `--feu-vert` (cas de la suite : `web.config` factice, port fermé) ; avec `--feu-vert` mais sans `--appliquer`, la pose imprime « rien fait » et ne contacte rien — la suite le prouve par le témoin inverse (le même cas avec `--appliquer` atteint bien une base et échoue). Le retour arrière **à blanc** n'exige pas de feu vert : il ne supprime rien.
- **Retour arrière** : ids résolus par `AppId` + `StaticName`, gardes d'ambiguïté, refus sur toute entité, valeur, relation ou historique. Les gardes d'usage sont des mises à jour conditionnelles à `@@ROWCOUNT` exact, parce que `TsDynDataValue.AttributeId` et `TsDynDataRelationship.AttributeId` sont des clés étrangères **`ON DELETE CASCADE`** : un `DELETE` d'attribut emporterait silencieusement ses valeurs.
- **Provenance** (P23-99) : le lot ne supprime qu'**une pose de cet outil**. La ligne de transaction dont les deux types proviennent doit porter la marque `p2580-`, passée par paramètre et comparée en préfixe exact (`LEFT([User], LEN(@pre)) = @pre`, et non `LIKE`, dont le `_` est un joker) ; sinon `THROW 50026`, avant toute écriture. Une ligne de transaction disparue, ou sans marque, refuse de la même façon.
- **Marque d'une pose** (P23-99) : en miroir, l'outil refuse **avant la base** une pose ou une répétition dont `--marque` ne commence pas par `p2580-` (la marque par défaut en découle) : elle n'aurait pas de retour arrière. La marque se compare **avec sensitivité à la casse** côté outil, indépendamment du classement de la base ; en base, la comparaison suit le classement de la colonne (insensible à la casse par défaut sous SQL Server) — non mesuré sur la base servie.
- **Plancher d'alias** : aucun `AS <mot>` du lot ne peut heurter la liste fermée du lecteur (contrôle hors ligne dans la suite).

## 6. Retour arrière écrit

Le lot supprime les **14 champs**, puis les **2 types**, puis la ligne de transaction **si plus rien ne la référence** ; il refuse sur toute entité, valeur, relation ou historique. Il est écrit avant la pose et il est exercé : la répétition nº 3 le joue dans la même transaction et la base revient au document près.

```
python -I tools/2580-types-proposition-vote.py retour-arriere --config <web.config de la base visée> --dir <sortie>
python -I tools/2580-types-proposition-vote.py retour-arriere --config <web.config de la base visée> --dir <sortie> --feu-vert <source> --appliquer
```

Sans `--appliquer` : présence, usage et compilation seulement — c'est ce qui a été mesuré ici. **Avec `--appliquer`, le feu vert nommé est exigé comme pour la pose (P23-99)** : c'est le geste qui supprime. Sur la base servie, les identifiants sont **lus** dans la base, jamais recopiés.

## 7. Ce que l'essai ne prouve pas

- **Le gestionnaire 2sxc et son cache** : que l'interface 2sxc voie les deux types sans purge de cache n'est **pas mesuré** — l'essai est en SQL, et le lecteur lit le SQL. C'est la première chose à vérifier après la pose.
- **La base servie** : schéma et compteurs de la préproduction seulement ; l'outil résout tout par nom mais n'a pas tourné contre elle.
- **La restriction « un vote vise une proposition »** : le schéma ne l'exprime pas. Le champ `Proposal` est de type `Entity` ; aucune contrainte de type cible n'est écrite dans les lignes posées. La restriction restera une convention d'usage (formulaire, API), à porter là où elle sera appliquée.
- **Le comportement de l'interface** : aucun formulaire, aucune page, aucun vote rendu.
- **L'interaction avec #2581 / P23-98** : si un type `Virtue` est posé dans la même application avant ces deux-là, les ids et les compteurs bougeront. Rien n'est épinglé — le plan et le retour arrière suivent les noms — mais les chiffres de §4 sont datés.
- **Une sauvegarde de la base** : l'instrument ne la produit pas ; son export est le document du lecteur et les jeux JSONL écrits dans `--dir` (types, attributs, colonnes, traductions, dimensions, relations).

## 8. Reste à faire

1. **ai-01** : feu vert nommé (fenêtre 00:00–05:00Z) et fusion de la PR qui porte cet instrument.
2. **web2** (détentrice de la base servie) : rejouer `inventaire` (lecture seule) puis `repetition` sur la base servie avec son `web.config` — `repetition` **écrit puis annule** dans une seule transaction : aucune ligne ne persiste, mais elle consomme des graines d'identité (mesuré en préproduction : 6 ids de type, 42 d'attribut, 3 de transaction pour trois répétitions, §4) —, puis poser avec `--feu-vert` et `--appliquer`, **après export** (`inventaire --dir`). **`repetition` sur la base servie relève du même feu vert nommé et de la même fenêtre que la pose** (clause de web2, revue de #2603) : l'outil ne l'exige pas, c'est une consigne ; et `pose` rejoue de toute façon une répétition avant d'écrire.
3. **Après la pose** : rejouer le lecteur P23-69 (15 types vivants, les deux nouveaux avec leurs champs, 0 entité chacun), publier les deux documents sur #2457 avec l'empreinte de l'outil ; exercer le retour arrière de §6 seulement si un défaut apparaît.
4. **Lecteur P23-69** : sa marque « relation, aucune valeur » est **structurelle** sur cette base — sa requête de relations lit les valeurs de type `Entity` de `TsDynDataValue` (0 ligne) et non la table `TsDynDataRelationship` (2 403 lignes). Constat rapporté, lecteur non modifié ici : `Vote.Proposal` continuera d'afficher cette marque après la pose, et ce ne sera pas un défaut des types.

## 9. P23-99 (2026-12-14) — les trois réserves de la revue de #2603, levées

La revue NanoClaw de la PR #2603 (08:03Z) a posé trois réserves P3 ; web2 les a qualifiées de « durcissements pour un grain de suite », et la coordination du 14/12 a décidé que **la pose de #2580 attend ce grain**. Chaque garde ajoutée a **une** mutation, et chaque mutation meurt sous un contrôle **nommé**.

| Réserve | Garde | Mutation(s) → contrôle nommé qui rougit |
|---|---|---|
| 1 — `retour-arriere --appliquer` s'exécutait sans feu vert nommé | la garde `garde_feu_vert` est l'instruction qui suit le bloc « à blanc » de `retour_arriere_mode`, avant le commit ; l'aide et la commande conseillée après une pose rouge portent `--feu-vert` | `m45` → `test_le_retour_arriere_exige_le_feu_vert_avant_de_commite`, `test_le_retour_arriere_applique_exige_un_feu_vert_nomme` et « retour applique : sans feu vert nomme (vide), refuse avant de chercher une base » · `m51` → « retour : la commande conseillee apres un ecart de pose porte le feu vert et --appliquer » |
| 2 — la garde d'interpolation ne voyait que les valeurs de 4 caractères ou plus | plus de seuil (recherche de sous-chaîne brute) ; un paramètre sans valeur est refusé ; le refus nomme le paramètre | `m44` → « interpolation : une valeur de 1 caractere(s) ecrite dans le texte est refusee » · `m50` → « etapes : un parametre sans valeur est refuse » |
| 2 — le lot ne vérifiait pas que la transaction vient de cet outil | `THROW 50026` : la transaction dont les deux types proviennent doit porter la marque `p2580-` (paramètre `@pre`, préfixe exact) | `m46` (garde contournée), `m47` (comparaison aveugle), `m49` (autre préfixe) → « retour : refuse une pose dont la transaction ne porte pas la marque de l outil, avant toute ecriture » et `test_le_lot_de_retour_arriere_ne_supprime_qu_une_pose_de_l_outil` |
| 2 — miroir : une pose `--marque` libre aurait été sans retour arrière | `garde_marque` dans `main`, avant la base | `m48` → `test_une_marque_etrangere_est_refusee_avant_la_base` |
| 3 — les comptes étaient écrits dans la fiche, dans le workflow et dans la suite | la suite publie ses comptes (`--contrat`) ; le workflow les lit et ne garde que des **planchers** | `test_le_contrat_rend_les_comptes_de_la_suite` |

### 9.1 Hors ligne — mesuré le 2026-12-14

| Mesure | Valeur | Commande |
|---|---|---|
| Auto-test | **125/125** contrôles | `python -I tools/2580-types-proposition-vote.py --selftest` |
| Suite | **32/32** cas — 23,0 s puis 21,9 s sous Windows (deux passes), 6,4 s sous Linux (WSL) | `python -I tools/test_2580-types-proposition-vote.py` |
| Contrat publié par la suite | `{"cas": 32, "mutants": 51, "plancher_auto_test": 100}` | `python -I tools/test_2580-types-proposition-vote.py --contrat` |
| Batterie | **51 joués, 51 tués**, **73** lignes `FAIL:`, 0 `ERROR:` — même compte sous Windows (**184,7 s**) et sous Linux (WSL, **43,5 s**) | `python -I tools/test_2580-types-proposition-vote.py --mutants` |
| Pas CI du job, rejoué tel qu'écrit | depuis la racine d'un checkout de la branche (Git-Bash, Windows) : contrat lu, planchers franchis, `BATTERIE : 51 mutants joues, 51 tues`, **code de sortie 0** ; le texte rejoué est **identique, ligne à ligne**, au bloc `run:` du pas (16 lignes sur 16). Ce n'est **pas** le lanceur de GitHub (§9.3) | copier le bloc `run:` du pas « Inverse control (#2580) » dans un fichier `.sh`, puis `bash <fichier.sh>` depuis la racine du checkout |

Le pas CI du job `p2580-types-proposition-vote` lit `--contrat` et exige `BATTERIE : <mutants> mutants joues, <mutants> tues` ; ses planchers (32 cas, 51 mutants) sont les comptes de ce grain. **Un plancher n'est pas un compte** : un mutant ajouté après coup sans relever le plancher peut disparaître sans rougir la CI — c'est la limite assumée du « une seule source », et elle est dite dans le workflow.

### 9.2 Préproduction de ce siège — même base qu'en §4, rien ne persiste

| Geste | Résultat mesuré |
|---|---|
| `retour-arriere` à blanc | types du plan présents : `[]` ; **le lot compile sur ce serveur** (`SET NOEXEC ON`), rien exécuté |
| `repetition` par la ligne de commande | **VERTE** — marque `p2580-repetition-20261214T215340Z` : transaction `904`, types `409` et `410`, **14** champs (14 identités distinctes) ; retour arrière dans la même transaction : 14 champs, 1 transaction supprimée ; **13 → 15** types ; documents identiques après retour arrière et hors transaction ; compteurs **identiques** ; graines `408/2242/903` → `410/2256/904` |
| Expérience ad hoc de la garde de provenance (scratch, non commise) : trois essais, chacun dans une transaction que le harnais annule | jumelle saine (marque de l'outil) : **exécutée** — `Attributes: 14`, `TransactionDeleted: 1` ; marque sans le préfixe : **refusée** ; préfixe présent mais pas en tête : **refusée** — message du serveur dans les deux cas : « retour arriere : la transaction de pose est absente ou ne porte pas la marque de cet outil : rien supprime » |

Coût en graines de tout le grain : `396/2158/897` → `410/2256/904`, soit **14 ids de type, 98 d'attribut, 7 de transaction** (inventaire en lecture seule après). L'expérience ad hoc a été jouée **deux fois** — un premier passage a planté à l'écriture de son résumé, après ses trois essais ; les résultats ci-dessus sont ceux du second. Compteurs inchangés, **13** types vivants, **0** type du plan présent.

### 9.3 Ce que P23-99 ne prouve pas

- **La base servie** : rien n'a tourné contre elle ; le comportement sur la base de production reste à mesurer par l'essai à blanc de web2 (§8).
- **Le classement de `TsDynDataTransaction.User`** : la comparaison `LEFT([User], LEN(@pre)) = @pre` suit le classement de la colonne — insensible à la casse par défaut sous SQL Server, **non mesuré** ici. Côté outil, la marque se compare avec sensitivité à la casse : une marque `P2580-…` est refusée à l'entrée, quand bien même la base l'accepterait.
- **Une transaction sans marque** (`User` à `NULL`) : le lot la refuse par construction (`NOT EXISTS`), mais ce cas n'a **pas été joué** sur le serveur.
- **`repetition` sur la base servie** : l'outil n'exige pas `--feu-vert` pour elle (§8) — consigne, non garde.
- **Le retour arrière appliqué sur un serveur** : il n'a été joué que dans une transaction annulée (répétition, expérience) ; le commit réel reste le geste de la lane de la base servie.
- **Le lanceur de GitHub** : le pas CI a été rejoué sous Git-Bash sur Windows, pas sur le lanceur de la CI ; son verdict sur la PR se lit après la pousse, il n'est pas mesuré ici.
- **Les gardes SQL, hors ligne, sont lues dans le texte** : sans serveur, l'auto-test et la suite vérifient que la garde de provenance est dans le lot, avant la première écriture, sa marque en paramètre ; son comportement **sur un serveur** n'est mesuré que par l'expérience ad hoc de §9.2, qui n'est pas commise.
