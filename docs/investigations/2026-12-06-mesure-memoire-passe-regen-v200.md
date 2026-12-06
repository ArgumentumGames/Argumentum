# P23-71 — ce que la passe de régénération v2.0.0 prend en mémoire (mesure du 2026-12-06)

**Question posée.** L'arbitrage d'ai-01 du 2026-12-06 (~15:35Z) a remplacé le seuil historique de
**16 Gio libres** par un départ dès **8 Gio**, avec une garde qui arrête la passe sous **6 Gio**
sans rien publier. L'un des motifs écrits de cet arbitrage est que **la mémoire prise par la passe
n'a jamais été mesurée**. Cette note est cette mesure. Elle a été prise en lançant réellement la
passe sous garde, pas en l'estimant.

## L'essai, et son résultat

| Heure UTC | Mémoire libre | Pipeline (WorkingSet de l'arbre) | Action |
| --- | ---: | ---: | --- |
| 16:41:33 | **12,17 Gio** | — | départ accepté (au-dessus du WARN de 8) |
| 16:42:34 | 9,81 | non instrumenté | rien |
| 16:43:34 | 8,47 | non instrumenté | rien |
| 16:44:35 | **6,12** | non instrumenté | **WARN** (sous 8) |
| 16:45:36 | **1,53** | non instrumenté | **ARRÊT** (sous 6) → arbre tué |
| 16:45:47 | 11,88 | — | mémoire rendue en **11 s** |

La **mémoire libre du siège** a chuté de **10,6 Gio en 3 min 25** — et la console montre que la
passe n'était encore que dans la **récolte** (`generateImages() called`, `Entering
GenerateHarvestImages.`, `Navigating to Cardpen URL: …`). Le pic de la première langue n'a pas été
atteint : la chute s'est produite pendant la récolte seule. **À qui ces 10,6 Gio appartiennent, en
revanche, demande une attribution** que la garde v1 ne faisait pas — voir plus bas, où la mesure
tranchée contredit la lecture immédiate.

**Rien n'a été publié** : aucun asset, aucune release, aucun tag. La consigne de l'arbitrage est
respectée à la lettre — l'arrêt est un arrêt, pas un résultat partiel.

## Ce que la mesure établit — et ce qu'elle ne permet pas de conclure

**Un fait, d'abord, sur l'instrument.** La garde v1 n'échantillonnait que
`FreePhysicalMemory`, une grandeur **système** : elle mesure le siège, pas la passe. Un voisin qui
alloue — la VM WSL d'une autre lane, une campagne de bancs PowerShell, un build — fait tomber ce
chiffre sans que la passe y soit pour rien. La chute de l'essai 1 ne peut donc pas être attribuée
au pipeline par la garde v1 seule, et c'est précisément ce que la v2 corrige en journalisant le
WorkingSet de l'arbre du pipeline.

**Ce que le second essai montre** (siège au repos, cache de récolte présent) : l'arbre du pipeline
tient **1,5 à 2,2 Gio** de WorkingSet, **1,30 Gio** de mémoire privée, **0,00 Gio** de fichier
d'échange — pendant que la mémoire libre du siège oscillait entre 6,88 et 7,79 Gio **sans que la
passe bouge**. Autrement dit : le signal de la garde se déplace tout seul, et la consommation réelle
de la passe, à ce stade, est d'un ordre de grandeur inférieur à la chute observée à l'essai 1.

**Conséquence sur le seuil de 8 Gio.** Elle n'est pas celle qu'on attendait. La passe n'a pas
besoin de 10 Gio pour elle-même ; mais un **seuil sur la mémoire libre du siège** est instable par
construction sur une machine partagée : il peut couper une passe saine parce qu'un voisin a alloué.
Deux corrections en découlent, et elles ne coûtent rien :

1. **Ne pas lancer de travail lourd à côté de la passe** (bancs, builds, suites de tests) — c'était
   le cas de l'essai 1, et c'est la première explication à écarter avant d'accuser le pipeline.
2. **Juger la passe sur son propre arbre** (WorkingSet et mémoire privée), la mémoire libre du siège
   ne servant que de garde-fou de dernier recours — et de préférence sur plusieurs échantillons
   consécutifs, pas un seul.

**Ce qui reste à mesurer, et qui est en cours** : la **récolte des Fallacies** (175 cartes), que ni
l'essai 1 ni le début de l'essai 2 n'ont atteinte — l'essai 1 a été coupé pendant la récolte de
Rules et Memo, l'essai 2 l'a trouvée en cache. C'est le seul stage qui peut encore expliquer la
chute de l'essai 1, et c'est celui où la passe complète passe le plus de temps.

## Réserve d'attribution, nommée

Trois campagnes de bancs PowerShell tournaient dans la fenêtre de l'essai 1, sur le même siège.
La mesure de 12,17 → 1,53 Gio est donc **une mesure du siège sous charge**, pas une attribution à
la passe : elle ne vaut comme « consommation de la passe » que si l'on suppose que rien d'autre
n'allouait, ce qui est faux dans ce cas précis. L'essai 2 a été lancé sans banc concurrent
précisément pour lever cette réserve.

## Ce qui reste utilisable de l'essai arrêté

L'arrêt n'a pas saccagé la récolte : les fichiers `.harvest.json` écrits avant la coupure sont
**complets et valides**, vérifiés par `json.load` puis par comptage :

| Jeu | Langues | Faces | Dos | Dpi |
| --- | --- | ---: | ---: | ---: |
| Rules | **6 sur 8** : `ar en es fr pt ru` | **15** (attendu 15) | 0 | 300 |
| Memo | `fr en pt` | **1** | **1** | 300 |

⇒ une reprise **ne repaie pas** ces quatre minutes : le cache est réutilisé tel quel. C'est un
point pratique — la passe rouge n'a pas été du travail perdu.

## Le piège de l'instrument, noté pour la prochaine fois

Une garde mémoire qui écrit ses propres messages dans le fichier qu'elle passe à
`Start-Process -RedirectStandardOutput` **se noie elle-même** : la redirection tronque le fichier
à chaque écriture. Les messages de la garde et la console du pipeline vont dans **deux fichiers
distincts** ; l'instrument publié respecte cette séparation.

## Ce que cette note ne dit pas

- **Rien** sur la phase d'assemblage PDF ni sur la phase CMYK : la passe n'y est jamais arrivée.
- **Rien** sur un serveur de plus grande mémoire : la mesure est celle de **ce** siège, avec les
  autres lanes de la machine actives.
- La consommation n'est pas un pic stable : c'est une **montée** observée sur 3 min 25, en récolte.
  Une passe complète pourrait monter plus haut, ou se stabiliser — non mesuré.

## Instrument

[`scripts/2026-12-06-garde-memoire-passe.ps1`](scripts/2026-12-06-garde-memoire-passe.ps1) —
seuils, pas d'échantillonnage et fichiers de sortie en paramètres. Codes de sortie : `0` passe
terminée, `2` refus de départ (sous le WARN), `3` arrêt par la garde, sinon le code de la passe.
