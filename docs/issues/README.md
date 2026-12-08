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
