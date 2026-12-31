using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Xml.Linq;
using System.Xml.Serialization;
using Argumentum.AssetConverter.Dnn2sxc;
using CsvHelper;
using CsvHelper.Configuration;
using FluentAssertions;
using Xunit;
using Xunit.Abstractions;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// Sondes communes aux taxonomies Dnn2sxc — la <b>seule</b> source de vérité sur « quelles
	/// taxonomies existent ». Elle ne nomme aucune taxonomie en dur : l'ensemble se dérive de
	/// <see cref="Dnn2sxcConfig"/> avec le prédicat exact qu'utilise <c>Apply()</c> pour décider
	/// d'exporter (<c>CsvPath</c> renseigné). Une 5ᵉ taxonomie ajoutée à la config entre donc
	/// automatiquement dans la garde commune, et une taxonomie câblée sans export committé fait
	/// tomber le fait d'appariement.
	/// </summary>
	internal static class TaxonomyProbe
	{
		/// <summary>Préfixe des exports committés (le fixture 2021 et le CSV du même dossier n'en font pas partie).</summary>
		internal const string ExportPrefix = "2sxcContentExport_";

		internal static string Repo => TestRepoRoot.Find();

		internal static string CommittedDir => Path.Combine(Repo,
			"Generation", "Converters", "Argumentum.AssetConverter", "Data", "Dnn2sxc");

		/// <summary>Projet du convertisseur : les chemins de sa config sont écrits pour son bin.</summary>
		internal static string ProjectDir => Path.Combine(Repo,
			"Generation", "Converters", "Argumentum.AssetConverter");

		/// <summary>
		/// La config d'une taxonomie, telle que la déclare le code (code = vérité).
		/// </summary>
		internal static Dnn2sxcTaxonomyExportConfig ConfigOf(string taxonomy)
		{
			var property = typeof(Dnn2sxcConfig).GetProperty(taxonomy)
				?? throw new InvalidOperationException($"taxonomie inconnue : {taxonomy}");
			return (Dnn2sxcTaxonomyExportConfig)property.GetValue(new Dnn2sxcConfig())!;
		}

		/// <summary>
		/// L'élément qui porte le titre d'une entité : <c>Name</c> pour le dialecte historique,
		/// l'attribut titre du vocabulaire déclaré (<c>Title</c> pour le type <c>Scenario</c> de
		/// 2021) sinon (#2581, P24-191).
		/// </summary>
		internal static string TitleElement(Dnn2sxcTaxonomyExportConfig taxonomyConfig)
		{
			if (taxonomyConfig.FieldNames == null || taxonomyConfig.FieldNames.Count == 0)
			{
				return "Name";
			}

			return string.IsNullOrEmpty(taxonomyConfig.RootFieldName) ? "Title" : taxonomyConfig.RootFieldName;
		}

		/// <summary>
		/// Les éléments qui portent un lien de hiérarchie : <c>Parent</c> (dialecte historique) et
		/// les relations que la taxonomie déclare (<c>Category</c>, <c>Subcategory</c> pour le type
		/// <c>Scenario</c> de 2021) — le type qui ne déclare pas <c>Parent</c> le perdrait sans un
		/// mot à l'import (#2581, P24-191).
		/// </summary>
		internal static IReadOnlyList<string> HierarchyElements(Dnn2sxcTaxonomyExportConfig taxonomyConfig)
		{
			var elements = new List<string> { "Parent" };
			foreach (var relation in taxonomyConfig.Relations ?? new List<Dnn2sxcRelationConfig>())
			{
				elements.Add(relation.ElementName);
			}

			return elements;
		}

		/// <summary>
		/// Résout un chemin déclaré dans <see cref="Dnn2sxcConfig"/>, qui est <b>relatif au bin du
		/// convertisseur</b>. La suite de tests a un autre répertoire courant (son propre bin), où le
		/// même nombre de « .. » ne désigne pas le même dossier : le fixture 2021 n'était donc pas
		/// chargé et la garde mesurait un export <b>sans lui</b> — mesuré le 29/10, 17 « [] » dans
		/// l'artefact committé contre 0 dans celui du test. On essaie les ancêtres du projet jusqu'à
		/// ce que le fichier existe, et on échoue bruyamment plutôt que de rendre un chemin faux.
		/// </summary>
		internal static string ResolveFromRepo(string declaredPath)
		{
			if (string.IsNullOrEmpty(declaredPath) || Path.IsPathRooted(declaredPath))
			{
				return declaredPath;
			}

			// Ancêtres possibles, dans l'ordre où la config les suppose :
			//  1. les bins du convertisseur (son CWD à l'exécution du pipeline) ;
			//  2. le dossier du projet (chemins écrits depuis là) ;
			//  3. ses ancêtres jusqu'à la racine du volume.
			var roots = new List<string>();
			var binRoot = Path.Combine(ProjectDir, "bin");
			if (Directory.Exists(binRoot))
			{
				foreach (var configuration in Directory.GetDirectories(binRoot))
				{
					roots.AddRange(Directory.GetDirectories(configuration));
				}
			}
			roots.Add(ProjectDir);

			var current = ProjectDir;
			for (var depth = 0; depth < 8; depth++)
			{
				var parent = Path.GetDirectoryName(current!.TrimEnd(Path.DirectorySeparatorChar));
				if (string.IsNullOrEmpty(parent))
				{
					break;
				}
				current = parent;
				roots.Add(parent);
			}

			foreach (var root in roots)
			{
				var candidate = Path.GetFullPath(Path.Combine(root, declaredPath));
				if (File.Exists(candidate))
				{
					return candidate;
				}
			}

			throw new FileNotFoundException(
				$"chemin déclaré introuvable depuis {ProjectDir} (8 ancêtres essayés) : {declaredPath}");
		}

		private static IEnumerable<PropertyInfo> AllTaxonomyProperties()
		{
			return typeof(Dnn2sxcConfig)
				.GetProperties(BindingFlags.Public | BindingFlags.Instance)
				.Where(p => p.PropertyType == typeof(Dnn2sxcTaxonomyExportConfig))
				.OrderBy(p => p.Name, StringComparer.Ordinal);
		}

		/// <summary>
		/// Taxonomies réellement exportées : propriétés de type <see cref="Dnn2sxcTaxonomyExportConfig"/>
		/// dont le <c>CsvPath</c> est renseigné. C'est <b>littéralement</b> le test de <c>Apply()</c>
		/// (« chaque taxonomie ne tourne que si elle est configurée ») — dérivé, pas recopié.
		/// </summary>
		internal static IReadOnlyList<string> WiredNames()
		{
			var config = new Dnn2sxcConfig();
			return AllTaxonomyProperties()
				.Where(p => !string.IsNullOrEmpty(((Dnn2sxcTaxonomyExportConfig)p.GetValue(config)!).CsvPath))
				.Select(p => p.Name)
				.ToList();
		}

		/// <summary>
		/// Taxonomies câblées qui déclarent une clé de jointure (<c>KeyFieldName</c> renseigné) :
		/// Fallacies, Virtues et Scenarii aujourd'hui ; Rules n'en a pas (#2581, P24-121 et P24-146).
		/// Dérivé de la config, comme <see cref="WiredNames"/>.
		/// </summary>
		internal static IReadOnlyList<string> KeyedNames()
		{
			var config = new Dnn2sxcConfig();
			return AllTaxonomyProperties()
				.Where(p =>
				{
					var taxonomyConfig = (Dnn2sxcTaxonomyExportConfig)p.GetValue(config)!;
					return !string.IsNullOrEmpty(taxonomyConfig.CsvPath)
						&& !string.IsNullOrEmpty(taxonomyConfig.KeyFieldName);
				})
				.Select(p => p.Name)
				.ToList();
		}

		/// <summary>
		/// La colonne du CSV que lit la clé, prise dans <c>KeyExpression</c> (<c>{scenario.guid}</c> ⇒
		/// <c>guid</c>) : l'élément exporté peut porter un autre nom (<c>ScenarioGuid</c>).
		/// </summary>
		internal static string KeyColumn(Dnn2sxcTaxonomyExportConfig taxonomyConfig)
		{
			var match = Regex.Match(taxonomyConfig.KeyExpression ?? string.Empty, @"^\{" + Regex.Escape(taxonomyConfig.ContextKey) + @"\.(\w+)\}$");
			if (!match.Success)
			{
				throw new InvalidOperationException(
					$"KeyExpression « {taxonomyConfig.KeyExpression} » ne lit pas une colonne seule : la garde ne sait pas à quoi comparer la clé");
			}
			return match.Groups[1].Value;
		}

		/// <summary>
		/// Les nœuds de l'arbre que le CSV ne porte pas : chaque ancêtre d'un <c>path</c> qui n'est pas
		/// lui-même une rangée, et la racine « 0 » si elle n'en est pas une. L'export les synthétise ;
		/// sans rangée, ils n'ont pas de clé. Vide pour Fallacies et Virtues, 29 pour Scenarii.
		/// </summary>
		internal static IReadOnlyCollection<string> PathsWithoutARow(IEnumerable<string> paths)
		{
			var rows = paths.ToHashSet(StringComparer.Ordinal);
			var nodes = new HashSet<string>(StringComparer.Ordinal) { "0" };
			foreach (var path in rows)
			{
				for (var dot = path.IndexOf('.'); dot > 0; dot = path.IndexOf('.', dot + 1))
				{
					nodes.Add(path.Substring(0, dot));
				}
			}
			nodes.ExceptWith(rows);
			return nodes;
		}

		/// <summary>
		/// Config <b>réelle</b>, mutée pour n'exporter que <paramref name="taxonomy"/> vers
		/// <paramref name="exportPath"/> : les autres voient leur <c>CsvPath</c> vidé (le commutateur
		/// d'<c>Apply</c>). Les suites antérieures reconstruisaient une config à la main en recopiant
		/// <c>EntityTypeName</c>/<c>RootName</c>/<c>ContextKey</c> : un changement de production
		/// laissait alors le test vert sur l'ancienne valeur. Ici rien n'est recopié.
		/// </summary>
		internal static Dnn2sxcConfig ConfigWithOnly(string taxonomy, string exportPath)
		{
			var config = new Dnn2sxcConfig();
			var found = false;
			foreach (var property in AllTaxonomyProperties())
			{
				var taxonomyConfig = (Dnn2sxcTaxonomyExportConfig)property.GetValue(config)!;
				if (property.Name == taxonomy)
				{
					taxonomyConfig.ExportPath = exportPath; // n'écrit jamais l'artefact committé
					// Sans cette résolution, le fixture 2021 et le CSV sont cherchés depuis le bin
					// des tests : la garde mesurerait alors un export que personne ne livre.
					taxonomyConfig.ImportPath = ResolveFromRepo(taxonomyConfig.ImportPath);
					taxonomyConfig.CsvPath = ResolveFromRepo(taxonomyConfig.CsvPath);
					found = true;
				}
				else
				{
					taxonomyConfig.CsvPath = string.Empty;
				}
			}
			if (!found)
			{
				throw new ArgumentOutOfRangeException(nameof(taxonomy),
					$"'{taxonomy}' n'est pas une propriété Dnn2sxcTaxonomyExportConfig de Dnn2sxcConfig");
			}
			return config;
		}

		/// <summary>Exporte une seule taxonomie vers <paramref name="exportPath"/>.</summary>
		internal static void ExportOnly(string taxonomy, string exportPath)
		{
			ConfigWithOnly(taxonomy, exportPath).Apply();
		}

		/// <summary>Nom de fichier de l'export committé, <b>tel que la config le déclare</b>.</summary>
		internal static string DeclaredFileName(string taxonomy)
		{
			var config = new Dnn2sxcConfig();
			var property = typeof(Dnn2sxcConfig).GetProperty(taxonomy)!;
			var taxonomyConfig = (Dnn2sxcTaxonomyExportConfig)property.GetValue(config)!;
			taxonomyConfig.ExportPath.Should().NotBeNullOrEmpty(
				$"la taxonomie {taxonomy} déclare le chemin de son artefact committé");
			return Path.GetFileName(taxonomyConfig.ExportPath);
		}

		internal static string CommittedExportPath(string taxonomy)
		{
			return Path.Combine(CommittedDir, DeclaredFileName(taxonomy));
		}

		internal static string Val(XElement entity, string childName)
		{
			return entity.Element(childName)?.Value ?? string.Empty;
		}

		/// <summary>
		/// La culture qui porte la hiérarchie et les valeurs non textuelles (P24-204) : la langue
		/// maîtresse du SITE. Lue dans la config — c'est elle qui décide, pas le test.
		/// </summary>
		internal static string RelationCulture(string taxonomy)
		{
			var config = ConfigOf(taxonomy);
			return string.IsNullOrWhiteSpace(config.RelationCulture)
				? config.Cultures[0].Culture
				: config.RelationCulture;
		}

		/// <summary>
		/// La racine de l'arbre : le bloc de la <b>culture des relations</b> qui ne porte aucun
		/// élément de hiérarchie (P24-204). Partout ailleurs, aucun bloc ne porte de hiérarchie —
		/// « une racine par culture » se mesure donc par le <b>Guid</b> de la racine, pas par
		/// l'absence de parent.
		/// </summary>
		internal static XElement RootOf(List<XElement> entities, string taxonomy)
		{
			var relationCulture = RelationCulture(taxonomy);
			var hierarchy = HierarchyElements(ConfigOf(taxonomy));
			var roots = entities
				.Where(e => string.Equals(Val(e, "Language"), relationCulture, StringComparison.OrdinalIgnoreCase)
					&& hierarchy.All(h => string.IsNullOrEmpty(Val(e, h))))
				.ToList();

			if (roots.Count != 1)
			{
				throw new InvalidOperationException(
					$"{taxonomy} : {roots.Count} racines en {relationCulture} — une seule est attendue");
			}

			return roots[0];
		}

		/// <summary>Les blocs d'une entité, tous langues (le Guid partagé est la jointure).</summary>
		internal static List<XElement> BlocksOf(List<XElement> entities, string guid)
		{
			return entities
				.Where(e => string.Equals(Val(e, "Guid"), guid, StringComparison.Ordinal))
				.ToList();
		}

		internal static List<XElement> Entities(string exportPath)
		{
			return XDocument.Load(exportPath).Root!.Elements("Entity").ToList();
		}

		/// <summary>
		/// Chaque rangée du CSV en cellules brutes, l'en-tête en premier : de quoi comparer un nom à
		/// toutes les cellules d'une rangée, ce que <see cref="HarvestCardIdsCsv"/> (une colonne)
		/// ne lit pas. UTF-8 avec ou sans BOM, comme les CSV de taxonomie ; tolérances de lecture de
		/// la couche de persistence (rangée courte, champ mal formé).
		/// </summary>
		internal static IReadOnlyList<string[]> CsvRows(string path)
		{
			var configuration = new CsvConfiguration(CultureInfo.InvariantCulture)
			{
				MissingFieldFound = null,
				BadDataFound = null,
				HeaderValidated = null,
			};
			var rows = new List<string[]>();
			using (var reader = new StreamReader(path!, Encoding.UTF8, true))
			using (var csv = new CsvReader(reader, configuration))
			{
				while (csv.Read())
				{
					rows.Add(csv.Parser.Record ?? Array.Empty<string>());
				}
			}
			return rows;
		}

		/// <summary>Une cellule telle qu'elle est comparée à un nom : Unicode NFC, sans espace de bord.</summary>
		private static string NormalizeCell(string value)
		{
			return value.Normalize(NormalizationForm.FormC).Trim();
		}

		/// <summary>
		/// La jointure elle-même (#2581) : les GUID des entités dont le nom, dans chacune des langues
		/// de <paramref name="nameLanguages"/>, n'est pas une cellule de la rangée CSV qui porte la
		/// clé de l'entité (élément <paramref name="keyElement"/>, colonne <paramref name="keyColumn"/>).
		/// Un ensemble de clés égal à celui du CSV ne dit pas quelle entité porte quelle clé : deux
		/// entités aux clés échangées le conservent. Une entité sans clé unique, ou dont la clé n'est
		/// pas dans le CSV, n'est pas jugée ici — d'autres faits la nomment.
		/// </summary>
		internal static List<string> EntitiesWhoseNamesAreNotInTheRowOfTheirKey(
			IEnumerable<XElement> entities, IReadOnlyList<string[]> rows, string keyElement, string keyColumn,
			IReadOnlyList<string> nameLanguages, string nameElement = "Name")
		{
			if (rows.Count == 0)
			{
				throw new InvalidOperationException("CSV sans en-tête : la jointure ne peut pas être lue");
			}
			var keyIndex = Array.FindIndex(
				rows[0], header => string.Equals(header.Trim(), keyColumn, StringComparison.OrdinalIgnoreCase));
			if (keyIndex < 0)
			{
				throw new InvalidOperationException($"colonne {keyColumn} absente de l'en-tête du CSV");
			}

			var cellsByKey = new Dictionary<string, List<HashSet<string>>>(StringComparer.Ordinal);
			foreach (var row in rows.Skip(1))
			{
				if (row.Length <= keyIndex)
				{
					continue;
				}
				var key = row[keyIndex].Trim();
				if (!cellsByKey.TryGetValue(key, out var rowsOfKey))
				{
					rowsOfKey = new List<HashSet<string>>();
					cellsByKey.Add(key, rowsOfKey);
				}
				rowsOfKey.Add(new HashSet<string>(row.Select(NormalizeCell), StringComparer.Ordinal));
			}

			var lost = new List<string>();
			foreach (var entity in entities.GroupBy(e => Val(e, "Guid"), StringComparer.Ordinal))
			{
				var keys = entity.Select(e => Val(e, keyElement).Trim()).Distinct(StringComparer.Ordinal).ToList();
				if (keys.Count != 1 || !cellsByKey.TryGetValue(keys[0], out var rowsOfKey))
				{
					continue;
				}
				var names = entity.Where(e => nameLanguages.Contains(Val(e, "Language")))
					.Select(e => NormalizeCell(Val(e, nameElement)))
					.Where(name => name.Length > 0)
					.ToList();
				if (names.Count > 0 && !rowsOfKey.Any(cells => names.All(cells.Contains)))
				{
					lost.Add(entity.Key);
				}
			}
			return lost;
		}

		internal static string TempExportPath(string taxonomy)
		{
			return Path.Combine(Path.GetTempPath(), $"dnn2sxc-common-{taxonomy}-{Guid.NewGuid():N}.xml");
		}
	}

	/// <summary>
	/// Un export partagé par taxonomie pour la durée de la classe : chaque fait structurel lit le
	/// même fichier au lieu de relancer <c>Apply()</c> sept fois. Seul le fait de reproductibilité
	/// refait une seconde passe.
	/// </summary>
	public sealed class CommonExportFixture : IDisposable
	{
		private readonly Dictionary<string, string> _paths = new Dictionary<string, string>(StringComparer.Ordinal);

		public string Export(string taxonomy)
		{
			if (!_paths.TryGetValue(taxonomy, out var path))
			{
				path = TaxonomyProbe.TempExportPath(taxonomy);
				TaxonomyProbe.ExportOnly(taxonomy, path);
				_paths[taxonomy] = path;
			}
			return path;
		}

		public void Dispose()
		{
			foreach (var path in _paths.Values)
			{
				if (File.Exists(path))
				{
					File.Delete(path);
				}
			}
		}
	}

	/// <summary>
	/// #136 (b), consolidation — garde <b>commune</b> aux quatre taxonomies Dnn2sxc.
	/// </summary>
	/// <remarks>
	/// <para><b>Pourquoi une suite de plus</b> : les quatre suites par taxonomie portaient chacune
	/// leur copie de quatre invariants identiques (XML valide sur fichier plus long, deux passes
	/// byte-identiques, hiérarchie résolue, entité nommée). Une copie ne prouve que ce qu'elle
	/// regarde : la régression qui n'entre que par la cinquième taxonomie n'était gardée par rien.
	/// Ici les invariants sont écrits <b>une fois</b> et s'appliquent à l'ensemble dérivé de la
	/// config.</para>
	/// <para><b>Invariants ajoutés</b> (qu'aucune suite existante ne portait) : toutes les cultures
	/// d'un export couvrent le <b>même jeu de Guid</b> (une traduction s'attache par Guid — un Guid
	/// manquant laisse une entité non traduite côté site), exactement <b>une racine par culture</b>,
	/// et l'ensemble des cultures exportées est <b>exactement</b> celui de la config.</para>
	/// <para><b>Ajouté le 25/12</b> (#2724, P24-161) : l'export <b>committé</b> de chaque taxonomie
	/// est égal octet pour octet à sa régénération. Les autres faits mesurent l'export généré, qui
	/// reste vert quand l'artefact committé prend du retard sur le CSV.</para>
	/// <para><b>Mesuré avant d'asserter</b> (29/10, sur les 4 exports committés) : jeu de Guid
	/// identique dans les 8 cultures partout (1408 / 223 / 196 / 16 Guid), 1 racine par culture
	/// partout, 0 Name vide, 0 marqueur <c>[]</c>, 0 <c>&amp;#</c>. Les faits ci-dessous ne font que
	/// figer ce qui tient déjà.</para>
	/// <para><b>Non couvert</b> : l'acceptation par 2sxc v21 sur le portail (partie 2 de #136), et
	/// la justesse linguistique des valeurs (contrôle d'écriture, hors tests).</para>
	/// </remarks>
	public class Dnn2sxcCommonExportContractTests : IClassFixture<CommonExportFixture>
	{
		private readonly CommonExportFixture _exports;
		private readonly ITestOutputHelper _output;

		public Dnn2sxcCommonExportContractTests(CommonExportFixture exports, ITestOutputHelper output)
		{
			_exports = exports;
			_output = output;
		}

		/// <summary>Les taxonomies câblées — dérivées, jamais listées à la main.</summary>
		public static IEnumerable<object[]> WiredTaxonomies => TaxonomyProbe.WiredNames().Select(name => new object[] { name });

		/// <summary>Les taxonomies câblées qui portent une clé de jointure.</summary>
		public static IEnumerable<object[]> KeyedTaxonomies => TaxonomyProbe.KeyedNames().Select(name => new object[] { name });

		[Fact]
		public void The_Wired_Taxonomy_Set_Matches_The_Committed_Exports_One_For_One()
		{
			// Deux énumérations indépendantes : la config (code) et le dossier d'artefacts (disque).
			// Elles doivent coïncider — c'est ce qui empêche une taxonomie de rejoindre la garde sans
			// que son export soit committé, et un export de survivre à la taxonomie qui le produisait.
			var declared = TaxonomyProbe.WiredNames()
				.Select(TaxonomyProbe.DeclaredFileName)
				.OrderBy(f => f, StringComparer.Ordinal)
				.ToList();

			// Par taxonomie d'abord : le message nomme celle qui manque, au lieu d'un diff de listes.
			foreach (var name in TaxonomyProbe.WiredNames())
			{
				File.Exists(TaxonomyProbe.CommittedExportPath(name)).Should().BeTrue(
					$"{name} : l'export committé « {TaxonomyProbe.DeclaredFileName(name)} » existe sous Data/Dnn2sxc");
			}

			var committed = Directory
				.EnumerateFiles(TaxonomyProbe.CommittedDir, TaxonomyProbe.ExportPrefix + "*.xml")
				.Select(Path.GetFileName)
				.OrderBy(f => f, StringComparer.Ordinal)
				.ToList();

			_output.WriteLine($"câblées : {string.Join(", ", declared)}");
			_output.WriteLine($"committées : {string.Join(", ", committed)}");

			declared.Should().NotBeEmpty("Dnn2sxcConfig déclare au moins une taxonomie active");
			declared.Should().Equal(committed,
				"une taxonomie câblée a exactement un export committé, et aucun export n'est orphelin");
		}

		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void Export_Is_Valid_Xml_Even_Over_A_Longer_Previous_File(string taxonomy)
		{
			var exportPath = TaxonomyProbe.TempExportPath(taxonomy);
			try
			{
				// Contrôle inverse de la troncature : 2 Mo de résidus, l'export doit les effacer.
				File.WriteAllText(exportPath, new string('x', 2_000_000));
				TaxonomyProbe.ExportOnly(taxonomy, exportPath);

				var document = XDocument.Load(exportPath); // lève si le XML est invalide — c'est le fait
				document.Root!.Name.LocalName.Should().Be("SexyContentData");
			}
			finally
			{
				File.Delete(exportPath);
			}
		}

		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void Two_Runs_Produce_A_Byte_Identical_Export(string taxonomy)
		{
			var first = TaxonomyProbe.TempExportPath(taxonomy);
			var second = TaxonomyProbe.TempExportPath(taxonomy);
			try
			{
				TaxonomyProbe.ExportOnly(taxonomy, first);
				TaxonomyProbe.ExportOnly(taxonomy, second);

				File.ReadAllBytes(first).Should().Equal(File.ReadAllBytes(second),
					"Guid déterministes dérivés du chemin — le ré-import 2sxc doit mettre à jour, pas dupliquer");
			}
			finally
			{
				File.Delete(first);
				File.Delete(second);
			}
		}

		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void Regeneration_Matches_The_Committed_Export_Byte_For_Byte(string taxonomy)
		{
			// #2724 (P24-161). Les autres faits de cette suite mesurent l'export GÉNÉRÉ : ils restent
			// verts quand un CSV est corrigé sans que l'artefact committé soit régénéré — or c'est
			// lui qui part vers 2sxc. Mesuré pour #2717 : l'export committé des Règles avait 30
			// cellules traduites de retard sur le CSV de master, et rien dans le dépôt ne l'avait vu.
			// Cette égalité n'était gardée que pour les Sophismes (Dnn2sxcExportContractTests) ;
			// elle l'est ici pour chaque taxonomie câblée, l'ensemble étant dérivé de la config.
			var regeneratedPath = _exports.Export(taxonomy);
			var committedPath = TaxonomyProbe.CommittedExportPath(taxonomy);

			List<string> differences;
			try
			{
				differences = DifferingCells(regeneratedPath, committedPath);
			}
			catch (Exception exception) when (exception is System.Xml.XmlException or ArgumentException or InvalidOperationException)
			{
				// Le diagnostic ne remplace jamais la comparaison d'octets : il s'efface.
				differences = new List<string> { "comparaison cellule par cellule impossible : " + exception.Message };
			}

			List<string> nonCell;
			try
			{
				nonCell = NonCellDifferences(regeneratedPath, committedPath);
			}
			catch (Exception exception) when (exception is System.Xml.XmlException or ArgumentException or InvalidOperationException)
			{
				nonCell = new List<string>();
			}

			_output.WriteLine($"{taxonomy} : {differences.Count} écart(s) lu(s) entre la régénération et l'export committé");
			foreach (var difference in differences.Take(5))
			{
				_output.WriteLine("   " + difference);
			}
			foreach (var difference in nonCell.Take(5))
			{
				_output.WriteLine("   " + difference);
			}

			var regeneratedBytes = File.ReadAllBytes(regeneratedPath);
			var committedBytes = File.ReadAllBytes(committedPath);
			var cause = differences.Count > 0
				? differences[0]
				: nonCell.Count > 0
					? "aucune cellule ne diffère, et l'écart n'est pas « hors cellule » : " + nonCell[0]
					: "aucune cellule ne diffère : " + ByteDifference(regeneratedBytes, committedBytes);

			regeneratedBytes.Should().Equal(committedBytes,
				"la régénération de {0} doit reproduire l'export committé « {1} » à l'octet — sinon son CSV a changé "
				+ "sans que l'artefact soit régénéré, ou l'exporteur a dérivé ; {2} écart(s) lu(s), ex. {3}",
				taxonomy, Path.GetFileName(committedPath), differences.Count, cause);
		}

		/// <summary>
		/// Clef d'un bloc : culture + Guid. La comparaison cellule par cellule range les blocs dans
		/// un dictionnaire et n'en garde que le DERNIER d'une clef répétée : ce que la forme du
		/// fichier porte et qu'un dictionnaire perd est ici compté.
		/// </summary>
		private static string BlockKey(XElement entity)
		{
			return TaxonomyProbe.Val(entity, "Language") + " " + TaxonomyProbe.Val(entity, "Guid");
		}

		/// <summary>
		/// Les écarts que la comparaison CELLULE par cellule ne voit pas, parce qu'ils ne sont pas
		/// des cellules : un bloc RÉPÉTÉ (la même clef culture+Guid apparaît plusieurs fois), un attribut
		/// <c>Type</c> CHANGÉ (la comparaison ne lit que les valeurs des éléments enfants), un ORDRE
		/// DÉRIVÉ (les blocs, ou les champs d'un bloc, ne sont pas dans le même ordre).
		/// <para>
		/// Tant que ces trois-là n'étaient pas nommés, l'écart sans cellule-différente était annoncé
		/// « hors cellule (fin de ligne, encodage, texte hors d'un bloc) » : un apologème qui
		/// désignait trois causes qu'il ne distinguait pas.
		/// </para>
		/// </summary>
		private static List<string> NonCellDifferences(string regeneratedPath, string committedPath)
		{
			static List<XElement> EntitiesOf(string path) => XDocument.Load(path).Root!.Elements("Entity").ToList();

			var regenerated = EntitiesOf(regeneratedPath);
			var committed = EntitiesOf(committedPath);
			var findings = new List<string>();

			// 1. Un bloc RÉPÉTÉ.
			foreach (var side in new[] { ("régénération", regenerated), ("export committé", committed) })
			{
				foreach (var group in side.Item2.GroupBy(BlockKey, StringComparer.Ordinal))
				{
					if (group.Count() > 1)
					{
						findings.Add($"bloc répété : « {group.Key} » apparaît {group.Count()} fois dans l'export {side.Item1}");
					}
				}
			}

			// 2. Un attribut Type CHANGÉ.
			static Dictionary<string, string> TypesOf(List<XElement> entities) => entities
				.GroupBy(BlockKey, StringComparer.Ordinal)
				.ToDictionary(group => group.Key,
					group => group.Last().Attribute("Type")?.Value ?? string.Empty,
					StringComparer.Ordinal);

			var regeneratedTypes = TypesOf(regenerated);
			var committedTypes = TypesOf(committed);
			foreach (var key in regeneratedTypes.Keys.Intersect(committedTypes.Keys, StringComparer.Ordinal))
			{
				if (!string.Equals(regeneratedTypes[key], committedTypes[key], StringComparison.Ordinal))
				{
					findings.Add($"Type modifié : bloc « {key} » : Type « {regeneratedTypes[key]} » "
						+ $"(régénération) → « {committedTypes[key]} » (export committé)");
				}
			}

			// 3. Un ORDRE DÉRIVÉ : l'ordre des blocs, puis l'ordre des champs d'un bloc.
			var regeneratedOrder = regenerated.Select(BlockKey).ToList();
			var committedOrder = committed.Select(BlockKey).ToList();
			if (!regeneratedOrder.SequenceEqual(committedOrder, StringComparer.Ordinal))
			{
				findings.Add($"ordre dérivé : les blocs ne sont pas dans le même ordre "
					+ $"(régénération : {Preview(regeneratedOrder)} ; export committé : {Preview(committedOrder)})");
			}

			static Dictionary<string, List<string>> FieldOrdersOf(List<XElement> entities) => entities
				.GroupBy(BlockKey, StringComparer.Ordinal)
				.ToDictionary(group => group.Key,
					group => group.Last().Elements().Select(element => element.Name.LocalName).ToList(),
					StringComparer.Ordinal);

			var regeneratedFields = FieldOrdersOf(regenerated);
			var committedFields = FieldOrdersOf(committed);
			foreach (var key in regeneratedFields.Keys.Intersect(committedFields.Keys, StringComparer.Ordinal))
			{
				if (!regeneratedFields[key].SequenceEqual(committedFields[key], StringComparer.Ordinal))
				{
					findings.Add($"ordre dérivé : bloc « {key} » : champs « {string.Join(", ", regeneratedFields[key])} » "
						+ $"(régénération) → « {string.Join(", ", committedFields[key])} » (export committé)");
				}
			}

			return findings;
		}

		/// <summary>Les trois premiers éléments d'une liste, pour un diagnostic qui reste lisible.</summary>
		private static string Preview(List<string> values)
		{
			var head = string.Join(", ", values.Take(3));
			return values.Count > 3 ? head + ", …" : head;
		}

		/// <summary>
		/// L'écart en octets quand aucune cellule ne diffère : les DEUX longueurs, puis le premier
		/// octet différent. Un index seul ne dit rien de lui-même ; la longueur et l'octet le placent.
		/// </summary>
		private static string ByteDifference(byte[] regenerated, byte[] committed)
		{
			var common = Math.Min(regenerated.Length, committed.Length);
			for (var index = 0; index < common; index++)
			{
				if (regenerated[index] != committed[index])
				{
					return $"les deux fichiers ont {regenerated.Length} et {committed.Length} octets ; "
						+ $"le premier octet différent est à l'offset {index} "
						+ $"(régénération 0x{regenerated[index]:X2}, export committé 0x{committed[index]:X2})";
				}
			}
			return $"les deux fichiers ont {regenerated.Length} et {committed.Length} octets ; "
				+ $"les {common} premiers octets sont identiques : l'un des deux fichiers est un préfixe de l'autre";
		}

		/// <summary>Écrit un export de test dans un fichier jetable, sans BOM.</summary>
		private static string WriteTempExport(string content)
		{
			var path = Path.Combine(Path.GetTempPath(), $"dnn2sxc-diag-{Guid.NewGuid():N}.xml");
			File.WriteAllText(path, content, new UTF8Encoding(false));
			return path;
		}

		[Fact]
		public void The_Byte_Diagnostic_Names_The_Two_Lengths_And_The_First_Differing_Byte()
		{
			// L'écart sans cellule-différente ne se dit plus par « hors cellule » : il se dit en
			// octets — les deux longueurs, puis le premier octet différent, et l'octet lui-même.
			var body = "<SexyContentData><Entity Type=\"Rule\"><Guid>g</Guid>"
				+ "<Language>fr-FR</Language><Name>n</Name></Entity></SexyContentData>";
			var same = WriteTempExport(body);
			var oneByteOff = WriteTempExport(body.Replace("<Name>n</Name>", "<Name>m</Name>"));
			var longer = WriteTempExport(body + " ");
			try
			{
				var message = ByteDifference(File.ReadAllBytes(same), File.ReadAllBytes(oneByteOff));
				var length = File.ReadAllBytes(same).Length;
				message.Should().Contain($"{length} et {length} octets", "les DEUX longueurs sont dites");
				message.Should().Contain("premier octet différent est à l'offset", "le premier octet est situé");
				message.Should().Contain("0x6E", "l'octet de la régénération est nommé");
				message.Should().Contain("0x6D", "l'octet de l'export committé est nommé");

				var prefix = ByteDifference(File.ReadAllBytes(same), File.ReadAllBytes(longer));
				prefix.Should().Contain($"{length} et {length + 1} octets", "les DEUX longueurs sont dites");
				prefix.Should().Contain("préfixe", "un préfixe n'est pas un octet différent : il se dit");
			}
			finally
			{
				foreach (var path in new[] { same, oneByteOff, longer })
				{
					File.Delete(path);
				}
			}
		}

		[Fact]
		public void The_Diagnostic_Names_A_Repeated_Block_Instead_Of_Calling_It_Out_Of_Cell()
		{
			// Un bloc répété : la comparaison cellule par cellule garde le DERNIER bloc de la clef
			// et n'en voit pas le doublon — l'écart ne doit donc pas être annoncé « hors cellule ».
			var twice = "<SexyContentData>"
				+ "<Entity Type=\"Rule\"><Guid>g</Guid><Language>fr-FR</Language><Name>n</Name></Entity>"
				+ "<Entity Type=\"Rule\"><Guid>g</Guid><Language>fr-FR</Language><Name>n</Name></Entity>"
				+ "</SexyContentData>";
			var once = "<SexyContentData>"
				+ "<Entity Type=\"Rule\"><Guid>g</Guid><Language>fr-FR</Language><Name>n</Name></Entity>"
				+ "</SexyContentData>";
			var regenerated = WriteTempExport(twice);
			var committed = WriteTempExport(once);
			try
			{
				var findings = NonCellDifferences(regenerated, committed);
				findings.Should().Contain(finding => finding.Contains("bloc répété"), "le bloc répété est nommé");
				findings.Should().Contain(finding => finding.Contains("fr-FR g"), "la clef du bloc est nommée");
			}
			finally
			{
				File.Delete(regenerated);
				File.Delete(committed);
			}
		}

		[Fact]
		public void The_Diagnostic_Names_A_Changed_Type()
		{
			// L'attribut Type d'un bloc : la comparaison des cellules ne lit que les VALEURS des
			// éléments enfants, un attribut n'y est pas.
			var regenerated = WriteTempExport("<SexyContentData>"
				+ "<Entity Type=\"Rule\"><Guid>g</Guid><Language>fr-FR</Language><Name>n</Name></Entity>"
				+ "</SexyContentData>");
			var committed = WriteTempExport("<SexyContentData>"
				+ "<Entity Type=\"TaxonomyTerm\"><Guid>g</Guid><Language>fr-FR</Language><Name>n</Name></Entity>"
				+ "</SexyContentData>");
			try
			{
				var findings = NonCellDifferences(regenerated, committed);
				findings.Should().Contain(finding => finding.Contains("Type modifié"), "le Type changé est nommé");
				findings.Should().Contain(finding => finding.Contains("Rule"), "le Type de la régénération est nommé");
				findings.Should().Contain(finding => finding.Contains("TaxonomyTerm"), "le Type de l'export committé est nommé");
			}
			finally
			{
				File.Delete(regenerated);
				File.Delete(committed);
			}
		}

		[Fact]
		public void The_Diagnostic_Names_A_Derived_Order()
		{
			// L'ordre : des blocs, puis des champs dans un bloc. Un dictionnaire perd les deux.
			var a = "<Entity Type=\"Rule\"><Guid>ga</Guid><Language>fr-FR</Language><Name>a</Name></Entity>";
			var b = "<Entity Type=\"Rule\"><Guid>gb</Guid><Language>fr-FR</Language><Name>b</Name></Entity>";
			var regenerated = WriteTempExport("<SexyContentData>" + a + b + "</SexyContentData>");
			var committed = WriteTempExport("<SexyContentData>" + b + a + "</SexyContentData>");
			var swapped = WriteTempExport("<SexyContentData>"
				+ "<Entity Type=\"Rule\"><Guid>ga</Guid><Name>a</Name><Language>fr-FR</Language></Entity>"
				+ "</SexyContentData>");
			var swappedToo = WriteTempExport("<SexyContentData>"
				+ "<Entity Type=\"Rule\"><Guid>ga</Guid><Language>fr-FR</Language><Name>a</Name></Entity>"
				+ "</SexyContentData>");
			try
			{
				var blocks = NonCellDifferences(regenerated, committed);
				blocks.Should().Contain(finding => finding.Contains("ordre dérivé"), "l'ordre des blocs est nommé");

				var fields = NonCellDifferences(swapped, swappedToo);
				fields.Should().Contain(finding => finding.Contains("ordre dérivé"), "l'ordre des champs est nommé");
				fields.Should().Contain(finding => finding.Contains("champs"), "l'ordre des champs se dit comme tel");
			}
			finally
			{
				foreach (var path in new[] { regenerated, committed, swapped, swappedToo })
				{
					File.Delete(path);
				}
			}
		}

		/// <summary>
		/// Blocs (culture, Guid, champ) dont la valeur diffère entre deux exports, dans l'ordre du
		/// premier. De quoi nommer l'écart quand la comparaison d'octets rougit : l'index du premier
		/// octet différent ne dit ni quelle entité ni quel champ.
		/// </summary>
		private static List<string> DifferingCells(string regeneratedPath, string committedPath)
		{
			static Dictionary<string, Dictionary<string, string>> Blocks(string path) => XDocument.Load(path).Root!
				.Elements("Entity")
				.GroupBy(e => TaxonomyProbe.Val(e, "Language") + " " + TaxonomyProbe.Val(e, "Guid"), StringComparer.Ordinal)
				.ToDictionary(
					group => group.Key,
					group => group.Last().Elements()
						.GroupBy(element => element.Name.LocalName, StringComparer.Ordinal)
						.ToDictionary(field => field.Key, field => field.Last().Value, StringComparer.Ordinal),
					StringComparer.Ordinal);

			var regenerated = Blocks(regeneratedPath);
			var committed = Blocks(committedPath);
			var differences = new List<string>();

			foreach (var pair in regenerated)
			{
				if (!committed.TryGetValue(pair.Key, out var other))
				{
					differences.Add(pair.Key + " : absent de l'export committé");
					continue;
				}
				differences.AddRange(pair.Value.Keys.Union(other.Keys, StringComparer.Ordinal)
					.Where(field => !pair.Value.TryGetValue(field, out var value)
						|| !other.TryGetValue(field, out var otherValue)
						|| !string.Equals(value, otherValue, StringComparison.Ordinal))
					.Select(field => pair.Key + " <" + field + ">"));
			}

			differences.AddRange(committed.Keys.Except(regenerated.Keys, StringComparer.Ordinal)
				.Select(key => key + " : absent de la régénération"));
			return differences;
		}

		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void Every_Configured_Culture_Is_Exported_And_No_Other(string taxonomy)
		{
			var entities = TaxonomyProbe.Entities(_exports.Export(taxonomy));
			var configured = DeclaredCultures(taxonomy);
			var exported = entities.Select(e => TaxonomyProbe.Val(e, "Language")).Distinct().ToList();

			_output.WriteLine($"configurées : {string.Join(", ", configured)} | exportées : {string.Join(", ", exported)}");

			exported.Should().BeEquivalentTo(configured,
				"le périmètre de langues exporté est celui de la config, ni plus ni moins");
		}

		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void Every_Culture_Covers_The_Same_Guid_Set(string taxonomy)
		{
			// Une traduction s'attache par Guid partagé : un Guid présent dans la culture maîtresse et
			// absent d'une autre laisse une entité non traduite côté site, sans erreur d'import.
			var entities = TaxonomyProbe.Entities(_exports.Export(taxonomy));
			// Liste, pas ensemble : l'égalité d'ENSEMBLES ne voit pas un doublon de (culture, Guid),
			// qui dupliquerait une entité à l'import (0 mesuré le 29/10 — ce fait le rend visible).
			var byCulture = entities
				.GroupBy(e => TaxonomyProbe.Val(e, "Language"))
				.ToDictionary(g => g.Key, g => g.Select(e => TaxonomyProbe.Val(e, "Guid")).ToList());

			var master = DeclaredCultures(taxonomy)[0];
			byCulture.Should().ContainKey(master, $"la culture maîtresse {master} est la première de la config");
			var masterSet = byCulture[master].ToHashSet();

			foreach (var pair in byCulture.OrderBy(p => p.Key, StringComparer.Ordinal))
			{
				pair.Value.Should().OnlyHaveUniqueItems($"{pair.Key} : un Guid ne s'exporte qu'une fois par culture");

				var present = pair.Value.ToHashSet();
				var missing = masterSet.Except(present).ToList();
				var extra = present.Except(masterSet).ToList();
				_output.WriteLine($"{pair.Key} : {present.Count} Guid (manquants {missing.Count}, en trop {extra.Count})");

				missing.Should().BeEmpty($"{pair.Key} doit couvrir toutes les entités de {master} — {string.Join(", ", missing.Take(3))}");
				extra.Should().BeEmpty($"{pair.Key} ne doit porter aucune entité absente de {master} — {string.Join(", ", extra.Take(3))}");
			}
		}

		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void Exactly_One_Root_Per_Culture(string taxonomy)
		{
			// P24-204 : la hiérarchie ne vit que dans le bloc de la culture des relations. Ailleurs,
			// AUCUN bloc ne porte d'élément de hiérarchie — « une racine par culture » ne peut donc
			// plus se mesurer par l'absence de parent : elle se mesure par le Guid de la racine,
			// lue dans la culture des relations.
			var entities = TaxonomyProbe.Entities(_exports.Export(taxonomy));
			var relationCulture = TaxonomyProbe.RelationCulture(taxonomy);
			var root = TaxonomyProbe.RootOf(entities, taxonomy);
			var rootGuid = TaxonomyProbe.Val(root, "Guid");

			foreach (var culture in entities.GroupBy(e => TaxonomyProbe.Val(e, "Language")))
			{
				var inCulture = culture
					.Where(e => string.Equals(TaxonomyProbe.Val(e, "Guid"), rootGuid, StringComparison.Ordinal))
					.ToList();

				inCulture.Should().HaveCount(1,
					$"{culture.Key} : la racine de {relationCulture} est présente une fois ({rootGuid})");
			}
		}

		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void Hierarchy_Parents_All_Resolve_Inside_The_Export(string taxonomy)
		{
			var entities = TaxonomyProbe.Entities(_exports.Export(taxonomy));
			var guids = entities.Select(e => TaxonomyProbe.Val(e, "Guid")).ToHashSet();
			var hierarchy = TaxonomyProbe.HierarchyElements(TaxonomyProbe.ConfigOf(taxonomy));

			var unresolved = entities
				.SelectMany(e => hierarchy.Select(h => TaxonomyProbe.Val(e, h)))
				.Where(parent => !string.IsNullOrEmpty(parent) && !guids.Contains(parent))
				.ToList();

			unresolved.Should().BeEmpty(
				"un Parent qui ne pointe aucun Guid de l'export casse l'arbre à l'import 2sxc — {0} non résolu(s)",
				string.Join(", ", unresolved.Take(3)));
		}

		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void Text_Fields_Carry_No_Placeholder_Literal_Nor_Double_Encoding(string taxonomy)
		{
			// Deux littéraux de gabarit atteignent la donnée et s'affichent tels quels sur le site :
			//  « [] » = champ texte vide sérialisé par 2sxc (mesuré fr-FR avant #2055) ;
			//  « {} » = expression d'interpolation vide — Interpolate découpe sur {(.+?)} et laisse
			//          donc « {} » passer littéralement (mesuré : 120 <Example>{}</Example> dans
			//          l'export Rules, 15 règles × 8 cultures, corrigé dans la config le 29/10).
			// Et un double échappement HTML se rend « &#233; » au lieu de « é ».
			var placeholders = PlaceholderLiterals;
			var entities = TaxonomyProbe.Entities(_exports.Export(taxonomy));
			var titleElement = TaxonomyProbe.TitleElement(TaxonomyProbe.ConfigOf(taxonomy));

			entities.Where(e => string.IsNullOrEmpty(TaxonomyProbe.Val(e, titleElement)))
				.Should().BeEmpty($"chaque entité, chaque culture, porte son {titleElement}");

			// Portée = TOUS les champs texte sauf les identifiants, énumérés depuis l'export lui-même.
			// La version initiale ne scannait que Name/Description/Example — les trois champs que la
			// boucle CSV réécrit — et laissait donc passer les champs hérités du fixture 2021
			// (mesuré par web2 le 29/10 : 17 « [] » dans Card/Difficulty/Date, 6 entités Fallacies).
			var marked = entities
				.SelectMany(TextCells)
				.Where(x => placeholders.Contains(x.Value))
				.ToList();
			// Échantillon et décompte SÉPARÉS de l'assertion : un tuple est un type valeur, si bien
			// que « FirstOrDefault()?.Field » ne compile pas (CS0023) et qu'un défaut de tuple ne se
			// distingue pas d'une cellule vide.
			var sample = marked.Count == 0
				? string.Empty
				: $"{TaxonomyProbe.Val(marked[0].Entity, "Language")}.{marked[0].Field}=« {marked[0].Value} »";
			var byField = string.Join(", ", marked.GroupBy(m => m.Field).Select(g => $"{g.Key}×{g.Count()}"));

			marked.Should().BeEmpty(
				"un littéral de gabarit (« [] », « {{}} ») n'est jamais du contenu — {0} occurrence(s) [{1}], ex. {2}",
				marked.Count, byField, sample);

			var encoded = entities
				.SelectMany(TextCells)
				.Select(cell => cell.Value)
				.Where(value => value.Contains("&#"))
				.ToList();
			encoded.Should().BeEmpty("les accents sortent bruts — un « &#…; » littéral est un double échappement");
		}

		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void The_Committed_Export_Carries_No_Placeholder_Literal(string taxonomy)
		{
			// Le fait précédent mesure l'export GÉNÉRÉ : il reste vert quand l'artefact committé —
			// celui qui part réellement vers 2sxc — porte encore le littéral. C'est exactement ce qui
			// s'est produit (mesuré le 29/10 : 17 « [] » dans l'artefact committé, 0 dans le fichier
			// du test, faute de fixture chargée). Un vert sur l'objet jetable ne dit rien du livré.
			var path = TaxonomyProbe.CommittedExportPath(taxonomy);
			File.Exists(path).Should().BeTrue($"l'artefact committé de {taxonomy} doit exister — {path}");

			var marked = TaxonomyProbe.Entities(path)
				.SelectMany(TextCells)
				.Where(cell => PlaceholderLiterals.Contains(cell.Value))
				.ToList();

			var sample = marked.Count == 0
				? string.Empty
				: $"{TaxonomyProbe.Val(marked[0].Entity, "Language")}.{marked[0].Field}=« {marked[0].Value} »";
			var byField = string.Join(", ", marked.GroupBy(m => m.Field).Select(g => $"{g.Key}×{g.Count()}"));

			marked.Should().BeEmpty(
				"l'artefact committé ne doit porter aucun littéral de gabarit — {0} occurrence(s) [{1}], ex. {2}",
				marked.Count, byField, sample);
		}

		/// <summary>Marqueurs de gabarit : jamais du contenu, quel que soit le champ qui les porte.</summary>
		private static readonly string[] PlaceholderLiterals = { "[]", "{}" };

		/// <summary>
		/// Éléments qui portent une <b>identité</b>, pas du contenu : un littéral de gabarit y serait
		/// une incohérence de structure. Tout le reste est du texte libre, donc soumis à la règle.
		/// </summary>
		private static readonly string[] IdentifierElements = { "Guid", "Parent", "Language", "Type" };

		/// <summary>
		/// Une cellule texte par élément enfant non-identifiant. Les noms de champs ne sont pas
		/// recopiés d'<c>Entity.cs</c> : ils sont lus dans le document, si bien qu'un champ ajouté au
		/// modèle entre dans la garde sans qu'on pense à l'ajouter ici.
		/// </summary>
		private static IEnumerable<(XElement Entity, string Field, string Value)> TextCells(XElement entity)
		{
			return entity.Elements()
				.Where(element => !IdentifierElements.Contains(element.Name.LocalName, StringComparer.Ordinal))
				.Select(element => (entity, element.Name.LocalName, element.Value));
		}

		/// <summary>
		/// #2581 : qui porte une clé, sous quel élément, lue dans quelle colonne — écrit à la main. La
		/// théorie qui suit tire ses cas et sa colonne de la config : une taxonomie qui perdrait sa clé
		/// sortirait de la théorie, et une clé lue dans <c>path</c> s'y comparerait à <c>path</c>. Les
		/// deux la laisseraient verte. Un changement délibéré se paie d'une ligne ici.
		/// </summary>
		[Fact]
		public void The_Key_Of_Each_Taxonomy_Is_The_Decided_One()
		{
			var config = new Dnn2sxcConfig();
			var keys = TaxonomyProbe.KeyedNames().ToDictionary(name => name, name =>
			{
				var taxonomyConfig = (Dnn2sxcTaxonomyExportConfig)typeof(Dnn2sxcConfig).GetProperty(name)!.GetValue(config)!;
				return $"{taxonomyConfig.KeyFieldName} <- {TaxonomyProbe.KeyColumn(taxonomyConfig)}";
			}, StringComparer.Ordinal);

			keys.Should().BeEquivalentTo(new Dictionary<string, string>
			{
				["Fallacies"] = "Pk <- PK",
				["Virtues"] = "Pk <- Pk",
				["Scenarii"] = "ScenarioGuid <- guid",
			}, "la clé d'export est décidée (#2581) : jamais path, et Rules n'en porte pas");
		}

		/// <summary>
		/// #2581 (P24-121, P24-146) : chaque bloc de chaque culture porte la clé de jointure déclarée
		/// par la config (<c>Pk</c>, <c>ScenarioGuid</c>), les huit langues d'une entité portent la même
		/// valeur, l'ensemble des clés distinctes est exactement celui de la colonne du CSV que lit
		/// l'expression de clé, et la jointure elle-même tient : le nom de l'entité (culture maîtresse
		/// et culture de la clé) est une cellule de la rangée CSV de sa clé. Seuls les nœuds que le CSV
		/// ne porte pas sortent sans clé, dans toutes les langues : aucun pour Fallacies et Virtues, la
		/// racine et les 28 groupes synthétisés pour Scenarii. L'export est celui que la config réelle
		/// produit pour cette seule taxonomie.
		/// </summary>
		[Theory]
		[MemberData(nameof(KeyedTaxonomies))]
		public void Every_Block_Carries_One_Key_Per_Entity_And_The_Key_Set_Equals_The_Csv(string taxonomy)
		{
			var exportPath = _exports.Export(taxonomy);
			var config = TaxonomyProbe.ConfigWithOnly(taxonomy, exportPath);
			var property = typeof(Dnn2sxcConfig).GetProperty(taxonomy)!;
			var taxonomyConfig = (Dnn2sxcTaxonomyExportConfig)property.GetValue(config)!;
			var keyElement = taxonomyConfig.KeyFieldName;
			keyElement.Should().NotBeNullOrEmpty($"la taxonomie {taxonomy} déclare une clé");

			var entities = TaxonomyProbe.Entities(exportPath);
			var keysPerEntity = entities
				.GroupBy(e => TaxonomyProbe.Val(e, "Guid"))
				.ToDictionary(
					g => g.Key,
					g => g.Select(e => e.Element(keyElement)?.Value).ToList());

			var keyColumn = TaxonomyProbe.KeyColumn(taxonomyConfig);
			var withoutARow = TaxonomyProbe.PathsWithoutARow(new HarvestCardIdsCsv(taxonomyConfig.CsvPath).LoadColumn("path"));
			var keyless = keysPerEntity.Where(kv => kv.Value.All(v => v == null)).Select(kv => kv.Key).ToHashSet(StringComparer.Ordinal);
			_output.WriteLine($"{taxonomy} : {keysPerEntity.Count} entités, {keyless.Count} sans {keyElement}, {withoutARow.Count} nœud(s) sans rangée CSV");
			keyless.Should().HaveCount(withoutARow.Count,
				"seuls les nœuds de {0} que le CSV ne porte pas sortent sans {1} — ex. {2}",
				taxonomy, keyElement, string.Join(", ", keyless.Take(3)));
			var hierarchy = TaxonomyProbe.HierarchyElements(taxonomyConfig);
			var parents = entities
				.SelectMany(e => hierarchy.Select(h => TaxonomyProbe.Val(e, h)))
				.ToHashSet(StringComparer.Ordinal);
			keyless.Where(guid => !parents.Contains(guid)).Should().BeEmpty(
				"un nœud synthétisé de {0} a des enfants : une feuille sans {1} est une rangée CSV qui a perdu sa clé", taxonomy, keyElement);

			var missing = keysPerEntity
				.Where(kv => !keyless.Contains(kv.Key))
				.Where(kv => kv.Value.Any(v => string.IsNullOrWhiteSpace(v) || v == "[]" || v == "[\"\"]"))
				.Select(kv => kv.Key)
				.ToList();
			missing.Should().BeEmpty("chaque bloc de chaque culture de {0} porte un {1} non vide — {2} entité(s) fautive(s), ex. {3}",
				taxonomy, keyElement, missing.Count, string.Join(", ", missing.Take(3)));

			var conflicting = keysPerEntity
				.Where(kv => kv.Value.Distinct(StringComparer.Ordinal).Count() > 1)
				.Select(kv => kv.Key)
				.ToList();
			conflicting.Should().BeEmpty("les langues d'une même entité de {0} portent le même {1} — {2} conflit(s), ex. {3}",
				taxonomy, keyElement, conflicting.Count, string.Join(", ", conflicting.Take(3)));

			var exportedKeys = keysPerEntity.Where(kv => !keyless.Contains(kv.Key))
				.SelectMany(kv => kv.Value).Distinct(StringComparer.Ordinal).ToList();
			var csvKeys = new HarvestCardIdsCsv(taxonomyConfig.CsvPath).LoadColumn(keyColumn).ToList();
			exportedKeys.Should().NotContain(string.Empty, "aucune clé vide dans l'export de {0}", taxonomy);
			csvKeys.Should().NotContain(k => string.IsNullOrWhiteSpace(k), "aucune clé vide dans le CSV de {0}", taxonomy);
			csvKeys.Distinct(StringComparer.Ordinal).Count().Should().Be(csvKeys.Count, "les clés du CSV de {0} sont distinctes", taxonomy);
			exportedKeys.OrderBy(k => k, StringComparer.Ordinal).Should().Equal(
				csvKeys.OrderBy(k => k, StringComparer.Ordinal),
				"l'ensemble des {0} distincts de l'export {1} est celui de la colonne {2} du CSV", keyElement, taxonomy, keyColumn);

			// La jointure elle-même : l'ensemble des clés ne dit pas quelle entité porte quelle clé.
			var nameLanguages = taxonomyConfig.Cultures.Select(c => c.Culture).Take(2).ToList();
			var lost = TaxonomyProbe.EntitiesWhoseNamesAreNotInTheRowOfTheirKey(
				entities, TaxonomyProbe.CsvRows(taxonomyConfig.CsvPath), keyElement, keyColumn, nameLanguages,
				TaxonomyProbe.TitleElement(taxonomyConfig));
			lost.Should().BeEmpty(
				"dans l'export de {0}, le nom ({1}) de chaque entité est une cellule de la rangée CSV de sa clé — {2} entité(s) fautive(s), ex. {3}",
				taxonomy, string.Join(", ", nameLanguages), lost.Count, string.Join(", ", lost.Take(3)));
		}

		/// <summary>
		/// Le témoin du fait précédent : deux entités aux clés échangées gardent un ensemble de clés
		/// égal à celui du CSV (la comparaison des ensembles les passe). Seule la jointure sur le nom
		/// les voit.
		/// </summary>
		[Fact]
		public void The_Join_On_The_Name_Sees_Two_Entities_Whose_Keys_Are_Swapped()
		{
			var table = new List<string[]>
			{
				new[] { "PK", "text_fr", "text_en" },
				new[] { "10", "Dix", "Ten" },
				new[] { "20", "Vingt", "Twenty" },
			};
			var nameLanguages = new[] { "en-US", "fr-FR" };

			XElement Block(string guid, string language, string name, string key) => new("Entity",
				new XElement("Guid", guid), new XElement("Language", language),
				new XElement("Name", name), new XElement("Pk", key));

			List<XElement> Export(string keyOfFirst, string keyOfSecond) => new()
			{
				Block("guid-1", "en-US", "Ten", keyOfFirst), Block("guid-1", "fr-FR", "Dix", keyOfFirst),
				Block("guid-2", "en-US", "Twenty", keyOfSecond), Block("guid-2", "fr-FR", "Vingt", keyOfSecond),
			};

			TaxonomyProbe.EntitiesWhoseNamesAreNotInTheRowOfTheirKey(Export("10", "20"), table, "Pk", "PK", nameLanguages)
				.Should().BeEmpty("chaque entité porte la clé de sa propre rangée");
			TaxonomyProbe.EntitiesWhoseNamesAreNotInTheRowOfTheirKey(Export("20", "10"), table, "Pk", "PK", nameLanguages)
				.Should().BeEquivalentTo(new[] { "guid-1", "guid-2" }, "les deux clés sont échangées");
		}

		/// <summary>
		/// Un <c>KeyFieldName</c> qui ne nomme aucune propriété texte de <c>Entity</c> échoue en tête
		/// d'export : les rangées ne sont même pas lues. Contrôle inverse — avant, l'échec venait au
		/// premier bloc écrit, après la lecture du CSV et du fixture.
		/// </summary>
		[Fact]
		public void A_KeyFieldName_Naming_No_Text_Property_Fails_Before_Any_Work()
		{
			var exportPath = TaxonomyProbe.TempExportPath("Fallacies");
			var config = TaxonomyProbe.ConfigWithOnly("Fallacies", exportPath);
			var taxonomyConfig = (Dnn2sxcTaxonomyExportConfig)typeof(Dnn2sxcConfig).GetProperty("Fallacies")!.GetValue(config)!;
			taxonomyConfig.KeyFieldName = "NoSuchProperty";

			Action act = () => Dnn2sxcTaxonomyExporter.Export(taxonomyConfig, RowsThatMustNotBeRead());

			act.Should().Throw<InvalidOperationException>()
				.WithMessage("*KeyFieldName « NoSuchProperty » ne nomme aucune propriété texte de Entity*");
			File.Exists(exportPath).Should().BeFalse("aucun export n'est écrit");
		}

		/// <summary>
		/// Signal po-2023 du 17/12 sur <c>WriteKey</c> : un fichier d'import qui porte déjà des clés
		/// (un export antérieur repris comme <c>ImportPath</c>) et un CSV qui ne les porte plus.
		/// Une clé vide n'écrivait rien — le bloc gardait alors la clé de l'import, que plus aucune
		/// rangée ne portait ; un bloc d'import sans rangée CSV la gardait de même. L'export ne porte
		/// que les clés que le CSV de l'exécution porte : toute clé héritée de l'import est effacée.
		/// </summary>
		[Fact]
		public void A_Block_Of_The_Import_Never_Keeps_A_Key_The_Csv_Does_Not_Carry()
		{
			var importPath = TaxonomyProbe.TempExportPath("Fallacies");
			var exportPath = TaxonomyProbe.TempExportPath("Fallacies");
			try
			{
				// Import : racine, A, B, C dans cet ordre (⇒ chemins 0, 1, 2, 3), tous portant une clé.
				Entity Block(string guid, string language, string key) => new()
				{
					Guid = guid,
					Language = language,
					Parent = guid == "root" ? string.Empty : "root",
					Type = "Fallacy",
					Name = "imported " + guid,
					Pk = key,
				};
				var serializer = new XmlSerializer(typeof(SexyContentData), new[] { typeof(Entity) });
				using (var stream = File.Create(importPath))
				{
					serializer.Serialize(stream, new SexyContentData
					{
						Entity = new List<Entity>
						{
							Block("root", "en-US", "70"),
							Block("a", "en-US", "88"), Block("a", "fr-FR", "88"),
							Block("b", "en-US", "99"), Block("b", "fr-FR", "99"),
							Block("c", "en-US", "30"), Block("c", "fr-FR", "30"),
						},
					});
				}

				var config = new Dnn2sxcTaxonomyExportConfig
				{
					EntityTypeName = "Fallacy",
					RootName = "Fallacies",
					ContextKey = "row",
					KeyFieldName = "Pk",
					KeyExpression = @"{row.Key}",
					ImportPath = importPath,
					ExportPath = exportPath,
					Cultures =
					{
						// Les trois expressions de chaque culture sont obligées par le moteur (une
						// expression nulle lève à l'interpolation) : les deux dont le fait ne se sert
						// pas sont vides, comme le CSV serait muet.
						new Dnn2sxcCultureConfig { Culture = "en-US", TitleExpression = @"{row.TitleEn}", DescriptionExpression = string.Empty, ExampleExpression = string.Empty },
						new Dnn2sxcCultureConfig { Culture = "fr-FR", TitleExpression = @"{row.TitleFr}", DescriptionExpression = string.Empty, ExampleExpression = string.Empty },
					},
				};
				// CSV : la racine porte 0 ; A a perdu sa clé ; B n'a plus de rangée ; C a changé de clé.
				var rows = new List<(string Path, object Entity)>
				{
					("0", new KeyedRow { Key = "0" }),
					("1", new KeyedRow { Key = string.Empty }),
					("3", new KeyedRow { Key = "33" }),
				};

				Dnn2sxcTaxonomyExporter.Export(config, rows);

				var blocks = TaxonomyProbe.Entities(exportPath);
				var byGuid = blocks.GroupBy(e => TaxonomyProbe.Val(e, "Guid"), StringComparer.Ordinal)
					.ToDictionary(g => g.Key, g => g.ToList(), StringComparer.Ordinal);
				byGuid.Keys.Should().BeEquivalentTo(new[] { "root", "a", "b", "c" },
					"l'import garde ses quatre entités : rien n'est perdu ni créé");
				foreach (var pair in byGuid)
				{
					pair.Value.Should().HaveCount(2, $"{pair.Key} : deux cultures sont configurées");
				}

				IReadOnlyList<string> KeysOf(string guid) => byGuid[guid]
					.Select(e => e.Element("Pk")?.Value ?? "<absent>").ToList();
				KeysOf("root").Should().Equal(new[] { "0", "0" },
					"la clé du CSV remplace celle de l'import, sur le bloc et sur sa traduction");
				KeysOf("c").Should().Equal(new[] { "33", "33" },
					"une clé changée au CSV est écrite sur le bloc et sur sa traduction d'import");
				KeysOf("a").Should().Equal(new[] { "<absent>", "<absent>" },
					"clé vidée au CSV : ni le bloc ni sa traduction d'import ne gardent celle de l'import (88)");
				KeysOf("b").Should().Equal(new[] { "<absent>", "<absent>" },
					"bloc d'import sans rangée CSV : il ne garde pas la clé de l'import (99)");
			}
			finally
			{
				File.Delete(importPath);
				File.Delete(exportPath);
			}
		}

		/// <summary>Rangée typée minimale pour les expressions <c>{row.…}</c> du fait précédent.</summary>
		private sealed class KeyedRow
		{
			public string Key { get; set; } = string.Empty;

			public string TitleEn { get; set; } = string.Empty;

			public string TitleFr { get; set; } = string.Empty;
		}

		private static IEnumerable<(string Path, object Entity)> RowsThatMustNotBeRead()
		{
			throw new InvalidOperationException("les rangées ont été lues : l'export a travaillé avant de refuser le KeyFieldName");
#pragma warning disable CS0162 // inaccessible : le throw ci-dessus est le témoin, yield break fait de la méthode un itérateur
			yield break;
#pragma warning restore CS0162
		}

		private static List<string> DeclaredCultures(string taxonomy)
		{
			var config = new Dnn2sxcConfig();
			var property = typeof(Dnn2sxcConfig).GetProperty(taxonomy)!;
			var taxonomyConfig = (Dnn2sxcTaxonomyExportConfig)property.GetValue(config)!;
			return taxonomyConfig.Cultures.Select(c => c.Culture).ToList();
		}
	}
}
