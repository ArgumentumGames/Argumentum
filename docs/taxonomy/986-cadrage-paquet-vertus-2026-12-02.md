# #986 — Note de cadrage : le paquet Vertus décrit la personne qui argumente

**Rédigée le 2026-12-03** par po-2024, d'après la proposition de cadrage de c.7340933357 (02/12/2026), validée par l'owner le 02/12 en direct — validation **rapportée** par le coordinateur dans c.7341510607, non constatée par la lane. Elle remplace le [pré-brouillon à trois postures](986-c1-note-cadrage-pre-draft-3-postures.md). La date du nom de fichier est celle de la proposition qu'elle reprend ; la note elle-même est écrite le 03/12.

**Un écart déclaré avec la proposition** — détail au §11 : le prénom de l'owner, présent dans une cellule de sa table des négations, est remplacé par « l'owner » (règle du dépôt : pas de nom de personne privée dans un fichier suivi). C'est le seul changement de contenu apporté à la proposition. Un second écart, relevé par la contre-lecture de po-2023 sur la PR #2461, est **corrigé** : la phrase du §7 qui porte le mandat de crédit de la traduction reprend la proposition mot à mot.

**Base** : `master` `5f3c61d6` — les chiffres sont recomptés sur le CSV de cette révision, au moment de la rédaction ; la commande est au §12. **Aucune cellule du CSV ne change avant le tag `v2.0.0`** : la séquence est au §9.

## 1. Le principe

Le paquet Vertus décrit **la personne qui argumente**, non les propriétés d'un argument. Une carte y entre quand elle se dit d'une personne et qu'elle nomme un geste qu'on peut voir dans un échange. Les cartes qui décrivent une propriété d'un argument — une analogie correcte, une inférence valide — sont des standards de ce qu'est un bon argument : elles restent utiles, mais pas dans le même paquet. Elles deviennent des **Repères**, hors paquet, et rien n'est supprimé (§6).

Position par rapport aux trois postures du pré-brouillon :

- la **posture A** (tout en dispositions) réécrirait 63 titres et laisserait 24 cartes indécidables ;
- la **posture B** (tout en standards) abandonnerait les dispositions, c'est-à-dire ce que l'owner demande ;
- la **posture C** (deux couches déclarées) typerait les cartes sans les séparer, et le paquet continuerait de mélanger deux genres.

Le cadrage retient le principe de la posture A **pour le paquet seul** et sort les standards sans les perdre. Il coûte une colonne de paquet dans le CSV, plus des retouches soumises une par une (§7). Les nombres de cette comparaison (63 titres réécrits, 24 cartes indécidables) sont **rapportés** de la proposition, non recomptés ici.

## 2. Le critère d'entrée

Les trois conditions du critère, toutes les trois nécessaires :

1. le titre se dit d'une personne ;
2. la description nomme un geste qu'on peut voir dans un échange ;
3. le titre n'est pas une négation.

L'audit #987 (28/08/2026) a classé chaque carte en A, B ou C :

- **A** — la carte décrit déjà une disposition de la personne : elle est gardée telle quelle ;
- **B** — elle se reformule en disposition sans perte, parce qu'elle nomme un geste répétable : elle est gardée, relue (§7) ;
- **C** — elle décrit une propriété d'un argument, ou c'est une pure négation : elle devient un Repère, sauf les 5 négations dont le sort est tranché au §5.

Le classement est celui de l'audit, que la proposition a recoupé avec le CSV de `master` : ce n'est **pas** une propriété du CSV, et la présente note ne le juge pas (§11).

| Classe | Ce que c'est | Sort | Cartes | Part du deck |
|---|---|---|---|---|
| A | une disposition de la personne | gardée telle quelle | 33 | 25 % |
| B | un geste répétable, à rendre visible | gardée, relue | 56 | 43 % |
| C | une propriété d'un argument, ou une négation | Repère ou négation | 42 | 32 % |
| **Total** |  |  | 131 | 100 % |

Les cartes C se concentrent dans les familles logiques ; le taux de C par famille est la dernière colonne du tableau suivant, repris de l'audit :

