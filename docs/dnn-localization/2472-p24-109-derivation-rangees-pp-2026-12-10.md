# P24-109 — la dérivation garde les rangées de texte des 3 entités de lien Print and Play

**Grain :** P24-109 de la file #458 (rangée 123), rattaché à **#2472** et **#135**.
**Date :** 2026-12-10 · **Lane :** po-2024 · **Outil concerné :**
`tools/458-derive-run-registry.py` (copie d'exécution du registre officiel).

---

## 1. Ce que la rangée demande, et l'écart que je déclare

La rangée 123 de #458 demande :

> `tools/458-derive-run-registry.py` retire toutes les rangées des 3 entités de lien Print and Play
> parce qu'elles manquaient en production le 22/11 ; elles sont servies depuis W2-59
> (#135 c.7498323959). **Garder leurs rangées** dans la dérivation, **sans y faire entrer les liens
> d'avant la release** ; nouvelle empreinte d'entrée et de sortie publiées.

Lecture retenue (Reading C) : « leurs rangées » = **les 18 rangées de texte** des 3 entités
(6 champs × 3 entités). Les **3 rangées `|Link`** restent retirées : ce sont les seules qui portent
les URL de pré-release, et « sans y faire entrer les liens d'avant la release » est une
restriction explicite.

**L'écart que je déclare :** la rangée dit « nouvelle empreinte d'entrée et de sortie publiées ».
L'empreinte d'**entrée** ne bouge pas — `e60489f028609693` — et c'est le comportement correct :
le grain ne touche **aucun octet** du registre officiel, seule la dérivation change. Il n'existe
donc pas de « nouvelle empreinte d'entrée » à publier : je publie l'empreinte d'entrée **inchangée**
(avec sa preuve) et la **nouvelle empreinte de sortie**. Une empreinte d'entrée qui bouge
signifierait qu'une écriture au registre s'y est glissée — ce que le grain interdit.

**Pourquoi cette lecture plutôt qu'une autre ?** Trois pièces la soutiennent :

1. **Le précédent de l'outil lui-même.** Jusqu'à P24-73, l'outil retirait **une seule** rangée
   (`6A24AE92|Link`) et gardait les 6 autres champs de cette carte : la forme « on retire le lien,
   on garde le texte » était déjà celle de l'artefact, avant que les 3 entités P&P n'aient été
   ajoutées au périmètre.
2. **La décision de l'owner du 02/12** ne porte que sur 2 cartes (`6A24AE92`, `C50AC298`), pas sur
   les 3 entités P&P.
3. **P24-101 porte les liens** (rangée de la file #458), conditionnée à la publication de
   `v2.0.0`. Les liens de ces 3 entités **reviendront** par là ; ils ne doivent pas entrer par la
   porte de la dérivation.

## 2. L'état avant

`tools/458-derive-run-registry.py` retirait **21 rangées** : les 7 champs (Title, Description,
Image, Icon, Link, LinkText, Window) × 3 entités P&P. Motif : l'arbitrage ai-01 du 22/11 21:40Z
(« option iii ») — ces entités manquaient alors en production, donc on ne préparait rien pour
elles.

**Fait mesuré qui change le motif :** W2-59 (#135 c.7498323959) les sert depuis lors, 3/3 sur
chacune des 8 pages. Le motif « absentes de prod » est donc périmé pour leurs **textes** ; il ne
l'est pas pour leurs **liens**, qui pointent vers une release de pré-release.

## 3. Le changement

Dans l'outil, le retrait devient **conditionné au champ** :

```python
ENTITES_PP = {'494AB453-EC8B-4372-A6F7-A4A13A142153', '8BF57CB5-4AC3-4E21-902C-32700B3C66BC',
               'AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F'}
CHAMP_LIEN = 'Link'
drop = lambda r: r[gi].upper() in ENTITES_PP and r[fi] == CHAMP_LIEN
```

Les trois entités P&P gardent donc : Title, Description, Image, Icon, LinkText, Window
(6 champs × 3 = 18 rangées) et perdent : Link (3 rangées).

## 4. Les chiffres

Nature de chaque figure : **mesuré** = rejoué par la commande indiquée ; **dérivé** = calculé à
partir d'une mesure.

| Figure | Valeur | Nature | Comment re-mesurer |
|---|---|---|---|
| Registre officiel, empreinte d'entrée `sha256[:16]` | `e60489f028609693` (**inchangée**) | mesuré | `python -I tools/458-derive-run-registry.py docs/dnn-localization/eav-content.csv <sortie>` — première ligne |
| Registre officiel, taille | 1 094 600 o | mesuré | idem (`bytes 1094600`) |
| Enregistrements retirés | 21 → **3** | mesuré | idem, ligne `removed 3` |
| Enregistrements conservés | 652 → **670** | mesuré | idem, ligne `kept rows 670` |
| Empreinte de sortie `sha256` | `1ab5d009…` → **`6d61f7c84a33d0ee1a5aca0fa3a14e8d36fb5d81d617a0ed2a7a7383f1699fbb`** | mesuré | idem, ligne `output sha256 …` |
| Taille de la sortie | 1 085 322 o → **1 091 983 o** (+6 661) | mesuré | idem |
| Diff des deux dérivées | **18 ajoutées, 0 retirée, 0 modifiée, 652 communes identiques** | mesuré | voir §5 |
| Cellules non vides dans les 18 rangées ajoutées | 204 | mesuré | §5 |
| Cellules `-review` dans le registre officiel | 40 | mesuré | §5 |
| Cellules `-review` dans la dérivée (avant et après) | 16 (inchangé) | mesuré | §5 |
| Plan de reinjection (7 langues hors `fr`) | 1 729 → **1 792** entrées (**+63**, 21 par entité) | mesuré | §6 |
| Plan de base `fr` | 500 → **515** entrées (**+15**) | mesuré | §6 |
| Entrées retirées du plan | **0** | mesuré | §6 |
| Cellules de pré-release des 3 `\|Link` dans le plan | **0** (les 24 restent dehors) | mesuré | §6 |

Les 18 rangées ajoutées sont **identiques au registre officiel, colonne par colonne, cellule par
cellule** — l'outil ne transforme jamais une cellule (filtre de rangées, pas de réécriture).

## 5. La preuve du diff (indépendante de l'outil d'écriture)

Les deux dérivées (avant = l'outil de `origin/master`, après = l'outil de ce grain) sont dérivées du
**même** registre officiel, puis comparées **au niveau des enregistrements** — jamais par découpage
de lignes : le registre contient des sauts de ligne *à l'intérieur* de cellules entre guillemets
(294 cellules avec LF, 34 avec CR ; 5 336 lignes physiques pour 673 enregistrements), donc une
comparaison par ligne compterait faux.

```
ajoutees : 18 | retirees : 0 | modifiees : 0 | communes : 652
communes identiques octet pour octet : 652 / 652
```

Les 18 rangées ajoutées : 6 champs × 3 entités, chacune **identique au registre officiel sur
toutes les colonnes**. Cellules non vides : Title 15, Description 15, LinkText 15, Image 8,
Window 8, Icon 7 → 68 par entité, **204** au total.

Les 3 `|Link` sont **absentes** de la dérivée : les 24 cellules `-review` qu'elles portent
(8 langues × 3 entités) ne sont pas dans la copie. Le compte `-review` de la dérivée reste **16**,
exactement les 16 URL autorisées des deux cartes `6A24AE92` et `C50AC298` (P24-81).

## 6. Ce que cela change au moment de l'application

Mesuré avec le reinjecteur (`tools/458-eav-reinject.py`, importé **en lecture seule**) :

| | Avant | Après |
|---|---|---|
| Plan de reinjection (7 langues hors `fr`) | 1 729 entrées | **1 792** (+63) |
| Plan de base `fr` | 500 entrées | **515** (+15) |
| Entrées retirées | — | **0** |

Les 63 entrées ajoutées se répartissent en 21 par entité (Title + Description + LinkText × 7
langues). Les 24 cellules de pré-release des 3 `|Link` **ne sont pas** dans le plan — le
reinjecteur n'écrit jamais une absence, et la garde des URL de l'outil refuse de toute façon
qu'une URL `-review` non autorisée entre dans la copie.

**Contre-mesure :** avec le retrait neutralisé dans une copie de l'outil, l'épingle de périmètre
l'arrête (`AssertionError: (673, 0, 673)`), rc ≠ 0, **aucune sortie écrite**.

## 7. Le contrat — 11 cas, et les mutants qui le prouvent

`tools/test_458-derive-run-registry.py` : **11 cas, 11 verts** (`Ran 11 tests in 3.601s` / `OK`).
Std-lib seule, hors ligne, aucun artefact requis — même exigence que le job CI
`eav-derive-run-registry`.

Les 11 cas : le registre officiel passe avec l'empreinte de sortie épinglée ; exactement les 3
`|Link` sont retirées et 670 rangées conservées (et chaque entité garde exactement ses 6 champs
de texte) ; les 3 `|Description` sont dans la copie, identiques au registre (empreinte `fr`
`00f2616244357f20` pour 494AB453 et AA9754AF, `d592cdbbaec20da7` pour 8BF57CB5) ; **aucune autre
rangée ne change** (règle de périmètre + reconstruction de la dérivée d'avant, diff
18/0/0/652) ; les liens ne peuvent pas entrer ; un mutant qui retire les Descriptions rougit ; les
16 URL autorisées et rien d'autre ; une entrée mutée est refusée ; une URL `-review` non autorisée
fait STOP ; une cellule mutée dans une rangée retirée n'entre jamais ; et **le cas 11**, qui prouve
que les épingles internes de l'outil ont leur propre pouvoir d'arrêt.

**Batterie de 15 mutants** (banc hors du dépôt, `tempfile`, jamais dans l'arbre — le témoin passe
d'abord, 11 cas verts, nombre comparé à la suite jouée en place) :

| Mutant | Tué par | Rouge(s) |
|---|---|---|
| M1 prédicat « entités » sans filtre de champ | une règle | 1,2,3,4,9,10,11 |
| M2 garde des URL désactivée | une règle | 5,9 |
| M3 épingle de présence retirée | une règle | 11 |
| M4 épingle de périmètre retirée | une règle | 11 |
| M5 liste blanche élargie seule | **survivant — équivalent déclaré** | — |
| M6 un lien P&P admis (bon préfixe) | une règle | 1,2,4,7,10,11 |
| M7 épingle d'entrée retirée | une règle | 8 |
| M8 tous les liens retirés | une règle | 1,2,3,4,7,9,10,11 |
| M9 Descriptions retirées avec ré-épinglage | une règle | 1,2,3,4,9,10,11 |
| M10 champ lien mal orthographié | une règle | 1,2,3,4,5,6,7,10,11 |
| M11 titre retiré avec ré-épinglage | une règle | 1,2,4,10,11 |
| M12 une rangée hors périmètre retirée | une règle | 1,2,4,10,11 |
| M13 cellule transformée | une règle | 1,2,4,10 |
| M14 garde admettant toute URL | une règle | 5,9 |
| M15 épingle aller-retour retirée | **survivant — équivalent déclaré** | — |

**Bilan : 15 mutants, 13 tués, 0 tué par la seule plomberie, 2 survivants déclarés équivalents, 0
survivant imprévu.**

Les deux équivalents sont des **équivalents déclarés**, pas des trous :

- **M5** — la liste blanche des URL `-review` étendue **seule** : la rangée `|Link` est retirée
  *avant* la garde, donc l'élargissement n'a aucune observation possible.
- **M15** — l'épingle d'aller-retour retirée : un **filtre de rangées** ne peut pas la faire
  échouer (le pré-existant P23-30) ; ce n'est pas un défaut introduit par ce grain, et la suite ne
  peut donc pas le voir.

La reclassification d'un rouge se fait sur **la ligne source de l'assertion qui échoue** (celle que
`unittest` imprime), jamais sur la forme du message : un mutant mort par une assertion de
plomberie (ancres du fichier de test) est un **mauvais rouge** — il prouve que le banc a cassé,
pas que la règle tient.

## 8. Ce qui n'est **pas** fait

- **Aucune écriture au registre officiel.** `docs/dnn-localization/eav-content.csv` est inchangé :
  son empreinte reste `e60489f028609693`, ses 1 094 600 octets, 673 enregistrements.
- **Aucune écriture en base, aucun rendu, aucun geste IIS.** Le geste est une dérivation.
- **Les liens des 3 entités P&P ne sont pas « corrigés »** — ils reviennent par P24-101, à la
  publication de `v2.0.0`. Ce grain ne décide rien de leur URL.
- **La publication des liens n'est pas vérifiée ici** : le gate P24-101 (publication) n'est pas
  passé par ce grain, et rien ne garantissait qu'il le soit.
- **La règle d'aller-retour n'a pas de témoin** (M15 ci-dessus) : pré-existant, inchangé par ce
  grain.
- **Aucun mutant ne prouve que la garde des URL `-review` verrait un cas nouveau** — le cas 9
  contient bien une ligne `(PP_ENTITIES[0] + "|Description", "en", …)`, une rangée que la garde ne
  pouvait pas voir avant ce grain, et le STOP est obtenu.
- **Le diff des deux dérivées n'est pas rejouable par le seul tiers** sans le script de mesure :
  il est rejouable avec les deux commandes ci-dessous, qui suffisent.

## 9. Comment rejouer

```bash
# la dérivée et ses deux empreintes
python -I tools/458-derive-run-registry.py docs/dnn-localization/eav-content.csv /tmp/derive.csv

# le contrat (11 cas)
python -I tools/test_458-derive-run-registry.py

# la dérivée d'avant (l'outil de master, même registre)
git show origin/master:tools/458-derive-run-registry.py > /tmp/derive-old.py
python -I /tmp/derive-old.py docs/dnn-localization/eav-content.csv /tmp/derive-old.csv
```

Le diff des deux dérivées se lit au niveau des **enregistrements** (`csv.reader`), jamais par
découpage de lignes : le registre a des sauts de ligne dans les cellules entre guillemets.

## 10. Suites

- **CI** : le job `eav-derive-run-registry` (`.github/workflows/python-tools-tests.yml`) reprend le
  nouveau périmètre (673 → 3 → 670, les 3 `|Link` des entités P&P) et les 11 cas.
- **Contre-revue** : demandée à po-2023 (`myia-po-2023:Argumentum`).
- **P24-110, P24-111, P24-112, P24-96** restent dans la file #458, dans l'ordre fixé par ai-01 le
  09/12.
- **Erratum** : la fiche P24-107 (`2472-p24-107-appariement-accueil-2026-12-08.md`, §5) porte
  l'empreinte de sortie `1ab5d009…` / 1 085 322 o — **périmée** depuis ce grain, qui la remplace
  par `6d61f7c8…` / 1 091 983 o. La ligne est conservée telle quelle (instantané daté) ; l'erratum
  est daté du 10/12.

*po-2024*
