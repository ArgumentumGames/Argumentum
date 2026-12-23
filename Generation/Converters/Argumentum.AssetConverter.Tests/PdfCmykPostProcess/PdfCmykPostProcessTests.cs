using System;
using System.IO;
using System.Threading.Tasks;
using Argumentum.AssetConverter;
using Argumentum.AssetConverter.PdfCmykPostProcess;
using FluentAssertions;
using ImageMagick;
using Xunit;

namespace Argumentum.AssetConverter.Tests.PdfCmykPostProcess
{
    /// <summary>
    /// Contract pin for the Ghostscript CMYK + OutputIntent post-process (#632).
    ///
    /// These tests do NOT require Ghostscript to be installed: they verify the gating
    /// (Release-only by default, master toggle), the exact Ghostscript argument contract
    /// (ai-01 POC-validated — see issue #632), the PDFX_def.ps generation, and the ICC
    /// profile extraction from Magick.NET. A pass that leaves one PDF in RGB must fail: a stand-in
    /// script plays Ghostscript for those cases.
    /// </summary>
    public class PdfCmykPostProcessTests
    {
        [Fact]
        public async Task Apply_IsEnabled_false_skips_without_requiring_ghostscript()
        {
            // A disabled stage must short-circuit before touching the filesystem or GS.
            var masterConfig = new AssetConverterConfig();
            var config = new PdfCmykPostProcessConfig { IsEnabled = false, GhostscriptPath = "definitely-not-real-gs" };

            Func<Task> act = () => PdfCmykPostProcessConfig.Apply(masterConfig, config);

            await act.Should().NotThrowAsync();
        }

        [Fact]
        public void GetEnabled_is_release_only_by_default()
        {
            // Force the build mode explicitly instead of relying on the compiled #if DEBUG flag
            // (AssetConverterConfig.isInDebugMode). The CI Test matrix runs BOTH Debug and Release
            // configurations (#909), so a test that depends on the assembly being Debug-built would
            // pass in one matrix leg and fail in the other. Forcing ForceDebugParams/ForceReleaseParams
            // makes the assertion deterministic under both — the contract under test is the DEFAULT
            // pair (EnabledDebug=false, EnabledRelease=true), not which way the test host compiled.
            var config = new PdfCmykPostProcessConfig();
            var debugConfig = new AssetConverterConfig { ForceDebugParams = true };
            var releaseConfig = new AssetConverterConfig { ForceReleaseParams = true };

            // Default pair: EnabledDebug=false, EnabledRelease=true → OFF in Debug, ON in Release.
            config.GetEnabled(debugConfig).Should().BeFalse("Debug is preview-only by default");
            config.GetEnabled(releaseConfig).Should().BeTrue("Release is printer-quality by default");
        }

        [Fact]
        public void GetEnabled_respects_master_toggle_and_explicit_overrides()
        {
            var releaseConfig = new AssetConverterConfig { ForceReleaseParams = true };

            var offEverywhere = new PdfCmykPostProcessConfig { EnabledRelease = false };
            offEverywhere.GetEnabled(releaseConfig).Should().BeFalse("EnabledRelease=false overrides build mode");

            var onInDebug = new PdfCmykPostProcessConfig { EnabledDebug = true };
            // Force Debug build mode explicitly (see GetEnabled_is_release_only_by_default above):
            // a bare `new AssetConverterConfig()` resolves to Release under a Release-built assembly,
            // so GetEnabled returns EnabledRelease (default true) and the assertion passes vacuously —
            // never exercising the EnabledDebug path the test name promises. ForceDebugParams makes
            // the assertion actually assert on the Debug/EnabledDebug contract under both matrix legs.
            var debugConfig = new AssetConverterConfig { ForceDebugParams = true };
            onInDebug.GetEnabled(debugConfig).Should().BeTrue("EnabledDebug=true enables it in Debug");
        }

        [Fact]
        public void ResolveGhostscript_returns_null_when_binary_absent()
        {
            // A bogus name not on PATH and not absolute-existing must resolve to null, not throw.
            var processor = new PdfCmykPostProcessor(
                new PdfCmykPostProcessConfig { GhostscriptPath = "definitely-not-a-real-gs-binary-xyz123" });

            var resolved = processor.ResolveGhostscript(out var reason);

            resolved.Should().BeNull();
            reason.Should().StartWith("not on PATH");
        }

