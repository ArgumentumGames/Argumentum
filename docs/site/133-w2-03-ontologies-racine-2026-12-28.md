# W2-03 (#133) — Les deux ontologies à la racine du site : essai à blanc, et un arbitrage à nommer

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-28 · **Issue** : #133 (grain W2-03 de #458) · **Portée** : mesure, liste et lecture seule ; **aucune pose**, aucune écriture sur l'arbre servi.

Sauf mention contraire, chiffres **mesurés** le 28/12 depuis `master` `ffdae7a8` (`origin/master`), arbre servi `staging-1041\DNNPlatform` lu par disque et par HTTP (`https://www.argumentum.games/`), les deux identiques à l'octet. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

**Delta du 28/12 06:23Z, après la revue NanoClaw de #2765 (04:57Z, `CONCERNS — 0 P1 / 1 P2 / 2 P3`)** : l'instrument lit les `<AnnotationAssertion>` (P2) ; le sujet d'une annotation est son premier `<IRI>` enfant (P3-1) ; la ligne `VERDICT` nomme les pertes hors gel sans changer le code (P3-2). Chiffres des annotations mesurés à 06:23Z, mêmes fichiers servi / cible.

## L'état mesuré : la racine du site sert des ontologies 1.0.0

| Fichier servi (racine du site) | Taille | `versionInfo` déclarée | sha256 |
|---|---:|---|---|
| `argumentum_fallacies.owl` | 5 993 701 o | **1.0.0** | `85e4c593…` |
| `argumentum_virtues.owl` | 1 094 832 o | **1.0.0** | `d4099c79…` |

Les deux répondent **HTTP 200** en `application/xml`, corps **identique au disque** (mêmes sha256, cache-buster ; HTTP à 02:28Z, `check` à 02:29Z, le 28/12). C'est l'état d'avant la régénération : la décision d'ai-01 du 05/11 (c.6650903793) l'avait constaté — « la prod sert un `argumentum_fallacies.owl` qui n'est pas celui du dépôt » — et le geste était resté à poser.

Où se trouve ce servi dans le dépôt (mesuré par sha256 sur les octets des blobs, `git show <ref>:<chemin> | sha256sum`) :

| Document servi | Taille | sha256 | Égal à |
|---|---:|---|---|
| `argumentum_fallacies.owl` | 5 993 701 o | `85e4c593…` | `docs/ontology/argumentum.owl` **au tag `v2.1.0-review`** (26/10/2026, blob `0ddd7042`) |
| `argumentum_virtues.owl` | 1 094 832 o | `d4099c79…` | `docs/ontology/argumentum_virtues.owl` **au même tag** (blob `a9f5b7ec`), et à la copie `docs/ontology/v1.0.0/argumentum_virtues.owl` (même blob) |

La racine sert donc **les deux documents du tag `v2.1.0-review`**. Ni l'un ni l'autre ne se retrouve à ces chemins sur `master` aujourd'hui ; et la copie `docs/ontology/v1.0.0/argumentum.owl` n'est pas le document servi (blob `6ae37077`, `e6da4eb8…`, 6 019 161 o : une autre génération).

## La cible : le document figé de la release v2.0.0

Deux instructions nomment les octets, et elles disent la même chose :

