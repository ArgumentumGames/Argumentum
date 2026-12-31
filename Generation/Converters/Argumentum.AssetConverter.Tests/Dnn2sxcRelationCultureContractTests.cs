using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Xml.Linq;
using System.Xml.Serialization;
using Argumentum.AssetConverter.Dnn2sxc;
using Argumentum.AssetConverter.Entities;
using FluentAssertions;
using Xunit;
using Xunit.Abstractions;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// #136, P24-204 — l'export de la taxonomie <b>tel que l'import réel l'accepte</b>.
	/// <para>
	/// L'importeur 2sxc refuse un fichier qui porte une relation ou une valeur non textuelle dans
	/// plusieurs langues : « An item with the same key has already been added » (mesuré par ai-01
	/// sur l'application d'essai, #136 c.8221825075). Ces valeurs — <c>Parent</c>,
	/// <c>Category</c>, <c>Subcategory</c>, <c>Card</c>, <c>Order</c> — ne sont donc écrites que
	/// dans le bloc de la <b>culture des relations</b> (la langue maîtresse du site), et
	/// <b>absentes</b> partout ailleurs : jamais vides, l'importeur refusant la chaîne vide.
	/// </para>
	/// <para>
	/// Ce fichier porte aussi la règle de l'identifiant : la fiche tire son GUID de la <b>clé</b>
	/// de sa rangée CSV, pas de son chemin — un nœud déplacé garde ainsi son identifiant, et un
	/// ré-import met à jour au lieu de dupliquer.
	/// </para>
	/// </summary>
	public class Dnn2sxcRelationCultureContractTests : IClassFixture<CommonExportFixture>
	{
		private readonly CommonExportFixture _exports;
		private readonly ITestOutputHelper _output;

		public Dnn2sxcRelationCultureContractTests(
			CommonExportFixture exports,
			ITestOutputHelper output)
		{
			_exports = exports;
			_output = output;
		}

		/// <summary>Les taxonomies câblées — dérivées, jamais listées à la main.</summary>
		public static IEnumerable<object[]> WiredTaxonomies =>
			TaxonomyProbe.WiredNames().Select(name => new object[] { name });

		/// <summary>Les éléments qui portent une valeur <b>non textuelle</b> (P24-204).</summary>
		private static readonly string[] NonTextElements = { "Card", "Order" };

		/// <summary>
		/// La hiérarchie et les valeurs non textuelles ne sont écrites que dans le bloc de la
		/// culture des relations (P24-204). Ailleurs, l'élément est <b>absent</b> — jamais vide :
		/// l'importeur 2sxc refuse la chaîne vide là où il accepte l'absence (mesuré par ai-01).
		/// </summary>
		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void Relations_And_Non_Textual_Values_Appear_In_The_Relation_Culture_Only(string taxonomy)
		{
			var entities = TaxonomyProbe.Entities(_exports.Export(taxonomy));
			var relationCulture = TaxonomyProbe.RelationCulture(taxonomy);
			var hierarchy = TaxonomyProbe.HierarchyElements(TaxonomyProbe.ConfigOf(taxonomy));
			var forbidden = hierarchy.Concat(NonTextElements).Distinct().ToList();

			var intruders = entities
				.Where(e => !string.Equals(TaxonomyProbe.Val(e, "Language"), relationCulture, StringComparison.OrdinalIgnoreCase))
				.Where(e => forbidden.Any(tag => e.Element(tag) != null))
				.Select(e => $"{TaxonomyProbe.Val(e, "Language")} {TaxonomyProbe.Val(e, "Guid")} : "
					+ string.Join(", ", forbidden.Where(tag => e.Element(tag) != null)))
				.ToList();

			intruders.Should().BeEmpty(
				"l'importeur 2sxc refuse un fichier qui porte une relation ou une valeur non textuelle dans "
				+ "plusieurs langues (ai-01, #136 c.8221825075) — {0} bloc(s) fautif(s), ex. {1}",
				intruders.Count, string.Join(" | ", intruders.Take(3)));

			// Le CONTROLE INVERSE : la culture des relations porte bien la hiérarchie, sans quoi le
			// fait précédent passerait sur un export sans arbre.
			var inRelation = entities
				.Where(e => string.Equals(TaxonomyProbe.Val(e, "Language"), relationCulture, StringComparison.OrdinalIgnoreCase))
				.ToList();
			var withHierarchy = inRelation.Count(e => hierarchy.Any(h => !string.IsNullOrEmpty(TaxonomyProbe.Val(e, h))));
			withHierarchy.Should().BeGreaterThan(0,
				$"{relationCulture} : la hiérarchie est écrite — un export sans elle construirait un arbre vide");

			// Dans le bloc de la culture des relations, l'élément est PORTEUR ou ABSENT — jamais vide :
			// la chaîne vide est ce que l'importeur refuse (ai-01, #136 c.8221825075, mesuré sur
			// Parent). Le contrôle inverse en est la ligne ci-dessus : la culture porte la hiérarchie.
			var emptied = inRelation
				.SelectMany(e => forbidden
					.Where(tag => e.Element(tag) != null)
					.Select(tag => (Entity: e, Tag: tag, Value: e.Element(tag)!.Value)))
				.Where(x => string.IsNullOrWhiteSpace(x.Value) || x.Value == "[]")
				.Select(x => $"{TaxonomyProbe.Val(x.Entity, "Guid")} <{x.Tag}> = « {x.Value} »")
				.ToList();
			emptied.Should().BeEmpty(
				$"{relationCulture} : une relation ou une valeur non textuelle porte une valeur ou est absente — "
				+ "{0} élément(s) vide(s), ex. {1}",
				emptied.Count, string.Join(" | ", emptied.Take(3)));

			// Les valeurs non textuelles déclarées par la config sont dans CE bloc, et lui seul.
			var config = TaxonomyProbe.ConfigOf(taxonomy);
			if (!string.IsNullOrWhiteSpace(config.CardExpression))
			{
				inRelation.Should().OnlyContain(e => e.Element("Card") != null,
					$"{relationCulture} : la colonne « carte » est un booléen, il est écrit sur chaque fiche");
			}
			else
			{
				entities.Should().OnlyContain(e => e.Element("Card") == null,
					$"{taxonomy} ne déclare pas de colonne « carte » : aucun élément Card n'est écrit");
			}
		}

		/// <summary>
		/// Le GUID de la fiche vient de la <b>clé</b> de sa rangée CSV, pas de son chemin : un nœud
		/// déplacé dans l'arbre garde le même identifiant, et un ré-import 2sxc le met à jour au
		/// lieu de le dupliquer (P24-204).
		/// </summary>
		[Fact]
		public void Moving_A_Node_Keeps_Its_Identifier()
		{
			var first = TaxonomyProbe.TempExportPath("Fallacies");
			var second = TaxonomyProbe.TempExportPath("Fallacies");
			try
			{
				// Deux exports du même jeu de rangées, le nœud « 20 » déplacé sous une autre
				// famille : « 1.1 » devient « 2.1 ». La clé ne change pas — l'identifiant non plus.
				var before = ExportRows(first, new[]
				{
					("0", "0"), ("1", "10"), ("2", "11"), ("1.1", "20"),
				});
				var after = ExportRows(second, new[]
				{
					("0", "0"), ("1", "10"), ("2", "11"), ("2.1", "20"),
				});

				var guidBefore = GuidOfKey(before, "20");
				var guidAfter = GuidOfKey(after, "20");

				_output.WriteLine($"déplacé : « 1.1 » → « 2.1 » | Guid avant {guidBefore} | après {guidAfter}");

				// Le contrôle : le nœud A BOUGE bien de parent — sans cela, le fait ne prouverait rien.
				GuidOfKey(after, "10").Should().NotBe(GuidOfKey(after, "20"),
					"les deux nœuds sont distincts");
				ParentOfKey(after, "20").Should().NotBe(ParentOfKey(before, "20"),
					"le nœud déplacé a changé de parent — le déplacement a bien eu lieu");

				guidAfter.Should().Be(guidBefore,
					"l'identifiant de la fiche vient de sa clé de jointure, pas de son chemin : un nœud "
					+ "déplacé garde son GUID, et le ré-import met à jour au lieu de dupliquer");
			}
			finally
			{
				File.Delete(first);
				File.Delete(second);
			}
		}

		/// <summary>
		/// L'arbre des sophismes : sept familles, la racine seule sans parent, et les comptes de
		/// chaque famille — ceux du corpus (MESURÉ au CSV) et ceux de l'export, qui doivent se
		/// ressembler exactement (P24-204).
		/// </summary>
		[Fact]
		public void The_Fallacies_Tree_Keeps_Its_Seven_Families_And_One_Parentless_Card()
		{
			var entities = TaxonomyProbe.Entities(_exports.Export("Fallacies"));
			var relationCulture = TaxonomyProbe.RelationCulture("Fallacies");
			var inRelation = entities
				.Where(e => string.Equals(TaxonomyProbe.Val(e, "Language"), relationCulture, StringComparison.OrdinalIgnoreCase))
				.ToList();

			var withoutParent = inRelation
				.Where(e => string.IsNullOrEmpty(TaxonomyProbe.Val(e, "Parent")))
				.ToList();
			withoutParent.Should().HaveCount(1,
				$"{relationCulture} : une seule fiche sans parent (la racine)");

			// Les sept familles : les enfants de la racine.
			var rootGuid = TaxonomyProbe.Val(withoutParent[0], "Guid");
			var families = inRelation
				.Where(e => string.Equals(TaxonomyProbe.Val(e, "Parent"), rootGuid, StringComparison.Ordinal))
				.ToList();
			families.Should().HaveCount(7, "le corpus des sophismes a sept familles");

			// La taille de chaque famille, mesurée sur l'export (sous-arbre) et sur le CSV (rangées).
			var childrenOf = inRelation
				.Where(e => !string.IsNullOrEmpty(TaxonomyProbe.Val(e, "Parent")))
				.GroupBy(e => TaxonomyProbe.Val(e, "Parent"), StringComparer.Ordinal)
				.ToDictionary(g => g.Key, g => g.Select(e => TaxonomyProbe.Val(e, "Guid")).ToList(), StringComparer.Ordinal);

			int SubtreeSize(string guid)
			{
				var size = 1;
				var stack = new Stack<string>();
				stack.Push(guid);
				while (stack.Count > 0)
				{
					var current = stack.Pop();
					if (!childrenOf.TryGetValue(current, out var children))
					{
						continue;
					}
					size += children.Count;
					foreach (var child in children)
					{
						stack.Push(child);
					}
				}
				return size;
			}

			var rows = Fallacy.Load(FallaciesCsvPath()).ToList();
			var familyOfKey = rows.ToDictionary(r => r.PK, r => r.Path.Split('.')[0], StringComparer.Ordinal);
			var csvCounts = rows
				.GroupBy(r => r.Path.Split('.')[0], StringComparer.Ordinal)
				.ToDictionary(g => g.Key, g => g.Count(), StringComparer.Ordinal);

			var exportSizes = families
				.Select(f => new
				{
					Key = TaxonomyProbe.Val(f, "Pk"),
					Size = SubtreeSize(TaxonomyProbe.Val(f, "Guid")),
				})
				.ToList();

			foreach (var family in exportSizes)
			{
				var segment = family.Key != null && familyOfKey.TryGetValue(family.Key, out var found)
					? found
					: null;
				segment.Should().NotBeNull($"la famille {family.Key} se joint à une rangée du CSV");
				csvCounts[segment!].Should().Be(family.Size,
					$"la famille « {segment} » compte {family.Size} nœuds dans l'export et {csvCounts[segment!]} dans le CSV");
			}

			var sizes = exportSizes.Select(f => f.Size).OrderBy(s => s).ToList();
			_output.WriteLine("familles (triées) : " + string.Join(", ", sizes));
			sizes.Should().Equal(new List<int> { 89, 102, 102, 126, 174, 394, 420 },
				"les sept comptes de familles du corpus des sophismes (MESURÉ au CSV, P24-204)");
		}

		/// <summary>
		/// La valeur <c>Card</c> dit si la fiche est au jeu : elle suit la colonne « carte » du CSV
		/// (P24-204). Les 175 fiches du jeu portent « True », les autres « False ».
		/// </summary>
		[Fact]
		public void The_Card_Value_Follows_The_Carte_Column_Of_The_Csv()
		{
			var entities = TaxonomyProbe.Entities(_exports.Export("Fallacies"));
			var relationCulture = TaxonomyProbe.RelationCulture("Fallacies");
			var rows = Fallacy.Load(FallaciesCsvPath()).ToDictionary(r => r.PK, r => r, StringComparer.Ordinal);

			var cards = entities
				.Where(e => string.Equals(TaxonomyProbe.Val(e, "Language"), relationCulture, StringComparison.OrdinalIgnoreCase))
				.Select(e => new
				{
					Key = TaxonomyProbe.Val(e, "Pk"),
					Card = TaxonomyProbe.Val(e, "Card"),
				})
				.ToList();

			var mismatches = cards
				.Select(c => new { c.Key, c.Card, Row = c.Key != null && rows.TryGetValue(c.Key, out var row) ? row : null })
				.Where(c => c.Row != null)
				.Where(c => c.Card != (c.Row!.Carte.HasValue ? "True" : "False"))
				.Select(c => $"{c.Key} : « {c.Card} »")
				.ToList();

			mismatches.Should().BeEmpty(
				"la valeur Card suit la colonne « carte » du CSV — {0} fiche(s) fautive(s), ex. {1}",
				mismatches.Count, string.Join(", ", mismatches.Take(3)));

			var inDeck = cards.Count(c => c.Card == "True");
			inDeck.Should().Be(rows.Values.Count(r => r.Carte.HasValue),
				"le nombre de fiches au jeu est celui du CSV");
		}

		/// <summary>
		/// <c>Order</c> (P24-204) : le rang de la fiche parmi ses frères — le dernier segment de son
		/// chemin CSV — écrit dans le seul bloc de la culture des relations, et seulement pour le
		/// type qui déclare l'attribut (<c>Fallacy</c>, RAPPORTÉ par le plan d'import § 8). Les
		/// trois autres types ne le déclarent pas : aucun élément, sinon le type l'ignore en silence.
		/// </summary>
		[Theory]
		[MemberData(nameof(WiredTaxonomies))]
		public void Order_Is_The_Rank_Among_Siblings_And_Only_Where_The_Type_Declares_It(string taxonomy)
		{
			var entities = TaxonomyProbe.Entities(_exports.Export(taxonomy));
			var relationCulture = TaxonomyProbe.RelationCulture(taxonomy);
			var config = TaxonomyProbe.ConfigOf(taxonomy);

			if (!config.WriteOrder)
			{
				entities.Should().OnlyContain(e => e.Element("Order") == null,
					$"le type de {taxonomy} ne déclare pas Order : aucun élément Order n'est écrit");
				return;
			}

			entities
				.Where(e => !string.Equals(TaxonomyProbe.Val(e, "Language"), relationCulture, StringComparison.OrdinalIgnoreCase))
				.Should().OnlyContain(e => e.Element("Order") == null,
					$"hors {relationCulture}, aucun élément Order");

			var ordered = entities
				.Where(e => string.Equals(TaxonomyProbe.Val(e, "Language"), relationCulture, StringComparison.OrdinalIgnoreCase))
				.Where(e => e.Element("Order") != null)
				.ToDictionary(e => TaxonomyProbe.Val(e, "Pk"), e => TaxonomyProbe.Val(e, "Order"), StringComparer.Ordinal);

			var rows = Fallacy.Load(FallaciesCsvPath()).Where(r => r.Path != "0").ToList();
			ordered.Should().HaveCount(rows.Count,
				$"{relationCulture} : chaque fiche sauf la racine porte son rang — la racine n'a pas de frère");

			var wrong = rows
				.Select(r => new { r.PK, r.Path, Expected = r.Path.Substring(r.Path.LastIndexOf('.') + 1) })
				.Select(r => new { r.PK, r.Path, r.Expected, Actual = ordered.TryGetValue(r.PK, out var found) ? found : "<absent>" })
				.Where(r => r.Expected != r.Actual)
				.Select(r => $"{r.PK} « {r.Path} » : « {r.Actual} » au lieu de « {r.Expected} »")
				.ToList();
			wrong.Should().BeEmpty(
				"Order est le dernier segment du chemin CSV — {0} écart(s), ex. {1}",
				wrong.Count, string.Join(" | ", wrong.Take(3)));
		}

		/// <summary>Le CSV des sophismes, tel que la config le déclare.</summary>
		private static string FallaciesCsvPath()
		{
			return TaxonomyProbe.ResolveFromRepo(TaxonomyProbe.ConfigOf("Fallacies").CsvPath);
		}

		/// <summary>
		/// Un export de rangées minimales (chemin + clé), dans un fichier jetable. La config est
		/// celle de la production, moins les chemins : seule la lecture du CSV change.
		/// </summary>
		private static List<XElement> ExportRows(string exportPath, IEnumerable<(string Path, string Key)> rows)
		{
			var config = new Dnn2sxcTaxonomyExportConfig
			{
				EntityTypeName = "Fallacy",
				RootName = "Fallacies",
				ContextKey = "row",
				KeyFieldName = "Pk",
				KeyExpression = @"{row.Key}",
				ImportPath = "",
				ExportPath = exportPath,
				Cultures =
				{
					new Dnn2sxcCultureConfig { Culture = "en-US", TitleExpression = @"{row.Key}", DescriptionExpression = string.Empty, ExampleExpression = string.Empty },
					new Dnn2sxcCultureConfig { Culture = "fr-FR", TitleExpression = @"{row.Key}", DescriptionExpression = string.Empty, ExampleExpression = string.Empty },
				},
			};

			Dnn2sxcTaxonomyExporter.Export(config, rows.Select(r => (r.Path, (object)new KeyedRow { Key = r.Key })));

			return TaxonomyProbe.Entities(exportPath);
		}

		/// <summary>Le GUID du bloc de la culture maîtresse qui porte une clé donnée.</summary>
		private static string GuidOfKey(List<XElement> entities, string key)
		{
			var block = entities.Single(e =>
				string.Equals(TaxonomyProbe.Val(e, "Language"), "en-US", StringComparison.Ordinal)
				&& string.Equals(TaxonomyProbe.Val(e, "Pk"), key, StringComparison.Ordinal));
			return TaxonomyProbe.Val(block, "Guid");
		}

		/// <summary>Le parent du bloc de la culture maîtresse qui porte une clé donnée.</summary>
		private static string ParentOfKey(List<XElement> entities, string key)
		{
			var block = entities.Single(e =>
				string.Equals(TaxonomyProbe.Val(e, "Language"), "en-US", StringComparison.Ordinal)
				&& string.Equals(TaxonomyProbe.Val(e, "Pk"), key, StringComparison.Ordinal));
			return TaxonomyProbe.Val(block, "Parent");
		}

		/// <summary>Rangée typée minimale pour les expressions <c>{row.…}</c>.</summary>
		private sealed class KeyedRow
		{
			public string Key { get; set; } = string.Empty;
		}
	}
}
