using System;
using System.IO;
using System.Linq;
using System.Xml.Linq;
using Xunit;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// Contract of the #1946 follow-up (withdrawal PR): the fr-FR skin resx carries NO
	/// <c>Meta.*</c> keys. French pages already serve their native meta from two distinct
	/// carriers (Tabs.138 on /, PortalLocalization on /Actus) — a resx-side fr override
	/// would rewrite /Actus with the / text. The 7 other cultures keep their Meta.* keys:
	/// their shared pages would otherwise serve French meta. Pins both sides so a future
	/// resx regeneration cannot silently re-introduce the fr override or drop the others.
	/// <para>
	/// The English resx also carries the menu keys (9 since the withdrawal, plus the two labels of
	/// the encyclopedia tabs since #2812), and it is only reachable because the skin
	/// names the culture file explicitly: on this portal en-US is not a registered language (no
	/// PortalLocalization row), so DNN normalizes it to the invariant culture and the culture-name
	/// lookup overload silently reads the base file instead. Measured on preprod 2026-10-24 with
	/// markers planted in both files — see the comments in nav/main/template.cshtml and
	/// theme-body.ascx.
	/// </para>
	/// </summary>
	public class SkinResxMetaContractTests
	{
		private static readonly string ResxDir = Path.Combine(
			TestRepoRoot.Find(), "DNNPlatform", "Portals", "_default", "Skins", "2shineBS5", "App_LocalResources");

		private static readonly string[] CulturesWithMetaOverride =
		{
			"en-US", "ru-RU", "pt-BR", "es-ES", "zh-CN", "ar-SA", "fa-IR"
		};

		private static readonly string[] EnglishMenuKeys =
		{
			"Menu.Tab148.Text", "Menu.Tab149.Text", "Menu.Tab150.Text", "Menu.Tab151.Text", "Menu.Tab152.Text",
			"Menu.Tab169.Text", "Menu.Tab170.Text", "Menu.Tab170.Url", "Menu.Tab171.Text",
			"Menu.Tab173.Text", "Menu.Tab174.Text"
		};

		/// <summary>
		/// #2812: the two encyclopedia tabs -- 173 serves the fallacy pages, 174 the virtue pages (tab
		/// ids measured on the served site on 2027-01-01) -- are named in each language with the word
		/// the site's articles already use for the kind. Without these keys the BREADCRUMB of the 7
		/// non-fr cultures showed the French TabName ("Sophismes", "Vertus" -- measured the same day
		/// on /en/Sophismes/pk/1045 and /en/Vertus/pk/1, also in ru, ar, fa, zh, es, pt); the two
		/// pages are kept out of the main menu by decision until the owner has seen them, and the nav
		/// templates read the same keys. The words were counted on 2027-01-01 in the language column
		/// of docs/dnn-localization/eav-content.csv (case-insensitive substring, kind 1 / kind 2):
		/// en-US 92 / 27, es-ES 57 / 26, pt-BR 46 / 26, ru-RU 14 / 10, ar-SA 38 / 21, fa-IR 38 / 25,
		/// zh-CN 159 / 27 -- every rival word counted lower. The non-ASCII characters are written as
		/// code points: the table was extracted from
		/// the resx files by program and compared cell by cell (a hand transcription of an Arabic or
		/// Persian word loses letters -- the hamza on yeh of the Arabic plural, the zero-width joiner
		/// and the Farsi yeh of the Persian ones).
		/// </summary>
		private static readonly (string Culture, string Fallacies, string Virtues)[] EncyclopediaTabLabels =
		{
			("en-US", "Fallacies", "Virtues"),
			("es-ES", "Falacias", "Virtudes"),
			("pt-BR", "Fal\u00E1cias", "Virtudes"),
			("ru-RU", "\u0421\u043E\u0444\u0438\u0437\u043C\u044B", "\u0414\u043E\u0431\u0440\u043E\u0434\u0435\u0442\u0435\u043B\u0438"),
			("ar-SA", "\u0627\u0644\u0645\u063A\u0627\u0644\u0637\u0627\u062A", "\u0627\u0644\u0641\u0636\u0627\u0626\u0644"),
			("fa-IR", "\u0645\u063A\u0627\u0644\u0637\u0647\u200C\u0647\u0627", "\u0641\u0636\u06CC\u0644\u062A\u200C\u0647\u0627"),
			("zh-CN", "\u8C2C\u8BEF", "\u7F8E\u5FB7"),
		};

		/// <summary>The labels of the two encyclopedia tabs that differ from the table, one line each.</summary>
		private static string[] EncyclopediaLabelDefects(XDocument resx, string culture, string fallacies, string virtues)
		{
			var defects = new System.Collections.Generic.List<string>();
			foreach (var (key, expected) in new[] { ("Menu.Tab173.Text", fallacies), ("Menu.Tab174.Text", virtues) })
			{
				var data = resx.Root!.Elements("data").FirstOrDefault(e => (string?)e.Attribute("name") == key);
				if (data == null)
				{
					defects.Add(culture + ":" + key + " absent (that menu entry falls back to the French TabName)");
					continue;
				}
				var value = (string?)data.Element("value");
				if (string.IsNullOrWhiteSpace(value))
				{
					defects.Add(culture + ":" + key + " empty");
				}
				else if (!string.Equals(expected, value, StringComparison.Ordinal))
				{
					defects.Add(culture + ":" + key + " = '" + value + "', expected '" + expected + "'");
				}
			}
			return defects.ToArray();
		}

		[Fact]
		public void EveryNonFrCultureNamesTheTwoEncyclopediaTabsWithTheSitesOwnWord()
		{
			var defects = new System.Collections.Generic.List<string>();
			foreach (var (culture, fallacies, virtues) in EncyclopediaTabLabels)
			{
				defects.AddRange(EncyclopediaLabelDefects(
					XDocument.Load(Path.Combine(ResxDir, "2shine." + culture + ".resx")), culture, fallacies, virtues));
			}
			Assert.True(defects.Count == 0, string.Join("; ", defects));
			// The table names exactly the 7 cultures the skin reads -- a table that named fewer
			// would pass above while saying nothing about the others.
			Assert.Equal(CulturesWithMetaOverride.OrderBy(c => c, StringComparer.Ordinal),
				EncyclopediaTabLabels.Select(row => row.Culture).OrderBy(c => c, StringComparer.Ordinal));
		}

		[Fact]
		public void WithAnotherWordInTheResxTheEncyclopediaLabelCheckFails()
		{
			// the defect of #2812 itself: the French TabName left in a culture file
			var english = XDocument.Load(Path.Combine(ResxDir, "2shine.en-US.resx"));
			Assert.Empty(EncyclopediaLabelDefects(english, "en-US", "Fallacies", "Virtues"));
			var frenchLeft = XDocument.Parse(File.ReadAllText(Path.Combine(ResxDir, "2shine.en-US.resx"))
				.Replace("<value>Fallacies</value>", "<value>Sophismes</value>"));
			var defects = EncyclopediaLabelDefects(frenchLeft, "en-US", "Fallacies", "Virtues");
			Assert.True(defects.Length == 1 && defects[0].StartsWith("en-US:Menu.Tab173.Text = 'Sophismes'", StringComparison.Ordinal),
				"the label check did not name the French word left in the file: " + string.Join("; ", defects));
			// and a key removed reads as absent, not as "nothing to report"
			var removed = XDocument.Parse(File.ReadAllText(Path.Combine(ResxDir, "2shine.en-US.resx"))
				.Replace("<value>Virtues</value>", "<value></value>"));
			defects = EncyclopediaLabelDefects(removed, "en-US", "Fallacies", "Virtues");
			Assert.True(defects.Length == 1 && defects[0] == "en-US:Menu.Tab174.Text empty",
				"the label check did not name the emptied key: " + string.Join("; ", defects));
			// and a key removed reads as absent, not as "nothing to report"
			var withoutTheKey = new XElement(english.Root!);
			withoutTheKey.Elements("data").Where(e => (string?)e.Attribute("name") == "Menu.Tab174.Text").Remove();
			defects = EncyclopediaLabelDefects(new XDocument(withoutTheKey), "en-US", "Fallacies", "Virtues");
			Assert.True(defects.Length == 1 && defects[0] == "en-US:Menu.Tab174.Text absent (that menu entry falls back to the French TabName)",
				"the label check did not name the removed key: " + string.Join("; ", defects));
		}

		[Fact]
		public void WithALetterLostInANonLatinWordTheEncyclopediaLabelCheckFails()
		{
			// the Arabic plural of "virtues" carries a hamza on yeh (U+0626); the plain yeh (U+064A)
			// is the letter a hand transcription writes -- and the word then is another one
			var arabic = File.ReadAllText(Path.Combine(ResxDir, "2shine.ar-SA.resx"));
			var expected = EncyclopediaTabLabels.Single(row => row.Culture == "ar-SA").Virtues;
			Assert.Contains("<value>" + expected + "</value>", arabic, StringComparison.Ordinal);
			var withPlainYeh = XDocument.Parse(arabic.Replace(expected, expected.Replace("\u0626", "\u064A")));
			var defects = EncyclopediaLabelDefects(withPlainYeh, "ar-SA",
				EncyclopediaTabLabels.Single(row => row.Culture == "ar-SA").Fallacies, expected);
			Assert.True(defects.Length == 1 && defects[0].StartsWith("ar-SA:Menu.Tab174.Text = '", StringComparison.Ordinal),
				"the label check passed on a word that lost its hamza: " + string.Join("; ", defects));
			// the Persian word for "virtues" carries a FARSI yeh (U+06CC); the Arabic yeh (U+064A) is
			// what a copy through an Arabic keyboard yields -- and what this very table carried
			// once, caught by comparing it cell by cell with the resx files
			var persian = File.ReadAllText(Path.Combine(ResxDir, "2shine.fa-IR.resx"));
			var persianVirtues = EncyclopediaTabLabels.Single(row => row.Culture == "fa-IR").Virtues;
			Assert.Contains("\u06CC", persianVirtues, StringComparison.Ordinal);
			var withArabicYeh = XDocument.Parse(persian.Replace(persianVirtues, persianVirtues.Replace("\u06CC", "\u064A")));
			defects = EncyclopediaLabelDefects(withArabicYeh, "fa-IR",
				EncyclopediaTabLabels.Single(row => row.Culture == "fa-IR").Fallacies, persianVirtues);
			Assert.True(defects.Length == 1 && defects[0].StartsWith("fa-IR:Menu.Tab174.Text = '", StringComparison.Ordinal),
				"the label check passed on a word that lost its Farsi yeh: " + string.Join("; ", defects));
		}

		private static string[] DataKeys(string culture) =>
			XDocument.Load(Path.Combine(ResxDir, "2shine." + culture + ".resx"))
				.Root!.Elements("data")
				.Select(e => (string?)e.Attribute("name"))
				.Where(n => n != null)
				.Select(n => n!)
				.ToArray();

		[Fact]
		public void FrFrSkinResxCarriesNoMetaOverrideKeys()
		{
			var metaKeys = DataKeys("fr-FR").Where(k => k.StartsWith("Meta.", StringComparison.Ordinal)).ToArray();
			Assert.True(metaKeys.Length == 0,
				"fr-FR resx must not carry Meta.* keys (fr pages serve native meta from Tabs.138 / PortalLocalization): "
				+ string.Join(", ", metaKeys));
		}

		[Fact]
		public void FrFrSkinResxKeepsTheLocalizedFooterKeys()
		{
			var keys = DataKeys("fr-FR");
			Assert.Contains("Imprint.Text", keys);
			Assert.Contains("Privacy.Text", keys);
		}

		[Fact]
		public void EveryOtherCultureKeepsItsMetaOverrideKeys()
		{
			var missing = CulturesWithMetaOverride
				.Where(c => !DataKeys(c).Contains("Meta.Description"))
				.ToArray();
			Assert.True(missing.Length == 0,
				"cultures missing Meta.Description (their pages would serve French meta): " + string.Join(", ", missing));
		}

		[Fact]
		public void EnglishSkinResxCarriesTheMenuKeys()
		{
			var keys = DataKeys("en-US");
			var missing = EnglishMenuKeys.Where(k => !keys.Contains(k)).ToArray();
			Assert.True(missing.Length == 0,
				"en-US is the file the skin reads once it names the culture file explicitly; without these keys "
				+ "the English menu falls back to the French TabName: " + string.Join(", ", missing));
		}

		[Fact]
		public void FrenchSkinResxCarriesNoMenuKeys()
		{
			var menuKeys = DataKeys("fr-FR").Where(k => k.StartsWith("Menu.", StringComparison.Ordinal)).ToArray();
			Assert.True(menuKeys.Length == 0,
				"fr-FR resx must stay on the DNN TabName fallback (the French menu labels ARE the TabName values): "
				+ string.Join(", ", menuKeys));
		}
	}
}
