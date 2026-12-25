# Argumentum Card Catalog — Publishable Formats

> **Source of truth.** [`WebBasedGeneratorConfig.cs`](../../Generation/Converters/Argumentum.AssetConverter/WebBasedGenerator/WebBasedGeneratorConfig.cs) — `CardSetDocuments` section.
> **Inventory date.** 2026‑05‑30 (branch `master`); colour column corrected 2026‑12‑25 against release v2.0.0 (note ¹).

Argumentum is a **dual‑deck** game: a large‑card deck (fallacies/virtues) and a small‑card deck (scenarios). The repository's generation produces **eight PDF deliverables** enabled by default, from the same CSV sources (`Cards/Fallacies/`, `Cards/Scenarii/`, `Cards/Rules/`).

On the language side, the configuration (`WebBasedGeneratorConfig.cs`, `Translations` lists) declares:

- **Cards** (Tarot, Poker, Print&Play, Web/Poster/Thumbnails) → **8 languages**: `fr` (canonical) + `en`, `ru`, `pt`, `es`, `ar`, `fa`, `zh`.
- **Mind maps** → **8 languages** (recounted 2026‑09‑12; the 30/05 inventory counted 4): `fr`, `en`, `ru`, `pt`, `es`, `ar`, `fa`, `zh`.

CSV data is populated for all 8 languages, but the rendering of **non‑Latin scripts** — `ar`/`fa` (right‑to‑left) and `zh` (CJK) — **has not yet been visually validated** and may require font/CSS fixes. The language set actually produced for a given release is decided at regeneration time.

## Summary table

| Deliverable | Cards included | Dimensions (mm) | CMYK? | Page | Target audience |
|---|---|---|---|---|---|
| **Professional Tarot** (`Argumentum_TarotCards_fr.pdf`) | Rules + Memo×7 + Fallacies | 60×113 | ✅ | Tarot trim | Pro print / publisher |
| **Virtues Tarot** (`Argumentum_TarotCards_Virtues_fr.pdf`) | Virtues | 60×113 | ✅ | Tarot trim | Pro print / publisher |
| **Scenarios Poker** (`Argumentum_PokerCards_fr.pdf`) | Scenarii | 63.5×88.9 (2.5″×3.5″ standard) | ✅ | Poker trim | Pro print / publisher |
| **Print&Play Tarot A4** (`Argumentum_TarotCards_Print&Play_A4_fr.pdf`) | Rules + Fallacies + Virtues + Memo×5 | 60×113 | ✅ (release)¹ | A4 | Player, home printer |
| **Print&Play Poker A4** (`Argumentum_PokerCards_Print&Play_A4_fr.pdf`) | Scenarii | 63.5×88.9 | ✅ (release)¹ | A4 | Player, home printer |
| **Web A4 — Fallacies** (`Argumentum_Fallacies_Web_A4_fr.pdf`) | FallaciesWeb (no back) | 66×66 | ✅ (release)¹ | A4 | Discovery / pedagogy |
| **A0 Poster — Fallacies** (`Argumentum_Fallacies_Web_A0_fr.pdf`) | FallaciesWeb (no back) | 69×69 — 12 columns — header logo+QR | ✅ | A0 (841×1189) | Wall display / education |
| **A4 Thumbnails** (`Argumentum_Fallacies_Web_Thumbnails_A4_fr.pdf`) | FallaciesWebThumbnails | 50×50 (front) / 72×72 (back) | ✅ (release)¹ | A4 | Visual index / reference |

> Two additional deliverables (`TarotCards_2`, `TarotCards_3`) exist in code but are **disabled** (`Enabled = false`). They correspond to future taxonomy extensions (`Fallacies2`, `Fallacies3`).

