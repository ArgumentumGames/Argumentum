#nullable disable

using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Xml.Linq;

using Argumentum.AssetConverter.Entities;
using Argumentum.AssetConverter.Mindmapper;

using FluentAssertions;

using Xunit;

namespace Argumentum.AssetConverter.Tests.MindmapGeneration
{
    /// <summary>
    /// #2455 (P23-105) — a link change reaches the committed maps without FreeMind: address, fallback
    /// badge and node frame are brought back in line in place. The fixture is a three-column map (left
    /// leaf, root, right branch with two leaves) drawn with the shapes FreeMind/Batik ships: a frame
    /// group (<c>line</c> or <c>rect</c>) followed by the label group, both cut by a clipping path that
    /// every frame of the same size shares.
    /// #2634 (P24-158, P24-169) — the same pass carries a changed title into the frames, and the two
    /// configuration methods the node commands call reach both variants of a map; the tests that pin the
    /// value of the frame offset, the metrics of the meter and the wiring of the commands sit at the end
    /// of the class.
    /// #2724 (P24-170) — the source contract reads the commands without their comments, and pins what it
    /// does not read: assignments, branches, strings.
    /// </summary>
    public sealed class MindMapSvgInPlaceInjectionTests : IDisposable
    {
        private static readonly XNamespace Svg = "http://www.w3.org/2000/svg";
        private static readonly XNamespace Xlink = "http://www.w3.org/1999/xlink";

        /// <summary>
        /// A string of C# that is either a comment or a string literal, read left to right: whichever opens first
        /// wins, so the « // » of an address inside a string is not the start of a comment.
        /// </summary>
        private static readonly Regex CommentOrString = new(
            @"@""(?:[^""]|"")*""          # a verbatim string: kept as it is
              | ""(?:[^""\\\r\n]|\\.)*""   # an ordinary string: kept as it is
              | //[^\r\n]*                 # a comment of end of line: blanked
              | /\*.*?(?:\*/|\z)           # a block comment: blanked (to the end of the text if never closed)
            ",
            RegexOptions.Singleline | RegexOptions.IgnorePatternWhitespace | RegexOptions.Compiled);

        private readonly string _directory = Path.Combine(Path.GetTempPath(), "MindMapSvgInPlaceInjectionTests", Path.GetRandomFileName());

        public MindMapSvgInPlaceInjectionTests() => Directory.CreateDirectory(_directory);

        public void Dispose()
        {
            try { Directory.Delete(_directory, true); }
            catch (IOException) { /* best-effort: a locked temp file must never fail a run */ }
        }

        private const string Fr = "https://fr.example/";
        private const string En = "https://en.example/";

        private static List<IMindMapItem> Items() => new()
        {
            new Fallacy { PK = "0", Famille = "Famille", Path = "0", Depth = 0, TextFr = "Racine", TextEn = "Root", LinkFr = Fr + "0", LinkEn = En + "0" },
            new Fallacy { PK = "1", Famille = "Famille", Path = "1", Depth = 1, TextFr = "Branche", TextEn = "Branch", LinkFr = Fr + "1", LinkEn = En + "1" },
            new Fallacy { PK = "2", Famille = "Famille", Path = "1.1", Depth = 2, TextFr = "Droite", TextEn = "Right", LinkFr = Fr + "2", LinkEn = En + "2" },
            new Fallacy { PK = "3", Famille = "Famille", Path = "1.2", Depth = 2, TextFr = "Deux lignes", TextEn = "Two lines", LinkFr = Fr + "3", LinkEn = En + "3" },
            new Fallacy { PK = "4", Famille = "Famille", Path = "2", Depth = 1, TextFr = "Gauche", TextEn = "Left", LinkFr = Fr + "4", LinkEn = En + "4" },
        };

        private static string Node(int x, int y, int width, string shape, params string[] lines)
        {
            var frame = shape == "rect"
                ? $"<rect x=\"0\" y=\"0\" width=\"{width}\" height=\"42\" clip-path=\"url(#c{width})\" />"
                : $"<line x1=\"0\" y1=\"42\" x2=\"{width}\" y2=\"42\" clip-path=\"url(#c{width})\" />";
            var text = string.Concat(lines.Select((l, i) => $"<text x=\"6\" y=\"{33 + 40 * i}\" xml:space=\"preserve\" clip-path=\"url(#c{width})\">{l}</text>"));
            return $"<g transform=\"translate({x},{y})\">{frame}</g><a xlink:href=\"https://old.example/\" target=\"_blank\"><g font-size=\"30\" transform=\"translate({x},{y})\">{text}</g></a>";
        }

        private static string Map(string left = "Left", string right = "Right", string branch = "Branch", params string[] wrapped)
        {
            if (wrapped.Length == 0) wrapped = new[] { "Two ", "lines" };
            var clips = string.Concat(new[] { 150, 300 }.Select(w =>
                $"<clipPath id=\"c{w}\"><path d=\"M0 0 L0 43 L{w} 43 L{w} 0 Z\" /></clipPath>"));
            return "<svg xmlns=\"http://www.w3.org/2000/svg\" xmlns:xlink=\"http://www.w3.org/1999/xlink\"><defs>" + clips + "</defs>"
                + Node(1000, 100, 300, "rect", "Root") + Node(1400, 100, 150, "rect", branch) + Node(1600, 60, 150, "line", right)
                + Node(1600, 140, 300, "line", wrapped) + Node(700, 100, 150, "line", left) + "</svg>";
        }

        private static XElement Label(XDocument doc, string text) => doc.Descendants(Svg + "g")
            .Single(g => g.Elements(Svg + "text").Any() && string.Concat(g.Elements(Svg + "text").Select(t => t.Value)) == text);

        private static XElement Frame(XElement label) => (label.Parent.Name == Svg + "a" ? label.Parent : label).ElementsBeforeSelf().Last();

