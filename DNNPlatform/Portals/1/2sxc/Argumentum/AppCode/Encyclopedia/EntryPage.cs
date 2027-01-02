using System;
using System.Collections.Generic;
using System.Linq;

namespace AppCode.Encyclopedia
{
  // Un lien vers une autre fiche : jamais sans nom, jamais sans cible.
  public sealed class EntryLink
  {
    public string Key;
    public string Name;
    public string Url;
  }

  // Une version proposee, dans la langue de la page. Un champ que la version ne change pas est vide.
  public sealed class EntryProposal
  {
    public int Number;
    public string Name;
    public string Description;
    public string Example;
    public string Reason;
  }

  // Le modele de la page d'une fiche (#2812, A01-26). Build est une fonction pure : elle recoit
  // les entites, la langue et la cle, et ne touche ni au site ni a la requete. Le contrat
  // tools/test_2457-p23-70-fallacy-detail.py compile ce fichier tel quel et l'execute.
  public sealed class EntryPage
  {
    public const string RootKey = "0";
    public const int FamilyCount = 7;

    public bool Found;
    public string Kind;
    public string Lang;
    public string Dir;
    public string Key;
    public string Name;
    public string Description;
    public string Example;
    // Le lien « en savoir plus », ou null. Une adresse qui n'est pas http(s) n'est jamais rendue.
    public string Link;
    public EntryLabels Labels;

    // 1 a 7 : la famille donne la couleur de la carte. 0 pour la racine.
    public int Family;
    // La profondeur dans l'arbre ; la carte imprimee ecrit 4 a partir du quatrieme niveau.
    public int Level;
    public int PrintedLevel;
    // L'en-tete de la carte imprimee : famille, sous-famille, sous-sous-famille.
    public List<string> Header = new List<string>();

    // De la racine au parent.
    public List<EntryLink> Path = new List<EntryLink>();
    public EntryLink Parent;
    public List<EntryLink> Siblings = new List<EntryLink>();
    public List<EntryLink> Children = new List<EntryLink>();
    public string MindMapUrl;

    // Les cles dont l'illustration peut servir, sur la carte comme au partage : la fiche, puis ses
    // ancetres, du plus proche au plus lointain. La page prend la premiere qui a une image.
    public List<string> PictureKeys = new List<string>();

    // La fiche (jamais une version) : la barre d'outils et les blocs s'accrochent a elle.
    public IEntry Entry;
    // La version elue dans la langue de la page, ou null.
    public IEntry Elected;
    public List<EntryProposal> Proposals = new List<EntryProposal>();
    // Faux tant que le type n'a pas les champs d'une version : une correction y perdrait sa langue
    // et son etat sans que rien ne le dise, et ne paraitrait nulle part.
    public bool TakesVersions;

    public static readonly string[] Languages = { "fr", "en", "ru", "pt", "es", "ar", "fa", "zh" };

    public static string NormalizeLanguage(string culture)
    {
      var lang = (culture ?? "").Trim().ToLowerInvariant().Split('-', '_')[0];
      return Languages.Contains(lang) ? lang : null;
    }

    // Une cle s'ecrit d'une seule facon : « 0100 », « +100 » ou « 100/ » ne sont pas « 100 »,
    // sinon la meme fiche aurait plusieurs adresses.
    public static bool IsKey(string text)
    {
      return !string.IsNullOrEmpty(text) && text.Length <= 9 && text.All(c => c >= '0' && c <= '9')
        && (text == "0" || text[0] != '0');
    }

    // La garde de #136 / P23-68 : ni javascript:, ni data:, ni chaine vide.
    public static bool IsSafeHttpLink(string link)
    {
      return link != null
        && (link.StartsWith("http://", StringComparison.OrdinalIgnoreCase)
         || link.StartsWith("https://", StringComparison.OrdinalIgnoreCase));
    }

