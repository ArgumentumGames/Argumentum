using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.Serialization;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading.Tasks;
using System.Xml.Serialization;
using Argumentum.AssetConverter.DatasetUpdater;
using Argumentum.AssetConverter.GSheetSync;
using Argumentum.AssetConverter.Dnn2sxc;
using Argumentum.AssetConverter.Entities;
using Argumentum.AssetConverter.Mindmapper;
using Argumentum.AssetConverter.Ontology;
using Argumentum.AssetConverter.Optimization;
using Argumentum.AssetConverter.PdfAuditor;
using Argumentum.AssetConverter.Tests;
using Spectre.Console;
using Spectre.Console.Json;

namespace Argumentum.AssetConverter
{
    public class AssetConverterConfig
    {
		/// <summary>
		/// #1132 — conversion statique du marqueur de langue posé sur les conteneurs de 1er niveau
		/// des gabarits de cartes (`class="… argu-lang-fr"`), réécrit en `argu-lang-&lt;langue&gt;`.
		/// Elle est répétée dans les 4 groupes de <see cref="LocalizationConfig.CardSetLocalizations"/>
		/// (Fallacies+Memo, Rules, Virtues, Scenarii) : un groupe ne voit que ses propres conversions.
		/// Propriété et non champ, pour que chaque groupe reçoive sa propre liste plutôt qu'une
		/// instance partagée que l'un d'eux pourrait muter au détriment des autres.
		/// </summary>
		private static (string sourceText, List<(string Language, string destText)> textConversions) ARGU_LANG_MARKER =>
			("argu-lang-fr", new List<(string Language, string destText)>(new []{
				("en", "argu-lang-en"), ("ru", "argu-lang-ru"), ("pt", "argu-lang-pt"), ("es", "argu-lang-es"),
				("ar", "argu-lang-ar"), ("fa", "argu-lang-fa"), ("zh", "argu-lang-zh")
			}));

		// #1132 — l'attribut lang, porté par les mêmes conteneurs que le marqueur ci-dessus.
		// Il ne sert pas au CSS livré ici (les règles sont ancrées sur la classe) : il renseigne
		// le NAVIGATEUR, qui s'en sert pour choisir ses fontes de repli, façonner les écritures
		// cursives et couper les mots — et les lecteurs d'écran, pour changer de voix. Idée reprise
		// de la PR #1138 de po-2024, qui l'avait vue avant moi.
		private static (string sourceText, List<(string Language, string destText)> textConversions) LANG_ATTRIBUTE =>
			("lang=\"fr\"", new List<(string Language, string destText)>(new []{
				("en", "lang=\"en\""), ("ru", "lang=\"ru\""), ("pt", "lang=\"pt\""), ("es", "lang=\"es\""),
				("ar", "lang=\"ar\""), ("fa", "lang=\"fa\""), ("zh", "lang=\"zh\"")
			}));

		//Debug Switch to configure default values
	// NOTE: SkipConfigFile=true car les tuples List<(string,string)> ne sont pas correctement sérialisés en JSON
	// Les Translations deviennent des {} vides après sérialisation/désérialisation
	    public bool SkipConfigFile { get; set; } = true;

	       [JsonConverter(typeof(JsonStringEnumConverter))]
	       public ConverterMode Mode { get; set; } = ConverterMode.WebBasedImageGeneration | ConverterMode.QuestPdfGeneration;

		public bool ForceDebugParams { get; set; }

		public bool ForceReleaseParams { get; set; }


		public string BaseTargetDirectoryName { get; set; } = @"Target\";

		public List<DataSetInfo> DataSets { get; set; } = new List<DataSetInfo>(new[]
		{
			new DataSetInfo()
			{
				Name = KnownDataSets.Rules,
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Rules/Argumentum%20Rules%20-%20Cards.csv",
				DebugFilePath = @"..\..\..\..\..\..\Cards\Rules\Argumentum Rules - Cards.csv",
				CsvType = typeof(Argumentum.AssetConverter.Entities.Rule)
			},
			new DataSetInfo()
			{
				Name = KnownDataSets.RulesPrintAndPlay,
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Rules/Argumentum%20Rules%20-%20Cards%20Print%20and%20Play.csv",
				DebugFilePath = @"..\..\..\..\..\..\Cards\Rules\Argumentum Rules - Cards Print and Play.csv",
				CsvType = typeof(Argumentum.AssetConverter.Entities.Rule)
			},
			new DataSetInfo()
			{
				Name = KnownDataSets.Scenarii,
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Scenarii/Argumentum%20Scenarii%20-%20Cards.csv",
				DebugFilePath = @"..\..\..\..\..\..\Cards\Scenarii\Argumentum Scenarii - Cards.csv",
				CsvType = typeof(Argumentum.AssetConverter.Entities.Scenario)
			},
			new DataSetInfo()
			{
				Name = KnownDataSets.FallaciesTaxonomy,
				CsvType = typeof(Fallacy),
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum%20Fallacies%20-%20Taxonomy.csv",
				DebugFilePath = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum Fallacies - Taxonomy.csv"
			},
			new DataSetInfo()
			{
				Name = KnownDataSets.VirtuesTaxonomy,
				CsvType = typeof(Virtue),
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum%20Virtues%20-%20Taxonomy.csv",
				DebugFilePath = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum Virtues - Taxonomy.csv"
			},
			new DataSetInfo()
			{
				Name = KnownDataSets.DnnUiStrings,
				CsvType = typeof(Argumentum.AssetConverter.Entities.DnnUiString),
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/docs/dnn-localization/dnn-ui-strings.csv",
				DebugFilePath = @"..\..\..\..\..\..\docs\dnn-localization\dnn-ui-strings.csv"
			},
			// T2 trial (issue #457, dispatch 10/10 c.6096790964 §3): witness entity 11392 prose
			// extract (Title + Text rows, guid 2538A3F0-…), derived from the committed app33 pivot.
			// CsvType intentionally omitted: DatasetUpdater reads raw headers (GetDictionaryFromCsv);
			// harvest/mindmap never consume this dataset (Mode-gated away in the updater run).
			// Volume pass swaps the path for the full prose worklist extract (#1847: ~107 rows).
			new DataSetInfo()
			{
				Name = KnownDataSets.DnnApp33Content,
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/docs/dnn-localization/release-validation/exports/DNN-Argumentum-export-app33-2026-10-09/pivots/content-trial-11392.csv",
				DebugFilePath = @"..\..\..\..\..\..\docs\dnn-localization\release-validation\exports\DNN-Argumentum-export-app33-2026-10-09\pivots\content-trial-11392.csv"
			},
			// T2 volume worklists (issue #457): derived from the same export by the committed
			// derivation script run of 12/10 — content 45 / link 20 / video 6 rows. Every
			// exclusion is auditable in the PR that added the files (7 demo entities per the
			// manifest markers, trial entity 2538A3F0-… graft-at-assembly, non-prose attribute
			// families). DatasetUpdater-only (raw CSV headers, no CsvType), same wiring as the
			// trial dataset above.
			new DataSetInfo()
			{
				Name = KnownDataSets.DnnApp33ContentVolume,
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/docs/dnn-localization/release-validation/exports/DNN-Argumentum-export-app33-2026-10-09/pivots/content-volume.csv",
				DebugFilePath = @"..\..\..\..\..\..\docs\dnn-localization\release-validation\exports\DNN-Argumentum-export-app33-2026-10-09\pivots\content-volume.csv"
			},
			new DataSetInfo()
			{
				Name = KnownDataSets.DnnApp33LinkVolume,
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/docs/dnn-localization/release-validation/exports/DNN-Argumentum-export-app33-2026-10-09/pivots/link-volume.csv",
				DebugFilePath = @"..\..\..\..\..\..\docs\dnn-localization\release-validation\exports\DNN-Argumentum-export-app33-2026-10-09\pivots\link-volume.csv"
			},
			new DataSetInfo()
			{
				Name = KnownDataSets.DnnApp33VideoVolume,
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/docs/dnn-localization/release-validation/exports/DNN-Argumentum-export-app33-2026-10-09/pivots/video-volume.csv",
				DebugFilePath = @"..\..\..\..\..\..\docs\dnn-localization\release-validation\exports\DNN-Argumentum-export-app33-2026-10-09\pivots\video-volume.csv"
			},
			// Owner's Rules 06 lot (#1502 c.6098939191): translation pivot of the 2 changed
			// bullets. DatasetUpdater-only (raw CSV headers, no CsvType). The committed pivot
			// is the read source; the updater writes to its sandbox TargetPath, never here.
			new DataSetInfo()
			{
				Name = KnownDataSets.Rules06LotPhrases,
				ReleaseFilePath = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/docs/translation/1502-rules06-owner-lot/pivot-rules06-phrases.csv",
				DebugFilePath = @"..\..\..\..\..\..\docs\translation\1502-rules06-owner-lot\pivot-rules06-phrases.csv"
			}
		});