        private static int ClipWidth(XDocument doc, XElement shape)
        {
            var id = ((string)shape.Attribute("clip-path"))[5..^1];
            var d = (string)doc.Descendants(Svg + "clipPath").Single(c => (string)c.Attribute("id") == id).Element(Svg + "path").Attribute("d");
            return int.Parse(d.Split(' ')[4][1..]);
        }

        private static (XDocument Doc, MindMapSvgBadgeReconciler.Outcome Outcome) Reconcile(string svg, List<IMindMapItem> items, string language = "en")
        {
            var doc = XDocument.Parse(svg);
            return (doc, MindMapSvgBadgeReconciler.Reconcile(doc, items, Svg, i => ((Fallacy)i).TextEn, language));
        }

        private static XDocument Content(string svg = null)
        {
            var doc = XDocument.Parse(svg ?? Map());
            foreach (var (text, id) in new[] { ("Root", "0"), ("Branch", "1"), ("Right", "2"), ("Two lines", "3"), ("Left", "4") })
                Label(doc, text == "Right" && svg != null && svg.Contains("Right (fr)") ? "Right (fr)" : text).SetAttributeValue("pk", id);
            return doc;
        }

        private static List<MindMapSvgBadgeReconciler.TitleChange> TitlePlan(XDocument doc, List<IMindMapItem> items)
            => MindMapSvgBadgeReconciler.PlanTitles(doc, items, Svg, i => ((Fallacy)i).TextEn);

        private static void Apply(XDocument doc, List<IMindMapItem> items, List<MindMapSvgBadgeReconciler.TitleChange> plan, string fileName = "test.svg")
            => MindMapSvgBadgeReconciler.ApplyTitles(doc, items, Svg, i => ((Fallacy)i).TextEn, plan, fileName);

        [Fact]
        public void ChangedTitles_ResizeBothSides_KeepBadgeAndMoveCrossLink()
        {
            var content = Content(Map(right: "Right (fr)").Replace("</svg>",
                "<g class=\"crosslink\" data-crosslink-source=\"1.1\"><path d=\"M1750 78 C1900 78 600 118 700 118\" /></g></svg>"));
            Label(content, "Right (fr)").SetAttributeValue("pk", "2");
            var links = new XDocument(content);
            foreach (var node in links.Descendants(Svg + "g")) node.SetAttributeValue("pk", null);
            var items = Items();
            ((Fallacy)items[2]).TextEn = "A longer right title";
            ((Fallacy)items[4]).TextEn = "A longer left title";
            var plan = TitlePlan(content, items);
            plan.Should().HaveCount(2);
            Apply(content, items, plan);
            Apply(links, items, plan);
            foreach (var doc in new[] { content, links })
            {
                var right = Label(doc, "A longer right title (fr)");
                var rightWidth = (int)Frame(right).Element(Svg + "line").Attribute("x2");
                rightWidth.Should().BeGreaterThan(150);
                ((string)right.Attribute("transform")).Should().Be("translate(1600,60)");
                var left = Label(doc, "A longer left title");
                var leftWidth = (int)Frame(left).Element(Svg + "line").Attribute("x2");
                leftWidth.Should().BeGreaterThan(150);
                ((string)left.Attribute("transform")).Should().Be($"translate({700 - (leftWidth - 150)},100)");
                ((string)doc.Descendants(Svg + "path").Single(p => ((string)p.Attribute("d") ?? "").StartsWith("M1750") == false && ((string)p.Attribute("d") ?? "").StartsWith("M") && p.Parent.Attribute("class")?.Value == "crosslink").Attribute("d"))
                    .Should().StartWith($"M{1600 + rightWidth} 78 C{1900 + rightWidth - 150} 78");
            }
        }

        [Fact]
        public void ChangedBranch_KeepsFrameAndCondenses()
        {
            var doc = Content();
            var items = Items();
            ((Fallacy)items[1]).TextEn = "A very long branch title that cannot fit";
            Apply(doc, items, TitlePlan(doc, items));
            var node = Label(doc, ((Fallacy)items[1]).TextEn);
            ((int)Frame(node).Element(Svg + "rect").Attribute("width")).Should().Be(150);
            ((double?)node.Element(Svg + "text").Attribute("textLength")).Should().Be(135);
        }

        [Fact]
        public void Homonyms_AreMatchedByOriginalPositionInBothMaps()
        {
            var doc = Content();
            Label(doc, "Left").Element(Svg + "text").Value = "Right";
            var links = new XDocument(doc);
            var items = Items();
            ((Fallacy)items[2]).TextEn = "New right";
            ((Fallacy)items[4]).TextEn = "New left";
            var plan = TitlePlan(doc, items);
            Apply(doc, items, plan);
            Apply(links, items, plan);
            foreach (var map in new[] { doc, links })
            {
                ((string)Label(map, "New right").Attribute("transform")).Should().Be("translate(1600,60)");
                ((string)Label(map, "New left").Attribute("transform")).Should().StartWith("translate(");
                ((int)Frame(Label(map, "New left")).Element(Svg + "line").Attribute("x2")).Should().NotBe(150);
            }
        }

        [Fact]
        public void UpToDateAndWrappedTitles_AreNotRewritten()
        {
            var doc = Content();
            var items = Items();
            TitlePlan(doc, items).Should().BeEmpty();
            ((Fallacy)items[3]).TextEn = "Changed wrapped title";
            var before = new XDocument(doc);
            var plan = TitlePlan(doc, items);
            plan.Should().ContainSingle();
            var fileName = Guid.NewGuid() + ".svg";
            Apply(doc, items, plan, fileName);
            XNode.DeepEquals(doc, before).Should().BeTrue();
            using var log = new StreamReader(new FileStream(Logger.LogFile, FileMode.Open, FileAccess.Read, FileShare.ReadWrite));
            log.ReadToEnd().Should().Contain($"Wrapped title for node 3 (1.2) left unchanged in {fileName}.");
        }

