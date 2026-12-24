# Runbook — Régénération Release (8 langues) + passe CMYK

Recette opérationnelle consolidée à partir des runs validés : 20/08 (`d03fa9f3`), 02-03/09 (`ae84c91c`), 06/09 run E (`2a2e7b32`, deck 175). Chaque piège ci-dessous a coûté au moins un incident réel — l'index en fin de document fait foi.

## Périmètre et invariant

- Produit : 80 PDFs (8 langues × 10 documents) dans `Generation/Converters/Argumentum.AssetConverter/bin/Release/net9.0-windows/Target/{lang}/Documents/density-0/`, puis convertis CMYK **en place**.
- Sortie = `Target/` **dans l'arbre de build**, jamais `Cards/` au racine du dépôt.
- **Un seul converter à la fois** (lock global QuestPDF + contention CPU/IO).
- Le verdict visuel appartient à ai-01 (le worker signale comptes/hashes, jamais PASS).

## Phase 0 — Worktree, jonction, build

1. Worktree dédié par campagne (ex. `.regen-XXXX-worktree`), HEAD sur le commit de base du bundle.
2. **Jonction courte** vers le worktree (ex. `D:\A1292`) : `New-Item -ItemType Junction`.
3. Toutes les commandes pipeline depuis **PowerShell ou cmd, depuis la jonction** (piège 1).
4. Build préalable : `dotnet build -c Release` (évite le deadlock `dotnet run` inter-worktrees, piège 2 ; si hang : `dotnet build-server shutdown` puis `build` puis `run --no-build`).

## Phase A — Dépendances distantes

