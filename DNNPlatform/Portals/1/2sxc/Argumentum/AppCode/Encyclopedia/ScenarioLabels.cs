using System.Collections.Generic;

namespace AppCode.Encyclopedia
{
  // Les libelles de la page d'un scenario (#2865, P24-218) dans les 8 langues. Trois lui sont
  // propres ; « Rattaché à » est celui d'EntryLabels. Aucun n'a ete relu par un natif.
  public sealed class ScenarioLabels
  {
    public string NotFound;
    public string Parent;
    public string Children;
    public string Siblings;

    public static readonly Dictionary<string, string> NotFoundTexts = new Dictionary<string, string> {
      { "fr", "Scénario introuvable" }, { "en", "Scenario not found" }, { "ru", "Сценарий не найден" },
      { "pt", "Cenário não encontrado" }, { "es", "Escenario no encontrado" }, { "ar", "السيناريو غير موجود" },
      { "fa", "این سناریو یافت نشد" }, { "zh", "未找到场景" }
    };

    // Une rubrique : la racine, une categorie ou une sous-categorie. Le meme mot sert aux trois
    // niveaux, parce que la page d'une categorie liste ses sous-categories et celle d'une
    // sous-categorie, ses scenarios.
    public static readonly Dictionary<string, string> ChildrenTexts = new Dictionary<string, string> {
      { "fr", "Dans cette rubrique" }, { "en", "In this section" }, { "ru", "В этом разделе" },
      { "pt", "Nesta secção" }, { "es", "En esta sección" }, { "ar", "في هذا القسم" },
      { "fa", "در این بخش" }, { "zh", "本栏目内" }
    };

    public static readonly Dictionary<string, string> SiblingsTexts = new Dictionary<string, string> {
      { "fr", "Dans la même rubrique" }, { "en", "In the same section" }, { "ru", "В том же разделе" },
      { "pt", "Na mesma secção" }, { "es", "En la misma sección" }, { "ar", "في القسم نفسه" },
      { "fa", "در همان بخش" }, { "zh", "同一栏目" }
    };

    public static ScenarioLabels For(string lang)
    {
      return new ScenarioLabels {
        NotFound = Pick(NotFoundTexts, lang),
        Parent = Pick(EntryLabels.ParentTexts, lang),
        Children = Pick(ChildrenTexts, lang),
        Siblings = Pick(SiblingsTexts, lang)
      };
    }

    private static string Pick(Dictionary<string, string> texts, string lang)
    {
      string text;
      return texts.TryGetValue(lang, out text) ? text : texts["fr"];
    }
  }
}
