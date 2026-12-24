# #2539 — grammaire des liens transverses : propriétés, obstructions, témoins

**Issue :** [#2539](https://github.com/ArgumentumGames/Argumentum/issues/2539) · **Lane :** po-2024 · **Date :** 2026-12-15
**Base mesurée :** `master` `0f6c5851` (`0f6c58513e3044f39aa6fc4798445eb953bb40ac`) · **Statut :** document de référence, lecture seule — **aucune cellule du CSV n'est modifiée**.
**Instrument :** [`tools/2539-crosslink-grammar-witnesses.py`](../../tools/2539-crosslink-grammar-witnesses.py) — bibliothèque standard seulement, lecture seule ; `--self-test` vert.
**Définitions :** celles validées par l'owner le 06/12/2026, reprises mot pour mot du [pilote #2438](2438-pilote-liens-transverses-abus-de-langage-2026-12-05.md) §3 — ce document ne propose aucun changement de leur sens.
**Contre-revue :** faite par `po-2023` le 16/12/2026 en deux passes, sur cas fabriqués puis rejouée sur la couche (§11) : sur la tête `7d078385` (dashboard workspace, 09:40Z), deux angles morts de l'instrument — `O-ANC-T` omettait `parent>enfant` et `enfant>parent`, et `q_composition` éliminait l'inverse lorsque deux verbes symétriques distincts sont ordonnés ; sur la tête `c74ae1fe` (dashboard 10:25Z), un cas voisin — deux `Inverts` symétriques 1–2–3 et un raccourci dirigé `Leverages` 3→1, dont `q_composition` ne restituait aucune attestation `Inverts/Inverts/Leverages`. Les deux corrections sont dans cette révision ; la ligne `dd` du README est reconstruite par le générateur et comparée par son `--check`. Puis réserve d'`ai-01` le 17/12/2026 (commentaire de #2619, 04:38Z) sur la tête `3298cc5a` : la mesure de contrôle des Vertus (§10) résolvait `Opposes` sur les chemins de vertus, alors que ce verbe y est inter-jeux — elle en tirait 7 liens internes et 436 « cibles non résolues » qui n'existent pas. Corrigée dans cette révision (§10, §11). Contre-revue de la tête corrigée à faire.

## 1. Ce que ce document fait, et ce qu'il ne fait pas

**Il fait :**

1. il fixe, pour chacun des **huit verbes** de la couche, ses **propriétés candidates** — symétrie, inverse, transitivité, composition — et leur **statut** selon la règle d'admission de CoursIA #12204 (§3) ;
2. il porte, pour chaque propriété **admise**, sa **requête**, son **compte mesuré**, sa **condition de rétrogradation** et ses **témoins** nommés (§5) ;
3. il liste les **obstructions** de la couche, chacune avec ses liens violants dans **tout** le CSV des sophismes (§6) ;
4. il nomme la **file d'attente** — les propriétés attestées une fois, hors grammaire — et les propriétés **non observables** (§7) ;
5. il mesure la couche des **Vertus** avec le même instrument, hors périmètre, sans interprétation — pour ses liens internes seulement : `Opposes` y est une relation inter-jeux, tenue hors de la mesure (§10).

**Il ne fait pas :**

- il ne change **aucune** cellule des CSV (ni Fallacies, ni Virtues) ;
- il ne porte pas le **contrôle mécanique** : c'est le livrable 2 de #2539, grain séparé, après la fusion de ce document ;
- il ne tranche pas la **confluence des nœuds homonymes** : décision de l'owner, nommée au pilote §6.2 (grain séparé) ;
- il ne rend **aucun verdict** sur un lien : les obstructions sont des listes à relire, les lettres des propositions (§6.8, §6.3) ;
- il ne change pas le **sens des verbes** validé le 06/12 et n'ajoute aucun verbe.

## 2. La couche mesurée

Un **lien** est une entrée non vide d'une cellule `crossLink_*` ; une cellule porte plusieurs cibles séparées par `;` ; une cible est le `path` taxonomique. L'instrument lit la couche **comme le résolveur** (`CrossLinkResolver`) : découpage sur `;`, rognage des jetons, cible résolue sur `path` (la première occurrence gagne), cible inconnue écartée, lien sur soi écarté. Les quatre verbes symétriques sont lus comme l'émetteur OWL les écrit — l'arête porte dans les deux sens — sans qu'un second côté soit stocké.

| grandeur | mesure |
|---|---:|
| nœuds (`path` distincts) | 1408 |
| cartes (colonne `carte` non vide) | 175 |
| liens résolus | 568 |
| cibles non résolues (`C-NR`) | 0 |
| liens sur soi (`C-SOI`) | 0 |
| cibles répétées dans une cellule (`C-DUP`) | 0 |
| anomalies de `path` | 0 |

| verbe | colonne | libellé carte | direction (code) | liens | sources | source carte | cible carte |
|---|---|---|---|---:|---:|---:|---:|
| `PredatesOn` | `crossLink_PredatesOn` | précède | dirigé | 31 | 31 | 5 | 1 |
| `Denounces` | `crossLink_Denounces` | dénonce | dirigé | 9 | 9 | 1 | 1 |
| `Leverages` | `crossLink_Leverages` | exploite | dirigé | 314 | 286 | 2 | 44 |
| `Allows` | `crossLink_Allows` | permet | dirigé | 60 | 56 | 0 | 8 |
| `Opposes` | `crossLink_Opposes` | s’oppose à | symétrique | 25 | 23 | 0 | 2 |
| `Inverts` | `crossLink_Inverts` | inverse | symétrique | 41 | 41 | 1 | 5 |
| `Mirrors` | `crossLink_Mirrors` | reflète | symétrique | 1 | 1 | 0 | 1 |
| `IsRelatedTo` | `crossLink_IsRelatedTo` | est apparenté à | symétrique | 87 | 83 | 3 | 39 |
| **total** | | | | **568** | — | — | — |

Les trois zéros de la couche (cibles non résolues, liens sur soi, cibles répétées) sont une **absence mesurée** : le corpus fabriqué de `--self-test` en plante un cas de chaque et l'instrument les voit (§3). `O-ANC-T` mesuré sur 568 liens : 0 lien entre un ancêtre et son descendant, tous verbes, somme des quatre types de la lignée (parent>enfant 0 · enfant>parent 0 · ancêtre>descendant 0 · descendant>ancêtre 0).

La **hiérarchie** des extrémités (frères, hors hiérarchie) est donnée par verbe au §4 (`C-HIE`). La règle #1247 interdit les verbes de ressemblance entre frères : mesuré, `P-FRE` = 0 (§6.9).

## 3. La règle d'admission (CoursIA #12204), telle que l'instrument l'applique

Une **propriété candidate** est une loi universelle sur les liens d'un verbe ou d'un couple de verbes (colonne *énoncé* des tables). Une **attestation** est un cas où elle est observée dans la couche ; une **exception**, un cas où elle est violée.

**Admission.** Une propriété est **admise** si elle est attestée **au moins deux fois à des endroits indépendants** et n'a **aucune** exception mesurée :

- **endroit indépendant** : deux attestations le sont quand elles ne partagent **aucun nœud**. Pour `SYM-V` et `CROISE-V-W`, une attestation est une **paire** {a, b} ; pour `TR-V` et `K-V-W-X`, une **chaîne** de trois nœuds {a, b, c}. La convention est de l'instrument, elle est énoncée pour être révisable ;
- **lieux** : plus grande famille d'attestations deux à deux disjointes (exact jusqu'à 24 attestations ; au-delà, borne inférieure gloutonne, dite telle quelle — non atteinte ici : le plus grand compte est 22 attestations) ;
- **rétrogradation** : chaque propriété porte la **condition** qui la fait sortir de la grammaire ; une exception mesurée la remplit, la propriété est alors **réfutée sur la couche** et n'entre pas dans la grammaire.

| statut | condition | ce qu'il dit |
|---|---|---|
| **admise** | ≥ 2 attestations à des lieux indépendants, 0 exception | entre dans la grammaire |
| **file d'attente** | attestée, mais en un seul lieu ; 0 exception | hors grammaire tant qu'un second lieu indépendant n'est pas observé |
| **réfutée sur la couche** | ≥ 1 exception mesurée | sa condition de rétrogradation est déjà remplie : hors grammaire |
| **non observable** | 0 attestation, 0 exception | la couche n'offre aucun cas ; hors grammaire par absence, pas par réfutation |

| famille de loi | attestation | requête | exception |
|---|---|---|---|
| `SYM-V` — le retour d'un lien symétrique, quand il est stocké, l'est sous le même verbe | une paire réciproque au même verbe | `S-R` | `S-D` (retour sous un autre verbe symétrique) |
| `CROISE-V-W` — V et W sur une même paire sont toujours croisés, jamais le même sens | une paire portant V dans un sens et W dans l'autre | `I-VW` (sens opposés) | `P-SD` (les deux dans le même sens) |
| `TR-V` — V est transitif : une chaîne de deux liens a son raccourci | une chaîne `a —V→ b —V→ c` dont le lien `a —V→ c` existe | `T-F` | `T-O` (chaîne ouverte) |
| `K-V-W-X` — V puis W : l'extrémité est liée par X | une chaîne `a —V→ b —W→ c` dont `a —X→ c` existe | `K-VWX` | `K-VW` moins `K-VWX` |

**Témoin.** Un témoin est une **requête** plus le **compte qu'elle rend sur le CSV**. Chaque requête du `--self-test` porte un **double témoin** : un cas planté qu'elle doit voir (un 1) et le même corpus sans lien où elle doit rendre 0 — un 0 n'est une absence que si l'instrument pouvait voir un 1. Le self-test de l'instrument est vert (26 valeurs attendues, 31 identités, 16 requêtes à double témoin).

## 4. Les huit verbes, leurs propriétés candidates et leur statut

Ordre des définitions : celui du pilote §3.1–§3.8. Chaque définition est **reprise mot pour mot** du pilote ; la candidate listée est celle que mesure la couche.

| verbe | libellé | direction (code) | candidates | admises | file d'attente | réfutées | non observables |
|---|---|---|---:|---:|---:|---:|---:|
| `PredatesOn` | précède | dirigé | 3 | 2 | 0 | 0 | 1 |
| `Denounces` | dénonce | dirigé | 2 | 0 | 1 | 0 | 1 |
| `Leverages` | exploite | dirigé | 25 | 2 | 1 | 22 | 0 |
| `Allows` | permet | dirigé | 8 | 2 | 0 | 6 | 0 |
| `Opposes` | s’oppose à | symétrique | 8 | 0 | 0 | 8 | 0 |
| `Inverts` | inverse | symétrique | 10 | 0 | 0 | 10 | 0 |
| `Mirrors` | reflète | symétrique | 2 | 0 | 0 | 0 | 2 |
| `IsRelatedTo` | est apparenté à | symétrique | 7 | 0 | 0 | 7 | 0 |

Une loi qui porte sur deux verbes (croisement `CROISE-V-W`, composition `K-V-W-X`) est comptée dans chacune des deux lignes : la colonne `candidates` s'additionne donc à 65, pour 38 propriétés distinctes.

### 4.1 `précède` (`PredatesOn`) — dirigé

**Sens (§3.1 du pilote, validé le 06/12).** La source est attestée **avant** la cible, et la cible hérite de son schéma ou y répond. L'épreuve : nommer la date ou l'attribution qui établit l'ordre. Ce que le verbe ne dit pas : une simple proximité, ni une identité de nom.

**Sur la couche.** 31 liens · 31 sources · source carte 5 · cible carte 1 · hiérarchie : frères 4 · hors hiérarchie 27.

**Retour mesuré.** `S-R` 0 lien(s) (0 paire(s) — obstruction `O-ALT`, §6.2) · `I-VW` sortants (`V/W`) : `PredatesOn/Allows` 3 · `PredatesOn/IsRelatedTo` 8 · `PredatesOn/Leverages` 3 ; entrants (`W/V`) : `Allows/PredatesOn` 3 · `IsRelatedTo/PredatesOn` 8 · `Leverages/PredatesOn` 3.

**Propriétés candidates** (`A-LOI`) :

| axe | loi | énoncé | attestations | lieux | exceptions | statut | rétrogradation |
|---|---|---|---:|---:|---:|---|---|
| inverse (croisement) | `CROISE-PredatesOn-Allows` | « précède » et « permet » sur une même paire sont toujours croisés, jamais le même sens | 3 | 3 | 0 | **admise** | les deux verbes stockés dans le même sens sur une paire (P-SD) |
| inverse (croisement) | `CROISE-PredatesOn-Leverages` | « précède » et « exploite » sur une même paire sont toujours croisés, jamais le même sens | 3 | 3 | 0 | **admise** | les deux verbes stockés dans le même sens sur une paire (P-SD) |
| transitivité | `TR-PredatesOn` | « précède » est transitif : une chaîne de deux liens a son raccourci | 0 | 0 | 0 | **non observable** | une chaîne de deux liens sans son raccourci (T-O) |

**Témoins** : §5.2 (`CROISE-PredatesOn-Allows`) · §5.3 (`CROISE-PredatesOn-Leverages`).

**Les quatre axes.**

