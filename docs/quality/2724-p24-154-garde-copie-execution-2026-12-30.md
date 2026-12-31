# P24-154 — La garde de relecture de la copie du registre : une injection de faute l'éprouve

Date : 2026-12-30 · Grain du pool #458 · Rattachement : **#2724** · Fichiers :
`tools/test_458-derive-run-registry.py` (**modifié**), `tools/458-derive-run-registry.py` (lu,
**non modifié**), `docs/dnn-localization/eav-content.csv` (lu, **non modifié**)

**Ce que la relecture demandait.** La contre-revue de web2 sur le grain pose trois remarques.
La première, seule, ouvre un changement ; les deux autres sont des questions de forme dont la
réponse est « elle ne décrit plus rien ».

## Remarque 1 — une garde que rien n'éprouvait

La garde en cause est celle de l'outil `tools/458-derive-run-registry.py`, qui écrit la copie
d'exécution du registre que les outils de pose lisent :

```python
    sortie = ecrire(rangees)
    if lire(sortie) != rangees:
        refus.append("la copie relue diffère du registre")
```

Elle compare **la copie que l'outil écrit** à **ce qu'il vient de lire**. Aucun contenu du
registre ne peut la déclencher : elle ne dépend que du pas d'écriture. Un mutant qui la retire
laisse le banc de `master` **vert** — mesuré le 30/12 : 7 cas, `OK`, code 0, aucun rouge. La
défense n'était donc prouvée par rien, et une régression du pas d'écriture (une colonne perdue,
une ligne mangée) serait passée inaperçue.

web2 proposait deux suites défendables, sans trancher : **(a)** couvrir la branche par une
injection de faute explicite dans le banc — le mutant meurt, la défense reste prouvée ;
**(b)** reconnaître la garde comme un auto-contrôle de l'outil, la supprimer, et le dire — le
banc perd alors un cas, qu'il faut écrire.

**Choix : (a).** La garde protège le seul moment où l'outil peut se tromper sans que le registre
le lui dise : l'écriture. La supprimer reviendrait à admettre que la copie servie peut différer
du registre sans que personne ne le voie. Elle reste, et elle est désormais éprouvée.

## Le cas neuf : une injection de faute dans le pas d'écriture

`tools/test_458-derive-run-registry.py` passe de **7 à 8 cas**. Le cas neuf,
`test_8_une_copie_reprise_differente_du_registre_est_refusee` :

1. lit le source de l'outil **dans le dépôt** et y plante une faute unique dans le pas
   d'écriture — la copie écrite perd sa dernière colonne ;
2. écrit cette copie **dans un dossier de travail** — **aucun fichier du dépôt n'est touché** ;
3. joue l'outil fautif sur le registre committé, et exige : un code de sortie **non nul**, le
   message `la copie relue diffère du registre`, **exactement une** ligne `STOP:` (l'écart
   nommé, et lui seul), et **aucune copie écrite**.

Le défaut est dans l'écriture, pas dans la lecture : les refus que l'outil tire du registre
restent justes, et c'est la relecture de la copie qui doit s'en apercevoir. Le cas joue donc la
garde, pas le contenu du registre.

**Comment la copie se joue (révisé le 30/12 au soir, puis après la remarque du 30/12 à 21:23Z).**
À la place de l'outil : un gestionnaire de contexte, `outil_au_banc`, écrit la copie fautive
**hors du dépôt**, fait pointer `OUTIL` vers elle le temps du bloc, puis **remet l'outil du
banc en sortant — même si le bloc lève** (`finally`). `jouer()` est redevenue celle de `master`,
octet pour octet. Une première version lui ajoutait un paramètre `outil`, et la ligne
de lancement de `jouer()` est aussi celle que #2819 modifie (`-X utf8`) : *mesuré* avant la
révision, `git merge-tree --write-tree ae9d44d9 b0296ab9` répondait `CONFLICT (content)` sur
`tools/test_458-derive-run-registry.py` — les deux PR se seraient contredites à la fusion, dans
un ordre comme dans l'autre. Piège du remplacement : `outil_fautif()` lit `OUTIL`, donc le
source fautif est calculé **avant** lui. Après la révision : *mesuré*, la même commande sur
l'arbre de la révision répond `0` (contre `1` avant), et le banc **fusionné** (révision × #2819)
est vert — `Ran 8 tests`, `OK`.

### La remise de l'outil du banc : deux mutants que rien n'éprouvait

