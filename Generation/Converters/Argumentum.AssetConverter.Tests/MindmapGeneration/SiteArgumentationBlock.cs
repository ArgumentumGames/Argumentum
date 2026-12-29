using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;

namespace Argumentum.AssetConverter.Tests
{
    /// <summary>
    /// Reads the site's « argumentation » block — <c>docs/publication/argumentation-bloc-&lt;lang&gt;.md</c>,
    /// one HTML fence of four <c>&lt;p&gt;</c> paragraphs per language — and returns its first
    /// sentence. That sentence is what a link preview of a mind-map page reads (#2652, P24-153):
    /// the Fallacies map takes the first sentence of the <b>first</b> paragraph, the Virtues map the
    /// first sentence of the <b>third</b>.
    ///
    /// <para>Compiled into both test suites by link (the <see cref="TestRepoRoot"/> rule: a single
    /// source on disk, no project reference between the suites), because the two suites judge the
    /// share description with two different instruments — the unit suite against the creator
    /// configs' tables, the behavioural suite against the browser's DOM — and both need the same
    /// reader for the source text.</para>
    ///
    /// <para>A reader, not a judge: it throws — naming the file and what it found — when the block
    /// does not have the declared shape, so a moved or reshaped document is a red test with a
    /// cause, never an empty description that would read as "nothing declared".</para>
    /// </summary>
    public static class SiteArgumentationBlock
    {
        /// <summary>The paragraph whose first sentence previews the Fallacies map.</summary>
        public const int FallaciesParagraph = 0;

        /// <summary>The paragraph whose first sentence previews the Virtues map.</summary>
        public const int VirtuesParagraph = 2;

        /// <summary>The number of <c>&lt;p&gt;</c> paragraphs the block declares, per language.</summary>
        public const int ParagraphCount = 4;

        private static readonly Regex ParagraphRegex =
            new("<p>(.*?)</p>", RegexOptions.Compiled | RegexOptions.Singleline);

        private static readonly Regex TagRegex = new("<[^>]+>", RegexOptions.Compiled);

        public static string PathOf(string repoRoot, string lang) =>
            Path.Combine(repoRoot, "docs", "publication", $"argumentation-bloc-{lang}.md");

        /// <summary>
        /// The four paragraphs of the language's block, tags stripped and trimmed. Throws when the
        /// count differs from <see cref="ParagraphCount"/>.
        /// </summary>
        public static IReadOnlyList<string> Paragraphs(string repoRoot, string lang)
        {
            var path = PathOf(repoRoot, lang);
            var matches = ParagraphRegex.Matches(File.ReadAllText(path));
            if (matches.Count != ParagraphCount)
                throw new InvalidOperationException(
                    $"'{path}' carries {matches.Count} <p> paragraphs where {ParagraphCount} are declared: the " +
                    "share descriptions are the first sentence of its paragraphs " +
                    $"{FallaciesParagraph + 1} and {VirtuesParagraph + 1}, so a reshaped block is a red test, " +
                    "not an empty description");

            return matches.Cast<Match>()
                .Select(m => TagRegex.Replace(m.Groups[1].Value, string.Empty).Trim())
                .ToList();
        }

        /// <summary>
        /// The first sentence of a paragraph: up to and including the first <c>。</c> for Chinese,
        /// up to and including the first full stop followed by a space otherwise. Throws when the
        /// paragraph holds no terminator.
        /// </summary>
        public static string FirstSentence(string paragraph, string lang)
        {
            var plain = paragraph.Trim();

            if (lang == "zh")
            {
                var cut = plain.IndexOf('。');
                if (cut < 0)
                    throw new InvalidOperationException(
                        $"the zh paragraph holds no sentence terminator (。): {Truncate(plain)}");
                return plain.Substring(0, cut + 1).Trim();
            }

            var dot = plain.IndexOf(". ", StringComparison.Ordinal);
            if (dot < 0)
                throw new InvalidOperationException(
                    $"the {lang} paragraph holds no sentence terminator ('. '): {Truncate(plain)}");
            return plain.Substring(0, dot + 1).Trim();
        }

        /// <summary>
        /// The share description of a language for one map: the first sentence of
        /// <paramref name="paragraphIndex"/> (<see cref="FallaciesParagraph"/> or
        /// <see cref="VirtuesParagraph"/>) of its block.
        /// </summary>
        public static string ShareDescription(string repoRoot, string lang, int paragraphIndex) =>
            FirstSentence(Paragraphs(repoRoot, lang)[paragraphIndex], lang);

        private static string Truncate(string text) =>
            text.Length <= 80 ? text : text.Substring(0, 80) + "…";
    }
}
