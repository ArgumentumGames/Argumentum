# P24-219 — les cibles, les titres et les identifiants lisibles, épinglés par la garde

Suite de P24-205 (#2813) : la garde des définitions de types 2sxc laissait passer six
mutations que la base servie ne voit pas non plus. Le grain épingle ce qui était lu à la
main : **la cible de chaque relation**, **le champ titre de chaque type** et
**l'identifiant lisible** des trois types que l'import recrée.

## 1. Ce que le grain demande, mot pour mot

Contre-revue d'ai-01 sur #2837 (`c.8291385964`, 01/01 21:30Z) : onze mutations
jouées à sa main sur les six fichiers, **cinq rougissent, six passent au vert** —
`Virtue.Family`, `Virtue.Parent`, `Virtue.Author` ou `Scenario.Category` tournés
vers un autre type ; le titre de `Virtue` déplacé de `Name` à `Pk` ; l'identifiant
de `Vote` remplacé par un GUID quelconque. « Vos fichiers sont justes aujourd'hui,
j'ai lu les cibles une à une. Mais rien ne verrait une cible se dérégler. »

La suite de l'avis (`c.8291425613`, 01/01 21:32Z) fait de P24-219 le grain qui
prend **quatre points** : les cibles, titres et identifiants lisibles à épingler ;
le § 3.2 de la note de modèle ; la ligne datée sur D1 ; et la phrase du `README.md`
du dossier, à réécrire d'après ce qui a été mesuré le 01/01 (`c.8270221795`).

**Reprise après la contre-lecture de po-2023** (`c.8304707263`, 02/01 10:25Z), sur
la réserve seule : « Conséquence : la garde peut accepter la perte de la relation
qui porte les blocs de la page, alors que le champ est toujours présent et sans
cible. Proposé : exiger `Type == Entity` aussi pour ces quatre entrées, avec témoin
de cette mutation ». Avis d'ai-01 (`c.8307119207`, 02/01 12:45Z) : « Les quatre
relations sans cible doivent aussi rester des relations : exige `Type == Entity`
pour elles, avec le mutant qui change `Fallacy.InnerContent` en texte. Les
dix-huit autres l'ont déjà. » Le § 2.1 dit ce que la garde fait désormais, le § 3.1
ce que le banc en tient.

## 2. Les trois clauses

### 2.1 Les cibles des relations

Chaque champ de type `Entity` vise un type ; la cible est **épinglée**, champ par
champ. Les trois `Original` ne sont pas repris ici : la clause du grain les
épingle déjà (une seule valeur, et sa propre cible).

| Type | Champ | Vise | Source |
|---|---|---|---|
| `Fallacy` | `Parent`, `Family`, `Subfamily`, `SubsubFamily` | `Fallacy` | mesuré (dépôt) |
| `Fallacy` | `Author` | `Contributor` | mesuré (dépôt) |
| `Fallacy` | `Licence` | `License` | mesuré (dépôt) |
| `Virtue` | `Parent`, `Family`, `Subfamily`, `SubsubFamily` | `Virtue` | mesuré (dépôt) |
| `Virtue` | `Author` | `Contributor` | mesuré (dépôt) |
| `Virtue` | `Licence` | `License` | mesuré (dépôt) |
| `Scenario` | `Category`, `Subcategory` | `Scenario` | mesuré (dépôt), confirmé le 01/01 par ai-01 |
| `Comment` | `ParentComment` | `Comment` | mesuré (dépôt) |
| `FieldReport` | `Fallacy` | `Fallacy` | mesuré (dépôt) |
| `FieldReport` | `Scenario` | `Scenario` | mesuré (dépôt) |
| `FieldReport` | `Contributor` | `Contributor` | mesuré (dépôt) |

**Dix-huit relations** sont ainsi épinglées par la clause nouvelle ; avec les
trois `Original` de la clause du grain, **vingt et une relations** sont épinglées
au total.

Quatre champs **n'ont pas de cible, et c'est voulu** : `Fallacy.InnerContent`,
`Virtue.InnerContent`, `Scenario.InnerContent` et `Vote.Version`. La garde le
dit : une cible posée sur l'un d'eux est refusée.

**Sans cible ne veut pas dire sans relation.** La première poussée de ce grain
exigeait `Type == Entity` pour les dix-huit relations ciblées, et pour rien
d'autre. Jouée sur la garde de cette poussée (`940da3581`), la mutation de po-2023
— `Type` passé de `Entity` à `String`, le mode de saisie de `entity-content-blocks`
à `string-default`, `@All.String.InputType` synchronisé, la métadonnée `@Entity`
laissée en place — rendait **`VERDICT : VERT`, aucun problème**, sur les trois
`InnerContent` (mesuré le 02/01 par l'outil lui-même, en ligne de commande, sur une
copie des six définitions). Le champ restait, son nom aussi : seule disparaissait
la relation qui porte les blocs de la page. `Vote.Version` était déjà refusé, par
la clause du grain. La garde exige maintenant `Type == Entity` pour les quatre,
du même motif que les dix-huit autres, et le refus le dit :
`Fallacy.InnerContent : type « String » (attendu « Entity » : sans cible ne veut
pas dire sans relation)`.

Elle n'exige pas, pour ces quatre, la métadonnée `@Entity` : la réserve porte sur
le type, et ce n'était pas exigé avant. Mesuré le 02/01 : un champ sans cible qui
perd cette métadonnée en gardant `Type == Entity` passe encore la garde (les
quatre), alors qu'une relation ciblée dans le même état est refusée
(`Virtue.Family : metadonnee @Entity absente`). Le point est laissé à l'avis
complet de po-2023 : je n'ai pas mesuré ce que 2sxc fait d'un champ `Entity` sans
cette métadonnée.

### 2.2 Le champ titre de chaque type

| Type | Champ titre |
|---|---|
| `Fallacy` | `Name` |
| `Virtue` | `Name` |
| `Scenario` | `Title` |
| `Comment` | `Text` |
| `FieldReport` | `Argument` |
| `Vote` | `Voter` |

Le *nombre* de champs titre est déjà compté par la famille 1 (un seul attendu) ;
la clause d'ici dit **lequel**. C'est elle qui distingue un type au bon titre d'un
type dont le titre a changé de champ.

### 2.3 Les identifiants lisibles

`Comment`, `FieldReport` et `Vote` sont **recréés par l'import** : ils gardent un
identifiant lisible, leur nom. `Fallacy`, `Virtue` et `Scenario` portent le GUID
du type déjà posé — c'est la famille 4, déjà en place depuis P24-205.

## 3. Le banc, et ce qu'il prouve

Le banc passe de 36 à **40 cas** et de 18 à **21 mutants** : un mutant par clause
nouvelle, plus un cas par refus nouveau.

Les trois mutants de P24-219 :

| Mutant | Ce qu'il neutralise | Le document temoin |
|---|---|---|
| une relation peut viser un autre type | `controle_cibles` | `Virtue.Family` tourné vers `Fallacy` |
| le champ titre d'un type peut changer | `controle_titres` | le titre de `Virtue` déplacé de `Name` sur `Example` |
| un identifiant lisible peut devenir un guid | `controle_identifiants_lisibles` | l'`Id` de `Vote` devient `11111111-2222-3333-4444-555555555555` |

Le mutant du titre **déplace** le titre au lieu de l'effacer : effacer
`IsTitle` laisserait le type sans titre, et la famille 1 le refuserait de son
propre chef — le mutant ne serait pas tué par la clause qu'il neutralise.

### 3.1 Après la contre-lecture de po-2023 (02/01) : deux cas, deux mutants

Le banc passe de 40 à **42 cas** et de 21 à **23 mutants**. Chaque moitié de
l'exigence de type `Entity` a désormais son cas et son mutant : les quatre champs
sans cible d'un côté, les dix-huit relations ciblées de l'autre.

| Cas | Ce qu'il joue | Ce qu'il exige |
|---|---|---|
| `test_une_relation_sans_cible_devenue_texte_est_refusee` | les quatre champs sans cible, l'un après l'autre (quatre sous-cas) : `Type` passé à `String`, mode `string-default`, `@All` synchronisé | un refus qui nomme le champ et dit « sans cible ne veut pas dire sans relation » |
| `test_une_relation_ciblee_devenue_texte_est_refusee` | `Virtue.Family` devenue du texte | un refus qui nomme le champ et dit « attendu « Entity » » |

| Mutant | Ce qu'il neutralise | Le document témoin |
|---|---|---|
| un champ sans cible peut devenir du texte | l'exigence de type `Entity` des quatre champs sans cible | `Fallacy.InnerContent` devenu du texte (la mutation de po-2023) |
| une relation ciblée peut devenir du texte | l'exigence de type `Entity` des dix-huit relations ciblées | `Virtue.Family` devenu du texte |

Le second cas et son mutant **ne viennent pas de la réserve**. En la traitant, j'ai
retiré de la garde les cinq lignes qui exigent `Type == Entity` pour les dix-huit
relations ciblées, et joué le banc de la première poussée (40 cas, 21 mutants)
contre la garde amputée : **`Ran 40 tests`, `OK`, `BATTERIE : 21 mutants joues, 21
tues`** (mesuré le 02/01). La clause était là ; aucun cas ne la tenait. L'avis
d'ai-01 la donnait acquise (« Les dix-huit autres l'ont déjà ») : vrai de la
clause, faux de son témoin.

