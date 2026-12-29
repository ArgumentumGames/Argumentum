# P24-181 — Le contrôle C1 du guide de validation : compter les empreintes, pas les puces

Date : 2026-12-29 · Grain du pool #458 · Rattachement : **#2724** · Fichiers :
`docs/release-dossier/134-guide-validation-v2.0.0.md`, `tools/test_2724-package-names.py`,
`tools/2724-manifeste-v2.0.0-publie.md`, `.gitattributes`,
`.github/workflows/python-tools-tests.yml`

**Ce que l'ordre demandait.** Le contrôle C1 du guide `docs/release-dossier/134-guide-validation-v2.0.0.md`
attend 80 lignes et en compte 112 sur le manifeste publié. Donner un motif qui compte les
empreintes seules, et lire les deux fins de ligne. Fini quand : 80 sur le manifeste publié et 80
sur un manifeste neuf.

**Le défaut.** Le motif du guide était `'^sha256|^- '` : il ne comptait pas les empreintes, il
comptait **toutes les puces** du manifeste. Mesuré le 29/12, avec le vrai `Select-String`, sous
`pwsh` 7 et sous `powershell` 5.1 :

| Motif | Manifeste publié (147 lignes, LF) | Manifeste neuf (117 lignes, CRLF) |
|---|---:|---:|
| `^sha256\|^- ` — **celui d'avant** | **112** | **86** |
| `[0-9a-fA-F]{64}` — trop large | 104 | 80 |
| `^- [a-z]{2}/\S+ [0-9A-F]{64}$` — **celui du grain** | **80** | **80** |

D'où les 112 du manifeste publié : **80** empreintes de PDF + **24** empreintes d'archives + **8**
puces d'en-tête (6 dans l'en-tête du manifeste, 2 dans sa section `## Archives`). Sur un manifeste
neuf : 80 empreintes + 6 puces d'en-tête. Le motif d'avant ne comptait en outre **aucune** ligne
`sha256` en tête : le script d'aujourd'hui écrit `- <langue>/<type> <sha256>`, pas `sha256 …`.
Un compte faux ne lève aucune erreur — le contrôle passait pour un contrôle qui compte.

## Les deux fins de ligne

| Manifeste | Octets | CRLF | LF seuls | sha256 |
|---|---:|---:|---:|---|
| publié, tel quel | 12 458 | 0 | 147 | `7ef87f54…` |
| publié, réécrit en CRLF | 12 605 | 147 | 147 | `f2913b19…` |
| neuf, écrit par le script sous Windows | 9 314 | 117 | 117 | variable |
| neuf, réécrit en LF | 9 197 | 0 | 117 | variable |

Le manifeste **publié** est en **LF** (il a été écrit hors Windows), le manifeste **neuf** est en
**CRLF** sous Windows et en **LF** sous Linux — c'est le cas du runner de CI. Le motif du guide
n'est pas ancré sur l'octet de fin de ligne : `Select-String` lit des lignes, donc il rend 80 dans
les quatre écritures.

Le piège que le banc ferme : un lecteur qui découpe sur le seul LF laisse le `CR` en fin de ligne,
et un motif ancré en fin de ligne ne trouve alors **plus rien** — 0 au lieu de 80 (mesuré). Le
banc compte sur les lignes découpées sur les trois fins de ligne, et un cas vérifie que le
découpage naïf rend bien 0 : le piège est montré, pas contourné.

## Le témoin : l'actif publié, copié tel quel

`manifest-v2.0.0.md` est un **actif de la release `v2.0.0`** (asset `930732430`, actif mis à jour
le 23/12 22:07Z, release publiée le 23/12 22:23Z, 105 actifs). Téléchargé le 29/12 01:38Z par la
porte GitHub, puis copié octet pour octet dans `tools/2724-manifeste-v2.0.0-publie.md` :
**12 458 o, 147 lignes, LF, sha256 `7ef87f543943b0dedc59524a861c7879f5ba6b3cdbf7842e13298f01b6364494`**.

Le banc épingle cette empreinte. Une règle `text eol=lf` dans `.gitattributes` la garde : mesuré le
29/12 par `git checkout-index` sous `core.autocrlf=true`,

| Checkout | Octets | CRLF | sha256 du témoin |
|---|---:|---:|---|
| avec la règle | 12 458 | 0 | `7ef87f54…` — celle de l'actif |
| sans la règle | 12 605 | 147 | `f2913b19…` — divergente |
| avec la règle, après restauration | 12 458 | 0 | `7ef87f54…` |

Sans la règle, un checkout `core.autocrlf=true` (le défaut de Git for Windows, donc les runners
`windows-latest` et les postes Windows du cluster) réécrit le témoin en CRLF et l'empreinte
épinglée tombe : le cas rouge sur un arbre correct. C'est le défaut que P24-175 mesure sur les
exports, ici fermé sur le témoin.

