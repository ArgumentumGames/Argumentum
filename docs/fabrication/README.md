# docs/fabrication — la fabrication physique du jeu

<!-- index-of-record -->

Ce dossier est un **index de référence** : chaque fichier suivi y est listé avec ce qu'il vaut aujourd'hui. Ajoutez un fichier, ajoutez sa ligne — `python tools/test_docs-index-contract.py` rougit sinon. Les trois statuts et la méthode sont dans [`docs/agents/consolidation.md`](../agents/consolidation.md).

## Où en est le sujet

#1187 est ouverte : le dossier **chiffre** l'appel d'offres — volumes mesurés sur les PDF réellement produits, géométrie et fonds perdu, cahier des charges, matrice à transmettre — et ne tranche rien. Les décisions post-mesure déjà prises y sont écrites (une boîte par langue, `NbCopies = 7`, volumes 197 / 364 / 495 selon le contenu). Le §9 liste les gates restants avant tout envoi aux façonniers. Relu le 2026-12-05 sur `cadde6b2` : la structure du dossier et ses gates sont ceux décrits ; ses volumes restent des chiffres datés, à re-mesurer avant devis.

| Fichier | Daté | Statut | Ce que c'est |
|---|---|---|---|
| [`1187-dossier-fabrication.md`](1187-dossier-fabrication.md) | 2026-11-23 | `current` | Volumes mesurés, géométrie, cahier des charges et matrice d'appel d'offres, défauts déjà soldés, gates restants. Gouverne la préparation de l'offre de fabrication |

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
