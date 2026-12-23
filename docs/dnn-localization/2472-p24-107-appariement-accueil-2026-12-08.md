# P24-107 — les deux entités de la page d'accueil portent le même `fr` (#2472)

**Date :** 2026-12-08 · **Lane :** po-2024 · **Grain :** P24-107 (pool #458) · **Registre :**
`docs/dnn-localization/eav-content.csv`

## 1. Symptôme

La page d'accueil est portée par deux entités du registre EAV : `22735AB5-C812-4F51-8EC6-D6D361F26562`
et `39622E28-FD7B-4262-8FC8-0AD395C5B203`, toutes deux sur le champ `Text`. Après les grains P24-95 et
P24-104, seule la première avait reçu le texte réécrit ; la seconde était restée sur la version d'avant.
Rien ne le signalait : le contrat `tools/2495-six-pages-fr-check.py` épingle les cellules qu'il nomme, et
celle-là n'était épinglée nulle part.

## 2. Ce qui a été mesuré, avant

| Cellule (`fr`) | Caractères | Octets | sha256[:16] |
|---|---:|---:|---|
| `22735AB5-…\|Text` | 500 | 506 | `7ce62f21ae22dac1` |
| `39622E28-…\|Text` | 642 | 642 | `cae833483fcebf29` |

Les deux rangées ne sont **pas** un doublon à l'octet près : à la mesure du 08/12, les **huit** colonnes de
langue diffèrent — `en` 559 / 554, `ru` 547 / 557, `pt` 544 / 545, `es` 601 / 597, `ar` 412 / 418,
`fa` 506 / 499, `zh` de même longueur mais de contenu différent, et `fr` 642 / 500. La fiche P24-95
(06/12) notait `39622E28` comme le « doublon exact non servi » ; c'était vrai du geste de ce jour-là, ce
n'est plus exact de l'état du registre. Ce grain ne tranche pas laquelle des deux est servie : il ferme
l'écart du `fr` que le pool demande.

## 3. Correctif écrit

Chirurgie par **span de champ** (jamais `csv.writer` sur le fichier), la machine d'état réutilisée de
P24-104 : un seul span remplacé, `[19968, 20612)`, par 502 caractères bruts (la valeur source, guillemets
CSV doublés).

| Propriété | Avant | Après |
|---|---:|---:|
| Octets du registre | 1 094 736 | 1 094 600 (−136) |
| CRLF | 216 | 216 |
| Sauts de ligne `\n` — tous : les 216 des paires CRLF ci-dessus et les fins de ligne internes aux cellules compris (5 119 LF nus) | 5 335 | 5 335 |
| BOM | absent | absent |
| `git diff --numstat` | — | **1 / 1** (une seule ligne physique) |

Vérifié par un lecteur **indépendant de l'outil d'écriture** : 673 enregistrements avant et après ; une
seule clé modifiée ; une seule colonne (`fr`) ; la valeur cible est **égale octet pour octet** à la valeur
source ; la source elle-même n'a pas bougé.

## 4. Contrat 2495 — la règle qui manquait

Ajouts :

- `39622E28-…|Text` entre dans `WRITTEN` avec l'empreinte de la source (`7ce62f21ae22dac1`) — même valeur,
  donc même empreinte : ce que la nouvelle entrée apporte, c'est que la cellule soit lue du tout.
- `DIGEST_FR_KEPT` ré-épinglé `5c1efa74…` → `9e8d89f3…` (la cellule sortait du digest des « non écrits »).
  `DIGEST_OTHER` inchangé — aucune autre colonne n'a bougé.
- **Règle 8, `PAIRS`** : les deux `fr` doivent rester identiques. C'est un contrôle **à part des
  empreintes** : deux empreintes justes peuvent s'écarter si l'une est ré-épinglée sans l'autre, et c'est
  exactement l'état trouvé.

Contrôles :

| Contrôle | Résultat |
|---|---|
| Contrat sur le registre corrigé | **VERT** (17 cellules écrites, 1 dérivée, 4 réservées, 673 enregistrements) |
| Contrat sur le registre **d'avant** le correctif | **ROUGE (2 défauts)** : empreinte de la cible, *et* la paire divergente — le contrôle échoue sans le correctif |
| `--self-test` (M1…M11) | **VERT** |
| Mutant M11 (paire écartée d'un espace, empreinte surchargée) | la règle 8 seule le voit ; `use_pairs=False` ⇒ vert |
| Contrôle direct : règle 8 neutralisée dans une copie de l'outil | auto-test **ROUGE**, une seule ligne — `paire divergente : l'appariement ne la voit pas ([])` |

## 5. Dérivateur ré-épinglé

`tools/458-derive-run-registry.py` épingle l'empreinte du registre d'entrée et celle de sa sortie :

| | Avant | Après |
|---|---|---|
| Entrée `sha256[:16]` | `38ac3d526acc67f3` (1 094 736 o) | `e60489f028609693` (1 094 600 o) |
| Sortie `sha256` | `e96671d6…` (1 085 458 o) | `1ab5d009…` (1 085 322 o) |

La sortie est dérivée **deux fois** (registre d'avant, registre d'après) et comparée cellule à cellule :
**une** cellule change, `39622E28-…|Text` colonne `fr` ; aucune autre ; delta −136 octets ; CRLF 869 et sauts
de ligne 5 314 (tous, les 869 des paires CRLF compris — 4 445 LF nus) inchangés dans la dérivée.
`tools/test_458-derive-run-registry.py` : 6/6 verts après ré-épinglage.

> **Erratum du 10/12 (grain P24-109, #458 l.123).** Le tableau ci-dessus est un **instantané daté du
> 08/12** : l'empreinte de sortie `1ab5d009…` / 1 085 322 o et le périmètre `673 -> 21 -> 652` qu'il
> décrit sont **périmés**. P24-109 garde dans la dérivation les 18 rangées de texte des 3 entités de lien
> Print and Play (servies en production depuis W2-59, #135 c.7498323959) et n'en retire plus que les 3
> rangées `|Link` : le périmètre devient **`673 -> 3 -> 670`** et la sortie
> **`6d61f7c84a33d0ee1a5aca0fa3a14e8d36fb5d81d617a0ed2a7a7383f1699fbb`** / **1 091 983 o** (+6 661 par
> rapport à l'instantané ci-dessus). L'empreinte d'**entrée** `e60489f028609693` / 1 094 600 o, elle,
> **ne bouge pas** : aucun octet du registre officiel n'a été touché. Fiche :
> [`2472-p24-109-derivation-rangees-pp-2026-12-10.md`](2472-p24-109-derivation-rangees-pp-2026-12-10.md).
> La ligne ci-dessus n'est pas mutée : elle décrit l'état du 08/12.

> **Addendum du 12/12 (réconciliation de P24-109).** L'erratum du 10/12 reste exact pour
> l'instantané qu'il décrit — registre `e60489f028609693` / 1 094 600 o, sortie `6d61f7c8…` /
> 1 091 983 o. Mais le registre officiel a bougé depuis, par un **autre** grain : P24-100 (#2571,
> fusionnée `c18dd522` le 11/12) a réécrit les 16 cellules de l'article 6. Sur le registre
> **courant** (`60364f183bcd4dff` / 1 113 822 o), la dérivation est
> **`6fa7a1e8e464601474e69d82f81a970a42f17c5d1899a9b86d452c5ce915a198`** / **1 111 205 o**, périmètre
> `673 -> 3 -> 670`. L'empreinte d'entrée `e60489f028609693` / 1 094 600 o n'est donc plus celle
> d'aujourd'hui — elle n'a pas bougé par P24-109 (qui ne touche aucun octet du registre), mais par
> #2571. Fiche et commandes de rejeu :
> [`2472-p24-109-derivation-rangees-pp-2026-12-10.md`](2472-p24-109-derivation-rangees-pp-2026-12-10.md)
> (§4 et §9).

> **Note du 23/12 (ordre 9 de la passe du 22/12, #458) — l'état du dérivateur aujourd'hui, re-mesuré en lecture seule.**
> Les deux addenda ci-dessus restent exacts pour leur jour et ne sont pas mutés. Re-mesuré le 23/12 sur
> `master` = `bb6c2f37`, sans base ni réseau : le registre officiel `docs/dnn-localization/eav-content.csv` est
> **`eb0800b4a1db0a1f`** / **1 195 433 o** (dernier déplacement #2639, `ffc6261d`, 20/12) ; le dérivateur
> courant, `python -I tools/458-derive-run-registry.py docs/dnn-localization/eav-content.csv <sortie hors
> dépôt>`, rend `input sha256[:16] eb0800b4a1db0a1f`, `removed 3` (les trois rangées `|Link`), `kept rows 676`,
> sortie **`02bef4584974a376e47fd88a25ba8109dcfd7bf5087eb00e7098cb42fe90a2f2`** / **1 192 822 o**, rc 0 ;
> périmètre **`679 -> 3 -> 676`** ; plan du reinjecteur **1 813** entrées, `fr` base **521** (les fonctions
> pures `build_plan` et `build_fr_plan`, sans `web.config`). Les mêmes chiffres, relus dans l'addendum §12 de
> la fiche P24-109 (livré par #2667, fusionnée `97ef86a6`) : la dérivée rejouée ici est identique à l'octet à
> son tableau §12.2 (ligne C). La dérivation du 12/12 (`6fa7a1e8…` / 1 111 205 o) reste la bonne pour **son**
> registre `60364f18…` : une dérivation n'accepte que son propre registre d'entrée (§12.1 de la fiche P24-109).
> Le §5 est donc clos à cette date pour la dérivation : le registre n'a pas bougé depuis le 20/12, et les
> figures de production vivent dans la fiche P24-109.

## 6. Ce qui n'est pas fait

- **Les 7 autres langues** de la paire restent divergentes : c'est un report, comme celui que P24-95 a
  déclaré pour les 14 cellules. La chaîne de traduction (#2182) les reprendra. La règle 8 ne porte que sur
  `fr` — l'étendre aux huit langues demanderait de décider d'abord laquelle des deux rangées fait foi.
- **Aucune écriture en base, aucun rendu, aucun geste IIS.** Le geste est une écriture de registre.
- La question « laquelle des deux entités est servie » n'est pas tranchée ici.

## 7. Suites

`tools/2495-six-pages-fr-check.py` et `tools/test_458-derive-run-registry.py` sont câblés dans
`.github/workflows/python-tools-tests.yml` ; les deux tournent sans base, sans réseau, sans artefact.