| Famille | A | B | C | Taux de C |
|---|---|---|---|---|
| Argument pertinent | 0 | 8 | 11 | 58 % |
| Présentation intègre | 5 | 10 | 1 | 6 % |
| Sens quantitatif | 1 | 3 | 6 | 60 % |
| Inférence maîtrisée | 0 | 5 | 15 | 75 % |
| Justesse lexicale | 0 | 7 | 5 | 42 % |
| Honnêteté intellectuelle | 11 | 12 | 0 | 0 % |
| Échange enrichissant | 16 | 11 | 4 | 13 % |

## 3. Bilan par famille

Les cartes d'aujourd'hui, celles qui restent, les Repères et les négations, puis le paquet après application des sorts du §4. La colonne « Paquet après » compte les gardées, plus les négations réécrites et celle gardée comme geste.

| Famille | Cartes aujourd'hui | Gardées | Repères | Négations | Paquet après |
|---|---|---|---|---|---|
| Argument pertinent | 19 | 8 | 11 | 0 | 8 |
| Présentation intègre | 16 | 15 | 0 | 1 | 16 |
| Sens quantitatif | 10 | 4 | 6 | 0 | 4 |
| Inférence maîtrisée | 20 | 5 | 15 | 0 | 5 |
| Justesse lexicale | 12 | 7 | 5 | 0 | 7 |
| Honnêteté intellectuelle | 23 | 23 | 0 | 0 | 23 |
| Échange enrichissant | 31 | 27 | 0 | 4 | 29 |
| **Total** | **131** | **89** | **37** | **5** | **92** |

## 4. La table carte par carte

Les 131 cartes du deck (`card == "1"` dans le CSV), rangées par famille. Le titre est le `title_fr` du CSV, **à l'octet**, y compris ses apostrophes ; la classe et le motif viennent de l'audit #987 ; le sort est celui de la proposition validée, sans son suffixe « (reco) ». Les libellés de sort sont donc ceux de la proposition, sans correction typographique : l'instrument les compare tels quels.

### Argument pertinent — 19 cartes : 8 gardées, 11 Repères, 0 négation(s)

