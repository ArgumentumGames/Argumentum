using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Argumentum.AssetConverter;
using FluentAssertions;
using Xunit;
// PdfAuditor is a static class whose namespace shares its name (Argumentum.AssetConverter.PdfAuditor),
// so a plain PdfAuditor.X call resolves X against the NAMESPACE, not the class — same remark as in
// PdfAuditorExpectedOrderContractTests. `using static` imports the class's static members directly.
using static Argumentum.AssetConverter.PdfAuditor.PdfAuditor;

namespace Argumentum.AssetConverter.Tests.WebBasedGenerator
{
    /// <summary>
    /// Contract pin for the booklet skip of <c>PdfAuditor.AuditPdf</c> — #2548, follow-up P23-92.
    ///
    /// <para>The audit hashes every image of a rendered PDF and compares them, in order, with the
    /// recto-verso sequence of the deck. A booklet — the rules, printed as sheets — does not have
    /// that geometry: for a document that CARRIES a booklet CardSet the audit is skipped, on
    /// purpose, and says so. The predicate names two CardSets: <c>RulesPrintAndPlay</c>, and
    /// <c>RulesPrintAndPlayFull</c> since #2548.</para>
    ///
    /// <para>No test used to go red when a name left that predicate: the review of #2551 played the
    /// mutant "Full withdrawn from isBooklet" and the whole suite stayed green. The complete game
    /// would then be audited — its sheets of rules read as 2-pages-per-sheet — and only a pipeline
    /// run in the PdfAuditor mode could have said so.</para>
    ///
    /// <para>How the witness discriminates: the file handed to the audit exists but is not a PDF. A
    /// skipped audit never opens it and reports success with its skip line; an audit that is
    /// attempted cannot succeed on it. The two readings are the skip line and the success flag —
    /// not the way PdfPig reacts to a file it cannot parse.</para>
    /// </summary>
    public class PdfAuditorBookletSkipContractTests
    {
        private const string SkipLine = "Skipping PDF audit for booklet type as it is not yet implemented.";

        private const string CompleteGame = "Argumentum_TarotCards_Print&Play_A4_fr.pdf";
        private const string LightGame = "Argumentum_TarotCards_Print&Play_Light_A4_fr.pdf";
        private const string PokerGame = "Argumentum_PokerCards_Print&Play_A4_fr.pdf";

        /// <summary>A document of the factory config — the C# initializers are the configuration.
        /// The witness names shipped documents on purpose: a rename must make it fail here, where
        /// the reason is written, not turn it silently into a test of a document nobody ships.</summary>
        private static CardSetDocumentConfig ShippedDocument(string documentName) =>
            new AssetConverterConfig().WebBasedGeneratorConfig.CardSetDocuments
                .SingleOrDefault(d => d.DocumentName == documentName)
            ?? throw new InvalidOperationException(
                $"PdfAuditorBookletSkipContractTests: no document named '{documentName}' in the factory config. " +
                "This witness names a shipped game: rename it here with the config, do not drop it.");

        // ─────────────────────────────────────────────────────────────────────────────
        // (1) THE HEADLINE — the two shipped games that carry the rules booklet are not audited.
        //     The complete game carries `RulesPrintAndPlayFull` (15 rules, #2548) among its decks,
        //     the light game `RulesPrintAndPlay` (6 rules). Under the mutant "Full withdrawn from
        //     the predicate" the complete game goes red here; under "the light name withdrawn" the
        //     light game does.
        // ─────────────────────────────────────────────────────────────────────────────

        [Theory]
        [InlineData(CompleteGame)]
        [InlineData(LightGame)]
        public void A_Shipped_Game_Carrying_The_Rules_Booklet_Is_Not_Audited(string documentName)
        {
            using var file = new NotAPdf();

            var result = AuditPdf(file.Path, ShippedDocument(documentName), new List<CardImages>());

            result.IsSuccess.Should().BeTrue(
                $"{documentName} carries the rules booklet: its audit is skipped, and a skipped audit reports success");
            result.Messages.Should().ContainSingle(m => m == SkipLine,
                $"{documentName}: the skip is said once — a success without the line reads as an audit that passed");
        }

        // ─────────────────────────────────────────────────────────────────────────────
        // (2) THE INVERSE CONTROL — the headline must not be satisfiable by a predicate that
        //     skips everything. Same file, a shipped document without any booklet CardSet: the
        //     audit is attempted, and cannot pass on that file.
        // ─────────────────────────────────────────────────────────────────────────────

        [Fact]
        public void A_Shipped_Game_Without_A_Booklet_Is_Audited()
        {
            using var file = new NotAPdf();
            var images = new List<CardImages> { new() { Front = file.Path, Back = file.Path } };

            var result = AuditPdf(file.Path, ShippedDocument(PokerGame), images);

            result.Messages.Should().NotContain(SkipLine,
                $"{PokerGame} carries no booklet CardSet: the audit must be attempted");
            result.IsSuccess.Should().BeFalse(
                "the file is not a PDF — an audit that is attempted cannot pass on it");
        }

        /// <summary>A file that exists and is not a PDF, removed with the test.</summary>
        private sealed class NotAPdf : IDisposable
        {
            public string Path { get; } = System.IO.Path.Combine(
                System.IO.Path.GetTempPath(), $"argumentum-pdf-audit-{Guid.NewGuid():N}.pdf");

            public NotAPdf() => File.WriteAllText(Path, "this file is not a PDF");

            public void Dispose()
            {
                if (File.Exists(Path)) File.Delete(Path);
            }
        }
    }
}
