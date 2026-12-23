using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using Argumentum.AssetConverter.Tests.PdfAssembly;
using CsvHelper;
using CsvHelper.Configuration;
using FluentAssertions;
using Xunit;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// Garde du canon des 4 cartes de téléchargement (pool #458 E1, décision D1-(A)
	/// c.6436567243) : Tarot / Poker × complet / léger, Title / Description / LinkText
	/// × 8 langues, écrits dans le canon avant toute injection. Pas de Link : l'URL de
	/// l'asset se dérive de la prérelease #2025 après publication.
	/// Les valeurs sont DÉRIVÉES au moment du test, jamais recopiées ici : le registre
	/// de la carte P&P existante (6A24AE92) pour la description, le libellé du lien et
	/// le nom « Print and Play », la liste Matériel des règles (Rules_02) pour le nom du
	/// paquet. Trois régimes de description, déclarés explicitement : pour le fr — décision
	/// owner du 07/12/2026, deux jeux × deux PDF — la description du Tarot léger est le texte
	/// décidé, celle du Poker léger le même texte avec deux substitutions, et les deux cartes du
	/// jeu complet une phrase exacte, sans nombre de pages, qui dit l'absence de sélection
	/// (P24-103) quand le allégé dit la sienne ; pour les sept autres langues — P24-112 (#2472),
	/// traduction des six pages — la même forme, chaque langue déclarant ses deux phrases de
	/// paquet, ses deux phrases de pages, sa variante, sa sélection et sa phrase exacte de jeu
	/// complet (avant P24-112, la carte P&P courte, dont seule la variante changeait). Une langue
	/// hors de ces régimes échoue (« régime non déclaré »), et les trois cartes créées par P23-72
	/// doivent porter le canon à la lettre.
	/// </summary>
	public class DnnDownloadCardsCanonGuardTests
	{
		private const string CanonCsv = "docs/dnn-localization/download-cards-canon.csv";
		private const string RegistryCsv = "docs/dnn-localization/eav-content.csv";
		private const string RulesCsv = "Cards/Rules/Argumentum Rules - Cards.csv";
		private const string PrintAndPlayCard = "6A24AE92-8177-44EF-841B-6A7C41937597";
		private static readonly string[] Languages = { "fr", "en", "ru", "pt", "es", "ar", "fa", "zh" };
		private static readonly string[] Fields = { "Title", "Description", "LinkText" };

		private static readonly Dictionary<(string Deck, string Variant), string> Cards = new Dictionary<(string, string), string>
		{
			[("tarot", "full")] = "Tarot complet", [("tarot", "light")] = "Tarot léger",
			[("poker", "full")] = "Poker complet", [("poker", "light")] = "Poker léger",
		};

		// nom du paquet : présent tel quel dans la liste Matériel de Rules_02, et dans le titre
		private static readonly Dictionary<string, Dictionary<string, string>> DeckAnchor = new Dictionary<string, Dictionary<string, string>>
		{
			["tarot"] = new Dictionary<string, string>
			{
				["fr"] = "arguments fallacieux", ["en"] = "fallacy cards", ["ru"] = "с софизмами", ["pt"] = "argumentos falaciosos",
				["es"] = "argumento falaz", ["ar"] = "الحجج المغلوطة", ["fa"] = "استدلال‌های مغالطی", ["zh"] = "谬误论证牌",
			},
			["poker"] = new Dictionary<string, string>
			{
				["fr"] = "scénario", ["en"] = "scenario cards", ["ru"] = "со сценариями", ["pt"] = "cartas de cenário",
				["es"] = "cartas de escenario", ["ar"] = "بطاقات السيناريو", ["fa"] = "سناریو", ["zh"] = "情景卡牌",
			},
		};

		// la variante dans le titre (complète / allégée), forme du titre ; celle de la description est dans TranslatedLight
		private static readonly Dictionary<string, (string Full, string Light)> TitleVariant = new Dictionary<string, (string, string)>
		{
			["fr"] = ("complète", "allégée"), ["en"] = ("complete", "streamlined"), ["ru"] = ("полная", "упрощённая"),
			["pt"] = ("completa", "simplificada"), ["es"] = ("completa", "simplificada"), ["ar"] = ("كاملة", "مبسطة"),
			["fa"] = ("کامل", "ساده‌شده"), ["zh"] = ("完整版", "精简版"),
		};

		// le cadre du titre : seuls mots admis hors nom du paquet, nom « Print and Play » et variante (aucun slogan, E1)
		private static readonly Dictionary<string, string[]> TitleFrame = new Dictionary<string, string[]>
		{
			["fr"] = new[] { "Cartes", "d", "version" }, ["en"] = new[] { "version" }, ["ru"] = new[] { "Карты", "версия" },
			["pt"] = new[] { "Cartas", "de", "versão" }, ["es"] = new[] { "Cartas", "de", "versión" }, ["ar"] = new[] { "بطاقات", "نسخة" },
			["fa"] = new[] { "کارت", "های", "نسخه" }, ["zh"] = Array.Empty<string>(),
		};

		// guillemets du nom « Print and Play », selon la norme de chaque langue (pool #458, typographie P&P) : fr « » avec
		// insécables intérieures (U+00A0, convention de DnnLegalMentionsResxGuardTests), en / pt-BR / zh “ ”, ru / es / ar / fa « » sans espace
		private static readonly Dictionary<string, (string Open, string Close)> PrintAndPlayQuotes = new Dictionary<string, (string, string)>
		{
			["fr"] = ("«\u00a0", "\u00a0»"), ["en"] = ("“", "”"), ["ru"] = ("«", "»"), ["pt"] = ("“", "”"),
			["es"] = ("«", "»"), ["ar"] = ("«", "»"), ["fa"] = ("«", "»"), ["zh"] = ("“", "”"),
		};

		private static readonly string[] QuoteMarks = { "\"", "«", "»", "“", "”", "„", "‹", "›" };

		private static Regex QuotedName(string lang) =>
			new Regex(Regex.Escape(PrintAndPlayQuotes[lang].Open) + "(.+?)" + Regex.Escape(PrintAndPlayQuotes[lang].Close));

		// séparateurs du cadre : blanc, tiret long, apostrophe, ZWNJ et hamza suscrite de l'ezafe persan (ـهٔ)
		private static readonly Regex FrameToken = new Regex("[^\\s—’‌ٔ]+");

		// Langues 2..8 (P24-112, #2472) : régime TRADUIT, même forme que le régime fr. La carte P&P
		// (6A24AE92|Description) est la description du Tarot léger, verbatim ; le Poker léger le même
		// texte avec EXACTEMENT deux substitutions déclarées ici (phrase du paquet, phrase de pages) ;
		// les deux cartes du jeu complet portent une phrase exacte par langue, qui dit l'absence de
		// sélection et aucun nombre de pages. Avant P24-112 ces sept langues portaient la carte P&P
		// courte et seule la variante changeait.
		private sealed class TranslatedLightCard
		{
			public TranslatedLightCard(string deckTarot, string deckPoker, string pagesTarot, string pagesPoker,
				string lightVariant, string lightSelection, string fullDescription, string fullVariant, string fullAbsence)
			{
				DeckTarot = deckTarot; DeckPoker = deckPoker; PagesTarot = pagesTarot; PagesPoker = pagesPoker;
				LightVariant = lightVariant; LightSelection = lightSelection; FullDescription = fullDescription;
				FullVariant = fullVariant; FullAbsence = fullAbsence;
			}
			public string DeckTarot { get; }
			public string DeckPoker { get; }
			public string PagesTarot { get; }
			public string PagesPoker { get; }
			public string LightVariant { get; }
			public string LightSelection { get; }
			public string FullDescription { get; }
			public string FullVariant { get; }
			public string FullAbsence { get; }
		}

		private static readonly Dictionary<string, TranslatedLightCard> TranslatedLight = new Dictionary<string, TranslatedLightCard>
		{
			["en"] = new TranslatedLightCard(
				"deck of fallacy cards", "scenario card deck", "fourteen pages", "six pages",
				"streamlined version", "a selection of cards rather than the whole deck",
				"Before treating yourself to Argumentum, download and print the complete version: with no selection of cards, in Print and Play format.",
				"the complete version", "with no selection of cards"),
			["ru"] = new TranslatedLightCard(
				"колоды карт с софизмами", "колоды карт со сценариями", "на четырнадцати страницах", "на шести страницах",
				"упрощённая версия", "подборка карт, а не вся колода",
				"Прежде чем подарить себе Argumentum, скачайте и распечатайте полную версию: без отбора карт, в формате «Распечатай и играй».",
				"полную версию", "без отбора карт"),
			["pt"] = new TranslatedLightCard(
				"baralho de argumentos falaciosos", "baralho de cartas de cenário", "catorze páginas", "seis páginas",
				"versão simplificada", "uma seleção de cartas, não o baralho inteiro",
				"Antes de se presentear com Argumentum, baixe e imprima a versão completa: sem seleção de cartas, no formato Print and Play.",
				"a versão completa", "sem seleção de cartas"),
			["es"] = new TranslatedLightCard(
				"baraja de argumentos falaces", "baraja de cartas de escenario", "catorce páginas", "seis páginas",
				"versión simplificada", "una selección de cartas, no la baraja entera",
				"Antes de regalarte Argumentum, descarga e imprime la versión completa: sin selección de cartas, en formato Print and Play.",
				"la versión completa", "sin selección de cartas"),
			["ar"] = new TranslatedLightCard(
				"رزمة بطاقات الحجج المغلوطة", "رزمة بطاقات السيناريو", "أربع عشرة صفحة", "ست صفحات",
				"النسخة المبسطة", "مجموعة مختارة من البطاقات وليست الرزمة كاملة",
				"قبل أن تقتني Argumentum لنفسك، نزّل النسخة الكاملة واطبعها: من دون انتقاء البطاقات، بصيغة «اطبع والعب».",
				"النسخة الكاملة", "من دون انتقاء البطاقات"),
			["fa"] = new TranslatedLightCard(
				"دسته\u0654 کارت\u200cهای استدلال\u200cهای مغالطی", "دسته\u0654 کارت\u200cهای سناریو", "در چهارده صفحه", "در شش صفحه",
				"نسخه\u0654 ساده\u200cشده", "گزیده\u200cای از کارت\u200cها، نه کل دسته",
				"پیش از آنکه Argumentum را به خودتان هدیه بدهید، نسخه\u0654 کامل را دانلود و چاپ کنید: بدون گزینش کارت\u200cها، در قالب «چاپ کن و بازی کن».",
				"نسخه\u0654 کامل", "بدون گزینش کارت\u200cها"),
			["zh"] = new TranslatedLightCard(
				"谬误论证牌", "情景卡牌", "共十四页", "共六页",
				"精简版", "包含精选卡牌，而非整副牌",
				"在给自己买 Argumentum 之前，请下载并打印完整版：不筛选任何卡牌，采用“打印即玩”格式。",
				"完整版", "不筛选任何卡牌"),
		};

		// fr — régime PAR PDF (décision owner 07/12/2026 : deux jeux, allégé et complet, chacun en deux PDF).
		// Le texte décidé de la carte P&P (6A24AE92|Description) est la description du Tarot léger,
		// verbatim ; le Poker léger le réemploie avec EXACTEMENT deux substitutions, déclarées
		// ici ; les deux cartes du jeu complet portent une phrase exacte, qui dit l'absence de sélection
		// et AUCUN nombre de pages (celui du Tarot complet bouge avec la régénération P23-91). Les deux
		// phrases de pages sont liées à la dérivation (PdfDeckCountDerivation) par
		// Fr_Description_Page_Counts_Follow_The_Derivation.
		private const string FrLightVariant = "version allégée";
		private const string FrFullVariant = "la version complète";
		// P24-103 : le libellé ne promet pas plus que le PDF servi (le Tarot complet n'a pas encore
		// les règles des 4 variantes avant P23-91) — il dit l'absence de sélection, pas un contenu.
		private const string FrFullDescription = "Avant de vous offrir Argumentum, téléchargez et imprimez la version complète : sans sélection de cartes, au format Print and Play.";
		// la sélection, par opposition au paquet entier : ce qui définit le jeu allégé (owner, 07/12)
		private const string FrLightSelection = "une sélection de cartes, et non le paquet entier";
		// et son pendant : le complet n'en fait aucune (owner, 07/12)
		private const string FrFullAbsence = "sans sélection de cartes";

		private sealed class FrLightCard
		{
			public FrLightCard(string document, string deckPhrase, string pagesPhrase, int pages, string pagesWord)
			{
				Document = document; DeckPhrase = deckPhrase; PagesPhrase = pagesPhrase; Pages = pages; PagesWord = pagesWord;
			}
			public string Document { get; }
			public string DeckPhrase { get; }
			public string PagesPhrase { get; }
			public int Pages { get; }
			public string PagesWord { get; }
		}

		private static readonly Dictionary<string, FrLightCard> FrLight = new Dictionary<string, FrLightCard>
		{
			["tarot"] = new FrLightCard("Argumentum_TarotCards_Print&Play_Light_A4_fr.pdf",
				"du paquet des arguments fallacieux", "en quatorze pages", 14, "quatorze"),
			["poker"] = new FrLightCard("Argumentum_PokerCards_Print&Play_Light_A4_fr.pdf",
				"du paquet de cartes scénario", "en six pages", 6, "six"),
		};

		// les GUIDs des trois cartes créées par P23-72 : le canon ne vaut que s'il est le texte qu'elles portent
		private static readonly Dictionary<(string, string), string> RegistryGuid = new Dictionary<(string, string), string>
		{
			[("tarot", "full")] = "AA9754AF-86D8-4F5F-BEA9-C0DD6FCDBA4F",
			[("poker", "full")] = "494AB453-EC8B-4372-A6F7-A4A13A142153",
			[("poker", "light")] = "8BF57CB5-4AC3-4E21-902C-32700B3C66BC",
		};

		// toute forme d'adresse : schéma, www, chemin de portail DNN, fichier d'asset, release GitHub
		private static readonly string[] UrlShapes = { "://", @"\bwww\.", "/Portals/", @"\.(pdf|zip)\b", @"github\.com", "/releases/" };
		private static readonly Regex UrlLike = new Regex(string.Join("|", UrlShapes), RegexOptions.IgnoreCase);

		// une sonde par forme, qui ne porte QUE cette forme : une branche retirée du motif laisse sa sonde aveugle
		private static readonly string[] UrlProbes = { "ftp://host", "www.example.org", "/Portals/0/Images", "kit.pdf", "github.com/ArgumentumGames", "/releases/tag/v2" };

		private static string FullPath(string relative) => Path.Combine(TestRepoRoot.Find(), relative.Replace('/', Path.DirectorySeparatorChar));

		private static List<Dictionary<string, string>> ReadCsv(string relative, out string[] header)
		{
			var path = FullPath(relative);
			File.Exists(path).Should().BeTrue($"le fichier doit exister dans le checkout ({relative})");
			var config = new CsvConfiguration(CultureInfo.InvariantCulture) { MissingFieldFound = null, HeaderValidated = null };
			var rows = new List<Dictionary<string, string>>();
			using (var reader = new StreamReader(path))
			using (var csv = new CsvReader(reader, config))
			{
				csv.Read();
				csv.ReadHeader();
				header = csv.HeaderRecord ?? Array.Empty<string>();
				while (csv.Read())
				{
					var row = new Dictionary<string, string>(StringComparer.Ordinal);
					for (var i = 0; i < header.Length; i++) row[header[i]] = csv.GetField(i) ?? string.Empty;
					rows.Add(row);
				}
			}
			return rows;
		}

		private static List<Dictionary<string, string>> Canon() => ReadCsv(CanonCsv, out _);

		private static Dictionary<string, string> CanonRow(string key)
		{
			var matches = Canon().Where(r => r["key"] == key).ToList();
			matches.Should().HaveCount(1, $"la clé {key} doit figurer une fois dans le canon");
			return matches[0];
		}

		private static List<Dictionary<string, string>>? _registryRows;

		// une seule lecture du registre (1,1 Mo, 673 lignes) pour toute la classe : lectures pures seulement
		private static List<Dictionary<string, string>> RegistryRows() =>
			_registryRows ??= ReadCsv(RegistryCsv, out _);

		private static Dictionary<string, string> Registry(string field)
		{
			var key = $"{PrintAndPlayCard}|{field}";
			var matches = RegistryRows().Where(r => r["key"] == key).ToList();
			matches.Should().HaveCount(1, $"le registre doit porter {key}");
			return matches[0];
		}

		private static string Rules02(string lang)
		{
			var column = lang == "fr" ? "Text" : $"Text_{lang}";
			var matches = ReadCsv(RulesCsv, out _).Where(r => r["pk"] == "Rules_02").ToList();
			matches.Should().HaveCount(1, "la règle Rules_02 (liste Matériel) doit exister");
			matches[0].Should().ContainKey(column);
			return matches[0][column];
		}

		private static IEnumerable<string> ExpectedKeys() =>
			from card in Cards.Keys from field in Fields select $"dl.{card.Deck}.{card.Variant}.{field}";

		public static IEnumerable<object[]> LanguageCases() => Languages.Select(l => new object[] { l });

		public static IEnumerable<object[]> TranslatedCases() => TranslatedLight.Keys.Select(l => new object[] { l });

		[Fact]
		public void Header_Is_The_E1_Columns()
		{
			ReadCsv(CanonCsv, out var header);
			header.Should().Equal(new[] { "key", "card", "field" }.Concat(Languages).Concat(new[] { "notes" }),
				"colonnes de la décision E1 : key,card,field, les 8 langues, notes — et aucune colonne Link");
		}

		[Fact]
		public void Keys_Are_Exactly_The_12_E1_Keys()
		{
			var rows = Canon();
			rows.Select(r => r["key"]).Should().HaveCount(12).And.OnlyHaveUniqueItems()
				.And.BeEquivalentTo(ExpectedKeys(), "4 cartes × Title / Description / LinkText, rien d'autre");
			foreach (var row in rows)
			{
				var parts = row["key"].Split('.');
				row["card"].Should().Be(Cards[(parts[1], parts[2])], $"{row["key"]} : la colonne card nomme la carte de la clé");
				row["field"].Should().Be(parts[3], $"{row["key"]} : la colonne field est le dernier segment de la clé");
			}
		}

		[Fact]
		public void No_Url_Anywhere_In_The_File()
		{
			// auto-contrôle : chaque forme est vue seule (une sonde vue par deux branches masquerait le retrait de l'une)
			foreach (var probe in UrlProbes)
			{
				UrlLike.IsMatch(probe).Should().BeTrue($"le motif doit voir « {probe} »");
				UrlShapes.Count(s => Regex.IsMatch(probe, s, RegexOptions.IgnoreCase)).Should().Be(1, $"« {probe} » ne porte qu'une forme");
			}
			UrlLike.IsMatch(Registry("Link")["fr"]).Should().BeTrue("le motif doit voir le Link de la carte P&P");

			var text = File.ReadAllText(FullPath(CanonCsv));
			UrlLike.Matches(text).Select(m => m.Value).Should().BeEmpty("le Link se remplit après la publication #2025, jamais dans le canon");
		}

		[Fact]
		public void Every_Language_Cell_Is_Filled_And_Trimmed()
		{
			var rows = Canon();
			rows.Should().HaveCount(12);
			foreach (var row in rows)
				foreach (var lang in Languages)
				{
					row[lang].Should().NotBeNullOrWhiteSpace($"{row["key"]} [{lang}]");
					row[lang].Should().Be(row[lang].Trim(), $"{row["key"]} [{lang}] : aucun blanc en bordure");
				}
		}

		[Theory]
		[MemberData(nameof(LanguageCases))]
		public void LinkText_Is_The_PrintAndPlay_Card_LinkText(string lang)
		{
			var want = Registry("LinkText")[lang];
			want.Should().NotBeNullOrWhiteSpace($"le registre porte le libellé du lien [{lang}]");
			foreach (var card in Cards.Keys)
				CanonRow($"dl.{card.Deck}.{card.Variant}.LinkText")[lang].Should().Be(want, $"{card} [{lang}] : libellé de la carte P&P");
		}

		private static int CountOf(string haystack, string needle) => Regex.Matches(haystack, Regex.Escape(needle)).Count;

		// P24-138 : le message du compte « une fois », lisible aussi pour n = 0 — « une fois (« X »), 0 fois » se contredisait.
		private static string CountViolation(string lang, string rule, string needle, int count) =>
			count == 0
				? $"[{lang}] registre : {rule} (« {needle} ») : aucune occurrence"
				: $"[{lang}] registre : {rule} une fois (« {needle} »), {count} fois";

		private static Dictionary<string, string> LightDescriptions(string lang) => new Dictionary<string, string>
		{
			["tarot"] = CanonRow("dl.tarot.light.Description")[lang],
			["poker"] = CanonRow("dl.poker.light.Description")[lang],
		};

		private static Dictionary<string, string> FullDescriptions(string lang) => new Dictionary<string, string>
		{
			["tarot"] = CanonRow("dl.tarot.full.Description")[lang],
			["poker"] = CanonRow("dl.poker.full.Description")[lang],
		};

		private static Dictionary<string, string> RegistryGuidRows(string lang, string field)
		{
			var rows = RegistryRows();
			var byGuid = new Dictionary<string, string>(StringComparer.Ordinal);
			foreach (var entry in RegistryGuid)
			{
				var key = $"{entry.Value}|{field}";
				var matches = rows.Where(r => r["key"] == key).ToList();
				matches.Should().HaveCount(1, $"le registre doit porter {key}");
				byGuid[entry.Key.Item1 + "." + entry.Key.Item2] = matches[0][lang];
			}
			return byGuid;
		}

		private static int DerivePages(string documentName)
		{
			var config = new AssetConverterConfig();
			var doc = config.WebBasedGeneratorConfig.CardSetDocuments
				.FirstOrDefault(d => d.DocumentName == documentName && d.Enabled);
			doc.Should().NotBeNull($"document '{documentName}' doit exister et être activé dans la config");
			return PdfDeckCountDerivation.Derive(config, doc!, TestRepoRoot.Find()).ExpectedPages;
		}

		private static string FrCell(string guid, string field)
		{
			var key = $"{guid}|{field}";
			var matches = RegistryRows().Where(r => r["key"] == key).ToList();
			matches.Should().HaveCount(1, $"le registre doit porter {key}");
			return matches[0]["fr"];
		}

		// Typographie fr (grain P24-102) : vérificateur PUR (#1046), aucun accès disque. Il opère HORS BALISE —
		// le « : » d'un style= ou d'un href n'est pas du texte, l'apostrophe d'un attribut n'est pas une faute.
		// La règle est française : c'est l'appel qui choisit la langue, les sept autres ne la reçoivent jamais.
		internal static bool[] TagMask(string text)
		{
			var mask = new bool[text.Length];
			var inTag = false;
			var quote = '\0';
			for (var i = 0; i < text.Length; i++)
			{
				var ch = text[i];
				if (!inTag)
				{
					if (ch == '<')
					{
						inTag = true;
						quote = '\0';
						mask[i] = true;
					}
					continue;
				}
				mask[i] = true;
				if (quote != '\0')
				{
					if (ch == quote) quote = '\0';
				}
				else if (ch == '"' || ch == '\'') quote = ch;
				else if (ch == '>') inTag = false;
			}
			return mask;
		}

		// Contre-revue du 07/12 : le navigateur rend ces entités comme les guillemets, et le contrat 2495
		// (tools/2495-six-pages-fr-check.py, règle 7) les lit désormais comme tels. Même algorithme ici :
		// le masque de balise reste calculé sur le texte brut, seule la lecture des guillemets voit le rendu.
		private static readonly (string Form, char Rendered)[] EntityQuotes =
		{
			("&laquo;", '«'),
			("&#171;", '«'),
			("&raquo;", '»'),
			("&#187;", '»'),
		};

		/// <summary>Caractères rendus, avec la position brute de chacun (celle de l'entité pour un guillemet en entité).</summary>
		internal static (List<char> Chars, List<int> Positions) TypographyView(string text)
		{
			var chars = new List<char>(text.Length);
			var positions = new List<int>(text.Length);
			var i = 0;
			while (i < text.Length)
			{
				var matched = false;
				foreach (var (form, rendered) in EntityQuotes)
				{
					if (i + form.Length <= text.Length && string.CompareOrdinal(text, i, form, 0, form.Length) == 0)
					{
						chars.Add(rendered);
						positions.Add(i);
						i += form.Length;
						matched = true;
						break;
					}
				}
				if (matched) continue;
				chars.Add(text[i]);
				positions.Add(i);
				i++;
			}
			return (chars, positions);
		}

		// Règle 7 du contrat 2495, portée ici pour le canon : aucune apostrophe droite U+0027 dans le texte,
		// aucune espace simple devant ? ! : ;, aucune espace simple juste après « ou juste avant » — les
		// guillemets se lisent sur le RENDU (littéraux et formes en entité &laquo; &raquo; &#171; &#187;).
		internal static List<string> FrTypographyViolations(string subject, string text)
		{
			var violations = new List<string>();
			var rawMask = TagMask(text);
			var (chars, positions) = TypographyView(text);
			var mask = positions.Select(p => rawMask[p]).ToArray();
			for (var i = 0; i < chars.Count; i++)
			{
				if (mask[i]) continue;
				var ch = chars[i];
				if (ch == '\'')
					violations.Add($"{subject} : apostrophe droite U+0027 dans le texte (position {positions[i]})");
				else if (ch == ' ' && i + 1 < chars.Count && "?!:;".IndexOf(chars[i + 1]) >= 0 && !mask[i + 1])
					violations.Add($"{subject} : espace simple avant « {chars[i + 1]} » (position {positions[i]})");
				else if (ch == '«' && i + 1 < chars.Count && chars[i + 1] == ' ')
					violations.Add($"{subject} : espace simple après « (position {positions[i + 1]})");
				else if (ch == '»' && i > 0 && chars[i - 1] == ' ' && !mask[i - 1])
					violations.Add($"{subject} : espace simple avant » (position {positions[i - 1]})");
			}
			return violations;
		}

		// Vérificateur PUR (#1046) : aucun accès disque ; les théories lui passent les valeurs lues, les
		// témoins lui passent des copies mutées en mémoire. Une langue hors des régimes déclarés est
		// refusée (« régime non déclaré »), jamais laissée passer par un défaut muet.
		internal static List<string> DescriptionViolations(
			string lang, string registryDescription,
			IReadOnlyDictionary<string, string> lightDescriptions,
			IReadOnlyDictionary<string, string> fullDescriptions,
			IReadOnlyDictionary<string, int>? lightPages)
		{
			var violations = new List<string>();
			var decks = new[] { "tarot", "poker" };
			if (lang == "fr")
			{
				if (lightPages == null)
					violations.Add("[fr] régime par PDF : les pages dérivées du jeu allégé n'ont pas été fournies");
				// déclaration cohérente : chaque phrase de pages dit le nombre que la dérivation donne
				foreach (var card in FrLight)
				{
					var want = $"en {card.Value.PagesWord} pages";
					if (card.Value.PagesPhrase != want)
						violations.Add($"[fr] {card.Key} léger : la phrase déclarée ne dit pas son nombre (« {want} »)");
				}
				// la description du Tarot léger EST le texte décidé, verbatim
				if (lightDescriptions["tarot"] != registryDescription)
					violations.Add("[fr] tarot léger : la description doit être le texte du registre, verbatim");
				// P24-138 : comme les sept langues traduites, la variante et la sélection sont exigées UNE FOIS —
				// sous le seul Contains, une double occurrence resterait verte.
				var frVariantCount = CountOf(registryDescription, FrLightVariant);
				if (frVariantCount != 1)
					violations.Add(CountViolation("fr", "la description allégée doit parler de sa variante", FrLightVariant, frVariantCount));
				// P24-103 : le allégé dit ce qui le définit — une sélection de cartes, pas le paquet entier
				var frSelectionCount = CountOf(registryDescription, FrLightSelection);
				if (frSelectionCount != 1)
					violations.Add(CountViolation("fr", "le jeu allégé doit dire sa sélection de cartes", FrLightSelection, frSelectionCount));
				if (CountOf(registryDescription, FrLight["tarot"].DeckPhrase) != 1)
					violations.Add("[fr] registre : le paquet des arguments fallacieux doit être nommé une fois");
				if (CountOf(registryDescription, FrLight["tarot"].PagesPhrase) != 1)
					violations.Add("[fr] registre : la phrase de pages du Tarot doit figurer une fois");
				// le Poker léger : exactement deux substitutions, rien d'autre
				var swapped = registryDescription
					.Replace(FrLight["tarot"].DeckPhrase, FrLight["poker"].DeckPhrase)
					.Replace(FrLight["tarot"].PagesPhrase, FrLight["poker"].PagesPhrase);
				if (lightDescriptions["poker"] != swapped)
					violations.Add("[fr] poker léger : texte du registre avec exactement deux substitutions (paquet, pages)");
				if (!lightDescriptions["poker"].Contains(FrLightVariant))
					violations.Add($"[fr] poker léger : la description allégée doit parler de sa variante (« {FrLightVariant} »)");
				foreach (var deck in decks)
				{
					var other = deck == "tarot" ? "poker" : "tarot";
					if (lightDescriptions[deck].Contains(FrLight[other].DeckPhrase))
						violations.Add($"[fr] {deck} léger : nomme l'autre paquet (« {FrLight[other].DeckPhrase} »)");
					if (lightDescriptions[deck].Contains(FrLight[other].PagesPhrase))
						violations.Add($"[fr] {deck} léger : porte le nombre de pages de l'autre paquet (« {FrLight[other].PagesPhrase} »)");
					if (lightPages != null && (!lightPages.TryGetValue(deck, out var derived) || derived != FrLight[deck].Pages))
						violations.Add($"[fr] {deck} léger : la dérivation ne donne pas les {FrLight[deck].Pages} pages annoncées");
					// le jeu complet : description exacte (sans sélection de cartes), aucun nombre de pages, jamais « allégée »
					if (fullDescriptions[deck] != FrFullDescription)
						violations.Add($"[fr] {deck} complet : description exacte attendue, sans nombre de pages (« {FrFullDescription} »)");
					if (!fullDescriptions[deck].Contains(FrFullAbsence))
						violations.Add($"[fr] {deck} complet : doit dire l'absence de sélection de cartes (« {FrFullAbsence} »)");
					if (!fullDescriptions[deck].Contains(FrFullVariant))
						violations.Add($"[fr] {deck} complet : doit dire qu'il s'agit de la version complète (« {FrFullVariant} »)");
					if (fullDescriptions[deck].Contains("allégée"))
						violations.Add($"[fr] {deck} complet : ne doit pas se présenter comme allégé");
					if (Regex.IsMatch(fullDescriptions[deck], @"\d+\s*pages"))
						violations.Add($"[fr] {deck} complet : ne doit pas porter de nombre de pages");
				}
				return violations;
			}
			if (!TranslatedLight.TryGetValue(lang, out var tr))
			{
				violations.Add($"[{lang}] régime non déclaré : ni « fr » (par PDF) ni dans TranslatedLight");
				return violations;
			}
			// la description du Tarot léger EST le texte du registre, verbatim
			if (lightDescriptions["tarot"] != registryDescription)
				violations.Add($"[{lang}] tarot léger : la description doit être le texte du registre, verbatim");
			// P24-132 (P3 de #2639) : la variante et la sélection sont exigées UNE FOIS, comme le paquet et les pages —
			// l'ancien régime comptait la variante (« figure {n} fois, attendu une ») ; sous le seul Contains, une
			// double occurrence resterait verte. P24-138 : le compte est partagé avec le régime fr, et le message
			// pour n = 0 se lit (« aucune occurrence », plus « une fois … 0 fois »).
			var variantCount = CountOf(registryDescription, tr.LightVariant);
			if (variantCount != 1)
				violations.Add(CountViolation(lang, "la description allégée doit parler de sa variante", tr.LightVariant, variantCount));
			var selectionCount = CountOf(registryDescription, tr.LightSelection);
			if (selectionCount != 1)
				violations.Add(CountViolation(lang, "le jeu allégé doit dire sa sélection de cartes", tr.LightSelection, selectionCount));
			if (CountOf(registryDescription, tr.DeckTarot) != 1)
				violations.Add($"[{lang}] registre : la phrase du paquet des arguments fallacieux doit figurer une fois (« {tr.DeckTarot} »)");
			if (CountOf(registryDescription, tr.PagesTarot) != 1)
				violations.Add($"[{lang}] registre : la phrase de pages du Tarot doit figurer une fois (« {tr.PagesTarot} »)");
			// le Poker léger : exactement deux substitutions, rien d'autre
			var swappedLight = registryDescription
				.Replace(tr.DeckTarot, tr.DeckPoker)
				.Replace(tr.PagesTarot, tr.PagesPoker);
			if (lightDescriptions["poker"] != swappedLight)
				violations.Add($"[{lang}] poker léger : texte du registre avec exactement deux substitutions (paquet, pages)");
			if (!lightDescriptions["poker"].Contains(tr.LightVariant))
				violations.Add($"[{lang}] poker léger : la description allégée doit parler de sa variante (« {tr.LightVariant} »)");
			foreach (var deck in decks)
			{
				var other = deck == "tarot" ? "poker" : "tarot";
				var otherDeck = other == "tarot" ? tr.DeckTarot : tr.DeckPoker;
				var otherPages = other == "tarot" ? tr.PagesTarot : tr.PagesPoker;
				if (lightDescriptions[deck].Contains(otherDeck))
					violations.Add($"[{lang}] {deck} léger : nomme l'autre paquet (« {otherDeck} »)");
				if (lightDescriptions[deck].Contains(otherPages))
					violations.Add($"[{lang}] {deck} léger : porte le nombre de pages de l'autre paquet (« {otherPages} »)");
				// le jeu complet : description exacte, sans sélection de cartes, aucun nombre de pages, jamais « allégé »
				if (fullDescriptions[deck] != tr.FullDescription)
					violations.Add($"[{lang}] {deck} complet : description exacte attendue, sans nombre de pages (« {tr.FullDescription} »)");
				if (!fullDescriptions[deck].Contains(tr.FullAbsence))
					violations.Add($"[{lang}] {deck} complet : doit dire l'absence de sélection de cartes (« {tr.FullAbsence} »)");
				if (!fullDescriptions[deck].Contains(tr.FullVariant))
					violations.Add($"[{lang}] {deck} complet : doit dire qu'il s'agit de la version complète (« {tr.FullVariant} »)");
				if (fullDescriptions[deck].Contains(tr.LightVariant))
					violations.Add($"[{lang}] {deck} complet : ne doit pas se présenter comme allégé");
				if (fullDescriptions[deck].Contains(tr.PagesTarot) || fullDescriptions[deck].Contains(tr.PagesPoker))
					violations.Add($"[{lang}] {deck} complet : ne doit pas porter de nombre de pages");
			}
			return violations;
		}

		private static IReadOnlyDictionary<string, int>? DerivedLightPages(string lang)
		{
			if (lang != "fr") return null;
			return FrLight.ToDictionary(c => c.Key, c => DerivePages(c.Value.Document));
		}

		[Theory]
		[MemberData(nameof(LanguageCases))]
		public void Descriptions_Follow_The_Declared_Regime_Of_Their_Language(string lang)
		{
			var violations = DescriptionViolations(lang, Registry("Description")[lang],
				LightDescriptions(lang), FullDescriptions(lang), DerivedLightPages(lang));
			violations.Should().BeEmpty($"[{lang}] canon et registre conformes au régime déclaré");
		}

		[Fact]
		public void Description_Verifier_Sees_Its_In_Memory_Mutants()
		{
			// témoins rouges d'abord (#1046) : chaque mutation doit produire une violation nommée
			var registry = Registry("Description")["fr"];
			var light = LightDescriptions("fr");
			var full = FullDescriptions("fr");
			var pages = DerivedLightPages("fr")!;

			DescriptionViolations("fr", registry, light, full, pages).Should().BeEmpty("état sain : aucune violation");

			var woundedFull = new Dictionary<string, string>(full) { ["tarot"] = full["tarot"] + " " + FrLight["tarot"].PagesPhrase };
			DescriptionViolations("fr", registry, light, woundedFull, pages).Should()
				.Contain(v => v.Contains("complet") && v.Contains("pages"), "une carte complète qui annonce un nombre de pages est refusée");

			var woundedPoker = new Dictionary<string, string>(light) { ["poker"] = light["poker"].Replace(FrLight["poker"].PagesPhrase, FrLight["tarot"].PagesPhrase) };
			DescriptionViolations("fr", registry, woundedPoker, full, pages).Should()
				.Contain(v => v.Contains("poker léger") && v.Contains("l'autre paquet"), "le Poker léger qui reprend les pages du Tarot est refusé");

			var oneChar = new Dictionary<string, string>(light) { ["tarot"] = light["tarot"].Replace("essayer", "essayez") };
			DescriptionViolations("fr", registry, oneChar, full, pages).Should()
				.Contain(v => v.Contains("tarot léger") && v.Contains("verbatim"), "un texte modifié d'un caractère est refusé");

			var wrongPages = new Dictionary<string, int>(pages) { ["poker"] = 14 };
			DescriptionViolations("fr", registry, light, full, wrongPages).Should()
				.Contain(v => v.Contains("poker léger") && v.Contains("dérivation"), "une dérivation qui ne donne pas 6 pages est refusée");

			var lightVariantGone = new Dictionary<string, string>(light) { ["poker"] = light["poker"].Replace("version allégée", "version allégée ") };
			DescriptionViolations("fr", registry, lightVariantGone, full, pages).Should()
				.Contain(v => v.Contains("poker léger") && v.Contains("deux substitutions"), "toute retouche du Poker léger hors des deux substitutions est refusée");

			// P24-103 — la sélection, isolée : registre ET les deux descriptions allégées sont mutés
			// ensemble, donc le « verbatim » et les deux substitutions tiennent ; seule la règle qui
			// exige la sélection de cartes peut voir ce mutant.
			var plainRegistry = registry.Replace(FrLightSelection, "le paquet entier");
			var plainLight = new Dictionary<string, string>(light)
			{
				["tarot"] = plainRegistry,
				["poker"] = plainRegistry
					.Replace(FrLight["tarot"].DeckPhrase, FrLight["poker"].DeckPhrase)
					.Replace(FrLight["tarot"].PagesPhrase, FrLight["poker"].PagesPhrase),
			};
			var withoutSelection = DescriptionViolations("fr", plainRegistry, plainLight, full, pages);
			withoutSelection.Should().ContainSingle("le seul défaut est la sélection disparue")
				.Which.Should().Contain("le jeu allégé doit dire sa sélection de cartes").And.Contain("aucune occurrence").And.NotContain("0 fois");

			// P24-138 : le régime fr compte la variante et la sélection UNE FOIS, comme les sept langues traduites.
			// Double occurrence posée des deux côtés (registre ET les deux descriptions allégées), donc « verbatim »
			// et les deux substitutions tiennent : seule la règle du compte voit ces deux mutants.
			var variantTwiceFr = registry + " " + FrLightVariant;
			var variantTwiceFrLight = new Dictionary<string, string>(light)
			{
				["tarot"] = variantTwiceFr,
				["poker"] = variantTwiceFr
					.Replace(FrLight["tarot"].DeckPhrase, FrLight["poker"].DeckPhrase)
					.Replace(FrLight["tarot"].PagesPhrase, FrLight["poker"].PagesPhrase),
			};
			DescriptionViolations("fr", variantTwiceFr, variantTwiceFrLight, full, pages).Should()
				.ContainSingle("le seul défaut est la variante dite deux fois").Which.Should().Contain("sa variante").And.Contain(", 2 fois");
			var selectionTwiceFr = registry + " " + FrLightSelection;
			var selectionTwiceFrLight = new Dictionary<string, string>(light)
			{
				["tarot"] = selectionTwiceFr,
				["poker"] = selectionTwiceFr
					.Replace(FrLight["tarot"].DeckPhrase, FrLight["poker"].DeckPhrase)
					.Replace(FrLight["tarot"].PagesPhrase, FrLight["poker"].PagesPhrase),
			};
			DescriptionViolations("fr", selectionTwiceFr, selectionTwiceFrLight, full, pages).Should()
				.ContainSingle("le seul défaut est la sélection dite deux fois").Which.Should().Contain("sa sélection de cartes").And.Contain(", 2 fois");

			// et son pendant côté complet : la phrase exacte porte l'absence de sélection
			var fullWithoutAbsence = new Dictionary<string, string>(full)
			{
				["tarot"] = FrFullDescription.Replace(FrFullAbsence, "sans filtre"),
				["poker"] = FrFullDescription.Replace(FrFullAbsence, "sans filtre"),
			};
			DescriptionViolations("fr", registry, light, fullWithoutAbsence, pages).Should()
				.Contain(v => v.Contains("complet") && v.Contains("absence de sélection"),
					"un jeu complet qui ne dit pas l'absence de sélection est refusé");

			// régime traduit (P24-112) : l'état sain des sept langues, puis un témoin par règle
			foreach (var lang in TranslatedLight.Keys)
				DescriptionViolations(lang, Registry("Description")[lang], LightDescriptions(lang), FullDescriptions(lang), null)
					.Should().BeEmpty($"[{lang}] l'état sain du régime traduit ne produit aucune violation");
			var en = TranslatedLight["en"];
			var enRegistry = Registry("Description")["en"];
			var enLight = LightDescriptions("en");
			var enFull = FullDescriptions("en");
			var variantGoneEn = DescriptionViolations("en", enRegistry.Replace(en.LightVariant, "the streamlined variant"), enLight, enFull, null);
			variantGoneEn.Should().Contain(v => v.Contains("sa variante"), "une langue dont le texte ne parle plus de la variante est refusée");
			variantGoneEn.Should().Contain(v => v.Contains("aucune occurrence") && !v.Contains("0 fois"),
				"le message du compte pour n = 0 se lit : « aucune occurrence », jamais « une fois … 0 fois »");

			var oneCharEn = new Dictionary<string, string>(enLight) { ["tarot"] = enLight["tarot"].Replace("Want to try", "Want to test") };
			DescriptionViolations("en", enRegistry, oneCharEn, enFull, null).Should()
				.Contain(v => v.Contains("tarot léger") && v.Contains("verbatim"), "un texte modifié d'un caractère est refusé");

			// la sélection, isolée : registre ET les deux descriptions allégées sont mutés ensemble,
			// donc le « verbatim » et les deux substitutions tiennent ; seule la règle de la sélection voit ce mutant
			var plainEnRegistry = enRegistry.Replace(en.LightSelection, "the whole deck");
			var plainEnLight = new Dictionary<string, string>(enLight)
			{
				["tarot"] = plainEnRegistry,
				["poker"] = plainEnRegistry.Replace(en.DeckTarot, en.DeckPoker).Replace(en.PagesTarot, en.PagesPoker),
			};
			DescriptionViolations("en", plainEnRegistry, plainEnLight, enFull, null).Should().ContainSingle("le seul défaut est la sélection disparue")
				.Which.Should().Contain("le jeu allégé doit dire sa sélection de cartes").And.Contain("aucune occurrence").And.NotContain("0 fois");

			// P24-132 (P3 de #2639) : la variante et la sélection sont exigées UNE FOIS, comme le paquet et les pages.
			// Double occurrence posée DES DEUX CÔTÉS (registre ET les deux descriptions allégées), donc « verbatim » et
			// les deux substitutions tiennent : seule la règle du compte voit ces deux mutants.
			var variantTwice = enRegistry + " " + en.LightVariant;
			var variantTwiceLight = new Dictionary<string, string>(enLight)
			{
				["tarot"] = variantTwice,
				["poker"] = variantTwice.Replace(en.DeckTarot, en.DeckPoker).Replace(en.PagesTarot, en.PagesPoker),
			};
			DescriptionViolations("en", variantTwice, variantTwiceLight, enFull, null).Should()
				.ContainSingle("le seul défaut est la variante dite deux fois").Which.Should().Contain("sa variante").And.Contain(", 2 fois");
			var selectionTwice = enRegistry + " " + en.LightSelection;
			var selectionTwiceLight = new Dictionary<string, string>(enLight)
			{
				["tarot"] = selectionTwice,
				["poker"] = selectionTwice.Replace(en.DeckTarot, en.DeckPoker).Replace(en.PagesTarot, en.PagesPoker),
			};
			DescriptionViolations("en", selectionTwice, selectionTwiceLight, enFull, null).Should()
				.ContainSingle("le seul défaut est la sélection dite deux fois").Which.Should().Contain("sa sélection de cartes").And.Contain(", 2 fois");

			var woundedPokerEn = new Dictionary<string, string>(enLight) { ["poker"] = enLight["poker"].Replace(en.PagesPoker, en.PagesTarot) };
			DescriptionViolations("en", enRegistry, woundedPokerEn, enFull, null).Should()
				.Contain(v => v.Contains("poker léger") && v.Contains("l'autre paquet"), "le Poker léger qui reprend les pages du Tarot est refusé");

			var retouchedEn = new Dictionary<string, string>(enLight) { ["poker"] = enLight["poker"].Replace("print, cut", "print and cut") };
			DescriptionViolations("en", enRegistry, retouchedEn, enFull, null).Should()
				.Contain(v => v.Contains("poker léger") && v.Contains("deux substitutions"), "toute retouche du Poker léger hors des deux substitutions est refusée");

			var woundedFullEn = new Dictionary<string, string>(enFull) { ["tarot"] = enFull["tarot"] + " " + en.PagesTarot };
			DescriptionViolations("en", enRegistry, enLight, woundedFullEn, null).Should()
				.Contain(v => v.Contains("complet") && v.Contains("nombre de pages"), "une carte complète qui annonce un nombre de pages est refusée");

			var fullWithoutAbsenceEn = new Dictionary<string, string>(enFull) { ["tarot"] = en.FullDescription.Replace(en.FullAbsence, "no filter") };
			DescriptionViolations("en", enRegistry, enLight, fullWithoutAbsenceEn, null).Should()
				.Contain(v => v.Contains("complet") && v.Contains("absence de sélection"), "un jeu complet qui ne dit pas l'absence de sélection est refusé");

			var fullAsLightEn = new Dictionary<string, string>(enFull) { ["poker"] = enFull["poker"] + " " + en.LightVariant };
			DescriptionViolations("en", enRegistry, enLight, fullAsLightEn, null).Should()
				.Contain(v => v.Contains("complet") && v.Contains("ne doit pas se présenter comme allégé"), "un jeu complet qui se présente comme allégé est refusé");

			DescriptionViolations("it", enRegistry, enLight, enFull, null)
				.Should().Contain(v => v.Contains("régime non déclaré"), "une langue non déclarée est refusée, jamais laissée passer");
			DescriptionViolations("fr", registry, light, full, null)
				.Should().Contain(v => v.Contains("pages dérivées"), "le régime fr sans dérivation de pages est refusé");
		}

		// P24-138 : pour chacune des sept langues traduites, le compte de la variante vu par le vérificateur —
		// doublée (n = 2) : une violation unique qui dit « une fois … 2 fois » ; retirée (n = 0) : le compte dit
		// « aucune occurrence », jamais « 0 fois » (le poker léger, dérivé du registre muté, ajoute sa propre
		// violation « Contains » — le témoin du compte porte donc sur le message, pas sur un total de 1).
		[Theory]
		[MemberData(nameof(TranslatedCases))]
		public void Count_Violation_Message_Reads_For_Every_Translated_Language(string lang)
		{
			var tr = TranslatedLight[lang];
			var registry = Registry("Description")[lang];
			var light = LightDescriptions(lang);
			var full = FullDescriptions(lang);

			var twice = registry + " " + tr.LightVariant;
			var twiceLight = new Dictionary<string, string>(light)
			{
				["tarot"] = twice,
				["poker"] = twice.Replace(tr.DeckTarot, tr.DeckPoker).Replace(tr.PagesTarot, tr.PagesPoker),
			};
			DescriptionViolations(lang, twice, twiceLight, full, null).Should()
				.ContainSingle("le seul défaut est la variante dite deux fois").Which.Should().Contain("sa variante").And.Contain(", 2 fois");

			var gone = registry.Replace(tr.LightVariant, "« variante retirée »");
			var goneLight = new Dictionary<string, string>(light)
			{
				["tarot"] = gone,
				["poker"] = gone.Replace(tr.DeckTarot, tr.DeckPoker).Replace(tr.PagesTarot, tr.PagesPoker),
			};
			DescriptionViolations(lang, gone, goneLight, full, null).Should()
				.Contain(v => v.Contains("sa variante") && v.Contains("aucune occurrence") && !v.Contains("0 fois"),
					$"[{lang}] le message du compte pour n = 0 se lit : « aucune occurrence », jamais « une fois … 0 fois »");
		}

		[Fact]
		public void Fr_Description_Page_Counts_Follow_The_Derivation()
		{
			// les nombres écrits en toutes lettres (« quatorze », « six ») sont ceux que la chaîne config → CSV →
			// template donne pour les DEUX documents Light : une dérive de la dérivation fait rougir ici avant toute
			// régénération, et le texte ne peut pas annoncer un nombre que le PDF ne fait pas.
			foreach (var card in FrLight)
			{
				var derived = DerivePages(card.Value.Document);
				derived.Should().Be(card.Value.Pages, $"{card.Key} léger : la dérivation et la phrase de pages disent le même nombre");
				CanonRow($"dl.{card.Key}.light.Description")["fr"].Should()
					.Contain(card.Value.PagesPhrase, $"{card.Key} léger : la description porte le nombre dérivé");
			}
			FrLight["tarot"].Pages.Should().NotBe(FrLight["poker"].Pages, "témoin : les deux jeux légers ne font pas le même nombre de pages");
			FrFullDescription.Should().NotMatchRegex(@"\d+\s*pages", "le jeu complet ne porte aucun nombre de pages (il bouge avec la régénération P23-91)");
		}

		[Fact]
		public void Fr_Typography_Holds_On_The_Four_Download_Cards_And_The_Canon()
		{
			// les 4 cartes de téléchargement : la carte P&P du registre et les 3 cartes de P23-72, tout le fr
			var violations = new List<string>();
			foreach (var guid in new[] { PrintAndPlayCard }.Concat(RegistryGuid.Values))
				foreach (var field in Fields)
					violations.AddRange(FrTypographyViolations($"{guid}|{field}", FrCell(guid, field)));
			foreach (var row in Canon())
				violations.AddRange(FrTypographyViolations($"canon {row["key"]}", row["fr"]));
			violations.Should().BeEmpty("fr : apostrophe typographique, insécable devant ? ! : ; et dans « » (grain P24-102)");
		}

		[Fact]
		public void Fr_Typography_Verifier_Sees_Its_In_Memory_Mutants()
		{
			var registry = Registry("Description")["fr"];
			var canon = CanonRow("dl.tarot.light.Description")["fr"];
			canon.Should().Be(registry, "le Tarot léger porte le texte du registre, verbatim");
			FrTypographyViolations("registre", registry).Should().BeEmpty("état sain : aucune violation");
			FrTypographyViolations("canon", canon).Should().BeEmpty("état sain : aucune violation");

			// témoin 1 : une apostrophe droite remise DES DEUX CÔTÉS. L'égalité registre ↔ canon reste vraie ;
			// seule la règle de typographie la voit — c'est elle, pas l'égalité, qui tient ce point.
			var at = registry.IndexOf('’');
			at.Should().BeGreaterThan(0, "le texte porte au moins une apostrophe typographique");
			var straightRegistry = registry.Remove(at, 1).Insert(at, "'");
			var straightCanon = canon.Remove(at, 1).Insert(at, "'");
			straightCanon.Should().Be(straightRegistry, "même faute des deux côtés : l'égalité ne voit rien");
			FrTypographyViolations("registre", straightRegistry).Should().ContainSingle(v => v.Contains("U+0027"));
			FrTypographyViolations("canon", straightCanon).Should().ContainSingle(v => v.Contains("U+0027"));

			// témoin 2 : une espace simple remise devant deux-points
			var colon = canon.IndexOf(" :");
			colon.Should().BeGreaterThan(0, "le texte porte au moins une insécable devant deux-points");
			var looseColon = canon.Remove(colon, 1).Insert(colon, " ");
			FrTypographyViolations("canon", looseColon).Should()
				.ContainSingle(v => v.Contains("espace simple avant « : »"));

			// témoin 3 : les guillemets du titre, espace simple à l'intérieur (insécables écrites en
			// échappement, lisibles à la relecture — note de contre-revue du 07/12)
			var title = CanonRow("dl.tarot.light.Title")["fr"];
			FrTypographyViolations("titre", title).Should().BeEmpty("état sain : insécables intérieures aux guillemets");
			FrTypographyViolations("titre", title.Replace("«\u00a0", "« ")).Should()
				.ContainSingle(v => v.Contains("espace simple après «"));
			FrTypographyViolations("titre", title.Replace("\u00a0»", " »")).Should()
				.ContainSingle(v => v.Contains("espace simple avant »"));

			// témoin 4 (contre-revue du 07/12) : le RENDU — les guillemets en entité comptent comme « et ».
			// Mesure qui a motivé le correctif : la cellule 8A8636A4|Text portait « &laquo; presque &raquo; »
			// et la lecture brute n'y voyait aucune faute ; le contrat restait vert sur une cellule qui ne
			// tenait pas sa propre règle.
			const string entityCompliant = "arguments &laquo;\u00a0presque\u00a0&raquo; bons";
			FrTypographyViolations("entité", entityCompliant).Should().BeEmpty("état sain : insécables en entité");
			FrTypographyViolations("entité", entityCompliant.Replace("&laquo;\u00a0", "&laquo; ")).Should()
				.ContainSingle(v => v.Contains("espace simple après «"));
			FrTypographyViolations("entité", entityCompliant.Replace("\u00a0&raquo;", " &raquo;")).Should()
				.ContainSingle(v => v.Contains("espace simple avant »"));
			FrTypographyViolations("entité", "arguments &#171;\u00a0presque\u00a0&#187; bons").Should()
				.BeEmpty("l'autre forme d'entité se lit aussi");
			FrTypographyViolations("entité", "arguments &#171; presque&#187; bons").Should()
				.ContainSingle(v => v.Contains("espace simple après «"), "la forme numérique compte comme un guillemet");
			// une entité DANS UN ATTRIBUT ne doit pas créer de frontière de balise : masquée, elle n'est pas un guillemet
			FrTypographyViolations("entité", "<a title=\"&laquo; x\">texte</a>").Should()
				.BeEmpty("une entité d'attribut reste dans la balise");

			// la règle est française : les autres langues ne la reçoivent pas (une apostrophe droite y est légitime)
			FrTypographyViolations("en", "the deck's rules").Should().ContainSingle(v => v.Contains("U+0027"),
				"le vérificateur voit la forme : c'est l'appel qui choisit la langue");
		}

		[Fact]
		public void Regimes_Are_Fully_Declared()
		{
			var declared = TranslatedLight.Keys.Concat(new[] { "fr" }).ToList();
			declared.Should().OnlyHaveUniqueItems("aucune langue ne relève des deux régimes à la fois");
			declared.Should().BeEquivalentTo(Languages, "chaque langue a exactement un régime déclaré");
		}

		[Theory]
		[MemberData(nameof(LanguageCases))]
		public void The_Three_P23_72_Cards_Mirror_The_Canon(string lang)
		{
			// le canon n'est la source que s'il est le texte que portent les trois entités créées par P23-72 :
			// W2-59 les pose depuis eav-content.csv, donc une divergence ici poserait un texte que le canon ignore
			foreach (var field in Fields)
			{
				var rows = RegistryGuidRows(lang, field);
				foreach (var entry in RegistryGuid)
				{
					var canonical = CanonRow($"dl.{entry.Key.Item1}.{entry.Key.Item2}.{field}")[lang];
					rows[entry.Key.Item1 + "." + entry.Key.Item2].Should()
						.Be(canonical, $"{entry.Key.Item1} {entry.Key.Item2} [{lang}] {field} : le registre doit porter le canon");
				}
			}
		}

		[Theory]
		[MemberData(nameof(LanguageCases))]
		public void Title_Names_Its_Deck_Its_Variant_And_Print_And_Play(string lang)
		{
			var rules = Rules02(lang);
			var ppName = Regex.Match(Registry("Title")[lang], "[\"«“].+?[\"»”]");
			ppName.Success.Should().BeTrue($"le titre P&P du registre [{lang}] cite le nom « Print and Play » entre guillemets");

			var titles = new List<string>();
			foreach (var card in Cards.Keys)
			{
				var title = CanonRow($"dl.{card.Deck}.{card.Variant}.Title")[lang];
				titles.Add(title);
				var other = card.Deck == "tarot" ? "poker" : "tarot";
				// à la casse près : le titre ouvre sur une capitale, la liste Matériel non
				rules.Should().ContainEquivalentOf(DeckAnchor[card.Deck][lang], $"[{lang}] le nom du paquet {card.Deck} vient de la liste Matériel des règles");
				title.Should().ContainEquivalentOf(DeckAnchor[card.Deck][lang], $"{card} [{lang}] : nomme son paquet")
					.And.NotContainEquivalentOf(DeckAnchor[other][lang], $"{card} [{lang}] : ne nomme pas l'autre paquet")
					.And.Contain(ppName.Value, $"{card} [{lang}] : nom « Print and Play » du registre");
				var (fullWord, lightWord) = TitleVariant[lang];
				var variantWord = card.Variant == "full" ? fullWord : lightWord;
				if (card.Variant == "full") title.Should().Contain(fullWord).And.NotContain(lightWord, $"{card} [{lang}] : version complète");
				else title.Should().Contain(lightWord).And.NotContain(fullWord, $"{card} [{lang}] : version allégée");

				var residue = Regex.Replace(title, Regex.Escape(DeckAnchor[card.Deck][lang]), " ", RegexOptions.IgnoreCase)
					.Replace(ppName.Value, " ").Replace(variantWord, " ");
				FrameToken.Matches(residue).Select(m => m.Value).Where(w => !TitleFrame[lang].Contains(w))
					.Should().BeEmpty($"{card} [{lang}] : rien d'autre que paquet, « Print and Play » et variante (« {title} »)");
			}
			titles.Should().OnlyHaveUniqueItems($"[{lang}] quatre titres distincts");
		}

		[Fact]
		public void PrintAndPlay_Fr_Quote_Witness()
		{
			// témoin : en fr, seules les insécables intérieures passent ; espaces pleines et absence d'espace sont refusées
			QuotedName("fr").IsMatch("Version «\u00a0Print and Play\u00a0»").Should().BeTrue("témoin fr : insécables intérieures acceptées");
			QuotedName("fr").IsMatch("Version « Print and Play »").Should().BeFalse("témoin fr : espaces pleines refusées");
			QuotedName("fr").IsMatch("Version «Print and Play»").Should().BeFalse("témoin fr : guillemets sans espace refusés");
		}

		// le registre est la source : le titre P&P y porte les guillemets de sa langue, le canon les hérite tels quels
		[Theory]
		[MemberData(nameof(LanguageCases))]
		public void PrintAndPlay_Name_Takes_The_Language_Quotes(string lang)
		{
			var title = Registry("Title")[lang];
			title.Should().NotContain("\"", $"[{lang}] titre P&P du registre : guillemets typographiques, jamais droits");
			var names = QuotedName(lang).Matches(title);
			names.Count.Should().Be(1, $"[{lang}] le titre P&P du registre cite le nom entre les guillemets de sa langue (« {title} »)");
			var inner = names[0].Groups[1].Value;
			inner.Should().Be(inner.Trim(), $"[{lang}] aucun blanc de plus à l'intérieur des guillemets (« {title} »)");
			inner.Should().NotContainAny(QuoteMarks, $"[{lang}] un seul jeu de guillemets autour du nom");
			title.Replace(names[0].Value, " ").Should().NotContainAny(QuoteMarks, $"[{lang}] aucun autre guillemet dans le titre P&P (« {title} »)");

			foreach (var row in Canon())
			{
				row[lang].Should().NotContain("\"", $"{row["key"]} [{lang}] : guillemets typographiques, jamais droits");
				if (row["field"] == "Title")
					row[lang].Should().Contain(names[0].Value, $"{row["key"]} [{lang}] : nom « Print and Play » du registre, mêmes guillemets");
			}
		}

		[Fact]
		public void Arabic_And_Persian_Letters_Are_Their_Own()
		{
			foreach (var row in Canon())
			{
				row["fa"].Should().NotContainAny(new[] { "ي", "ك", "ى" }, $"{row["key"]} fa : ی/ک persans, jamais ي/ك/ى arabes");
				row["ar"].Should().NotContainAny(new[] { "ی", "ک" }, $"{row["key"]} ar : ي/ك arabes, jamais ی/ک persans");
			}
		}
	}
}
