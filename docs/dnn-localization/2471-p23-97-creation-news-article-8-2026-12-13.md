# P23-97 — création de l'entité `News` de l'article 8 (app 52)

**Issue :** #2471 · **Grain :** P23-97 (pool #458) · **Lane :** myia-po-2023 · **Date :** 2026-12-13
**Instrument :** [`tools/2471-p23-97-news-creation.py`](../../tools/2471-p23-97-news-creation.py)
**Anatomie de référence :** fiche W2-71 publiée sur #2471 (commentaire du 2026-12-13 22:26:45Z, PR #2601) — relevé de l'entité servie `8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF`.

## 1. Objet

Dessiner la création de l'entité `News` de l'article 8 (« Ce qu'un sophisme fait à un autre : les liens transverses »), la **répéter** en préproduction, en tirer un **essai à blanc en lecture seule** sur la base servie, et écrire le **retour arrière**. Ce document porte le dessin, les mesures et ce qui reste à P24-120. Il ne pose aucune écriture sur la base servie.

## 2. Deux bases, un même GUID — mesuré

Le même GUID d'article existe dans deux bases distinctes, et **aucun identifiant numérique ne coïncide**. Leçon de conception : tout identifiant est résolu par nom (`StaticName`, `ExternalKey`) dans la base visée, jamais codé.

| Objet | Préproduction (ce siège) | Base servie (relevé W2-71) |
|---|---|---|
| Entité de l'article 6 | `12016` | `12025` |
| Transaction de création | `885` | `865`/`866` |
| Zone 2sxc | `3` | — (non mesurée ici) |
| Dimensions de culture | `5`–`13` (en=7, ru=8, pt=9, es=10, ar=11, fa=12, zh=13 ; fr = aucune dimension) | `30`–`37` |
| Entités `News` | 18 lignes / 17 GUID | 16 lignes / 15 GUID |

Autre piège mesuré : dans `TsDynDataContentType`, `StaticName` porte un **GUID** et le nom lisible est dans `Name` (`Name = 'News'`). Chercher le type par `StaticName = 'News'` rend **0 ligne** et se lit à tort comme « type absent » — c'est la première panne rencontrée en construisant l'outil. Les attributs, eux, se cherchent bien par `StaticName` (`Title`, `UrlKey`, …).

## 3. Forme à créer

Reprise de l'anatomie W2-71, vérifiée sur la préproduction : **1 ligne d'entité**, **32 valeurs**, **21 lignes de dimension**, **1 relation**.

| Bloc | Contenu | Nombre |
|---|---|---|
| `TsDynDataEntity` | `ContentTypeId` du type `News` de l'app 52 (`325` sur les deux bases), `TargetTypeId=1`, `Version=1`, `IsPublished=1`, `AppId=52`, `Owner` copié de l'entité source | 1 |
| Valeurs sans dimension (`fr`) | `Title`, `Date`, `Image`, `CropAnchor`, `Lightbox`, `Teaser`, `ShowTeaserInDetail`, `Content`, `ShowFrom`, `ShowTo`, `UrlKey` | 11 |
| Valeurs dimensionnées | `Title`, `Teaser`, `Content` × 7 langues (`en ru pt es ar fa zh`) | 21 |
| `TsDynDataValueDimension` | une par valeur dimensionnée, `ReadOnly=0` | 21 |
| `TsDynDataRelationship` | `Categories` → catégorie `Évolution` (`11896`, UrlKey `evolution`) | 1 |

Défauts retenus, alignés sur l'article 6 : `Date` = `ShowFrom` = jour de publication à `00:00:00` ; `ShowTo` = **date + 200 ans** (l'article 6 porte `2226-11-08`) ; `CropAnchor=middlecenter`, `Lightbox=True`, `ShowTeaserInDetail=True`.

### Catégorie — mesuré, pas supposé

Les 6 catégories de l'app 52 et leur usage sur la préproduction :

| EntityId | Nom | Articles |
|---|---|---|
| 9379 | À l'affiche | 1 |
| 9384 | Sorties | 2 |
| 9503 | *(sans nom)* | 0 |
| 10067 | Évènements | 4 |
| 10078 | Vidéo | 2 |
| **11896** | **Évolution** | **7** — `11897`, `12011`–`12016` |

`Évolution` porte les sept articles les plus récents, dont l'article 6 : c'est la catégorie retenue pour l'article 8. Le choix reste soumis à P24-120 (une catégorie est une relation, pas une cellule du registre).

## 4. Le registre et ce qui lui manque

`docs/dnn-localization/eav-content.csv` porte, pour l'article 6, **6 champs / 27 cellules** : `Title`, `Image`, `CropAnchor`, `Teaser`, `Content`, `UrlKey`. La création en consomme **32 valeurs** : il manque donc