- **Symétrie** — dirigé par le code : aucune candidate de symétrie ; un retour stocké au même verbe serait un aller-retour (`S-R`, obstruction `O-ALT`) : 0 lien(s), 0 paire(s).
- **Inverse** — aucun inverse déclaré (le code n'émet ni `owl:inverseOf` ni verbe inverse) ; retours sous un autre verbe (`I-VW`) : sortants (`V/W`) : `PredatesOn/Allows` 3 · `PredatesOn/IsRelatedTo` 8 · `PredatesOn/Leverages` 3 ; entrants (`W/V`) : `Allows/PredatesOn` 3 · `IsRelatedTo/PredatesOn` 8 · `Leverages/PredatesOn` 3 ; candidats de croisement : `CROISE-PredatesOn-Allows` **admise** · `CROISE-PredatesOn-Leverages` **admise**.
- **Transitivité** — `TR-PredatesOn` : **non observable** (attestations 0 · lieux 0 · exceptions 0).
- **Composition** — 38 chaîne(s) `K-VW` impliquant le verbe, aucune fermée par un X : aucune candidate.

### 4.2 `dénonce` (`Denounces`) — dirigé

**Sens (§3.2 du pilote, validé le 06/12).** Le geste de la source **consiste à dénoncer** la cible — l'accuser d'être un défaut, souvent à tort. L'épreuve : la source peut-elle se paraphraser « vous reprochez à votre adversaire de… » ? Ce que le verbe ne dit pas : que la source *est* le procédé (elle le vise), ni une duplication.

**Sur la couche.** 9 liens · 9 sources · source carte 1 · cible carte 1 · hiérarchie : hors hiérarchie 9.

**Retour mesuré.** `S-R` 0 lien(s) (0 paire(s) — obstruction `O-ALT`, §6.2) · `I-VW` sortants (`V/W`) : aucun ; entrants (`W/V`) : aucun.

**Propriétés candidates** (`A-LOI`) :

| axe | loi | énoncé | attestations | lieux | exceptions | statut | rétrogradation |
|---|---|---|---:|---:|---:|---|---|
| transitivité | `TR-Denounces` | « dénonce » est transitif : une chaîne de deux liens a son raccourci | 0 | 0 | 0 | **non observable** | une chaîne de deux liens sans son raccourci (T-O) |
| composition | `K-Leverages-Denounces-Leverages` | « exploite » puis « dénonce » : l’extrémité est liée par « exploite » | 1 | 1 | 0 | **file d'attente** | une chaîne « exploite » puis « dénonce » dont l’extrémité n’est pas liée par « exploite » |

**Les quatre axes.**

- **Symétrie** — dirigé par le code : aucune candidate de symétrie ; un retour stocké au même verbe serait un aller-retour (`S-R`, obstruction `O-ALT`) : 0 lien(s), 0 paire(s).
- **Inverse** — aucun inverse déclaré (le code n'émet ni `owl:inverseOf` ni verbe inverse) ; retours sous un autre verbe (`I-VW`) : sortants (`V/W`) : aucun ; entrants (`W/V`) : aucun ; candidats de croisement : aucun.
- **Transitivité** — `TR-Denounces` : **non observable** (attestations 0 · lieux 0 · exceptions 0).
- **Composition** — 5 chaîne(s) `K-VW` impliquant le verbe ; candidats : `K-Leverages-Denounces-Leverages` **file d'attente**.

### 4.3 `exploite` (`Leverages`) — dirigé

**Sens (§3.3 du pilote, validé le 06/12).** Le procédé de la source **utilise la cible comme levier** : il ne fonctionne pas sans elle, alors que la cible peut exister sans lui. L'épreuve : retirer la cible et demander si la source perd son mécanisme.

**Sur la couche.** 314 liens · 286 sources · source carte 2 · cible carte 44 · hiérarchie : frères 197 · hors hiérarchie 117.

**Retour mesuré.** `S-R` 20 lien(s) (10 paire(s) — obstruction `O-ALT`, §6.2) · `I-VW` sortants (`V/W`) : `Leverages/Allows` 22 · `Leverages/Inverts` 1 · `Leverages/PredatesOn` 3 ; entrants (`W/V`) : `Allows/Leverages` 22 · `Inverts/Leverages` 1 · `PredatesOn/Leverages` 3.

**Propriétés candidates** (`A-LOI`) :

| axe | loi | énoncé | attestations | lieux | exceptions | statut | rétrogradation |
|---|---|---|---:|---:|---:|---|---|
| inverse (croisement) | `CROISE-Leverages-Allows` | « exploite » et « permet » sur une même paire sont toujours croisés, jamais le même sens | 22 | 20 | 0 | **admise** | les deux verbes stockés dans le même sens sur une paire (P-SD) |
| inverse (croisement) | `CROISE-PredatesOn-Leverages` | « précède » et « exploite » sur une même paire sont toujours croisés, jamais le même sens | 3 | 3 | 0 | **admise** | les deux verbes stockés dans le même sens sur une paire (P-SD) |
| transitivité | `TR-Leverages` | « exploite » est transitif : une chaîne de deux liens a son raccourci | 4 | 4 | 34 | **réfutée sur la couche** | une chaîne de deux liens sans son raccourci (T-O) |
| composition | `K-Allows-Leverages-Allows` | « permet » puis « exploite » : l’extrémité est liée par « permet » | 3 | 3 | 9 | **réfutée sur la couche** | une chaîne « permet » puis « exploite » dont l’extrémité n’est pas liée par « permet » |
| composition | `K-Allows-Leverages-Leverages` | « permet » puis « exploite » : l’extrémité est liée par « exploite » | 2 | 2 | 10 | **réfutée sur la couche** | une chaîne « permet » puis « exploite » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Inverts-Inverts-Leverages` | « inverse » puis « inverse » : l’extrémité est liée par « exploite » | 3 | 2 | 1 | **réfutée sur la couche** | une chaîne « inverse » puis « inverse » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Inverts-Leverages-Inverts` | « inverse » puis « exploite » : l’extrémité est liée par « inverse » | 3 | 2 | 5 | **réfutée sur la couche** | une chaîne « inverse » puis « exploite » dont l’extrémité n’est pas liée par « inverse » |
| composition | `K-Inverts-Leverages-Leverages` | « inverse » puis « exploite » : l’extrémité est liée par « exploite » | 2 | 1 | 6 | **réfutée sur la couche** | une chaîne « inverse » puis « exploite » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Inverts-Leverages-Opposes` | « inverse » puis « exploite » : l’extrémité est liée par « s’oppose à » | 1 | 1 | 7 | **réfutée sur la couche** | une chaîne « inverse » puis « exploite » dont l’extrémité n’est pas liée par « s’oppose à » |
| composition | `K-Inverts-Opposes-Leverages` | « inverse » puis « s’oppose à » : l’extrémité est liée par « exploite » | 1 | 1 | 5 | **réfutée sur la couche** | une chaîne « inverse » puis « s’oppose à » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-IsRelatedTo-IsRelatedTo-Leverages` | « est apparenté à » puis « est apparenté à » : l’extrémité est liée par « exploite » | 1 | 1 | 83 | **réfutée sur la couche** | une chaîne « est apparenté à » puis « est apparenté à » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-IsRelatedTo-Leverages-IsRelatedTo` | « est apparenté à » puis « exploite » : l’extrémité est liée par « est apparenté à » | 1 | 1 | 28 | **réfutée sur la couche** | une chaîne « est apparenté à » puis « exploite » dont l’extrémité n’est pas liée par « est apparenté à » |
| composition | `K-Leverages-Allows-Allows` | « exploite » puis « permet » : l’extrémité est liée par « permet » | 3 | 2 | 17 | **réfutée sur la couche** | une chaîne « exploite » puis « permet » dont l’extrémité n’est pas liée par « permet » |
| composition | `K-Leverages-Allows-Leverages` | « exploite » puis « permet » : l’extrémité est liée par « exploite » | 1 | 1 | 19 | **réfutée sur la couche** | une chaîne « exploite » puis « permet » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Leverages-Denounces-Leverages` | « exploite » puis « dénonce » : l’extrémité est liée par « exploite » | 1 | 1 | 0 | **file d'attente** | une chaîne « exploite » puis « dénonce » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Leverages-Inverts-Inverts` | « exploite » puis « inverse » : l’extrémité est liée par « inverse » | 3 | 2 | 6 | **réfutée sur la couche** | une chaîne « exploite » puis « inverse » dont l’extrémité n’est pas liée par « inverse » |
| composition | `K-Leverages-Inverts-Leverages` | « exploite » puis « inverse » : l’extrémité est liée par « exploite » | 2 | 1 | 7 | **réfutée sur la couche** | une chaîne « exploite » puis « inverse » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Leverages-IsRelatedTo-IsRelatedTo` | « exploite » puis « est apparenté à » : l’extrémité est liée par « est apparenté à » | 1 | 1 | 76 | **réfutée sur la couche** | une chaîne « exploite » puis « est apparenté à » dont l’extrémité n’est pas liée par « est apparenté à » |
| composition | `K-Leverages-IsRelatedTo-Leverages` | « exploite » puis « est apparenté à » : l’extrémité est liée par « exploite » | 2 | 1 | 75 | **réfutée sur la couche** | une chaîne « exploite » puis « est apparenté à » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Leverages-Leverages-IsRelatedTo` | « exploite » puis « exploite » : l’extrémité est liée par « est apparenté à » | 1 | 1 | 37 | **réfutée sur la couche** | une chaîne « exploite » puis « exploite » dont l’extrémité n’est pas liée par « est apparenté à » |
| composition | `K-Leverages-Leverages-Leverages` | « exploite » puis « exploite » : l’extrémité est liée par « exploite » | 4 | 4 | 34 | **réfutée sur la couche** | une chaîne « exploite » puis « exploite » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Leverages-Opposes-Inverts` | « exploite » puis « s’oppose à » : l’extrémité est liée par « inverse » | 1 | 1 | 2 | **réfutée sur la couche** | une chaîne « exploite » puis « s’oppose à » dont l’extrémité n’est pas liée par « inverse » |
| composition | `K-Leverages-Opposes-Opposes` | « exploite » puis « s’oppose à » : l’extrémité est liée par « s’oppose à » | 1 | 1 | 2 | **réfutée sur la couche** | une chaîne « exploite » puis « s’oppose à » dont l’extrémité n’est pas liée par « s’oppose à » |
| composition | `K-Opposes-Leverages-Opposes` | « s’oppose à » puis « exploite » : l’extrémité est liée par « s’oppose à » | 1 | 1 | 1 | **réfutée sur la couche** | une chaîne « s’oppose à » puis « exploite » dont l’extrémité n’est pas liée par « s’oppose à » |
| composition | `K-Opposes-Opposes-Leverages` | « s’oppose à » puis « s’oppose à » : l’extrémité est liée par « exploite » | 1 | 1 | 7 | **réfutée sur la couche** | une chaîne « s’oppose à » puis « s’oppose à » dont l’extrémité n’est pas liée par « exploite » |

**Témoins** : §5.1 (`CROISE-Leverages-Allows`) · §5.3 (`CROISE-PredatesOn-Leverages`).

**Les quatre axes.**

- **Symétrie** — dirigé par le code : aucune candidate de symétrie ; un retour stocké au même verbe serait un aller-retour (`S-R`, obstruction `O-ALT`) : 20 lien(s), 10 paire(s).
- **Inverse** — aucun inverse déclaré (le code n'émet ni `owl:inverseOf` ni verbe inverse) ; retours sous un autre verbe (`I-VW`) : sortants (`V/W`) : `Leverages/Allows` 22 · `Leverages/Inverts` 1 · `Leverages/PredatesOn` 3 ; entrants (`W/V`) : `Allows/Leverages` 22 · `Inverts/Leverages` 1 · `PredatesOn/Leverages` 3 ; candidats de croisement : `CROISE-Leverages-Allows` **admise** · `CROISE-PredatesOn-Leverages` **admise**.
- **Transitivité** — `TR-Leverages` : **réfutée sur la couche** (attestations 4 · lieux 4 · exceptions 34).
- **Composition** — 221 chaîne(s) `K-VW` impliquant le verbe ; candidats : `K-Allows-Leverages-Allows` **réfutée sur la couche** · `K-Allows-Leverages-Leverages` **réfutée sur la couche** · `K-Inverts-Inverts-Leverages` **réfutée sur la couche** · `K-Inverts-Leverages-Inverts` **réfutée sur la couche** · `K-Inverts-Leverages-Leverages` **réfutée sur la couche** · `K-Inverts-Leverages-Opposes` **réfutée sur la couche** · `K-Inverts-Opposes-Leverages` **réfutée sur la couche** · `K-IsRelatedTo-IsRelatedTo-Leverages` **réfutée sur la couche** · `K-IsRelatedTo-Leverages-IsRelatedTo` **réfutée sur la couche** · `K-Leverages-Allows-Allows` **réfutée sur la couche** · `K-Leverages-Allows-Leverages` **réfutée sur la couche** · `K-Leverages-Denounces-Leverages` **file d'attente** · `K-Leverages-Inverts-Inverts` **réfutée sur la couche** · `K-Leverages-Inverts-Leverages` **réfutée sur la couche** · `K-Leverages-IsRelatedTo-IsRelatedTo` **réfutée sur la couche** · `K-Leverages-IsRelatedTo-Leverages` **réfutée sur la couche** · `K-Leverages-Leverages-IsRelatedTo` **réfutée sur la couche** · `K-Leverages-Leverages-Leverages` **réfutée sur la couche** · `K-Leverages-Opposes-Inverts` **réfutée sur la couche** · `K-Leverages-Opposes-Opposes` **réfutée sur la couche** · `K-Opposes-Leverages-Opposes` **réfutée sur la couche** · `K-Opposes-Opposes-Leverages` **réfutée sur la couche**.

### 4.4 `permet` (`Allows`) — dirigé

**Sens (§3.4 du pilote, validé le 06/12).** La source **ouvre la possibilité** de la cible : une fois le geste de la source fait, la cible devient disponible. L'épreuve : la réciproque doit être fausse (la cible peut se produire sans la source). Ce que le verbe ne dit pas : une simple coexistence, ni une identité.

**Sur la couche.** 60 liens · 56 sources · source carte 0 · cible carte 8 · hiérarchie : frères 50 · hors hiérarchie 10.

**Retour mesuré.** `S-R` 0 lien(s) (0 paire(s) — obstruction `O-ALT`, §6.2) · `I-VW` sortants (`V/W`) : `Allows/Inverts` 1 · `Allows/Leverages` 22 · `Allows/PredatesOn` 3 ; entrants (`W/V`) : `Inverts/Allows` 1 · `Leverages/Allows` 22 · `PredatesOn/Allows` 3.

**Propriétés candidates** (`A-LOI`) :

| axe | loi | énoncé | attestations | lieux | exceptions | statut | rétrogradation |
|---|---|---|---:|---:|---:|---|---|
| inverse (croisement) | `CROISE-Leverages-Allows` | « exploite » et « permet » sur une même paire sont toujours croisés, jamais le même sens | 22 | 20 | 0 | **admise** | les deux verbes stockés dans le même sens sur une paire (P-SD) |
| inverse (croisement) | `CROISE-PredatesOn-Allows` | « précède » et « permet » sur une même paire sont toujours croisés, jamais le même sens | 3 | 3 | 0 | **admise** | les deux verbes stockés dans le même sens sur une paire (P-SD) |
| transitivité | `TR-Allows` | « permet » est transitif : une chaîne de deux liens a son raccourci | 3 | 2 | 2 | **réfutée sur la couche** | une chaîne de deux liens sans son raccourci (T-O) |
| composition | `K-Allows-Allows-Allows` | « permet » puis « permet » : l’extrémité est liée par « permet » | 3 | 2 | 2 | **réfutée sur la couche** | une chaîne « permet » puis « permet » dont l’extrémité n’est pas liée par « permet » |
| composition | `K-Allows-Leverages-Allows` | « permet » puis « exploite » : l’extrémité est liée par « permet » | 3 | 3 | 9 | **réfutée sur la couche** | une chaîne « permet » puis « exploite » dont l’extrémité n’est pas liée par « permet » |
| composition | `K-Allows-Leverages-Leverages` | « permet » puis « exploite » : l’extrémité est liée par « exploite » | 2 | 2 | 10 | **réfutée sur la couche** | une chaîne « permet » puis « exploite » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Leverages-Allows-Allows` | « exploite » puis « permet » : l’extrémité est liée par « permet » | 3 | 2 | 17 | **réfutée sur la couche** | une chaîne « exploite » puis « permet » dont l’extrémité n’est pas liée par « permet » |
| composition | `K-Leverages-Allows-Leverages` | « exploite » puis « permet » : l’extrémité est liée par « exploite » | 1 | 1 | 19 | **réfutée sur la couche** | une chaîne « exploite » puis « permet » dont l’extrémité n’est pas liée par « exploite » |

**Témoins** : §5.1 (`CROISE-Leverages-Allows`) · §5.2 (`CROISE-PredatesOn-Allows`).

**Les quatre axes.**

- **Symétrie** — dirigé par le code : aucune candidate de symétrie ; un retour stocké au même verbe serait un aller-retour (`S-R`, obstruction `O-ALT`) : 0 lien(s), 0 paire(s).
- **Inverse** — aucun inverse déclaré (le code n'émet ni `owl:inverseOf` ni verbe inverse) ; retours sous un autre verbe (`I-VW`) : sortants (`V/W`) : `Allows/Inverts` 1 · `Allows/Leverages` 22 · `Allows/PredatesOn` 3 ; entrants (`W/V`) : `Inverts/Allows` 1 · `Leverages/Allows` 22 · `PredatesOn/Allows` 3 ; candidats de croisement : `CROISE-Leverages-Allows` **admise** · `CROISE-PredatesOn-Allows` **admise**.
- **Transitivité** — `TR-Allows` : **réfutée sur la couche** (attestations 3 · lieux 2 · exceptions 2).
- **Composition** — 60 chaîne(s) `K-VW` impliquant le verbe ; candidats : `K-Allows-Allows-Allows` **réfutée sur la couche** · `K-Allows-Leverages-Allows` **réfutée sur la couche** · `K-Allows-Leverages-Leverages` **réfutée sur la couche** · `K-Leverages-Allows-Allows` **réfutée sur la couche** · `K-Leverages-Allows-Leverages` **réfutée sur la couche**.

### 4.5 `s’oppose à` (`Opposes`) — symétrique

**Sens (§3.5 du pilote, validé le 06/12).** Les deux thèses sont **incompatibles** : soutenir l'une, c'est répondre à l'autre. L'épreuve : peut-on tenir les deux à la fois ? Si oui, ce n'est pas une opposition.

**Sur la couche.** 25 liens · 23 sources · source carte 0 · cible carte 2 · hiérarchie : frères 22 · hors hiérarchie 3.

**Retour mesuré.** `S-R` 12 lien(s) (6 paire(s)) · `S-1` 10 lien(s) sans retour · `S-D` 3 lien(s) sur une paire à deux symétriques.

**Propriétés candidates** (`A-LOI`) :

| axe | loi | énoncé | attestations | lieux | exceptions | statut | rétrogradation |
|---|---|---|---:|---:|---:|---|---|
| symétrie | `SYM-Opposes` | le retour d’un lien « s’oppose à », quand il est stocké, l’est sous « s’oppose à » | 6 | 5 | 3 | **réfutée sur la couche** | un retour stocké sous un autre verbe symétrique (S-D) |
| transitivité | `TR-Opposes` | « s’oppose à » est transitif : une chaîne de deux liens a son raccourci | 0 | 0 | 4 | **réfutée sur la couche** | une chaîne de deux liens sans son raccourci (T-O) |
| composition | `K-Inverts-Leverages-Opposes` | « inverse » puis « exploite » : l’extrémité est liée par « s’oppose à » | 1 | 1 | 7 | **réfutée sur la couche** | une chaîne « inverse » puis « exploite » dont l’extrémité n’est pas liée par « s’oppose à » |
| composition | `K-Inverts-Opposes-Leverages` | « inverse » puis « s’oppose à » : l’extrémité est liée par « exploite » | 1 | 1 | 5 | **réfutée sur la couche** | une chaîne « inverse » puis « s’oppose à » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Leverages-Opposes-Inverts` | « exploite » puis « s’oppose à » : l’extrémité est liée par « inverse » | 1 | 1 | 2 | **réfutée sur la couche** | une chaîne « exploite » puis « s’oppose à » dont l’extrémité n’est pas liée par « inverse » |
| composition | `K-Leverages-Opposes-Opposes` | « exploite » puis « s’oppose à » : l’extrémité est liée par « s’oppose à » | 1 | 1 | 2 | **réfutée sur la couche** | une chaîne « exploite » puis « s’oppose à » dont l’extrémité n’est pas liée par « s’oppose à » |
| composition | `K-Opposes-Leverages-Opposes` | « s’oppose à » puis « exploite » : l’extrémité est liée par « s’oppose à » | 1 | 1 | 1 | **réfutée sur la couche** | une chaîne « s’oppose à » puis « exploite » dont l’extrémité n’est pas liée par « s’oppose à » |
| composition | `K-Opposes-Opposes-Leverages` | « s’oppose à » puis « s’oppose à » : l’extrémité est liée par « exploite » | 1 | 1 | 7 | **réfutée sur la couche** | une chaîne « s’oppose à » puis « s’oppose à » dont l’extrémité n’est pas liée par « exploite » |

**Les quatre axes.**

- **Symétrie** — déclaré symétrique par le code (hors couche) ; candidate `SYM-Opposes` : **réfutée sur la couche** (attestations 6 · lieux 5 · exceptions 3) ; paires divergentes `S-D` impliquant le verbe : 3.
- **Inverse** — le verbe est son propre inverse (déclaré symétrique) ; retour stocké : `S-R` 12 lien(s) (6 paire(s)), `S-1` 10 lien(s) sans retour, `S-D` 3 lien(s) vers un autre symétrique.
- **Transitivité** — `TR-Opposes` : **réfutée sur la couche** (attestations 0 · lieux 0 · exceptions 4).
- **Composition** — 26 chaîne(s) `K-VW` impliquant le verbe ; candidats : `K-Inverts-Leverages-Opposes` **réfutée sur la couche** · `K-Inverts-Opposes-Leverages` **réfutée sur la couche** · `K-Leverages-Opposes-Inverts` **réfutée sur la couche** · `K-Leverages-Opposes-Opposes` **réfutée sur la couche** · `K-Opposes-Leverages-Opposes` **réfutée sur la couche** · `K-Opposes-Opposes-Leverages` **réfutée sur la couche**.

### 4.6 `inverse` (`Inverts`) — symétrique

**Sens (§3.6 du pilote, validé le 06/12).** La source et la cible sont **le même défaut à polarité opposée sur un axe unique**. L'épreuve : nommer l'axe, puis montrer que chaque terme en occupe le pôle opposé. Ce que le verbe ne dit pas : deux défauts voisins sur des axes différents.

**Sur la couche.** 41 liens · 41 sources · source carte 1 · cible carte 5 · hiérarchie : frères 41.

**Retour mesuré.** `S-R` 20 lien(s) (10 paire(s)) · `S-1` 19 lien(s) sans retour · `S-D` 2 lien(s) sur une paire à deux symétriques.

**Propriétés candidates** (`A-LOI`) :

| axe | loi | énoncé | attestations | lieux | exceptions | statut | rétrogradation |
|---|---|---|---:|---:|---:|---|---|
| symétrie | `SYM-Inverts` | le retour d’un lien « inverse », quand il est stocké, l’est sous « inverse » | 10 | 10 | 2 | **réfutée sur la couche** | un retour stocké sous un autre verbe symétrique (S-D) |
| transitivité | `TR-Inverts` | « inverse » est transitif : une chaîne de deux liens a son raccourci | 0 | 0 | 2 | **réfutée sur la couche** | une chaîne de deux liens sans son raccourci (T-O) |
| composition | `K-Inverts-Inverts-Leverages` | « inverse » puis « inverse » : l’extrémité est liée par « exploite » | 3 | 2 | 1 | **réfutée sur la couche** | une chaîne « inverse » puis « inverse » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Inverts-Leverages-Inverts` | « inverse » puis « exploite » : l’extrémité est liée par « inverse » | 3 | 2 | 5 | **réfutée sur la couche** | une chaîne « inverse » puis « exploite » dont l’extrémité n’est pas liée par « inverse » |
| composition | `K-Inverts-Leverages-Leverages` | « inverse » puis « exploite » : l’extrémité est liée par « exploite » | 2 | 1 | 6 | **réfutée sur la couche** | une chaîne « inverse » puis « exploite » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Inverts-Leverages-Opposes` | « inverse » puis « exploite » : l’extrémité est liée par « s’oppose à » | 1 | 1 | 7 | **réfutée sur la couche** | une chaîne « inverse » puis « exploite » dont l’extrémité n’est pas liée par « s’oppose à » |
| composition | `K-Inverts-Opposes-Leverages` | « inverse » puis « s’oppose à » : l’extrémité est liée par « exploite » | 1 | 1 | 5 | **réfutée sur la couche** | une chaîne « inverse » puis « s’oppose à » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Leverages-Inverts-Inverts` | « exploite » puis « inverse » : l’extrémité est liée par « inverse » | 3 | 2 | 6 | **réfutée sur la couche** | une chaîne « exploite » puis « inverse » dont l’extrémité n’est pas liée par « inverse » |
| composition | `K-Leverages-Inverts-Leverages` | « exploite » puis « inverse » : l’extrémité est liée par « exploite » | 2 | 1 | 7 | **réfutée sur la couche** | une chaîne « exploite » puis « inverse » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Leverages-Opposes-Inverts` | « exploite » puis « s’oppose à » : l’extrémité est liée par « inverse » | 1 | 1 | 2 | **réfutée sur la couche** | une chaîne « exploite » puis « s’oppose à » dont l’extrémité n’est pas liée par « inverse » |

**Les quatre axes.**

- **Symétrie** — déclaré symétrique par le code (hors couche) ; candidate `SYM-Inverts` : **réfutée sur la couche** (attestations 10 · lieux 10 · exceptions 2) ; paires divergentes `S-D` impliquant le verbe : 2.
- **Inverse** — le verbe est son propre inverse (déclaré symétrique) ; retour stocké : `S-R` 20 lien(s) (10 paire(s)), `S-1` 19 lien(s) sans retour, `S-D` 2 lien(s) vers un autre symétrique.
- **Transitivité** — `TR-Inverts` : **réfutée sur la couche** (attestations 0 · lieux 0 · exceptions 2).
- **Composition** — 45 chaîne(s) `K-VW` impliquant le verbe ; candidats : `K-Inverts-Inverts-Leverages` **réfutée sur la couche** · `K-Inverts-Leverages-Inverts` **réfutée sur la couche** · `K-Inverts-Leverages-Leverages` **réfutée sur la couche** · `K-Inverts-Leverages-Opposes` **réfutée sur la couche** · `K-Inverts-Opposes-Leverages` **réfutée sur la couche** · `K-Leverages-Inverts-Inverts` **réfutée sur la couche** · `K-Leverages-Inverts-Leverages` **réfutée sur la couche** · `K-Leverages-Opposes-Inverts` **réfutée sur la couche**.

### 4.7 `reflète` (`Mirrors`) — symétrique

**Sens (§3.7 du pilote, validé le 06/12).** **Même schéma inférentiel sous une autre surface** : remplacer l'un par l'autre dans un raisonnement ne change pas la forme de l'erreur. L'épreuve : écrire le schéma commun et montrer la substitution. Ce que le verbe ne dit pas : une simple ressemblance de thème.

**Sur la couche.** 1 liens · 1 sources · source carte 0 · cible carte 1 · hiérarchie : hors hiérarchie 1.

**Retour mesuré.** `S-R` 0 lien(s) (0 paire(s)) · `S-1` 1 lien(s) sans retour · `S-D` 0 lien(s) sur une paire à deux symétriques.

**Propriétés candidates** (`A-LOI`) :

| axe | loi | énoncé | attestations | lieux | exceptions | statut | rétrogradation |
|---|---|---|---:|---:|---:|---|---|
| symétrie | `SYM-Mirrors` | le retour d’un lien « reflète », quand il est stocké, l’est sous « reflète » | 0 | 0 | 0 | **non observable** | un retour stocké sous un autre verbe symétrique (S-D) |
| transitivité | `TR-Mirrors` | « reflète » est transitif : une chaîne de deux liens a son raccourci | 0 | 0 | 0 | **non observable** | une chaîne de deux liens sans son raccourci (T-O) |

**Les quatre axes.**

- **Symétrie** — déclaré symétrique par le code (hors couche) ; candidate `SYM-Mirrors` : **non observable** (attestations 0 · lieux 0 · exceptions 0) ; paires divergentes `S-D` impliquant le verbe : 0.
- **Inverse** — le verbe est son propre inverse (déclaré symétrique) ; retour stocké : `S-R` 0 lien(s) (0 paire(s)), `S-1` 1 lien(s) sans retour, `S-D` 0 lien(s) vers un autre symétrique.
- **Transitivité** — `TR-Mirrors` : **non observable** (attestations 0 · lieux 0 · exceptions 0).
- **Composition** — 2 chaîne(s) `K-VW` impliquant le verbe, aucune fermée par un X : aucune candidate.

### 4.8 `est apparenté à` (`IsRelatedTo`) — symétrique

**Sens (§3.8 du pilote, validé le 06/12).** Résidu honnête : **même famille de mécanisme, sans relation plus précise**. L'épreuve : lequel des sept autres verbes peut être énoncé **avec sa raison** ? Si un seul le peut, c'est lui qu'il faut écrire. Deux interdits : jamais entre **frères** (le parent encode déjà la proximité — règle #1247, tenue par `CrossLinkSiblingRedundancyTests`), jamais quand les deux nœuds portent **le même nom** (c'est un doublon, pas une parenté).

**Sur la couche.** 87 liens · 83 sources · source carte 3 · cible carte 39 · hiérarchie : hors hiérarchie 87.

**Retour mesuré.** `S-R` 2 lien(s) (1 paire(s)) · `S-1` 84 lien(s) sans retour · `S-D` 1 lien(s) sur une paire à deux symétriques.

**Propriétés candidates** (`A-LOI`) :

| axe | loi | énoncé | attestations | lieux | exceptions | statut | rétrogradation |
|---|---|---|---:|---:|---:|---|---|
| symétrie | `SYM-IsRelatedTo` | le retour d’un lien « est apparenté à », quand il est stocké, l’est sous « est apparenté à » | 1 | 1 | 1 | **réfutée sur la couche** | un retour stocké sous un autre verbe symétrique (S-D) |
| transitivité | `TR-IsRelatedTo` | « est apparenté à » est transitif : une chaîne de deux liens a son raccourci | 0 | 0 | 42 | **réfutée sur la couche** | une chaîne de deux liens sans son raccourci (T-O) |
| composition | `K-IsRelatedTo-IsRelatedTo-Leverages` | « est apparenté à » puis « est apparenté à » : l’extrémité est liée par « exploite » | 1 | 1 | 83 | **réfutée sur la couche** | une chaîne « est apparenté à » puis « est apparenté à » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-IsRelatedTo-Leverages-IsRelatedTo` | « est apparenté à » puis « exploite » : l’extrémité est liée par « est apparenté à » | 1 | 1 | 28 | **réfutée sur la couche** | une chaîne « est apparenté à » puis « exploite » dont l’extrémité n’est pas liée par « est apparenté à » |
| composition | `K-Leverages-IsRelatedTo-IsRelatedTo` | « exploite » puis « est apparenté à » : l’extrémité est liée par « est apparenté à » | 1 | 1 | 76 | **réfutée sur la couche** | une chaîne « exploite » puis « est apparenté à » dont l’extrémité n’est pas liée par « est apparenté à » |
| composition | `K-Leverages-IsRelatedTo-Leverages` | « exploite » puis « est apparenté à » : l’extrémité est liée par « exploite » | 2 | 1 | 75 | **réfutée sur la couche** | une chaîne « exploite » puis « est apparenté à » dont l’extrémité n’est pas liée par « exploite » |
| composition | `K-Leverages-Leverages-IsRelatedTo` | « exploite » puis « exploite » : l’extrémité est liée par « est apparenté à » | 1 | 1 | 37 | **réfutée sur la couche** | une chaîne « exploite » puis « exploite » dont l’extrémité n’est pas liée par « est apparenté à » |

**Les quatre axes.**

- **Symétrie** — déclaré symétrique par le code (hors couche) ; candidate `SYM-IsRelatedTo` : **réfutée sur la couche** (attestations 1 · lieux 1 · exceptions 1) ; paires divergentes `S-D` impliquant le verbe : 1.
- **Inverse** — le verbe est son propre inverse (déclaré symétrique) ; retour stocké : `S-R` 2 lien(s) (1 paire(s)), `S-1` 84 lien(s) sans retour, `S-D` 1 lien(s) vers un autre symétrique.
- **Transitivité** — `TR-IsRelatedTo` : **réfutée sur la couche** (attestations 0 · lieux 0 · exceptions 42).
- **Composition** — 226 chaîne(s) `K-VW` impliquant le verbe ; candidats : `K-IsRelatedTo-IsRelatedTo-Leverages` **réfutée sur la couche** · `K-IsRelatedTo-Leverages-IsRelatedTo` **réfutée sur la couche** · `K-Leverages-IsRelatedTo-IsRelatedTo` **réfutée sur la couche** · `K-Leverages-IsRelatedTo-Leverages` **réfutée sur la couche** · `K-Leverages-Leverages-IsRelatedTo` **réfutée sur la couche**.

## 5. Les propriétés admises (3) et leurs témoins

Les 3 propriétés admises sont des **croisements entre verbes dirigés** : sur la couche, deux verbes dirigés qui se partagent une paire ne s'y écrivent jamais dans le même sens. Aucune autre propriété candidate n'atteint le seuil d'admission.

### 5.1 `CROISE-Leverages-Allows`

**Énoncé.** « exploite » et « permet » sur une même paire sont toujours croisés, jamais le même sens

- **Requête** : `I-VW` `Leverages/Allows` → 22 liens, une ligne par paire témoin ; contre-requête : `P-SD` → 0 paire(s).
- **Compte mesuré** : **22 attestations** · **20 lieux indépendants** (exact) · **0 exception**.
- **Forme du témoin** : une paire `{a, b}` portant un lien « exploite » de a vers b et un lien « permet » de b vers a — jamais les deux verbes dans le même sens sur la paire.
- **Condition de rétrogradation** : les deux verbes stockés dans le même sens sur une paire (P-SD) — mesuré : 0 aujourd'hui.
- **Hiérarchie des paires témoins** : frères 22.
- **Témoins (22)** :

1. `Faux débat` (1.2.1.3.1.2.3) —exploite→ `Faux experts en vrac` (1.2.1.3.1.2.2) ; retour : `Faux experts en vrac` —permet→ `Faux débat` — frères
2. `Statistiques de l’occulte` (3.2.1.4.4) —exploite→ `Comparaisons multiples` (3.2.1.4.2) ; retour : `Comparaisons multiples` —permet→ `Statistiques de l’occulte` — frères
3. `Sophisme du procureur` (3.2.2.2.3) —exploite→ `Oubli de la fréquence de base` (3.2.2.2.1) ; retour : `Oubli de la fréquence de base` —permet→ `Sophisme du procureur` — frères
4. `La magie des mots` (5.3.2.3.2.1.2) —exploite→ `Sophisme référentiel` (5.3.2.3.2.1.1) ; retour : `Sophisme référentiel` —permet→ `La magie des mots` — frères
5. `Simulacre` (5.3.2.3.2.3) —exploite→ `Confondre la carte avec le territoire` (5.3.2.3.2.2) ; retour : `Confondre la carte avec le territoire` —permet→ `Simulacre` — frères
6. `Désinformation` (6.1.1.2.1) —exploite→ `Rumeur` (6.1.1.2.2) ; retour : `Rumeur` —permet→ `Désinformation` — frères
7. `Campagne de dénigrement` (6.1.1.2.2.1) —exploite→ `Potin` (6.1.1.2.2.3) ; retour : `Potin` —permet→ `Campagne de dénigrement` — frères
8. `Démenti qui n’en est pas un` (6.2.2.3) —exploite→ `Ménager la chèvre et le chou` (6.2.2.2) ; retour : `Ménager la chèvre et le chou` —permet→ `Démenti qui n’en est pas un` — frères
9. `Effet de leurre` (6.3.1.1.1.2.1.4) —exploite→ `Effet de contraste` (6.3.1.1.1.2.1.1) ; retour : `Effet de contraste` —permet→ `Effet de leurre` — frères
10. `Illusion de connaissance asymétrique` (6.3.1.1.1.2.2.4) —exploite→ `Biais de mentalisation` (6.3.1.1.1.2.2.1) ; retour : `Biais de mentalisation` —permet→ `Illusion de connaissance asymétrique` — frères
11. `Heuristique de disponibilité` (6.3.1.1.2.1.6) —exploite→ `Effet de récence` (6.3.1.1.2.1.4) ; retour : `Effet de récence` —permet→ `Heuristique de disponibilité` — frères
12. `Règle du pic et de la fin` (6.3.1.1.2.2.3) —exploite→ `Négligence de la durée` (6.3.1.1.2.2.1) ; retour : `Négligence de la durée` —permet→ `Règle du pic et de la fin` — frères
13. `Corrélation illusoire` (6.3.1.1.2.3.2) —exploite→ `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) ; retour : `Insensibilité à la taille de l’échantillon` —permet→ `Corrélation illusoire` — frères
14. `Corrélation illusoire` (6.3.1.1.2.3.2) —exploite→ `Preuve anecdotique` (6.3.1.1.2.3.4) ; retour : `Preuve anecdotique` —permet→ `Corrélation illusoire` — frères
15. `Preuve anecdotique` (6.3.1.1.2.3.4) —exploite→ `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) ; retour : `Insensibilité à la taille de l’échantillon` —permet→ `Preuve anecdotique` — frères
16. `Piège de gratitude` (6.3.1.2.1.1.2.3) —exploite→ `Fausses obligations` (6.3.1.2.1.1.2.2) ; retour : `Fausses obligations` —permet→ `Piège de gratitude` — frères
17. `Biais du risque zéro` (6.3.1.2.2.1.1) —exploite→ `Biais de négligence de la probabilité` (6.3.1.2.2.1.5) ; retour : `Biais de négligence de la probabilité` —permet→ `Biais du risque zéro` — frères
18. `Biais d’impact` (6.3.1.2.2.2.3.3) —exploite→ `Focalisme` (6.3.1.2.2.2.3.1) ; retour : `Focalisme` —permet→ `Biais d’impact` — frères
19. `Déclinisme` (6.3.1.2.2.2.4.3) —exploite→ `Passéisme` (6.3.1.2.2.2.4.2) ; retour : `Passéisme` —permet→ `Déclinisme` — frères
20. `Biais du statu quo` (6.3.1.2.2.3.1) —exploite→ `Biais d’omission` (6.3.1.2.2.3.3) ; retour : `Biais d’omission` —permet→ `Biais du statu quo` — frères
21. `Attribution défensive` (6.3.2.1.1.1.2) —exploite→ `Erreur fondamentale d’attribution` (6.3.2.1.1.1.1) ; retour : `Erreur fondamentale d’attribution` —permet→ `Attribution défensive` — frères
22. `Xenocentrisme` (6.3.2.2.2.4) —exploite→ `Dévalorisation culturelle de soi` (6.3.2.2.2.2) ; retour : `Dévalorisation culturelle de soi` —permet→ `Xenocentrisme` — frères

### 5.2 `CROISE-PredatesOn-Allows`

**Énoncé.** « précède » et « permet » sur une même paire sont toujours croisés, jamais le même sens

- **Requête** : `I-VW` `PredatesOn/Allows` → 3 liens, une ligne par paire témoin ; contre-requête : `P-SD` → 0 paire(s).
- **Compte mesuré** : **3 attestations** · **3 lieux indépendants** (exact) · **0 exception**.
- **Forme du témoin** : une paire `{a, b}` portant un lien « précède » de a vers b et un lien « permet » de b vers a — jamais les deux verbes dans le même sens sur la paire.
- **Condition de rétrogradation** : les deux verbes stockés dans le même sens sur une paire (P-SD) — mesuré : 0 aujourd'hui.
- **Hiérarchie des paires témoins** : hors hiérarchie 3.
- **Témoins (3)** :

1. `Effet du lampadaire` (1.3.1.1.3) —précède→ `Effet du lampadaire` (6.3.1.1.2.1.7) ; retour : `Effet du lampadaire` —permet→ `Effet du lampadaire` — hors hiérarchie — **même titre (copie)**
2. `Cadrage` (2.3.1.1) —précède→ `Effet de cadrage` (6.3.1.1.1.2.1) ; retour : `Effet de cadrage` —permet→ `Cadrage` — hors hiérarchie
3. `Ancrage` (2.3.1.1.4.1) —précède→ `Effet d’ancrage` (6.3.1.1.1.2.1.3) ; retour : `Effet d’ancrage` —permet→ `Ancrage` — hors hiérarchie

**Note — même titre.** 1 des 3 témoins joint(ent) deux nœuds de même titre (copie) : `Effet du lampadaire` (1.3.1.1.3) ↔ `Effet du lampadaire` (6.3.1.1.2.1.7). Si ces liens de même titre sont retirés (grain homonymes, §6.6–6.7), la loi reste attestée 2 fois à 2 lieu(x) indépendant(s) : **admise**.

### 5.3 `CROISE-PredatesOn-Leverages`

**Énoncé.** « précède » et « exploite » sur une même paire sont toujours croisés, jamais le même sens

- **Requête** : `I-VW` `PredatesOn/Leverages` → 3 liens, une ligne par paire témoin ; contre-requête : `P-SD` → 0 paire(s).
- **Compte mesuré** : **3 attestations** · **3 lieux indépendants** (exact) · **0 exception**.
- **Forme du témoin** : une paire `{a, b}` portant un lien « précède » de a vers b et un lien « exploite » de b vers a — jamais les deux verbes dans le même sens sur la paire.
- **Condition de rétrogradation** : les deux verbes stockés dans le même sens sur une paire (P-SD) — mesuré : 0 aujourd'hui.
- **Hiérarchie des paires témoins** : frères 3.
- **Témoins (3)** :

1. `Énumération` (2.1.3.2.1.1) —précède→ `Conglobation` (2.1.3.2.1.2) ; retour : `Conglobation` —exploite→ `Énumération` — frères
2. `Applaudissement` (2.3.3.4.2.5.1) —précède→ `Standing ovation` (2.3.3.4.2.5.4) ; retour : `Standing ovation` —exploite→ `Applaudissement` — frères
3. `Dogmatisme` (6.3.3.1) —précède→ `Fondamentalisme` (6.3.3.2) ; retour : `Fondamentalisme` —exploite→ `Dogmatisme` — frères

## 6. Les obstructions de la couche

Une **obstruction** est un motif que la couche ne devrait pas porter au regard des définitions du pilote. Chaque obstruction est une requête ; `O-BILAN` donne, pour chacune, le nombre de **violants** et le nombre d'éléments **vérifiés** — contre quoi le compte est mesuré.

| id | obstruction | requête | vérifiés | violants | détail |
|---|---|---|---:|---:|---|
| `O-SOI` | un lien d’un nœud vers lui-même | `C-SOI` | 568 | **0** | — |
| `O-NR` | une cible qui ne résout sur aucun `path` | `C-NR` | 568 | **0** | — |
| `O-DUP` | la même cible deux fois dans une cellule | `C-DUP` | 568 | **0** | — |
| `O-CYCLE-V` | un cycle d’au moins trois nœuds dans un seul verbe dirigé | `Y-V` | 568 | **0** | — |
| `O-CYCLE-U` | un cycle dans l’union des quatre verbes dirigés | `Y-D` | 568 | **3** | §6.1 |
| `O-ALT` | un verbe dirigé stocké dans les deux sens sur une même paire | `S-R` | 568 | **10** | §6.2 |
| `O-DIV` | deux verbes symétriques différents sur une même paire | `S-D` | 500 | **3** | §6.3 |
| `O-RES` | « est apparenté à » et un autre verbe sur une même paire | `P-RES` | 500 | **9** | §6.4 |
| `O-MIX` | un verbe symétrique et un verbe dirigé sur une même paire | `P-MIX` | 500 | **10** | §6.5 |
| `O-SD` | deux verbes dirigés dans le même sens sur une même paire | `P-SD` | 500 | **0** | — |
| `O-FRE` | un verbe de ressemblance entre frères (règle #1247) | `P-FRE` | 568 | **0** | — |
| `O-ANC` | un verbe de ressemblance entre un ancêtre et son descendant | `P-ANC` | 568 | **0** | — |
| `O-ANC-T` | un lien entre un ancêtre et son descendant, tous verbes (mesuré, pas une obstruction pour les verbes dirigés) | `C-HIE` | 568 | **0** | — |
| `O-NOM-C` | un lien vers la copie de sa source (même titre, même définition) | `N-V` | 568 | **22** | §6.6 |
| `O-NOM-H` | un lien vers un homonyme (même titre, définitions différentes) | `N-V` | 568 | **38** | §6.7 |
| `O-NOM-I` | un lien entre mêmes titres dont les deux définitions sont vides | `N-V` | 568 | **0** | — |

### 6.1 `O-CYCLE-U` — 3 cycles dans l'union des quatre verbes dirigés

Chaque cycle est élémentaire (3 nœuds) ; ses arêtes sont des liens **dirigés** stockés. **Aucun n'est un cycle d'un seul verbe** (`O-CYCLE-V` = 0 : `permet` 0 · `dénonce` 0 · `exploite` 0 · `précède` 0).

- **cycle 1** — `Biais de mentalisation` (6.3.1.1.1.2.2.1) → `Réalisme naïf` (6.3.1.1.1.2.2.5) → `Illusion de connaissance asymétrique` (6.3.1.1.1.2.2.4)
  - `Biais de mentalisation` (6.3.1.1.1.2.2.1) —exploite→ `Réalisme naïf` (6.3.1.1.1.2.2.5) — pas de retour stocké
  - `Réalisme naïf` (6.3.1.1.1.2.2.5) —permet→ `Illusion de connaissance asymétrique` (6.3.1.1.1.2.2.4) — pas de retour stocké
  - `Illusion de connaissance asymétrique` (6.3.1.1.1.2.2.4) —exploite→ `Biais de mentalisation` (6.3.1.1.1.2.2.1) — retour stocké : « permet »
  - paires de ce cycle témoins de `CROISE-Leverages-Allows` : 1/3
- **cycle 2** — `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) → `Corrélation illusoire` (6.3.1.1.2.3.2) → `Preuve anecdotique` (6.3.1.1.2.3.4)
  - `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) —permet→ `Corrélation illusoire` (6.3.1.1.2.3.2) — retour stocké : « exploite »
  - `Corrélation illusoire` (6.3.1.1.2.3.2) —exploite→ `Preuve anecdotique` (6.3.1.1.2.3.4) — retour stocké : « permet »
  - `Preuve anecdotique` (6.3.1.1.2.3.4) —exploite→ `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) — retour stocké : « permet »
  - paires de ce cycle témoins de `CROISE-Leverages-Allows` : 3/3
- **cycle 3** — `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) → `Preuve anecdotique` (6.3.1.1.2.3.4) → `Corrélation illusoire` (6.3.1.1.2.3.2)
  - `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) —permet→ `Preuve anecdotique` (6.3.1.1.2.3.4) — retour stocké : « exploite »
  - `Preuve anecdotique` (6.3.1.1.2.3.4) —permet→ `Corrélation illusoire` (6.3.1.1.2.3.2) — retour stocké : « exploite »
  - `Corrélation illusoire` (6.3.1.1.2.3.2) —exploite→ `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) — retour stocké : « permet »
  - paires de ce cycle témoins de `CROISE-Leverages-Allows` : 3/3

