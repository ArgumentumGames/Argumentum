# #2438 — pilote de requalification des liens transverses : la famille « Erreur mathématique »

**Issue :** [#2438](https://github.com/ArgumentumGames/Argumentum/issues/2438) · **Lane :** po-2024 · **Date :** 2026-12-26
**Base mesurée :** `master` `6493571b` · **Statut :** proposition en lecture seule — **aucune cellule du CSV n'est modifiée par ce dossier**.
**Révision :** 2026-12-27 — réponse à la contre-lecture de po-2023 (réserves sur 40 / 42 et sur 48 : §4, §5) ; dernière puce du §8 corrigée sur un état mesuré ; apostrophe du libellé `s’oppose à`. Aucun verdict ne change.

Ce dossier est le **quatrième pilote** de #2438, demandé à la lane par l'ordre du pool
([#458](https://github.com/ArgumentumGames/Argumentum/issues/458), point 10 de l'ordre po-2024) :
« #2438, famille suivante : pilote en document seul, même méthode. L'application au CSV se fera en
une seule PR pour toutes les familles relues. » Il **n'ouvre aucune PR CSV**. Il applique la grille
**sans la réécrire** : le sens des huit verbes est celui du premier pilote
([`2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md`](2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md), §3),
validé le 06/12, précisé par son arbitrage
([`2438-arbitrage-liens-abus-de-langage-2026-12-06.md`](2438-arbitrage-liens-abus-de-langage-2026-12-06.md), §1)
et par la contre-lecture du second pilote
([`2438-pilote-liens-transverses-erreur-de-raisonnement-2026-12-19.md`](2438-pilote-liens-transverses-erreur-de-raisonnement-2026-12-19.md), §9).

La famille lue est **« Erreur mathématique »** (racine `3`) : 102 nœuds, 25 cartes, **55 liens sortants**.
Elle est la plus petite des familles non relues encore porteuses de liens — les trois restantes en
portent 64, 134 et 210 (**mesuré** sur `6493571b`, par famille d'origine : 3, 1, 2, 6). Les **36 liens
entrants** (dont 7 depuis une autre famille) restent hors périmètre : ils seront relus avec la famille
qui les porte.

---

## 1. Ce que ce pilote fait, et ce qu'il ne fait pas

**Il fait :**

1. il rend **55 verdicts**, un par lien sortant, selon la grille validée le 06/12 (§5) ;
2. il nomme **quatre rencontres** : des cas où la grille validée ne tranche pas d'elle-même, ou
   où deux précédents validés divergent (§4) ;
3. il mesure ce que la couche porte **au-delà du pilote** quand le pilote révèle un défaut de
   couche (§6.3, §6.4) ;
4. il relève, **sans les trancher**, ce que la lecture des définitions impose de constater : des
   nœuds de même titre que le témoin joint ou non, un nœud dont la définition est identique à
   celle d'un autre sous un autre titre, trois quasi-doublons entre frères (§6.4).

**Il ne fait pas :**

- il ne change **aucune** cellule des CSV (ni Fallacies, ni Virtues) ;
- il ne régénère ni carte mentale, ni OWL, ni copie de production ;
- il ne redéfinit **pas** les huit verbes (§3 est un renvoi) ;
- il ne tranche pas les **doublons** de nœuds qu'il constate : fusionner deux positions est un
  changement de taxonomie, qui appartient à l'owner (§6.4) ;
- il ne juge pas les liens **entrants** (36) ni les trois autres familles non pilotées
  (408 liens sortants, **dérivé** : 568 − 30 − 29 − 46 − 55).

---

## 2. Le corpus mesuré

Un lien est une entrée d'une cellule `crossLink_*` ; une cellule peut en porter plusieurs,
séparés par `;`. La cible est le **`path`** taxonomique (par exemple `3.2.1.4.2`), jamais le
`PK` — les 55 cibles du pilote se résolvent toutes en `path`, aucune n'est non résolue (sur la
couche entière : 0 jeton non résolu sur 568), et aucun jeton n'est en outre le `PK` d'un
**autre** nœud que sa cible (contrôle d'ambiguïté : 0 cas). **Mesuré.**

Le fichier lu est le blob `4f68bb6e30feee4c9211075cb1531cf2a24f0e05`, d'empreinte SHA-256
`7b8a5e4dd42e9834ec379626ebb3eb492da7f87b80d876fb2de21ade8ca8a84b` : 4 191 527 octets,
1 408 lignes, 1 408 nœuds, 175 cartes, 568 liens. **Mesuré** (commande de rejeu en fin de section).

| verbe (colonne) | libellé affiché sur la carte | liens dans la famille |
|---|---|---:|
| `crossLink_Leverages` | exploite | 26 |
| `crossLink_IsRelatedTo` | est apparenté à | 10 |
| `crossLink_Inverts` | inverse | 6 |
| `crossLink_PredatesOn` | précède | 5 |
| `crossLink_Allows` | permet | 4 |
| `crossLink_Opposes` | s’oppose à | 3 |
| `crossLink_Denounces` | dénonce | 1 |
| `crossLink_Mirrors` | reflète | 0 |
| **total** | | **55** |

Les libellés sont ceux des cartes servies ; le test visuel les épingle mot pour mot
([`MindmapWrapperCapabilitiesTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.VisualTests/MindmapWrapperCapabilitiesTests.cs),
l. 1856, dictionnaire `fr`).

**Place des extrémités, mesuré :** 29 liens joignent deux **frères** (`exploite` 16, `inverse` 6,
`permet` 4, `s’oppose à` 3) et 26 sont **hors hiérarchie** l'un de l'autre (`exploite` 10,
`est apparenté à` 10, `précède` 5, `dénonce` 1) ; aucun ne joint un ancêtre à son descendant, ni un
nœud à lui-même ; aucun ne joint deux frères sous un verbe de ressemblance — c'est le test
([`CrossLinkSiblingRedundancyTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.Tests/MindmapGeneration/CrossLinkSiblingRedundancyTests.cs),
l. 48 et 56). **Symétrie, mesuré :** 36 liens sous un verbe dirigé, 19 sous un verbe symétrique.
Sept liens de la famille ont leur retour stocké au **même** verbe : trois paires internes
(`Sophisme de l’accident` ↔ `Sophisme de l’accident contraire`, 16 ↔ 19, `inverse` ;
`Erreur du parieur` ↔ `Erreur inverse du parieur`, 37 ↔ 38, `inverse` ;
`Régression infinie vicieuse` ↔ `Mauvais argument de la régression infinie`, 40 ↔ 42, `s’oppose à`)
et `Juste milieu` ↔ `Faux dilemme` (5.1.2.2.4, 46, `est apparenté à`). Sous un **autre** verbe :
05 et 25 (`précède` ↔ `est apparenté à` avec la position de même titre d'une autre famille),
27 et 30 (`permet` ↔ `exploite`), 33 et 34 (`permet` ↔ `exploite`) ; une paire réciproque sous le
même verbe dirigé : 18 ↔ 20 (deux `exploite`).

**Deux colonnes voisines, mesuré.** `type lien transverse` est vide sur les 102 nœuds de la
famille (3 valeurs dans le corpus, toutes « Opposé »). `+liens transverses` est une annotation
libre, pas une couche de liens : 5 cellules non vides sur 102 (52 sur 1 408 dans le corpus) ;
elles portent 8 jetons d'allure `path`, **0 périmé** (55 jetons et 8 périmés dans le corpus). Voir §6.4 D.

**Rejeu** (lecture seule, depuis la racine d'un checkout) :

```
python tools/2539-crosslink-grammar-witnesses.py --base 6493571b \
    --query C-LIENS --query C-FAM --query C-HIE --query O-BILAN \
    --query S-R --query P-MIX --query N-V --format markdown
```

Les comptes de la couche entière (§6.3), le bilan des obstructions et les listes de mêmes titres
sont rendus par cette commande. Les comptes **propres à la famille 3** (55, 29 / 26, 102, 25) et
les groupes du §6.4 viennent d'un instrument de lecture du blob qui suit la même règle de lecture
que la grammaire (`parse` : découpage sur `;`, cible résolue sur `path`, première occurrence
gagne) ; il n'est pas versionné. Chaque figure du §6.4 est dite **mesurée** sur cette base et
n'a pas de seconde source : c'est la limite que dit le §8.

---

## 3. Les huit verbes — renvoi

Le sens est celui du premier pilote (§3), repris du résolveur
([`CrossLinkResolver.cs`](../../Generation/Converters/Argumentum.AssetConverter/Mindmapper/CrossLinkResolver.cs),
l. 24–27 : les quatre derniers verbes sont symétriques). Rappel des épreuves appliquées ici, citées
sans modification :

| verbe | épreuve (premier pilote, §3) |
|---|---|
| précède | « La source est attestée avant la cible, et la cible hérite de son schéma ou y répond. L'épreuve : nommer la date ou l'attribution qui établit l'ordre. » |
| dénonce | « la source peut-elle se paraphraser "vous reprochez à votre adversaire de…" ? » |
| exploite | « Le procédé de la source utilise la cible comme levier : il ne fonctionne pas sans elle, alors que la cible peut exister sans lui. L'épreuve : retirer la cible et demander si la source perd son mécanisme. » |
| permet | « la réciproque doit être fausse » |
| s’oppose à | « peut-on tenir les deux à la fois ? » |
| inverse | « nommer l'axe, puis montrer que chaque terme en occupe le pôle opposé » |
| reflète | « même schéma inférentiel sous une autre surface » ; « L'épreuve : écrire le schéma commun et montrer la substitution. » |
| est apparenté à | « Résidu honnête » ; « L'épreuve : lequel des sept autres verbes peut être énoncé avec sa raison ? Si un seul le peut, c'est lui qu'il faut écrire. » |

Deux règles de la grille sont utilisées sans être rappelées à chaque ligne : `reflète` et
`est apparenté à` sont **interdits entre frères** (règle #1247, tenue par le test) ; `reflète`
exige une substitution qui **conserve la forme de l'erreur** — « le particulier n'est pas
substituable au générique » (arbitrage du 06/12, §1.2).

---

## 4. Rencontres — quatre points à valider par la contre-lecture

**1. Une descente de cible, et le verbe qui la lie (04).** `Appel aux petits nombres`
(3.1.1.1.1.1) — « Vous formulez une loi générale à partir d’une poignée d’exemples. » — porte un
`est apparenté à` vers `Argument bâclé` (1.1) — « Vous construisez un argument à partir
d’impressions ou d’anecdotes, sans preuve solide. » La cible stockée dit moins que la source ; sa
descendante `1.1.2.1` **Preuve anecdotique** — « Vous basez votre argumentation sur un événement
isolé, qui ne suffit pas à démontrer une règle générale. » — dit la même inférence : *un matériau
trop mince (une poignée d’exemples / un événement isolé) tient lieu de preuve d’une règle
générale*. La substitution (« une poignée d’exemples » ↔ « un événement isolé » ; « formulez une
loi générale » ↔ « démontrer une règle générale ») conserve la forme de l’erreur. Contre-épreuve
de sœur du second pilote (§9.2) : aucune des deux sœurs de la cible sous `Justification triviale`
(1.1.2) ne satisfait la définition de la source — `Pratique courante` (1.1.2.2) : « Vous
considérez qu’un comportement est justifié parce qu’il est communément adopté. » ; `Sophisme du
psychologue` (1.1.2.3) : « Vous confondez votre perspective individuelle avec une objectivité
universelle. » Même geste que le n° 08 du second pilote (`Preuve par l’exemple` 4.2.2.1.1 →
`1.1.2.1`, `reflète`).

**2. Deux paires `permet` / `exploite` réciproques, deux issues (27 / 30 ; 33 / 34).** La paire
27 / 30 : `Comparaisons multiples` (3.2.1.4.2) — « Vous multipliez les comparaisons en espérant
que l’une renforcera par hasard votre thèse. » — `permet` `Statistiques de l’occulte` (3.2.1.4.4)
— « Vous trouvez dans des anomalies statistiques la preuve de certaines croyances irrationnelles. » ;
le lien 27 tient : multiplier les comparaisons ouvre la possibilité de trouver une anomalie, et la
réciproque est fausse (trouver une anomalie ne demande pas de multiplier les comparaisons). Le
retour `exploite` (30) tombe : « trouvez dans des anomalies la preuve » n’a pas besoin de
« multiplier les comparaisons ». La paire 33 / 34 ne laisse tenir aucun des deux : `Oubli de la
fréquence de base` (3.2.2.2.1) — « Vous ignorez les statistiques de départ dans votre calcul des
probabilités, ce qui vous conduit à surestimer certains résultats. » — et `Sophisme du procureur`
(3.2.2.2.3) — « Vous confondez la probabilité qu’un événement se produise en général avec la
probabilité qu’il se soit produit dans un cas particulier. » — sont deux mécanismes distincts (le
taux de base négligé d’un côté, deux probabilités conditionnelles confondues de l’autre) ; aucune
définition ne dit que l’une repose sur l’autre. Le contraste fixe la frontière de `permet` : la
source doit ouvrir la possibilité de la cible **et** la réciproque doit être fausse.

**3. Trois `s’oppose à` entre frères sont des pôles, pas des contraires (36, 40, 42).** Le second
pilote a changé ses trois `s’oppose à` en `inverse` (3 sur 3), tous jumeaux polaires. Ici :
`Erreur du parieur` (3.2.2.3.2) — « Vous supposez que des écarts statistiques vont forcément se
compenser lors de futurs événements aléatoires. » — et `Main chaude` (3.2.2.3.1) — « Vous croyez
que vos succès récents augmenteront vos chances de réussir à nouveau. » — occupent les deux pôles
de l’axe « ce que les résultats passés annoncent pour des tirages indépendants » (compensation /
répétition). `Régression infinie vicieuse` (3.2.3.2.1) — « Vous construisez une chaîne de
causalité infinie qui mène à une incohérence. » — et `Mauvais argument de la régression infinie`
(3.2.3.2.2) — « Vous dénoncez à tort une régression infinie comme étant vicieuse. » — occupent les
deux pôles de l’axe « la régression infinie est-elle vicieuse ? » ; la paire est stockée dans les
deux sens sous `s’oppose à`, et les deux liens passent à `inverse` (réciproque admise, comme
16 ↔ 19 et 37 ↔ 38). Le test de `s’oppose à` — « peut-on tenir les deux à la fois ? » — ne
s’applique pas à deux erreurs jumelles d’un même axe : chacune en occupe un pôle.

**Réserve de la contre-lecture (po-2023, 26/12) sur 40 / 42.** Construire une chaîne vicieuse et
dénoncer à tort une autre ne sont pas deux réponses opposées à la même question : la définition de
la source ne dit pas qu’une régression n’est pas vicieuse. La réserve tient sur le texte de la
source seul. L’axe se fonde sur la définition de leur parent, `Mauvais argument de la régression`
(3.2.3.2) : « Votre argument repose sur une mauvaise appréciation d’une chaîne infinie de
justifications. » — les deux enfants sont deux **appréciations fausses** de la valeur d’une chaîne
infinie, et l’axe est cette valeur : vicieuse ou non. La source s’appuie, dans son argument, sur
une chaîne « qui mène à une incohérence » : elle tient pour soutenable ce qui est vicieux ; la
cible tient pour vicieuse, « à tort », ce qui ne l’est pas. Même défaut, polarité contraire — le
vice non vu, le vice allégué à tort. **Condition de lecture** : le pôle de la source ne se lit qu’à
travers le parent, sa propre définition ne le formule pas ; sans cette lecture, l’axe n’a qu’un
pôle écrit et les deux liens se retirent.

**4. Les six `inverse` gardés entre frères — deux paires réciproques, deux liens à sens unique
(07, 21).** Quatre des six sont stockés en paire (16 ↔ 19, 37 ↔ 38) ; 07 et 21 le sont d’un seul
sens. Pour chacun, l’axe est nommé : 07 `Appel à la coïncidence` → `Généralisation hâtive`, le poids
accordé à l’échantillon — la source rejette les conclusions valables d’« un échantillon
représentatif, les considérant comme de simples coïncidences », la cible déduit « une règle globale
d’un échantillon trop restreint » ; 21 `Généralisation excessive` → `Sophisme de l’accident`, le
sens de l’inférence entre cas et règle — la source part du cas et en fait « une norme
universelle », la cible part de la règle et l’applique « sans tenir compte des exceptions
pertinentes ». La grille ne dit pas qu’un verbe symétrique doit être écrit des deux côtés : le
pilote garde les deux liens à sens unique et demande à la contre-lecture si l’axe tient.

**Réserve de la contre-lecture (po-2023, 26/12) sur 48 — `Défilé des horreurs` (3.3.1.3.2)
—exploite→ `Appel à la terreur` (2.2.2.4), verdict garder.** La définition parle de conséquences
dramatiques présentées comme inévitables pour dissuader ; elle ne dit pas que provoquer la peur est
indispensable, et une dissuasion par calcul paraît possible sans appel à la terreur : le critère
fort d’`exploite` n’est pas établi par le seul texte. Réponse : l’épreuve de la grille est de
retirer la cible et de demander si la source perd son mécanisme. Retiré, le caractère dramatique
laisse la prédiction d’événements peu probables — la définition de la sœur, `Pente glissante`
(3.3.1.3.1) : « Vous rejetez une proposition en prédisant une série peu probable d’événements
négatifs. » — et le nœud n’a plus de mécanisme propre (quasi-doublon, n° 49 et §6.4 C). Le calcul
ne porte pas la dissuasion dans la définition même, qui dit les conséquences « peu probables » ;
ce qui les rend dissuasives est leur caractère dramatique, la crainte qu’elles inspirent. Si l’on
décrit l’effet comme un calcul sur des conséquences crues inévitables, l’erreur est alors celle de
la prédiction improbable, et le lien avec la cible ne se justifie plus. **Condition de lecture** :
que le caractère dramatique soit un levier de crainte ; la définition ne nomme pas la peur. Un
avis contraire retire le lien sans toucher au reste.

---

## 5. Les 55 verdicts

Les fragments entre « » sont cités tels quels de `desc_fr`. Les numéros sont ceux de la lecture
de la couche, par `path` croissant de la source. « Frères » = même nœud parent dans le `path`.
Quand le verdict propose une autre cible, la colonne « cible » montre la cible **stockée** et la
raison nomme la nouvelle.

| # | source (`path`) | verbe | cible (`path`) | verdict | raison |
|---|---|---|---|---|---|
| 01 | Généralisation abusive (3.1) | `PredatesOn` | Généralisation abusive (6.3.1.2.2.1.3) | **retirer** | même titre, définitions à une tournure près — « Vous formulez une généralisation qui n’est pas valable dans le cas considéré. » contre « Vous faites une généralisation qui n’est pas valide dans cette situation. » ; homonyme, aucune date n’établit l’ordre. Grain nommé : confluence (§6.4 A). |
| 02 | Échantillon non représentatif (3.1.1.1) | `Leverages` | Biais de sélection (3.1.1.3) | **retirer** | frères ; « un ensemble d’individus qui n’est pas assez diversifié » ne repose pas sur « sélectionnez ou mettez en avant des données spécifiques » : l’un dit un échantillon mal composé, l’autre un tri orienté des données ; l’épreuve de `exploite` échoue et les verbes de ressemblance sont interdits entre frères. |
| 03 | Appel aux petits nombres (3.1.1.1.1.1) | `Leverages` | Insensibilité à la taille de l’échantillon (3.1.1.1.1.2) | **retirer** | frères ; « formulez une loi générale à partir d’une poignée d’exemples » n’est pas « ne prenez pas en compte la taille de l’échantillon dans l’évaluation de la fiabilité des données » : l’un conclut trop vite, l’autre évalue mal ; l’épreuve de `exploite` échoue. |
| 04 | Appel aux petits nombres (3.1.1.1.1.1) | `IsRelatedTo` | Argument bâclé (1.1) | **descendre la cible vers `1.1.2.1`, changer → `reflète`** | la cible stockée dit moins que la source ; sa descendante `1.1.2.1` **Preuve anecdotique** dit la même inférence : « une poignée d’exemples » ↔ « un événement isolé », « formulez une loi générale » ↔ « démontrer une règle générale » ; contre-épreuve de sœur passée (`Pratique courante` 1.1.2.2 et `Sophisme du psychologue` 1.1.2.3 ne satisfont pas la source). Rencontre 1 (§4). |
| 05 | Insensibilité à la taille de l’échantillon (3.1.1.1.1.2) | `PredatesOn` | Insensibilité à la taille de l’échantillon (6.3.1.1.2.3.1) | **retirer** | même titre, définitions à une tournure près — « Vous ne prenez pas en compte la taille de l’échantillon dans l’évaluation de la fiabilité des données. » contre « Vous ne tenez pas compte de la taille de l’échantillon lorsque vous évaluez la fiabilité des données. » ; homonyme ; un retour stocké sous `est apparenté à`. Grain nommé : confluence (§6.4 A). |
| 06 | Insensibilité à la taille de l’échantillon (3.1.1.1.1.2) | `IsRelatedTo` | Argument bâclé (1.1) | **garder** | hors hiérarchie ; l’un juge mal la fiabilité d’une donnée en ignorant la taille de l’échantillon — « Vous ne prenez pas en compte la taille de l’échantillon » — l’autre construit un argument sur « des impressions ou des anecdotes, sans preuve solide » : même famille, le défaut de la preuve, sans qu’aucun verbe plus précis s’énonce avec sa raison ; `est apparenté à` est le résidu exact. |
| 07 | Appel à la coïncidence (3.1.1.1.2) | `Inverts` | Généralisation hâtive (3.1.1.1.1) | **garder** | frères ; axe unique, le poids accordé à l’échantillon : la source rejette les conclusions valables d’« un échantillon représentatif, les considérant comme de simples coïncidences », la cible déduit « une règle globale d’un échantillon trop restreint » ; chaque terme occupe le pôle opposé (refus de conclure / conclusion sur trop peu). Lecture d’axe. Rencontre 4 (§4). |
| 08 | Biais de confirmation (3.1.1.2) | `Leverages` | Biais de sélection (3.1.1.3) | **retirer** | frères ; quasi-jumeaux — « vous concentrez uniquement sur les éléments qui renforcent votre argumentation, en écartant tout ce qui pourrait la contester » contre « sélectionnez ou mettez en avant des données spécifiques … en négligeant d’autres données pertinentes » : la source ne dit pas qu’elle repose sur la cible, elle dit le même défaut autrement. Quasi-doublon (§6.4 C). |
| 09 | Vivacité trompeuse (3.1.1.2.2.1) | `IsRelatedTo` | Preuve anecdotique (1.1.2.1) | **garder** | hors hiérarchie ; « préférez les histoires marquantes aux statistiques rigoureuses » et « basez votre argumentation sur un événement isolé, qui ne suffit pas à démontrer une règle générale » : même famille, l’anecdote tenue pour preuve ; la source dit le motif (l’histoire marquante), la cible le matériau (l’événement isolé) ; aucun verbe plus précis ne s’énonce avec sa raison. |
| 10 | Sophisme de l’apex (3.1.1.2.3) | `Leverages` | Picorage de données (3.1.1.2.1) | **retirer** | frères ; « généralisez abusivement à partir des caractéristiques des meilleurs éléments d’un groupe » ne repose pas sur « ignorez les faits qui ne vont pas dans le sens de votre argumentation » : l’un généralise d’une élite, l’autre trie les faits ; épreuve de `exploite` en échec, verbes de ressemblance interdits entre frères. |
| 11 | Sophisme de l’apex (3.1.1.2.3) | `Leverages` | Biais de représentativité (3.1.1.2.2) | **retirer** | frères ; « caractéristiques des meilleurs éléments » ne repose pas sur « informations surtout qualitatives plutôt que quantitatives » : deux défauts d’échantillon distincts ; épreuve en échec, verbes de ressemblance interdits entre frères. |
| 12 | Picorage des noix (3.1.1.2.3.1) | `IsRelatedTo` | Argument bâclé (1.1) | **garder** | hors hiérarchie ; « généralisez à tout un groupe les traits de ses pires éléments, faute d’avoir choisi un échantillon représentatif » et « construisez un argument à partir d’impressions ou d’anecdotes, sans preuve solide » : même insuffisance de preuve, la source ajoute l’échantillon mal choisi ; `est apparenté à` est le résidu exact. |
| 13 | Biais du survivant (3.1.1.3.1) | `Leverages` | Sophisme d’exclusion (3.1.1.3.2) | **retirer** | frères ; « évaluez un projet uniquement à partir de ses réussites passées, sans tenir compte des échecs moins visibles » ne repose pas sur « donnez une loi générale à partir de données statistiques exactes, mais sans tenir compte d’informations importantes » : l’un décrit les échecs invisibles (survivants), l’autre l’omission d’informations contraires ; aucun levier de l’un sur l’autre. |
| 14 | Sophisme du postiche (3.1.1.3.1.1) | `Leverages` | Argument bâclé (1.1) | **changer → est apparenté à** | hors hiérarchie ; « établissez une loi générale à partir d’exemples qui ne peuvent que corroborer votre hypothèse » ne repose pas sur « des impressions ou des anecdotes, sans preuve solide » : la source dit un échantillon circulaire, la cible une preuve anecdotique ; même défaut de preuve insuffisante — `exploite` échoue, `reflète` ne conserve pas la forme — `est apparenté à` est le résidu. |
| 15 | Sophisme d’exclusion (3.1.1.3.2) | `IsRelatedTo` | Effet du lampadaire (1.3.1.1.3) | **garder** | hors hiérarchie ; « établissez une loi générale à partir de données statistiques exactes, mais sans tenir compte d’informations importantes qui vont à l’encontre de votre thèse » et « cherchez vos réponses là où il est facile de regarder, en ignorant des pistes plus importantes mais moins accessibles » : même famille, l’information pertinente ignorée parce que dérangeante ou hors d’atteinte ; aucun verbe plus précis ne s’énonce avec sa raison. |
| 16 | Sophisme de l’accident (3.1.2.1) | `Inverts` | Sophisme de l’accident contraire (3.1.2.2) | **garder** | frères ; paire stockée dans les deux sens (n° 19) ; axe unique, le sens de l’inférence entre règle et cas : la source applique la règle générale à une situation particulière « sans tenir compte des exceptions pertinentes », la cible « transforme une exception en règle générale » ; pôles opposés. |
| 17 | Sophisme du vrai Écossais (3.1.2.1.1) | `Leverages` | Sophisme du vrai Écossais (5.1.2.2.3) | **retirer** | même titre, définitions à un mot près — « l’idée générale que vous soutenez » contre « l’idée générale que vous défendez » ; homonyme ; groupe de trois nœuds de même titre (1.1.3.3.2, 3.1.2.1.1, 5.1.2.2.3). Grain nommé : confluence (§6.4 A). |
| 18 | Sophisme de l’accident contraire (3.1.2.2) | `Leverages` | Généralisation excessive (3.1.2.3) | **retirer** | frères ; paire réciproque sous le même verbe (n° 20) : l’épreuve de `exploite` ne peut pas être vraie dans les deux sens, et « transformez une exception en règle générale » dit presque mot pour mot « accordez trop d’importance à des cas particuliers et les traitez comme s’ils constituaient une norme universelle ». |
| 19 | Sophisme de l’accident contraire (3.1.2.2) | `Inverts` | Sophisme de l’accident (3.1.2.1) | **garder** | réciproque du 16, même axe. |
| 20 | Généralisation excessive (3.1.2.3) | `Leverages` | Sophisme de l’accident contraire (3.1.2.2) | **retirer** | réciproque du 18, même raison. |
| 21 | Généralisation excessive (3.1.2.3) | `Inverts` | Sophisme de l’accident (3.1.2.1) | **garder** | frères ; axe unique, le sens de l’inférence entre cas et règle : la source part du cas particulier et en fait « une norme universelle », la cible part de la règle générale et l’applique « sans tenir compte des exceptions pertinentes » ; pôles opposés. Lecture d’axe. Rencontre 4 (§4). |
| 22 | Stéréotype (3.1.2.3.1) | `PredatesOn` | Stéréotype (6.3.2.2.1) | **retirer** | même titre, définitions quasi identiques — « généralisation abusive de croyances communes qui catégorisent des objets, des personnes ou des groupes » contre « croyances généralisées, souvent simplistes, concernant les caractéristiques d’un groupe de personnes » ; homonyme, aucune date n’établit l’ordre. Grain nommé : confluence (§6.4 A). |
| 23 | Exception écrasante (3.1.2.4) | `Leverages` | Généralisation excessive (3.1.2.3) | **retirer** | frères ; « généralisation dont la validité exige de nombreuses conditions particulières » ne repose pas sur « accordez trop d’importance à des cas particuliers » : l’une dit une règle vraie sous conditions, l’autre une règle tirée d’exceptions ; épreuve en échec. |
| 24 | Confusion entre antériorité et causalité (3.2.1.2) | `Leverages` | Confusion entre corrélation et causalité (3.2.1.1) | **retirer** | frères ; « supposez qu’un événement est la cause d’un autre uniquement parce qu’il l’a précédé » ne repose pas sur « deux phénomènes coïncident ou évoluent ensemble » : l’une prend l’ordre temporel pour la cause, l’autre la simultanéité ; deux confusions jumelles, aucun levier de l’une sur l’autre. |
| 25 | Sophisme de régression (3.2.1.3) | `PredatesOn` | Sophisme de régression (6.3.2.1.3.2) | **retirer** | même titre, définitions à une tournure près — « attribuez une cause erronée à ce qui n’est que le résultat d’une fluctuation tout à fait normale » contre « attribuez un résultat à des causes spécifiques alors qu’il pourrait simplement s’agir d’un retour à la moyenne statistique » ; homonyme ; un retour stocké sous `est apparenté à`. Grain nommé : confluence (§6.4 A). |
| 26 | Pêche aux données (3.2.1.4) | `Allows` | Corrélation illusoire (3.2.1.5) | **garder** | frères, verbe dirigé ; « cherchez dans les données, après coup, un résultat qui soutient votre thèse » ouvre la possibilité de « percevoir une relation entre deux variables qui ne sont pas liées » : la pêche aux données laisse la place à la corrélation illusoire ; la réciproque est fausse — percevoir une corrélation ne demande pas de chercher après coup. |
| 27 | Comparaisons multiples (3.2.1.4.2) | `Allows` | Statistiques de l’occulte (3.2.1.4.4) | **garder** | frères, verbe dirigé ; « multipliez les comparaisons en espérant que l’une renforcera par hasard votre thèse » ouvre la possibilité de « trouver dans des anomalies statistiques la preuve de certaines croyances irrationnelles » ; la réciproque est fausse : trouver une anomalie ne demande pas de multiplier les comparaisons. Rencontre 2 (§4) ; le retour `exploite` (n° 30) tombe. |
| 28 | Sophisme du chausse-pied (3.2.1.4.3) | `Leverages` | Preuve anecdotique (1.1.2.1) | **changer → est apparenté à** | hors hiérarchie ; « arrangez les faits de manière biaisée pour défendre votre thèse, au mépris de la rigueur scientifique » ne repose pas sur « un événement isolé, qui ne suffit pas à démontrer une règle générale » : la source dit un arrangement biaisé, la cible un matériau insuffisant ; même défaut de preuve — `exploite` échoue, `reflète` ne conserve pas la forme — `est apparenté à` est le résidu. |
| 29 | Statistiques de l’occulte (3.2.1.4.4) | `Leverages` | Tireur d’élite texan (3.2.1.4.1) | **retirer** | frères ; « trouvez dans des anomalies statistiques la preuve de certaines croyances irrationnelles » ne repose pas sur « repérez une tendance après coup et inventez une cause » : l’un lit une preuve dans une anomalie, l’autre invente une cause après coup ; aucun levier, verbes de ressemblance interdits entre frères. |
| 30 | Statistiques de l’occulte (3.2.1.4.4) | `Leverages` | Comparaisons multiples (3.2.1.4.2) | **retirer** | frères ; réciproque du 27 : « trouvez dans des anomalies la preuve » ne demande pas de « multiplier les comparaisons » ; l’épreuve de `exploite` échoue. Rencontre 2 (§4). |
| 31 | Corrélation illusoire (3.2.1.5) | `PredatesOn` | Corrélation illusoire (6.3.1.1.2.3.2) | **retirer** | même titre et définition identique mot pour mot — « Vous percevez une relation entre deux variables qui ne sont pas liées. » ; copie ; aucune date n’établit l’ordre. Grain nommé : confluence (§6.4 A). |
| 32 | Oubli de la fréquence de base (3.2.2.2.1) | `Leverages` | Appel aux probabilités inversées (3.2.2.2.4) | **retirer** | frères ; « ignorez les statistiques de départ dans votre calcul des probabilités » ne repose pas sur « inversez les probabilités en confondant la probabilité qu’un événement en implique un autre avec la probabilité inverse » : deux erreurs de probabilité distinctes ; épreuve en échec. |
| 33 | Oubli de la fréquence de base (3.2.2.2.1) | `Allows` | Sophisme du procureur (3.2.2.2.3) | **retirer** | frères ; deux mécanismes distincts — négliger le taux de base (« statistiques de départ ») d’un côté, confondre « la probabilité qu’un événement se produise en général » et « celle qu’il se soit produit dans un cas particulier » de l’autre ; aucune définition ne dit que l’une repose sur l’autre ; la réciproque n’est pas fausse pour autant : `permet` ne s’énonce pas avec sa raison. Rencontre 2 (§4) ; le retour `exploite` (n° 34) tombe. |
| 34 | Sophisme du procureur (3.2.2.2.3) | `Leverages` | Oubli de la fréquence de base (3.2.2.2.1) | **retirer** | réciproque du 33, même raison. |
| 35 | Sophisme du procureur (3.2.2.2.3) | `Leverages` | Appel aux probabilités inversées (3.2.2.2.4) | **retirer** | frères ; « confondez la probabilité qu’un événement se produise en général avec la probabilité qu’il se soit produit dans un cas particulier » ne repose pas sur « inversez les probabilités en confondant la probabilité qu’un événement en implique un autre avec la probabilité inverse » : deux confusions conditionnelles distinctes ; épreuve en échec. |
| 36 | Erreur du parieur (3.2.2.3.2) | `Opposes` | Main chaude (3.2.2.3.1) | **changer → inverse** | frères ; jumeaux polaires sur l’axe « ce que les résultats passés annoncent pour des tirages indépendants » : la source attend que « des écarts statistiques vont forcément se compenser », la cible que « vos succès récents augmenteront vos chances de réussir à nouveau » ; pôles opposés, `inverse` et non `s’oppose à`. Rencontre 3 (§4). |
| 37 | Erreur du parieur (3.2.2.3.2) | `Inverts` | Erreur inverse du parieur (3.2.2.3.3) | **garder** | frères ; paire stockée dans les deux sens (n° 38) ; axe unique, le sens du raisonnement entre tirages passés et résultat : la source attend la compensation d’un écart, la cible voit dans « un événement peu probable » « le résultat de nombreuses tentatives précédentes » ; pôles opposés. Lecture d’axe. Rencontre 4 (§4). |
| 38 | Erreur inverse du parieur (3.2.2.3.3) | `Inverts` | Erreur du parieur (3.2.2.3.2) | **garder** | réciproque du 37, même axe. |
| 39 | Argument de la barbe (3.2.3.1.1) | `Leverages` | Argument de la barbe (5.3.2.1.2.1) | **retirer** | même titre, définitions à un mot près — « En affirmant » contre « En soutenant » ; homonyme. Grain nommé : confluence (§6.4 A). |
| 40 | Régression infinie vicieuse (3.2.3.2.1) | `Opposes` | Mauvais argument de la régression infinie (3.2.3.2.2) | **changer → inverse** | frères ; paire stockée dans les deux sens sous `s’oppose à` (n° 42) ; axe lu par la définition du parent : la valeur d’une chaîne infinie, vicieuse ou non — la source s’appuie, dans son argument, sur une chaîne « qui mène à une incohérence », la cible tient pour vicieuse, « à tort », ce qui ne l’est pas ; même défaut à polarité contraire : `inverse` et non `s’oppose à` ; réserve de la contre-lecture et condition de lecture : rencontre 3 (§4). |
| 41 | Hypothèse de l’homoncule (3.2.3.2.1.1) | `IsRelatedTo` | Argument circulaire (4.1.1.1) | **garder** | hors hiérarchie ; « tentez d’expliquer un phénomène en le réduisant à une version plus simple de lui-même, ce qui mène à un raisonnement circulaire » et « raisonnez en cercle : chaque argument repose sur l’acceptation préalable de la conclusion » : même cercle, la source par réduction (homoncule), la cible par pétition ; `reflète` échoue — le particulier n’est pas substituable au générique —, `est apparenté à` est le résidu. |
| 42 | Mauvais argument de la régression infinie (3.2.3.2.2) | `Opposes` | Régression infinie vicieuse (3.2.3.2.1) | **changer → inverse** | réciproque du 40 : même axe, même réserve, même condition de lecture (§4). |
| 43 | Justification infinie (3.2.3.2.2.1) | `Leverages` | Justification infinie (7.2.2.1.2) | **retirer** | même titre, définitions à une tournure près — « aboutir » contre « arriver » ; homonyme ; groupe de trois nœuds de même titre (3.2.3.2.2.1, 6.2.1.1.1.2, 7.2.2.1.2, le lien va au dernier). Grain nommé : confluence (§6.4 A). |
| 44 | Fausse précision (3.3.1.1) | `Denounces` | Fausse précision (5.3.2.1.1) | **retirer** | même titre, définitions quasi identiques — « paraissent précises » contre « semblent précises » ; homonyme ; la même paire que le n° 28 du premier pilote (alors `Leverages`, de l’autre côté). Grain nommé : confluence (§6.4 A). |
| 45 | Statistiques manipulées (3.3.1.1.1) | `Leverages` | Preuve par les grands nombres (2.1.1.5.2.1) | **changer → est apparenté à** | hors hiérarchie ; « présentez les données de manière biaisée pour soutenir votre argumentation » ne repose pas sur « impressionnez par des chiffres énormes pour masquer le manque de solidité de votre argument » : la source dit la présentation biaisée, la cible la taille des chiffres ; même défaut — des chiffres qui trompent —, `reflète` échoue, `est apparenté à` est le résidu. |
| 46 | Juste milieu (3.3.1.2.2) | `IsRelatedTo` | Faux dilemme (5.1.2.2.4) | **garder** | hors hiérarchie ; paire stockée dans les deux sens (`Faux dilemme` 5.1.2.2.4 → `Juste milieu`) ; « face à deux positions antagonistes, affirmez que la solution réside dans le compromis » et « raisonnez à partir d’un choix limité à deux options » : même appauvrissement du champ des possibles, sans substitution ni levier ; la parenté est le résidu exact. |
| 47 | Sophisme de la vitre cassée (3.3.1.2.4) | `IsRelatedTo` | Réductionnisme causal (4.1.3.1) | **garder** | hors hiérarchie ; « prétendez que la destruction d’un bien enrichit la société grâce à l’activité économique qu’elle engendre » et « attribuez des causes à un phénomène de façon trop simpliste, en négligeant l’ensemble des facteurs qui ont pu y contribuer » : même simplification causale — la source isole une cause bénéfique, la cible néglige les autres facteurs ; aucun verbe plus précis. |
| 48 | Défilé des horreurs (3.3.1.3.2) | `Leverages` | Appel à la terreur (2.2.2.4) | **garder** | hors hiérarchie ; « présentez des conséquences dramatiques et peu probables comme inévitables afin de dissuader d’une action » : la cible dit le levier, « provoquez la peur chez votre auditoire pour le persuader, en délaissant les arguments raisonnables » ; la peur est le levier du défilé des horreurs, qui l’emploie sans le dire ; la cible existe sans lui. Réserve de la contre-lecture et réponse : fin du §4. |
| 49 | Défilé des horreurs (3.3.1.3.2) | `Leverages` | Pente glissante (3.3.1.3.1) | **retirer** | frères ; quasi-jumeaux — « présentez des conséquences dramatiques et peu probables comme inévitables » contre « rejetez une proposition en prédisant une série peu probable d’événements négatifs » : la source ne dit pas qu’elle repose sur la cible ; épreuve en échec et verbes de ressemblance interdits entre frères. Quasi-doublon (§6.4 C). |
| 50 | Appel au paradoxe (3.3.2.2) | `IsRelatedTo` | Inconsistance (4.3.2) | **garder** | hors hiérarchie ; « utilisez un raisonnement paradoxal pour brouiller les pistes » et « votre raisonnement repose sur des affirmations qui se contredisent entre elles » : même famille, la contradiction interne ; la source en fait un procédé pour brouiller, la cible un état du raisonnement ; aucun verbe plus précis. |
| 51 | Sophisme du cellophane (3.3.2.2.3) | `Leverages` | Définition trop large (5.1.2.1.1) | **garder** | hors hiérarchie ; « exagérez l’étendue d’un marché pour échapper à une accusation de monopole » : la cible dit le levier, « votre argument repose sur une définition trop large » ; la source emploie la définition élargie, elle ne fonctionne pas sans elle ; la cible existe sans le monopole. |
| 52 | Division par zéro (3.3.3.1.1) | `Allows` | Pseudo démonstration d’égalité entre nombres (3.3.3.1.2) | **garder** | frères, verbe dirigé ; « un raisonnement qui implique, de manière cachée, une division par zéro » ouvre la possibilité de « prétendez à tort que deux nombres différents sont égaux en masquant une erreur de calcul » : la division par zéro est l’erreur cachée typique de la pseudo-démonstration ; la réciproque est fausse — une pseudo-démonstration peut masquer une autre erreur de calcul. |
| 53 | Pseudo démonstration d’égalité entre nombres (3.3.3.1.2) | `IsRelatedTo` | Déduction invalide (4.3) | **garder** | hors hiérarchie ; « prétendez à tort que deux nombres différents sont égaux en masquant une erreur de calcul » et « tirez des conclusions qui ne découlent pas logiquement de vos prémisses » : la source est un cas de la cible (une déduction invalide sur des nombres) ; le particulier n’est pas substituable au générique : `reflète` échoue, la parenté est le résidu exact. |
| 54 | Détournement de symbole (3.3.3.2) | `Leverages` | Sophisme référentiel (5.3.2.3.2.1.1) | **retirer** | hors hiérarchie ; « utilisez un symbole mathématique dans un sens autre que celui qui est établi pour induire en erreur » ne repose pas sur « croyez qu’un mot et l’objet auquel il renvoie sont liés de manière indissociable » : la source détourne un sens, la cible croit un lien mot-chose ; ni levier, ni schéma commun. |
| 55 | Pseudo-science (3.3.3.3) | `Leverages` | Argument sorti de nulle part (1.1.3.5) | **changer → est apparenté à** | hors hiérarchie ; « faites passer des théories non fondées pour des faits scientifiques » ne repose pas sur « utilisez des arguments inventés de toutes pièces, aussi absurdes soient-ils » : la source présente une théorie, la cible fabrique des arguments ; même défaut — une proposition sans fondement présentée comme établie —, `reflète` échoue, `est apparenté à` est le résidu. |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 20 | 36 % | 06, 07, 09, 12, 15, 16, 19, 21, 26, 27, 37, 38, 41, 46, 47, 48, 50, 51, 52, 53 |
| retirer | 27 | 49 % | 01, 02, 03, 05, 08, 10, 11, 13, 17, 18, 20, 22, 23, 24, 25, 29, 30, 31, 32, 33, 34, 35, 39, 43, 44, 49, 54 |
| changer le verbe | 7 | 13 % | 14, 28, 45, 55 (→ `est apparenté à`) ; 36, 40, 42 (→ `inverse`) |
| descendre la cible | 1 | 2 % | 04 (cible `1.1.2.1`, verbe → `reflète`) |
| **total** | **55** | **100 %** | |

**Dérivé** de la table du §5. Par verbe d'origine : `Leverages` 26 (2 garder, 20 retirer, 4 changer) ;
`IsRelatedTo` 10 (9 garder, 1 descendre) ; `Inverts` 6 (6 garder) ; `PredatesOn` 5 (5 retirer) ;
`Allows` 4 (3 garder, 1 retirer) ; `Opposes` 3 (3 changer) ; `Denounces` 1 (1 retirer). Par place :
entre **frères**, 29 liens — 9 gardés, 3 changés (36, 40, 42), 17 retirés ; **hors hiérarchie**,
26 liens — 11 gardés, 5 changés (14, 28, 45, 55 ; 04 descendu), 10 retirés.

Trois écarts avec les trois premiers pilotes : **`exploite` tient deux fois sur 26** (48, 51 ; le
premier pilote en tenait 14 sur 27, le second 4 sur 12, le troisième 3 sur 35) ; **aucun `précède`
ne tient** (0 sur 5, tous retirés ; le troisième en changeait son seul lien) ; **aucun `s’oppose à`
ne tient** (0 sur 3, tous → `inverse`, comme le second pilote 3 sur 3) et **aucun `dénonce` ne
tient** (0 sur 1). À l'inverse, **`permet` tient trois fois sur quatre** (26, 27, 52) et **`inverse`
six fois sur six**.

### 6.2 Les 27 retraits se répartissent en quatre causes

**Neuf liens joignent deux positions d'un même sophisme** (01, 05, 17, 22, 25, 31, 39, 43, 44) :
une **copie** (définition identique mot pour mot : 31) et huit **homonymes** presque mot pour mot
(01, 05, 17, 22, 25, 39, 43, 44). Le lien ne dit pas une relation entre deux sophismes : il relie
deux positions d'un même sophisme. Retirer est juste dans les deux issues possibles — si l'owner
fusionne les positions, le lien disparaît avec l'une d'elles ; s'il les garde comme deux positions
assumées, aucune flèche n'a de sens entre deux nœuds de même titre. **Grain nommé : confluence**
(§6.4 A).

**Quatre liens forment deux paires réciproques sous un verbe dirigé** (18, 20 ; 33, 34) : l'épreuve
de `exploite` ne peut pas être vraie dans les deux sens, et aucune des définitions de la paire 33 / 34
ne dit que l'une repose sur l'autre (rencontre 2, §4). Le n° 30 n'entre pas dans ce compte : c'est le
retour `exploite` d'un `permet` (27) qui, lui, tient ; il figure ci-dessous, parmi les treize.

**Treize liens joignent des frères dont l'épreuve du verbe échoue** (02, 03, 08, 10, 11, 13, 23,
24, 29, 30, 32, 35, 49) : tous sous `exploite`. Ce n'est pas la règle #1247 qui les condamne — elle ne vise que les verbes de ressemblance — mais
l'épreuve du verbe : la définition de la source ne dit pas qu'elle repose sur la cible, n'en ouvre
pas la possibilité, ou n'en occupe pas le pôle opposé. Et le verbe de remplacement n'existe pas :
`reflète` et `est apparenté à` sont interdits entre frères (§3).

**Un lien hors hiérarchie ne laisse aucun verbe s'énoncer avec sa raison** (54) : la définition de
la source et celle de la cible ne disent ni le même geste, ni le même défaut, ni un levier de l'un
sur l'autre. Les quatre causes partagent les 27 retraits sans reste : 9 + 4 + 13 + 1 = 27 (**dérivé**
de la liste du §6.1).

### 6.3 La couche entière porte le même poids, mesuré hors pilote

| verbe | liens | entre frères | part |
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

**Mesuré** sur `master` `6493571b`, requête `C-HIE` de la commande du §2 (mêmes chiffres que le
§6.2 du second pilote : la couche n'a pas bougé depuis `c3b5ab2a`). Par famille d'origine
(liens entre frères / liens sortants) : 1 : 28/64 ; 2 : 78/134 ; 3 : 29/55 ; 4 : 16/29 ;
5 : 17/30 ; 6 : 126/210 ; 7 : 20/46. **Symétriques** : 154 liens, dont 34 avec un retour stocké
au même verbe (`Inverts` 20, `Opposes` 12, `IsRelatedTo` 2) ; la grammaire (`S-R`) le voit :
20 + 12 + 20 + 2 = 54 liens réciproques au même verbe, dont 20 sous `exploite` (`S-R`).

Sur les 29 liens entre frères de la famille 3, **9 tiennent** (07, 16, 19, 21, 26, 27, 37, 38, 52),
3 changent de verbe (36, 40, 42) et 17 sont retirés. La mesure de couche dit le **poids**, pas le
verdict : les autres familles se liront lien par lien.

### 6.4 Ce que la lecture des définitions impose de constater (hors verdict)

**A. Même titre, deux positions — 13 groupes touchant la famille 3.** Le corpus porte 85 groupes
de même titre (`norm` : NFC, casse, espaces) sur 177 nœuds ; **13 groupes** contiennent au moins
un nœud de la famille 3, qui y compte **14 nœuds à titre partagé** (mesuré). Neuf groupes sont
joints par un lien **sortant** de la famille — les neuf liens 01, 05, 17, 22, 25, 31, 39, 43, 44 —,
deux reçoivent en outre un lien entrant d'une autre famille (`6.3.1.1.2.3.1` `est apparenté à`
→ `3.1.1.1.1.2` ; `6.3.2.1.3.2` `est apparenté à` → `3.2.1.3`, les retours des 05 et 25), aucun
n'est joint par une autre famille seulement, et quatre ne sont joints par **aucun** lien
(`Illusion de regroupement` 1.3.3.4.2 / 3.2.1.5.1 ; `Biais de confirmation` 3.1.1.2 / 6.1.3.1.2.3 ;
`Sophisme de l’accident` 3.1.2 / 3.1.2.1 ; `Pente glissante` 3.3.1.3.1 / 4.1.1.6). Un groupe
est **interne** à la famille 3 : `Sophisme de l’accident` (3.1.2 / 3.1.2.1), dont les définitions
ne sont pas identiques. Deux groupes comptent trois nœuds : `Sophisme du vrai Écossais` (1.1.3.3.2,
3.1.2.1.1, 5.1.2.2.3) et `Justification infinie` (3.2.3.2.2.1, 6.2.1.1.1.2, 7.2.2.1.2). Ce qui
touche le pilote est dans les verdicts (01, 05, 17, 22, 25, 31, 39, 43, 44 retirés) ; le reste —
les quatre groupes qu'aucun lien ne joint — est un constat pour l'owner, **non tranché** ici.

**B. Définition normalisée identique sous des titres différents — l'angle mort du témoin
précédent.** Le corpus porte **39 groupes** de définition normalisée identique, dont **7 à titres
différents (15 nœuds)** — mesuré sur le même blob. **Un** nœud de la famille 3 y figure :
`Confusion entre antériorité et causalité` (3.2.1.2) = `Appel à la temporalité comme cause`
(4.1.3.4) — « Vous supposez qu’un événement est la cause d’un autre uniquement parce qu’il l’a
précédé dans le temps. » —, **aucun lien entre eux**. Aucun groupe n'a deux nœuds ou plus de la
famille 3. Les deux liens de la couche qui joignent deux définitions identiques sous des titres
différents sont ceux de la famille 7 (07 et 19 du troisième pilote), pas de la famille 3.
**Constat, hors périmètre** : le témoin `N-V` de la grammaire ne compare que les mêmes titres ;
une requête de définition identique sous titres différents manque, comme le troisième pilote le
notait déjà.

**C. Trois quasi-doublons entre frères.** `Biais de confirmation` (3.1.1.2) — « Vous vous concentrez
uniquement sur les éléments qui renforcent votre argumentation, en écartant tout ce qui pourrait
la contester. » — dit presque mot pour mot `Biais de sélection` (3.1.1.3) — « Vous sélectionnez ou
mettez en avant des données spécifiques pour appuyer votre argumentation, tout en négligeant
d’autres données pertinentes. » (lien 08, retiré). De même, `Défilé des horreurs` (3.3.1.3.2) —
« Vous présentez des conséquences dramatiques et peu probables comme inévitables afin de
dissuader d’une action. » — et `Pente glissante` (3.3.1.3.1) — « Vous rejetez une proposition en
prédisant une série peu probable d’événements négatifs. » (lien 49, retiré). Le troisième couple
est la paire réciproque 18 / 20 : `Sophisme de l’accident contraire` (3.1.2.2) — « Vous
transformez une exception en règle générale. » — et `Généralisation excessive` (3.1.2.3) — « Vous
accordez trop d’importance à des cas particuliers et les traitez comme s’ils constituaient une
norme universelle. » ; ses deux liens tombent par l'épreuve d'`exploite` (§6.2), et le quasi-doublon
est relevé ici. **Relevé, non tranché** : deux positions pour un même mécanisme relèvent d'un grain
« confluence » à nommer par l'owner.

**D. `+liens transverses`, une annotation qui recoupe parfois la couche.** 5 cellules non vides
sur 102 dans la famille ; 8 jetons d'allure `path`, **0 périmé** (55 jetons et 8 périmés dans le
corpus) : `3.1.1.1.1` → `4.3.1` ; `3.2.3.1` → `5.1.1.2` ; `3.2.3.1.1` → `5.3.2.1.2.1` ;
`3.3.1.3.1` → `5.3.2.1.2 4.1.1.6` ; `3.3.1.3.4` → `1.1.2.3.1 / 1.1.2 / 1.3.3`. Annotation et
couche se recoupent une fois : `3.2.3.1.1` → `5.3.2.1.2.1` est la cible du lien 39 ; et
`3.3.1.3.1` → `4.1.1.6` nomme l'autre `Pente glissante` du groupe de même titre (§6.4 A), que la
couche ne relie pas. Hors famille, quatre cellules nomment des cibles de la famille 3 :
`4.3.1` → `3.1.1.1.1.2` ; `6.3.1.2.2.2.1` → `3.1.1.1.1.2` ; `4.1.2.6` → `3.2.2.3` (cible du lien
entrant de même titre, famille 4) ; `6.3.2.1.3.2` → `3.2.1.3` (retour du lien 25). Colonne sans
portée : `type lien transverse`, 0 sur 102.

**E. La couche n'a pas bougé entre les deux bases.** De `c3b5ab2a` (blob
`e632a90580f33d193da57f350b88a8456683c142`) à `6493571b`, 10 lignes changées, colonnes
`example_ru`, `text_fr`, `text_ru` ; aucune colonne `crossLink_*` ; la couche est identique
**lien pour lien** (568). **Mesuré.**

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Dérivé** de la table du §5, aucun jeton déplacé ici. Si les 55 verdicts sont appliqués lors de la
PR CSV unique prévue par l'ordre : **27 liens disparaissent** ; **8 liens changent de colonne**
(14, 28, 45, 55 : de `crossLink_Leverages` vers `crossLink_IsRelatedTo` ; 36, 40, 42 : de
`crossLink_Opposes` vers `crossLink_Inverts` ; 04 : de `crossLink_IsRelatedTo` vers
`crossLink_Mirrors`, et sa cible passe de `1.1` à `1.1.2.1`) ; **30 lignes** du CSV sont touchées
(source d'au moins un verdict non `garder`). La famille 3 passe de **55 à 28 liens sortants** :
2 `exploite` (48, 51), 3 `permet` (26, 27, 52), 9 `inverse` (07, 16, 19, 21, 36, 37, 38, 40, 42),
13 `est apparenté à` (06, 09, 12, 14, 15, 28, 41, 45, 46, 47, 50, 53, 55), 1 `reflète` (04) ; 12 de
ces 28 joignent deux frères. La couche passe de **568 à 541** liens : `PredatesOn` 31 → 26,
`Denounces` 9 → 8, `Leverages` 314 → 290, `Allows` 60 → 59, `Opposes` 25 → 22, `Inverts` 41 → 44,
`Mirrors` 1 → 2, `IsRelatedTo` 87 → 90. Aucune cible des changements de verbe ne déclare de lien
vers la famille 3 ni de retour vers sa source, sinon la paire 40 / 42 dont le retour stocké passe
lui aussi à `inverse` (mesuré).

Ce que la PR d'application demandera aussi, hors de ce dossier : la régénération des cartes
mentales et de l'OWL, et la relecture des tests de couche (`CrossLinkArrowCountTests`,
`CrossLinkSiblingRedundancyTests`, `VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`).

---

## 8. Ce que le pilote n'établit pas

- il ne juge **aucun** des 36 liens entrants (dont 7 depuis une autre famille), ni les liens entre
  frères hors famille qui partagent un nœud avec la famille 3 (aucun contrôle de réciprocité
  inter-familles) ;
- les verdicts 04, 07, 21, 26, 27, 36, 40, 42, 48, 51 et 52 sont des **lectures** : la grille n'y
  dit pas le dessein, ou l'axe est nommé par la lecture (rencontres 1, 3 et 4, §4). Un avis
  contraire les retourne sans toucher le reste ; la contre-lecture du 26/12 en a réservé trois
  (40, 42, 48) — réserve et réponse au §4 ;
- les comptes propres à la famille 3 et les groupes du §6.4 viennent d'un instrument de lecture
  du blob **non versionné** : rejouables par la commande du §2 pour la couche entière, pas pour
  le détail par famille ;
- il ne tranche pas les **confluences** qu'il nomme (§6.2, §6.4 B et C) : fusionner ou distinguer
  des positions est une décision de taxonomie ;
- il ne dit rien des **colonnes voisines** au-delà de ce qu'il en mesure : `+liens transverses`
  est une annotation libre, non relue ici comme une source de liens ;
- il ne vérifie pas que ses verdicts restent valables après l'application des deuxième et
  troisième pilotes, qui ne le sont pas encore ; le premier seul est appliqué, depuis `16ac3d12`
  (#2546, 2026-12-14), et la couche des liens n'a pas bougé depuis — **mesuré** le 2026-12-27 :
  568 liens de part et d'autre, aucune entrée des huit colonnes `crossLink_*` d'un seul côté,
  entre ce commit et `master` `0de2e4dd` ; les 55 liens du §5 y sont tous stockés sous leur verbe
  d'origine (55 sur 55).

---

*po-2024 — proposition, lecture seule ; aucune cellule modifiée.*