- **5 scalaires** absents du registre : `Date`, `Lightbox`, `ShowTeaserInDetail`, `ShowFrom`, `ShowTo` — l'outil les dérive (date du jour, +200 ans, trois drapeaux) ;
- **la relation `Categories`**, qui n'est pas une cellule — décidée en §3 ;
- la **ligne de l'article 8** elle-même : son GUID et ses 27 cellules. Tant qu'elle n'existe pas, l'outil refuse de construire un plan depuis le registre ; le mode `--remplissage` fabrique un contenu **déterministe et explicitement non éditorial** pour la seule répétition.

## 5. Mesures du 2026-12-13

Toutes sur la **préproduction** de ce siège. Commande type (le chemin du `web.config` est un argument, jamais une constante) :

```
python -I tools/2471-p23-97-news-creation.py <mode> --config <web.config de la base visée> …
```

| Étape | Résultat mesuré |
|---|---|
| Auto-test hors ligne (`selftest`) | **26/26** — registre, plan 11+21, gardes SQL, comparateur et son contrôle inverse, refus d'un lot mixte, valeur piégée restant un paramètre, `Owner` jamais imprimé |
| Inventaire lecture seule | **18** lignes `News` / **17** GUID ; **6** catégories (§3) |
| Plan lecture seule (`plan --remplissage`) | type `325`, zone `3`, catégorie `11896`, **11 + 21 = 32** valeurs, 7 langues dimensionnées résolues par `ExternalKey` |
| Répétition, transaction **annulée** | entité `12018`, transaction `893` ; relecture **32 / 21 / 1** ; `Title` fr et `Title` en relus ; contrôle inverse **vu** ; compteurs `[11550, 16257, 6987, 2403, 866]` **identiques avant/après** ; GUID **absent** après |
| Répétition, transaction **committée** | entité `12019`, transaction `894` ; deltas exacts **+1 entité, +32 valeurs, +21 dimensions, +1 relation, +1 transaction** |
| Retour arrière **appliqué** | suppressions **21 / 32 / 1 / 1 / 1** ; compteurs revenus **exactement** à `[11550, 16257, 6987, 2403, 866]` ; GUID absent |

Les deux dernières lignes sont ce qui fait du retour arrière une procédure **exercée** : l'essai committé est créé avec un GUID synthétique et un contenu « remplissage de répétition », puis supprimé par le SQL écrit, et la base revient au compte près. Les compteurs d'identité avancent de 2 entités et 2 transactions (cosmétique, dit ici).

## 6. Gardes de l'instrument

