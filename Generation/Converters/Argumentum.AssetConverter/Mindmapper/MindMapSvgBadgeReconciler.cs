using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.Linq;
using System.Text.RegularExpressions;
using System.Xml.Linq;

using Argumentum.AssetConverter.Entities;

namespace Argumentum.AssetConverter.Mindmapper
{
	/// <summary>
	/// #2455 (P23-105) — brings the link-fallback badge of a committed SVG back in line with the CSV.
	///
	/// A node label is the title followed by the badge of <see cref="MindMapLinkBadge"/>: repairing or
	/// emptying a <c>link_*</c> cell can therefore change a LABEL, not only an address. Re-injecting the
	/// address alone would leave « (fr) » on a node that now opens an English page. This pass rewrites the
	/// badge and adjusts the frame of the node, whose geometry only depends on the text it holds:
	/// <list type="bullet">
	/// <item>single-line leaf: the frame grows or shrinks by the width of the badge, away from the parent,
	/// and the cross links attached to that free edge follow it;</item>
	/// <item>otherwise (children on that side, or wrapped label): the frame is kept, and the line is
	/// condensed with <c>textLength</c> only if the badge no longer fits.</item>
	/// </list>
	/// Single-line title changes use the same frame geometry; tree and wrapped-title changes require FreeMind.
	/// </summary>
	internal static class MindMapSvgBadgeReconciler
	{
		private const double RightMargin = 9; // measured on the FreeMind frames (Dialog = Arial)

		private static readonly string[] KnownBadges = { "", " (en)", " (fr)" };

		private static readonly Regex ClipPathData =
			new(@"^M0 0 L0 (?<h>\d+) L(?<w>\d+) \k<h> L\k<w> 0 Z$", RegexOptions.Compiled);

		private static readonly Regex Translation =
			new(@"^translate\((?<x>-?[\d.]+),(?<y>-?[\d.]+)\)$", RegexOptions.Compiled);

		/// <summary>The curve of a cross link: start, two control points, end.</summary>
		private static readonly Regex CrossLinkCurve =
			new(@"^M(?<n>-?[\d.]+) (?<n>-?[\d.]+) C(?<n>-?[\d.]+) (?<n>-?[\d.]+) (?<n>-?[\d.]+) (?<n>-?[\d.]+) (?<n>-?[\d.]+) (?<n>-?[\d.]+)$", RegexOptions.Compiled);

		private static readonly Regex ClipReference = new(@"^url\(#(?<id>[^)]+)\)$", RegexOptions.Compiled);

		/// <summary>Number of labels rewritten, and titles left stale because several nodes bear them.</summary>
		internal readonly record struct Outcome(int Rewritten, IReadOnlyList<string> Unresolved);

		public static Outcome Reconcile(XDocument svgDoc, IList<IMindMapItem> items, XNamespace svgNamespace,
			Func<IMindMapItem, string> titleFunc, string language)
		{
			var writtenFunc = MindMapSvgItemPairing.WrittenNodeTextFunc(titleFunc, language);
			if (writtenFunc == null)
				return new Outcome(0, Array.Empty<string>());

			var nodesByText = svgDoc.Descendants(svgNamespace + "g")
				.Where(g => g.Elements(svgNamespace + "text").Any())
				.ToLookup(g => MindMapSvgItemPairing.SvgNodeText(g, svgNamespace), StringComparer.Ordinal);

			var rootNode = items.Where(i => i.Depth == 0).SelectMany(i => nodesByText[titleFunc(i) ?? ""]).FirstOrDefault();
			var rewritten = 0;
			var unresolved = new List<string>();

			foreach (var homonyms in items.Where(i => !string.IsNullOrEmpty(titleFunc(i))).GroupBy(titleFunc, StringComparer.Ordinal))
			{
				var nodes = KnownBadges.SelectMany(badge => nodesByText[homonyms.Key + badge]
					.Select(node => (Node: node, Badge: badge))).ToList();
				var expected = homonyms.Select(i => writtenFunc(i)).OrderBy(t => t, StringComparer.Ordinal);
				var actual = nodes.Select(n => homonyms.Key + n.Badge).OrderBy(t => t, StringComparer.Ordinal);
				if (nodes.Count == 0 || expected.SequenceEqual(actual, StringComparer.Ordinal))
					continue; // absent node: reported by the pairing itself

				if (nodes.Count != 1 || homonyms.Count() != 1)
				{
					// Which of the homonyms carries the stale badge cannot be told from the text.
					unresolved.Add(homonyms.Key);
					continue;
				}

				var item = homonyms.Single();
				RewriteBadge(nodes[0].Node, item, nodes[0].Badge, MindMapLinkBadge.GetBadge(item, language),
					IsLeaf(item, items), rootNode, svgNamespace);
				rewritten++;
			}

			return new Outcome(rewritten, unresolved);
		}

