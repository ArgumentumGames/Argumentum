# docs/issues — trois gabarits d'issues de février 2026

<!-- index-of-record -->

Ce dossier est un **index de référence** : chaque fichier suivi y est listé avec ce qu'il vaut aujourd'hui. Ajoutez un fichier, ajoutez sa ligne — `python tools/test_docs-index-contract.py` rougit sinon. Les trois statuts et la méthode sont dans [`docs/agents/consolidation.md`](../agents/consolidation.md).

## Où en est le sujet

Trois textes écrits le 20/02/2026 comme gabarits d'issues, sur des défauts de gabarit. **Aucun n'est référencé par le dépôt** (`git grep docs/issues` : 0 ligne) et le dépôt a quitté l'état qu'ils décrivent — mesuré le 2026-12-05 sur `cadde6b2` : le format poker vaut `2.5"×3.5"` (63,5 × 88,9 mm) dans `Generation/CardPen/js/const.js`, le gabarit Rules vivant est à 300 DPI, et son CSS porte 21 sélecteurs dont des sélecteurs nommés pour trois des quatre variantes (aucun pour « parlotte »). Ils restent comme pièces datées — on ne les exécute pas, on ne les « corrige » pas.

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`ISSUE-001-poker-dimensions.md`](ISSUE-001-poker-dimensions.md) | 2026-02-20 | `historical` | « Poker at 58 mm instead of 63.5 » — état de février. Clos par mesure : le format poker du jour vaut 2.5"×3.5" |
| [`ISSUE-002-rules-css-styling.md`](ISSUE-002-rules-css-styling.md) | 2026-02-20 | `historical` | « New variants missing CSS styling » — état de février. Le gabarit Rules porte aujourd'hui des sélecteurs nommés pour bingo, moulin et baratin ; aucun pour « parlotte » (mesure, pas verdict) |
| [`ISSUE-003-rules-dpi.md`](ISSUE-003-rules-dpi.md) | 2026-02-20 | `historical` | « Rules still at 500 DPI » — le gabarit Rules vivant déclare `"dpi": 300` (mesuré 2026-12-05) |
