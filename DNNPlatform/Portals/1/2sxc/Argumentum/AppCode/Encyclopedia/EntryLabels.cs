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
    // Les articles qui citent la fiche (#2865, P24-217) : le titre de la brique.
    public string Articles;
    // La correction dans la carte (#2865, A01-33) : les boutons, puis ce que la page repond.
    public string Propose;
    public string Reason;
    public string Send;
    public string Cancel;
    public string Unchanged;
    public string ReasonMissing;
    public string Empty;
    public string TooLong;
    public string Already;
    public string Failed;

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

    // La brique « Dans nos articles » (#2865, P24-217) : le titre, dans les huit langues.
    public static readonly Dictionary<string, string> ArticlesTexts = new Dictionary<string, string> {
      { "fr", "Dans nos articles" }, { "en", "In our articles" }, { "ru", "В наших статьях" },
      { "pt", "Em nossos artigos" }, { "es", "En nuestros artículos" }, { "ar", "في مقالاتنا" },
      { "fa", "در مقالات ما" }, { "zh", "我们的文章" }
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

    public static readonly Dictionary<string, string> ProposeTexts = new Dictionary<string, string> {
      { "fr", "Proposer une correction" }, { "en", "Suggest a correction" }, { "ru", "Предложить исправление" },
      { "pt", "Propor uma correção" }, { "es", "Proponer una corrección" }, { "ar", "اقتراح تصحيح" },
      { "fa", "پیشنهاد اصلاح" }, { "zh", "提出修改" }
    };

    public static readonly Dictionary<string, string> ReasonTexts = new Dictionary<string, string> {
      { "fr", "Pourquoi ce changement ?" }, { "en", "Why this change?" }, { "ru", "Почему это изменение?" },
      { "pt", "Por que esta mudança?" }, { "es", "¿Por qué este cambio?" }, { "ar", "لماذا هذا التغيير؟" },
      { "fa", "چرا این تغییر؟" }, { "zh", "为什么要这样改？" }
    };

    public static readonly Dictionary<string, string> SendTexts = new Dictionary<string, string> {
      { "fr", "Envoyer" }, { "en", "Send" }, { "ru", "Отправить" }, { "pt", "Enviar a proposta" },
      { "es", "Enviar la propuesta" }, { "ar", "إرسال" }, { "fa", "ارسال" }, { "zh", "提交" }
    };

    public static readonly Dictionary<string, string> CancelTexts = new Dictionary<string, string> {
      { "fr", "Annuler" }, { "en", "Cancel" }, { "ru", "Отменить" }, { "pt", "Cancelar" }, { "es", "Cancelar" },
      { "ar", "إلغاء" }, { "fa", "انصراف" }, { "zh", "取消" }
    };

    public static readonly Dictionary<string, string> UnchangedTexts = new Dictionary<string, string> {
      { "fr", "Le texte de la carte n’a pas changé." }, { "en", "The text of the card has not changed." },
      { "ru", "Текст карты не изменился." }, { "pt", "O texto da carta não mudou." },
      { "es", "El texto de la carta no ha cambiado." }, { "ar", "لم يتغير نص البطاقة." },
      { "fa", "متن کارت تغییری نکرده است." }, { "zh", "卡片文字没有改动。" }
    };

    public static readonly Dictionary<string, string> ReasonMissingTexts = new Dictionary<string, string> {
      { "fr", "Dites en une phrase pourquoi ce changement." },
      { "en", "Say in one sentence why you made this change." },
      { "ru", "Объясните одной фразой, почему вы это изменили." },
      { "pt", "Diga em uma frase por que fez esta mudança." },
      { "es", "Diga en una frase por qué hizo este cambio." }, { "ar", "اذكر في جملة واحدة سبب هذا التغيير." },
      { "fa", "در یک جمله بگویید چرا این تغییر را داده‌اید." }, { "zh", "请用一句话说明修改的原因。" }
    };

    public static readonly Dictionary<string, string> EmptyTexts = new Dictionary<string, string> {
      { "fr", "Un texte de la carte ne peut pas être vide." }, { "en", "A text of the card cannot be empty." },
      { "ru", "Текст карты не может быть пустым." }, { "pt", "Um texto da carta não pode ficar vazio." },
      { "es", "Un texto de la carta no puede quedar vacío." }, { "ar", "لا يمكن أن يكون نص البطاقة فارغًا." },
      { "fa", "متن کارت نمی‌تواند خالی باشد." }, { "zh", "卡片文字不能为空。" }
    };

    public static readonly Dictionary<string, string> TooLongTexts = new Dictionary<string, string> {
      { "fr", "Ce texte est trop long pour une carte." }, { "en", "This text is too long for a card." },
      { "ru", "Этот текст слишком длинный для карты." }, { "pt", "Este texto é longo demais para uma carta." },
      { "es", "Este texto es demasiado largo para una carta." }, { "ar", "هذا النص أطول من أن تتسع له بطاقة." },
      { "fa", "این متن برای یک کارت بیش از حد طولانی است." }, { "zh", "这段文字对卡片来说太长了。" }
    };

    public static readonly Dictionary<string, string> AlreadyTexts = new Dictionary<string, string> {
      { "fr", "Cette correction a déjà été proposée." }, { "en", "This correction has already been suggested." },
      { "ru", "Это исправление уже предложено." }, { "pt", "Esta correção já foi proposta." },
      { "es", "Esta corrección ya se ha propuesto." }, { "ar", "سبق اقتراح هذا التصحيح." },
      { "fa", "این اصلاح پیش‌تر پیشنهاد شده است." }, { "zh", "这项修改已有人提出。" }
    };

    public static readonly Dictionary<string, string> FailedTexts = new Dictionary<string, string> {
      { "fr", "L’envoi n’a pas abouti. Votre texte est toujours dans la carte." },
      { "en", "The correction could not be sent. Your text is still in the card." },
      { "ru", "Отправить не удалось. Ваш текст остался в карте." },
      { "pt", "O envio não foi concluído. Seu texto continua na carta." },
      { "es", "No se pudo enviar. Su texto sigue en la carta." }, { "ar", "تعذر الإرسال. ما زال نصك في البطاقة." },
      { "fa", "ارسال انجام نشد. متن شما هنوز در کارت است." }, { "zh", "提交未成功。您的文字仍在卡片中。" }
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
        Articles = ArticlesTexts[lang],
        Propose = ProposeTexts[lang],
        Reason = ReasonTexts[lang],
        Send = SendTexts[lang],
        Cancel = CancelTexts[lang],
        Unchanged = UnchangedTexts[lang],
        ReasonMissing = ReasonMissingTexts[lang],
        Empty = EmptyTexts[lang],
        TooLong = TooLongTexts[lang],
        Already = AlreadyTexts[lang],
        Failed = FailedTexts[lang],
        NotFound = kind == "virtue" ? VirtueNotFoundTexts[lang] : FallacyNotFoundTexts[lang]
      };
    }
  }
}