		internal sealed record TitleChange(string Transform, string OldText, IMindMapItem Item, string NewTitle, string Badge);

		internal static List<TitleChange> PlanTitles(XDocument content, IList<IMindMapItem> items,
			XNamespace ns, Func<IMindMapItem, string> titleFunc)
		{
			var byId = items.Where(i => !string.IsNullOrEmpty(i.Pk)).ToDictionary(i => i.Pk, StringComparer.Ordinal);
			var plan = new List<TitleChange>();
			foreach (var node in content.Descendants(ns + "g").Where(g => g.Elements(ns + "text").Any()))
			{
				var id = (string)node.Attribute("pk");
				if (id == null || !byId.TryGetValue(id, out var item)) continue;
				var text = MindMapSvgItemPairing.SvgNodeText(node, ns);
				var title = titleFunc(item) ?? "";
				if (KnownBadges.Any(b => text == title + b)) continue;
				var badge = KnownBadges.Skip(1).FirstOrDefault(b => text.EndsWith(b, StringComparison.Ordinal)) ?? "";
				plan.Add(new TitleChange((string)node.Attribute("transform"), text, item, title, badge));
			}
			return plan;
		}

		internal static void ApplyTitles(XDocument doc, IList<IMindMapItem> items, XNamespace ns,
			Func<IMindMapItem, string> titleFunc, IReadOnlyList<TitleChange> plan, string fileName)
		{
			var nodes = doc.Descendants(ns + "g").Where(g => g.Elements(ns + "text").Any()).ToList();
			var rootItem = items.FirstOrDefault(i => i.Depth == 0);
			var rootText = rootItem == null ? null : plan.FirstOrDefault(p => p.Item == rootItem)?.OldText ?? titleFunc(rootItem);
			var root = nodes.FirstOrDefault(g => MindMapSvgItemPairing.SvgNodeText(g, ns) == rootText);
			foreach (var change in plan)
			{
				var matches = nodes.Where(n => (string)n.Attribute("transform") == change.Transform
					&& MindMapSvgItemPairing.SvgNodeText(n, ns) == change.OldText).ToList();
				if (matches.Count != 1)
				{
					Logger.LogProblem($"Title node {change.Item.Pk} ({change.Item.Path}) not uniquely found in {fileName}.");
					continue;
				}
				var node = matches[0];
				var lines = node.Elements(ns + "text").ToList();
				if (lines.Count != 1)
				{
					Logger.LogProblem($"Wrapped title for node {change.Item.Pk} ({change.Item.Path}) left unchanged in {fileName}.");
					continue;
				}
				var text = lines[0];
				var bold = (string)node.Attribute("font-weight") == "bold";
				var fontSize = ParseNumber((string)node.Attribute("font-size"));
				var replacement = change.NewTitle + change.Badge;
				var delta = (int)Math.Ceiling(MeasureText(replacement, fontSize, bold) - MeasureText(change.OldText, fontSize, bold));
				text.Value = replacement;
				if (IsLeaf(change.Item, items) && root != null && TryResizeFrame(node, change.Item.Path, text, delta, root, ns)) continue;
				CondenseIfOverflowing(text, fontSize, bold, doc, ns);
			}
		}

		private static bool IsLeaf(IMindMapItem item, IEnumerable<IMindMapItem> items)
			=> !items.Any(i => i.Path != null && i.Path.StartsWith(item.Path + ".", StringComparison.Ordinal));

