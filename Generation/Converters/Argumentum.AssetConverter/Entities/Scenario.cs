using CsvHelper.Configuration;

namespace Argumentum.AssetConverter.Entities
{
    public class Scenario : CsvBase<Scenario, ScenarioClassMap>, ICsvBase
    {
        public new string GetId()
        {
            return path ?? string.Empty;
        }

        public string path { get; set; }
        public string coordonnees { get; set; }
        public string categorie { get; set; }
        public string sous_categorie { get; set; }
        public string titre { get; set; }
        public string baratineur { get; set; }
        public string piocheur { get; set; }
        public string contexte { get; set; }
        public string enjeu { get; set; }
        public string suggestion { get; set; }
        public string CCby { get; set; }
        public string category { get; set; }
        public string subcategory { get; set; }
        public string title { get; set; }
        public string smoothTalker { get; set; }
        public string drawer { get; set; }
        public string context { get; set; }
        public string issue { get; set; }
        public string suggestion_en { get; set; }
        public string category_ru { get; set; }
        public string subcategory_ru { get; set; }
        public string title_ru { get; set; }
        public string smoothTalker_ru { get; set; }
        public string drawer_ru { get; set; }
        public string context_ru { get; set; }
        public string issue_ru { get; set; }
        public string suggestion_ru { get; set; }
        public string category_pt { get; set; }
        public string subcategory_pt { get; set; }
        public string title_pt { get; set; }
        public string smoothTalker_pt { get; set; }
        public string drawer_pt { get; set; }
        public string context_pt { get; set; }
        public string issue_pt { get; set; }
        public string suggestion_pt { get; set; }
        public string category_es { get; set; }
        public string subcategory_es { get; set; }
        public string title_es { get; set; }
        public string smoothTalker_es { get; set; }
        public string drawer_es { get; set; }
        public string context_es { get; set; }
        public string issue_es { get; set; }
        public string suggestion_es { get; set; }
        // ar/fa/zh (#136 b) : les champs PROJETÉS par l'export Dnn2sxc (titre, contexte, enjeu,
        // suggestion, baratineur, piocheur) plus catégorie/sous-catégorie, dont les rangées de
        // groupe synthétiques sont bâties. La projection est passée de trois champs (titre →
        // Name, contexte → Description, enjeu → Example) au vocabulaire du type `Scenario` de
        // 2021 (#2581, P24-191) : les six champs y passent désormais.
        public string category_ar { get; set; }
        public string subcategory_ar { get; set; }
        public string title_ar { get; set; }
        public string smoothTalker_ar { get; set; }
        public string drawer_ar { get; set; }
        public string context_ar { get; set; }
        public string issue_ar { get; set; }
        public string suggestion_ar { get; set; }
        public string category_fa { get; set; }
        public string subcategory_fa { get; set; }
        public string title_fa { get; set; }
        public string smoothTalker_fa { get; set; }
        public string drawer_fa { get; set; }
        public string context_fa { get; set; }
        public string issue_fa { get; set; }
        public string suggestion_fa { get; set; }
        public string category_zh { get; set; }
        public string subcategory_zh { get; set; }
        public string title_zh { get; set; }
        public string smoothTalker_zh { get; set; }
        public string drawer_zh { get; set; }
        public string context_zh { get; set; }
        public string issue_zh { get; set; }
        public string suggestion_zh { get; set; }
        public string edition_fevrier_2022 { get; set; }
        public string print_and_play_fevrier_2022 { get; set; }
        public string print_and_play { get; set; }
        // #2581 : la clé de jointure du scénario, frappée une fois dans la colonne `guid` du CSV
        // (P24-122). L'export Dnn2sxc l'écrit dans l'élément `ScenarioGuid` (P24-146).
        public string guid { get; set; }
    }