        [Fact]
        public void LabelsInLineWithTheCsv_LeaveTheDocumentUntouched()
        {
            var (doc, outcome) = Reconcile(Map(), Items());

            outcome.Rewritten.Should().Be(0);
            outcome.Unresolved.Should().BeEmpty();
            XNode.DeepEquals(doc, XDocument.Parse(Map())).Should().BeTrue();
        }

        [Fact]
        public void EmptiedNativeLink_OnARightLeaf_WidensTheFrameAwayFromTheParent()
        {
            var items = Items();
            ((Fallacy)items[2]).LinkEn = "";

            var (doc, outcome) = Reconcile(Map(), items);

            outcome.Rewritten.Should().Be(1);
            var label = Label(doc, "Right (fr)");
            ((string)label.Attribute("transform")).Should().Be("translate(1600,60)", "the edge of the parent ends on the left side of the frame");
            var line = Frame(label).Element(Svg + "line")!;
            var width = (int)line.Attribute("x2");
            width.Should().BeInRange(150 + 40, 150 + 60, "« (fr) » in Arial 30 is about 47 units wide");
            ClipWidth(doc, line).Should().Be(width, "a frame wider than its clipping path is cut");
            ClipWidth(doc, label.Element(Svg + "text")!).Should().Be(width);
            ClipWidth(doc, Frame(Label(doc, "Left")).Element(Svg + "line")!).Should().Be(150, "the shared clipping path belongs to the other frames too");
        }

        [Fact]
        public void EmptiedNativeLink_OnALeftLeaf_MovesTheNodeSoThatItsRightEdgeStays()
        {
            var items = Items();
            ((Fallacy)items[4]).LinkEn = "";

            var (doc, _) = Reconcile(Map(), items);

            var label = Label(doc, "Left (fr)");
            var frame = Frame(label);
            ((string)frame.Attribute("transform")).Should().Be((string)label.Attribute("transform"));
            var x = int.Parse(((string)label.Attribute("transform"))[10..^5]);
            x.Should().BeLessThan(700);
            (x + (int)frame.Element(Svg + "line").Attribute("x2")).Should().Be(700 + 150);
        }

        [Theory]
        [InlineData(4, "2", "1.1", "M{0} 118 C{1} 118 1900 78 1750 78", -1)]
        [InlineData(4, "1.1", "2", "M1750 78 C1900 78 {1} 118 {0} 118", -1)]
        [InlineData(2, "1.1", "2", "M{0} 78 C{1} 78 600 118 700 118", 1)]
        public void MovedFreeEdge_CarriesTheCrossLinksAttachedToIt(int item, string source, string target, string curve, int side)
        {
            var (edge, control) = side < 0 ? (700, 600) : (1750, 1900);
            var y = side < 0 ? 118 : 78;
            string Link(int x, int c) =>
                $"<g class=\"crosslink\" data-crosslink-source=\"{source}\" data-crosslink-target=\"{target}\"><path d=\"{string.Format(curve, x, c)}\" />"
                + $"<polygon points=\" {x} {y} {x - 10} {y + 5} {x - 10} {y - 5} {x} {y}\" /><polygon points=\" 1 2 3 4 5 6 1 2\" /></g>"
                + $"<g class=\"crosslink\" data-crosslink-source=\"0\" data-crosslink-target=\"1\"><path d=\"{string.Format(curve, edge, control)}\" /></g>";
            var items = Items();
            ((Fallacy)items[item]).LinkEn = "";

            var (doc, _) = Reconcile(Map().Replace("</svg>", Link(edge, control) + "</svg>"), items);

            var delta = (int)Frame(Label(doc, item == 4 ? "Left (fr)" : "Right (fr)")).Element(Svg + "line").Attribute("x2") - 150;
            delta.Should().BePositive();
            var expected = XElement.Parse("<svg xmlns=\"http://www.w3.org/2000/svg\">" + Link(edge + side * delta, control + side * delta) + "</svg>");
            doc.Root.Elements(Svg + "g").Where(g => (string)g.Attribute("class") == "crosslink").Select(g => g.ToString())
                .Should().Equal(expected.Elements().Select(g => g.ToString()), "the arrow must keep touching the frame, and the other links must not move");
        }

        [Fact]
        public void LinkGoneEverywhere_RemovesTheBadgeAndNarrowsTheFrame()
        {
            var items = Items();
            ((Fallacy)items[2]).LinkEn = "";
            ((Fallacy)items[2]).LinkFr = "";

            var (doc, outcome) = Reconcile(Map(right: "Right (fr)"), items);

            outcome.Rewritten.Should().Be(1);
            ((int)Frame(Label(doc, "Right")).Element(Svg + "line").Attribute("x2")).Should().BeLessThan(150);
        }

        [Fact]
        public void OneBadgeForAnother_OnlyChangesTheText()
        {
            var items = Items();
            ((Fallacy)items[2]).LinkEn = "";
            ((Fallacy)items[2]).LinkRu = "";

            var (doc, outcome) = Reconcile(Map(right: "Right (en)"), items);

            outcome.Rewritten.Should().Be(1);
            XNode.DeepEquals(doc, XDocument.Parse(Map(right: "Right (fr)"))).Should().BeTrue();
        }

        [Fact]
        public void NodeWithChildren_KeepsItsFrame_AndCondensesTheLabelOnlyWhenItOverflows()
        {
            var items = Items();
            ((Fallacy)items[1]).LinkEn = "";

            var (doc, _) = Reconcile(Map(), items);

            var label = Label(doc, "Branch (fr)");
            ((int)Frame(label).Element(Svg + "rect").Attribute("width")).Should().Be(150, "its children start right after the frame");
            ((double?)label.Element(Svg + "text").Attribute("textLength")).Should().Be(150 - 6 - 9);

            ((Fallacy)items[1]).LinkFr = "";
            var (shorter, _) = Reconcile(Map(branch: "Branch (fr)"), items);
            Label(shorter, "Branch").Element(Svg + "text").Attribute("textLength").Should().BeNull();
        }

