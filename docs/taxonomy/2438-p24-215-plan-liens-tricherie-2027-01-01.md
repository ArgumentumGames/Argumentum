# #2438 — P24-215 : le plan d’application des verdicts de la famille « Tricherie »

**Issue :** [#2438](https://github.com/ArgumentumGames/Argumentum/issues/2438) · **Grain :** P24-215 · **Lane :** po-2024 · **Date :** 2027-01-01
**Outil :** [`tools/2438-p24-215-plan-liens.py`](../../tools/2438-p24-215-plan-liens.py) · **Banc :** [`tools/test_2438-p24-215-plan-liens.py`](../../tools/test_2438-p24-215-plan-liens.py)

Les six tranches de la famille « Tricherie » (P24-183, #2856 à #2861) ont jugé ses **210 liens sortants**, un par un, et chacune a posé ses verdicts dans un document. Ce dossier est le grain suivant : il ne relit pas les liens, il **transforme les six documents en un plan d’application** — une opération par lien juge, avec la cellule du CSV avant et après — et il **vérifie** ce plan contre le corpus avant de le produire.

## 1. Ce que ce grain fait, et ce qu’il ne fait pas

**Il fait :** lire les six documents de tranche, confronter leurs tables de verdicts à la couche `crossLink_*` du CSV des Sophismes, refuser toute incohérence, et produire le plan : 166 opérations sur 169 cellules.

**Il ne fait pas :** écrire le CSV. Ni le lire autrement qu’en lecture, ni toucher aux cartes mentales, ni toucher à l’ontologie. L’écriture est un autre grain, pour trois raisons mesurées :

- **une seule PR à la fois sur ce CSV** — [#2852](https://github.com/ArgumentumGames/Argumentum/pull/2852) (P24-212) est ouverte et touche le CSV des Sophismes ;
- **la mise à jour du corpus ne s’arrête pas au CSV** — [#2546](https://github.com/ArgumentumGames/Argumentum/pull/2546) (« Abus de langage », 18 liens changés) a touché **66 fichiers** : le CSV, les cartes mentales des huit langues et les deux ontologies ;
- **l’écriture doit être exacte au bit près** — le grain P24-200 (#2855) a montré que le principe vaut aussi pour ce corpus : réécrire le fichier entier perd des octets ([#2855](https://github.com/ArgumentumGames/Argumentum/pull/2855)).

## 2. Le corpus mesuré

Toutes les figures de ce dossier sont **mesurées** le 01/01/2027 par la commande qui les rejoue ; la nature de chacune est nommée.

| Objet | Valeur | Nature |
|---|---|---|
| CSV des Sophismes (`origin/master`) | 4 192 289 octets, sha256 `2a4ebc6da3ccafb23130302aa47611218c39f9cf6533d8280ed316e1a788f230` | mesuré |
| blob git du même fichier | `5c01accf9bb50527b393b9f3f33df8ee225a9d1d` | mesuré |
| colonnes du CSV | 106, dont les 8 `crossLink_*` | mesuré |
| nœuds de la famille « Tricherie » (chemin sous `6.`) | 393 | mesuré |
| **liens sortants de la famille** | **210** | mesuré |
| documents de tranche lus | 6 | mesuré |

La commande qui rejoue le tableau :

```
python tools/2438-p24-215-plan-liens.py
```

## 3. Les sept contrôles

L’outil ne produit un plan que si les sept contrôles passent ; sinon il sort en **2** et nomme chaque anomalie. Ce sont eux qui font du plan une pièce vérifiable plutôt qu’une liste recopiée à la main.

| # | Contrôle | Ce qu’il refuse |
|---|---|---|
| **C1** | le §5 d’une tranche a autant de lignes que son titre en annonce, et les parts du §6.1 (compte **et** liste des n°) concordent avec la table | une tranche qui se contredit, un §6.1 recompté à la main |
| **C2** | chaque lien jugé existe dans le CSV, tel que le document le dit (source, verbe, cible) | un lien fantôme, un verbe faux, une cible déplacée |
| **C3** | l’union des six tranches est **exactement** la couche de la famille : aucun lien jugé deux fois, aucun lien non jugé | un lien oublié, un lien compté deux fois, un lien du corpus hors du champ |
| **C4** | chaque « changer le verbe » porte un verbe unique, déduit de la mention du §6.1 (`→ \`verbe\``), **confirmé par la raison** du §5, et différent du verbe d’origine | un changement de verbe muet, un changement qui ne change rien |
| **C5** | le nom porté par le document est le nom du nœud dans le CSV (`text_fr`), source et cible | un nœud déplacé, un nom renommé entre la lecture et l’écriture |
| **C6** | la cellule d’accueil ne porte pas déjà la cible | un changement qui créerait un doublon dans la colonne |
| **C7** | pour chaque « inverser le sens », le nœud de l’autre bout existe dans le CSV, et il ne porte pas déjà le lien inverse | une inversion qui écrirait la cellule d’un nœud sans ligne, une inversion qui créerait un doublon |

**C3 est le contrôle qui compte.** Il ne compare pas deux listes de nombres : il compare l’ensemble des liens jugés à l’ensemble des liens que le CSV porte, dans les deux sens. C’est lui qui fait passer le chiffre « 210 liens » du statut de somme arithmétique à celui de fait mesuré, et qui garantit qu’aucune tranche n’a laissé un lien de côté.

**Le septième verdict a le sien.** « Inverser le sens » (arbitrage du 06/12, §1.3) n’est pas un retrait : le lien s’écrit dans l’autre sens, et sa cellule d’arrivée est parfois hors de la famille — **mesuré** : l’unique inversion du plan arrive sur `7.2.3` (`Empoisonnement du puits`), famille « Obstruction ». L’outil lit donc tous les nœuds du CSV pour écrire le plan, et C7 lit la même couche.

## 4. Les chiffres de la famille, mesurés

Les six tranches, lues dans leurs documents et confrontées au CSV. **Mesuré** le 01/01/2027, après les contre-revues de web2 et l’arbitrage de la coordination sur la forme forte de l’épreuve de `exploite` ; les six documents sont ceux des six PR #2856 à #2861 (un commit de branche n’est pas une référence durable : la fusion est un squash) ; les chiffres sont ceux de leurs tables du §5.

| Tranche | Liens | Garder | Retirer | Changer le verbe | Inverser le sens | Document |
|---|---:|---:|---:|---:|---:|---|
| `6.1` | 45 | 14 | 30 | 1 | 0 | [`2438-pilote-liens-transverses-tricherie-6-1-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-1-2027-01-01.md) |
| `6.2` | 34 | 10 | 23 | 1 | 0 | [`2438-pilote-liens-transverses-tricherie-6-2-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-2-2027-01-01.md) |
| `6.3.1.1` | 40 | 0 | 40 | 0 | 0 | [`2438-pilote-liens-transverses-tricherie-6-3-1-1-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-3-1-1-2027-01-01.md) |
| `6.3.1.2` | 41 | 9 | 29 | 3 | 0 | [`2438-pilote-liens-transverses-tricherie-6-3-1-2-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-3-1-2-2027-01-01.md) |
| `6.3.2` | 26 | 3 | 19 | 3 | 1 | [`2438-pilote-liens-transverses-tricherie-6-3-2-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-3-2-2027-01-01.md) |
| `6.3.3` | 24 | 8 | 8 | 8 | 0 | [`2438-pilote-liens-transverses-tricherie-6-3-3-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-3-3-2027-01-01.md) |
| **famille** | **210** | **44** | **149** | **16** | **1** | six documents |

Ces six lignes concordent avec le §6.1 de chaque document : C1 le vérifie à chaque exécution, et le banc a son mutant pour ce contrôle.

**Les opérations du plan :**

| Mesure | Valeur | Nature |
|---|---:|---|
| opérations (retraits + changements de verbe + inversions de sens) | **166** | mesuré |
| dont retraits | 149 | mesuré |
| dont changements de verbe | 16 | mesuré |
| dont inversions de sens | 1 | mesuré |
| nouveaux verbes : `est apparenté à` / `inverse` / `s’oppose à` | 13 / 2 / 1 | mesuré |
| nœuds sources touchés | 140 | mesuré |
| cellules du CSV visées | 169 | mesuré |
| colonnes touchées : `Leverages` / `IsRelatedTo` / `Allows` / `Opposes` / `Inverts` / `PredatesOn` | 98 / 32 / 30 / 4 / 3 / 2 | mesuré |
| liens sortants de la famille après application | 60 | dérivé (210 − 149 − 1 : le lien inversé bascule hors de la famille) |

**Pourquoi 166 opérations font 169 cellules** (**dérivé**, chaque terme mesuré) : les opérations portent sur 152 cellules (139 en portent une, 12 en portent deux, 1 en porte trois) ; l’inversion écrit une cellule de plus, celle de l’autre bout, et chacun des 16 changements de verbe en écrit une, la cellule d’accueil : 152 + 1 + 16 = 169. Les cellules visées appartiennent à 141 nœuds : les 140 sources, et le nœud de l’autre bout de l’inversion.

Le **geste** que le plan décrit, en trois formes :

- **retirer** — la cible quitte la cellule du verbe d’origine ; si la cellule se vide, elle devient vide ;
- **changer le verbe** — la cible quitte la cellule du verbe d’origine et **rejoint** la cellule du nouveau verbe, **classée par chemin** (la convention du corpus : les 36 cellules multi-cibles sont toutes triées, mesuré) ;
- **inverser le sens** — la cellule de la source perd la cible, et la cellule de l’autre bout reçoit la source, dans la même colonne, classée par chemin.

Deux exemples, pris dans le plan :

```
source 6.3.2.1.1.2  crossLink_Opposes   6.3.2.1.1.1   ->  crossLink_Inverts
        crossLink_Opposes   avant : 6.3.2.1.1.1        apres : (vide)
        crossLink_Inverts   avant : 6.3.2.1.1.3        apres : 6.3.2.1.1.1;6.3.2.1.1.3

source 6.3.2.1.2.1  crossLink_Allows    7.2.3         ->  inverser le sens
        6.3.2.1.2.1  crossLink_Allows   avant : 7.2.3          apres : (vide)
        7.2.3        crossLink_Allows   avant : (vide)         apres : 6.3.2.1.2.1
```

## 5. Le banc, et ce qu’il prouve

Le banc ([`tools/test_2438-p24-215-plan-liens.py`](../../tools/test_2438-p24-215-plan-liens.py), 24 cas, std-lib seule, hors ligne, ~0,3 s) joue trois choses :

1. **un mutant par contrôle** — un cas où le contrôle doit s’allumer. Un contrôle retiré fait rougir son cas ; c’est vérifié à la main, hors de la CI : le contrôle de couverture (C3) retiré fait rougir les deux cas C3, le contrôle des verbes (C4 et C6) retiré fait rougir les deux cas C4 et C6, et les deux contrôles restitués rendent le banc vert ;
2. **deux ancrages sur le corpus réel** — la forme du CSV (BOM, 106 colonnes, 393 nœuds de la famille) et l’état de la couche transverse : elle porte **210 liens avant l’application, 60 après** ; tout autre nombre est un état nouveau, et le banc rougit en le nommant ;
3. **le câblage du plan, lu à travers `executer`** — deux cas apportés par la contre-revue de web2 (PR #2862, commentaire `8286926553`) : la cellule de l’autre bout d’une inversion **garde le lien qu’elle portait déjà**, et une inversion dont la cible **n’a pas de ligne dans le CSV est refusée** (sortie 2, aucun plan). Sans eux, deux lignes de l’outil se retiraient sans que le banc rougisse : le plan construit sur la seule famille (il effaçait alors un lien existant et se trompait sur `avant`, en sortie 0), et le refus « nœud absent » de C7.

Les six documents réels sont dans le dépôt — les trois derniers y entrent par ce PR, qui ferme #2859, #2860 et #2861 : le cas qui construit le plan sur eux **joue** désormais, et les **24 cas** du banc jouent tous (la CI compte les cas joués et plafonne les sautes : un banc vide rougit le job).

## 6. Ce que ce dossier ne prouve pas

- **Le plan n’est pas écrit dans le dépôt.** Il est régénérable à l’identique par la commande du §2 : un artefact dérivé ne se commite pas, il se rejoue.
- **Les six documents sont maintenant dans le dépôt** : les trois derniers y entrent par ce PR, qui ferme #2859, #2860 et #2861. La mesure du §4 est celle de ce rejeu — la commande du §2 joue sur `docs/taxonomy/` sans option, et c’est elle qui donne **44 garder, 149 retirer, 16 changer de verbe, 1 inverser le sens**, **166 opérations sur 169 cellules**, **60 liens sortants** après et une couche de **568 à 419**. Les chiffres restent **datés** : une tête de tranche qui change une table du §5 les déplace, et le banc les épingle en rougissant.
- **Les autres familles ne sont pas dans le plan.** « Insuffisance », « Erreur de raisonnement », « Erreur mathématique », « Obstruction » et « Influence » ont leurs verdicts dans leurs propres documents ; l’outil ne les lit pas encore, et leur ajout est un travail distinct (leurs tables n’ont pas toutes la même forme, et « Influence » a été relue deux fois).
- **Aucune écriture n’a été faite.** Le CSV n’a pas été modifié, les cartes mentales non plus ; le SHA-256 du §2 est celui de `origin/master` et le restera tant que personne n’y touche.

## 7. La suite

1. **les six tranches sont fusionnées** (#2856 à #2858 sur `master`, #2859 à #2861 par ce PR) : le plan se joue sur `docs/taxonomy/` ;
2. **la PR d’application**, après la fusion de #2852 : le CSV, puis les cartes mentales et les ontologies, avec une écriture exacte au bit près — la leçon de P24-200 ;
3. **l’instrument** gagne alors son dernier test : l’écriture sur une copie, avec la preuve que seuls les octets des cellules visées changent.

*po-2024*
