# P24-109 — la dérivation garde les rangées de texte des 3 entités de lien Print and Play

**Grain :** P24-109 de la file #458 (rangée 123), rattaché à **#2472** et **#135**.
**Date :** 2026-12-10 · **Lane :** po-2024 · **Outil concerné :**
`tools/458-derive-run-registry.py` (copie d'exécution du registre officiel).
**Réconciliée le :** 2026-12-11, après la fusion de **#2571** (P24-100) ; **re-mesurée le
2026-12-12**. Le registre officiel a bougé entre-temps par un **autre** grain. Les chiffres
présentés comme courants sont ceux du **12/12** — tous rejoués sur l'arbre de travail du jour,
les commandes et les résultats attendus sont en §9 ; la mesure du 10/12 est conservée en regard,
et le récit de la réconciliation est en §11.

> **Note du 22/12 (addendum, §12).** Les chiffres dits « courants » ci-dessous sont ceux du
> **12/12**. Le registre officiel a bougé deux fois depuis (#2618 le 17/12, #2639 le 20/12) :
> les valeurs du 22/12 sur `master`, et la façon de rejouer le §9 telle qu'il ne l'est plus,
> sont en §12.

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

> **Note du 11/12 (réconciliation, §11).** Ce paragraphe décrit le grain, et reste exact de lui :
> P24-109 n'écrit aucun octet du registre officiel. Mais le registre a bougé depuis, par un
> **autre** grain — P24-100 (#2571, fusionnée `c18dd522` le 11/12) a réécrit les 16 cellules de
> l'article 6. L'entrée que l'outil épingle est désormais `60364f183bcd4dff` (1 113 822 o). Il
> existe donc bien une « nouvelle empreinte d'entrée » à publier : elle vient de #2571, pas de
> ce grain, dont le diff ne touche pas `eav-content.csv`.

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
partir d'une mesure. Les valeurs du **12/12** sont les courantes — rejouées par la session du
12/12 sur l'arbre de travail du jour (§9 donne les commandes et les résultats attendus) ; celles
du 10/12 sont conservées en regard (`le 10/12 : …`) parce qu'elles ont été mesurées sur le
registre d'avant #2571.

> **Note du 22/12 (§12).** Les valeurs de ce tableau sont celles du 12/12. Sur `master` =
> `4e7b18c9`, l'entrée est `eb0800b4a1db0a1f` / 1 195 433 o, le périmètre 679 → 3 → 676, la
> sortie `02bef458…` / 1 192 822 o, le plan de la dérivée 1 813 entrées et 521 bases `fr`.
> Mesures et attribution en §12.2.

| Figure | Valeur | Nature | Comment re-mesurer |
|---|---|---|---|
| Registre officiel, empreinte d'entrée `sha256[:16]` | `60364f183bcd4dff` (**déplacée par #2571 / P24-100, pas par ce grain** ; le 10/12 : `e60489f028609693`) | mesuré | `python -I tools/458-derive-run-registry.py docs/dnn-localization/eav-content.csv <sortie>` — première ligne |
| Registre officiel, taille | 1 113 822 o (le 10/12 : 1 094 600 o) | mesuré | idem (`bytes 1113822`) |
| Enregistrements retirés | 21 → **3** | mesuré | idem, ligne `removed 3` |
| Enregistrements conservés | 652 → **670** | mesuré | idem, ligne `kept rows 670` |
| Empreinte de sortie `sha256` | `bf261cc0…` → **`6fa7a1e8e464601474e69d82f81a970a42f17c5d1899a9b86d452c5ce915a198`** (le 10/12 : `1ab5d009…` → `6d61f7c8…`) | mesuré | idem, ligne `output sha256 …` |
| Taille de la sortie | 1 104 544 o → **1 111 205 o** (+6 661) | mesuré | idem |
| Diff des deux dérivées | **18 ajoutées, 0 retirée, 0 modifiée, 652 communes identiques** | mesuré | voir §5 |
| Cellules non vides dans les 18 rangées ajoutées | 204 sur 270 (15 colonnes), dont **78 cellules de langue** (Title 24, Description 24, LinkText 24, Image 3, Window 3, Icon 0) | mesuré | §5 |
| Cellules `-review` dans le registre officiel | 40 | mesuré | §5 |
| Cellules `-review` dans la dérivée (avant et après) | 16 (inchangé) | mesuré | §5 |
| Plan de reinjection (7 langues hors `fr`) | 1 729 → **1 792** entrées (**+63**, 21 par entité) | mesuré (re-mesuré le 11/12 : identique) | §6 |
| Plan de base `fr` | 500 → **515** entrées (**+15**) | mesuré (re-mesuré le 11/12 : identique) | §6 |
| Entrées retirées du plan | **0** | mesuré | §6 |
| Cellules de pré-release des 3 `\|Link` dans le plan | **0** (les 24 restent dehors) | mesuré | §6 |

Les 18 rangées ajoutées sont **identiques au registre officiel, colonne par colonne, cellule par
cellule** — l'outil ne transforme jamais une cellule (filtre de rangées, pas de réécriture).

## 5. La preuve du diff (indépendante de l'outil d'écriture)

Les deux dérivées (avant = l'outil de `master` au commit `c18dd522`, règle des 21 rangées ; après =
l'outil de ce grain) sont dérivées du **même** registre officiel, puis comparées **au niveau des
enregistrements** — jamais par découpage de lignes : le registre contient des sauts de ligne *à
l'intérieur* de cellules entre guillemets (294 cellules avec LF, 34 avec CR ; 5 391 caractères de
fin de ligne — `raw.count(b"\n")` — pour 673 enregistrements, mesuré les 11 et 12/12), donc une
comparaison par ligne compterait faux.

```
ajoutees : 18 | retirees : 0 | modifiees : 0 | communes : 652
communes identiques octet pour octet : 652 / 652
```

Re-mesuré le 12/12 : mêmes chiffres, et l'ordre des 652 rangées communes est le même des deux
côtés (les 18 rangées ajoutées sont, elles, insérées à leur place de registre).

Les 18 rangées ajoutées : 6 champs × 3 entités, chacune **identique au registre officiel sur
toutes les colonnes**. Cellules non vides, toutes colonnes (15 par rangée, dont 7 structurelles) :
Title 15, Description 15, LinkText 15, Image 8, Window 8, Icon 7 → 68 par entité, **204** au total.
**Cellules de langue seules** (8 colonnes) : Title 24, Description 24, LinkText 24, Image 3,
Window 3, **Icon 0** → 26 par entité, **78** au total. C'est ce dernier compte que le plan de
reinjection voit (§6) : +63 = 3 champs × 7 langues × 3 entités, +15 = 5 champs × 3 entités pour la
base `fr`.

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

**Re-mesuré les 11 et 12/12, sur le registre de P24-100 :** chiffres **identiques** (1 729 → 1 792,
500 → 515, 0 retirée). Ce n'est pas un hasard : #2571 a **réécrit** 16 cellules de l'article 6
(`Teaser` et `Content` de 8EC968E1), qui étaient déjà non vides — le plan construit sur le
registre officiel compte **1 813 entrées dans les deux versions**, 0 ajoutée, 0 retirée (mesuré :
comparaison des ensembles `(entity_guid, field, lang)` entre les deux registres). Ce qui change
avec #2571, c'est le **contenu** de 14 entrées du plan, pas leur nombre (et de 2 entrées du plan
`fr` : `Teaser|fr` et `Content|fr`).

**Rejouable par un tiers, sans `web.config`.** Remarque 1 de la contre-revue et point 2 de la
revue NanoClaw : l'**interface en ligne de commande** du reinjecteur exige `DNNPlatform/web.config`
(non versionné), mais les deux fonctions qui portent ces chiffres — `build_plan` et
`build_fr_plan` — sont **pures** : elles ne lisent que les rangées du registre passé en argument.
La commande du §9 les appelle donc sans `web.config` ; la mesure du 10/12 était faite de la même
façon (import en lecture seule).

**Contre-mesure :** avec le retrait neutralisé dans une copie de l'outil, l'épingle de périmètre
l'arrête (`AssertionError: (673, 0, 673)`), rc ≠ 0, **aucune sortie écrite** (re-mesuré le 12/12 :
`rc=1`, sortie non écrite).

> **Note du 22/12 (§12).** Les 1 729 → 1 792 et 500 → 515 sont le delta du grain, à registre
> constant : **reconfirmé** le 22/12 (§12.2). Le niveau courant, lui, a changé — 1 813
> entrées et 521 bases `fr` sur la dérivée de `master` (1 834 et 524 sur le registre officiel
> lui-même) — et la contre-mesure rend aujourd'hui `(679, 0, 679)`.

## 7. Le contrat — 11 cas, et les mutants qui le prouvent

`tools/test_458-derive-run-registry.py` : **11 cas, 11 verts** (le 12/12, sur l'arbre du jour :
`Ran 11 tests in 6.543s` / `OK` ; le 11/12, sur le registre de P24-100 : `Ran 11 tests in
5.254s` / `OK` ; le 10/12 : 11 verts également). Std-lib seule, hors ligne, aucun artefact requis
— même exigence que le job CI `eav-derive-run-registry`.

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
d'abord, 11 cas verts, nombre comparé à la suite jouée en place). Rejouée le 11/12 sur le registre
de P24-100, ancre d'entrée ré-épinglée : **sortie identique à celle du 10/12, ligne pour ligne**
(`diff` des deux sorties : vide). Rejouée le 12/12 sur l'arbre du jour, après la réconciliation :
**sortie identique à celle du 11/12, ligne pour ligne** (`diff` des deux sorties : vide). Le
tableau est donc le même aux trois dates :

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

- **Aucune écriture au registre officiel par ce grain.** Son diff ne touche pas
  `docs/dnn-localization/eav-content.csv`. Sur `master`, le registre est à `60364f183bcd4dff`,
  1 113 822 octets, 673 enregistrements : il a bougé avec la fusion de P24-100 (#2571, 11/12),
  un **autre** grain — le 10/12, jour de la première mesure, il était à `e60489f028609693`,
  1 094 600 octets.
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
- **Le banc des 15 mutants n'est pas rejouable par un tiers** : il vit hors du dépôt (§7). Son
  bilan est une **mesure de l'auteur** ; ce qu'un tiers rejoue, c'est le contrat vert.
- **Le diff des deux dérivées n'a pas de script commité** : le script de comparaison est recopié
  tel quel au §9 (c'est la mesure de l'auteur), et il est rejouable par un tiers comme le reste
  du §9.

## 9. Comment rejouer

Tout ce qui suit est jouable par un tiers, sur l'arbre de `master`, **sans base, sans réseau et
sans `web.config`**. Les résultats attendus sont ceux **re-mesurés le 12/12** ; ils doivent
tomber à l'identique.

> **Note du 22/12 (§12).** Ce §9 se rejoue tel qu'écrit sur l'arbre du 12/12 (`5e40004a`).
> Sur `master`, §9.1 et §9.2 se jouent, mais §9.1 ne rend plus les valeurs annoncées, §9.3
> est refusée par l'épingle d'entrée de l'outil qu'il épingle, et §9.4 à §9.5 n'ont donc pas
> leur fichier d'entrée. Les commandes à jouer depuis le 17/12, et leurs résultats attendus,
> sont en §12.3.

### 9.1 La dérivée et ses deux empreintes

```bash
python -I tools/458-derive-run-registry.py docs/dnn-localization/eav-content.csv /tmp/derive.csv
```

Attendu (sortie rejouée le 12/12, rc 0) :

```
input sha256[:16] 60364f183bcd4dff bytes 1113822
removed 3
  - 494AB453-EC8B-4372-A6F7-A4A13A142153|Link
  - 8BF57CB5-4AC3-4E21-902C-32700B3C66BC|Link
  - AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F|Link
kept rows 670 | output sha256 6fa7a1e8e464601474e69d82f81a970a42f17c5d1899a9b86d452c5ce915a198 bytes 1111205
```

### 9.2 Le contrat (11 cas)

```bash
python -I tools/test_458-derive-run-registry.py
```

Attendu : `Ran 11 tests` puis `OK` (6,543 s le 12/12 sur ce poste ; la durée dépend de la machine,
le verdict non).

### 9.3 La dérivée d'avant — la référence est **épinglée**

```bash
git show c18dd522:tools/458-derive-run-registry.py > /tmp/derive-old.py
python -I /tmp/derive-old.py docs/dnn-localization/eav-content.csv /tmp/derive-old.csv
```

`c18dd522` est le commit de `master` qui porte la règle d'alors (retrait des 21 rangées). La
référence est **épinglée** parce que `origin/master` bouge : après la fusion de ce grain, il
portera la règle P24-109, et la comparaison n'aurait plus d'objet. (La version précédente de ce
§9 citait `origin/master` — c'est ce qui rendait le §6 non rejouable, remarque 1 de la
contre-revue du 10/12.) Attendu : `removed 21`, `kept rows 652`, sortie
`bf261cc03328b2b8bffb2cfbd50e75f768be3bf23133eccaf6a1295b3f84cfcb`, 1 104 544 o.

### 9.4 Le diff des deux dérivées, au niveau des **enregistrements**

Jamais par découpage de lignes : le registre a des sauts de ligne dans les cellules entre
guillemets. Le script ci-dessous (à copier **hors du dépôt**, à jouer depuis la racine du dépôt) :

```python
# diff-derivees.py : python -I diff-derivees.py derive-old.csv derive.csv
import csv, io, sys

def recs(p):
    return list(csv.reader(io.StringIO(open(p, "rb").read().decode("utf-8-sig"), newline="")))

def octets(r):
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\r\n").writerow(r)
    return buf.getvalue().encode("utf-8")

a, b = recs(sys.argv[1])[1:], recs(sys.argv[2])[1:]
sa, sb = {tuple(r) for r in a}, {tuple(r) for r in b}
communes_a = [r for r in a if tuple(r) in sb]
communes_b = [r for r in b if tuple(r) in sa]
print("ajoutees", len(sb - sa), "| retirees", len(sa - sb), "| communes", len(sa & sb),
      "| communes identiques octet pour octet",
      sum(1 for x, y in zip(communes_a, communes_b) if octets(x) == octets(y)), "/", len(communes_a))
```

Attendu le 12/12 : `ajoutees 18 | retirees 0 | communes 652 | communes identiques octet pour
octet 652 / 652`.

### 9.5 Le plan de reinjection, sans `web.config`

L'**interface en ligne de commande** du reinjecteur exige `DNNPlatform/web.config` (non
versionné) ; les deux fonctions qui portent ces chiffres — `build_plan` et `build_fr_plan` — sont
**pures** : elles ne lisent que les rangées du registre passé en argument. Le script ci-dessous
charge donc le reinjecteur **en lecture seule**, sans `web.config` :

```python
# plan.py : python -I plan.py derive-old.csv derive.csv
import csv, importlib.util, io, sys

spec = importlib.util.spec_from_file_location("reinj", "tools/458-eav-reinject.py")
reinj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reinj)

for p in sys.argv[1:]:
    rows = list(csv.DictReader(io.StringIO(open(p, "rb").read().decode("utf-8-sig"), newline="")))
    print(p, "plan", len(reinj.build_plan(rows)), "| base fr", len(reinj.build_fr_plan(rows)))
```

Attendu le 12/12 (le préfixe est le chemin du fichier passé en argument) :

```
derive-old.csv plan 1729 | base fr 500
derive.csv plan 1792 | base fr 515
```

### 9.6 Ce que le tiers doit retrouver

| Figure | Valeur attendue |
|---|---|
| Entrée | `60364f183bcd4dff` / 1 113 822 o / 673 enregistrements |
| Dérivée d'après | `removed 3`, `kept rows 670`, `6fa7a1e8…` / 1 111 205 o |
| Dérivée d'avant (épinglée `c18dd522`) | `removed 21`, `kept rows 652`, `bf261cc0…` / 1 104 544 o |
| Diff des deux | 18 ajoutées, 0 retirée, 652 communes identiques |
| Plan | 1 729 → 1 792 (+63), base `fr` 500 → 515 (+15) |
| Contrat | 11 cas, `OK` |

## 10. Suites

- **CI** : le job `eav-derive-run-registry` (`.github/workflows/python-tools-tests.yml`) rejoue
  les 11 cas sur le nouveau périmètre (673 → 3 → 670, les 3 `|Link` des entités P&P). *Remarque
  mineure de la revue du 11/12* : le job jouait `python` sans `-I`, alors que ce §9 écrit
  `python -I`. Le job joue désormais **`python -I`**, comme le §9 : la suite est en std-lib seule
  et n'importe aucun module du dépôt (elle résout l'outil par `__file__`), l'isolat ne change
  donc rien au verdict — mais la commande affichée est désormais la même partout. Les autres
  jobs du workflow gardent leur commande : ils ne sont pas de ce grain.