        [Fact]
        public void WrappedLabel_LosesTheLineThatOnlyCarriedTheBadge()
        {
            var items = Items();
            ((Fallacy)items[3]).LinkEn = "";
            ((Fallacy)items[3]).LinkFr = "";

            var (doc, outcome) = Reconcile(Map(wrapped: new[] { "Two lines ", "(fr)" }), items);

            outcome.Rewritten.Should().Be(1);
            Label(doc, "Two lines").Elements(Svg + "text").Should().ContainSingle();
        }

        [Fact]
        public void StaleBadgeOnAHomonym_IsReportedAndLeftAlone()
        {
            var items = Items();
            ((Fallacy)items[4]).TextEn = "Right";
            ((Fallacy)items[4]).LinkEn = "";
            var map = Map(left: "Right");

            var (doc, outcome) = Reconcile(map, items);

            outcome.Rewritten.Should().Be(0);
            outcome.Unresolved.Should().Equal("Right");
            XNode.DeepEquals(doc, XDocument.Parse(map)).Should().BeTrue();
        }

        [Theory]
        [InlineData(false)]
        [InlineData(true)]
        public async Task LinksAndContentFiles_ReceiveTheAddressOfTheCsv(bool content)
        {
            var items = Items();
            ((Fallacy)items[2]).LinkEn = "";
            ((Fallacy)items[2]).LinkFr = "";
            ((Fallacy)items[4]).LinkEn = "";
            var path = Path.Combine(_directory, content ? "map.content.svg" : "map.links.svg");
            File.WriteAllText(path, Map(), Encoding.UTF8);
            var map = new FallacyMindMapDocumentConfig
            {
                TitleExpression = "{item.TextEn}",
                LinkExpression = "{item.LinkEnFallback}",
                SVGMaps = new List<SVGFreemindMap>
                {
                    new() { Enabled = true, DocumentName = "links.svg", WrapNodeByLink = true },
                    new() { Enabled = true, DocumentName = "content.svg", SetSVGNodeAttributes = true },
                },
            };

            var count = content
                ? await map.RegenerateInteractiveContentSvgAsync(items, path, new AssetConverterConfig(), "en")
                : map.RegenerateLinksSvg(items, path, "en");

            count.Should().Be(5);
            var doc = XDocument.Parse(File.ReadAllText(path));
            string Address(string label) => content
                ? (string)Label(doc, label).Attribute("link")
                : (string)Label(doc, label).Parent.Attribute(Xlink + "href");
            Address("Branch").Should().Be(En + "1");
            Address("Right").Should().BeEmpty("no language serves a link any more");
            Address("Left (fr)").Should().Be(Fr + "4", "the label announces the language of the page it opens");
        }

        // ─────────────────────────────────────────────────────────────────────────────────────
        // #2634 (P24-158, P24-169) — the two tests the counter-review of 24/12 found missing: the VALUE
        // of the frame offset (the title tests above only check that the frame moved), and the wiring
        // between the node commands and the retitling of both variants, Sophisms and Vertus alike.
        // Mutation protocol of the witnesses below (verified RED then restored before commit — backups by
        // file copy, never <c>git checkout --</c>): offset fixed to 1, halved, rounded down; the bold flag
        // dropped from the measure; <c>ApplyTitles</c> never called; the links twin, then the Virtue twin,
        // given no plan; the links map regenerated before the content map in <c>Program.Main</c>.
        // P24-169 added the mutants of the counter-review of 25/12: the links twin of the Fallacies map
        // on a clone, then on the clone of the cards map, then never regenerated, then on a cast, then
        // through <c>?.</c>; the offset one unit too wide; the two widths of the meter off by one unit.
        // ─────────────────────────────────────────────────────────────────────────────────────

        private const int LabelX = 6;      // where every label of the fixture starts
        private const int RightMargin = 9; // the room FreeMind leaves after its label

        /// <summary>
        /// How much room Arial — « Dialog » in a FreeMind export — gives a label. The recipe is written out
        /// here, apart from the meter of <see cref="MindMapSvgBadgeReconciler"/>: the frame is judged against
        /// the recipe, not against the meter under test, so a meter that drifted (another font, the bold flag
        /// or the font size dropped from the measure) is seen here instead of agreed with.
        /// </summary>
        private static double ArialWidth(string text, double fontSize, bool bold)
        {
            using var font = new System.Drawing.Font("Arial", 1000, bold ? System.Drawing.FontStyle.Bold : System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Pixel);
            using var bitmap = new System.Drawing.Bitmap(1, 1);
            using var graphics = System.Drawing.Graphics.FromImage(bitmap);
            using var format = (System.Drawing.StringFormat)System.Drawing.StringFormat.GenericTypographic.Clone();
            format.FormatFlags |= System.Drawing.StringFormatFlags.MeasureTrailingSpaces | System.Drawing.StringFormatFlags.NoWrap;
            return graphics.MeasureString(text, font, System.Drawing.PointF.Empty, format).Width * fontSize / 1000;
        }