		public LocalizationConfig LocalizationConfig { get; set; } = new LocalizationConfig()
		{
		Enabled = true,  // Enabled for multilingual generation (FR, EN, RU, PT)
			CardSetLocalizations = new List<CardSetLocalization>(new[]
			{
				// Fallacies: mappings aligned with real CSV columns and template placeholders.
				// Templates use {{text_fr}}, {{desc_fr}}, {{example_fr}}, {{Famille}}, {{Sous-Famille}}, {{Soussousfamille}}.
				// CSV exposes text_en/text_ru/text_pt, desc_en/desc_ru/desc_pt, example_en/example_ru/example_pt,
				// and Family/Subfamily/Subsubfamily (+ _ru / _pt suffixes, preserving CSV casing).
				new CardSetLocalization()
				{
					CardSetNames = new List<string>(new []
					{
						KnownCardSets.Fallacies,
						KnownCardSets.Fallacies2,
						KnownCardSets.Fallacies3,
						KnownCardSets.FallaciesPrintAndPlay,
						KnownCardSets.FallaciesWeb,
						KnownCardSets.FallaciesWebThumbnails,
						// Memo + MemoPrintAndPlay share FallaciesTaxonomy dataset and reuse the same {{text_fr}}, {{desc_fr}}, {{Famille}}, {{Sous-Famille}}, {{Soussousfamille}} placeholders.
						// Without entries here, MEMO pages on non-FR PDFs render FR content (#358).
						KnownCardSets.Memo,
						KnownCardSets.MemoPrintAndPlay,
						// #1141 — FallaciesPrintAndPlayLight reuses the SAME Face/Back templates as
						// FallaciesPrintAndPlay (Argumentum_Fallacies_Face_fr.json + _Back_fr.json,
						// verified token-by-token: {{text_fr}}/{{desc_fr}}/{{example_fr}}/{{Famille}}/
						// {{Sous-Famille}}/{{Soussousfamille}} + {{tagline_fr}} on the back). Orphan since
						// #645, its 7 non-FR renders shipped French content silently.
						KnownCardSets.FallaciesPrintAndPlayLight
					}),
					FrontFieldConversions = new List<(string sourceFieldName, List<(string Language, string destFieldName)> fieldConversions)>(new []{
						// Order: most specific first (Soussousfamille > Sous-Famille > Famille) to avoid partial-string collisions.
						("Soussousfamille", new List<(string Language, string destFieldName)>(new []{("en", "Subsubfamily"), ("ru", "Subsubfamily_ru"), ("pt", "Subsubfamily_pt"), ("es", "Subsubfamily_es"), ("ar", "Subsubfamily_ar"), ("fa", "Subsubfamily_fa"), ("zh", "Subsubfamily_zh") }) ),
						("Sous-Famille", new List<(string Language, string destFieldName)>(new []{("en", "Subfamily"), ("ru", "Subfamily_ru"), ("pt", "Subfamily_pt"), ("es", "Subfamily_es"), ("ar", "Subfamily_ar"), ("fa", "Subfamily_fa"), ("zh", "Subfamily_zh") }) ),
						("Famille", new List<(string Language, string destFieldName)>(new []{("en", "Family"), ("ru", "Family_ru"), ("pt", "Family_pt"), ("es", "Family_es"), ("ar", "Family_ar"), ("fa", "Family_fa"), ("zh", "Family_zh") }) ),
						("text_fr", new List<(string Language, string destFieldName)>(new []{("en", "text_en"), ("ru", "text_ru"), ("pt", "text_pt"), ("es", "text_es"), ("ar", "text_ar"), ("fa", "text_fa"), ("zh", "text_zh") }) ),
						("desc_fr", new List<(string Language, string destFieldName)>(new []{("en", "desc_en"), ("ru", "desc_ru"), ("pt", "desc_pt"), ("es", "desc_es"), ("ar", "desc_ar"), ("fa", "desc_fa"), ("zh", "desc_zh") }) ),
						("example_fr", new List<(string Language, string destFieldName)>(new []{("en", "example_en"), ("ru", "example_ru"), ("pt", "example_pt"), ("es", "example_es"), ("ar", "example_ar"), ("fa", "example_fa"), ("zh", "example_zh") }) ),
					}),
					BackFieldConversions = new List<(string sourceFieldName, List<(string Language, string destFieldName)> fieldConversions)>(new []{
						// Memo Back renders the SAME taxonomy display tokens as the Face ({{Famille}}/{{Sous-Famille}}/{{Soussousfamille}}) — #358/#435/#443 follow-up.
						// Without these the Back stayed FR in EN/RU/PT (only the subtitle localized via StaticConversions). Order: most specific first
						// (Soussousfamille > Sous-Famille > Famille) so "Famille}}" does not clobber the longer "Sous-Famille}}".
						// SAFE for the FR-invariant family selector: FormatField appends "}}" with NO space, so it matches {{Famille}} but NOT the
						// ifCond operand `Famille "=="` (space before "==") nor {{Famille_camelCase}} (CSS colour class). Grouping stays data-driven (8/8).
						("Soussousfamille", new List<(string Language, string destFieldName)>(new []{("en", "Subsubfamily"), ("ru", "Subsubfamily_ru"), ("pt", "Subsubfamily_pt"), ("es", "Subsubfamily_es"), ("ar", "Subsubfamily_ar"), ("fa", "Subsubfamily_fa"), ("zh", "Subsubfamily_zh") }) ),
						("Sous-Famille", new List<(string Language, string destFieldName)>(new []{("en", "Subfamily"), ("ru", "Subfamily_ru"), ("pt", "Subfamily_pt"), ("es", "Subfamily_es"), ("ar", "Subfamily_ar"), ("fa", "Subfamily_fa"), ("zh", "Subfamily_zh") }) ),
						("Famille", new List<(string Language, string destFieldName)>(new []{("en", "Family"), ("ru", "Family_ru"), ("pt", "Family_pt"), ("es", "Family_es"), ("ar", "Family_ar"), ("fa", "Family_fa"), ("zh", "Family_zh") }) ),
						("tagline_fr", new List<(string Language, string destFieldName)>(new []{("en", "tagline_en"), ("ru", "tagline_ru"), ("pt", "tagline_pt"), ("es", "tagline_es"), ("ar", "tagline_ar"), ("fa", "tagline_fa"), ("zh", "tagline_zh") }) ),
					}),
					// StaticConversions: handle hardcoded FR text in Memo templates that FrontFieldConversions
					// cannot reach (text not wrapped in {{}}). Safe for Fallacies templates (no-op if absent).
					StaticConversions = new List<(string sourceText, List<(string Language, string destText)> textConversions)>(new[]{
						// Memo Back/Face subtitle: hardcoded FR subtitle, not a {{variable}} (#358).
						// ⚠️ La clé doit rester VERBATIM celle du gabarit (garde FallaciesLocalizationTests
						// .AssertSubtitleLocalized, lockstep) : le gabarit porte l'apostrophe COURBE (#1562),
						// la clé aussi — une des deux qui bouge seule rend la conversion no-op et fait
						// retomber les 7 langues sur le FR, silencieusement.
						("L’art de ne jamais avoir tort", new List<(string Language, string destText)>(new []{
							("en", "The art of never being wrong"),
							("ru", "Искусство никогда не ошибаться"),
							("pt", "A arte de nunca estar errado"),
							("es", "El arte de nunca estar equivocado"),
							("ar", "فن أن لا تكون على خطأ"),
							("fa", "هنر اشتباه نکردن"),
							("zh", "永远不会错的艺术")
						}) ),
						// #1132 — marqueur de langue porté par les conteneurs de 1er niveau du mustache.
						// Les gabarits déclarent `class="… argu-lang-fr"` ; cette conversion le réécrit en
						// argu-lang-<langue>, ce qui active les règles .argu-lang-ar/fa/zh de la feuille
						// (police unique + letter-spacing neutre pour les écritures cursives).
						// Pourquoi ici et pas via FrontFieldConversions : celui-ci ne remplace que le motif
						// `<nom>}}` (FormatFieldToken), donc les JETONS mustache — jamais un attribut class.
						// C'est précisément l'erreur que corrige #1132 : les sélecteurs .desc_ar/.exemple_ar
						// livrés attendaient une traduction des noms de classe qui n'a jamais lieu.
						// Portée nulle sur en/ru/pt/es : aucune règle CSS ne cible leur marqueur.
						ARGU_LANG_MARKER,
						LANG_ATTRIBUTE,
					}),
				},
				new CardSetLocalization()
				{
					// Rules: template uses {{markdown Text}} and the CSV exposes all 8 language columns
					// (Text + Text_en/_ru/_pt/_es/_ar/_fa/_zh) — mapped below, so the markdown render is
					// exercised in every language, Rules-only among CardSets (#965 correction of a 4-column note).
					CardSetNames = new List<string>(new []
					{
						KnownCardSets.Rules,
						KnownCardSets.RulesPrintAndPlay,
						// #2548 — le P&P complet lit le MÊME CSV que le deck (15 règles, colonnes Text_<lang>) :
						// l'oublier ici rendrait les 15 règles en français dans les 7 autres langues (#1141),
						// et CardSetLocalizationCoverageTests refuse un CardSet orphelin.
						KnownCardSets.RulesPrintAndPlayFull,
					}),
					FrontFieldConversions = new List<(string sourceFieldName, List<(string Language, string destFieldName)> fieldConversions)>(new []{
						("Text", new List<(string Language, string destFieldName)>(new []{("en", "Text_en"), ("ru", "Text_ru"), ("pt", "Text_pt"), ("es", "Text_es"), ("ar", "Text_ar"), ("fa", "Text_fa"), ("zh", "Text_zh") }) ),
					}),
					// #134 (P24-118) — Rules-Print&Play and Rules-Print&Play-Full carry the FALLACIES deck
					// back (Argumentum_Fallacies_Back_fr.json, mustache {{tagline_fr}}, the #2045 decision
					// pinned by RulesPrintAndPlayBackContractTests). The Rules group had NO
					// BackFieldConversions, so every non-FR Rules P&P back rendered the FRENCH tagline —
					// same defect family as #1141 (Virtues, fixed by the block copied below). This entry is
					// that block, verbatim (l. 302-304).
					BackFieldConversions = new List<(string sourceFieldName, List<(string Language, string destFieldName)> fieldConversions)>(new []{
						("tagline_fr", new List<(string Language, string destFieldName)>(new []{("en", "tagline_en"), ("ru", "tagline_ru"), ("pt", "tagline_pt"), ("es", "tagline_es"), ("ar", "tagline_ar"), ("fa", "tagline_fa"), ("zh", "tagline_zh") }) ),
					}),
					// #1132 — cf ARGU_LANG_MARKER. Rules porte le marqueur sur 4 conteneurs (variantHeader,
					// texte, colorPalette, pageNumber), en guillemets simples dans ce gabarit.
					StaticConversions = new List<(string sourceText, List<(string Language, string destText)> textConversions)>(new[]{
						ARGU_LANG_MARKER,
						LANG_ATTRIBUTE,
						// #1537 p.2 — les 5 pieds de page de variantes (pseudo-elements `content:`) sont
						// DÉRIVÉS des lignes de couverture du CSV Rules (Rules_01/07/09/11/13, colonnes
						// Text_<lang>), verbatim : aucune traduction inventée. La casse d'affichage vient
						// du `text-transform: uppercase` porté par chacune des 5 règles (mesuré).
						// ⚠️ Apostrophe COURBE, comme la règle `content:` du gabarit Rules (#1562) et comme
						// l'intitulé fr du CSV (Rules_01 Text : « ## L’école des menteurs ») — les trois
						// surfaces portent le même libellé et doivent s'écrire pareil.
						("L’ÉCOLE DES MENTEURS", new List<(string Language, string destText)>(new []{("en", "The school of liars"), ("ru", "Школа лжецов"), ("pt", "A escola dos mentirosos"), ("es", "La escuela de los mentirosos"), ("ar", "مدرسة الكاذبين"), ("fa", "مدرسهٔ دروغ‌پردازان"), ("zh", "说谎者学校")}) ),
						("LE BINGO MIXOLOGIE ARGUMENTATIVE", new List<(string Language, string destText)>(new []{("en", "Argumentative mixology bingo"), ("ru", "Бинго аргументативной миксологии"), ("pt", "O Bingo de mixologia argumentativa"), ("es", "El bingo de la mixología argumentativa"), ("ar", "بينغو الخلط البلاغي الحِجاجي"), ("fa", "بینگوی میکسولوژی استدلالی"), ("zh", "论证调配宾果")}) ),
						("LE DERNIER BEAU PARLEUR", new List<(string Language, string destText)>(new []{("en", "The Last Smooth Talker"), ("ru", "Последний Софист"), ("pt", "O último boa-lábia"), ("es", "El último gran orador"), ("ar", "آخر متكلم بارع"), ("fa", "آخرین چرب‌زبان"), ("zh", "最后的能言善辩者")}) ),
						("LE MOULIN À BARATIN", new List<(string Language, string destText)>(new []{("en", "The Smooth-Talk Mill"), ("ru", "Мели, Емеля"), ("pt", "O moinho de embromação"), ("es", "El molino de la palabrería"), ("ar", "طاحونة الثرثرة"), ("fa", "آسیابِ چرب‌زبانی"), ("zh", "花言巧语磨坊")}) ),
						("LA PARLOTE COINCHÉE", new List<(string Language, string destText)>(new []{("en", "The Coinched Chat"), ("ru", "Косноязычное красноречие"), ("pt", "A conversa à sueca"), ("es", "La charla trabada"), ("ar", "الثرثرة المتعثرة"), ("fa", "زبان‌بازیِ گره‌خورده"), ("zh", "卡壳胡侃")}) ),
					}),
				},
				new CardSetLocalization()
				{
					// Virtues: CSV has fr/en/ru/pt at 100% coverage on title/description/remark (PRs #218, #236, #246, #290, #295 — April-May 2026).
					// Template placeholders use {{title_fr}}, {{description_fr}}, {{family_fr}}, {{subfamily_fr}}, {{subsubfamily_fr}}, {{remark_fr}}.
					// FrontFieldConversions below swap _fr → _en/_ru/_pt at runtime via LocalizationConfig.CardSetLocalizations.
					CardSetNames = new List<string>(new []
					{
						KnownCardSets.Virtues,
						// #1141 — VirtuesPrintAndPlayLight reuses the SAME Face template as Virtues
						// (Argumentum_Virtues_Face_fr.json, verified token-by-token: {{title_fr}}/
						// {{description_fr}}/{{remark_fr}}/{{family_fr}}/{{subfamily_fr}}/
						// {{subsubfamily_fr}}) and the FALLACIES back ({{tagline_fr}} — covered by the
						// BackFieldConversions added below). Orphan since #645.
						KnownCardSets.VirtuesPrintAndPlayLight,
					}),
					FrontFieldConversions = new List<(string sourceFieldName, List<(string Language, string destFieldName)> fieldConversions)>(new []{
						("title_fr", new List<(string Language, string destFieldName)>(new []{("en", "title_en"), ("ru", "title_ru"), ("pt", "title_pt"), ("es", "title_es"), ("ar", "title_ar"), ("fa", "title_fa"), ("zh", "title_zh") }) ),
						("description_fr", new List<(string Language, string destFieldName)>(new []{("en", "description_en"), ("ru", "description_ru"), ("pt", "description_pt"), ("es", "description_es"), ("ar", "description_ar"), ("fa", "description_fa"), ("zh", "description_zh") }) ),
						("remark_fr", new List<(string Language, string destFieldName)>(new []{("en", "remark_en"), ("ru", "remark_ru"), ("pt", "remark_pt"), ("es", "remark_es"), ("ar", "remark_ar"), ("fa", "remark_fa"), ("zh", "remark_zh") }) ),
						("family_fr", new List<(string Language, string destFieldName)>(new []{("en", "family_en"), ("ru", "family_ru"), ("pt", "family_pt"), ("es", "family_es"), ("ar", "family_ar"), ("fa", "family_fa"), ("zh", "family_zh") }) ),
						("subfamily_fr", new List<(string Language, string destFieldName)>(new []{("en", "subfamily_en"), ("ru", "subfamily_ru"), ("pt", "subfamily_pt"), ("es", "subfamily_es"), ("ar", "subfamily_ar"), ("fa", "subfamily_fa"), ("zh", "subfamily_zh") }) ),
						("subsubfamily_fr", new List<(string Language, string destFieldName)>(new []{("en", "subsubfamily_en"), ("ru", "subsubfamily_ru"), ("pt", "subsubfamily_pt"), ("es", "subsubfamily_es"), ("ar", "subsubfamily_ar"), ("fa", "subsubfamily_fa"), ("zh", "subsubfamily_zh") }) ),
					}),
					// #1141 — the Virtues deck reuses the FALLACIES back (WebBasedGeneratorConfig,
					// Argumentum_Fallacies_Back_fr.json, mustache {{tagline_fr}}). Without this block
					// the tagline conversion of #1130 exists only in the Fallacies group, so every
					// non-FR Virtues back rendered the FRENCH tagline (measured: 3 SHA/8 languages,
					// fr/en/es/pt/ru byte-identical to the FR back). Copied verbatim from group #1.
					BackFieldConversions = new List<(string sourceFieldName, List<(string Language, string destFieldName)> fieldConversions)>(new []{
						("tagline_fr", new List<(string Language, string destFieldName)>(new []{("en", "tagline_en"), ("ru", "tagline_ru"), ("pt", "tagline_pt"), ("es", "tagline_es"), ("ar", "tagline_ar"), ("fa", "tagline_fa"), ("zh", "tagline_zh") }) ),
					}),
					// #1132 — cf ARGU_LANG_MARKER.
					StaticConversions = new List<(string sourceText, List<(string Language, string destText)> textConversions)>(new[]{
						ARGU_LANG_MARKER,
						LANG_ATTRIBUTE,
					}),
				},
				new CardSetLocalization()
				{
					CardSetNames = new List<string>(new []
					{
						KnownCardSets.Scenarii,
						KnownCardSets.ScenariiPrintAndPlay,
						// #1141 — ScenariiPrintAndPlayFull reuses the SAME Face/Back templates as
						// ScenariiPrintAndPlay (Argumentum_Scenarii_Face_fr.json + _Back_fr.json,
						// verified token-by-token: {{catégorie}}/{{titre}}/{{contexte}}/{{enjeu}}/
						// {{piocheur}}/{{baratineur}}/{{suggestion}} + back {{rowset.[0].catégorie}}
						// covered by ExceptionPatterns). Orphan since #645: PokerCards_Print&Play_A4
						// shipped 100% French in 7 non-FR languages.
						KnownCardSets.ScenariiPrintAndPlayFull
					}),
					FrontFieldConversions = new List<(string sourceFieldName, List<(string Language, string destFieldName)> fieldConversions)>(new []{
						("catégorie", new List<(string Language, string destFieldName)>(new []{("en", "category"), ("ru", "category_ru"), ("pt", "category_pt"), ("es", "category_es"), ("ar", "category_ar"), ("fa", "category_fa"), ("zh", "category_zh") }) ),
						("titre", new List<(string Language, string destFieldName)>(new []{("en", "title"), ("ru", "title_ru"), ("pt", "title_pt"), ("es", "title_es"), ("ar", "title_ar"), ("fa", "title_fa"), ("zh", "title_zh") }) ),
						("contexte", new List<(string Language, string destFieldName)>(new []{("en", "context"), ("ru", "context_ru"), ("pt", "context_pt"), ("es", "context_es"), ("ar", "context_ar"), ("fa", "context_fa"), ("zh", "context_zh") }) ),
						("enjeu", new List<(string Language, string destFieldName)>(new []{("en", "issue"), ("ru", "issue_ru"), ("pt", "issue_pt"), ("es", "issue_es"), ("ar", "issue_ar"), ("fa", "issue_fa"), ("zh", "issue_zh") }) ),
						("piocheur", new List<(string Language, string destFieldName)>(new []{("en", "drawer"), ("ru", "drawer_ru"), ("pt", "drawer_pt"), ("es", "drawer_es"), ("ar", "drawer_ar"), ("fa", "drawer_fa"), ("zh", "drawer_zh") }) ),
						("baratineur", new List<(string Language, string destFieldName)>(new []{("en", "smoothTalker"), ("ru", "smoothTalker_ru"), ("pt", "smoothTalker_pt"), ("es", "smoothTalker_es"), ("ar", "smoothTalker_ar"), ("fa", "smoothTalker_fa"), ("zh", "smoothTalker_zh") }) ),
						("suggestion", new List<(string Language, string destFieldName)>(new []{("en", "suggestion_en"), ("ru", "suggestion_ru"), ("pt", "suggestion_pt"), ("es", "suggestion_es"), ("ar", "suggestion_ar"), ("fa", "suggestion_fa"), ("zh", "suggestion_zh") }) ),
					}),
					BackFieldConversions = new List<(string sourceFieldName, List<(string Language, string destFieldName)> fieldConversions)>(new []{
						("catégorie", new List<(string Language, string destFieldName)>(new []{("en", "category"), ("ru", "category_ru"), ("pt", "category_pt"), ("es", "category_es"), ("ar", "category_ar"), ("fa", "category_fa"), ("zh", "category_zh") }) ),
					}),
					ExceptionPatterns = new List<string>(new []
					{
						"{{rowset.[0].catégorie}}.jpg",
						"{{rowset.[0].catégorie}}.png"
					}),
					// #1132 — cf ARGU_LANG_MARKER.
					StaticConversions = new List<(string sourceText, List<(string Language, string destText)> textConversions)>(new[]{
						ARGU_LANG_MARKER,
						LANG_ATTRIBUTE,
					}),
				}
			}),
			MindMapLocalization = new List<DocumentLocalization>(new[]
			{
				// Fallacy text fields: FR property names → localized property names
				new DocumentLocalization(){
					TargetProperties = new List<string>(new []
					{
						nameof(FallacyMindMapDocumentConfig.TitleExpression),
						nameof(FallacyMindMapDocumentConfig.CardExpression),
						nameof(FallacyMindMapDocumentConfig.DescriptionExpression),
						nameof(FallacyMindMapDocumentConfig.ExampleExpression),
						nameof(FallacyMindMapDocumentConfig.LinkExpression),
					}),
					StaticConversions = new List<(string sourceText, List<(string Language, string destText)> textConversions)>(new[]{
						(nameof(Fallacy.TextFr), new List<(string Language, string destText)>(new []{("en", nameof(Fallacy.TextEn)), ("ru", nameof(Fallacy.TextRu)), ("pt", nameof(Fallacy.TextPt)), ("es", nameof(Fallacy.TextEs)), ("ar", nameof(Fallacy.TextAr)), ("fa", nameof(Fallacy.TextFa)), ("zh", nameof(Fallacy.TextZh))}) ),
						(nameof(Fallacy.DescFr), new List<(string Language, string destText)>(new []{("en", nameof(Fallacy.DescEn)), ("ru", nameof(Fallacy.DescRu)), ("pt", nameof(Fallacy.DescPt)), ("es", nameof(Fallacy.DescEs)), ("ar", nameof(Fallacy.DescAr)), ("fa", nameof(Fallacy.DescFa)), ("zh", nameof(Fallacy.DescZh))}) ),
						(nameof(Fallacy.ExampleFr), new List<(string Language, string destText)>(new []{("en", nameof(Fallacy.ExampleEn)), ("ru", nameof(Fallacy.Exampleru)), ("pt", nameof(Fallacy.ExamplePt)), ("es", nameof(Fallacy.ExampleEs)), ("ar", nameof(Fallacy.ExampleAr)), ("fa", nameof(Fallacy.ExampleFa)), ("zh", nameof(Fallacy.ExampleZh))}) ),
						("LinkFrFallback", new List<(string Language, string destText)>(new []{("en", "LinkEnFallback"), ("ru", "LinkRuFallback"), ("pt", "LinkPtFallback"), ("es", "LinkEsFallback"), ("ar", "LinkArFallback"), ("fa", "LinkFaFallback"), ("zh", "LinkZhFallback") }) ),
					}),
				},
				// Fallacy family hierarchy: FR names → localized names
				// Order: most specific first (Soussousfamille > SousFamille > Famille) to avoid partial matches
				new DocumentLocalization(){
					TargetProperties = new List<string>(new []
					{
						nameof(FallacyMindMapDocumentConfig.FamilleExpression),
						nameof(FallacyMindMapDocumentConfig.SousFamilleExpression),
						nameof(FallacyMindMapDocumentConfig.SoussousFamilleExpression),
					}),
					StaticConversions = new List<(string sourceText, List<(string Language, string destText)> textConversions)>(new[]{
						(nameof(Fallacy.Soussousfamille), new List<(string Language, string destText)>(new []{("en", nameof(Fallacy.SubsubfamilyEn)), ("ru", nameof(Fallacy.SubsubfamilyRu)), ("pt", nameof(Fallacy.SubsubfamilyPt)), ("es", nameof(Fallacy.SubsubfamilyEs)), ("ar", nameof(Fallacy.SubsubfamilyAr)), ("fa", nameof(Fallacy.SubsubfamilyFa)), ("zh", nameof(Fallacy.SubsubfamilyZh))}) ),
						(nameof(Fallacy.SousFamille), new List<(string Language, string destText)>(new []{("en", nameof(Fallacy.SubfamilyEn)), ("ru", nameof(Fallacy.SubfamilyRu)), ("pt", nameof(Fallacy.SubfamilyPt)), ("es", nameof(Fallacy.SubfamilyEs)), ("ar", nameof(Fallacy.SubfamilyAr)), ("fa", nameof(Fallacy.SubfamilyFa)), ("zh", nameof(Fallacy.SubfamilyZh))}) ),
						(nameof(Fallacy.Famille), new List<(string Language, string destText)>(new []{("en", nameof(Fallacy.FamilyEn)), ("ru", nameof(Fallacy.FamilyRu)), ("pt", nameof(Fallacy.FamilyPt)), ("es", nameof(Fallacy.FamilyEs)), ("ar", nameof(Fallacy.FamilyAr)), ("fa", nameof(Fallacy.FamilyFa)), ("zh", nameof(Fallacy.FamilyZh))}) ),
					}),
				},
				// Virtue text fields: FR property names → localized property names (#636 §2, #665).
				// Wired for all 8 languages (En/Ru/Pt/Es/Ar/Fa/Zh): data present in CSV (title_/description_*_ar/fa/zh)
				// and now mapped on the Virtue entity (properties + ClassMap .Optional() bindings, #665).
				new DocumentLocalization(){
					TargetProperties = new List<string>(new []
					{
						nameof(VirtueMindMapDocumentConfig.TitleExpression),
						nameof(VirtueMindMapDocumentConfig.DescriptionExpression),
						nameof(VirtueMindMapDocumentConfig.LinkExpression),
					}),
					StaticConversions = new List<(string sourceText, List<(string Language, string destText)> textConversions)>(new[]{
						(nameof(Virtue.TitleFr), new List<(string Language, string destText)>(new []{("en", nameof(Virtue.TitleEn)), ("ru", nameof(Virtue.TitleRu)), ("pt", nameof(Virtue.TitlePt)), ("es", nameof(Virtue.TitleEs)), ("ar", nameof(Virtue.TitleAr)), ("fa", nameof(Virtue.TitleFa)), ("zh", nameof(Virtue.TitleZh))}) ),
						(nameof(Virtue.DescriptionFr), new List<(string Language, string destText)>(new []{("en", nameof(Virtue.DescriptionEn)), ("ru", nameof(Virtue.DescriptionRu)), ("pt", nameof(Virtue.DescriptionPt)), ("es", nameof(Virtue.DescriptionEs)), ("ar", nameof(Virtue.DescriptionAr)), ("fa", nameof(Virtue.DescriptionFa)), ("zh", nameof(Virtue.DescriptionZh))}) ),
						("LinkFrFallback", new List<(string Language, string destText)>(new []{("en", "LinkEnFallback"), ("ru", "LinkRuFallback"), ("pt", "LinkPtFallback"), ("es", "LinkEsFallback"), ("ar", "LinkArFallback"), ("fa", "LinkFaFallback"), ("zh", "LinkZhFallback") }) ),
					}),
				},
				// Virtue family hierarchy: FR names → localized names.
				// Order: most specific first (Subsubfamily > Subfamily > Family) to avoid partial matches.
				new DocumentLocalization(){
					TargetProperties = new List<string>(new []
					{
						nameof(VirtueMindMapDocumentConfig.FamilleExpression),
						nameof(VirtueMindMapDocumentConfig.SousFamilleExpression),
						nameof(VirtueMindMapDocumentConfig.SoussousFamilleExpression),
					}),
					StaticConversions = new List<(string sourceText, List<(string Language, string destText)> textConversions)>(new[]{
						(nameof(Virtue.SubsubfamilyFr), new List<(string Language, string destText)>(new []{("en", nameof(Virtue.SubsubfamilyEn)), ("ru", nameof(Virtue.SubsubfamilyRu)), ("pt", nameof(Virtue.SubsubfamilyPt)), ("es", nameof(Virtue.SubsubfamilyEs)), ("ar", nameof(Virtue.SubsubfamilyAr)), ("fa", nameof(Virtue.SubsubfamilyFa)), ("zh", nameof(Virtue.SubsubfamilyZh))}) ),
						(nameof(Virtue.SubfamilyFr), new List<(string Language, string destText)>(new []{("en", nameof(Virtue.SubfamilyEn)), ("ru", nameof(Virtue.SubfamilyRu)), ("pt", nameof(Virtue.SubfamilyPt)), ("es", nameof(Virtue.SubfamilyEs)), ("ar", nameof(Virtue.SubfamilyAr)), ("fa", nameof(Virtue.SubfamilyFa)), ("zh", nameof(Virtue.SubfamilyZh))}) ),
						(nameof(Virtue.FamilyFr), new List<(string Language, string destText)>(new []{("en", nameof(Virtue.FamilyEn)), ("ru", nameof(Virtue.FamilyRu)), ("pt", nameof(Virtue.FamilyPt)), ("es", nameof(Virtue.FamilyEs)), ("ar", nameof(Virtue.FamilyAr)), ("fa", nameof(Virtue.FamilyFa)), ("zh", nameof(Virtue.FamilyZh))}) ),
					}),
				},
				// Document name: _fr. → _en./_ru./_pt.
				new DocumentLocalization(){
					TargetProperties = new List<string>(new []
					{
						nameof(DocumentConfig.DocumentName)
					}),
					StaticConversions = new List<(string sourceText, List<(string Language, string destText)> textConversions)>(new[]{
						("_fr.", new List<(string Language, string destText)>(new []{("en", "_en."), ("ru", "_ru."), ("pt", "_pt."), ("es", "_es."), ("ar", "_ar."), ("fa", "_fa."), ("zh", "_zh.") }) )
					}),
				}
			})
		};

