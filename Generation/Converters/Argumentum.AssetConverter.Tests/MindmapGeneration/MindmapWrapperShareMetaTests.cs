using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using Argumentum.AssetConverter.Mindmapper;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.MindmapGeneration
{
    /// <summary>
    /// #2652 (P24-153) — a shared mind-map link must show a title, a description and an image, in
    /// the page's own language.
    ///
    /// <para><b>Where the block lives.</b> The share tags (<c>og:*</c> and <c>twitter:*</c>) are
    /// declared once, in the two wrapper templates (<c>included.html</c> and <c>external.html</c>),
    /// and never written by hand into the 34 pages: the values are posed by
    /// <see cref="MindMapHtmlWrapper.FormatWrapper"/> from what the creator configs declare. This
    /// organ checks the three layers apart: the templates (the block, once each, with no frozen
    /// value), the declared data (a description per language, the locale of each language, the
    /// image the templates name), and the artefacts (the 34 committed wrappers carry exactly what
    /// the generator would write).</para>
    ///
    /// <para><b>Where the descriptions come from.</b> The site's own « argumentation » block —
    /// <c>docs/publication/argumentation-bloc-&lt;lang&gt;.md</c> — first sentence of its first
    /// paragraph for the Fallacies map, of its third paragraph for the Virtues map. The declared
    /// tables are compared to that text, so a copy error in a table is a red test naming the
    /// language and the site stays the single source.</para>
    ///
    /// <para><b>Falsifiability.</b> <c>InverseControl_TheArtefactReader_SeesEachFact</c> runs the
    /// same reader on the same page with one fact broken at a time; the reader must report the
    /// broken fact by name. Without it, a reader that compared the page to itself would look green.
    /// </para>
    /// </summary>
    public class MindmapWrapperShareMetaTests
    {
        private static readonly string RepoRoot = TestRepoRoot.Find();
        private static readonly string MindmapDir = Path.Combine(RepoRoot, "Cards", "Fallacies", "Mindmaps");
        private static readonly string IncludedTemplatePath = Path.Combine(MindmapDir, "included.html");
        private static readonly string ExternalTemplatePath = Path.Combine(MindmapDir, "external.html");

        /// <summary>
        /// The share block, key by key, with the value each template must carry. A token in
        /// brackets is the token itself: a frozen value would be a preview that never changes with
        /// the page's language. The two image keys are read from the template instead of restated
        /// here — the image is a served file, not a token.
        /// </summary>
        private static readonly (string Key, string Value)[] ShareBlock =
        {
            ("og:type", "website"),
            ("og:site_name", "Argumentum"),
            ("og:locale", "[LOCALE]"),
            ("og:title", "[TITLE]"),
            ("og:description", "[DESCRIPTION]"),
            ("og:image:width", "1920"),
            ("og:image:height", "1200"),
            ("twitter:card", "summary_large_image"),
            ("twitter:title", "[TITLE]"),
            ("twitter:description", "[DESCRIPTION]"),
        };

        private static readonly Regex MetaRegex =
            new("<meta\\s+(?:property|name)=\"(?<key>[^\"]+)\"\\s+content=\"(?<value>[^\"]*)\"",
                RegexOptions.Compiled);

        private static readonly Regex TokenRegex = new(@"\[[A-Z][A-Z0-9_]*\]", RegexOptions.Compiled);

        private static readonly Regex ShareImageRegex =
            new("^https://raw\\.githubusercontent\\.com/ArgumentumGames/Argumentum/(?<sha>[0-9a-f]{40})/(?<path>.+)$",
                RegexOptions.Compiled);

        private static readonly byte[] PngSignature = { 0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A };

        /// <summary>The eight corpus languages the site ships.</summary>
        private static readonly string[] CorpusLanguages = { "ar", "en", "es", "fa", "fr", "pt", "ru", "zh" };

        private static string ValueOf(string html, string key)
        {
            var match = MetaRegex.Matches(html).Cast<Match>().FirstOrDefault(m => m.Groups["key"].Value == key);
            return match?.Groups["value"].Value ?? string.Empty;
        }

        /// <summary>Every share meta of a page, in the order the page carries them.</summary>
        private static List<(string Key, string Value)> ShareMetas(string html) =>
            MetaRegex.Matches(html).Cast<Match>()
                .Select(m => (m.Groups["key"].Value, m.Groups["value"].Value))
                .Where(kv => kv.Item1.StartsWith("og:", StringComparison.Ordinal)
                             || kv.Item1.StartsWith("twitter:", StringComparison.Ordinal))
                .ToList();

        [Fact]
        public void BothTemplates_CarryTheShareBlock_OnceEach_AndNoFrozenValue()
        {
            foreach (var templatePath in new[] { IncludedTemplatePath, ExternalTemplatePath })
            {
                var template = File.ReadAllText(templatePath);
                var name = Path.GetFileName(templatePath);

                foreach (var (key, value) in ShareBlock)
                {
                    var matches = MetaRegex.Matches(template).Cast<Match>()
                        .Where(m => m.Groups["key"].Value == key).ToList();

                    matches.Should().HaveCount(1,
                        $"{name} must carry exactly one '{key}' meta — a second one leaves the preview ambiguous");
                    matches[0].Groups["value"].Value.Should().Be(value,
                        $"{name} must pose '{key}' from the generator, never from a frozen value");
                }
            }
        }

        /// <summary>
        /// The two templates must declare the same preview: a block that differs makes one of the
        /// two variants preview differently, and nothing would say so.
        /// </summary>
        [Fact]
        public void BothTemplates_CarryTheSameShareBlock_InTheSameOrder()
        {
            var included = ShareMetas(File.ReadAllText(IncludedTemplatePath));
            var external = ShareMetas(File.ReadAllText(ExternalTemplatePath));

            included.Should().NotBeEmpty("the inlining template must carry the share block");
            external.Should().Equal(included,
                "the two templates must declare the same preview, key by key and in the same order");
        }

        [Fact]
        public void BothTemplates_NameTheSameShareImage()
        {
            foreach (var templatePath in new[] { IncludedTemplatePath, ExternalTemplatePath })
            {
                var template = File.ReadAllText(templatePath);
                var name = Path.GetFileName(templatePath);
                var ogImage = ValueOf(template, "og:image");
                var twitterImage = ValueOf(template, "twitter:image");

                ogImage.Should().NotBeNullOrEmpty($"{name} must name a share image");
                twitterImage.Should().Be(ogImage,
                    $"{name} must give Twitter the same image as Open Graph — two images, two previews");
                ogImage.Should().StartWith("https://raw.githubusercontent.com/",
                    "the image must be a file the site already serves");
            }
        }

        [Theory]
        [InlineData("ar", "ar_SA")]
        [InlineData("en", "en_US")]
        [InlineData("es", "es_ES")]
        [InlineData("fa", "fa_IR")]
        [InlineData("fr", "fr_FR")]
        [InlineData("pt", "pt_BR")]
        [InlineData("ru", "ru_RU")]
        [InlineData("zh", "zh_CN")]
        public void OpenGraphLocaleFor_ReturnsTheCultureTheSiteServes(string language, string expected)
        {
            MindMapHtmlWrapper.OpenGraphLocaleFor(language).Should().Be(expected);
            MindMapHtmlWrapper.OpenGraphLocaleFor(language.ToUpperInvariant()).Should().Be(expected,
                "the corpus language folder is lower-case, but the lookup must not depend on the case");
        }

        [Theory]
        [InlineData(null)]
        [InlineData("")]
        [InlineData("   ")]
        [InlineData("xx")]
        [InlineData("de")]
        public void OpenGraphLocaleFor_AnswersNothing_ForAnUnknownLanguage(string? language)
        {
            MindMapHtmlWrapper.OpenGraphLocaleFor(language).Should().BeEmpty(
                "an absent locale is honest; a wrong one would declare a culture the page does not speak");
        }

        /// <summary>
        /// Every language a title table declares must also declare a description and have a locale:
        /// the resolution ladder falls back to French, so a missing description would silently put a
        /// French sentence on a Chinese page — a degradation that must never be reachable on the
        /// shipped corpus.
        /// </summary>
        [Fact]
        public void EveryLanguageOfATitleTable_AlsoDeclaresADescriptionAndALocale()
        {
            var titles = MindmapWrapperLanguageTagTests.WrapperTitlesByPattern();
            var descriptions = MindmapWrapperLanguageTagTests.WrapperDescriptionsByPattern();

            descriptions.Keys.Should().HaveCount(6,
                "three wrapper documents ship two halves each (inlining + _ext), so six name patterns " +
                "must resolve to a declared description table");
            titles.Keys.Should().Equal(descriptions.Keys,
                "a title table without a description table (or the other way round) means a preview " +
                "that silently falls back to French");

            var offenders = new List<string>();
            foreach (var (pattern, table) in descriptions)
            {
                foreach (var lang in titles[pattern].Keys)
                {
                    if (!MindMapHtmlWrapper.HasWrapperDescriptionFor(table, lang))
                        offenders.Add($"{pattern}: no description declared for '{lang}' — ResolveWrapperDescription " +
                                      "would silently fall back to French");
                    if (MindMapHtmlWrapper.OpenGraphLocaleFor(lang).Length == 0)
                        offenders.Add($"{pattern}: no locale for '{lang}'");
                }

                foreach (var lang in table.Keys)
                {
                    if (!titles[pattern].ContainsKey(lang))
                        offenders.Add($"{pattern}: a description is declared for '{lang}', which no title table declares");
                }
            }

            offenders.Should().BeEmpty(
                "every shipped language must carry its own description and its own locale");
        }

        /// <summary>
        /// The declared descriptions are the site's own sentences: first sentence of the first
        /// paragraph of the « argumentation » block for the Fallacies map, of the third paragraph
        /// for the Virtues map. Compared here so that a copy error in a table is a red test naming
        /// the language, and so that the site stays the single source of the preview text.
        /// </summary>
        [Fact]
        public void EveryDeclaredDescription_IsTheFirstSentenceOfTheSiteBlock()
        {
            var descriptions = MindmapWrapperLanguageTagTests.WrapperDescriptionsByPattern();
            var tables = descriptions.Values.Distinct().ToList();

            tables.Should().HaveCount(3,
                "three documents declare their own description table: the Fallacies map, the FR-only " +
                "Fallacies cards map and the Virtues map");
            tables.Sum(t => t.Count).Should().Be(17,
                "8 languages for the Fallacies map, 8 for the Virtues map, 1 for the FR-only cards map");

            var offenders = new List<string>();
            foreach (var table in tables)
            {
                var pattern = descriptions.First(kv => ReferenceEquals(kv.Value, table)).Key;
                var paragraph = pattern.Contains("Virtues", StringComparison.Ordinal)
                    ? SiteArgumentationBlock.VirtuesParagraph
                    : SiteArgumentationBlock.FallaciesParagraph;

                foreach (var (lang, declared) in table)
                {
                    var expected = SiteArgumentationBlock.ShareDescription(RepoRoot, lang, paragraph);
                    if (!string.Equals(
                            declared.Normalize(NormalizationForm.FormC),
                            expected.Normalize(NormalizationForm.FormC),
                            StringComparison.Ordinal))
                        offenders.Add($"{pattern} [{lang}]: declared \"{declared}\" but the site block says \"{expected}\"");
                }
            }

            offenders.Should().BeEmpty(
                "the preview description is the site's own sentence — a table that drifts from it " +
                "previews something the page does not say");
        }

        /// <summary>
        /// The values are posed inside a double-quoted attribute, without escaping, so a value
        /// carrying a quote or an angle bracket would break the tag — and a value carrying a token
        /// would be consumed by the formatter that poses it.
        /// </summary>
        [Fact]
        public void DeclaredTitlesAndDescriptions_AreSafeInsideAnAttribute()
        {
            var offenders = new List<string>();

            foreach (var (pattern, table) in MindmapWrapperLanguageTagTests.WrapperTitlesByPattern())
                foreach (var (lang, value) in table)
                    CheckAttributeSafety(offenders, $"{pattern} title [{lang}]", value);

            foreach (var (pattern, table) in MindmapWrapperLanguageTagTests.WrapperDescriptionsByPattern())
                foreach (var (lang, value) in table)
                    CheckAttributeSafety(offenders, $"{pattern} description [{lang}]", value);

            offenders.Should().BeEmpty(
                "a declared value is posed inside a double-quoted attribute without escaping; a quote, " +
                "an angle bracket or a wrapper token in it would corrupt the tag or be consumed");
        }

        private static void CheckAttributeSafety(List<string> offenders, string what, string value)
        {
            foreach (var forbidden in new[] { "\"", "<", ">", "&" })
            {
                if (value.Contains(forbidden, StringComparison.Ordinal))
                    offenders.Add($"{what}: carries '{forbidden}' — the value is posed inside a double-quoted " +
                                  "attribute without escaping");
            }

            if (TokenRegex.IsMatch(value))
                offenders.Add($"{what}: carries a wrapper token — a token is posed by the formatter, so the " +
                              "value would be consumed instead of displayed");
        }

        /// <summary>
        /// The formatter poses the locale, the title and the description, and leaves no token
        /// behind: the two new tokens are consumed like the five older ones.
        /// </summary>
        [Fact]
        public void FormatWrapper_PosesTheLocaleTheTitleAndTheDescription()
        {
            var template = File.ReadAllText(IncludedTemplatePath);

            var html = MindMapHtmlWrapper.FormatWrapper(template, "x.svg", null, "fr", "Mon titre", "Ma description");

            html.Should().Contain("og:locale\" content=\"fr_FR\"");
            html.Should().Contain("og:title\" content=\"Mon titre\"");
            html.Should().Contain("og:description\" content=\"Ma description\"");
            html.Should().Contain("twitter:description\" content=\"Ma description\"");
            html.Should().NotContain("[LOCALE]");
            html.Should().NotContain("[DESCRIPTION]");
        }

        [Fact]
        public void FormatWrapper_LeavesATokenLiteralInsideADescriptionVisible()
        {
            var template = File.ReadAllText(IncludedTemplatePath);

            var html = MindMapHtmlWrapper.FormatWrapper(template, "x.svg", null, "fr", "Mon titre", "Voir [TITLE] ici");

            html.Should().Contain("content=\"Voir [TITLE] ici\"",
                "the description is posed after the title, so a token literal inside it survives as visible " +
                "residue instead of being silently consumed");
        }

        [Fact]
        public void FormatWrapper_PosesAnAbsentDescriptionAsAnEmptyAttribute()
        {
            var template = File.ReadAllText(IncludedTemplatePath);

            var html = MindMapHtmlWrapper.FormatWrapper(template, "x.svg", null, "fr", "Mon titre");

            html.Should().Contain("og:description\" content=\"\"",
                "an undeclared description is empty — never invented text");
        }

        /// <summary>
        /// The image the previews point at must be a file the repository serves, and its own header
        /// must carry the size the templates declare: a declared size that does not match the file
        /// makes the preview ask the reader to crop an image nobody measured.
        /// </summary>
        [Fact]
        public void TheShareImage_IsAServedPng_WhoseHeaderMatchesTheDeclaredSize()
        {
            var template = File.ReadAllText(IncludedTemplatePath);
            var url = ValueOf(template, "og:image");

            var match = ShareImageRegex.Match(url);
            match.Success.Should().BeTrue(
                $"the share image must be an immutable raw URL pinning a commit, got '{url}'");

            var relative = match.Groups["path"].Value;
            var local = Path.Combine(RepoRoot, relative.Replace('/', Path.DirectorySeparatorChar));
            File.Exists(local).Should().BeTrue(
                $"the share image must be a file the repository serves — '{relative}' is missing");

            var bytes = File.ReadAllBytes(local);
            bytes.Length.Should().BeGreaterThan(24, "the share image must carry a readable PNG header");
            for (var i = 0; i < PngSignature.Length; i++)
                bytes[i].Should().Be(PngSignature[i], $"PNG signature byte {i}");

            var width = BinaryPrimitives.ReadInt32BigEndian(bytes.AsSpan(16, 4));
            var height = BinaryPrimitives.ReadInt32BigEndian(bytes.AsSpan(20, 4));

            ValueOf(template, "og:image:width").Should().Be(width.ToString(CultureInfo.InvariantCulture),
                "the declared width must be the image's own width");
            ValueOf(template, "og:image:height").Should().Be(height.ToString(CultureInfo.InvariantCulture),
                "the declared height must be the image's own height");
        }

        /// <summary>
        /// The artefacts: every committed wrapper carries the title, the description and the locale
        /// its config declares, and the same image as the templates.
        /// </summary>
        [Fact]
        public void EveryCommittedWrapper_CarriesItsDeclaredSharePreview()
        {
            var wrappers = MindmapWrapperLanguageTagTests.CommittedWrappers();
            wrappers.Should().HaveCount(34,
                "the tree ships 17 inlining + 17 _ext wrappers (8 Fallacies + 8 Virtues + 1 FR cards, " +
                "each in both variants)");

            var image = ValueOf(File.ReadAllText(IncludedTemplatePath), "og:image");
            var offenders = new List<string>();

            foreach (var wrapper in wrappers)
            {
                var html = File.ReadAllText(wrapper.Path);
                offenders.AddRange(ShareOffenders(html, wrapper.Lang, wrapper.Title, wrapper.Description, image)
                    .Select(o => $"{wrapper.Lang}/{Path.GetFileName(wrapper.Path)}: {o}"));
            }

            offenders.Should().BeEmpty(
                "a committed wrapper must carry the preview its config declares — otherwise the tree " +
                "carries a page the generator would not write");
        }

        /// <summary>
        /// The served set: the sixteen inlining wrappers of the two served maps (the Fallacies map
        /// and the Virtues map, in the eight corpus languages) are the pages a visitor shares. The
        /// <c>_ext</c> variants and the FR cards map are not served, so they are checked by the
        /// artefact pin above rather than counted here.
        /// </summary>
        [Fact]
        public void TheServedSet_IsTheSixteenInliningWrappers()
        {
            var names = MindmapWrapperLanguageTagTests.CommittedWrappers()
                .Select(w => Path.GetFileName(w.Path)).ToList();

            foreach (var lang in CorpusLanguages)
            {
                names.Should().Contain($"Fallacies_{lang}.html");
                names.Should().Contain($"Argumentation_Virtues_{lang}.html");
            }

            names.Where(n => !n.EndsWith("_ext.html", StringComparison.Ordinal)
                             && !n.StartsWith("Fallacies_cards", StringComparison.Ordinal))
                .Should().HaveCount(16,
                "the served set is the sixteen inlining wrappers of the two served maps");
        }

        /// <summary>
        /// The description is in the page's own language: the right script for the script languages,
        /// and never the English sentence reused under another language.
        /// </summary>
        [Fact]
        public void EveryDeclaredDescription_IsInItsOwnLanguage()
        {
            var offenders = new List<string>();

            foreach (var table in MindmapWrapperLanguageTagTests.WrapperDescriptionsByPattern().Values.Distinct())
            {
                table.TryGetValue("en", out var english);

                foreach (var (lang, value) in table)
                {
                    if (lang == "en") continue;

                    if (english is not null && value == english)
                        offenders.Add($"[{lang}]: the description is the English one — the preview is not localized");

                    switch (lang)
                    {
                        case "ru" when CountInRange(value, 'Ѐ', 'ӿ') == 0:
                            offenders.Add($"[{lang}]: the description carries no Cyrillic");
                            break;
                        case "zh" when CountInRange(value, '一', '鿿') == 0:
                            offenders.Add($"[{lang}]: the description carries no CJK ideograph");
                            break;
                        case "ar" when CountInRange(value, '؀', 'ۿ') == 0:
                            offenders.Add($"[{lang}]: the description carries no Arabic-script letter");
                            break;
                        case "fa" when CountInRange(value, '؀', 'ۿ') == 0:
                            offenders.Add($"[{lang}]: the description carries no Arabic-script letter");
                            break;
                    }
                }
            }

            offenders.Should().BeEmpty(
                "a preview that shows the English sentence under another language tells the reader nothing " +
                "about the page they are about to open");
        }

        /// <summary>
        /// The reader must be able to see each fact: the same page, with one fact broken at a time,
        /// must produce a red report naming that fact. Without this, a reader that compared the
        /// page to itself would look exactly like a passing one.
        /// </summary>
        [Fact]
        public void InverseControl_TheArtefactReader_SeesEachFact()
        {
            var wrapper = MindmapWrapperLanguageTagTests.CommittedWrappers()
                .First(w => w.Lang == "fr" && w.SvgContent is not null);
            var html = File.ReadAllText(wrapper.Path);
            var image = ValueOf(File.ReadAllText(IncludedTemplatePath), "og:image");

            ShareOffenders(html, wrapper.Lang, wrapper.Title, wrapper.Description, image)
                .Should().BeEmpty(
                    "pre-condition: the committed page must be faithful, otherwise this control proves nothing");

            var withoutDescription = Regex.Replace(
                html, "<meta property=\"og:description\" content=\"[^\"]*\">", string.Empty);
            ShareOffenders(withoutDescription, wrapper.Lang, wrapper.Title, wrapper.Description, image)
                .Should().Contain(o => o.Contains("og:description"),
                    "the reader must report a missing description");

            var wrongLocale = Regex.Replace(
                html, "(<meta property=\"og:locale\" content=\")[^\"]*(\")", "$1en_US$2");
            ShareOffenders(wrongLocale, wrapper.Lang, wrapper.Title, wrapper.Description, image)
                .Should().Contain(o => o.Contains("og:locale"),
                    "the reader must report a locale that belongs to another language");

            var wrongTitle = Regex.Replace(
                html, "(<meta property=\"og:title\" content=\")[^\"]*(\")", "$1Taxonomy Mind Map$2");
            ShareOffenders(wrongTitle, wrapper.Lang, wrapper.Title, wrapper.Description, image)
                .Should().Contain(o => o.Contains("og:title"),
                    "the reader must report a title that is not the page's own");
        }

        /// <summary>
        /// The report of a page whose preview does not match what is declared: one line per broken
        /// fact, naming the key, what the page reads and what it should read.
        /// </summary>
        private static List<string> ShareOffenders(
            string html, string lang, string title, string description, string image)
        {
            var offenders = new List<string>();
            var metas = MetaRegex.Matches(html).Cast<Match>()
                .ToLookup(m => m.Groups["key"].Value, m => m.Groups["value"].Value);

            void Expect(string key, string expected)
            {
                var values = metas[key].ToList();
                if (values.Count != 1)
                {
                    offenders.Add($"{key}: {values.Count} meta in the page (expected exactly 1)");
                    return;
                }

                if (values[0] != expected)
                    offenders.Add($"{key}: reads \"{values[0]}\", expected \"{expected}\"");
            }

            Expect("og:type", "website");
            Expect("og:site_name", "Argumentum");
            Expect("og:locale", MindMapHtmlWrapper.OpenGraphLocaleFor(lang));
            Expect("og:title", title);
            Expect("og:description", description);
            Expect("og:image", image);
            Expect("og:image:width", "1920");
            Expect("og:image:height", "1200");
            Expect("twitter:card", "summary_large_image");
            Expect("twitter:title", title);
            Expect("twitter:description", description);
            Expect("twitter:image", image);

            return offenders;
        }

        private static int CountInRange(string s, char low, char high)
        {
            var n = 0;
            foreach (var c in s)
                if (c >= low && c <= high) n++;
            return n;
        }
    }
}
