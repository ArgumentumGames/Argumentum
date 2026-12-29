# 2774 — seconde lecture indépendante de 300 exemples

Ce fichier accompagne `2774-p23-114-seconde-lecture.csv`. Il ne contient ni les réponses du détecteur ni les résultats de la première lecture. L'accord entre lectures n'a pas été calculé.

## Tirage

Exécuter depuis ce dépôt :

```sh
python -I tools/2774-p23-114-sample.py
```

Le script lit la taxonomie Fallacies du checkout. La population comprend les lignes dont `Family` est l'une des familles des nœuds de profondeur 1 et dont `example_fr` n'est pas vide : 1 400 lignes sur la base de cette branche. Il alloue 300 places proportionnellement par famille, par les plus forts restes (départage par nom de famille), puis utilise `random.Random(42)` et `sample` sur les PK triés numériquement, les familles étant traitées par ordre de nom. La sortie ne présente que `PK`, `text_fr`, `desc_fr`, `example_fr` ; elle est triée par PK numérique. Un changement du corpus ou de l'implémentation Python peut changer le tirage ; la version exacte du corpus est celle de cette branche.

Quotas : Cheating 84, Faulty reasoning 22, Influence 90, Insufficiency 37, Mathematical error 21, Misleading language 19, Obstruction 27.

## Lecture

Trois sous-agents ont classé chacun 100 exemples disjoints à l'aveugle ; la lane a ensuite relu les exemples et corrigé notamment des gestes classés à tort comme figures de mots, ainsi que des assertions sans raison explicite. Les colonnes de lecture autorisées étaient `text_fr`, `desc_fr` et `example_fr`. La première liste et les réponses du détecteur n'ont pas été consultées pour cette lecture. La description peut néanmoins influencer le jugement ; les catégories restent des appréciations, pas des faits établis.

La grille de l'issue #2774 s'applique dans cet ordre : `argument`, puis `manoeuvre`, puis `forme`, puis `constat`. `doute=oui` signale une hésitation. Ces réponses sont une lecture composite assistée, non un vote humain ni trois lectures complètes indépendantes ; elles ne constituent pas une estimation validée de la qualité du détecteur. Les divergences entre lecteurs et l'arbitrage appartiennent à l'étape ultérieure, une fois les deux listes déposées.