La remise de `OUTIL` n'était contrôlée par rien : un banc privé de remise reste vert. *Mesuré* —
même lanceur, deux artefacts (le banc de la révision précédente, `b046fbd8`, et celui de
cette-ci), trois mutants du **banc** (pas de l'outil), chacun joué sur le banc entier :

| Mutant du banc | Avant (`b046fbd8`) | Après (cette révision) |
|---|---|---|
| la remise n'existe plus | `Ran 8 tests`, `OK` — **survit** | `Ran 8 tests`, `FAILED (failures=1)` — **meurt** |
| la remise est hors du `finally` (chemin normal seul) | `Ran 8 tests`, `OK` — **survit** | `Ran 8 tests`, `FAILED (failures=1)` — **meurt** |
| la remise a lieu avant que la copie ne soit jouée | `Ran 8 tests`, `FAILED (failures=1)` | `Ran 8 tests`, `FAILED (failures=1)` |

Le tueur est le cas 8 dans les trois morts : `AssertionError: … is not … : l'outil du banc doit
être remis quand le bloc lève` pour la remise absente et pour la remise hors du `finally` ;
`AssertionError: 0 == 0 : la garde doit refuser l'écart` pour la remise avant le tour. Un
rouge **par le fait**, pas une erreur de syntaxe : le mutant « `finally:` → `else:` » n'est pas
un mutant (`else` sans `except` ne compile pas) — il a été remplacé par « la remise hors du
`finally` », qui compile et qui survit.

Le **nombre de cas ne change pas** : le cas 8 contrôle la remise sur les **deux sorties** du
bloc — qui lève, puis nominale.

## Avant / après : le même instrument sur deux artefacts

Les quatre combinaisons sont jouées dans une **arbre temporaire** (le dépôt n'est jamais
modifié) : deux bancs — celui de `origin/master`, 7 cas, et celui du grain, 8 cas — x deux
outils, sain et mutant (garde retirée).

| Banc | Outil sain | Outil mutant (garde retirée) |
|---|---|---|
| `master` (7 cas) | code 0, `Ran 7 tests`, `OK` | code 0, `Ran 7 tests`, `OK` — **le mutant survit** |
| grain (8 cas) | code 0, `Ran 8 tests`, `OK` | code 1, `Ran 8 tests`, `FAILED (failures=1)` — **le mutant meurt** |

Le tueur est nommé : `test_8_une_copie_reprise_differente_du_registre_est_refusee`, sur
`AssertionError: 0 == 0 : la garde doit refuser l'écart` — un rouge **par le fait**, pas par une
erreur de syntaxe. Les sept autres cas restent verts sous le mutant : le rouge est bien celui du
cas neuf.

**Condition de siège.** Ces quatre verdicts sont mesurés sur un poste dont la sortie standard est
en UTF-8 (`sys.stdout.encoding` = `utf-8`, `locale.getpreferredencoding()` = `cp65001`, mesuré le
30/12) ; ils ne se transposent pas tels quels sur un poste cp1252. Le banc lance l'outil avec `-I`,
mode isolé qui **ignore `PYTHONIOENCODING`** : l'enfant écrit alors sa sortie d'erreur dans la
page de codes du poste, le banc la relit en UTF-8, et les messages accentués arrivent abimés — les
rouges apparaissent alors sur des cas qui ne portent pas le défaut. Ce défaut est **indépendant du
grain** : web2 mesure que sur `master`, la campagne `01-derive` rougit dans un tel siège (rapporté,
non mesuré ici). Le remède est `-X utf8` **sur le lancement**, pas dans l'environnement ; web2
attribue cette correction à #2819 (P24-202 b), que je n'ai pas lu (rapporté, non vérifié ici). « Le
banc est vert » est donc un énoncé **sur un siège UTF-8**.

Empreintes des artefacts joués (sha256, **remesurées le 30/12 au soir sur la forme révisée, puis
après la remarque de 21:23Z**) :
banc de `master` `0969ed63…`, banc du grain `59a53f45…`, outil `6675d934…`. La rangée « grain »
du tableau est rejouée sur cette forme : mêmes verdicts — `Ran 8 tests`, `OK` ; sous le mutant,
`Ran 8 tests`, `FAILED (failures=1)`, même tueur, même assertion. Une seconde passe, dans l'arbre
du grain, a muté le fichier de l'**outil** puis l'a restauré **par copie** (jamais
`git checkout --`) : sha256 identique avant et après (`6675d934…`).

## La révision mesurée : `454991e3`

*Mesuré* le 30/12 au soir, sur la révision `454991e3` (banc `59a53f45…`). Un commit ne peut pas
porter son propre identifiant : la tête de la PR est un ajout de **documentation** au-dessus
d'elle, qui ne touche que cette fiche et sa rangée d'index — le banc, l'outil et le registre y
sont ceux de la révision mesurée.

- le banc : `Ran 8 tests`, `OK` (2,32 s) ;
- `tools/test_docs-index-contract.py` : `Ran 10 tests`, `OK` ;
- `tools/458-p24-97-insert.py check docs/quality/README.md .github/workflows/python-tools-tests.yml` :
  code 0 ; son propre banc : `Ran 40 tests`, `OK` ;
- `git merge-tree --write-tree 454991e3 <tête voisine>` : **code 0** pour les cinq paires
  voisines, et le banc **fusionné** est vert dans les cinq. Les arbres fusionnés sont
  extraits **hors du dépôt** (`git archive` de l'arbre rendu par `merge-tree`) ; le dépôt
  n'est jamais modifié.

| Paire | `merge-tree` | Banc fusionné |
|---|---|---|
| #2819 (`b0296ab9`) | code 0 | `Ran 8 tests`, `OK` |
| #2820 (`8e6344d1`, tête neuve) | code 0 | `Ran 8 tests`, `OK` |
| #2822 (`59a902d2`) | code 0 | `Ran 8 tests`, `OK` |
| #2811 (`1420b395`) | code 0 | `Ran 8 tests`, `OK` |
| `origin/master` (`1991631c`) | code 0 | `Ran 8 tests`, `OK` |

## Remarques 2 et 3 : elles ne décrivent plus rien

Remesuré par moi le 30/12 sur le registre committé — `docs/dnn-localization/eav-content.csv`,
**685 rangées**, 1 239 795 octets, **sans** marque d'ordre des octets, 15 colonnes, aucune clé en
double — et sur la page servie.

**Remarque 2 — le mot « légère ».** Cherché sous les deux écritures, casse indifférente :

| Motif | Occurrences dans les huit colonnes de langue | Ailleurs dans le registre |
|---|---:|---:|
| `legere` (sans accent) | **0** | **0** |
| `léger` / `légère` / `légères` (accentué) | **0** | **0** |
| témoin : `cartes` | **181** occurrences (casse indifférente) sur **79 cellules**, **65 rangées** distinctes | 0 |

Le témoin prouve que l'instrument sait voir un 1. Le périmètre est explicite : 181 occurrences
**casse indifférente**, portées par 79 **cellules** de 65 **rangées** distinctes ; casse exacte, le
même témoin compte 166 occurrences sur 72 cellules et 58 rangées. Un compte sans son périmètre ne
se re-mesure pas. Le titre français de la carte « light » est
« Cartes numériques web en petit format » ; la page servie `/Téléchargements` (HTTP 200) sert
exactement ce titre. La remarque ne décrit donc plus rien.

**Remarque 3 — la description de l'archive des cartes mentales.** Les huit langues de la rangée
`field=Description` de la carte `C0CAF546…` :

| Langue | Caractères | Nomme un fichier | Porte un chiffre |
|---|---:|---|---|
| fr | **593** | non | non |
| en | 519 | non | non |
| ru | 617 | non | non |
| pt | 603 | non | non |
| es | 631 | non | non |
| ar | 462 | non | non |
| fa | 536 | non | non |
| zh | 176 | non | non |

« Nomme un fichier » = une extension `.zip`, `.pdf`, `.png`, `.svg`, `.jpeg` ou `.jpg` ;
« porte un chiffre » = un caractère `0`-`9`. La description française fait **593 caractères**,
comme mesurée par web2 ; la page servie sert le titre « MindMap de la Taxonomie des arguments
fallacieux », identique au titre français du registre, et une description qui ne nomme ni
fichier ni nombre. La remarque « quatre fichiers sur cinq, le cinquième non nommé » ne décrit
plus rien.

## Ce qui n'a pas été vérifié

- **La page servie n'est pas rejouée par un instrument** : le titre et les descriptions lus le
  30/12 viennent d'une **lecture** de la page, pas d'un banc. Un banc qui serve la page et
  compare ses chaînes au registre serait la suite naturelle ; il n'est pas écrit.
- **Le workflow** `.github/workflows/python-tools-tests.yml` dit encore « 7 cas » dans le
  commentaire du job `eav-derive-run-registry`. Ce fichier n'est pas le mien — aucun compte de
  la flotte ne peut le pousser — et le commentaire est signalé au coordinateur et à web2. Le
  job ne **compte** aucun cas : il lance le banc et lit son code de sortie ; le banc ne devient
  pas rouge de ce commentaire.
- **Linux** : le cas neuf écrit une copie de l'outil et la lance ; il n'a été joué que sous
  Windows (le runner de la CI joue ce banc sous `ubuntu-latest`). Le comportement de la CI n'est
  pas mesuré ici.
- **La mutation de l'outil** est un retrait de garde. Un mutant qui **change** la garde (par
  exemple une comparaison qui ne compare plus la bonne chose) n'a pas été joué : la garde
  n'a qu'une ligne, et un cas qui la tient ne prouve pas chaque écriture possible de cette ligne.

## Commandes

```bash
python -I -X utf8 tools/test_458-derive-run-registry.py   # le banc, 8 cas
```

*po-2024*