- `git fetch` + résolution templates : le WAN GitHub peut flaker (hang phase A du run E) — retry, ne pas relancer le run complet pour un fetch.
- `UseLocalCardpen = true` obligatoire (IIS local) — GitHub Pages ne sert pas `/Cards/` → 404 → 0 images silencieux (#629).

## Phase B — Harvest (Playwright/CardPen)

- Timeout 120 s par lot (90-120 s réels nécessaires).
- Les timeouts réseau (#613) se résorbent par **boucles de reprise** : run E = boucle ×5 pour 112/112 harvests. Un harvest partiel n'est pas un échec définitif.
- Harvest vide (`Images: {}`) = erreur JS CardPen ou `CsvType` manquant — voir la console Playwright.

## Phase C — Clobber (la phase qui tue les runs)

Avant toute régén sur un `Target/` déjà peuplé :

1. **Clobber des `.harvest.json`** concernés (re-harvest forcé).
2. **Clobber des PNG** correspondants dans `Target/{lang}/Images/density-0/<CardSet>/` — le clobber harvest SEUL ne suffit pas : `ImageHelper.cs:119` court-circuite par `File.Exists` et saute les PNG existants (piège 3, run E : 2 662 PNG Scenarii réécrits après interception).
3. Ne JAMAIS `dotnet clean` en croyant vider : `Target/` vit **dans** `bin/` — un clean détruit 25 Go de bundles.

## Phase D — Génération PDF

- Lancer depuis la jonction, PowerShell, `-c Release`.
- Durcissement #1179 : un couple document×langue à zéro images **fait échouer le run** (avant : skip silencieux #1177). Vérifier le log, pas seulement l'exit code.
- Rotation de log #1179 : le run courant écrit un `file_logger.log` frais, le précédent est archivé `file_logger-<ts>.log`. **Toujours vérifier que la bannière du log appartient au run courant.**

## Phase E — Contrôles contractuels (chiffres deck 175)

| Contrat | Valeur attendue |
|---|---|
| TarotCards_{lang} | **379 pages × 8/8 langues** |
| Structure TarotCards fr | p.1-15 Rules (15 faces, sans dos) · p.16-29 Memo ×7 (`NbCopies=7`, `WebBasedGeneratorConfig.cs`) · p.30-379 Fallacies ×175 → 15+14+350 = 379 (mesuré 07/09, md5 page par page) |
| Total PDFs frais | 80 (`Documents/density-0/`, horodatage du run) |
| Fallacies faces | 175 (PK 96 sorti, #1292) |
| Deck tarot | 191 cartes uniques (175+15+1) ; **volume de fabrication décidé (14/09, #1187 c.5665864605) : 197** (memo ×7 exemplaires) ; boîte 364 sans Virtues / 495 avec |
| Géométrie tarot | 70×120 mm (#1267) → 413×708 px @150 dpi |
| Géométrie poker | 63,5×88,9 mm → 375×525 px @150 dpi |
| Parité recto-verso | **paires = dos, impaires = faces** (vérifié produit 07/09, md5 page par page) — sur la plage alternée p.16-379 uniquement ; p.1-15 = faces Rules sans dos |

## Phase F — Passe CMYK détachée

```powershell
$exe = "<jonction>\Generation\Converters\Argumentum.AssetConverter\bin\Release\net9.0-windows\Argumentum.AssetConverter.exe"
$p = Start-Process -FilePath $exe -ArgumentList "--pdf-cmyk" -WorkingDirectory "<jonction>" `
    -WindowStyle Hidden -RedirectStandardOutput <out.log> -RedirectStandardError <err.log> -PassThru
```

- **`--pdf-cmyk` en args[0]** (les entrées args[0] sont immunisées contre le crash `Console.ReadKey` headless, piège 4).
- **Détaché obligatoire** (`Start-Process` sur l'exe, pas `dotnet run`) : une passe attachée à une session meurt avec elle — exit 1073807364 (0x40010004, kill) / -1073741502 (0xC0000142, DLL init failed) = signature de cascade de mort de session parente (piège 5). Re-convertir des PDF déjà convertis est sûr (idempotent, en place).
- Ghostscript (`gswin64c`) doit être sur `PATH`. Une passe qui laisse un seul PDF en RGB sort en `1` et dit pourquoi ; un convertisseur antérieur à `CmykPassIncompleteException` sort en `0` même s'il n'a rien converti.

**Contrôle = le LOG** (le code de sortie ne suffit pas avec un ancien convertisseur) :

1. Bannière `PDF CMYK post-process: N PDF(s) to convert` (N=80) — confirme que le log est celui du run courant.
2. Compter `[Success]` → **80/80**.
3. `FAILED` = 0, `Skipping` = 0.
4. Poids : attendu **+~50 %** vs RGB (mesuré +51 %). ⚠️ conversion en place = pas de baseline RGB sur disque après coup ; capturer les tailles avant la passe si un diff exact est requis.
5. Durée typique : ~20 s/PDF (40 s+ gros decks) → 80 PDFs ≈ 30-50 min.

## Phase G — Rendus QA + signal

- Rasteriser **AVANT la passe CMYK** (les PDFs sont mutés en place — collision lecture/écriture sinon) :
  `gswin64c -dSAFER --permit-file-read=<pdf> -sDEVICE=png16m -r150 -dFirstPage=N -dLastPage=N -o out.png in.pdf` (page par page, pas de `%d` — piège 6).
- Échantillon minimal : TarotCards fr 1 face Fallacies (impaire, p.31+) + 1 dos partagé (paire, p.30+), PokerCards fr 1 face, Virtues 1 face. PNG ~150 dpi, pas de PDF (4 Go ne passent pas en pièces jointes).
- Signaler provenance complète : commit de base, horodatage PDFs, RGB/CMYK, dpi, géométries.

## Phase H — Vignettes `cards_fr` : ce qu'une passe mindmap seule ne met pas à jour

La variante `cards_fr` de la carte mentale des sophismes (FR seul par config, `FallacyMindMapCreatorConfig.cs:108` et `112-113` (les symboles font foi, mesuré sur `4e8304c7`) : `InsertCardsThumbnails = true`, `ThumbnailsCardSetName = Fallacies-Web-Thumbnails`) **embarque les vignettes des 175 cartes** — et ces vignettes sont des **sorties de harvest**, pas des sorties du mindmapper.

- **Provenance** : `Target/{lang}/Images/density-0/Fallacies-Web-Thumbnails/`, résolue par `ResolveThumbnailPathForItem` (`FallacyMindMapDocumentConfig.cs:1279`) via `MatchThumbnailsName` (motif `_{item.Path}..`), puis bornée par `MindMapThumbnailVariant.EnsureBoundedVariant` à **120 px d'arête max** (#1197 : FreeMind décode le PNG référencé à sa résolution réelle — du 590×590 en OOM JVM 32 bits à l'export).
- **Conséquence structurelle** : une passe mindmap seule (`Mode = Mindmapper | OwlGenerator`, ex. la re-dérivation #1767) **consomme** ces PNG, elle ne les régénère pas. La fraîcheur des vignettes embarquées est exactement celle du dernier harvest `Fallacies-Web-Thumbnails` présent sur le disque au moment de la passe.
- **Mesuré (re-dérivation 4, merge `6a071b98`)** : sur les 175 vignettes embarquées dans `Fallacies_cards_fr.html`, **62 différaient** de la génération précédente (comparaison positionnelle des PNG embarqués rd3 → rd4). Ai-01 en a compté **87/175** par une autre méthode et relevé qu'au moins deux vignettes (PK 834, 848) portaient encore des exemples d'avant #1032 (août) : les deux chiffres disent la même chose — **les vignettes traînent le corpus du dernier harvest, pas celui du dernier CSV**.
- **Erratum** (corrige une affirmation de la PR #1767) : la même passe a corrigé **20 littéraux** dans `argumentum.owl`, pas « un tiret cadratin » — le « seule divergence » venait d'une sonde de première différence, qui localise la première divergence mais ne compte pas les suivantes.

**Ordre après la régénération PDF post-verdict** (elle re-harvest les 8 langues) : re-dériver la variante `cards_fr` **après** le harvest frais, sinon ses 175 vignettes gardent l'état du run précédent. La passe mindmap exige par ailleurs une fenêtre bureau interactive (FreeMind `SendKeys`) — cf. runbook mindmap. Jamais l'ordre inverse.

## Index des pièges

| # | Piège | Symptôme | Réf |
|---|-------|----------|-----|
| 1 | Lancement depuis Git-Bash via jonction | Jonction résolue au spawn → chemin +30 chars → `MagickCoderErrorException: WriteBlob Failed` + garde silencieuse | #1177, #1121 |
| 2 | `dotnet run` cross-worktrees | Hang silencieux build-server | build-server shutdown + `--no-build` |
| 3 | Clobber harvest sans clobber PNG | PNG périmés réutilisés (`File.Exists`, `ImageHelper.cs:119`) | run E 06/09 |
| 4 | Entrée sans args[0] en headless | Crash `Console.ReadKey` | `--pdf-cmyk` / `--generate-owl` en args[0] |
| 5 | Passe CMYK attachée à la session | Mort en cascade (exit 0x40010004 / 0xC0000142) | run 2 06/09 |
| 6 | `-o out%d.png` Ghostscript | `%d` non interpolé | page par page `-dFirstPage/-dLastPage` |
| 7 | GS absent du PATH | Skip silencieux, bundle RGB livré comme CMYK | contrôle logSkipping=0 |
| 8 | `dotnet clean` pour « vider » | Détruit les bundles (Target/ dans bin/) | triage worktrees |
| 9 | GitHub Pages comme source CardPen | 404 → 0 images → 0 PDF | #629, `UseLocalCardpen=true` |
| 10 | JSON de config édité à la main | Source de vérité = C# (`SkipConfigFile=true` délibéré) | CLAUDE.md |
| 11 | Vignettes `cards_fr` crues fraîches après passe mindmap seule | La passe lit `Target/.../Fallacies-Web-Thumbnails/` tel quel — vignettes du **dernier harvest** embarquées | #1767, Phase H |

---
*Dernière validation : run E 06/09/2026 @ `2a2e7b32` (deck 175 + #1295) — 379 pages ×8, 80 PDFs, témoins vérifiés. Parité recto-verso corrigée le 07/09 après mesure page par page : la v1 du tableau inversait faces/dos.*
