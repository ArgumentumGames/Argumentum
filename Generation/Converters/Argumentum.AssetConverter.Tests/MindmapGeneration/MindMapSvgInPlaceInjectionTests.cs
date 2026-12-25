#nullable disable

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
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
    /// </summary>
    public sealed class MindMapSvgInPlaceInjectionTests : IDisposable
    {
        private static readonly XNamespace Svg = "http://www.w3.org/2000/svg";
        private static readonly XNamespace Xlink = "http://www.w3.org/1999/xlink";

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
    }
}