**Lecture.** Les cycles 2, 3 parcourent le même triangle dans les deux sens ; leurs trois paires sont trois témoins de la loi admise `CROISE-Leverages-Allows` (§5.1) : chaque paire porte un lien dans chaque sens, sous deux verbes différents, donc un triangle de paires croisées se referme forcément en cycle dans l'union. Ce n'est pas une contradiction de la grammaire admise : c'est sa forme. Le cycle 1 ne porte que 1 de ses paires croisées sur 3 : c'est le seul que la loi admise n'explique pas — il reste une obstruction à examiner.

### 6.2 `O-ALT` — 10 paires d'aller-retour sur un verbe dirigé

Un verbe **dirigé** stocké dans les deux sens sur la même paire : chacun des deux liens affirme que sa source exerce le verbe sur l'autre extrémité — les deux ne peuvent pas être vrais ensemble (« Permet est dirigé ; sa réciproque est le contre-exemple », pilote §3.4).

Répartition : `Leverages` 10 · même famille pour les deux extrémités : 10/10 · hiérarchie : frères 10.

- `Appel au mystère` (1.1.1.1.2) ↔ `Appel à la complexité` (1.1.1.1.5) — `exploite` dans les deux sens : `Appel au mystère` (1.1.1.1.2) —exploite→ `Appel à la complexité` (1.1.1.1.5) ; `Appel à la complexité` (1.1.1.1.5) —exploite→ `Appel au mystère` (1.1.1.1.2) — frères, famille « Insuffisance »
- `Superstition` (1.1.1.3.2) ↔ `Pensée magique` (1.1.1.3.3) — `exploite` dans les deux sens : `Superstition` (1.1.1.3.2) —exploite→ `Pensée magique` (1.1.1.3.3) ; `Pensée magique` (1.1.1.3.3) —exploite→ `Superstition` (1.1.1.3.2) — frères, famille « Insuffisance »
- `Appel au charabia` (2.1.1.5.2.2) ↔ `Effet puits` (2.1.1.5.2.3) — `exploite` dans les deux sens : `Appel au charabia` (2.1.1.5.2.2) —exploite→ `Effet puits` (2.1.1.5.2.3) ; `Effet puits` (2.1.1.5.2.3) —exploite→ `Appel au charabia` (2.1.1.5.2.2) — frères, famille « Influence »
- `Humiliation` (2.3.2.3.1.4.2) ↔ `Abus verbal` (2.3.2.3.1.4.3) — `exploite` dans les deux sens : `Humiliation` (2.3.2.3.1.4.2) —exploite→ `Abus verbal` (2.3.2.3.1.4.3) ; `Abus verbal` (2.3.2.3.1.4.3) —exploite→ `Humiliation` (2.3.2.3.1.4.2) — frères, famille « Influence »
- `Sophisme de l’accident contraire` (3.1.2.2) ↔ `Généralisation excessive` (3.1.2.3) — `exploite` dans les deux sens : `Sophisme de l’accident contraire` (3.1.2.2) —exploite→ `Généralisation excessive` (3.1.2.3) ; `Généralisation excessive` (3.1.2.3) —exploite→ `Sophisme de l’accident contraire` (3.1.2.2) — frères, famille « Erreur mathématique »
- `Biais d’attention` (6.3.1.1) ↔ `Biais émotionnels` (6.3.1.2) — `exploite` dans les deux sens : `Biais d’attention` (6.3.1.1) —exploite→ `Biais émotionnels` (6.3.1.2) ; `Biais émotionnels` (6.3.1.2) —exploite→ `Biais d’attention` (6.3.1.1) — frères, famille « Tricherie »
- `Biais d’attribution` (6.3.2.1) ↔ `Essentialisme` (6.3.2.2) — `exploite` dans les deux sens : `Biais d’attribution` (6.3.2.1) —exploite→ `Essentialisme` (6.3.2.2) ; `Essentialisme` (6.3.2.2) —exploite→ `Biais d’attribution` (6.3.2.1) — frères, famille « Tricherie »
- `Pseudo-dogmes` (6.3.3.3.1) ↔ `Appel au spirituel` (6.3.3.3.2) — `exploite` dans les deux sens : `Pseudo-dogmes` (6.3.3.3.1) —exploite→ `Appel au spirituel` (6.3.3.3.2) ; `Appel au spirituel` (6.3.3.3.2) —exploite→ `Pseudo-dogmes` (6.3.3.3.1) — frères, famille « Tricherie »
- `Méthode hypercritique` (7.2.2.1) ↔ `Solution parfaite` (7.2.2.2) — `exploite` dans les deux sens : `Méthode hypercritique` (7.2.2.1) —exploite→ `Solution parfaite` (7.2.2.2) ; `Solution parfaite` (7.2.2.2) —exploite→ `Méthode hypercritique` (7.2.2.1) — frères, famille « Obstruction »
- `Méthode hypercritique` (7.2.2.1) ↔ `Objection triviale` (7.2.2.3) — `exploite` dans les deux sens : `Méthode hypercritique` (7.2.2.1) —exploite→ `Objection triviale` (7.2.2.3) ; `Objection triviale` (7.2.2.3) —exploite→ `Méthode hypercritique` (7.2.2.1) — frères, famille « Obstruction »

