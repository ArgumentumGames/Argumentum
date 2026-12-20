# #2579 — T4 : le relevé en lecture seule des propositions et des votes de l'app 60

Date : 2026-12-20 · Lane : `myia-po-2024:Argumentum` · Issue : #2579 (T4 du plan
[P24-114](2457-p24-114-plan-increment-2026-12-10.md), §4 et §5.3) · En amont : #2580 (les deux types
posés), [P24-78](2457-p24-78-proposition-pr-2026-12-08.md) (l'outil « proposition → PR ») · En aval :
#2582 (les blocs sur le site), #2583 (retour à l'auteur d'une proposition refusée).

## Ce qui change

- `tools/2579-releve-propositions-votes.py` (1 278 lignes, sha256 du blob `40da048a…8f3d` ; 1 118 lignes
  et `8bf65503…d60f8` à l'ouverture de la PR) : le relevé. Deux sous-commandes et un autotest. Il
  n'ouvre aucune connexion et n'écrit rien d'autre que le fichier qu'on lui nomme.
  - `sql` imprime des `SELECT` seuls, à faire jouer par un opérateur autorisé sur la base de l'app 60.
  - `export` relit les rowsets enregistrés par cet opérateur et écrit `propositions.jsonl`, une ligne
    par proposition, au format d'entrée de P24-78.
  - `--self-test` : 53 contrôles nommés sur un jeu fictif (42 à l'ouverture).
- `tools/test_2579-releve-propositions-votes.py` (636 lignes, sha256 du blob `f42675c3…e81e` ; 471 lignes et
  `eb703e7e…bf33a` à l'ouverture) : le banc — 8 vérifications, 52 mutants, un bout à bout sur les CSV
  réels du dépôt (6 et 37 à l'ouverture).
- `.github/workflows/python-tools-tests.yml` : le job `t4-releve-propositions-votes-bench` (slot `de`),
  trois pas — le banc, son bilan épinglé, un contrôle inverse. **Inchangé** depuis l'ouverture : ses
  planchers (6 vérifications, 37 mutants) restent des planchers, son ancre de contrôle inverse est
  intacte.

Aucun CSV, aucun site, aucune base n'est touché.

## Revue du 20/12 (NanoClaw) et ce qui en a été tiré

La revue formelle de la PR ([#2649](https://github.com/ArgumentumGames/Argumentum/pull/2649), 09:45Z,
`VERDICT: CONCERNS — 0 P1 / 1 P2 / 3 P3`) a rejoué l'outil et le banc verts sur son siège, puis joué
quatre cas de relevé partiel. Chacun est repris ci-dessous : le défaut **mesuré par la revue**, le
correctif, et le contrôle qui le joue désormais.

| Point | Défaut mesuré par la revue | Correctif | Contrôle |
|---|---|---|---|
| **P2 — relevé partiel silencieux** | `values.jsonl` moins 3 bulletins sur 25 : `votes` de la proposition 1 tombe de 5 à 2, aucune ligne ne le dit (le rapport imprimait « 25 vivantes » à côté de « 22 vues » sans les comparer). `relationships.jsonl` moins 3 liens : même chute, seule trace `sans lien=4`. `values.jsonl` moins les deux premières propositions : elles quittent l'export (`orphelin=18`), une proposition au-dessus du seuil disparaît sans refus. Le bulletin « contre » d'un votant contradictoire sans son `Voter` : le votant compte « pour » (5 → 6). | Un bloc `ECART` **en tête du rapport** : une ligne par type quand `values.jsonl` ne montre pas ce que `types.jsonl` annonce (avec le sens : « n non vue(s) » ou « n de trop »), une ligne pour chaque vote sans lien `Proposal`, chaque lien vers une proposition ou depuis un vote absent de `values.jsonl`, chaque bulletin sans votant ; puis un bilan `ecarts : n (…)`, ou `ecarts : aucun`. L'export **continue** (sortie 0) : un vote émis entre la requête `types` et la requête `values` donne un écart de bonne foi, qui ne doit pas refuser un relevé. Le refus « relevé aveugle » (0 ligne vue pour un type annoncé) reste. | banc `ecarts` (les quatre cas + le sens inverse) ; autotest « ecart : … » (3) ; mutants `ecart-type-off`, `ecart-type-un-sens`, `ecart-sans-lien-off`, `ecart-orphelin-off`, `ecart-vote-inconnu-off`, `ecart-sans-votant-off`, `ecart-lignes-off`, `ecart-bilan-off` |
| **P3-1 — grammaire du vote = celle de `float()`** | 19 formes jouées, 7 non annoncées comptaient « pour » : `1e0`, `01`, `١` (U+0661), `１` (U+FF11), `" 1 "`, `"1\n"`, `0.99999999999999999` ; `-1e0` comptait « contre ». | Grammaire **exacte** : un nombre JSON égal à +1 ou −1, lu en `decimal` exact (`parse_float` ; `0.99999999999999999` n'est plus arrondi à 1) ; ou une chaîne ASCII — espaces de bord ASCII ignorés, et annoncés — de la forme `[+-]?1` ou `[+-]?1.0…0`. Tout le reste est « hors échelle ». | banc `echelle` ; autotest « echelle : … » (3) ; mutants `grammaire-large`, `json-flottant-arrondi` |
| **P3-2 — « un votant ne compte qu'une fois » = même chaîne après `strip()`** | 11 graphies d'un même nom (casse ×2, espace interne, NFC/NFD, U+200B, U+0131, U+0430, espace final, U+0645) → 10 votants. Un bulletin lié à deux propositions compte pour les deux (5 → 6), sans compteur dédié. | Clef du votant **normalisée** (NFC, blancs de bord retirés, blancs internes réduits, casse effacée) : « Alice », « ALICE », « Alice  Smith » font un votant. Deux compteurs au rapport : `graphies rapprochees` (graphies fusionnées) et `multi-cibles` (bulletins liés à plusieurs propositions). **Limite nommée** : les homoglyphes (lettre d'un autre alphabet, espace de largeur nulle) ne sont **pas** rapprochés — un `Voter` technique (identifiant) les éteindrait ; la pose #2580 le porte en `String`. | banc `votant` ; autotest « votant : … » (2) ; mutants `normalisation-off`, `graphies-off`, `multi-cibles-off` |
| **P3-3 — deux refus nommés sortaient 1** | `--out` sous un répertoire absent : `ERREUR : [Errno 2] …`, sortie 1 ; une ligne JSON invalide : message sans préfixe `REFUS:`, sortie 1 — alors que la docstring promet sortie 2. | Les deux sont des `Refusal` nommés : « répertoire parent introuvable » (vérifié **avant** toute écriture) et « JSON invalide » (ligne pointée), sortie 2. | banc `refus` ; autotest « CLI export … » (2) ; mutants `out-parent-off`, `json-invalide-exit-1` |

Les quatre cas de la revue sont joués **avec leurs chiffres** au banc (`c_ecarts`) : 5 → 2 et « 3 non
vue(s) » ; 5 → 2 et `sans lien=4` ; une seule ligne exportée et `orphelin=18` ; 5 → 6 et
`ECART Vote : 2 bulletin(s) sans votant`. La cinquième option de la revue (une requête de comptage
supplémentaire) n'est pas prise : le bloc d'écart dit la même chose sans nouvelles requêtes à jouer.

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
- **Tout autre écart entre ce que `types` annonce et ce que `values` / `relationships` montrent est
  nommé en tête du rapport** (lignes `ECART`, puis un bilan), **sans arrêter l'export** : un relevé
  partiel (rowset tronqué, vote émis entre deux requêtes, proposition supprimée dont le lien reste)
  ne passe plus en silence. Sur un relevé complet et cohérent : `ecarts : aucun`.
- Refus nommés, sortie 2, rien d'écrit : `--out` sous un répertoire absent (« répertoire parent
  introuvable »), une ligne JSON invalide dans un rowset (« JSON invalide », ligne pointée).
- **La forme d'un vote** (décision owner D1, grammaire exacte) : un nombre JSON égal à `+1` ou `-1`
  (lu en décimal exact : `1`, `1.0`, `1e0` ; jamais `0.99999999999999999`), ou une chaîne ASCII, espaces
  de bord ignorés, de la forme `[+-]?1` ou `[+-]?1.0…0` (`'1'`, `'+1'`, `'1.0'`, `'-1'`, `'-1.0'`,
  `'1.00'`). Tout le reste — `'01'`, `'1e0'`, `'1.'`, `'.1'`, `'1,0'`, `−1` (U+2212), un chiffre non
  ASCII — est compté « hors échelle », sans arrêter l'export.
- **« Un votant ne compte qu'une fois »** se lit sur une clef normalisée : Unicode NFC, blancs de bord
  retirés, blancs internes réduits à un espace, casse effacée. `Alice`, `ALICE`, ` alice `, `Élise` (NFC)
  et `Élise` (NFD) font un votant ; le rapport compte les `graphies rapprochees`. Un bulletin lié à
  plusieurs propositions compte pour chacune ; le rapport compte les `multi-cibles`. **Les homoglyphes ne
  sont pas rapprochés** (un `e` cyrillique, une espace de largeur nulle) : seul un `Voter` technique
  (identifiant) les éteindrait — voir *Non vérifié*.

Le rapport (sortie standard) dit ce qui a été lu, exporté et écarté. Jeu fictif sain — il porte **quatre
anomalies témoins par construction** (un vote sans lien, deux liens orphelins, un lien depuis un vote
inconnu, un bulletin sans votant), chacune nommée en tête :

```text
RELEVE #2579 -- export (app 60)
  ECART Vote : 1 entite(s) sans lien Proposal dans relationships.jsonl (vote enregistre sans sa relation, ou rowset relationships incomplet)
  ECART relations : 2 lien(s) vers une proposition absente de values.jsonl (proposition supprimee, ou rowset values incomplet)
  ECART relations : 1 lien(s) depuis un vote absent de values.jsonl (vote supprime, ou rowset values incomplet)
  ECART Vote : 1 bulletin(s) sans votant (attribut Voter vide ou absent dans values.jsonl)
  ecarts : 4 (un releve complet et coherent n en montre aucun)
  types : ChangeProposal 6 entite(s) vivante(s) ; Vote 25 entite(s) vivante(s)
  valeurs vues : ChangeProposal 6 entite(s) ; Vote 25 entite(s)
  propositions : 6 lue(s) ; 3 exportee(s) ; 3 non exportee(s) [(absent)=1, closed=1, pr-open=1]
  votes : 25 entite(s) ; 24 lien(s) lu(s) ; pour=15, contre=1, contradictoire=1 ; hors echelle=1, sans votant=1, orphelin=2, sans lien=1, vote inconnu=1 ; graphies rapprochees=0, multi-cibles=0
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
| Un relevé partiel ne passe pas en silence : chaque écart est nommé en tête, avec son sens | « ecart : le jeu sain nomme en tete ses quatre anomalies temoins (…), puis son bilan (4) », « ecart : releve partiel (3 bulletins de P1 absents de values.jsonl) exporte SANS refus ; l'ecart est nomme en tete (…) ; votes tombe de 5 a 2 », « ecart : types.jsonl qui annonce moins d'entites que values.jsonl n'en montre (24 pour 25) -> ecart nomme dans l'autre sens (1 de trop) », « CLI export base vide : « ecarts : aucun » en tete du rapport » | `ecart-type-off`, `ecart-type-un-sens`, `ecart-sans-lien-off` (par `ecarts`) ; `ecart-orphelin-off`, `ecart-vote-inconnu-off`, `ecart-sans-votant-off`, `ecart-lignes-off`, `ecart-bilan-off` (par `export_sain`) |
| La grammaire du vote est exacte, pas celle de `float()` ; un nombre JSON est lu en décimal exact | « echelle : la grammaire d'un vote n'est pas celle de float() — … », « echelle : un nombre JSON est lu en decimal exact — … », « echelle : la lecture JSONL rend un decimal exact — … » | `grammaire-large`, `json-flottant-arrondi` (par `echelle`) |
| Un votant = une clef normalisée ; les comptes du rapport le disent | « votant : cinq graphies d'un meme nom (NFC/NFD, casse, blancs) font UN votant — P3 passe de 5 a 1 ; graphies rapprochees=4 ; … », « votant : un bulletin lie a deux propositions compte pour chacune (P1 : 5 -> 6) et le rapport le compte (multi-cibles=1) » | `normalisation-off`, `graphies-off`, `multi-cibles-off` (par `votant`) |
| Un refus nommé sort 2, jamais 1 sans préfixe | « CLI export --out sous un repertoire absent : code 2, refus nomme (repertoire parent introuvable), rien d'ecrit », « CLI export avec une ligne JSON invalide dans values.jsonl : code 2, refus nomme (JSON invalide, ligne pointee), rien d'ecrit » | `out-parent-off`, `json-invalide-exit-1` (par `refus`) |
| Sortie UTF-8 sans BOM, LF | « CLI export : fichier UTF-8 sans BOM, LF seuls, une ligne JSON par proposition, termine par LF » | `out-crlf`, `out-bom` (par `sortie`) |
| `--out` n'écrase pas une entrée ; une entrée manquante refuse | « CLI export --out sur une entree : code 2, refus (l'ecraserait) », « CLI export sans types.jsonl : code 2, refus nomme types.jsonl » | `out-ecrase-off`, `fichier-manquant-off` (par `refus`) |

52 mutants, aucun orphelin et aucun doublon de rôle : le banc refuse de démarrer si un mutant n'a pas
de vérification ou l'inverse (`assert sorted(MUT) == sorted(set(sum(LIAISON.values(), [])))`).

## Mesures (reproductibles)

| Fait | Nature | Valeur | Commande |
|---|---|---|---|
| Autotest de l'outil | mesuré | `AUTOTEST: PASS (53 controles, 0 rouges)`, sortie 0 (Windows, Python 3.13.16) — 42 contrôles à l'ouverture de la PR | `python -I -X utf8 tools/2579-releve-propositions-votes.py --self-test` |
| Banc, hôte Windows | mesuré | `BANC: 62/62 assertions OK, 8 verifications, mutants tues 52/52, non distinguables 0` ; `BOUT A BOUT: PASS` ; sortie 0 (Git Bash, Python 3.13.16) | `python -I -X utf8 tools/test_2579-releve-propositions-votes.py` |
| Banc, hôte Linux | mesuré | ligne de bilan identique, sortie 0 (Ubuntu 24.04.3 LTS sous WSL, Python 3.12.3) | idem, via les trois pas du job (ci-dessous) |
| Les 62 couples | dérivé | 8 vérifications vertes sur l'outil sain + 54 couples mutant × vérification (52 mutants, deux tués deux fois : `vote-pour`, `vote-contre`) | lecture du journal du banc |
| Chaque mutant neuf meurt par l'assertion attendue | mesuré | 15 mutants joués un à un contre leur vérification liée, cause de mort relevée (ex. `ecart-type-un-sens` par le cas « 1 de trop » ; `json-flottant-arrondi` par la lecture `['1.0', '1.0', '1']` ; `json-invalide-exit-1` par un `SystemExit` hors de `main()`) | rejeu ciblé du banc, sur l'outil muté, relevé dans le journal du cycle |
| Les 15 mutants neufs contre l'autotest | mesuré | 15/15 rouges, chacun sur un contrôle nommé — **après** l'ajout d'un contrôle : `json-flottant-arrondi` survivait à l'autotest (aucun contrôle ne lisait un flottant JSON par `read_jsonl`) | `--self-test` sur des copies mutées de l'outil, hors du dépôt |
| Témoins d'inversion sur les vérifications nouvelles | mesuré | 3 affaiblissements du banc, chacun : outil sain vert, **un seul** survivant nommé (`ecart-type-un-sens : SURVIT a ecarts` ; `multi-cibles-off : SURVIT a votant` ; `grammaire-large : SURVIT a echelle`), `BANC: 61/62 … 51/52`, sortie 1, bout à bout `PASS` | copies affaiblies hors du dépôt, jouées comme le troisième pas du job |
| Les trois pas du job CI, texte extrait du YAML, rejoué sous Git Bash (Windows) puis sous bash Linux (WSL) | mesuré | 3 pas à 0 des deux fois ; `couples OK 62/62, verifications 8 (plancher 6), mutants declares 52 (plancher 37), tues 52 (plancher 37), non distinguables 0 (exactement 0)` ; contrôle inverse : `FAIL mutant trace-off : SURVIT a export_sain`, un seul survivant, exit 1 | les pas du job `t4-releve-propositions-votes-bench`, tels quels depuis la racine du dépôt — seuls les deux noms de journal (`banc.log`, `rouge.log`) sont réécrits vers `.tmp/` |
| Bout à bout, propositions exportées | mesuré | 3 (`pk` 0, 1, 2 de `Fallacies`, colonne `text_fr`), 5 « pour » chacune ; P24-78 en essai à blanc : sortie 0, 3 cellules, « essai a blanc : aucun fichier modifie » | journal du banc, ligne `BOUT A BOUT` |
| Empreintes des 4 CSV du dépôt avant et après l'essai à blanc | mesuré | identiques (sha256, comparées par le banc) | idem |
| Cellules réelles visées par le jeu fictif | mesuré | `PK` 0 : `Argument fallacieux` (19 car.) ; `PK` 1 : `Insuffisance` (12) ; `PK` 2 : `Argument bâclé` (14) | `python -I -X utf8 tools/2457-p24-78-proposition-pr.py --propositions <fichier> --repo . --min-votes 5` |
| `plan` de P24-78 sur le fichier produit | mesuré | 1 plan (`Fallacies`), 3 changements, avec et sans les deux champs de trace | idem, puis `plan(load_proposals(f), depot, 5, set())` dans le banc |
| Contrôle inverse du job (troisième pas) : banc affaibli, la vérification `export_sain` ne regarde plus `proposal_id` | mesuré | `FAIL mutant trace-off : SURVIT a export_sain`, un seul survivant, `BANC: 61/62 … 51/52`, banc affaibli sortie 1, bout à bout reste `PASS` (`44/45 … 36/37` à l'ouverture) | idem, troisième pas du job |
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
- **Le témoin d'inversion du job n'éprouve que `export_sain`** (une ancre). Les deux vérifications
  ajoutées le 20/12 ont eu le leur, joué hors CI : trois affaiblissements du banc (le cas « 1 de trop »
  retiré de `ecarts` ; le compteur `multi-cibles` plus regardé par `votant` ; les formes non annoncées
  retirées de `echelle`), chacun laisse **un seul** survivant nommé — `ecart-type-un-sens`,
  `multi-cibles-off`, `grammaire-large` — outil sain vert, sortie 1. Ils ne sont pas au job : le pas
  d'inversion garde son ancre unique, pour ne pas déplacer le témoin que la PR d'origine a posé.
- **Un affaiblissement qui rougit l'outil sain n'est pas un témoin d'inversion.** Premier essai, faux :
  le cas 5 réécrit pour attendre une chaîne absente rendait `ecarts` rouge sur l'outil sain (58/59,
  mutants « non concluants » — rien n'était mesuré). Un affaiblissement **retire** un regard
  (`assert … or True`), il ne remplace pas une attente par une autre.
- **Les mutants neufs contre l'autotest, pas seulement contre le banc** : joués sur des copies mutées
  de l'outil (lecteur P23-69 copié à côté), 14 sur 15 rougissaient un contrôle nommé ;
  `json-flottant-arrondi` **survivaît** — aucun contrôle ne lisait un flottant JSON par `read_jsonl`.
  Un contrôle a été ajouté pour cela (l'autotest est passé de 52 à 53). Un banc vert n'aurait rien dit.
- **L'ordre d'un cas compte** : deux fois, un cas ajouté tombait après une mutation du jeu par le cas
  précédent (`types.jsonl` supprimé, ligne JSON invalide ajoutée) et mesurait autre chose que son
  objet. Relire la séquence du dossier de test avant d'ajouter un cas en fin de bloc.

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
attendu : « 0 proposition » et les comptes d'entités des deux types. Sur une base qui en porte : la
ligne de bilan `ecarts : …` **et**, si elle n'est pas `aucun`, les lignes `ECART` qui la précèdent — un
relevé complet et cohérent n'en montre aucune ; des écarts de liens vers des propositions supprimées
sont plausibles, un écart de comptes d'entités non.

## Non vérifié

- **Le T-SQL n'a jamais été exécuté** contre une base 2sxc : il est imprimé, relu par la garde, et
  joué sur SQLite par le témoin. Les noms de colonnes d'`INFORMATION_SCHEMA` utilisés (`TABLE_NAME`,
  `COLUMN_NAME`, `DATA_TYPE`, `ORDINAL_POSITION`, `IS_NULLABLE`) ne sont pas mesurés sur la base servie.
- **Le sens de `TsDynDataRelationship`** (parent = l'entité qui porte le champ) est lu dans le dépôt
  (P23-97, `docs/dnn-localization/2471-w271-anatomie-entite-news-servie-2026-12-13.md`), non mesuré
  sur la base. Un sens inverse donnerait 0 vote partout — le mutant `lien-inverse` montre le cas.
- **La forme de `Value` pour un vote** telle que la base la rend (nombre ou chaîne, séparateur,
  chiffres) n'est pas mesurée. Ce qui est mesuré : la grammaire **exacte** que l'outil applique
  (nombre JSON égal à ±1 en décimal exact, ou chaîne ASCII `[+-]?1(.0+)`, espaces de bord ignorés) ;
  toute autre valeur est comptée « hors échelle », dans le rapport, sans arrêter l'export. Si la base
  rend une forme non prévue (un séparateur décimal virgule, par exemple), le rapport la dira par
  `hors echelle=n` — il ne la comptera pas « pour ».
- **L'identité d'un votant** : `Voter` est un `String` (pose #2580) ; la clef normalisée rapproche
  casse, blancs et formes NFC/NFD, **pas** les homoglyphes. Deux comptes différents écrits avec une
  lettre d'un autre alphabet restent deux votants — non mesuré sur la base, où ce cas n'a pas de
  raison d'exister tant que le nom vient d'un identifiant. Recommandation : un `Voter` technique
  (identifiant de compte) plutôt qu'un nom affiché.
- **Un relevé partiel sans écart visible** (par exemple des bulletins « pour » **et** leur votant
  supprimés ensemble, les comptes d'entités suivant) n'est pas détectable par comparaison des
  rowsets entre eux : seul un comptage indépendant sur la base (une cinquième requête) le serait.
  Le bloc `ECART` couvre les troncatures de rowset, pas une base incohérente avec elle-même.
- **La réserve P24-114 §5.2** (P24-78 n'écrit pas dans un enregistrement de plusieurs lignes
  physiques ; correctif #2578 en cours) : le relevé ne lit pas le CSV et exporterait une telle
  proposition ; c'est P24-78 qui ne l'écrit pas. Le banc n'en joue aucun cas.
- **Aucune base ne porte de proposition aujourd'hui** (rapporté : mesuré par P24-114 le 2026-12-10,
  non re-mesuré ici) : le premier relevé de production doit rendre « 0 proposition » ; un autre
  résultat serait une découverte à qualifier avant toute PR.