		private static void RewriteBadge(XElement node, IMindMapItem item, string oldBadge, string newBadge,
			bool isLeaf, XElement rootNode, XNamespace svgNamespace)
		{
			var lines = node.Elements(svgNamespace + "text").ToList();
			var singleLine = lines.Count == 1;
			var last = lines[^1];

			// A badge wrapped alone on its line has lost its leading space to the previous one.
			var kept = last.Value.EndsWith(oldBadge, StringComparison.Ordinal)
				? last.Value[..^oldBadge.Length]
				: last.Value[..^oldBadge.TrimStart().Length];
			if (kept.Length == 0 && newBadge.Length == 0 && !singleLine)
			{
				last.Remove();
				lines[^2].Value = lines[^2].Value.TrimEnd();
				return;
			}
			last.Value = kept.Length == 0 ? newBadge.TrimStart() : kept + newBadge;

			if (oldBadge.Length > 0 && newBadge.Length > 0)
				return; // « (en) » and « (fr) » take the same room

			var bold = (string)node.Attribute("font-weight") == "bold";
			var fontSize = ParseNumber((string)node.Attribute("font-size"));
			if (singleLine && isLeaf && rootNode != null
				&& TryResizeFrame(node, item.Path, last, Math.Sign(newBadge.Length - oldBadge.Length)
					* (int)Math.Ceiling(MeasureText(newBadge + oldBadge, fontSize, bold)), rootNode, svgNamespace))
				return;

			CondenseIfOverflowing(last, fontSize, bold, node.Document, svgNamespace);
		}

		/// <summary>
		/// Widens (or narrows) the frame drawn just before the node: <c>rect</c> of a bubble or underline
		/// of a fork, plus the clipping path shared by the three groups. On the left half of the map the
		/// node also moves, so that the edge coming from its parent still ends on the frame.
		/// </summary>
		private static bool TryResizeFrame(XElement node, string itemPath, XElement text, int delta, XElement rootNode, XNamespace svgNamespace)
		{
			var clip = FindClipPath(text, svgNamespace);
			var transform = (string)node.Attribute("transform");
			var position = Translation.Match(transform ?? "");
			var rootPosition = Translation.Match((string)rootNode.Attribute("transform") ?? "");
			if (clip == null || !position.Success || !rootPosition.Success)
				return false;

			// In a links.svg the node sits inside its <a>: the frame precedes the <a>.
			var container = node.Parent?.Name.LocalName == "a" ? node.Parent : node;
			var groups = container.ElementsBeforeSelf().Reverse()
				.TakeWhile(g => g.Name == svgNamespace + "g" && (string)g.Attribute("transform") == transform)
				.Append(node).ToList();

			var clipReference = $"url(#{EnsureClipPath(clip.Value.Element, clip.Value.Width + delta, clip.Value.Height, svgNamespace)})";
			var x = ParseNumber(position.Groups["x"].Value);
			var onTheLeft = x < ParseNumber(rootPosition.Groups["x"].Value);
			ShiftCrossLinkEnds(node.Document, itemPath, onTheLeft ? -delta : delta, svgNamespace);
			if (onTheLeft)
				transform = string.Create(CultureInfo.InvariantCulture, $"translate({x - delta},{position.Groups["y"].Value})");

			foreach (var group in groups)
			{
				group.SetAttributeValue("transform", transform);
				foreach (var shape in group.Elements())
				{
					shape.SetAttributeValue("clip-path", clipReference);
					var extent = shape.Name.LocalName switch { "rect" => "width", "line" => "x2", _ => null };
					if (extent != null)
						shape.SetAttributeValue(extent, (ParseNumber((string)shape.Attribute(extent)) + delta).ToString(CultureInfo.InvariantCulture));
				}
			}
			return true;
		}