        [Fact]
        public void ResolveGhostscript_says_too_slow_and_not_absent_when_the_probe_times_out()
        {
            using var bench = new Bench();
            var name = bench.Script("slow-gs-" + Guid.NewGuid().ToString("N") + ".cmd", "ping -n 30 127.0.0.1 >nul");
            var path = Environment.GetEnvironmentVariable("PATH");
            Environment.SetEnvironmentVariable("PATH", bench.Root + Path.PathSeparator + path);
            try
            {
                var processor = new PdfCmykPostProcessor(
                    new PdfCmykPostProcessConfig { GhostscriptPath = Path.GetFileName(name), ProbeTimeoutSeconds = 1 });

                processor.ResolveGhostscript(out var reason).Should().BeNull();
                reason.Should().Contain("TIMEOUT").And.NotContain("PATH");
            }
            finally
            {
                Environment.SetEnvironmentVariable("PATH", path);
            }
        }

        [Fact]
        public async Task Pass_succeeds_when_every_pdf_is_converted()
        {
            using var bench = new Bench();
            var pdfs = new[] { bench.Pdf("fr", "a.pdf"), bench.Pdf("en", "b.pdf") };

            await bench.Run(bench.FakeGhostscript());

            foreach (var pdf in pdfs) File.ReadAllText(pdf).Should().StartWith("converted");
        }

        [Fact]
        public async Task Pass_fails_when_one_pdf_is_left_in_rgb_and_still_converts_the_others()
        {
            using var bench = new Bench();
            var bad = bench.Pdf("fr", "bad.pdf");
            var good = bench.Pdf("fr", "good.pdf");

            Func<Task> act = () => bench.Run(bench.FakeGhostscript());

            (await act.Should().ThrowAsync<CmykPassIncompleteException>()).WithMessage("*1/2 converted, 1 failed*");
            File.ReadAllText(bad).Should().Be("rgb", "the original of a failed conversion is kept");
            File.ReadAllText(good).Should().StartWith("converted");
        }

        [Fact]
        public async Task Pass_fails_when_ghostscript_is_not_usable()
        {
            using var bench = new Bench();
            bench.Pdf("fr", "a.pdf");

            Func<Task> act = () => bench.Run("definitely-not-a-real-gs-binary-xyz123");

            (await act.Should().ThrowAsync<CmykPassIncompleteException>()).WithMessage("*not on PATH*No PDF was converted*");
        }

        [Theory]
        [InlineData(false, "*does not exist*")]
        [InlineData(true, "*no PDF found*")]
        public async Task Pass_fails_when_there_is_nothing_to_convert(bool targetExists, string message)
        {
            // With its PDFs left elsewhere, the pass used to log one line and exit 0.
            using var bench = new Bench();
            if (targetExists) Directory.CreateDirectory(bench.Target);

            Func<Task> act = () => bench.Run(bench.FakeGhostscript());

            (await act.Should().ThrowAsync<CmykPassIncompleteException>()).WithMessage(message);
        }

        /// <summary>A throwaway Target directory, and a script that plays Ghostscript: it writes the file named
        /// after <c>-o</c>, except for an input called <c>bad.pdf</c>, on which it exits with 3.</summary>
        private sealed class Bench : IDisposable
        {
            public string Root { get; } = Directory.CreateTempSubdirectory("cmyk-bench-").FullName;

            public string Target => Path.Combine(Root, "Target");

            public string Pdf(string language, string name)
            {
                var path = Path.Combine(Directory.CreateDirectory(Path.Combine(Target, language)).FullName, name);
                File.WriteAllText(path, "rgb");
                return path;
            }

            public string Script(string name, params string[] lines)
            {
                var path = Path.Combine(Root, name);
                File.WriteAllText(path, "@echo off\r\n" + string.Join("\r\n", lines) + "\r\n");
                return path;
            }

            public string FakeGhostscript() => Script("gs.cmd",
                "echo %* | findstr /c:\"bad.pdf\" >nul && exit /b 3",
                ":next",
                "if \"%~1\"==\"\" exit /b 4",
                "if \"%~1\"==\"-o\" goto found",
                "shift",
                "goto next",
                ":found",
                "echo converted> \"%~2\"",
                "exit /b 0");

            public Task Run(string ghostscript) => PdfCmykPostProcessConfig.Apply(
                new AssetConverterConfig { ForceReleaseParams = true, BaseTargetDirectoryName = Target },
                new PdfCmykPostProcessConfig { GhostscriptPath = ghostscript });

