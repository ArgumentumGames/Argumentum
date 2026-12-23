using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using Xunit;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// Contract of the right-to-left mirror (#2472). The skin loads <c>theme.rtl.min.css</c> for
	/// Arabic and Persian, but the 2sxc apps ship one stylesheet for every language and it loads
	/// after the skin. Accordion4 places its icon and its chevron with <c>left</c> / <c>right</c>:
	/// both stayed on the left-to-right side (measured 2026-12-23 on /ar and /fa: icon at the far
	/// left edge, chevron at the start of the title). The RTL build therefore carries the mirrored
	/// rules, prefixed <c>html[dir=rtl]</c> so that they outrank the app rules that come later.
	///
	/// The expected list is derived from the app stylesheet, not written here: a new
	/// <c>left</c> / <c>right</c> in the accordion without its mirror goes red.
	/// </summary>
	public class SkinRtlMirrorContractTests
	{
		private static readonly string PortalsDir = Path.Combine(TestRepoRoot.Find(), "DNNPlatform", "Portals");

		private static string Css(params string[] parts) =>
			File.ReadAllText(Path.Combine(new[] { PortalsDir }.Concat(parts).ToArray()));

		private static string SkinCss(string name) => Css("_default", "Skins", "2shineBS5", "dist", name);

		private static string AccordionCss() => Css("1", "2sxc", "Accordion4", "bs5", "dist", "styles.min.css");

		/// <summary>One entry per selector: its declarations, comments removed.</summary>
		private static IEnumerable<(string Selector, Dictionary<string, string> Declarations)> Rules(string css)
		{
			css = Regex.Replace(css, @"/\*.*?\*/", "", RegexOptions.Singleline);
			foreach (Match rule in Regex.Matches(css, @"([^{}]+)\{([^{}]*)\}"))
			{
				var declarations = rule.Groups[2].Value.Split(';', StringSplitOptions.RemoveEmptyEntries)
					.Select(d => d.Split(':', 2))
					.Where(d => d.Length == 2)
					.GroupBy(d => d[0].Trim())
					.ToDictionary(g => g.Key, g => g.Last()[1].Trim());
				foreach (var selector in rule.Groups[1].Value.Split(','))
					yield return (selector.Trim(), declarations);
			}
		}

		[Fact]
		public void EveryAccordionSideHasItsMirrorInTheRtlBuild()
		{
			var sides = Rules(AccordionCss())
				.SelectMany(r => new[] { "left", "right" }
					.Where(r.Declarations.ContainsKey)
					.Select(side => (r.Selector, Side: side, Value: r.Declarations[side])))
				.ToList();
			// anti-vacuity: the chevron (right) and the icon of the h2 and h3 titles (left)
			Assert.Equal(3, sides.Count);
			Assert.Contains(sides, s => s.Side == "right");
			Assert.Contains(sides, s => s.Side == "left");

			var rtl = Rules(SkinCss("theme.rtl.min.css")).ToList();
			foreach (var (selector, side, value) in sides)
			{
				var mirror = Assert.Single(rtl, r => r.Selector == "html[dir=rtl] " + selector);
				Assert.Equal(value, mirror.Declarations[side == "left" ? "right" : "left"]);
				Assert.Equal("auto", mirror.Declarations[side]);
			}
		}

		[Fact]
		public void TheForwardChevronIsFlippedInTheRtlBuildOnly()
		{
			var flipped = Assert.Single(Rules(SkinCss("theme.rtl.min.css")),
				r => r.Selector == "html[dir=rtl] .fa-chevron-right");
			Assert.Equal("scaleX(-1)", flipped.Declarations["transform"]);
			Assert.DoesNotContain(Rules(SkinCss("theme.min.css")), r => r.Selector.Contains("fa-chevron-right"));
		}
	}
}
