using System.Globalization;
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
	/// La mesure des pixels demande un navigateur ; ici on tient les leviers du gabarit.
	///
	/// P24-157 : quatre leviers que la classe ne tenait pas encore.
	/// <list type="bullet">
	/// <item><b>la police réellement appliquée</b> en arabe, en persan et en chinois : la classe vérifiait que
	/// l'accroche traduite n'a pas de font-family, pas que la police de son écriture s'impose. La cascade les
	/// départage : la règle de l'accroche (.header .subtitle, deux classes) est plus spécifique que la règle
	/// d'écriture (.argu-lang-ar, une classe) — sans !important, c'est la police de l'accroche qui s'applique ;
	/// et une règle d'écriture en !important l'emporte sur toute règle normale, y compris celle du titre : le
	/// titre garde donc sa propre police, par une règle elle aussi en !important. Le nom de cette police n'est
	/// pas épinglé : #1485 remplace les polices de marque ;</item>
	/// <item><b>une déclaration écrite avec d'autres espaces</b> : le gabarit écrit « align-items:center » et
	/// « text-align:center ». Une lecture littérale ne voit pas la première et fait rougir la seconde sur un
	/// simple reformatage. La lecture passe donc par <see cref="Declaration"/>, insensible aux espaces ;</item>
	/// <item><b>margin-top: -0.2em</b> en arabe et en persan : l'accroche cursive n'est remontée que de 0.2em
	/// vers le titre, contre 0.4em pour la règle commune ; c'est l'écart que #2700 a fixé ;</item>
	/// <item><b>align-items: center</b> sur l'en-tête : le bandeau est une colonne flex, son axe transversal est
	/// l'horizontale — c'est ce centrage-là qui place la boîte de l'accroche au milieu.</item>
	/// </list>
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

		/// <summary>
		/// La déclaration d'une propriété, lue sans dépendre de l'écriture des espaces : « align-items:center »,
		/// « align-items: center » et « align-items :  center ; » lisent la même chose. La valeur est rendue
		/// normalisée (« propriété: valeur »), sans le point-virgule final.
		/// </summary>
		private static string Declaration(string declarations, string propriete)
		{
			var m = Regex.Match(declarations, @"(?:^|[\s;])" + Regex.Escape(propriete) + @"\s*:\s*([^;]*)");
			return m.Success
				? propriete + ": " + Regex.Replace(m.Groups[1].Value.Trim(), @"\s+", " ")
				: string.Empty;
		}

		/// <summary>La valeur en em d'une déclaration « margin-top: -0.2em ».</summary>
		private static double Ems(string declaration)
		{
			var m = Regex.Match(declaration, @"(-?\d+(?:[.,]\d+)?)em");
			m.Success.Should().BeTrue("la declaration ne porte pas de valeur en em : " + declaration);
			return double.Parse(m.Groups[1].Value.Replace(',', '.'), CultureInfo.InvariantCulture);
		}

		[Fact]
		public void Header_box_keeps_a_cutting_margin_and_centers_the_title()
		{
			var box = Declarations(Css(), ".header > div");
			var width = Regex.Match(box, @"max-width:\s*(\d+)%");
			width.Success.Should().BeTrue("la boîte du bandeau borne l'accroche : c'est ce qui déclenche la réduction de police (autoFitTitle).");
			int.Parse(width.Groups[1].Value).Should().BeInRange(84, 92,
				"au-dessus, l'accroche russe rejoint les bords de coupe ; au-dessous, le titre (82 % de la carte) déborde et se réduit à son tour.");
			Declaration(box, "text-align").Should().Be("text-align: center",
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

		/// <summary>
		/// P24-157, point 1 : la police RÉELLEMENT appliquée à l'accroche traduite. L'absence de font-family
		/// dans la règle de l'accroche ne suffit pas : il faut que la police de l'écriture s'impose à la cascade
		/// (donc en !important, la règle de l'accroche étant plus spécifique), que la règle de l'accroche ne
		/// soit pas en !important, et que le titre garde la police de marque.
		/// </summary>
		[Theory]
		[InlineData("ar", "Vazirmatn")]
		[InlineData("fa", "Vazirmatn")]
		[InlineData("zh", "Noto Sans SC")]
		public void Script_font_wins_the_cascade_and_the_title_keeps_the_brand_font(string lang, string police)
		{
			var css = Css();
			var ecriture = Declaration(Declarations(css, $".argu-lang-{lang}"), "font-family");
			ecriture.Should().Contain(police,
				"l'accroche est traduite : sans la police de son écriture, le rendu dépend des polices de la machine.");
			ecriture.Should().Contain("!important",
				"la règle de l'accroche (.header .subtitle, deux classes) est plus spécifique que la règle d'écriture (.argu-lang-xx, une classe) : sans !important, la police de l'accroche s'applique, pas celle de l'écriture.");
			Declaration(Declarations(css, ".header .subtitle"), "font-family").Should().NotContain("!important",
				"entre deux déclarations en !important, la spécificité tranche : la règle de l'accroche l'emporterait sur la règle d'écriture.");
			var titre = Declaration(Declarations(css, $".argu-lang-{lang} .header .title"), "font-family");
			titre.Should().NotBeEmpty(
				"le titre garde sa propre police (ARGUMENTUM est le seul texte que l'on ne traduit pas) : sans règle propre, c'est la règle d'écriture qui s'applique.");
			titre.Should().NotContain(police,
				"le titre ne doit pas être rendu dans la police de l'écriture : c'est l'accroche qui est traduite.");
			titre.Should().Contain("!important",
				"la règle d'écriture (.argu-lang-xx *) est en !important : une règle de titre normale perdrait, quelle que soit sa spécificité.");
		}

		/// <summary>
		/// P24-157, point 2 : une déclaration écrite avec d'autres espaces est la même déclaration. Le gabarit
		/// écrit « align-items:center » : une lecture littérale ne la voit pas, et une lecture littérale de
		/// « text-align: center » fait rougir un gabarit reformaté sans rien changer.
		/// </summary>
		[Theory]
		[InlineData("align-items:center")]
		[InlineData("align-items: center")]
		[InlineData("align-items :  center ;")]
		[InlineData("align-items:center;")]
		[InlineData("align-items:center ; padding:7% 0%")]
		public void Declaration_is_read_whatever_the_spacing(string ecriture)
		{
			Declaration(ecriture, "align-items").Should().Be("align-items: center",
				"les espaces autour du deux-points ne changent pas la déclaration : le gabarit écrit « align-items:center ».");
		}

		[Fact]
		public void Declaration_does_not_read_a_property_that_merely_ends_the_same_way()
		{
			Declaration("margin-top: -0.4em;", "top").Should().BeEmpty(
				"« top » n'est pas « margin-top » : sinon la marge d'un autre élément serait lue comme celle du bandeau.");
			Declaration("text-align:center", "align-items").Should().BeEmpty(
				"une propriété absente se lit comme une chaîne vide, pas comme une autre valeur.");
		}

		/// <summary>
		/// P24-157, point 3 : en arabe et en persan, l'accroche n'est remontée que de 0.2em vers le titre, contre
		/// 0.4em pour la règle commune. C'est l'écart fixé par #2700.
		/// </summary>
		[Theory]
		[InlineData("ar")]
		[InlineData("fa")]
		public void Cursive_tagline_sits_lower_than_the_common_one(string lang)
		{
			var css = Css();
			var commune = Declaration(Declarations(css, ".header .subtitle"), "margin-top");
			var cursive = Declaration(Declarations(css, $".argu-lang-{lang} .header .subtitle"), "margin-top");
			commune.Should().Be("margin-top: -0.4em",
				"la règle commune remonte l'accroche de 0.4em vers le titre : c'est à cette valeur que l'écart de l'accroche cursive se lit.");
			cursive.Should().Be("margin-top: -0.2em",
				"l'accroche cursive n'est remontée que de 0.2em : à -0.4em, l'écart fixé par #2700 disparaît.");
			Ems(cursive).Should().BeGreaterThan(Ems(commune),
				"la marge de l'accroche cursive doit être plus grande (moins négative) que celle de la règle commune.");
		}

		/// <summary>
		/// P24-157, point 4 : le bandeau est une colonne flex ; son axe transversal est l'horizontale, donc le
		/// centrage des enfants (la boîte de l'accroche) se joue là.
		/// </summary>
		[Fact]
		public void Header_centers_its_box_on_the_cross_axis()
		{
			var header = Declarations(Css(), ".header");
			Declaration(header, "display").Should().Contain("flex",
				"align-items n'agit que sur un conteneur flex : sans display: flex, le centrage transversal n'existe pas.");
			Declaration(header, "flex-flow").Should().Contain("column",
				"en colonne, l'axe transversal est l'horizontale : le centrage se joue de gauche à droite.");
			Declaration(header, "align-items").Should().Be("align-items: center",
				"sans centrage transversal, rien ne place la boîte de l'accroche au milieu du bandeau.");
		}
	}
}