		/// <summary>
		/// A cross link starts and ends on the free edge of a node (<see cref="CrossLinkResolver"/> names both
		/// nodes by path): when that edge moves, the end of the curve, its control point and its arrowhead do too.
		/// </summary>
		private static void ShiftCrossLinkEnds(XDocument svgDoc, string itemPath, int shift, XNamespace svgNamespace)
		{
			foreach (var link in svgDoc.Descendants(svgNamespace + "g").Where(g => (string)g.Attribute("class") == "crosslink"))
			{
				foreach (var (attribute, end, control) in new[] { ("data-crosslink-source", 0, 2), ("data-crosslink-target", 6, 4) })
				{
					var curve = link.Element(svgNamespace + "path");
					var match = CrossLinkCurve.Match((string)curve?.Attribute("d") ?? "");
					if ((string)link.Attribute(attribute) != itemPath || !match.Success)
						continue;

					var n = match.Groups["n"].Captures.Select(c => ParseNumber(c.Value)).ToArray();
					var arrowTip = Join(n[end], n[end + 1]);
					n[end] += shift;
					n[control] += shift;
					curve.SetAttributeValue("d", $"M{Join(n[..2])} C{Join(n[2..])}");

					foreach (var arrow in link.Elements(svgNamespace + "polygon"))
					{
						var points = ((string)arrow.Attribute("points") ?? "").Split(' ', StringSplitOptions.RemoveEmptyEntries).Select(ParseNumber).ToArray();
						if (points.Length >= 2 && Join(points[..2]) == arrowTip)
							arrow.SetAttributeValue("points", " " + Join(points.Select((v, i) => i % 2 == 0 ? v + shift : v).ToArray()));
					}
				}
			}
		}

		private static string Join(params double[] numbers)
			=> string.Join(" ", numbers.Select(v => v.ToString(CultureInfo.InvariantCulture)));

		private static void CondenseIfOverflowing(XElement text, double fontSize, bool bold, XDocument svgDoc, XNamespace svgNamespace)
		{
			text.SetAttributeValue("textLength", null);
			text.SetAttributeValue("lengthAdjust", null);
			var clip = FindClipPath(text, svgNamespace);
			if (clip == null)
				return;

			var room = clip.Value.Width - ParseNumber((string)text.Attribute("x")) - RightMargin;
			if (MeasureText(text.Value, fontSize, bold) <= room)
				return;
			text.SetAttributeValue("textLength", room.ToString(CultureInfo.InvariantCulture));
			text.SetAttributeValue("lengthAdjust", "spacingAndGlyphs");
		}

		private static (XElement Element, int Width, int Height)? FindClipPath(XElement shape, XNamespace svgNamespace)
		{
			var reference = ClipReference.Match((string)shape.Attribute("clip-path") ?? "");
			if (!reference.Success)
				return null;
			var clip = shape.Document.Descendants(svgNamespace + "clipPath")
				.FirstOrDefault(c => (string)c.Attribute("id") == reference.Groups["id"].Value);
			var data = ClipPathData.Match((string)clip?.Element(svgNamespace + "path")?.Attribute("d") ?? "");
			return data.Success
				? (clip, int.Parse(data.Groups["w"].Value, CultureInfo.InvariantCulture), int.Parse(data.Groups["h"].Value, CultureInfo.InvariantCulture))
				: null;
		}

		/// <summary>A clipping path is shared by every frame of the same size: never edited, always added.</summary>
		private static string EnsureClipPath(XElement source, int width, int height, XNamespace svgNamespace)
		{
			var data = string.Create(CultureInfo.InvariantCulture, $"M0 0 L0 {height} L{width} {height} L{width} 0 Z");
			var existing = source.Parent.Elements(svgNamespace + "clipPath")
				.FirstOrDefault(c => (string)c.Element(svgNamespace + "path")?.Attribute("d") == data);
			if (existing != null)
				return (string)existing.Attribute("id");

			var added = new XElement(source);
			var id = string.Create(CultureInfo.InvariantCulture, $"clipPathBadge{width}x{height}");
			added.SetAttributeValue("id", id);
			added.Element(svgNamespace + "path").SetAttributeValue("d", data);
			source.AddAfterSelf(added);
			return id;
		}

		/// <summary>Advance width in SVG units; FreeMind lays its « Dialog » labels out with Arial.</summary>
		private static double MeasureText(string text, double fontSize, bool bold)
		{
			const float reference = 1000;
			using var bitmap = new Bitmap(1, 1);
			using var graphics = Graphics.FromImage(bitmap);
			using var font = new System.Drawing.Font("Arial", reference, bold ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Pixel);
			using var format = (StringFormat)StringFormat.GenericTypographic.Clone();
			format.FormatFlags |= StringFormatFlags.MeasureTrailingSpaces | StringFormatFlags.NoWrap;
			return graphics.MeasureString(text, font, PointF.Empty, format).Width * fontSize / reference;
		}

		private static double ParseNumber(string value)
			=> double.Parse(value, NumberStyles.Float, CultureInfo.InvariantCulture);
	}
}
