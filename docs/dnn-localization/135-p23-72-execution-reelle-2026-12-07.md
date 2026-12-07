# P23-72 (#135) — première exécution réelle de l'outil des 3 cartes `Link` : trois défauts mesurés, la décision d'ai-01 appliquée au writer et au banc

**Date :** 2026-12-07 · **Grain :** P23-72 / W2-59 du pool #458 · **Lane :** web2 (exécutant prévu de `--plan`, `--rehearse`, `--apply` sur feu vert d'ai-01)
**Instrument :** `tools/135-p23-72-create-link-entities.py`, lancé avec `python -I`, `--config` = `web.config` servi (`staging-1041`). Self-test : **133 contrôles**.

L'outil a été fusionné le 06/12 (#2530) après revue (po-2024) et self-test, mais **jamais joué contre la base réelle** : sa docstring le disait. Cette exécution est la première, et elle a trouvé trois choses. La troisième (le journal 2sxc) a reçu une décision d'ai-01 le même jour (PR #2549, commentaire `7471798977`) ; ce document dit **ce qui est écrit maintenant**, et ce que les preuves couvrent.

## Défaut 1 — le transport rend chaque colonne en TEXTE, donc les `bit` en `'True'`/`'False'` (corrigé)

`tools/458-eav-content-export.py` (l. 269) applique `[string]$reader.GetValue($i)` à **chaque** colonne : une colonne `bit` arrive en `'True'`/`'False'`, jamais en `1`/`0`. `check_schema` et `check_dimensions` faisaient `int()` dessus :

```
ValueError: invalid literal for int() with base 10: 'False'
```

Le `--plan` ne pouvait donc pas lire le schéma, et sortait par une trace Python — pas par un refus nommé. Le self-test ne pouvait pas le voir : sa cible synthétique (SQLite) porte des entiers.

**Correctif :** un helper `_bit()` qui accepte `0/1`, `'0'/'1'`, `True`/`False`, `'True'/'False'` et refuse le reste en le nommant ; employé aux trois sites (`nullable`, `is_identity`, `active`). **Quatre contrôles** (C31-C34) prennent **la forme du transport**, pas celle du banc : sans eux, un retour à `int()` resterait vert partout.

Preuve : sur une copie de l'outil où `_bit` est remplacé par `return int(v)`, **C31, C32 et C33 rougissent** avec `ValueError: … 'False'`.

## Défaut 2 — l'`INSERT` d'entité ne satisfait pas le schéma réel (corrigé selon la décision)

Mesuré en lecture seule sur la base servie (`sys.columns` + `sys.default_constraints`) : `TsDynDataEntity` a **17 colonnes**, dont quatre sont `NOT NULL` **sans défaut** et **non fournies** par l'`INSERT` du writer :

| Colonne | Type | Ce que portent les entités existantes |
|---|---|---|
| `TargetTypeId` | int, FK → `TsDynDataTargetType` | **1** sur les **8** entités `Link` de l'app 33 (8/8) |
| `Version` | int | **1** à la création (les entités retouchées passent à 2, 3) |
| `TransCreatedId` | int, **FK → `TsDynDataTransaction`** | identifiant de **transaction**, jamais un utilisateur |
| `TransModifiedId` | int, **FK → `TsDynDataTransaction`** | idem |

Les clés étrangères qui mènent au journal sont en **NO ACTION** ; **aucun trigger** ne porte sur les `TsDynData*` (0 trigger de base, mesuré) : rien ne remplit ces colonnes à la place de l'écrivain.

## Défaut 3 — le journal 2sxc : décision d'ai-01 du 07/12 appliquée

Mesures du 07/12 (lecture seule, base servie), qui fondent le choix :

- `TsDynDataTransaction` : `TransactionId` int identity, `Timestamp` datetime NOT NULL **défaut `getutcdate()`**, `User` **nvarchar(255)** NULL (collation `French_CI_AS`) ; **870 lignes**, **7** sans `User`, **0** portant une marque d'outil avant ce grain ; la plus récente est du 12/01/2026.
- `TsDynDataEntity.Owner` est **nvarchar(250)** ; il vaut le `User` de la transaction de création sur **11 501 des 11 514** entités qui en portent un (13 exceptions : renommages, longueurs 7/12 contre 9/17).
- Lots de 1 à 1183 entités par transaction de création : 2sxc écrit **une transaction par enregistrement**. **348** transactions du journal ne référencent aucune entité.
- Tables qui référencent le journal : Attachments, App, Attribute, ContentType, Entity, History, Zone.

**La décision (commentaire `7471798977`) :** (a) le writer insère **une** ligne `TsDynDataTransaction` dans **la même transaction SQL** que les entités, en capture l'identité (`OUTPUT INSERTED.TransactionId`) et la porte dans `TransCreatedId` et `TransModifiedId` ; `TargetTypeId` est **lu** sur les `Link` vivantes (refus nommé s'il n'y a pas exactement **une** valeur distincte) ; `Version = 1`. (b) la colonne `User` porte une **marque d'outil**, jamais un compte humain : `argumentum-tool:135-p23-72` — une constante de l'outil, refus nommé si la colonne est plus courte. Aucun nom de compte mesuré n'entre dans le dépôt.

**Deux points vont au-delà de la lettre de la décision, mesurés, et signalés pour lecture :**

1. **`Owner` = la marque.** La convention mesurée (11 501 / 11 514) fait de `Owner` le `User` de la transaction de création ; le writer pose donc la marque, ce que la relecture d'audit exige.
2. **Le groupe reçoit son audit** : `TransModifiedId` = la transaction du lot, `Version + 1` — ce que fait 2sxc à chaque enregistrement. L'inverse rend ces deux champs avec le Json.

## Ce que le writer écrit maintenant

1. **Une** ligne de journal (`User` = marque, `Timestamp` prend son défaut), identité capturée.
2. Chaque entité avec `EntityGuid, ContentTypeId, AppId, IsPublished, TargetTypeId, Version=1, TransCreatedId=TransModifiedId=<tx>, Owner=<marque>`.
3. Les valeurs et dimensions ; puis le groupe : `Json`, `TransModifiedId`, `Version + 1`, sous garde (`Json`, `TransModifiedId`, `Version` de l'avant).
4. **Relecture complète DANS la transaction** : la ligne de journal et sa marque, les quatre champs + `Owner` + `IsPublished` de chaque entité, l'audit du groupe, le nombre d'entités qui référencent la ligne (= entités + 1), les comptes de valeurs. Puis `ROLLBACK` (`--rehearse`) ou `COMMIT` (`--apply`).

## L'inverse, et la preuve du `ROLLBACK`

Six gardes, **toutes avant la première écriture**, un `THROW` par ligne qui nomme la sienne : `50001` Json du groupe, `50002` présence de chaque entité, `50003` valeur **exacte** de chaque ligne (attribut, content type, dimension), `50004` ligne de journal présente **et portant encore la marque**, `50005` aucune **autre** entité ne la référence, puis `50001` audit du groupe (`TransModifiedId`, `Version`). Ensuite : rendu du Json **et de l'audit** du groupe, suppression des dimensions et valeurs, des entités, et **en dernier** la ligne de journal — `DELETE … WHERE TransactionId = @tx AND [User] = N'<marque>'`. Une ligne signée autrement n'est jamais supprimée par l'outil.

**Le trou de numérotation est attendu** : une identité consommée n'est pas rendue par un `ROLLBACK`. Aucun comparateur ne lit `IDENT_CURRENT` (contrôle C55, par le texte des fonctions) : la preuve compare des **lignes** — le journal ligne à ligne (identifiant, empreinte SHA-256 calculée côté serveur, drapeau « porte la marque »), les comptes des quatre tables écrites, et ce qui reste sur les identités consommées. La sortie de `--rehearse` le dit.

## Le banc et les contrôles

- La cible synthétique porte les contraintes **mesurées** : table `TsDynDataTransaction`, `TargetTypeId`, `TransCreatedId`/`TransModifiedId` `NOT NULL` et clés étrangères, `PRAGMA foreign_keys = ON`.
- **133 contrôles, 0 échec** (`python -I tools/135-p23-72-create-link-entities.py --self-test`).
- Chaque champ du contrat est retiré un à un de l'`INSERT` du banc (`omit=`), et le contrôle nomme le champ ; `Owner` est NULLable en base, donc **seule la relecture d'audit** le voit — c'est le cas qui compte.
- Le **texte** du writer est sous contrat (il ne peut pas être joué sur le banc) : colonnes fournies, ligne de journal, capture d'identité, audit du groupe, relecture **champ par champ**, marque liée au plan et employée partout, pas d'`IDENT_CURRENT`.
- **Preuve de discrimination, 8 mutants de la source** (copie jetable, le plan et le banc intacts) : contrainte `NOT NULL` relâchée, comparaison `Owner` retirée, `is_tool_mark` rendu permissif, gardes `50004` et `50001`-audit retirées, writer signé d'un texte fixe, audit ignoré par le comparateur, relecture amputée d'un champ. **Les 8 rougissent le contrôle qui les nomme** et aucun ne laisse la suite verte.

## Ce que cette exécution n'a pas mesuré

- Le writer lui-même **sur SQL Server** : son texte est sous contrat, et c'est `--rehearse` qui le prouvera, ligne à ligne. Ce document ne l'annonce pas comme joué.
- Le classement de la base dans l'inverse : d'après la documentation SQL Server, une comparaison de texte y ignore la casse et les espaces de fin — **non mesuré ici** — alors que le rejeu compare octet par octet : la garde de production est **moins stricte** que son rejeu sur ces deux écarts.
- L'effet servi après la pose (cache 2sxc, recyclage du pool) et le rendu visuel de la page Téléchargements.

## Commandes

```bash
python -I tools/135-p23-72-create-link-entities.py --self-test
python -I tools/135-p23-72-create-link-entities.py --config <web.config servi> --plan
python -I tools/135-p23-72-create-link-entities.py --config <web.config servi> --rehearse --backup-dir <hors depot>
```

Le relevé de schéma, du journal et des conventions se fait en lecture seule via le transport de
`458-eav-content-export.py` (`run_query`, SELECT seuls) ; aucun nom de compte n'est recopié.

*web2*