- 05/11 (c.6650903793) : « poser à la racine `argumentum_fallacies.owl`, **avec les octets du blob `docs/ontology/argumentum.owl` de la release finale** » ;
- 23/12 22:23Z (« Prochain pas » de l'issue) : « les remplacer **par ceux du tag** : `argumentum_fallacies.owl` ← `git show v2.0.0:docs/ontology/argumentum.owl` (6 010 302 octets) ».

La release `v2.0.0` est publiée depuis le 23/12 et sa copie figée vit dans le dépôt (`docs/ontology/v2.0.0/`), avec les mêmes octets que le tag (blob `89bcfc40`). Les deux fichiers portent `versionInfo 2.0.0`.

Cible de la liste `tools/2438-w289-lot-42.txt` :

| Fichier du dépôt | Taille | sha256 cible |
|---|---:|---|
| `docs/ontology/v2.0.0/argumentum.owl` | 6 010 302 o | `bc1786dd…` |
| `docs/ontology/v2.0.0/argumentum_virtues.owl` | 1 087 446 o | `8d06f532…` |

## L'essai à blanc (lecture seule)

```bash
python tools/2438-w289-pose-liste.py verifier --liste tools/2438-w289-lot-42.txt --depot <depot> --commit ffdae7a8260df6a09088f4a0515af78b07318eb6
python tools/2438-w289-pose-liste.py check    --liste tools/2438-w289-lot-42.txt --depot <depot> --servi <racine de l arbre servi> --commit ffdae7a8260df6a09088f4a0515af78b07318eb6
```

(Le `check` lance un Windows PowerShell 5.1 pour lire les droits : lancé depuis un PowerShell 7, il faut réduire `PSModulePath` aux chemins de modules de 5.1, sinon `Get-Acl` ne se charge pas et l'outil rend `ECART (droits illisibles (icacls ou SDDL))` — rien n'est écrit.)

`verifier` : 2 fichiers, cibles = blobs de `ffdae7a8` aux chemins nommés, `origin/master` porte les mêmes blobs, **exit 0**. `check` : les deux fichiers servis sont `SERVI` avec la bonne empreinte, HTTP 200 avec les mêmes octets, droits lisibles, **0 écart**, `LOT : POSABLE 2/2 (+9215 o)`. (+9 215 o = 16 601 + (−7 386), le total des deux écarts de taille — DÉRIVÉ.)

**sha256 de la liste** (octets LF, celui du blob git) : `02049c01d4bd4a6c2e8ececcd1878eba1f6874f402fcf77cebaaff14682d8e1c` — c'est la valeur qu'un feu vert nommé doit nommer.

## Ce que la pose changerait : IRI et axiomes (mesuré)

Deux décisions d'ai-01 tiennent encore sur ces fichiers : le 17/11 (c.6933702198) et sa révision du 21/11 (c.7062194283) — **le gel des IRI** : aucune IRI déjà servie ne doit disparaître. La pose a donc été lue à ce niveau, servi contre cible, avec un instrument de lecture, `tools/133-owl-iri-delta.py` (dans cette branche ; std-lib seul, hors ligne, rien n'écrit) :

```bash
python tools/133-owl-iri-delta.py --self-test
python tools/133-owl-iri-delta.py "<racine de l arbre servi>/argumentum_fallacies.owl" "gitshow:v2.0.0:docs/ontology/v2.0.0/argumentum.owl" --depot .
python tools/133-owl-iri-delta.py "<racine de l arbre servi>/argumentum_virtues.owl" "gitshow:v2.0.0:docs/ontology/v2.0.0/argumentum_virtues.owl" --depot .
```