Ce que disent les témoins (mesuré le 02/01 : le banc de 42 cas et 23 mutants, joué
contre la garde de la première poussée telle quelle, puis contre la garde corrigée,
dans un arbre réduit — outils, définitions, `Entity.cs`, bundles — amputée d'un
bloc) :

| Garde jouée | `Ran` | Verdict | Ce qui est rouge |
|---|---|---|---|
| celle de `940da3581` (avant la correction) | 42 | `FAILED (failures=5)` | les quatre sous-cas « sans cible » ; la batterie (un mutant levé : son ancre n'existe pas) |
| corrigée, sans la clause des quatre champs sans cible | 42 | `FAILED (failures=5)` | les quatre sous-cas « sans cible » ; la batterie (un levé) |
| corrigée, sans la clause des dix-huit relations ciblées | 42 | `FAILED (failures=2)` | le cas « relation ciblée » ; la batterie (un levé) |
| corrigée, entière | 42 | `OK` | rien |

Chaque cas ne rougit que de la moitié qui le concerne, et les deux nouveaux
mutants, joués seuls, sont tués. Dans les quatre sous-cas « sans cible »,
`Vote.Version` était déjà refusé avant la correction, par la clause du grain :
c'est le *motif* qui manquait, et c'est le motif que le cas exige.

La table complète de la campagne après la reprise (23 mutants), copiée de sa
sortie — une rangée par ligne `MUTANT | …` du banc :

| Mutant | Verdict | Ce que dit la campagne |
|---|---|---|
| `le mode de saisie n'est plus exige` | tue | le mutant accepte le document que la garde doit refuser |
| `le mode « unknown » est accepte` | tue | le mutant accepte le document que la garde doit refuser |
| `un mode hors catalogue est accepte` | tue | le mutant accepte le document que la garde doit refuser |
| `un champ sans type est accepte` | tue | le mutant accepte le document que la garde doit refuser |
| `deux champs titre sont acceptes` | tue | le mutant accepte le document que la garde doit refuser |
| `un Original a plusieurs valeurs est accepte` | tue | le mutant accepte le document que la garde doit refuser |
| `un champ attendu peut disparaitre` | tue | le mutant accepte le document que la garde doit refuser |
| `un champ d'Entity.cs peut n'etre declare par personne` | tue | le mutant accepte le document que la garde doit refuser |
| `un nom de type avec une espace est accepte` | tue | le mutant accepte le document que la garde doit refuser |
| `un nom de champ avec une espace est accepte` | tue | le mutant accepte le document que la garde doit refuser |
| `la metadonnee @All peut contredire le champ` | tue | le mutant accepte le document que la garde doit refuser |
| `la comparaison a Entity.cs peut disparaitre` | tue | le mutant accepte le document que la garde doit refuser |
| `les clauses du grain peuvent disparaitre` | tue | le mutant accepte le document que la garde doit refuser |
| `l'identifiant de Fallacy peut changer` | tue | le mutant accepte le document que la garde doit refuser |
| `l'identifiant de Virtue peut changer` | tue | le mutant accepte le document que la garde doit refuser |
| `l'identifiant de Scenario peut changer` | tue | le mutant accepte le document que la garde doit refuser |
| `les lignes de saisie peuvent disparaitre` | tue | le mutant accepte le document que la garde doit refuser |
| `un champ partage peut disparaitre` | tue | le mutant accepte le document que la garde doit refuser |
| `une relation peut viser un autre type` | tue | le mutant accepte le document que la garde doit refuser |
| `le champ titre d'un type peut changer` | tue | le mutant accepte le document que la garde doit refuser |
| `un identifiant lisible peut devenir un guid` | tue | le mutant accepte le document que la garde doit refuser |
| `un champ sans cible peut devenir du texte` | tue | le mutant accepte le document que la garde doit refuser |
| `une relation ciblee peut devenir du texte` | tue | le mutant accepte le document que la garde doit refuser |

## 4. Les mesures

| Mesure | Avant P24-219 | Première poussée | Après la reprise (02/01) | Nature |
|---|---|---|---|---|
| cas du banc | 36 | 40 | **42** | mesuré (`Ran 42 tests`) |
| mutants joués / tués | 18 / 18 | 21 / 21 | **23 / 23** | mesuré (`BATTERIE : 23 mutants joues, 23 tues, 0 non vus, 0 casses, 0 leves`) |
| relations dont la cible est épinglée | 3 (`Original`) | 21 | **21** | mesuré (18 dans la clause nouvelle + 3 dans la clause du grain) |
| champs sans cible tenus à `Entity` par `controle_cibles` | 0 | 0 | **4** | mesuré (les quatre entrées de `SANS_CIBLE`, chacune refusée avec le motif de la clause) |
| champs titre épinglés | 0 | 6 | **6** | mesuré |
| identifiants lisibles épinglés | 0 | 3 | **3** | mesuré |
| plancher du job CI | 36 cas / 18 mutants | 40 cas / 21 mutants | **42 cas / 23 mutants** | mesuré (`.github/workflows/python-tools-tests.yml`) |

Les deux premières colonnes recopient le tableau de la première poussée (mesuré le
02/01 avant 12:45Z) ; la troisième est mesurée après la reprise. Les comptes du
banc se lisent aussi par la commande `--contrat` :
`{"cas": 42, "mutants": 23, "plancher_auto_test": 8}`.

Sur l'arbre de la reprise :

```
python -I -X utf8 tools/2813-p24-205-types-modele.py
VERDICT : VERT
types : 6 | champs : 76 | modes de saisie connus : 26 | Entity.cs : 26 champs

python -I -X utf8 tools/test_2813-p24-205-types-modele.py
Ran 42 tests
OK
BATTERIE : 23 mutants joues, 23 tues, 0 non vus, 0 casses, 0 leves
SELFTEST: 8/8
```

## 5. Les quatre points, un par un

1. **Les clauses** : c'est le § 2 de cette fiche.
2. **Le § 3.2 de la note de modèle** (`docs/dnn/2457-modele-site-collaboratif-2026-12-03.md`) :
   il disait que `Virtue` est posé avec l'identifiant `9464c618-6e42-4907-b089-cb6260732a85`,
   cinq champs et zéro fiche. Le site porte `f0d259f5-a574-716b-6b27-41fc14fea848`,
   seize champs et **223** fiches (RAPPORTÉ : mesuré par ai-01 sur l'export natif de
   l'application servie, sauvegarde du 01/01 00:42Z, `c.8291385964`). Corrigé.
3. **La ligne datée sur D1** (`docs/dnn/2581-w2-70-types-cle-2026-12-28.md`) : D1
   épinglait le `StaticName` du `Virtue` **à créer** ; il n'a pas été appliqué à
   `Virtue`, le type ayant été créé par l'administration native.
4. **La phrase du `README.md` du dossier** sur l'import : elle disait que l'import
   « a été joué par une autre lane (A01-19, 30/12), sur le serveur ». Ce que le
   01/01 mesure, c'est autre chose, et c'est écrit dans la phrase.

## 6. Ce qui n'est pas vérifié

- **Que l'import de ces fichiers passe** : l'import a été joué le 01/01 par ai-01
  sur une définition neuve et sur une définition de même `Id` ; l'import de *ces*
  six fichiers n'a pas été rejoué (A01-28).
- **Que les cibles des relations du site soient celles du dépôt** : l'export natif
  porte des **attributs** de type « Entity » sans configuration, et les cibles
  n'y sont écrites nulle part (mesuré le 01/01, `c.8269678593`). Les cibles
  épinglées ici sont donc celles **du dépôt**, pas celles de la base servie ;
  pour `Scenario.Category` et `Scenario.Subcategory`, ai-01 les confirme par les
  362 relations comptées (RAPPORTÉ).
- **Que `Contributor` et `License` existent** : ce sont des types 2sxc standard,
  absents des six définitions du dépôt ; la garde épingle la **chaîne** qu'ils
  portent, elle ne vérifie pas que le type existe.
- **Que `Number.RowCount` soit lu par l'administration** : inchangé depuis
  P24-205.
- **Que les quatre champs sans cible portent leur métadonnée `@Entity`** : la garde
  ne l'exige pas pour eux (pour les dix-huit relations ciblées, si). C'est mesuré
  (§ 2.1), et ce n'est pas tranché : la réserve portait sur le type.

*po-2024*