    public static EntryPage Build(string kind, string culture, string requestedKey,
                                  IEnumerable<IEntry> all, Func<string, string> urlOf)
    {
      var page = new EntryPage();
      page.Kind = kind;
      page.Lang = NormalizeLanguage(culture) ?? "fr";
      page.Dir = page.Lang == "ar" || page.Lang == "fa" ? "rtl" : "ltr";
      page.Labels = EntryLabels.For(kind, page.Lang);

      // La page sans cle est l'entree de l'encyclopedie : elle montre la racine et ses familles.
      var wanted = string.IsNullOrWhiteSpace(requestedKey) ? RootKey : requestedKey.Trim();
      page.Key = wanted;

      // Une version est une entite du meme type : elle n'est jamais une fiche, meme si on lui
      // a rempli une cle ou un parent par erreur.
      var everything = all.Where(e => e != null).ToList();
      var versions = everything.Where(e => e.OriginalEntry != null).ToList();
      // Une fiche a une cle. Si la meme cle a ete importee deux fois, la derniere copie l'emporte :
      // la racine garde son identifiant d'un import a l'autre, et porterait sinon les familles des
      // deux.
      var entries = everything.Where(e => e.OriginalEntry == null && IsKey(KeyOf(e)))
        .GroupBy(KeyOf).Select(same => same.OrderByDescending(e => e.Number).First()).ToList();

      var texts = new Texts(page.Lang, versions);
      var entry = IsKey(wanted)
        ? entries.FirstOrDefault(e => KeyOf(e) == wanted)
        : null;
      if (entry == null) { return page; }

      page.Found = true;
      page.Entry = entry;
      page.Elected = texts.ElectedFor(entry);
      page.TakesVersions = new[] { EntryFields.Original, EntryFields.Language, EntryFields.State, EntryFields.Reason }
        .All(entry.Has);
      page.Name = texts.Of(entry, EntryFields.Name);
      page.Description = texts.Of(entry, EntryFields.Description);
      page.Example = texts.Of(entry, EntryFields.Example);
      // Une version ne change pas le lien : il se lit sur la fiche seule.
      var link = entry.Read(EntryFields.Link).Trim();
      page.Link = IsSafeHttpLink(link) ? link : null;

      var links = new Links(texts, urlOf);
      var children = entries.Where(e => e.ParentEntry != null).ToLookup(e => e.ParentEntry.Number);
      var chain = ChainTo(entry);
      page.Level = chain.Count - 1;
      page.PrintedLevel = Math.Min(page.Level, 4);
      page.Family = chain.Count > 1 ? FamilyOf(chain[1], ChildrenOf(chain[0], children)) : 0;
      if (page.Level > 1) {
        page.Header = chain.Skip(1).Take(3).Select(e => texts.Of(e, EntryFields.Name))
          .Where(name => name.Length > 0).ToList();
      }

      page.Path = chain.Take(chain.Count - 1).Select(links.To).Where(item => item != null).ToList();
      var parent = chain.Count > 1 ? chain[chain.Count - 2] : null;
      page.Parent = links.To(parent);
      page.Children = links.ToAll(ChildrenOf(entry, children));
      if (parent != null) {
        page.Siblings = links.ToAll(ChildrenOf(parent, children).Where(e => e.Number != entry.Number));
      }

      page.PictureKeys = Enumerable.Reverse(chain).Select(KeyOf).Where(IsKey).ToList();

      // La carte mentale servie n'existe que pour les sophismes ; son gabarit resout #pk=<n>.
      page.MindMapUrl = kind == "fallacy" ? "/fallacies_" + page.Lang + ".html#pk=" + wanted : null;

      page.Proposals = versions
        .Where(v => Texts.IsState(v, EntryFields.StateProposed) && texts.IsHere(v) && Same(RootOf(v), entry))
        .OrderBy(v => v.Number)
        .Select(v => new EntryProposal {
          Number = v.Number,
          Name = v.Read(EntryFields.Name),
          Description = v.Read(EntryFields.Description),
          Example = v.Read(EntryFields.Example),
          Reason = v.Read(EntryFields.Reason)
        }).ToList();

      return page;
    }

    private const int MaxSteps = 50;

    private static string KeyOf(IEntry entry)
    {
      return (entry.Key ?? "").Trim();
    }

    private static bool Same(IEntry left, IEntry right)
    {
      return left != null && right != null && left.Number == right.Number;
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
      return children[parent.Number].OrderBy(e => e.Rank).ThenBy(e => int.Parse(KeyOf(e))).ToList();
    }

    // Les sept familles sont les enfants de la racine, dans l'ordre du corpus : la couleur se
    // deduit de l'arbre, aucune cle n'est recopiee ici.
    private static int FamilyOf(IEntry family, List<IEntry> families)
    {
      var rank = families.FindIndex(e => Same(e, family)) + 1;
      return rank <= FamilyCount ? rank : 0;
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
        return NormalizeLanguage(version.Read(EntryFields.Language)) == lang;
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
        var name = texts.Of(entry, EntryFields.Name);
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