            public void Dispose()
            {
                try { Directory.Delete(Root, recursive: true); }
                catch (IOException) { /* the slow stand-in may still hold its script */ }
                catch (UnauthorizedAccessException) { }
            }
        }

        [Fact]
        public void BuildGhostscriptArguments_matches_poc_validated_command()
        {
            var args = PdfCmykPostProcessor.BuildGhostscriptArguments(
                iccPath: @"C:\icc\USWebCoatedSWOP.icc",
                outputPdf: @"C:\out\doc-cmyk.pdf",
                pdfxDefPath: @"C:\tmp\PDFX_def.ps",
                inputPdf: @"C:\docs\doc.pdf");

            // POC-validated invariants (issue #632): PDFX, CMYK strategy+model, Flate lossless,
            // no downsample, ICC permit-read, then -o, PDFX_def.ps, input in order.
            args.Should().Contain("-dPDFX");
            args.Should().Contain("-sColorConversionStrategy=CMYK");
            args.Should().Contain("-dProcessColorModel=/DeviceCMYK");
            args.Should().Contain("-dColorImageFilter=/FlateEncode");
            args.Should().Contain("-dGrayImageFilter=/FlateEncode");
            args.Should().Contain("-dDownsampleColorImages=false");
            args.Should().Contain("-dDownsampleGrayImages=false");
            args.Should().Contain("-dDownsampleMonoImages=false");
            args.Should().Contain("--permit-file-read=\"C:\\icc\\USWebCoatedSWOP.icc\"");
            args.Should().Contain("-o \"C:\\out\\doc-cmyk.pdf\"");
            args.Should().Contain("\"C:\\tmp\\PDFX_def.ps\"");
            args.Should().Contain("\"C:\\docs\\doc.pdf\"");
        }

        [Fact]
        public void BuildPdfxDefPostscript_embeds_icc_path_and_output_intent_markers()
        {
            var ps = PdfCmykPostProcessor.BuildPdfxDefPostscript(@"C:\profiles\SWOP.icc");

            // ICC path injected (forward-slash normalized for Postscript).
            ps.Should().Contain("/ICCProfile (C:/profiles/SWOP.icc) def");
            // PDF/X OutputIntent contract: N=4 CMYK, GTS_PDFX type, SWOP registry identifiers.
            ps.Should().Contain("<</N 4>>");
            ps.Should().Contain("/S /GTS_PDFX");
            ps.Should().Contain("/Type /OutputIntent");
            ps.Should().Contain("(CGATS TR 001)");
            ps.Should().Contain("(U.S. Web Coated \\(SWOP\\) v2)");
            ps.Should().Contain("/RegistryName (http://www.color.org)");
            // Catalog wiring.
            ps.Should().Contain("/OutputIntents");
        }

        [Fact]
        public void BuildPdfxDefPostscript_uses_single_brace_pdfmark_object_names()
        {
            var ps = PdfCmykPostProcessor.BuildPdfxDefPostscript(@"C:\profiles\SWOP.icc");

            // Regression pin (#641 review): "{{" in a NON-interpolated C# string segment is a
            // literal double brace; GS parses {{icc_PDFX}} as a nested procedure and aborts with
            // a typecheck error on /_objdef (empirically reproduced with GS 10.07.1 → exit 1,
            // zero OutputIntent written). pdfmark named objects must be single-brace.
            ps.Should().NotContain("{{");
            ps.Should().NotContain("}}");
            ps.Should().Contain("[/_objdef {icc_PDFX} /type /stream /OBJ pdfmark");
            ps.Should().Contain("/DestOutputProfile {icc_PDFX}");
            ps.Should().Contain("[{Catalog} <</OutputIntents [ {OutputIntent_PDFX} ]>> /PUT pdfmark");
        }

        [Fact]
        public void Magick_icc_profile_extracts_nonempty_swop_bytes()
        {
            // The ICC profile used both by the per-image ConvertToCmyk conversion AND by this
            // GS OutputIntent — verifies the extraction API works and yields the ~557 KB SWOP profile.
            var bytes = ColorProfiles.USWebCoatedSWOP.ToByteArray();

            bytes.Should().NotBeNull();
            bytes.Length.Should().BeGreaterThan(500_000, "USWebCoatedSWOP ICC is ~557 KB per ai-01 POC (#632)");
        }
    }
}
