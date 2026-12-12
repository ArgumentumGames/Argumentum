using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// Garde des polices arabes **épinglées** (P23-95, grain Vertus <c>ar</c>).
	/// <para>
	/// La capture (dom-to-image-more) résout les polices de la page qu'elle rend en
	/// retéléchargant la feuille de style ET chaque fichier de police sur le réseau,
	/// puis en incorporant les octets reçus comme data-URI. La typographie d'une
	/// carte arabe dépend donc de la réponse d'un tiers au moment de la récolte.
	/// </para>
	/// <para>
	/// Mesuré (instrument de bandes d'ai-01, #134 c.7648331263) : dans le paquet
	/// P23-71, <b>123 des 131</b> faces Vertus <c>ar</c> diffèrent de la
	/// <c>v2.1.0-review</c> publiée dans la bande du titre, alors que le gabarit
	/// et la bibliothèque de capture n'ont pas changé depuis ce rendu publié. La
	/// récolte ne garde que des images : les octets de police embarqués ce jour-là
	/// ne sont pas connus, et le mécanisme précis de la confusion n'est <b>pas</b>
	/// établi.
	/// </para>
	/// <para>
	/// Établi le 12/12 : gabarit épinglé, un rendu Debug reproduit les faces
	/// <c>ar</c> publiées (131/131 dans les bandes du titre et de l'illustration) ;
	/// gabarit NON épinglé, alimenté en octets étrangers dans l'emplacement
	/// 'Vazirmatn' de la pile
	/// <c>.argu-lang-ar { font-family: 'Vazirmatn', 'Noto Naskh Arabic', sans-serif }</c>,
	/// il reproduit la géométrie défectueuse.
	/// </para>
	/// <para>
	/// Le correctif épingle les deux familles **dans le gabarit** (data-URI,
	/// écrites par <c>tools/pin-arabic-fonts.py</c>) : la capture ne demande plus
	/// les octets qui décident de la typographie arabe. Cette garde relit les
	/// data-URI du gabarit et les compare aux binaires du dépôt — la dérive entre
	/// les deux est un défaut silencieux pour la typo.
	/// </para>
	/// </summary>
	public class PinnedArabicFontsTests
	{
		private static string RepoRoot => TestRepoRoot.Find();
		private static string TemplatePath => Path.Combine(
			RepoRoot, "Cards", "Fallacies", "Argumentum_Virtues_Face_fr.json");
		private static string FontDir => Path.Combine(RepoRoot, "Generation", "CardPen", "fonts");
		private static string ManifestPath => Path.Combine(FontDir, "manifest.json");

		private const string Begin = "/* P23-95 pinned Arabic faces: begin */";
		private const string End = "/* P23-95 pinned Arabic faces: end */";

		private static string TemplateCss()
		{
			var json = File.ReadAllText(TemplatePath);
			using var doc = JsonDocument.Parse(json);
			return doc.RootElement.GetProperty("css").GetString() ?? string.Empty;
		}

		private static string TemplateExtCss()
		{
			var json = File.ReadAllText(TemplatePath);
			using var doc = JsonDocument.Parse(json);
			return doc.RootElement.GetProperty("extCSS").GetString() ?? string.Empty;
		}

		/// <summary>Les data-URI du bloc épinglé, dans l'ordre des règles.</summary>
		private static List<(string Family, string Weight, string Range, byte[] Bytes)> PinnedFaces()
		{
			var css = TemplateCss();
			var start = css.IndexOf(Begin, StringComparison.Ordinal);
			var end = css.IndexOf(End, StringComparison.Ordinal);
			start.Should().BeGreaterThanOrEqualTo(0, "le gabarit doit porter le bloc de polices épinglées.");
			end.Should().BeGreaterThan(start);

			var faces = new List<(string, string, string, byte[])>();
			var block = css.Substring(start, end - start + End.Length);
			var ruleRx = new Regex(@"@font-face\s*\{(?<body>.*?)\}", RegexOptions.Singleline);
			foreach (Match m in ruleRx.Matches(block))
			{
				var body = m.Groups["body"].Value;
				string Prop(string name) => Regex.Match(body, name + @":\s*([^;]+);").Groups[1].Value.Trim();
				var family = Prop("font-family").Trim('\'', '"');
				var weight = Prop("font-weight");
				var range = Prop("unicode-range");
				var src = Regex.Match(body, @"src:\s*url\(data:font/woff2;base64,(?<b64>[A-Za-z0-9+/=]+)\)").Groups["b64"].Value;
				src.Should().NotBeNullOrEmpty("chaque règle épinglée doit porter une data-URI woff2.");
				faces.Add((family, weight, range, Convert.FromBase64String(src)));
			}
			return faces;
		}

		private static string Sha256(byte[] bytes) =>
			Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();

		[Fact]
		public void Template_Pins_The_Two_Arabic_Families()
		{
			var faces = PinnedFaces();
			faces.Should().NotBeEmpty("le bloc épinglé doit contenir des règles @font-face.");
			faces.Select(f => f.Family).Distinct().Should().BeEquivalentTo(
				new[] { "Vazirmatn", "Noto Naskh Arabic" },
				"les deux familles de la pile arabe doivent être épinglées dans le gabarit.");

			foreach (var face in faces)
			{
				face.Weight.Should().Be("400 700",
					"les deux graisses de Google partagent le même fichier variable : une plage couvre les deux.");
				face.Range.Should().NotBeNullOrEmpty("la plage unicode du sous-ensemble doit être conservée.");
			}
		}

		[Fact]
		public void Pinned_Data_Uri_Match_The_Binaries_Of_The_Repository()
		{
			var faces = PinnedFaces();
			foreach (var face in faces)
			{
				var file = Directory.GetFiles(FontDir, "*.woff2", SearchOption.AllDirectories)
					.FirstOrDefault(f => Sha256(File.ReadAllBytes(f)) == Sha256(face.Bytes));
				file.Should().NotBeNull(
					"la data-URI épinglée ({0}, {1} octets) doit correspondre à un binaire du dépôt.",
					face.Family, face.Bytes.Length);
			}
		}

		[Fact]
		public void Every_Pinned_Binary_Is_Referenced_By_The_Template()
		{
			var pinned = new HashSet<string>(
				PinnedFaces().Select(f => Sha256(f.Bytes)), StringComparer.OrdinalIgnoreCase);
			var files = Directory.GetFiles(FontDir, "*.woff2", SearchOption.AllDirectories);
			files.Should().NotBeEmpty();
			foreach (var file in files)
			{
				pinned.Should().Contain(Sha256(File.ReadAllBytes(file)),
					"le binaire {0} doit être référencé par le gabarit.", file);
			}
		}

		[Fact]
		public void Manifest_Agrees_With_The_Pinned_Faces()
		{
			using var doc = JsonDocument.Parse(File.ReadAllText(ManifestPath));
			var rules = doc.RootElement.GetProperty("rules").EnumerateArray().ToList();
			rules.Should().NotBeEmpty();

			var pinned = PinnedFaces();
			foreach (var rule in rules)
			{
				var family = rule.GetProperty("family").GetString()!;
				var subset = rule.GetProperty("subset").GetString()!;
				var sha = rule.GetProperty("sha256").GetString()!;
				var file = Path.Combine(FontDir, rule.GetProperty("file").GetString()!);
				File.Exists(file).Should().BeTrue("le manifeste annonce {0}.", file);
				Sha256(File.ReadAllBytes(file)).Should().Be(sha, "le binaire {0} doit porter l'empreinte du manifeste.", file);

				pinned.Should().Contain(f =>
					f.Family == family && f.Range == rule.GetProperty("unicode_range").GetString()
					&& Sha256(f.Bytes) == sha,
					"la face épinglée de {0} ({1}) doit correspondre au manifeste.", family, subset);
			}
		}

		[Fact]
		public void External_Stylesheet_No_Longer_Asks_Google_For_The_Pinned_Families()
		{
			var ext = TemplateExtCss();
			ext.Should().NotContain("Vazirmatn",
				"la feuille distante ne doit plus concurrencer les faces épinglées.");
			ext.Should().NotContain("Noto+Naskh+Arabic",
				"la feuille distante ne doit plus concurrencer les faces épinglées.");
		}

		/// <summary>
		/// La clé de cache de la capture est l'URL entière : deux ressources servies sous le
		/// même chemin avec des paramètres différents ne partagent pas une entrée. Durcissement
		/// livré avec l'épinglage, validé avec lui et non isolé ; il n'est pas établi qu'il soit
		/// la cause du défaut du 10/12.
		/// </summary>
		[Fact]
		public void Capture_Cache_Key_Keeps_The_Whole_Url()
		{
			var lib = File.ReadAllText(Path.Combine(
				RepoRoot, "Generation", "CardPen", "lib", "dom-to-image-more.js"));
			lib.Should().NotContain("url.split('?')[0]",
				"la clé de cache ne doit pas tronquer l'URL : deux ressources servies sous le même "
				+ "chemin et des paramètres différents partagent alors la même entrée.");
		}
	}
}
