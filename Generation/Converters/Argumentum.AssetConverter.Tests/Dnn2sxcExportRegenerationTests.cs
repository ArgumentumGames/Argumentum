using System;
using System.IO;
using System.Linq;
using System.Xml.Linq;
using Argumentum.AssetConverter.Dnn2sxc;
using FluentAssertions;
using Xunit;
using Xunit.Abstractions;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// Point de <b>régénération</b> des exports 2sxc (#136, P24-204). Les quatre artefacts
	/// committés sont produits par <c>Dnn2sxcTaxonomyExporter</c>, que seule la suite de tests
	/// savait appeler hors du pipeline lourd (le convertisseur n'a pas de commutateur Dnn2sxc).
	/// <para>
	/// Le dossier visé se lit dans la variable d'environnement <c>DNN2SXC_EXPORT_DIR</c> : absent,
	/// la régénération se fait dans un dossier jetable et ne touche à rien ; présent, chaque
	/// taxonomie câblée y est écrite <b>sous le nom que la config déclare</b> — le même nom que
	/// l'artefact committé. La commande, pour l'artefact committé :
	/// <c>DNN2SXC_EXPORT_DIR=…/Data/Dnn2sxc dotnet test --filter FullyQualifiedName~Dnn2sxcExportRegeneration</c>.
	/// </para>
	/// <para>
	/// La régénération passe par la <b>config réelle</b> (<see cref="TaxonomyProbe.ConfigWithOnly"/>) :
	/// la seule chose qui change est le chemin de sortie. Une taxonomie ajoutée à la config
	/// régénère donc sans qu'on pense à l'ajouter ici.
	/// </para>
	/// </summary>
	public class Dnn2sxcExportRegenerationTests
	{
		/// <summary>Variable d'environnement qui nomme le dossier de régénération.</summary>
		internal const string TargetVariable = "DNN2SXC_EXPORT_DIR";

		private readonly ITestOutputHelper _output;

		public Dnn2sxcExportRegenerationTests(ITestOutputHelper output)
		{
			_output = output;
		}

		[Fact]
		public void Every_Wired_Taxonomy_Is_Regenerated_Under_The_Name_The_Config_Declares()
		{
			var declared = Environment.GetEnvironmentVariable(TargetVariable);
			var target = string.IsNullOrWhiteSpace(declared)
				? Path.Combine(Path.GetTempPath(), $"dnn2sxc-regen-{Guid.NewGuid():N}")
				: Path.GetFullPath(declared);
			Directory.CreateDirectory(target);

			var written = new System.Collections.Generic.List<string>();
			foreach (var taxonomy in TaxonomyProbe.WiredNames())
			{
				var fileName = TaxonomyProbe.DeclaredFileName(taxonomy);
				var path = Path.Combine(target, fileName);
				TaxonomyProbe.ExportOnly(taxonomy, path);

				File.Exists(path).Should().BeTrue($"{taxonomy} : l'export est écrit dans {path}");
				var root = XDocument.Load(path).Root;
				root.Should().NotBeNull($"{taxonomy} : le fichier régénéré est un XML valide");
				root!.Name.LocalName.Should().Be("SexyContentData", $"{taxonomy} : la racine du fichier");
				written.Add(fileName);
			}

			_output.WriteLine($"dossier de régénération : {target}");
			foreach (var fileName in written)
			{
				_output.WriteLine("   " + fileName);
			}

			written.Should().NotBeEmpty("au moins une taxonomie est câblée");
			written.Should().OnlyHaveUniqueItems("deux taxonomies ne declaration pas le même nom de fichier");
		}
	}
}
