# docs/design — les fiches de style des livrables

<!-- index-of-record -->

Ce dossier est un **index de référence** : chaque fichier suivi y est listé avec ce qu'il vaut aujourd'hui. Ajoutez un fichier, ajoutez sa ligne — `python tools/test_docs-index-contract.py` rougit sinon. Les trois statuts et la méthode sont dans [`docs/agents/consolidation.md`](../agents/consolidation.md).

## Où en est le sujet

L'illustration des couvertures de variantes de jeu (#1369) **n'est pas commencée** : la fiche ci-dessous est la mesure de départ (famille visuelle, palette), et son en-tête le dit (« fiche AVANT toute génération »). Le travail à venir — un gabarit adressé par donnée et des illustrations — vit dans #1369, ouverte. Relu le 2026-12-05 sur `cadde6b2` : les trois visuels suivis qu'elle échantillonne existent (`Cards/Rules/Assets/bg-rules.jpg`, `rules-kids.png`, `rules-board.png`) ; le quatrième (`rules_01_face.png`) est un artefact de l'arbre Release, non suivi, comme la fiche l'indique.

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`1369-fiche-style-covers-variantes.md`](1369-fiche-style-covers-variantes.md) | 2026-09-17 | `current` | La fiche de style des covers de variantes : famille visuelle et palette mesurées sur quatre visuels. Gouverne la génération à venir de #1369 |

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
