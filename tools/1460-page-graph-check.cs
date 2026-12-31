using System.Text.Json;
using Argumentum.AssetConverter.Tests.PdfAssembly;

try
{
    if (args.Length is not (2 or 3)) throw new ArgumentException("Usage: dotnet run --project tools/1460-page-graph-check.csproj -- <reference.json> <bundle-root> [scenario-root]; roots contain <language>/<file>.pdf");
    using var reference = JsonDocument.Parse(File.ReadAllText(args[0]));
    string bundleRoot = Path.GetFullPath(args[1]);
    string scenarioRoot = args.Length == 3 ? Path.GetFullPath(args[2]) : bundleRoot;
    var files = reference.RootElement.GetProperty("files").EnumerateArray().ToArray();
    if (files.Length != 80) throw new InvalidDataException("Reference must contain 80 documents.");
    var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
    int failures = 0, pageCount = 0;
    foreach (var file in files)
    {
        string name = file.GetProperty("path").GetString() ?? throw new InvalidDataException("Missing path");
        string source = file.GetProperty("source").GetString() ?? throw new InvalidDataException("Missing source");
        string root = source switch { "p2396" => bundleRoot, "scenarios" => scenarioRoot, _ => throw new InvalidDataException($"Unknown source: {source}") };
        string[] components = name.Split('/');
        if (components.Length != 2 || components.Any(x => x is "" or "." or "..")) throw new InvalidDataException($"Invalid path: {name}");
        string relative = args.Length == 3 && source == "p2396"
            ? Path.Combine(components[0], "Documents", "density-0", components[1])
            : Path.Combine(components[0], components[1]);
        string path = Path.GetFullPath(Path.Combine(root, relative));
        if (!path.StartsWith(root.TrimEnd(Path.DirectorySeparatorChar) + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase) || !seen.Add(path))
            throw new InvalidDataException($"Invalid or duplicate path: {name}");
        var expected = file.GetProperty("pages").EnumerateArray().Select(p => p.GetString() ?? throw new InvalidDataException("Null fingerprint")).ToArray();
        if (expected.Length == 0) throw new InvalidDataException($"Empty reference: {name}");
        try
        {
            var actual = PdfPageFingerprintIntegrity.Fingerprints(File.ReadAllBytes(path));
            var diffs = PdfPageFingerprintIntegrity.Compare(expected, actual);
            pageCount += actual.Count;
            if (diffs.Count != 0)
            {
                failures++;
                Console.WriteLine($"DIFFERENT|{name}|{diffs.Count} difference(s)");
                foreach (string diff in diffs) Console.WriteLine($"  {diff}");
            }
            else Console.WriteLine($"OK|{name}|{actual.Count} pages");
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or PdfPageFingerprintIntegrity.PdfFingerprintException)
        {
            failures++;
            Console.Error.WriteLine($"ERROR|{name}|{ex.Message}");
        }
    }
    Console.WriteLine($"SUMMARY|{files.Length} files|{pageCount} pages read|{failures} files failed; object-graph comparison, not visual equivalence");
    return failures == 0 ? 0 : 2;
}
catch (Exception ex) { Console.Error.WriteLine($"ERROR|{ex.Message}"); return 1; }
