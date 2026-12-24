# OWLSharp 5.3.0 perd 3 assertions au chargement de l'ontologie — 24/12/2026

**Constat.** La suite xUnit du convertisseur porte un test qui compare l'ontologie **versionnée**
(`docs/ontology/argumentum.owl`) au corpus **dérivé du CSV de taxonomie au moment du test** :

`Argumentum.AssetConverter.Tests.Ontology.OwlE2EGenerationValidationTests.LoadedOntology_CrossLinkAndAifCounts_MatchTheCorpusExactly`

Il compte **exactement** les annotations de chaque verbe `crossLink_*` (une assertion par cible
résolvable, ×2 pour les quatre verbes symétriques). Avec **OWLSharp 5.3.0**, le verbe `leverages`
donne **311** annotations au lieu des **314** attendues (le corpus compte 314 cibles résolvables).

## Matrice mesurée

Mesurée le 24/12 sur le poste `myia-po-2024`, dans un worktree détaché à `origin/master`
(`dd070d75`) où **seule** la version d'OWLSharp change — même ontologie versionnée, même CSV de
taxonomie, même test, même commande. Aucune autre variable n'est touchée entre les trois lignes.

| OWLSharp | OWLSharp.Extensions | Test `LoadedOntology_CrossLinkAndAifCounts_MatchTheCorpusExactly` |
|---|---|---|
| 5.0.0 (version de `master`) | 5.0.0 | **VERT** |
| 5.1.0 (version portée par la PR #2625) | 5.1.0 | **VERT** |
| 5.3.0 | 5.3.0 | **ROUGE** — 311 `#leverages` au lieu de 314 |

Commande :
`dotnet test "Generation/Converters/Argumentum.AssetConverter.Tests/Argumentum.AssetConverter.Tests.csproj" -c Debug --filter "FullyQualifiedName~LoadedOntology_CrossLinkAndAifCounts_MatchTheCorpusExactly"`

## Pourquoi ce n'est pas un artefact périmé

Le test compare deux choses : l'ontologie **versionnée** et le corpus **recalculé** à l'exécution.
Un écart peut donc venir (a) d'un CSV modifié sans régénération, (b) d'un câblage CSV→OWL modifié,
(c) d'un changement du chargeur qui perd des annotations.

Les deux premiers sont exclus par la chronologie du dépôt :

| Fichier | Dernier commit | Date |
|---|---|---|
| `Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv` | `a4371887` | 16/12 |
| `docs/ontology/argumentum.owl` | `fa2d1257` | 23/12 |

L'ontologie versionnée est **postérieure** à la dernière modification du CSV (`fa2d1257` descend de
`a4371887`) : l'artefact n'est pas périmé. Et dans la matrice ci-dessus, seul le **chargeur** change
— l'écart de 3 annotations lui est donc imputable.

## Décision

**OWLSharp 5.3.0 n'est pas une montée sûre** : elle est écartée dans la PR #2625, qui garde 5.1.0
pour `OWLSharp` et `OWLSharp.Extensions`. La cause probable (un changement de comportement du
lecteur RDF/XML entre 5.1.0 et 5.3.0) n'est pas établie ici : elle n'a pas été isolée plus avant,
et la régression suffit à écarter la version.

## Ce qu'il reste à faire

- Identifier le changement exact dans OWLSharp entre 5.1.0 et 5.3.0 qui perd 3 annotations au
  chargement (lecteur RDF/XML, résolution des cibles).
- Décider si OWLSharp 5.3.0 peut être reprise après régénération de l'ontologie, ou si elle doit
  rester écartée.

## Reproductibilité

Le worktree de mesure est retiré en fin de cycle ; la reproduction tient en trois lignes : changer
la seule version d'`OWLSharp` dans
`Generation/Converters/Argumentum.AssetConverter/Argumentum.AssetConverter.csproj`, reconstruire,
rejouer le test ci-dessus.