        /// <summary>
        /// Two widths of Arial, in SVG units, at the font size of a FreeMind export (30):
        /// « Right (fr) » and « A longer right title (fr) », the two labels of the witness below. They pin the
        /// meter of this class to an image. Without them, a drift common to this meter and to the meter of
        /// production — the metrics of the font of the image, its GDI+, a substituted font — would move every
        /// frame width at once, and the test would follow it silently. The values are the ones GDI+ gives for
        /// Arial 10.0.0.0 on a Windows image; the tolerance (half a unit, a sixtieth of the em) covers the
        /// rounding that separates two images shipping the same Arial, and the job <c>build</c> of the
        /// <c>Build</c> workflow (<c>windows-latest</c>) is where the image of the repository asserts them: a
        /// drift of the font metrics is then read here, instead of being agreed with by both sides at once. The
        /// smallest change that matters — the weight, the size, the font itself — moves a width by more than
        /// three units.
        /// </summary>
        private const double WidthOfRightAt30 = 116.6748046875;
        private const double WidthOfLongerRightAt30 = 280.0927734375;

        /// <summary>
        /// The meter of this class is a copy, line for line, of the meter of production. These two widths, pinned
        /// by the constants above, are what tells the two apart: on the image that runs this test — the CI image
        /// included — a drift of the font metrics is seen here, instead of being agreed with by both sides at
        /// once. The image that does not give them within half a unit fails here and says so.
        /// </summary>
        [Fact]
        public void Meter_GivesTheTwoPinnedWidthsOfArial()
        {
            ArialWidth("Right (fr)", 30, false).Should().BeApproximately(WidthOfRightAt30, 0.5,
                "the metrics of Arial of the image running this test: « Right (fr) » at 30");
            ArialWidth("A longer right title (fr)", 30, false).Should().BeApproximately(WidthOfLongerRightAt30, 0.5,
                "the metrics of Arial of the image running this test: « A longer right title (fr) » at 30");
        }

        /// <summary>A root and one leaf at <paramref name="x"/>, its frame <paramref name="width"/> wide and cut by a clipping path of its own.</summary>
        private static string LeafMap(int x, int width, string label) =>
            "<svg xmlns=\"http://www.w3.org/2000/svg\" xmlns:xlink=\"http://www.w3.org/1999/xlink\"><defs>"
            + "<clipPath id=\"c300\"><path d=\"M0 0 L0 43 L300 43 L300 0 Z\" /></clipPath>"
            + $"<clipPath id=\"cLeaf\"><path d=\"M0 0 L0 43 L{width} 43 L{width} 0 Z\" /></clipPath></defs>"
            + Node(1000, 100, 300, "rect", "Root") + Node(x, 100, width, "line", label).Replace($"url(#c{width})", "url(#cLeaf)") + "</svg>";

        /// <summary>
        /// The value of the frame offset. The quantity judged is the one <c>CondenseIfOverflowing</c> computes:
        /// the room of a label, frame width − x − the 9 units FreeMind leaves after it. What is left of that
        /// room once the new label is drawn must be what was left with the old one — never less (the offset is
        /// rounded up), and never more than what the two roundings can add, that is less than one unit.
        /// </summary>
        [Theory]
        // Font size, bold, width of the original frame (0 = fitted to its old label), leaf on the left half, new title shorter
        [InlineData(30, false, 0, false, false)]
        [InlineData(30, true, 0, false, false)]
        [InlineData(30, true, 0, false, true)]
        [InlineData(30, true, 0, true, false)]
        [InlineData(30, false, 150, false, false)]
        [InlineData(30, true, 150, false, false)]
        [InlineData(23, true, 150, false, false)]
        [InlineData(23, false, 0, true, true)]
        public void ChangedLeafTitle_TheFrameGivesTheNewLabelTheRoomItGaveTheOldOne(double fontSize, bool bold, int frame, bool onTheLeft, bool shorter)
        {
            new System.Drawing.Font("Arial", 12).Name.Should().Be("Arial", "the frames of a FreeMind export are drawn in Arial: without that font no width here means anything");
            var oldLabel = (shorter ? "A longer right title" : "Right") + " (fr)";
            var newLabel = (shorter ? "Right" : "A longer right title") + " (fr)";
            var leafX = onTheLeft ? 700 : 1400;
            var oldWidth = frame != 0 ? frame : LabelX + RightMargin + (int)Math.Ceiling(ArialWidth(oldLabel, fontSize, bold));
            var doc = XDocument.Parse(LeafMap(leafX, oldWidth, oldLabel));
            Label(doc, "Root").SetAttributeValue("pk", "0");
            var leaf = Label(doc, oldLabel);
            leaf.SetAttributeValue("pk", "2");
            leaf.Attribute("font-size").Value = fontSize.ToString(CultureInfo.InvariantCulture);
            if (bold) leaf.SetAttributeValue("font-weight", "bold");
            var items = Items();
            ((Fallacy)items[2]).TextEn = shorter ? "Right" : "A longer right title";
            ((Fallacy)items[2]).LinkEn = "";
            var plan = TitlePlan(doc, items);
            plan.Should().ContainSingle("the leaf carries a title the CSV no longer has");
            var spareBefore = oldWidth - LabelX - RightMargin - ArialWidth(oldLabel, fontSize, bold);

            Apply(doc, items, plan);

            var label = Label(doc, newLabel);
            var line = Frame(label).Element(Svg + "line");
            var width = (int)line.Attribute("x2");
            ClipWidth(doc, line).Should().Be(width, "a frame wider than its clipping path is cut");
            ClipWidth(doc, label.Element(Svg + "text")).Should().Be(width);
            var spare = width - LabelX - RightMargin - ArialWidth(newLabel, fontSize, bold);
            spare.Should().BeGreaterThanOrEqualTo(spareBefore,
                "the frame must give the new label at least the room it gave the old one: its offset is the width the label gained, rounded up");
            spare.Should().BeLessThan(spareBefore + 1,
                "the frame must move by that width and by nothing else: the offset is the width the label gained, rounded up — a frame one unit wider would leave the label one unit more room than it had");
            if (shorter) width.Should().BeLessThan(oldWidth, "a shorter title narrows its frame");
            else width.Should().BeGreaterThan(oldWidth, "a longer title widens its frame");
            if (onTheLeft)
                (int.Parse(((string)label.Attribute("transform"))[10..^5]) + width).Should().Be(700 + oldWidth,
                    "on the left half of the map the frame grows away from the parent: its right edge stays");
        }

