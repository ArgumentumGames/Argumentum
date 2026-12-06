# W2-53 — le rejeu en production de la requête `dimensions` corrigée (#2457, P23-86)

**Grain :** W2-53 (#458), pour #2457. **Lane :** web2. **Date :** 2026-12-06.
**Nature :** une lecture, et rien d'autre. Aucune écriture sur la base, aucun geste IIS, aucun fichier servi touché.

## 1. Ce qui a été joué

| Élément | Valeur | Nature |
|---|---|---|
| fichier joué | `tools/2457-p23-69-app60-schema.py` | MESURÉ |
| SHA de `master` | `0bc95ff2` | MESURÉ |
| blob du fichier | `9112eb05bd858a4eb47b81bc6d7c6adc813673b3` | MESURÉ |
| taille | 57 958 o | MESURÉ |
| sha256 du fichier joué | `753851b3c789ccc6308a8b49252effa151fc28319d59a0de30209c9dc6234761` | MESURÉ |

Le fichier joué **est** le blob : il a été extrait par `git show 0bc95ff2:tools/2457-p23-69-app60-schema.py`,
et non recopié d'un arbre de travail.

La base est **celle qui est servie** : `ArgumentumGames_staging` sur l'instance `.\SQLEXPRESS`. Son identité a
été confrontée au `web.config` servi (`SiteSqlServer` : Data Source et Initial Catalog lus, **aucun secret
lu ni imprimé**) ; la connexion s'est faite par **authentification Windows** de la session, sans lire de
chaîne de connexion dans un fichier.

Discipline de lecture, vérifiée à chaque fois :

- une transaction par relevé, puis `ROLLBACK` ; `@@TRANCOUNT = 0` après **chacun** des sept relevés ;
- une garde statique sur le SQL émis : **7 instructions `SELECT`**, un seul `;` final, **0 jeton** DML ou étendu.

## 2. Le relevé

Sept relevés, tous sortis 0, `@@TRANCOUNT = 0` partout :

| Relevé | Lignes | Relevé | Lignes |
|---|---:|---|---:|
| `columns` | 54 | `relations` | 0 |
| `types` | 13 | `valueshape` | 0 |
| `attributes` | 75 | `dimensions` | 13 |
| `translations` | 130 | | |

Le rapport complet sort en **0** (8 293 o) ; sa section sur les dimensions est :

```text
== langues declarees : 13 dimension(s) ==
   id 1   zone 1   -          Culture Root active
   id 2   zone 2   -          Culture Root active
   id 3   zone 2   en-US      English (United States) active
   id 4   zone 2   fr-FR      français (France) active
   id 5   zone 3   -          Culture Root active
   id 30  zone 3   fr-FR      français (France) active
   id 31  zone 3   en-US      English (United States) active
   id 32  zone 3   ru-RU      русский (Россия) active
   id 33  zone 3   pt-BR      português (Brasil) active
   id 34  zone 3   es-ES      español (España) active
   id 35  zone 3   ar-SA      العربية (المملكة العربية السعودية) active
   id 36  zone 3   fa-IR      فارسی (ایران) active
   id 37  zone 3   zh-CN      中文（中国）   active

RESULTAT: 0
```

Treize dimensions, **trois zones**, toutes actives ; trois lignes sans code (les racines).

## 3. Les codes de langue de l'app 60

**MESURÉ** — les lignes valeur-dimension de l'app 60 ne portent que sept dimensions :

| Dimension | Code | Lignes dans l'app 60 |
|---|---|---:|
| 31 | `en-US` | 42 |
| 32 | `ru-RU` | 42 |
| 33 | `pt-BR` | 42 |
| 34 | `es-ES` | 42 |
| 35 | `ar-SA` | 42 |
| 36 | `fa-IR` | 42 |
| 37 | `zh-CN` | 42 |

Le **français est la langue par défaut** : la dimension 30 (`fr-FR`) porte **0** ligne dans l'app 60 — le
contenu francophone n'a pas besoin d'une ligne de dimension. Elle en porte 36 ailleurs, dans d'autres
applications.

⇒ **huit langues** dans la zone 3 : sept codes explicites et le français par défaut.

## 4. Les quatre points que la fiche P23-86 (§5) laissait ouverts

| Point ouvert | Réponse mesurée |
|---|---|
| Que porte `SystemKey` sur les lignes de langue ? | **`NULL`** en zone 2, **chaîne vide** `''` en zone 3 — jamais `'Culture'`. Les racines portent `SystemKey = 'Culture'` avec `Parent` nul. La source qui a construit les assemblies ne pose pas `Key` sur une langue : la base servie est d'accord avec elle, et l'incohérence interne signalée en §2.2 de P23-86 ne se voit pas ici |
| Chaque zone suit-elle la même convention ? | **Oui**, sur les trois zones : une racine (`SystemKey = 'Culture'`, `Parent` nul, `ExternalKey` nul) et des langues (`ExternalKey` posé, `Parent` pointant la racine) |
| Le T-SQL s'exécute-t-il sur SQL Server ? | **Oui** : joué sur l'instance servie, sortie 0, 13 lignes, aucun avertissement |
| Combien de langues dans la zone 3 ? | **Huit** (dimensions 30 à 37), et non les « 10 dimensions distinctes » de W2-35 — qui comptaient les lignes valeur-dimension, toutes zones confondues |

## 5. Un fait périmé, à corriger chez `po-2023`

L'attestation de P23-86 §2.3 — *« fr-FR = dimension 6, en-US = dimension 7 (zone 3), mesuré le 2026-10-09 »* —
**ne vaut plus** pour la base servie : `fr-FR` y est la dimension **30** et `en-US` la dimension **31**.

Ce n'est pas une erreur de mesure : les identifiants de dimension **diffèrent d'une installation à l'autre**
(le dépôt le dit lui-même : *« ids differ across installs »*), et la base servie a changé le 24/11. La requête
de l'outil d'export, elle, résout les cultures **par `ExternalKey`** et n'est donc pas en cause.

En revanche, le commentaire de `tools/458-eav-content-export.py` (l. 72–73 : *« inside the whitelist scope
only dims 7-13 carry values … Measured 2026-10-20 »*) **ne décrit plus** la base servie. Mesuré aujourd'hui :
les lignes valeur-dimension portent **10 dimensions distinctes** — les 3, 4 et 30 à 37, soit les **dix lignes
de langue** ; les trois racines n'en portent aucune. C'est le chiffre que W2-35 avait compté, et il concorde.

## 6. Ce que ce relevé ne prouve pas

- **Rien sur l'ancienne base** `ArgumentumGames`, qui n'est plus servie et ne sert que de référence ; rien
  sur une autre installation.
- Pour les six autres relevés : le **nombre** de lignes, pas le contenu.
- Aucune écriture : rien n'a été écrit, aucune transaction n'a été laissée ouverte, aucun geste IIS, aucun
  fichier servi touché.

## 7. Reproduire

```bash
# le fichier joué est le blob de master, pas une copie d'arbre de travail
git show 0bc95ff2:tools/2457-p23-69-app60-schema.py > app60-schema.py
python -I app60-schema.py sql --only dimensions --columns-json columns.jsonl
# puis : lecture seule sur ArgumentumGames_staging (auth. Windows), une transaction par
# relevé + ROLLBACK, @@TRANCOUNT = 0 vérifié après chacun
python -I app60-schema.py report --dir <dossier des jsonl>
```

Les requêtes de recoupement (13 tables `TsDynData*`, dimensions avec `Parent` et `SystemKey`, lignes
valeur-dimension par dimension sur toute la table puis sur l'app 60) sont dans le fil de #2457.

*web2*
