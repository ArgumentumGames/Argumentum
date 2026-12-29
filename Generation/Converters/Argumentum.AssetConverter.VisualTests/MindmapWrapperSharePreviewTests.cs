using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading.Tasks;
using Argumentum.AssetConverter.Tests;
using Microsoft.Playwright;
using Xunit;
using Xunit.Abstractions;

namespace Argumentum.AssetConverter.VisualTests
{
    /// <summary>
    /// #2652 (P24-153) — what a shared mind-map link shows, read by a real browser.
    ///
    /// <para><b>Why this suite exists next to the unit organ.</b> The unit organ
    /// (<c>MindmapWrapperShareMetaTests</c>) reads the committed files as text: it proves the bytes
    /// carry the declared preview. This suite reads the <em>DOM</em> of the sixteen served pages,
    /// which is what a messenger, a crawler or a social network actually reads. Two things only a
    /// browser can answer: the metas are parsed as head children (a meta that lands in the body,
    /// or that the parser drops, is invisible to a preview), and the value that comes out of the
    /// DOM is the one that was written — decoded, entities resolved, in the page's own script.</para>
    ///
    /// <para><b>The oracles are independent.</b> The description is compared with the site's own
    /// sentence — read from <c>docs/publication/argumentation-bloc-&lt;lang&gt;.md</c> by the reader
    /// shared with the unit suite — and not with the creator config's table; the title is compared
    /// with the page's own <c>&lt;title&gt;</c>; the locale is compared with the culture the site
    /// serves, restated here. The image is not restated: it must be an immutable raw URL that
    /// points at a file of this repository.</para>
    ///
    /// <para><b>Falsifiability.</b> <c>InverseControl_WithoutTheFact_TheSameReaderIsRed</c> loads
    /// the same committed page three times, each time with one fact broken, and requires the reader
    /// to name that fact. A reader that compared the page to itself would look green.</para>
    /// </summary>
    public class MindmapWrapperSharePreviewTests : IAsyncLifetime
    {
        private static readonly string RepoRoot = TestRepoRoot.Find();

        private static readonly string MindmapDir = Path.Combine(RepoRoot, "Cards", "Fallacies", "Mindmaps");

        /// <summary>
        /// The culture the site serves for each corpus language — restated here on purpose: the
        /// reader must not read the very map it is testing.
        /// </summary>
        private static readonly Dictionary<string, string> SiteLocales = new()
        {
            ["ar"] = "ar_SA",
            ["en"] = "en_US",
            ["es"] = "es_ES",
            ["fa"] = "fa_IR",
            ["fr"] = "fr_FR",
            ["pt"] = "pt_BR",
            ["ru"] = "ru_RU",
            ["zh"] = "zh_CN",
        };

        private static readonly string[] ShareKeys =
        {
            "og:type", "og:site_name", "og:locale", "og:title", "og:description", "og:image",
            "og:image:width", "og:image:height", "twitter:card", "twitter:title", "twitter:description",
            "twitter:image",
        };

        private readonly ITestOutputHelper _output;
        private IPlaywright _playwright = null!;
        private IBrowser _browser = null!;
        private string _tempDir = null!;

        private static bool _chromiumEnsureAttempted;

        /// <summary>
        /// A CI runner carries no preinstalled browser, so the suite provisions Chromium itself
        /// once per process — the pattern the other wrapper suites already use. A failed download is
        /// a loud failure, never a silent skip.
        /// </summary>
        private static void EnsureChromium()
        {
            if (_chromiumEnsureAttempted) return;
            _chromiumEnsureAttempted = true;
            if (Microsoft.Playwright.Program.Main(new[] { "install", "chromium" }) != 0)
                throw new InvalidOperationException(
                    "Playwright chromium install failed — the behavioural share-preview suite cannot run.");
        }

        public MindmapWrapperSharePreviewTests(ITestOutputHelper output)
        {
            _output = output;
        }