| pk | Titre (`title_fr` du CSV) | Classe | Sort | Motif (audit #987) |
|---|---|---|---|---|
| 0 | Argument valable | C | Repère | propriété de l'argument ; miroir direct du sophisme |
| 1 | Argument pertinent | C | Repère | critère d'artefact (adaptation au contexte) |
| 2 | Argument fondé | C | Repère | critère d'artefact |
| 4 | Argument déductif | C | Repère | type d'argument, zéro contenu dispositionnel |
| 5 | Argument inductif | C | Repère | type d'argument (la révisabilité y est une propriété du type) |
| 6 | Preuves tangibles | C | Repère | propriété des preuves — l'acte correspondant vit déjà en pk 8/9 |
| 7 | Objectif clair | B | Garde, relue (geste à rendre visible) | cadrage du débat = geste d'ouverture répétable |
| 8 | Illustrer par des exemples | B | Garde, relue (geste à rendre visible) | geste explicité à l'infinitif |
| 9 | Appuyer par des citations | B | Garde, relue (geste à rendre visible) | geste |
| 10 | Citer ses sources | B | Garde, relue (geste à rendre visible) | geste ; « rendre son propos vérifiable » sans perte |
| 12 | Prémisses fiables | C | Repère | propriété des prémisses |
| 13 | Sources crédibles | C | Repère | critère portant sur la source, pas sur la personne |
| 24 | Hypothèse plausible | C | Repère | propriété de l'hypothèse |
| 25 | Sources indépendantes | C | Repère | propriété (pluralité des sources) |
| 28 | Interprétation juste | B | Garde, relue (geste à rendre visible) | « interpréter équitablement » = acte répétable (remarque) |
| 29 | Complexité adaptée | C | Repère | l'argumentation « doit refléter » : la carte juge le discours, pas l'habitude de calibrer |
| 31 | Représentation parcimonieuse | B | Garde, relue (geste à rendre visible) | « privilégier » = acte de choix répétable |
| 32 | Rasoir d’Ockham | B | Garde, relue (geste à rendre visible) | heuristique appliquée par la personne (parcimonie) |
| 33 | Rasoir de Hanlon | B | Garde, relue (geste à rendre visible) | charité interprétative naissante ; la remarque prescrit « vérifiez » |

### Présentation intègre — 16 cartes : 15 gardées, 0 Repères, 1 négation(s)

| pk | Titre (`title_fr` du CSV) | Classe | Sort | Motif (audit #987) |
|---|---|---|---|---|
| 34 | Présentation intègre | A | Garde telle quelle | intégrité de la présentation ; la remarque s'adresse à la personne |
| 35 | Rhétorique acceptable | B | Garde, relue (geste à rendre visible) | usage sobre des procédés : pratique |
| 36 | Rhétorique éloquente | B | Garde, relue (geste à rendre visible) | excellence d'expression ; disposition à soigner la forme |
| 38 | Vocabulaire approprié | B | Garde, relue (geste à rendre visible) | choix lexical = pratique |
| 40 | Termes techniques justifiés | B | Garde, relue (geste à rendre visible) | pratique (définir quand c'est nécessaire) |
| 41 | Vocabulaire neutre | B | Garde, relue (geste à rendre visible) | pratique de neutralité lexicale |
| 42 | Langage respectueux | B | Garde, relue (geste à rendre visible) | registre verbal ; le trait complet vit en 7.3 |
| 47 | Humour inclusif | B | Garde, relue (geste à rendre visible) | pratique d'humour, stance inclusive |
| 51 | Équilibre émotionnel | A | Garde telle quelle | régulation de soi (tempérance) |
| 52 | Neutralité émotionnelle | B | Garde, relue (geste à rendre visible) | négation de l'appel à l'émotion, mais contrepartie positive (« s'appuie sur les idées ») |
| 53 | Sobriété dramatique | B | Garde, relue (geste à rendre visible) | contrepartie positive : « faits et proportions justes » |
| 54 | Sans chantage aux conséquences | C | Négation — réécrire « Persuasion loyale » | titre en « Sans » : négation pure |
| 55 | Communication authentique | A | Garde telle quelle | sincérité + écoute : traits |
| 56 | Transparence | A | Garde telle quelle | vertu classique |
| 57 | Neutralité bienveillante | A | Garde telle quelle | posture de non-emprise ; « bienveillante » = trait |
| 58 | Posture appropriée | B | Garde, relue (geste à rendre visible) | attitude à adopter : pratique de tenue |

### Sens quantitatif — 10 cartes : 4 gardées, 6 Repères, 0 négation(s)

| pk | Titre (`title_fr` du CSV) | Classe | Sort | Motif (audit #987) |
|---|---|---|---|---|
| 59 | Sens quantitatif | A | Garde telle quelle | « sens » = faculté de la personne ; « employer avec précision » |
| 60 | Généralisations justifiées | C | Repère | propriété des généralisations |
| 61 | Échantillonnage représentatif | C | Repère | propriété de l'échantillon |
| 62 | Prise en compte des exceptions | B | Garde, relue (geste à rendre visible) | titre = nom d'action ; nuancer ses généralisations |
| 65 | Corrélations avérées | C | Repère | propriété statistique |
| 66 | Estimation méthodique | B | Garde, relue (geste à rendre visible) | « utiliser les méthodes » = démarche de la personne |
| 67 | Probabilités maîtrisées | B | Garde, relue (geste à rendre visible) | maîtrise = compétence exercée |
| 72 | Mesures précises | C | Repère | propriété des mesures |
| 73 | Données claires | C | Repère | propriété de présentation des données |
| 77 | Exactitude topologique | C | Repère | propriété des structures d'espace |

### Inférence maîtrisée — 20 cartes : 5 gardées, 15 Repères, 0 négation(s)

| pk | Titre (`title_fr` du CSV) | Classe | Sort | Motif (audit #987) |
|---|---|---|---|---|
| 79 | Inférence maîtrisée | B | Garde, relue (geste à rendre visible) | « maîtrisée » = maîtrise de la personne ; méthode suivie |
| 80 | Causalités bien identifiées | B | Garde, relue (geste à rendre visible) | « capacité à distinguer » = compétence |
| 81 | Indépendance des prémisses | C | Repère | propriété logique |
| 82 | Causalité bien orientée | B | Garde, relue (geste à rendre visible) | « capacité à reconnaître » |
| 83 | Exclusion des causes alternatives | B | Garde, relue (geste à rendre visible) | analyse méthodique = acte |
| 84 | Énoncés rigoureux | C | Repère | propriété des énoncés |
| 85 | Énoncés propositionnels | C | Repère | forme logique |
| 86 | Énoncés quantifiés | C | Repère | forme logique |
| 87 | Modalités adéquates | B | Garde, relue (geste à rendre visible) | « usage » des modalités = pratique |
| 88 | Déductions correctes | C | Repère | propriété de l'enchaînement |
| 89 | Raisonnement jalonné | C | Repère | la carte décrit la structure du raisonnement, pas l'habitude de jaloner |
| 90 | Démonstration cohérente | C | Repère | propriété |
| 91 | Cohérence des prémisses | C | Repère | propriété |
| 92 | Cohérence interne | C | Repère | propriété |
| 93 | Raisonnement concluant | C | Repère | propriété |
| 94 | Validité formelle | C | Repère | cas d'école : la négation du non sequitur |
| 95 | Inférence simple | C | Repère | forme |
| 104 | Syllogisme valide | C | Repère | forme |
| 128 | Logique informelle solide | C | Repère | propriété |
| 133 | Analogie correcte | C | Repère | propriété de l'analogie (jumelle de pk 144) |

### Justesse lexicale — 12 cartes : 7 gardées, 5 Repères, 0 négation(s)

| pk | Titre (`title_fr` du CSV) | Classe | Sort | Motif (audit #987) |
|---|---|---|---|---|
| 134 | Justesse lexicale | B | Garde, relue (geste à rendre visible) | « usage » du langage = pratique |
| 135 | Définitions claires | B | Garde, relue (geste à rendre visible) | la remarque prescrit l'acte (« assurez-vous de parler du même concept ») |
| 136 | Acceptions claires | C | Repère | propriété des termes ; aucun acte prescrit |
| 137 | Langage précis | B | Garde, relue (geste à rendre visible) | « usage cohérent » = pratique |
| 138 | Langage concis | B | Garde, relue (geste à rendre visible) | pratique de concision |
| 141 | Définition cohérente | C | Repère | propriété de la définition |
| 142 | Comparaisons justifiées | B | Garde, relue (geste à rendre visible) | « usage de comparaisons » = pratique |
| 144 | Analogie appropriée | C | Repère | la carte juge la comparaison, pas l'habitude d'analogiser |
| 145 | Association pertinente | C | Repère | « lien logique » = artefact |
| 146 | Clarté linguistique | B | Garde, relue (geste à rendre visible) | « usage d'un langage » = pratique |
| 147 | Syntaxe claire | C | Repère | propriété des phrases |
| 151 | Narration claire | B | Garde, relue (geste à rendre visible) | « racontez » = acte de cadrage du récit |

### Honnêteté intellectuelle — 23 cartes : 23 gardées, 0 Repères, 0 négation(s)

| pk | Titre (`title_fr` du CSV) | Classe | Sort | Motif (audit #987) |
|---|---|---|---|---|
| 152 | Honnêteté intellectuelle | A | Garde telle quelle | vertu cardinale de la famille |
| 153 | Fidélité aux faits | A | Garde telle quelle | vigilance = trait (« veiller à ») |
| 154 | Vérité des faits | B | Garde, relue (geste à rendre visible) | « présenter des faits vérifiés » = acte ; le trait vit en pk 153 |
| 155 | Attribution juste | B | Garde, relue (geste à rendre visible) | acte d'attribution ; l'honnêteté de fond vit en pk 152 |
| 156 | Considération équilibrée | A | Garde telle quelle | équanimité : trait |
| 157 | Considération nuancée | A | Garde telle quelle | impartalité : trait |
| 159 | Clarté des enjeux | B | Garde, relue (geste à rendre visible) | acte d'exposition |
| 161 | Charge de la preuve | B | Garde, relue (geste à rendre visible) | norme ; version dispositionnelle « assumer la charge de ses propres affirmations », fond identique |
| 162 | Niveau de preuve approprié | B | Garde, relue (geste à rendre visible) | exigence raisonnée = attitude |
| 163 | Positionnement clair | B | Garde, relue (geste à rendre visible) | acte d'ouverture |
| 164 | Objectif non complaisant | B | Garde, relue (geste à rendre visible) | exigence de soi ; pratique de cadrage |
| 165 | Identifier les points de vigilance | B | Garde, relue (geste à rendre visible) | anticipation = acte |
| 167 | Effort d’objectivité | A | Garde telle quelle | effort = trait volontaire ; conscience de ses biais |
| 168 | Universalisme | A | Garde telle quelle | stance engagée de la personne |
| 169 | Reconnaître ses biais | A | Garde telle quelle | humilité intellectuelle (conscience de soi) |
| 170 | Comprendre les biais d’autrui | B | Garde, relue (geste à rendre visible) | acte de compréhension |
| 171 | Conscience interculturelle | A | Garde telle quelle | « conscience » = trait |
| 172 | Reconnaître ses biais culturels | A | Garde telle quelle | conscience de soi |
| 173 | Comprendre les biais culturels d’autrui | B | Garde, relue (geste à rendre visible) | acte de compréhension |
| 174 | Mettre les idéologies à distance | B | Garde, relue (geste à rendre visible) | posture à adopter = pratique |
| 175 | Reconnaître ses biais idéologiques | A | Garde telle quelle | conscience de soi |
| 176 | Tenir compte des biais idéologiques | B | Garde, relue (geste à rendre visible) | acte de prise en compte |
| 177 | Acceptation de l’incertitude | A | Garde telle quelle | humilité épistémique ; « avancer prudemment » |

### Échange enrichissant — 31 cartes : 27 gardées, 0 Repères, 4 négation(s)

| pk | Titre (`title_fr` du CSV) | Classe | Sort | Motif (audit #987) |
|---|---|---|---|---|
| 179 | Échange enrichissant | B | Garde, relue (geste à rendre visible) | la racine décrit le dialogue, mais la remarque prescrit des actes (« exposez… en écoutant ») |
| 180 | Contribution positive | A | Garde telle quelle | « approche proactive et ouverte » = stance |
| 186 | Ouverture au dialogue | A | Garde telle quelle | ouverture = vertu classique |
| 187 | Recherche de la vérité | A | Garde telle quelle | vertu épistémique cardinale |
| 189 | Suspension du jugement | A | Garde telle quelle | retenue = trait |
| 190 | Écoute active | A | Garde telle quelle | vertu classique |
| 191 | Empathie | A | Garde telle quelle | vertu classique |
| 192 | Principe de faillibilité | A | Garde telle quelle | humilité (« conscience qu'aucune position n'est absolue ») |
| 194 | Reconnaître ses erreurs | A | Garde telle quelle | la « disposition à réviser » citée nommément dans #980 |
| 195 | Cerner les limites d’un argument | B | Garde, relue (geste à rendre visible) | acte de délimitation |
| 196 | Ouverture au changement | A | Garde telle quelle | révisabilité |
| 199 | Participation efficace | B | Garde, relue (geste à rendre visible) | activité bien menée, sans mot de vertu |
| 200 | Respect du sujet | B | Garde, relue (geste à rendre visible) | discipline de pertinence = pratique |
| 201 | Principe de clarté | B | Garde, relue (geste à rendre visible) | « formuler clairement » = acte |
| 203 | Concentration sur l’essentiel | B | Garde, relue (geste à rendre visible) | priorisation = pratique |
| 204 | Gérer le temps imparti | B | Garde, relue (geste à rendre visible) | pratique |
| 205 | Principe de charité | A | Garde telle quelle | la vertu argumentative canonique (Aberdein) |
| 206 | Présomption de bonne foi | A | Garde telle quelle | disposition à la confiance |
| 207 | Respect de la personne | A | Garde telle quelle | respect = vertu cardinale |
| 208 | Évaluation loyale de la position adverse | A | Garde telle quelle | loyauté = justice envers l'adversaire |
| 209 | Critique axée sur les arguments | C | Négation limite — garder comme geste | négation directe de l'ad hominem — l'exemple canonique d'« absence de faute » dans #980 |
| 210 | Reconnaissance de la position adverse | B | Garde, relue (geste à rendre visible) | acte de reformulation (steelman) |
| 211 | Réfutation respectueuse | B | Garde, relue (geste à rendre visible) | pratique de réfutation loyale |
| 212 | Respect de l’origine des idées | A | Garde telle quelle | impartialité : juger l'idée, pas la source |
| 213 | Principe de non-disqualification | C | Négation — sortir du paquet, « Respect de l’origine des idées » la porte | négation du sophisme génétique (« éviter de disqualifier ») |
| 214 | Valorisation de la provenance | B | Garde, relue (geste à rendre visible) | acte de crédit des contributions |
| 216 | Courtoisie dans le désaccord | A | Garde telle quelle | courtoisie = vertu classique |
| 217 | Éviter les attaques personnelles | C | Négation — sortir du paquet, « Respect de la personne » et « Critique axée sur les arguments » la portent | titre en « Éviter » : négation de l'ad hominem |
| 219 | Équité dans le dialogue | A | Garde telle quelle | équité = justice |
| 220 | Ne pas interrompre | C | Négation — réécrire « Laisser l’autre finir » | titre en « Ne pas » : pure prohibition |
| 221 | Ton respectueux | B | Garde, relue (geste à rendre visible) | pratique de ton |

## 5. Les négations

Les 5 négations sont des cartes C : elles s'opposent à quelque chose plutôt que de nommer une disposition. Leur sort est tranché dans la proposition validée : 2 réécrites, 1 gardée comme geste, 2 hors paquet. Elles restent dans la taxonomie dans tous les cas. La description citée ci-dessous est le `description_fr` du CSV, **à l'octet** ; les deux dernières colonnes reprennent la recommandation et sa justification de la proposition, sans correction de contenu — un seul changement : le prénom de l'owner y est remplacé par « l'owner », la règle du dépôt interdisant un nom de personne privée dans un document suivi.

| Carte | Description actuelle (`description_fr` du CSV) | Sort | Recommandation (proposition) | Pourquoi (proposition) |
|---|---|---|---|---|
| 54 — Sans chantage aux conséquences | Refuser de manipuler l’interlocuteur par des menaces ou des promesses liées aux conséquences. | Négation — réécrire « Persuasion loyale » | **Réécrire** : « Persuasion loyale », convaincre par les raisons et présenter les conséquences sans en faire une pression | Aucune autre carte de la famille ne porte ce geste ; il manquerait |
| 209 — Critique axée sur les arguments | Formuler des critiques respectueuses qui portent sur le fond des arguments plutôt que sur les personnes. | Négation limite — garder comme geste | **Garder**, comme geste | Le titre n'est pas une négation et la description prescrit un acte positif (critiquer le fond). L'audit l'a classée C parce que c'est le contraire exact de l'attaque personnelle ; c'est le cas limite n° 1 |
| 213 — Principe de non-disqualification | Éviter de disqualifier d’emblée un interlocuteur ou ses arguments en raison de son origine ou de ses affiliations. | Négation — sortir du paquet, « Respect de l’origine des idées » la porte | **Sortir du paquet** (elle reste dans la taxonomie) | « Respect de l'origine des idées » porte déjà la version positive : juger l'idée, pas la source |
| 217 — Éviter les attaques personnelles | Se concentrer sur l’argumentation concrète plutôt que critiquer, insulter ou ridiculiser son interlocuteur. | Négation — sortir du paquet, « Respect de la personne » et « Critique axée sur les arguments » la portent | **Sortir du paquet** (elle reste dans la taxonomie) | C'est l'exemple de l'owner. « Respect de la personne » et « Critique axée sur les arguments » portent le versant positif |
| 220 — Ne pas interrompre | Laissez chaque participant s’exprimer sans interruption afin de favoriser une écoute attentive. | Négation — réécrire « Laisser l’autre finir » | **Réécrire** : « Laisser l'autre finir » | Le geste se voit à la table de jeu ; « Écoute active » et « Équité dans le dialogue » sont voisines, mais aucune ne nomme ce geste |

## 6. Ce que deviennent les Repères

Les 37 Repères quittent le paquet, et rien n'est supprimé :

- ils restent dans la taxonomie, la carte mentale, le site et l'ontologie ; leur IRI ne bouge pas (`family_en` n'est pas touché) ;
- leur lien aux sophismes se lit « ce sophisme enfreint cette règle » ; pour une vertu, il se lit « cette disposition protège de ce sophisme » ;
- les quasi-doublons du miroir sont là et cessent de peser sur le jeu : « Analogie correcte » et « Analogie appropriée », les cinq cartes de validité, « Acceptions claires » et « Définition cohérente ». Leur nettoyage éventuel est un sujet de taxonomie, hors de ce cadrage ;
- un petit paquet « Repères » à part reste possible plus tard ; il n'est pas demandé ici.

## 7. Ce que veut dire « relue »

- Pour une carte B, on lit si le geste est visible. S'il l'est déjà (« Citer ses sources », « Illustrer par des exemples »), on ne touche à rien.
- Sinon, la retouche porte d'abord sur la **description**, le titre restant ; le titre ne change que si c'est nécessaire. Exemple : dans « Définitions claires », la remarque prescrit déjà l'acte (« assurez-vous de parler du même concept »), qui monte simplement dans la description.
- **Chaque retouche est soumise à l'owner avant d'être faite**, sous forme d'un tableau avant/après : changer une carte existante reste une décision de l'owner. Ce tableau fait l'objet d'une PR à part, après la présente note.
- Une retouche rouvre la traduction des 7 autres langues pour la cellule touchée. Elle passe par la voie habituelle (`gpt-5.6-sol`, vérification cellule par cellule), sur le crédit déjà mandaté. Phrase reprise telle quelle de la proposition, y compris son état de mandat ; l'écart corrigé est déclaré au §11.
- Deux cas limites restent conditionnels : « Prise en compte des exceptions » et « Représentation parcimonieuse » sont gardées, mais si la relecture n'arrive pas à rendre le geste explicite, la carte passe en Repère — et ce passage est soumis.

## 8. L'option « Raisonnement jalonné »

La carte « Raisonnement jalonné » (pk 89, famille Inférence maîtrisée) est classée C : c'est un Repère dans ce cadrage. La proposition laisse une **option ouverte** à l'owner : la garder, relue en « Avancer pas à pas », une méthode qu'on voit pratiquer. Inférence maîtrisée passerait alors de 5 à 6 cartes, ce qui aide l'équilibre (#990).

Chiffres **dérivés**, sous réserve de l'option : le paquet compterait **93 cartes** et **36 Repères**, contre 92 et 37 sans elle. L'option n'est pas tranchée : elle est soumise avec le tableau avant/après.

## 9. Séquencement

Ce que contient la sortie aujourd'hui — **rapporté** de la proposition, non remesuré par la lane : deux PDF portent les 131 cartes, `Argumentum_TarotCards_Virtues_<langue>.pdf` (262 pages) et `Argumentum_TarotCards_Print&Play_A4_<langue>.pdf` (317 instances, 106 pages), et des tests CI figent ce nombre (`PdfDeckCountContractTests`, `PrintAndPlayRectoVersoParityContractTests`).

Donc :

1. **Avant le tag `v2.0.0`** : la présente note, puis le tableau avant/après des retouches et des deux réécritures, soumis à l'owner. Aucune cellule du CSV ne change.
2. **Après le tag** : une PR change la colonne du CSV et met à jour les tests qui figent les 131 cartes dans le même geste. Il n'y a qu'une PR CSV de taxonomie ouverte à la fois.
3. Ensuite vient #990, l'équilibre des familles.

## 10. Ce qui reste ouvert

- **Équilibre des familles (#990)** : Sens quantitatif garde 4 cartes et Inférence maîtrisée 5, contre 29 pour Échange enrichissant. Deux voies sont proposées : écrire quelques dispositions propres à ces familles (la rigueur, la prudence devant les chiffres), ou regrouper des familles. Cela se tranche après cette note.
- **La boîte (#1187)** : les volumes envisagés comptaient 131 cartes Vertus ; #1187 dit désormais que les Vertus se décideront avec les devis. Un paquet d'environ 92 cartes est une donnée à transmettre au moment des devis. **Rapporté** de la proposition, non vérifié ici.
- **L'option « Raisonnement jalonné »** (§8) : non tranchée, soumise avec le tableau avant/après.
- **Les quasi-doublons du miroir** (§6) : sujet de taxonomie, hors de ce cadrage.

## 11. Sources et nature des chiffres

| Source | Ce qu'elle porte | Nature |
|---|---|---|
| `Cards/Fallacies/Argumentum Virtues - Taxonomy.csv` à `master` `5f3c61d6` | les 223 nœuds, les 131 cartes du deck, les titres et descriptions français | **mesuré** par l'instrument, commande au §12 |
| #987, c.5448310820 (audit C2 de po-2024, 28/08/2026) | la classe A/B/C et le motif de chaque carte ; le compte par famille | **rapporté** : recoupé avec le CSV par la proposition, non refait ici |
| #986, c.7340933357 (proposition de cadrage, 02/12/2026) | le sort de chaque carte, le sort des négations, l'option, le séquencement | **rapporté** ; chaque ligne de la note est comparée à elle par l'instrument |
| #986, c.7341510607 (coordinateur, 02/12/2026) | la validation du cadrage par l'owner, en direct vers 09:45Z | **rapporté** par le coordinateur, non constaté par la lane |
| la présente note | les totaux, le paquet après, les chiffres de l'option | **dérivé** des lignes du §4 et du CSV, recompté par `recount` |

Ce que la note ne vérifie pas : qu'une classe est juste — c'est le jugement de l'audit du 28/08 ; que les sorts sont bons — ils sont validés par l'owner ; le site ; ce que deviendront les tests quand la colonne changera. Une note fidèle à ses sources ne dit pas que la proposition est vraie.

**Écarts entre la proposition et la note** — un état de mandat ne change pas silencieusement dans une transcription : un écart déclaré (le prénom), un écart corrigé (la phrase de crédit du §7) :

1. **Table des négations (§5), colonne « Pourquoi » de la carte pk 217** : le prénom de l'owner, présent dans la cellule de la proposition, est remplacé par « l'owner ». Raison : la règle du dépôt interdit un nom de personne privée dans un fichier suivi. C'est le seul changement de contenu apporté à ces colonnes, et le §5 le dit.
2. **§7, phrase sur la traduction — écart corrigé, pas écart de contenu** : la proposition écrit « sur le crédit déjà mandaté » et nomme `gpt-5.6-sol`. Une première version de cette note la réécrivait « sur un crédit à mandater : aucun appel payant sans décision de l'owner » — **écart non déclaré**, relevé par la contre-lecture de po-2023 (revue du 03/12 sur la PR #2461). La note restaure la **formulation de la source** ; rien d'autre n'est déduit de ce mandat : aucun appel payant n'a été fait pour cette note, et tout appel payant reste une décision de l'owner, quel que soit l'état du mandat cité.

## 12. Recompter

Depuis la racine du dépôt, sous Git-Bash (un `>` de Windows PowerShell 5.1 écrit de l'UTF-16, que l'instrument refuse) :

```bash
gh api repos/ArgumentumGames/Argumentum/issues/comments/7340933357 --jq .body > proposition.md
gh api repos/ArgumentumGames/Argumentum/issues/comments/5448310820 --jq .body > audit.md
python -I tools/986-virtues-cadrage-recount.py --ref master \
    --proposition proposition.md --audit audit.md
```

Le CSV est lu **dans le blob git** de `--ref`, pas dans le fichier de travail : une modification locale ne change pas le compte. Sortie `→ PASS` (exit 0) si la note est fidèle ; `→ FAIL` (exit 1) liste les écarts ; `→ INSTRUMENT` (exit 2) veut dire qu'une source n'a pas pu être lue — jamais un compte.

| Chiffre | Valeur | Nature |
|---|---|---|
| Rangées du CSV | 223 | **mesuré** sur le CSV de `master` `5f3c61d6` |
| Cartes du deck | 131 | **mesuré** sur le CSV de `master` `5f3c61d6` |
| Classe A | 33 | dérivé des lignes du §4 |
| Classe B | 56 | dérivé des lignes du §4 |
| Classe C | 42 | dérivé des lignes du §4 |
| Gardées (A + B) | 89 | dérivé des lignes du §4 |
| Repères | 37 | dérivé des lignes du §4 |
| Négations | 5 | dérivé des lignes du §4 |
| Négations réécrites | 2 | dérivé des lignes du §4 |
| Négation gardée comme geste | 1 | dérivé des lignes du §4 |
| Négations hors paquet | 2 | dérivé des lignes du §4 |
| Paquet après | 92 | dérivé des lignes du §4 |
| Cartes hors paquet | 39 | dérivé des lignes du §4 |
| Option « Raisonnement jalonné » : paquet | 93 | dérivé des lignes du §4 |
| Option « Raisonnement jalonné » : Repères | 36 | dérivé des lignes du §4 |

Les deux chiffres **mesurés** viennent du CSV seul ; tous les autres se déduisent des lignes du §4 et de leurs libellés de sort, et sont recalculés par l'instrument. Ses tests et sa batterie de mutants sont `tools/test_986-virtues-cadrage-recount.py` et `tools/986-virtues-cadrage-mutants.py`.

*po-2024*
