# P23-72 (#135) — première exécution réelle de l'outil des 3 cartes `Link` : sept défauts mesurés, la décision d'ai-01 appliquée au writer et au banc ; `--plan` et `--rehearse` verts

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

## Défaut 4 — la culture d'une dimension n'est pas `CultureCode` (corrigé)

Le premier `--plan` réel est mort sur `Invalid column name 'CultureCode'`. La table servie
`TsDynDataDimension` porte **sept** colonnes, mesurées en lecture seule : `DimensionId`, `Parent`,
`Name`, `SystemKey`, `ExternalKey`, `Active` (`bit`, défaut 1), `ZoneId`. **Pas de `CultureCode`** :
c'est la colonne du dessin 2021 que P23-86 avait déjà relevée comme piège ; la culture est dans
**`ExternalKey`**, et les sept dimensions de langue y valent `en-US`, `ru-RU`, `pt-BR`, `es-ES`,
`ar-SA`, `fa-IR`, `zh-CN`.

L'outil lit donc `ExternalKey AS culture`, exige `TsDynDataDimension {DimensionId, ExternalKey,
Active}` dans le relevé de schéma, et refuse nommément une dimension dont l'`ExternalKey` est vide.
Contrôles **C71-C74** ; mutants **M11** (la requête) et **M12** (le schéma du banc) : le banc porte
la même forme, sans quoi la cible synthétique validerait une requête que la base servie rejette.

## Défaut 5 — l'ordre vit sous `Content.*`, et les GUID se comparent sans la casse (corrigé)

Le `--plan` suivant a refusé : « le Json du groupe porte 2 liste(s) de GUID », puis, le chemin
corrigé, « ancre absente de l'ordre courant ». Deux mesures :

- chaque attribut de l'enveloppe est un **objet à la clé `*`** : `Content = {"*": [6 GUID]}`,
  `Presentation = {"*": [null × 6]}`, `Template = {"*": [1 GUID]}`. Le chemin de l'ordre finit donc
  par `*` — `Entity.Attributes.Entity.Content.*` ;
- la base sert les GUID **en minuscules** (`6a24ae92-…`), le registre et `--after` les écrivent en
  majuscules. L'ancre est désormais comparée **sans la casse** (contrôles **R19-R20**, mutant
  **M17**), et l'ordre existant **garde sa graphie** : seules les trois cartes ajoutées portent
  celle du registre.

## Défaut 6 — `Content` et `Presentation` sont parallèles, et le restent (corrigé)

Mesure du 07/12 sur **269** entités de groupe de l'app 33 : la longueur de `Presentation` est celle
de `Content` dans **tous** les groupes lisibles — **0 écart**. La liste ne vaut pas que des `null`
(le groupe 10071 en porte six, mais d'autres groupes portent des GUID de présentation).

Une pose qui n'écrirait que `Content` (6 → 9) laisserait donc un document qu'**aucun** groupe servi
ne porte. Le writer étend les deux listes ensemble : chaque GUID ajouté reçoit un emplacement à la
**même position**, `null` ; les existants gardent le leur. Refus nommés si `Presentation` est absente
ou de longueur différente (**R17-R18**), et la croissance est dite **dans le plan** avant toute
écriture. Contrôle **R16**, mutants **M13-M15**.

## Défaut 7 — `AS values` est un mot réservé T-SQL (corrigé)

Le premier `--rehearse` a écrit, relu, puis est mort sur la **première** lecture d'après :
`Incorrect syntax near the keyword 'values'`. `read_counts` aliasait `(SELECT COUNT(*) FROM
TsDynDataValue) AS values` — mot réservé. Les deux alias sont passés en `AS [values]`, et un
instrument nouveau (**C79**) refuse tout alias de colonne pris dans une courte liste de mots réservés,
sur les neuf requêtes de l'outil et sur le texte du writer ; **C79b** prouve que l'instrument voit un
alias quand il y en a un (l'alias de la sonde est **construit**, sinon un remplacement global le
corrigerait et la sonde ne prouverait plus rien).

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
- **161 contrôles, 0 échec** (`python -I tools/135-p23-72-create-link-entities.py --self-test`).
- Chaque champ du contrat est retiré un à un de l'`INSERT` du banc (`omit=`), et le contrôle nomme le champ ; `Owner` est NULLable en base, donc **seule la relecture d'audit** le voit — c'est le cas qui compte.
- Le **texte** du writer est sous contrat (il ne peut pas être joué sur le banc) : colonnes fournies, ligne de journal, capture d'identité, audit du groupe, relecture **champ par champ**, marque liée au plan et employée partout, pas d'`IDENT_CURRENT`.

**Les comparaisons sont contractuelles, pas seulement les lectures** (contre-revue po-2023 du 07/12,
constat 3) : cinq assertions du writer neutralisées une à une laissaient la suite verte — le contrat
ne regardait que la présence des colonnes relues. Il exige désormais, terme par terme, les onze
comparaisons de la relecture in-transaction (`WRITER_ASSERTIONS` : marque du journal, `TargetTypeId`,
`Version = 1`, `TransCreatedId`, `TransModifiedId`, `Owner`, `IsPublished`, Json du groupe, audit du
groupe, nombre d'entités référençant la ligne), et **C53** retire chacune du texte réel : le refus la
nomme. Les cinq mutants de la contre-revue (M18-M22) rougissent maintenant **C49**.

**La liaison est EXACTE** (contre-revue 2 de po-2023, c.7496140532) : la condition d'un bloc qui
porte une comparaison de la liste est coupée sur ` -or ` de premier niveau, et chaque morceau
doit **être** une comparaison de la liste. Un terme qui reste inclus dans un texte écrit
autrement — un littéral dérivé (`-ne 1` devenu `-ne 10`), une conjonction ou une disjonction
ajoutée, une condition inversée, un `-or` devenu `-and` — ne décide plus ce que la liste attend :
refusé, nommé. **C88** : huit mutants de la contre-revue 2, tous refusés et nommés ; **C89** :
le contrat par inclusion les accepte tous (témoin). Un bloc qui ne porte **aucune** comparaison
de la liste (les refus de précondition) n'est pas lié par cette règle — dit comme limite.
**266 contrôles, 0 échec** après cette liaison (mesuré le 08/12 sur la branche).

- **Preuve de discrimination, 22 mutants de la source** (copie jetable, le plan et le banc intacts) : contrainte `NOT NULL` relâchée, comparaison `Owner` retirée, `is_tool_mark` rendu permissif, gardes `50004` et `50001`-audit retirées, writer signé d'un texte fixe, audit ignoré par le comparateur, relecture amputée d'un champ, chemin de l'ordre neutralisé, content type ramené à un seul nom, culture relue en `CultureCode`, schéma du banc idem, `Presentation` non étendue / garde retirée, `--group-key` aveugle à l'enveloppe, ancre comparée à la casse près, et les cinq assertions de la contre-revue po-2023 (M18-M22). **Les 22 rougissent** le contrôle qui les nomme (ou un refus nommé qui les nomme, quand le banc s'arrête avant le contrôle) et aucun ne laisse la suite verte.
**Portée de C55, dite au plus juste** : c'est une garde sur le **texte** du module — elle protège
contre une régression de l'auteur, pas contre un contournement délibéré (un SQL écrit autrement).

## Ce que cette exécution n'a pas mesuré

- ~~Le writer lui-même sur SQL Server~~ : **joué le 07/12 à 06:52 UTC par `--rehearse`**, transaction **873**, sur la base servie — 102 valeurs écrites et relues, ordre et audit relus, `ROLLBACK` ; journal **870 → 870** identique ligne à ligne, comptes des quatre tables identiques, **0** ligne restante sur les identités consommées, verdict « répétition conforme ». Le `COMMIT` (`--apply`), lui, n'a pas été joué : il attend la lecture d'ai-01.
- Le classement de la base dans l'inverse : d'après la documentation SQL Server, une comparaison de texte y ignore la casse et les espaces de fin — **non mesuré ici** — alors que le rejeu compare octet par octet : la garde de production est **moins stricte** que son rejeu sur ces deux écarts.
- L'effet servi après la pose (cache 2sxc, recyclage du pool) et le rendu visuel de la page Téléchargements.

## Addendum W2-61 (07/12, 17:25 UTC) — le contrat du writer par couple

Décision d'ai-01 du 07/12 (PR #2549, commentaire de 12:24 UTC) : la couche trouvée par po-2023 en relisant `bec5f597` (10:37 UTC) — **dix mutants verts à 161 / 0** : le contrat exige le terme de comparaison *écrit*, pas qu'il *produise* un refus, et deux comparaisons ne sont dans aucune liste — part en suivi, une PR, contre-revue po-2023. Ce que la PR change dans l'outil (mesuré, fonction par fonction : le texte du writer est **identique**, 9 893 octets ; 47 fonctions inchangées, dont `main`, `run_writer`, `inverse_sql`, `read_live` ; une ajoutée, deux modifiées) :

- **14 termes en couple** dans `WRITER_ASSERTIONS` : les onze d'origine, le **nombre de lignes touchées** par l'`UPDATE` du groupe, et les **comptes de valeurs** (deux termes : sans dimension `base_count`, dimensionnées `dim_count`). Chaque entrée porte le terme de comparaison et un fragment du message du `throw` qu'il déclenche.
- **Les deux, dans le même bloc** `if (<comparaison>) { throw "<message>" }`, **lus hors commentaires** (de ligne, de fin de ligne, de bloc ; le contenu d'un here-string n'est pas du code). Un terme écrit sans son `throw` est refusé comme tel ; un terme seulement commenté, comme absent. Seule cette forme compte : le contrat protège d'une régression du texte, il n'est pas une lecture du PowerShell.
- **Self-test : 247 contrôles, 0 échec** (`python -I tools/135-p23-72-create-link-entities.py --self-test` ; 161 avant). Les dix mutants de po-2023 sont refusés et nommés (**C86**) ; **C87** est le témoin — le contrat naïf (les onze termes cherchés dans le texte brut) ne voit **aucun** des dix ; quatre mutants par entrée (**C82–C85**) ; la lecture hors commentaires éprouvée sur un texte fabriqué (**C80**).
- **Liaison au-delà de la lettre** : po-2023 écrivait « exiger les deux » ; exiger le terme et le fragment *chacun de leur côté* laisserait passer deux mutants par entrée — le message laissé sans `throw`, le `throw` déplacé dans un autre bloc. C'est pour eux que le couple est lié (**C84**, **C85**).
- **`--rehearse` rejoué** sur la base servie à 17:25 UTC avec l'outil durci : **refus nommé**, « carte(s) déjà présente(s) dans la base » (les trois cartes, app 33), sortie 1 — attendu, elles sont posées depuis 13:31 UTC ; **aucune transaction ouverte**. Le contrat, vérifié avant tout accès à la base, a donc accepté le writer réel.

**Non vérifié :** le writer n'a pas été rejoué en transaction sur la base servie *par la version durcie* (la garde « cartes présentes » arrête avant ; tout autre usage de l'outil attend la fusion). Les autres aiguilles du contrat (colonnes, `INSERT` du journal, capture d'identité, audit du groupe, marque, `IDENT_CURRENT`) sont encore cherchées dans le texte brut, commentaires compris — hors du remède décidé, dit dans la docstring. Les harnais locaux de web2 (suite nouvelle sous l'ancien contrat : 75 contrôles rouges sur 247 ; six mutants de l'outil lui-même, tous vus) ne sont pas rejouables depuis le dépôt : **RAPPORTÉS**.

## Commandes

```bash
python -I tools/135-p23-72-create-link-entities.py --self-test
python -I tools/135-p23-72-create-link-entities.py --config <web.config servi> --plan
python -I tools/135-p23-72-create-link-entities.py --config <web.config servi> --rehearse --backup-dir <hors depot>
```

Le relevé de schéma, du journal et des conventions se fait en lecture seule via le transport de
`458-eav-content-export.py` (`run_query`, SELECT seuls) ; aucun nom de compte n'est recopié.

*web2*
