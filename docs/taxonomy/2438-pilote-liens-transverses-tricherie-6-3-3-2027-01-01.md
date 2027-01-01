# #2438 — pilote de requalification des liens transverses : la tranche `6.3.3` de la famille « Tricherie »

- **Issue** : #2438 (pilotage des liens transverses), pool #458 point 9 (ordre po-2024)
- **Lane** : po-2024
- **Date** : 2027-01-01
- **Base** : `master` `d9647bfc` (blob `5c01accf9bb50527b393b9f3f33df8ee225a9d1d`)
- **Statut** : lecture seule — aucune cellule du CSV n’est modifiée par ce dossier

---

## 1. Ce que ce pilote fait, et ce qu’il ne fait pas

**Il fait** : il lit les **24 liens transverses sortants** dont la source est dans la tranche `6.3.3`
de la famille « Tricherie » (racine 6), et rend un verdict argumenté pour chacun, sur la grille des
huit verbes (§3). Les 24 verdicts sont dans le §5 ; les rencontres à valider par la contre-lecture
sont dans le §4 ; les constats hors verdict sont dans le §6.4.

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

La mesure de similitude des définitions (quasi-doublons et copies) est le même instrument, en mode
`--quasi-doublons` :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.3 --quasi-doublons
```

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

---

## 4. Rencontres — cinq points à valider par la contre-lecture

1. **Le lien 01** — `Dogmatisme` `précède` → `Fondamentalisme` : l’ordre que le corpus écrit n’est
   établi par **aucune date du CSV** ; il vient de l’attestation des deux mots (le *dogmatisme* est
   attesté avant le *fondamentalisme* — Kant, 1781, pour le premier, le second n’entre en usage que
   dans les années 1950). Le dossier garde le lien sur cette base et le signale : **l’ordre est
   extérieur au corpus**. Le lien 25 de la tranche `6.1` (`Légende urbaine` `précède` → `Creepypasta`)
   a été retiré pour la raison inverse — aucune date ni attribution. **Faut-il exiger du lien une
   date interne au corpus ?**
2. **Le lien 02** — `Objectivisme` `s’oppose à` → `Manipulation mentale` : les deux positions
   se contredisent si on les tient comme la position d’un même locuteur (professer l’objectivité en
   orientant l’interlocuteur sans qu’il le sache). Mais un objectiviste hypocrite peut tenir les
   deux. **Les positions sont-elles contradictoires, ou seulement compatibles ?**
3. **Les liens 06 et 16** — les deux `inverse` de la tranche : l’axe de 06 est **ce qui est réel**
   (matérialisme contre idéalisme subjectif), celui de 16 est **que faire de la preuve** (accepter
   sans preuve contre rejeter sans examen). Dans les deux cas, l’axe est nommé et les deux pôles
   sont occupés. **L’axe de 16 est-il un axe unique, ou deux mécanismes distincts ?**
4. **Le lien 07** — `Fondamentalisme` `exploite` → `Dogmatisme` : le mécanisme de la source passe par
   la cible (tenir un ensemble de principes pour intouchable suppose le dogmatisme), et la fin —
   l’hostilité envers les autres perspectives — est distincte de la cible. Mais la source peut aussi
   se lire comme un cas de la cible, ce qui interdirait `est apparenté à` entre frères. **Levier ou
   instance ?**
5. **Le lien 08** — `Terrorisme` `exploite` → `Appel à la terreur` : l’intimidation est l’instrument,
   les fins politiques sont la fin distincte. Mais l’appel à la terreur est aussi un simple moyen du
   terrorisme. **Levier ou instance ?**

---

## 5. Les 24 verdicts

| # | source | verbe | cible | verdict | raison |
|---|---|---|---|---|---|
| 01 | Dogmatisme (6.3.3.1) | `PredatesOn` | Fondamentalisme (6.3.3.2) | **garder** | « Vous fondez votre raisonnement sur une croyance tenue pour indiscutable, sans tenir compte des preuves contraires. » contre « Vous adhérez strictement et littéralement à un ensemble de principes fondamentaux, souvent avec hostilité envers les autres perspectives. » : le mot *dogmatisme* est attesté avant le mot *fondamentalisme* (Kant, 1781, pour le premier ; le second n’entre en usage que dans les années 1950), et le fondamentalisme hérite du schéma du dogmatisme — tenir un credo pour intouchable. **L’ordre est extérieur au corpus** (aucune date n’y figure) : **lecture fragile** (rencontre 1). |
| 02 | Objectivisme (6.3.3.1.1.1.1) | `Opposes` | Manipulation mentale (2.3) | **garder** | les deux positions se contredisent : « Vous adhérez à une philosophie qui insiste sur l’importance de l’objectivité et de la raison, parfois au détriment de la compassion ou de l’empathie. » et « Vous utilisez des procédés qui orientent subtilement le point de vue de vos interlocuteurs, souvent sans qu’ils s’en rendent compte. » — tenir les deux à la fois, c’est professer l’objectivité en orientant son interlocuteur sans qu’il le sache. **Verdict fragile** (rencontre 2). |
| 03 | Matérialisme (6.3.3.1.4) | `Opposes` | Vitalisme (6.3.3.1.5) | **garder** | « Vous pensez que la matière est la seule réalité et que tous les phénomènes, y compris la conscience, peuvent s’expliquer par des processus matériels. » et « Vous adhérez à l’idée qu’une force vitale, au-delà des processus physiques et chimiques, serait nécessaire à la vie. » ne peuvent être tenus ensemble : si la matière est la seule réalité, aucune force vitale n’est nécessaire. `s’oppose à` tient. |
| 04 | Matérialisme (6.3.3.1.4) | `Opposes` | Idéalisme subjectif (6.3.3.1.6) | **garder** | même épreuve : « Vous pensez que la matière est la seule réalité et que tous les phénomènes, y compris la conscience, peuvent s’expliquer par des processus matériels. » et « Vous pensez que la réalité est entièrement mentale ou spirituelle, et que le monde matériel est une illusion. » s’excluent. `s’oppose à` tient — mais c’est la même relation que le lien 06, écrit dans l’autre sens et avec un autre verbe (§6.4 B). |
| 05 | Vitalisme (6.3.3.1.5) | `Opposes` | Matérialisme (6.3.3.1.4) | **garder** | le lien 03 en sens inverse ; `s’oppose à` est symétrique, les deux liens portent la même relation (§6.4 B). |
| 06 | Idéalisme subjectif (6.3.3.1.6) | `Inverts` | Matérialisme (6.3.3.1.4) | **garder** | l’axe est **ce qui est réel** : « Vous pensez que la réalité est entièrement mentale ou spirituelle, et que le monde matériel est une illusion. » et « Vous pensez que la matière est la seule réalité et que tous les phénomènes, y compris la conscience, peuvent s’expliquer par des processus matériels. » en occupent les deux pôles, dans des définitions qui se répondent terme à terme — même position sur l’axe, polarité opposée. `inverse` tient. **Verdict fragile** (rencontre 3). |
| 07 | Fondamentalisme (6.3.3.2) | `Leverages` | Dogmatisme (6.3.3.1) | **garder** | le mécanisme de la source passe par la cible : « Vous adhérez strictement et littéralement à un ensemble de principes fondamentaux, souvent avec hostilité envers les autres perspectives. » suppose les principes tenus pour intouchables — « Vous fondez votre raisonnement sur une croyance tenue pour indiscutable, sans tenir compte des preuves contraires. » Retirer la cible, c’est retirer le dogmatisme au fondamentalisme : il ne fonctionne plus. La fin est distincte (l’hostilité envers les autres perspectives), et la cible se décrit sans la source. `exploite` tient. **Verdict fragile** (rencontre 4). |
| 08 | Terrorisme (6.3.3.2.5.2) | `Leverages` | Appel à la terreur (2.2.2.4) | **garder** | « à l’utilisation de la violence et de l’intimidation, surtout contre les civils, pour des fins politiques ou idéologiques. » : la source se sert de l’intimidation — « Vous provoquez la peur chez votre auditoire pour le persuader, en délaissant les arguments raisonnables. » — pour atteindre des fins politiques ; la fin de la source est autre chose que la cible, et la cible se décrit sans elle. `exploite` tient. **Verdict fragile** (rencontre 5). |
| 09 | Dogmes opportunistes (6.3.3.3) | `Leverages` | Dogmatisme (6.3.3.1) | **retirer** | « Vous adoptez des croyances ou des principes non fondés parce qu’ils servent vos intérêts ou vos objectifs argumentatifs. » n’a pas besoin de « Vous fondez votre raisonnement sur une croyance tenue pour indiscutable, sans tenir compte des preuves contraires. » : une croyance non fondée qu’on adopte par intérêt n’est pas nécessairement tenue pour indiscutable — l’adepte du dogme opportuniste sait que sa croyance ne tient pas. Retirer la cible ne prive pas la source de son mécanisme ; aucun autre verbe ne s’énonce avec sa raison. |
| 10 | Pseudo-dogmes (6.3.3.3.1) | `Leverages` | Appel au spirituel (6.3.3.3.2) | **retirer** | la cible est un cas de la source : « Vous affirmez qu’un énoncé qui, pris à la lettre, est dépourvu de sens rationnel doit en réalité être compris de manière spirituelle. » est une façon de faire « Vous adhérez à des idées ou à des théories qui semblent profondes ou significatives, mais qui manquent de fondement scientifique ou logique. » ; le verbe honnête (`est apparenté à`) est interdit entre frères (règle #1247), et la source n’a pas la cible pour levier. |
| 11 | Pseudo-philosophie (6.3.3.3.1.1) | `Leverages` | Sophisme philosophique (5.1.3.3) | **changer le verbe** | hors hiérarchie ; « Vous utilisez un jargon ou des concepts qui semblent profonds ou philosophiques, mais qui sont en réalité vagues, peu substantiels ou dénués de portée pratique. » est une façon de faire « Vous argumentez d’une manière qui soulève des problèmes quant à l’application de la logique à la connaissance. » : le vide de la source est le mode d’emploi de la cible, sans levier ni fin distincte (décision du 27/12) ; `est apparenté à` est le résidu exact, et il est permis ici. |
| 12 | Pseudoscience (6.3.3.3.1.2) | `Leverages` | Pseudoscepticisme (6.3.3.3.1.3) | **retirer** | « Vous présentez ou adoptez des croyances ou des pratiques dites scientifiques, mais qui manquent de preuves empiriques ou de méthodologie scientifique rigoureuse. » et « Vous affichez une attitude de scepticisme, mais en réalité, vous rejetez les nouvelles informations ou preuves sans examen objectif. » sont deux fautes distinctes — affirmer sans preuve, refuser la preuve — et la source n’a pas la cible pour levier ; le verbe honnête (`est apparenté à`) est interdit entre frères (règle #1247). |
| 13 | Pseudoscience (6.3.3.3.1.2) | `Leverages` | Pseudorationalisme (6.3.3.3.1.4) | **retirer** | même source que 12, autre cible : « Vous utilisez la logique ou la rationalité d’une manière qui semble correcte en surface, mais qui est fondamentalement erronée ou trompeuse. » — la pseudo-science n’a pas le pseudo-rationalisme pour instrument, et le pseudo-rationalisme n’est pas une manière de faire de la pseudo-science ; le verbe honnête (`est apparenté à`) est interdit entre frères (règle #1247). |
| 14 | Argument par la physique quantique (6.3.3.3.1.2.1) | `IsRelatedTo` | Conclusion hâtive (4.3.1) | **garder** | hors hiérarchie ; « Vous utilisez la référence à la physique quantique pour justifier votre manque de raisonnement. » est un cas de « Vous tirez des conclusions trop vite, sans disposer de suffisamment de preuves. » : la source **est une façon de faire** la cible, sans levier ni fin distincte (décision du 27/12) ; `est apparenté à` est le résidu exact, et il est permis ici. |
| 15 | Argument par la physique quantique (6.3.3.3.1.2.1) | `Leverages` | Sophisme philosophique (5.1.3.3) | **changer le verbe** | hors hiérarchie ; même source que 14, autre cible : « Vous argumentez d’une manière qui soulève des problèmes quant à l’application de la logique à la connaissance. » — l’argument par la physique quantique est une façon de faire cette argumentation pseudo-philosophique ; ni moyen ni fin distincts (décision du 27/12), `est apparenté à` est le résidu exact, et il est permis ici. |
| 16 | Pseudoscepticisme (6.3.3.3.1.3) | `Inverts` | Pseudoscience (6.3.3.3.1.2) | **garder** | l’axe est **que faire de la preuve** : « Vous affichez une attitude de scepticisme, mais en réalité, vous rejetez les nouvelles informations ou preuves sans examen objectif. » occupe le pôle *rejeter*, « Vous présentez ou adoptez des croyances ou des pratiques dites scientifiques, mais qui manquent de preuves empiriques ou de méthodologie scientifique rigoureuse. » le pôle *accepter sans preuve* — même défaut (traiter la preuve sans examen), polarité opposée sur un axe unique. **Verdict fragile** (rencontre 3). |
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
| garder | 12 | 50,0 % | 01, 02, 03, 04, 05, 06, 07, 08, 14, 16, 23, 24 |
| changer le verbe | 6 | 25,0 % | 11, 15, 18, 19, 21, 22 (→ `est apparenté à`) |
| retirer | 6 | 25,0 % | 09, 10, 12, 13, 17, 20 |
| **total** | **24** | **100 %** | |

**Dérivé** de la table du §5. Par verbe d’origine : `Leverages` 14 (2 garder, 6 changer, 6 retirer) ;
`Opposes` 4 (4 garder) ; `IsRelatedTo` 3 (3 garder) ; `Inverts` 2 (2 garder) ; `PredatesOn` 1 (1 garder).
Par place : entre **frères**, 13 liens — 7 gardés (01, 03, 04, 05, 06, 07, 16), 6 retirés ; **hors
hiérarchie**, 11 liens — 5 gardés (02, 08, 14, 23, 24), 6 changés (11, 15, 18, 19, 21, 22).

La part de liens gardés (50,0 %) est la plus haute de tous les pilotes de la famille : 6.1 à 35,6 %,
6.2 à 35,3 %, 6.3.1.1 à 2,5 %, 6.3.1.2 à 22,0 %, 6.3.2 à 19,2 %. La raison est dans la nature de la
tranche : elle est la partie « doctrines » de la famille (§6.4 E).

### 6.2 Les 6 retraits se répartissent en deux causes

- **Deux liens unissent deux frères dont l’un est le cas de l’autre** (10 et 20) : le lien 10 va des
  pseudo-dogmes vers l’appel au spirituel, le lien 20 revient ; la relation voulue est l’instance,
  mais le verbe honnête (`est apparenté à`) est interdit entre frères (règle #1247).
- **Quatre liens n’énoncent aucun verbe avec leur raison** (09, 12, 13, 17) : la source n’a pas la
  cible pour levier — le dogme opportuniste n’a pas besoin du dogmatisme, la pseudo-science n’a pas
  besoin du pseudo-scepticisme ni du pseudo-rationalisme, le pseudo-scepticisme n’a pas besoin d’un
  habillage rationnel — et aucune parenté plus fine ne s’énonce.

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

**Mesuré** sur `master` `d9647bfc`, requête `C-HIE` de la commande du §2 — les mêmes chiffres que
le §6.3 des dix pilotes précédents : la couche est identique depuis `0a24a16b` (le blob du CSV y est
le même que sur `d9647bfc`). Par famille d’origine (liens entre frères / liens sortants) :
1 (Insuffisance) : 28/64 ; 2 (Influence) : 78/134 ; 3 (Erreur mathématique) : 29/55 ;
4 (Erreur de raisonnement) : 16/29 ; 5 (Abus de langage) : 17/30 ; **6 (Tricherie) : 126/210** ;
7 (Obstruction) : 20/46.

La mesure de couche dit le **poids**, pas le verdict : la famille « Tricherie » (126 liens entre
frères sur 210) est la plus lourde des sept, et sa lecture est terminée avec cette tranche.

### 6.4 Ce que la lecture des définitions impose de constater (hors verdict)

**A. Une coquille dans le corpus.** La définition de `Terrorisme` (`6.3.3.2.5.2`) commence par
« ous justifiez ou participez à l’utilisation de la violence et de l’intimidation… » : le « V » de
« Vous » manque dans la cellule. **Relevé, non corrigé** : ce dossier est lecture seule, et la
correction d’une cellule relève de la PR d’application. La citation du lien 08 commence d’ailleurs
après la coquille.

**B. Deux relations sont écrites deux fois.** Les liens 03 et 05 (matérialisme contre vitalisme)
portent la même relation — `s’oppose à` est symétrique, les deux directions sont équivalentes. Les
liens 04 et 06 portent eux aussi la même relation (matérialisme contre idéalisme subjectif), mais avec
deux verbes différents : `s’oppose à` dans un sens, `inverse` dans l’autre. **Constat, pas verdict** :
une seule des deux écritures suffit, et le choix du verbe est une décision de taxonomie.

**C. La frontière des verdicts suit exactement la règle #1247.** Les six retraits sont **tous** entre
frères ; les six changements de verbe sont **tous** hors hiérarchie. Ce n’est pas un hasard de
répartition : le seul verbe qui reste aux six retraits (`est apparenté à`) est précisément celui que la
règle #1247 interdit entre frères. Aucun contre-exemple dans la tranche.

**D. Le corpus se sert de `précède` pour dire « canonique → copie ».** Sur les 31 liens `précède` de
la couche, **18 unissent deux nœuds qui portent le même nom** — dont huit aux définitions
strictement identiques (ratio 1,0) : le nœud d’une famille et sa copie dans la famille 6. Il en
reste 13 qui portent un autre nom, dont le lien 01 de cette tranche (ratio 0,303). Le lien 12 de la
tranche `6.3.2` (`Sophisme de régression` → `Sophisme de régression`, ratio 0,418) appartient à la
première catégorie : le corpus déclare lui-même la copie, par un `précède`.

**E. La tranche `6.3.3` est la partie « doctrines » de la famille.** Cinq des 24 liens opposent deux
positions philosophiques (objectivisme, matérialisme, vitalisme, idéalisme subjectif) ; l’inverse et
l’opposition s’y écrivent légitimement — deux doctrines ne se tiennent pas ensemble, c’est leur
définition même. D’où le taux de liens gardés (50,0 %), sans commune mesure avec les tranches de
liens entre effets et leurs cas (2,5 % à 35,6 %).

### 6.5 Le contrôle des fragments cités

Chaque « … » du §5 est une sous-chaîne **verbatim** de la définition ou du titre de l’une des deux
extrémités du lien, après normalisation (NFC, casse pliée, apostrophes unifiées, blancs réduits).
Le contrôle est rejoué par l’instrument, en confrontant la table des verdicts à la tranche :

```
python -I tools/2438-p24-183-tricherie-liens-tranche.py --base d9647bfc \
    --family Tricherie --prefix 6.3.3 --check-doc \
    docs/taxonomy/2438-pilote-liens-transverses-tricherie-6-3-3-2027-01-01.md