- **Contre-revue** : la contre-revue de po-2023 du 10/12 (`c.7581917785`) est **conforme** ; elle
  portait deux remarques — les chiffres du §6 non rejouables par un tiers (§9.5 y répond) et un
  erratum annulé (`c.7584021271`). La revue du 11/12 (`clusterManager-Myia`, `c.6292703377`,
  **CONCERNS**) signalait des épingles devenues fausses depuis #2571 et la même impossibilité de
  rejouer le §6 : cette réconciliation répond aux deux points. **Une contre-revue est demandée
  sur la tête réconciliée** (po-2023).
- **File #458** : P24-111 est **livré** (#2576, `0ca064e5`) ; P24-118 est un grain **nouveau**,
  qui bloque le tag `v2.0.0` (#134, `c.7648331263`) ; les autres grains de la file restent à leur
  place.
- **Erratum** : la fiche P24-107 (`2472-p24-107-appariement-accueil-2026-12-08.md`, §5) porte
  l'empreinte de sortie `1ab5d009…` / 1 085 322 o — **périmée** depuis ce grain, qui la remplace
  par `6d61f7c8…` / 1 091 983 o. La ligne est conservée telle quelle (instantané daté) ; l'erratum
  est daté du 10/12. Un **addendum daté du 12/12** est ajouté sous ce bloc : le registre ayant
  bougé avec #2571, la dérivation courante est `6fa7a1e8…` / 1 111 205 o.

## 11. Le récit de la réconciliation (11 → 12/12)

**Ce qu'il s'est passé.** #2571 (P24-100) a été mergée dans `master` le 11/12 à 00:16Z ; son
squash est `c18dd522`. Ce grain — P24-109, branche `fix/2472-p24-109-derivation-pp-links` —
était alors **en attente de réconciliation** : ses épingles (empreinte d'entrée, empreinte de
sortie, périmètre) dataient du registre d'avant #2571.

La session po-2024 du 11/12 a commencé cette réconciliation : `git merge origin/master`
(`c18dd522`), conflits résolus **dans l'index** sur `tools/458-derive-run-registry.py` et
`tools/test_458-derive-run-registry.py` (les deux épingles), contrat rejoué, batterie rejouée,
plan re-mesuré, puis la fiche §1, §4, §5, §6, §7 réécrite. **La session s'est interrompue vers
07:2xZ** (machine redémarrée) **avant le commit** : le clone principal était laissé en état de
fusion en cours, la fiche à moitié réécrite (§9, §10, §11 à faire), et l'en-tête de la fiche
annonçait déjà un §11 qui n'existait pas.

**Ce que la session du 12/12 a fait.** Elle n'a rien rejoué de neuf : elle a **vérifié l'artefact**
avant de le reprendre.

1. L'état du dépôt a été constaté : `MERGE_HEAD = c18dd522`, conflits résolus dans l'index, aucun
   commit de fusion, 23 fichiers en index, la fiche modifiée mais non indexée.
2. La résolution en index a été **rejouée** avant d'être crue : contrat 11/11 (`OK`), sortie
   `6fa7a1e8…` / 1 111 205 o sur l'entrée `60364f18…` / 1 113 822 o, `check` de l'index VERT,
   contrats de documentation 10/10 et 13/13.
3. **Toutes** les figures des §4, §5 et §6 ont été re-mesurées sur l'arbre du jour, par un script
   écrit pour l'occasion (hors du dépôt) : registre `60364f183bcd4dff` / 1 113 822 o / 673
   enregistrements, 294 cellules avec LF et 34 avec CR, 5 391 fins de ligne, diff 18 / 0 / 652,
   18 rangées ajoutées identiques au registre officiel sur toutes les colonnes, 204 cellules non
   vides dont 78 de langue, `-review` 40 dans le registre et 16 dans la dérivée (clés `6A24AE92`
   et `C50AC298`), plan 1 729 → 1 792 et base `fr` 500 → 515, plan construit sur le registre
   officiel 1 813 → 1 813 avec 14 entrées de contenu changé. Résultats **identiques** à ceux de
   la session du 11/12.
4. Un défaut de rédaction a été corrigé dans la docstring de l'outil (une phrase tronquée par
   l'interruption) — **sans effet sur le comportement** : l'empreinte de sortie est inchangée,
   re-mesurée après la correction.
5. Le §9 a été écrit pour qu'un tiers rejoue tout, avec la référence de la dérivée d'avant
   **épinglée** (`c18dd522`) — la version précédente citait `origin/master`, qui bouge.
6. La suite a été rejouée **sur l'arbre final** : 11 cas verts (6,543 s) et batterie de 15
   mutants rejouée hors du dépôt, sortie **identique ligne pour ligne** à celle du 11/12 (`diff`
   des deux sorties : vide).

**Ce que la session du 12/12 n'a pas fait.** Elle n'a pas squashé et n'a pas fusionné la
branche : `master` y a été intégré par des **commits de fusion** (jamais de rebase, jamais de
force-push), et le squash final reste l'affaire du coordinateur (ai-01). La publication de la
tête réconciliée, la contre-revue et le verdict CI sont postérieurs à cette fiche.

## 12. Addendum du 22/12 — le §6 re-mesuré sur `master`, et le rejeu du §9 rendu à nouveau jouable

**D'où vient ce grain.** Les deux revues du 10 et du 11/12 (`c.7581917785`, `c.6292703377`)
demandaient un erratum : les figures du §6, marquées « mesuré », n'étaient pas rejouables par
un tiers, parce que le reinjecteur exige `web.config`. Il a été livré dans la tête
réconciliée de #2574 — le paragraphe « Rejouable par un tiers, sans `web.config` » du §6 et
le §9.5 — et la contre-revue du 12/12 (`c.7651712442`, sur `baca6c28`, **conforme**) a levé
sa remarque 1. La rangée P24-109 du corps de #458 porte pourtant, depuis cette fusion :
« Reste l'erratum P24-109 §6 (po-2024) ». Or cet objet est **retombé** depuis #2618 (17/12) :
sur `master`, un tiers ne rejoue plus le §6 avec ce que la fiche donne. Cet addendum le
relève, et ne fait rien d'autre.

**Ce que la mesure trouve.** Les sections 4 à 9 ci-dessus sont un **instantané du 12/12** :
exactes pour les deux dérivées qu'elles comparent, elles ne se rejouent plus telles quelles
sur `master` depuis que le registre officiel a bougé deux fois — #2618 le 17/12 et #2639 le
20/12. Aucune ligne de ces sections n'est modifiée : l'en-tête et les sections 4, 6 et 9
portent une note datée du 22/12 qui renvoie ici. Tout ce qui suit est **mesuré** le 22/12 sur
`master` = `4e7b18c9`, en lecture seule — outils et registres tirés de `git` en blobs, sans
base, sans réseau, sans `web.config`.

### 12.1 Ce que le §9 donne aujourd'hui

| Étape du §9 | Rejouée le 22/12 sur `master`, telle qu'écrite | Verdict |
|---|---|---|
| §9.1 — la dérivée courante | entrée `eb0800b4a1db0a1f` / 1 195 433 o, `removed 3`, `kept rows 676`, sortie `02bef4584974a376e47fd88a25ba8109dcfd7bf5087eb00e7098cb42fe90a2f2` / 1 192 822 o, rc 0 | **jouable**, mais ce ne sont plus les valeurs annoncées |
| §9.2 — le contrat | `Ran 11 tests`, `OK`, exit 0 | **jouable**, identique |
| §9.3 — la dérivée d'avant | `AssertionError: STOP: input is not the official registry`, rc 1, aucune sortie écrite | **refusée** |
| §9.4, §9.5 — diff des dérivées, plans | il leur manque `derive-old.csv` | **injouables telles qu'écrites** |
| §9.6 — ce que le tiers doit retrouver | — | valeurs du 12/12 ; celles du 22/12 sont en §12.2 |

**Cause, mesurée.** L'outil épinglé par §9.3 (`c18dd522`) n'accepte qu'une entrée
`60364f183bcd4dff` : c'est son épingle d'entrée, et elle est voulue — c'est le cas 8 du
contrat, « un registre muté doit être refusé ». Le refus date de **#2618** (P24-120,
`92be21fa`, 17/12), la première fusion qui a déplacé le registre officiel depuis le 12/12 :
l'outil épinglé refuse déjà le registre `ba68f79b60d7e41c` / 1 178 953 o de ce commit — même
refus, rc 1. #2639 (P24-112, `ffc6261d`, 20/12) a ensuite ré-épinglé l'outil **courant** sur
`eb0800b4…` : §9.1 reste jouable ; §9.3 ne peut plus l'être, puisque l'outil qu'il épingle ne
change pas et que le registre, lui, a changé.

