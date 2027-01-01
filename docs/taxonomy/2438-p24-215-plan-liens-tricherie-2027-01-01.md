# #2438 — P24-215 : le plan d’application des verdicts de la famille « Tricherie »

**Issue :** [#2438](https://github.com/ArgumentumGames/Argumentum/issues/2438) · **Grain :** P24-215 · **Lane :** po-2024 · **Date :** 2027-01-01
**Outil :** [`tools/2438-p24-215-plan-liens.py`](../../tools/2438-p24-215-plan-liens.py) · **Banc :** [`tools/test_2438-p24-215-plan-liens.py`](../../tools/test_2438-p24-215-plan-liens.py)

Les six tranches de la famille « Tricherie » (P24-183, #2856 à #2861) ont judge ses **210 liens sortants**, un par un, et chacune a pose ses verdicts dans un document. Ce dossier est le grain suivant : il ne relit pas les liens, il **transforme les six documents en un plan d’application** — une opération par lien juge, avec la cellule du CSV avant et après — et il **vérifie** ce plan contre le corpus avant de le produire.

## 1. Ce que ce grain fait, et ce qu’il ne fait pas

**Il fait :** lire les six documents de tranche, confronter leurs tables de verdicts à la couche `crossLink_*` du CSV des Sophismes, refuser toute incohérence, et produire le plan : 155 opérations sur 155 cellules.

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

## 3. Les six contrôles

L’outil ne produit un plan que si les six contrôles passent ; sinon il sort en **2** et nomme chaque anomalie. Ce sont eux qui font du plan une pièce vérifiable plutôt qu’une liste Typed.

| # | Contrôle | Ce qu’il refuse |
|---|---|---|
| **C1** | le §5 d’une tranche a autant de lignes que son titre en annonce, et les parts du §6.1 (compte **et** liste des n°) concordent avec la table | une tranche qui se contredit, un §6.1 recompté à la main |
| **C2** | chaque lien jugé existe dans le CSV, tel que le document le dit (source, verbe, cible) | un lien fantôme, un verbe faux, une cible déplacée |
| **C3** | l’union des six tranches est **exactement** la couche de la famille : aucun lien jugé deux fois, aucun lien non jugé | un lien oublié, un lien compté deux fois, un lien du corpus hors du champ |
| **C4** | chaque « changer le verbe » porte un verbe unique, déduit de la mention du §6.1 (`→ \`verbe\``), **confirmé par la raison** du §5, et différent du verbe d’origine | un changement de verbe muet, un changement qui ne change rien |
| **C5** | le nom porté par le document est le nom du nœud dans le CSV (`text_fr`), source et cible | un nœud déplacé, un nom renommé entre la lecture et l’écriture |
| **C6** | la cellule d’accueil ne porte pas déjà la cible | un changement qui créerait un doublon dans la colonne |

**C3 est le contrôle qui compte.** Il ne compare pas deux listes de nombres : il compare l’ensemble des liens jugés à l’ensemble des liens que le CSV porte, dans les deux sens. C’est lui qui fait passer le chiffre « 210 liens » du statut de somme arithmétique à celui de fait mesuré, et qui garantit qu’aucune tranche n’a laissé un lien de côté.

## 4. Les chiffres de la famille, mesurés

Les six tranches, lues dans leurs documents et confrontées au CSV :

| Tranche | Liens | Garder | Retirer | Changer le verbe | Document |
|---|---:|---:|---:|---:|---|
| `6.1` | 45 | 16 | 29 | 0 | [`2438-pilote-liens-transverses-tricherie-6-1-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-1-2027-01-01.md) |
| `6.2` | 34 | 12 | 22 | 0 | [`2438-pilote-liens-transverses-tricherie-6-2-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-2-2027-01-01.md) |
| `6.3.1.1` | 40 | 1 | 38 | 1 | [`2438-pilote-liens-transverses-tricherie-6-3-1-1-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-3-1-1-2027-01-01.md) |
| `6.3.1.2` | 41 | 9 | 29 | 3 | [`2438-pilote-liens-transverses-tricherie-6-3-1-2-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-3-1-2-2027-01-01.md) |
| `6.3.2` | 26 | 5 | 18 | 3 | [`2438-pilote-liens-transverses-tricherie-6-3-2-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-3-2-2027-01-01.md) |
| `6.3.3` | 24 | 12 | 6 | 6 | [`2438-pilote-liens-transverses-tricherie-6-3-3-2027-01-01`](2438-pilote-liens-transverses-tricherie-6-3-3-2027-01-01.md) |
| **famille** | **210** | **55** | **142** | **13** | six documents |

Ces six lignes concordent avec le §6.1 de chaque document : C1 le vérifie à chaque exécution, et le banc a son mutant pour ce contrôle.

**Les opérations du plan :**

| Mesure | Valeur | Nature |
|---|---:|---|
| opérations (retraits + changements de verbe) | **155** | mesuré |
| dont retraits | 142 | mesuré |
| dont changements de verbe | 13 | mesuré |
| nouveaux verbes : `est apparenté à` / `inverse` | 12 / 1 | mesuré |
| nœuds sources touchés | 131 | mesuré |
| cellules du CSV visées | 155 | mesuré |
| colonnes touchées : `Leverages` / `Allows` / `IsRelatedTo` / `Opposes` / `PredatesOn` | 100 / 31 / 21 / 2 / 1 | mesuré |
| liens sortants de la famille après application | 68 | dérivé (210 − 142) |

Le **geste** que le plan décrit, en deux formes :

- **retirer** — la cible quitte la cellule du verbe d’origine ; si la cellule se vide, elle devient vide ;
- **changer le verbe** — la cible quitte la cellule du verbe d’origine et **rejoint** la cellule du nouveau verbe, **classée par chemin** (la convention du corpus : les 36 cellules multi-cibles sont toutes triées, mesuré).

Un exemple, pris dans le plan :

```
source 6.3.2.1.1.2  crossLink_Opposes   6.3.2.1.1.1   ->  crossLink_Inverts
        crossLink_Opposes   avant : 6.3.2.1.1.1        apres : (vide)
        crossLink_Inverts   avant : 6.3.2.1.1.3        apres : 6.3.2.1.1.1;6.3.2.1.1.3
```

## 5. Le banc, et ce qu’il prouve

Le banc ([`tools/test_2438-p24-215-plan-liens.py`](../../tools/test_2438-p24-215-plan-liens.py), 19 cas, std-lib seule, hors ligne, ~0,3 s) joue deux choses :

1. **un mutant par contrôle** — un cas où le contrôle doit s’allumer. Un contrôle retiré fait rougir son cas ; c’est vérifié à la main, hors de la CI : le contrôle de couverture (C3) retiré fait rougir les deux cas C3, le contrôle des verbes (C4 et C6) retiré fait rougir les deux cas C4 et C6, et les deux contrôles restitués rendent le banc vert ;
2. **deux ancrages sur le corpus réel** — la forme du CSV (BOM, 106 colonnes, 393 nœuds de la famille) et l’état de la couche transverse : elle porte **210 liens avant l’application, 68 après** ; tout autre nombre est un état nouveau, et le banc rougit en le nommant.

Un troisième cas joue le plan sur les **six documents réels** quand ils sont dans le dépôt ; il **saute** tant que les six tranches ne sont pas fusionnées (les 18 autres cas jouent toujours, et la CI compte les cas joués : un banc vide rougit le job).

## 6. Ce que ce dossier ne prouve pas

- **Le plan n’est pas écrit dans le dépôt.** Il est régénérable à l’identique par la commande du §2 : un artefact dérivé ne se commite pas, il se rejoue.
- **Les six documents n’étaient pas dans le dépôt au moment de la mesure.** Ils sont dans six PR ouvertes (#2856 à #2861) ; la mesure ci-dessus a été faite sur les têtes de ces PR, extraites dans un répertoire de travail, jamais sur `master`. Dès leur fusion, la commande du §2 jouera sur `docs/taxonomy/` sans option.
- **Les autres familles ne sont pas dans le plan.** « Insuffisance », « Erreur de raisonnement », « Erreur mathématique », « Obstruction » et « Influence » ont leurs verdicts dans leurs propres documents ; l’outil ne les lit pas encore, et leur ajout est un travail distinct (leurs tables n’ont pas toutes la même forme, et « Influence » a été relue deux fois).
- **Aucune écriture n’a été faite.** Le CSV n’a pas été modifié, les cartes mentales non plus ; le SHA-256 du §2 est celui de `origin/master` et le restera tant que personne n’y touche.

## 7. La suite

1. **fusionner les six tranches** (#2856 à #2861) : le plan se joue alors sur `docs/taxonomy/` ;
2. **la PR d’application**, après la fusion de #2852 : le CSV, puis les cartes mentales et les ontologies, avec une écriture exacte au bit près — la leçon de P24-200 ;
3. **l’instrument** gagne alors son dernier test : l’écriture sur une copie, avec la preuve que seuls les octets des cellules visées changent.

*po-2024*