## La commande du guide, jouée telle quelle

Le guide donne désormais la commande qui rend le compte :

```powershell
(Select-String -Path manifest-v2.0.0.md -Pattern '^- [a-z]{2}/\S+ [0-9A-F]{64}$' | Measure-Object).Count
```

Le banc l'**extrait du guide** — il garde la commande, pas une recopie du motif — et la joue sous
PowerShell dans un dossier où le fichier s'appelle `manifest-v2.0.0.md`, sur les quatre
manifestes : elle rend **80** partout (mesuré, `pwsh` 7 et `powershell` 5.1).

## Le banc

`tools/test_2724-package-names.py` passe de **27 à 34 cas** (`Ran 34 tests`, `OK`, code 0,
~17 s sous Windows). Les 7 cas neufs :

| Cas | Ce qu'il vérifie |
|---|---|
| `test_28` | le témoin est bien l'actif publié : sha256, pas de BOM, 147 lignes, LF, 80 empreintes de PDF, 24 archives |
| `test_29` | le motif du guide rend 80 sur le manifeste publié, et ne garde ni archive ni puce |
| `test_30` | les deux fins de ligne rendent le même compte ; le découpage naïf rend 0 (le piège, montré) |
| `test_31` | l'ancien motif (112) et le motif trop large (104) ne rendent pas 80 — le défaut est réel |
| `test_32` | le motif du guide rend 80 sur un manifeste neuf, et 80 encore une fois l'autre fin de ligne |
| `test_33` | sur un manifeste neuf, l'ancien motif rend 86 et `^sha256` rend 0 |
| `test_34` | la commande du guide, jouée telle quelle, rend 80 sur les quatre manifestes |

## Les mutants — 4 joués, 4 rouges, 0 survivant

Rejoués le 29/12 sur l'arbre du grain, chaque fichier restauré par **copie** (jamais
`git checkout --`), empreinte du retour vérifiée. Témoin d'abord : source intacte, `Ran 34 tests`,
`OK`, 0 cas rouge.

| Mutant | Ce qu'il change | Contrôle qui le tue |
|---|---|---|
| M1 | le guide rend le motif d'avant (`^sha256\|^- `) | `test_29`, `test_30`, `test_31`, `test_32`, `test_34` (5 cas, 4 sous-cas) |
| M2 | le guide rend le motif trop large (`[0-9a-fA-F]{64}`) | `test_29`, `test_30`, `test_31`, `test_34` |
| M3 | le banc découpe sur le seul LF (le `CR` reste en fin de ligne) | `test_30`, `test_32` |
| M4 | la règle `text eol=lf` du témoin est retirée de `.gitattributes` | **le checkout `core.autocrlf=true`** : sans la règle le témoin sort en 12 605 o / 147 CRLF / sha256 `f2913b19…` → l'empreinte épinglée ne tient plus |

M4 est **invisible en local** : ce poste est en `core.autocrlf=false`, le banc y reste vert. Son
témoin est le checkout mesuré ci-dessus — le mutant est tué par la mesure, pas par un cas rouge
local. C'est dit ici pour ne pas faire croire à un rouge local qui n'existe pas.

## Ce qui n'a pas été vérifié

- **Le manifeste publié est une photographie** : l'actif de la release `v2.0.0` au 29/12 01:38Z.
  Une release plus récente le remplacerait ; le banc garde sa copie, la comparaison en ligne
  reste à faire à la main.
- **Le manifeste publié n'a pas été écrit par le script de `master`** : il porte une section
  `## Archives (24: 3 per language)` et les noms d'avant upload (`Print&Play`), là où le script de
  `master` écrit les noms publiés et n'écrit pas les archives. Le motif rend 80 sur les deux
  écritures ; un jour, le script pourrait écrire une troisième forme, et le motif serait à revoir.
- **Le motif compte des lignes, pas des paires** : il rend 80 tant que le manifeste porte 80
  empreintes de PDF. Il ne sait pas dire si une langue manque et si une autre est en double ; le
  contrôle des 10 types par langue reste à celui qui compte les PDF (`C2`, et le script
  d'empaquetage, qui sort 1 sur un manquant ou un inattendu).
- **Le runner de la CI** : le banc y joue le script d'empaquetage, donc un manifeste neuf en LF ;
  le motif y est rejoué après le premier push (le journal du job est lu à ce moment-là).

## Commandes

```bash
python -X utf8 -I tools/test_2724-package-names.py                    # le banc, 34 cas
python -X utf8 -I tools/test_2724-package-names.py CompteDesEmpreintes
python -X utf8 -I tools/test_2724-package-names.py CompteSurManifesteNeuf
```

*po-2024*