**La règle que §9.3 ne disait pas : une dérivation n'accepte que son propre registre
d'entrée.** Une comparaison « avant / après » se fait donc à registre constant — l'outil
d'avant, l'outil d'après et le registre **du même commit**, chacun tiré par `git show
<commit>:<chemin>`.

### 12.2 Les chiffres du §6, re-mesurés

Trois dérivations — outils et registres lus en blobs, chacun joué par `python -I` :

| | Outil (commit) | Registre (commit) | Entrée | Sortie | rc |
|---|---|---|---|---|---|
| A — « avant » | `c18dd522` | `c18dd522`, le sien | `60364f183bcd4dff` / 1 113 822 o | `bf261cc03328b2b8bffb2cfbd50e75f768be3bf23133eccaf6a1295b3f84cfcb` / 1 104 544 o, 652 rangées | 0 |
| B — « après » du 12/12 | `5e40004a` (P24-109) | `c18dd522`, **le même que A** | `60364f183bcd4dff` | `6fa7a1e8e464601474e69d82f81a970a42f17c5d1899a9b86d452c5ce915a198` / 1 111 205 o, 670 rangées | 0 |
| C — aujourd'hui | `4e7b18c9` | `4e7b18c9`, le sien | `eb0800b4a1db0a1f` / 1 195 433 o | `02bef4584974a376e47fd88a25ba8109dcfd7bf5087eb00e7098cb42fe90a2f2` / 1 192 822 o, 676 rangées | 0 |

Les sorties de A et de B sont celles qu'annonçaient §9.3 et §9.1 le 12/12 : la référence
épinglée tient, à condition de lui donner **son** registre. Croisés, les refus sont
symétriques — quatre combinaisons mesurées (A sur le registre de C, A et B sur celui de
`92be21fa`, C sur celui de A), toutes rc 1, aucune sortie écrite.

| Comparaison | Plan (7 langues hors `fr`) | Base `fr` | Retirées | Attribution — différence des clés `(entity_guid, field, lang)` |
|---|---|---|---|---|
| A → B : **le grain P24-109 seul** | 1 729 → **1 792** (**+63**) | 500 → **515** (**+15**) | 0 | les 3 entités P&P, et rien qu'elles : 21 entrées chacune (`Title`, `Description`, `LinkText` × 7 langues) ; base `fr` 5 chacune (`Title`, `Description`, `LinkText`, `Image`, `Window`) — **identique au §6** |
| B → C : les deux fusions postérieures | 1 792 → **1 813** (**+21**) | 515 → **521** (**+6**) | 0 | l'article 8 `B9492027-7B72-44CE-82C0-937C491B44EC` seul : 21 entrées (`Title`, `Teaser`, `Content` × 7 langues) et 6 bases `fr` (`Title`, `Image`, `CropAnchor`, `Teaser`, `Content`, `UrlKey`) — ses 6 rangées, entrées par **#2618** seul |
| A → C : aujourd'hui contre la référence | 1 729 → **1 813** (**+84**) | 500 → **521** (**+21**) | 0 | +63 et +15 du grain, +21 et +6 de l'article 8 ; rien d'autre |

L'instrument n'a pas bougé : `tools/458-eav-reinject.py` est le même blob
(`cc46a308cacd359342b7e7196d9967f16380271e`) sur `5e40004a` et sur `4e7b18c9` — aucune fusion
ne l'a touché depuis `c18dd522`.

**#2639 (P24-112) n'a changé aucun compte — mesuré.** L'état d'après #2618 et d'avant #2639
s'obtient avec l'outil et le registre de `92be21fa` : entrée `ba68f79b60d7e41c`, sortie
`9ae50b7362a8e3774ef7ab32ef1148b447ffb54288805c36866bbdb80978d17e` / 1 176 342 o, 676
rangées, plan **1 813**, base `fr` **521**. De cette dérivée à C : 676 rangées communes, **15
modifiées (105 cellules), 0 ajoutée, 0 retirée**. Le plan a une entrée par cellule de langue
non vide (`build_plan`) : il en compte autant avant qu'après.

**Ce que le §6 garde d'exact — reconfirmé à registre constant (A → B).** 63 entrées de plan
et 15 bases `fr` ajoutées, 0 retirée ; 18 rangées ajoutées, 0 retirée, 652 communes
identiques octet pour octet (652 / 652) ; les 18 rangées ajoutées portent 204 cellules non
vides dont 78 de langue (`Title` 24, `Description` 24, `LinkText` 24, `Image` 3, `Window` 3,
`Icon` 0) ; 16 cellules `-review`, **aucune** des 3 entités P&P, et aucune rangée `|Link` de
ces entités. Les quatre dérivées jouées ici (A, B, l'état d'avant #2639, C) rendent les mêmes
trois comptes — 16, 0, 0 — et chacune de leurs rangées est identique à son registre d'entrée
sur les 15 colonnes.

**Ce qui change au 22/12 : le niveau, pas le delta.**

| Figure | 12/12 (§4, §6) | 22/12 sur `master` |
|---|---|---|
| Entrée | `60364f183bcd4dff` / 1 113 822 o | `eb0800b4a1db0a1f` / 1 195 433 o |
| Périmètre | 673 → 3 → 670 | **679 → 3 → 676** |
| Sortie | `6fa7a1e8…` / 1 111 205 o | **`02bef458…` / 1 192 822 o** |
| Plan sur la dérivée | 1 792 | **1 813** |
| Base `fr` sur la dérivée | 515 | **521** |
| Plan sur le registre officiel | 1 813 | **1 834** |
| Base `fr` sur le registre officiel | 518 (mesuré le 22/12 sur le registre de `c18dd522` ; le §6 ne le donnait pas) | **524** |

L'écart entre registre officiel et dérivée — 21 entrées et 3 bases — est le même aux deux
dates : par construction, la dérivée est le registre officiel moins les 3 `|Link`.

**La contre-mesure du §6, rejouée** — des copies de l'outil de `master`, sur l'entrée
`eb0800b4…`. Numérotation propre à cet addendum, sans rapport avec les M1 à M15 du §7 :

| Copie de l'outil | rc | Sortie | Ce qui l'arrête (ligne de l'outil) |
|---|---|---|---|
| N1 — retrait neutralisé (`drop` toujours faux) | 1 | non | épingle de périmètre : `AssertionError: (679, 0, 679)` (239) |
| N2 — règle des 21 rangées d'avant P24-109 | 1 | non | épingle de périmètre : `(679, 21, 658)` (239) |
| N3 — les 3 `Description` retirées en plus des 3 `Link` | 1 | non | épingle de périmètre : `(679, 6, 673)` (239) |
| N4 — une `Description` retirée, périmètre **ré-épinglé** sur la copie (679 → 4 → 675) | 1 | non | épingle de **présence** des `Description` : `AssertionError` nue (240) |
| Témoin — l'outil de `master`, sans modification | 0 | oui | — : `kept rows 676`, `02bef458…` / 1 192 822 o |

N1 est la contre-mesure du §6 ; elle rend aujourd'hui `(679, 0, 679)` au lieu de `(673, 0,
673)` — 6 enregistrements de plus, les 6 de l'article 8. **Limite** : N3 est arrêtée par
l'épingle de périmètre, qui vient avant celle des `Description` ; seule N4, périmètre
neutralisé, démontre l'épingle de présence — c'est le cas (i) du test 11 du contrat.

### 12.3 Comment rejouer (remplace §9.3 à §9.5 depuis le 17/12)

Depuis la racine du dépôt, sur `master` ≥ `ffc6261d`, sorties hors du dépôt. Recopier
d'abord, tels quels et hors du dépôt, les deux blocs `python` des §9.4 et §9.5 en
`/tmp/diff-derivees.py` et `/tmp/plan.py` ; `plan.py` charge `tools/458-eav-reinject.py` par
chemin relatif, il se joue donc depuis la racine.

```bash
# A — « avant » : l'outil et le registre du même commit
git show c18dd522:tools/458-derive-run-registry.py > /tmp/derive-A.py
git show c18dd522:docs/dnn-localization/eav-content.csv > /tmp/reg-A.csv
python -I /tmp/derive-A.py /tmp/reg-A.csv /tmp/derive-A.csv
# B — « après » : l'outil de P24-109, sur le MÊME registre que A
git show 5e40004a:tools/458-derive-run-registry.py > /tmp/derive-B.py
python -I /tmp/derive-B.py /tmp/reg-A.csv /tmp/derive-B.csv
# C — aujourd'hui : la commande du §9.1, inchangée
python -I tools/458-derive-run-registry.py docs/dnn-localization/eav-content.csv /tmp/derive-C.csv
# le diff du §9.4, inchangé, sur A et B
python -I /tmp/diff-derivees.py /tmp/derive-A.csv /tmp/derive-B.csv
# les plans du §9.5, inchangés, sur les trois
python -I /tmp/plan.py /tmp/derive-A.csv /tmp/derive-B.csv /tmp/derive-C.csv
```

Attendu — première et dernière ligne de chacune des trois dérivations, dans l'ordre A, B, C :

```
input sha256[:16] 60364f183bcd4dff bytes 1113822
kept rows 652 | output sha256 bf261cc03328b2b8bffb2cfbd50e75f768be3bf23133eccaf6a1295b3f84cfcb bytes 1104544
input sha256[:16] 60364f183bcd4dff bytes 1113822
kept rows 670 | output sha256 6fa7a1e8e464601474e69d82f81a970a42f17c5d1899a9b86d452c5ce915a198 bytes 1111205
input sha256[:16] eb0800b4a1db0a1f bytes 1195433
kept rows 676 | output sha256 02bef4584974a376e47fd88a25ba8109dcfd7bf5087eb00e7098cb42fe90a2f2 bytes 1192822
```

puis `ajoutees 18 | retirees 0 | communes 652 | communes identiques octet pour octet 652 /
652`, et `plan 1729 | base fr 500` (A), `plan 1792 | base fr 515` (B), `plan 1813 | base fr
521` (C) — chaque ligne préfixée par le chemin du fichier passé en argument.

**Contrôle inverse.** `python -I /tmp/derive-A.py docs/dnn-localization/eav-content.csv
/tmp/x.csv` rend le refus d'épingle du §12.1, rc 1, et n'écrit pas `/tmp/x.csv`.

Quand le registre bougera de nouveau, A et B ne changeront pas (ils sont épinglés) ; C
changera, et la table de §12.2 sera à re-mesurer. L'en-tête de l'outil
(`tools/458-derive-run-registry.py`, « Empreinte de sortie attendue » puis « Historique »)
tient, lui, une empreinte de sortie par empreinte d'entrée.

### 12.4 Ce que cet addendum ne fait pas

- Il ne touche ni l'outil, ni son contrat, ni le registre, ni le reinjecteur : aucune
  écriture en base, aucun rendu. Seuls cette fiche et sa rangée d'index changent.
- Il ne rejoue pas le banc des 15 mutants du §7 : hors du dépôt, il reste une mesure de
  l'auteur (§8). Les quatre copies du §12.2 sont une mesure de la lane du 22/12, hors du
  dépôt.
- Il ne corrige pas la fiche P24-107 : son addendum du 12/12 (§5) nomme « courant » le
  registre `60364f18…` et la dérivée `6fa7a1e8…`, et renvoie au §9 de celle-ci pour le rejeu.
  Daté, il est exact pour son jour et périmé pour aujourd'hui ; la mesure du 22/12 est ici.

*po-2024*
