// Pilote du banc des articles qui citent une fiche (#2865, P24-217).
//
// Lit UN fichier (chemin dans argv[0]) :
//   { "path": "<le fichier de donnees de l'application>",
//     "requests": [ { "kind": "fallacy", "card": "1365", "lang": "en" }, ... ] }
// et imprime, pour chaque demande, une ligne JSON :
//   { "kind": "fallacy", "card": "1365", "lang": "en", "missing": false, "error": "",
//     "lines": 19, "items": [ { "title": "...", "urlKey": "...", "article": "3",
//                               "cardKind": "fallacy" } ] }
//
// ArticleCitations.For - AppCode/Encyclopedia de l'application 2sxc, copie tel quel a cote
// de ce fichier - fait le travail. Les attentes ne sont PAS ici : elles sont ecrites a la
// main dans tools/test_2865-p24-217-liens-articles-cartes.py, qui est le seul a comparer.
using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using AppCode.Encyclopedia;

public static class Program
{
  public static int Main(string[] args)
  {
    if (args.Length < 1) { Console.Error.WriteLine("usage: Harness <fichier.json>"); return 2; }
    string json = File.ReadAllText(args[0]);
    using (var document = JsonDocument.Parse(json))
    {
      var racine = document.RootElement;
      string path = racine.GetProperty("path").GetString();
      var reponses = new List<string>();
      foreach (var demande in racine.GetProperty("requests").EnumerateArray())
      {
        string card = demande.GetProperty("card").GetString();
        string kind = demande.GetProperty("kind").GetString();
        string lang = demande.GetProperty("lang").GetString();
        var citations = ArticleCitations.For(path, kind, card, lang);
        var items = new List<object>();
        foreach (var item in citations.Items)
        {
          items.Add(new {
            title = item.Title,
            urlKey = item.UrlKey,
            article = item.Article,
            cardKind = item.CardKind
          });
        }
        reponses.Add(JsonSerializer.Serialize(new {
          card = card,
          kind = kind,
          lang = lang,
          missing = citations.FileMissing,
          error = citations.Error ?? "",
          lines = citations.LinesRead,
          items = items
        }));
      }
      foreach (var reponse in reponses) { Console.WriteLine(reponse); }
    }
    return 0;
  }
}
