using System.Xml.Serialization;

namespace Argumentum.AssetConverter.Dnn2sxc
{
    [XmlRoot(ElementName = "Entity")]
    public class Entity
    {
        [XmlElement(ElementName = "Guid")]
        public string Guid { get; set; }
        [XmlElement(ElementName = "Language")]
        public string Language { get; set; }
        [XmlElement(ElementName = "Name")]
        public string Name { get; set; }
        [XmlElement(ElementName = "Description")]
        public string Description { get; set; }
        [XmlElement(ElementName = "Example")]
        public string Example { get; set; }
        [XmlElement(ElementName = "Parent")]
        public string Parent { get; set; }
        [XmlElement(ElementName = "Family")]
        public string Family { get; set; }
        [XmlElement(ElementName = "Subfamily")]
        public string Subfamily { get; set; }
        [XmlElement(ElementName = "SubsubFamily")]
        public string SubsubFamily { get; set; }
        [XmlElement(ElementName = "Card")]
        public string Card { get; set; }
        // Rang du nœud parmi ses frères (P24-204) : le dernier segment du chemin CSV. Valeur non
        // textuelle — elle n'est écrite que dans le bloc de la culture maîtresse du site.
        [XmlElement(ElementName = "Order")]
        public string Order { get; set; }
        [XmlElement(ElementName = "Author")]
        public string Author { get; set; }
        [XmlElement(ElementName = "Original")]
        public string Original { get; set; }
        [XmlElement(ElementName = "Difficulty")]
        public string Difficulty { get; set; }
        [XmlElement(ElementName = "Licence")]
        public string Licence { get; set; }
        [XmlElement(ElementName = "Date")]
        public string Date { get; set; }
        // Vocabulaire du type `Scenario` de 2021 (#2581, P24-191) : l'importeur cherche dans le
        // bloc un élément du nom de chaque ATTRIBUT que le type déclare — un élément d'un autre
        // nom est perdu sans un message (`docs/dnn/136-p23-60-import-plan.md`, § « Un élément que
        // le type ne déclare pas est perdu sans un mot »). Les attributs mesurés du type sont
        // `Title` (titre), `Context`, `Issue`, `Suggestion`, `Drawer`, `Smooth talker`, plus les
        // relations `Category` et `Subcategory` (Entity). Ces propriétés sont NULLES pour les
        // autres taxonomies : le sérialiseur n'émet alors aucun élément — l'export Fallacies,
        // Virtues et Rules reste byte-identique.
        [XmlElement(ElementName = "Title")]
        public string Title { get; set; }
        [XmlElement(ElementName = "Context")]
        public string Context { get; set; }
        [XmlElement(ElementName = "Issue")]
        public string Issue { get; set; }
        [XmlElement(ElementName = "Suggestion")]
        public string Suggestion { get; set; }
        [XmlElement(ElementName = "SmoothTalker")]
        public string SmoothTalker { get; set; }
        [XmlElement(ElementName = "Drawer")]
        public string Drawer { get; set; }
        // Relations (Entity) : la valeur est le GUID de l'entité visée, pas un texte.
        [XmlElement(ElementName = "Category")]
        public string Category { get; set; }
        [XmlElement(ElementName = "Subcategory")]
        public string Subcategory { get; set; }
        // Clé de jointure vers la rangée CSV (#2581, P24-121) : `Pk` pour Fallacy et Virtue,
        // `ScenarioGuid` pour Scenario. Nulle quand la taxonomie ne configure pas de clé : le
        // sérialiseur n'émet alors aucun élément pour elle (Rules ; racine et groupes de Scenarii).
        [XmlElement(ElementName = "Pk")]
        public string Pk { get; set; }
        [XmlElement(ElementName = "ScenarioGuid")]
        public string ScenarioGuid { get; set; }
        [XmlAttribute(AttributeName = "Type")]
        public string Type { get; set; }
    }
}