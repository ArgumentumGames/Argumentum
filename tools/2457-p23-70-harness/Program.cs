// Driver of the entry page bank (#2812, A01-26; the bank itself dates from #2457, P23-70).
//
// Reads ONE file (path in argv[0]):
//   { "sets": { "<name>": [ { "id": 15, "pk": "100", "rank": 7, "parent": 12, "original": 0,
//                             "fields": { "Name": { "fr": "...", "en": "..." } } } ] },
//     "requests": [ { "set": "<name>", "kind": "fallacy", "culture": "ar-SA", "key": "100" } ] }
// and prints the page models, one per request, as ONE line of JSON. A request with a "send" object
// prints what ProposalDraft.From decides instead (#2865, A01-33); a request with "roles" prints
// whether ProposalDraft.MayWrite lets that account write. An entity with "bare": true belongs to a
// type without the fields of a version.
//
// EntryPage.Build - AppCode/Encyclopedia of the 2sxc app, copied verbatim next to this file -
// does the work. The expectations are NOT here: they are written by hand in
// tools/test_2457-p23-70-fallacy-detail.py, which is the only one to compare.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using AppCode.Encyclopedia;

// The double of a 2sxc entity. Read() gives the value of the requested language, else the one of
// the primary language (fr), else an empty string: what 2sxc 22.01 was measured to do (#2457,
// 30/12/2026).
public sealed class FakeEntry : IEntry
{
    public string Lang;
    public int ParentId;
    public int OriginalId;
    public bool Bare;
    public Dictionary<int, FakeEntry> Index;
    public Dictionary<string, Dictionary<string, string>> Fields = new Dictionary<string, Dictionary<string, string>>();

    public int Number { get; set; }
    public string Key { get; set; }
    public int Rank { get; set; }
    public IEntry ParentEntry { get { return Find(ParentId); } }
    public IEntry OriginalEntry { get { return Find(OriginalId); } }

    public bool Has(string field)
    {
        return !Bare || (field != EntryFields.Language && field != EntryFields.State && field != EntryFields.Reason);
    }

    private IEntry Find(int id)
    {
        FakeEntry found;
        return id != 0 && Index.TryGetValue(id, out found) ? found : null;
    }

    public string Read(string field)
    {
        Dictionary<string, string> values;
        string text;
        if (!Fields.TryGetValue(field, out values)) { return ""; }
        if (values.TryGetValue(Lang, out text) || values.TryGetValue("fr", out text)) { return text ?? ""; }
        return "";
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
                Lang = lang, Index = index, Number = Number(item, "id"), Key = Text(item, "pk"),
                Rank = Number(item, "rank"), ParentId = Number(item, "parent"), OriginalId = Number(item, "original"),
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

    // null: the input itself is missing, as when the body of the request is not readable.
    private static ProposalInput Input(JsonElement send)
    {
        if (send.ValueKind != JsonValueKind.Object) { return null; }
        return new ProposalInput
        {
            Kind = Text(send, "Kind"), Key = Text(send, "Key"), Lang = Text(send, "Lang"), Name = Text(send, "Name"),
            Description = Text(send, "Description"), Example = Text(send, "Example"), Reason = Text(send, "Reason")
        };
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
                JsonElement extra;
                if (request.TryGetProperty("roles", out extra))
                {
                    var roles = extra.ValueKind == JsonValueKind.Array ? extra.EnumerateArray().Select(r => r.GetString()).ToList() : null;
                    results.Add(new Dictionary<string, object>
                        { { "mayWrite", ProposalDraft.MayWrite(request.GetProperty("editor").GetBoolean(), roles) } });
                    continue;
                }
                var culture = Text(request, "culture");
                var lang = (culture ?? "fr").Split('-')[0];
                var name = Text(request, "set");
                List<FakeEntry> entries;
                if (!cache.TryGetValue(name + "/" + lang, out entries))
                {
                    entries = Read(sets.GetProperty(name), lang);
                    cache[name + "/" + lang] = entries;
                }
                if (request.TryGetProperty("send", out extra))
                {
                    var draft = ProposalDraft.From(Input(extra), entries);
                    results.Add(new Dictionary<string, object>
                        { { "refusal", draft.Refusal }, { "type", draft.ContentType }, { "values", draft.Values } });
                    continue;
                }
                var page = EntryPage.Build(Text(request, "kind"), culture, Text(request, "key"), entries, key => "url:" + key);
                results.Add(new Dictionary<string, object>
                {
                    { "found", page.Found }, { "lang", page.Lang }, { "dir", page.Dir }, { "key", page.Key },
                    { "id", page.Entry == null ? 0 : page.Entry.Number },
                    { "elected", page.Elected == null ? 0 : page.Elected.Number },
                    { "name", page.Name }, { "description", page.Description }, { "example", page.Example },
                    { "takesVersions", page.TakesVersions }, { "link", page.Link }, { "family", page.Family }, { "level", page.Level },
                    { "printedLevel", page.PrintedLevel }, { "header", page.Header },
                    { "path", page.Path.Select(Link) }, { "parent", Link(page.Parent) },
                    { "siblings", page.Siblings.Select(Link) }, { "children", page.Children.Select(Link) },
                    { "mindMapUrl", page.MindMapUrl }, { "pictures", page.PictureKeys },
                    { "proposals", page.Proposals.Select(p => new object[] { p.Number, p.Name, p.Description, p.Example, p.Reason }) }
                });
            }
        }
        Console.WriteLine(JsonSerializer.Serialize(results));
        return 0;
    }
}
