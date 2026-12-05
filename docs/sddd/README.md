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