```

Il sort en 1 à la première citation introuvable, ou si le nombre de lignes, le numéro, la source, le
verbe, la cible ou le verdict d’une ligne s’écartent de la tranche.

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Dérivé** de la table du §5 ; aucun jeton déplacé ici. Si les 24 verdicts sont appliqués lors de la
PR CSV unique prévue par l’ordre : **6 liens disparaissent**, **6 liens changent de colonne** (tous
vers `crossLink_IsRelatedTo`), **aucun ne change de source ni de cible**. La tranche `6.3.3` passe
de **24 à 18 liens sortants** : 1 `précède` (01), 4 `s’oppose à` (02 à 05), 2 `inverse` (06, 16),
2 `exploite` (07, 08), 9 `est apparenté à` (14, 23, 24 et les six changements).

La couche passerait de **568 à 562** liens si cette seule tranche était appliquée :
`Leverages` 314 → 308 (six retraits), `IsRelatedTo` 87 → 93 (six arrivées), les six autres verbes
inchangés.

**La famille entière, maintenant lue.** Les six tranches de la famille « Tricherie » couvrent les
**210** liens sortants ; la somme de leurs tables de verdicts donne : **55 garder** (16 en `6.1`, 12
en `6.2`, 1 en `6.3.1.1`, 9 en `6.3.1.2`, 5 en `6.3.2`, 12 ici), **13 changements de verbe** (0, 0, 1,
3, 3, 6) et **142 retirer** (29, 22, 38, 29, 18, 6). La famille passerait donc de **210 à 68 liens
sortants** — 55 conservés et 13 reconvertis — et la couche de **568 à 426** liens. Ces trois chiffres
sont **dérivés** des six dossiers (les cinq autres sont dans des PR encore ouvertes, #2856 à #2859 et
cette PR) ; ils ne seront **mesurés** que le jour où la PR d’application sera jouée sur le CSV.

Ce que la PR d’application demandera aussi, hors de ce dossier : la régénération des cartes mentales
et de l’OWL, et la relecture des tests de couche (`CrossLinkArrowCountTests`,
`CrossLinkSiblingRedundancyTests`, `VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`).

---

## 8. Ce que le pilote n’établit pas

- **La validité des jugements** : c’est l’objet de la contre-lecture ; cinq rencontres (§4) attendent
  une décision.
- **La PR d’application** : aucun jeton n’est déplacé ici, et les 142 retraits de la famille ne sont
  qu’un **dérivé** tant que la PR n’a pas été jouée.
- **Les traductions** : les huit colonnes de langue ne sont pas lues ; la couche de liens est
  monolingue.
- **L’effet de la suppression sur le rendu** : aucune carte mentale n’est régénérée, aucun test de
  couche n’est rejoué ici.

*po-2024*
