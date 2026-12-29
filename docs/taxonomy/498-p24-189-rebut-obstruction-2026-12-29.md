# #498 — P24-189 : les cinq nœuds `rebut` sont dans la famille `Obstruction`, pas à l'appel aux conséquences

**Lane** po-2024 · **Date** 2026-12-29 · **Base** master `6cbbc57d` · **Issue** #498 · **Grain** P24-189 · **Contre-revue** ai-01

## 1. L'ordre

> **P24-189** (#498), documents seuls : `docs/ontology/README.md` et `docs/taxonomy/498-reconciliation-p1-closure.md` rangent les cinq nœuds `rebut` (PK 1280, 1281, 1282, 1313, 1361) sous l'appel aux conséquences ; dans le CSV ils sont dans la famille Obstruction. Corriger, et dire dans quel sens se lit `AIF_attackType`. Re-mesurer sur le CSV avant d'écrire.

**Ce que c'est** : deux documents d'indexation de la couche AIF affirmaient une localisation des cinq nœuds `rebut` que le CSV de prod contredit. La correction est **documentaire** : aucune cellule de `Cards/` n'est touchée, et la donnée n'a pas besoin d'être corrigée — c'est la prose qui l'était.

## 2. Ce qui est mesuré (VERIFIE, master `6cbbc57d`, 29/12/2026)

Source unique : `Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv` (1 408 rangées, UTF-8 BOM, CRLF), lue par le module `csv` avec `newline=''`.

### 2.1 Les cinq rangées `rebut` — et leur famille

| PK | `Famille` | `Sous-Famille` | `text_fr` | `AIF_attackType` | `AIF_attackedNode` |
|---|---|---|---|---|---|
| 1280 | **Obstruction** | — | Obstruction | `rebut` | `CA-node` |
| 1281 | **Obstruction** | Refus du débat | Refus du débat | `rebut` | `CA-node` |
| 1282 | **Obstruction** | Refus du débat | Relativisme abusif | `rebut` | `CA-node` |
| 1313 | **Obstruction** | Sabotage du débat | Évasion | `rebut` | `CA-node` |
| 1361 | **Obstruction** | Ad hominem | Procès en incohérence | `rebut` | `CA-node` |

**Les cinq sont dans la famille `Obstruction`.** Ce sont aussi les **seules** cinq rangées `rebut` du CSV : le compte `rebut` = 5 est exact, sa localisation ne l'était pas.

### 2.2 Ce que dit le CSV de l'appel aux conséquences

| PK | `Famille` | `text_fr` | `AIF_attackType` | `AIF_attackedNode` |
|---|---|---|---|---|
| 340 | **Influence** | Appel aux conséquences | `undermine` | `I-node` |

L'appel aux conséquences n'est pas un `rebut` : c'est un `undermine / I-node`.

### 2.3 La répartition famille × type d'attaque (mesure complète)

| `Famille` | undercut | undermine | rebut |
|---|---:|---:|---:|
| Abus de langage | 47 | 10 | 0 |
| Erreur de raisonnement | 12 | 2 | 0 |
| Erreur mathématique | 8 | 4 | 0 |
| Influence | 1 | 11 | 0 |
| Insuffisance | 10 | 6 | 0 |
| **Obstruction** | 1 | 6 | **5** |
| Tricherie | 8 | 14 | 0 |
| **Total** | **87** | **53** | **5** |

145 rangées typées sur 1 408 ; `rebut` = 5/145 = **3,4 %**. Les totaux 87/53/5 que les deux documents annoncent sont donc exacts ; seule la **localisation** était fausse.

### 2.4 L'autre affirmation des documents — elle tient

Les deux documents afirmaient que les sophismes relationnels (attaque personnelle, sophisme génétique, déplacement des buts) sont en `undermine` / `undercut` et non en `rebut`. Mesuré :

| PK | Rangée | Famille | Type |
|---|---|---|---|
| 1398 | Attaque personnelle | Obstruction / Ad hominem | `undermine` / `I-node` |
| 1371 | Sophisme génétique | Obstruction / Ad hominem | `undermine` / `I-node` |
| 973 | Moving the goalposts (Changement de cap) | Tricherie | `undermine` / `I-node` |

Cette phrase-là est **conservée telle quelle** dans les deux documents.

### 2.5 Deux sources indépendantes du CSV de prod

- `docs/ontology/aif-export/aif-attack-edges.csv` (export du 22/10, en-tête `attacker_pk, attacker_label, family, …, attack_type, attacked_node_type`) : les cinq `rebut` y sont, avec `family = Obstruction` (rangées 135, 136, 137, 140, 144).
- `docs/taxonomy/498-audit-18-anchors.csv` (audit des 18 ancres, juillet) : PK 340 → `undermine`, `I-node`, verdict `CLEAN`. L'audit de juillet **savait** déjà que l'appel aux conséquences n'était pas un `rebut` ; la phrase de localisation n'a pas suivi.

## 3. Dans quel sens se lit `AIF_attackType`

**La rangée est l'attaquant.** `AIF_attackType` est le type d'attaque **que ce sophisme commet**, et `AIF_attackedNode` le rôle du nœud visé dans l'argument d'autrui (`RA-node` = le lien d'application de la règle, `I-node` = une prémisse, `CA-node` = la conclusion). Jamais l'inverse : la rangée ne décrit pas l'attaque qu'elle **subit**.

Trois sources le disent, indépendantes l'une de l'autre :

1. **Le générateur** — `Generation/Converters/Argumentum.AssetConverter/Ontology/OwlGeneratorConfig.cs` : les deux propriétés sont déclarées aux lignes **330-332**, et l'annotation (`aifAttackType`) comme l'assertion (`aifAttackedNode`) sont portées par le **concept du sophisme** aux lignes **369-377**. Le sujet de l'arete est donc toujours le sophisme qui attaque, et l'objet la classe de nœud AIF (`http://www.arg.dundee.ac.uk/aif#RA-node`, `#I-node`, `#CA-node`). *(La référence `OwlGeneratorConfig.cs:262-300` que citait `docs/ontology/README.md` ne pointait plus sur ce bloc : elle a été corrigée.)*
2. **L'export** — `docs/ontology/aif-export/README.md` : « Each fully-modeled fallacy is an **attacker** that targets an **abstract AIF node-TYPE** … There is **no** "fallacy X attacks fallacy Y" adjacency in the source data. » Le graphe est **biparti** : attaquant → type de nœud, jamais attaquant → sophisme.
3. **L'en-tête de l'export CSV** — `attacker_pk, attacker_label, family, subfamily, subsubfamily, decimal_path, attack_type, attacked_node_type, …` : la rangée porte l'attaquant, la cible est le *type* de nœud.

## 4. Les corrections apportées

| Fichier | Ce qui change |
|---|---|
| `docs/ontology/README.md` § Layer 3 | Le sens de lecture est écrit (l'attaquant), la référence de lignes du générateur est rectifiée, et la localisation de `rebut` passe de « appeal-to-consequences » à la famille **`Obstruction`**, avec les cinq PK et la date de mesure. La phrase fausse est laissée visible, barrée par un encadré « Corrected on 29/12/2026 (P24-189) » : un document daté se corrige en montrant la correction, pas en effaçant l'erreur. |
| `docs/ontology/README.md` § Layer 3 | La date de re-mesure et le lien vers la présente fiche. |
| `docs/taxonomy/498-reconciliation-p1-closure.md` § 0 | Le sens de lecture est ajouté à la puce de la carte de nœuds ; la distribution finale est corrigée (les cinq `rebut` sont les `Obstruction`), avec la mention de la correction datée. |
| `docs/taxonomy/498-reconciliation-p1-closure.md` § 3 | Le paragraphe « Rebut rarity » est corrigé de la même façon. |

**Aucun CSV n'est touché**, ni aucun code : le grain est « documents seuls ».

## 5. Ce que je n'ai pas corrigé — deux constats voisins, mesurés

1. **La colonne Vertus du tableau Layer 3 de `docs/ontology/README.md` est périmée.** Elle annonce `206 undercut / 13 undermine / 3 rebut = 222`. Mesuré sur `Cards/Fallacies/Argumentum Virtues - Taxonomy.csv` (223 rangées) : **142** rangées typées, **63 undercut / 74 undermine / 5 rebut** — et l'export `docs/ontology/aif-export/aif-virtues-attack-edges.csv` (22/10) dit exactement 142 (63/74/5). Le « 222 » est le nombre de rangées *good-tenor*, pas de rangées attack-typed. C'est **hors du grain** (le grain porte sur les cinq `rebut` de Fallacies) : la correction est proposée à la contre-revue, qui peut l'ouvrir comme grain séparé. Le § 3 du même fichier (« AIF attack-typed | 145 | 222 ») et la ligne « Total | 145 | 222 » portent le même nombre périmé.
2. **`docs/taxonomy/498-aif-scaleup-phase1.md` § ligne 28** donne « appeal to consequences » comme *exemple* de `rebut`. C'est une pièce de phase, statut `historical`, indexée comme telle : je ne la réécris pas dans ce grain, je la signale. La même observation vaut pour `docs/taxonomy/498-aif-scaleup-phase3.md` (ligne 75), qui donne PK 340 en `undermine → premise` — **juste**, et qui corrobore la mesure.

## 6. Les commandes qui re-mesurent

Depuis la racine du dépôt :

```bash
python -I - <<'PY'
import csv
with open('Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv', encoding='utf-8-sig', newline='') as f:
    for row in csv.DictReader(f):
        if (row.get('AIF_attackType') or '').strip().lower() == 'rebut':
            print(row['PK'], '|', row['Famille'], '|', row['Sous-Famille'], '|', row['text_fr'], '|', row['AIF_attackedNode'])
PY
```

```bash
python -I - <<'PY'
import csv, collections
with open('Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv', encoding='utf-8-sig', newline='') as f:
    c = collections.Counter((r['Famille'], (r.get('AIF_attackType') or '').strip())
                            for r in csv.DictReader(f) if (r.get('AIF_attackType') or '').strip())
for k, v in sorted(c.items()):
    print(k, v)
PY
```

```bash
grep -n ",rebut," docs/ontology/aif-export/aif-attack-edges.csv
grep -n "^340," docs/taxonomy/498-audit-18-anchors.csv
```

*po-2024*
