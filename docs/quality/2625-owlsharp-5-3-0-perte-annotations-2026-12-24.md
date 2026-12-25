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

## La règle dependabot (grain P24-156, 25/12/2026)

La version écartée l'était **seulement** dans la PR #2625 : rien n'empêchait dependabot de la
reproposer la semaine suivante. La règle d'écart vit désormais dans `.github/dependabot.yml`
(bloc nuget) :

```yaml
- dependency-name: "OWLSharp"
  update-types: ["version-update:semver-minor", "version-update:semver-major"]
- dependency-name: "OWLSharp.Extensions"
  update-types: ["version-update:semver-minor", "version-update:semver-major"]
```

Trois points, tous mesurés :

1. **La classe est la mineure.** 5.1.0 → 5.3.0 est un *minor* : une entrée en `semver-major`
   (comme celles de `CsvHelper` ou `System.Management`) l'aurait laissée passer. C'est le piège
   déjà payé sur `Microsoft.Playwright`, dont l'entrée `semver-major` était inopérante parce que
   le paquet n'a jamais franchi son major.
2. **Les deux paquets.** `OWLSharp.Extensions` dépend d'`OWLSharp` : une montée du seul
   `OWLSharp.Extensions` résoudrait `OWLSharp` en 5.3.0 **par transitivité**, sans qu'aucune
   mention du chargeur rouge n'apparaisse dans la pull request.
3. **La règle tient.** Le contrôle `tools/test_2605-dependabot-owlsharp.py` (26 contrôles, std-lib
   seule, hors ligne) relit la règle et le pin du `.csproj`, vérifie que 5.3.0 et 6.0.0 sont
   écartés, que le correctif 5.1.1 passe, et **retire l'entrée pour la contre-épreuve** : sans
   elle, 5.3.0 reviendrait. Le job CI `p24-156-dependabot-owlsharp` le joue à chaque push.
   Depuis le grain P24-167 (25/12), le lecteur ne retient que les entrées **sous `ignore:` du
   bloc nuget de `directory: "/"`** (deux blocs nuget, ou une clé `ignore:` absente, le font
   rougir), reconnaît trois écritures YAML équivalentes (`update-types` en liste à puces, noms
   entre guillemets simples, commentaire en fin de ligne) et compare chaque candidat à sa
   **classe attendue** (5.1.1 → patch, 5.2.0 / 5.3.0 / 5.4.0 → minor, 6.0.0 → major).

**Les correctifs de sécurité ne sont pas retenus par cette règle.** `dependabot-core`
(`common/lib/dependabot/config/ignore_condition.rb`, `ignored_versions`) commence par
`return versions if security_updates_only` : pour une mise à jour de sécurité, seules les entrées
`versions:` d'une règle `ignore` comptent, `update-types` est ignoré. La règle OWLSharp n'a pas de
`versions:` : une alerte de sécurité sur OWLSharp 5.1.0 serait donc proposée de nouveau (hors du
groupe `dotnet`), et `LoadedOntology_CrossLinkAndAifCounts_MatchTheCorpusExactly` rougirait dans
cette PR. Pour retenir une version de sécurité donnée, l'inscrire dans `versions:`. C'est une
**lecture de code** de dependabot-core, pas une mesure sur ce dépôt (le service hébergé n'a pas
été observé).

**Ce que la règle ne dit pas** : elle n'identifie toujours pas la cause de la perte de 3
annotations (le changement du lecteur RDF/XML entre 5.1.0 et 5.3.0 reste non isolé). Lever le
pin demandera la matrice de P24-126 verte sur la version candidate — et la cause connue.

## Reproductibilité

Le worktree de mesure est retiré en fin de cycle ; la reproduction tient en trois lignes : changer
la seule version d'`OWLSharp` dans
`Generation/Converters/Argumentum.AssetConverter/Argumentum.AssetConverter.csproj`, reconstruire,
rejouer le test ci-dessus.
