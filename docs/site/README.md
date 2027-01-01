# docs/site — measurements and corrections of the website content

<!-- index-of-record -->

This folder is an **index of record**: every tracked file in it is listed below with what it is worth today. Add a file here and you add its line — `python tools/test_docs-index-contract.py` goes red otherwise. The three statuses and the method are in [`docs/agents/consolidation.md`](../agents/consolidation.md).

Almost everything here is **evidence of closed work**. What governs go-live day is the consolidated cutover runbook [`docs/quality/1066-cutover-runbook-2026-11-04.md`](../quality/1066-cutover-runbook-2026-11-04.md) (#2148); the procedures of the website itself are indexed in [`docs/dnn/README.md`](../dnn/README.md).

## Where the subjects stand

Measured 2026-11-13 on `47d70f15`; issue states read in bulk the same day. Re-measure before quoting; the issue says what is open.

- **The gap between the served site and the preprod — #1066, closed 2026-10-06.** Three read-only sweeps (06/10, then 08/10). The analytics-tag item is closed: the cutover runbook lists « GTM/GA à rejouer (R4 — clos 08/10) » among its permanent prohibitions. The sweep itself is replayed on go-live day as step 20 of the cutover runbook.
- **Content corrections on the preprod — #1781, closed 2026-11-03.** The manifest and the grain notes are the trace of what was written there in October. One divergence is still open: of the five typos corrected on the preprod rules pages, **three** are still in the Rules card template on master (measured 2026-11-13 at `origin/master`: « sont petit objet », « à l'issu d'un », « reprend son cour. » found once each in `Cards/Rules/Argumentum_Rules_fr.json`; the other two are already correct there). The two others live in the dated Print & Play edition, `Argumentum_Rules_Francais_edition_fevrier_2022_Print_and_Play.json` (« environs » found there), a separate object whose correction is an editorial decision. It is carried by #1502 (open). A temporary « Bientôt de retour » banner posed on the shop article is to come off when the shop reopens — decision D1, #445 (open).
- **The site in other languages — #457, open.** The English-site measurement of 08/10 predates the multilingual work; the cutover runbook's #457 row governs it now (language packs and per-language probes on go-live day).
- **The ontology presentation page.** `ontologie_fr.html` is the page posed on the preprod in October (#1786). Publishing the ontology files themselves is #133 (open), step 16 of the cutover runbook.

## The files

Dates are the first and last commits touching the file (`git log`).

| File | Dated | Status | What it is |
|---|---|---|---|
| [`ontologie_fr.html`](ontologie_fr.html) | 2026-10-07 | `current` | The French presentation page of the ontology, posed on the preprod as grain K of #1781 (#1786) — the source of that page. No English counterpart is tracked (measured: `ontologie_fr.html` is the only `ontologie_*` file on master) |
| [`1066-balayage-ecart-prod-preprod.md`](1066-balayage-ecart-prod-preprod.md) | 2026-10-07 | `historical` | The control of 2026-10-06: gate 2 of #1066 measured entirely green. It opens with a warning that its first version misread the issue — read that warning |
| [`1066-rebalayage-2026-10-08.md`](1066-rebalayage-2026-10-08.md) | 2026-10-08 → 10-09 | `historical` | The re-run of that sweep on 2026-10-08 ("it replays the control, it does not replace it"). The method lives on in step 20 of the cutover runbook |
| [`1066-2a-ga4-remesure-2026-10-08.md`](1066-2a-ga4-remesure-2026-10-08.md) | 2026-10-08 | `historical` | The re-measure showing the last analytics-tag item was already closed. The earlier cutover runbook carries a correction pointing here |
| [`1781-corrections-contenu-preprod.md`](1781-corrections-contenu-preprod.md) | 2026-10-07 | `historical` | Manifest of every content correction written on the preprod for #1781 (v3.2), with backups and served checks. Its open-items table still holds one live divergence, carried by #1502 — see above |
| [`1781-grains-DEF-recherches.md`](1781-grains-DEF-recherches.md) | 2026-10-07 | `historical` | Measurements and recommendations for grains D, E and F (nothing written for those), then the grains posed afterwards, with a summary of every write of the pass |
| [`1781-mesure-site-en-anglais.md`](1781-mesure-site-en-anglais.md) | 2026-10-08 | `historical` | What an English version of the site would cost, measured on 2026-10-08 (pages, words, mechanisms). Overtaken by the multilingual site of #457 — see the contradictions |
| [`2421-formulaire-inscription-tiers-imbrique.md`](2421-formulaire-inscription-tiers-imbrique.md) | 2026-11-28 | `current` | The measured cause of #2421 — the Brevo `<form id="sib-form">` is nested inside the skin's `<form id="Form">`, so the HTML5 parser drops it and the third-party script throws on every page of the site (48 pages measured on prod and on the preprod), with the remedy (the iframe variant already in the EAV registry), its exact gesture for web2, and the control to replay. Read-only measurement — nothing was written |

## Contradictions between documents

One line each: what disagrees, and which one holds.

- **Analytics tags on two pages.** [`docs/quality/1066-cutover-runbook-2026-09-22.md`](../quality/1066-cutover-runbook-2026-09-22.md) said « gap résiduel = 2 pages »; `1066-2a-ga4-remesure-2026-10-08.md` measured both pages tagged → **the re-measure holds**, and that runbook already carries the correction (its l.38).
- **Languages served.** `1781-mesure-site-en-anglais.md` §8 ends « Aucune de ces quatre actions n'est engagée »; §0 of the [cutover runbook](../quality/1066-cutover-runbook-2026-11-04.md) records the preprod serving 8 languages → **the cutover runbook holds**.
- **Language of the mind-map pages.** `1781-mesure-site-en-anglais.md` §6.1 measured the deployed mind-map pages declaring `lang="en"` in every language; on master the pages now declare their own language (measured on four of them: `lang="fr"` ×3, `lang="ru"` ×1) → **the repository holds**; what is served was not re-measured.

---

## Files added from 2026-12-07 on — inserted by slot

From 2026-12-07 on, a file whose name carries a date is indexed **here**, not in the tables
above: the contract `tools/test_458-p24-97-insert.py` goes red otherwise. The row is placed at
the rank of its **slot** — the first two hexadecimal digits of the SHA-256 of its file name —
so that two branches adding two files write to two different lines and merge in either order:

```
python -I tools/458-p24-97-insert.py index-row <this README> --file <name> --date <YYYY-MM-DD> --status <current|historical|superseded> --what "<one sentence>"
```

The first column carries the slot, so the order of the table can be checked by eye. The table
also carries 64 **range rows** — `00-03`, `04-07` … up to `fc-ff` — one per bucket of four
slots, the same buckets as the CI registry: the rows of a bucket stand above their range row.
A range row renders as an almost blank line: its second cell is an HTML comment (on a line of
its own, a comment would cut the table). Two branches adding two rows of two different buckets
write to two different lines, an empty table included. **The limit**: two rows of the SAME
bucket still write to the same line while no row of that bucket stands between them (measured:
1.5 % of the pairs while the table is empty — 100 % without the range rows —, 1.2 % to 1.6 %
with rows in it). A conflict is then resolved by keeping both rows and re-running `check`,
which names the one to move. The rows
of the tables above stay where they are.

<!-- grain-fiches:begin -->
| Slot | File | Date | Status | What it is |
|---|---|---|---|---|
| `00-03` | <!-- slots 00-03 --> | | | |
| `04-07` | <!-- slots 04-07 --> | | | |
| `08-0b` | <!-- slots 08-0b --> | | | |
| `0e` | [`133-w2-03-ontologies-racine-2026-12-28.md`](133-w2-03-ontologies-racine-2026-12-28.md) | 2026-12-28 | `current` | W2-03 (#133) : les deux ontologies a la racine du site servent encore la version 1.0.0 (mesure disque + HTTP) ; essai a blanc de la liste tools/2438-w289-lot-42.txt (cible = octets figes de la release v2.0.0) : verifier et check verts, LOT POSABLE 2/2 (+9215 o), 0 ecart ; sha256 de la liste a nommer par le feu vert ; arbitrage signale (master a bouge apres le tag) ; aucune pose |
| `0c-0f` | <!-- slots 0c-0f --> | | | |
| `10-13` | <!-- slots 10-13 --> | | | |
| `14-17` | <!-- slots 14-17 --> | | | |
| `18-1b` | <!-- slots 18-1b --> | | | |
| `1c-1f` | <!-- slots 1c-1f --> | | | |
| `20-23` | <!-- slots 20-23 --> | | | |
| `24-27` | <!-- slots 24-27 --> | | | |
| `28-2b` | <!-- slots 28-2b --> | | | |
| `2f` | [`2642-w280-garde-anti-robot-formulaire-contact-2026-12-19.md`](2642-w280-garde-anti-robot-formulaire-contact-2026-12-19.md) | 2026-12-19 → 12-23 | `current` | W2-80 : garde anti-robot du formulaire de contact — préparation (garde, bancs, outil de pose), aucune pose. W2-96 (23/12, #2642) : règle `champ-sans-langue` étendue au sujet et au nom (seuil du message inchangé), refus avant la vérification reCAPTCHA, score Google noté dans la ligne de protocole sans refus dessus, banc exécutant le contrôleur et le reCAPTCHA tels quels, corpus 15/15 outil refusé et 49/49 admis, aucune pose |
| `2c-2f` | <!-- slots 2c-2f --> | | | |
| `30-33` | <!-- slots 30-33 --> | | | |
| `34-37` | <!-- slots 34-37 --> | | | |
| `38-3b` | <!-- slots 38-3b --> | | | |
| `3c-3f` | <!-- slots 3c-3f --> | | | |
| `40-43` | <!-- slots 40-43 --> | | | |
| `44-47` | <!-- slots 44-47 --> | | | |
| `48-4b` | <!-- slots 48-4b --> | | | |
| `4c-4f` | <!-- slots 4c-4f --> | | | |
| `50-53` | <!-- slots 50-53 --> | | | |
| `54-57` | <!-- slots 54-57 --> | | | |
| `58-5b` | <!-- slots 58-5b --> | | | |
| `5c-5f` | <!-- slots 5c-5f --> | | | |
| `61` | [`2642-p24-197-rejet-non-gere-corps-vide-2026-12-29.md`](2642-p24-197-rejet-non-gere-corps-vide-2026-12-29.md) | 2026-12-29 | `current` | Le formulaire de contact ne lit plus le corps de la reponse : le chemin de succes lit le statut, et le rejet non gere d'apres chaque envoi accepte (204 sans corps) disparait. Ce qui est servi, mesure sur 24 pages ; la copie d'EventsAndCourses6, non servie, est un grain a part |
| `60-63` | <!-- slots 60-63 --> | | | |
| `64-67` | <!-- slots 64-67 --> | | | |
| `68-6b` | <!-- slots 68-6b --> | | | |
| `6f` | [`2642-w284-formulaire-utilisable-apres-erreur-2026-12-21.md`](2642-w284-formulaire-utilisable-apres-erreur-2026-12-21.md) | 2026-12-21 → 12-22 | `current` | W2-84 : formulaire de contact (MobiusForms5) utilisable après toute erreur — alerte gardée, champs rendus (`enableInputs`), lecture de fichier rejetée, catch externe ; banc Node 13/13 et 8 mutants tués, témoin 3/13, bundle reconstruit, aucune pose. Addendum du 22/12 (**W2-88**, #2642, dépôt seul) : le contrat de source compare désormais la place des **trois** gestionnaires à la lecture (P3 de po-2024 sur #2657 : `onerror`/`onabort` déplacés après `readAsDataURL` passaient) ; sept mutants de source, banc 13/13 et 15/15 mutants tués ; témoin : le banc de `master` reste vert sur la source déplacée, celui de W2-88 rougit |
| `6c-6f` | <!-- slots 6c-6f --> | | | |
| `70-73` | <!-- slots 70-73 --> | | | |
| `76` | [`2472-w2-104-debordement-fiche-produit-2026-12-26.md`](2472-w2-104-debordement-fiche-produit-2026-12-26.md) | 2026-12-26 | `current` | W2-104 — 3 px de defilement horizontal sous 576 px sur la fiche produit : gouttiere de la ligne alignee sur le conteneur (--bs-gutter-x 1.5rem), mesure avant/apres, banc 3 gardes |
| `74-77` | <!-- slots 74-77 --> | | | |
| `7b` | [`2642-w289-temoin-entites-html-2026-12-25.md`](2642-w289-temoin-entites-html-2026-12-25.md) | 2026-12-25 | `current` | W2-89 : le temoin de pose lit le corps DECODE — une page servie encode ses accents en entites (« boite » -> « bo&#238;te »), le corps brut ne portait pas le litteral attendu ; quatre gardes de l'outil de pose corrigees, banc 4 tests et 1 mutation de comportement (non survivante) ; le blob de l'outil change, donc l'autorisation de W2-83 doit etre re-ecrite ou la pose jouee avant la fusion |
| `78-7b` | <!-- slots 78-7b --> | | | |
| `7c` | [`2642-w283-mailchimp-journal-2026-12-24.md`](2642-w283-mailchimp-journal-2026-12-24.md) | 2026-12-24 | `current` | W2-83 : MailChimp.cs (MobiusForms5, live + staging) demande ISystemLogService et ne journalise plus l'adresse du visiteur (corps de la requête), ni l'enregistrement de l'abonné (contenu de la réponse), ni le nom du visiteur — dépôt seul, banc 28 cas (26 joués + 2 de compilation) dont 25 mutants tués, l'arbre antérieur rouge (48 défauts) ; aucune pose, témoin de pose INCHANGE tranché par W2-97 (#2715), pose suspendue à un feu vert nommé. Complément du 25/12 (W2-99) : le banc ferme les quatre mutants du P3 de po-2024 (alias hors var, enregistreur passé en argument) |
| `7c-7f` | <!-- slots 7c-7f --> | | | |
| `80-83` | <!-- slots 80-83 --> | | | |
| `84-87` | <!-- slots 84-87 --> | | | |
| `89` | [`2642-w299-sendmail-eventsandcourses-2026-12-25.md`](2642-w299-sendmail-eventsandcourses-2026-12-25.md) | 2026-12-25 | `current` | W2-99 : SendMail.cs de l'application EventsAndCourses6 demande ISystemLogService au lieu de l'interface morte ILogService, avec un banc de cinq règles posé sur toute la famille 2sxc (51 sources) ; aucune pose — aucune page servie ne rend cette application (mesuré, lecture seule) |
| `88-8b` | <!-- slots 88-8b --> | | | |
| `8c-8f` | <!-- slots 8c-8f --> | | | |
| `90-93` | <!-- slots 90-93 --> | | | |
| `94-97` | <!-- slots 94-97 --> | | | |
| `9a` | [`2472-w2-103-banc-fiche-telephone-2026-12-28.md`](2472-w2-103-banc-fiche-telephone-2026-12-28.md) | 2026-12-28 | `current` | W2-103 (#2472) : le banc de la fiche sur telephone lit SANS commentaires (CSS /* */, HTML <!-- --> et Razor @* *@) et mesure l'emboitement par la STRUCTURE des div — le bloc flags dans le bloc image (profondeur), le bouton « Retour » dans la chaine d'ancetres .nbs .productdetail .purchasing > .row > .col-3 (enfants directs, au lieu d'une distance de caracteres ; l'ancienne G5 laissait passer deux gabarits mal places, mesures) ; contre-epreuves : le defaut reintroduit fait echouer le controle correspondant ; banc 5 tests ; aucune pose |
| `9b` | [`2642-w2105-fetchraw-formulaire-contact-2026-12-26.md`](2642-w2105-fetchraw-formulaire-contact-2026-12-26.md) | 2026-12-26 | `current` | W2-105 (#2642) : le formulaire de contact lit la reponse par fetchRaw — webApi.fetch, deprecie dans le 2sxc 22.01 servi, lit le corps en JSON et rejette sur le 204 sans corps ; meme correction dans la copie EventsAndCourses6, bundles reconstruits (scripts +3 o, rien d'autre), banc dont le faux 2sxc suit la bibliotheque servie (temoin rouge sur l'envoi accepte, vert 10/10 et 13/13), liste de pose lot-5, aucune pose |
| `98-9b` | <!-- slots 98-9b --> | | | |
| `9e` | [`2642-p24-203-banc-resserre-terser-readme-2027-01-01.md`](2642-p24-203-banc-resserre-terser-readme-2027-01-01.md) | 2027-01-01 | `current` | P24-203 (#2642) : le banc W2-81 ne tolère plus le rejet non géré que #2791 a supprimé (estRejetDeLectureDuCorpsVide retiré, le bilan nomme la raison) ; un bundle qui relit le corps vide — celui d'avant comme une copie mutée — rougit là où le banc de master passait ; le README du module nomme terser 5.9.0 (lockfile de b35007ef), pas 5.51.4 |
| `9c-9f` | <!-- slots 9c-9f --> | | | |
| `a1` | [`2642-p24-182-faux-fidele-garde-evenements-2026-12-29.md`](2642-p24-182-faux-fidele-garde-evenements-2026-12-29.md) | 2026-12-29 | `current` | P24-182 (#2642) : le faux 2sxc du banc W2-81 construit une reponse fidele (json() rend une promesse rejetee sur un corps vide, 204), trois assertions de fin du chemin de succes, deux mutants du faux ; garde EventsAndCourses6 (source et bundle portent fetchRaw, 4 mutants) et job CI ; aucune source applicative touchee, aucun bundle reconstruit |
| `a0-a3` | <!-- slots a0-a3 --> | | | |
| `a4-a7` | <!-- slots a4-a7 --> | | | |
| `a8-ab` | <!-- slots a8-ab --> | | | |
| `ac-af` | <!-- slots ac-af --> | | | |
| `b0-b3` | <!-- slots b0-b3 --> | | | |
| `b4-b7` | <!-- slots b4-b7 --> | | | |
| `b8-bb` | <!-- slots b8-bb --> | | | |
| `bc-bf` | <!-- slots bc-bf --> | | | |
| `c1` | [`2652-w2-118-visites-site-2026-12-30.md`](2652-w2-118-visites-site-2026-12-30.md) | 2026-12-30 | `current` | W2-118 : le compte des visites du site servi lu dans les journaux W3C d'IIS (P0-P5), par mois, langue, page et origine, plus deux constats sur la zone d'administration et sur la page d'erreur |
| `c0-c3` | <!-- slots c0-c3 --> | | | |
| `c4-c7` | <!-- slots c4-c7 --> | | | |
| `c8-cb` | <!-- slots c8-cb --> | | | |
| `cc-cf` | <!-- slots cc-cf --> | | | |
| `d2` | [`2438-w2106-rattrapage-carte-fr-2026-12-26.md`](2438-w2106-rattrapage-carte-fr-2026-12-26.md) | 2026-12-26 | `current` | Liste de pose du rattrapage fr apres #2748 (2 fichiers), ecart links.svg, ontologie_fr.html a jour (W2-106) |
| `d0-d3` | <!-- slots d0-d3 --> | | | |
| `d4-d7` | <!-- slots d4-d7 --> | | | |
| `d8-db` | <!-- slots d8-db --> | | | |
| `dc` | [`2472-w2-100-mobile-articles-2026-12-25.md`](2472-w2-100-mobile-articles-2026-12-25.md) | 2026-12-25 | `current` | W2-100 (#2472): the two defects measured on the served site on 25/12 - the product page overflowed by 27 px on a 390 px screen and its out-of-stock ribbon covered the title (the flags were absolutely positioned with no positioned ancestor), and the article pages raised 'Fancybox is not defined' on 7 pages out of 10 in French (turnOn waited for window.appNews5 but the CDN library arrives later). The measurements, the cause read in the CSSOM, the fix of the two files and the guard that locks it |
| `dc-df` | <!-- slots dc-df --> | | | |
| `e0-e3` | <!-- slots e0-e3 --> | | | |
| `e4` | [`2642-w281-bouton-envoi-formulaire-contact-2026-12-20.md`](2642-w281-bouton-envoi-formulaire-contact-2026-12-20.md) | 2026-12-20 | `current` | W2-81 : bouton d'envoi du formulaire de contact (MobiusForms5) désactivé pendant l'envoi et rendu sur toute issue non enregistrée — préparation dans le dépôt, banc Node 10/10 et 9 mutants tués, aucune pose |
| `e4-e7` | <!-- slots e4-e7 --> | | | |
| `e8-eb` | <!-- slots e8-eb --> | | | |
| `ec-ef` | <!-- slots ec-ef --> | | | |
| `f1` | [`2472-p24-179-jobs-ci-w2-2026-12-28.md`](2472-p24-179-jobs-ci-w2-2026-12-28.md) | 2026-12-28 | `current` | P24-179 (#2472) : les quatre bancs de la boutique (W2-100, W2-104, W2-108, W2-109) sont enfin joues en CI - quatre jobs poses par l'outil 458-p24-97-insert.py (seaux 27, ce, 5f, a0), 63 jobs sur la branche absorbee (59 sur master), verdict lu par motif et jamais par la derniere ligne, planchers de cas joues 5/3/4/3, sautes plafonnees a 0 ; dependance #2769 (P24-178) absorbee le 29/12 : les quatre exemptions perimees retirees, garde d'inventaire verte (35 controles joues, 0 rouge) ; contre-revue web2 du 29/12 : les quatre blocs lisaient les sautes sans le garde double-pipe, un banc vert mourait sous pipefail - correctif joue et mesure (1 sans, 0 avec) |
| `f0-f3` | <!-- slots f0-f3 --> | | | |
| `f4-f7` | <!-- slots f4-f7 --> | | | |
| `f8-fb` | <!-- slots f8-fb --> | | | |
| `fc-ff` | <!-- slots fc-ff --> | | | |
<!-- grain-fiches:end -->
