// Driver of the scenario page bank (#2865, P24-218), on the model of tools/2457-p23-70-harness.
//
// Reads ONE file (path in argv[0]):
//   { "sets": { "<name>": [ { "id": 15, "guid": "00000000-0000-0000-0000-000000000007",
//                             "subcategory": 12, "category": 0, "original": 0, "bare": false,
//                             "fields": { "Title": { "fr": "...", "en": "..." } } } ] },
//     "requests": [ { "set": "<name>", "culture": "ar-SA", "key": "00000000-…-07" } ] }
// and prints the page models, one per request, as ONE line of JSON. "subcategory" and "category"
// are the two relations of the type: the id of the entity they point to, 0 for none. An entity
// with "bare": true belongs to a type without the fields of a version.
//
// ScenarioPage.Build - AppCode/Encyclopedia of the 2sxc app, copied verbatim next to this file -
// does the work. The expectations are NOT here: they are written by hand in
// tools/test_2865-p24-218-scenario-detail.py, which is the only one to compare.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using AppCode.Encyclopedia;

// The double of what the view reads of a 2sxc entity (_ScenarioDetail_Root.cshtml, class Node).
// Read() gives the value of the requested language, else the one of the primary language (fr),
// else an empty string: what 2sxc 22.01 was measured to do (#2457, 30/12/2026).
public sealed class FakeEntry : IEntry
{
    public string Lang;
    public string Guid;
    public int SubcategoryId;
    public int CategoryId;
    public int OriginalId;
    public bool Bare;
    public Dictionary<int, FakeEntry> Index;
    public Dictionary<string, Dictionary<string, string>> Fields = new Dictionary<string, Dictionary<string, string>>();

    public int Number { get; set; }
    public string Key { get { return (Guid ?? "").Trim().ToLowerInvariant(); } }
    public int Rank { get { return 0; } }
    public IEntry ParentEntry { get { return Find(SubcategoryId) ?? Find(CategoryId); } }
    public IEntry OriginalEntry { get { return Find(OriginalId); } }

    public bool Has(string field)
    {
        return !Bare || (field != EntryFields.Language && field != EntryFields.State && field != EntryFields.Reason);
    }

    public string Read(string field)
    {
        // The name the type of 2021 gives the smooth talker; the pose renames it (P24-191).
        if (field == ScenarioPage.SmoothTalkerField && !Fields.ContainsKey(field)
            && Fields.ContainsKey(ScenarioPage.SmoothTalkerLegacyField)) {
            field = ScenarioPage.SmoothTalkerLegacyField;
        }
        Dictionary<string, string> values;
        string text;
        if (!Fields.TryGetValue(field, out values)) { return ""; }
        if (values.TryGetValue(Lang, out text) || values.TryGetValue("fr", out text)) { return text ?? ""; }
        return "";
    }

    private IEntry Find(int id)
    {
        FakeEntry found;
        return id != 0 && Index.TryGetValue(id, out found) ? found : null;
    }
}

public static class Program
{
    private static string Text(JsonElement element, string name)
    {
        JsonElement found;
        return element.TryGetProperty(name, out found) && found.ValueKind == JsonValueKind.String ? found.GetString() : null;
    }

    private static int Number(JsonElement element, string name)
    {
        JsonElement found;
        return element.TryGetProperty(name, out found) && found.ValueKind == JsonValueKind.Number ? found.GetInt32() : 0;
    }

    private static List<FakeEntry> Read(JsonElement set, string lang)
    {
        var index = new Dictionary<int, FakeEntry>();
        var entries = new List<FakeEntry>();
        foreach (var item in set.EnumerateArray())
        {
            var entry = new FakeEntry
            {
                Lang = lang, Index = index, Number = Number(item, "id"), Guid = Text(item, "guid"),
                SubcategoryId = Number(item, "subcategory"), CategoryId = Number(item, "category"),
                OriginalId = Number(item, "original"),
                Bare = item.TryGetProperty("bare", out var bare) && bare.GetBoolean()
            };
            foreach (var field in item.GetProperty("fields").EnumerateObject())
            {
                entry.Fields[field.Name] = field.Value.EnumerateObject().ToDictionary(v => v.Name, v => v.Value.GetString());
            }
            index[entry.Number] = entry;
            entries.Add(entry);
        }
        return entries;
    }

    private static object Link(EntryLink link)
    {
        return link == null ? null : new[] { link.Key, link.Name, link.Url };
    }

    public static int Main(string[] args)
    {
        if (args.Length != 1 || !File.Exists(args[0]))
        {
            Console.Error.WriteLine("usage: Harness <requests.json>");
            return 2;
        }
        Console.OutputEncoding = new System.Text.UTF8Encoding(false);
        var results = new List<object>();
        var cache = new Dictionary<string, List<FakeEntry>>();
        using (var document = JsonDocument.Parse(File.ReadAllText(args[0])))
        {
            var sets = document.RootElement.GetProperty("sets");
            foreach (var request in document.RootElement.GetProperty("requests").EnumerateArray())
            {
                var culture = Text(request, "culture");
                var lang = (culture ?? "fr").Split('-')[0];
                var name = Text(request, "set");
                List<FakeEntry> entries;
                if (!cache.TryGetValue(name + "/" + lang, out entries))
                {
                    entries = Read(sets.GetProperty(name), lang);
                    cache[name + "/" + lang] = entries;
                }
                var page = ScenarioPage.Build(culture, Text(request, "key"), entries, key => "url:" + key);
                results.Add(new Dictionary<string, object>
                {
                    { "found", page.Found }, { "lang", page.Lang }, { "dir", page.Dir }, { "key", page.Key },
                    { "rootKey", ScenarioPage.RootKeyOf(entries) },
                    { "id", page.Entry == null ? 0 : page.Entry.Number },
                    { "elected", page.Elected == null ? 0 : page.Elected.Number },
                    { "name", page.Name }, { "context", page.Context }, { "issue", page.Issue },
                    { "drawer", page.Drawer }, { "smoothTalker", page.SmoothTalker }, { "suggestion", page.Suggestion },
                    { "takesVersions", page.TakesVersions }, { "level", page.Level }, { "header", page.Header },
                    { "path", page.Path.Select(Link) }, { "parent", Link(page.Parent) },
                    { "siblings", page.Siblings.Select(Link) }, { "children", page.Children.Select(Link) },
                    { "pictures", page.PictureKeys },
                    { "labels", new Dictionary<string, object> {
                        { "notFound", page.Labels.NotFound }, { "parent", page.Labels.Parent },
                        { "children", page.Labels.Children }, { "siblings", page.Labels.Siblings } } }
                });
            }
        }
        Console.WriteLine(JsonSerializer.Serialize(results));
        return 0;
    }
}
