# Pinned Arabic web fonts (P23-95)

These files are the **Arabic-script web fonts** the CardPen templates use for the
`ar` and `fa` languages:

| Family | Role | Files |
|---|---|---|
| Vazirmatn | primary face of `.argu-lang-ar` / `.argu-lang-fa` | 3 subsets (arabic, latin, latin-ext) |
| Noto Naskh Arabic | fallback face of the same stack | 5 subsets (arabic, latin, latin-ext, math, symbols) |

## Why they live in the repository

The card capture (dom-to-image-more) resolves the page fonts by **re-fetching the
stylesheet and every font file over the network** and embedding the bytes it got
back as data URIs. The typography of an Arabic card therefore depends on the
answer of a third party at harvest time.

On 10/12/2026 that dependency bit: in the P23-71 bundle, **123 of the 131** Virtues `ar`
faces differ from the published `v2.1.0-review` in the title band (ai-01's band
instrument, #134 c.7648331263), with a template and a capture library that had not
changed since the published render. Which font bytes the capture embedded that day
is not recorded — the harvest keeps raster images only — so the precise mechanism
is **not established**.

What is established (12/12): with the two families pinned, a Debug render
reproduces the published `ar` faces (131/131 identical in the title and
illustration bands; 130/131 at the bottom, the one difference being a CSV
correction, PK 208 / #2099); and the same template *without* the pinned block,
given foreign bytes in the 'Vazirmatn' slot, reproduces the defective geometry.

Pinning the faces **inside the template** (base64 data URIs, written by
`tools/pin-arabic-fonts.py`) removes the dependency: the capture no longer asks
anyone for the bytes that decide the Arabic typography.

## Files

| File | Content |
|---|---|
| `manifest.json` | provenance: the upstream Google CSS request, one entry per `@font-face` (family, weight, subset, unicode-range, file, sha256) and the licence digests |
| `upstream-google.css` | the exact CSS Google Fonts served for these two families (kept as the reference of the pinned rules) |
| `OFL-Vazirmatn.txt`, `OFL-Noto-Naskh-Arabic.txt` | SIL Open Font License 1.1 of each family |
| `vazirmatn/`, `noto-naskh-arabic/` | the woff2 files themselves |

Both families are licensed under the **SIL Open Font License 1.1**; the licence
texts sit next to the binaries.

## Regenerating / verifying

```bash
python tools/pin-arabic-fonts.py --check   # the template matches the binaries (exit 1 on drift)
python tools/pin-arabic-fonts.py --write   # rewrite the template from the binaries
```

`--check` is also enforced by the test suite
(`Argumentum.AssetConverter.Tests/PinnedArabicFontsTests.cs`): it re-reads the
data URIs of the template and compares them with the files of this directory.
