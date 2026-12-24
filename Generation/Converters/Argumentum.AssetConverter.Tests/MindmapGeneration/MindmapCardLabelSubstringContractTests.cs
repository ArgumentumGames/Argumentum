using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Xml.Linq;
using Argumentum.AssetConverter;
using Argumentum.AssetConverter.Entities;
using Argumentum.AssetConverter.Mindmapper;
using CsvHelper;
using CsvHelper.Configuration;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.MindmapGeneration
{
	/// <summary>
	/// P24-125 (#2438) — contrat « l'étiquette d'une carte est une sous-chaîne d'une cellule du
	/// CSV » : le texte de chaque nœud des cartes mentales committées doit être le texte de sa
	/// rangée du CSV. Sans cette porte, une carte peut garder indéfiniment une étiquette
	/// périmée : mesuré le 14/12 (#2546), les cartes Vertus portaient encore des libellés
	/// réécrits au CSV le 18/11 (#2303) et <c>Fallacies_fa</c> depuis #2547 — 58 étiquettes
	/// périmées, rattrapées seulement à la re-dérivation ; les modes « patch » du pipeline
	/// réécrivent un <c>*.content.svg</c> existant sans re-dériver son texte depuis le CSV.
	///
	/// <para><b>Ce que la porte mesure.</b> Pour chacune des 17 cartes committées
	/// (<c>*.content.svg</c> : 9 Sophismes — les 8 langues plus la carte des cartes
	/// <c>cards_fr</c> — et 8 Vertus), chaque groupe <c>&lt;g class="node"&gt;</c> porte un
	/// <c>id</c> = PK d'une rangée du CSV (1 408 Sophismes ; 223 Vertus). L'étiquette visible
	/// est la concaténation SANS séparateur de ses <c>&lt;text&gt;</c> directs — la règle de
	/// <see cref="MindMapSvgItemPairing"/> : Batik coupe une longue étiquette en plusieurs
	/// lignes (fr PK 1354 : « … l’ » + « adversaire » ; ru PK 697 : « Сомнительная » +
	/// « причинно- » + « следственная связь ») ; joindre avec une espace inventerait un blanc
	/// absent de la cellule. L'attendu est <c>TitleFunc(item)</c> localisé — la cellule
	/// <c>text_&lt;lang&gt;</c> (Sophismes) ou <c>title_&lt;lang&gt;</c> (Vertus) de la rangée,
	/// comparée à la cellule brute du CSV pour qu'une dérive entre <c>TitleFunc</c> et la
	/// colonne ne fasse pas comparer à autre chose qu'une cellule du CSV — suivi d'un badge de
	/// repli de langue FACULTATIF, dont la forme vient de la production
	/// (<see cref="MindMapLinkBadge.GetBadge"/> : seul «&nbsp; (en) » ou «&nbsp; (fr) » sont
	/// rendus, <see cref="MindMapLinkBadge.GetBadgeSourceLanguage"/> l.61 et l.69 ; vide quand
	/// le lien natif est servi). La comparaison du texte est l'ÉGALITÉ ORDINALE — plus forte
	/// que la « sous-chaîne » nommée par l'issue, elle implique la relation nommée.
	/// </para>
	///
	/// <para><b>Le badge est un état dérivé, pas le texte.</b> Le badge est calculé au moment
	/// de la dérivation depuis les cellules <c>link_*</c> ; une correction de lien le déplace
	/// avant que la carte soit re-dérivée. Mesuré le 17/12 sur <c>a4371887</c> (badge affiché
	/// comparé à <see cref="MindMapLinkBadge.GetBadge"/> sur le CSV du jour) : 31 couples
	/// nœud×carte portent un badge de l'état d'avant les corrections <c>link_*</c> du 15–16/12
	/// (#2614, #2611, #2617, #2620) — Sophismes pk 946 (fr et <c>cards_fr</c>), pk 816 (les 7
	/// autres langues) ; Vertus pk 220 (7 langues, ru compris), pk 195 et pk 181
	/// (6 langues : en, pt, es, ar, fa, zh), pk 55 (fr, ru, es). Le contrat
	/// porte sur le TEXTE : il tolère un badge de repli de forme production, jamais un texte
	/// qui n'est pas la cellule. Ces 31 badges se rafraîchissent à la re-dérivation des cartes
	/// (P23-105, grain po-2024 du pool #458) ; la porte stricte — étiquette = cellule +
	/// <see cref="MindMapLinkBadge.GetBadge"/>, aucune exception — serait rouge sur <c>master</c>
	/// tant que cette re-dérivation n'est pas fusionnée : elle vient dans un grain à part,
	/// juste après.
	/// </para>
	///
	/// <para><b>Mesure du 17/12/2026 sur master <c>a4371887</c></b> (rejouée par la porte) :
	/// les 14 456 étiquettes (9 × 1 408 Sophismes + 8 × 223 Vertus) portent la cellule de leur
	/// rangée — 0 écart de texte. Badges présents : 689 en fr, 23 en en, 1 182 en ru, 1 167 en
	/// pt, 1 153 en es, 1 150 en ar, 1 189 en fa, 1 153 en zh pour les Sophismes
	/// (<c>cards_fr</c> = fr) ; 11 / 14 / 25 / 30 / 25 / 41 / 39 / 41 pour les Vertus. Ces
	/// comptes ne sont pas gelés : ils suivent les cellules <c>link_*</c>.
	/// </para>
	///
	/// <para><b>Anti-vacuité.</b> Le compte de nœuds est épinglé exactement par carte (1 408 /
	/// 223), chaque <c>id</c> du SVG doit exister dans le CSV et chaque rangée du CSV doit
	/// avoir son nœud (bijection) — un SVG vide ou tronqué rend la porte rouge, pas verte.
	/// Une cellule CSV vide (ou réduite à des blancs) est une violation à elle seule : sur
	/// cette rangée « vide == vide » passerait, de même qu'une étiquette réduite à son badge
	/// (mesuré le 17/12 : 0 telle cellule sur les 16 colonnes d'étiquettes). Un témoin fabriqué
	/// (<see cref="Detector_TurnsRed_OnStaleLabel_AndStaysGreen_OnLineWrappedLabel"/>)
	/// prouve que le détecteur voit une étiquette périmée, un badge hors production, un id
	/// inconnu, une rangée sans nœud, une cellule vide et une cellule réduite à un blanc
	/// insécable, et qu'il reste vert sur une étiquette coupée par Batik en plusieurs
	/// <c>&lt;text&gt;</c> et sur un badge de repli d'un autre hop.
	/// </para>
	///
	/// <para><b>Portée.</b> Les wrappers <c>.html</c> inlinent le SVG (gardés frais par
	/// <c>MindmapWrapperFreshnessGateTests</c>) : le contrat porte sur la source
	/// <c>.content.svg</c>, pas sur une seconde copie. La carte <c>cards_fr</c> partage le
	/// texte du CSV français (<c>text_fr</c>, langue <c>fr</c>).</para>
	/// </summary>
	public class MindmapCardLabelSubstringContractTests
	{
		private static readonly XNamespace Svg = "http://www.w3.org/2000/svg";

		/// <summary>
		/// Comptes épinglés (anti-vacuité, même mesure que <see cref="MindmapNodeOrderGateTests"/>
		/// pour les Sophismes) : une rangée ou une carte ajoutée les déplace consciemment.
		/// </summary>
		private const int ExpectedFallacyNodes = 1408;
		private const int ExpectedVirtueNodes = 223;

		/// <summary>
		/// langue, chemin du <c>.content.svg</c> sous <c>Cards/Fallacies/Mindmaps</c> — assemblé
		/// par <c>Path.Combine</c> comme le chemin complet au moment de la lecture (aucune barre
		/// inversée en dur : les cartes sont aussi lues hors de Windows).
		/// </summary>
		public static TheoryData<string, string> FallacyMaps = new()
		{
			{ "fr", Path.Combine("fr", "Fallacies_fr.content.svg") },
			{ "en", Path.Combine("en", "Fallacies_en.content.svg") },
			{ "ru", Path.Combine("ru", "Fallacies_ru.content.svg") },
			{ "pt", Path.Combine("pt", "Fallacies_pt.content.svg") },
			{ "es", Path.Combine("es", "Fallacies_es.content.svg") },
			{ "ar", Path.Combine("ar", "Fallacies_ar.content.svg") },
			{ "fa", Path.Combine("fa", "Fallacies_fa.content.svg") },
			{ "zh", Path.Combine("zh", "Fallacies_zh.content.svg") },
			{ "fr", Path.Combine("fr", "Argumentum_Fallacies_MindMap_cards_fr.content.svg") },
		};

		public static TheoryData<string, string> VirtueMaps = new()
		{
			{ "fr", Path.Combine("fr", "Argumentum_Virtues_MindMap_fr.content.svg") },
			{ "en", Path.Combine("en", "Argumentum_Virtues_MindMap_en.content.svg") },
			{ "ru", Path.Combine("ru", "Argumentum_Virtues_MindMap_ru.content.svg") },
			{ "pt", Path.Combine("pt", "Argumentum_Virtues_MindMap_pt.content.svg") },
			{ "es", Path.Combine("es", "Argumentum_Virtues_MindMap_es.content.svg") },
			{ "ar", Path.Combine("ar", "Argumentum_Virtues_MindMap_ar.content.svg") },
			{ "fa", Path.Combine("fa", "Argumentum_Virtues_MindMap_fa.content.svg") },
			{ "zh", Path.Combine("zh", "Argumentum_Virtues_MindMap_zh.content.svg") },
		};

		[Theory]
		[MemberData(nameof(FallacyMaps))]
		public void FallacyMap_Label_Is_The_Csv_Cell_Of_Its_Row_Plus_An_Optional_Fallback_Badge(string language, string svgRelativePath)
		{
			var rows = LoadFallacies();
			rows.Should().HaveCount(ExpectedFallacyNodes,
				"la taxonomie des sophismes compte 1408 rangées (mesuré le 17/12 sur a4371887)");

			var rawCells = LoadRawCells("Argumentum Fallacies - Taxonomy.csv", "PK", "text_" + language);
			rawCells.Should().HaveCount(ExpectedFallacyNodes, "le CSV brut doit porter la même rangée par PK");

			CheckMap(language, svgRelativePath, rows.Cast<IMindMapItem>().ToList(),
				LocalizedFallacyConfig(language).TitleFunc, rawCells, ExpectedFallacyNodes);
		}

		[Theory]
		[MemberData(nameof(VirtueMaps))]
		public void VirtueMap_Label_Is_The_Csv_Cell_Of_Its_Row_Plus_An_Optional_Fallback_Badge(string language, string svgRelativePath)
		{
			var rows = LoadVirtues();
			rows.Should().HaveCount(ExpectedVirtueNodes,
				"la taxonomie des vertus compte 223 rangées (mesuré le 17/12 sur a4371887)");

			var rawCells = LoadRawCells("Argumentum Virtues - Taxonomy.csv", "pk", "title_" + language);
			rawCells.Should().HaveCount(ExpectedVirtueNodes, "le CSV brut doit porter la même rangée par PK");

			CheckMap(language, svgRelativePath, rows.Cast<IMindMapItem>().ToList(),
				LocalizedVirtueConfig(language).TitleFunc, rawCells, ExpectedVirtueNodes);
		}

		/// <summary>
		/// Témoin du détecteur : sur une carte fabriquée, il doit voir l'étiquette périmée, le
		/// badge hors production, l'id inconnu, la rangée sans nœud et la cellule CSV vide — et
		/// rester vert sur l'étiquette coupée en deux <c>&lt;text&gt;</c> (le cas réel fr PK
		/// 1354), sur le titre nu et sur un badge de repli de l'autre hop (l'état dérivé
		/// toléré). Les nœuds 7 (cellule vide) et 8 (cellule réduite à un blanc insécable) sont
		/// les contre-témoins de la garde « cellule vide » : garde retirée, le nœud 7 passe
		/// (« vide == vide ») et le nœud 8 aussi ; garde rétrécie à <c>IsNullOrEmpty</c>, seul
		/// le nœud 8 passe.
		/// </summary>
		[Fact]
		public void Detector_TurnsRed_OnStaleLabel_AndStaysGreen_OnLineWrappedLabel()
		{
			// La forme du badge vient de la production, pas d'une constante recopiée à la main.
			AllowedFallbackBadges().Should().Equal(new[] { "", " (en)", " (fr)" },
				"MindMapLinkBadge.GetBadge rend vide quand le lien natif est servi, « (en) » au hop en et « (fr) » au hop fr");

			var expected = new List<ExpectedLabel>
			{
				new("1", "Obstruction", "Obstruction"),
				new("2", "Adversaire", "Adversaire"),
				new("3", "Nouveau titre", "Nouveau titre"),
				new("4", "Cause", "Cause"),
				new("5", "Conclusion", "Conclusion"),
				new("6", "Rangée orpheline", "Rangée orpheline"),
				new("7", "", ""),
				new("8", "\u00A0", "\u00A0"),
			};
			var body = string.Join("\n",
				"<g class=\"node\" id=\"1\"><text xml:space=\"preserve\">Obstru</text><text xml:space=\"preserve\">ction (en)</text></g>",
				"<g class=\"node\" id=\"2\"><text xml:space=\"preserve\">Adversaire</text></g>",
				"<g class=\"node\" id=\"3\"><text xml:space=\"preserve\">Ancien titre</text></g>",
				"<g class=\"node\" id=\"4\"><text xml:space=\"preserve\">Cause (fr)</text></g>",
				"<g class=\"node\" id=\"5\"><text xml:space=\"preserve\">Conclusion (de)</text></g>",
				"<g class=\"node\" id=\"99\"><text xml:space=\"preserve\">Fantôme</text></g>",
				"<g class=\"node\" id=\"7\"><text xml:space=\"preserve\"></text></g>",
				"<g class=\"node\" id=\"8\"><text xml:space=\"preserve\">\u00A0</text></g>");

			var tempDir = Path.Combine(Path.GetTempPath(), "MindmapCardLabelContractTests", Path.GetRandomFileName());
			Directory.CreateDirectory(tempDir);
			var svgPath = Path.Combine(tempDir, "synthetic.content.svg");
			try
			{
				File.WriteAllText(svgPath,
					"<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n<svg xmlns=\"http://www.w3.org/2000/svg\">\n" + body + "\n</svg>\n");

				var (nodes, violations) = MeasureLabels(svgPath, expected, AllowedFallbackBadges());

				nodes.Should().Be(8, "les huit groupes class=node du témoin sont lus");
				violations.Should().HaveCount(6,
					"le témoin porte exactement six écarts (pk 3 périmé, pk 5 badge hors production, pk 99 id " +
					"inconnu, pk 6 rangée sans nœud, pk 7 cellule CSV vide, pk 8 cellule CSV réduite à un blanc " +
					"insécable) ; pk 1 (coupé en deux <text> + badge en), pk 2 (titre nu) et pk 4 (badge fr d'un " +
					"autre hop) restent verts");
				violations.Should().Contain(v => v.Contains("pk 3") && v.Contains("Ancien titre"),
					"une étiquette périmée (texte d'hier, CSV d'aujourd'hui) doit être vue");
				violations.Should().Contain(v => v.Contains("pk 5") && v.Contains("Conclusion (de)"),
					"un badge que la production ne rend jamais doit être vu");
				violations.Should().Contain(v => v.Contains("pk 99"),
					"un nœud dont l'id n'existe pas dans le CSV doit être vu (pas de trou silencieux)");
				violations.Should().Contain(v => v.Contains("pk 6"),
					"une rangée du CSV sans nœud dans le SVG doit être vue");
				violations.Should().Contain(v => v.Contains("pk 7 : cellule CSV vide"),
					"un nœud dont la cellule CSV est vide doit être vu : sans la garde, « vide == vide » passerait");
				violations.Should().Contain(v => v.Contains("pk 8 : cellule CSV vide"),
					"une cellule CSV réduite à un blanc insécable est vide pour le lecteur : la garde doit la " +
					"voir comme la cellule vide (un IsNullOrEmpty à la place de IsNullOrWhiteSpace la " +
					"laisserait passer)");
			}
			finally
			{
				if (File.Exists(svgPath))
				{
					File.Delete(svgPath);
				}
				if (Directory.Exists(tempDir))
				{
					Directory.Delete(tempDir);
				}
			}
		}

		// ── Le détecteur (pur sur un chemin de SVG — calibrable sur une carte fabriquée) ──────

		internal sealed record ExpectedLabel(string Id, string Title, string CsvCell);

		/// <summary>
		/// La forme des badges que la production peut écrire : vide, ou le badge d'un des deux
		/// hops de repli — dérivée de <see cref="MindMapLinkBadge.GetBadge"/> sur deux items
		/// fabriqués (lien natif servi ; repli en ; repli fr), jamais recopiée.
		/// </summary>
		internal static string[] AllowedFallbackBadges()
		{
			return new[]
			{
				MindMapLinkBadge.GetBadge(new Fallacy { LinkRu = "https://example.org/ru" }, "ru"),
				MindMapLinkBadge.GetBadge(new Fallacy { LinkEn = "https://example.org/en" }, "ru"),
				MindMapLinkBadge.GetBadge(new Fallacy { LinkFr = "https://example.org/fr" }, "ru"),
			};
		}

		/// <summary>
		/// L'étiquette visible d'un nœud : concaténation SANS séparateur de ses <c>&lt;text&gt;</c>
		/// directs — la règle de <see cref="MindMapSvgItemPairing"/> (Batik coupe une longue
		/// étiquette en plusieurs lignes ; une espace de jointure serait inventée).
		/// </summary>
		internal static string LabelOf(XElement g)
		{
			return string.Join("", g.Elements(Svg + "text").Select(t => t.Value));
		}

		/// <summary>
		/// Détecteur : nœuds lus + violations nominatives. Chaque <c>&lt;g class="node"&gt;</c>
		/// doit avoir un <c>id</c> présent au CSV, une étiquette ÉGALE à la cellule CSV de sa
		/// rangée, éventuellement suivie d'un des <paramref name="allowedBadges"/> ; chaque
		/// rangée attendue doit avoir son nœud (bijection). Une cellule CSV vide ou absente est
		/// une violation à part : sur une telle rangée l'égalité ne prouve rien (« vide ==
		/// vide », ou le badge seul).
		/// </summary>
		internal static (int Nodes, List<string> Violations) MeasureLabels(string svgPath,
			IReadOnlyList<ExpectedLabel> expected, IReadOnlyList<string> allowedBadges)
		{
			var byId = expected.ToDictionary(e => e.Id, StringComparer.Ordinal);
			var document = XDocument.Load(svgPath, LoadOptions.None);
			var nodes = 0;
			var violations = new List<string>();
			var seen = new HashSet<string>(StringComparer.Ordinal);
			foreach (var g in document.Descendants(Svg + "g"))
			{
				if ((string?)g.Attribute("class") != "node")
				{
					continue;
				}
				nodes++;
				var id = ((string?)g.Attribute("id") ?? "").Trim();
				seen.Add(id);
				if (!byId.TryGetValue(id, out var e))
				{
					violations.Add($"pk {id} : nœud du SVG sans rangée CSV (id absent du CSV)");
					continue;
				}
				var label = LabelOf(g);
				if (string.IsNullOrWhiteSpace(e.CsvCell))
				{
					// Garde « cellule vide » : sans elle, « vide == vide » passe — et une étiquette
					// réduite à un badge passe aussi ("" + badge). Une rangée sans texte ne prouve rien.
					violations.Add(
						$"pk {id} : cellule CSV vide ou absente — l'étiquette « {label} » n'a aucune cellule à égaler " +
						"(« vide == vide », ou le badge seul, passeraient sans prouver)");
					continue;
				}
				if (!allowedBadges.Any(b => string.Equals(label, e.CsvCell + b, StringComparison.Ordinal)))
				{
					violations.Add(
						$"pk {id} : étiquette « {label} » n'est pas la cellule CSV « {e.CsvCell} » " +
						$"(ni cette cellule + badge de repli « {string.Join(" » / « ", allowedBadges.Where(b => b.Length > 0))} »)");
				}
			}
			foreach (var e in expected.Where(e => !seen.Contains(e.Id)))
			{
				violations.Add($"pk {e.Id} : rangée CSV sans nœud dans le SVG (cellule attendue « {e.CsvCell} »)");
			}
			return (nodes, violations);
		}

		private static void CheckMap(string language, string svgRelativePath, List<IMindMapItem> items,
			Func<IMindMapItem, string> titleFunc, IReadOnlyDictionary<string, string> rawCellByPk, int expectedNodes)
		{
			var expected = items.Select(item =>
			{
				var id = (item.Id ?? "").Trim();
				var title = titleFunc(item) ?? "";
				rawCellByPk.TryGetValue(id, out var cell);
				return new ExpectedLabel(id, title, cell ?? "");
			}).ToList();

			expected.Where(e => !string.Equals(e.Title, e.CsvCell, StringComparison.Ordinal))
				.Select(e => $"pk {e.Id} : titre localisé « {e.Title} » ≠ cellule CSV « {e.CsvCell} »")
				.Should().BeEmpty(
					$"{language} : le titre que TitleFunc lit pour la production doit être la cellule CSV de la rangée — " +
					"une dérive ici ferait comparer l'étiquette à autre chose qu'une cellule du CSV");

			var svgPath = Path.Combine(TestRepoRoot.Find(), "Cards", "Fallacies", "Mindmaps", svgRelativePath);
			File.Exists(svgPath).Should().BeTrue($"la carte committée de {language} doit exister : {svgRelativePath}");

			var (nodes, violations) = MeasureLabels(svgPath, expected, AllowedFallbackBadges());

			nodes.Should().Be(expectedNodes,
				$"anti-vacuité : {svgRelativePath} compte exactement {expectedNodes} nœuds « class=node » (épinglé le 17/12) — " +
				"un SVG vide rendrait cette porte verte sans prouver");

			violations.Should().BeEmpty(
				$"{svgRelativePath} : chaque étiquette doit être la cellule CSV de sa rangée plus un badge de repli de " +
				"langue facultatif (MindMapLinkBadge.GetBadge) — contrat P24-125 (#2438). Une étiquette périmée (mode " +
				"patch sans re-dérivation, CSV changé depuis) rend cette porte rouge ; régénérer la carte, ne jamais " +
				"effacer cette ligne");
		}

		// ── Chargement du corpus (mêmes tolérances que BadgePairingFullCorpusTests) ──────────

		private static CsvConfiguration NewCsvConfig()
		{
			return new CsvConfiguration(CultureInfo.InvariantCulture)
			{
				HeaderValidated = null,
				MissingFieldFound = null,
				BadDataFound = null,
			};
		}

		private static List<Fallacy> LoadFallacies()
		{
			var csvPath = Path.Combine(TestRepoRoot.Find(), "Cards", "Fallacies",
				"Argumentum Fallacies - Taxonomy.csv");
			File.Exists(csvPath).Should().BeTrue("la taxonomie committée est le corpus du contrat");
			using var reader = new StreamReader(csvPath);
			using var csv = new CsvReader(reader, NewCsvConfig());
			csv.Context.RegisterClassMap<FallacyClassMap>();
			var records = new List<Fallacy>();
			while (csv.Read())
			{
				var record = csv.GetRecord<Fallacy>();
				if (record != null)
				{
					records.Add(record);
				}
			}
			return records;
		}

		private static List<Virtue> LoadVirtues()
		{
			var csvPath = Path.Combine(TestRepoRoot.Find(), "Cards", "Fallacies",
				"Argumentum Virtues - Taxonomy.csv");
			File.Exists(csvPath).Should().BeTrue("la taxonomie committée est le corpus du contrat");
			using var reader = new StreamReader(csvPath);
			using var csv = new CsvReader(reader, NewCsvConfig());
			csv.Context.RegisterClassMap<VirtueClassMap>();
			var records = new List<Virtue>();
			while (csv.Read())
			{
				var record = csv.GetRecord<Virtue>();
				if (record != null)
				{
					records.Add(record);
				}
			}
			return records;
		}

		/// <summary>Cellule brute d'une colonne du CSV, par PK — la « cellule du CSV » au sens littéral.</summary>
		private static Dictionary<string, string> LoadRawCells(string csvFileName, string pkColumn, string valueColumn)
		{
			var csvPath = Path.Combine(TestRepoRoot.Find(), "Cards", "Fallacies", csvFileName);
			using var reader = new StreamReader(csvPath);
			using var csv = new CsvReader(reader, NewCsvConfig());
			var cells = new Dictionary<string, string>(StringComparer.Ordinal);
			foreach (var record in csv.GetRecords<dynamic>())
			{
				var row = (IDictionary<string, object>)record;
				var pk = (row[pkColumn]?.ToString() ?? "").Trim();
				cells[pk] = row[valueColumn]?.ToString() ?? "";
			}
			return cells;
		}

		/// <summary>
		/// Le config localisé de production : chaque entrée <c>MindMapLocalization</c> appliquée
		/// pour <paramref name="language"/>, exactement comme le pipeline avant de générer une carte.
		/// </summary>
		private static FallacyMindMapDocumentConfig LocalizedFallacyConfig(string language)
		{
			var config = new FallacyMindMapDocumentConfig();
			foreach (var localization in new AssetConverterConfig().LocalizationConfig.MindMapLocalization)
			{
				localization.DoReflectionTranslate(config, language);
			}
			return config;
		}

		private static VirtueMindMapDocumentConfig LocalizedVirtueConfig(string language)
		{
			var config = new VirtueMindMapDocumentConfig();
			foreach (var localization in new AssetConverterConfig().LocalizationConfig.MindMapLocalization)
			{
				localization.DoReflectionTranslate(config, language);
			}
			return config;
		}
	}
}
