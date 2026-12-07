# P23-72 (#135) — première exécution réelle de l'outil des 3 cartes `Link` : deux défauts mesurés, un correctif livré, une décision restante

**Date :** 2026-12-07 · **Grain :** P23-72 / W2-59 du pool #458 · **Lane :** web2 (exécutant prévu de `--plan`, `--rehearse`, `--apply` sur feu vert d'ai-01)
**Instrument :** `tools/135-p23-72-create-link-entities.py` (`cdfbe691`), lancé avec `python -I`, `--config` = `web.config` servi (`staging-1041`).

L'outil a été fusionné le 06/12 (#2530) après revue (po-2024) et self-test, mais **jamais joué contre la base réelle** : sa docstring le dit (« le schéma REEL de la base de production … NON MESURÉ ici, aucun accès base »). Cette exécution est la première, et elle a trouvé deux choses.

## Défaut 1 — le transport rend chaque colonne en TEXTE, donc les `bit` en `'True'`/`'False'` (corrigé)

`tools/458-eav-content-export.py` (l. 269) applique `[string]$reader.GetValue($i)` à **chaque** colonne : une colonne `bit` arrive en `'True'`/`'False'`, jamais en `1`/`0`. `check_schema` et `check_dimensions` faisaient `int()` dessus :

```
ValueError: invalid literal for int() with base 10: 'False'
```

Le `--plan` ne pouvait donc pas lire le schéma, et sortait par une trace Python — pas par un refus nommé. Le self-test ne pouvait pas le voir : sa cible synthétique (SQLite) porte des entiers.

**Correctif :** un helper `_bit()` qui accepte `0/1`, `'0'/'1'`, `True`/`False`, `'True'/'False'` et refuse le reste en le nommant ; employé aux trois sites (`nullable`, `is_identity`, `active`). **Quatre contrôles** ajoutés au self-test (C31-C34) qui prennent **la forme du transport**, pas celle du banc : sans eux, un retour à `int()` resterait vert partout.

**Preuves (mesurées) :**

- self-test de l'outil corrigé : **59 contrôles, 0 échec** (55 avant) ;
- **contrôle discriminant** : sur une copie de l'outil où `_bit` est remplacé par le code d'avant (`return int(v)`), **C31, C32 et C33 rougissent** avec `ValueError: … 'False'` — les contrôles voient bien les deux mondes ;
- l'outil corrigé, lancé contre la base servie, **lit le schéma** et va jusqu'au garde suivant.

## Défaut 2 — l'`INSERT` d'entité ne satisfait pas le schéma réel (nommé, non corrigé)

Le garde suivant de l'outil parle, et il a raison. Mesuré en lecture seule sur la base servie (`sys.columns` + `sys.default_constraints`) : `TsDynDataEntity` a **17 colonnes**, dont quatre sont `NOT NULL` **sans défaut** et **non fournies** par l'`INSERT` du writer :

| Colonne | Type | Ce que portent les entités existantes |
|---|---|---|
| `TargetTypeId` | int, FK → `TsDynDataTargetType` | **1** sur les **8** entités `Link` de l'app 33 (8/8 ; les autres content types de la même app portent aussi 1, sauf ressources/paramètres = 3) |
| `Version` | int | **1** à la création (les entités retouchées passent à 2, 3) |
| `TransCreatedId` | int, **FK → `TsDynDataTransaction`** | identifiant de **transaction**, jamais un utilisateur |
| `TransModifiedId` | int, **FK → `TsDynDataTransaction`** | idem |

`TsDynDataTransaction` ne porte que trois colonnes : `TransactionId` (identity), `Timestamp` (`datetime` NOT NULL, **défaut**), `User` (`nvarchar`, NULL). **870 lignes** au 07/12 ; **7** sans `User` ; les lignes récentes portent toutes un nom de compte (9 caractères), celles de 2022 (celles que citent les cartes `Link`) 12.

**Conséquence :** créer une entité « à la 2sxc » par SQL exige, dans **la même transaction**, d'insérer une ligne de `TsDynDataTransaction` et de la référencer deux fois. Le writer actuel ne le fait pas ; l'`INSERT` échouerait sur les quatre colonnes, une transaction annulée ou non selon l'endroit de l'erreur.

**Ce qui reste à décider (ai-01, avec l'auteur du grain) :**

1. le writer crée-t-il la ligne de transaction ? (proposition : oui, dans la transaction du writer, `INSERT INTO TsDynDataTransaction ([User]) VALUES (@u)` puis `SCOPE_IDENTITY()` pour les deux colonnes ; `TargetTypeId` **lu** sur les entités existantes du même content type, refus si plusieurs valeurs ; `Version = 1`) ;
2. quelle chaîne de `User` une écriture **machine** doit-elle porter ? C'est une trace d'audit : les valeurs mesurées sont des noms de compte, et le choix ne s'invente pas côté outil (option explicite `--actor` à défaut de décision).

Tant que ces deux points ne sont pas tranchés, `--plan` s'arrête sur un refus **nommé** ; `--rehearse` et `--apply` ne sont pas lancés (le plan est la pré-condition que l'outil se donne).

## Ce que cette exécution n'a pas mesuré

- l'effet d'un `INSERT` conforme (il n'a pas été écrit) ; le rendu visuel de la page Téléchargements ;
- la sémantique de `TargetTypeId` au-delà de la valeur constante observée sur ce content type ;
- l'existence d'éventuels triggers sur `TsDynDataEntity` qui rempliraient ces colonnes (non cherchés).

## Commandes

    python -I tools/135-p23-72-create-link-entities.py --config <web.config servi> --plan
    python -I tools/135-p23-72-create-link-entities.py --self-test

Le relevé de schéma et des auteurs se fait en lecture seule via le transport de
`458-eav-content-export.py` (`run_query`, SELECT seuls).

*web2*
