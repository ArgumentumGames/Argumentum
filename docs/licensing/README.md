# docs/licensing — les mesures qui fondent la double licence

<!-- index-of-record -->

Ce dossier est un **index de référence** : chaque fichier suivi y est listé avec ce qu'il vaut aujourd'hui. Ajoutez un fichier, ajoutez sa ligne — `python tools/test_docs-index-contract.py` rougit sinon. Les trois statuts et la méthode sont dans [`docs/agents/consolidation.md`](../agents/consolidation.md).

## Où en est le sujet

La double licence est en place : code sous LGPL-3.0 ([`LICENSE`](../../LICENSE)), contenu sous CC BY-SA 4.0 sur **7 fichiers énumérés** ([`LICENSE-CONTENT.md`](../../LICENSE-CONTENT.md), GO owner du 2026-09-21). Ce qui reste ouvert pour la production du jeu est l'accord du co-auteur pour publier la prose des règles sous CC BY-SA 4.0 (#1498, ouverte). Les trois fichiers ci-dessous sont des **mesures datées** : ce qui gouverne aujourd'hui est `LICENSE-CONTENT.md` ; pour les dépendances, [`docs/agents/dependencies.md`](../agents/dependencies.md) porte les versions stables. `LICENSE-CONTENT.md` cite deux d'entre eux — ils restent en place.

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`1188-attribution-par-fichier-et-survivance.md`](1188-attribution-par-fichier-et-survivance.md) | 2026-09-21 | `historical` | Attribution des co-auteurs par fichier et par survivance au `HEAD` (base `6694d702`). Mesure au service de #1188 ; les comptes sont ceux de sa base |
| [`dependency-license-inventory.md`](dependency-license-inventory.md) | 2026-10-08 | `historical` | Audit des licences des dépendances (trois passes, la dernière le 08/10) et le constat qui a fait de QuestPDF une version épinglée. Re-mesurer avant de citer : les versions vivent dans [`dependencies.md`](../agents/dependencies.md) |
| [`licence-contenu-perimetre-2026-09-21.md`](licence-contenu-perimetre-2026-09-21.md) | 2026-09-21 | `historical` | La mesure qui a servi à écrire `LICENSE-CONTENT.md` : périmètre énuméré, et les trois points qu'elle ne tranche pas |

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