- **Lecture seule par construction** : les modes `inventaire` et `plan` n'émettent que des `SELECT`, vérifiés **avant** la base (refus de tout mot d'écriture hors littéraux) ; la connexion ouvre une transaction `READ UNCOMMITTED` toujours annulée.
- **Écriture en un seul lot, une seule transaction** : la création entière est un batch paramétré ; `SCOPE_IDENTITY()` y résout transaction, entité et chaque valeur ; `IF @@ROWCOUNT <> 1 THROW` refuse une entité non créée (le défaut silencieux qui réutilise l'identité précédente a été vu et corrigé en séance).
- **Aucune valeur dans le SQL** : tout passe par des paramètres ; le garde refuse un lot où une valeur de paramètre apparaît dans le texte SQL, et l'auto-test le prouve avec une valeur piégée.
- **Retour arrière refusé** si un historique existe (`THROW 50001`) ; il supprime par `EntityId`, et la ligne de transaction seulement si plus aucune entité ne la référence.
- **`Owner`** est copié de l'entité source et **n'est jamais imprimé** (l'auto-test l'assert).

## 7. Retour arrière écrit

Le SQL exact, mesuré sur l'essai committé (entité `12019`, transaction `894`) :

```sql
DECLARE @eid int = 12019, @tx int = 894, @nd int, @nv int, @nr int, @ne int, @nt int;
IF EXISTS (SELECT 1 FROM TsDynDataHistory WHERE SourceId = @eid)
    THROW 50001, 'historique present : retour arriere refuse', 1;
DELETE FROM TsDynDataValueDimension WHERE ValueId IN
    (SELECT ValueId FROM TsDynDataValue WHERE EntityId = @eid); SET @nd = @@ROWCOUNT;
DELETE FROM TsDynDataValue WHERE EntityId = @eid; SET @nv = @@ROWCOUNT;
DELETE FROM TsDynDataRelationship WHERE ParentEntityId = @eid; SET @nr = @@ROWCOUNT;
DELETE FROM TsDynDataEntity WHERE EntityId = @eid; SET @ne = @@ROWCOUNT;
SET @nt = 0;
IF @tx IS NOT NULL AND NOT EXISTS (SELECT 1 FROM TsDynDataEntity
        WHERE TransCreatedId = @tx OR TransModifiedId = @tx)
BEGIN DELETE FROM TsDynDataTransaction WHERE TransactionId = @tx; SET @nt = @@ROWCOUNT; END
SELECT @eid AS EntityId, @nd AS Dimensions, @nv AS Valeurs, @nr AS Relations,
       @ne AS Entites, @nt AS Transactions;
```

À l'application, `eid` et `tx` sont **lus** dans la base par GUID (jamais recopiés à la main) ; `retour-arriere` sans `--appliquer` n'imprime que ce que la base porte réellement.

## 8. Essai à blanc sur la base servie — **non fait ici**

La base servie n'est pas joignable depuis ce siège : son `web.config` est détenu par web2. Ce qui peut être lancé **tel quel** dès que ce fichier est disponible, en lecture seule :

```
python -I tools/2471-p23-97-news-creation.py inventaire --config <web.config de la base servie>
```

Tant que P24-120 n'a pas fourni le GUID de l'article 8 et sa ligne de registre, `plan` sur la base servie **refusera** de construire le plan (registre incomplet) : c'est le comportement voulu — l'outil ne fabrique pas de contenu éditorial. Le `--remplissage` est réservé à la répétition, et il porte sa marque « non editorial » dans chaque valeur.

## 9. Ce que l'outil ne prouve pas

- La **sémantique 2sxc** des lignes écrites : un nom de colonne n'est pas un comportement ; seul un rendu servi le dira.
- Le **rendu** de l'article 8 : aucune page n'est demandée, aucun HTTP.
- Qu'une création **par l'interface** 2sxc écrive exactement ces lignes (même compte, mêmes dimensions) — non comparé.
- Le **schéma de la base servie** : seuls les compteurs et l'anatomie relevés par W2-71 en témoignent ; l'outil résout tout par nom, mais n'a pas tourné contre elle.
- Le **retour arrière sur la base servie** : exercé en préproduction seulement.

## 10. Reste à faire

1. **P24-120** : GUID de l'article 8, 27 cellules du registre, décision sur les 5 scalaires et sur la catégorie (§4).
2. **web2** : essai à blanc `inventaire` (puis `plan`) sur la base servie, avec le `web.config` de celle-ci.
3. Quand 1 et 2 sont faits : la pose elle-même, par la lane qui détient la base servie, avec le retour arrière de §7 adapté à ses identifiants — et son exécution précédée d'un `retour-arriere` à blanc sur cette base.

## 11. Correctifs du 2026-12-14 (contre-revue web2, #2602)

web2 a relu l'outil le 2026-12-14 et mesuré quatre défauts. Les quatre sont traités ici ; le corps de la fiche ci-dessus n'est pas réécrit (c'est un journal daté), seule la phrase de §6 qui disait « aucune valeur dans le SQL » est **qualifiée** par ce qui suit.

| Remarque | Défaut mesuré par web2 | Correctif | Contrôle |
|---|---|---|---|
| 1 | `inventaire` comptait les lignes **supprimées logiquement** comme vivantes : base servie 12 vivantes + 4 supprimées (`9383, 9411, 9412, 10079`), 1 catégorie supprimée (`9503`) — l'inventaire aurait annoncé 16 et 6 | les deux SELECT demandent `e.TransDeletedId` ; `compte_vivantes` rend (vivantes, supprimées) et l'affichage dit les deux ; une colonne absente **lève** au lieu de rendre 0 | 3 contrôles sur `compte_vivantes` + 1 contrôle statique que les deux SELECT demandent la colonne |
| 2 | l'auto-test restait **26/26** sous trois mutations : `Rollback`→`Commit` dans le lecteur, garde retirée de `run_select`, `return 0` de `plan` retiré | 4 contrôles de câblage par AST (`run_select` commence par `verifie_select_seuls` ; la branche `plan` de `main` finit par `return` ; `PS_LECTEUR` porte `Rollback()` et pas `Commit(` ; `PS_ECRIVAIN` porte `Rollback` et la condition `-eq "commit"`) | les trois mutations rejouées sur des copies de l'outil : **41/41 → 40/41** chacune, rougie par **le** contrôle nommé qui la vise ; la copie intacte reste 41/41 |
| 3 | l'UrlKey `fr` était interpolée dans le lot de lecture `etat_des_lieux` (`AND v.Value = '…'`) **avant** `valide_registre` : une valeur `x'; SELECT 1 AS injection --` était acceptée (8 lots) ; même forme pour `--source-guid`, jamais vérifié | `valide_urlkey` appelée **dans** `charger_registre` (donc avant tout SQL) ; `valide_identifiants` vérifie `--guid` et `--source-guid` par `_RE_GUID` avant la connexion | UrlKey piégée refusée au chargement (unitaire **et** de bout en bout par un CSV dérivé de la fixture), source-guid piégé refusé, source-guid par défaut accepté, + 2 contrôles de câblage |
| 4 | contrôle rouge `Sorted insertion contract` : la rangée P23-97 était dans la table historique, **hors** de la section balisée `grain-fiches` | rangée retirée de la table historique (ligne 130, 1 970 caractères) et réinsérée dans la section balisée par `458-p24-97-insert.py index-row` (slot `1d`) | `458-p24-97-insert.py check docs/dnn-localization/README.md` : **VERT** |

Mesures du correctif : auto-test **41/41** (26 → 41, +15 contrôles), hors ligne, std-lib ; les trois mutations de la remarque 2 rejouées sur des copies dans le répertoire de travail (script de rejeu hors dépôt, seul le résultat est cité) ; rien n'est exécuté par la CI pour cet outil — l'auto-test reste lancé à la main, comme avant.

Ce que ce correctif **ne fait pas** : il ne lance pas `inventaire` sur la base servie (son `web.config` reste chez web2, §8) ; les compteurs « vivantes / supprimées » de cette base sont donc **rapportés** par la contre-revue, pas re-mesurés ici ; il n'ajoute aucun job CI ; il ne change pas la forme du plan, du lot d'écriture ni du retour arrière.

## 12. Addendum du 2026-12-23 — garde par vocabulaire, six mutations de #2602 vues, auto-test en CI (grains P23-106, P23-103)

Le corps de la fiche et le §11 restent ce qu'ils étaient (journal daté). Le 2026-12-23, hors ligne (aucune base, aucun réseau) :

- **P23-106 — la garde n'accepte que le vocabulaire de l'outil.** `SELECT 1 AS x INTO dbo.test` crée une table et passait la garde. La liste de mots refusés a d'abord été complétée, et une relecture a trouvé un trou de plus à chaque fois : une apostrophe dans un commentaire ou un identifiant (`SELECT 1 /* don't */; DROP TABLE x; SELECT 'a'`), un commentaire imbriqué, un retour chariot isolé (contre-lecture d'ai-01), puis une seconde instruction sans `;` (`SELECT 1 WAITFOR DELAY '00:00:01'`, contre-revue de web2, exécutée par web2 sur son serveur local) et un mot collé à un nombre (`SELECT 1UPDATE n SET a=1`, ai-01). La liste est donc retournée : hors d'une chaîne, un lot ne peut porter que les 58 mots et les 8 signes des huit lectures que l'outil écrit lui-même (`_VOCABULAIRE`), des nombres entiers et des espaces. Commentaires, crochets, guillemets doubles, variables et sauts de ligne sont refusés : aucune lecture n'en porte. Chaque lot commence par `SELECT`, car une procédure s'appelle sans `EXEC` quand son nom ouvre le lot. L'auto-test vérifie que le vocabulaire est exactement celui des lots réels.
- **Contre-épreuve de la garde (mesurée, script hors dépôt).** 60 008 textes tirés des lectures réelles (mots d'instruction insérés, collés, déplacés), jugés par l'analyseur T-SQL de Microsoft (`Microsoft.SqlServer.TransactSql.ScriptDom` 161.9142.1, grammaire SQL Server 2019) : 4 656 contiennent autre chose qu'une lecture. La garde précédente (`742383b0`) en acceptait **2 311** ; la nouvelle **0**, et elle accepte 1 183 textes qui ne sont que des lectures.
- **P23-103 — les six mutations de la contre-revue web2 du 14/12 (c.6325379484) ont chacune leur contrôle nommé.** M3, M6, S11 (`run_ecriture` injectée dans la branche `plan`, dans `etat_des_lieux`, dans `inventaire`) : fermeture transitive des appels, avec témoin (`apercu_plan`, `run_select`, `valide_registre`) pour qu'un zéro ne soit pas lu comme une absence. M4 (`DELETE` retiré des mots) : un contrôle par mot d'instruction, `DELETE` compris. M7 (clause d'entrée neutralisée) : un lot écrit avec le seul vocabulaire et qui n'ouvre pas par `SELECT`. S6 (`valide_identifiants` déplacé après `etat_des_lieux`) : rang dans `main`, **et** contrôle de comportement — un `--source-guid` piégé est refusé avant tout processus fils.
- **Auto-test : 41 → 148 contrôles** (`SELFTEST: 148/148 OK`, code 0). Rejeu sur des copies (script hors dépôt) : les 6 mutations du §12 de la fiche W2-71 et les 3 de la revue du 14/12 (M1, M2, M5) donnaient toutes code 1 avant le changement de garde ; pour la nouvelle garde, 19 mutants, 18 tués. Le survivant est équivalent : il lit `1INTO` comme `1` puis `INTO`, et refuse donc le même texte. Les 8 lots de lecture que l'outil construit vraiment (`compteurs`, `etat_des_lieux`, `resout_categorie`, `inventaire` × 2, `retour-arriere` × 3) passent la garde, mesuré à travers `run_select` avec un faux processus fils.
- **CI** : l'auto-test est joué par la CI (il ne l'était pas, §11) — job `p23-106-news-creation-selftest` dans `.github/workflows/python-tools-tests.yml`, posé par `458-p24-97-insert.py ci-job` (slot `4f`), commande `python -I tools/2471-p23-97-news-creation.py --selftest`. `458-p24-97-insert.py check` : VERT ; 45 → 46 jobs (`yaml.safe_load`).

Ce que cet addendum ne prouve pas : rien de plus sur la base servie (aucune requête jouée) ; la garde reste lexicale, et l'analyseur de Microsoft dit ce qu'un texte est, pas ce qu'un serveur en fait ; une lecture légitime mais lourde n'est bornée que par le délai de la commande. Le compte 148 est le compte imprimé par l'outil ; il suit ses contrôles.

## 13. Addendum du 2026-12-25 — les quatre remarques de la relecture de #2691 (grain P24-162, ex-P23-109)

Le §12 et le corps restent ce qu'ils étaient (journal daté). Le 2026-12-25, hors ligne (aucune base, aucun PowerShell réel), les quatre remarques de la relecture de #2691 (c.7999907193) sont traitées dans le seul outil ; auto-test **148 → 224 contrôles** (`SELFTEST: 224/224 OK`, code 0).

| Remarque | Ce qui manquait | Correctif | Contrôles |
|---|---|---|---|
| 1 | le filtre des étapes d'écriture (`run_ecriture`) n'avait aucun témoin, alors que `repetition --commit` exécute ce qu'il laisse passer | aucun changement de code : le filtre est mesuré mot par mot | 4 mots acceptés (`INSERT`, `SELECT`, `DELETE`, `DECLARE`), en majuscules, en minuscules et après espaces ; 53 mots refusés, un par un ; un suffixe collé (`INSERTION`, `SELECTED`, `DECLARED`), un lot vide, un `;` en tête, un commentaire en tête refusés ; le refus nomme « étape d'écriture inattendue » et n'atteint jamais le processus fils (témoin : seules les 7 étapes acceptées l'atteignent) |
| 2 | rien n'épinglait que le lecteur est PowerShell et `PS_LECTEUR`, jamais `sqlcmd`, ni ce qui neutralise `$(x)` | aucun changement de code | `sqlcmd` absent de `run_select` et des deux scripts ; l'argv de `run_select` est `[powershell, -NoProfile, -NonInteractive, -Command, PS_LECTEUR]` ; le SQL est lu d'un fichier et posé sur `$cmd.CommandText` ; ni `Invoke-Expression` ni `Start-Process` ; un `SELECT '$(x)' AS n` laisse `$(x)` dans le fichier SQL, jamais dans la ligne de commande |
| 3 | l'appel `verifie_select_seuls("SELECT 1; SELECT 2")` de l'auto-test n'était pas dans un `try` : un refus inattendu tuait l'auto-test sans nommer son contrôle | l'appel est rentré dans le `try` (le nom du contrôle est imprimé en `ECHEC:`) | contre-épreuve : un refus forcé sur ce seul texte rend `ECHEC: garde : deux SELECT acceptes` et `SELFTEST: 223/224 OK` (code 1) ; sans le `try` (M11b) le même refus tue l'auto-test sans `ECHEC:` ni ligne `SELFTEST:` |
| 4 | `--json` passait par `print` : sur une console ou une redirection en cp1252/cp850, un caractère hors page levait `UnicodeEncodeError` | `ecrit_json` écrit les octets UTF-8 sur stdout ; les trois branches `--json` (inventaire, plan, répétition) passent par lui ; les sorties texte restent sur `print` | 3 branches AST : `ecrit_json`, aucune `print` ; un JSON à caractères cyrilliques et chinois relu depuis un tampon cp1252 strict (témoin : `print("Привет")` y lève `UnicodeEncodeError`) |

Mesures : auto-test **224/224** (`148 → 224`, +76 contrôles). Mutants rejoués sur des copies dans le répertoire de travail (script de rejeu hors dépôt, seul le résultat est cité), restauration par copie et sha256 vérifié : **16 mutants (dont la contre-épreuve M11b), 16 rouges, 0 survivant** — `INSERT` retiré, `DECLARE` retiré, `UPDATE` ajouté, filtre retiré (61 échecs), `\b` retiré, `(?is)` → `(?s)`, `^\s*` → `^`, `sqlcmd` en lecteur, `ReadAllText` retiré, SQL collé à `-Command`, `Invoke-Expression` ajouté, deux SELECT refusés (M11), même refus sans le `try` (M11b), `ecrit_json` en cp1252, `ecrit_json` remplacé par `print` (répétition, puis plan).

Ce que cet addendum ne prouve pas : aucun changement de comportement de l'outil hors la remarque 4 (les remarques 1, 2 et 3 n'ajoutent que des contrôles) ; rien n'est joué contre une base ni derrière un vrai PowerShell ; `--json` écrit en UTF-8, la console qui l'affiche doit le décoder comme tel.

## 14. Addendum du 2026-12-25 — le corps des étapes d'écriture (grain P24-168)

Le §13 et le corps restent ce qu'ils étaient (journal daté). Le 2026-12-25, hors ligne (aucune base, aucun PowerShell réel), la contre-revue d'ai-01 de #2732 (c.8070393791) et le point de périmètre de web2 (c.8069765805) sont traités dans le seul outil et les deux commentaires de son job ; auto-test **224 → 440 contrôles** (`SELFTEST: 440/440 OK`, code 0).

Ce qui manquait : le filtre posé au §13 lit **le premier mot de chaque étape, pas ce que l'étape exécute** — une étape acceptée en tête atteignait le processus fils avec n'importe quelle seconde instruction — et il n'avait pas de contrôle direct : lui ajouter un mot absent des 53 refusés ne faisait rien rougir.

| Point | Ce qui manquait (mesuré par ai-01) | Correctif | Contrôles |
|---|---|---|---|
| (a) le filtre | un cinquième mot accepté (`PRINT`, `DUMP`, `SP_EXECUTESQL`, `XP_CMDSHELL`) laissait l'auto-test vert | aucun changement de comportement : `tete_etape` lit le motif compilé `_RE_TETE_ETAPE`, bâti sur les quatre mots de `_MOTS_TETE_ETAPE` | le motif relu accepte exactement `INSERT`, `SELECT`, `DELETE`, `DECLARE` ; 60 mots refusés un par un (les 53 du §13 et 7 autres), la liste s'auto-contrôle ; 14 formes refusées (suffixes, préfixes, lot vide, blancs seuls, `;`, parenthèse, deux commentaires, BOM, chaîne) ; par AST, `tete_etape` ne compile aucun motif |
| (b) l'interpolation | la garde d'interpolation n'avait aucun témoin : retirée, ou son seuil porté de 4 à 40, l'auto-test restait vert | aucun changement de code | une valeur liée de 4 caractères (le seuil), puis de 10, écrite dans le SQL : refusée, sans fils ; témoins de l'autre côté : 3 caractères, la même valeur de 4 caractères liée par paramètre, un nombre et une valeur nulle liés atteignent le fils |
| (c) le corps | atteignaient le fils : un `DECLARE` suivi de SQL dynamique, `SELECT 1; DROP TABLE t;`, `SELECT * INTO …`, un `INSERT` suivi d'un `UPDATE` sans point-virgule, un `DELETE` sans `WHERE` | `verifie_etapes_ecriture` aiguille : une étape qui ouvre par `SELECT` passe la garde des lectures du §12, entière ; toute autre passe `verifie_ecriture_seule`, jeton par jeton — l'une et l'autre avant tout processus fils | les mots des étapes d'écriture = ceux des deux lots réels, ni plus ni moins ; leurs têtes d'instruction, leurs signes, leurs blancs, ni plus ni moins ; les cinq textes refusés, sans fils ; 36 paires refus / témoin ; 19 caractères refusés ; les deux lots réels et les 6 lectures de contrôle atteignent le fils |
| (d) `mode` | transmis tel quel au fils, sans contrôle côté Python | `run_ecriture` refuse un `mode` qui n'est ni `rollback` ni `commit` | 6 refusés (`Commit`, `COMMIT`, `commit` suivi d'une espace, une espace puis `commit`, chaîne vide, `None`), sans fils ; `commit` et `rollback` atteignent le fils avec leur mode ; par AST, ce refus est la première instruction de `run_ecriture` et l'appel à la garde des étapes la seconde |

Les cinq textes, tels que l'auto-test les écrit, et le refus lu par une sonde hors ligne sur la même garde (aucun fils appelé) :

- `DECLARE @s nvarchar(4000); SET @s = 'DROP TABLE TsDynDataValue'; EXEC (@s);` — mot hors des deux lots d'écriture : `nvarchar` ;
- `SELECT 1; DROP TABLE t;` — mot hors des lectures de l'outil : `DROP` ;
- `SELECT * INTO TsDynDataEntity FROM TsDynDataEntity;` — mot hors des lectures de l'outil : `INTO` ;
- `INSERT INTO TsDynDataValue (EntityId, AttributeId, Value) VALUES (1, 2, 'x') UPDATE TsDynDataValue SET Value = 'y'` — mot hors des deux lots d'écriture : `UPDATE` ;
- `DELETE FROM TsDynDataValue;` — `DELETE` sans `WHERE` hors parenthèses.

**La garde du corps** (`verifique_ecriture_seule`). Hors des chaînes `'…'`, elle n'accepte que ce que portent les deux lots : l'espace et la fin de ligne, 9 signes (`( ) , ; < = > [ ]`), des nombres entiers et **60 mots** (mesuré : 24 mots T-SQL, `@@ROWCOUNT`, 7 tables, 28 colonnes et alias). Elle refuse : un mot, un signe ou un blanc hors de cet alphabet ; `INTO` ailleurs que juste après `INSERT` ; une variable ni déclarée avant son emploi (à casse identique) ni liée par paramètre ; une autre variable système que `@@ROWCOUNT` ; une instruction vide ou qui n'ouvre pas par un des sept mots des deux lots (`DECLARE`, `INSERT`, `SET`, `IF`, `SELECT`, `DELETE`, `END`) ; **un `DELETE` qu'aucun `WHERE` hors parenthèses ne suit avant la fin de son instruction**, derrière `IF`, `BEGIN` ou `END` compris ; des parenthèses non équilibrées ; un lot vide. Un refus n'est jamais avalé : la garde des étapes le rend sous la forme `REFUS: etape d'ecriture inattendue (<label>): <raison>`.

Les **36 paires refus / témoin** : le témoin est le même texte sans l'élément refusé, et il atteint le fils. Outre les cinq textes : `INTO` ailleurs que juste après `INSERT` ; un `DELETE` sans `WHERE` derrière un point-virgule, derrière un `IF`, dans un bloc `BEGIN END`, après la fin d'un bloc, ou dont le seul `WHERE` est entre parenthèses ; une parenthèse non fermée ; `UPDATE`, `DROP`, `EXEC`, `TRUNCATE` après un point-virgule, et `PRINT`, `DUMP`, `SP_EXECUTESQL`, `XP_CMDSHELL` dans le corps ; un mot collé à un nombre ; les variables (non déclarée, d'une autre casse, déclarée après son emploi, employée à sa propre déclaration, employée par la déclaration d'une autre) ; une variable système autre que `@@ROWCOUNT` ; un `@` isolé ; cinq instructions qui n'ouvrent pas par un des sept mots ; une instruction vide en tête et en fin ; un lot sans mot.

**Ce qui change pour l'outil.** Le comportement est plus sévère, et seulement cela. Sont refusés maintenant, sans processus fils, des textes qui passaient : une étape d'écriture qui porte un retour chariot, une tabulation, une espace insécable (détail d'ai-01), un commentaire, un `*`, un signe d'opération, un point, des guillemets doubles, une lettre hors ASCII hors chaîne ; une variable employée sans être déclarée ; un `DELETE` sans `WHERE` même derrière `IF` ; un `mode` autre que `rollback` ou `commit` (détail d'ai-01). Le lot de création, l'écrivain et le lecteur PowerShell ne changent pas ; le lot de retour arrière, sorti de `main` sous forme de fonction `lot_retour_arriere(eid, tx)`, est **identique octet à octet** à l'expression d'avant sur 6 paires d'arguments.

Mesures : auto-test **440/440** (`224 → 440` : 217 noms de contrôles ajoutés, 1 remplacé). Dans le bloc P24-168 : (a) 81 ; (b) 5 ; (c) 98 (les deux lots réels et les 6 lectures de contrôle, 36 paires, 19 caractères, 2 appels directs de la garde) ; (d) 8 ; 3 chemins d'écriture de `main` de bout en bout (`retour-arriere --appliquer`, `repetition`, `repetition --commit`, enfants factices) ; 11 épingles (vocabulaire, têtes, signes, blancs, rang du refus de `mode`, rang de la garde des étapes, garde d'interpolation, aiguillage, trois fonctions qui n'atteignent ni la base ni un fils). Dans le bloc du §13 : 10 contrôles de plus (7 mots refusés en tête, la liste s'auto-contrôle, l'espace insécable refusée, la tabulation séparée des espaces) et le nom remplacé. **Banc de mutants, sur une copie hors de tout dépôt (script hors dépôt, seul le résultat est cité) : 65 mutants joués, 65 rouges, 0 survivant** ; témoin vert en place et sur la copie (440/440 deux fois) ; le banc rend 1 sans jouer de mutant dès que le témoin n'est pas vert des deux côtés ; contrôle du banc : un mutant sans effet (un message de refus changé) est vu survivre, et le banc rend 1. Les **six survivants d'ai-01** sont rouges par les contrôles qui les visent : un cinquième mot accepté par l'épingle du motif et par son refus direct ; la garde d'interpolation retirée par ses deux contrôles et par son épingle ; son seuil porté de 4 à 40 par le contrôle « 4 caractères, au seuil ». Les autres : 18 de régression (les 15 mutants rejouables du §13 — la contre-épreuve M11b mute l'auto-test lui-même, elle n'est pas rejouée —, et trois d'ai-01 : `^.*?`, `DELETE` retiré, l'écrivain valide par défaut) ; 35 de la garde du corps (20 règles, 8 autres mots ajoutés au vocabulaire, 1 mot ajouté au vocabulaire et aux têtes à la fois, 4 sur les signes et les blancs du tokenizeur, 2 sur la lecture des blancs) ; 2 de l'aiguillage des étapes ; 4 de `mode`. Contrat CI : `458-p24-97-insert.py check` VERT, sa suite 15 tests, code 0. Une ligne `ECHEC:` porte désormais la ligne source de son contrôle.

Ce que cet addendum ne prouve pas : rien n'est joué contre une base ni derrière un vrai PowerShell. La garde reste lexicale — **elle borne l'alphabet d'une étape d'écriture, pas son sens** : mesuré par la sonde hors ligne, quatre textes écrits avec le seul vocabulaire des deux lots sont acceptés par la garde des étapes (`DELETE FROM TsDynDataValue WHERE EntityId IS NOT NULL;`, `DELETE FROM TsDynDataValue WHERE EntityId <> 0;`, `DELETE FROM TsDynDataEntity WHERE 1 = 1;`, `INSERT INTO TsDynDataValue (EntityId) SELECT EntityId FROM TsDynDataEntity;`), et `CAST`, mot du seul lot de création, est accepté dans une étape de retour arrière : la garde ne sait pas de quel lot l'étape vient, pas plus que la garde des lectures pour les huit lectures. `repetition --commit` reste non assigné (décision d'ai-01) ; ce qu'il faudrait de plus pour l'assigner — une forme par instruction, ou un plan signé — n'est pas traité ici. Enfin, une règle « parenthèse fermante sans ouvrante » a été retirée pendant le banc : le mutant qui la retirait survivait, la règle du `WHERE` et l'équilibre final la couvrent.

## 15. Addendum du 2026-12-25 — la revue de NanoClaw sur #2742 (grain P24-168, suite)

La revue structurelle de NanoClaw du 25/12 à 22:46Z (tête `af6c67ac`, commentaire `6510788165`, state `COMMENTED` — un commentaire, pas une décision) porte un P2 et deux P3. Les trois sont **mesurés** par moi sur le fichier de la tête, hors ligne, avant toute correction, puis corrigés dans l'outil.

**P2-1 — « aucun `DELETE` sans `WHERE` hors parenthèses » : la règle ne lisait que le fragment.** Le `WHERE` d'une instruction suivante satisfait le `DELETE` précédent : `DELETE FROM TsDynDataEntity SELECT 1 WHERE 1 = 1;` était **accepté** (mesuré). Le `;` n'est pas nécessaire entre deux instructions T-SQL, et la garde ne voyait l'ouverture que sur le premier mot du fragment. La promesse du §14 (« avant la fin de son instruction ») n'était pas tenue.

Correction : deux lignes avant `if maj == "DELETE":` — si un `DELETE` attend encore son `WHERE` et qu'un mot de tête d'instruction arrive à profondeur 0, le lot est refusé (« instruction ouverte avant le WHERE d'un DELETE »). Le `WHERE` d'une instruction suivante ne compte plus. La docstring du module et celle de `verifie_ecriture_seule` énoncent la règle telle qu'elle est désormais tenue.

**P3-1 — « parenthèses équilibrées » n'était qu'un solde de fin de lot.** `INSERT INTO TsDynDataValue (EntityId) VALUES (1) ) (;` était **accepté** : une fermante de trop, puis une ouvrante de trop ; le solde de fin est nul. Correction : une fermante de trop est refusée **là où elle survient** (`profondeur < 0`, dans la boucle) ; le contrôle de fin ne garde plus que le cas « ouvrante jamais fermée ».

**P3-2 — la condition `profondeur == 0` de la déclaration n'était fixée par aucun contrôle.** Correction : un contrôle neuf — `DECLARE @a int = (SELECT 1, @b); SET @b = 1;` est refusé (variable ni déclarée ni liée), son témoin `DECLARE @a int = (SELECT 1); SET @a = 1;` est accepté.

Mesures, après correction : auto-test **440 → 450 contrôles** (`SELFTEST: 450/450 OK`, code 0) — dix contrôles ajoutés, cinq paires refus / témoin. Mutants joués sur des **copies** du fichier corrigé : trois rouges — le refus du `DELETE` ouvert retiré (rouge par les trois paires du `DELETE` suivi d'une autre instruction), le refus de la fermante de trop retiré (rouge par la paire « une fermante de trop, puis une ouvrante de trop »), la déclaration sans la condition de profondeur (rouge par la paire « une variable déclarée dans une parenthèse »). Le quatrième, celui du contrôle final (`profondeur != 0` → `profondeur > 0`), **reste vert** : ce n'est plus un mutant qui ouvre une faille, c'est un **mutant équivalent** — le refus dans la boucle rend impossible une profondeur négative, donc `!= 0` et `> 0` se confondent ; mesuré sur un corpus de 24 textes, **0 écart de verdict** entre la garde saine et le mutant.

La dernière phrase du §14 — « une règle "parenthèse fermante sans ouvrante" a été retirée pendant le banc : le mutant qui la retirait survivait, la règle du `WHERE` et l'équilibre final la couvrent » — **n'est plus exacte** : la règle est rétablie le 25/12, et c'est elle qui couvre aujourd'hui le mutant que le §14 croyait couvert par autre chose. Le §14 reste le journal daté de son propre jour ; ses chiffres (440, 36 paires) sont ceux de ce jour-là.
