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
	/// d'écriture (.argu-lang-ar *, une classe) — sans !important, c'est la police de l'accroche qui s'applique ;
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
	///
	/// P24-157, retouche d'ai-01 (c.8070880741) : trois lectures à corriger.
	/// <list type="bullet">
	/// <item><b>la règle qui donne la police au texte</b> : <c>.argu-lang-xx *</c> vise les éléments eux-mêmes ;
	/// <c>.argu-lang-xx</c> ne vise que l'enveloppe, dont la police n'arrive à l'accroche que par héritage — et
	/// l'héritage cède devant toute déclaration de l'élément, donc devant le <c>font-family</c> de
	/// <c>.header .subtitle</c> ;</item>
	/// <item><b>la dernière déclaration l'emporte, à importance égale</b> : dans une même règle comme entre deux
	/// règles de même spécificité, c'est ce qu'applique le navigateur ;</item>
	/// <item><b>« ! important » vaut « !important »</b> : l'espace que CSS accepte entre « ! » et le mot
	/// compte.</item>
	/// </list>
	///
	/// Limites assumées : le test LIT des règles, il ne calcule pas la cascade — une règle plus spécifique et
	/// en !important, ajoutée plus bas, reste hors de portée ; il distingue les majuscules (« ALIGN-ITEMS:CENTER »
	/// rougit à tort) ; il n'accepte pas « -.2em » comme « -0.2em ».
	///
	/// P24-170, après la relecture de NanoClaw (#2734, revue 6509744416 : quatre P3) :
	/// <list type="bullet">
	/// <item><b>l'accroche porte bien une police</b> : « pas de !important » ne se vérifie que sur une règle qui
	/// déclare un <c>font-family</c> — sur une règle qui l'a perdu, la lecture rend une chaîne vide, et l'absence
	/// de « !important » y est vraie sans rien dire ;</item>
	/// <item><b>la dernière l'emporte à importance égale seulement</b> : <see cref="Declaration"/> prend la
	/// dernière occurrence sans regarder l'importance. Entre deux règles de même spécificité, « font-family:'A'
	/// !important » suivie de « font-family:'B' » est lue « 'B' », alors qu'un navigateur applique « 'A' ». Sur
	/// l'accroche, dont l'assertion est « pas de !important », ce cas verdit : limite, épinglée par
	/// <see cref="Declaration_reads_the_last_one_at_equal_importance_only"/> ;</item>
	/// <item><b>les blocs @ conditionnels sont lus à plat</b> : <see cref="Declarations"/> ne distingue pas la
	/// règle d'un bloc <c>@media</c> d'une règle inconditionnelle, et la dernière occurrence l'emporte. Latent :
	/// le gabarit du dos ne porte que <c>@import</c> et <c>@font-face</c>. Témoin :
	/// <see cref="Conditional_at_rules_are_read_flat"/>.</item>
	/// </list>
	///
	/// P24-174 : les deux prémisses du gabarit que ces assertions presupposent, et que rien ne verifiait.
	/// <list type="bullet">
	/// <item><b>aucun bloc conditionnel</b> : les blocs @ sont lus a plat (limite ci-dessus). Le gabarit du dos
	/// n'en porte aucun — il ne porte que <c>@import</c> et <c>@font-face</c>, qui ne sont pas des blocs
	/// conditionnels. Un gabarit qui en recevrait un ferait sortir la limite du latent ; le temoin
	/// <see cref="The_template_carries_no_conditional_block_and_one_brand_font"/> le dit alors ;</item>
	/// <item><b>une seule declaration font-family dans l'accroche</b> : le lecteur prend la derniere
	/// occurrence sans regarder l'importance, donc « pas de !important » ne porterait que sur la derniere des
	/// deux. Le gabarit n'en declare qu'une ; le temoin compte les declarations.</item>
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
		/// <para><b>La dernière déclaration, pas la première</b> (retouche d'ai-01, c.8070880741) : dans une
		/// même règle, la dernière l'emporte ; entre deux règles de même spécificité, la dernière aussi —
		/// <b>à importance égale</b>. Une déclaration en !important l'emporte sur une normale quelle que soit sa
		/// place ; le lecteur ne la regarde pas (P24-170).</para>
		/// <para><b>L'importance est reconnue avec ou sans l'espace</b> que CSS accepte entre « ! » et
		/// « important » : « ! important » vaut « !important ».</para>
		/// </summary>
		private static string Declaration(string declarations, string propriete)
		{
			var m = Regex.Matches(declarations, @"(?:^|[\s;])" + Regex.Escape(propriete) + @"\s*:\s*([^;]*)");
			if (m.Count == 0)
				return string.Empty;
			var valeur = Regex.Replace(m[m.Count - 1].Groups[1].Value.Trim(), @"\s+", " ");
			valeur = Regex.Replace(valeur, @"\s*!\s*important", " !important", RegexOptions.IgnoreCase);
			return propriete + ": " + valeur;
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
			// La règle qui donne la police au TEXTE est celle qui vise les éléments eux-mêmes
			// (.argu-lang-xx *) : une police déclarée sur l'enveloppe seule (.argu-lang-xx) se transmet
			// par héritage, et l'héritage cède devant toute déclaration de l'élément — donc devant le
			// font-family de .header .subtitle, même sans !important. Retouche demandée par ai-01
			// (c.8070880741) : le test lisait la règle de l'enveloppe, pas celle du texte.
			var ecriture = Declaration(Declarations(css, $".argu-lang-{lang} *"), "font-family");
			ecriture.Should().Contain(police,
				"l'accroche est traduite : sans la police de son écriture, le rendu dépend des polices de la machine.");
			ecriture.Should().Contain("!important",
				"la règle de l'accroche (.header .subtitle, deux classes) est plus spécifique que la règle d'écriture (.argu-lang-xx *, une classe) : sans !important, la police de l'accroche s'applique, pas celle de l'écriture.");
			var accroche = Declaration(Declarations(css, ".header .subtitle"), "font-family");
			accroche.Should().StartWith("font-family:",
				"la règle de l'accroche déclare la police de marque : sans ce font-family, « pas de !important » ne dirait plus rien.");
			accroche.Should().NotContain("!important",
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
		/// P24-157, retouche : c'est la DERNIÈRE déclaration qui s'applique (dans une même règle comme entre
		/// deux règles de même spécificité), et l'importance s'écrit avec ou sans l'espace que CSS accepte.
		/// </summary>
		[Theory]
		[InlineData("align-items:center; align-items:flex-start;", "align-items", "align-items: flex-start")]
		[InlineData("align-items:center; align-items: flex-start ;", "align-items", "align-items: flex-start")]
		[InlineData("margin-top: -0.2em; margin-top:-0.4em;", "margin-top", "margin-top: -0.4em")]
		[InlineData("font-family:'A'; font-family:'B' !important;", "font-family", "font-family: 'B' !important")]
		[InlineData("font-family:'A' ! important;", "font-family", "font-family: 'A' !important")]
		[InlineData("font-family:'A' !IMPORTANT;", "font-family", "font-family: 'A' !important")]
		public void Declaration_reads_the_last_one_and_the_importance_flag(string declarations, string propriete, string attendu)
		{
			Declaration(declarations, propriete).Should().Be(attendu,
				"c'est la dernière déclaration qui s'applique, à importance égale, comme dans un navigateur ; et « ! important », écrit avec une espace, vaut « !important ».");
		}

		/// <summary>
		/// P24-170 (P3-4 de NanoClaw) : la dernière déclaration ne l'emporte qu'À IMPORTANCE ÉGALE. <see cref="Declaration"/>
		/// prend la dernière occurrence sans regarder l'importance : une déclaration importante suivie d'une normale est
		/// lue normale, alors qu'un navigateur applique l'importante. Ce test épingle la limite ; si le lecteur apprend
		/// à lire l'importance, c'est ici que la lecture doit changer.
		/// </summary>
		[Fact]
		public void Declaration_reads_the_last_one_at_equal_importance_only()
		{
			Declaration("font-family:'A' !important; font-family:'B';", "font-family").Should().Be("font-family: 'B'",
				"le lecteur prend la dernière occurrence, importance ignorée : un navigateur appliquerait « 'A' ».");
			Declaration("font-family:'A'; font-family:'B' !important;", "font-family").Should().Be("font-family: 'B' !important",
				"ici la dernière est aussi l'importante : le lecteur et le navigateur disent la même chose.");
		}

		/// <summary>
		/// P24-170 (P3-2 de NanoClaw) : <see cref="Declarations"/> lit les blocs @ À PLAT. La règle d'un bloc
		/// <c>@media</c> est lue comme une règle inconditionnelle, et la dernière occurrence l'emporte : un gabarit qui
		/// réservait une marge à l'impression serait jugé sur la marge du bloc. Latent — le gabarit du dos ne porte que
		/// <c>@import</c> et <c>@font-face</c>. Ce test épingle la limite.
		/// </summary>
		[Fact]
		public void Conditional_at_rules_are_read_flat()
		{
			const string bloc = "@media print { .header .subtitle { margin-top: -0.1em; } }";
			Declaration(Declarations(bloc + " .header .subtitle { margin-top: -0.4em; }", ".header .subtitle"), "margin-top")
				.Should().Be("margin-top: -0.4em",
					"la règle du bloc est lue comme les autres ; venue la première, elle cède à la règle commune.");
			Declaration(Declarations(".header .subtitle { margin-top: -0.4em; } " + bloc, ".header .subtitle"), "margin-top")
				.Should().Be("margin-top: -0.1em",
					"la règle du bloc, lue comme inconditionnelle et venue en dernier, écrase la marge commune : c'est la limite.");
		}

		/// <summary>
		/// P24-174 : les deux prémisses du gabarit que cette classe presuppose, et que rien ne verifiait.
		/// <list type="bullet">
		/// <item><b>aucun bloc conditionnel</b> : <see cref="Declarations"/> lit les blocs @ à plat et la dernière
		/// occurrence l'emporte (limite épinglée par <see cref="Conditional_at_rules_are_read_flat"/>). Le gabarit du
		/// dos n'en porte aucun : tant qu'il n'en porte pas, la limite reste latente. Un gabarit qui en recevrait un
		/// la ferait sortir du latent — ce test le dit alors ;</item>
		/// <item><b>une seule declaration font-family dans l'accroche</b> : <see cref="Declaration"/> prend la
		/// dernière occurrence sans regarder l'importance ; « pas de !important » ne porterait donc que sur la
		/// dernière des deux. Le gabarit n'en déclare qu'une ; ce test compte les déclarations.</item>
		/// </list>
		/// </summary>
		[Fact]
		public void The_template_carries_no_conditional_block_and_one_brand_font()
		{
			var css = Css();
			Regex.Matches(css, @"@(media|supports|container)\b").Should().BeEmpty(
				"les blocs @ conditionnels sont lus à plat : le gabarit du dos n'en porte aucun, la limite reste latente.");
			Regex.Matches(Declarations(css, ".header .subtitle"), @"\bfont-family\s*:").Count.Should().Be(1,
				"« pas de !important » ne porte que sur la dernière declaration lue : il ne doit y en avoir qu'une.");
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
