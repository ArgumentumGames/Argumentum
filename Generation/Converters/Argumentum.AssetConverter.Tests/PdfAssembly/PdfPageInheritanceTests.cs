using System;
using System.Text;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests.PdfAssembly;

public class PdfPageInheritanceTests
{
    // The test parser reads the object graph; these minimal fixtures isolate the /Pages chain.
    private static byte[] Pdf(string rootAttrs, string middleAttrs, string leafAttrs, string leafParent = "2 0 R", string middleParent = "1 0 R") =>
        Encoding.ASCII.GetBytes($"%PDF-1.4\n" +
            $"10 0 obj << /Type /Catalog /Pages 1 0 R >> endobj\n" +
            $"1 0 obj << /Type /Pages /Kids [2 0 R] /Count 1 {rootAttrs} >> endobj\n" +
            $"2 0 obj << /Type /Pages /Parent {middleParent} /Kids [3 0 R] /Count 1 {middleAttrs} >> endobj\n" +
            $"3 0 obj << /Type /Page {leafParent} {leafAttrs} >> endobj\n%%EOF\n".Replace("/Page 2 0 R", "/Page /Parent 2 0 R"));

    [Theory]
    [InlineData("/MediaBox [0 0 100 200]", "/MediaBox [0 0 200 200]")]
    [InlineData("/CropBox [0 0 100 200]", "/CropBox [0 0 200 200]")]
    [InlineData("/Rotate 0", "/Rotate 90")]
    [InlineData("/Resources << /ProcSet [/PDF] >>", "/Resources << /ProcSet [/ImageB] >>")]
    public void ClosestAncestorAndLeafOverrideRoot(string first, string second)
    {
        var baseline = PdfPageFingerprintIntegrity.Fingerprints(Pdf(first, second, ""));
        var changedRoot = PdfPageFingerprintIntegrity.Fingerprints(Pdf(second, second, ""));
        baseline.Should().HaveCount(1);
        changedRoot.Should().Equal(baseline, "the closer ancestor overrides the root");
        var changedMiddle = PdfPageFingerprintIntegrity.Fingerprints(Pdf(first, first, ""));
        changedMiddle[0].Should().NotBe(baseline[0]);
        var leafOverride = PdfPageFingerprintIntegrity.Fingerprints(Pdf(first, second, first));
        leafOverride.Should().Equal(changedMiddle, "the leaf overrides the intermediate node");
        var directOnly = PdfPageFingerprintIntegrity.Fingerprints(Pdf("", "", first));
        directOnly.Should().Equal(leafOverride, "the same effective property hashes identically");
    }

    [Fact]
    public void NullDictionaryEntriesAreEquivalentToAbsentEntries()
    {
        var absent = PdfPageFingerprintIntegrity.Fingerprints(Pdf("", "", ""));
        PdfPageFingerprintIntegrity.Fingerprints(Pdf("", "", "/MediaBox null"))
            .Should().Equal(absent, "a null dictionary entry is absent, even without an inherited value");
        PdfPageFingerprintIntegrity.Fingerprints(Pdf("", "", "/Resources << /Test null >>"))
            .Should().Equal(PdfPageFingerprintIntegrity.Fingerprints(Pdf("", "", "/Resources << >>")));
        var inherited = PdfPageFingerprintIntegrity.Fingerprints(Pdf("/MediaBox [0 0 100 200]", "", ""));
        PdfPageFingerprintIntegrity.Fingerprints(Pdf("/MediaBox [0 0 100 200]", "/MediaBox null", "/MediaBox null"))
            .Should().Equal(inherited);
    }

    [Fact]
    public void TrimBoxOnAncestorIsNotInherited()
    {
        var baseline = PdfPageFingerprintIntegrity.Fingerprints(Pdf("", "", ""));
        PdfPageFingerprintIntegrity.Fingerprints(Pdf("/TrimBox [0 0 100 200]", "", ""))
            .Should().Equal(baseline);
        PdfPageFingerprintIntegrity.Fingerprints(Pdf("", "", "/TrimBox [0 0 100 200]"))
            .Should().NotEqual(baseline, "a TrimBox explicitly on the page is part of the page");
    }

    [Theory]
    [InlineData("")]
    [InlineData("/Parent null")]
    [InlineData("/Parent << >>")]
    [InlineData("/Parent 99 0 R")]
    public void InvalidLeafParentFailsClosed(string parent)
    {
        Action act = () => PdfPageFingerprintIntegrity.Fingerprints(Pdf("", "", "", parent));
        act.Should().Throw<PdfPageFingerprintIntegrity.PdfFingerprintException>().WithMessage("*Parent*");
    }

    [Fact]
    public void CyclicAncestorFailsClosed()
    {
        Action act = () => PdfPageFingerprintIntegrity.Fingerprints(Pdf("", "", "", middleParent: "2 0 R"));
        act.Should().Throw<PdfPageFingerprintIntegrity.PdfFingerprintException>().WithMessage("*Parent*");
    }
}
