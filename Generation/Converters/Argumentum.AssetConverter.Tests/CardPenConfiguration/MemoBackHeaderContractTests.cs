using System.IO;
using System.Text.Json;
using System.Text.RegularExpressions;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.CardPenConfiguration
{
	/// <summary>
	/// Bandeau du dos du Mémo (#134, P24-148). Trois défauts visibles sur les PDF de la v2.0.0 :
	/// <list type="bullet">
	/// <item>ru : l'accroche occupait toute la largeur de la carte et poussait « ARGUMENTUM » contre le
	/// bord gauche (0 px de marge à gauche, 47 px à droite), donc sous la lame ; es : même décalage, plus petit ;</item>
	/// <item>ar/fa : un interlettrage de 0.2em, forcé en !important, séparait des lettres que ces écritures lient ;</item>
	/// <item>ar : le débordement masqué rognait les hamzas (« ان » au lieu de « أن »).</item>
	/// </list>
	/// La mesure des pixels demande un navigateur ; ici on tient les quatre leviers du gabarit.
	/// </summary>
	public class MemoBackHeaderContractTests
	{
		private static string Css()
		{
			var path = Path.Combine(TestRepoRoot.Find(), "Cards", "Memo", "Argumentum_Memo_Back_fr.json");
			using var json = JsonDocument.Parse(File.ReadAllText(path));
			var css = json.RootElement.GetProperty("css").GetString() ?? string.Empty;
			// Sans les commentaires : ils citent les anciennes valeurs.
			css = Regex.Replace(css, @"/\*.*?\*/", string.Empty, RegexOptions.Singleline);
			css.Should().Contain(".header .subtitle", "le gabarit du dos du Mémo porte le bandeau : sinon ce test ne mesure rien.");
			return css;
		}

		/// <summary>Toutes les déclarations des règles dont la liste de sélecteurs contient exactement <paramref name="selector"/>.</summary>
		private static string Declarations(string css, string selector)
		{
			var found = string.Empty;
			foreach (Match m in Regex.Matches(css, @"([^{}]+)\{([^{}]*)\}"))
			{
				foreach (var s in m.Groups[1].Value.Split(','))
				{
					if (s.Trim() == selector)
						found += m.Groups[2].Value;
				}
			}
			return Regex.Replace(found, @"\s+", " ");
		}

		[Fact]
		public void Header_box_keeps_a_cutting_margin_and_centers_the_title()
		{
			var box = Declarations(Css(), ".header > div");
			var width = Regex.Match(box, @"max-width:\s*(\d+)%");
			width.Success.Should().BeTrue("la boîte du bandeau borne l'accroche : c'est ce qui déclenche la réduction de police (autoFitTitle).");
			int.Parse(width.Groups[1].Value).Should().BeInRange(84, 92,
				"au-dessus, l'accroche russe rejoint les bords de coupe ; au-dessous, le titre (82 % de la carte) déborde et se réduit à son tour.");
			box.Should().Contain("text-align: center",
				"quand l'accroche est plus large que le titre (ru, es), le titre partait à gauche.");
		}

		[Theory]
		[InlineData("ar")]
		[InlineData("fa")]
		public void Cursive_tagline_is_never_letter_spaced(string lang)
		{
			var css = Css();
			Declarations(css, $".argu-lang-{lang} .header .subtitle").Should().NotContain("letter-spacing",
				"une règle propre au bandeau reprendrait le dessus sur « letter-spacing: normal » et séparerait les lettres liées.");
			Declarations(css, $".argu-lang-{lang} *").Should().Contain("letter-spacing: normal !important",
				"c'est la règle générale qui annule les 0.2em du bandeau.");
		}

		[Theory]
		[InlineData("ar")]
		[InlineData("fa")]
		[InlineData("zh")]
		public void Translated_tagline_uses_the_font_of_its_script(string lang)
		{
			Declarations(Css(), $".argu-lang-{lang} .header .subtitle").Should().NotContain("font-family",
				"l'accroche est traduite : la police de marque n'a pas ces lettres, et le rendu dépendrait des polices de la machine.");
		}

		[Fact]
		public void Clipped_tagline_leaves_room_for_marks_above_the_letters()
		{
			var subtitle = Declarations(Css(), ".header .subtitle");
			subtitle.Should().Contain("overflow: hidden", "le masquage reste, il sert à la mesure de débordement.");
			subtitle.Should().MatchRegex(@"padding:\s*0\.[4-9]\d*em 0",
				"sans marge interne, la ligne de 1em rogne les hamzas de « أن » et « خطأ ».");
		}
	}
}
