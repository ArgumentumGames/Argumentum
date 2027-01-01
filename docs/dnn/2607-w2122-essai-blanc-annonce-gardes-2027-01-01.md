# #2607 (W2-122) — l'essai à blanc de l'outil d'en-tête annonce ce que `-Apply` refuserait

**Date :** 2027-01-01 · **Lane :** web2 (`myia-web2:Argumentum`) · **Grain :** W2-122
**Outil :** [`2607-w277-remplace-valeur.ps1`](2607-w277-remplace-valeur.ps1) (treizième révision) · **Banc :** `tools/test_2607-w277-remplace-valeur.py` (cas C62) · **Fiche de l'outil :** [`2607-w277-remplace-valeur-2026-12-16.md`](2607-w277-remplace-valeur-2026-12-16.md)
**Décision :** ai-01, 01/01 01:29Z (tableau workspace) : « l'essai à blanc de l'outil d'en-tête doit annoncer ce que `-Apply` refuserait (référence du feu vert, fenêtre, dossier de sauvegarde). À faire avant la pose du mode bloquant. »
**État :** PR ouverte le 01/01 ; contre-revue et fusion restent à faire. Rien n'a été posé sur l'arbre servi : ce grain ne touche que l'outil, son banc et la documentation.

## Ce qu'il faut retenir

1. **L'essai à blanc (sans `-Apply`) dit désormais ce que `-Apply` refuserait des mêmes arguments**, sans rien créer et sans changer de code de sortie (0). Sept gardes sont relues dans l'ordre où `-Apply` les lit, et les motifs annoncés sont les motifs de `-Apply` : fenêtre de pose, référence du feu vert, dossier de sauvegarde fourni, marqueur du banc, volume du dossier de sauvegarde, arbre servi, nature du chemin.
2. **Une entrée que l'essai ne lit pas est dite non lue**, jamais devinée : horloge factice illisible, chemin de sauvegarde illisible. Sur ces deux entrées, `-Apply` s'arrête (sortie 1) avant toute création, et l'essai le dit.
3. **La section d'`-Apply` ne change pas** : l'outil retouché est le texte d'origine plus trois insertions, rien d'autre (mesuré caractère par caractère). Les assertions et les mutants d'avant sont toujours là et toujours verts.
4. **Ce que l'annonce ne sait pas est écrit dans sa sortie** : l'horloge et le disque sont relus par `-Apply` au moment de la pose ; la collision d'horodatage, un `web.config` modifié depuis l'essai et un échec d'écriture ne se savent pas d'avance ; la référence du feu vert n'est vérifiée par personne.
5. **La pose du mode bloquant n'est ni jouée ni préparée par cette fiche.**

## Le cas

Jusqu'à la douzième révision, l'essai à blanc disait ce qu'il écrirait et refusait déjà, en sortie 2, par les contrôles communs aux deux modes. Mais les sept gardes qui ne sont lues que par `-Apply` — fenêtre de pose, feu vert, dossier de sauvegarde, marqueur du banc, volume, arbre servi, nature du chemin — restaient muettes : un argument refusé par l'une d'elles ne se découvrait qu'au moment de la pose.

## Ce que l'outil fait désormais

