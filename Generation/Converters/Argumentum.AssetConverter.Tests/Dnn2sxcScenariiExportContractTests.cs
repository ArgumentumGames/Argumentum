using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Xml.Linq;
using Argumentum.AssetConverter.Dnn2sxc;
using Argumentum.AssetConverter.Entities;
using FluentAssertions;
using Xunit;
using Xunit.Abstractions;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// #136 partie 1, PR 3 — contrat de l'export Dnn2sxc SCENARII. Spécificité mesurée : le CSV ne
	/// porte que les feuilles — 167 chemins de profondeur 3, tous distincts, <b>sans rangées « 1 »
	/// ni « 1.1 »</b> — alors que le moteur résout chaque parent : les 7 catégories et 21
	/// sous-catégories sont synthétisées depuis les colonnes catégorie/sous-catégorie de la
	/// première rangée de chaque groupe (<see cref="Dnn2sxcSyntheticGroupRow"/>). Total attendu
	/// par culture : 1 racine + 7 + 21 + 167 = 196.
	/// </summary>
	/// <remarks>
	/// <para><b>Projection</b> : titre → Name, contexte → Description, enjeu → Example. 5 cultures
	/// (fr/en/ru/pt/es — l'entité <c>Scenario</c> n'expose pas d'ar/fa/zh).</para>
	/// <para><b>Ce que cette suite ne prouve pas</b> : l'acceptation par 2sxc v21 sur le portail
	/// (partie 2 de #136), ni la fidélité des noms de sous-catégorie au-delà de la première
	/// rangée de chaque groupe (choix de synthèse documenté, pas une mesure ligne à ligne).</para>
	/// </remarks>
	public class Dnn2sxcScenariiExportContractTests
	{
		private readonly ITestOutputHelper _output;

		public Dnn2sxcScenariiExportContractTests(ITestOutputHelper output)
		{
			_output = output;
		}

		private static string Repo => TestRepoRoot.Find();

		private static string CsvPath => Path.Combine(Repo,
			"Cards", "Scenarii", "Argumentum Scenarii - Cards.csv");

		private static string MasterCulture => new Dnn2sxcConfig().Scenarii.Cultures[0].Culture;

		private static string Val(XElement entity, string childName)
		{
			return entity.Element(childName)?.Value ?? string.Empty;
		}

		/// <summary>Config Scenarii seule (Fallacies/Virtues désactivées), export temporaire.</summary>
		private static Dnn2sxcConfig NewConfig(string exportPath)
		{
			return new Dnn2sxcConfig
			{
				Fallacies = new Dnn2sxcTaxonomyExportConfig(), // désactivée : CsvPath vide
				Virtues = new Dnn2sxcTaxonomyExportConfig(),   // désactivée : CsvPath vide
				Rules = new Dnn2sxcTaxonomyExportConfig(),     // désactivée : CsvPath vide (PR 4)
				Scenarii = new Dnn2sxcTaxonomyExportConfig
				{
					EntityTypeName = "Scenario",
					RootName = "Scenarii",
					ContextKey = "scenario",
					CsvPath = CsvPath,
					ImportPath = "", // pas de fixture d'époque — bootstrap de racine
					ExportPath = exportPath,
					Cultures = new Dnn2sxcConfig().Scenarii.Cultures,
				},
			};
		}

		private static string TempExportPath()
		{
			return Path.Combine(Path.GetTempPath(), $"dnn2sxc-scenarii-{Guid.NewGuid():N}.xml");
		}

		private static System.Collections.Generic.List<XElement> ExportEntities(XDocument document)
		{
			return document.Root!.Elements("Entity").ToList();
		}

		[Fact]
		public void Regenerated_Export_Is_Valid_Xml_Even_Over_A_Longer_Previous_File()
		{
			var exportPath = TempExportPath();
			try
			{
				File.WriteAllText(exportPath, new string('x', 2_000_000)); // contrôle inverse troncature

				NewConfig(exportPath).Apply();

				var loaded = XDocument.Load(exportPath); // lève si invalide — c'est le fait
				loaded.Root!.Name.LocalName.Should().Be("SexyContentData");
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		[Fact]
		public void Every_Culture_Carries_Root_Plus_Synthetic_Groups_Plus_Every_Leaf()
		{
			var exportPath = TempExportPath();
			try
			{
				NewConfig(exportPath).Apply();

				var leaves = Scenario.Load(CsvPath).Count;
				var categories = Scenario.Load(CsvPath).Select(s => s.path.Split('.')[0]).Distinct().Count();
				var subcategories = Scenario.Load(CsvPath)
					.Select(s => s.path.Substring(0, s.path.LastIndexOf('.'))).Distinct().Count();
				var expectedPerCulture = 1 + categories + subcategories + leaves;

				var byCulture = ExportEntities(XDocument.Load(exportPath))
					.GroupBy(e => Val(e, "Language"))
					.ToDictionary(g => g.Key, g => g.ToList());

				var scopeCultures = new[] { "en-US", "fr-FR", "ru-RU", "pt-BR", "es-ES", "ar-SA", "fa-IR", "zh-CN" };

				_output.WriteLine($"CSV: {leaves} feuilles, {categories} catégories, {subcategories} sous-catégories ; cultures: {string.Join(", ", byCulture.Select(p => $"{p.Key}={p.Value.Count}"))}");

				byCulture.Keys.Should().BeEquivalentTo(scopeCultures,
					"aucune culture ne préexiste (pas de fixture) : exactement les 8 du corpus");
				foreach (var culture in scopeCultures)
				{
					byCulture[culture].Count.Should().Be(expectedPerCulture,
						$"{culture} : racine + {categories} catégories + {subcategories} sous-catégories synthétisées + {leaves} feuilles");
				}
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		[Fact]
		public void Hierarchy_Parents_All_Resolve_Inside_The_Export()
		{
			// LA garde du choix de synthèse : sans les rangées de groupe, « 1.1.1 » chercherait
			// son parent « 1.1 » inexistant et le moteur lèverait KeyNotFoundException.
			var exportPath = TempExportPath();
			try
			{
				NewConfig(exportPath).Apply();

				var entities = ExportEntities(XDocument.Load(exportPath));
				var guids = entities.Select(e => Val(e, "Guid")).ToHashSet();

				var unresolved = entities
					.Select(e => Val(e, "Parent"))
					.Where(p => !string.IsNullOrEmpty(p) && !guids.Contains(p))
					.ToList();

				unresolved.Should().BeEmpty(
					"un Parent qui ne pointe aucun Guid de l'export casse l'arbre à l'import 2sxc — {0} non résolu(s)",
					string.Join(", ", unresolved.Take(3)));
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		[Fact]
		public void Two_Runs_Produce_A_Byte_Identical_Export()
		{
			var first = TempExportPath();
			var second = TempExportPath();
			try
			{
				NewConfig(first).Apply();
				NewConfig(second).Apply();

				File.ReadAllBytes(first).Should().Equal(File.ReadAllBytes(second),
					"Guid déterministes + synthèse déterministe (ordre CSV, première rangée de chaque groupe)");
			}
			finally
			{
				File.Delete(first);
				File.Delete(second);
			}
		}

		[Fact]
		public void Synthetic_Categories_Carry_Their_Localized_Names()
		{
			var exportPath = TempExportPath();
			try
			{
				NewConfig(exportPath).Apply();

				var entities = ExportEntities(XDocument.Load(exportPath));
				var masterRoots = entities.Where(e => Val(e, "Language") == MasterCulture
					&& string.IsNullOrEmpty(Val(e, "Parent"))).ToList();
				masterRoots.Should().HaveCount(1, "une seule racine, nommée par config (le CSV Scenarii n'a pas de rangée 0)");
				Val(masterRoots[0], "Name").Should().Be(new Dnn2sxcConfig().Scenarii.RootName);

				// Témoins verbatim du corpus (mesurés avant la PR) : la catégorie 1 « histoire » et
				// la première feuille « La mère de César et Cléopâtre ».
				var fr = entities.Where(e => Val(e, "Language") == "fr-FR").ToList();
				fr.Should().Contain(e => Val(e, "Name") == "histoire",
					"la catégorie de niveau 1 porte le nom français de la colonne catégorie");
				fr.Should().Contain(e => Val(e, "Name") == "La mère de César et Cléopâtre",
					"témoin feuille verbatim du corpus");
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		[Fact]
		public void Every_Entity_Of_Every_Culture_Carries_A_Localized_Name()
		{
			var exportPath = TempExportPath();
			try
			{
				NewConfig(exportPath).Apply();

				var entities = ExportEntities(XDocument.Load(exportPath));

				entities.Where(e => string.IsNullOrEmpty(Val(e, "Name")))
					.Should().BeEmpty("chaque entité, chaque culture, porte son Name localisé");
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		private const string NilGuid = "00000000-0000-0000-0000-000000000000";

		/// <summary>
		/// Empreinte SHA-256 de la table ENTIÈRE <c>path;guid</c> du CSV des scénarios : les 167 lignes
		/// triées par ordinal, jointes par un saut de ligne, sans saut final. #2581 dit « frappée une
		/// fois » : quatre témoins ne figeaient que quatre lignes. Un changement délibéré se paie d'une
		/// constante à recalculer — la valeur lue est dans le message d'échec.
		/// </summary>
		private const string GuidTableFingerprint =
			"cdccc7ec2c3c5f77dedb4213ea8cc7e77cb5dd10bbd7f55a12724298314316f9";

		/// <summary>Les couples path → guid du CSV, en ordre de fichier.</summary>
		private static IReadOnlyList<(string Path, string Guid)> LoadGuidTable()
		{
			var csv = new HarvestCardIdsCsv(CsvPath);
			var paths = csv.LoadColumn("path");
			var guids = csv.LoadColumn("guid");
			if (paths.Count != guids.Count)
			{
				throw new InvalidOperationException(
					$"Le CSV Scenarii porte {paths.Count} path et {guids.Count} guid : rangée déchirée.");
			}
			return paths.Zip(guids, (path, guid) => (path, guid)).ToList();
		}

		/// <summary>SHA-256 (hex minuscule) des lignes « path;guid » triées par ordinal, jointes par « \n », sans saut final.</summary>
		internal static string FingerprintOf(IReadOnlyList<(string Path, string Guid)> table)
		{
			var joined = string.Join("\n", table.Select(t => t.Path + ";" + t.Guid).OrderBy(line => line, StringComparer.Ordinal));
			using var sha = System.Security.Cryptography.SHA256.Create();
			return string.Concat(sha.ComputeHash(Encoding.UTF8.GetBytes(joined)).Select(b => b.ToString("x2")));
		}

		private static bool IsCanonicalGuid(string guid)
		{
			return Guid.TryParseExact(guid, "D", out var parsed) && parsed.ToString("D") == guid;
		}

		/// <summary>
		/// Violations de la colonne <c>guid</c>, une par famille, lisibles ; vide = table saine.
		/// </summary>
		internal static List<string> GuidColumnViolations(IReadOnlyList<(string Path, string Guid)> table, int expectedRows)
		{
			var violations = new List<string>();
			if (table.Count != expectedRows)
			{
				violations.Add($"la table porte {table.Count} lignes de guid, {expectedRows} attendues");
			}

			var guids = table.Select(t => t.Guid).ToList();
			var paths = table.Select(t => t.Path).ToList();
			var empty = table.Where(t => string.IsNullOrWhiteSpace(t.Guid)).Select(t => t.Path).ToList();
			if (empty.Count > 0)
			{
				violations.Add($"{empty.Count} guid vide(s) : {string.Join(", ", empty.Take(3))}");
			}

			var notCanonical = table.Where(t => !IsCanonicalGuid(t.Guid)).Select(t => t.Path).ToList();
			if (notCanonical.Count > 0)
			{
				violations.Add($"{notCanonical.Count} guid non canonique(s) — pas un GUID minuscule en format D : {string.Join(", ", notCanonical.Take(3))}");
			}

			// « UUID v4 » était vrai du fichier, pas de la garde : TryParseExact accepte toute version,
			// toute variante et le GUID nul.
			var wrongVersion = table.Where(t => IsCanonicalGuid(t.Guid) && t.Guid[14] != '4').Select(t => t.Path).ToList();
			if (wrongVersion.Count > 0)
			{
				violations.Add($"{wrongVersion.Count} guid ne sont pas de version 4 : {string.Join(", ", wrongVersion.Take(3))}");
			}

			var wrongVariant = table.Where(t => IsCanonicalGuid(t.Guid) && "89ab".IndexOf(t.Guid[19], StringComparison.Ordinal) < 0)
				.Select(t => t.Path).ToList();
			if (wrongVariant.Count > 0)
			{
				violations.Add($"{wrongVariant.Count} guid hors variante RFC 4122 (8, 9, a ou b) : {string.Join(", ", wrongVariant.Take(3))}");
			}

			var nil = table.Where(t => t.Guid == NilGuid).Select(t => t.Path).ToList();
			if (nil.Count > 0)
			{
				violations.Add($"{nil.Count} GUID nul : {string.Join(", ", nil.Take(3))}");
			}

			var distinctGuids = guids.Distinct(StringComparer.Ordinal).Count();
			if (distinctGuids != guids.Count)
			{
				violations.Add($"{guids.Count} guid, {distinctGuids} distincts seulement : un guid sert deux feuilles");
			}

			var distinctPaths = paths.Distinct(StringComparer.Ordinal).Count();
			if (distinctPaths != paths.Count)
			{
				violations.Add($"{paths.Count} path, {distinctPaths} distincts seulement");
			}

			var fingerprint = FingerprintOf(table);
			if (fingerprint != GuidTableFingerprint)
			{
				violations.Add(
					$"empreinte de la table path → guid : {fingerprint}, attendue {GuidTableFingerprint} — un guid a été échangé ou re-tiré depuis la frappe ; " +
					"changement délibéré : le dire dans la PR et remplacer la constante");
			}

			return violations;
		}

		private static string GuidOf(IReadOnlyList<(string Path, string Guid)> table, string path)
		{
			return table.Single(t => t.Path == path).Guid;
		}

		/// <summary>Un autre GUID de même forme (version, variante, casse) : il ne doit déranger que la famille visée.</summary>
		private static string Redraw(string guid)
		{
			return (guid[0] == '0' ? '1' : '0') + guid.Substring(1);
		}

		private static string WithChar(string guid, int index, char value)
		{
			return guid.Substring(0, index) + value + guid.Substring(index + 1);
		}

		/// <summary>
		/// #2581 (P24-122) : le CSV des scénarios porte la colonne <c>guid</c>, frappée une fois et
		/// committée pour être relue en revue. Elle est en <b>dernière</b> colonne : <c>path</c> reste
		/// la première (des instruments de test la lisent en <c>GetField(0)</c>). « Frappée une fois »
		/// porte sur la table ENTIÈRE : une empreinte fige les 167 couples path → guid ; quatre
		/// témoins nommés disent lequel a bougé quand c'est l'un d'eux.
		/// </summary>
		[Fact]
		public void The_Csv_Carries_A_Unique_Stable_Guid_Column()
		{
			var csv = new HarvestCardIdsCsv(CsvPath);
			var header = csv.ReadHeader();
			header.Should().Contain("guid", "le CSV Scenarii porte la colonne guid");
			header[header.Count - 1].Should().Be("guid",
				"guid est la dernière colonne : path reste la première, lue en GetField(0) par des instruments de test");
			header[0].Should().Be("path", "path reste la première colonne du CSV Scenarii");
			var table = LoadGuidTable();
			var leaves = Scenario.Load(CsvPath).Count;

			leaves.Should().Be(167, "le corpus porte 167 feuilles (chemins de profondeur 3), mesuré le 17/12");
			var violations = GuidColumnViolations(table, leaves);
			violations.Should().BeEmpty("la colonne guid du CSV Scenarii est saine : {0}",
				string.Join(" ; ", violations));

			var byPath = table.ToDictionary(t => t.Path, t => t.Guid, StringComparer.Ordinal);
			byPath["1.1.1"].Should().Be("e4d93cfd-9c3c-4beb-89cd-dd20d19c8d45", "témoin path → guid, lui depuis le CSV");
			byPath["1.1.2"].Should().Be("8f1fee5f-edd7-482c-b2c3-62b80eb71adf");
			byPath["4.1.1"].Should().Be("e6c5a4b1-8f47-4053-bf81-5268ef8128c4");
			byPath["7.3.5"].Should().Be("2f3fa8a4-29a4-4966-86e5-9521a699c556");
		}

		/// <summary>
		/// Témoin inverse de <see cref="GuidColumnViolations"/> : sur des copies EN MÉMOIRE de la vraie
		/// table, chaque mutation d'une ligne NON témoin est vue, et par sa propre famille de violation.
		/// Sans l'empreinte et les contrôles de forme, les quatre témoins ci-dessus laissaient passer
		/// l'échange ou le re-tirage des 163 autres lignes, un nibble de version ou de variante, un
		/// GUID nul (banc de mutants de la revue NanoClaw <c>6397584833</c>).
		/// </summary>
		[Theory]
		[InlineData("échange de deux guid non témoins")]
		[InlineData("re-tirage d'un guid non témoin")]
		[InlineData("re-tirage des 163 guid non témoins")]
		[InlineData("version 1 sur un guid non témoin")]
		[InlineData("variante c sur un guid non témoin")]
		[InlineData("GUID nul sur un guid non témoin")]
		public void The_Guid_Guard_Sees_Every_Row_Not_Only_Its_Witnesses(string mutation)
		{
			var table = LoadGuidTable();
			var baseline = GuidColumnViolations(table, table.Count);
			baseline.Should().BeEmpty("le point de départ est la table saine : {0}", string.Join(" ; ", baseline));

			const string left = "1.3.1";  // deux lignes NON témoins, citées par la revue
			const string right = "3.1.9";
			var witnesses = new HashSet<string>(StringComparer.Ordinal) { "1.1.1", "1.1.2", "4.1.1", "7.3.5" };
			witnesses.Should().NotContain(left).And.NotContain(right);

			var mutated = mutation switch
			{
				"échange de deux guid non témoins" =>
					table.Select(t => t.Path == left ? (t.Path, GuidOf(table, right))
						: t.Path == right ? (t.Path, GuidOf(table, left)) : t).ToList(),
				"re-tirage d'un guid non témoin" =>
					table.Select(t => t.Path == left ? (t.Path, Redraw(t.Guid)) : t).ToList(),
				"re-tirage des 163 guid non témoins" =>
					table.Select(t => witnesses.Contains(t.Path) ? t : (t.Path, Redraw(t.Guid))).ToList(),
				"version 1 sur un guid non témoin" =>
					table.Select(t => t.Path == left ? (t.Path, WithChar(t.Guid, 14, '1')) : t).ToList(),
				"variante c sur un guid non témoin" =>
					table.Select(t => t.Path == left ? (t.Path, WithChar(t.Guid, 19, 'c')) : t).ToList(),
				"GUID nul sur un guid non témoin" =>
					table.Select(t => t.Path == left ? (t.Path, NilGuid) : t).ToList(),
				_ => throw new ArgumentOutOfRangeException(nameof(mutation), mutation, "mutation inconnue"),
			};

			var violations = GuidColumnViolations(mutated, table.Count);
			var family = mutation switch
			{
				"version 1 sur un guid non témoin" => "version 4",
				"variante c sur un guid non témoin" => "variante",
				"GUID nul sur un guid non témoin" => "nul",
				_ => "empreinte",
			};
			violations.Should().Contain(v => v.Contains(family),
				"« {0} » doit être vue par sa propre famille ; violations lues : {1}", mutation, string.Join(" ; ", violations));
			if (family == "empreinte")
			{
				// L'échange et le re-tirage laissent 167 guid bien formés et distincts : sans l'empreinte, rien ne les voit.
				violations.Should().NotContain(v => v.Contains("distincts seulement") || v.Contains("canonique"),
					"la mutation ne crée ni doublon ni forme fausse : {0}", string.Join(" ; ", violations));
			}
		}
	}
}
