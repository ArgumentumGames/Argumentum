# `docs/` — les constats datés du dépôt, par domaine

<!-- index-of-record -->

`docs/` ne contient pas la documentation vivante du produit : celle-ci vit dans [`AGENTS.md`](../AGENTS.md),
[`CLAUDE.md`](../CLAUDE.md) et `docs/agents/`. Il contient les **pièces datées** des chantiers — constats,
dossiers de validation, plans, mesures — et, pour chaque zone, un **index de record** qui dit ce que vaut
chaque pièce aujourd'hui. Rien ne s'y supprime : une pièce périmée porte son statut.

Cet index est le **parent** des 21 sous-index : il les cite, et chaque sous-index tient ses propres fichiers.
Les 10 fichiers de la racine, eux, ne sont dus qu'ici. La CI tient l'ensemble :
`python tools/test_docs-index-contract.py` rougit un fichier suivi non cité, un lien mort, ou une ligne
citante sans statut. Les trois statuts et la méthode sont dans [`docs/agents/consolidation.md`](agents/consolidation.md).

| Statut | Sens |
|---|---|
| `current` | Dit l'état d'aujourd'hui et gouverne encore un geste à venir |
| `superseded` | Remplacé : la ligne nomme ce qui le remplace, par un second lien ou une référence #N |
| `historical` | Pièce d'un travail clos : vraie à sa date, à ne pas exécuter ni « corriger » |

## Les 21 sous-index

Le statut porte ici sur **l'index** lui-même (il est tenu à jour), pas sur son contenu : le statut de chaque
pièce est dans son sous-index.