        /// <summary>A map localized the way the node commands localize it: every entry of the configuration, for one language.</summary>
        private static T Localized<T>(T map, string language)
        {
            foreach (var localization in new AssetConverterConfig().LocalizationConfig.MindMapLocalization)
                localization.DoReflectionTranslate(map, language);
            return map;
        }

        /// <summary>
        /// Both variants of a map whose « Right » node no longer carries the title of the CSV, in the shape they are
        /// committed (<c>Fallacies_ru.content.svg</c>: bare nodes with their <c>pk</c>; <c>Fallacies_ru.links.svg</c>:
        /// the same nodes inside their <c>&lt;a&gt;</c>, no <c>pk</c>). The HTML wrappers are left out: a variant built
        /// here declares none, and the wrappers are not what these witnesses are about.
        /// </summary>
        private (string Content, string Links) WriteStaleMap(string corpus)
        {
            var content = Path.Combine(_directory, corpus + ".content.svg");
            var links = Path.Combine(_directory, corpus + ".links.svg");
            const string anchor = "<a xlink:href=\"https://old.example/\" target=\"_blank\">";
            var linksSvg = Map();
            File.WriteAllText(content, Content(linksSvg.Replace(anchor, "").Replace("</a>", "")).ToString(), Encoding.UTF8);
            File.WriteAllText(links, linksSvg, Encoding.UTF8);
            return (content, links);
        }

        private static List<SVGFreemindMap> BothVariants() => new()
        {
            new() { Enabled = true, DocumentName = "links.svg", WrapNodeByLink = true },
            new() { Enabled = true, DocumentName = "content.svg", SetSVGNodeAttributes = true },
        };

        private static void BothVariantsCarryTheNewTitle((string Content, string Links) paths)
        {
            foreach (var (variant, path) in new[] { ("content.svg", paths.Content), ("links.svg", paths.Links) })
            {
                var doc = XDocument.Parse(File.ReadAllText(path));
                doc.Descendants(Svg + "g").Where(g => g.Elements(Svg + "text").Any()).Select(g => MindMapSvgItemPairing.SvgNodeText(g, Svg))
                    .Should().Contain("A longer right title").And.NotContain("Right",
                        "{0} must carry the title the CSV has: its wrapper serves this very text", variant);
                ((int)Frame(Label(doc, "A longer right title")).Element(Svg + "line").Attribute("x2"))
                    .Should().BeGreaterThan(150, "{0}: the longer title needs a wider frame", variant);
            }
        }

        private static List<IMindMapItem> VirtueItems() => new()
        {
            new Virtue { Pk = "0", Path = "0", Depth = 0, FamilyFr = "Famille", TitleEn = "Root", LinkFr = Fr + "0", LinkEn = En + "0" },
            new Virtue { Pk = "1", Path = "1", Depth = 1, FamilyFr = "Famille", TitleEn = "Branch", LinkFr = Fr + "1", LinkEn = En + "1" },
            new Virtue { Pk = "2", Path = "1.1", Depth = 2, FamilyFr = "Famille", TitleEn = "Right", LinkFr = Fr + "2", LinkEn = En + "2" },
            new Virtue { Pk = "3", Path = "1.2", Depth = 2, FamilyFr = "Famille", TitleEn = "Two lines", LinkFr = Fr + "3", LinkEn = En + "3" },
            new Virtue { Pk = "4", Path = "2", Depth = 1, FamilyFr = "Famille", TitleEn = "Left", LinkFr = Fr + "4", LinkEn = En + "4" },
        };

        /// <summary>
        /// The two configuration methods the <c>--regen-fallacy-mindmap-nodes</c> command calls, in the order it
        /// calls them: this test does not run the command (a run of <c>Program.Main</c> on the committed maps
        /// cannot be executed here) — the wiring of the command itself is the source contract below.
        /// </summary>
        [Fact]
        public async Task FallacyConfigMethods_CarriesAChangedTitleIntoBothSvgVariants()
        {
            var items = Items();
            ((Fallacy)items[2]).TextEn = "A longer right title";
            var paths = WriteStaleMap("fallacy");
            var map = Localized(new FallacyMindMapDocumentConfig { SVGMaps = BothVariants() }, "en");
            map.TitleFunc(items[2]).Should().Be("A longer right title", "premise: the localized map reads the title the CSV now has");

            // The order of --regen-fallacy-mindmap-nodes: the content map makes the plan of the retitling, the links twin follows it.
            var nodes = await map.RegenerateInteractiveContentSvgAsync(items, paths.Content, new AssetConverterConfig(), "en");
            var linked = map.RegenerateLinksSvg(items, paths.Links, "en");

            nodes.Should().Be(5, "every node of the content map stays a node");
            linked.Should().Be(5, "every node of the links map stays a link");
            BothVariantsCarryTheNewTitle(paths);
        }

        /// <summary>
        /// The two configuration methods the <c>--regen-virtue-mindmap-nodes</c> command calls, in the order it
        /// calls them: this test does not run the command (a run of <c>Program.Main</c> on the committed maps
        /// cannot be executed here) — the wiring of the command itself is the source contract below.
        /// </summary>
        [Fact]
        public async Task VirtueConfigMethods_CarriesAChangedTitleIntoBothSvgVariants()
        {
            var items = VirtueItems();
            ((Virtue)items[2]).TitleEn = "A longer right title";
            var paths = WriteStaleMap("virtue");
            var map = Localized(new VirtueMindMapDocumentConfig { SVGMaps = BothVariants() }, "en");
            map.TitleFunc(items[2]).Should().Be("A longer right title", "premise: the localized map reads the title the CSV now has");

            // The order of --regen-virtue-mindmap-nodes, twin of the Fallacy command.
            var nodes = await map.RegenerateInteractiveContentSvgAsync(items, paths.Content, new AssetConverterConfig(), "en");
            var linked = map.RegenerateLinksSvg(items, paths.Links, "en");

            nodes.Should().Be(5, "every node of the content map stays a node");
            linked.Should().Be(5, "every node of the links map stays a link");
            BothVariantsCarryTheNewTitle(paths);
        }

