using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading.Tasks;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.Localization
{
	/// <summary>
	/// Regression guard for issue #1141 — three CardSets declared in
	/// <c>WebBasedGeneratorConfig</c> (FallaciesPrintAndPlayLight, VirtuesPrintAndPlayLight,
	/// ScenariiPrintAndPlayFull) belonged to NO CardSetLocalizations group, so
	/// <c>LocalizationConfig.TranslateCardSet</c> resolved no match, logged a warning nobody
	/// read, and rendered the FR template verbatim: 14 of 80 bundle PDFs shipped French
	/// content under a foreign-language suffix — across every bundle ever produced, not a
	/// regression of #1130/#1132.
	///
	/// A warning that nobody reads is not a guard. This test fails at the moment a CardSet is
	/// declared without a localization group — including the next CardSet someone adds.
	///
	/// It lives in this project (not VisualTests) because this is the suite CI actually runs.
	/// </summary>
	public class CardSetLocalizationCoverageTests
	{
		/// <summary>
		/// Le dos partagé par plusieurs decks (décision (i) #2045) : Fallacies, Fallacies-2,
		/// Fallacies-3, Fallacies-Print&amp;Play, Fallacies-Print&amp;Play-Light, Virtues,
		/// Virtues-Print&amp;Play-Light, Rules-Print&amp;Play et Rules-Print&amp;Play-Full.
		/// Son mustache porte <c>{{tagline_fr}}</c> et son CSV embarqué les 8 colonnes
		/// <c>tagline_&lt;lang&gt;</c>.
		/// </summary>
		private const string FallaciesBackFileName = "Argumentum_Fallacies_Back_fr.json";

		private static readonly string[] NonFrLanguages = { "en", "ru", "pt", "es", "ar", "fa", "zh" };

		[Fact]
		public void Every_Declared_CardSet_Belongs_To_A_Localization_Group()
		{
			var config = new AssetConverterConfig();

			var declared = config.WebBasedGeneratorConfig.CardSets
				.Select(cs => cs.Name)
				.Where(n => !string.IsNullOrWhiteSpace(n))
				.Distinct()
				.ToList();

			var covered = config.LocalizationConfig.CardSetLocalizations
				.SelectMany(l => l.CardSetNames)
				.Distinct()
				.ToList();

			declared.Should().NotBeEmpty("WebBasedGeneratorConfig must declare its card sets");
			covered.Should().NotBeEmpty("LocalizationConfig must carry at least one group");

			var orphans = declared.Where(n => !covered.Contains(n)).ToList();
			orphans.Should().BeEmpty(
				$"every CardSet declared in WebBasedGeneratorConfig must belong to a CardSetLocalizations " +
				$"group, otherwise TranslateCardSet skips localization and the set ships FRENCH content " +
				$"in all non-FR languages (#1141, same silent mode as #216). Orphans: {string.Join(", ", orphans)}");
		}

		[Fact]
		public void Localization_Groups_Reference_Only_Declared_CardSets()
		{
			// Inverse direction: a group naming a CardSet that no longer exists would make the
			// coverage test above under-report (coverage of a ghost set is not coverage).
			var config = new AssetConverterConfig();

			var declared = config.WebBasedGeneratorConfig.CardSets
				.Select(cs => cs.Name)
				.Where(n => !string.IsNullOrWhiteSpace(n))
				.ToHashSet();

			var ghosts = config.LocalizationConfig.CardSetLocalizations
				.SelectMany(l => l.CardSetNames)
				.Where(n => !declared.Contains(n))
				.ToList();

			ghosts.Should().BeEmpty(
				$"CardSetLocalizations groups must only reference CardSets that WebBasedGeneratorConfig " +
				$"actually declares (a stale entry masks real coverage). Ghosts: {string.Join(", ", ghosts)}");
		}

		/// <summary>
		/// #134 (P24-118) — le dos Fallacies est partagé par NEUF CardSets, dont les deux
		/// Rules Print&amp;Play (décision (i) #2045, épinglée par
		/// <c>RulesPrintAndPlayBackContractTests</c>). Or le groupe de localisation Règles
		/// (<c>AssetConverterConfig.cs</c>, groupe « Rules ») ne portait AUCUNE
		/// <c>BackFieldConversions</c> : la conversion <c>tagline_fr</c> n'existait que dans les
		/// groupes Fallacies et Vertus, donc le dos des Rules P&amp;P gardait la tagline FRANÇAISE
		/// dans les 7 langues — la famille de défaut de #1141 (Vertus), dont le groupe Rules
		/// était le troisième membre oublié.
		///
		/// Ce Fact est la forme GÉNÉRALISÉE du contrôle que #1141 avait écrit pour le seul groupe
		/// Vertus : il ne nomme plus un groupe, il nomme une PROPRIÉTÉ du dos. Tout CardSet dont le
		/// dos est <c>Argumentum_Fallacies_Back_fr.json</c> doit appartenir à un groupe qui
		/// convertit <c>tagline_fr</c> — pour les 7 langues non-fr, vers des colonnes qui EXISTENT
		/// dans le CSV embarqué du gabarit (sinon le mustache pointerait une colonne absente et le
		/// rendu serait vide, pas français).
		///
		/// Le témoin rouge du mécanisme est dans <see cref="The_Tagline_Conversion_Reaches_The_Shared_Back_Through_The_Production_Path"/> :
		/// la conversion passe par <c>TranslateCardSetInfo</c>, pas par un appel direct à
		/// <c>ApplyFieldConversions</c> — un test qui appellerait le helper pur serait vert sur le
		/// code d'avant le correctif (le helper marchait déjà ; c'est le groupe qui était vide).
		/// </summary>
		[Fact]
		public void Every_CardSet_Sharing_The_Fallacies_Back_Converts_The_Tagline_In_Every_Non_Fr_Language()
		{
			var config = new AssetConverterConfig();

			var sharers = CardSetsSharingTheFallaciesBack(config).ToList();
			sharers.Should().NotBeEmpty(
				$"the Fallacies back ({FallaciesBackFileName}) is shared by several CardSets — if this list " +
				"is empty the guard below proves nothing (a 0 is an absence only if the instrument could see a 1)");

			var embeddedColumns = EmbeddedCsvColumns();

			foreach (var cardSetName in sharers)
			{
				var loc = config.LocalizationConfig.CardSetLocalizations
					.FirstOrDefault(l => l.CardSetNames.Contains(cardSetName));
				loc.Should().NotBeNull(
					$"the default LocalizationConfig must carry a group for '{cardSetName}' — without one, " +
					"TranslateCardSet skips localization entirely and the set ships FRENCH content");

				var tagline = loc!.BackFieldConversions
					.FirstOrDefault(c => c.sourceFieldName == "tagline_fr");
				tagline.sourceFieldName.Should().Be("tagline_fr",
					$"'{cardSetName}' shares the Fallacies back ({{{{tagline_fr}}}}) — without the conversion in " +
					"its group the tagline stays FRENCH in every non-FR language (#1141, #134/P24-118)");

				var convertedLanguages = tagline.fieldConversions.Select(t => t.Language).ToList();
				convertedLanguages.Should().Contain(NonFrLanguages,
					$"the tagline conversion of '{cardSetName}' must cover the 7 non-fr release languages — " +
					"a missing language leaves that one language French while the others look correct");

				foreach (var lang in NonFrLanguages)
				{
					var dest = tagline.fieldConversions.Single(t => t.Language == lang).destFieldName;
					dest.Should().NotBeNullOrWhiteSpace(
						$"the {lang} conversion of '{cardSetName}' must name a destination column");
					embeddedColumns.Should().Contain(dest,
						$"the {lang} conversion of '{cardSetName}' points at '{dest}', a column the embedded CSV " +
						$"of {FallaciesBackFileName} does not carry — the mustache would bind nothing");
				}
			}
		}

		/// <summary>
		/// Le CSV embarqué du dos partagé est la SOURCE DE DONNÉES du rendu (<c>DataSet = None</c>
		/// ⇒ c'est le <c>csv</c> du gabarit qui alimente la carte, cf. la note de
		/// <c>FrenchContaminationGuardTests</c>). La prémisse du garde ci-dessus : il porte bien
		/// une colonne de tagline par langue. Sans cette prémisse, le contrôle porterait sur des
		/// colonnes imaginaires.
		/// </summary>
		[Fact]
		public void The_Shared_Back_Embeds_A_Tagline_Column_For_Every_Non_Fr_Language()
		{
			var columns = EmbeddedCsvColumns();
			columns.Should().Contain("tagline_fr",
				$"the embedded CSV of {FallaciesBackFileName} must carry the French column it is built from");
			foreach (var lang in NonFrLanguages)
			{
				columns.Should().Contain($"tagline_{lang}",
					$"the embedded CSV of {FallaciesBackFileName} must carry the {lang} tagline column — " +
					"the localization map swaps the mustache binding to it");
			}
		}

		/// <summary>
		/// Preuve du MÉCANISME par le CHEMIN DE PRODUCTION : <c>TranslateCardSetInfo</c> est
		/// appelé sur le VRAI gabarit du dos partagé, pour chaque CardSet qui le partage et pour
		/// chaque langue non-fr. Le mustache retourné doit pointer la colonne de la langue
		/// cible, et ne plus porter le jeton français.
		///
		/// Le témoin rouge est dans le même Fact : une localisation NUE (aucune
		/// <c>BackFieldConversions</c>) laisse le jeton français en place — c'est l'état du
		/// groupe Rules avant #134/P24-118. Sans ce témoin, le vert ci-dessus pourrait venir
		/// d'ailleurs que de la config.
		/// </summary>
		[Theory]
		[InlineData("en")]
		[InlineData("ru")]
		[InlineData("pt")]
		[InlineData("es")]
		[InlineData("ar")]
		[InlineData("fa")]
		[InlineData("zh")]
		public async Task The_Tagline_Conversion_Reaches_The_Shared_Back_Through_The_Production_Path(string destLang)
		{
			var config = new AssetConverterConfig();
			var templatePath = LocalFallaciesBackPath();

			var sharers = CardSetsSharingTheFallaciesBack(config).ToList();
			sharers.Should().NotBeEmpty("the guard must have CardSets to prove anything about");

			foreach (var cardSetName in sharers)
			{
				var loc = config.LocalizationConfig.CardSetLocalizations
					.FirstOrDefault(l => l.CardSetNames.Contains(cardSetName));
				loc.Should().NotBeNull($"a group must exist for '{cardSetName}'");

				var mustache = await TranslateBackViaProductionPath(config, loc!, templatePath, destLang);

				mustache.Should().Contain($"{{{{tagline_{destLang}}}}}",
					$"the {destLang} back of '{cardSetName}' must bind the {destLang} tagline column — the " +
					"conversion of the group must reach the template through the production path");
				mustache.Should().NotContain("{{tagline_fr}}",
					$"the {destLang} back of '{cardSetName}' must no longer bind the FRENCH tagline — " +
					"that is the #1141 defect the Rules group was still carrying (#134/P24-118)");
			}

			// Témoin rouge : une localisation sans BackFieldConversions laisse le jeton français.
			var bare = new CardSetLocalization
			{
				CardSetNames = new List<string> { KnownCardSets.RulesPrintAndPlay },
			};
			var bareMustache = await TranslateBackViaProductionPath(config, bare, templatePath, destLang);
			bareMustache.Should().Contain("{{tagline_fr}}",
				"without a BackFieldConversions entry the back keeps the FRENCH tagline in every language — " +
				"this is the pre-#134 state of the Rules group, asserted so the green form above is not vacuous");
		}

		// ────────────────────────────── helpers ──────────────────────────────

		/// <summary>
		/// Les CardSets dont le DOS est le gabarit Fallacies partagé. Le chemin Debug est
		/// comparé sur son NOM DE FICHIER : c'est ce que le #2045 fixe (« le dos du deck »),
		/// et non une copie du contenu.
		/// </summary>
		private static IEnumerable<string> CardSetsSharingTheFallaciesBack(AssetConverterConfig config) =>
			config.WebBasedGeneratorConfig.CardSets
				.Where(cs => cs != null && !string.IsNullOrWhiteSpace(cs.Name))
				.Where(cs => string.Equals(
					FileNameOf(cs.BackCardSetInfo?.JsonFilePathDebug),
					FallaciesBackFileName,
					StringComparison.OrdinalIgnoreCase))
				.Select(cs => cs.Name)
				.Distinct()
				.OrderBy(n => n, StringComparer.Ordinal);

		/// <summary>
		/// Le nom de fichier d'un chemin de config, séparateurs normalisés : les chemins Debug
		/// sont écrits avec des antislashs Windows, les URL Release avec des barres obliques.
		/// <see cref="Path.GetFileName(string)"/> dépend de la plateforme ; la comparaison se
		/// fait donc sur la chaîne normalisée.
		/// </summary>
		private static string FileNameOf(string? configPath)
		{
			if (string.IsNullOrWhiteSpace(configPath)) return string.Empty;
			var normalized = configPath.Replace('\\', '/');
			return normalized.Substring(normalized.LastIndexOf('/') + 1);
		}

		private static string LocalFallaciesBackPath() =>
			Path.Combine(TestRepoRoot.Find(), "Cards", "Fallacies", FallaciesBackFileName);

		/// <summary>
		/// Les colonnes du CSV EMBARQUÉ du dos partagé — lues par un parseur JSON (le csv vit
		/// dans une chaîne JSON échappée : une regex sur les octets bruts ne litrait que des
		/// échappements, cf. la leçon #1485 citée par <c>RulesCssStaticConversionTests</c>).
		/// </summary>
		private static List<string> EmbeddedCsvColumns()
		{
			var path = LocalFallaciesBackPath();
			File.Exists(path).Should().BeTrue($"the shared back template must exist at {path}");
			using var doc = JsonDocument.Parse(File.ReadAllText(path));
			doc.RootElement.TryGetProperty("csv", out var csv).Should().BeTrue(
				$"the shared back template must carry an embedded csv key — it IS the data source of the back " +
				"(DataSet = None)");
			var header = csv.GetString() ?? string.Empty;
			var firstLine = header.Split('\n')[0].Trim('\r', ' ', '\t');
			return firstLine.Split(',').Select(c => c.Trim('"', ' ', '\t')).ToList();
		}

		/// <summary>
		/// Traduit le dos par le VRAI <see cref="CardSetLocalization.TranslateCardSetInfo"/>,
		/// sur un <see cref="CardSetInfo"/> dont les DEUX chemins pointent le vrai gabarit sur
		/// disque (mode-independent : Debug ou Release, le même fichier). Le chemin est un
		/// chemin de fichier simple : <c>PathIsUrl</c> ne reconnaît que http/https, et la branche
		/// locale de <c>GetDocumentPayload</c> le traite comme un chemin (mesuré).
		/// </summary>
		private static async Task<string> TranslateBackViaProductionPath(
			AssetConverterConfig config, CardSetLocalization loc, string templatePath, string destLang)
		{
			var source = new CardSetInfo
			{
				DataSet = KnownDataSets.None,
				JsonFilePathDebug = templatePath,
				JsonFilePathRelease = templatePath,
			};

			var payload = await loc.TranslateCardSetInfo(source, front: false, ("fr", destLang), config);
			payload.Should().NotBeNull(
				"TranslateCardSetInfo must load the back template from the local file — a null payload means " +
				"the test setup is broken, not the defect");
			return payload!.CardSetDocument.mustache;
		}
	}
}