		public BatchImageConverterConfig BatchImageConverterConfig { get; set; } = new BatchImageConverterConfig();


		public DatasetUpdaterRootConfig DatasetUpdaterRootConfig { get; set; } = new DatasetUpdaterRootConfig();

		public GSheetSyncRootConfig GSheetSyncRootConfig { get; set; } = new GSheetSyncRootConfig();


		public WebBasedGeneratorConfig WebBasedGeneratorConfig { get; set; } = new WebBasedGeneratorConfig();

		public FallacyMindMapCreatorConfig FallacyMindMapCreatorConfig { get; set; } = new FallacyMindMapCreatorConfig();
		public VirtueMindMapCreatorConfig VirtueMindMapCreatorConfig { get; set; } = new VirtueMindMapCreatorConfig();

		// FreeMindPath default stays empty (machine-specific — set via ARGUMENTUM_FREEMIND_PATH env var
		// or config, never hardcoded). See TryFreeMindSvgExportCore env-var fallback.
		// (#1614: FreeplanePath removed — never read; the GUI exporter only consumes FreeMindPath.)
		public string FreeMindPath { get; set; } = "";


		public Dnn2sxcConfig Dnn2sxcConfig { get; set; } = new Dnn2sxcConfig();

public OwlGeneratorConfig OwlGeneratorConfig { get; set; } = new OwlGeneratorConfig();

public VirtueOwlGeneratorConfig VirtueOwlGeneratorConfig { get; set; } = new VirtueOwlGeneratorConfig();

public TaxonomyValidatorConfig TaxonomyValidatorConfig { get; set; } = new TaxonomyValidatorConfig();

public OwlValidatorConfig OwlValidatorConfig { get; set; } = new OwlValidatorConfig();

public CardValidatorConfig CardValidatorConfig { get; set; } = new CardValidatorConfig();

public ContinuousValidationConfig ContinuousValidationConfig { get; set; } = new ContinuousValidationConfig();

public TranslationCoverageConfig TranslationCoverageConfig { get; set; } = new TranslationCoverageConfig();

public ParallelismOptimizerConfig ParallelismOptimizerConfig { get; set; } = new ParallelismOptimizerConfig();

public PdfAuditorConfig PdfAuditorConfig { get; set; } = new PdfAuditorConfig();

public string DocumentsDirectoryName { get; set; } = @"Documents\";



