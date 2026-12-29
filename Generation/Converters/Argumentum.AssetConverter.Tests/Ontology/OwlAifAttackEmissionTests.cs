using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading.Tasks;
using System.Xml.Linq;
using Argumentum.AssetConverter.Entities;
using Argumentum.AssetConverter.Ontology;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.Ontology
{
	/// <summary>
	/// #498 (P24-196) — the AIF attack EDGE must be emitted under the same guard as its ANNOTATION.
	///
	/// MEASURED 2026-12-29 on the corpus, by exact column name on
	/// "Cards/Fallacies/Argumentum Fallacies - Taxonomy.csv": 145 rows carry AIF_attackType
	/// (undercut 87 / undermine 53 / rebut 5), 145 carry AIF_attackedNode, and 0 rows carry a
	/// type with a blank node. The Fallacies generator, however, emitted the aifAttackedNode
	/// OBJECT ASSERTION outside the <c>if (!string.IsNullOrWhiteSpace(fallacy.AIFAttackedNode))</c>
	/// guard that its own indentation claimed (the missing braces): the annotation was guarded,
	/// the assertion was not. On today's corpus the defect is therefore LATENT — no committed
	/// artefact shows it — and it becomes loud the day a row carries a type with a blank node:
	/// a null node throws (NullReferenceException on AIFAttackedNode.Trim()), an empty one mints
	/// the bare AIF namespace ("http://www.arg.dundee.ac.uk/aif#") as the attacked node, i.e. an
	/// edge to no node at all.
	///
	/// The control is therefore SYNTHETIC and goes through the PRODUCTION channel: the private
	/// OwlDocumentConfig.CreateOwlDocument is invoked by reflection — the same shape as
	/// OwlE2EGenerationValidationTests uses for the production validator — and the result is read
	/// from the PUBLISHED OWL2XML bytes (the artefact consumers read; the #133 lesson: a
	/// test-side replica of the call pins nothing). Removing the braces turns the blank-node
	/// fact red; the measured-node fact stays green (the fix must not lose the edge).
	/// </summary>
	public class OwlAifAttackEmissionTests
	{
		private const string FallaciesNs = "https://www.argumentum.games/argumentum_fallacies.owl#";
		private const string AifNs = "http://www.arg.dundee.ac.uk/aif#";

		// ── the production channel ────────────────────────────────────────────────────

		private static async Task<XDocument> GenerateAsync(params Fallacy[] fallacies)
		{
			var document = new OwlGeneratorConfig().DocumentConfigs.Single();
			var create = typeof(OwlDocumentConfig).GetMethod("CreateOwlDocument",
				BindingFlags.NonPublic | BindingFlags.Instance);
			create.Should().NotBeNull(
				"OwlDocumentConfig.CreateOwlDocument is the production channel of the AIF attack layer " +
				"(P24-196): a rename must fail here, loudly, instead of silently unpinning the layer.");

			var directory = Path.Combine(Path.GetTempPath(), "ArgumentumTests_OwlAifAttack",
				Guid.NewGuid().ToString("N"));
			Directory.CreateDirectory(directory);
			var path = Path.Combine(directory, "argumentum.owl");
			try
			{
				// The corpus is synthetic; the generator body reads neither the asset config nor the
				// language, so both are passed null on purpose (no global state is consulted).
				await (Task)create.Invoke(document, new object?[] { fallacies, null, null, path })!;
				// Load(string) closes the file before returning, so the directory can be removed below.
				return XDocument.Load(path);
			}
			finally
			{
				try
				{
					Directory.Delete(directory, recursive: true);
				}
				catch (IOException)
				{
					// The scratch directory is out of the repository; leaving it behind harms nothing.
				}
			}
		}

		// ── the published bytes ───────────────────────────────────────────────────────

		private static IEnumerable<XElement> Elements(XDocument doc, string localName)
			=> doc.Descendants().Where(e => e.Name.LocalName == localName);

		private static string? Iri(XElement element) => (string?)element.Attribute("IRI");

		private static IEnumerable<XElement> IriChildren(XElement element)
			=> element.Elements().Where(e => e.Name.LocalName == "IRI");

		private static string? PropertyIri(XElement assertion)
		{
			var property = assertion.Elements().FirstOrDefault(e => e.Name.LocalName == "AnnotationProperty");
			return property is null ? null : Iri(property);
		}

		/// <summary>The aifAttackType literal annotations, as (subject, value).</summary>
		private static List<(string Subject, string Value)> TypeAnnotations(XDocument doc)
		{
			var found = new List<(string, string)>();
			foreach (var assertion in Elements(doc, "AnnotationAssertion"))
			{
				if (PropertyIri(assertion) != FallaciesNs + "aifAttackType")
				{
					continue;
				}
				var subject = IriChildren(assertion).FirstOrDefault();
				var literal = assertion.Elements().FirstOrDefault(e => e.Name.LocalName == "Literal");
				if (subject is null || literal is null)
				{
					continue;
				}
				found.Add((subject.Value, literal.Value));
			}
			return found;
		}

		/// <summary>The aifAttackedNode resource annotations, as (subject, object).</summary>
		private static List<(string Subject, string Object)> NodeAnnotations(XDocument doc)
		{
			var found = new List<(string, string)>();
			foreach (var assertion in Elements(doc, "AnnotationAssertion"))
			{
				if (PropertyIri(assertion) != FallaciesNs + "aifAttackedNode")
				{
					continue;
				}
				var iris = IriChildren(assertion).ToList();
				if (iris.Count < 2)
				{
					continue;
				}
				found.Add((iris[0].Value, iris[1].Value));
			}
			return found;
		}

		/// <summary>The aifAttackedNode object assertions, as (subject, object).</summary>
		private static List<(string Subject, string Object)> NodeAssertions(XDocument doc)
		{
			var found = new List<(string, string)>();
			foreach (var assertion in Elements(doc, "ObjectPropertyAssertion"))
			{
				var property = assertion.Elements().FirstOrDefault(e => e.Name.LocalName == "ObjectProperty");
				if (property is null || Iri(property) != FallaciesNs + "aifAttackedNode")
				{
					continue;
				}
				var individuals = assertion.Elements()
					.Where(e => e.Name.LocalName == "NamedIndividual").ToList();
				if (individuals.Count < 2)
				{
					continue;
				}
				found.Add((Iri(individuals[0]) ?? "", Iri(individuals[1]) ?? ""));
			}
			return found;
		}

		/// <summary>Every IRI in the file that is the bare AIF namespace — i.e. an entity with no
		/// fragment, which is what an empty attacked-node cell used to mint.</summary>
		private static List<string> BareNamespaceIris(XDocument doc)
		{
			var found = new List<string>();
			foreach (var element in doc.Descendants())
			{
				foreach (var attribute in element.Attributes())
				{
					if (attribute.Value == AifNs)
					{
						found.Add(element.Name.LocalName + "/@" + attribute.Name.LocalName);
					}
				}
				if (element.Name.LocalName == "IRI" && element.Value == AifNs)
				{
					found.Add("IRI element");
				}
			}
			return found;
		}

		// ── the synthetic corpus ─────────────────────────────────────────────────────

		/// <summary>A synthetic row: a REAL pk (the generator refuses an unknown one, P24-34), the
		/// AIF cells overwritten. <paramref name="attackedNode"/> accepts null on purpose: it is one
		/// of the three blank variants of the discriminating theory.</summary>
		private static Fallacy Row(string pk, string attackType, string? attackedNode)
			=> new Fallacy
			{
				PK = pk,
				Path = "synthetic." + pk,
				Depth = 1,
				TextFr = "Temoin " + pk,
				TextEn = "Witness " + pk,
				DescFr = "Definition temoin.",
				DescEn = "Witness definition.",
				ExampleFr = "Exemple temoin.",
				ExampleEn = "Witness example.",
				AIFAttackType = attackType,
				AIFAttackedNode = attackedNode!,
			};

		private static Fallacy Root() => Row("0", "", "");

		private static string ConceptIri(string pk) => FallaciesNs + OwlIriRegistry.Fallacies[pk];

		// ── the facts ────────────────────────────────────────────────────────────────

		/// <summary>DISCRIMINATING: a typed fallacy whose attacked-node cell is blank emits the
		/// attack TYPE and no edge at all. Without the braces (P24-196), the null variant throws
		/// (AIFAttackedNode.Trim()) and the empty/blank variants mint the bare AIF namespace as
		/// the attacked node.</summary>
		[Theory]
		[InlineData(null)]
		[InlineData("")]
		[InlineData("   ")]
		public async Task TypedFallacyWithBlankNode_EmitsTheAttackTypeAndNoEdge(string? blankNode)
		{
			var doc = await GenerateAsync(Root(), Row("2", " undercut ", blankNode));

			var types = TypeAnnotations(doc);
			types.Should().HaveCount(1,
				"one aifAttackType annotation per typed fallacy — the type is emitted whatever the " +
				"attacked-node cell holds; the fix guards the EDGE, it does not swallow the type.");
			types[0].Subject.Should().Be(ConceptIri("2"),
				"the subject is always the fallacy's own concept (#498).");
			types[0].Value.Should().Be("undercut",
				"the type literal is the trimmed cell value.");

			NodeAnnotations(doc).Should().BeEmpty(
				"a blank attacked-node cell emits no aifAttackedNode annotation — that guard was already " +
				"there; the defect was its sibling, the object assertion.");

			NodeAssertions(doc).Should().BeEmpty(
				"P24-196 (#498): the aifAttackedNode OBJECT ASSERTION must be emitted under the SAME guard " +
				"as its annotation. Unguarded, a blank node mints the bare AIF namespace " +
				"('http://www.arg.dundee.ac.uk/aif#') as the attacked node — an edge to no node at all — " +
				"or throws on a null cell. Mirrors the Virtues generator, which guards both.");

			BareNamespaceIris(doc).Should().BeEmpty(
				"no entity of the emitted ontology may carry the bare AIF namespace: it is the signature of " +
				"an empty attacked-node cell (the node resource is built from namespace + cell value).");
		}

		/// <summary>GUARD (green before and after the fix): a measured node still produces both
		/// forms of the edge — the annotation (SKOS reading) and the object assertion (the
		/// reason the edge is inferable at all, #133 / CoursIA#13567).</summary>
		[Fact]
		public async Task TypedFallacyWithMeasuredNode_EmitsTheAnnotationAndTheAssertion()
		{
			var doc = await GenerateAsync(Root(), Row("4", "rebut", " CA-node "));

			var types = TypeAnnotations(doc);
			types.Should().HaveCount(1,
				"one aifAttackType annotation per typed fallacy.");
			types[0].Value.Should().Be("rebut",
				"the type literal is the trimmed cell value.");

			var nodeAnnotations = NodeAnnotations(doc);
			nodeAnnotations.Should().HaveCount(1,
				"a measured attacked node emits one aifAttackedNode annotation (the SKOS reading of the edge).");
			nodeAnnotations[0].Subject.Should().Be(ConceptIri("4"),
				"the subject is always the fallacy's own concept (#498).");
			nodeAnnotations[0].Object.Should().Be(AifNs + "CA-node",
				"the node IRI is the AIF namespace + the trimmed cell value.");

			var assertions = NodeAssertions(doc);
			assertions.Should().HaveCount(1,
				"the object assertion is the reason the AIF attack edge is inferable (#133); the fix must " +
				"not lose it.");
			assertions[0].Subject.Should().Be(ConceptIri("4"),
				"the subject is always the fallacy's own concept (#498).");
			assertions[0].Object.Should().Be(AifNs + "CA-node",
				"the asserted node is the trimmed cell value, in the AIF namespace.");
		}

		/// <summary>GUARD (green before and after the fix): the outer guard — no attack type, no
		/// attack layer at all, even when the node cell carries a value.</summary>
		[Fact]
		public async Task UntypedFallacyCarryingANode_EmitsNothing()
		{
			var doc = await GenerateAsync(Root(), Row("1", "", "CA-node"));

			TypeAnnotations(doc).Should().BeEmpty(
				"no attack type => no attack layer at all: the outer guard is the AIF_attackType cell.");
			NodeAnnotations(doc).Should().BeEmpty(
				"a node cell without a type emits no aifAttackedNode annotation.");
			NodeAssertions(doc).Should().BeEmpty(
				"a node cell without a type emits no aifAttackedNode object assertion either.");
		}
	}
}