        /// <summary>
        /// A source contract, in the form of <see cref="CommandLineVocabularyContractTests"/>: a run of
        /// <c>Program.Main</c> on the committed maps cannot be executed here. The plan of the retitling is kept by
        /// the map that regenerated the content variant; the links twin, which carries no <c>pk</c>, is retitled
        /// from that plan — so it must come after, on the very map whose content was regenerated, once per map.
        /// A twin called on anything else — the clone of a map, a cast, a conditional access — carries no plan at
        /// all, and the map it regenerates keeps the stale title.
        /// <para><b>Limits of a contract on the source text</b> (P24-170, counter-review of 25/12 on #2738): the
        /// reader does not follow assignments — a map reassigned to a fresh clone between its content and its twin
        /// stays green (N3); it does not follow branches — a twin call written in a branch that is never taken, or
        /// under <c>#if false</c>, stays green (N4); a call written inside a string literal is counted. The comments
        /// are blanked before the calls are read: <see cref="WithoutComments"/>.</para>
        /// <para><b>The three forms of string the reader does not know</b> (P24-174, re-read of #2743): it knows
        /// the verbatim string and the ordinary one, and nothing else.
        /// <list type="bullet">
        /// <item><b>the interpolated string</b> — <c>$"…"</c>, the form <c>Program.cs</c> writes the path of a
        /// links map in — is read like an ordinary string: a call written in its text is counted, and a call
        /// written in a hole — a real call, evaluated at run time — is indistinguishable from that text;</item>
        /// <item><b>the character literal</b> — <c>'x'</c> — is not recognised: a literal holding a double quote
        /// opens a "string" that runs to the next quote, so a comment it crosses is no longer blanked, and the
        /// call it holds is counted — the reader counts a call that the comment would have hidden;</item>
        /// <item><b>the raw string</b> — <c>"""…"""</c> — is not recognised either: its content is read as code,
        /// so a call inside it is counted and a line of it that begins with <c>//</c> is blanked as a comment —
        /// the opposite of what an ordinary string would do.</item>
        /// </list>
        /// Each of them is pinned by a row of <see cref="Calls_reads_the_code_not_its_comments"/>.</para>
        /// </summary>
        [Theory]
        [InlineData("--regen-fallacy-mindmap-nodes")]
        [InlineData("--regen-virtue-mindmap-nodes")]
        public void NodeCommand_RegeneratesTheContentMapBeforeItsLinksTwin_OnTheSameMap(string command)
        {
            var program = File.ReadAllText(Path.Combine(TestRepoRoot.Find(), "Generation", "Converters", "Argumentum.AssetConverter", "Program.cs"));
            var start = program.IndexOf($"args[0].Equals(\"{command}\"", StringComparison.Ordinal);
            start.Should().BeGreaterOrEqualTo(0, "{0} is dispatched by Program.Main", command);
            var dispatch = program.Substring(start);
            var next = dispatch.IndexOf("else if (args[0].Equals(", StringComparison.Ordinal);
            var block = next < 0 ? dispatch : dispatch[..next];

            var contents = Calls(block, "RegenerateInteractiveContentSvgAsync");
            var twins = Calls(block, "RegenerateLinksSvg");

            contents.Rejected.Should().BeEmpty(
                "{0}: the content map is regenerated on « {1} » — not a plain name: the plan of the retitling would sit on a map the command never names",
                command, string.Join(", ", contents.Rejected));
            twins.Rejected.Should().BeEmpty(
                "{0}: the links twin is regenerated on « {1} » — not a plain name: a clone, a cast or a conditional access carries no plan of retitling, and the map it regenerates keeps the stale title",
                command, string.Join(", ", twins.Rejected));
            twins.Plain.Should().NotBeEmpty("{0} regenerates the links twin as well as the content map", command);
            twins.Plain.Select(call => call.Receiver).OrderBy(receiver => receiver, StringComparer.Ordinal)
                .Should().Equal(contents.Plain.Select(call => call.Receiver).OrderBy(receiver => receiver, StringComparer.Ordinal),
                    "{0}: the maps whose links are regenerated are the maps whose content was regenerated, as many times as the other",
                    command);

            var ranks = new Dictionary<string, int>();
            foreach (var twin in twins.Plain)
            {
                var rank = ranks.TryGetValue(twin.Receiver, out var seen) ? seen : 0;
                ranks[twin.Receiver] = rank + 1;
                var planned = contents.Plain.Where(call => call.Receiver == twin.Receiver).Skip(rank).ToList();
                planned.Should().HaveCount(1,
                    "{0}: {1} is regenerated as a links twin {2} time(s) but as a content map fewer times",
                    command, twin.Receiver, rank + 1);
                planned[0].Index.Should().BeLessThan(twin.Index,
                    "{0}: the links map {1} is retitled from the plan made while regenerating its content — before, or on another map, it keeps the stale title",
                    command, twin.Receiver);
            }
        }