> ¹ **CMYK in the release, RGB in the build tree.** The inventory of 2026‑05‑30 read these four cells « RGB »: true of what `dotnet run` writes, and still of a regeneration launched without the `--pdf-cmyk` pass ([`build-modes-and-cmyk.md`](../agents/build-modes-and-cmyk.md); not re-measured here). The published release **v2.0.0** ships them converted. Measured on 2026‑12‑25 on the `fr` asset of each of the four — Print&Play Tarot A4, Print&Play Poker A4, Web A4, A4 Thumbnails, in table order — (sha256 equal to the bundle manifest; tokens counted on the raw bytes of the file with Python `bytes.count`, which reads nothing inside a compressed stream): `/DeviceCMYK` 325 · 175 · 176 · 176; `/DeviceRGB` and `/DeviceGray` 0 in all four, where the same count reads 8 and 10 on two RGB files of `Cards/Packaging/`; one `GTS_PDFX` output intent each; producer `GPL Ghostscript 10.07.1`. Not measured: the 28 other files of these four types (derived: 8 languages × 4 types − 4; the bundle manifest declares the 80 files as one CMYK bundle) and the build tree.

## Per‑deliverable details

### 1. Professional Tarot — `Argumentum_TarotCards_fr.pdf`

- **Cards**: Rules (15) + Memo (×7 copies) + Fallacies (full taxonomy).
- **Dimensions**: 60×113 mm (standard Tarot trim, no bleed).
- **Color profile**: CMYK (printer proof).
- **FR volume**: 175 Fallacies + 15 Rules + 1 Memo (printed ×7) = **191 unique cards** (recounted in #438 / #1288, 2026-09-05 — see CLAUDE.md "État actuel par CardSet"; backs are localized per language). **Manufacturing volume decided (2026-09-14, #1187 c.5665864605): 197 cards** — the memo counts its 7 printed copies; box **364** without Virtues / **495** with. The 05/09 volumes 358/489 are superseded (P&P unchanged). *(Erratum 2026-09-15: EN twin of the FR catalog line corrected by #1385.)*
- **Use**: hand off to a professional printer for Tarot deck production.

### 2. Virtues Tarot — `Argumentum_TarotCards_Virtues_fr.pdf`

- **Cards**: Virtues (223 records).
- **Dimensions**: 60×113 mm — CMYK.
- **Use**: companion deck dedicated to argumentative virtues.

### 3. Scenarios Poker — `Argumentum_PokerCards_fr.pdf`

- **Cards**: Scenarii (167 records).
- **Dimensions**: 63.5×88.9 mm (standard poker, 2.5″×3.5″) — CMYK.
- **Use**: small scenario deck, traditional poker format.

### 4. Print&Play Tarot A4 — `Argumentum_TarotCards_Print&Play_A4_fr.pdf`

- **Cards**: Rules (P&P) + Fallacies (P&P) + Virtues + Memo (×5 P&P).
- **Card dimensions**: 60×113 mm. **Colour**: RGB in the build tree, CMYK in the release (note ¹).
- **Page**: A4.
- **Use**: print at home (laser/inkjet), cut, play.

### 5. Print&Play Poker A4 — `Argumentum_PokerCards_Print&Play_A4_fr.pdf`

- **Cards**: Scenarii (P&P).
- **Card dimensions**: 63.5×88.9 mm. **Colour**: RGB in the build tree, CMYK in the release (note ¹).
- **Page**: A4.

### 6. Web A4 — Fallacies — `Argumentum_Fallacies_Web_A4_fr.pdf`

- **Cards**: FallaciesWeb (web variant, no back).
- **Dimensions**: 66×66 mm, no back (`NoBack = true`). **Colour**: RGB in the build tree, CMYK in the release (note ¹).
- **Use**: pedagogical printable on A4, square format, for handing out in class or training.

### 7. A0 Poster — Fallacies — `Argumentum_Fallacies_Web_A0_fr.pdf`

- **Cards**: FallaciesWeb (poster‑assembled).
- **Dimensions**: 69×69 mm — **12 columns** — CMYK — no back — header `Logo_Argumentum & QRCode.png` — 2 mm padding.
- **Page**: A0 (841×1189 mm — single page).
- **Use**: display poster (classroom, event, exhibition). The header QR code links to the website.

### 8. A4 Thumbnails — `Argumentum_Fallacies_Web_Thumbnails_A4_fr.pdf`

- **Cards**: FallaciesWebThumbnails (mini thumbnails).
- **Dimensions**: 50×50 mm (front), 72×72 mm (back), back not published. **Colour**: RGB in the build tree, CMYK in the release (note ¹).
- **Use**: compact visual index, reference sheet for a binder.

## Game rules ("booklet")

Argumentum's **rulebook** is not a separate document: the rules are printed as **Rules cards** (15 cards since the #438 rework), embedded directly in the decks.

- **Source**: `Cards/Rules/Argumentum Rules - Cards.csv` (+ `… Print and Play.csv`).
- **Where**: included in the **Professional Tarot** (`Argumentum_TarotCards_fr.pdf`, at the front of the deck — see issue #119) and in the **Print&Play Tarot A4**.
- **Volume**: 15 Rules cards (24→15 rework, #438).
- **Multilingual**: source field `Text` → `Text_en` / `Text_ru` / `Text_pt` / … (same 8 languages as the cards).

> There is no standalone PDF/LaTeX booklet ("The Liars' School"). If a separate bound booklet is produced one day, this section will be extended then.

## Recommendation by audience and channel

| Audience | Channel | Recommended format | Reason |
|---|---|---|---|
| Curious player | Web / download | **Print&Play Tarot A4** + **Print&Play Poker A4** | Home‑printable, standard A4; CMYK in the release (note ¹) |
| Teacher / trainer | Classroom | **Web A4 Fallacies** + **A4 Thumbnails** | Pedagogical, hand‑outable, no back |
| Educational institution | Wall / room | **A0 Poster Fallacies** | Persistent reference, QR to resources |
| Publisher / commercial partner | Industry | **Tarot** + **Virtues Tarot** + **Scenarios Poker** | CMYK, pro print dimensions |
| Translation contributor | Reference | **A4 Thumbnails** | Overview for proofreading |
| Library / non‑profit | Loan | **Print&Play Tarot A4** + **Poker A4** assembled and laminated | Reproducible at marginal cost |

## Additional versioned artifacts

Beyond the generated PDFs, the repository versions several directly publishable artifacts:

### Mind maps (8 languages; 5 SVGs/language, 8 in `fr` with the `cards` triplet)

> Recounted 2026‑09‑12 — the 30/05 inventory read "4 languages × 5 files": mind maps have been committed in 8 languages since #565/#686, and the FR‑only `cards` triplet arrived with #1269/#1285.

- `Cards/Fallacies/Mindmaps/{fr,en,ru,pt,es,ar,fa,zh}/Fallacies_<lang>{,.content,.links}.svg` (3 views)
- `Cards/Fallacies/Mindmaps/<lang>/Argumentum_Virtues_MindMap_<lang>.{content,links}.svg` (2 views — Virtues has no base `.svg`)
- FR‑only triplet: `Cards/Fallacies/Mindmaps/fr/Argumentum_Fallacies_MindMap_cards_fr{,.content,.links}.svg`
- FreeMind source: `Cards/Fallacies/Mindmaps/fallacy_map.mm`
- Interactive HTML wrappers: `Fallacies_<lang>.html` + `_ext`, `Argumentation_Virtues_<lang>.html` + `_ext` (4/language, 6 in `fr` with `Fallacies_cards_fr`)

### OWL ontology

- Target: OWL ontology with SKOS annotations (cf. [CLAUDE.md §Mind Maps & SVGs](../../CLAUDE.md)).

### Box packaging

- `Cards/Packaging/FCPM_065 - CLOCHE - 121x126x26mm.svg` — physical box template (lid).
- `Cards/Packaging/FCPM_065 - FOND - 117x122x28mm.svg` — physical box template (base).

## How to regenerate

See [README.md §Generating Cards images and documents](../../README.md) for the full commands. Summary:

```bash
dotnet run --project "Generation/Converters/Argumentum.AssetConverter/Argumentum.AssetConverter.csproj"
```

Generated PDFs appear in `Generation/Converters/Argumentum.AssetConverter/bin/Debug/net9.0/Target/{lang}/Documents/`.

> **Note.** The pipeline skips existing files — to regenerate a specific deliverable, delete the target PDF.

## How to add or modify a format

1. **Edit** `WebBasedGeneratorConfig.cs` (never the generated JSON).
2. **Add** a `CardSetDocumentConfig` entry to the `CardSetDocuments` list.
3. **Test** generation on a subset.
4. **Update** this catalog (`cards-catalog.fr.md` + `cards-catalog.en.md` simultaneously).
5. **PR** with a screenshot of a representative page.
