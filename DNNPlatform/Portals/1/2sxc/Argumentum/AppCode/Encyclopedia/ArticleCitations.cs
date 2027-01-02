using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;

namespace AppCode.Encyclopedia
{
  // Les articles qui citent une fiche (#2865, P24-217).
  //
  // Une citation, c'est un article publie qui parle d'un sophisme ou d'une vertu. La
  // liste qui les relie est etablie par l'outil tools/2865-p24-217-liens-articles-cartes.py,
  // a partir des neuf articles du depot : rien n'est devine, chaque citation porte la
  // phrase et la ligne de l'article qui la prouve.
  //
  // Le site lit un fichier de donnees (data/articles-cartes.tsv), une ligne par citation :
  //   card_key, card_kind, article, url_key, fr, en, ru, pt, es, ar, fa, zh
  // Les titres sont dans les huit langues, pris dans le registre ; le visiteur lit sa langue.
  //
  // La separation des responsabilites est celle de la page d'une fiche (#2812, A01-26) :
  // tout ce qui se calcule est ici, la vue ne fait que brancher et baliser.
  public sealed class ArticleCitation
  {
    public string CardKey;
    public string CardKind;
    public string Article;
    public string UrlKey;
    public string Title;
  }

  public sealed class ArticleCitations
  {
    // Les citations de la fiche demandee, dans l'ordre des articles.
    public readonly List<ArticleCitation> Items = new List<ArticleCitation>();

    // Ce que la lecture a rencontre : le fichier absent, ou illisible, est un etat, pas
    // une exception. Une fiche qui n'est citee par aucun article n'ecrit rien.
    public bool FileMissing;
    public string Error;
    public int LinesRead;

    // Les colonnes du fichier, dans l'ordre. Le nom de la carte est la premiere ;
    // les huit langues suivent les trois colonnes d'identification.
    private static readonly string[] Langues = { "fr", "en", "ru", "pt", "es", "ar", "fa", "zh" };

    // La fiche est designee par son genre ET sa cle : les deux taxonomies partagent leurs
    // cles (les 223 cles des vertus sont aussi des cles de sophismes), donc la cle seule
    // ferait lire a la vertu 2 les articles du sophisme 2.
    public static ArticleCitations For(string path, string cardKind, string cardKey, string lang)
    {
      var citations = new ArticleCitations();
      if (string.IsNullOrEmpty(path)) { citations.FileMissing = true; return citations; }
      string[] lines;
      try { lines = File.ReadAllLines(path, Encoding.UTF8); }
      catch (IOException x) { citations.FileMissing = true; citations.Error = x.Message; return citations; }
      catch (UnauthorizedAccessException x) { citations.FileMissing = true; citations.Error = x.Message; return citations; }
      for (int i = 1; i < lines.Length; i++) {
        string line = lines[i];
        if (line.Trim().Length == 0) { continue; }
        citations.LinesRead++;
        string[] champs = line.Split('\t');
        // Une ligne courte est une ligne cassee : elle est ignoree, pas devinee.
        if (champs.Length < 4 + Langues.Length) { continue; }
        if (champs[1] != cardKind || champs[0] != cardKey) { continue; }
        string titre = Titre(champs, lang);
        // Un article sans titre dans la langue du visiteur n'est pas montre : la fiche
        // n'ecrit rien plutot qu'un titre vide.
        if (string.IsNullOrEmpty(titre)) { continue; }
        var citation = new ArticleCitation();
        citation.CardKey = champs[0];
        citation.CardKind = champs[1];
        citation.Article = champs[2];
        citation.UrlKey = champs[3];
        citation.Title = titre;
        citations.Items.Add(citation);
      }
      citations.Items.Sort(delegate (ArticleCitation a, ArticleCitation b) {
        int rang = Rang(a.Article), rangB = Rang(b.Article);
        if (rang != rangB) { return rang.CompareTo(rangB); }
        return string.CompareOrdinal(a.UrlKey, b.UrlKey);
      });
      return citations;
    }

    // Le titre dans la langue du visiteur ; celui de la langue de defaut quand la
    // traduction manque. Une traduction absente ne doit pas faire disparaitre
    // l'article : le visiteur lit alors le titre francais.
    private static string Titre(string[] champs, string lang)
    {
      int index = Array.IndexOf(Langues, lang);
      if (index < 0) { index = 0; }
      string valeur = champs[4 + index];
      if (string.IsNullOrEmpty(valeur) || valeur.Trim().Length == 0) { valeur = champs[4]; }
      return valeur == null ? "" : valeur.Trim();
    }

    private static int Rang(string article)
    {
      int rang;
      return int.TryParse(article, NumberStyles.Integer, CultureInfo.InvariantCulture, out rang) ? rang : 0;
    }
  }
}
