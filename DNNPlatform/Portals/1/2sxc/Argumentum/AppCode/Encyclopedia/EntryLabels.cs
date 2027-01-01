using System.Collections.Generic;

namespace AppCode.Encyclopedia
{
  // Les libelles de la page dans les 8 langues (#2812, A01-26). Ceux du prototype P23-70 sont
  // repris tels quels ; Siblings, Proposals et VirtueNotFound sont nouveaux. Aucun n'a ete relu
  // par un natif.
  public sealed class EntryLabels
  {
    public string Parent;
    public string Siblings;
    public string Children;
    public string MindMap;
    public string FindOutMore;
    public string Proposals;
    public string NotFound;

    public static readonly Dictionary<string, string> ParentTexts = new Dictionary<string, string> {
      { "fr", "Rattaché à" }, { "en", "Part of" }, { "ru", "Относится к" }, { "pt", "Faz parte de" },
      { "es", "Forma parte de" }, { "ar", "ينتمي إلى" }, { "fa", "بخشی از" }, { "zh", "所属" }
    };

    public static readonly Dictionary<string, string> SiblingsTexts = new Dictionary<string, string> {
      { "fr", "Dans le même groupe" }, { "en", "In the same group" }, { "ru", "В той же группе" },
      { "pt", "No mesmo grupo" }, { "es", "En el mismo grupo" }, { "ar", "في المجموعة نفسها" },
      { "fa", "در همین گروه" }, { "zh", "同组" }
    };

    public static readonly Dictionary<string, string> ChildrenTexts = new Dictionary<string, string> {
      { "fr", "Thèmes dérivés" }, { "en", "Sub-topics" }, { "ru", "Подтемы" }, { "pt", "Subtemas" },
      { "es", "Subtemas" }, { "ar", "مواضيع فرعية" }, { "fa", "زیرموضوع‌ها" }, { "zh", "子主题" }
    };

    public static readonly Dictionary<string, string> MindMapTexts = new Dictionary<string, string> {
      { "fr", "Voir sur la carte mentale" }, { "en", "See on the mind map" }, { "ru", "Посмотреть на карте ума" },
      { "pt", "Ver no mapa mental" }, { "es", "Ver en el mapa mental" }, { "ar", "انظر إلى الخريطة الذهنية" },
      { "fa", "دیدن روی نقشه ذهنی" }, { "zh", "在思维导图上查看" }
    };

    // Identique au dictionnaire findOutMore de _FallacyExplorer_Root.cshtml (le contrat compare).
    public static readonly Dictionary<string, string> FindOutMoreTexts = new Dictionary<string, string> {
      { "fr", "en savoir plus" }, { "en", "find out more" }, { "ru", "узнать больше" },
      { "pt", "saber mais" }, { "es", "saber más" }, { "ar", "اعرف المزيد" },
      { "fa", "بیشتر بدانید" }, { "zh", "了解更多" }
    };

    public static readonly Dictionary<string, string> ProposalsTexts = new Dictionary<string, string> {
      { "fr", "Versions proposées" }, { "en", "Proposed versions" }, { "ru", "Предложенные версии" },
      { "pt", "Versões propostas" }, { "es", "Versiones propuestas" }, { "ar", "الصيغ المقترحة" },
      { "fa", "نسخه‌های پیشنهادی" }, { "zh", "建议版本" }
    };

    public static readonly Dictionary<string, string> FallacyNotFoundTexts = new Dictionary<string, string> {
      { "fr", "Sophisme introuvable" }, { "en", "Fallacy not found" }, { "ru", "Софизм не найден" },
      { "pt", "Sofisma não encontrado" }, { "es", "Sofisma no encontrado" }, { "ar", "المغالطة غير موجودة" },
      { "fa", "این مغالطه یافت نشد" }, { "zh", "未找到谬误" }
    };

    public static readonly Dictionary<string, string> VirtueNotFoundTexts = new Dictionary<string, string> {
      { "fr", "Vertu introuvable" }, { "en", "Virtue not found" }, { "ru", "Добродетель не найдена" },
      { "pt", "Virtude não encontrada" }, { "es", "Virtud no encontrada" }, { "ar", "الفضيلة غير موجودة" },
      { "fa", "این فضیلت یافت نشد" }, { "zh", "未找到美德" }
    };

    // `lang` vient de EntryPage.Lang, qui est toujours l'une des 8 langues.
    public static EntryLabels For(string kind, string lang)
    {
      return new EntryLabels {
        Parent = ParentTexts[lang],
        Siblings = SiblingsTexts[lang],
        Children = ChildrenTexts[lang],
        MindMap = MindMapTexts[lang],
        FindOutMore = FindOutMoreTexts[lang],
        Proposals = ProposalsTexts[lang],
        NotFound = kind == "virtue" ? VirtueNotFoundTexts[lang] : FallacyNotFoundTexts[lang]
      };
    }
  }
}
