using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace AppCode.Encyclopedia
{
  // La page d'un scenario (#2865, P24-218) : le modele d'EntryPage, la page d'un sophisme, avec
  // la cle et les champs d'un scenario. Les regles sont les memes ; un autre contrat les epingle,
  // tools/test_2865-p24-218-scenario-detail.py, qui copie ce fichier et l'execute hors du site.
  //
  // Pourquoi un second modele plutot qu'un troisieme genre dans EntryPage : la cle d'un scenario
  // n'est pas un nombre mais le Guid de son entite, le type n'a ni rang, ni lien, ni carte mentale,
  // et le contrat d'EntryPage epingle son texte ligne a ligne, pour deux pages en ligne.
  public sealed class ScenarioPage
  {
    // Le nom du type 2sxc : la vue lit ses entites par ce nom.
    public const string TypeName = "Scenario";
    public const string Kind = "scenario";

    // Les champs d'une carte de scenario, dans l'ordre de la carte imprimee.
    public const string TitleField = "Title";
    public const string ContextField = "Context";
    public const string IssueField = "Issue";
    public const string DrawerField = "Drawer";
    public const string SmoothTalkerField = "SmoothTalker";
    // Le nom que le type de 2021 donne au baratineur, « Smooth talker » avec une espace (mesure de
    // web2 du 28/12/2026) ; l'export et la pose portent l'autre (P24-191). La vue lit le nom que
    // le site porte.
    public const string SmoothTalkerLegacyField = "Smooth talker";
    public const string SuggestionField = "Suggestion";
    // L'arbre : un scenario a une sous-categorie, une sous-categorie a une categorie, une
    // categorie n'a rien. Ce sont les deux relations du type, qui portent le Guid de l'entite visee.
    // Les groupes sont des entites du meme type, sans les textes d'une carte.
    public const string CategoryField = "Category";
    public const string SubcategoryField = "Subcategory";
    // Le champ des blocs d'un editeur : le type servi le declare (attribut 2197, mesure de web2 du
    // 02/01), sans aucune valeur.
    public const string BlocksField = "InnerContent";

    public bool Found;
    public string Lang;
    public string Dir;
    // La cle demandee, en minuscules ; celle de la racine quand l'adresse n'en porte pas.
    public string Key;
    public string Name;
    public string Context;
    public string Issue;
    public string Suggestion;
    public string Drawer;
    public string SmoothTalker;
    public int Level;
    public List<string> Header = new List<string>();
    public List<EntryLink> Path = new List<EntryLink>();
    public EntryLink Parent;
    public List<EntryLink> Siblings = new List<EntryLink>();
    public List<EntryLink> Children = new List<EntryLink>();
    public List<string> PictureKeys = new List<string>();
    public IEntry Entry;
    public IEntry Elected;
    public bool TakesVersions;
    public ScenarioLabels Labels;

    // La cle d'un scenario est le Guid de son entite : celui d'une carte est son ScenarioGuid, et
    // un groupe (racine, categorie, sous-categorie) n'a que lui. Elle s'ecrit d'une seule facon,
    // 36 caracteres, en minuscules : une cle demandee en majuscules est mise en minuscules avant ce
    // controle, et aucune autre forme n'est acceptee, pour qu'une page n'ait pas deux adresses.
    public static bool IsKey(string text)
    {
      if (text == null || text.Length != 36) { return false; }
      for (var i = 0; i < 36; i++) {
        var dash = i == 8 || i == 13 || i == 18 || i == 23;
        if (dash ? text[i] != '-' : !IsHex(text[i])) { return false; }
      }
      return true;
    }

    private static bool IsHex(char c)
    {
      return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f');
    }

    // La cle de la racine : la plus ancienne des fiches sans parent. L'adresse de la page nue est
    // la sienne.
    public static string RootKeyOf(IEnumerable<IEntry> all)
    {
      var root = RootOf(Entries(all));
      return root == null ? "" : KeyOf(root);
    }

    public static ScenarioPage Build(string culture, string requestedKey, IEnumerable<IEntry> all,
                                     Func<string, string> urlOf)
    {
      var page = new ScenarioPage();
      page.Lang = EntryPage.NormalizeLanguage(culture) ?? "fr";
      page.Dir = page.Lang == "ar" || page.Lang == "fa" ? "rtl" : "ltr";
      page.Labels = ScenarioLabels.For(page.Lang);

      var wanted = (requestedKey ?? "").Trim().ToLowerInvariant();

      var entries = Entries(all);
      // Sans cle, la page montre la racine : ses categories y sont listees.
      var entry = wanted.Length == 0 ? RootOf(entries)
        : IsKey(wanted) ? entries.FirstOrDefault(e => KeyOf(e) == wanted) : null;
      if (entry != null) { wanted = KeyOf(entry); }
      page.Key = wanted;
      if (entry == null) { return page; }

      // Une version est une entite du meme type : elle n'est jamais une page, ni dans une liste,
      // meme si on lui a rempli une categorie par erreur.
      var versions = all.Where(e => e != null && e.OriginalEntry != null).ToList();
      page.Found = true;
      page.Entry = entry;
      var texts = new Texts(page.Lang, versions);
      page.Elected = texts.ElectedFor(entry);
      page.TakesVersions = new[] { EntryFields.Original, EntryFields.Language, EntryFields.State, EntryFields.Reason }
        .All(entry.Has);
      page.Name = texts.Of(entry, TitleField);
      page.Context = texts.Of(entry, ContextField);
      page.Issue = texts.Of(entry, IssueField);
      page.Drawer = texts.Of(entry, DrawerField);
      page.SmoothTalker = texts.Of(entry, SmoothTalkerField);
      page.Suggestion = texts.Of(entry, SuggestionField);

      var links = new Links(texts, urlOf);
      var children = entries.Where(e => e.ParentEntry != null).ToLookup(e => e.ParentEntry.Number);
      var chain = ChainTo(entry);
      page.Level = chain.Count - 1;
      // L'en-tete nomme la rubrique et la sous-rubrique : les ancetres de la fiche, sans la racine
      // et sans elle-meme. Une categorie n'en a pas.
      page.Header = chain.Skip(1).Take(chain.Count - 2).Select(e => texts.Of(e, TitleField))
        .Where(name => name.Length > 0).ToList();

      page.Path = chain.Take(chain.Count - 1).Select(links.To).Where(item => item != null).ToList();
      var parent = chain.Count > 1 ? chain[chain.Count - 2] : null;
      page.Parent = links.To(parent);
      page.Children = links.ToAll(Ordered(ChildrenOf(entry, children), texts, page.Lang));
      if (parent != null) {
        page.Siblings = links.ToAll(Ordered(ChildrenOf(parent, children).Where(e => e.Number != entry.Number),
          texts, page.Lang));
      }

      page.PictureKeys = Enumerable.Reverse(chain).Select(KeyOf).Where(IsKey).ToList();

      return page;
    }

    // Les fiches, une par cle : une version n'en est pas une, et si la meme cle a ete importee deux
    // fois, la derniere copie l'emporte.
    private static List<IEntry> Entries(IEnumerable<IEntry> all)
    {
      return all.Where(e => e != null && e.OriginalEntry == null && IsKey(KeyOf(e)))
        .GroupBy(KeyOf).Select(same => same.OrderByDescending(e => e.Number).First()).ToList();
    }

    private static IEntry RootOf(List<IEntry> entries)
    {
      return entries.Where(e => e.ParentEntry == null).OrderBy(e => e.Number).FirstOrDefault();
    }

    private const int MaxSteps = 50;

    private static string KeyOf(IEntry entry)
    {
      return (entry.Key ?? "").Trim().ToLowerInvariant();
    }

    // De la racine a la fiche. La borne arrete un cycle saisi par erreur.
    private static List<IEntry> ChainTo(IEntry entry)
    {
      var chain = new List<IEntry>();
      var seen = new HashSet<int>();
      var step = entry;
      while (step != null && seen.Add(step.Number) && chain.Count < MaxSteps) {
        chain.Insert(0, step);
        step = step.ParentEntry;
      }
      return chain;
    }

    // La fiche dont part une version, en remontant de version en version.
    private static IEntry RootOf(IEntry version)
    {
      var seen = new HashSet<int>();
      var step = version;
      while (step.OriginalEntry != null && seen.Add(step.Number)) { step = step.OriginalEntry; }
      return step.OriginalEntry == null ? step : null;
    }

    private static List<IEntry> ChildrenOf(IEntry parent, ILookup<int, IEntry> children)
    {
      return children[parent.Number].ToList();
    }

    // Le type n'a pas de rang (mesure du 02/01/2027 sur l'export : aucun element Order) : les
    // enfants et les voisins se lisent par ordre alphabetique, dans la langue de la page, puis par
    // cle. La langue compte : en chinois, l'ordre est celui du pinyin, les autres langues rangent
    // ces titres par point de code (mesure du 02/01/2027 sous ICU). L'ordre exact d'un titre accentre
    // depend du moteur (NLS sur le site, ICU hors du site).
    private static List<IEntry> Ordered(IEnumerable<IEntry> same, Texts texts, string lang)
    {
      var compare = StringComparer.Create(CultureInfo.GetCultureInfo(lang), true);
      return same.OrderBy(e => texts.Of(e, TitleField), compare).ThenBy(e => KeyOf(e), StringComparer.Ordinal)
        .ToList();
    }

    // Les textes dans la langue de la page, versions elues comprises.
    private sealed class Texts
    {
      private readonly string lang;
      private readonly Dictionary<int, IEntry> elected = new Dictionary<int, IEntry>();

      public Texts(string lang, List<IEntry> versions)
      {
        this.lang = lang;
        // Une seule version elue par langue ; s'il en reste deux, la plus recente l'emporte.
        foreach (var version in versions.OrderBy(v => v.Number)) {
          if (!IsState(version, EntryFields.StateElected) || !IsHere(version)) { continue; }
          var root = RootOf(version);
          if (root != null) { elected[root.Number] = version; }
        }
      }

      public static bool IsState(IEntry version, string state)
      {
        return string.Equals(version.Read(EntryFields.State).Trim(), state, StringComparison.OrdinalIgnoreCase);
      }

      // 2sxc ecrit toujours une version dans la langue principale : c'est le champ Langue qui dit
      // dans quelle langue vaut son texte. Sans langue, elle ne vaut nulle part.
      public bool IsHere(IEntry version)
      {
        return EntryPage.NormalizeLanguage(version.Read(EntryFields.Language)) == lang;
      }

      public IEntry ElectedFor(IEntry entry)
      {
        IEntry version;
        return elected.TryGetValue(entry.Number, out version) ? version : null;
      }

      // Une version ne porte que les champs qu'elle change ; les autres se lisent sur celle dont
      // elle part, puis sur la fiche. Une etape ecrite dans une autre langue est sautee.
      public string Of(IEntry entry, string field)
      {
        var seen = new HashSet<int>();
        var step = ElectedFor(entry);
        while (step != null && step.OriginalEntry != null && seen.Add(step.Number)) {
          if (IsHere(step)) {
            var text = step.Read(field).Trim();
            if (text.Length > 0) { return text; }
          }
          step = step.OriginalEntry;
        }
        return entry.Read(field).Trim();
      }
    }

    private sealed class Links
    {
      private readonly Texts texts;
      private readonly Func<string, string> urlOf;

      public Links(Texts texts, Func<string, string> urlOf)
      {
        this.texts = texts;
        this.urlOf = urlOf;
      }

      public EntryLink To(IEntry entry)
      {
        if (entry == null) { return null; }
        var key = KeyOf(entry);
        var name = texts.Of(entry, TitleField);
        if (!IsKey(key) || name.Length == 0) { return null; }
        return new EntryLink { Key = key, Name = name, Url = urlOf(key) };
      }

      public List<EntryLink> ToAll(IEnumerable<IEntry> entries)
      {
        return entries.Select(To).Where(item => item != null).ToList();
      }
    }
  }
}