		public string HarvestDirectoryName { get; set; } = @"Harvest\";


		public string ImagesDirectoryName { get; set; } = @"Images\";

		public string GetDocumentDirectory(string language)
		{
			var toReturn = Path.Combine(GetBaseTargetDirectory(language), DocumentsDirectoryName);
			if (!Directory.Exists(toReturn))
			{
				Directory.CreateDirectory(toReturn);
			}

			return toReturn;
		}

		public string GetBaseTargetDirectory(string language)
		{
			var toReturn = Path.Combine(System.Environment.CurrentDirectory, BaseTargetDirectoryName);
			if (!Directory.Exists(toReturn))
			{
				Directory.CreateDirectory(toReturn);
			}
			if (!string.IsNullOrEmpty(language))
			{
				toReturn = Path.Combine(toReturn, $"{language}\\");
				if (!Directory.Exists(toReturn))
				{
					Directory.CreateDirectory(toReturn);
				}
			}

			return toReturn;
		}

		public bool OverwriteExistingDocs { get; set; } = true;

		/// <summary>
		/// Issue #28 (a): when true, harvested card images are written to distinct
		/// <c>front\</c> and <c>back\</c> sub-folders under each card-set image folder
		/// instead of sharing the same directory. Default <c>false</c> keeps the
		/// historical flat layout (faces suffixed <c>_face</c>, backs by their own name)
		/// for backward compatibility.
		/// </summary>
		public bool SeparateFrontBackFolders { get; set; } = false;