        public async Task InitializeAsync()
        {
            EnsureChromium();
            _playwright = await Playwright.CreateAsync();
            _browser = await _playwright.Chromium.LaunchAsync(new BrowserTypeLaunchOptions { Headless = true });
            _tempDir = Path.Combine(Path.GetTempPath(), "argumentum-share-preview-" + Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(_tempDir);
        }

        public async Task DisposeAsync()
        {
            if (_browser != null) await _browser.CloseAsync();
            _playwright?.Dispose();
            try { if (Directory.Exists(_tempDir)) Directory.Delete(_tempDir, true); }
            catch { /* best-effort temp cleanup */ }
        }

        /// <summary>
        /// The sixteen served pages: the Fallacies map and the Virtues map, in the eight corpus
        /// languages. The <c>_ext</c> variants and the FR cards map are not served.
        /// </summary>
        [Theory]
        [InlineData("ar", "Fallacies_ar.html", 0)]
        [InlineData("en", "Fallacies_en.html", 0)]
        [InlineData("es", "Fallacies_es.html", 0)]
        [InlineData("fa", "Fallacies_fa.html", 0)]
        [InlineData("fr", "Fallacies_fr.html", 0)]
        [InlineData("pt", "Fallacies_pt.html", 0)]
        [InlineData("ru", "Fallacies_ru.html", 0)]
        [InlineData("zh", "Fallacies_zh.html", 0)]
        [InlineData("ar", "Argumentation_Virtues_ar.html", 2)]
        [InlineData("en", "Argumentation_Virtues_en.html", 2)]
        [InlineData("es", "Argumentation_Virtues_es.html", 2)]
        [InlineData("fa", "Argumentation_Virtues_fa.html", 2)]
        [InlineData("fr", "Argumentation_Virtues_fr.html", 2)]
        [InlineData("pt", "Argumentation_Virtues_pt.html", 2)]
        [InlineData("ru", "Argumentation_Virtues_ru.html", 2)]
        [InlineData("zh", "Argumentation_Virtues_zh.html", 2)]
        public async Task ServedPage_CarriesItsSharePreview_InItsOwnLanguage(
            string lang, string fileName, int paragraphIndex)
        {
            var path = Path.Combine(MindmapDir, lang, fileName);
            Assert.True(File.Exists(path), $"Missing committed wrapper: {path}");

            var reading = await ReadAsync(path);
            var expectedDescription = SiteArgumentationBlock.ShareDescription(RepoRoot, lang, paragraphIndex);

            var offenders = Judge(reading, lang, expectedDescription);

            Assert.True(offenders.Count == 0,
                $"{lang}/{fileName} does not carry a usable preview:\n  " + string.Join("\n  ", offenders));
        }

        /// <summary>
        /// The reader must see each fact: the same page, one fact broken at a time, must produce a
        /// report naming that fact. Without this, a reader that compared the page to itself would
        /// look exactly like a passing one.
        /// </summary>
        [Fact]
        public async Task InverseControl_WithoutTheFact_TheSameReaderIsRed()
        {
            var source = Path.Combine(MindmapDir, "fr", "Fallacies_fr.html");
            Assert.True(File.Exists(source), $"Missing committed wrapper: {source}");
            var html = await File.ReadAllTextAsync(source);
            var expectedDescription = SiteArgumentationBlock.ShareDescription(
                RepoRoot, "fr", SiteArgumentationBlock.FallaciesParagraph);

            var faithful = await ReadAsync(source);
            var faithfulOffenders = Judge(faithful, "fr", expectedDescription);
            Assert.True(faithfulOffenders.Count == 0,
                "pre-condition: the committed page must be faithful, otherwise this control proves nothing:\n  " +
                string.Join("\n  ", faithfulOffenders));

            var withoutDescription = html.Replace(
                $"<meta property=\"og:description\" content=\"{expectedDescription}\">", string.Empty);
            var descriptionOffenders = Judge(
                await ReadAsync(WriteVariant(withoutDescription, "no-description.html")), "fr", expectedDescription);
            Assert.True(descriptionOffenders.Any(o => o.Contains("og:description")),
                "the reader must report a description that is not there");

            var wrongLocale = html.Replace(
                $"<meta property=\"og:locale\" content=\"fr_FR\">",
                $"<meta property=\"og:locale\" content=\"en_US\">");
            var localeOffenders = Judge(
                await ReadAsync(WriteVariant(wrongLocale, "wrong-locale.html")), "fr", expectedDescription);
            Assert.True(localeOffenders.Any(o => o.Contains("og:locale")),
                "the reader must report a locale that belongs to another language");

            var wrongTitle = html.Replace(
                "<meta property=\"og:title\" content=\"", "<meta property=\"og:title\" content=\"Taxonomy Mind Map — ");
            var titleOffenders = Judge(
                await ReadAsync(WriteVariant(wrongTitle, "wrong-title.html")), "fr", expectedDescription);
            Assert.True(titleOffenders.Any(o => o.Contains("og:title")),
                "the reader must report a title that is not the page's own");
        }

        private string WriteVariant(string html, string name)
        {
            var path = Path.Combine(_tempDir, name);
            File.WriteAllText(path, html);
            return path;
        }

        /// <summary>
        /// Reads the share metas of a page in the browser: the value as the DOM holds it, whether
        /// the parser kept it in the head, and how many metas carry that key.
        /// </summary>
        private async Task<Reading> ReadAsync(string path)
        {
            var page = await _browser.NewPageAsync();
            try
            {
                await page.GotoAsync("file:///" + path.Replace('\\', '/'),
                    new PageGotoOptions { WaitUntil = WaitUntilState.DOMContentLoaded });

                var json = await page.EvaluateAsync<string>(@"() => {
                    const keys = ['og:type','og:site_name','og:locale','og:title','og:description','og:image',
                                  'og:image:width','og:image:height','twitter:card','twitter:title',
                                  'twitter:description','twitter:image'];
                    const out = { title: document.title, lang: document.documentElement.lang, metas: {} };
                    for (const k of keys) {
                        const all = Array.from(document.querySelectorAll(`meta[property='${k}'], meta[name='${k}']`));
                        out.metas[k] = {
                            count: all.length,
                            value: all.length ? all[0].getAttribute('content') : null,
                            inHead: all.length ? document.head.contains(all[0]) : false
                        };
                    }
                    return JSON.stringify(out);
                }");

                using var document = JsonDocument.Parse(json);
                var root = document.RootElement;
                var metas = new Dictionary<string, MetaRead>(StringComparer.Ordinal);
                foreach (var key in ShareKeys)
                {
                    var entry = root.GetProperty("metas").GetProperty(key);
                    var value = entry.GetProperty("value");
                    metas[key] = new MetaRead(
                        entry.GetProperty("count").GetInt32(),
                        value.ValueKind == JsonValueKind.Null ? null : value.GetString(),
                        entry.GetProperty("inHead").GetBoolean());
                }

                return new Reading(
                    root.GetProperty("title").GetString() ?? string.Empty,
                    root.GetProperty("lang").GetString() ?? string.Empty,
                    metas);
            }
            finally
            {
                await page.CloseAsync();
            }
        }

        /// <summary>
        /// The report: one line per broken fact, naming the key, what the DOM reads and what it
        /// should read. A meta that the parser did not keep in the head is reported too — a
        /// preview reads the head.
        /// </summary>
        private static List<string> Judge(Reading reading, string lang, string expectedDescription)
        {
            var offenders = new List<string>();

            void Expect(string key, string expected)
            {
                if (!reading.Metas.TryGetValue(key, out var meta))
                {
                    offenders.Add($"{key}: not read at all");
                    return;
                }

                if (meta.Count != 1)
                {
                    offenders.Add($"{key}: {meta.Count} meta in the page (expected exactly 1)");
                    return;
                }

                if (!meta.InHead)
                    offenders.Add($"{key}: the parser did not keep it in the head — a preview reads the head");

                if (meta.Value != expected)
                    offenders.Add($"{key}: reads \"{meta.Value}\", expected \"{expected}\"");
            }

            Expect("og:type", "website");
            Expect("og:site_name", "Argumentum");
            Expect("og:locale", SiteLocales[lang]);
            Expect("og:title", reading.Title);
            Expect("og:description", expectedDescription);
            Expect("og:image:width", "1920");
            Expect("og:image:height", "1200");
            Expect("twitter:card", "summary_large_image");
            Expect("twitter:title", reading.Title);
            Expect("twitter:description", expectedDescription);

            // The image is not restated: it must be an immutable raw URL pointing at a file of
            // this repository, and Twitter must show the same one.
            var image = reading.Metas.TryGetValue("og:image", out var ogImage) ? ogImage.Value : null;
            if (string.IsNullOrEmpty(image))
            {
                offenders.Add("og:image: the page names no image");
            }
            else
            {
                var match = System.Text.RegularExpressions.Regex.Match(
                    image, "^https://raw\\.githubusercontent\\.com/ArgumentumGames/Argumentum/(?<sha>[0-9a-f]{40})/(?<path>.+)$");
                if (!match.Success)
                {
                    offenders.Add($"og:image: \"{image}\" is not an immutable raw URL of this repository");
                }
                else
                {
                    var local = Path.Combine(RepoRoot, match.Groups["path"].Value.Replace('/', Path.DirectorySeparatorChar));
                    if (!File.Exists(local))
                        offenders.Add($"og:image: \"{image}\" points at '{match.Groups["path"].Value}', " +
                                      "which is not a file of this repository");
                }

                Expect("twitter:image", image);
            }

            if (!string.IsNullOrEmpty(reading.Lang)
                && reading.Metas.TryGetValue("og:locale", out var locale)
                && !string.IsNullOrEmpty(locale.Value)
                && !locale.Value.StartsWith(reading.Lang, StringComparison.Ordinal))
                offenders.Add($"og:locale: reads \"{locale.Value}\" but the page declares lang=\"{reading.Lang}\"");

            return offenders;
        }

        private sealed record MetaRead(int Count, string? Value, bool InHead);

        private sealed record Reading(string Title, string Lang, Dictionary<string, MetaRead> Metas);
    }
}