### 6.3 `O-DIV` — 3 paires portant deux verbes symétriques différents

Une paire porte deux verbes symétriques différents : les deux liens ne peuvent pas être vrais ensemble. **Aucun verdict n'est rendu ici** — la lecture indiquée est celle des définitions du pilote, à l'owner.

- **`La pendule arrêtée` (1.1.2.1.3.1) ↔ `La pendule cassée inverse` (6.2.1.1.4)** (hors hiérarchie)
  - `La pendule arrêtée` (1.1.2.1.3.1) —s’oppose à→ `La pendule cassée inverse` (6.2.1.1.4)
  - `La pendule cassée inverse` (6.2.1.1.4) —est apparenté à→ `La pendule arrêtée` (1.1.2.1.3.1)
- **`Incitation douce` (2.3.1.6.1) ↔ `Interface truquée` (2.3.1.6.2)** (frères)
  - `Incitation douce` (2.3.1.6.1) —s’oppose à→ `Interface truquée` (2.3.1.6.2)
  - `Interface truquée` (2.3.1.6.2) —inverse→ `Incitation douce` (2.3.1.6.1)
- **`Matérialisme` (6.3.3.1.4) ↔ `Idéalisme subjectif` (6.3.3.1.6)** (frères)
  - `Matérialisme` (6.3.3.1.4) —s’oppose à→ `Idéalisme subjectif` (6.3.3.1.6)
  - `Idéalisme subjectif` (6.3.3.1.6) —inverse→ `Matérialisme` (6.3.3.1.4)

