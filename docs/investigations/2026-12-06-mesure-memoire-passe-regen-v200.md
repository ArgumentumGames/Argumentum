# P23-71 — ce que la passe de régénération v2.0.0 prend en mémoire (mesure du 2026-12-06)

**Question posée.** L'arbitrage d'ai-01 du 2026-12-06 (~15:35Z) a remplacé le seuil historique de
**16 Gio libres** par un départ dès **8 Gio**, avec une garde qui arrête la passe sous **6 Gio**
sans rien publier. L'un des motifs écrits de cet arbitrage est que **la mémoire prise par la passe
n'a jamais été mesurée**. Cette note est cette mesure. Elle a été prise en lançant réellement la
passe sous garde, deux fois, pas en l'estimant.

## Essai 1 — garde à seuil instantané, sans attribution

| Heure UTC | Mémoire libre du siège | Arbre du pipeline | Action |
| --- | ---: | ---: | --- |
| 16:41:33 | **12,17 Gio** | non instrumenté | départ accepté |
| 16:42:34 | 9,81 | non instrumenté | rien |
| 16:43:34 | 8,47 | non instrumenté | rien |
| 16:44:35 | **6,12** | non instrumenté | **WARN** |
| 16:45:36 | **1,53** | non instrumenté | **ARRÊT** → arbre tué |
| 16:45:47 | 11,88 | — | mémoire rendue en **11 s** |

La mémoire libre du siège a chuté de **10,6 Gio en 3 min 25**, alors que la console montre que la
passe n'était encore que dans la **récolte** (`generateImages() called`, `Entering
GenerateHarvestImages.`, `Navigating to Cardpen URL: …`). **À qui ces 10,6 Gio appartiennent
demande une attribution** — la garde v1 n'en faisait pas.

## Essai 2 — garde instrumentée, siège au repos

| Heure UTC | Libre du siège | Pipeline WorkingSet | Action |
| --- | ---: | ---: | --- |
| 16:48:53 | **9,22** | 0,13 (1 processus) | départ accepté |
| 16:49:42 | 8,85 | 0,40 (10) | rien |
| 16:50:14 | 7,38 | **2,19** | WARN |
| 16:51:18 | 7,65 | 1,50 | WARN |
| 16:51:34 → 16:52:06 | 8,00 → 8,23 | 1,50–1,51 | rien (le libre **remonte seul**) |
| 16:53:10 | 7,37 | 1,53 | WARN |
| 16:53:27 | 6,57 | 2,14 | WARN |
| 16:54:00 | **4,82** | **2,32** | **ARRÊT** → arbre tué |
| 16:54:13 | 7,03 | — | mémoire rendue en **13 s** |

Mesure ponctuelle complémentaire, au même moment : arbre **1,51 Gio** de WorkingSet, **1,30 Gio** de
mémoire privée, **0,00 Gio** de fichier d'échange ; commit libre du système **30,82 Gio** sur une
limite de **159,70 Gio**.

## Ce que la mesure établit

1. **La passe est légère.** Sur toute la durée de l'essai 2, l'arbre du pipeline n'a **jamais
   dépassé 2,32 Gio** — pendant la récolte *et* au début de l'assemblage (cache de récolte
   réutilisé : à 3 min 15 la passe était déjà dans `PrepareCardSetDocuments`). Rien de comparable
   aux 10,6 Gio de l'essai 1.
2. **La garde mesure le siège, pas la passe.** Même au repos, la mémoire libre est tombée de 9,22 à
   4,82 Gio (−4,40) alors que l'arbre du pipeline ne prenait que +2,19 Gio : **la moitié de la
   chute vient d'ailleurs** (VM WSL d'autres lanes, mesurée à 13,6 Gio de WorkingSet sur ce siège,
   builds, suites de tests). Une garde branchée sur `FreePhysicalMemory` ne peut pas faire la
   différence, et un voisin suffit à la faire tomber.
3. **Le seuil instantané tue une passe saine.** Dans les **deux** essais, l'arrêt a été déclenché
   par **un seul** échantillon sous le seuil (1,53 puis 4,82), chaque fois suivi d'une remontée
   spontanée (11,88 en 11 s ; 7,03 en 13 s). Une pression réelle dure ; ces transitoires, non.
4. **Le pas de 60 s est trop grossier.** Dans l'essai 1, la mémoire libre a perdu **4,6 Gio dans un
   seul intervalle** de 60 s : une garde à ce pas ne peut pas arrêter *près* du seuil, elle arrête
   4 à 5 Gio plus bas. L'instrument publié échantillonne à **15 s**.

## Ce que la mesure change dans la garde

**Le seuil ne change pas** — 6 Gio d'arrêt et 8 Gio de départ restent la décision d'ai-01. C'est la
**persistance** qui change : il faut **3 échantillons consécutifs** sous le seuil (45 s à 15 s de
pas) pour arrêter. Sur les deux essais, aucun n'aurait été arrêté par ce critère, et les deux
transitoires se sont résorbés d'eux-mêmes.

Le départ à 8 Gio, lui, est **attendu, pas abaissé** : quand le siège est occupé par d'autres
lanes, la garde attend que le seuil soit atteint au lieu de partir en dessous.

## Ce qui reste non mesuré — et qui est dit

La **récolte des Fallacies** (175 cartes) n'a été atteinte par aucun des deux essais : l'essai 1 a
été coupé pendant la récolte de Rules et Memo, l'essai 2 l'a trouvée en cache. C'est le seul stage
qui peut encore expliquer la chute de l'essai 1, et le seul dont le pic n'est pas connu.

## Ce qui reste utilisable des essais arrêtés

L'arrêt n'a pas saccagé la récolte : les `.harvest.json` écrits avant la coupure sont **complets et
valides**, vérifiés par `json.load` puis par comptage :

| Jeu | Langues | Faces | Dos | Dpi |
| --- | --- | ---: | ---: | ---: |
| Rules | **6 sur 8** : `ar en es fr pt ru` | **15** (attendu 15) | 0 | 300 |
| Memo | `fr en pt` | **1** | **1** | 300 |

⇒ une reprise **ne repaie pas** ces minutes : le cache est réutilisé tel quel (constaté à l'essai
2, qui a sauté la récolte et est entré directement dans l'assemblage).

## Le piège de l'instrument, noté pour la prochaine fois

Une garde mémoire qui écrit ses propres messages dans le fichier qu'elle passe à
`Start-Process -RedirectStandardOutput` **se noie elle-même** : la redirection tronque le fichier à
chaque écriture. Les messages de la garde et la console du pipeline vont dans **deux fichiers
distincts** ; l'instrument publié respecte cette séparation.

## Ce que cette note ne dit pas

- **Rien** sur la phase d'assemblage PDF complète ni sur la phase CMYK : aucun essai n'y est arrivé.
- **Rien** sur un autre siège : la mesure est celle de **celui-ci**, avec les autres lanes de la
  machine actives.
- Le WorkingSet sous-déclare sous pression : c'est pourquoi l'instrument journalise aussi la
  **mémoire privée** et le **fichier d'échange** de l'arbre (mesurés à 1,30 et 0,00 Gio).

## Instrument

[`scripts/2026-12-06-garde-memoire-passe.ps1`](scripts/2026-12-06-garde-memoire-passe.ps1) —
seuils, persistance, pas d'échantillonnage, attente de départ et fichiers de sortie en paramètres.
Codes de sortie : `0` passe terminée, `2` refus de départ (sous le WARN après attente), `3` arrêt
par la garde sur pression soutenue, sinon le code de la passe.
