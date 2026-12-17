# Dependencies — pinned versions and why

> **Read on demand — not loaded by default.** Read this before bumping a package or reviewing a Dependabot pull request.
> Entry point and invariants: [`AGENTS.md`](../../AGENTS.md) · silent failures and the map of section titles: [`CLAUDE.md`](../../CLAUDE.md) · about this folder: [`README.md`](README.md).
> The sections below were moved here **verbatim** from `CLAUDE.md` on 2026-11-13 — headings and wording unchanged, so a citation such as *CLAUDE.md § Stable Dependency Versions* names a heading that exists here.

### Stable Dependency Versions

| Package | Version | Notes |
|---------|---------|-------|
| QuestPDF | 2022.12.12 | **Licence-pinned** — MIT free license; also thread-safe issues above this |
| Magick.NET-Q16-AnyCPU | **15.1.2** (csproj) | Image processing (per-image CMYK conversion is a no-op for PNG output; CMYK for print is applied via Ghostscript post-process on the final PDFs, see #632). Bumped 14.14.0 → 14.15.0 via #871 (2026-07-25, the declared first-patched version for 5 advisories accumulated against 14.14.0), then → 14.17.1 via #1301, then → 14.17.2 via #1627, then → **15.0.0** via #1905 (2026-10-22 — major: the `AlphaOption` enum is renamed `AlphaAction`, 2 call sites in `ImageHelper`; web2 measured 24/24 real cards pixel-identical 14.17.2 vs 15.0.0 with an inverse control), then → 15.1.2 via the P24-126 safe group (17/12, minor, out of #2605; build 0 warning and 4 981 tests ×2 green). Licence unchanged (Apache-2.0, re-read on the 15.0.0 nuspec 2026-10-22). One csproj stays on **14.17.2**: `Generation/Tools/PdfPreviewExtractor/PdfPreviewExtractor.csproj` (`net9.0`, a dev tool outside `Argumentum Converters.sln` and outside every CI workflow, no project reference). It was not in #2605's proposal, so it is not bumped here; the two versions never meet in one build |
| SkiaSharp.NativeAssets.Win32 | **2.88.9** (csproj) | Required for QuestPDF — minor/patch bumps stay inside the 2.88.x line QuestPDF 2022.12.12 links against (2.88.9 via #970) |
| Microsoft.Playwright | 1.43.0 | Browser automation |
| CsvHelper | **33.1.0** (csproj) | CSV parsing (`pipeline.md` § *CsvHelper Mapping*). 34.x is an API rewrite: 34.1.0 documents no `CsvHelper.Configuration` type (`CsvConfiguration`, `ClassMap<T>`, `TypeConversion` gone), 28 compile errors measured on #2605 (run 49232911439) and reproduced locally with 34.1.0 alone on `a4371887` (17/12). Semver-major ignored in `dependabot.yml`; a bump needs the mapping proof — CSV tests green AND an unchanged witness render |
| System.Management | **10.0.14** (csproj) | 11.0.1 declares no support for `net9.0-windows`: 8 TFM-support warnings (plus its transitive System.CodeDom 11.0.1) in a build otherwise green (#2605, measured 17/12). Semver-major ignored in `dependabot.yml` until the projects move to net10 |

> **NuGet audit warnings surface on `restore`, not on incremental `build`.** An incremental `dotnet build` can report 0 warnings while `dotnet restore --force` reports dozens of `NU1901`/`NU1902` advisories. To check the zero-warning invariant (#587) honestly, force a restore. Advisory sets drift over time against a pinned version, so this can go red without any code change.