- `La pendule arrêtée ↔ La pendule cassée inverse` : « s’oppose à » (thèses incompatibles, §3.5) et « est apparenté à » (résidu honnête, §3.8 — qui ne vaut que si aucun autre verbe ne s'énonce avec sa raison). Les deux ne peuvent pas tenir ensemble ; un seul des deux liens est fondé.
- `Incitation douce ↔ Interface truquée` : « s’oppose à » d'un côté, « inverse » de l'autre. « inverse » est le même défaut à polarité opposée sur un axe unique (§3.6) ; une opposition de pôles sur un axe unique n'est pas une opposition de thèses (§3.5, contre-exemple Ellipse/Adjonction). La grille suggère que le côté « inverse » nomme l'axe.
- `Matérialisme ↔ Idéalisme subjectif` : « s’oppose à » d'un côté, « inverse » de l'autre. « inverse » est le même défaut à polarité opposée sur un axe unique (§3.6) ; une opposition de pôles sur un axe unique n'est pas une opposition de thèses (§3.5, contre-exemple Ellipse/Adjonction). La grille suggère que le côté « inverse » nomme l'axe.

### 6.4 `O-RES` — 9 paires où « est apparenté à » côtoie un autre verbe

Le résidu honnête (§3.8) ne se pose que quand aucun autre verbe ne s'énonce **avec sa raison** ; porté sur la même paire qu'un autre verbe, il contredit cette définition. Même titre sur 7 des 9 paires.

- **`Preuve anecdotique` (1.1.2.1) ↔ `Preuve anecdotique` (6.3.1.1.2.3.4)** — verbes `est apparenté à`, `précède`
  - `Preuve anecdotique` (1.1.2.1) —précède→ `Preuve anecdotique` (6.3.1.1.2.3.4)
  - `Preuve anecdotique` (6.3.1.1.2.3.4) —est apparenté à→ `Preuve anecdotique` (1.1.2.1)
- **`La pendule arrêtée` (1.1.2.1.3.1) ↔ `La pendule cassée inverse` (6.2.1.1.4)** — verbes `est apparenté à`, `s’oppose à`
  - `La pendule arrêtée` (1.1.2.1.3.1) —s’oppose à→ `La pendule cassée inverse` (6.2.1.1.4)
  - `La pendule cassée inverse` (6.2.1.1.4) —est apparenté à→ `La pendule arrêtée` (1.1.2.1.3.1)
- **`Raisonnement émotionnel` (1.1.2.3.2) ↔ `Raisonnement émotionnel` (6.3.1.2.2)** — verbes `est apparenté à`, `précède`
  - `Raisonnement émotionnel` (1.1.2.3.2) —précède→ `Raisonnement émotionnel` (6.3.1.2.2)
  - `Raisonnement émotionnel` (6.3.1.2.2) —est apparenté à→ `Raisonnement émotionnel` (1.1.2.3.2)
- **`Appel à la nouveauté` (1.2.3.2) ↔ `Appel à la nouveauté` (6.3.1.1.2.1.3)** — verbes `est apparenté à`, `précède`
  - `Appel à la nouveauté` (1.2.3.2) —précède→ `Appel à la nouveauté` (6.3.1.1.2.1.3)
  - `Appel à la nouveauté` (6.3.1.1.2.1.3) —est apparenté à→ `Appel à la nouveauté` (1.2.3.2)
- **`Effet de vérité illusoire` (2.3.1.1.1.8) ↔ `Effet de vérité illusoire` (6.3.1.1.2.1.1)** — verbes `est apparenté à`, `précède`
  - `Effet de vérité illusoire` (2.3.1.1.1.8) —précède→ `Effet de vérité illusoire` (6.3.1.1.2.1.1)
  - `Effet de vérité illusoire` (6.3.1.1.2.1.1) —est apparenté à→ `Effet de vérité illusoire` (2.3.1.1.1.8)
- **`Leurre` (2.3.2.2.1.1.4) ↔ `Effet de leurre` (6.3.1.1.1.2.1.4)** — verbes `est apparenté à`, `précède`
  - `Leurre` (2.3.2.2.1.1.4) —précède→ `Effet de leurre` (6.3.1.1.1.2.1.4)
  - `Effet de leurre` (6.3.1.1.1.2.1.4) —est apparenté à→ `Leurre` (2.3.2.2.1.1.4)
- **`Piège de gratitude` (2.3.2.2.1.2.7) ↔ `Piège de gratitude` (6.3.1.2.1.1.2.3)** — verbes `est apparenté à`, `précède`
  - `Piège de gratitude` (2.3.2.2.1.2.7) —précède→ `Piège de gratitude` (6.3.1.2.1.1.2.3)
  - `Piège de gratitude` (6.3.1.2.1.1.2.3) —est apparenté à→ `Piège de gratitude` (2.3.2.2.1.2.7)
- **`Insensibilité à la taille de l’échantillon` (3.1.1.1.1.2) ↔ `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1)** — verbes `est apparenté à`, `précède`
  - `Insensibilité à la taille de l’échantillon` (3.1.1.1.1.2) —précède→ `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1)
  - `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) —est apparenté à→ `Insensibilité à la taille de l’échantillon` (3.1.1.1.1.2)
- **`Sophisme de régression` (3.2.1.3) ↔ `Sophisme de régression` (6.3.2.1.3.2)** — verbes `est apparenté à`, `précède`
  - `Sophisme de régression` (3.2.1.3) —précède→ `Sophisme de régression` (6.3.2.1.3.2)
  - `Sophisme de régression` (6.3.2.1.3.2) —est apparenté à→ `Sophisme de régression` (3.2.1.3)

### 6.5 `O-MIX` — 10 paires mêlant un symétrique et un dirigé

Un verbe symétrique et un verbe dirigé sur la même paire : la paire affirme à la fois une relation symétrique et un ordre. 8 des 10 paires sont déjà listées en `O-RES`.

- **`Preuve anecdotique` (1.1.2.1) ↔ `Preuve anecdotique` (6.3.1.1.2.3.4)** — verbes `est apparenté à`, `précède`
  - `Preuve anecdotique` (1.1.2.1) —précède→ `Preuve anecdotique` (6.3.1.1.2.3.4)
  - `Preuve anecdotique` (6.3.1.1.2.3.4) —est apparenté à→ `Preuve anecdotique` (1.1.2.1)
- **`Raisonnement émotionnel` (1.1.2.3.2) ↔ `Raisonnement émotionnel` (6.3.1.2.2)** — verbes `est apparenté à`, `précède`
  - `Raisonnement émotionnel` (1.1.2.3.2) —précède→ `Raisonnement émotionnel` (6.3.1.2.2)
  - `Raisonnement émotionnel` (6.3.1.2.2) —est apparenté à→ `Raisonnement émotionnel` (1.1.2.3.2)
- **`Appel à la nouveauté` (1.2.3.2) ↔ `Appel à la nouveauté` (6.3.1.1.2.1.3)** — verbes `est apparenté à`, `précède`
  - `Appel à la nouveauté` (1.2.3.2) —précède→ `Appel à la nouveauté` (6.3.1.1.2.1.3)
  - `Appel à la nouveauté` (6.3.1.1.2.1.3) —est apparenté à→ `Appel à la nouveauté` (1.2.3.2)
- **`Effet de vérité illusoire` (2.3.1.1.1.8) ↔ `Effet de vérité illusoire` (6.3.1.1.2.1.1)** — verbes `est apparenté à`, `précède`
  - `Effet de vérité illusoire` (2.3.1.1.1.8) —précède→ `Effet de vérité illusoire` (6.3.1.1.2.1.1)
  - `Effet de vérité illusoire` (6.3.1.1.2.1.1) —est apparenté à→ `Effet de vérité illusoire` (2.3.1.1.1.8)
- **`Leurre` (2.3.2.2.1.1.4) ↔ `Effet de leurre` (6.3.1.1.1.2.1.4)** — verbes `est apparenté à`, `précède`
  - `Leurre` (2.3.2.2.1.1.4) —précède→ `Effet de leurre` (6.3.1.1.1.2.1.4)
  - `Effet de leurre` (6.3.1.1.1.2.1.4) —est apparenté à→ `Leurre` (2.3.2.2.1.1.4)
- **`Piège de gratitude` (2.3.2.2.1.2.7) ↔ `Piège de gratitude` (6.3.1.2.1.1.2.3)** — verbes `est apparenté à`, `précède`
  - `Piège de gratitude` (2.3.2.2.1.2.7) —précède→ `Piège de gratitude` (6.3.1.2.1.1.2.3)
  - `Piège de gratitude` (6.3.1.2.1.1.2.3) —est apparenté à→ `Piège de gratitude` (2.3.2.2.1.2.7)
- **`Insensibilité à la taille de l’échantillon` (3.1.1.1.1.2) ↔ `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1)** — verbes `est apparenté à`, `précède`
  - `Insensibilité à la taille de l’échantillon` (3.1.1.1.1.2) —précède→ `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1)
  - `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) —est apparenté à→ `Insensibilité à la taille de l’échantillon` (3.1.1.1.1.2)
