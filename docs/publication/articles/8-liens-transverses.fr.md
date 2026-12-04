# Ce qu’un sophisme fait à un autre : les liens transverses

![Deux sophismes allumés en orange, reliés par une flèche épaissie, et le panneau qui nomme leur relation](https://raw.githubusercontent.com/ArgumentumGames/Argumentum/5be5d490/docs/publication/articles/illustrations-candidats/8c-clic.png)

*Illustration : `docs/publication/articles/illustrations-candidats/8c-clic.png`, dépôt Argumentum, commit `5be5d490` — capture de la carte mentale française : le clic sur une flèche ouvre le panneau qui nomme la relation, « Humiliation — exploite → Abus verbal », et laisse les deux sophismes allumés. Candidat soumis au choix de l’owner avec `8a-survol.png` et `8b-legende.png`.*

L’arbre range chaque sophisme sous un parent, et c’est ce qui rend la taxonomie traversable. Les liens transverses disent ce que l’arbre ne peut pas dire : ce qu’un sophisme fait à un autre, quand ce n’est ni son parent ni son enfant.

## L’arbre range, les liens traversent

Un lien transverse relie deux sophismes dont aucun n’est l’ancêtre de l’autre. La définition est négative, et c’est voulu : tout ce qui va vers un parent ou vers un enfant est déjà écrit par la place dans l’arbre, et n’a pas besoin d’être répété. La taxonomie du jeu consigne les autres relations dans huit colonnes de son fichier CSV, une par verbe.

Mesuré sur le corpus : sur les 1 408 nœuds de la taxonomie, 487 portent au moins un de ces liens, pour 581 relations en tout. Et aucune des 581 ne remonte ni ne descend l’arbre — la couche ne dit que ce que la hiérarchie tait.

Une propriété utile pour un jeu en huit langues : la relation est écrite entre deux chemins, pas entre deux traductions. La couche est donc la même dans les huit langues, et une carte française peut renvoyer à une carte arabe sans que le lien soit à retraduire.

## Huit verbes, un vocabulaire fermé

Les relations n’improvisent pas leur libellé. Les voici, avec les mots de la légende de la carte mentale : *précède*, *dénonce*, *exploite*, *permet*, *s’oppose à*, *inverse*, *reflète*, *est apparenté à*. Huit verbes, pas un de plus : une relation qui ne tombe dans aucun ne s’écrit pas.

Le corpus en fait un usage très inégal, et cette inégalité est une information. « Exploite » porte à lui seul plus de la moitié des relations : l’idée qu’un sophisme s’appuie sur un autre pour produire son effet. À l’autre bout, « reflète » n’apparaît qu’une fois, et dans les deux sens — le « Juste milieu » et le « Faux dilemme » se répondent, chacun étant l’image retournée de l’autre.

Trois exemples suffisent à voir ce que ce vocabulaire achète. L’« Anachronisme » *inverse* l’« Archaïsme », et réciproquement. L’« Humiliation » *exploite* l’« Abus verbal ». Le « Sophisme du vrai Écossais » *dénonce* une seconde entrée qui porte le même nom, dans une autre branche de l’arbre. Aucune de ces phrases ne se déduit de la place des nœuds : elles se lisent dans la couche.

## Lire une flèche sur la carte

Chaque langue a sa carte mentale de l’arbre entier. Sa variante « liens » trace chaque relation en couleur, une teinte par verbe, et trois gestes rendent la couche lisible : la légende nomme les huit verbes et donne leur poids ; le survol épaissit une flèche et allume ses deux bouts, ce qui montre quelle paire elle joint ; le clic ouvre un panneau qui nomme la relation en toutes lettres et permet d’aller à l’un ou à l’autre des deux sophismes, qui restent allumés derrière.

Rien de tout cela ne demande de lire le CSV. La carte est la version publique de la couche ; le fichier en est la source, et les deux se corrigent ensemble.

## Une couche vivante, donc discutée

Rien de tout cela n’est figé. Une relecture est ouverte (#2438) : elle avancera famille par famille, et vise trois sortes d’erreurs.

Certains verbes sont mal choisis : une relation classée « dénonce » dit parfois seulement « à ne pas confondre », ce qui n’est pas la même chose qu’un sophisme qui en dénonce un autre. Certaines cibles sont à chercher chez un ancêtre ou chez un enfant : deux nœuds enfants peuvent partager la relation qu’on avait écrite au nœud parent, et la flèche pointe alors trop haut. Enfin, plusieurs dizaines de relations joignent deux nœuds qui portent le même nom dans deux branches différentes : parfois la relation est réelle, et le nom dit que c’est le même sophisme vu sous deux familles ; parfois c’est le nom qui est à corriger.

Une relation fausse ne casse pas la carte : elle envoie le lecteur au mauvais endroit. C’est pourquoi elle se relit plutôt que de rester telle quelle, et c’est pourquoi cette couche est présentée ici comme un travail en cours, pas comme un dictionnaire achevé.

## Ce que l’article ne dit pas

Deux distinctions, pour éviter les confusions.

Ces liens ne sont pas un graphe d’attaques. L’attaque — quel argument en réfute un autre — est écrite ailleurs, dans l’export au format AIF, et l’article 2 du dossier la décrit.

Et « exploite » décrit une mécanique, pas une intention. Le corpus ne dit pas qu’un locuteur a lu la fiche voisine avant de parler ; il dit que la mécanique de l’un a besoin de l’autre pour mordre. Un sophisme peut en exploiter un autre sans que personne ne l’ait nommé sur le moment.

## Où la lire

- la carte mentale de chaque langue et sa variante « liens » : [dossier `Cards/Fallacies/Mindmaps`](https://github.com/ArgumentumGames/Argumentum/tree/master/Cards/Fallacies/Mindmaps) ;
- la taxonomie, avec ses huit colonnes `crossLink_*` : [`Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv`](https://github.com/ArgumentumGames/Argumentum/blob/master/Cards/Fallacies/Argumentum%20Fallacies%20-%20Taxonomy.csv).

---

*Sources : dépôt [Argumentum](https://github.com/ArgumentumGames/Argumentum), [taxonomie des sophismes](https://github.com/ArgumentumGames/Argumentum/blob/master/Cards/Fallacies/Argumentum%20Fallacies%20-%20Taxonomy.csv) et [carte mentale française](https://github.com/ArgumentumGames/Argumentum/tree/master/Cards/Fallacies/Mindmaps/fr), lues le 3 décembre 2026. Comptes mesurés par `tools/2173-liens-transverses.py`, instrument rejouable : 1 408 nœuds, 581 relations, 487 nœuds portant au moins un lien, 0 relation vers un ancêtre ou un descendant. Par verbe : exploite 327, est apparenté à 86, permet 60, inverse 41, précède 31, s’oppose à 25, dénonce 9, reflète 2. Relations dont les deux bouts portent le même libellé : 65 ; couples réciproques : 71. Libellés des verbes cités d’après la légende de `Cards/Fallacies/Mindmaps/fr/Fallacies_fr.html`, où le survol et le panneau de clic sont décrits (#2190).*
