# #2579 — T4 : le relevé en lecture seule des propositions et des votes de l'app 60

Date : 2026-12-20 · Lane : `myia-po-2024:Argumentum` · Issue : #2579 (T4 du plan
[P24-114](2457-p24-114-plan-increment-2026-12-10.md), §4 et §5.3) · En amont : #2580 (les deux types
posés), [P24-78](2457-p24-78-proposition-pr-2026-12-08.md) (l'outil « proposition → PR ») · En aval :
#2582 (les blocs sur le site), #2583 (retour à l'auteur d'une proposition refusée).

Mise à jour : 2026-12-26 (grain P24-144, sur l'ordre d'ai-01 du 23/12 sur #458). Les chiffres de
cette fiche sont ceux du 26/12, sauf mention « le 20/12 » ou « à l'ouverture » ; la section de fin,
*Mise à jour du 26/12*, dit ce qui a changé et pourquoi.

## Ce qui change

- `tools/2579-releve-propositions-votes.py` (1 428 lignes, sha256 du blob `1b418b91…e6de` ; 1 278 lignes
  et `40da048a…8f3d` le 20/12 ; 1 118 lignes et `8bf65503…d60f8` à l'ouverture) : le relevé. Deux
  sous-commandes et un autotest. Il n'ouvre aucune connexion et n'écrit rien d'autre que le fichier
  qu'on lui nomme.
  - `sql` imprime des `SELECT` seuls, à faire jouer par un opérateur autorisé sur la base de l'app 60.
  - `export` relit les rowsets enregistrés par cet opérateur et écrit `propositions.jsonl`, une ligne
    par proposition, au format d'entrée de P24-78.
  - `--self-test` : 60 contrôles nommés sur un jeu fictif (53 le 20/12 ; 42 à l'ouverture).
- `tools/test_2579-releve-propositions-votes.py` (1 299 lignes, sha256 du blob `4dd2338c…e4d4e8` ; 1 295 lignes et
  `1ed3ffc3…61ea` à la première tête de la PR, le 26/12 ; 636 lignes et `f42675c3…e81e` le 20/12 ; 471 lignes et
  `eb703e7e…bf33a` à l'ouverture) : le banc — 17 vérifications,
  120 mutants, un bout à bout sur les CSV réels du dépôt (8 et 52 le 20/12 ; 6 et 37 à l'ouverture).
  Neuf vérifications et 68 mutants ont été ajoutés le 26/12 : le banc ne regardait pas la moitié de ce
  que l'outil protège (section de fin).
- `.github/workflows/python-tools-tests.yml` : le job `t4-releve-propositions-votes-bench` (slot `de`),
  trois pas — le banc, son bilan épinglé, un contrôle inverse. Le texte des trois pas et l'ancre du
  contrôle inverse sont inchangés depuis l'ouverture ; le 26/12, les planchers du deuxième pas sont
  passés de 6 vérifications et 37 mutants à 17 et 120, et son commentaire de mesure a suivi.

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
et relu par la garde ; joué par cette lane sur SQLite seulement — exécuté une fois sur la base servie,
le 23/12, par web2 (section *Ce que web2 joue*).

## La sous-commande `export` — des lignes de base au fichier d'entrée de P24-78

```console
python -I tools/2579-releve-propositions-votes.py export --dir <dossier des rowsets> [--out propositions.jsonl]
```

- Le dossier porte quatre rowsets JSONL — `types`, `attributes`, `values`, `relationships` —, une
  ligne par rangée, objet JSON dont les clés sont les alias des requêtes. Un fichier manquant : sortie 2.
- `--out` ne peut pas être une des entrées (sortie 2, « la sortie designe une entree (…jsonl) :
  ecrire l'ecraserait »). La comparaison porte sur les chemins **résolus** des deux côtés : un `--out`
  relatif qui vise une entrée, ou un chemin qui écrit « sous/.. », refuse aussi. Défaut :
  `propositions.jsonl` **dans le dossier** (`--dir`) ; un `--out` relatif se lit depuis le répertoire
  courant. Jusqu'au 26/12 (P24-144), le défaut était le répertoire **courant**, et cette fiche
  disait l'inverse : lancée depuis la racine du dépôt, la commande y laissait
  `propositions.jsonl`, qu'aucune règle d'ignore ne couvre (mesuré le 26/12 :
  `git check-ignore -v propositions.jsonl`, sortie 1).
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
  introuvable »), une ligne JSON invalide dans un rowset (« JSON invalide », ligne pointée) ; et,
  depuis le 26/12 (P24-144), une entrée qui n'est pas de l'UTF-8 — un rowset en UTF-16 ou en UTF-32
  muni de son BOM, comme `Out-File` et `>` en écrivent sous PowerShell 5.1 (« encodage UTF-16 LE
  detecte (BOM) ») —, un octet hors UTF-8 (« octet hors UTF-8 a la position N »), un caractère NUL
  (« caractere NUL lu »), une ligne qui n'est pas un objet JSON (une liste, `null`, une chaîne, un
  nombre : « ligne mal formee : attendu un objet JSON, vu une liste », ligne pointée). Chaque
  message dit la nature de ce qu'il refuse, jamais le contenu de la ligne : un rowset brut porte
  des identifiants de votant. Avant le 26/12, un fichier qui n'était pas de l'UTF-8, un octet hors
  UTF-8 et une ligne qui n'était pas un objet sortaient en trace Python, code 1.
  Un BOM UTF-8 est toléré, de même que les lignes vides.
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
  votes : 25 entite(s) ; 24 lien(s) lu(s) ; pour=15, contre=1, contradictoire=1 ; hors echelle=1, sans valeur=0, sans votant=1, orphelin=2, sans lien=1, vote inconnu=1 ; graphies rapprochees=0, multi-cibles=0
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
| Un bulletin sans sa ligne `Value` est un écart nommé, comme un bulletin sans votant : il ne compte ni pour ni contre, et il ne se confond ni avec « hors échelle » ni avec « sans votant » | « ecart : un bulletin sans sa ligne Value (bob sur P1) est un ecart nomme, comme un bulletin sans votant — « sans valeur=1 » et sa ligne ECART ; il ne compte ni pour ni contre (P1 : 5 -> 4) et reste distinct de « hors echelle » (1) » | `sans-valeur-compte-off`, `sans-valeur-dans-hors-echelle`, `sans-valeur-avec-hors-echelle`, `ecart-sans-valeur-off`, `rapport-sans-valeur-off` (par `sans_valeur`) |
| Une entrée mal formée est un refus nommé (sortie 2), jamais une trace Python ; le message nomme la nature de l'entrée et ne recopie jamais le contenu d'une ligne | « entree : un BOM UTF-8 est tolere — le rowset se lit (il l'etait deja avant P24-144) », « entree : un rowset en UTF-16 LE (Out-File et > sous PowerShell 5.1) -> Refus qui nomme l'encodage », « entree : un octet hors UTF-8 -> Refus qui le nomme (aucune trace Python) », « entree : une ligne qui est une liste -> Refus qui pointe la ligne 2, dit la nature vue et ne recopie PAS son contenu », « CLI export avec un rowset en UTF-16 (Out-File et > sous PowerShell 5.1) : code 2, REFUS qui nomme l'encodage, aucune trace Python, rien d'ecrit » | `utf16-bom-accepte`, `octet-hors-utf8-trace`, `nul-accepte`, `objet-exige-off`, `objet-exige-exit-1`, `objet-exige-recopie` (par `entrees`) ; `json-invalide-ignore` (par `refus`) ; `sortie-creee-avant-lecture` (par `entrees` et `dossier`) |
| Sans `--out`, le fichier va **dans `--dir`** ; un `--out` relatif se lit depuis le répertoire courant | « CLI export sans --out, lance d'un autre repertoire : code 0, le fichier est DANS --dir (propositions.jsonl), le repertoire courant reste vide, et le rapport en donne le chemin » | `out-defaut-cwd` (par `sortie`) |
| La porte des colonnes, requête par requête : une table absente est **nommée** et la boucle passe à la suivante (un refus nommé, pas une trace) ; une colonne absente est nommée ; aucune des quatre requêtes ne s'émet sans passer la porte | aucun contrôle d'autotest : cas joué par le banc (`colonnes`) | `gate-table-absente-nommee`, `gate-table-absente-continue`, `gate-types-off`, `gate-attributes-off`, `gate-values-off`, `gate-relationships-off` |
| Ce que les requêtes **laissent dehors** : l'autre application (types, attributs, entités, valeurs, relations), les types posés seuls, l'attribut du type de l'entité, la seule relation `Vote.Proposal` | aucun contrôle d'autotest : cas joué par le banc (`filtres_sql`) | `sql-types-app-off`, `sql-types-entite-autre-app-off`, `sql-attributes-app-off`, `sql-attributes-attribut-du-type-off`, `sql-values-type-autre-app-off`, `sql-values-entite-autre-app-off`, `sql-values-deux-types-off`, `sql-values-attribut-du-type-off`, `sql-relations-type-autre-app-off`, `sql-relations-vote-proposal-off`, `sql-relations-filtre-attribut-off`, `sql-relations-filtre-type-off` |
| Un type, un attribut ou une entité supprimé(e) ne compte pas : ni dans les attributs émis, ni dans les valeurs, ni dans les relations ; les types et attributs supprimés sont **listés** avec leur `deleted_id` | aucun contrôle d'autotest : cas joué par le banc (`supprimes`) | `sql-types-entite-supprimee-off`, `sql-attributes-type-supprime-off`, `sql-values-type-supprime-off`, `sql-values-attribut-supprime-off`, `sql-relations-supprimes-off`, `sql-relations-attribut-supprime-off`, `sql-relations-type-supprime-off` |
| Un type supprimé de même nom ne rend pas la pose ambiguë ; deux types vivants de même nom refusent ; un type posé absent est nommé par les deux lectures ; la garde des champs sans ses deux arguments est un refus nommé ; un champ exigé se lit sur **son** type | aucun contrôle d'autotest : cas joué par le banc (`types`) | `type-supprime-compte`, `type-ambigu-off`, `type-absent-ligne`, `champs-sans-args-off`, `champs-hors-type`, `champs-vu-none`, `compter-type-absent-off` |
| Un seul point d'émission, les deux gardes : une requête qui ne passerait pas la garde des instructions ne sort pas, même par `emit()` ; une requête inconnue est un refus qui la nomme ; un dialecte hors liste est refusé avant toute lecture | aucun contrôle d'autotest : cas joué par le banc (`emission`) | `requete-inconnue-off`, `sql-sans-args-off`, `dialect-sans-choices`, `emit-sans-garde-instructions` |
| Gardes Python de l'export sur des rowsets donnés à la main (un dossier peut être composé autrement que par `sql`) : une ligne d'un type hors relevé est ignorée ; deux `EntityGuid` pour une entité refusent ; une relation d'un autre attribut, d'un autre type ou incomplète est ignorée ; un GUID blanc ne porte pas de `proposal_id` ; l'export **joue** la garde des champs | aucun contrôle d'autotest : cas joué par le banc (`garde_export`) | `valeurs-hors-type-off`, `deux-guid-off`, `guid-none-declenche`, `guid-complete-off`, `liens-autre-attribut`, `liens-autre-type`, `liens-incomplet`, `liens-lus-off`, `votes-entites-off`, `guid-vide-trace`, `export-garde-champs-off` |
| Gardes de `export --dir` : dossier introuvable ; une sortie qui vise une entrée par un chemin relatif, ou qui écrit « sous/.. » (le `resolve()` des deux côtés) ; une entrée introuvable et une sortie qui est un répertoire sortent 1, sans trace Python | aucun contrôle d'autotest : cas joué par le banc (`dossier`) | `dossier-introuvable-off`, `out-resolve-cible`, `out-resolve-entree`, `sql-oserror-trace`, `export-oserror-trace`, `sortie-creee-avant-lecture` |

120 mutants (52 le 20/12), aucun orphelin : le banc refuse de démarrer si un mutant n'a pas de
vérification ou l'inverse
(`assert sorted(MUT) == sorted(set(sum(LIAISON.values(), [])))`), et il sort rouge si le nombre de
mutants déclarés n'est pas celui qu'il épingle (`N_MUTANTS_ATTENDUS = 120`). Trois mutants sont liés
à deux vérifications — `vote-pour` et `vote-contre` (`export_sain` et `echelle`),
`sortie-creee-avant-lecture` (`entrees` et `dossier`) — d'où 123 couples pour 120 mutants. Aucun
mutant antérieur au 26/12 n'a changé de liaison.

## Mesures (reproductibles)

| Fait | Nature | Valeur | Commande |
|---|---|---|---|
| Autotest de l'outil | mesuré | `AUTOTEST: PASS (60 controles, 0 rouges)`, sortie 0 (Windows, Python 3.13.16, le 26/12) — 53 contrôles le 20/12, 42 à l'ouverture de la PR | `python -I -X utf8 tools/2579-releve-propositions-votes.py --self-test` |
| Banc, hôte Windows | mesuré | `BANC: 140/140 assertions OK, 17 verifications, mutants tues 120/120, non distinguables sur cet hote : 0` ; `BOUT A BOUT: PASS` ; sortie 0 (Git Bash, Python 3.13.16, le 26/12) | `python -I -X utf8 tools/test_2579-releve-propositions-votes.py` |
| Banc, hôte Linux | mesuré | ligne de bilan identique, sortie 0 (Ubuntu 24.04.3 LTS sous WSL, Python 3.12.3, le 26/12 ; dans ce WSL, `python` n'existe pas — le rejeu passe par une enveloppe vers `python3`) | idem, via les trois pas du job (ci-dessous) |
| Banc, le Python du runner (CPython 3.14.4), **avant** la correction de `emission` | mesuré | `FAIL emission : AssertionError : usage: test_2579-releve-propositions-votes.py sql [-h] …` ; `BANC: 135/136 assertions OK, 17 verifications, mutants tues 116/120, non distinguables sur cet hote : 0` ; 4 mutants `NON CONCLUANT` (`dialect-sans-choices`, `emit-sans-garde-instructions`, `requete-inconnue-off`, `sql-sans-args-off`) ; `BOUT A BOUT: PASS` ; sortie 1 (le 26/12, paquet embarqué de python.org sous Windows, sur la tête `2362b610`) — les comptes du job `160460943260` de la CI, rouge sur cette tête | `python -X utf8 -I tools/test_2579-releve-propositions-votes.py` |
| Banc, le Python du runner (3.14.4), **après** la correction | mesuré | `BANC: 140/140 assertions OK, 17 verifications, mutants tues 120/120, non distinguables sur cet hote : 0` ; `PASS emission` ; `BOUT A BOUT: PASS` ; sortie 0 ; les trois pas du job, rejoués tels quels sous ce Python : 0, 0, 0 | idem, puis les trois pas du job (ci-dessous) |
| Refus d'argparse sur un choix hors liste, selon l'interpréteur | mesuré ; lu pour la cause | CPython 3.14.4 : `argument --dialect: invalid choice: 'oracle' (choose from tsql, sqlite)` ; CPython 3.13.16 et CPython 3.12.3 (Ubuntu sous WSL) : `argument --dialect: invalid choice: 'oracle' (choose from 'tsql', 'sqlite')` ; sortie 2 des trois fois. Rapporté par la contre-revue web2 (26/12, Python 3.14.7) : `PASS emission` sur le banc d'avant, qui exigeait les guillemets — 3.14.7 les écrit. Lu sur python/cpython : la PR `python/cpython#144983`, « Restore quoting of choices in argparse error messages », mergée sur `main` le 4 mai 2026 (`gh-130750`) ; elle dit que le retrait venait d'un `str()` au lieu de `repr()` sur les choix (`gh-117766`), et ses backports `python/cpython#149385` ([3.14]) et `python/cpython#149386` ([3.13]) sont mergés ; la version de sortie qui porte le correctif n'est dite sur aucune des deux pages | sonde hors du dépôt : un seul argument à `choices`, même source sous les trois interpréteurs ; pages de l'issue `python/cpython#130750` et de cette PR |
| L'assertion corrigée de `emission` distingue encore (le 26/12) | mesuré | 5 mutants de session de l'outil, tous en sortie 2 avec une stdout vide (refus muet ; refus sans les choix ; choix inversés ; choix incomplets ; valeur refusée changée) : 5 rouges sur le banc corrigé, chacun à la ligne 655 de l'assertion ; 5 rouges sur le banc d'avant, ligne 652 ; 5 **verts** quand cette assertion est retirée — sous 3.12.3, 3.13.16 et 3.14.4. Sous 3.14.4, le banc d'avant est rouge sur l'outil sain avant toute sonde : ses 5 sondes n'y sont pas concluantes | sondes hors du dépôt, jouées contre trois bancs (corrigé, d'avant, sans l'assertion) ; sous WSL, le banc d'avant est lu depuis un fichier extrait (le `.git` du worktree porte un chemin Windows) |
| Témoin d'inversion par assertion de `emission`, après la correction | mesuré | 5 assertions de garde, 5 voient au moins un mutant, aucune sans regard ; `dialect-sans-choices` est vu par deux assertions (le code, ligne 654, puis le message, ligne 655), comme avant ; aucune mort répétée, aucun mutant arrêté hors assertion, aucun non libéré | l'instrument d'inversion par assertion, restreint à `emission`, sur le banc final |
| Libellés que lisent les assertions du banc | mesuré | 170 `assert` ; 305 chaînes de 2 caractères ou plus, dans l'attente comme dans le message d'échec : 51 ne se trouvent pas dans le source de l'outil (44 distinctes). Lues une à une : **une** vient de la bibliothèque standard (le refus d'argparse, dans `c_emission`) ; 16 sont des messages d'échec du banc ; 34 sont des attentes sans libellé externe — 30 lignes de rapport ou des refus que composent les outils de la lane (31 occurrences, dont deux textes de P24-78 : `changes`, « essai a blanc : aucun fichier modifie »), un mode d'ouverture (`rb`), une valeur de donnée (`alice` et `smith` séparés par une tabulation). La lecture ne voit ni les textes assemblés hors chaîne constante, ni les comportements de la bibliothèque standard (SQLite, JSON, Unicode) : ceux-là ne sont couverts que par les trois versions mesurées | lecture par AST du banc, chaque chaîne cherchée dans le source de l'outil ; même lecture au seuil de 4 caractères : mêmes absentes hors `rb`, et la même seule chaîne de la bibliothèque standard |
| Les 140 comptes | dérivé | 17 vérifications vertes sur l'outil sain + 123 couples mutant × vérification (120 mutants, trois tués deux fois : `vote-pour`, `vote-contre`, `sortie-creee-avant-lecture`) | lecture du journal du banc |
| Chaque mutant neuf meurt par l'assertion attendue (le 20/12) | mesuré | 15 mutants joués un à un contre leur vérification liée, cause de mort relevée (ex. `ecart-type-un-sens` par le cas « 1 de trop » ; `json-flottant-arrondi` par la lecture `['1.0', '1.0', '1']` ; `json-invalide-exit-1` par un `SystemExit` hors de `main()`) | rejeu ciblé du banc, sur l'outil muté, relevé dans le journal du cycle |
| Les 15 mutants neufs contre l'autotest (le 20/12) | mesuré | 15/15 rouges, chacun sur un contrôle nommé — **après** l'ajout d'un contrôle : `json-flottant-arrondi` survivait à l'autotest (aucun contrôle ne lisait un flottant JSON par `read_jsonl`) | `--self-test` sur des copies mutées de l'outil, hors du dépôt |
| Témoins d'inversion sur les vérifications nouvelles (le 20/12) | mesuré | 3 affaiblissements du banc, chacun : outil sain vert, **un seul** survivant nommé (`ecart-type-un-sens : SURVIT a ecarts` ; `multi-cibles-off : SURVIT a votant` ; `grammaire-large : SURVIT a echelle`), `BANC: 61/62 … 51/52`, sortie 1, bout à bout `PASS` | copies affaiblies hors du dépôt, jouées comme le troisième pas du job |
| Les 68 mutants neufs du 26/12 meurent au banc | mesuré | 17/17 vérifications vertes ; 123 couples joués, 123 tués, 0 survivant ; mort par exception : `AssertionError` 122, `Refusal` 1 (`dimension-off` × `export_sain`, un mutant du 20/12) ; ligne source de la mort relevée pour chaque couple | le banc, journal classé hors du dépôt |
| Les 68 mutants neufs contre l'autotest seul | mesuré | 13/68 rougissent l'autotest (`bom-utf8-refuse`, `ecart-sans-valeur-off`, `gate-relationships-off`, `objet-exige-exit-1`, `objet-exige-off`, `objet-exige-recopie`, `octet-hors-utf8-trace`, `rapport-sans-valeur-off`, `sans-valeur-avec-hors-echelle`, `sans-valeur-compte-off`, `sans-valeur-dans-hors-echelle`, `sql-types-entite-supprimee-off`, `utf16-bom-accepte`) ; les 52 anciens : 45/52 | `--self-test` sur des copies mutées de l'outil, hors du dépôt |
| Témoin d'inversion **par assertion** (le 26/12) | mesuré | sur les 12 vérifications que l'instrument a reprises : 89 assertions de garde (`export_sain` 22, `refus` 11, `sortie` 8, `colonnes` 3, `filtres_sql` 3, `supprimes` 6, `types` 7, `emission` 5, `entrees` 4, `sans_valeur` 5, `garde_export` 6, `dossier` 9) ; **chacune voit au moins un mutant seule** (« sans regard : [] » partout) ; aucun mutant vu par aucune assertion dans ces 12 vérifications, hors `dimension-off`, qu'un `Refusal` de l'outil arrête avant toute assertion | instrument d'inversion par assertion, hors du dépôt |
| Les trois pas du job CI, texte extrait du YAML, rejoué sous Git Bash (Windows) puis sous bash Linux (WSL) | mesuré | 3 pas à 0 des deux fois (le 26/12, à la première tête et sur l'arbre corrigé) ; `couples OK 140/140, verifications 17 (plancher 17), mutants declares 120 (plancher 120), tues 120 (plancher 120), non distinguables 0 (exactement 0)` ; contrôle inverse : `FAIL mutant trace-off : SURVIT a export_sain`, un seul survivant, exit 1 | les pas du job `t4-releve-propositions-votes-bench`, tels quels depuis la racine du dépôt — seuls les deux noms de journal (`banc.log`, `rouge.log`) sont réécrits vers `.tmp/` |
| Bout à bout, propositions exportées | mesuré | 3 (`pk` 0, 1, 2 de `Fallacies`, colonne `text_fr`), 5 « pour » chacune ; P24-78 en essai à blanc : sortie 0, 3 cellules, « essai a blanc : aucun fichier modifie » | journal du banc, ligne `BOUT A BOUT` |
| Empreintes des 4 CSV du dépôt avant et après l'essai à blanc | mesuré | identiques (sha256, comparées par le banc) | idem |
| Cellules réelles visées par le jeu fictif | mesuré | `PK` 0 : `Argument fallacieux` (19 car.) ; `PK` 1 : `Insuffisance` (12) ; `PK` 2 : `Argument bâclé` (14) | `python -I -X utf8 tools/2457-p24-78-proposition-pr.py --propositions <fichier> --repo . --min-votes 5` |
| `plan` de P24-78 sur le fichier produit | mesuré | 1 plan (`Fallacies`), 3 changements, avec et sans les deux champs de trace | idem, puis `plan(load_proposals(f), depot, 5, set())` dans le banc |
| Contrôle inverse du job (troisième pas) : banc affaibli, la vérification `export_sain` ne regarde plus `proposal_id` | mesuré | `FAIL mutant trace-off : SURVIT a export_sain`, un seul survivant, `BANC: 139/140 … 119/120`, banc affaibli sortie 1, bout à bout reste `PASS` (le 26/12, sous Git Bash, sous WSL et sous CPython 3.14.4 ; `61/62 … 51/52` le 20/12 ; `44/45 … 36/37` à l'ouverture) | idem, troisième pas du job |
| Placement du job et de la ligne d'index | mesuré | `check : VERT` | `python -I tools/458-p24-97-insert.py check docs/dnn/README.md .github/workflows/python-tools-tests.yml` |
| Contrats du dépôt sur les fichiers touchés (le 26/12) | mesuré | `test_458-p24-97-insert.py` : `Ran 15 tests … OK` ; `458-p24-97-insert.py check …` : `check : VERT` ; `test_docs-index-contract.py` : 10 OK ; `test_agent-docs-contract.py` : 13 OK ; `test_2190-crosslink-integrity.py` : `CONTRAT VERT` | ces cinq commandes, depuis la racine du dépôt |
| Entrées mal formées, les deux sous-commandes, avant et après le 26/12 | mesuré, même instrument les deux fois | 96 cas (export 60, sql 36), 12 formes, témoin sain compris (BOM UTF-8 ; UTF-16 LE et BE avec BOM ; UTF-16 LE sans BOM ; octet Latin-1 hors UTF-8 ; ligne liste, `null`, chaîne, nombre ; objet fermé puis texte ; fichier vide), 8 témoins sains. Avant : **50 traces Python** (export 29, sql 21), codes de sortie {0 : 27, 1 : 50, 2 : 19}, et `export` sans `--out` lancé d'un autre répertoire écrivait dans le répertoire de travail (21 fois), jamais dans `--dir`. Après : **0 trace**, codes {0 : 27, 2 : 69}, écrit dans `--dir` 60 fois sur 60, dans le répertoire de travail 0 ; entrées laissées intactes 60/60 ; 19 codes 0 hors témoin sain, tous légitimes (BOM UTF-8 ×8 ; `columns.jsonl` mal formé pour `export` ×8 — `export` ne lit pas ce fichier ; fichier vide ×2) | table de cas jouée par la CLI en sous-processus, hors du dépôt |
| Ce que le banc voit des gardes **hors** de ses propres mutants, avant et après le 26/12 | mesuré, même instrument les deux fois | 108 gardes avant (outil `40da048a…8f3d`, banc `f42675c3…e81e`), 172 après. Avant : 56 gardes hors banc, **10 vues** (8 par une assertion ciblée, 2 par le seul témoin de santé), **46 non vues** — toutes `PASS` à l'autotest. Après : 52 gardes hors banc, **50 vues** (48 par une assertion ciblée, 2 par le seul témoin de santé), **2 non vues** (`champs-sans-nom`, `sans-vote-zero` : neutralisantes sans effet observable). Quatre gardes de l'inventaire d'avant sont devenues des mutants déclarés du banc (`jsonl-bom-utf8` → `bom-utf8-refuse`, `jsonl-ligne-vide` → `ligne-vide-refusee`, `out-defaut` → `out-defaut-cwd`, `out-resolve-cible` → `out-resolve-cible`), tuées. Les 120 mutants du banc sont vus : 119 par une assertion ciblée, 1 par le seul témoin de santé (`sql-types-app-off`, dans `filtres_sql`). Témoin sain de l'instrument : 8/8 avant, 17/17 après | instrument de couverture — chaque neutralisant joué contre le banc entier, module neuf —, relevé dans le journal du cycle |
| Un bulletin sans valeur de vote (le 26/12) | mesuré | sur le jeu sain moins la ligne `Value` du bulletin de bob sur P1 : `hors echelle=1, sans valeur=1, sans votant=1`, la ligne `ECART Vote : 1 bulletin(s) sans valeur (…)`, `ecarts : 5`, et P1 tombe de 5 à 4 ; sur le jeu sain : `sans valeur=0`, `ecarts : 4` | `--self-test` ; journal du banc (`sans_valeur`) |
| Le relevé W2-90 sur la base servie (23/12, web2, lecture seule) | rapporté par web2 sur #2457, non mesuré ici | outil = blob `bcda1d3e…` (celui de `master` jusqu'au 26/12) ; 4 étapes, code 0 ; `ecarts : aucun` ; 0 proposition, 0 vote ; 15 types vivants ; `ChangeProposal` = type 393 (10 champs vivants, tous typés), `Vote` = type 394 (4 champs) ; contre-mesure `sqlcmd` : 0 entité des types 393 et 394 ; sonde annexe de web2 : 174 entités de l'app 60 portent un type hors des 15 types de l'app 60 (type 1, app 1) | le compte rendu W2-90 sur #2457 |
| Une vérification laisse le module tel qu'elle l'a trouvé (le 26/12) | mesuré | `main()` compare les fonctions du module avant et après chaque vérification. Témoin d'inversion : `c_emission` sans la restauration de `query_relationships` → `FAIL emission : la verification laisse le module modifie : query_relationships remplacee`, 4 mutants `NON CONCLUANT`, `BANC: 135/136 … 116/120`, sortie 1, bout à bout `PASS` | copie affaiblie du banc, hors du dépôt |
| L'ordre des vérifications ne change plus le verdict (le 26/12) | mesuré | 85 runs (outil sain et mutant équivalent `champs-sans-nom`, en deux ordres, et module neuf par vérification) : avant, 56 rouges et 29 verts — sur l'outil sain en ordre alphabétique, 5 vertes puis 12 rouges ; après, 85 verts, 0 rouge | instrument d'ordre, hors du dépôt |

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
  un banc qui en déclarerait un jour ne passerait plus sans qu'on le décide. Les 120 meurent sous les
  trois interpréteurs mesurés : 3.12.3 sous Linux, 3.13.16 et 3.14.4 sous Windows (section *Mesures*).
- **Bilan épinglé, planchers et pas comptes** : le deuxième pas du job lit la ligne `BANC:` du journal
  (jamais un compte écrit par le banc), exige sa forme, tous les couples OK, au moins 17 vérifications,
  au moins 120 mutants déclarés dont 120 tués (6 et 37 jusqu'au 26/12), le bout à bout `PASS`, aucune
  ligne `FAIL` ni `INFO`.
  Un mutant ou une vérification ajouté au banc ne rougit pas le job ; un banc qui s'effondre, si.
- **« Non distinguables sur cet hôte : 0 » est un zéro écrit en dur**, depuis l'ouverture : le banc ne
  connaît pas de mutant « non distinguable » et imprime `0` à cette place. Le pas 2 du job le lit et
  l'exige égal à 0, ce que ce banc ne peut pas manquer. La preuve que le banc ne dépend ni de l'hôte ni
  de l'interpréteur **mesurés**, c'est la même ligne `120/120` sous Linux (3.12.3) et sous Windows
  (3.13.16, 3.14.4) — trois interpréteurs, deux systèmes, et la limite nommée en fin de fiche.
- **Un témoin dépendait de la version de l'interpréteur** (constat du 26/12, revue de cette PR).
  `c_emission` exigeait le refus d'argparse mot pour mot, `(choose from 'tsql', 'sqlite')` guillemets
  compris. CPython 3.14.4 n'écrit pas ces guillemets (mesuré ; le retrait vient d'un `str()` au lieu de
  `repr()` sur les choix, `gh-117766`, restauré sur `main` le 4 mai 2026 par `gh-130750`), et le
  runner `ubuntu-latest` porte 3.14.4 : sur l'outil sain, sous ce Python, `FAIL emission`, `135/136`,
  `116/120`, et les pas 2 et 3 du job non joués. Les deux mesures d'avant (3.12.3, 3.13.16) portaient
  toutes deux sur des versions qui écrivent ces guillemets : elles ne pouvaient pas le voir, et la
  conclusion « même ligne sous Windows et sous Linux » ne disait rien du runner. L'assertion exige
  maintenant ce qu'argparse écrit sur les trois versions mesurées — l'argument, la valeur refusée, la
  mention des choix, les deux dialectes dans l'ordre — et non les guillemets des choix ; cinq sondes la
  rougissent encore (section *Mesures*).
  Le banc ne change ni de comptes ni de mutants : une assertion en remplace une.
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
  d'inversion garde son ancre unique, pour ne pas déplacer le témoin que la PR d'origine a posé. Les
  neuf vérifications ajoutées le 26/12 ont eu le leur, par assertion et par contrôle de fuite
  (ci-dessus) ; elles ne sont pas au job non plus.
- **Un affaiblissement qui rougit l'outil sain n'est pas un témoin d'inversion.** Premier essai, faux :
  le cas 5 réécrit pour attendre une chaîne absente rendait `ecarts` rouge sur l'outil sain (58/59,
  mutants « non concluants » — rien n'était mesuré). Un affaiblissement **retire** un regard
  (`assert … or True`), il ne remplace pas une attente par une autre.
- **Une vérification laisse le module tel qu'elle l'a trouvé** (constat du 26/12) : `c_emission` posait
  `m.query_relationships` sans le remettre. Sur un module partagé, tout ce qui se joue après lit un
  outil piégé. Le banc lui-même resta vert — `main()` joue chaque vérification sur un module neuf —,
  mais le diagnostic d'ordre (l'outil sain dans les 17 vérifications, module partagé, en deux ordres,
  plus un mutant équivalent) donnait 56 rouges sur 85 runs (en ordre alphabétique : 5 vertes puis 12
  rouges), et une première mesure de couverture, prise module partagé, rendait un compte faux —
  écarté, non publié. Correctif : la restauration sous `finally`, un contrôle générique dans `main()`
  (les fonctions du module avant et après chaque vérification), et un instrument qui joue sur un
  module neuf par garde. Après : 85 verts, 0 rouge.
- **Un instrument qui ne sait pas mesurer le refuse** : première tentative de la mesure de couverture,
  exit 2, témoin sain 1/8 — le module de garde P23-69 manquait à la copie de l'instrument. Il a
  refusé de mesurer au lieu de rendre un compte faux.
- **Témoin d'inversion par assertion** : sur les 12 vérifications que l'instrument a reprises,
  89 assertions de garde ; **chacune voit au moins un mutant seule** (« sans regard : [] » partout),
  et aucun mutant n'est vu par aucune assertion — sauf `dimension-off` (mutant du 20/12), qu'un
  `Refusal` de l'outil arrête avant toute assertion.
- **Dix mutants sont vus par une assertion, puis arrêtés par autre chose** : l'assertion seule qui les
  voit retirée, la vérification s'arrête sur une exception qui n'est pas la sienne — `ValueError`
  (`etats-pr-open-admis`, `etats-threshold-retire`, `filtre-etat-off`, `supprime-off`), `KeyError`
  (`champ-manquant-off`, `valeurs-hors-type-off`), `JSONDecodeError` (`out-bom`), `Refusal`
  (`sql-types-app-off`, `sql-values-attribut-supprime-off`, `guid-none-declenche`). Le banc compte un
  mutant tué dès qu'une vérification lève ; la ligne rouge du journal ne pointe donc pas toujours une
  assertion. **Limite nommée.**
- **Les mutants neufs ne sont visibles que du banc** : 13 des 68 nouveaux mutants rougissent l'autotest,
  55 ne le rougissent pas. Un autotest vert et un banc vert ensemble ne disent rien sur ces 55-la.
- **Trois gardes ne rougissent, en tête, qu'un témoin de santé** : `S01 types: AppId` et
  `S04 attributes: AppId` (gardes SQL hors banc) et le mutant `sql-types-app-off` (dans `filtres_sql`) :
  la vérification s'arrête au refus de l'outil, avant toute assertion ciblée. Pour `sql-types-app-off`,
  le témoin par assertion montre que trois assertions ciblées de `filtres_sql` le voient aussi
  (`l.552`, `l.557`, `l.558`) une fois le témoin de santé retiré ; pour `S01` et `S04`, cela n'est pas
  mesuré. **Limite nommée.**
- **Les mutants neufs contre l'autotest, pas seulement contre le banc** : joués sur des copies mutées
  de l'outil (lecteur P23-69 copié à côté), 14 sur 15 rougissaient un contrôle nommé ;
  `json-flottant-arrondi` **survivaît** — aucun contrôle ne lisait un flottant JSON par `read_jsonl`.
  Un contrôle a été ajouté pour cela (l'autotest est passé de 52 à 53). Un banc vert n'aurait rien dit.
- **L'ordre d'un cas compte** : deux fois, un cas ajouté tombait après une mutation du jeu par le cas
  précédent (`types.jsonl` supprimé, ligne JSON invalide ajoutée) et mesurait autre chose que son
  objet. Relire la séquence du dossier de test avant d'ajouter un cas en fin de bloc.

## Ce que web2 joue (critère 4 de l'issue)

La procédure tient. Elle a été jouée une fois, le 23/12 (W2-90) : voir la fin de cette section.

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

**Joué une fois, le 23/12 — W2-90 (rapporté par web2 sur #2457 ; non mesuré ici).** Les quatre
étapes, code 0, sur la base servie (app 60), en lecture seule, avec l'outil de `master` au 23/12
(blob `bcda1d3e…`). Le rapport d'export a dit : `ecarts : aucun` ;
`types : ChangeProposal 0 entite(s) vivante(s) ; Vote 0 entite(s) vivante(s)` ;
`propositions : 0 proposition` ; `votes : 0` ; `lignes ecrites : 0` ;
`ecrit : propositions.jsonl (0 ligne(s))`. Les requêtes ont rendu : `columns`, 52 lignes sur les 6
tables EAV ; `types` et `attributes`, 15 types et 89 attributs ; `values` et `relationships`, 0 ligne.
Contre-mesure de web2, au `sqlcmd`, hors outil : 0 entité des types 393 (`ChangeProposal`) et 394
(`Vote`). Les deux types posés portent tous leurs champs, typés — `ChangeProposal` : Author
(`String`), Column (`String`), CreatedAt (`DateTime`), CurrentValue (`String`), Dataset (`String`),
Pk (`String`), PrUrl (`Hyperlink`), ProposedValue (`String`), Reason (`String`), State (`String`) ;
`Vote` : CreatedAt (`DateTime`), Proposal (`Entity`), Value (`Number`), Voter (`String`).

Ce que W2-90 montre, et ce qu'il ne montre pas :

- **Le T-SQL passe sur la base servie.** Les colonnes d'`INFORMATION_SCHEMA` que les requêtes lisent y
  existent — sans quoi SQL Server aurait refusé la première étape — et le `CONVERT` passe. C'est une
  lecture du compte rendu de web2, pas une mesure de cette lane.
- **Le texte des requêtes n'a pas bougé depuis** : lu sur le diff du 26/12, P24-144 ne touche aucune
  ligne des fonctions qui écrivent le SQL (`query_*`, `emit`, `gate`).
- **La base ne porte ni proposition ni vote.** Le cas « une base qui en porte » — la ligne de bilan
  `ecarts`, le seuil, un `Value` réel, une relation `Vote.Proposal` réelle — reste à voir.
- **Limite nommée, montrée par la sonde annexe de web2 : 174 entités de l'app 60 portent un type qui
  n'est pas un des 15 types de l'app 60** (le type 1, « Default (built in) », de l'app 1). L'outil ne
  les lit pas, par construction : les requêtes ne suivent que les types de l'app 60 (`ct.AppId`,
  `t.AppId`, `e.AppId`) et, parmi eux, les deux types posés. Aucune ligne du rapport ne les mentionne.
  Une proposition ou un vote enregistré sous le type d'une autre application serait hors relevé,
  sans écart nommé.
- web2 a corrigé une empreinte de son premier compte rendu : celle d'un **fichier** dans un clone
  dépend de la machine (fins de ligne). L'empreinte d'outil à publier est celle du **blob**,
  `git rev-parse origin/master:tools/2579-releve-propositions-votes.py`.

## Non vérifié

- **Le T-SQL n'a pas été exécuté par cette lane contre une base 2sxc** : il est imprimé, relu par la
  garde, et joué sur SQLite par le témoin. Il l'a été une fois sur la base servie, le 23/12, par web2
  (W2-90, rapporté ci-dessus, non re-mesuré ici) : les quatre étapes, code 0, avec l'outil de `master`
  au 23/12 — dont le texte des requêtes est celui d'aujourd'hui. Les noms de colonnes
  d'`INFORMATION_SCHEMA` utilisés (`TABLE_NAME`, `COLUMN_NAME`, `DATA_TYPE`, `ORDINAL_POSITION`,
  `IS_NULLABLE`) sont donc lus comme existants sur la base servie, d'après ce compte rendu.
- **Le sens de `TsDynDataRelationship`** (parent = l'entité qui porte le champ) est lu dans le dépôt
  (P23-97, `docs/dnn-localization/2471-w271-anatomie-entite-news-servie-2026-12-13.md`), non mesuré
  sur la base. Un sens inverse donnerait 0 vote partout — le mutant `lien-inverse` montre le cas.
  W2-90 n'y change rien : la base ne porte aucune relation des deux types (0 ligne), le sens du lien
  n'a pas pu y être vu.
- **La forme de `Value` pour un vote** telle que la base la rend (nombre ou chaîne, séparateur,
  chiffres) n'est pas mesurée. Ce qui est mesuré : la grammaire **exacte** que l'outil applique
  (nombre JSON égal à ±1 en décimal exact, ou chaîne ASCII `[+-]?1(.0+)`, espaces de bord ignorés) ;
  toute autre valeur est comptée « hors échelle », dans le rapport, sans arrêter l'export. Si la base
  rend une forme non prévue (un séparateur décimal virgule, par exemple), le rapport la dira par
  `hors echelle=n` — il ne la comptera pas « pour » ; une ligne `Value` absente ou blanche se lit
  `sans valeur=n`, avec sa ligne `ECART` (depuis le 26/12).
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
- **Les instruments hors dépôt ne sont pas dans la PR** : couverture avant/après, inversion par
  assertion, table des entrées, rejeu des trois pas du job — joués depuis le journal du cycle
  (section *Mesures*). Un relecteur ne les rejoue pas depuis la PR seule ; ils sont remis à la
  contre-revue sur demande.
- **Deux vérifications n'ont pas de témoin d'inversion propre** : `sql` et `rapport_vide`. Le témoin
  par assertion du 26/12 en a repris douze autres ; `echelle`, `ecarts` et `votant` ont eu le leur le
  20/12 ; `export_sain` a celui du job.
- **Les interpréteurs hors de 3.12.3, 3.13.16 et 3.14.4** ne sont pas mesurés, ni les systèmes hors de
  Windows et d'Ubuntu. Un seul texte lu par une assertion du banc vient de la bibliothèque standard —
  le refus d'argparse —, et il est mesuré sur ces trois versions ; la lecture qui l'établit ne voit ni
  les textes assemblés, ni les comportements de la bibliothèque standard. La fenêtre exacte des
  versions qui écrivent les choix sans guillemets n'est pas mesurée ici : la contre-revue web2 la
  donne de 3.14.0 à 3.14.4, correctif dans 3.14.5 et plus (rapporté) ; les pages de `gh-130750` et de
  la PR `python/cpython#144983`, lues ici, ne nomment aucune version de sortie. À la première tête de
  la PR, l'assertion n'était mesurée que sur deux versions, et le runner, la troisième, l'a rougie
  (*Gardes et témoins*).

## Mise à jour du 26/12 (P24-144)

Sur l'ordre d'ai-01 du 23/12 sur #458 : le banc du relevé ne voyait pas des gardes de l'outil ;
l'emplacement du fichier de sortie, trois entrées mal formées et deux chiffres périmés étaient à
corriger ; le compte rendu W2-90 entrait dans cette fiche. Chaque point, sa correction et sa mesure :

### 1. Ce que le banc ne voyait pas

L'instrument de couverture joue **toutes** les gardes de l'outil — chaque mutant du banc, chaque
neutralisant d'une ligne de garde Python ou d'un filtre SQL — contre le banc entier, sur un module
neuf. Même instrument avant et après :

| | avant (blobs de `master` au 26/12) | après |
|---|---|---|
| Gardes jouées | 108 (52 du banc, 41 Python et 15 SQL hors banc) | 172 (120 du banc, 37 Python et 15 SQL hors banc) |
| Gardes hors banc vues par le banc | **10** sur 56 | **50** sur 52 |
| Gardes hors banc non vues | **46** | **2** |
| Vérifications | 8 | 17 |
| Comptes du banc | 62 | 140 |

Les 46 gardes non vues passaient **toutes** à l'autotest : ni le banc ni l'autotest ne les voyaient.
Ce n'étaient pas des gardes fausses — l'outil protégeait bien ce qu'elles neutralisent —, c'étaient
des lignes de fixture qui manquaient au banc. L'ordre d'ai-01 en comptait 13, sur un inventoire plus
étroit (campagne déléguée, non listée) ; les familles qu'il nomme ont chacune leur vérification
désormais.

### 2. Les neuf vérifications nouvelles

`colonnes`, `filtres_sql`, `supprimes`, `types`, `emission`, `entrees`, `sans_valeur`,
`garde_export`, `dossier` : chacune joue d'abord son témoin sain (le jeu doit rester celui de la
référence), puis ses assertions de garde ; ses règles et ses mutants sont dans le tableau *Les règles*.
Elles apportent 66 mutants, plus 2 sur des vérifications existantes (`json-invalide-ignore` à
`refus`, `out-defaut-cwd` à `sortie`) : 68 neufs. Un contrat les lie toutes : **une vérification
laisse le module tel qu'elle l'a trouvé** — trouvé en corrigeant `c_emission`, qui laissait une
fonction remplacée derrière elle (*Gardes et témoins*).

### 3. L'emplacement du fichier de sortie

Sans `--out`, le fichier va **dans `--dir`**. Il allait dans le répertoire courant, et la fiche
disait l'inverse ; lancée depuis la racine du dépôt, la commande y laissait `propositions.jsonl`,
qu'aucune règle d'ignore ne couvre. Mesuré sur 60 exports sans `--out` lancés d'ailleurs : écrit
dans le répertoire de travail 21 fois, dans `--dir` 0 fois, avant ; dans `--dir` 60 fois, dans le
répertoire de travail 0 fois, après.

### 4. Les entrées mal formées

Un rowset qui n'est pas de l'UTF-8 (l'UTF-16 de PowerShell 5.1 compris), un octet hors UTF-8, un
caractère NUL, une ligne qui n'est pas un objet JSON : **refus nommé, sortie 2, rien d'écrit**, et
jamais une trace Python. Le message dit la nature de l'entrée et ne recopie pas son contenu. Avant,
sur 96 cas : 50 traces Python ; après : 0 (section *Mesures*).

### 5. Un bulletin sans valeur de vote

Il est un écart nommé — `sans valeur=n` et sa ligne `ECART` — comme un bulletin sans votant, et il
ne compte ni pour ni contre. Avant, il se lisait « hors échelle », sans ligne `ECART`.

### 6. Deux chiffres périmés

La rangée du catalogue (`docs/dnn/README.md`) disait 42 contrôles et 37 mutants ; le commentaire de
mesure du job CI disait 45/45 assertions, 6 vérifications et 37 mutants, et son pas de bilan
exigeait 6 et 37. Mesuré avant ce grain : 53 contrôles, 8 vérifications, 52 mutants. Le catalogue
dit désormais 60 contrôles, 17 vérifications et 120 mutants ; le job cite 140/140, 17
vérifications et 120/120, et ses planchers sont 17 et 120.

### 7. Ce que W2-90 a montré

Le T-SQL passe sur la base servie, et la base ne porte ni proposition ni vote : section
*Ce que web2 joue*. Une limite en est sortie : 174 entités de l'app 60 portent le type d'une autre
application, hors relevé par construction.

### 8. Un témoin qui dépendait du Python du runner

La revue de la PR a lu le job rouge sur la première tête (`2362b610`) : `FAIL emission`, et les pas 2
et 3 non joués. La cause est une assertion de `c_emission` ajoutée par ce grain : elle exigeait les
guillemets qu'argparse met autour des choix, et CPython 3.14.4 — le Python du runner — ne les écrit
pas. Les deux mesures du banc (3.12.3, 3.13.16) portaient sur des versions qui les écrivent. Le retrait
vient d'un `str()` au lieu de `repr()` sur les choix (`gh-117766`) ; la restauration (`gh-130750`, PR
`python/cpython#144983`) est mergée sur `main` le 4 mai 2026, avec des backports en 3.13 et en 3.14
(*Mesures*). L'assertion exige maintenant le reste du refus — l'argument, la valeur refusée, la
mention des choix, les deux dialectes dans l'ordre — et non ces guillemets. Mesuré sous 3.14.4 avant et
après, sous 3.13.16 et 3.12.3 après (*Mesures*) ; cinq sondes montrent qu'elle distingue encore un
refus muet, un refus sans les choix, des choix inversés ou incomplets, une autre valeur refusée. Ce
que disait la fiche a suivi : la preuve que le banc ne dépend pas de l'hôte nomme désormais ses
interpréteurs, et sa limite est écrite ci-dessous.

### 9. Limites nommées

- Le banc compte un mutant tué dès qu'une vérification lève : `dimension-off` meurt d'un `Refusal`
  de l'outil, sans qu'aucune assertion ne le voie ; dix autres sont vus par une assertion, puis
  arrêtés par une exception qui n'est pas la sienne (*Gardes et témoins*).
- `S01 types: AppId` et `S04 attributes: AppId` ne rougissent, en tête, qu'un témoin de santé.
- `champs-sans-nom` et `sans-vote-zero` sont des neutralisants **sans effet observable** : ni le
  banc ni l'autotest ne peuvent les voir, et ce ne sont pas des gardes qui manquent.
- Tolérance écrite dans l'outil : un champ exigé dont le type d'attribut est `NULL` (lu `None`) n'est
  pas tenu pour porté par un autre type d'attribut — il passe.
- Un `--out` qui est un répertoire, une entrée que le système refuse d'ouvrir : sortie 1
  (`ERREUR :` ou `ERREUR entree :`), sans trace Python — pas un refus nommé en sortie 2.
- Un texte UTF-16 **sans** BOM est refusé sous deux libellés, selon son contenu : `caractere NUL lu`,
  ou `octet hors UTF-8 a la position N`.
- `export` ne lit pas `columns.jsonl` : ce fichier mal formé le laisse en sortie 0 (8 cas sur 96).
- Le témoin d'inversion du job n'éprouve que `export_sain` ; les autres vérifications ont le leur
  hors CI, sauf `sql` et `rapport_vide`.
- **La base servie ne porte ni proposition ni vote** (rapporté : mesuré par P24-114 le 2026-12-10,
  puis par W2-90 le 23/12 — 0 entité des types 393 et 394, au `sqlcmd`, hors outil ; non mesuré par
  cette lane) : le premier relevé sur une base qui en porte est une découverte à qualifier avant
  toute PR. N'y sont donc pas mesurés : la ligne de bilan `ecarts` sur des données réelles, une
  valeur `Value` réelle, une relation `Vote.Proposal` réelle.
- **Interpréteurs mesurés : 3.12.3, 3.13.16, 3.14.4 ; systèmes : Windows, Ubuntu.** Toute autre
  version (3.13.15 et 3.14.7 : rapportés par la contre-revue, non mesurés ici) et tout autre système
  ne sont pas mesurés. Le Python du
  runner n'est pas épinglé par le job : il suit `ubuntu-latest`. Une dépendance de libellé nouvelle
  ne se voit qu'en rejouant sous le Python du runner, sinon à la CI — c'est ainsi que celle de
  `emission` est apparue (*Gardes et témoins*).
