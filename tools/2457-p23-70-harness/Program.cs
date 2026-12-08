// Driver of the fallacy detail view bank (#2457, P23-70).
//
// Reads ONE scenario (JSON file path in argv[0]) :
//   { "culture": "ar-SA", "key": "400", "entities": [
//       { "id": 4, "parent": 0, "fields": {
//           "Name": [ { "langs": ["fr-FR"], "text": "..." }, { "langs": [], "text": "..." } ] } } ] }
// A value carries either language keys (`langs`, e.g. "en-US") or none (`[]`).
//
// Builds the doubles from it, calls FallacyDetail.Build - the block @functions of the view,
// copied verbatim into ViewFunctions.cs - and prints the page model as ONE line of JSON.
// The expectations are NOT here: they are written by hand in
// tools/test_2457-p23-70-fallacy-detail.py, which is the only one to compare.
//
// C# 5 only, like the view's block (see Harness.csproj): no `out var`, no interpolation.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using ToSic.Eav.Data;

public static class Program
{
    private static string GetString(JsonElement element, string name)
    {
        JsonElement found;
        if (element.ValueKind != JsonValueKind.Object || !element.TryGetProperty(name, out found))
        {
            return null;
        }
        return found.ValueKind == JsonValueKind.Null ? null : found.GetString();
    }

    private static List<FakeEntity> ReadEntities(JsonElement root)
    {
        var entities = new List<FakeEntity>();
        foreach (var item in root.GetProperty("entities").EnumerateArray())
        {
            var entity = new FakeEntity();
            entity.EntityId = item.GetProperty("id").GetInt32();
            JsonElement parent;
            if (item.TryGetProperty("parent", out parent) && parent.ValueKind == JsonValueKind.Number)
            {
                entity.ParentId = parent.GetInt32();
            }
            foreach (var field in item.GetProperty("fields").EnumerateObject())
            {
                var attribute = new FakeAttribute();
                attribute.Name = field.Name;
                foreach (var value in field.Value.EnumerateArray())
                {
                    var fake = new FakeValue();
                    fake.Text = GetString(value, "text");
                    JsonElement languages;
                    if (value.TryGetProperty("langs", out languages))
                    {
                        foreach (var language in languages.EnumerateArray())
                        {
                            var fakeLanguage = new FakeLanguage();
                            fakeLanguage.Key = language.GetString();
                            fake.LanguagesList.Add(fakeLanguage);
                        }
                    }
                    attribute.ValuesList.Add(fake);
                }
                entity.Attributes[field.Name] = attribute;
            }
            entities.Add(entity);
        }
        foreach (var entity in entities) { entity.All = entities; }
        return entities;
    }

    private static Dictionary<string, object> Link(FallacyLink link)
    {
        if (link == null) { return null; }
        var result = new Dictionary<string, object>();
        result["key"] = link.Key;
        result["name"] = link.Name;
        result["url"] = link.Url;
        return result;
    }

    public static int Main(string[] args)
    {
        if (args.Length != 1 || !File.Exists(args[0]))
        {
            Console.Error.WriteLine("usage: Harness <scenario.json>");
            return 2;
        }
        JsonElement root;
        using (var document = JsonDocument.Parse(File.ReadAllText(args[0])))
        {
            root = document.RootElement.Clone();
        }
        var entities = ReadEntities(root);
        var page = FallacyDetail.Build(GetString(root, "culture"), GetString(root, "key"), entities.Cast<IEntity>());

        var children = new List<object>();
        foreach (var child in page.Children) { children.Add(Link(child)); }
        var labels = new Dictionary<string, object>();
        labels["example"] = page.Labels.Example;
        labels["parent"] = page.Labels.Parent;
        labels["children"] = page.Labels.Children;
        labels["mindMap"] = page.Labels.MindMap;
        labels["notFound"] = page.Labels.NotFound;
        var result = new Dictionary<string, object>();
        result["found"] = page.Found;
        result["id"] = page.Id;
        result["key"] = page.Key;
        result["keyKind"] = page.KeyKind;
        result["requestedCulture"] = page.RequestedCulture;
        result["lang"] = page.Lang;
        result["dir"] = page.Dir;
        result["name"] = page.Name;
        result["description"] = page.Description;
        result["example"] = page.Example;
        result["link"] = page.Link;
        result["linkState"] = page.LinkState;
        result["parent"] = Link(page.Parent);
        result["children"] = children;
        result["mindMapUrl"] = page.MindMapUrl;
        result["labels"] = labels;
        Console.WriteLine(JsonSerializer.Serialize(result));
        return 0;
    }
}
