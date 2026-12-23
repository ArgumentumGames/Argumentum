using System;
using System.IO;
using System.Text.Json;
using System.Text.RegularExpressions;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// #2634 (P23-107) : sur une carte Scénario trop haute, le bandeau du titre
	/// recouvrait la première ligne du texte. Le correctif a deux moitiés, et une
	/// seule ne suffit pas :
	/// le gabarit interdit au bandeau et au texte de se comprimer (la carte déborde
	/// alors, ce qui se mesure), et frame.js réduit la police du corps jusqu'à ce
	/// que la carte tienne.
	/// La mesure sur les 167 cartes des 8 langues demande un navigateur :
	/// tools/2634-sonde-cartes-scenario.py.
	/// </summary>
	public class ScenarioFaceOverflowGuardTests
	{
		private static string Css()
		{
			var path = Path.Combine(TestRepoRoot.Find(), "Cards", "Scenarii", "Argumentum_Scenarii_Face_fr.json");
			using var json = JsonDocument.Parse(File.ReadAllText(path));
			var css = json.RootElement.GetProperty("css").GetString() ?? string.Empty;
			css.Should().NotBeNullOrEmpty("le gabarit Scénario porte une clé css");
			// Sans les commentaires : ils citent les propriétés qu'on cherche.
			return Regex.Replace(css, @"/\*.*?\*/", string.Empty, RegexOptions.Singleline);
		}

		private static string RuleOf(string selector)
		{
			var rule = Regex.Match(Css(), @"(?:^|\})\s*" + Regex.Escape(selector) + @"\s*\{([^}]*)\}", RegexOptions.Multiline);
			rule.Success.Should().BeTrue("le gabarit Scénario porte une règle « {0} »", selector);
			return rule.Groups[1].Value;
		}

		private static string FrameJs() =>
			File.ReadAllText(Path.Combine(TestRepoRoot.Find(), "Generation", "CardPen", "js", "frame.js"));

		[Theory]
		[InlineData(".title")]
		[InlineData(".texte")]
		public void Banner_And_Text_Keep_Their_Height(string selector)
		{
			RuleOf(selector).Should().MatchRegex(@"flex-shrink:\s*0\s*;",
				"comprimé, le bloc est recouvert par son voisin au lieu de déborder, et frame.js ne voit plus rien");
			RuleOf(selector).Should().NotMatchRegex(@"min-height:\s*0\s*;",
				"c'est la valeur qui laissait le texte passer sous le bandeau");
		}

		[Fact]
		public void Body_Keeps_A_Gap_Between_Its_Blocks()
		{
			RuleOf(".body").Should().MatchRegex(@"row-gap:\s*0\.25em\s*;",
				"sans écart minimal, le texte d'une carte pleine colle au bandeau");
		}

		[Fact]
		public void Framejs_Fits_The_Scenario_Card_After_Its_Title()
		{
			var js = FrameJs();
			js.Should().Contain("function autoFitScenarioCard(cardNode)");

			var start = js.IndexOf("async function generateImages()", StringComparison.Ordinal);
			start.Should().BeGreaterThan(-1);
			var capture = js.IndexOf("await imaginerSync(nodes[n], n)", start, StringComparison.Ordinal);
			var titles = js.IndexOf("autoFitCardTitles(nodes[n]);", start, StringComparison.Ordinal);
			var scenario = js.IndexOf("autoFitScenarioCard(nodes[n]);", start, StringComparison.Ordinal);

			titles.Should().BeInRange(start, capture);
			scenario.Should().BeInRange(titles, capture,
				"autoFitCardTitles remet le titre à la taille du gabarit : appelée après, elle annulerait l'ajustement ; " +
				"et tout doit être fait avant la capture");
		}
	}
}
