using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.Ontology
{
    /// <summary>
    /// Contrat #133 (P24-201, #2802) : l'ontologie publiee ne doit contenir AUCUN
    /// auto-lien -- une assertion dont la source et la cible portent le meme IRI.
    ///
    /// POURQUOI CET ORGANE EXISTE
    /// L'IRI d'un concept est le fragment epingle sur le PK (OwlIriRegistry) : deux
    /// fallacies DISTINCTES peuvent le porter. C'est le cas de 89 fragments sur 1408 PK
    /// (mesure du 29/12) : la meme fallacie listee a deux endroits de la taxonomie --
    /// « Preuve anecdotique » est en 1.1.2.1 (Insuffisance) et en 6.3.1.1.2.3.4 (Tricherie).
    /// La garde du generateur comparait des OBJETS (`targetFallacy == fallacy`), pas des
    /// IRI : l'arete transversale entre les deux occurrences passait, et le concept se
    /// reliait a lui-meme.
    ///
    /// MESURE FONDATRICE (artefact commite, 29/12, avant correction) :
    ///   77 assertions d'un concept a lui-meme sur 867 relations (8,9 %) -- 40 isRelatedTo,
    ///   16 predatesOn, 14 leverages, 6 denounces, 1 allows -- et 77 annotations de meme
    ///   nature sur les 17 281 annotations du fichier.
    /// Les 44 IRIs concernees sont exactement les fragments portes par plusieurs PK.
    ///
    /// CE QUE LA GARDE VERIFIE
    ///   1. Aucune assertion de propriete dont le sujet et l'objet ont le meme IRI.
    ///   2. Aucune annotation dont le sujet et la valeur ont le meme IRI.
    ///   3. Le nombre d'assertions lues est non nul : un lecteur qui ne verrait rien
    ///      passerait le contrat pour une raison qui n'a rien a voir avec l'ontologie.
    ///
    /// QUE FAIRE SI C'EST ROUGE : regenerer l'artefact (dotnet run -- --generate-owl) et
    /// republier docs/ontology/. Ne pas relacher le seuil : le rouge dit que l'ontologie
    /// publiee se relie a elle-meme, pas que le seuil est trop strict.
    /// </summary>
    [Collection(PublishedOntologyCollection.Name)]
    public class OwlSelfLinkContractTests
    {
        private static string RepoRoot => TestRepoRoot.Find();

        private static string Published(string fileName)
            => File.ReadAllText(Path.Combine(RepoRoot, "docs", "ontology", fileName));

        [Theory]
        [InlineData("argumentum.owl")]
        [InlineData("argumentum_virtues.owl")]
        public void PublishedOntology_AssertsNoConceptLinkedToItself(string fileName)
        {
            var owl = Published(fileName);
            var assertions = ObjectPropertyAssertions(owl);

            assertions.Should().NotBeEmpty(
                $"{fileName} doit porter des assertions de propriete : un contrat qui ne lit "
                + "rien passerait pour un ontologie saine alors que l'instrument est aveugle.");

            var autoLiens = assertions
                .Where(a => a.Subject == a.Object)
                .ToList();

            autoLiens.Should().BeEmpty(
                $"{fileName} relie un concept a lui-meme ({autoLiens.Count} auto-liens sur " +
                $"{assertions.Count} relations). Les 89 fragments d'IRI portes par plusieurs PK " +
                "(la meme fallacie listee deux fois dans la taxonomie) font que l'arete " +
                "transversale entre les deux occurrences se referme sur le meme concept. " +
                "Regenerer avec --generate-owl ; le generateur doit ignorer l'arete dont la " +
                "cible porte le meme IRI que la source.");
        }

        [Theory]
        [InlineData("argumentum.owl")]
        [InlineData("argumentum_virtues.owl")]
        public void PublishedOntology_AnnotatesNoConceptLinkedToItself(string fileName)
        {
            var owl = Published(fileName);
            var annotations = AnnotationAssertions(owl);

            annotations.Should().NotBeEmpty(
                $"{fileName} doit porter des annotations : un contrat qui ne lit rien passerait "
                + "pour un ontologie saine alors que l'instrument est aveugle.");

            var autoLiens = annotations
                .Where(a => a.Subject == a.Object)
                .ToList();

            autoLiens.Should().BeEmpty(
                $"{fileName} porte {autoLiens.Count} annotations d'un concept a lui-meme. La meme "
                + "cause que pour les assertions : l'arete transversale refermee sur un seul "
                + "concept.");
        }

        /// <summary>Les blocs d'assertion de propriete : (propriete, sujet, objet).</summary>
        private static List<(string Property, string Subject, string Object)> ObjectPropertyAssertions(string owl)
            => Blocks(owl, "ObjectPropertyAssertion")
                .Select(b => Iris(b).ToArray())
                .Where(iris => iris.Length == 3)
                .Select(iris => (iris[0], iris[1], iris[2]))
                .ToList();

        /// <summary>Les blocs d'annotation : (propriete, sujet, valeur) -- la valeur peut etre un litteral,
        /// auquel cas elle n'est pas une IRI et le troisieme element reste vide.</summary>
        private static List<(string Property, string Subject, string? Object)> AnnotationAssertions(string owl)
            => Blocks(owl, "AnnotationAssertion")
                .Select(b => Iris(b).ToArray())
                .Where(iris => iris.Length >= 2)
                .Select(iris => (iris[0], iris[1], iris.Length > 2 ? iris[2] : null))
                .ToList();

        private static IEnumerable<string> Blocks(string owl, string tag)
        {
            var open = "<" + tag + ">";
            var close = "</" + tag + ">";
            var i = 0;
            while (true)
            {
                var start = owl.IndexOf(open, i, StringComparison.Ordinal);
                if (start < 0) yield break;
                var end = owl.IndexOf(close, start, StringComparison.Ordinal);
                if (end < 0) yield break;
                yield return owl.Substring(start, end - start);
                i = end + close.Length;
            }
        }

        /// <summary>
        /// Les IRI d'un bloc, dans l'ordre du fichier : l'element de propriete, puis le
        /// sujet et l'objet. Une annotation dont la valeur est un litteral porte deux IRI
        /// seulement -- le litteral n'est pas une IRI et n'est pas compare.
        /// </summary>
        private static IEnumerable<string> Iris(string block)
            => Regex.Matches(block, "(?:IRI=\"|>)([^\"<]+)(?:\"|<)")
                .Select(m => m.Groups[1].Value)
                .Where(v => v.Contains("://"));
    }
}