        /// <summary>
        /// The calls of <paramref name="method"/> in a block of C#, with the plain name each one is made on. Every
        /// occurrence is counted: a call made on anything else — the result of a clone, a cast, a conditional
        /// access — has no plain name, and is reported apart instead of quietly disappearing from the list.
        /// The block is read without its comments: <see cref="WithoutComments"/>.
        /// </summary>
        private static (List<(string Receiver, int Index)> Plain, List<string> Rejected) Calls(string block, string method)
        {
            var plain = new List<(string, int)>();
            var rejected = new List<string>();
            var code = WithoutComments(block);
            foreach (Match call in Regex.Matches(code, $@"\b{method}\s*\("))
            {
                var before = code[..call.Index];
                var receiver = Regex.Match(before, @"(?:^|[^\w.?)\]])\s*([A-Za-z_]\w*)\s*\.\s*$");
                if (receiver.Success)
                    plain.Add((receiver.Groups[1].Value, call.Index));
                else
                    rejected.Add(Expression(before));
            }
            return (plain, rejected);
        }

        /// <summary>The expression a call is made on, as far as it can be read backwards from the dot.</summary>
        private static string Expression(string before)
        {
            var expression = Regex.Match(before, @"[\w?.()\[\]]+$");
            return expression.Success ? expression.Value : before.TrimEnd();
        }

        /// <summary>
        /// P24-170: the block with its comments blanked — block comments and comments of end of line — every other
        /// character kept where it is, so that the order of the calls is the order of the text. The reader used to
        /// drop only the lines that BEGIN with « // »: a call left in any other comment — a block comment on the
        /// line of the call, a comment at the end of the line — was read as a call (N1, N2 and N5 of the
        /// counter-review of 25/12 on this contract, #2738). A string literal is kept as it is: a call written
        /// inside a string is counted — one of the limits pinned by <see cref="Calls_reads_the_code_not_its_comments"/>.
        /// </summary>
        private static string WithoutComments(string code) =>
            CommentOrString.Replace(code, match => match.Value.StartsWith("/", StringComparison.Ordinal)
                ? Regex.Replace(match.Value, @"[^\r\n]", " ")
                : match.Value);

        /// <summary>
        /// P24-170: the reader of the calls reads the code, not its comments. A twin whose call was left in a
        /// comment is a twin that is no longer called, and must read as absent: a block comment on the line of the
        /// call, a block comment on its own line or over two lines, a comment at the end of the line (N1, N2 and
        /// N5 of the counter-review of 25/12 on this contract, #2738). The « // » of an address and the « /* » of a
        /// verbatim string open no comment. The last three rows pin limits: a call written inside a string literal,
        /// under <c>#if false</c>, or after a reassignment of its receiver is counted — the reader reads text, it
        /// does not execute it.
        /// <para>P24-174: the five last rows pin the three forms of string the reader does not know — the
        /// interpolated string, the character literal and the raw string. Two of them are read as the code they are
        /// not (a call in a comment is counted, a call in a raw string is counted), one is read as a comment it is
        /// not (a line of a raw string that begins with « // » is blanked). The reader reads text, it does not
        /// execute it — and it does not know C# either.</para>
        /// </summary>
        [Theory]
        [InlineData("lang, /* map.RegenerateLinksSvg(items, path, lang) */ path => 0);", 0, 0)]
        [InlineData("lang, path => 0); // map.RegenerateLinksSvg(items, path, lang)", 0, 0)]
        [InlineData("lang, path => 0);\r\n/* map.RegenerateLinksSvg(items, path, lang) */", 0, 0)]
        [InlineData("lang, /* map.RegenerateLinksSvg(items, path,\r\n path, lang) */ path => 0);", 0, 0)]
        [InlineData("lang, path => 0);\r\n/// map.RegenerateLinksSvg(items, path, lang)", 0, 0)]
        [InlineData("Logger.Log(\"https://example.invalid/a//b\"); map.RegenerateLinksSvg(items, path, lang);", 1, 0)]
        [InlineData("Logger.Log(\"https://example.invalid/a//b\"); ((MindMap)map).RegenerateLinksSvg(items, path, lang);", 0, 1)]
        [InlineData("Logger.Log(@\"/* not a comment */\"); map.RegenerateLinksSvg(items, path, lang);", 1, 0)]
        [InlineData("Logger.Log(\"map.RegenerateLinksSvg(items, path, lang)\");", 1, 0)]
        [InlineData("#if false\r\nmap.RegenerateLinksSvg(items, path, lang);\r\n#endif", 1, 0)]
        [InlineData("map = map.CloneMindMap(); map.RegenerateLinksSvg(items, path, lang);", 1, 0)]
        // P24-174 : les trois formes de string que le lecteur ne connait pas. Une chaine interpolee est lue
        // comme une chaine ordinaire (le trou et le texte sont indiscernables) ; un litteral caractere qui porte
        // un guillemet double ouvre une « chaine » qui court jusqu'au guillemet suivant — le commentaire qu'elle
        // traverse n'est plus vide, et l'appel qu'il porte est compte ; une chaine brute est lue comme du code.
        [InlineData("$\"{map.RegenerateLinksSvg(items, path, lang)}\"", 1, 0)]
        [InlineData("$\"map.RegenerateLinksSvg(items, path, lang)\"", 1, 0)]
        [InlineData("var c = '\"'; // map.RegenerateLinksSvg(items, path, lang); var s = \"x\";", 1, 0)]
        [InlineData("var c = 'x'; // map.RegenerateLinksSvg(items, path, lang); var s = \"y\";", 0, 0)]
        [InlineData("var s = \"\"\"\r\nmap.RegenerateLinksSvg(items, path, lang);\r\n\"\"\";", 1, 0)]
        [InlineData("var s = \"\"\"\r\n// map.RegenerateLinksSvg(items, path, lang)\r\n\"\"\";", 0, 0)]
        public void Calls_reads_the_code_not_its_comments(string code, int plain, int rejected)
        {
            var calls = Calls(code, "RegenerateLinksSvg");
            calls.Plain.Should().HaveCount(plain, "the calls are read in the code, not in its comments");
            calls.Rejected.Should().HaveCount(rejected, "a call made on anything but a plain name is reported apart, comments or not");
        }
    }
}
