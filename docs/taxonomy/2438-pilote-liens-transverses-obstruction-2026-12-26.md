# #2438 — pilote de requalification des liens transverses : la famille « Obstruction »

**Issue :** [#2438](https://github.com/ArgumentumGames/Argumentum/issues/2438) · **Lane :** po-2024 · **Date :** 2026-12-26
**Base mesurée :** `master` `6493571b` · **Statut :** proposition en lecture seule — **aucune cellule du CSV n'est modifiée par ce dossier**.

Ce dossier est le **troisième pilote** de #2438, demandé à la lane par l'ordre du pool
([#458](https://github.com/ArgumentumGames/Argumentum/issues/458), point 10 de l'ordre po-2024) :
« #2438, famille suivante : pilote en document seul, même méthode. L'application au CSV se fera en
une seule PR pour toutes les familles relues. » Il **n'ouvre aucune PR CSV**. Il applique la grille
**sans la réécrire** : le sens des huit verbes est celui du premier pilote
([`2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md`](2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md), §3),
validé le 06/12, précisé par son arbitrage
([`2438-arbitrage-liens-abus-de-langage-2026-12-06.md`](2438-arbitrage-liens-abus-de-langage-2026-12-06.md), §1)
et par la contre-lecture du second pilote
([`2438-pilote-liens-transverses-erreur-de-raisonnement-2026-12-19.md`](2438-pilote-liens-transverses-erreur-de-raisonnement-2026-12-19.md), §9).

La famille lue est **« Obstruction »** (racine `7`) : 126 nœuds, 24 cartes, **46 liens sortants**.
Elle est choisie comme le second pilote l'a été : la plus petite famille non relue qui porte encore
des liens — les cinq restantes en portent 46, 55, 64, 134 et 210 (**mesuré** sur `6493571b`, par
famille d'origine : 7, 3, 1, 2, 6). Les **48 liens entrants** (dont 28 depuis une autre famille)
restent hors périmètre : ils seront relus avec la famille qui les porte.

---

## 1. Ce que ce pilote fait, et ce qu'il ne fait pas

**Il fait :**

1. il rend **46 verdicts**, un par lien sortant, selon la grille validée le 06/12 (§5) ;
2. il nomme **quatre rencontres** : des cas où la grille validée ne tranche pas d'elle-même, ou
   où deux précédents validés divergent (§4) ;
3. il mesure ce que la couche porte **au-delà du pilote** quand le pilote révèle un défaut de
   couche (§6.3, §6.4) ;
4. il relève, **sans les trancher**, ce que la lecture des définitions impose de constater : des
   définitions identiques sous des titres différents que le témoin des mêmes titres ne voit pas,
   deux quasi-doublons entre un nœud et le neveu d'un autre (§6.4).

**Il ne fait pas :**

- il ne change **aucune** cellule des CSV (ni Fallacies, ni Virtues) ;
- il ne régénère ni carte mentale, ni OWL, ni copie de production ;
- il ne redéfinit **pas** les huit verbes (§3 est un renvoi) ;
- il ne tranche pas les **doublons** de nœuds qu'il constate : fusionner deux positions est un
  changement de taxonomie, qui appartient à l'owner (§6.4) ;
- il ne juge pas les liens **entrants** (48) ni les quatre autres familles non pilotées
  (463 liens sortants, **dérivé** : 568 − 30 − 29 − 46).

---

## 2. Le corpus mesuré

Un lien est une entrée d'une cellule `crossLink_*` ; une cellule peut en porter plusieurs,
séparés par `;`. La cible est le **`path`** taxonomique (par exemple `7.2.2.2`), jamais le
`PK` — les 46 cibles du pilote se résolvent toutes en `path`, aucune n'est non résolue (sur la
couche entière : 0 jeton non résolu sur 568), et aucun jeton n'est en outre le `PK` d'un
**autre** nœud que sa cible (contrôle d'ambiguïté : 0 cas). **Mesuré.**

Le fichier lu est le blob `4f68bb6e30feee4c9211075cb1531cf2a24f0e05`, d'empreinte SHA-256
`7b8a5e4dd42e9834ec379626ebb3eb492da7f87b80d876fb2de21ade8ca8a84b` : 4 191 527 octets,
1 408 lignes, 1 408 nœuds, 175 cartes, 568 liens. **Mesuré** (commande de rejeu en fin de section).

| verbe (colonne) | libellé affiché sur la carte | liens dans la famille |
|---|---|---:|
| `crossLink_Leverages` | exploite | 35 |
| `crossLink_IsRelatedTo` | est apparenté à | 8 |
| `crossLink_PredatesOn` | précède | 1 |
| `crossLink_Allows` | permet | 1 |
| `crossLink_Inverts` | inverse | 1 |
| `crossLink_Opposes` | s'oppose à | 0 |
| `crossLink_Mirrors` | reflète | 0 |
| `crossLink_Denounces` | dénonce | 0 |
| **total** | | **46** |

Les libellés sont ceux des cartes servies ; le test visuel les épingle mot pour mot
([`MindmapWrapperCapabilitiesTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.VisualTests/MindmapWrapperCapabilitiesTests.cs),
l. 1856, dictionnaire `fr`).

**Place des extrémités, mesuré :** 20 liens joignent deux **frères** (`exploite` 18, `permet` 1,
`inverse` 1) et 26 sont **hors hiérarchie** l'un de l'autre (`exploite` 17, `est apparenté à` 8,
`précède` 1) ; aucun ne joint un ancêtre à son descendant, ni un nœud à lui-même ; aucun ne joint
deux frères sous un verbe de ressemblance — c'est le test
([`CrossLinkSiblingRedundancyTests.cs`](../../Generation/Converters/Argumentum.AssetConverter.Tests/MindmapGeneration/CrossLinkSiblingRedundancyTests.cs),
l. 48 et 56). **Symétrie, mesuré :** 37 liens sous un verbe dirigé, 9 sous un verbe symétrique ;
aucun lien symétrique de la famille n'a son retour stocké au même verbe ; trois paires portent un
retour sous un **autre** verbe : `Méthode hypercritique` ↔ `Solution parfaite` et ↔ `Objection
triviale` (deux fois `exploite`), `Réponse de courtier` ↔ `Crédentialisme` (`inverse` / `permet`).

**Deux colonnes voisines, mesuré.** `type lien transverse` est vide sur les 126 nœuds de la
famille (3 valeurs dans le corpus, toutes « Opposé »). `+liens transverses` est une annotation
libre, pas une couche de liens : 11 cellules non vides sur 126 (52 sur 1 408 dans le corpus) ;
elles portent 10 jetons d'allure `path`, dont **1 périmé** (`7.1.3.4` → `2.1.1.3.2`), et trois
cellules sans aucun jeton (`7.2.1.2.2`, `7.2.3`, `7.3.2.3` : de la prose ou un intitulé). Voir §6.4 D.

**Rejeu** (lecture seule, depuis la racine d'un checkout) :

```
python tools/2539-crosslink-grammar-witnesses.py --base 6493571b \
    --query C-LIENS --query C-FAM --query C-HIE --query O-BILAN \
    --query S-R --query P-MIX --query N-V --format markdown
```

Les comptes de la couche entière (§6.3), le bilan des obstructions et les listes de mêmes titres
sont rendus par cette commande. Les comptes **propres à la famille 7** (46, 20 / 26, 126, 24) et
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
| exploite | « Le procédé de la source utilise la cible comme levier : il ne fonctionne pas sans elle, alors que la cible peut exister sans lui. L'épreuve : retirer la cible et demander si la source perd son mécanisme. » |
| permet | « la réciproque doit être fausse » |
| inverse | « nommer l'axe, puis montrer que chaque terme en occupe le pôle opposé » |
| reflète | « même schéma inférentiel sous une autre surface » ; « L'épreuve : écrire le schéma commun et montrer la substitution. » |
| est apparenté à | « Résidu honnête » ; « L'épreuve : lequel des sept autres verbes peut être énoncé avec sa raison ? Si un seul le peut, c'est lui qu'il faut écrire. » |

Deux règles de la grille sont utilisées sans être rappelées à chaque ligne : `reflète` et
`est apparenté à` sont **interdits entre frères** (règle #1247, tenue par le test) ; `reflète`
exige une substitution qui **conserve la forme de l'erreur** — « le particulier n'est pas
substituable au générique » (arbitrage du 06/12, §1.2).

---

## 4. Rencontres — quatre points à valider par la contre-lecture

**1. Deux paires réciproques sous un verbe dirigé (n° 22 / 24 et 23 / 25).** `Méthode
hypercritique` (7.2.2.1) porte un `exploite` vers `Solution parfaite` (7.2.2.2) et vers
`Objection triviale` (7.2.2.3), et chacune lui rend le verbe. L'épreuve de `exploite` veut que
« la cible peut exister sans lui » : elle ne peut pas être vraie dans les deux sens. Les quatre
liens sont retirés : ni l'une ni l'autre définition ne dit qu'elle repose sur l'autre. C'est
l'obstruction `O-ALT` du témoin (10 paires dans la couche, dont ces deux). Une même paire porte
aussi `inverse` d'un sens et `permet` de l'autre (n° 41 / 42, obstruction `O-MIX`) : le `inverse`
n'est pas établi, le `permet` tient (n° 42).

**2. Un `permet` entre frères tient (n° 42).** Le second pilote n'en a tenu aucun (0 sur 2). Ici
l'épreuve passe dans le texte : la cible exige « que la personne n'a pas les qualifications
nécessaires », et le crédit excessif accordé aux titres ouvre cette possibilité ; la réciproque
est fausse. C'est une lecture, pas une règle nouvelle : à valider sur le texte.

**3. Une source qui est un cas de sa cible — deux précédents validés divergent (n° 31, 37).** Le
second pilote a gardé, entre frères, un `exploite` dont « le geste de la source est le geste même
de la cible » (son n° 05 : expliquer un événement fortuit par une cause significative, c'est
déduire une cause de son effet). Le premier pilote en a retiré un autre (son n° 30 : « un cas du
glissement lexical de la cible, pas ce sur quoi il s'appuie »), arbitré sans changement le 06/12.
Le n° 37 a la forme du second : « laissez entendre que votre adversaire est motivé par… », c'est
« suggérant que son auteur pourrait avoir des motifs cachés » ; il est **garder**. Si la
contre-lecture retient la lecture du premier pilote, le verdict devient **retirer** — aucun verbe
de ressemblance n'est permis entre frères, il n'y a pas de troisième issue. Le n° 31 a la même
forme, **hors hiérarchie** : là, la grille offre le résidu, et la règle du 06/12 (particulier /
générique, non substituable) tranche pour `est apparenté à`. Un même motif reçoit donc deux
verbes selon la place des nœuds : c'est un effet de la grille, à valider comme tel.

**4. `reflète` entre une règle d'argument et un biais cognitif (n° 44).** La cible, `Effet de
mode` (6.3.2.3.1.6), est de la famille des biais, pas de celle des sophismes ; le lien stocké est
un `précède`, qu'aucune date ni attribution n'établit. Le schéma commun s'écrit : *X a la faveur
d'un ensemble de référence → j'y adhère sans autre raison*. La substitution porte sur l'ensemble
de référence (« le groupe auquel vous appartenez » ↔ « largement acceptés ») et conserve la forme
(« sans examen » ↔ « simplement parce qu'ils sont populaires »). La contre-épreuve de sœur du
second pilote (§9.2) passe : aucune des sept sœurs de la cible sous `Suggestibilité` (6.3.2.3.1)
ne satisfait la définition de la source. À rapprocher de la couche : sur les 31 `précède`
stockés, 18 joignent deux nœuds de même titre (mesuré, requête `N-V`) — le verbe y tient souvent
lieu de « même chose, ailleurs ».

---

## 5. Les 46 verdicts

Les fragments entre « » sont cités tels quels de `desc_fr`. Les numéros sont ceux de la lecture
de la couche, par `path` croissant de la source.

| # | source (`path`) | verbe | cible (`path`) | verdict | raison |
|---|---|---|---|---|---|
| 01 | Relativisme abusif (7.1.1) | `Leverages` | Réification (5.3.2.3.2.1) | **retirer** | « Vous affirmez que la vérité est subjective et propre à chaque individu » ne repose pas sur « faites comme si une idée ou un terme abstrait existait physiquement » : ni levier, ni schéma commun. |
| 02 | Truthiness (7.1.1.1.1) | `IsRelatedTo` | Certitude supposée (1.1.2.2.1) | **retirer** | la source tire la vérité de son sentiment (« parce que vous la ressentez ainsi »), la cible suppose l'assentiment universel (« tout le monde adhère à vos croyances ») : deux défauts distincts. |
| 03 | Droit à mon opinion (7.1.1.1.2) | `Leverages` | Certitude supposée (1.1.2.2.1) | **retirer** | « votre avis vaut autant qu'un fait établi » ne repose pas sur l'adhésion universelle présumée : l'épreuve de `exploite` échoue. |
| 04 | Plus faux que faux (7.1.1.2) | `IsRelatedTo` | Fausse équivalence (4.3.1.2) | **garder** | même défaut, tenir deux choses pour équivalentes — « des erreurs de gravité différente » d'un côté, « deux arguments ou deux situations qui ne sont pas comparables » de l'autre ; le particulier n'est pas substituable au générique : `reflète` échoue, la parenté est le résidu exact. |
| 05 | Réfutation lapidaire (7.1.2.2.1) | `IsRelatedTo` | Réfutation lapidaire (1.1.1.1.6.1) | **retirer** | même titre et définition identique mot pour mot — « Vous rejetez arbitrairement une proposition sans fournir d'explication ou de preuve » ; le lien unit deux positions d'un même sophisme. Grain nommé : confluence (§6.4 A). |
| 06 | Fondement invalidé (7.1.2.5) | `Leverages` | Fondement erroné (7.1.2.4) | **retirer** | frères ; « expliquer un phénomène qui, en réalité, ne se produit pas » ne repose pas sur « des présupposés faux ou non démontrés » : l'épreuve de `exploite` échoue et les verbes de ressemblance sont interdits entre frères. |
| 07 | Défaut de clarification (7.1.3.1) | `Leverages` | Défaut d'élucidation (5.1.1.1) | **retirer** | titres différents, définition identique mot pour mot — « Vous employez des définitions trop complexes qui obscurcissent plutôt qu'elles n'éclairent vos propos » ; un sophisme n'exploite pas sa copie. Grain nommé : confluence (§6.4 B). |
| 08 | Lavage de cerveau (7.1.3.3.1) | `Leverages` | Lavage de cerveau (2.3.2.3.2.2.4) | **retirer** | même titre, définition à une tournure près (« répétition intensive » et « manipulation psychologique ») ; un sophisme n'exploite pas sa paraphrase. Grain nommé : confluence (§6.4 A). |
| 09 | Langage idiosyncratique (7.1.3.4) | `Leverages` | Défaut de clarification (7.1.3.1) | **retirer** | frères ; « un sens particulier et inattendu » ne repose pas sur « des définitions trop complexes » : deux défauts distincts du langage. |
| 10 | Langage idiosyncratique (7.1.3.4) | `IsRelatedTo` | Langage idiosyncrasique (5.1.2.3.2) | **retirer** | titres synonymes, définitions à l'ordre des mots près — « Vous attribuez à des termes un sens particulier et inattendu afin d'appuyer votre point de vue » ; une paraphrase n'est pas une parenté. Grain nommé : confluence (§6.4 B). |
| 11 | Clamer la victoire malgré la défaite (7.1.3.6) | `Leverages` | Négation de la contre-preuve (7.1.3.5) | **retirer** | frères ; « prétendez avoir remporté un débat » ne repose pas sur le rejet « entièrement sans justification » d'une preuve contraire. |
| 12 | Grand mensonge (7.1.3.7) | `Leverages` | Ingénierie sociale (politique) (2.3.1.6) | **retirer** | « un mensonge tellement énorme que les gens hésitent à le croire faux » ne repose pas sur « des stratégies et des techniques diverses » : la cible nomme un genre sans mécanisme propre, la source un procédé précis. |
| 13 | Interrompre et détourner le débat (7.2.1.1.1.2) | `Leverages` | Digression (7.2.1.1.1.1) | **retirer** | frères ; « empêchez votre adversaire de conclure … puis vous modifiez le cours du débat » : même effet (détourner l'attention), moyen distinct de « déviez du sujet principal pour introduire un thème secondaire ». |
| 14 | Changement de terrain (7.2.1.1.1.3) | `Leverages` | Digression (7.2.1.1.1.1) | **retirer** | frères ; « modifiez constamment les bases de votre argumentation » : c'est l'argumentation du locuteur qui bouge, aucun thème secondaire n'est introduit. |
| 15 | Question absurde (7.2.1.1.1.4) | `Leverages` | Digression (7.2.1.1.1.1) | **retirer** | frères ; « posez une question dénuée de pertinence pour créer la confusion » : une question posée à l'adversaire n'est pas « un thème secondaire » introduit dans le discours. Lecture fragile : l'effet (« détourner l'attention ») est celui de la cible. |
| 16 | Piège de gratitude (7.2.1.1.2.1.2) | `IsRelatedTo` | Piège de gratitude (2.3.2.2.1.2.7) | **retirer** | même titre, définition à trois mots près ; homonyme presque mot pour mot. Grain nommé : confluence (§6.4 A). |
| 17 | Sophisme de la double faute (7.2.1.1.2.2) | `IsRelatedTo` | Sophisme de la double faute (4.1.2.5) | **retirer** | même titre et définition identique mot pour mot — « Vous croyez à tort que deux erreurs combinées peuvent produire un résultat juste » ; copie. Grain nommé : confluence (§6.4 A). |
| 18 | Raison de la majorité (7.2.1.1.2.3) | `Leverages` | Conditionnement social (2.3.2.4) | **changer → est apparenté à** | hors hiérarchie ; « justifiez une position par le fait qu'elle est partagée par le plus grand nombre » ne repose pas sur « influencez un groupe en vous appuyant sur ses normes » : la source justifie, la cible influence ; même défaut — ce qui est social tient lieu de raison (« plutôt que sur des raisons ») —, `reflète` échoue, `est apparenté à` est le résidu. |
| 19 | Raison de la majorité (7.2.1.1.2.3) | `IsRelatedTo` | Appel à la majorité (1.2.2.2) | **retirer** | titres différents, définition identique mot pour mot — « Vous justifiez une position par le fait qu'elle est partagée par le plus grand nombre » ; copie. Grain nommé : confluence (§6.4 B). |
| 20 | Esquive de la question (7.2.1.2) | `Leverages` | Fausse piste (7.2.1.1) | **retirer** | frères ; « évitez de répondre à la question posée » ne dit pas que le débat est détourné « de son sujet initial » : l'esquive n'a pas besoin de la fausse piste. |
| 21 | Restriction mentale (7.2.1.2.1.1) | `Leverages` | Équivoque (5.3.2) | **retirer** | « ne dites pas explicitement ce que vous pensez vraiment » ne repose pas sur « les différents sens d'un même mot » : ni levier, ni schéma commun. |
| 22 | Méthode hypercritique (7.2.2.1) | `Leverages` | Solution parfaite (7.2.2.2) | **retirer** | frères ; retour stocké au même verbe (n° 24) : l'épreuve de `exploite` ne peut pas tenir dans les deux sens, et ni l'une ni l'autre définition ne dit qu'elle repose sur l'autre. Rencontre 1 (§4). |
| 23 | Méthode hypercritique (7.2.2.1) | `Leverages` | Objection triviale (7.2.2.3) | **retirer** | frères ; retour stocké au même verbe (n° 25), même raison que le 22. Rencontre 1 (§4). |
| 24 | Solution parfaite (7.2.2.2) | `Leverages` | Méthode hypercritique (7.2.2.1) | **retirer** | réciproque du 22. |
| 25 | Objection triviale (7.2.2.3) | `Leverages` | Méthode hypercritique (7.2.2.1) | **retirer** | réciproque du 23. |
| 26 | Se contenter de poser des questions (7.2.3.1) | `Leverages` | Argument par l'insinuation (5.3.3.1.1) | **garder** | « posez des questions qui insinuent une accusation » : la définition de la source nomme le moyen, l'insinuation, qui est le geste même de la cible — « insinuant des choses sans les dire clairement » ; la cible est le levier, elle existe sans la question. |
| 27 | Utiliser des arguments absurdes (7.2.3.4.1) | `Leverages` | Appel au ridicule (2.2.2.1.1) | **retirer** | « proposez à votre adversaire une idée absurde », qui « le place dans une position inconfortable » : la source met l'adversaire en défaut, elle ne « tourne [pas] en dérision la proposition » de celui-ci. |
| 28 | Extension (7.3.1.2.1) | `Leverages` | Tirer de fausses conclusions (7.3.1.2.2) | **retirer** | frères ; « poussez l'argument de quelqu'un jusqu'à l'absurde » exagère la thèse, il ne « tire [pas] à tort une conclusion de la thèse » : deux moyens de bâtir l'homme de paille, aucun levier de l'un sur l'autre. |
| 29 | Invocation fallacieuse des sophismes (7.3.1.3) | `Leverages` | Homme de paille (7.3.1.2) | **retirer** | frères ; « attribuez à votre adversaire des procédés fallacieux qu'il n'a pas réellement employés » prête un procédé, il ne « caricature [pas] l'argument de l'autre ». |
| 30 | Argument du pathos (7.3.1.3.2) | `Leverages` | Appel au mépris (2.2.2.1) | **garder** | hors hiérarchie ; « présentez votre adversaire comme irrationnel et guidé par ses émotions » : le portrait ne discrédite que parce qu'il rend son objet « indigne d'attention » — le mépris est le levier de l'argument du pathos, qui l'emploie sans le dire ; la cible existe sans lui. **Lecture fonctionnelle** : le dessein n'est pas dans la définition de la source. |
| 31 | Culpabilité par association (7.3.2.1) | `Leverages` | Sophisme d'association (5.2.3) | **changer → est apparenté à** | hors hiérarchie ; « attribuez à une personne ou à une idée les qualités négatives d'une autre, simplement parce qu'elles ont un point commun » est le particulier du générique que dit la cible — « associez à tort des éléments entre eux en vous fondant sur des caractéristiques communes » — : la source ne repose pas sur la cible, elle en est un cas ; `reflète` échoue (particulier / générique), `est apparenté à` est le résidu exact. Rencontre 3 (§4) ; la descendante `5.2.3.1` **Amalgame** est une paraphrase de la source (§6.4 C). |
| 32 | Appel au drapeau rouge (7.3.2.1.2) | `Leverages` | Appel à l'identité (7.3.2.1.6) | **retirer** | frères ; « discréditez quelqu'un en l'accusant sans fondement d'être communiste » n'évalue pas « la validité d'une proposition selon la communauté » de son auteur : on discrédite une personne, on ne juge pas une proposition. |
| 33 | Appel au drapeau vert (7.3.2.1.5) | `Leverages` | Appel à l'identité (7.3.2.1.6) | **retirer** | frères ; « rejetez tout argument en faveur » d'une cause : la source ne dit pas sur quelle communauté elle juge l'auteur de l'argument. |
| 34 | Déshumanisation (7.3.2.1.7) | `Leverages` | Appel au dégoût (2.2.2.1.3) | **retirer** | « déniez les qualités humaines de certaines personnes ou groupes » dégrade des personnes ; la cible discrédite une proposition parce qu'elle « provoque un sentiment d'aversion » : ni levier, ni schéma commun. |
| 35 | Déshumanisation (7.3.2.1.7) | `Leverages` | Amalgame (5.2.3.1) | **retirer** | la source nie une qualité, elle n'associe pas sur une ressemblance : elle ne dit pas « en vous fondant sur un seul point commun ». |
| 36 | Diabolisation (7.3.2.1.7.1) | `Leverages` | Appel à la haine (2.2.2.2.2) | **retirer** | « discréditez une personne en l'associant à des images ou à des idées malveillantes » ne dit pas qu'elle « suscite un sentiment de haine à l'encontre de la thèse adverse ». |
| 37 | Erreur de la critique traîtresse (7.3.2.2.3) | `Leverages` | Appel au motif (7.3.2.2.1) | **garder** | frères, verbe dirigé ; « laissez entendre que votre adversaire est motivé par une faveur ou par une affiliation non divulguée », c'est faire ce que dit la cible : « remettez en question un argument en suggérant que son auteur pourrait avoir des motifs cachés » — une faveur ou une affiliation non divulguée sont des motifs cachés ; l'appel au motif est le levier de la critique traîtresse, il existe sans elle. Rencontre 3 (§4) : si la contre-lecture retient « un cas, pas ce sur quoi il s'appuie », le verdict est **retirer**. |
| 38 | Erreur de la critique traîtresse (7.3.2.2.3) | `Leverages` | Appel au biais (7.3.2.2.2) | **retirer** | frères ; un motif n'est pas un biais : la source dit que l'adversaire « est motivé par », elle ne dit pas que l'argument est présenté « comme biaisé ». |
| 39 | Compliment empoisonné (7.3.2.3.1) | `Leverages` | Compliment empoisonné (2.3.1.1.1.3) | **retirer** | même titre, définition à une tournure près ; homonyme presque mot pour mot. Grain nommé : confluence (§6.4 A). |
| 40 | Compliment empoisonné (7.3.2.3.1) | `Leverages` | Compliment empoisonné (5.3.3.1.1.1) | **retirer** | même titre et définition identique mot pour mot ; copie. Grain nommé : confluence (§6.4 A). |
| 41 | Réponse de courtier (7.3.2.3.3) | `Inverts` | Crédentialisme (7.3.2.3.5) | **retirer** | frères ; paire à deux verbes (`inverse` d'un sens, `permet` de l'autre) ; aucun axe où chaque terme occupe le pôle opposé : « ignorez une critique en prétendant que la personne n'a pas les qualifications nécessaires » et « accordez une confiance excessive aux documents officiels d'évaluation » reposent sur la même confiance dans les titres ; l'`inverse` n'est pas établi, et les verbes de ressemblance sont interdits entre frères. Le `permet` en retour (n° 42) tient. Rencontre 1 (§4). |
| 42 | Crédentialisme (7.3.2.3.5) | `Allows` | Réponse de courtier (7.3.2.3.3) | **garder** | frères, verbe dirigé ; le crédit excessif accordé « aux documents officiels d'évaluation d'un individu » ouvre la possibilité de tenir la personne pour « sans les qualifications nécessaires » à formuler une critique ; réciproque fausse : ignorer une critique ne rend pas crédule envers les diplômes. Rencontre 2 (§4). |
| 43 | Sophisme d'opposition (7.3.2.4) | `Leverages` | Appel au parti pris (7.3.2.2) | **retirer** | frères ; « rejetez un argument simplement parce qu'il vient de quelqu'un qui n'est pas d'accord avec vous » : la source ne « met [pas] en avant d'éléments liés au passé ou aux convictions » — elle rejette sans discréditer. Lecture fragile : le désaccord est bien un élément lié aux convictions. |
| 44 | Appel à la bande (7.3.2.4.3) | `PredatesOn` | Effet de mode (6.3.2.3.1.6) | **changer → reflète** | `précède` échoue : aucune date ni attribution n'établit l'ordre. Schéma commun *X a la faveur d'un ensemble de référence → j'y adhère sans autre raison* ; substitution : « les causes populaires dans le groupe auquel vous appartenez » ↔ « populaires ou largement acceptés », « sans examen » ↔ « simplement parce qu'ils sont » ; ni l'un ni l'autre n'est le cas particulier de l'autre (une cause populaire dans un groupe peut être minoritaire hors de lui) ; contre-épreuve de sœur : aucune des sept sœurs de la cible sous `Suggestibilité` (6.3.2.3.1) ne satisfait la définition de la source. Rencontre 4 (§4). |
| 45 | Appel à la bande (7.3.2.4.3) | `Leverages` | Conditionnement social (2.3.2.4) | **changer → est apparenté à** | hors hiérarchie ; la source décrit une adhésion (« soutenez sans examen »), la cible une influence exercée sur un groupe (« influencez un groupe en vous appuyant sur ses normes, ses rôles ou ses attentes sociales ») : la source ne repose pas sur la cible ; même défaut — ce qui a la faveur du groupe tient lieu de raison (« plutôt que sur des raisons ») —, substitution qui ne conserve pas la forme. |
| 46 | Appel à la bande (7.3.2.4.3) | `IsRelatedTo` | Appel à la majorité (1.2.2.2) | **garder** | hors hiérarchie ; `reflète` échoue pour deux raisons : la source dit une adhésion sans examen, la cible une justification (« justifiez une position par le fait qu'elle est partagée ») ; et une descendante de la cible, `1.2.2.2.5` **Non-dit collectif** — « vous choisissez de vous conformer à une norme parce que vous croyez à tort que la majorité l'approuve » — satisfait la définition de la source au moins aussi bien et dit autre chose : la cible est un genre, pas un miroir. `est apparenté à` est le résidu exact. |

---

## 6. Ce que le pilote établit

### 6.1 Les verdicts, comptés

| verdict | liens | part (arrondie) | n° |
|---|---:|---:|---|
| garder | 6 | 13 % | 04, 26, 30, 37, 42, 46 |
| retirer | 36 | 78 % | 01, 02, 03, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 17, 19, 20, 21, 22, 23, 24, 25, 27, 28, 29, 32, 33, 34, 35, 36, 38, 39, 40, 41, 43 |
| changer le verbe | 4 | 9 % | 18, 31, 45 (→ `est apparenté à`) ; 44 (→ `reflète`) |
| **total** | **46** | **100 %** | |

**Dérivé** de la table du §5. Par verbe d'origine : `Leverages` 35 (3 garder, 29 retirer,
3 changer) ; `IsRelatedTo` 8 (2 garder, 6 retirer) ; `PredatesOn` 1 (1 changer) ; `Allows` 1
(1 garder) ; `Inverts` 1 (1 retirer). Par place : entre **frères**, 20 liens — 2 gardés (37, 42),
18 retirés ; **hors hiérarchie**, 26 liens — 4 gardés (04, 26, 30, 46), 4 changés (18, 31, 44,
45), 18 retirés.

Trois écarts avec les deux premiers pilotes : **`exploite` tient moins d'une fois sur dix**
(3 sur 35 ; le premier pilote en tenait 14 sur 27, le second 4 sur 12) ; **aucun `précède` ne
tient** (1 sur 1, changé) ; **un `permet` entre frères tient** (1 sur 1 ; le second pilote n'en
tenait aucun, 0 sur 2).

### 6.2 Les 36 retraits se répartissent en quatre causes

**Neuf liens joignent deux positions d'un même sophisme** (05, 07, 08, 10, 16, 17, 19, 39, 40) :
cinq copies (définition identique mot pour mot : trois de même titre — 05, 17, 40 — et deux sous
un autre titre — 07, 19), trois homonymes presque mot pour mot (08, 16, 39) et une paraphrase sous
un titre synonyme (10). Le lien ne dit pas une relation entre deux
sophismes : il relie deux positions d'un même sophisme. Retirer est juste dans les deux issues
possibles — si l'owner fusionne les positions, le lien disparaît avec l'une d'elles ; s'il les
garde comme deux positions assumées, aucune flèche n'a de sens entre deux nœuds qui disent la
même chose. **Grain nommé : confluence** (§6.4 A et B).

**Quatre liens forment deux paires réciproques sous un verbe dirigé** (22, 23, 24, 25) : retirés
parce que l'épreuve de `exploite` ne peut pas être vraie dans les deux sens (rencontre 1).

**Quatorze liens joignent des frères dont l'épreuve du verbe échoue** (06, 09, 11, 13, 14, 15,
20, 28, 29, 32, 33, 38, 41, 43) : treize sous un verbe dirigé (`exploite` 06, 09, 11, 13, 14, 15,
20, 28, 29, 32, 33, 38, 43) et un sous `inverse` (41). Ce n'est pas la règle #1247 qui les
condamne — elle ne vise que les verbes de ressemblance — mais l'épreuve du verbe : la définition
de la source ne dit pas qu'elle repose sur la cible, n'en ouvre pas la possibilité, ou n'en occupe
pas le pôle opposé. Et le verbe de remplacement n'existe pas : `reflète` et `est apparenté à`
sont interdits entre frères (§3).

**Neuf liens hors hiérarchie ne laissent aucun verbe s'énoncer avec sa raison** (01, 02, 03, 12,
21, 27, 34, 35, 36) : définition de la source et définition de la cible ne disent ni le même
geste, ni le même défaut, ni un levier de l'un sur l'autre.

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

Sur les 20 liens entre frères de la famille 7, **2 tiennent** (37, 42) et 18 ne passent pas
l'épreuve de leur verbe (4 retraits de paires réciproques, 14 épreuves en échec). La mesure de
couche dit le **poids**, pas le verdict : les autres familles se liront lien par lien.

### 6.4 Ce que la lecture des définitions impose de constater (hors verdict)

**A. Même titre, deux positions — 21 groupes touchant la famille 7.** Le corpus porte 85 groupes
de même titre (`norm` : NFC, casse, espaces) sur 177 nœuds ; **21 groupes** contiennent au moins
un nœud de la famille 7, qui y compte **21 nœuds à titre partagé** (mesuré). Cinq groupes sont
joints par un lien **sortant** de la famille — les six liens 05, 08, 16, 17, 39, 40 —, six par un
lien d'une **autre** famille seulement (`Homme de paille`, `Digression`, `Gish gallop`,
`Justification infinie`, `Stratégie du chat mort`, `Changement de terrain`), dix par **aucun**
lien (`Politiquement correct` 1.2.3.3.2 / 7.2.1.3.2.2 ; `Tu quoque` 4.1.2.5.1 / 7.3.1.1 ;
`Sophisme génétique` 4.3.1.1.1 / 7.3.2 ; `Équivalence morale` 4.3.1.2.1 / 7.2.1.1.2 ;
`Restriction mentale` 6.1.1.1.3.3 / 7.2.1.2.1.1 ; `Solution parfaite` 6.2.1.1.1.1 / 7.2.2.2 ;
`Appel à l'identité` 6.2.3.3.3 / 7.3.2.1.6 ; `Projection psychologique` 6.3.1.2.3.2.1 / 7.2.3.3 ;
`Renvoyer la balle` 6.3.1.2.3.2.1.1 / 7.2.1.3.3.2 ; `Évasion` 6.3.2.2.2.4.4 / 7.2.1). Aucun
groupe n'est **interne** à la famille 7. Deux groupes comptent trois nœuds : `Compliment
empoisonné` (2.3.1.1.1.3, 5.3.3.1.1.1, 7.3.2.3.1) et `Piège de gratitude` (2.3.2.2.1.2.7,
6.3.1.2.1.1.2.3, 7.2.1.1.2.1.2). Ce qui touche le pilote est dans les verdicts (05, 08, 16, 17,
39, 40 retirés) ; le reste — les dix groupes qu'aucun lien ne joint — est un constat pour l'owner,
**non tranché** ici.

**B. Définition normalisée identique sous des titres différents — l'angle mort du témoin
précédent.** Le corpus porte **39 groupes** de définition normalisée identique, dont **7 à titres
différents (15 nœuds)** — mesuré sur le même blob. Cinq nœuds de la famille 7 y figurent :
`7.1.3.1` Défaut de clarification = `5.1.1.1` Défaut d'élucidation (lien 07) ; `7.2.1.1.2.3`
Raison de la majorité = `1.2.2.2` Appel à la majorité (lien 19) ; `7.2.1.3.1.2` Renvoyer la
question à son interlocuteur = `7.2.1.3.3.1` Feindre l'incompétence (**les deux dans la famille,
aucun lien entre eux**) ; `7.2.2.2` Solution parfaite = `5.1.2.2.5` Sophisme de la solution
parfaite = `6.2.1.1.1.1` Solution parfaite (triplet, aucun lien dans la couche ; l'annotation
`+liens transverses` de `6.2.1.1.1.1` nomme les trois). Les deux liens de la couche qui joignent
deux définitions identiques sous des titres différents (07 et 19) sont **tous deux** sortants de
la famille 7. Les trois autres groupes à titres différents sont hors famille (`Jargon
scientifique` / `Jargon juridique` ; `Lance à incendie du mensonge` / `Lance à incendie de
mensonges` ; `Confusion entre antériorité et causalité` / `Appel à la temporalité comme cause`).
**Constat, hors périmètre** : le témoin `N-V` de la grammaire ne compare que les mêmes titres ;
une requête de définition identique sous titres différents manque.

**C. Deux quasi-doublons entre un nœud et le neveu d'un autre.** `Erreur de la critique
traîtresse` (7.3.2.2.3) — « laissez entendre que votre adversaire est motivé par une faveur ou par
une affiliation non divulguée à un groupe extérieur » — dit presque mot pour mot ce que dit
`Tactique du complice` (7.3.2.2.1.1), enfant de `Appel au motif` : « Vous rejetez les arguments de
votre adversaire en le présentant comme étant à la solde d'une agence ou d'une organisation. »
Aucun lien entre eux. De même, `Culpabilité par association` (7.3.2.1) et `Amalgame` (5.2.3.1) —
« associez à tort une personne ou une chose à une catégorie négative en vous fondant sur un seul
point commun » — disent le même geste à la négation près. **Relevé, non tranché** : trois
positions possibles pour un mécanisme (source générique, cible générique, espèce) relèvent d'un
grain « confluence » à nommer par l'owner.

**D. `+liens transverses`, une annotation qui recoupe parfois la couche.** 11 cellules non vides
sur 126 dans la famille ; 10 jetons d'allure `path` dont 1 périmé (`7.1.3.4` → `2.1.1.3.2`) ; les
autres cellules : une liste de deux chemins (`7.2.2` → `4.1.1.2 2.1.1.1.1` ; `7.3.2` → `4.3.1.1
1.3.2.3.2`), des cibles uniques (`7.1.2.2` → `2.2.1.2.2` ; `7.2.1.1.1.3` → `1.1.1.1.3.1` ;
`7.2.1.1.2.3` → `1.2.2.2` ; `7.2.2.2` → `6.2.1.1.1` ; `7.3.2.2.1` → `1.3.2.3`), de la prose
(`7.2.1.2.2` : « un ignoratio elenchi … ad nauseam » ; `7.2.3` : « ad hominem ») ou un renvoi
interne (`7.3.2.3` : « lien même carte »). Annotation et couche se recoupent deux fois :
`7.2.1.1.2.3` → `1.2.2.2` (le lien 19) et, hors famille, `5.1.1.1` → `7.1.3.1` (le verso du
lien 07 : la couche porte `7.1.3.1` → `5.1.1.1`). Hors famille encore, `6.2.1.1.1.1` →
`7.2.2.2 5.1.2.2.5` et `5.1.2.2.5` → « il y a la solution parfaite ailleurs. » nomment le triplet
du §6.4 B, que la couche ne relie pas. Colonne sans portée : `type lien transverse`, 0 sur 126.

**E. La couche n'a pas bougé entre les deux bases.** De `c3b5ab2a` (blob
`e632a90580f33d193da57f350b88a8456683c142`) à `6493571b`, un seul commit touche le CSV —
`5bf9a6b1`, la relecture native russe des sophismes (12 cellules sur 10 nœuds) : 10 lignes
changées, colonnes `example_ru`, `text_fr`, `text_ru`, aucune colonne `crossLink_*` ; la couche
est identique **lien pour lien** (568). **Mesuré.**

---

## 7. Ce qui bouge si les verdicts sont appliqués

**Dérivé** de la table du §5, aucun jeton déplacé ici. Si les 46 verdicts sont appliqués lors de la
PR CSV unique prévue par l'ordre : **36 liens disparaissent** et **4 changent de colonne** (18,
31, 45 : de `crossLink_Leverages` vers `crossLink_IsRelatedTo` ; 44 : de `crossLink_PredatesOn`
vers `crossLink_Mirrors`) ; **34 lignes** du CSV sont touchées (source d'au moins un verdict non
`garder`). La famille 7 passe de **46 à 10 liens sortants** : 3 `exploite` (26, 30, 37), 1 `permet`
(42), 1 `reflète` (44), 5 `est apparenté à` (04, 18, 31, 45, 46). La couche passe de **568 à
532** liens : `PredatesOn` 31 → 30, `Leverages` 314 → 282, `Inverts` 41 → 40, `Mirrors` 1 → 2,
`IsRelatedTo` 87 → 84. Aucune cible des quatre changements de verbe ne déclare de lien vers la
famille 7 ni de retour vers sa source (mesuré).

Ce que la PR d'application demandera aussi, hors de ce dossier : la régénération des cartes
mentales et de l'OWL, et la relecture des tests de couche (`CrossLinkArrowCountTests`,
`CrossLinkSiblingRedundancyTests`, `VirtuesOwnNetworkTests`, `OwlE2EGenerationValidationTests`).

---

## 8. Ce que le pilote n'établit pas

- il ne juge **aucun** des 48 liens entrants, ni les liens entre frères hors famille qui
  partagent un nœud avec la famille 7 (aucun contrôle de réciprocité inter-familles) ;
- les verdicts 15, 30, 37, 43 et 44 sont des **lectures** : la définition de la source n'y dit pas
  le dessein, ou deux précédents validés divergent (rencontre 3, §4). Un avis contraire les
  retourne sans toucher le reste ;
- les comptes propres à la famille 7 et les groupes du §6.4 viennent d'un instrument de lecture
  du blob **non versionné** : rejouables par la commande du §2 pour la couche entière, pas pour
  le détail par famille ;
- il ne tranche pas les **confluences** qu'il nomme (§6.2, §6.4 B et C) : fusionner ou distinguer
  des positions est une décision de taxonomie ;
- il ne dit rien des **colonnes voisines** au-delà de ce qu'il en mesure : `+liens transverses`
  est une annotation libre, non relue ici comme une source de liens ;
- il ne vérifie pas que les verdicts restent valables après l'application des deux premiers
  pilotes : la couche appliquée au CSV n'est pas encore dans `master`.

---

*po-2024 — proposition, lecture seule ; aucune cellule modifiée.*
