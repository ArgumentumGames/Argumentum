// Doublures MINIMALES des types 2sxc que lit _FallacyDetail_Root.cshtml.
//
// Ce ne sont PAS les types de 2sxc : ce sont ceux que la vue touche, avec les membres
// qu'elle emploie, dans le meme espace de noms. Le contrat verifie que cet ensemble
// suffit a compiler le bloc @functions de la vue tel qu'il est ecrit (au niveau de
// langage C# 5, voir Harness.csproj) ; il ne prouve pas que 2sxc se comporte comme ces
// doublures sur le site.
//
// Semantique des deux methodes de relation : celle DOCUMENTEE dans la doc XML de la DLL
// installee (DNNPlatform/bin/ToSic.Eav.Data.xml, lignes 2155-2170, lue le 05/12/2026) :
//   Children(field, type) = les entites que MON champ `field` designe
//   Parents(type, field)  = les entites dont le champ `field` me designe
// C'est l'inverse de l'intuition : la doublure la reproduit telle quelle, et le contrat
// porte un mutant qui echange les deux appels.
//
// L'ordre des parametres est celui de 2sxc (`Children(field, type)`, `Parents(type, field)`) :
// il est asymetrique, et la vue les appelle par nom (`field:`), comme le site.
using System.Collections.Generic;
using System.Linq;

namespace ToSic.Eav.Data
{
    public interface ILanguage { string Key { get; } }

    public interface IValue
    {
        IEnumerable<ILanguage> Languages { get; }
        object ObjectContents { get; }
    }

    public interface IAttribute
    {
        string Name { get; }
        IEnumerable<IValue> Values { get; }
    }

    public interface IEntity
    {
        int EntityId { get; }
        Dictionary<string, IAttribute> Attributes { get; }
        IEnumerable<IEntity> Children(string field = null, string type = null);
        IEnumerable<IEntity> Parents(string type = null, string field = null);
    }

    public sealed class FakeLanguage : ILanguage
    {
        public string Key { get; set; }
    }

    public sealed class FakeValue : IValue
    {
        public string Text { get; set; }
        private readonly List<ILanguage> _languages = new List<ILanguage>();
        public List<ILanguage> LanguagesList { get { return _languages; } }
        public IEnumerable<ILanguage> Languages { get { return _languages; } }
        public object ObjectContents { get { return Text; } }
    }

    public sealed class FakeAttribute : IAttribute
    {
        public string Name { get; set; }
        private readonly List<IValue> _values = new List<IValue>();
        public List<IValue> ValuesList { get { return _values; } }
        public IEnumerable<IValue> Values { get { return _values; } }
    }

    public sealed class FakeEntity : IEntity
    {
        // Id of the entity this one points at through its "Parent" field (0 = none).
        public int ParentId { get; set; }
        public List<FakeEntity> All { get; set; }
        public int EntityId { get; set; }
        private readonly Dictionary<string, IAttribute> _attributes = new Dictionary<string, IAttribute>();
        public Dictionary<string, IAttribute> Attributes { get { return _attributes; } }

        // 2sxc : ce que MON champ designe.
        public IEnumerable<IEntity> Children(string field = null, string type = null)
        {
            if (field == "Parent" && All != null && ParentId != 0)
            {
                return All.Where(e => e.EntityId == ParentId);
            }
            return Enumerable.Empty<IEntity>();
        }

        // 2sxc : ce qui me designe par son champ.
        public IEnumerable<IEntity> Parents(string type = null, string field = null)
        {
            if (field == "Parent" && All != null)
            {
                return All.Where(e => e.ParentId == EntityId && e.EntityId != EntityId);
            }
            return Enumerable.Empty<IEntity>();
        }
    }
}