- **`Sophisme de régression` (3.2.1.3) ↔ `Sophisme de régression` (6.3.2.1.3.2)** — verbes `est apparenté à`, `précède`
  - `Sophisme de régression` (3.2.1.3) —précède→ `Sophisme de régression` (6.3.2.1.3.2)
  - `Sophisme de régression` (6.3.2.1.3.2) —est apparenté à→ `Sophisme de régression` (3.2.1.3)
- **`Pseudoscience` (6.3.3.3.1.2) ↔ `Pseudoscepticisme` (6.3.3.3.1.3)** — verbes `inverse`, `exploite`
  - `Pseudoscience` (6.3.3.3.1.2) —exploite→ `Pseudoscepticisme` (6.3.3.3.1.3)
  - `Pseudoscepticisme` (6.3.3.3.1.3) —inverse→ `Pseudoscience` (6.3.3.3.1.2)
- **`Réponse de courtier` (7.3.2.3.3) ↔ `Crédentialisme` (7.3.2.3.5)** — verbes `permet`, `inverse`
  - `Réponse de courtier` (7.3.2.3.3) —inverse→ `Crédentialisme` (7.3.2.3.5)
  - `Crédentialisme` (7.3.2.3.5) —permet→ `Réponse de courtier` (7.3.2.3.3)

### 6.6 `O-NOM-C` — 22 liens vers sa propre copie

Lien entre deux nœuds de **même titre, même définition** (titres comparés après normalisation : NFC, casse, espaces ; colonnes `text_fr` et `desc_fr`). Répartition par verbe : précède 7 · dénonce 2 · exploite 5 · permet 1 · est apparenté à 7.

- **précède** (7)
  - `Preuve anecdotique` (1.1.2.1) —précède→ `Preuve anecdotique` (6.3.1.1.2.3.4)
  - `Sophisme du psychologue` (1.1.2.3) —précède→ `Sophisme du psychologue` (6.3.1.1.1.2.2.5.1)
  - `Projection mentale` (1.1.2.3.1) —précède→ `Projection mentale` (6.3.1.2.3.2)
  - `Raisonnement émotionnel` (1.1.2.3.2) —précède→ `Raisonnement émotionnel` (6.3.1.2.2)
  - `Effet du lampadaire` (1.3.1.1.3) —précède→ `Effet du lampadaire` (6.3.1.1.2.1.7)
  - `Piège de gratitude` (2.3.2.2.1.2.7) —précède→ `Piège de gratitude` (6.3.1.2.1.1.2.3)
  - `Corrélation illusoire` (3.2.1.5) —précède→ `Corrélation illusoire` (6.3.1.1.2.3.2)
- **dénonce** (2)
  - `Conjugaison émotive` (2.1.1.6.4) —dénonce→ `Conjugaison émotive` (5.1.2.2.2.2)
  - `Métonymie` (2.1.3.6.5) —dénonce→ `Métonymie` (5.3.2.3.1)
- **exploite** (5)
  - `Hypothèse farfelue` (4.3.1.1.2.1) —exploite→ `Hypothèse farfelue` (1.1.3.3.1)
  - `Analyse défaillante` (4.3.1.1.4.1) —exploite→ `Analyse défaillante` (1.3.2.1.1)
  - `Gish gallop` (4.3.1.4.1) —exploite→ `Gish gallop` (7.2.1.2.3)
  - `Appel au doute et à la crainte` (6.1.1.2.2.2.1) —exploite→ `Appel au doute et à la crainte` (2.2.2.4.1)
  - `Compliment empoisonné` (7.3.2.3.1) —exploite→ `Compliment empoisonné` (5.3.3.1.1.1)
- **permet** (1)
  - `Effet du lampadaire` (6.3.1.1.2.1.7) —permet→ `Effet du lampadaire` (1.3.1.1.3)
- **est apparenté à** (7)
  - `Homme de paille` (6.1.1.1.1.2.1) —est apparenté à→ `Homme de paille` (1.3.3.2.1)
  - `Stratégie du chat mort` (6.1.1.2.1.5) —est apparenté à→ `Stratégie du chat mort` (7.2.1.1.1.2.1)
  - `Preuve anecdotique` (6.3.1.1.2.3.4) —est apparenté à→ `Preuve anecdotique` (1.1.2.1)
  - `Piège de gratitude` (6.3.1.2.1.1.2.3) —est apparenté à→ `Piège de gratitude` (2.3.2.2.1.2.7)
  - `Raisonnement émotionnel` (6.3.1.2.2) —est apparenté à→ `Raisonnement émotionnel` (1.1.2.3.2)
  - `Réfutation lapidaire` (7.1.2.2.1) —est apparenté à→ `Réfutation lapidaire` (1.1.1.1.6.1)
  - `Sophisme de la double faute` (7.2.1.1.2.2) —est apparenté à→ `Sophisme de la double faute` (4.1.2.5)

### 6.7 `O-NOM-H` — 38 liens vers sa homonyme

Lien entre deux nœuds de **même titre, définitions différentes** (titres comparés après normalisation : NFC, casse, espaces ; colonnes `text_fr` et `desc_fr`). Répartition par verbe : précède 11 · dénonce 5 · exploite 10 · est apparenté à 12.

