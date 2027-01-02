using AppCode.Encyclopedia;

namespace AppCode.Data
{
  // A cote de Fallacy.Generated.cs, que 2sxc ecrit et reecrit (#2812). `Parent` et `Original`
  // viennent de la classe generee ; les autres champs se lisent par leur nom avec
  // required: false, pour qu'un type auquel il manque un champ affiche la page sans lui.
  public partial class Fallacy : IEntry
  {
    int IEntry.Number { get { return Id; } }
    string IEntry.Key { get { return _item.String("Pk", required: false) ?? ""; } }
    int IEntry.Rank { get { return _item.Int("Order", required: false); } }
    IEntry IEntry.ParentEntry { get { return Parent; } }
    IEntry IEntry.OriginalEntry { get { return Original; } }
    string IEntry.Read(string field) { return _item.String(field, required: false) ?? ""; }
    bool IEntry.Has(string field) { return _item.ContainsKey(field); }
  }
}