Une fonction `Annonce-Gardes` est définie avant le corps de l'outil ; la branche d'essai à blanc l'appelle entre la ligne `retour arriere : …` et son `exit 0`. Elle relit les mêmes arguments que `-Apply`, dans le même ordre ; elle ne crée rien, même pas un dossier de sauvegarde absent (elle dit qu'il est absent et que `-Apply` tenterait de le créer). Si l'annonce elle-même échoue, sa place porte `ce que -Apply refuserait : NON LU par cet essai (<type d'exception>)`, et la sortie de l'essai reste 0.

Les gardes sont donc écrites deux fois : une fois dans l'annonce, une fois dans `-Apply`. Le banc tient la seconde à la première sur quinze scénarios (cas C62) : c'est le filet contre une divergence à venir.

| Ordre | Garde telle que `-Apply` la lit | Motif que l'annonce reprend de `-Apply` |
|---|---|---|
| 1 | horloge lisible (`-NowForTest`, sinon l'horloge réelle) | pas un motif : arrêt 1 annoncé, l'entrée est dite non lue |
| 2 | dans la fenêtre de pose 00:00-05:00Z | `hors de la fenetre de pose 00:00-05:00Z (horloge YYYY-MM-DD HH:mmZ)` |
| 3 | `-GreenLight` fourni, ASCII imprimable, sans espace | `-Apply exige -GreenLight (…)` |
| 4 | `-BackupDir` fourni | `-Apply exige -BackupDir (…)` |
| 5 | marqueur du banc à la racine quand `-NowForTest` est fourni | `-NowForTest est reserve au banc : …` |
| 6 | chemin de sauvegarde lisible | pas un motif : arrêt 1 annoncé, l'entrée est dite non lue |
| 7 | dossier de sauvegarde sur le volume du webroot | `-BackupDir doit etre sur le volume du webroot (<vol>) : <vol>` |
| 8 | hors de l'arbre servi | `-BackupDir est dans l arbre servi` |
| 9 | est un dossier | `-BackupDir n est pas un dossier` |

`-Apply` refuse sur la première garde en défaut (sortie 2). L'annonce, elle, les lit toutes et donne la liste : un second refus ne se découvre pas à la pose suivante. Entre les gardes 8 et 9, `-Apply` tente de créer le dossier s'il est absent ; l'annonce ne tente rien et le dit.

Exemple relevé le 01/01 (fin de la sortie de l'essai à blanc, trois gardes en défaut ; l'outil écrit sans accents, par choix) :

```text
ce que -Apply refuserait de ces arguments -- gardes de -Apply relues par cet essai a blanc, dans l ordre ou -Apply les lit ; rien n a ete cree pour le savoir :
  fenetre de pose       : hors de la fenetre 00:00-05:00Z (horloge 2026-12-16 05:00Z, factice : -NowForTest)
  feu vert              : absent de la commande
  dossier de sauvegarde : <dossier du banc> -- dans l arbre servi
  marqueur du banc      : present a la racine : -Apply accepte l horloge factice
=> -Apply refuserait (sortie 2) sur 3 garde(s), dans l ordre ou il les lit ; la premiere l arreterait, avant toute creation. Motifs tels que -Apply les ecrirait :
  REFUSERAIT (2) : hors de la fenetre de pose 00:00-05:00Z (horloge 2026-12-16 05:00Z)
  REFUSERAIT (2) : -Apply exige -GreenLight (reference du feu vert nomme, ASCII imprimable sans espace)
  REFUSERAIT (2) : -BackupDir est dans l arbre servi