- **précède** (11)
  - `Appel à la nouveauté` (1.2.3.2) —précède→ `Appel à la nouveauté` (6.3.1.1.2.1.3)
  - `Biais rétrospectif` (1.3.1.2) —précède→ `Biais rétrospectif` (6.3.1.2.3.1.2.2)
  - `Sophisme animiste` (1.3.3.3.1) —précède→ `Sophisme animiste` (6.3.1.1.2.3.5)
  - `Apophénie` (1.3.3.4) —précède→ `Apophénie` (6.3.1.1.2.3)
  - `Effet de halo` (2.2.1.1.1) —précède→ `Effet de halo` (6.3.2.3.1.4)
  - `Effet de vérité illusoire` (2.3.1.1.1.8) —précède→ `Effet de vérité illusoire` (6.3.1.1.2.1.1)
  - `Effet de l’expérimentateur` (2.3.1.5.3) —précède→ `Effet de l’expérimentateur` (6.3.1.1.1.2.2.6)
  - `Généralisation abusive` (3.1) —précède→ `Généralisation abusive` (6.3.1.2.2.1.3)
  - `Insensibilité à la taille de l’échantillon` (3.1.1.1.1.2) —précède→ `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1)
  - `Stéréotype` (3.1.2.3.1) —précède→ `Stéréotype` (6.3.2.2.1)
  - `Sophisme de régression` (3.2.1.3) —précède→ `Sophisme de régression` (6.3.2.1.3.2)
- **dénonce** (5)
  - `Sophisme du vrai Écossais` (1.1.3.3.2) —dénonce→ `Sophisme du vrai Écossais` (5.1.2.2.3)
  - `Définition persuasive` (2.1.1.3) —dénonce→ `Définition persuasive` (5.1.2.3)
  - `Compliment empoisonné` (2.3.1.1.1.3) —dénonce→ `Compliment empoisonné` (5.3.3.1.1.1)
  - `Sophisme de la motte castrale` (2.3.1.1.1.4) —dénonce→ `Sophisme de la motte castrale` (5.3.2.3.2.4)
  - `Fausse précision` (3.3.1.1) —dénonce→ `Fausse précision` (5.3.2.1.1)
- **exploite** (10)
  - `Capacitisme` (2.2.3.1.3) —exploite→ `Capacitisme` (1.2.3.7)
  - `Sophisme du vrai Écossais` (3.1.2.1.1) —exploite→ `Sophisme du vrai Écossais` (5.1.2.2.3)
  - `Argument de la barbe` (3.2.3.1.1) —exploite→ `Argument de la barbe` (5.3.2.1.2.1)
  - `Justification infinie` (3.2.3.2.2.1) —exploite→ `Justification infinie` (7.2.2.1.2)
  - `Acte de foi` (4.3.1.3) —exploite→ `Acte de foi` (1.1.1.3)
  - `Gish gallop` (4.3.1.4.1) —exploite→ `Gish gallop` (2.3.2.3.2.2.1)
  - `Bouc émissaire` (6.1.3.1.1.3.2) —exploite→ `Bouc émissaire` (2.3.2.4.1.2)
  - `Justification infinie` (6.2.1.1.1.2) —exploite→ `Justification infinie` (7.2.2.1.2)
  - `Lavage de cerveau` (7.1.3.3.1) —exploite→ `Lavage de cerveau` (2.3.2.3.2.2.4)
  - `Compliment empoisonné` (7.3.2.3.1) —exploite→ `Compliment empoisonné` (2.3.1.1.1.3)
- **est apparenté à** (12)
  - `Pétition de principe` (2.1.1.2) —est apparenté à→ `Pétition de principe` (4.1.1)
  - `Digression` (2.1.3.6.7) —est apparenté à→ `Digression` (7.2.1.1.1.1)
  - `Gish gallop` (2.3.2.3.2.2.1) —est apparenté à→ `Gish gallop` (7.2.1.2.3)
  - `Substitut de preuve` (4.3.1.4) —est apparenté à→ `Substitut de preuve` (1.1.1.1.6.3)
  - `Appel à la panique morale` (6.1.1.2.2.2.2) —est apparenté à→ `Appel à la panique morale` (2.2.2.4.2)
  - `Changement de terrain` (6.2.1.1.5) —est apparenté à→ `Changement de terrain` (7.2.1.1.1.3)
  - `Effet de vérité illusoire` (6.3.1.1.2.1.1) —est apparenté à→ `Effet de vérité illusoire` (2.3.1.1.1.8)
  - `Appel à la nouveauté` (6.3.1.1.2.1.3) —est apparenté à→ `Appel à la nouveauté` (1.2.3.2)
  - `Insensibilité à la taille de l’échantillon` (6.3.1.1.2.3.1) —est apparenté à→ `Insensibilité à la taille de l’échantillon` (3.1.1.1.1.2)
  - `Conclusion hâtive` (6.3.1.2.2.2.1) —est apparenté à→ `Conclusion hâtive` (4.3.1)
  - `Sophisme de régression` (6.3.2.1.3.2) —est apparenté à→ `Sophisme de régression` (3.2.1.3)
  - `Piège de gratitude` (7.2.1.1.2.1.2) —est apparenté à→ `Piège de gratitude` (2.3.2.2.1.2.7)

**Total mêmes titres** : 60 liens sur 568 (22 copies + 38 homonymes + 0 indéterminés). Le pilote mesurait 65 liens de même titre à `2b83edf2` (§6.2) ; cinq des onze liens retirés par l'arbitrage du 06/12 joignaient deux nœuds de même titre — 65 − 5 = 60 (dérivé). La cause de chaque paire (doublon ou homonymie assumée) n'est pas établie ici : **la confluence des nœuds homonymes est une décision de l'owner** (pilote §6.2) ; ce document les liste sans les juger.

### 6.8 Une obstruction nommée dans l'énoncé et **non retenue** : « s'oppose à » sans retour

L'énoncé de #2539 nomme « un “s'oppose à” sans le lien retour ». La mesure dit qu'il ne s'agit **pas** d'une obstruction : un lien symétrique stocké d'un seul côté est **conforme** au résolveur, qui ne dessine qu'une flèche (source → cible), et à l'émetteur OWL, qui écrit les deux sens à partir d'un seul côté (pilote §6.3).

| verbe symétrique | liens stockés | réciproques `S-R` (liens) | `S-R` (paires) | un seul côté `S-1` | `S-D` (liens) | somme |
|---|---:|---:|---:|---:|---:|---:|
| inverse | 41 | 20 | 10 | 19 | 2 | 41 |
| est apparenté à | 87 | 2 | 1 | 84 | 1 | 87 |
| reflète | 1 | 0 | 0 | 1 | 0 | 1 |
| s’oppose à | 25 | 12 | 6 | 10 | 3 | 25 |

Les 10 liens « s'oppose à » sans retour, pour information :

- `Ellipse` (2.1.3.4) —s’oppose à→ `Adjonction` (2.1.3.3)
- `Appel à l’effet Matthieu` (2.3.1.3.2.3) —s’oppose à→ `Appel à l’effet Golem` (2.3.1.3.2.2)
- `Salut à trois doigts` (2.3.3.4.2.4.4) —s’oppose à→ `Salut fasciste` (2.3.3.4.2.4.5)
- `Salut fasciste` (2.3.3.4.2.4.5) —s’oppose à→ `Poing levé` (2.3.3.4.2.4.6)
- `Erreur du parieur` (3.2.2.3.2) —s’oppose à→ `Main chaude` (3.2.2.3.1)
- `Contraire illicite` (4.2.2.2.3) —s’oppose à→ `Sous-contraire illicite` (4.2.2.2.4)
- `Tourner la page` (6.2.3.4.1) —s’oppose à→ `Attente irréaliste` (6.2.1.1.1)
- `Distraction` (6.3.1.1.1.3.2) —s’oppose à→ `Effet test` (6.3.1.1.1.3.3)
- `Illusion d’agence externe` (6.3.2.1.1.2) —s’oppose à→ `Dispositionalisme` (6.3.2.1.1.1)
- `Objectivisme` (6.3.3.1.1.1.1) —s’oppose à→ `Manipulation mentale` (2.3)

Aucune obstruction n'est retenue de ce chef. Le miroir, lui, est une obstruction : pour un verbe **dirigé**, un retour stocké au même verbe est `O-ALT` (§6.2).

### 6.9 Les zéros mesurés

Un 0 n'est une absence que si l'instrument pouvait voir un 1 : le `--self-test` plante un cas de chaque obstruction et la requête le rend (témoin à double sens). Zéro violant :

- `O-SOI` : **0** / 568 — un lien d’un nœud vers lui-même
- `O-NR` : **0** / 568 — une cible qui ne résout sur aucun `path`
- `O-DUP` : **0** / 568 — la même cible deux fois dans une cellule
- `O-CYCLE-V` : **0** / 568 — un cycle d’au moins trois nœuds dans un seul verbe dirigé — par verbe : `permet` 0 · `dénonce` 0 · `exploite` 0 · `précède` 0
- `O-SD` : **0** / 500 — deux verbes dirigés dans le même sens sur une même paire
- `O-FRE` : **0** / 568 — un verbe de ressemblance entre frères (règle #1247)
- `O-ANC` : **0** / 568 — un verbe de ressemblance entre un ancêtre et son descendant
- `O-ANC-T` : **0** / 568 — un lien entre un ancêtre et son descendant, tous verbes (mesuré, pas une obstruction pour les verbes dirigés)
- `O-NOM-I` : **0** / 568 — un lien entre mêmes titres dont les deux définitions sont vides

Les exemples d'obstruction que nomme #2539, et ce que la couche en dit :

- « s'oppose à sans retour » → non retenu (§6.8) ;
- « cycle de `précède` » → `O-CYCLE-V` = 0 : `permet` 0 · `dénonce` 0 · `exploite` 0 · `précède` 0 ; les 3 cycles qui existent dans l'union passent par deux verbes (§6.1) ;
- « lien vers son propre ancêtre » → `O-ANC` = 0 (verbes de ressemblance) et `O-ANC-T` = 0 (tous verbes) sur 568 liens ;
- « lien vers sa propre copie » → `O-NOM-C` = 22 (§6.6) ; homonymes : `O-NOM-H` = 38 (§6.7).

## 7. La file d'attente et les propriétés non observables

### 7.1 File d'attente — 1 propriété : `K-Leverages-Denounces-Leverages`

**Énoncé.** « exploite » puis « dénonce » : l’extrémité est liée par « exploite »

**Compte mesuré** : 1 attestation · 1 lieu · 0 exception — attestée une seule fois, en un seul lieu : **hors grammaire** tant qu'un second lieu indépendant n'est pas observé.

**Témoin** :

- chaîne : `Compliment empoisonné` (7.3.2.3.1) —exploite→ `Compliment empoisonné` (2.3.1.1.1.3) —dénonce→ `Compliment empoisonné` (5.3.3.1.1.1)
- raccourci : `Compliment empoisonné` (7.3.2.3.1) —exploite→ `Compliment empoisonné` (5.3.3.1.1.1)
- **fragilité** : les trois nœuds portent le titre « Compliment empoisonné » ; les liens de la chaîne et du raccourci sont des liens de même titre (homonyme, homonyme, copie). L'attestation repose sur des liens que le grain homonymes pourrait retirer.

**Rétrogradation** : une chaîne « exploite » puis « dénonce » dont l’extrémité n’est pas liée par « exploite » — aucune exception aujourd'hui.

### 7.2 Non observables — 4 propriétés

0 attestation, 0 exception : la couche n'offre aucun cas. Hors grammaire par **absence**, pas par réfutation.

- `SYM-Mirrors` : le retour d’un lien « reflète », quand il est stocké, l’est sous « reflète »
- `TR-PredatesOn` : « précède » est transitif : une chaîne de deux liens a son raccourci
- `TR-Denounces` : « dénonce » est transitif : une chaîne de deux liens a son raccourci
- `TR-Mirrors` : « reflète » est transitif : une chaîne de deux liens a son raccourci

Le seul lien « reflète » de la couche est un côté sans retour (`S-1` : 1) : `Définition circulaire` —reflète→ `Pétition de principe`.

### 7.3 Réfutées — 30 propriétés

Leur condition de rétrogradation est **déjà remplie** (≥ 1 exception mesurée) : elles n'entrent pas dans la grammaire. Leur compte figure dans les tables du §4 (`A-LOI`) ; les exceptions se rejouent par les requêtes d'exception de chaque famille (`T-O`, `K-VW`, `S-D`, `P-SD`).

## 8. Ce que la grammaire admet, en résumé

| loi | énoncé | attestations · lieux · exceptions | témoins | rétrogradation |
|---|---|---|---|---|
| `CROISE-Leverages-Allows` | « exploite » et « permet » sur une même paire sont toujours croisés, jamais le même sens | 22 · 20 · 0 | §5.1 | les deux verbes stockés dans le même sens sur une paire (P-SD) |
| `CROISE-PredatesOn-Allows` | « précède » et « permet » sur une même paire sont toujours croisés, jamais le même sens | 3 · 3 · 0 | §5.2 | les deux verbes stockés dans le même sens sur une paire (P-SD) |
| `CROISE-PredatesOn-Leverages` | « précède » et « exploite » sur une même paire sont toujours croisés, jamais le même sens | 3 · 3 · 0 | §5.3 | les deux verbes stockés dans le même sens sur une paire (P-SD) |

| axe | résultat sur les huit verbes |
|---|---|
| symétrie stockée (`SYM-V`) | 0 admise — 3 réfutées, 1 non observable ; la symétrie des quatre verbes symétriques reste une **déclaration du code** (`CrossLinkResolver`, émetteur OWL), hors couche |
| transitivité (`TR-V`) | 0 admise — 5 réfutées, 3 non observables |
| inverse | aucun inverse déclaré par le code ; 3 propriétés de **croisement** admises (ci-dessus) ; 3 paires divergentes `S-D` (§6.3) ; 10 paires en aller-retour sur un dirigé `O-ALT` (§6.2) |
| composition (`K-V-W-X`) | 0 admise — 22 réfutées, 1 en file d'attente, 0 non observable |

Total des propriétés candidates mesurées sur la couche : 38 — 3 admises, 1 en file d'attente, 30 réfutées, 4 non observables.

Aucune propriété admise ne se traduit telle quelle en axiome OWL : l'émetteur ne déclare aujourd'hui ni `owl:SymmetricProperty`, ni `owl:TransitiveProperty`, ni `owl:inverseOf` (grep sans occurrence sur `Generation/Converters/Argumentum.AssetConverter`), et les trois lois admises sont des contraintes entre deux prédicats dirigés. Rien de ce qui est mesuré ici ne demande d'en ajouter.

## 9. Ce que la grammaire ne change pas

- le **sens des huit verbes** validé le 06/12 (pilote §3) : aucune proposition de changement, aucun verbe ajouté ;
- la **table de symétrie** du code (4 symétriques, 4 dirigés) : la couche dit seulement que le retour stocké n'est pas toujours sous le même verbe (3 paires `S-D`), ce que le code ne contraint pas ;
- **aucune cellule** des CSV (`Fallacies`, `Virtues`) : les obstructions listées sont des candidates à relire dans les PR de familles ;
- la **confluence des homonymes** : décision de l'owner (pilote §6.2), grain séparé ;
- le **contrôle mécanique** : livrable 2 de #2539, grain séparé après la fusion de ce document.

## 10. La couche des Vertus — hors périmètre, mesure de contrôle

#2539 porte sur le CSV des sophismes. Le CSV des Vertus a les mêmes colonnes `crossLink_*` ; l'instrument l'accepte (`--layer virtues`) et mesure ses liens **internes** par la même règle que ceux des sophismes — **à une déclaration près, celle du paragraphe suivant**. **Aucune interprétation, aucune proposition** dans ce paragraphe : les chiffres sont publiés pour mémoire, l'owner ou un grain suivant décidera s'il en fait un dossier.

**`Opposes` : relation inter-jeux sur la couche des Vertus, tenue hors de la mesure interne.** (Réserve d'`ai-01` du 17/12/2026 sur la tête `3298cc5a` ; corrigée dans cette révision.) Dans le CSV des Vertus, `crossLink_Opposes` ne porte pas des chemins de vertus mais des `pk` de la couche des sophismes. Le code du convertisseur le dit : `Entities/Virtue.cs` — « Two relation families coexist: crossLink_Opposes is INTER-deck (the prevented Fallacy-family PK list), while #988 populated the virtues' OWN intra-deck network » (`Leverages` / `IsRelatedTo` / `Allows` y portent des chemins taxonomiques) ; `Ontology/VirtueOwlGeneratorConfig.cs` — « Cross-corpus Virtue↔Fallacy links (crossLink_Opposes PK→URI resolution) », une résolution de `pk` vers l'autre corpus. Les lecteurs de liens croisés ne prennent que des sophismes (`Mindmapper/CrossLinkResolver.Resolve`, `Ontology/OwlGeneratorConfig.crossLinkVerbs`) et le créateur de la carte mentale des Vertus n'active jamais ces liens (`Mindmapper/VirtueMindMapDocumentConfig.cs`, `Mindmapper/CrossLinkTintTable.cs`), tous sous `Generation/Converters/Argumentum.AssetConverter/`. Mesuré sur le blob `0f6c5851` : **443 jetons**, 60 cibles distinctes ; **443 jetons sont un `pk` de la couche des Sophismes** (lue sur le même blob ; chaque cible y est le `pk` d'une ligne de profondeur 3 — profondeur mesurée ici, le mot « family » de la citation est celui du code, non une donnée relue) ; **7 jetons ont l'écriture d'un chemin de vertu** (cible `3`) — un `pk` qui s'écrit comme un `path` n'est pas cette vertu. Lu **sans** cette déclaration, l'instrument rend 7 liens internes et 436 « cibles non résolues » (`O-NR` 436/577) : ni les uns ni les autres n'existent. L'exclusion est une déclaration nommée de l'instrument (`INTER_DECK`, lue par nom de fichier) : les jetons sont comptés à part (`C-INTER`) et les 2 propriétés candidates de cette couche qui nomment ce verbe (`SYM-Opposes`, `TR-Opposes`) sont « hors mesure ». Aucun verbe inter-jeux n'est déclaré pour la couche des sophismes : la mesure des §2 à §9 est inchangée.

| grandeur | Vertus |
|---|---:|
| nœuds (`path` distincts) | 223 |
| cartes | 131 |
| jetons `crossLink_*` lus | 577 |
| dont jetons inter-jeux (`Opposes`), hors mesure interne | 443 |
| liens résolus — internes | 134 |
| cibles non résolues (`C-NR`) — internes | 0 |
| liens sur soi (`C-SOI`) | 0 |
| cibles répétées (`C-DUP`) | 0 |

| verbe | liens internes | sources | source carte | cible carte |
|---|---:|---:|---:|---:|
| `Leverages` | 55 | 55 | 31 | 42 |
| `Allows` | 23 | 23 | 16 | 14 |
| `IsRelatedTo` | 56 | 56 | 39 | 46 |

- **cibles non résolues** (`C-NR`, liens internes) : 0.
- **cibles distinctes résolues** : 83 ; 1 d'entre elles s'écrivent comme le `pk` d'une ligne de la couche (coïncidence d'écriture, sans interprétation).
- **retours** : `S-R` IsRelatedTo 2 (1 paire), Leverages 2 (1 paire) ; `S-1` IsRelatedTo 54, Opposes 0 ; `S-D` 0.
- **mêmes titres** : 0 lien de même titre.
- **obstructions non nulles** : `O-ALT` 1/134 ; `O-RES` 5/124 ; `O-MIX` 5/124 ; `O-FRE` 7/134.
- **propriétés candidates** : 13 — 1 admise · 1 file d'attente · 2 hors mesure · 6 non observable · 3 réfutée sur la couche.
  - `SYM-IsRelatedTo` : **file d'attente** (attestations 1 · lieux 1 · exceptions 0)
  - `CROISE-Leverages-Allows` : **admise** (attestations 3 · lieux 3 · exceptions 0)
  - « hors mesure » : `SYM-Opposes`, `TR-Opposes` — propriétés qui nomment le verbe inter-jeux, elles ne décrivent pas les liens internes de cette couche.

## 11. Limites et ce qui n'est pas vérifié

- **Lecture française seule** : titres et définitions lus dans `text_fr`/`desc_fr` (Sophismes) et `title_fr`/`description_fr` (Vertus). Les sept autres langues ne sont pas relues ; la classification « même titre » est une normalisation (NFC, casse, espaces) qui ne prétend pas à l'équivalence linguistique.
- **Couche stockée, pas rendu** : mesure sur les colonnes `crossLink_*` du blob `0f6c5851` ; aucun rendu de carte, carte mentale ni OWL émis n'est vérifié ici.
- **« Endroit indépendant »** = aucun nœud commun : convention de l'instrument (§3), révisable. Les `lieux` sont exacts (le plus grand compte est 22 attestations, sous le seuil de 24).
- **Un 0 n'est une absence que si l'instrument pouvait voir un 1** : prouvé dans le dépôt par `--self-test` (26 valeurs attendues, 31 identités, 16 requêtes à double témoin). Un contrôle par mutants de l'instrument a été passé pendant la construction (31 mutants, 31 tués) mais **n'est pas commité** (scratch `.tmp`, non rejouable par un lecteur) : seule la preuve du `--self-test` est dans le dépôt ; les 5 mutants des correctifs du 16/12 (3 pour `O-ANC-T`, 2 pour le dédoublonnage de `q_composition`, rétabli à son tour dans l'état `c74ae1fe` puis dans l'état `7d078385`) sont tués de même, et les 16 mutants du correctif du 17/12 (exclusion inter-jeux, statut « hors mesure », déclaration par nom de fichier, rendu des listes) aussi.
- **Les définitions de sens** sont celles du pilote (validées 06/12) ; ce document ne les rediscute pas.
- **Contre-revue et corrections du 16/12.** Deux passes de `po-2023`, deux corrections de l'instrument, même couche (`0f6c5851`), aucune cellule de CSV modifiée. (1) Tête `7d078385` (dashboard 09:40Z) : `O-ANC-T` additionnait les liens distants (`ancêtre>descendant`, `descendant>ancêtre`) mais omettait les pas directs `parent>enfant` et `enfant>parent` — les quatre types de la lignée sont désormais sommés (`O-ANC-T` sur la couche : 0, inchangé) ; `q_composition` éliminait la chaîne inverse `W puis V` lorsque deux verbes symétriques **distincts** sont ordonnés. (2) Tête `c74ae1fe` (dashboard 10:25Z) : la déduplication d'une chaîne et de son miroir `(s, t, u)` / `(u, t, s)` par ordre des chemins s'appliquait encore au **même** verbe symétrique (`v == w`) — or la chaîne est orientée de `s` vers `u`, et le verbe qui la ferme (`X`) peut être dirigé : deux `Inverts` 1–2–3 et `Leverages` 3→1 attestent la chaîne `3→2→1`, pas son miroir `1→2→3`. Le dédoublonnage est retiré : `K-VW` et `K-VWX` comptent les chaînes orientées. Effet mesuré sur la couche : `K-VW` des paires symétriques mêmes verbes — `Inverts/Inverts` 2→4, `Opposes/Opposes` 4→8, `IsRelatedTo/IsRelatedTo` 42→84 (Vertus : `IsRelatedTo/IsRelatedTo` 17→34, `Opposes/Opposes` 21→42) ; `K-Inverts-Inverts-Leverages` 1→3 attestations, 2 lieux, 1 exception (**réfutée sur la couche**, inchangée) ; `K-IsRelatedTo-IsRelatedTo-Leverages` et `K-Opposes-Opposes-Leverages` portent leurs exceptions à 83 et 7 (la chaîne `K-VW` doublée) ; les 38 candidates, les 3 admissions, `O-BILAN` et le statut de chaque `A-LOI` sont inchangés. Le self-test plante le cas voisin (nœuds 45.1–45.3) et exige la chaîne `45.3→45.2→45.1` ; la ligne `dd` de `docs/taxonomy/README.md` est reconstruite par `tools/2539-grammaire-document-gen.py` et son `--check` la compare au document.
- **Réserve d'`ai-01` du 17/12 — §10, la mesure des Vertus.** Tête `3298cc5a` (commentaire de #2619, 04:38Z) : sur la couche des Vertus, l'instrument résolvait les jetons de `Opposes` sur la colonne `path` des vertus, alors que ce verbe y est inter-jeux (§10). Il en tirait 7 liens internes et 436 « cibles non résolues » — `O-NR` 436/577 — qui n'existent pas. Correction : déclaration `INTER_DECK` de l'instrument, lue par nom de fichier ; jetons comptés à part (`C-INTER`) ; statut « hors mesure » pour les propriétés qui nomment le verbe. Même couche (`0f6c5851`), aucune cellule de CSV modifiée. Effet mesuré sur la couche : liens résolus 141→134, cibles non résolues 436→0, 443 jetons comptés à part ; les 13 propriétés candidates se répartissent « 1 admise · 1 file d'attente · 2 hors mesure · 6 non observable · 3 réfutée sur la couche » (sans la déclaration : « 1 admise · 1 file d'attente · 7 non observable · 4 réfutée sur la couche ») ; celles qui ne nomment pas le verbe gardent leur statut. Les requêtes de composition et de retour de cette couche ne voient plus ce verbe : `K-VW` y perd 6 paires, toutes à son nom (`IsRelatedTo/Opposes` 6, `Leverages/Opposes` 1, `Opposes/Allows` 1, `Opposes/IsRelatedTo` 6, `Opposes/Leverages` 1, `Opposes/Opposes` 42), et n'en gagne aucune ; `T-2` et `S-1` ne changent que sur lui ; `K-VWX`, `S-R` et les autres paires gardent leur compte. Côté sophismes, rien ne bouge : aucun verbe inter-jeux n'y est déclaré, et le corpus fabriqué d'origine garde ses valeurs attendues et ses identités. Le self-test plante deux cas réduits du blob — un `pk` qui s'écrit comme un chemin de vertu ne crée aucun lien interne ; un autre `pk` inter-jeux ne compte pas comme introuvable — et exige que le même corpus, lu **sans** la déclaration, rende ces deux faux résultats.
- **Rendu des listes, trouvé le 17/12 en rejouant le §12.** Depuis la première tête `7d078385`, le rapport Markdown plantait (`UnboundLocalError`) dès qu'une section à liste était rendue : trois lignes de rejeu du §12 (`S-R` / `S-1` / `I-VW`, `S-D`, `P-*`) et le rapport sans filtre échouaient. Le générateur et le `--format json` ne passent pas par ce rendu : la fiche n'en portait pas la trace. Corrigé dans cette révision ; le self-test rend désormais le rapport sans filtre et en épingle les en-têtes de section.
- **Aucune correction appliquée** : les obstructions sont des listes.
- **Le contrôle mécanique (livrable 2) n'existe pas** dans ce document.

## 12. Rejouer les témoins

Depuis la racine du dépôt. `--base` lit le blob (`git show`), jamais l'arbre de travail ; `-X utf8` pour une console Windows.

| couche | chemin | blob oid | sha256 |
|---|---|---|---|
| Sophismes | `Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv` | `3dcb28bf269db7addbd84cba938638116f215007` | `e20c3f8489fdfbc297a83c0dc407eb4d75c124c9b6e5dd0482274c9dffd12601` |
| Vertus | `Cards/Fallacies/Argumentum Virtues - Taxonomy.csv` | `d172209704a7de1548ba0e54d8eb8faa3fea4a56` | `0cbb2dffd030864e4e175370136fc6a667466fb5e22f17c8eca9ffdb5091a5d1` |

```bash
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --self-test
# self-test VERT : 0 écart(s) — 26 valeurs attendues, 31 identités, 16 requêtes à double témoin
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --query A-LOI
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --query O-BILAN
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --query S-D
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --query S-R --query S-1 --query I-VW
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --query T-2 --query T-F --query T-O --query K-VW --query K-VWX
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --query Y-V --query Y-D --query N-V
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --query P-RES --query P-MIX --query P-FRE --query P-ANC --query P-SD
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --query C-LIENS --query C-HIE
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --format json
python -I -X utf8 tools/2539-crosslink-grammar-witnesses.py --base 0f6c5851 --layer virtues --query C-NR --query O-BILAN --query A-LOI
git show 0f6c5851:"Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv" | sha256sum
git show 0f6c5851:"Cards/Fallacies/Argumentum Virtues - Taxonomy.csv" | sha256sum
```

Le self-test compare l'instrument à 26 valeurs attendues et 31 identités (dont les listes de statuts nommées : quatre sur le corpus des sophismes, deux sur celui des Vertus), et vérifie chaque ligne `A-LOI` contre la requête qu'elle cite.
Le générateur `tools/2539-grammaire-document-gen.py --check` compare le document **et** la ligne `dd` de `docs/taxonomy/README.md` (comptes d'`A-LOI` recalculés) à ce que la mesure produit ; exit 1 si l'un des deux diffère, et il refuse de générer si le `--self-test` est rouge.

*po-2024*
