using System.Text.Json;
using FluentAssertions;

namespace Argumentum.AssetConverter.Tests.PdfAssembly;

public class PdfPhaseDReferenceTests
{
    private static JsonDocument ReadReference() => JsonDocument.Parse(File.ReadAllText(
        Path.Combine(AppContext.BaseDirectory, "Assets", "PdfAssemblyTest", "phase-d-reference-20261231.json")));

    [Fact]
    public void ReferenceContainsEveryDocumentAndValidPageFingerprints()
    {
        using var reference = ReadReference();
        var files = reference.RootElement.GetProperty("files").EnumerateArray().ToArray();
        files.Should().HaveCount(80);
        files.Select(f => f.GetProperty("path").GetString()).Should().OnlyHaveUniqueItems();
        files.Sum(f => f.GetProperty("pages").GetArrayLength()).Should().Be(9344);
        files.Count(f => f.GetProperty("source").GetString() == "p2396").Should().Be(56);
        files.Count(f => f.GetProperty("source").GetString() == "scenarios").Should().Be(24);
        foreach (var file in files)
        {
            file.GetProperty("sha256").GetString().Should().MatchRegex("^[0-9a-f]{64}$");
            var pages = file.GetProperty("pages").EnumerateArray().Select(p => p.GetString()).ToArray();
            pages.Should().NotBeEmpty();
            foreach (var page in pages) page.Should().MatchRegex("^[0-9a-f]{64}$");
        }
    }

    [Fact]
    public void ReferenceComparisonDetectsChangedAndReorderedPages()
    {
        using var reference = ReadReference();
        var pages = reference.RootElement.GetProperty("files").EnumerateArray()
            .Select(f => f.GetProperty("pages").EnumerateArray().Select(p => p.GetString()!).ToArray())
            .First(p => p.Length > 1 && p[0] != p[1]);
        PdfPageFingerprintIntegrity.Compare(pages, pages.ToArray()).Should().BeEmpty();
        var changed = pages.ToArray();
        changed[0] = new string(pages[0][0] == '0' ? '1' : '0', 64);
        PdfPageFingerprintIntegrity.Compare(pages, changed).Should().ContainSingle().Which.Should().Contain("page 1");
        var swapped = pages.ToArray();
        (swapped[0], swapped[1]) = (swapped[1], swapped[0]);
        PdfPageFingerprintIntegrity.Compare(pages, swapped).Should().HaveCount(2);
    }
}
