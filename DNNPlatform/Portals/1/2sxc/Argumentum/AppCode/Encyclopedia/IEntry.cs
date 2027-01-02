namespace AppCode.Encyclopedia
{
  // #2812 - A01-26 (ex P23-118). Ce que la page lit d'une fiche, et rien d'autre.
  //
  // Fallacy et Virtue (AppCode/Data) l'implementent sur les classes que 2sxc genere ; le contrat
  // hors ligne l'implemente sur des fiches fictives. Le calcul de la page (EntryPage) ne connait
  // que cette interface : le meme fichier sert les deux types, et il s'execute sans le site.
  public interface IEntry
  {
    // L'identifiant 2sxc. Il change a chaque reimport : il compare deux fiches, il n'est jamais
    // dans une adresse.
    int Number { get; }

    // La cle du corpus, `Pk` : la seule qui entre dans une adresse.
    string Key { get; }

    // Le rang dans le corpus (`Order`), 0 quand le type n'en porte pas.
    int Rank { get; }

    // Le parent de taxonomie.
    IEntry ParentEntry { get; }

    // Rempli : cette entite n'est pas une fiche, c'est une VERSION de celle qu'elle designe.
    IEntry OriginalEntry { get; }

    // La valeur d'un champ texte dans la langue de la page, jamais null.
    string Read(string field);

    // Le type porte-t-il ce champ ? Ecrire dans un champ absent ne leve rien : 2sxc l'ignore.
    bool Has(string field);
  }

  // Les noms des champs, une seule fois.
  public static class EntryFields
  {
    public const string Name = "Name";
    public const string Description = "Description";
    public const string Example = "Example";
    // Absent du type en ligne par dessein (mesure du 30/11/2026) : la page marche avec ou sans.
    public const string Link = "Link";

    // Les champs d'une version (P24-205, #2813). Tant que le type ne les porte pas, Read rend
    // une chaine vide : aucune version n'est elue, et la page montre la fiche.
    public const string Language = "Langue";
    public const string State = "State";
    public const string Reason = "Reason";
    public const string Original = "Original";

    public const string StateProposed = "proposed";
    public const string StateElected = "elected";
  }
}