		/// <summary>
		/// Issue #28 (b): when true, the pipeline stops right after harvesting and
		/// image generation, before any PDF document is assembled. Lets callers
		/// produce the card images without paying the cost of PDF assembly, even when
		/// <see cref="ConverterMode.QuestPdfGeneration"/> is set. Default <c>false</c>.
		/// </summary>
		public bool StopBeforePdfGeneration { get; set; } = false;

		public bool OverwriteExistingHtmlMaps { get; set; }

		public bool EnableSVGPrompt { get; set; } = true;


		public bool AsynchronousPipeline { get; set; }




		public static AssetConverterConfig GetConfig(string path, out bool newConfig)
		{
			AssetConverterConfig toReturn;
			newConfig = false;
			if (!File.Exists(path))
			{
				toReturn = new AssetConverterConfig();
				var options = new JsonSerializerOptions { WriteIndented = true, Converters = { new JsonStringEnumConverter() } };
				var strNewConfig = System.Text.Json.JsonSerializer.Serialize(toReturn, options);

				File.WriteAllText(path, strNewConfig);
				newConfig = true;

				//Logger.LogJson(strNewConfig);
				Logger.LogSuccess($"Config file created: {path}");
			}

			var jsonString = File.ReadAllText(path);
			var serializerOptions = new JsonSerializerOptions
			{
				PropertyNameCaseInsensitive = true,
				Converters = { new JsonStringEnumConverter() }
			};
			toReturn = System.Text.Json.JsonSerializer.Deserialize<AssetConverterConfig>(jsonString, serializerOptions);

			var defaultConfig = new AssetConverterConfig();
			if (defaultConfig.SkipConfigFile)
			{
				Logger.Log($"Config file skipped by default: {path}");
				toReturn = defaultConfig;
			}
			else
			{
				Logger.Log($"Config loaded: {path}");
			}
			
			if (toReturn.WebBasedGeneratorConfig?.CardSets != null)
			{
				var cardSetNames = toReturn.WebBasedGeneratorConfig.CardSets.Select(cs => cs.Name);
				Logger.Log($"Loaded {cardSetNames.Count()} card sets: {string.Join(", ", cardSetNames)}");
			}

			return toReturn;
        }


