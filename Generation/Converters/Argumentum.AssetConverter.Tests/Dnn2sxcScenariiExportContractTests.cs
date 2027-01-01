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
	/// <para><b>Vocabulaire</b> (P24-191, #2581) : l'export écrit les attributs que le type
	/// <c>Scenario</c> de 2021 déclare — <c>Title</c>, <c>Context</c>, <c>Issue</c>,
	/// <c>Suggestion</c>, <c>SmoothTalker</c>, <c>Drawer</c> — et la hiérarchie passe par les deux
	/// relations du type, <c>Category</c> et <c>Subcategory</c>. Les 8 cultures sont exportées.</para>
	/// <para><b>Ce que cette suite ne prouve pas</b> : l'acceptation par 2sxc sur le portail, ni la
	/// décision du mainteneur qui a fait passer « Le muffin au cannabis » du groupe « 7.2 » au
	/// groupe « 7.1 » (Q-MUFFIN, 29/12) — appliquée le 01/01/2027 dans le corpus, l'export et ce
	/// test, qui ne verrait plus rien à épingler :
	/// <see cref="The_Label_Is_Constant_On_Every_Path"/>.</para>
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
			// La config PRODUCTION, rien recopié (P24-204 : vocabulaire du type, relations, clé,
			// culture des relations). Une copie propriété par propriété vivait ici : celle des
			// Sophismes a raté le `WriteOrder` ajouté par P24-204, et l'export du test a perdu ses
			// 1 407 <Order> sans qu'aucun fait structurel ne le voie. La config réelle est donc prise
			// telle quelle ; les autres taxonomies y voient leur CsvPath vidé — le commutateur d'Apply.
			return TaxonomyProbe.ConfigWithOnly("Scenarii", exportPath);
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
		public void Hierarchy_Relations_All_Resolve_Inside_The_Export()
		{
			// LA garde du choix de synthèse, sous le nouveau vocabulaire : le type `Scenario` de
			// 2021 ne déclare pas `Parent` — la hiérarchie passe par les deux relations qu'il
			// déclare, `Category` et `Subcategory`. Sans les rangées de groupe, « 1.1.1 » ne
			// trouverait pas sa catégorie « 1 » et le moteur lèverait.
			var exportPath = TempExportPath();
			try
			{
				NewConfig(exportPath).Apply();

				var entities = ExportEntities(XDocument.Load(exportPath));
				var guids = entities.Select(e => Val(e, "Guid")).ToHashSet();

				var unresolved = entities
					.SelectMany(e => new[] { Val(e, "Category"), Val(e, "Subcategory") })
					.Where(p => !string.IsNullOrEmpty(p) && !guids.Contains(p))
					.ToList();

				unresolved.Should().BeEmpty(
					"une relation qui ne pointe aucun Guid de l'export casse l'arbre à l'import 2sxc — {0} non résolu(s)",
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
				// P24-204 : les relations ne sont écrites que dans le bloc de la culture des
				// relations ; la racine s'y distingue par l'absence de Category et de Subcategory
				// (ailleurs, aucun bloc n'en porte).
				var relationCulture = new Dnn2sxcConfig().Scenarii.RelationCulture;
				var masterRoots = entities.Where(e => Val(e, "Language") == relationCulture
					&& string.IsNullOrEmpty(Val(e, "Category"))
					&& string.IsNullOrEmpty(Val(e, "Subcategory"))).ToList();
				masterRoots.Should().HaveCount(1, "une seule racine, nommée par config (le CSV Scenarii n'a pas de rangée 0)");
				Val(masterRoots[0], "Title").Should().Be(new Dnn2sxcConfig().Scenarii.RootName);

				// Témoins verbatim du corpus (mesurés avant la PR) : la catégorie 1 « histoire » et
				// la première feuille « La mère de César et Cléopâtre ».
				var fr = entities.Where(e => Val(e, "Language") == "fr-FR").ToList();
				fr.Should().Contain(e => Val(e, "Title") == "histoire",
					"la catégorie de niveau 1 porte le nom français de la colonne catégorie");
				fr.Should().Contain(e => Val(e, "Title") == "La mère de César et Cléopâtre",
					"témoin feuille verbatim du corpus");
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		[Fact]
		public void Every_Entity_Of_Every_Culture_Carries_A_Localized_Title()
		{
			var exportPath = TempExportPath();
			try
			{
				NewConfig(exportPath).Apply();

				var entities = ExportEntities(XDocument.Load(exportPath));

				entities.Where(e => string.IsNullOrEmpty(Val(e, "Title")))
					.Should().BeEmpty("chaque entité, chaque culture, porte son Title localisé");
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		private const string NilGuid = "00000000-0000-0000-0000-000000000000";

		/// <summary>
		/// Les attributs que le type <c>Scenario</c> de 2021 déclare, mesurés sur la base servie
		/// le 28/12/2026 par web2 (<c>tools/2581-w2-70-types-cle.py</c>, modèle
		/// <c>CHAMPS_SCENARIO</c>) : <c>Title</c> (l'attribut titre), <c>Category</c> et
		/// <c>Subcategory</c> (relations <c>Entity</c>), <c>Original</c> (relation), <c>Smooth
		/// talker</c>, <c>Drawer</c>, <c>Context</c>, <c>Issue</c>, <c>Suggestion</c>. L'importeur
		/// parcourt les attributs <b>du type</b> et cherche chacun dans le bloc : un élément d'un
		/// autre nom n'est jamais lu — ni erreur, ni ligne de journal.
		/// </summary>
		private static readonly string[] AttributsDuType2021 =
		{
			"Title", "Category", "Subcategory", "Original", "Smooth talker", "Drawer",
			"Context", "Issue", "Suggestion",
		};

		[Fact]
		public void The_Export_Speaks_The_Vocabulary_Of_The_Type_Of_2021()
		{
			var exportPath = TempExportPath();
			try
			{
				NewConfig(exportPath).Apply();

				var entities = ExportEntities(XDocument.Load(exportPath));
				var elements = entities
					.SelectMany(e => e.Elements().Select(c => c.Name.LocalName))
					.Where(n => n != "Guid" && n != "Language")
					.ToHashSet(StringComparer.Ordinal);

				elements.Should().NotContain(new[] { "Name", "Description", "Example", "Parent" },
					"le type `Scenario` de 2021 ne déclare ni `Name`, ni `Description`, ni `Example`, ni "
					+ "`Parent` : l'importeur les perdrait sans un message");

				// Le seul écart qui reste est le NOM de l'attribut « Smooth talker » : un nom
				// d'élément XML ne peut pas porter d'espace. Le fichier porte donc `SmoothTalker`,
				// et le type devra déclarer ce nom (une pose, geste de web2) pour que la colonne
				// arrive au site.
				var absentsDuType = elements
					.Except(AttributsDuType2021.Concat(new[] { "ScenarioGuid" }))
					.OrderBy(n => n, StringComparer.Ordinal)
					.ToList();
				absentsDuType.Should().BeEquivalentTo(new[] { "SmoothTalker" },
					"un seul écart, celui du nom de l'attribut « Smooth talker » (#2581, P24-191)");

				var absentsDeLExport = AttributsDuType2021
					.Except(elements)
					.OrderBy(n => n, StringComparer.Ordinal)
					.ToList();
				absentsDeLExport.Should().BeEquivalentTo(new[] { "Original", "Smooth talker" },
					"`Original` n'a pas de source au CSV ; `Smooth talker` est l'attribut dont le nom "
					+ "ne peut pas être porté par un élément XML");
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		[Fact]
		public void Every_Leaf_Carries_Its_Suggestion_Its_Smooth_Talker_And_Its_Drawer_In_The_Eight_Cultures()
		{
			// Mesuré sur le CSV : les six colonnes projetées sont remplies sur les 167 rangées,
			// dans les huit langues. Avant #2581 (P24-191) le fichier n'en portait que trois, et la
			// suggestion n'y était pas du tout (0 suggestion sur 167).
			var exportPath = TempExportPath();
			try
			{
				NewConfig(exportPath).Apply();

				var entities = ExportEntities(XDocument.Load(exportPath));
				var cultures = new[] { "en-US", "fr-FR", "ru-RU", "pt-BR", "es-ES", "ar-SA", "fa-IR", "zh-CN" };

				foreach (var culture in cultures)
				{
					var leaves = entities
						.Where(e => Val(e, "Language") == culture && !string.IsNullOrEmpty(Val(e, "ScenarioGuid")))
						.ToList();
					leaves.Should().HaveCount(167, $"{culture} : 167 feuilles");
					foreach (var field in new[] { "Title", "Context", "Issue", "Suggestion", "SmoothTalker", "Drawer" })
					{
						leaves.Where(e => string.IsNullOrEmpty(Val(e, field)))
							.Should().BeEmpty($"{culture} : chaque feuille porte {field}");
					}
				}
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		[Fact]
		public void Every_Leaf_Points_To_Its_Category_And_Its_Subcategory()
		{
			// Les relations portent le GUID de l'entité visée : la catégorie (chemin « 1 ») et le
			// groupe (« 1.1 »). Une feuille qui pointe un autre nœud romprait l'arborescence du
			// site — et rien ne le dirait à l'import.
			//
			// Deux preuves, parce que le titre d'un nœud ne suffit pas à le nommer : il est celui
			// de la PREMIÈRE rangée de son groupe, et deux chemins du corpus portent deux
			// étiquettes pour leurs rangées (la famille « 4 », le groupe « 7.2 » — épinglés plus
			// bas) ; les nœuds « 7.1 » et « 7.2 » portent ainsi le même titre.
			//   1. le nœud visé porte l'une des étiquettes que le CSV donne au chemin ;
			//   2. la relation PARTITION les feuilles selon le chemin, dans la culture de
			//      relation — la seule où elle est écrite (P24-204 : l'import réel refuse une
			//      relation répétée dans une seconde langue) ; les feuilles d'un même chemin
			//      visent toutes la même entité, aucune feuille d'un autre chemin ne la vise, et
			//      les 7 cibles de familles (les 21 de groupes) sont deux à deux distinctes.
			//      Dans les 7 autres cultures, les 167 feuilles existent et ne portent AUCUNE
			//      relation.
			var exportPath = TempExportPath();
			try
			{
				NewConfig(exportPath).Apply();

				var production = new Dnn2sxcConfig().Scenarii;
				var relationCulture = production.RelationCulture;
				var entities = ExportEntities(XDocument.Load(exportPath));
				var master = entities.Where(e => Val(e, "Language") == MasterCulture).ToList();
				var titleByGuid = master
					.Where(e => !string.IsNullOrEmpty(Val(e, "Guid")))
					.ToDictionary(e => Val(e, "Guid"), e => Val(e, "Title"), StringComparer.Ordinal);

				var csv = new HarvestCardIdsCsv(CsvPath);
				var paths = csv.LoadColumn("path");
				var guids = csv.LoadColumn("guid");
				var categories = csv.LoadColumn("category");
				var subcategories = csv.LoadColumn("subcategory");

				var labelsByFamily = paths
					.Select((path, index) => (family: path.Split('.')[0], label: categories[index]))
					.GroupBy(x => x.family)
					.ToDictionary(g => g.Key, g => g.Select(x => x.label).ToHashSet(StringComparer.Ordinal));
				var labelsByGroup = paths
					.Select((path, index) => (group: path.Substring(0, path.LastIndexOf('.')), label: subcategories[index]))
					.GroupBy(x => x.group)
					.ToDictionary(g => g.Key, g => g.Select(x => x.label).ToHashSet(StringComparer.Ordinal));

				// 1. par le titre : la relation se lit sur le bloc de la culture de relation, le titre
				// du nœud visé sur la culture maîtresse.
				var related = entities
					.Where(e => Val(e, "Language") == relationCulture && !string.IsNullOrEmpty(Val(e, "ScenarioGuid")))
					.ToDictionary(e => Val(e, "ScenarioGuid"), e => e, StringComparer.Ordinal);
				related.Should().HaveCount(167, $"{relationCulture} : 167 feuilles, la culture de relation comprise");
				for (var i = 0; i < paths.Count; i++)
				{
					var family = paths[i].Split('.')[0];
					var group = paths[i].Substring(0, paths[i].LastIndexOf('.'));
					var leaf = related[guids[i]];

					titleByGuid.Should().ContainKey(Val(leaf, "Category"),
						$"{paths[i]} : la relation Category vise une entité absente de l'export");
					labelsByFamily[family].Should().Contain(titleByGuid[Val(leaf, "Category")],
						$"{paths[i]} : la relation Category vise le nœud de la famille « {family} »");

					titleByGuid.Should().ContainKey(Val(leaf, "Subcategory"),
						$"{paths[i]} : la relation Subcategory vise une entité absente de l'export");
					labelsByGroup[group].Should().Contain(titleByGuid[Val(leaf, "Subcategory")],
						$"{paths[i]} : la relation Subcategory vise le nœud du groupe « {group} »");
				}

				// 2. par la partition : dans la culture de relation ; puis l'absence, ailleurs.
				var cultures = production.Cultures.Select(c => c.Culture).ToList();
				cultures.Should().HaveCount(8, "les 8 langues du jeu sont exportées");
				foreach (var culture in cultures)
				{
					var leafByScenarioGuid = entities
						.Where(e => Val(e, "Language") == culture && !string.IsNullOrEmpty(Val(e, "ScenarioGuid")))
						.ToDictionary(e => Val(e, "ScenarioGuid"), e => e, StringComparer.Ordinal);
					leafByScenarioGuid.Should().HaveCount(167, $"{culture} : 167 feuilles");

					if (!string.Equals(culture, relationCulture, StringComparison.Ordinal))
					{
						leafByScenarioGuid.Values.Should().OnlyContain(
							e => e.Element("Category") == null && e.Element("Subcategory") == null,
							$"{culture} : les relations ne sont écrites que dans la culture de relation « {relationCulture} »");
						continue;
					}

					var familyByTarget = new Dictionary<string, string>(StringComparer.Ordinal);
					var targetByFamily = new Dictionary<string, string>(StringComparer.Ordinal);
					var groupByTarget = new Dictionary<string, string>(StringComparer.Ordinal);
					var targetByGroup = new Dictionary<string, string>(StringComparer.Ordinal);

					for (var i = 0; i < paths.Count; i++)
					{
						var leaf = leafByScenarioGuid[guids[i]];
						var family = paths[i].Split('.')[0];
						var group = paths[i].Substring(0, paths[i].LastIndexOf('.'));

						AssertOneNodePerPath(familyByTarget, targetByFamily, Val(leaf, "Category"), family,
							$"la relation Category de « {paths[i]} »");
						AssertOneNodePerPath(groupByTarget, targetByGroup, Val(leaf, "Subcategory"), group,
							$"la relation Subcategory de « {paths[i]} »");
					}

					targetByFamily.Should().HaveCount(7, $"{culture} : 7 nœuds de familles, deux à deux distincts");
					targetByGroup.Should().HaveCount(21, $"{culture} : 21 nœuds de groupes, deux à deux distincts");
				}
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		/// <summary>
		/// Un chemin, un nœud : toutes les feuilles d'un même chemin visent la même entité, et
		/// aucune feuille d'un autre chemin ne la vise — deux chemins qui viseraient la même
		/// entité ne formeraient qu'un seul nœud sur le site, sans qu'un titre le dise.
		/// </summary>
		private static void AssertOneNodePerPath(
			IDictionary<string, string> pathByTarget, IDictionary<string, string> targetByPath,
			string target, string path, string because)
		{
			target.Should().NotBeNullOrEmpty($"{because} porte le GUID de l'entité visée");
			if (targetByPath.TryGetValue(path, out var expected))
			{
				target.Should().Be(expected, $"{because} : les feuilles de « {path} » visent toutes le même nœud");
				return;
			}

			if (pathByTarget.TryGetValue(target, out var other))
			{
				path.Should().Be(other, $"{because} vise le nœud de « {other} »");
				return;
			}

			pathByTarget[target] = path;
			targetByPath[path] = target;
		}

		/// <summary>Les colonnes d'étiquette des 8 langues : (famille, groupe).</summary>
		private static readonly (string Family, string Group)[] LabelColumns =
		{
			("catégorie", "sous-catégorie"), ("category", "subcategory"),
			("category_ru", "subcategory_ru"), ("category_pt", "subcategory_pt"),
			("category_es", "subcategory_es"), ("category_ar", "subcategory_ar"),
			("category_fa", "subcategory_fa"), ("category_zh", "subcategory_zh"),
		};

		/// <summary>
		/// Détecteur : les chemins de profondeur <paramref name="depth"/> dont les rangées ne
		/// portent pas toutes la même étiquette. Factorisé pour être exercé sur des données
		/// SYNTHÉTIQUES : sans témoin rouge, une garde vide peut être morte par construction.
		/// </summary>
		internal static List<string> PathsWhoseLabelsVary(IEnumerable<(string Path, string Label)> rows, int depth)
		{
			return rows
				.Select(x => (Path: string.Join(".", x.Path.Split('.').Take(depth)), x.Label))
				.GroupBy(x => x.Path)
				.Where(g => g.Select(x => x.Label).Distinct(StringComparer.Ordinal).Skip(1).Any())
				.Select(g => g.Key)
				.OrderBy(p => p, StringComparer.Ordinal)
				.ToList();
		}

		/// <summary>Détecteur : les rangées du chemin <paramref name="path"/> (profondeur
		/// <paramref name="depth"/>) dont l'étiquette n'est pas celle de la majorité des rangées de ce
		/// chemin. Sur un chemin dont toutes les rangées portent la même étiquette, le résultat est
		/// vide. Une égalité parfaite n'a pas de majorité : elle est refusée, pas arbitrée.</summary>
		internal static List<string> RowsAgainstTheMajority(
			IEnumerable<(string Path, string Label)> rows, int depth, string path)
		{
			var ofPath = rows
				.Select(x => (Row: x.Path, Path: string.Join(".", x.Path.Split('.').Take(depth)), x.Label))
				.Where(x => string.Equals(x.Path, path, StringComparison.Ordinal))
				.ToList();
			if (ofPath.Count == 0)
			{
				throw new InvalidOperationException($"aucune rangée au chemin « {path} »");
			}

			var counts = ofPath.GroupBy(x => x.Label).OrderByDescending(g => g.Count()).ToList();
			if (counts.Count > 1 && counts[0].Count() == counts[1].Count())
			{
				throw new InvalidOperationException(
					$"égalité parfaite au chemin « {path} » : aucune étiquette n'est majoritaire");
			}

			var majority = counts[0].Key;
			return ofPath.Where(x => !string.Equals(x.Label, majority, StringComparison.Ordinal))
				.Select(x => x.Row)
				.OrderBy(p => p, StringComparer.Ordinal)
				.ToList();
		}

		[Fact]
		public void The_Label_Is_Constant_On_Every_Path()
		{
			// MESURÉ sur le CSV, dans les 8 langues : le chemin fait la hiérarchie, l'étiquette est
			// ce que la carte imprime. Deux décisions du mainteneur, relayées par ai-01 le 29/12,
			// ont aligné les DEUX rangées qui contredisaient leur chemin :
			//   30/12 (Q-PROMOTION) — la rangée 4.2.7 (« La promotion ratée ») a été alignée sur ses
			//     30 sœurs dans les 8 langues : la famille « 4 » ne porte plus qu'une étiquette ;
			//   01/01/2027 (Q-MUFFIN) — la rangée « Le muffin au cannabis » a quitté le groupe
			//     « 7.2 » pour le groupe « 7.1 » : elle est devenue 7.1.8, et le groupe « 7.2 »
			//     porte de nouveau une seule étiquette (« voisins et amis », 11 rangées), celui de
			//     « 7.1 » une seule aussi (« famille et enfance », 8 rangées). Les deux nœuds ne
			//     portent plus le même titre.
			// Les 8 langues sont d'accord rangée par rangée : ce n'est pas un défaut de traduction.
			// Il ne reste AUCUNE rangée épinglée : la garde est la même qu'avant ces deux
			// corrections, et elle rougira de nouveau si une rangée contredit son chemin.
			var csv = new HarvestCardIdsCsv(CsvPath);
			var paths = csv.LoadColumn("path");
			paths.Should().HaveCount(167, "167 feuilles");

			foreach (var (family, group) in LabelColumns)
			{
				var familyRows = paths.Zip(csv.LoadColumn(family), (path, label) => (path, label));
				PathsWhoseLabelsVary(familyRows, 1)
					.Should().BeEmpty($"{family} : aucune famille ne porte deux étiquettes");
				RowsAgainstTheMajority(familyRows, 1, "4")
					.Should().BeEmpty($"{family} : la famille « 4 » porte une seule étiquette dans les 8 langues");

				var groupRows = paths.Zip(csv.LoadColumn(group), (path, label) => (path, label));
				PathsWhoseLabelsVary(groupRows, 2)
					.Should().BeEmpty($"{group} : aucun groupe ne porte deux étiquettes");
				RowsAgainstTheMajority(groupRows, 2, "7.2")
					.Should().BeEmpty($"{group} : le groupe « 7.2 » porte une seule étiquette dans les 8 langues");
				RowsAgainstTheMajority(groupRows, 2, "7.1")
					.Should().BeEmpty($"{group} : le groupe « 7.1 » porte une seule étiquette dans les 8 langues");
			}
		}

		[Fact]
		public void Detectors_Fire_On_Synthetic_Rows_And_Stay_Quiet_On_A_Consistent_Table()
		{
			// Contrôle inverse : le témoin rouge se joue sur des rangées synthétiques, en mémoire.
			// (chemin, étiquette de famille, étiquette de groupe)
			var consistent = new[]
			{
				("1.1.1", "A", "a"), ("1.1.2", "A", "a"), ("1.2.1", "A", "b"), ("1.2.3", "A", "b"),
				("2.1.1", "B", "c"), ("2.2.1", "B", "d"),
			};
			PathsWhoseLabelsVary(consistent.Select(x => (x.Item1, x.Item2)), 1)
				.Should().BeEmpty("une table cohérente ne nomme aucune famille");
			PathsWhoseLabelsVary(consistent.Select(x => (x.Item1, x.Item3)), 2)
				.Should().BeEmpty("une table cohérente ne nomme aucun groupe");

			// Mutante « 7.2 » : une rangée du groupe « 1.2 » (trois rangées) porte l'étiquette de « 1.1 ».
			var groupStray = consistent.Append(("1.2.2", "A", "a")).ToList();
			PathsWhoseLabelsVary(groupStray.Select(x => (x.Item1, x.Item2)), 1)
				.Should().BeEmpty("la famille, elle, ne varie pas");
			PathsWhoseLabelsVary(groupStray.Select(x => (x.Item1, x.Item3)), 2)
				.Should().Equal(new[] { "1.2" }, "seul le groupe « 1.2 » porte deux étiquettes ; « 1.1 » en porte une");
			RowsAgainstTheMajority(groupStray.Select(x => (x.Item1, x.Item3)), 2, "1.2")
				.Should().Equal(new[] { "1.2.2" }, "la rangée minoritaire est nommée");
			RowsAgainstTheMajority(groupStray.Select(x => (x.Item1, x.Item3)), 2, "1.1")
				.Should().BeEmpty("un groupe cohérent ne nomme aucune rangée");

			// Mutante « 4 » : une rangée de la famille « 1 » porte l'étiquette de la famille « 2 ».
			var familyStray = consistent.Append(("1.1.3", "B", "a")).Select(x => (x.Item1, x.Item2));
			PathsWhoseLabelsVary(familyStray, 1)
				.Should().Equal(new[] { "1" }, "seule la famille « 1 » porte deux étiquettes");
			RowsAgainstTheMajority(familyStray, 1, "1")
				.Should().Equal(new[] { "1.1.3" }, "la rangée minoritaire est nommée");

			// Une égalité parfaite n'est pas arbitrée : elle est refusée, et le chemin est nommé.
			var tied = new[] { ("3.1.1", "C", "e"), ("3.1.2", "C", "f") };
			Action onTie = () => RowsAgainstTheMajority(tied.Select(x => (x.Item1, x.Item3)), 2, "3.1");
			onTie.Should().Throw<InvalidOperationException>().WithMessage("*égalité parfaite au chemin « 3.1 »*");

			Action onNoRow = () => RowsAgainstTheMajority(tied.Select(x => (x.Item1, x.Item3)), 2, "9.9");
			onNoRow.Should().Throw<InvalidOperationException>().WithMessage("*aucune rangée au chemin « 9.9 »*");
		}

		[Fact]
		public void One_Node_Per_Path_Fires_On_A_Relation_Wired_To_The_Wrong_Node()
		{
			// Contrôle inverse : deux feuilles d'un même chemin qui visent deux nœuds, puis deux
			// chemins qui en visent un seul — les deux erreurs que le titre ne montrerait pas.
			var pathByTarget = new Dictionary<string, string>(StringComparer.Ordinal);
			var targetByPath = new Dictionary<string, string>(StringComparer.Ordinal);

			AssertOneNodePerPath(pathByTarget, targetByPath, "T1", "1", "témoin sain");
			AssertOneNodePerPath(pathByTarget, targetByPath, "T1", "1", "témoin sain");
			AssertOneNodePerPath(pathByTarget, targetByPath, "T2", "2", "témoin sain");
			targetByPath.Should().HaveCount(2, "deux chemins, deux nœuds");

			Action twoNodesForOnePath = () =>
				AssertOneNodePerPath(pathByTarget, targetByPath, "T3", "1", "une feuille de « 1 »");
			twoNodesForOnePath.Should().Throw<Xunit.Sdk.XunitException>()
				.WithMessage("*les feuilles de « 1 » visent toutes le même nœud*");

			Action oneNodeForTwoPaths = () =>
				AssertOneNodePerPath(pathByTarget, targetByPath, "T1", "3", "une feuille de « 3 »");
			oneNodeForTwoPaths.Should().Throw<Xunit.Sdk.XunitException>()
				.WithMessage("*vise le nœud de « 1 »*");

			Action emptyTarget = () =>
				AssertOneNodePerPath(pathByTarget, targetByPath, "", "4", "une feuille sans relation");
			emptyTarget.Should().Throw<Xunit.Sdk.XunitException>()
				.WithMessage("*porte le GUID de l'entité visée*");
		}

		/// <summary>
		/// Empreinte SHA-256 de la table ENTIÈRE <c>path;guid</c> du CSV des scénarios : les 167 lignes
		/// triées par ordinal, jointes par un saut de ligne, sans saut final. #2581 dit « frappée une
		/// fois » : quatre témoins ne figeaient que quatre lignes. Un changement délibéré se paie d'une
		/// constante à recalculer — la valeur lue est dans le message d'échec.
		/// <para>
		/// 01/01/2027 (P24-209, Q-MUFFIN) : la carte « Le muffin au cannabis » a quitté le groupe
		/// « 7.2 » pour le groupe « 7.1 » — son <c>path</c> est devenu « 7.1.8 », son <c>guid</c> est
		/// resté « 37f56ea7-1808-4f78-8a9d-00126c01dc3e ». Un seul couple change, l'empreinte
		/// change ; le delta a été recompté hors du test (un <c>path</c> disparu, un apparu, aucun
		/// <c>guid</c> modifié sur un <c>path</c> commun).
		/// </para>
		/// </summary>
		private const string GuidTableFingerprint =
			"26ac5bac8d5130193b17094fcf314988bb19f2540ae77a009cacfa6067bc3ac2";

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
