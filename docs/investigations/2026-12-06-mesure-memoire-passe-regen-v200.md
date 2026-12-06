# P23-71 — ce que la passe de régénération v2.0.0 prend en mémoire (mesure du 2026-12-06)

**Question posée.** L'arbitrage d'ai-01 du 2026-12-06 (~15:35Z) a remplacé le seuil historique de
**16 Gio libres** par un départ dès **8 Gio**, avec une garde qui arrête la passe sous **6 Gio**
sans rien publier. L'un des motifs écrits de cet arbitrage est que **la mémoire prise par la passe
n'a jamais été mesurée**. Cette note est cette mesure. Elle a été prise en lançant réellement la
passe sous garde, **trois fois** — et la troisième mesure corrige la lecture des deux premières.

## Le résultat, en une ligne

**Le pic est dans la récolte des images, pas dans l'assemblage PDF** : **≥ 8,09 Gio** de WorkingSet
(7,39 Gio privés) atteints en **60 secondes**, par **10 processus `chrome.exe`**, et la courbe
montait encore quand la garde a coupé. L'assemblage, lui, tient **2,32 Gio**. Un départ à 8 Gio avec
un arrêt à 6 Gio ne peut donc pas traverser une récolte.

## Les trois essais

| Essai | Mémoire libre du siège | Arbre du pipeline | Où en était la passe | Action |
| --- | ---: | ---: | --- | --- |
| 1 — garde 60 s, sans attribution | 12,17 → 6,12 → **1,53 Gio** | non instrumenté | récolte Rules+Memo, **sans cache** | **ARRÊT** (3 min 25) |
| 2 — garde 15 s, instrumentée | 9,22 → **4,82 Gio** | **pic 2,32 Gio** | **assemblage** (cache de récolte présent) | **ARRÊT** (5 min 07) |
| 3 — garde v3, instrumentée | 12,36 → **4,12 Gio** | **pic 8,09 Gio** (privés 7,39) | **récolte Fallacies** | **ARRÊT** (2 min 40) |

La montée de l'essai 3, échantillon par échantillon (pas de 15 s) :

| Heure UTC | Libre du siège | Pipeline WorkingSet | Privés | Processus |
| --- | ---: | ---: | ---: | --- |
| 16:57:17 | 12,59 | 0,13 | 0,09 | 1 |
| 16:57:33 | 11,66 | 1,17 | 0,79 | 12 |
| 16:57:50 | 5,90 | 6,32 | 5,85 | 13 |
| 16:58:06 | 4,27 | 7,38 | 6,88 | 13 |
| 16:58:22 | **4,12** | **8,09** | **7,39** | 13 (**10 `chrome.exe`**) |

**Rien n'est publié** dans aucun des trois cas : aucun asset, aucune release, aucun tag.

## Ce que la mesure établit

1. **Le stade fait toute la différence.** Assemblage : 1,5 à 2,3 Gio. Récolte d'un jeu de 175
   cartes : **≥ 8 Gio**, en une minute. Une moyenne sur la passe n'a donc aucun sens : c'est un pic
   par jeu de cartes, et il tombe à chaque langue.
2. **Le mécanisme se lit dans le code.** `CardPenHarvest.Images` est un
   `Dictionary<string, string>` (`WebBasedGenerator/Cardpen/CardSetHarvest.cs:19`) : **une chaîne
   base64 par image, gardée en mémoire** jusqu'à l'écriture du `_harvest.json`. Le volume écrit pour
   ce même jeu, mesuré sur l'arbre Debug, est de **74,27 Mo** (`Fallacies_harvest_ar.json`) et
   **216,03 Mo** (`Fallacies-Web_harvest_ar.json`), par langue. ⚠️ Ces tailles **ne suffisent pas**
   à expliquer 8 Gio : l'accumulation des chaînes est un facteur, pas la totalité ; le reste est du
   côté navigateur (10 pages, canevas plein format, caches de polices). **Ce qui est mesuré est le
   total de l'arbre ; la part navigateur / application n'est pas séparée** — c'est la prochaine
   question, pas une conclusion.
3. **Le seuil de 8 Gio ne peut pas fonctionner.** Avec un pic ≥ 8 Gio et un plancher de 6 Gio, il
   faudrait **≥ 14 Gio libres** au moment de la récolte. Le seuil de **16 Gio** d'origine était du
   bon ordre de grandeur — et il l'était pour la bonne raison, pas par héritage de l'écran bleu du
   04/10.
