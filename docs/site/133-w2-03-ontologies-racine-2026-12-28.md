# W2-03 (#133) — Les deux ontologies à la racine du site : essai à blanc, et un arbitrage à nommer

**Lane** : web2 (`myia-web2:Argumentum`) · **Date** : 2026-12-28 · **Issue** : #133 (grain W2-03 de #458) · **Portée** : mesure, liste et lecture seule ; **aucune pose**, aucune écriture sur l'arbre servi.

Sauf mention contraire, chiffres **mesurés** le 28/12 depuis `master` `ffdae7a8` (`origin/master`), arbre servi `staging-1041\DNNPlatform` lu par disque et par HTTP (`https://www.argumentum.games/`), les deux identiques à l'octet. DÉRIVÉ = conséquence d'une mesure ; SUPPOSÉ = non établi.

## L'état mesuré : la racine du site sert des ontologies 1.0.0

| Fichier servi (racine du site) | Taille | `versionInfo` déclarée | sha256 |
|---|---:|---|---|
| `argumentum_fallacies.owl` | 5 993 701 o | **1.0.0** | `85e4c593…` |
| `argumentum_virtues.owl` | 1 094 832 o | **1.0.0** | `d4099c79…` |

Les deux répondent **HTTP 200** en `application/xml`, corps **identique au disque** (mêmes sha256, cache-buster). C'est l'état d'avant la régénération : la décision d'ai-01 du 05/11 (c.6650903793) l'avait constaté — « la prod sert un `argumentum_fallacies.owl` qui n'est pas celui du dépôt » — et le geste était resté à poser.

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

**sha256 de la liste** (octets LF, celui du blob git) : `ee57d8e4e2514588bd24e2cfc32d37f610eb0d973f7a7452f9140e54ee0eb1cb` — c'est la valeur qu'un feu vert nommé doit nommer.

## L'arbitrage à nommer (mesuré, pas supposé)

`docs/ontology/argumentum.owl` sur `origin/master` **n'est plus** le blob du tag : **quatre commits** l'ont changé après le tag — #2718, #2737, #2748 (espaces insécables) et #2636 (relecture native russe) — soit **972 lignes divergentes** sur les sophismes et **484** sur les vertus. Ces octets-là font 6 010 980 o et 1 087 688 o (`53fcae78…`, `657e0356…`).

Deux choix, un seul gere par l'outillage :

| Choix | Ce que la racine du site sert ensuite | Pour |
|---|---|---|
| **A — le tag (préparé)** | le document `2.0.0` figé à sa publication | l'IRI annonce un document daté ; les deux instructions d'ai-01 le nomment ; les octets du 23/12 22:23Z **étaient** ceux de `master` à cette minute (mesuré : 6 010 302 o) |
| **B — `master` aujourd'hui** | un document plus récent, qui **porte encore le label `2.0.0`** | le critère de fermeture de #133 dit « les mêmes octets que le dépôt » ; le dépôt vit |

**Recommandation : A.** Un fichier « version 2.0.0 » publié sous une IRI stable ne doit pas changer de contenu sous le même label ; poser les octets de `master` serait servir un document différent sous la mention `2.0.0`. Le choix B reste possible — ses empreintes sont ci-dessus, et une liste qui les nommerait se poserait de la même façon.

## Ce qui n'a pas été vérifié

- **Aucune pose.** Le geste demande un **feu vert nommé** ; il n'y en a pas pour ce lot. `verifier` et `check` sont des lectures.
- Les octets de `master` **après** le 28/12 ne sont pas mesurés (ils changeront si le dépôt change) : une liste B devrait être refaite au moment du feu vert.
- Le rendu XML **après** pose n'a pas été regardé : le contrôle de l'outil est « HTTP 200, corps = disque, sha256 = cible », pas une validation d'ontologie.
- La page des téléchargements (#135) n'a pas été relue : le lien vers les deux ontologies fait partie du geste de l'issue, il n'est pas dans cette liste.