        [IgnoreDataMember]
        [JsonIgnore]
        public bool UseDebugParams => (isInDebugMode || ForceDebugParams) && !ForceReleaseParams;


        [IgnoreDataMember]
        [JsonIgnore]
        public bool UseReleaseParams => (!isInDebugMode && !ForceDebugParams) || ForceReleaseParams;

#if DEBUG
		bool isInDebugMode = true;
#else
		bool isInDebugMode = false;
#endif

	    public async Task<bool> Apply()
	    {

		    List<Task> tasks = new List<Task>();


			if (Mode.HasFlag(ConverterMode.BatchImageProcessor))
		    {
			    if (AsynchronousPipeline)
			    {
				    tasks.Add(Task.Run(() => BatchImageConverterConfig.Apply()));
				}
			    else
			    {
				    await BatchImageConverterConfig.Apply();
			    }

			    

		    }

			if (Mode.HasFlag(ConverterMode.DatasetUpdater))
			{
				if (AsynchronousPipeline)
				{
					tasks.Add(Task.Run(() => DatasetUpdaterRootConfig.Apply(this)));
				}
				else
				{
					await DatasetUpdaterRootConfig.Apply(this);
				}


			}

			if (Mode.HasFlag(ConverterMode.WebBasedImageGeneration))
		    {
			    if (AsynchronousPipeline)
			    {
				    tasks.Add(Task.Run(() => WebBasedGeneratorConfig.Apply(this)));
			    }
			    else
			    {
				    await WebBasedGeneratorConfig.Apply(this);
			    }



			}
			if (Mode.HasFlag(ConverterMode.Mindmapper))
			{
				// #458 grain 4 (dispatch c.5975630522) — fenêtre de comptage du repli XSLT
				// pour CETTE passe mindmaps ; le résumé est émis après les deux créateurs.
				// #458 reprise (c.5977924514) — la fenêtre couvre aussi les exports SVG
				// manquants : la passe ÉCHOUE s'il en manque ([MINDMAP-PARTIAL]).
				FallacyMindMapDocumentConfig.ResetXsltFallbackSignals();
				if (AsynchronousPipeline)
				{
					var fallacyMapTask = Task.Run(() => FallacyMindMapCreatorConfig.Apply(this));
					var virtueMapTask = Task.Run(() => VirtueMindMapCreatorConfig.Apply(this));
					tasks.Add(fallacyMapTask);
					tasks.Add(virtueMapTask);
					// Résumé émis d'un seul point, après LES DEUX créateurs (compteurs
					// process-wide : un résumé par créateur s'entrelacerait ici), puis
					// verdict de passe : throw si un export attendu manque.
					tasks.Add(Task.Run(async () =>
					{
						await Task.WhenAll(fallacyMapTask, virtueMapTask);
						CompleteMindmapPass();
					}));
				}
				else
				{
					await FallacyMindMapCreatorConfig.Apply(this);
					await VirtueMindMapCreatorConfig.Apply(this);
					CompleteMindmapPass();
				}
			}


			if (Mode.HasFlag(ConverterMode.Dnn2sxc))
		    {
				if (AsynchronousPipeline)
				{
					tasks.Add(Task.Run(() => Dnn2sxcConfig.Apply()));
				}
				else
				{
					Dnn2sxcConfig.Apply();
				}

				
		    }

			if (Mode.HasFlag(ConverterMode.OwlGenerator))
			{
				if (AsynchronousPipeline)
				{
					tasks.Add(Task.Run(() => OwlGeneratorConfig.Apply(this)));
					tasks.Add(Task.Run(() => VirtueOwlGeneratorConfig.Apply(this)));
				}
				else
				{
					await OwlGeneratorConfig.Apply(this);
					await VirtueOwlGeneratorConfig.Apply(this);
				}
			}

			if (Mode.HasFlag(ConverterMode.TaxonomyValidator))
			{
				if (AsynchronousPipeline)
				{
					tasks.Add(Task.Run(() => TaxonomyValidatorConfig.Apply(this)));
				}
				else
				{
					await TaxonomyValidatorConfig.Apply(this);
				}
			}

			if (Mode.HasFlag(ConverterMode.OwlValidator))
			{
				if (AsynchronousPipeline)
				{
					tasks.Add(Task.Run(() => OwlValidatorConfig.Apply(this)));
				}
				else
				{
					await OwlValidatorConfig.Apply(this);
				}
			}

			if (Mode.HasFlag(ConverterMode.CardValidator))
			{
				if (AsynchronousPipeline)
				{
					tasks.Add(Task.Run(() => CardValidatorConfig.Apply(this)));
				}
				else
				{
					await CardValidatorConfig.Apply(this);
				}
			}

			if (Mode.HasFlag(ConverterMode.ContinuousValidator))
			{
				if (AsynchronousPipeline)
				{
					tasks.Add(Task.Run(() => ContinuousValidationConfig.Apply(this)));
				}
				else
				{
					await ContinuousValidationConfig.Apply(this);
				}
			}

			if (Mode.HasFlag(ConverterMode.TranslationCoverage))
			{
				if (AsynchronousPipeline)
				{
					tasks.Add(Task.Run(() => TranslationCoverageConfig.Apply(this)));
				}
				else
				{
					await TranslationCoverageConfig.Apply(this);
				}
			}

			if (Mode.HasFlag(ConverterMode.ParallelismOptimizer))
			{
				if (AsynchronousPipeline)
				{
					tasks.Add(Task.Run(() => ParallelismOptimizerConfig.Apply(this)));
				}
				else
				{
					await ParallelismOptimizerConfig.Apply(this);
				}
			}

			if (Mode.HasFlag(ConverterMode.PdfAuditor))
			{
				if (AsynchronousPipeline)
				{
					tasks.Add(Task.Run(() => PdfAuditorConfig.Apply(this)));
				}
				else
				{
					await PdfAuditorConfig.Apply(this);
				}
			}

			if (Mode.HasFlag(ConverterMode.GSheetSync))
			{
				await GSheetSyncRootConfig.Apply(this);
			}

			if (AsynchronousPipeline)
			{
				await Task.WhenAll(tasks);
			}

			// #632: Ghostscript CMYK+OutputIntent post-pass. Runs AFTER all other stages
			// (incl. PDF generation) so it operates on already-written PDFs — can be run
			// standalone on an existing bundle (Mode=PdfCmykPostProcess) without re-harvest.
			if (Mode.HasFlag(ConverterMode.PdfCmykPostProcess))
			{
				await global::Argumentum.AssetConverter.PdfCmykPostProcess.PdfCmykPostProcessConfig.Apply(this);
			}

			// Handling for None or unrecognized values
			if (Mode == ConverterMode.None)
		    {
				// Handle None case
				Logger.LogTitle($"No action was planned in the config file.");
			}

		    return true;
	    }

	   