4. **Les voisins comptent aussi, mais ne dominent pas.** À l'essai 2 (assemblage), la mémoire libre
   a perdu 4,40 Gio quand le pipeline n'en prenait que 2,19 : la moitié de cette chute-là venait
   d'ailleurs (`vmmemWSL` tient 13,6 Gio sur ce siège et bouge). Aux essais 1 et 3, le pipeline
   explique l'essentiel.
5. **La persistance de l'arrêt fonctionne.** À l'essai 3 la montée était **monotone** : la garde v3
   a exigé 3 échantillons consécutifs sous 6 Gio et a coupé au troisième (4,12 Gio). C'est le
   comportement voulu — un transitoire ne suffit plus, une pression réelle coupe toujours.

## Ce que la mesure change dans la garde

**Les seuils ne changent pas** — 6 Gio d'arrêt et 8 Gio de départ restent la décision d'ai-01.
Ce qui a changé pendant la journée, c'est l'**instrument** : pas de **15 s** (le pas de 60 s de
l'essai 1 a laissé perdre 4,6 Gio dans un seul intervalle), journalisation du **WorkingSet, des
pages privées et du fichier d'échange de l'arbre** (seuls chiffres qui attribuent la consommation),
arrêt sur **3 échantillons consécutifs**, et **attente** du seuil de départ au lieu de partir en
dessous.

## Ce qu'il reste à décider, et ce n'est pas à moi

Le seuil de 16 Gio était le bon ordre. Trois voies, dans l'ordre où je les recommande :

1. **Séparer la récolte de l'assemblage.** La récolte est déjà **cachée et reprenable** (les
   `_harvest.json` sont réutilisés tels quels, constaté à l'essai 2) : une passe « récolte
   seulement », langue par langue, puis la passe d'assemblage à 2,3 Gio. Ne coûte aucun code, rend
   la passe reprenable, et n'exige le pic que sur la durée courte de la récolte.
2. **Remonter le départ à 16 Gio**, comme avant l'arbitrage — c'est la mesure qui le dit maintenant,
   plus la prudence.
3. **Borner le pic lui-même** (moins de pages Playwright simultanées, ou écriture des images au fur
   et à mesure au lieu d'un dictionnaire en mémoire) : c'est un changement de code, donc un grain à
   part entière, et il demande d'abord de séparer la part navigateur de la part application.

## Ce qui reste utilisable des essais arrêtés

L'arrêt n'a pas saccagé la récolte déjà faite : les `.harvest.json` écrits avant les coupures sont
**complets et valides**, vérifiés par `json.load` puis par comptage :

| Jeu | Langues | Faces | Dos | Dpi |
| --- | --- | ---: | ---: | ---: |
| Rules | **8 sur 8** : `ar en es fa fr pt ru zh` | **15** (attendu 15) | 0 | 300 |
| Memo | `en es fr pt` | **1** | **1** | 300 |

Chaque fichier a été relu par `json.load` puis compté (`Faces.Images` / `Backs.Images`). ⚠️ Un
décompte antérieur, écrit dans une première version de cette note, donnait « Rules × 6 langues,
Memo × 3 » : il avait été pris **avant** que les deux dernières langues du jeu Rules soient
écrites par l'essai suivant. Le chiffre juste est celui du tableau, re-mesuré sur les 12 fichiers.

La récolte des **Fallacies** n'a **rien** laissé : coupée avant l'écriture du fichier, ce qui est le
comportement attendu (l'écriture est par jeu de cartes, en fin de jeu).

## Le piège de l'instrument, noté pour la prochaine fois

Une garde mémoire qui écrit ses propres messages dans le fichier qu'elle passe à
`Start-Process -RedirectStandardOutput` **se noie elle-même** : la redirection tronque le fichier à
chaque écriture. Les messages de la garde et la console du pipeline vont dans **deux fichiers
distincts** ; l'instrument publié respecte cette séparation.

## Ce que cette note ne dit pas

- **Rien** sur la phase d'assemblage PDF complète ni sur la phase CMYK : aucun essai n'y est arrivé.
- **Rien** sur la répartition navigateur / application du pic de 8,09 Gio : mesuré comme un total.
- **Rien** sur un autre siège : la mesure est celle de **celui-ci**, avec les autres lanes actives.

## Instrument

[`scripts/2026-12-06-garde-memoire-passe.ps1`](scripts/2026-12-06-garde-memoire-passe.ps1) —
seuils, persistance, pas d'échantillonnage, attente de départ et fichiers de sortie en paramètres.
Codes de sortie : `0` passe terminée, `2` refus de départ, `3` arrêt sur pression soutenue, sinon le
code de la passe.