| Dossier | Ce qu'il tient | Statut |
|---|---|---|
| [agents](agents/) | Le détail lu à la demande derrière `AGENTS.md` et `CLAUDE.md` | `current` |
| [corpus](corpus/) | Constats datés des chantiers de corpus | `current` |
| [design](design/) | Les fiches de style des livrables | `current` |
| [distribution](distribution/) | Arbitrer le canal de distribution | `current` |
| [dnn](dnn/) | Le site DNN : mise à niveau, go-live, fichiers servis | `current` |
| [dnn-localization](dnn-localization/) | L'arc de documentation DNN (#131, #132, #457) | `current` |
| [fabrication](fabrication/) | La fabrication physique du jeu | `current` |
| [investigations](investigations/) | Archive des enquêtes et du débogage | `current` |
| [issues](issues/) | Trois gabarits d'issues de février 2026 | `current` |
| [licensing](licensing/) | Les mesures qui fondent la double licence | `current` |
| [ontology](ontology/) | Les ontologies OWL de la taxonomie | `current` |
| [publication](publication/) | Ce que la release et le site publient | `current` |
| [quality](quality/) | Preuves de qualité et de release | `current` |
| [release](release/) | Préparer le verdict visuel et la communication aux associés | `current` |
| [release-dossier](release-dossier/) | Les pièces du dossier de release v2.0.0 (#134) | `current` |
| [release-review-v0.9.0](release-review-v0.9.0/) | La relecture visuelle v0.9.0 (Thomas et Adeline) | `current` |
| [repo](repo/) | Hygiène du dépôt : poids de `.git`, dette de tests | `current` |
| [sddd](sddd/) | Journaux de mission SDDD (2025) | `current` |
| [site](site/) | Mesures et corrections du contenu du site | `current` |
| [taxonomy](taxonomy/) | Constats datés des chantiers de taxonomie | `current` |
| [translation](translation/) | Liens natifs, relectures de fidélité, modèle de traduction | `current` |

## Les 10 fichiers de la racine

Aucun n'est supprimé : chacun garde son contenu et porte son statut. La date est celle de son dernier commit
(`git log -1 --format=%cs -- <fichier>`).

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [RELEASE-NOTES-v2.0.0.md](RELEASE-NOTES-v2.0.0.md) | 2026-09-15 | `current` | Brouillon des notes v2.0.0 ; attend la relecture de l'owner (#999 DoD 3) ; chiffres re-mesurés le 15/09, qualifiés en annexe A |
| [RELEASE-ENTRY-POINT-v0.9.0.md](RELEASE-ENTRY-POINT-v0.9.0.md) | 2026-09-13 | `historical` | Point d'entrée du chantier release sous son ancien nom (v0.9.0 → v2.0.0), traces datées conservées |
| [RELEASE-NOTES-v0.9.0.md](RELEASE-NOTES-v0.9.0.md) | 2026-09-13 | `historical` | Premier brouillon des notes (po-2023), rafraîchi une fois ; le brouillon vivant est celui de la v2.0.0 |
| [RELEASE-NOTES-v0.9.0-DRAFT-consolidated.md](RELEASE-NOTES-v0.9.0-DRAFT-consolidated.md) | 2026-09-13 | `historical` | Consolidation du brouillon v0.9.0 avec le travail post-bundle-v3 ; n'est plus le brouillon à coller |
| [RELEASE-VALIDATION-v0.9.0.md](RELEASE-VALIDATION-v0.9.0.md) | 2026-09-13 | `historical` | Dossier de validation technique : assets validés, arbitrages D1-D4 tranchés le 2026-08-08 |
| [RELEASE-VERIFICATION-INDEX-v0.9.0.md](RELEASE-VERIFICATION-INDEX-v0.9.0.md) | 2026-09-13 | `historical` | Index de vérification des docs release avant le tag |
| [RELEASE-VISUAL-GO-SESSION-v0.9.0.md](RELEASE-VISUAL-GO-SESSION-v0.9.0.md) | 2026-09-13 | `historical` | Parcours guidé de la session GO visuel |
| [release-v0.9.0-validation-brief.md](release-v0.9.0-validation-brief.md) | 2026-07-05 | `superseded` par [RELEASE-VALIDATION-v0.9.0.md](RELEASE-VALIDATION-v0.9.0.md) | Brief « sur pièce » du 13/06 ; son propre bandeau le déclare remplacé |
| [v0.9.0-readiness-and-disk-recovery.md](v0.9.0-readiness-and-disk-recovery.md) | 2026-07-05 | `historical` | Partie 1 périmée (compteurs pré-bundle v3) ; partie 2 = constat du crash disque du 13/06 |
| [comparison-plan.md](comparison-plan.md) | 2026-03-03 | `historical` | Plan de comparaison référence 2023 contre génération de l'époque |

## Comment cet index se tient

- Un fichier ajouté à la racine de `docs/` demande sa ligne ici, et un dossier qui gagne son index demande sa
  ligne dans le premier tableau.
- Un sous-index perd sa marque et rougit ; un fichier non cité rougit. La liste `REQUIRED_INDEXES` du contrat
  contient `docs`, afin que cet index ne puisse pas sortir du contrat en silence.
- Un statut `current` se re-mesure avant d'être cité ; le doute se tranche en `historical`, jamais en `current`.

Relu le 2026-12-05 sur `master` `2b83edf2`.

---

## Files added from 2026-12-07 on — inserted by slot

From 2026-12-07 on, a file whose name carries a date is indexed **here**, not in the tables
above: the contract `tools/test_458-p24-97-insert.py` goes red otherwise. The row is placed at
the rank of its **slot** — the first two hexadecimal digits of the SHA-256 of its file name —
so that two branches adding two files write to two different lines and merge in either order:

```
python -I tools/458-p24-97-insert.py index-row <this README> --file <name> --date <YYYY-MM-DD> --status <current|historical|superseded> --what "<one sentence>"
```

The first column carries the slot, so the order of the table can be checked by eye. **The
limit**: the rows already here are what cut the table into intervals, so an EMPTY table has a
single one — its first two additions still meet on the same line (measured: 100 % of the
pairs while the table is empty, 14 % after a dozen rows, 3 % after fifty). A conflict is then
resolved by keeping both rows and re-running `check`, which names the one to move. The rows
of the tables above stay where they are.

<!-- grain-fiches:begin -->
| Slot | File | Date | Status | What it is |
|---|---|---|---|---|
<!-- grain-fiches:end -->