		/// <summary>
		/// #458 grain 4 (dispatch c.5975630522) — résumé de FIN DE PASSE mindmaps : combien
		/// de fois le repli XSLT (voie morte #184) a été engagé, combien de SVG dégradés
		/// il a produits. Émis d'un seul point, après LES DEUX créateurs (les compteurs
		/// sont process-wide : un résumé par créateur s'entrelacerait en mode asynchrone).
		/// Niveau avertissement dès qu'un artefact dégradé est sorti — c'est ce résumé qui
		/// manquait quand la carte blanche est entrée dans #1740 (la porte d'arbre
		/// MindmapXsltFallbackGateTests de #1740 couvre l'arbre committé ; ceci, la passe).
		/// </summary>
		private static void LogMindmapXsltFallbackSummary()
		{
			var engagements = FallacyMindMapDocumentConfig.XsltFallbackEngagements;
			var artifacts = FallacyMindMapDocumentConfig.XsltFallbackArtifacts;
			var line = FallacyMindMapDocumentConfig.BuildXsltFallbackSummaryLine(engagements, artifacts);
			if (artifacts > 0)
			{
				Logger.LogWarning(line);
			}
			else
			{
				Logger.Log(line);
			}
		}

		/// <summary>
		/// #458 reprise (c.5977924514) — clôture de la passe mindmaps : les deux résumés
		/// (repli XSLT, exports manquants), puis <c>throw [MINDMAP-PARTIAL]</c> si un export
		/// attendu n'a pas produit de SVG — le même contrat que le <c>[HARVEST-PARTIAL]</c>
		/// de #613 : une passe incomplète ne sort pas verte. Appelé après LES DEUX créateurs.
		/// </summary>
		private static void CompleteMindmapPass()
		{
			LogMindmapXsltFallbackSummary();
			var missing = FallacyMindMapDocumentConfig.MissingSvgExports;
			var missingLine = FallacyMindMapDocumentConfig.BuildMissingSvgSummaryLine(missing.Count);
			if (missing.Count > 0)
			{
				Logger.LogWarning(missingLine);
			}
			else
			{
				Logger.Log(missingLine);
			}
			FallacyMindMapDocumentConfig.ThrowIfMissingSvgExports();
		}

	    public string GetHarvestDirectory(string language)
	    {
		    var toReturn = Path.Combine(GetBaseTargetDirectory(language), HarvestDirectoryName);
		    if (!Directory.Exists(toReturn))
		    {
			    Directory.CreateDirectory(toReturn);
		    }

		    return toReturn;
	    }

	    public string GetImagesDirectory(string language)
	    {
		    var toReturn = Path.Combine(GetBaseTargetDirectory(language), ImagesDirectoryName);
		    if (!Directory.Exists(toReturn))
		    {
			    Directory.CreateDirectory(toReturn);
		    }

		    return toReturn;
	    }

	}
}