Les deux lectures rendent `VERDICT: AUCUNE IRI PERDUE` (code 0) ; l'auto-test rend **22 cas, 0 échec**, et ne passe plus sous aucun de **6 mutants** (chacun échoue sur le cas qui le vise) : pertes d'IRI déclarée ignorées, axiomes comptés comme un ensemble, toute IRI d'annotation prise pour un sujet, verdict sans le hors-gel, couples vides, couples en liste. Le code et la porte restent le **gel des IRI** ; la ligne `VERDICT` nomme en plus ce qui bouge hors gel — sophismes : `21 triplet(s) d'objet absent(s), 115 annotation(s) absente(s)` ; vertus : `104 annotation(s) absente(s)` — pour qu'un code 0 ne se lise pas « rien ne bouge ». Le format lu est le RDF/XML structurel de l'API OWL : les entités portent un attribut `IRI="…"`, jamais `rdf:about` (un lecteur écrit pour `rdf:about` trouve **0 IRI** — c'est l'instrument, pas le document ; c'est en l'écrivant que je l'ai appris).

| Mesure (servi → cible A) | `argumentum_fallacies.owl` | `argumentum_virtues.owl` |
|---|---:|---:|
| `versionInfo` déclarée | 1.0.0 → 2.0.0 | 1.0.0 → 2.0.0 |
| IRI déclarées | 1 449 → 1 449 | 229 → 229 |
| IRI déclarées perdues / nouvelles | **0 / 0** | **0 / 0** |
| IRI référencées | 1 530 → 1 532 | 262 → 262 |
| IRI référencées perdues / nouvelles | **0 / 2** | **0 / 0** |
| dont espace `argumentum.games` | 1 446 → 1 446 | 228 → 228 |
| sujets d'annotation (perdus) | 1 314 → 1 314 (**0**) | 225 → 225 (**0**) |
| assertions d'annotation | 17 222 → 17 281 | 3 038 → 3 017 |
| dont absentes de la cible (occurrences / distinctes) | 118 / 115 | 104 / 104 |
| dont nouvelles dans la cible (occurrences / distinctes) | 177 / 174 | 83 / 83 |
| couples (sujet, propriété) qui perdent leur dernière annotation | 70 | 15 |
| relations d'objet | 880 → 867 | 364 → 364 |
| triplets absents de la cible / nouveaux | 21 / 9 | 0 / 0 |

Le sujet d'une annotation est son **premier `<IRI>` enfant** : compter tous les `<IRI>` d'une assertion comme des sujets annonçait 1 406 → 1 409 (247 → 247 pour les vertus) — c'était la **valeur** d'un mappage qui était comptée. Corrigé, un cas d'auto-test le tient (mutant M3).

- **Le gel est respecté.** Aucune IRI ne disparaît dans un fichier comme dans l'autre. Les IRI nouvelles sont au nombre de deux, et ce sont des **propriétés**, pas des entités : `http://www.w3.org/2004/02/skos/core#relatedMatch` — le terme que po-2023 avait mesuré le 12/11 (c.6816940358) et déclaré légitime, **absent du servi** : la racine sert la génération d'avant le grain 11 (#2232) — et `rdfs:comment`, que la cible ajoute.
- **L'instrument du projet le dit aussi, sur les vertus.** `tools/133-owl-regen-delta.py --old <servi> --new <cible> --csv-old v2.1.0-review --csv-new v2.0.0 --repo .` rend « surface … : 224 → 224 classes déclarées ; **perdues=0 gagnées=0** », et son oracle est construit depuis le CSV, pas depuis la sortie qu'il lit. Il sort en **4** (« OWL changé sans cause CSV » : 114 clés) et la cause en est lisible dans son propre rapport : la **face ancienne est mal calibrée** (114 écarts entre le document servi et le CSV de son propre tag), la face nouvelle est **parfaitement calibrée** (0 écart sur 2 901 clés projetées), « CSV changé sans effet OWL : 0 ». Autrement dit : le document servi **est en retard sur le corpus**, la cible **est** le CSV de la v2.0.0. Le seul hors-oracle est la clé `owl#versionInfo` (1.0.0 → 2.0.0), le changement voulu.
- **Les deux renommages du 17/11 ne sont pas en jeu.** `acceptableInformalLogic` est citée **24 fois dans le servi et 24 fois dans la cible**, `solidInformalLogic` 0 et 0. Ce qui change, pour elle, est le libellé anglais (`skos:prefLabel` : « Acceptable informal logic » → « Solid informal logic »), **sous la même IRI**.
- **Les relations d'objet des vertus ne bougent pas** (364 → 364 ; 0 triplet absent, 0 nouveau). L'instrument du projet y compte 121 clés OWL changées : 39 libellés français remplacés, 26 retirés, 15 ajoutés ; 27 anglais remplacés, 12 retirés, 2 ajoutés — des libellés (point final ajouté aux définitions anglaises), des URL `rdfs:seeAlso` corrigées, quelques `seeAlso` retirées ou ajoutées.
- **Les relations d'objet des sophismes bougent un peu** (880 → 867, soit **13 de moins**). Par propriété : `leverages` 327 → 314, `mirrors` 4 → 2, `isRelatedTo` 172 → 174 ; `aifAttackedNode`, `allows`, `denounces`, `inverts`, `opposes`, `predatesOn` ne changent pas. Lu triplet par triplet, **21 triplets du servi disparaissent** et **9 apparaissent** ; parmi les 21, **11 gardent le couple relié mais changent de propriété** :

  | Triplet du servi | Dans la cible |
  |---|---|
  | `isRelatedTo --baitingForTruth--> lying` | `leverages --baitingForTruth--> lying` |
  | `isRelatedTo --lying--> baitingForTruth` | (le lien réciproque n'est plus asserté) |
  | `isRelatedTo --beggingTheQuestion--> circularDefinition` | `mirrors --beggingTheQuestion--> circularDefinition` |
  | `isRelatedTo --circularDefinition--> beggingTheQuestion` | `mirrors --circularDefinition--> beggingTheQuestion` |
  | `mirrors --falseDilemma--> goldenMeanFallacy` (×2) | `isRelatedTo --falseDilemma--> goldenMeanFallacy` (×2) |
  | `mirrors --goldenMeanFallacy--> falseDilemma` (×2) | `isRelatedTo --goldenMeanFallacy--> falseDilemma` (×2) |
  | `leverages --buzzword--> proofByPrestigiousJargon` | `isRelatedTo --buzzword--> proofByPrestigiousJargon` |
  | `leverages --weaselWord--> emotiveConjugation` | `isRelatedTo --weaselWord--> emotiveConjugation` |
  | `leverages --emotiveConjugation--> emotiveConjugation` | `denounces --emotiveConjugation--> emotiveConjugation` |
  | `leverages --falsePrecision--> falsePrecision` | `denounces --falsePrecision--> falsePrecision` |
  | `leverages --persuasiveDefinition--> persuasiveDefinition` | `denounces --persuasiveDefinition--> persuasiveDefinition` |

  Et **10 triplets ne sont plus reliés du tout** dans la cible (11 occurrences) : `isRelatedTo --quantifierShift--> quantifierShift` (×2), `leverages --baitingForTruth--> covertInterrogation`, `leverages --blackPropaganda--> grayPropaganda`, `leverages --doubleSpeak--> buzzword`, `leverages --doubleSpeak--> talkingPoints`, `leverages --grayPropaganda--> socialEngineering(politics)`, `leverages --jingleJangleFallacy--> homonym`, `leverages --philosophicalFallacy--> conflictingConditions`, `leverages --polysemyBySemanticChange--> polysemicLexicalShift`, `leverages --whisperingCampaign--> whisperingCampaign`.

Ce dernier paragraphe n'est pas un défaut constaté : le servi est une génération plus ancienne, et le document 2.0.0 est celui que le dépôt et la release portent. La **cause** de ces déplacements n'a pas été recherchée (le grain 11, #2232, a reclassifié 56 liaisons de la carte — piste, pas une mesure) ; ils sont **nommés** parce que le contrôle de l'outil (« HTTP 200, corps = disque, sha256 = cible ») ne les voit pas : qui voudrait ces dix relations demanderait d'abord au dépôt, pas à la pose.

- **Les annotations des sophismes bougent aussi, et les mappages sont la reclassification du grain 11.** 17 222 → 17 281 assertions ; **118 occurrences absentes (115 distinctes)** et 177 nouvelles (174). Par propriété : `closeMatch` 33 → 1 (−32), `narrowMatch` 19 → 4 (−15), `broadMatch` 64 → 122 (+58), `relatedMatch` 0 → 8 (+8), `seeAlso` 1 999 → 2 010, `comment` 0 → 42, `leverages` 327 → 314, `isRelatedTo` 172 → 174, `mirrors` 4 → 2. **70 couples (sujet, propriété) perdent leur dernière annotation** : 32 `closeMatch`, 16 `narrowMatch`, 8 `broadMatch`, 9 `leverages`, 3 `isRelatedTo`, 2 `mirrors`.
- **Le passage `closeMatch` → `broadMatch` est bien l'effet attendu.** Mesuré couple (sujet, objet) par couple, les 56 mappages servis qui ne le sont plus tels quels se répartissent exactement comme la partition arbitrée par ai-01 (c.6775643852, revue #2230) et appliquée par le grain 11 (#2232, commit `f58efc7d`) : **31 `closeMatch` → `broadMatch`**, **16 `narrowMatch` → `broadMatch`**, **7 `broadMatch` → `relatedMatch` + 1 `closeMatch` → `relatedMatch`**, **1 `broadMatch` → `narrowMatch`** (le grain : « 60 inchangées + 56 reclassées = 116 ; broad 103 / close 1 / narrow 4 / related 8 ; 16 narrow->broad, 31 close->broad, 8 ->related, 1 broad->narrow »). **Aucun mappage ne disparaît sans destination** : chacun des 56 réapparaît sous une autre propriété pour le même couple. La seule `closeMatch` qui survit dans la cible est celle que le grain a tranchée nommément — **PK 886 « Polytely »** (path 5.3.3.4 ; `AIF_skosDirectRef = ConflictingGoals_Conflict`, `AIF_skosMappingType = skos:closeMatch`) — inchangée dans le servi. Le servi est la génération d'avant le grain 11.
- La cible porte **135** assertions de mappage contre **116** dans le servi : 60 inchangées (occurrences ; 59 distinctes) + 56 reclassées = 116, plus **18 paires nouvelles** (19 occurrences), **toutes `broadMatch`** — `broadMatch` 122 = 103 (après le grain 11) + 19, et `narrowMatch` 4, `closeMatch` 1, `relatedMatch` 8 inchangés. Ces 18 paires viennent des grains après le 11 (le grain 12, #2239, annonce déjà `broadMatch` 103 → 105) ; leur attribution grain par grain n'est pas mesurée ici.
- **Les vertus aussi** : 3 038 → 3 017 annotations, 104 absentes, 83 nouvelles, `seeAlso` 382 → 361, 15 couples `seeAlso` sans reste ; 0 triplet d'objet. Le compte de `133-owl-regen-delta.py` (121 clés) est son périmètre ; ici c'est chaque assertion d'annotation qui est comptée.

## L'arbitrage à nommer (mesuré, pas supposé)

Le dépôt porte quatre tags : `v0.9.0-review`, `v2.0.0`, `v2.0.0-review`, `v2.1.0-review`. **Les octets servis viennent de `v2.1.0-review`** (26/10/2026), un tag de *revue* : je n'ai pas lu la décision qui l'a nommé, et je n'affirme donc pas qu'une `v2.1.0` est prévue (non établi).

`docs/ontology/argumentum.owl` et `docs/ontology/argumentum_virtues.owl` sur `origin/master` **ne sont plus** les blobs du tag : **quatre commits** les ont changés après le tag — `5bf9a6b1` (#2636, relecture russe), `721e6458` (#2718), `bb6e103b` (#2737), `ea635dc4` (#2748) (espaces insécables). La copie `docs/ontology/v2.0.0/`, elle, porte toujours les blobs du tag (`89bcfc40`, `a7f236d7` — vérifié par `git rev-parse` des deux côtés).

Ce que ces quatre commits changent, lu ligne à ligne au même rang, puis axiome par axiome (blancs normalisés) :

| Mesure : tag (A) → `master` (B) | Sophismes | Vertus |
|---|---:|---:|
| lignes différentes au même rang | 486 | 242 |
| dont blancs seulement | 485 | 242 |
| dont contenu | **1** | **0** |
| espaces insécables (U+00A0) | 0 → **677** | 0 → **242** |
| IRI déclarées / référencées qui changent | 0 / 0 | 0 / 0 |
| relations d'objet qui changent | 0 | 0 |
| octets | 6 010 302 → 6 010 980 | 1 087 446 → 1 087 688 |

La seule ligne de contenu vient de `5bf9a6b1` (#2636) : le `skos:prefLabel` français de `mistakesWereMade`, « Des erreurs ont été **comises** » (tag) → « … **commises** » (`master`). L'écart d'octets le confirme : une espace insécable vaut un octet de plus qu'une espace en UTF-8, plus une lettre (677 + 1 = 678) ; 242 de l'autre côté.

Autrement dit : **B = A + de la typographie** (919 espaces insécables, une faute corrigée), rien d'autre — ni IRI, ni relation. Les 919 viennent de trois commits (#2718 : 20, #2737 : 222, #2748 : 677) ; de la relecture russe de #2636, une seule ligne a bougé dans l'OWL, et elle est française.

Deux choix, un seul préparé par l'outillage :

| Choix | Ce que la racine du site sert ensuite | Pour |
|---|---|---|
| **A — le tag (préparé)** | le document `2.0.0` figé à sa publication, égal aux deux blobs du tag | l'instruction du 23/12 22:23Z le nomme (« ceux du tag », 6 010 302 octets) ; il se retrouve par une ref immuable ; il porte `versionInfo 2.0.0` sans en diverger |
| **B — `master` aujourd'hui** | le document `2.0.0` **plus** la typographie des quatre commits | l'instruction du 05/11 nommait le chemin `docs/ontology/argumentum.owl` ; le critère de fermeture de #133 dit « les mêmes octets que le dépôt » ; la typographie se corrige toujours |

**Recommandation : A**, pour une raison et avec une réserve. La raison : un document publié sous `versionInfo 2.0.0` et sous une IRI stable ne doit pas changer d'octets sous le même label ; `master` bougera encore. La réserve : la faute « comises » et l'absence d'espaces insécables sont des défauts de typographie du tag — si ai-01 les juge à corriger au moment de la pose, **B se pose exactement de la même façon** (une liste à deux lignes à écrire, `verifier`/`check` à rejouer). Ce n'est pas la pose qui corrige un tag : c'est le dépôt, par une release suivante.

## Ce qui n'a pas été vérifié

- **Aucune pose.** Le geste demande un **feu vert nommé** ; il n'y en a pas pour ce lot. `verifier` et `check` sont des lectures.
- **Pourquoi 13 relations d'objet (`ObjectPropertyAssertion`) des sophismes manquent à la cible** n'a pas été recherché. Les mappages SKOS, eux, sont attribués : la reclassification du grain 11 (#2232), mesurée ci-dessus.
- Les octets de `master` **après** le 28/12 ne sont pas mesurés (ils changeront si le dépôt change) : une liste B devrait être refaite au moment du feu vert.
- Le rendu XML **après** pose n'a pas été regardé : le contrôle de l'outil est « HTTP 200, corps = disque, sha256 = cible », pas une validation d'ontologie.
- La page des téléchargements (#135) n'a pas été relue : le lien vers les deux ontologies fait partie du geste de l'issue, il n'est pas dans cette liste.
- Les instruments de lecture sont **versionnés** : `tools/133-owl-iri-delta.py` (cette branche) et `tools/133-owl-regen-delta.py` (déjà dans le dépôt). Les chiffres ci-dessus viennent de ces deux-là. Deux lecteurs écrits à la main dans un dossier hors dépôt (expressions régulières, puis `ElementTree`) ont trouvé les **mêmes pertes, naissances et relations** ; le **total** des IRI référencées, lui, dépend de ce qu'on compte (les propriétés d'annotation ou non) : 1 530 dans la convention de l'outil, 1 491 dans l'autre — c'est pourquoi un seul instrument est cité.
- `tools/133-owl-iri-delta.py` n'est **pas** branché sur une suite CI : son auto-test se lance à la main (`python tools/133-owl-iri-delta.py --self-test`, 12 cas, code 0). Le brancher demanderait de modifier un workflow — hors du périmètre de cette lane.
