using System;
using System.Collections.Generic;
using System.Linq;

namespace AppCode.Encyclopedia
{
  // Ce que la page envoie quand un contributeur corrige la carte. Un champ qu'il n'a pas touche
  // est absent (null) ; un champ qu'il a vide est une chaine vide, et c'est refuse.
  public sealed class ProposalInput
  {
    public string Kind { get; set; }
    public string Key { get; set; }
    public string Lang { get; set; }
    public string Name { get; set; }
    public string Description { get; set; }
    public string Example { get; set; }
    public string Reason { get; set; }
  }

  // Une correction proposee dans la carte (#2865, A01-33). From est une fonction pure : elle dit
  // quoi ecrire, ou pourquoi refuser, et n'ecrit rien. Ce qui s'ecrit est toujours une entite
  // NEUVE, une version qui designe son original : la fiche n'est jamais modifiee ici.
  // L'etat, la langue et l'original sont decides par le serveur, jamais par le visiteur.
  public sealed class ProposalDraft
  {
    // Les comptes que nous creons nous-memes (decision de l'owner, 31/12/2026).
    public const string ContributorRole = "Contributeurs";

    // Trois a cinq fois le plus long texte du corpus (61, 293 et 536 caracteres, 01/01/2027).
    public const int MaxName = 200;
    public const int MaxText = 2000;

    public const string RefusedEntry = "entry";
    public const string RefusedEmpty = "empty";
    public const string RefusedLong = "long";
    public const string RefusedUnchanged = "unchanged";
    public const string RefusedReason = "reason";
    public const string RefusedAlready = "already";

    // Null quand la proposition est acceptee.
    public string Refusal;
    public string ContentType;
    public Dictionary<string, object> Values;

    public static bool MayWrite(bool isEditor, IEnumerable<string> roles)
    {
      return isEditor || (roles != null && roles.Any(name => name == ContributorRole));
    }

    public static ProposalDraft From(ProposalInput input, IEnumerable<IEntry> all)
    {
      if (input == null || (input.Kind != "fallacy" && input.Kind != "virtue")
          || !EntryPage.Languages.Contains(input.Lang) || !EntryPage.IsKey(input.Key)) {
        return Refuse(RefusedEntry);
      }
      var page = EntryPage.Build(input.Kind, input.Lang, input.Key, all, key => key);
      if (!page.Found || !page.TakesVersions) { return Refuse(RefusedEntry); }

      var changes = new Dictionary<string, object>();
      var refusal = Change(changes, EntryFields.Name, input.Name, page.Name, MaxName)
        ?? Change(changes, EntryFields.Description, input.Description, page.Description, MaxText)
        ?? Change(changes, EntryFields.Example, input.Example, page.Example, MaxText);
      if (refusal != null) { return Refuse(refusal); }
      if (changes.Count == 0) { return Refuse(RefusedUnchanged); }

      var reason = Clean(input.Reason);
      if (reason.Length == 0) { return Refuse(RefusedReason); }
      if (reason.Length > MaxText) { return Refuse(RefusedLong); }

      // Un envoi repete ne cree pas deux fois la meme version.
      if (page.Proposals.Any(p => Clean(p.Name) == Text(changes, EntryFields.Name)
            && Clean(p.Description) == Text(changes, EntryFields.Description)
            && Clean(p.Example) == Text(changes, EntryFields.Example))) {
        return Refuse(RefusedAlready);
      }

      changes[EntryFields.Reason] = reason;
      changes[EntryFields.State] = EntryFields.StateProposed;
      changes[EntryFields.Language] = page.Lang;
      // La version part du texte que la page montre : celui de la version elue, s'il y en a une.
      changes[EntryFields.Original] = (page.Elected ?? page.Entry).Number;
      return new ProposalDraft { ContentType = input.Kind == "virtue" ? "Virtue" : "Fallacy", Values = changes };
    }

    private static ProposalDraft Refuse(string why)
    {
      return new ProposalDraft { Refusal = why };
    }

    private static string Text(Dictionary<string, object> changes, string field)
    {
      object value;
      return changes.TryGetValue(field, out value) ? (string)value : "";
    }

    private static string Change(Dictionary<string, object> changes, string field, string sent, string shown, int max)
    {
      if (sent == null) { return null; }
      var text = Clean(sent);
      if (text == Clean(shown)) { return null; }
      if (text.Length == 0) { return RefusedEmpty; }
      if (text.Length > max) { return RefusedLong; }
      changes[field] = text;
      return null;
    }

    // Les fins de ligne d'un navigateur et celles du corpus different, et un caractere de commande
    // ne s'ecrit pas dans un CSV. Tout le reste est garde : l'espace insecable du francais et le
    // separateur sans chasse du persan sont du texte.
    public static string Clean(string text)
    {
      var lines = (text ?? "").Replace("\r\n", "\n").Replace('\r', '\n');
      return new string(lines.Where(c => c == '\n' || !char.IsControl(c)).ToArray()).Trim();
    }
  }
}