    public sealed class ScenarioClassMap : ClassMap<Scenario>
    {
        public ScenarioClassMap()
        {
            
            Map(m => m.path).Name("path");
            Map(m => m.coordonnees).Name("coordonnées");
            Map(m => m.categorie).Name("catégorie");
            Map(m => m.sous_categorie).Name("sous-catégorie");
            Map(m => m.titre).Name("titre");
            Map(m => m.baratineur).Name("baratineur");
            Map(m => m.piocheur).Name("piocheur");
            Map(m => m.contexte).Name("contexte");
            Map(m => m.enjeu).Name("enjeu");
            Map(m => m.suggestion).Name("suggestion");
            Map(m => m.CCby).Name("CCby");
            Map(m => m.category).Name("category");
            Map(m => m.subcategory).Name("subcategory");
            Map(m => m.title).Name("title");
            Map(m => m.smoothTalker).Name("smoothTalker");
            Map(m => m.drawer).Name("drawer");
            Map(m => m.context).Name("context");
            Map(m => m.issue).Name("issue");
            Map(m => m.suggestion_en).Name("suggestion_en");
            Map(m => m.category_ru).Name("category_ru");
            Map(m => m.subcategory_ru).Name("subcategory_ru");
            Map(m => m.title_ru).Name("title_ru");
            Map(m => m.smoothTalker_ru).Name("smoothTalker_ru");
            Map(m => m.drawer_ru).Name("drawer_ru");
            Map(m => m.context_ru).Name("context_ru");
            Map(m => m.issue_ru).Name("issue_ru");
            Map(m => m.suggestion_ru).Name("suggestion_ru");
            Map(m => m.category_pt).Name("category_pt");
            Map(m => m.subcategory_pt).Name("subcategory_pt");
            Map(m => m.title_pt).Name("title_pt");
            Map(m => m.smoothTalker_pt).Name("smoothTalker_pt");
            Map(m => m.drawer_pt).Name("drawer_pt");
            Map(m => m.context_pt).Name("context_pt");
            Map(m => m.issue_pt).Name("issue_pt");
            Map(m => m.suggestion_pt).Name("suggestion_pt");
            Map(m => m.category_es).Name("category_es");
            Map(m => m.subcategory_es).Name("subcategory_es");
            Map(m => m.title_es).Name("title_es");
            Map(m => m.smoothTalker_es).Name("smoothTalker_es");
            Map(m => m.drawer_es).Name("drawer_es");
            Map(m => m.context_es).Name("context_es");
            Map(m => m.issue_es).Name("issue_es");
            Map(m => m.suggestion_es).Name("suggestion_es");
            // ar/fa/zh (#136 b) : Optionnel — l'entité est partagée avec des consommateurs qui
            // chargent des CSV étroits (fixtures de test) ; une colonne absente ne doit pas lever
            // HeaderValidationException. Le corpus réel les porte, et l'export Dnn2sxc a sa propre
            // garde (tout nom vide dans une des 8 cultures rougit).
            Map(m => m.category_ar).Name("category_ar").Optional();
            Map(m => m.subcategory_ar).Name("subcategory_ar").Optional();
            Map(m => m.title_ar).Name("title_ar").Optional();
            Map(m => m.smoothTalker_ar).Name("smoothTalker_ar").Optional();
            Map(m => m.drawer_ar).Name("drawer_ar").Optional();
            Map(m => m.context_ar).Name("context_ar").Optional();
            Map(m => m.issue_ar).Name("issue_ar").Optional();
            Map(m => m.suggestion_ar).Name("suggestion_ar").Optional();
            Map(m => m.category_fa).Name("category_fa").Optional();
            Map(m => m.subcategory_fa).Name("subcategory_fa").Optional();
            Map(m => m.title_fa).Name("title_fa").Optional();
            Map(m => m.smoothTalker_fa).Name("smoothTalker_fa").Optional();
            Map(m => m.drawer_fa).Name("drawer_fa").Optional();
            Map(m => m.context_fa).Name("context_fa").Optional();
            Map(m => m.issue_fa).Name("issue_fa").Optional();
            Map(m => m.suggestion_fa).Name("suggestion_fa").Optional();
            Map(m => m.category_zh).Name("category_zh").Optional();
            Map(m => m.subcategory_zh).Name("subcategory_zh").Optional();
            Map(m => m.title_zh).Name("title_zh").Optional();
            Map(m => m.smoothTalker_zh).Name("smoothTalker_zh").Optional();
            Map(m => m.drawer_zh).Name("drawer_zh").Optional();
            Map(m => m.context_zh).Name("context_zh").Optional();
            Map(m => m.issue_zh).Name("issue_zh").Optional();
            Map(m => m.suggestion_zh).Name("suggestion_zh").Optional();
            Map(m => m.edition_fevrier_2022).Name("édition février 2022");
            Map(m => m.print_and_play_fevrier_2022).Name("print_&_play_fevrier_2022");
            Map(m => m.print_and_play).Name("print_and_play").Optional();
            // Optionnel pour la même raison que ar/fa/zh : des CSV étroits (fixtures) ne la portent
            // pas. Le corpus réel, si : le contrat commun de l'export rougit dès qu'une clé manque.
            Map(m => m.guid).Name("guid").Optional();
        }
    }
}