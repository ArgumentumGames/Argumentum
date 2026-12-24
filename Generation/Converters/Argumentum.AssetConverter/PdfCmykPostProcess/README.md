# PDF CMYK + OutputIntent post-process (`PdfCmykPostProcess`) — #632

Converts the **RGB-300-lossless (FlateDecode)** PDFs produced by the QuestPDF stage into
**DeviceCMYK + OutputIntent (CGATS TR 001 / SWOP)** print-ready PDFs via a Ghostscript
post-pass. Runs as a standalone stage **after** PDF generation, so it can be invoked on an
existing bundle **without re-harvesting**.

## Why this exists

The per-image `ConvertToCmyk` pixel conversion (`ImageHelper.cs`) **used to run** under
`-c Release` (default `ConvertToCmykRelease = true`, flipped to `false` by #1111): the image was
written as **PNG** (`DocumentConfig.ImageFormat = MagickFormat.Png`), and PNG does not carry a
CMYK profile — Magick silently re-encodes to RGB on the PNG write. QuestPDF has no CMYK support
either. So every pre-#1111 Release bundle shipped as RGB-300-lossless, with **0 DeviceCMYK**
images (verified by ai-01 via `pdfimages -list`, 2026-07-01).

The real CMYK path is therefore a **post-process on the final PDF**, not on the source images.
Ghostscript's `pdfwrite` device converts the colorspace and embeds the OutputIntent.

## Scope (honest)

The output targets **CMYK colorspace + an OutputIntent profile**, NOT formal **PDF/X-3**
certification (no trim/bleed boxes added). This matches the print-ready objective validated in
the ai-01 POC (issue #632): `pdfimages -list` shows `0 rgb / 176 cmyk`, `OutputIntent =
GTS_PDFX / CGATS TR 001 (SWOP)`, PPI preserved, Flate lossless, ~23 s/PDF.

## Usage

Set the flag and run (Release build, after PDFs exist):

```
dotnet run -c Release --project Generation/Converters/Argumentum.AssetConverter/Argumentum.AssetConverter.csproj
# with AssetConverterConfig.json: "Mode": "QuestPdfGeneration, PdfCmykPostProcess"
# or standalone on an existing bundle: "Mode": "PdfCmykPostProcess"
```

Defaults: **OFF in Debug**, ON in Release (`EnabledDebug=false`, `EnabledRelease=true`).

## Configuration

| Property | Default | Notes |
|----------|---------|-------|
| `IsEnabled` | `true` | Master toggle. |
| `EnabledDebug` | `false` | OFF in Debug (preview-only). |
| `EnabledRelease` | `true` | ON in Release (printer quality). |
| `GhostscriptPath` | `"gswin64c"` | Binary name (PATH) or absolute path. The pass fails if it is not usable. |
| `ProbeTimeoutSeconds` | `60` | Timeout of the `--version` probe that looks for the binary on PATH. |
| `IccProfilePath` | `null` | Custom ICC. When null, extracted at runtime from `ImageMagick.ColorProfiles.USWebCoatedSWOP` — the same profile as the per-image `ConvertToCmyk` conversion, so the OutputIntent is color-consistent with the source pipeline (zero new licensing). |
| `TimeoutSeconds` | `900` | Per-PDF Ghostscript timeout. |

## Ghostscript install (no admin)

The official NSIS installer requires UAC elevation. A user-scope install works via conda-forge:

```
conda create -n gs -c conda-forge ghostscript
# then set GhostscriptPath to ~/miniconda3/envs/gs/Scripts/gswin64c.exe (or envs/gs/bin/gs)
```

The pass succeeds only when **every** PDF under `Target/` was converted. Ghostscript absent, too slow
to answer or refusing, no `Target/` next to the executable (the converter always moves to its own
folder, wherever it is launched from), no PDF in it, or one failed conversion:
the run ends with exit code `1` and names the cause. The other PDFs are still converted, and the
originals of the failed ones are kept, so the pass can be run again on the same directory.

## Files

- `PdfCmykPostProcessConfig.cs` — config + `Apply` entry point (gated Release-only).
- `PdfCmykPostProcessor.cs` — discovers PDFs under `Target/`, extracts ICC, generates
  `PDFX_def.ps`, invokes Ghostscript, replaces the original atomically on success.
- Tests: `Argumentum.AssetConverter.Tests/PdfCmykPostProcess/PdfCmykPostProcessTests.cs` —
  gating, argument/PDFX_def contracts, ICC extraction, and the failures of an incomplete pass (a stand-in
  script plays Ghostscript, none needs to be installed).

## Legacy note

The per-image `ConvertToCmyk` (`DocumentCardSet.ConvertToCmykRelease`) was a **no-op for the PNG
output path** (CMYK is lost at the PNG write). Since #1111 its default is `false`: the GS bundle
was visually validated (PASS, 80/80 DeviceCMYK), so the sRGB→CMYK→RGB round-trip was retired from
the Release generation path ahead of the next full regen, whose pixel delta is covered by a fresh
visual verdict. This GS post-process is the authoritative CMYK path. The `ImageHelper.ConvertToCmyk`
extension itself remains for `BatchImageConverter`.
