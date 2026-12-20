# #2579 — T4 : le relevé en lecture seule des propositions et des votes de l'app 60

Date : 2026-12-20 · Lane : `myia-po-2024:Argumentum` · Issue : #2579 (T4 du plan
[P24-114](2457-p24-114-plan-increment-2026-12-10.md), §4 et §5.3) · En amont : #2580 (les deux types
posés), [P24-78](2457-p24-78-proposition-pr-2026-12-08.md) (l'outil « proposition → PR ») · En aval :
#2582 (les blocs sur le site), #2583 (retour à l'auteur d'une proposition refusée).

## Ce qui change

- `tools/2579-releve-propositions-votes.py` (1 118 lignes, sha256 `8bf65503…d60f8`) : le relevé. Deux
  sous-commandes et un autotest. Il n'ouvre aucune connexion et n'écrit rien d'autre que le fichier
  qu'on lui nomme.
  - `sql` imprime des `SELECT` seuls, à faire jouer par un opérateur autorisé sur la base de l'app 60.
  - `export` relit les rowsets enregistrés par cet opérateur et écrit `propositions.jsonl`, une ligne
    par proposition, au format d'entrée de P24-78.
  - `--self-test` : 42 contrôles nommés sur un jeu fictif.
- `tools/test_2579-releve-propositions-votes.py` (471 lignes, sha256 `eb703e7e…bf33a`) : le banc — 6
  vérifications, 37 mutants, un bout à bout sur les CSV réels du dépôt.
- `.github/workflows/python-tools-tests.yml` : le job `t4-releve-propositions-votes-bench` (slot `de`),
  trois pas — le banc, son bilan épinglé, un contrôle inverse.

Aucun CSV, aucun site, aucune base n'est touché.

## La sous-commande `sql` — des `SELECT` seuls, déroulés depuis ce qui est vu

```console
python -I tools/2579-releve-propositions-votes.py sql --only columns --dialect tsql
python -I tools/2579-releve-propositions-votes.py sql --columns-json columns.jsonl
python -I tools/2579-releve-propositions-votes.py sql --columns-json columns.jsonl --types-json types.jsonl --attributes-json attributes.jsonl
```

Trois étapes, chacune nourrie par la précédente — un `--columns-json` absent ne permet que la première,
et la sortie est 2 avec un refus qui nomme l'argument manquant :

1. **`columns`** : les colonnes des six tables EAV (`TsDynDataContentType`, `TsDynDataAttribute`,
   `TsDynDataEntity`, `TsDynDataValue`, `TsDynDataValueDimension`, `TsDynDataRelationship`).
2. **`types` et `attributes`** : générés seulement si chaque colonne requise est dans ce qui a été vu ;
   sinon refus, sortie 2, qui nomme `Table.Colonne`.
3. **`values` et `relationships`** : générés seulement si les deux types posés portent chaque champ
   exigé, avec le type d'attribut attendu (#2580) ; sinon refus, sortie 2, qui nomme le champ.

Chaque texte produit repasse la garde des instructions de P23-69 (`2457-p23-69-app60-schema.py`, chargé
par chemin) : un seul `SELECT` par bloc, rien d'autre. Conséquence que le lecteur des requêtes doit
savoir : cette garde n'admet ni `-`, ni `<>`, ni `>=` ; les requêtes disent `IS NULL`, `NOT EXISTS`,
`IN`.

Le jeu fictif de l'autotest et du banc est une base SQLite en mémoire, **jouée par les requêtes telles
que l'outil les imprime** (porte des colonnes et garde traversées). C'est le rôle du dialecte
`--dialect sqlite`, témoin seulement : `e.EntityGuid` à la place de `CONVERT(nvarchar(64),
e.EntityGuid)`, et les colonnes lues dans `sqlite_master` et `pragma_table_info`. Le `tsql` est imprimé
et relu par la garde ; il n'a **jamais été exécuté** (section *Non vérifié*).

## La sous-commande `export` — des lignes de base au fichier d'entrée de P24-78

```console
python -I tools/2579-releve-propositions-votes.py export --dir <dossier des rowsets> [--out propositions.jsonl]
```

- Le dossier porte quatre rowsets JSONL — `types`, `attributes`, `values`, `relationships` —, une
  ligne par rangée, objet JSON dont les clés sont les alias des requêtes. Un fichier manquant : sortie 2.
- `--out` ne peut pas être une des entrées (sortie 2, « l'écraserait ») ; défaut :
  `propositions.jsonl` dans le dossier.
- Le fichier de sortie est de l'UTF-8 sans BOM, des fins de ligne LF, une ligne JSON par proposition.
- Les clés : les six champs obligatoires de P24-78 (`dataset`, `pk`, `column`, `current_value`,
  `proposed_value`, `reason`), puis `state`, `votes`, et `author` quand l'entité le porte ; deux
  champs de trace, que P24-78 ignore : `votes_against` (nombre de votants « contre » distincts) et
  `proposal_id` (le GUID de l'entité). Aucun champ hors les six n'est obligatoire pour `plan`.
- Un champ exigé qui manque **sur une proposition exportée** (pas seulement sur le type) : refus,
  sortie 2, qui nomme le champ, et rien n'est écrit. Deux valeurs pour un même (entité, attribut) :
  refus, sortie 2. Des entités annoncées par `types` pour un type, et aucune vue pour ce type dans
  `values` : refus (« relevé aveugle ») — un 0 n'est une absence que si l'instrument voyait un 1.

Le rapport (sortie standard) dit ce qui a été lu, exporté et écarté. Jeu fictif sain :

```text
RELEVE #2579 -- export (app 60)
  types : ChangeProposal 6 entite(s) vivante(s) ; Vote 25 entite(s) vivante(s)
  valeurs vues : ChangeProposal 6 entite(s) ; Vote 25 entite(s)
  propositions : 6 lue(s) ; 3 exportee(s) ; 3 non exportee(s) [(absent)=1, closed=1, pr-open=1]
  votes : 25 entite(s) ; 24 lien(s) lu(s) ; pour=15, contre=1, contradictoire=1 ; hors echelle=1, sans votant=1, orphelin=2, sans lien=1, vote inconnu=1
  lignes ecrites : 3
  ecrit : <dossier>\propositions.jsonl (3 ligne(s))
```

Les identités de votant ne sont ni dans le fichier ni dans le rapport : des comptes. Les JSONL bruts
restent sur le siège de lecture.

## Les règles, leur cas nommé et leur mutant

Chaque ligne : la règle (plan P24-114 §5.3 et issue #2579), le contrôle **nommé** de l'autotest qui la
joue, le(s) mutant(s) du banc qui meurt avec elle. Sauf mention, le tueur est la vérification
`export_sain` du banc.

| Règle | Cas nommé de l'autotest | Mutant(s) tué(s) |
|---|---|---|
| Seules `open` et `threshold-reached` sont exportées | « sain : seule open ou threshold-reached exportee — pr-open, closed, sans etat absentes » | `etats-pr-open-admis`, `etats-threshold-retire`, `filtre-etat-off` |
| `votes` se calcule, jamais un compteur stocké | « sain : compteur stocke (Votes=99 / 10 / 40) ignore — votes calcules depuis les lignes de vote » | `compteur-stocke` |
| Un votant compte une fois par proposition ; deux votes ne franchissent pas le seuil | « sain : un votant qui vote deux fois ne compte qu'une fois (alice, 2 lignes) : votes=5 », « sain : un votant compte deux fois ne franchit pas le seuil (5 lignes, 4 votants distincts -> votes 4) » | `votant-distinct-off` |
| Échelle +1 / −1 (décision owner D1), `votes` = nombre de « pour » | « echelle nommee : VOTE_POUR=+1, VOTE_CONTRE=-1 », « echelle : '1', '+1', '1.0', 1 -> pour ; … » | `vote-pour`, `vote-contre`, `echelle-booleen` (les trois par `echelle` ; les deux premiers aussi par `export_sain`), `contre-compte-pour`, `contradictoire-compte` |
| Aucune identité de votant dans ce qui voyage | « sain : aucune identite de votant dans le fichier ni dans le rapport (des comptes, pas des listes) » | `fuite-votants` |
| Une base sans proposition : « 0 proposition » et le compte des deux types | « base vide : 0 proposition ET nombre d'entites des deux types » | `rapport-0-proposition`, `ecrit-ligne-vide` (par `rapport_vide`), `rapport-entites` |
| Refus en nommant un champ qui manque sur le type posé | « garde des champs : Reason absente du type pose ChangeProposal -> refus qui nomme Reason » | `gate-champs-off`, `gate-champs-supprime`, `gate-champs-type-off`, `type-absent-off` (par `sql`) |
| Champ exigé absent sur une proposition exportée | « champ exige absent sur une proposition exportee (Reason de P1) -> Refus qui nomme Reason » | `champ-manquant-off` (par `refus`) |
| Des `SELECT` seuls (garde P23-69) | « garde des instructions : deux instructions refusees (garde P23-69) » | `garde-instructions-off` (par `sql`) |
| Déroulés depuis les colonnes vues | « garde des colonnes : TsDynDataRelationship.ChildEntityId absente -> refus qui la nomme » | `gate-colonnes-off` (par `sql`) |
| Sens du lien `Vote.Proposal` : parent = vote, enfant = proposition | « lien Vote.Proposal : ParentEntityId = vote, ChildEntityId = proposition ; l'inverse ne compte rien » | `lien-inverse` |
| Les six champs du contrat, chacun à sa place | « sain : P1 porte les six champs du contrat + state + votes + author + trace » | `champs-inverses`, `trace-off`, `against-off`, `author-forcent` |
| Entités supprimées et valeurs dimensionnées écartées | « sain : lignes pour=15, contre=1 et entite supprimee / News / valeur dimensionnee ecartees » | `supprime-off`, `dimension-off` |
| Anomalies comptées et nommées | « sain : anomalies comptees (hors echelle=1, sans votant=1, orphelin=2, sans lien=1, vote inconnu=1) » | `hors-echelle-compte`, `sans-votant-compte`, `orphelin-compte` |
| Valeur multiple pour un (entité, attribut) | « valeur multiple sur (entite, attribut) -> Refus qui nomme l'attribut » | `champ-multiple-off` (par `refus`) |
| Un 0 n'est une absence que si l'instrument voyait un 1 | « base annoncee garnie mais values.jsonl vide -> refus » | `aveugle-off` (par `refus`) |
| Sortie UTF-8 sans BOM, LF | « CLI export : fichier UTF-8 sans BOM, LF seuls, une ligne JSON par proposition, termine par LF » | `out-crlf`, `out-bom` (par `sortie`) |
| `--out` n'écrase pas une entrée ; une entrée manquante refuse | « CLI export --out sur une entree : code 2, refus (l'ecraserait) », « CLI export sans types.jsonl : code 2, refus nomme types.jsonl » | `out-ecrase-off`, `fichier-manquant-off` (par `refus`) |

37 mutants, aucun orphelin et aucun doublon de rôle : le banc refuse de démarrer si un mutant n'a pas
de vérification ou l'inverse (`assert sorted(MUT) == sorted(set(sum(LIAISON.values(), [])))`).

## Mesures (reproductibles)

| Fait | Nature | Valeur | Commande |
|---|---|---|---|
| Autotest de l'outil | mesuré | `AUTOTEST: PASS (42 controles, 0 rouges)`, sortie 0 (Windows, Python 3.13.16) | `python -I -X utf8 tools/2579-releve-propositions-votes.py --self-test` |
| Banc, hôte Windows | mesuré | `BANC: 45/45 assertions OK, 6 verifications, mutants tues 37/37, non distinguables 0` ; `BOUT A BOUT: PASS` ; sortie 0 | `python -I -X utf8 tools/test_2579-releve-propositions-votes.py` |
| Banc, hôte Linux | mesuré | ligne de bilan identique, sortie 0 (Ubuntu 24.04.3 LTS sous WSL, Python 3.12.3) | idem |
| Les 45 couples | dérivé | 6 vérifications vertes sur l'outil sain + 39 couples mutant × vérification (37 mutants, deux tués deux fois) | lecture du journal du banc |
| Bout à bout, propositions exportées | mesuré | 3 (`pk` 0, 1, 2 de `Fallacies`, colonne `text_fr`), 5 « pour » chacune ; P24-78 en essai à blanc : sortie 0, 3 cellules, « essai a blanc : aucun fichier modifie » | journal du banc, ligne `BOUT A BOUT` |
| Empreintes des 4 CSV du dépôt avant et après l'essai à blanc | mesuré | identiques (sha256, comparées par le banc) | idem |
| Cellules réelles visées par le jeu fictif | mesuré | `PK` 0 : `Argument fallacieux` (19 car.) ; `PK` 1 : `Insuffisance` (12) ; `PK` 2 : `Argument bâclé` (14) | `python -I -X utf8 tools/2457-p24-78-proposition-pr.py --propositions <fichier> --repo . --min-votes 5` |
| `plan` de P24-78 sur le fichier produit | mesuré | 1 plan (`Fallacies`), 3 changements, avec et sans les deux champs de trace | idem, puis `plan(load_proposals(f), depot, 5, set())` dans le banc |
| Les trois pas du job CI, texte extrait du YAML, rejoué sous Git Bash (Windows) puis sous bash Linux (WSL) | mesuré | 3 pas à 0 des deux fois | les pas du job `t4-releve-propositions-votes-bench`, joués tels quels depuis la racine du dépôt |
| Contrôle inverse : banc affaibli (la vérification `export_sain` ne regarde plus `proposal_id`) | mesuré | `FAIL mutant trace-off : SURVIT a export_sain`, un seul survivant, `BANC: 44/45 … 36/37`, banc affaibli sortie 1, bout à bout reste `PASS` | idem, troisième pas du job |
| Placement du job et de la ligne d'index | mesuré | `check : VERT` | `python -I tools/458-p24-97-insert.py check docs/dnn/README.md .github/workflows/python-tools-tests.yml` |

Dans les lignes du banc, les `|` de la ligne de bilan sont remplacés par des virgules, pour tenir
dans le tableau. Les `current_value` du jeu fictif sont celles du CSV, et le bout à bout le vérifie :
`plan` refuse une proposition dont `current_value` n'est pas celle du CSV, signe pour signe.

## Gardes et témoins

- **Un mutant n'est crédité tué que par une vérification verte sur l'outil sain** : une vérification
  rouge sur l'outil sain rend les mutants qu'elle devait tuer « non concluants » (ligne `INFO`), et
  le banc sort 1.
- **Aucun mutant de ce banc ne dépend de l'hôte.** Les deux mutants de fin de ligne (`out-crlf`,
  `out-bom`) mutent l'appel d'ouverture du fichier de sortie, pas une lecture de `os.linesep` : ils
  meurent sous Windows et sous Linux. Le pas de bilan du job exige donc exactement 0 non distinguable —
  un banc qui en déclarerait un jour ne passerait plus sans qu'on le décide.
- **Bilan épinglé, planchers et pas comptes** : le deuxième pas du job lit la ligne `BANC:` du journal
  (jamais un compte écrit par le banc), exige sa forme, tous les couples OK, au moins 6 vérifications,
  au moins 37 mutants déclarés dont 37 tués, le bout à bout `PASS`, aucune ligne `FAIL` ni `INFO`.
  Un mutant ou une vérification ajouté au banc ne rougit pas le job ; un banc qui s'effondre, si.
- **Contrôle inverse** (troisième pas) : le banc est joué depuis une copie affaiblie, hors du dépôt —
  source lue sur stdin, sa première ligne fixe `__file__` sur le vrai banc pour que ses chemins
  résolvent vers `tools/` et les CSV réels. La vérification `export_sain` y perd son seul regard sur
  `proposal_id` : l'outil sain reste vert, `trace-off` survit. Le pas exige que le banc le nomme,
  sorte 1, nomme un seul survivant et garde le bout à bout vert. L'ancre de l'affaiblissement doit
  se trouver une fois exactement dans la copie : une ancre qui a bougé ne laisse pas un témoin vert.
- **Deux défauts de l'autotest, trouvés en le faisant tourner** : le jeu « base vide » ne portait
  aucun type et le cas refusait « type pose absent » là où il attendait « 0 proposition » — le jeu a
  gagné un schéma sans données ; et la chasse aux identités de votant voyait `ivan` dans le mot
  `vivante` — elle compare des jetons maintenant, et non des sous-chaînes.

## Ce que web2 joue (critère 4 de l'issue)

Sur le siège de lecture, en lecture seule, base de l'app 60 de production :

1. `sql --only columns --dialect tsql`, jouer, enregistrer `columns.jsonl` ;
2. `sql --columns-json columns.jsonl`, jouer les deux blocs, enregistrer `types.jsonl` et
   `attributes.jsonl` ;
3. `sql --columns-json columns.jsonl --types-json types.jsonl --attributes-json attributes.jsonl`,
   jouer les deux blocs, enregistrer `values.jsonl` et `relationships.jsonl` ;
4. `export --dir <dossier>` ; seul `propositions.jsonl` change de siège.

Publier sur #2457 le rapport d'export et l'empreinte de l'outil :
`git rev-parse origin/master:tools/2579-releve-propositions-votes.py`. Sur une base sans proposition,
attendu : « 0 proposition » et les comptes d'entités des deux types.

## Non vérifié

- **Le T-SQL n'a jamais été exécuté** contre une base 2sxc : il est imprimé, relu par la garde, et
  joué sur SQLite par le témoin. Les noms de colonnes d'`INFORMATION_SCHEMA` utilisés (`TABLE_NAME`,
  `COLUMN_NAME`, `DATA_TYPE`, `ORDINAL_POSITION`, `IS_NULLABLE`) ne sont pas mesurés sur la base servie.
- **Le sens de `TsDynDataRelationship`** (parent = l'entité qui porte le champ) est lu dans le dépôt
  (P23-97, `docs/dnn-localization/2471-w271-anatomie-entite-news-servie-2026-12-13.md`), non mesuré
  sur la base. Un sens inverse donnerait 0 vote partout — le mutant `lien-inverse` montre le cas.
- **La forme de `Value` pour un vote** telle que la base la rend : la conversion accepte `1`, `1.0`,
  `'1'`, `'+1'`, `'1.0'` (idem en négatif) ; toute autre valeur est comptée « hors échelle », dans le
  rapport, sans arrêter l'export.
- **La réserve P24-114 §5.2** (P24-78 n'écrit pas dans un enregistrement de plusieurs lignes
  physiques ; correctif #2578 en cours) : le relevé ne lit pas le CSV et exporterait une telle
  proposition ; c'est P24-78 qui ne l'écrit pas. Le banc n'en joue aucun cas.
- **Aucune base ne porte de proposition aujourd'hui** (rapporté : mesuré par P24-114 le 2026-12-10,
  non re-mesuré ici) : le premier relevé de production doit rendre « 0 proposition » ; un autre
  résultat serait une découverte à qualifier avant toute PR.
