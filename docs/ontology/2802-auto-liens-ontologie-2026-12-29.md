# P24-201 (#2802) — l'ontologie publiée ne se relie plus à elle-même

**Date :** 2026-12-29 · **Grain :** P24-201 · **Issue :** [#2802](https://github.com/ArgumentumGames/Argumentum/issues/2802) · **Lane :** po-2024

> **Ce que ce document constate.** L'ontologie publiée des fallacies portait **77 relations d'un concept vers lui-même** sur 867 relations (8,9 %), et 77 annotations de même nature. Elles sont retirées : l'artefact commité en porte **0**, et deux contrôles (un contrat xUnit, un instrument Python) rougissent si une revient.

---

## 1. Ce qui se passe

L'IRI d'un concept est le fragment épinglé sur son PK ([`OwlIriRegistry`](../../Generation/Converters/Argumentum.AssetConverter/Ontology/OwlIriRegistry.cs)). **89 fragments sur 1 408 PK sont portés par 2 ou 3 PK distincts** : la taxonomie range la **même fallacie sous deux familles**. « Preuve anecdotique » est ainsi en `1.1.2.1` (*Insuffisance*, PK 34) et en `6.3.1.1.2.3.4` (*Tricherie*, PK 1087) — les deux nœuds sont `anecdotalEvidence`.

Tant qu'on ne lit que les concepts, cela se défend : c'est le même sophisme, vu depuis deux familles. Mais la taxonomie relie souvent les deux emplacements entre eux. Une fois les noms fusionnés, ce lien devient « Preuve anecdotique est apparentée à Preuve anecdotique » — il ne dit rien.

La garde du générateur ne le voyait pas :

```csharp
if (targetFallacy == fallacy) continue;   // comparaison d'OBJETS
```

Deux nœuds distincts sont deux objets distincts : la garde passe, et l'arête sort. C'est **l'IRI** qu'il fallait comparer.

## 2. Mesures

Toutes mesurées sur l'artefact commité et sur le corpus de `master` (`d712e60f`), le 29/12.

| | Avant | Après |
|---|---:|---:|
| relations dans `argumentum.owl` | 867 | 790 |
| dont relations d'un concept vers lui-même | **77** | **0** |
| annotations d'un concept vers lui-même | 77 | **0** |
| triplets crossLink uniques (verbe, sujet, cible) | 662 | 608 |
| concepts portant au moins un lien crossLink (sujets distincts d'une assertion crossLink) | 508 | 485 |
| concepts sujets d'au moins une relation, crossLink **ou** attaque AIF | 605 | 586 |
| auto-liens dans `aif-relations-graph.csv` | **59** sur 674 | **0** sur 615 |
| auto-liens dans `argumentum_virtues.owl` | 0 sur 364 | 0 sur 364 |

**Correction du 30/12 (contre-lecture de web2 sur #2806).** La ligne « concepts portant au moins un lien crossLink » lisait **605** dans la colonne « avant » : ce nombre est celui des sujets d'une relation **quelconque** — crossLink **ou** attaque AIF (508 + 97 sujets propres à la couche AIF) — c'est-à-dire la définition de la ligne du dessous. Les deux colonnes se lisent maintenant sous la même définition : **508 → 485** en ne comptant que les liens crossLink, **605 → 586** en comptant aussi les attaques AIF. Re-mesuré le 30/12 sur les deux artefacts commités (`master` `d712e60f` et la tête de la PR) avec le lecteur de `tools/2802-auto-liens-ontologie.py` : 867 et 790 relations lues (témoin de non-vacuite), 722 et 645 assertions crossLink, 77 et 0 auto-liens. Aucune propriété de l'artefact ne s'appelle « crossLink » : ce sont les huit verbes de la table du générateur, l'autre propriété d'assertion étant `aifAttackedNode`.

**Deux comptes repris sous mesure (30/12, contre-lecture de web2 sur #2806).** (1) *La couche AIF a décalé de 17 lignes, non de 19.* Dans `OwlGeneratorConfig.cs`, le bloc `if (!string.IsNullOrWhiteSpace(fallacy.AIFAttackType))` ouvrait à la ligne 369 et fermait à la ligne 383 ; il ouvre à la ligne 386 et ferme à la ligne 400, et ses trois instructions d'émission passent de 371 / 378 / 381 à 388 / 395 / 398 : **+17** partout. Le grain ajoute bien 19 lignes au fichier, mais en trois blocs (+5 après la ligne 344, +12 après la ligne 357, +2 après la ligne 386), et les deux dernières sont écrites **sous** la couche AIF, qui ne les voit pas. Les références de `docs/ontology/README.md` (`:330-400`, `386-400`, instructions aux lignes 388, 395 et 398) sont justes ; la cause que cette fiche leur donnait était fausse. Re-mesure : `git diff -U0 9c414258 f02e9e2e -- Generation/Converters/Argumentum.AssetConverter/Ontology/OwlGeneratorConfig.cs`. (2) *Le contrat d'insertion joue 40 tests, non 12.* Le message de fusion de #2806 dit « contrat d'insertion 12 OK ». Le banc `tools/test_458-p24-97-insert.py` compte **40** tests depuis le 29/12 (`38cad30a`) — 15 le 25/12, 19 le 26/12, 32 le 27/12 — et ce grain ne l'a pas touché : il en comptait déjà 40 sur le parent du grain (`9c414258`). Rejoué le 30/12 sur `master` : `Ran 40 tests`, `OK`. Le « 12 » est le compte du 21/12, celui que porte la fiche [`2654-p24-135-cadre-relations-fiche-2026-12-21.md`](../quality/2654-p24-135-cadre-relations-fiche-2026-12-21.md) — une figure recopiée au lieu d'être reprise (`AGENTS.md` §4). Un message de fusion ne se réécrit pas ; la correction vit ici.

Répartition des 77 (mesurée) : `isRelatedTo` 40, `predatesOn` 16, `leverages` 14, `denounces` 6, `allows` 1.

**Le compte est prédit, pas constaté.** En ne retenant que les arêtes dont la source et la cible portent le *même fragment* (collision de registre entre PK distincts), le modèle annonçait **57 arêtes** ; les quatre verbes symétriques doublent les 20 `isRelatedTo` → 37 + 40 = **77**. Les **44 IRI concernées** mesurées dans l'artefact sont exactement les 44 prédites (deux différences vides). Un instrument qui ne lit rien rendrait 0 : le témoin de non-vacuite est dans chaque script (867 assertions lues).

**Commandes de re-mesure** (depuis la racine du dépôt) :

```bash
python -I tools/2802-auto-liens-ontologie.py docs/ontology/argumentum.owl docs/ontology/argumentum_virtues.owl
# exit 1 si un auto-lien subsiste, 0 sinon
```

## 3. Ce qui a été changé

1. **`OwlGeneratorConfig.cs`** (boucle crossLink) — l'arête dont la cible porte le **même IRI** que la source est sautée ; le nombre de liens sautés est écrit dans le journal (`Logger.Log`).
2. **`tools/aif-attack-graph-export.py`** — l'export AIF écarte de même les auto-liens et en compte les sauts.
3. **`OwlSelfLinkContractTests.cs`** (nouveau) — contrat sur l'artefact publié : 0 relation et 0 annotation vers soi, sur les deux ontologies, avec un plancher de non-vacuite. Il **rougit** sur le fichier d'aujourd'hui (mesuré : 2 échecs sur `argumentum.owl`, 2 succès sur `argumentum_virtues.owl`).
4. **`OwlE2EGenerationValidationTests`** — le compte attendu des assertions crossLink retranche les liens repliés sur un même concept ; le calcul du corpus lit le registre de production (`OwlIriRegistry`), jamais une réplique de test.
5. **`docs/ontology/argumentum.owl`** — régénéré (`--generate-owl`) : le diff **ne retire que ces relations** (770 lignes supprimées, 0 ajoutée : 77 blocs d'assertion + 77 blocs d'annotation).
6. **`docs/ontology/aif-export/aif-relations-graph.csv`** — **59 lignes retirées, 0 ajoutée** (les lignes dont la source et la cible portent le même fragment).
7. **`docs/ontology/index.html`** — régénéré par `tools/133-ontology-index-page.py` (la page porte la taille et l'empreinte de l'artefact).
8. **`docs/ontology/README.md`** — le paragraphe « 89 identifiants servent à plusieurs nœuds », la taille de l'artefact, les comptes re-mesurés, et la référence de ligne périmée de l'émetteur (`:242` → `:310` et `:354`). Le 30/12, après la contre-lecture de web2 : la taille de l'OWL Vertus lue sur le **fichier suivi** (1 087 446 → 1 087 688 o) et la définition de la colonne « Size » ; les références de ligne de la couche AIF (`:330-382` / `369-382` → `:330-400` / `386-400`), décalées de **17 lignes** — et non des 19 que le grain ajoute au générateur (les deux comptes sont repris au §2).

**Reproduction de l'artefact.** Avant la correction, la régénération locale de `--generate-owl` reproduisait le fichier commité **à l'octet près** (sha256 `53fcae78…` pour les deux) : la chaîne est reproductible sur ce poste, et le diff de l'artefact est donc imputable à la seule correction.

## 4. Ce qui n'est pas vérifié

- **La pose servie n'est pas faite.** Le fichier à la racine du site est une copie vive : sa mise à jour demande un **feu vert nommé**, puis la pose — hors de ce grain (« La pose sur le site vient après, sur feu vert nommé », #2802).
- **`docs/ontology/aif-export/aif-relations-graph.csv` reste en écart de 7 lignes** avec ce que produit l'outil aujourd'hui (615 lignes commitées contre 608 produites). Cet écart **précède** ce grain : l'export commité ne correspondait déjà pas à la sortie de l'outil (674 contre 662 avant correction). Je n'ai pas absorbé cette périmption dans le diff — elle mérite son propre dossier.
- Les **7 lignes** ne sont pas non plus un effet du correctif : le fichier commité est resté intact, seules les 59 lignes d'auto-liens ont été retirées.
- Le corpus (CSV) n'a **pas** été touché : le lien entre les deux occurrences reste dans le CSV, où il relie bien deux nœuds différents.
- L'ontologie des vertus n'est **pas** modifiée (octets identiques) : elle ne portait aucun auto-lien.

## 5. Les 11 identifiants aux titres français différents — constat, sans changement

Pour 11 des 89 identifiants, les nœuds ne portent pas le même titre français. C'est une question de **contenu** : rien n'y est changé ici, la liste est là pour que la décision soit prise par les maintainers.

| Identifiant | Nœuds |
|---|---|
| `amazingFamiliarity` | PK 64 « Familiarité inexpliquée » · PK 764 « Familiarité étonnante » |
| `appealToConfidence` | PK 75 « Appel à l'assurance » · PK 301 « Appel à la conviction » |
| `deepity` | PK 206 « Effet puits » · PK 307 « Appel à la pseudo-profondeur » |
| `firehoseOfFalsehood` | PK 460 « Lance à incendie du mensonge » · PK 915 « Lance à incendie de mensonges » |
| `gamblersFallacy` | PK 654 « Erreur du parieur » · PK 717 « Sophisme du joueur » |
| `idiosyncraticLanguage` | PK 821 « Langage idiosyncrasique » · PK 1304 « Langage idiosyncratique » |
| `lessIsBetterEffect` | PK 1042 « Effet « le moins est meilleur » » · PK 1239 « Effet « moins, c'est mieux » » |
| `notInventedHere` | PK 106 « Hyperlocalisation » · PK 1187 « Effet « pas d'ici » » |
| `onTheSpotFallacy` | PK 477 « Sophisme sur-le-champ » · PK 988 « Sophisme de l'improvisation » · PK 1348 « Sophisme de l'examen sur-le-champ » |
| `pseudoscience` | PK 695 « Pseudo-science » · PK 1271 « Pseudoscience » |
| `spreading` | PK 476 « Répandage » · PK 1300 « Déluge argumentatif » |

Les 78 autres identifiants partagés portent le même titre français dans leurs deux nœuds. **Aucune carte du jeu n'est dupliquée** : 0 identifiant partagé par deux cartes (mesure de l'issue #2802).

## 6. Ce qui a été décidé ailleurs

Les identifiants **ne changent pas** : ils sont publiés et gelés depuis #133, et OWL permet qu'un concept ait plusieurs parents. La correction porte sur **ce qui est écrit**, pas sur le nommage.

Refs #133, #498, #2790, #2802
