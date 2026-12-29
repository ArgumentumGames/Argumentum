# #498 — P24-196 : la couche d'attaque AIF des Vertus vaut 63 / 74 / 5 sur 142, et l'arête du sophisme est enfin gardée

**Lane** po-2024 · **Date** 2026-12-29 · **Base** master `0a24a16b` · **Issue** #498 · **Grain** P24-196 · **Contre-revue** ai-01

## 1. L'ordre

> **P24-196** (#498), documents et code : `docs/ontology/README.md` (lignes 82 à 85, 104 et 112) donne encore 206, 13 et 3 sur 222 pour les vertus ; le CSV donne 63, 74 et 5 sur 142. Re-mesurer avant d'écrire. Et les accolades manquantes de `OwlGeneratorConfig.cs`, lignes 372 à 376. Contre-revue ai-01.

**Ce que c'est** : deux moitiés dans un seul grain.

1. **Documentaire** — la colonne Vertus du tableau Layer 3 de `docs/ontology/README.md` (et deux autres endroits du même fichier) portait encore la répartition de l'instantané du 12/07/2026 : `206 undercut / 13 undermine / 3 rebut = 222`. Le CSV donne `63 / 74 / 5 = 142`.
2. **Code** — dans le générateur Fallacies, l'**assertion d'objet** `aifAttackedNode` était émise **hors** du garde `if (!string.IsNullOrWhiteSpace(fallacy.AIFAttackedNode))` que son indentation affirmait : les accolades manquantes. L'annotation était gardée, sa jumelle ne l'était pas.

La seconde moitié n'était **pas** visible dans les artefacts : le corpus actuel ne contient aucune rangée qui la réveille (mesuré, § 2.3). Il a donc fallu un contrôle synthétique pour la rendre prouvable.

## 2. Ce qui est mesuré (VERIFIE, master `0a24a16b`, 29/12/2026)

### 2.1 La répartition, par trois sources indépendantes

| Source | Fallacies | Virtues |
|---|---|---|
| CSV de taxonomie, colonnes lues **par leur nom exact** (`AIF_attackType`, `AIF_attackedNode`) | 145 = undercut 87 / undermine 53 / rebut 5 | **142 = undercut 63 / undermine 74 / rebut 5** |
| OWL commité, annotations `aifAttackType` | 145 (87 / 53 / 5) | 142 (63 / 74 / 5) |
| OWL commité, assertions d'objet `aifAttackedNode` | 145 (RA 87 / I 53 / CA 5) | 142 (RA 63 / I 74 / CA 5) |
| export `aif-attack-edges.csv` / `aif-virtues-attack-edges.csv` | 145 | 142 |

Les trois sources concordent, et le 63 / 74 / 5 annoncé par le pool est confirmé.

Les exports voisins, eux, sont exacts et **inchangés** : `aif-virtues-good-tenor.csv` compte **222** rangées (vue V-B) et `aif-virtues-schemes.csv` **14** (les schémas d'argument). C'est le « 222 » de l'instantané — une **population** de vertus, non un compte d'arêtes typées.

### 2.2 L'instantané du 12/07/2026, conservé comme tel

Le tableau Layer 3 annonçait `206 / 13 / 3 = 222` pour les Vertus : la somme est cohérente avec la ligne `AIF attack-typed | 145 | 222` du §3. C'est l'état de juillet, pas l'état du jour — d'où la correction datée apportée à `docs/ontology/README.md` (§ 5).

### 2.3 Les deux mesures qui disent que le défaut dort

| Mesure | Valeur | Sens |
|---|---|---|
| Rangées typées **sans** nœud attaqué (les deux CSV) | **0** | rien dans le corpus actuel ne déclenche l'assertion non gardée |
| IRI au **namespace AIF nu** (`http://www.arg.dundee.ac.uk/aif#`, sans fragment) dans les deux OWL commités | **0** | la signature du défaut n'a jamais été émise dans un artefact |

### 2.4 Les lignes structurelles (inchangées, re-mesurées)

`argumentum.owl` : `skos:broader` 1 407 · `skos:inScheme` 1 408 · `skos:prefLabel` 2 816 — les trois valeurs de la note de fraîcheur reproduisent exactement.

## 3. Le défaut, et ce qu'il aurait fait

`OwlGeneratorConfig.CreateOwlDocument` (seconde passe) émettait :

- l'annotation `aifAttackType` — si `AIF_attackType` est rempli ;
- l'annotation `aifAttackedNode` — si `AIF_attackedNode` est rempli ;
- l'**assertion d'objet** `aifAttackedNode` — **sans condition**.

Un jour où une rangée porte un type d'attaque sans nœud visé (les valeurs Fallacies sont écrites **à la main par groupe**, #2194–#2290), le générateur aurait produit l'une des deux signatures, mesurées sur le contrôle rouge (§ 4) :

- **cellule `null`** → `NullReferenceException` sur `AIFAttackedNode.Trim()` — la génération de l'OWL s'interrompt ;
- **cellule vide ou blanche** → une arête vers `http://www.arg.dundee.ac.uk/aif#`, le namespace AIF **sans fragment** : une arête vers *aucun* nœud, que rien ne distingue d'une arête réelle dans un tableur.

Le générateur Vertus (`VirtueOwlGeneratorConfig.cs`, lignes 271-288) a la forme correcte depuis le début : l'annotation **et** l'assertion sont sous le même garde. C'est la forme que le générateur Fallacies reprend maintenant.

## 4. Le contrôle

Nouveau fichier `Generation/Converters/Argumentum.AssetConverter.Tests/Ontology/OwlAifAttackEmissionTests.cs` — 5 cas.

- **Corpus synthétique** de 2 à 3 rangées, avec des **pk réels** (`0`, `1`, `2`, `4` : le générateur refuse un pk inconnu, P24-34) et les cellules AIF surchargées.
- **Canal de production** : la méthode privée `CreateOwlDocument` est invoquée par réflexion — la forme déjà employée par `OwlE2EGenerationValidationTests` pour le validateur de production. Une réplique écrite côté test ne prouverait rien (leçon #2332).
- **Lecture des octets publiés** (OWL2XML), pas d'un modèle en mémoire : l'artefact est la vérité, le lecteur OWLSharp a ses pertes connues (#133).
- Les **trois** variantes de cellule vide sont couvertes : `null`, `""`, `"   "`.

### 4.1 Rouge sans le correctif, vert avec

| Générateur | Résultat mesuré |
|---|---|
| `0a24a16b` (sans les accolades) | `Échoué! - échec : 3, réussite : 2, ignorée(s) : 0, total : 5` — les trois variantes de cellule vide |
| avec les accolades | `Réussi! - échec : 0, réussite : 5, ignorée(s) : 0, total : 5` |

Les deux signatures du défaut, en clair dans la sortie rouge :

- `""` et `"   "` : `Expected NodeAssertions(doc) to be empty … { Item1 = "https://www.argumentum.games/argumentum_fallacies.owl#sloppyArgument", Item2 = "http://www.arg.dundee.ac.uk/aif#" }` — l'arête vers le namespace nu ;
- `null` : `System.NullReferenceException` à `OwlGeneratorConfig.cs:line 376`.

### 4.2 Les deux autres cas sont des gardes, pas des discriminants

Ils sont verts avant **et** après le correctif, et le disent dans leur nom : le nœud mesuré doit toujours produire l'annotation **et** l'assertion (l'arête reste **raisonnable**, #133), et une rangée sans type mais avec un nœud n'émet rien (le garde extérieur).

## 5. Les corrections apportées

| Fichier | Ce qui change |
|---|---|
| `Generation/Converters/Argumentum.AssetConverter/Ontology/OwlGeneratorConfig.cs` | Les **accolades manquantes** : l'assertion d'objet passe sous le même garde que son annotation. Diff = **6 lignes ajoutées, 0 supprimée** (2 accolades + 4 lignes de commentaire qui disent pourquoi). |
| `Generation/Converters/Argumentum.AssetConverter.Tests/Ontology/OwlAifAttackEmissionTests.cs` (nouveau) | Le contrôle du § 4 (5 cas). |
| `docs/ontology/README.md` | Layer 3 : colonne Vertus `206 / 13 / 3 = 222` → **`63 / 74 / 5 = 142`**, avec la note de re-mesure datée et le lien vers la présente fiche ; §3 : `AIF attack-typed` `222` → `142 †`, la légende disant que toutes les autres cellules restent l'instantané du 12/07/2026 ; § « exports » : arêtes typées `Virtues 222` → **`Virtues 142`** (les 222 good-tenor et les 14 schémas sont exacts et restent) ; note de fraîcheur du début de page : elle annonçait que les tableaux ne sont pas réécrits — elle dit désormais que **la couche AIF est réécrite et datée**, le reste restant l'instantané ; référence de lignes `OwlGeneratorConfig.cs:330-377` → **`330-382`**. |
| `docs/taxonomy/498-p24-196-attaques-aif-valeurs-2026-12-29.md` (nouveau) | La présente fiche. |

**Aucun CSV n'est touché.** Aucune ontologie n'est régénérée : sur le corpus actuel le correctif ne change aucun octet (0 rangée typée sans nœud, § 2.3).

## 6. Vu, non corrigé (hors grain)

1. **`docs/ontology/aif-export/README.md`, ligne 132** — « the same **222-virtue** population » : la population V-B (good-tenor) vaut bien 222, et la vue V-A n'en émet que 142. La phrase porte sur la population commune aux deux vues, pas sur un compte d'arêtes typées. Signalée, non réécrite : le grain porte sur `docs/ontology/README.md`.
2. **`docs/ontology/README.md`, ligne 61** — la citation `OwlGeneratorConfig.cs:242` pour la couche crossLink ne pointe plus sur l'émission (les lignes 310 à 367 à `0a24a16b`). Hors grain : la couche crossLink n'est pas concernée par P24-196.

## 7. Ce qui n'est pas vérifié

- **Aucune régénération** (`--generate-owl`) n'a été lancée : le correctif ne change aucun octet des artefacts publiés sur le corpus actuel, mais cela est **déduit** des mesures du § 2.3, non observé sur une régénération. La CI ne régénère pas l'OWL.
- Le mapping réel d'une **cellule CSV vide** vers la propriété (`""` ou `null`) n'a pas été mesuré : les deux variantes sont couvertes par le contrôle, mais le cas réel du CSV n'a pas été observé.
- Les builds Debug/Release et les jobs CI sont lus **après** la poussée ; leurs résultats sont cités dans la PR, pas ici.
- Le défaut est propre à `OwlGeneratorConfig` : les autres générateurs (cartes, PDF, mind maps) n'ont pas été regardés.

## 8. Les commandes qui re-mesurent

Depuis la racine du dépôt.

```bash
python -I - <<'PY'
import csv, collections
for path in ('Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv',
             'Cards/Fallacies/Argumentum Virtues - Taxonomy.csv'):
    with open(path, encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        header = list(reader.fieldnames or [])
        for col in ('AIF_attackType', 'AIF_attackedNode'):
            assert col in header, (path, col)
        rows = list(reader)
    typed = [r for r in rows if (r['AIF_attackType'] or '').strip()]
    print(path)
    print('  rangees %d | typées %d | %s | typées sans noeud : %d'
          % (len(rows), len(typed),
             dict(collections.Counter(r['AIF_attackType'].strip() for r in typed)),
             sum(1 for r in typed if not (r['AIF_attackedNode'] or '').strip())))
PY
```

```bash
python -I - <<'PY'
import xml.etree.ElementTree as ET
def local(tag): return tag.rsplit('}', 1)[-1]
for path in ('docs/ontology/argumentum.owl', 'docs/ontology/argumentum_virtues.owl'):
    root = ET.parse(path).getroot()
    types, edges, bare = {}, {}, 0
    for el in root.iter():
        if el.get('IRI') == 'http://www.arg.dundee.ac.uk/aif#':
            bare += 1
        kids = list(el)
        prop = next(((k.get('IRI') or k.text or '') for k in kids
                     if local(k.tag) in ('AnnotationProperty', 'ObjectProperty')), '')
        if local(el.tag) == 'AnnotationAssertion' and prop.endswith('#aifAttackType'):
            lit = next((c.text for c in kids if local(c.tag) == 'Literal'), None)
            types[lit] = types.get(lit, 0) + 1
        elif local(el.tag) == 'ObjectPropertyAssertion' and prop.endswith('#aifAttackedNode'):
            ind = [k.get('IRI') for k in kids if local(k.tag) == 'NamedIndividual']
            if len(ind) >= 2:
                edges[ind[1]] = edges.get(ind[1], 0) + 1
    print(path, '| types', types, '| aretes', edges, '| namespace AIF nu', bare)
PY
```

```bash
python -I - <<'PY'
import csv, os, collections
d = 'docs/ontology/aif-export'
for name in ('aif-attack-edges.csv', 'aif-virtues-attack-edges.csv',
             'aif-virtues-good-tenor.csv', 'aif-virtues-schemes.csv'):
    with open(os.path.join(d, name), encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    split = collections.Counter((r.get('attack_type') or '').strip() for r in rows) if rows and 'attack_type' in rows[0] else {}
    print('%-34s %d lignes %s' % (name, len(rows), dict(sorted(split.items()))))
PY
```

Le contrôle du § 4 :

```bash
dotnet test "Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj" \
  --filter "FullyQualifiedName~OwlAifAttackEmissionTests"
```

*po-2024*
