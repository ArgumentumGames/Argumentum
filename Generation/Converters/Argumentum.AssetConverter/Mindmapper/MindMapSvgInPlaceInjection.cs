using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Xml.Linq;

using Argumentum.AssetConverter.Entities;

namespace Argumentum.AssetConverter.Mindmapper
{
	/// <summary>
	/// In-place re-injection of the taxonomy columns into an EXISTING mind-map SVG
	/// (<c>*.content.svg</c> or <c>*.links.svg</c>), shared by <see cref="FallacyMindMapDocumentConfig"/>
	/// and <see cref="VirtueMindMapDocumentConfig"/> (#820 for the first one, #2455 / P23-105 for the rest).
	///
	/// A change that only touches columns carried as node attributes or link targets (<c>link_*</c>,
	/// descriptions, examples) needs neither FreeMind nor the canonical <c>.svg</c>. The one label it
	/// can move includes the fallback badge and single-line titles, which are rewritten in place.
	/// Tree changes and wrapped-title changes still require the FreeMind pass.
	/// </summary>
	internal static class MindMapSvgInPlaceInjection
	{
		private static readonly XNamespace SvgNamespace = "http://www.w3.org/2000/svg";
		private static readonly XNamespace XlinkNamespace = "http://www.w3.org/1999/xlink";

		/// <summary>Signature shared by the two <c>UpdateSvgWithItems</c> twins.</summary>
		internal delegate void SvgUpdater(SVGFreemindMap svgMap, IList<IMindMapItem> items, XDocument svgDoc,
			XNamespace svgNamespace, XNamespace xlinkNamespace, string language);

		/// <summary>Injects the items into <paramref name="svgPath"/>, rewrites the file and returns the document written.</summary>
		public static XDocument Inject(SVGFreemindMap svgMap, IList<IMindMapItem> items, string svgPath,
			string language, Func<IMindMapItem, string> titleFunc, SvgUpdater update,
			IReadOnlyList<MindMapSvgBadgeReconciler.TitleChange> titles = null)
		{
			if (!File.Exists(svgPath))
				throw new FileNotFoundException($"Text-bearing SVG not found: {svgPath}");

			// Files written before #804 carry a UTF-8 BOM but declare encoding="utf-16": XDocument.Load
			// honours the declaration and fails. Read as text (BOM auto-detected) and Parse, which
			// ignores the declaration on an already-decoded string.
			var svgDoc = XDocument.Parse(File.ReadAllText(svgPath));

			if (titles != null)
				MindMapSvgBadgeReconciler.ApplyTitles(svgDoc, items, SvgNamespace, titleFunc, titles, Path.GetFileName(svgPath));

			// Titles and badges precede pairing, which reads the label FreeMind would write today.
			var badges = MindMapSvgBadgeReconciler.Reconcile(svgDoc, items, SvgNamespace, titleFunc, language);
			if (badges.Rewritten > 0)
				Logger.Log($"{badges.Rewritten} link badge(s) brought back in line in {Path.GetFileName(svgPath)}.");
			foreach (var title in badges.Unresolved)
				Logger.LogProblem($"Stale link badge on a title shared by several nodes, left as is in {Path.GetFileName(svgPath)}: {title}");

			update(svgMap, items, svgDoc, SvgNamespace, XlinkNamespace, language);
			File.WriteAllText(svgPath, MindMapSvgWriter.WriteToString(svgDoc), Encoding.UTF8);
			return svgDoc;
		}

		/// <summary>Number of <c>class="node"</c> groups, the click-to-define surface of a content.svg.</summary>
		public static int CountInteractiveNodes(XDocument svgDoc)
			=> svgDoc.Descendants(SvgNamespace + "g").Count(g => (string)g.Attribute("class") == "node");

		/// <summary>Number of nodes wrapped in an <c>&lt;a&gt;</c>, the clickable surface of a links.svg.</summary>
		public static int CountLinkedNodes(XDocument svgDoc)
			=> svgDoc.Descendants(SvgNamespace + "a").Count(a => a.Attribute(XlinkNamespace + "href") != null);

		/// <summary>The enabled SVG variant matching <paramref name="predicate"/>, or a named failure.</summary>
		public static SVGFreemindMap RequireMap(IEnumerable<SVGFreemindMap> svgMaps, Func<SVGFreemindMap, bool> predicate,
			string expected, string documentName)
			=> svgMaps.FirstOrDefault(m => m.Enabled && predicate(m))
				?? throw new InvalidOperationException($"No {expected} SVGMap found on {documentName}.");
	}
}
