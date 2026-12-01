using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using CsvHelper;
using CsvHelper.Configuration;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// Garde du formulaire de newsletter : le fragment app 48 (FB8362B1|Html, inséré par #2036)
	/// tel que le registre EAV le porte, dans les 8 langues.
	///
	/// Depuis l'option A de #2421 (arbitrage ai-01 du 28/11, c.7245429996), le fragment est le
	/// formulaire Brevo hébergé, dans une iframe : un formulaire tiers imbriqué dans celui du skin
	/// (<c>&lt;form id="Form"&gt;</c>) n'entre pas dans le DOM, et le script de Brevo cherchait
	/// un élément absent. Les 8 cellules valent, octet pour octet, la cellule 1D949D90|Text
	/// (l'iframe hébergée, déjà au registre) ; aucune ne porte de texte traduit.
	/// Depuis P24-73, la hauteur de l'iframe y est 800 px, et non les 305 px du code d'intégration de Brevo.
	///
	/// Le fragment in-page traduit dans les 7 langues (pool #458 D2) est parti avec son objet :
	/// squelette du fr à l'octet près, textes visibles repris du formulaire déjà traduit
	/// 44088360|Text, 6 messages de validation du script. Ce formulaire traduit reste au registre,
	/// lui : sa typographie arabe / persane reste gardée ici.
	/// </summary>
	public class DnnNewsletterFormGuardTests
	{
		private const string RegistryCsv = "docs/dnn-localization/eav-content.csv";
		private const string Form = "FB8362B1-1A0D-4621-8F64-5CCB1D6E2F91|Html";
		private const string HostedForm = "1D949D90-51BF-48EB-A71D-3B5F6D29B5A9|Text";
		private const string TranslatedForm = "44088360-FA3E-45CB-BFA7-81440906202D|Text";
		private static readonly string[] Languages = { "fr", "en", "ru", "pt", "es", "ar", "fa", "zh" };

		private static readonly Regex Iframe = new Regex("<iframe\\b", RegexOptions.IgnoreCase);
		// un <form> du fragment serait imbriqué dans celui du skin : c'est la cause mesurée de #2421 ;
		// un <script> ferait de nouveau charger par la page celui de Brevo
		private static readonly Regex FormOrScript = new Regex("<(form|script)\\b", RegexOptions.IgnoreCase);
		private static readonly Regex HttpsSource = new Regex("<iframe\\b[^>]*\\bsrc=\"https://", RegexOptions.IgnoreCase);
		private static readonly Regex IframeAttributes = new Regex("<iframe\\b[^>]*\\bwidth=\"(?<w>[0-9]+)\"\\s+height=\"(?<h>[0-9]+)\"[^>]*\\bscrolling=\"(?<s>[a-z]+)\"", RegexOptions.IgnoreCase);

		/// <summary>
		/// Hauteur du document hébergé par Brevo, mesuré dans le cadre de l'accueil servi, accordéon ouvert
		/// (Chromium, 01/12/2026, <c>tools/2421-brevo-iframe-height.py</c>) : 635 px quand le cadre fait
		/// 540 px de large (viewport 1280), 795 px quand il en fait 268 (viewport 390). Le bouton
		/// « S'INSCRIRE » finit à 569 et 714 px. Une hauteur d'iframe inférieure à 795 fait défiler
		/// le cadre au téléphone ; 305 px (la valeur fournie par Brevo) laisse le bouton hors cadre.
		/// </summary>
		private const int HostedDocumentHeightAtPhoneWidth = 795;
		private const int HostedFrameWidth = 540;

		private static Dictionary<string, string> Registry(string key)
		{
			var path = Path.Combine(TestRepoRoot.Find(), RegistryCsv.Replace('/', Path.DirectorySeparatorChar));
			File.Exists(path).Should().BeTrue($"le fichier doit exister dans le checkout ({RegistryCsv})");
			var config = new CsvConfiguration(CultureInfo.InvariantCulture) { MissingFieldFound = null, HeaderValidated = null };
			var rows = new List<Dictionary<string, string>>();
			using (var reader = new StreamReader(path))
			using (var csv = new CsvReader(reader, config))
			{
				csv.Read();
				csv.ReadHeader();
				var header = csv.HeaderRecord ?? Array.Empty<string>();
				while (csv.Read())
				{
					if (csv.GetField(0) != key) continue;
					var row = new Dictionary<string, string>(StringComparer.Ordinal);
					for (var i = 0; i < header.Length; i++) row[header[i]] = csv.GetField(i) ?? string.Empty;
					rows.Add(row);
				}
			}
			rows.Should().HaveCount(1, $"le registre doit porter {key} une fois");
			return rows[0];
		}

		public static IEnumerable<object[]> LanguageCases() => Languages.Select(l => new object[] { l });

		[Theory]
		[MemberData(nameof(LanguageCases))]
		public void Fragment_Is_The_Hosted_Iframe_Cell(string lang)
		{
			var want = Registry(HostedForm)[lang];
			want.Should().NotBeEmpty($"{HostedForm} [{lang}] porte l'iframe du formulaire hébergé");
			Registry(Form)[lang].Should().Be(want, $"[{lang}] le fragment vaut la cellule de l'iframe hébergée, octet pour octet");
		}

		[Theory]
		[MemberData(nameof(LanguageCases))]
		public void Fragment_Carries_One_Iframe_No_Form_No_Script(string lang)
		{
			var value = Registry(Form)[lang];
			Iframe.Matches(value).Should().HaveCount(1, $"[{lang}] une iframe, et une seule");
			FormOrScript.Matches(value).Should().BeEmpty($"[{lang}] ni <form> (imbriqué dans celui du skin : la cause de #2421) ni <script> (la page ne charge plus celui de Brevo)");
			HttpsSource.IsMatch(value).Should().BeTrue($"[{lang}] la source de l'iframe est une adresse https absolue");
		}

		[Theory]
		[MemberData(nameof(LanguageCases))]
		public void Iframe_Height_Shows_The_Hosted_Document_At_Phone_Width(string lang)
		{
			var value = Registry(Form)[lang];
			var attributes = IframeAttributes.Match(value);
			attributes.Success.Should().BeTrue($"[{lang}] largeur, hauteur et défilement de l'iframe se lisent en attributs");
			var height = int.Parse(attributes.Groups["h"].Value, CultureInfo.InvariantCulture);
			height.Should().BeGreaterThanOrEqualTo(HostedDocumentHeightAtPhoneWidth,
				$"[{lang}] le document hébergé fait {HostedDocumentHeightAtPhoneWidth} px quand le cadre est étroit (téléphone) : "
				+ "plus bas, le bouton « S'INSCRIRE » demande un défilement interne (305 px le laissait hors cadre)");
		}

		[Theory]
		[MemberData(nameof(LanguageCases))]
		public void Iframe_Width_And_Scrolling_Are_The_Ones_Of_The_Hosted_Copy(string lang)
		{
			// P24-73 ne change que la hauteur : largeur et défilement restent ceux de la cellule d'origine
			var value = Registry(Form)[lang];
			var attributes = IframeAttributes.Match(value);
			attributes.Success.Should().BeTrue($"[{lang}] largeur, hauteur et défilement de l'iframe se lisent en attributs");
			attributes.Groups["w"].Value.Should().Be(HostedFrameWidth.ToString(CultureInfo.InvariantCulture), $"[{lang}] largeur de l'iframe");
			attributes.Groups["s"].Value.Should().Be("auto", $"[{lang}] le cadre garde son défilement de secours");
		}

		[Fact]
		public void Arabic_And_Persian_Letters_Are_Their_Own()
		{
			// le formulaire traduit 44088360|Text ; le fragment servi, lui, ne porte plus de texte
			var row = Registry(TranslatedForm);
			var fa = row["fa"];
			var ar = row["ar"];
fa.Should().NotContainAny(new[] { "ي", "ك", "ى" }, "fa : ی/ک persans, jamais ي/ك/ى arabes");
ar.Should().NotContainAny(new[] { "ی", "ک" }, "ar : ي/ك arabes, jamais ی/ک persans");
		}
	}
}