non annonce ici, ne se sait qu au moment de la pose : l horloge et le disque sont relus par -Apply ; un fichier de la pose du meme horodatage deja pris ; web.config modifie depuis cet essai ; un echec d ecriture (retour arriere alors tente et relu).
non verifie par l outil : la reference du feu vert -- il l ecrit dans sa sortie de -Apply et dans la fiche de pose, sans la controler.
```

## Le banc : cas C62

Neuf contrôles de texte tiennent l'outil à sa forme (appel présent une fois dans la branche d'essai à blanc, fonction vide de toute écriture, motifs identiques à ceux de `-Apply`, section d'`-Apply` inchangée). Puis quinze scénarios : chacun joue l'essai à blanc, puis `-Apply` avec les mêmes arguments.

| Scénario | Arguments qui changent | Ce que l'essai doit annoncer | Ce que `-Apply` doit faire |
|---|---|---|---|
| `tout-passe` | aucun | aucune garde | réussit |
| `sauvegarde-neuve` | dossier de sauvegarde absent | aucune garde ; dossier « absent à la lecture » | réussit et crée le dossier |
| `fenetre` | horloge factice 05:00 | 1 motif | refuse |
| `feu-vert-absent` | pas de `-GreenLight` | 1 motif | refuse |
| `feu-vert-a-espace` | `-GreenLight "A B"` | 1 motif | refuse |
| `sauvegarde-absente` | pas de `-BackupDir` | 1 motif | refuse |
| `marqueur-absent` | racine sans le marqueur du banc | 1 motif | refuse |
| `autre-volume` | sauvegarde sur une lettre de lecteur libre | 1 motif | refuse |
| `dans-arbre-servi` | sauvegarde dans l'arbre servi | 1 motif | refuse |
| `pas-un-dossier` | sauvegarde = un fichier | 1 motif | refuse |
| `trois-failles` | horloge 05:00, pas de feu vert, sauvegarde dans l'arbre servi | 3 motifs, dans l'ordre | refuse sur le premier |
| `horloge-reelle` | pas de `-NowForTest` | ce que l'horloge réelle commande | conforme à sa propre lecture |
| `horloge-illisible` | `-NowForTest` illisible | tout non lu, arrêt 1 annoncé | s'arrête (sortie 1) |
| `chemin-illisible` | sauvegarde `backup/a\|b` | « non lisible », arrêt 1 annoncé | s'arrête (sortie 1) |
| `chemin-illisible-apres-refus` | idem, sans feu vert | 1 motif, puis chemin non lisible | refuse (sortie 2) |

Par scénario, huit assertions : sortie 0 de l'essai et `web.config` intact ; rien créé (répertoires et fichiers du scénario identiques avant et après) ; motifs annoncés ; quatre lignes de statut ; ligne de verdict ; en-tête et deux lignes de limite une fois chacune, après la fin `DRY-RUN` ; `-Apply` fait ce qui a été annoncé ; pas de fuite du faux secret. Deux contrôles hors scénario : le dossier que l'essai n'a pas créé est créé par `-Apply`, qui y met les trois fichiers de la pose ; la ligne de fenêtre de l'horloge réelle est lue à l'horloge réelle. **131 assertions** (dérivé : 9 + 15 × 8 + 2), dont aucune ne dépend de l'heure à laquelle le banc tourne.

Sans lettre de lecteur libre sur l'hôte, `autre-volume` n'est pas joué : le banc le dit par une ligne `INFO`, et les totaux attendus descendent de 8 assertions et de 2 mutants.

**22 mutants** : chacun est une copie de l'outil où l'annonce perd un trait ; il est tué quand l'annonce s'écarte des attentes de son scénario, l'outil muté sortant encore 0.

| Groupe | Mutants : ce qui est cassé | Ce que le banc a vu |
|---|---|---|
| lectures (7) | `annonce-fenetre`, `annonce-feu-vert`, `annonce-sauvegarde`, `annonce-marqueur`, `annonce-volume`, `annonce-arbre`, `annonce-dossier` : une garde n'est plus lue | 0 motif annoncé au lieu de 1 |
| motifs (3) | `annonce-motif-fenetre`, `annonce-motif-feu-vert`, `annonce-motif-volume` : le motif annoncé diffère de celui de `-Apply` | motifs annoncés différents des attendus (1 au lieu de 1) |
| ordre et compte (2) | `annonce-ordre` (ordre inverse), `annonce-compte` (nombre de gardes faux) | 3 motifs dans le mauvais ordre ; 1 ligne de statut différente sur 4 |
| entrées non lues (5) | `annonce-horloge-factice` (l'annonce lit l'horloge réelle), `annonce-arret-faux` (arrêt 1 annoncé là où `-Apply` réussit), `annonce-arret-chemin` (arrêt 1 annoncé là où une garde antérieure refuse), `annonce-filet-horloge` et `annonce-filet-chemin` (l'annonce passe par son filet au lieu de dire l'entrée non lue) | 0 motif au lieu de 1, ou 4 lignes de statut différentes sur 4 |
| absence de création (1) | `annonce-creation` : l'essai à blanc crée le dossier de sauvegarde | 1 ligne de statut différente sur 4 |
| appel et lignes de statut (4) | `annonce-appel` (l'appel retiré : le comportement d'avant), `annonce-ligne-fenetre`, `annonce-ligne-feu-vert`, `annonce-ligne-dossier` | 4, 2, 2 et 1 lignes différentes sur 4 |

## Preuve que `-Apply` ne change pas

- `git diff --numstat` : outil `112 0`, banc `351 1` (la ligne changée du banc est le total des mutants).
- Comparaison caractère par caractère de l'outil d'avant et de l'outil retouché (`difflib.SequenceMatcher`, `autojunk` coupé) : trois blocs insérés — 592, 7 545 et 227 caractères — et rien de modifié ni de retiré.
- Les 13 725 caractères qui suivent la fin de la branche d'essai à blanc — toute la section d'`-Apply` — sont identiques.
- L'en-tête est identique jusqu'au paragraphe ajouté.
- Les 82 aiguilles de mutants du banc d'avant (72 appels) gardent chacune une occurrence unique dans le nouvel outil.
- Analyse par Windows PowerShell 5.1 : 0 erreur sur les 23 fichiers `.ps1` du dossier `docs/dnn`.

## Mesures

Toutes prises le 01/01 sur le siège de web2, sous Windows PowerShell 5.1, par `python -X utf8 tools/test_2607-w277-remplace-valeur.py` lancé à la racine du clone (le banc ne prend pas d'argument).

- **Avant la retouche** (outil et banc d'avant) : `BANC: 484/484 assertions OK | 61 cas | mutants tues 87/87 | environnement herite : sain`, sortie 0, de 02:52:34Z à 02:59:27Z.
- **Après la retouche, sur une copie à part** : `BANC: 637/637 assertions OK | 62 cas | mutants tues 109/109 | environnement herite : sain`, sortie 0, de 03:37:29Z à 03:45:54Z.
- **Après la retouche, dans le clone, sur les octets livrés** : même verdict, sortie 0, de 03:46:16Z à 03:54:31Z. Ligne `INFO C40 environnement herite sain : le refus en environnement degrade n a PAS ete joue ici`.
- **Cas C62 seul** (sur la copie) : `C62 SEUL : 153/153 assertions OK | cas : C62 | mutants C62 : 22 joues, 0 rouges`.

Les trois totaux se recoupent (dérivé) : 484 + 153 = 637, 61 + 1 = 62, 87 + 22 = 109.

**Contrôle qui échoue sans lui.**

- Le banc nouveau joué contre l'outil de la douzième révision (blob `4f0aa108835551ccc331b61d6798a0a201fbf8f0`) s'arrête au premier contrôle de texte du cas C62 : `ValueError: substring not found`, sortie 1, aucune ligne `PASS` ni `FAIL` pour ce cas. C'est la convention du banc pour un texte attendu et absent. Mesuré sur la copie à part.
- Le mutant `annonce-appel` — l'appel de l'annonce retiré, c'est-à-dire le comportement de la douzième révision — est tué : 4 lignes de statut différentes sur 4.

**Une erreur du banc, corrigée avant la pose.** La première passe du cas C62 a donné 144/145 : le scénario `horloge-reelle` était rouge parce que l'expression attendue par le banc, `(dans|hors de la) fenetre`, ne reconnaissait pas `dans la fenetre`. Corrigée dans le banc ; l'outil n'a pas changé.

## Ce que cette livraison ne prouve pas

- **La pose du mode bloquant** n'est ni jouée ni préparée : ce grain ne porte que l'annonce.
- **L'annonce dit l'état des entrées à l'instant de l'essai.** `-Apply` relit l'horloge et le disque ; entre les deux, tout peut changer.
- **La référence du feu vert est recopiée, jamais contrôlée** : elle engage son auteur.
- **Le contexte hérité dégradé n'a pas été rejoué dans cette révision** : son total, 110 mutants, est dérivé (88 + 22), pas mesuré. Le refus en environnement dégradé n'a pas été joué non plus sur cet hôte (contexte sain).
- **Le scénario `autre-volume` dépend d'une lettre de lecteur libre** : joué ici, il peut ne pas l'être ailleurs.
- **Le travail CI qui joue le banc n'a pas été relu dans ce grain**, et son commentaire d'en-tête porte encore les totaux d'avant. web2 ne peut pas pousser un workflow : la mise à jour de ce commentaire revient à la lane qui le peut.
- **Le témoin `2607-w277-controle-niveau-illisible.py` n'a pas été rejoué** dans cette révision.

## Retour arrière

`git revert` du commit de fusion de la PR (la fusion est un squash) rend à l'outil et à son banc les blobs `4f0aa108835551ccc331b61d6798a0a201fbf8f0` et `c4f0dc1a81ddf14f4e2fef4daf223bb8ea14ff5e`. Aucun fichier servi, aucune base, aucun réglage n'est concerné : le retour arrière ne touche pas au site.
