# #2438 — pilote de requalification des liens transverses : la tranche `6.3.3` de la famille « Tricherie »

- **Issue** : #2438 (pilotage des liens transverses), pool #458 point 9 (ordre po-2024)
- **Lane** : po-2024
- **Date** : 2027-01-01
- **Base** : `master` `d9647bfc` (blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`)
- **Statut** : lecture seule — aucune cellule du CSV n’est modifiée par ce dossier
- **Révision** : 2027-01-01, après les deux contre-revues de web2 sur #2861 — cinq verdicts
  changent (01, 02, 06, 07, 12) ; aucune rencontre n’est tranchée sur la seule autorité de la
  contre-lecture, chacune l’est par l’épreuve (§4)

---

## 1. Ce que ce pilote fait, et ce qu’il ne fait pas

**Il fait** : il lit les **24 liens transverses sortants** dont la source est dans la tranche `6.3.3`
de la famille « Tricherie » (racine 6), et rend un verdict argumenté pour chacun, sur la grille des
huit verbes (§3). Les 24 verdicts sont dans le §5 ; les cinq rencontres de la première lecture et
les décisions prises après contre-lecture sont dans le §4 ; les constats hors verdict sont dans le §6.4.

**Il ne fait pas** :

- il ne modifie **aucune** cellule du CSV — la PR d’application, une seule pour toute la famille, est
  un autre grain ;
- il ne tranche **aucune** question de taxonomie (faut-il fusionner deux positions quasi identiques ?),
  il les relève ;
- il ne rejoue **pas** les passes en navigateur ni la régénération : il ne parle que de la couche de
  liens, qui est monolingue.

**C’est la dernière tranche de la famille.** Les six lectures de la famille « Tricherie » se
complètent ici : `6.1` (45 liens), `6.2` (34), `6.3.1.1` (40), `6.3.1.2` (41), `6.3.2` (26, dossier
voisin) et `6.3.3` (24, ici) — soit **210 liens sortants**, le compte exact de la famille. La
somme des verdicts des six dossiers est au §7.

---

## 2. Le corpus mesuré

**Mesuré** sur `master` `d9647bfc` : blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`, sha256
`2a4ebc6da3ccafb23130302aa47611218c39f9cf6533d8280ed316e1a788f230`, 4 192 289 octets — 1 408 nœuds,
175 cartes, 568 liens transverses.

La tranche :

| mesure | valeur |
|---|---:|
| liens sortants | 24 |
| sources distinctes | 18 |
| cibles distinctes | 20 |
| liens internes à la famille « Tricherie » | 13 |
| entre **frères** | 13 |
| hors hiérarchie | 11 |
| liens sous un verbe **dirigé** (`précède`, `dénonce`, `exploite`, `permet`) | 15 |
| liens sous un verbe **symétrique** (`s’oppose à`, `inverse`, `reflète`, `est apparenté à`) | 9 |
| nœuds touchés (sources + cibles, 9 comptés deux fois) | 29 |

Par verbe : `Leverages` 14, `Opposes` 4, `IsRelatedTo` 3, `Inverts` 2, `PredatesOn` 1.

Découpage interne, mesuré : `6.3.3` porte 24 liens ; `6.3.3.1` 6 (dont 1 lien dont la source est le
nœud `6.3.3.1` lui-même, `6.3.3.1.1` 1, `6.3.3.1.4` 2, `6.3.3.1.5` 1, `6.3.3.1.6` 1) ; `6.3.3.2` 2
(dont 1 lien dont la source est le nœud `6.3.3.2` lui-même, `6.3.3.2.5` 1) ; `6.3.3.3` 16 (dont 1 lien
dont la source est le nœud `6.3.3.3` lui-même, `6.3.3.3.1` 9, `6.3.3.3.2` 2, `6.3.3.3.3` 1,
`6.3.3.3.4` 1, `6.3.3.3.5` 1, `6.3.3.3.6` 1).

**Rejeu** (lecture seule, depuis la racine d’un checkout) :

```
python -I tools/2539-crosslink-grammar-witnesses.py --base d9647bfc \
    --query C-LIENS --query C-FAM --query C-HIE --format markdown
```

La table du §5, les comptes par verbe et par place viennent d’un instrument **versionné** de la
lecture du blob, qui suit la même règle de lecture que la grammaire (`parse` : découpage sur `;`,
cible résolue sur `path`, première occurrence gagne). L’instrument de base ne sait filtrer que sur
les deux premiers composants du `path` ; un second instrument prend un **préfixe de profondeur
libre**, ce qui permet de lire une tranche :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.3
```

Le contrôle des fragments cités est le même outil, en mode contrôle (§6.5) :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.3 --check-doc \
    docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-3-3-2027-01-01.md
```

La mesure de similitude des définitions est le même instrument, en mode `--quasi-doublons` :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.3 --quasi-doublons
```

Les **copies exactes** — les nœuds du périmètre dont la définition est identique à celle d’un autre
nœud, après normalisation — sont le même instrument, en mode `--copies` :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.3 --copies
```

**Mesuré** : « Noeuds copies du perimetre : 0 ; paires : 0. » — la tranche `6.3.3` ne porte aucune
paire de copies exactes, aucun nœud copié.

---

## 3. Les huit verbes — renvoi

Le sens est celui du premier pilote (§3), repris du résolveur
([`CrossLinkResolver.cs`](../../Generation/Converters/Argumentum.AssetConverter/Mindmapper/CrossLinkResolver.cs),
l. 24–27 : les quatre derniers verbes sont symétriques). Rappel des épreuves appliquées ici, citées
sans modification :

| verbe | épreuve (premier pilote, §3) |
|---|---|
| précède | « La source est attestée **avant** la cible, et la cible hérite de son schéma ou y répond. L’épreuve : nommer la date ou l’attribution qui établit l’ordre. » |
| dénonce | « L’épreuve : la source peut-elle se paraphraser « vous reprochez à votre adversaire de… » ? » |
| exploite | « Le procédé de la source **utilise la cible comme levier** : il ne fonctionne pas sans elle, alors que la cible peut exister sans lui. L’épreuve : retirer la cible et demander si la source perd son mécanisme. » |
| permet | « La source **ouvre la possibilité** de la cible : une fois le geste de la source fait, la cible devient disponible. L’épreuve : la réciproque doit être fausse (la cible peut se produire sans la source). Ce que le verbe ne dit pas : une simple coexistence, ni une identité. » |
| s’oppose à | « L’épreuve : peut-on tenir les deux à la fois ? » |
| inverse | « La source et la cible sont **le même défaut à polarité opposée sur un axe unique**. L’épreuve : nommer l’axe, puis montrer que chaque terme en occupe le pôle opposé. » |
| reflète | « Même schéma inférentiel sous une autre surface » ; « L’épreuve : écrire le schéma commun et montrer la substitution. » |
| est apparenté à | « Résidu honnête : **même famille de mécanisme, sans relation plus précise** » ; « L’épreuve : lequel des sept autres verbes peut être énoncé **avec sa raison** ? Si un seul le peut, c’est lui qu’il faut écrire. » |

Trois interdits sont repris sans être rappelés à chaque ligne :

- **règle #1247** : `reflète` et `est apparenté à` sont **interdits entre frères** (le parent encode
  déjà la proximité) ; `est apparenté à` est en outre interdit quand les deux nœuds portent le **même
  nom** — c’est un doublon, pas une parenté ;
