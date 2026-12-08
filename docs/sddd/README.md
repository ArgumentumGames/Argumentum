# docs/sddd — journaux de mission SDDD (2025)

<!-- index-of-record -->

Ce dossier est un **index de référence** : chaque fichier suivi y est listé avec ce qu'il vaut aujourd'hui. Ajoutez un fichier, ajoutez sa ligne — `python tools/test_docs-index-contract.py` rougit sinon. Les trois statuts et la méthode sont dans [`docs/agents/consolidation.md`](../agents/consolidation.md).

## Où en est le sujet

Cinq journaux de mission de 2025, écrits pendant la reconstitution du pipeline : configuration par défaut, stabilisation des tests visuels, régressions de génération, finalisation des PDF, grounding conversationnel. Tous sont **clos** à leur date et se déclarent comme tels ; ils sont cités comme traces par des rapports de [`docs/investigations/`](../investigations/) de 2025. Aucun ne s'exécute : un journal daté se cite, il ne se « corrige » pas.

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`2025-08-11-stabilisation-pipeline-visuel.md`](2025-08-11-stabilisation-pipeline-visuel.md) | 2025-08-28 | `historical` | Journal de stabilisation du pipeline de tests visuels (Playwright + CardPen) — statut déclaré : terminé |
| [`2025--08-28-reparation-config-defaut.md`](2025--08-28-reparation-config-defaut.md) | 2025-12-14 | `historical` | Journal de la correction de la `TimeoutException` du pipeline d'assets : cause racine (référence circulaire, script non chargé) et correctifs |
| [`2025-08-28-investigation-regressions-generation.md`](2025-08-28-investigation-regressions-generation.md) | 2025-12-14 | `historical` | Investigation des régressions de génération d'assets après la stabilisation technique |
| [`2025-09-20-finalisation-pipeline-pdf.md`](2025-09-20-finalisation-pipeline-pdf.md) | 2025-12-14 | `historical` | Mission de finalisation du pipeline de génération PDF |
| [`2025-10-15-grounding-conversationnel-pipeline-pdf.md`](2025-10-15-grounding-conversationnel-pipeline-pdf.md) | 2026-02-01 | `historical` | Documentation SDDD du grounding du pipeline PDF : régénération des assets Poker et Tarot (clôture de mission, 15/10/2025) |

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
