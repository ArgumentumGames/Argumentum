# docs/distribution — arbitrer le canal de distribution

<!-- index-of-record -->

Ce dossier est un **index de référence** : chaque fichier suivi y est listé avec ce qu'il vaut aujourd'hui. Ajoutez un fichier, ajoutez sa ligne — `python tools/test_docs-index-contract.py` rougit sinon. Les trois statuts et la méthode sont dans [`docs/agents/consolidation.md`](../agents/consolidation.md).

## Où en est le sujet

L'arbitrage **n'est pas rendu** : #1188 est ouverte, aucun contact n'a été pris, aucun prix fixé, aucune voie recommandée — le dossier le dit et le tient. Ce qu'il apporte, et qui reste valable : trois mesures qui déplacent l'arbitrage (la licence du corpus est documentée — CC BY-SA 4.0 sur 7 fichiers énumérés, `LICENSE-CONTENT.md` —, le catalogue est déjà livré, le contenu de la boîte couple la décision à deux autres chantiers ouverts) et une matrice de préparation par voie. Relu le 2026-12-05 sur `cadde6b2` : son §1.a a été corrigé le 25/09 ; il ne conclut plus à un « blocage dur » par LGPL-3.0.

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`1188-dossier-arbitrage-canal.md`](1188-dossier-arbitrage-canal.md) | 2026-09-26 | `current` | Les quatre voies, ce que le dépôt peut déjà établir, ce qui exige un contact, et la matrice voie × prérequis. La décision reste celle de l'owner |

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