- **décision du 27/12** (pilote « Insuffisance » §4.5) : « `exploite` demande un **moyen et une fin
  distincts**. On doit pouvoir écrire « la source se sert de [la cible] pour… », la cible se
  décrivant sans décrire la source, et la suite de la phrase disant autre chose que la cible. Si la
  source **est une façon de faire** la cible, le verbe est `est apparenté à`. » ;
- **règle du 06/12** : `reflète` exige une substitution qui **conserve la forme de l’erreur** — « le
  particulier n’est pas substituable au générique ».

Deux épreuves sont précisées hors de ce tableau, sans être modifiées : celle de `exploite`, par les
trois clauses qui gouvernent la famille (§6.6) ; celle de `précède`, par la règle des dates — écrite
par le premier pilote (son §3.1), appliquée par le pilote `Insuffisance` à ses neuf liens
`précède` (§4, rencontre 1).

---

## 4. Les cinq rencontres, et la paire 12/16 — ce que la contre-lecture en a fait

La première lecture laissait cinq points ouverts (les liens 01, 02, 07, 08 et la paire 06/16). La
contre-lecture de web2 (deux commentaires du 01/01 sur #2861) en a proposé une lecture, mesurée, et
en a soulevé un sixième : la paire 12/16, lue deux fois de façon contradictoire. Chacun des six
est tranché ici **par l’épreuve**, et le tableau du §5 porte la décision : cinq verdicts changent
(**01, 02, 06, 07 et 12**). Deux décisions ne suivent pas la lecture proposée (02 et 01) ; la raison
en est écrite à chaque fois.

1. **Le lien 01** — `Dogmatisme` `précède` → `Fondamentalisme`. La première lecture gardait le lien sur
   une date extérieure au corpus et demandait : **faut-il exiger du lien une date interne au
   corpus ?** Oui, et la règle existait déjà. Aucune définition de la couche ne porte de date, de
   source ni d’attribution ; le pilote `Insuffisance` (26/12) l’a appliquée à ses neuf liens
   `précède`, y compris cinq copies exactes : « aucune date n’établit l’ordre ». La règle elle-même
   est celle du premier pilote (son §3.1) : c’est lui qui l’a écrite, non qui l’a appliquée
   — sa table de verdicts ne porte aucune ligne au verbe `précède` (mesuré : 43 lignes, 0 au verbe
   `PredatesOn`). La famille
   « Tricherie » n’a que deux liens `précède` sortants — celui-ci, et le lien 25 de la tranche `6.1`
   (`Légende urbaine` → `Creepypasta`), retiré sur cette même règle. La seconde moitié de l’épreuve
   (la cible hérite du schéma de la source ou y répond) n’est pas davantage écrite : les deux
   définitions ne se citent pas, et leur ratio de similitude est le plus bas des treize liens
   `précède` de noms différents (0,271, §6.4 D). S’ajoute une raison propre à la couche : elle est
   monolingue — les huit colonnes de langue ne sont pas lues —, et une date d’attestation est un fait
   sur le mot d’une langue. **Décision : retirer.** Les deux nœuds sont frères, et aucun autre verbe
   ne s’énonce avec sa raison.
2. **Le lien 02** — `Objectivisme` `s’oppose à` → `Manipulation mentale`. La question était : **les
   positions sont-elles contradictoires, ou seulement compatibles ?** L’épreuve de `s’oppose à` tient
   en une ligne : peut-on tenir les deux à la fois ? La première lecture répondait elle-même qu’un
   objectiviste hypocrite peut les tenir. L’épreuve échoue : une doctrine qui fait de la raison une
   vertu et une technique qui oriente l’interlocuteur à son insu sont des positions compatibles — il
   suffit de professer l’objectivité. **Décision : retirer.** La contre-lecture proposait le résidu
   `est apparenté à`, permis ici puisque le lien est hors hiérarchie ; le dossier ne la suit pas : le
   résidu a sa propre condition, **même famille de mécanisme**, et une doctrine (`6.3.3.1.1.1.1`, sous
   `Dogmatisme`) et un nœud de famille de techniques d’influence (`2.3`) n’en partagent aucune dans
   leurs définitions. Un verbe permis n’est pas un verbe vrai.
3. **Les liens 06 et 16** — les deux `inverse`. La question était : **l’axe de 16 est-il un axe
   unique ?** Il l’est — ce qu’il faut faire de la preuve. La contre-lecture en a posé une autre, qui
   décide les deux liens : **l’axe suffit-il quand le défaut commun n’est pas écrit ?** Non.
   L’épreuve a deux moitiés : nommer l’axe, **et** le même défaut aux deux pôles. En 16, les deux
   définitions portent le défaut commun — le rapport à la preuve, accepter sans preuve d’un côté,
   rejeter sans examen de l’autre :
   « Vous affichez une attitude de scepticisme, mais en réalité, vous rejetez les nouvelles
   informations ou preuves sans examen objectif. » d’un côté, « Vous présentez ou adoptez des croyances
   ou des pratiques dites scientifiques, mais qui manquent de preuves empiriques ou de méthodologie
   scientifique rigoureuse. » de l’autre — `inverse` tient. En 06, l’axe (**ce qui est réel**) est nommé
   et ses pôles occupés, mais les deux définitions écrivent deux doctrines, chacune chargée de son
   seul contenu : le défaut commun serait fourni par le lecteur, non par le corpus. Ce que le corpus
   écrit est que les deux positions ne se tiennent pas ensemble — c’est l’épreuve de `s’oppose à`, et
   c’est le verbe du lien 04, l’autre moitié de la même paire. **Décision : 16 garde `inverse` ; 06
   change de verbe (→ `s’oppose à`).**
4. **La paire 12/16** — le constat principal de la contre-lecture. La première lecture retirait le
   lien 12 (`Pseudoscience` `exploite` → `Pseudoscepticisme`) en écrivant que les deux fautes sont
   distinctes, et gardait le lien 16 en écrivant qu’elles sont le même défaut : les deux lectures à la
   fois, sur la même paire. **Une seule lecture est gardée : l’inversion.** `exploite` ne s’énonce pas
   au lien 12 — la source nomme son propre mécanisme (des croyances dites scientifiques, sans preuve
   suffisante) et n’a pas la cible pour levier. La relation de la paire est donc celle qu’écrit le
   lien 16 ; `inverse` est symétrique, et dans la couche une relation `inverse` écrite dans les deux
   sens porte le même verbe des deux côtés dans 10 cas sur 14 (§6.4 B) — comme les liens 03 et 05 de
   cette tranche. **Décision : 12 change de verbe (→ `inverse`), réciproque de 16, même paire.**
5. **Le lien 07** — `Fondamentalisme` `exploite` → `Dogmatisme`. La question était : **levier ou
   instance ?** L’épreuve qui gouverne `exploite` a trois clauses (§6.6). La clause 1 échoue : la cible
   est une position, non un instrument, et la source ne nomme aucun mécanisme. La clause 2 échoue : la
   fin — adhérer littéralement à des principes tenus pour intouchables — est la cible elle-même, moyen
   et fin ne sont pas distincts. Reste la lecture d’instance (le fondamentalisme comme cas du
   dogmatisme), dont le verbe honnête, `est apparenté à`, est interdit entre frères (règle #1247) : le
   terrain des liens 10 et 20. **Décision : retirer**, sous l’une comme sous l’autre forme de la
   clause 1.
6. **Le lien 08** — `Terrorisme` `exploite` → `Appel à la terreur`. Les trois clauses sont réunies : la
   source nomme l’intimidation, qui est ce que la cible nomme (la peur) ; la fin (des fins politiques
   ou idéologiques) est autre chose que la cible ; la cible se décrit sans la source. **Décision :
   garder**, sous l’une comme sous l’autre forme de la clause 1.

**Ce qui ne dépend pas de cette tranche.** La clause 1 de l’épreuve de `exploite` porte une question
ouverte — la source doit-elle **nommer** l’instrument ? —, dont la coordination arbitre. Aucun des
trois liens où la lecture « levier » était défendue (07, 08, 09) n’en dépend, ni aucun des onze
autres (§6.6).

---

## 5. Les 24 verdicts

| # | source | verbe | cible | verdict | raison |
|---|---|---|---|---|---|
| 01 | Dogmatisme (6.3.3.1) | `PredatesOn` | Fondamentalisme (6.3.3.2) | **retirer** | `précède` : « Vous fondez votre raisonnement sur une croyance tenue pour indiscutable, sans tenir compte des preuves contraires. » et « Vous adhérez strictement et littéralement à un ensemble de principes fondamentaux, souvent avec hostilité envers les autres perspectives. » ne portent ni date, ni source, ni attribution : aucune date n’établit l’ordre (règle des dates du premier pilote — son §3.1 — appliquée par le pilote `Insuffisance` à ses neuf liens `précède`). Les deux nœuds sont frères, et aucun autre verbe ne s’énonce avec sa raison. |
| 02 | Objectivisme (6.3.3.1.1.1.1) | `Opposes` | Manipulation mentale (2.3) | **retirer** | l’épreuve de `s’oppose à` échoue : « Vous adhérez à une philosophie qui insiste sur l’importance de l’objectivité et de la raison, parfois au détriment de la compassion ou de l’empathie. » et « Vous utilisez des procédés qui orientent subtilement le point de vue de vos interlocuteurs, souvent sans qu’ils s’en rendent compte. » peuvent se tenir ensemble — il suffit de professer l’objectivité en orientant son interlocuteur. `est apparenté à` est permis (hors hiérarchie) mais n’énonce aucune famille de mécanisme commune à une doctrine et à un nœud de famille de techniques d’influence : aucun verbe ne s’énonce avec sa raison (§4.2). |
| 03 | Matérialisme (6.3.3.1.4) | `Opposes` | Vitalisme (6.3.3.1.5) | **garder** | « Vous pensez que la matière est la seule réalité et que tous les phénomènes, y compris la conscience, peuvent s’expliquer par des processus matériels. » et « Vous adhérez à l’idée qu’une force vitale, au-delà des processus physiques et chimiques, serait nécessaire à la vie. » ne peuvent être tenus ensemble : si la matière est la seule réalité, aucune force vitale n’est nécessaire. `s’oppose à` tient. |
| 04 | Matérialisme (6.3.3.1.4) | `Opposes` | Idéalisme subjectif (6.3.3.1.6) | **garder** | même épreuve : « Vous pensez que la matière est la seule réalité et que tous les phénomènes, y compris la conscience, peuvent s’expliquer par des processus matériels. » et « Vous pensez que la réalité est entièrement mentale ou spirituelle, et que le monde matériel est une illusion. » s’excluent. `s’oppose à` tient — le lien 06 en est la réciproque et porte le même verbe (§6.4 B). |
| 05 | Vitalisme (6.3.3.1.5) | `Opposes` | Matérialisme (6.3.3.1.4) | **garder** | le lien 03 en sens inverse ; `s’oppose à` est symétrique, les deux liens portent la même relation (§6.4 B). |
| 06 | Idéalisme subjectif (6.3.3.1.6) | `Inverts` | Matérialisme (6.3.3.1.4) | **changer le verbe** | l’axe **ce qui est réel** est nommé et ses deux pôles occupés : « Vous pensez que la réalité est entièrement mentale ou spirituelle, et que le monde matériel est une illusion. » contre « Vous pensez que la matière est la seule réalité et que tous les phénomènes, y compris la conscience, peuvent s’expliquer par des processus matériels. » ; mais `inverse` exige un **même défaut**, et les deux définitions écrivent deux doctrines, chacune chargée de son seul contenu — le défaut commun serait fourni par le lecteur, non par le corpus (§4.3). Ce que le corpus écrit est l’incompatibilité des deux positions : `s’oppose à` tient, comme au lien 04, dont celui-ci est la réciproque (§6.4 B). |
| 07 | Fondamentalisme (6.3.3.2) | `Leverages` | Dogmatisme (6.3.3.1) | **retirer** | l’épreuve de `exploite` (§6.6) échoue : « Vous adhérez strictement et littéralement à un ensemble de principes fondamentaux, souvent avec hostilité envers les autres perspectives. » ne nomme aucun instrument ; la cible — « Vous fondez votre raisonnement sur une croyance tenue pour indiscutable, sans tenir compte des preuves contraires. » — est une position, non un levier ; et la fin (adhérer littéralement à des principes tenus pour intouchables) est la cible elle-même : moyen et fin ne sont pas distincts. Le fondamentalisme se lit aussi comme un cas du dogmatisme : le verbe honnête (`est apparenté à`) est interdit entre frères (règle #1247), comme aux liens 10 et 20 (§4.5). |
| 08 | Terrorisme (6.3.3.2.5.2) | `Leverages` | Appel à la terreur (2.2.2.4) | **garder** | « à l’utilisation de la violence et de l’intimidation, surtout contre les civils, pour des fins politiques ou idéologiques. » : la source se sert de l’intimidation — « Vous provoquez la peur chez votre auditoire pour le persuader, en délaissant les arguments raisonnables. » — pour atteindre des fins politiques ; la fin de la source est autre chose que la cible, et la cible se décrit sans elle. Les trois clauses de l’épreuve (§6.6) sont réunies : `exploite` tient (décision confirmée après contre-lecture, §4.6). |
| 09 | Dogmes opportunistes (6.3.3.3) | `Leverages` | Dogmatisme (6.3.3.1) | **retirer** | l’épreuve de `exploite` (§6.6) échoue dans les deux lectures. Ni levier : « Vous adoptez des croyances ou des principes non fondés parce qu’ils servent vos intérêts ou vos objectifs argumentatifs. » nomme son instrument — l’intérêt — et ce n’est pas « Vous fondez votre raisonnement sur une croyance tenue pour indiscutable, sans tenir compte des preuves contraires. ». Ni instance : la croyance y est adoptée parce qu’elle sert l’intérêt, non parce qu’elle serait tenue pour indiscutable — ce que dit le dogmatisme. Le verbe honnête (`est apparenté à`) est de toute façon interdit entre frères (règle #1247). |
| 10 | Pseudo-dogmes (6.3.3.3.1) | `Leverages` | Appel au spirituel (6.3.3.3.2) | **retirer** | la cible est un cas de la source : « Vous affirmez qu’un énoncé qui, pris à la lettre, est dépourvu de sens rationnel doit en réalité être compris de manière spirituelle. » est une façon de faire « Vous adhérez à des idées ou à des théories qui semblent profondes ou significatives, mais qui manquent de fondement scientifique ou logique. » ; le verbe honnête (`est apparenté à`) est interdit entre frères (règle #1247), et la source n’a pas la cible pour levier. |
| 11 | Pseudo-philosophie (6.3.3.3.1.1) | `Leverages` | Sophisme philosophique (5.1.3.3) | **changer le verbe** | hors hiérarchie ; « Vous utilisez un jargon ou des concepts qui semblent profonds ou philosophiques, mais qui sont en réalité vagues, peu substantiels ou dénués de portée pratique. » est une façon de faire « Vous argumentez d’une manière qui soulève des problèmes quant à l’application de la logique à la connaissance. » : le vide de la source est le mode d’emploi de la cible, sans levier ni fin distincte (décision du 27/12) ; `est apparenté à` est le résidu exact, et il est permis ici. |
| 12 | Pseudoscience (6.3.3.3.1.2) | `Leverages` | Pseudoscepticisme (6.3.3.3.1.3) | **changer le verbe** | `exploite` ne s’énonce pas : « Vous présentez ou adoptez des croyances ou des pratiques dites scientifiques, mais qui manquent de preuves empiriques ou de méthodologie scientifique rigoureuse. » n’a pas « Vous affichez une attitude de scepticisme, mais en réalité, vous rejetez les nouvelles informations ou preuves sans examen objectif. » pour levier. La relation de la paire est celle qu’écrit le lien 16 — un même rapport à la preuve, aux deux pôles : accepter sans preuve, rejeter sans examen. `inverse` est symétrique, et une relation symétrique écrite dans les deux sens garde le même verbe des deux côtés (§6.4 B) : réciproque de 16, même paire (§4.4). |
| 13 | Pseudoscience (6.3.3.3.1.2) | `Leverages` | Pseudorationalisme (6.3.3.3.1.4) | **retirer** | même source que 12, autre cible : « Vous utilisez la logique ou la rationalité d’une manière qui semble correcte en surface, mais qui est fondamentalement erronée ou trompeuse. » — la pseudo-science n’a pas le pseudo-rationalisme pour instrument, et le pseudo-rationalisme n’est pas une manière de faire de la pseudo-science ; le verbe honnête (`est apparenté à`) est interdit entre frères (règle #1247). |
| 14 | Argument par la physique quantique (6.3.3.3.1.2.1) | `IsRelatedTo` | Conclusion hâtive (4.3.1) | **garder** | hors hiérarchie ; « Vous utilisez la référence à la physique quantique pour justifier votre manque de raisonnement. » est un cas de « Vous tirez des conclusions trop vite, sans disposer de suffisamment de preuves. » : la source **est une façon de faire** la cible, sans levier ni fin distincte (décision du 27/12) ; `est apparenté à` est le résidu exact, et il est permis ici. |
| 15 | Argument par la physique quantique (6.3.3.3.1.2.1) | `Leverages` | Sophisme philosophique (5.1.3.3) | **changer le verbe** | hors hiérarchie ; même source que 14, autre cible : « Vous argumentez d’une manière qui soulève des problèmes quant à l’application de la logique à la connaissance. » — l’argument par la physique quantique est une façon de faire cette argumentation pseudo-philosophique ; ni moyen ni fin distincts (décision du 27/12), `est apparenté à` est le résidu exact, et il est permis ici. |
| 16 | Pseudoscepticisme (6.3.3.3.1.3) | `Inverts` | Pseudoscience (6.3.3.3.1.2) | **garder** | l’axe est **que faire de la preuve** : « Vous affichez une attitude de scepticisme, mais en réalité, vous rejetez les nouvelles informations ou preuves sans examen objectif. » occupe le pôle *rejeter*, « Vous présentez ou adoptez des croyances ou des pratiques dites scientifiques, mais qui manquent de preuves empiriques ou de méthodologie scientifique rigoureuse. » le pôle *accepter sans preuve* — même défaut (traiter la preuve sans examen), polarité opposée sur un axe unique. Décision confirmée après contre-lecture (§4.3) ; le lien 12 en est la réciproque. |
| 17 | Pseudoscepticisme (6.3.3.3.1.3) | `Leverages` | Pseudorationalisme (6.3.3.3.1.4) | **retirer** | « Vous affichez une attitude de scepticisme, mais en réalité, vous rejetez les nouvelles informations ou preuves sans examen objectif. » n’a pas « Vous utilisez la logique ou la rationalité d’une manière qui semble correcte en surface, mais qui est fondamentalement erronée ou trompeuse. » pour levier : le rejet de la preuve sans examen n’a pas besoin d’un habillage rationnel ; le verbe honnête (`est apparenté à`) est interdit entre frères (règle #1247). |
| 18 | Pseudoscepticisme (6.3.3.3.1.3) | `Leverages` | Négation de la contre-preuve (7.1.3.5) | **changer le verbe** | hors hiérarchie ; « Vous affichez une attitude de scepticisme, mais en réalité, vous rejetez les nouvelles informations ou preuves sans examen objectif. » **est** « Au lieu de répondre à une preuve contraire, vous la rejetez entièrement sans justification. » : la cible est le contenu même de la source — la source **est une façon de faire** la cible, sans levier ni fin distincte ; `est apparenté à` est le résidu exact, et il est permis ici. |
| 19 | Appel au spirituel (6.3.3.3.2) | `Leverages` | Changement sémantique (5.3.2.3) | **changer le verbe** | hors hiérarchie ; « Vous affirmez qu’un énoncé qui, pris à la lettre, est dépourvu de sens rationnel doit en réalité être compris de manière spirituelle. » et « Vous utilisez un terme dont le sens a changé au fil de l’histoire. » : même geste — le sens du mot est déplacé — mais la source ne dit rien de l’évolution historique du terme, et la source n’a pas la cible pour levier ; ni moyen ni fin distincts (décision du 27/12), `est apparenté à` est le résidu exact. |
| 20 | Appel au spirituel (6.3.3.3.2) | `Leverages` | Pseudo-dogmes (6.3.3.3.1) | **retirer** | le lien 10 en sens inverse : « Vous adhérez à des idées ou à des théories qui semblent profondes ou significatives, mais qui manquent de fondement scientifique ou logique. » est le genre, « Vous affirmez qu’un énoncé qui, pris à la lettre, est dépourvu de sens rationnel doit en réalité être compris de manière spirituelle. » l’un des cas ; le verbe honnête (`est apparenté à`) est interdit entre frères (règle #1247), et la source n’a pas la cible pour levier. |
| 21 | Sophisme de la virtualité (6.3.3.3.3) | `Leverages` | La magie des mots (5.3.2.3.2.1.2) | **changer le verbe** | hors hiérarchie ; « Vous soutenez qu’un événement qui a lieu dans un contexte virtuel n’a pas de conséquences réelles. » et « Vous pensez que parce qu’un mot existe, ce qu’il désigne doit forcément exister. » : même famille de mécanisme — le mot fait foi — mais la source nie des conséquences là où la cible conclut à l’existence ; la source n’a pas la cible pour levier, ni moyen ni fin distincts (décision du 27/12) ; `est apparenté à` est le résidu exact. |
| 22 | Hypothèse du monde juste (6.3.3.3.4) | `Leverages` | Causalité douteuse (4.1) | **changer le verbe** | hors hiérarchie ; « Votre argument suppose que le monde est naturellement équitable et que tout le monde récolte ce qu’il mérite. » présuppose un lien de cause à effet non démontré — « Vous supposez un lien de cause à effet qui n’est pas démontré ou qui est incorrect. » : la source **est une façon de faire** la cible (elle en est un cas particulier, sur le monde et sur le mérite) ; `est apparenté à` est le résidu exact, et il est permis ici. |
| 23 | Argument du package (6.3.3.3.5) | `IsRelatedTo` | Effet cigogne (4.1.3) | **garder** | hors hiérarchie ; « Vous pensez que parce que certaines choses sont souvent regroupées, elles doivent toujours l’être. » et « Vous croyez à tort qu’une corrélation entre deux événements implique nécessairement un lien de causalité. » : même famille de mécanisme — l’association observée est prise pour une connexion — sans relation plus précise ; `est apparenté à` est le résidu exact, et il est permis ici. |
| 24 | Sophisme El Greco (6.3.3.3.6) | `IsRelatedTo` | Sophisme de la tierce cause (4.1.3.2) | **garder** | hors hiérarchie ; « Vous supposez que des anomalies perceptuelles chez une personne influencent de manière similaire ses interactions avec le monde. » et « Vous affirmez qu’un événement est la conséquence d’un autre, alors que tous deux sont dus à un troisième facteur. » : même famille — attribuer à une cause ce qui vient d’un autre facteur — sans relation plus précise ; `est apparenté à` est le résidu exact, et il est permis ici. |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 8 | 33,3 % | 03, 04, 05, 08, 14, 16, 23, 24 |
| changer le verbe | 8 | 33,3 % | 06 (→ `s’oppose à`), 12 (→ `inverse`), 11, 15, 18, 19, 21, 22 (→ `est apparenté à`) |
| retirer | 8 | 33,3 % | 01, 02, 07, 09, 10, 13, 17, 20 |
| **total** | **24** | **100 %** | |

**Dérivé** de la table du §5. Par verbe d’origine : `Leverages` 14 (1 garder, 7 changer, 6 retirer) ;
`Opposes` 4 (3 garder, 1 retirer) ; `IsRelatedTo` 3 (3 garder) ; `Inverts` 2 (1 garder, 1 changer) ;
`PredatesOn` 1 (1 retirer). Par place : entre **frères**, 13 liens — 4 gardés (03, 04, 05, 16),
2 changés (06, 12), 7 retirés (01, 07, 09, 10, 13, 17, 20) ; **hors hiérarchie**, 11 liens —
4 gardés (08, 14, 23, 24), 6 changés (11, 15, 18, 19, 21, 22), 1 retiré (02).

La part de liens gardés (33,3 %) est la plus haute de la famille, de peu : **dérivé** des tables du
§5 des six dossiers, lues à leur tête du 01/01 par l’instrument de plan (PR #2862) — 6.1 à 31,1 %
(14 sur 45), 6.2 à 29,4 % (10 sur 34), 6.3.1.1 à 0 % (0 sur 40), 6.3.1.2 à 22,0 % (9 sur 41), 6.3.2
à 19,2 % (5 sur 26). La raison en est dans la nature de la tranche (§6.4 E).

### 6.2 Les 8 retraits se répartissent en trois causes

- **Un ordre sans date** (01) : `précède` n’a, dans le corpus, ni date ni attribution, et n’en admet
  pas d’autre (§4.1).
- **Un verbe qui échoue à son épreuve, sans résidu qui tienne** (02, 07, 09, 13, 17). Le lien 02, hors
  hiérarchie : `s’oppose à` échoue, et `est apparenté à` n’énonce aucune famille de mécanisme commune.
  Les liens 07, 09, 13 et 17, entre frères : `exploite` échoue (§6.6) — la cible n’est pas le levier de
  la source —, et aucun autre verbe ne s’énonce avec sa raison.
- **L’instance entre frères** (10 et 20) : le lien 10 va des pseudo-dogmes vers l’appel au spirituel,
  le lien 20 revient ; la relation voulue est l’instance, mais le verbe honnête (`est apparenté à`)
  est interdit entre frères (règle #1247).

### 6.3 La couche entière porte le même poids, mesuré hors pilote

| verbe | liens de la couche | dont entre frères | part |
|---|---:|---:|---:|
| `Inverts` | 41 | 41 | 100 % |
| `Opposes` | 25 | 22 | 88,0 % |
| `Allows` | 60 | 50 | 83,3 % |
| `Leverages` | 314 | 197 | 62,7 % |
| `PredatesOn` | 31 | 4 | 12,9 % |
| `Denounces` | 9 | 0 | 0 % |
| `Mirrors` | 1 | 0 | 0 % |
| `IsRelatedTo` | 87 | 0 | 0 % |
| **total** | **568** | **314** | **55,3 %** |

**Mesuré** sur `master` `d9647bfc`, requête `C-HIE` de la commande du §2 — les mêmes chiffres que la
table de couche des cinq pilotes fusionnés après le premier (erreur de raisonnement 19/12, erreur
mathématique 26/12, insuffisance 26/12, obstruction 26/12, influence 29/12) et des cinq tranches de la
famille déjà lues (6.1, 6.2, 6.3.1.1, 6.3.1.2, 6.3.2).
Une réserve, mesurée par la contre-lecture du 01/01, et une différence de forme relevée par la
contre-lecture du 02/01 (PR #2862) : le tableau de « erreur de raisonnement » est à son §6.2 — son §6.3
est, comme celui du premier pilote (abus de langage, 05/12), celui des verbes symétriques, et n’est pas
comparé ici — et le pilote « insuffisance » porte le même décompte par famille d’origine, mais en deux
séries (les liens sortants, puis les liens entre frères) au lieu des paires ; les tranches de la
famille le portent en paires. La couche est identique depuis `0a24a16b`.
Par famille d’origine (liens entre frères / liens sortants) :
1 (Insuffisance) : 28/64 ; 2 (Influence) : 78/134 ; 3 (Erreur mathématique) : 29/55 ;
4 (Erreur de raisonnement) : 16/29 ; 5 (Abus de langage) : 17/30 ; **6 (Tricherie) : 126/210** ;
7 (Obstruction) : 20/46.

La mesure de couche dit le **poids**, pas le verdict : la famille « Tricherie » (126 liens entre
frères sur 210) est la plus lourde des sept, et sa lecture est terminée avec cette tranche.

### 6.4 Ce que la lecture des définitions impose de constater (hors verdict)

**A. Trois coquilles dans le corpus, relevées, non corrigées.** Trois cellules de la colonne
`desc_fr` portent une faute de typographie :

- `Terrorisme` (`6.3.3.2.5.2`) commence par « ous justifiez ou participez à l’utilisation de la
  violence et de l’intimidation » : le « V » de « Vous » manque dans la cellule ;
- `Évasion` (`6.3.2.2.2.4.4`, tranche `6.3.2`) : « Vous évitez ou à niez les réalités de votre propre
  culture » — un « à » parasite ;
- la copie de `Sophisme animiste` (`6.3.1.1.2.3.5`) : « Vous prétez aux éléments de la nature » —
  l’accent circonflexe manque ; l’original (`1.3.3.3.1`) porte « Vous prêtez aux éléments de la
  nature ».

Pour les deux premières, **mesuré** sur le fichier : les sept autres colonnes de langue commencent par
un mot entier. **Relevé, non corrigé** : ce dossier est lecture seule. Les trois corrections sont de
la typographie — toujours corrigée, dans toutes les langues, sans demande d’arbitrage — et
appartiennent au grain de la PR d’application. La citation du lien 08 commence après la coquille, et
le contrôle du §6.5 ne peut pas la voir : il juge les fragments cités, jamais une définition.

**B. Quatre relations symétriques sont écrites dans les deux sens : la pratique du corpus, et celle de
cette tranche.** **Mesuré** sur `d9647bfc` : **68 relations sont écrites dans les deux sens, soit 136
liens sur 568** (23,9 %). Dans 27 d’entre elles, les deux écritures portent le même verbe ; dans 41,
deux verbes différents — pour l’essentiel `permet` d’un côté et `exploite` de l’autre (22 paires), ou
`est apparenté à` et `précède` (8 paires). Pour le verbe `inverse` — 41 liens —, **10 paires sont
écrites dans les deux sens sous le même verbe, soit 20 liens** ; 4 liens ont leur réciproque écrite
sous un autre verbe, et 17 n’ont qu’une écriture. Pour `s’oppose à` — 25 liens —, 6 paires sont écrites
dans les deux sens sous le même verbe (12 liens), 3 liens ont leur réciproque sous un autre verbe, et
10 n’ont qu’une écriture.

Cinq paires seulement mélangent `inverse` ou `s’oppose à` à un autre verbe : deux les mélangent entre
eux (`Incitation douce` / `Interface truquée`, et la paire 04/06 de cette tranche), une mélange
`inverse` et `exploite` (la paire 12/16 de cette tranche), une `inverse` et `permet`, une `s’oppose à`
et `est apparenté à`. Le pilote « Abus de langage », appliqué dans `master`, écrit les siennes
« réciproque de 03, même paire », même verbe des deux côtés.

La tranche suit la pratique du corpus : une relation symétrique écrite dans les deux sens est lue sens
par sens ; quand l’épreuve passe, les deux écritures restent et portent **le même verbe** (03/05,
04/06, 12/16) ; quand elle échoue, elles tombent toutes deux (10/20). La première lecture proposait
qu’une seule des deux écritures suffise : le corpus ne suit pas cette règle, et les verdicts du §5 non
plus — la phrase est retirée. Après application, les deux mélanges de verbes que portait la tranche
n’existent plus.

**C. Ce que la règle #1247 décide, et ce qu’elle ferme.** Huit liens tombent, huit changent de verbe.
La règle #1247 **décide** trois retraits entre frères (07, 10, 20) : la relation est l’instance, et
`est apparenté à` est interdit entre frères. Elle **ferme la porte** de trois autres (09, 13, 17), dont
la raison première est qu’aucun verbe ne s’énonce — le rejet de la preuve sans examen n’a pas besoin
d’un habillage rationnel. Deux retraits ne la concernent pas : 01 (aucune date) et 02 (hors
hiérarchie). Les six changements vers `est apparenté à` sont tous hors hiérarchie, et les deux
changements entre frères vont à des verbes symétriques que la règle ne régit pas (`s’oppose à` en 06,
`inverse` en 12). **Mesuré** sur la projection de la famille (§7) : 0 lien `est apparenté à` entre
frères, avant comme après l’application.

**D. `précède` n’a jamais de date dans le corpus, et le lien 01 tombe comme les autres.** Sur les 31
liens `précède` de la couche, **18 unissent deux nœuds qui portent le même nom** — dont sept aux
définitions strictement identiques, une à une coquille près (`Sophisme animiste`, `1.3.3.3.1` →
`6.3.1.1.2.3.5`, ratio 0,9915) et dix à une paraphrase près (ratios de 0,27 à 0,84) — et **13
unissent deux nœuds de noms différents**. Deux de ces treize ne sont pas une dérivation de nom : le
lien 25 de la tranche `6.1` (`Légende urbaine` → `Creepypasta`, 0,805 — retiré) et le lien 01 de cette
tranche (`Dogmatisme` → `Fondamentalisme`, 0,271 — le plus bas des treize — retiré par la révision).
Les onze autres rapprochent un nœud d’un autre qui en dérive par le nom ou par la taxonomie
(`Cadrage` → `Effet de cadrage`, 0,383 ; `Leurre` → `Effet de leurre`, 0,280 ; `Ancrage` →
`Effet d’ancrage`, 0,356 ; `Appel à la bande` → `Effet de mode`, 0,388 ; `Applaudissement` →
`Standing ovation`, 0,436).

La première lecture voyait dans les dix-huit un usage du corpus, « canonique → copie », dont le lien 01
sortait, et le gardait malgré tout. Il serait le seul `précède` de la couche conservé sur une date
extérieure au corpus. C’est le pilote `Insuffisance` qui en a jugé autrement, sur ses neuf liens
`précède` — « aucune date n’établit l’ordre » — ; la règle elle-même est celle du premier pilote
(son §3.1), et elle vaut pour la famille (§4, rencontre 1). Le premier pilote ne juge aucun lien
`précède` : sa table en compte 0 (mesuré), et son §3.1 cite le lien 01 comme exemple attesté de
`précède` — exemple que la lecture de la famille contredit ; une note datée le signale désormais
(§3.1 du dossier du premier pilote).

**Le ratio dépend du sens** : celui du lien 01 vaut 0,271 lu de la source vers la cible et 0,367 dans
l’autre sens (c’est le lien 07) ; chaque ratio cité dans ce dossier l’est dans le sens du lien qui le
porte. Le lien 12 de la tranche `6.3.2` (`Sophisme de régression` → `Sophisme de régression`, même
titre) vaut 0,330 dans le sens de ce lien, et 0,357 dans l’autre.

**E. La tranche `6.3.3` est la partie « doctrines » de la famille.** Quatre des 24 liens opposent deux
doctrines — matérialisme, vitalisme, idéalisme subjectif (03, 04, 05, 06) — et tous portent `s’oppose
à` après la révision : deux doctrines ne se tiennent pas ensemble, c’est leur définition même. Un
cinquième (02) opposait une doctrine à un nœud de famille de techniques d’influence, et tombe. D’où le
taux de liens gardés (33,3 %), le plus haut de la famille de peu : les cinq autres tranches vont de
0 % à 31,1 %.

### 6.5 Le contrôle des fragments cités

Chaque « … » du §5 est une sous-chaîne **verbatim** de la définition ou du titre de l’une des deux
extrémités du lien, après normalisation (NFC, casse pliée, apostrophes unifiées, blancs réduits).
Le contrôle est rejoué par l’instrument, en confrontant la table des verdicts à la tranche :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.3 --check-doc \
    docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-3-3-2027-01-01.md
```

Il **collecte** les problèmes et les affiche tous (`PROBLEMES (n)`, puis un par ligne) avant de sortir
en 1 ; il sort en 0 quand il n’en trouve aucun — il ne s’arrête pas à la première faute. Ce qu’il
confronte à la tranche, ligne par ligne : le **numéro, la source, le verbe et la cible**. Le
**verdict**, lui, n’est vérifié que **par son vocabulaire** (`garder`, `retirer`, `changer le verbe`,
`inverser le sens` ; la forme `changer → <verbe>` est admise et se compte comme « changer le verbe ») :
il n’est jamais confronté à la couche. Le contrôle vérifie donc **la forme de la table et les fragments
cités**, pas l’applicabilité des verdicts — laquelle est l’objet de la contre-lecture (§4).

### 6.6 L’épreuve qui gouverne `exploite`, appliquée à la tranche

La contre-lecture du 01/01 a posé la même question sur deux tranches de la famille (`6.3.2` et
celle-ci) : quelle épreuve gouverne `exploite` ? Elle est écrite au §6.1 du dossier `6.3.2`, en trois
clauses — un lien `exploite` tient si les trois sont réunies :

1. **la cible est l’instrument** dont la source se sert — elle n’est ni un effet de la source, ni une
   position, ni une autre formulation de la source ;
2. **moyen et fin distincts** (décision du 27/12) : la fin est autre chose que la cible, et la cible
   se décrit sans décrire la source ;
3. **la cible peut exister sans la source** (décision du 27/12).

La clause 1 porte une question ouverte, qui appartient à la coordination : **exige-t-elle que la source
nomme l’instrument ?** (forme forte : oui ; forme faible : non — la tranche `6.3.2` applique la forme
faible en attendant l’arbitrage, et ses liens 24 et 25 en dépendent.) Appliquée aux quatorze liens
`exploite` de cette tranche. Les trois où la lecture « levier » était défendue :

| lien | clause 1 | clause 2 | clause 3 | résultat |
|---|---|---|---|---|
| `07` | échoue : la cible est une position, la source ne nomme aucun instrument | échoue : la fin est la cible | tient | tombe, sous l’une comme sous l’autre forme |
| `08` | tient, sous l’une comme sous l’autre forme : la source nomme l’intimidation, qui est ce que la cible nomme | tient : la fin est autre chose que la cible | tient | garde `exploite` |
| `09` | échoue : l’instrument que nomme la source est l’intérêt, non la cible | sans objet, la clause 1 ne tient pas | tient | tombe, sous l’une comme sous l’autre forme |

Les onze autres liens `exploite` (10, 11, 12, 13, 15, 17, 18, 19, 20, 21, 22) échouent à la clause 1
pour une raison qui ne dépend pas de la forme : la cible n’est pas l’instrument de la source — elle en
est le cas, le genre, le contenu ou une autre formulation. **Aucun verdict de cette tranche ne dépend
donc de l’arbitrage forme forte / forme faible.**

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Cette tranche seule.** **Dérivé** de la table du §5 ; aucun jeton déplacé ici. Si les 24 verdicts
sont appliqués lors de la PR CSV unique prévue par l’ordre : **8 liens disparaissent**, **8 liens
changent de colonne** (six vers `crossLink_IsRelatedTo`, un vers `crossLink_Opposes`, un vers
`crossLink_Inverts`), **aucun ne change de source ni de cible**. La tranche `6.3.3` passe de **24 à
16 liens sortants** : 4 `s’oppose à` (03 à 06), 2 `inverse` (12, 16), 1 `exploite` (08), 9 `est
apparenté à` (14, 23, 24 et les six changements).

La couche passerait de **568 à 560** liens si cette seule tranche était appliquée : `Leverages`
314 → 301 (treize liens quittent la colonne — six retraits, sept changements), `PredatesOn` 31 → 30,
`IsRelatedTo` 87 → 93, `Opposes` 25 → 25 (un retrait, une arrivée), `Inverts` 41 → 41 (un départ, une
arrivée), les trois autres verbes inchangés.

**La famille entière.**

Les six tranches pavent la famille « Tricherie » exactement : 45 + 34 + 40 + 41 + 26 + 24 =
**210**, le compte des liens sortants de la famille mesuré au §6.3. **Dérivé** des tables du §5 des
six dossiers, lues à leur tête du 01/01 (PR #2856 à #2861) par l’instrument de plan
(`tools/2438-p24-215-plan-liens.py`, PR #2862 — « Les sept controles passent. ») :

| tranche | liens | garder | changer le verbe | inverser le sens | retirer | liens restants sortants |
|---|---:|---:|---:|---:|---:|---:|
| `6.1` | 45 | 14 | 1 | 0 | 30 | 15 |
| `6.2` | 34 | 10 | 1 | 0 | 23 | 11 |
| `6.3.1.1` | 40 | 0 | 0 | 0 | 40 | 0 |
| `6.3.1.2` | 41 | 9 | 3 | 0 | 29 | 12 |
| `6.3.2` | 26 | 3 | 3 | 1 | 19 | 6 |
| `6.3.3` | 24 | 8 | 8 | 0 | 8 | 16 |
| **famille** | **210** | **44** | **16** | **1** | **149** | **60** |

La famille passerait de **210 à 60 liens sortants** (dont 23 entre frères) et la couche entière de
**568 à 419** liens :

`Leverages` 314 → 207, `Allows` 60 → 29, `IsRelatedTo` 87 → 79, `Inverts` 41 → 42,
`Opposes` 25 → 23, `PredatesOn` 31 → 29, `Denounces` 9 → 9, `Mirrors` 1 → 1.

`est apparenté à` : la famille retire **21** liens de la colonne `IsRelatedTo` et en ajoute **13** ;
la colonne passe de 87 à 79 liens. **Mesuré** : **0** lien `est apparenté à` entre frères, avant
comme après l’application (règle #1247).

Ces chiffres valent **sous l’hypothèse que les six tables sont appliquées telles quelles**, et sous
la forme forte de la clause 1 de l’épreuve de `exploite` (§6.6) — celle que la coordination a
arbitrée le 01/01/2027 : les liens 24 et 25 de la tranche `6.3.2` sont retirés, et la famille
passe à 60 liens sortants, la couche à 419 liens. Ce n’est pas l’état final de la couche : les autres
familles ne sont pas lues.

Ce que la PR d’application demandera aussi, hors de ce dossier : la régénération des cartes mentales
et de l’OWL, la relecture des tests de couche (`CrossLinkArrowCountTests`,
`CrossLinkSiblingRedundancyTests`, `VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`), et
les trois corrections de typographie du §6.4 A.

---

## 8. Ce que le pilote n’établit pas

- **L’autorité des décisions du §4** : chaque rencontre est tranchée par l’épreuve, par l’autrice du
  dossier ; l’arbitrage de la coordination peut les renverser. Deux d’entre elles (01 et 02) ne suivent
  pas la lecture de la contre-lecture, et le lien 25 de la tranche `6.1` tombe sous la même règle que
  le lien 01.
- **L’épreuve de `exploite` pour la famille entière** : la forme forte ou faible de la clause 1 reste
  à arbitrer ; aucun verdict de cette tranche n’en dépend, deux liens de la tranche `6.3.2` en
  dépendent.
- **La PR d’application** : aucun jeton n’est déplacé ici, et les retraits de la famille ne sont qu’un
  **dérivé** tant que la PR n’a pas été jouée.
- **Les traductions** : les huit colonnes de langue ne sont pas lues, sinon les trois coquilles du
  §6.4 A ; la couche de liens est monolingue.
- **L’effet de la suppression sur le rendu** : aucune carte mentale n’est régénérée, aucun test de
  couche n’est rejoué ici.

*po-2024*
