using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Runtime.Serialization;
using System.Text.Json.Serialization;
using System.Threading.Tasks;
using Argumentum.AssetConverter.Entities;
using Argumentum.AssetConverter.Mindmapper;
using ImageMagick;

namespace Argumentum.AssetConverter
{





    public class WebBasedGeneratorConfig
	{

		

		public bool ShowInfoLogs { get; set; } = true;

		public bool HeadLessBrowser { get; set; }



		public bool EnableParallelism { get; set; } = true;

		public int MaxDegreeOfParallelismCardpen { get; set; } = 3;

		public int MaxDegreeOfParallelismCardpenTranslations { get; set; } = 2;

		/// <summary>
		/// Issue #613: when true (default), a card set whose harvest fails (e.g. a large set
		/// timing out under high parallelism) is logged and skipped so the remaining sets still
		/// harvest and persist to disk; a single aggregate error is raised at the end of the run
		/// listing every failed set. A re-run then skips the good harvests (cache) and only
		/// re-collects the missing ones. When false, the first failure aborts the whole harvest
		/// (legacy behavior).
		/// </summary>
		public bool ContinueOnHarvestSetFailure { get; set; } = true;

		/// <summary>
		/// Issue #613 (Option C — retry serial): after the parallel harvest loop drains, each
		/// failed set (collected in the <c>failedSets</c> bag by <c>ContinueOnHarvestSetFailure</c>)
		/// is re-attempted this many times <b>serially</b> (degree=1, no contention) with a
		/// backoff between attempts. A large set that timed out under high parallelism often
		/// succeeds when it has the Playwright/CardPen resources to itself. 0 disables the retry
		/// pass (failed sets go straight to the aggregate error, #614 behavior). Default 1.
		/// </summary>
		public int HarvestSetRetryAttempts { get; set; } = 1;

		/// <summary>
		/// Backoff in seconds between serial retry attempts of a failed harvest set (issue #613).
		/// Generous default (30s): the root cause is usually CardPen JS still rendering under
		/// prior memory/CPU pressure, so an immediate retry would likely re-fail. 0 = no wait.
		/// </summary>
		public int HarvestSetRetryBackoffSeconds { get; set; } = 30;

		public int MaxDegreeOfParallelismImages { get; set; } = 3;

		public int MaxDegreeOfParallelismImageTranslations { get; set; } = 2;

		public int MaxDegreeOfParallelismDocuments { get; set; } = 4;

		


	

		



		public string ReleaseCardpenUrl { get; set; } = @"https://argumentumgames.github.io/Argumentum/index.html";
		public string LocalCardpenUrl { get; set; } = @"https://argumentum.myia.io/index.html";



		public bool UseLocalCardpen { get; set; } = true;



		[IgnoreDataMember]
		[JsonIgnore]
		public string CardpenUrl => UseLocalCardpen ? LocalCardpenUrl : ReleaseCardpenUrl;

		

		

		//private string GetSimpleTypeName(Type objType)
		//{
		//	return $"{objType.FullName}, {objType.Assembly.GetName().Name}";
		//}


		public List<CardSetConfig> CardSets { get; set; } = new List<CardSetConfig>(
			new[]
			{
				new CardSetConfig(){
					Name = KnownCardSets.Rules,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.Rules,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Rules/Argumentum_Rules_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Rules\Argumentum_Rules_fr.json",
						SkipDataUpdate = false,
						Dpi = 300
					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.Fallacies,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "carte",
						CsvFilterValues = new List<string>(new []
						{
							"1",
							"2"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Face_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Face_fr.json",
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.None,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Back_fr.json",
						Dpi = 300
					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.Virtues,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.VirtuesTaxonomy,
						CsvFilterField = "card",
						CsvFilterValues = new List<string>(new []
						{
							"1",
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Virtues_Face_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Virtues_Face_fr.json",
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.None,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Back_fr.json",
						Dpi = 300
					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.Scenarii,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.Scenarii,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Scenarii/Argumentum_Scenarii_Face_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Scenarii\Argumentum_Scenarii_Face_fr.json",
						Dpi = 300
						// RowsetNb non défini → utilise rscount=1 du template JSON (1 ligne CSV par carte)
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.Scenarii,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Scenarii/Argumentum_Scenarii_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Scenarii\Argumentum_Scenarii_Back_fr.json",
						RowsetNb = 14,  // Requis car template utilise {{rowset.[0].catégorie}}
						Dpi = 300
					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.Fallacies2,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "carte",
						CsvFilterValues = new List<string>(new []
						{
							"1",
							"2"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Face_2_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Face_2_fr.json",
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.None,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Back_fr.json",
						Dpi = 300
					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.Fallacies3,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "carte",
						CsvFilterValues = new List<string>(new []
						{
							"1",
							"2"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Face_3_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Face_3_fr.json",
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.None,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Back_fr.json",
						Dpi = 300
					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.RulesPrintAndPlay,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.RulesPrintAndPlay,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Rules/Argumentum_Rules_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Rules\Argumentum_Rules_fr.json",
						SkipDataUpdate = false,
						Dpi = 300
					},
					// Decision (i), pool #458 (28/10/2026): the two Tarot Print&Play documents opened on a
					// deliberately blank back page for the Rules chunk (#1536 emits a back page per chunk
					// to preserve duplex pairing), because this CardSet declared no back at all.
					// Measured before the gesture, not assumed (pixel MAE against the source PNGs, render
					// at 300 dpi): the Rules have NO back anywhere. The printed Tarot emits them face-only
					// - pages 1..15 of a 379-page document - and the deck's only back is the Fallacies one
					// (Fallacies/card_001.png, MAE 0.8 against pages 30 and 32, same sha256). So there is no
					// "Rules back" to copy: giving the Print&Play Rules a back means giving them THE DECK's
					// back, declared explicitly here.
					// #138 removed this back because the old code handed the Rules an arbitrary one. That
					// arbitrary path is ResolveCardBack's fallback, and it is only reachable with SEVERAL
					// backs in the per-card-set dictionary (ImageFileGenerator builds that dictionary inside
					// the CardSet loop). The Fallacies back template yields exactly one back image, so the
					// Count == 1 branch returns it unconditionally for every face - deterministic, no
					// substring match, no fallback. RulesPrintAndPlayBackContractTests pins both halves.
					// Page counts do not move: the blank back page already exists, it simply gets inked.
					// Scoped to Print&Play on purpose - the printed Tarot stays 379 pages, Rules face-only.
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.None,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Back_fr.json",
						Dpi = 300
					},
				},
				// #2548 (décision owner 07/12/2026) — le jeu Print&Play COMPLET porte les 15 règles du
				// deck imprimeur (jeu de base + 4 variantes), là où `RulesPrintAndPlay` n'en porte que 6.
				// CardSet distinct, et non réutilisation de `Rules` : la config est globale par nom, et
				// le Tarot IMPRIMÉ déclare `Rules` SANS dos (379 pages, règles recto seul — Fact 2 de
				// RulesPrintAndPlayBackContractTests), alors que le Print&Play reçoit LE dos du deck
				// (décision (i) #2045). Même gabarit, même moteur : seule la SOURCE change.
				new CardSetConfig(){
					Name =KnownCardSets.RulesPrintAndPlayFull,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.Rules,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Rules/Argumentum_Rules_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Rules\Argumentum_Rules_fr.json",
						SkipDataUpdate = false,
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.None,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Back_fr.json",
						Dpi = 300
					},
				},
				new CardSetConfig(){
					Name =KnownCardSets.FallaciesPrintAndPlay,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "carte",
						CsvFilterValues = new List<string>(new []
						{
							"1",
							"2"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Face_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Face_fr.json",
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.None,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Back_fr.json",
						Dpi = 300
					}
				},
				// #645 — Light P&P: same proven Fallacies P&P config, but the historical "print_and_play=1" sample (~35 cards) instead of all real cards (carte 1/2 = 175, post-#1288).
				new CardSetConfig(){
					Name =KnownCardSets.FallaciesPrintAndPlayLight,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "print_and_play",
						CsvFilterValues = new List<string>(new []
						{
							"1"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Face_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Face_fr.json",
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.None,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Back_fr.json",
						Dpi = 300
					}
				},
				// #645 (Virtues subset) — Light P&P: same proven Virtues config, filtered to the historical "families overview" sample (print_and_play=1 -> 24 cards rendered: root + 7 family heads + 16 sub-heads — NOT 8, see PdfDeckCountContractTests). #1501: retiré du document Tarot Light, capacité conservée.
				new CardSetConfig(){
					Name =KnownCardSets.VirtuesPrintAndPlayLight,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.VirtuesTaxonomy,
						CsvFilterField = "print_and_play",
						CsvFilterValues = new List<string>(new []
						{
							"1",
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Virtues_Face_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Virtues_Face_fr.json",
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.None,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Back_fr.json",
						Dpi = 300
					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.Memo,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "carte",
						CsvFilterValues = new List<string>(new []
						{
							"1",
							"2"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Memo/Argumentum_Memo_Face_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Memo\Argumentum_Memo_Face_fr.json",
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "carte",
						CsvFilterValues = new List<string>(new []
						{
							"1",
							"2"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Memo/Argumentum_Memo_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Memo\Argumentum_Memo_Back_fr.json",
						Dpi = 300
					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.ScenariiPrintAndPlay,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.Scenarii,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Scenarii/Argumentum_Scenarii_Face_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Scenarii\Argumentum_Scenarii_Face_fr.json",
						CsvFilterField = "print_and_play",
						CsvFilterValues = new List<string>(new []
						{
							"1"
						}),
						RowsetNb = 0,
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.Scenarii,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Scenarii/Argumentum_Scenarii_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Scenarii\Argumentum_Scenarii_Back_fr.json",
						RowsetNb = 14,  // Requis car template utilise {{rowset.[0].catégorie}}
						Dpi = 300
					}
				},
				// #645 — Standard P&P: same proven Scenarii P&P config, but ALL 167 scenarii (no print_and_play filter) instead of the 27-card demo sample.
				new CardSetConfig(){
					Name =KnownCardSets.ScenariiPrintAndPlayFull,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.Scenarii,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Scenarii/Argumentum_Scenarii_Face_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Scenarii\Argumentum_Scenarii_Face_fr.json",
						RowsetNb = 0,
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.Scenarii,
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Scenarii/Argumentum_Scenarii_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Scenarii\Argumentum_Scenarii_Back_fr.json",
						RowsetNb = 14,  // Requis car template utilise {{rowset.[0].catégorie}}
						Dpi = 300
					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.MemoPrintAndPlay,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "carte",
						CsvFilterValues = new List<string>(new []
						{
							"1",
							"2"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Memo/Argumentum_Memo_Face_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Memo\Argumentum_Memo_Face_fr.json",
						Dpi = 300
					},
					BackCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "carte",
						CsvFilterValues = new List<string>(new []
						{
							"1",
							"2"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Memo/Argumentum_Memo_Back_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Memo\Argumentum_Memo_Back_fr.json",
						Dpi = 300
					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.FallaciesWeb,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "carte",
						CsvFilterValues = new List<string>(new []
						{
							"1",
							"2"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Face_Web_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Face_Web_fr.json",
						Dpi = 400

					}
				},
				new CardSetConfig(){
					Name =KnownCardSets.FallaciesWebThumbnails,
					FaceCardSetInfo = new CardSetInfo()
					{
						DataSet = KnownDataSets.FallaciesTaxonomy,
						CsvFilterField = "carte",
						CsvFilterValues = new List<string>(new []
						{
							"1",
							"2"
						}),
						JsonFilePathRelease = "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Argumentum_Fallacies_Face_Web_fr.json",
						JsonFilePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Argumentum_Fallacies_Face_Web_fr.json",
						Dpi = 72
					}
				},
			});


		public List<CardSetDocumentConfig> CardSetDocuments { get; set; } = new List<CardSetDocumentConfig>(
			new[]
			{
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_TarotCards_fr.pdf",
					Enabled = true,
					Translations = new List<(string sourceLang, string destLang)>(new []
					{
						("fr","en"),
						("fr", "ru"),
						("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
					}),
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.Rules,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.Memo,
							NbCopies = 7,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.Fallacies,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						}
					}),
				},
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_TarotCards_Virtues_fr.pdf",
					Enabled = true,
					Translations = new List<(string sourceLang, string destLang)>(new []
					{
						("fr","en"),
						("fr", "ru"),
						("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
					}),
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.Virtues,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						}
					}),
				},
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_PokerCards_fr.pdf",
					Enabled = true, // Verified and activated
					Translations = new List<(string sourceLang, string destLang)>(new []
					{
						("fr","en"),
						("fr", "ru"),
						("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
					}),
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.Scenarii,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 88.9m,  // Standard poker: 3.5" = 88.9mm
								WidthMM = 63.5m,   // Standard poker: 2.5" = 63.5mm (was 58mm - incorrect)
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 88.9m,  // Standard poker: 3.5" = 88.9mm
								WidthMM = 63.5m,   // Standard poker: 2.5" = 63.5mm (was 58mm - incorrect)
							}
						}
					}),
				},
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_TarotCards_Print&Play_A4_fr.pdf",
					Enabled = true,
				Translations = new List<(string sourceLang, string destLang)>(new []
				{
					("fr","en"),
					("fr", "ru"),
					("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
				}),

					DocumentFormat = CardDocumentFormat.PrintAndPlay,
					PageSize = "A4",
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.RulesPrintAndPlayFull,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.FallaciesPrintAndPlay,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.Virtues,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.MemoPrintAndPlay,
							NbCopies = 7,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
					}),
				},
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_PokerCards_Print&Play_A4_fr.pdf",
					Enabled = true,
				Translations = new List<(string sourceLang, string destLang)>(new []
				{
					("fr","en"),
					("fr", "ru"),
					("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
				}),

					DocumentFormat = CardDocumentFormat.PrintAndPlay,
					PageSize = "A4",
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							// #645 — Standard P&P Poker = all 167 scenarii (free digital game), was the 27-card demo sample.
							CardSetName = KnownCardSets.ScenariiPrintAndPlayFull,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 88.9m,  // Standard poker: 3.5" = 88.9mm
								WidthMM = 63.5m,   // Standard poker: 2.5" = 63.5mm (was 58mm - incorrect)
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 88.9m,  // Standard poker: 3.5" = 88.9mm
								WidthMM = 63.5m,   // Standard poker: 2.5" = 63.5mm (was 58mm - incorrect)
							}
						}
					}),
				},
				// #645 — Print&Play LIGHT variants (historical Feb-2022 sample: print_and_play=1). Standard docs above carry ALL cards (free digital game).
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_TarotCards_Print&Play_Light_A4_fr.pdf",
					Enabled = true,
					Translations = new List<(string sourceLang, string destLang)>(new []
					{
						("fr", "en"),
						("fr", "ru"),
						("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
					}),

					DocumentFormat = CardDocumentFormat.PrintAndPlay,
					PageSize = "A4",
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.RulesPrintAndPlay,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
						new DocumentCardSet()
						{
							// #645 Light = historical print_and_play=1 sample (~35 fallacy cards)
							CardSetName = KnownCardSets.FallaciesPrintAndPlayLight,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
						// #1501 — VirtuesPrintAndPlayLight retiré du document Tarot Light (décision owner
						// 22/09, verdict RX11 : « les vertues sont un autre sujet à garder séparé »).
						// Le CardSet reste défini plus bas (~:287) : on retire une AGRÉGATION, pas une
						// capacité — le retour arrière est une ligne.
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.MemoPrintAndPlay,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
					}),
				},
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_PokerCards_Print&Play_Light_A4_fr.pdf",
					Enabled = true,
					Translations = new List<(string sourceLang, string destLang)>(new []
					{
						("fr", "en"),
						("fr", "ru"),
						("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
					}),

					DocumentFormat = CardDocumentFormat.PrintAndPlay,
					PageSize = "A4",
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							// #645 Light = historical print_and_play=1 sample (27 scenarii)
							CardSetName = KnownCardSets.ScenariiPrintAndPlay,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 88.9m,
								WidthMM = 63.5m,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 88.9m,
								WidthMM = 63.5m,
							}
						},
					}),
				},
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_Fallacies_Web_A4_fr.pdf",
					Enabled = true,
					Translations = new List<(string sourceLang, string destLang)>(new []
					{
						("fr","en"),
						("fr", "ru"),
						("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
					}),
					DocumentFormat = CardDocumentFormat.PrintAndPlay,
					PageSize = "A4",
					NoBack = true,
					Padding = 0,
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.FallaciesWeb,
							NbCopies = 1,
							SaveOriginalImage = true,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 66,
								WidthMM = 66,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 66,
								WidthMM = 66,
							}
						}
					}),
				},
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_Fallacies_Web_A0_fr.pdf",
					Enabled = true,
					Translations = new List<(string sourceLang, string destLang)>(new []
					{
						("fr","en"),
						("fr", "ru"),
						("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
					}),
					DocumentFormat = CardDocumentFormat.PrintAndPlay,
					PageSize = "A0",
					Padding = 2,
					NoBack = true,
					Header = "Logo_Argumentum & QRCode.png",
					NbColumns = 12,  // ✅ FIX: 12 colonnes pour tenir sur 1 page A0 (était 11)
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.FallaciesWeb,
							NbCopies = 1,
							SaveOriginalImage = true,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 69,  // ✅ FIX: 69mm (référence avril 2024) pour tenir sur 1 page A0
								WidthMM = 69,   // ✅ FIX: 69mm (référence avril 2024)
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 69,
								WidthMM = 69,
							}
						}
					}),
				},
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_Fallacies_Web_Thumbnails_A4_fr.pdf",
					Enabled = true,
					Translations = new List<(string sourceLang, string destLang)>(new []
					{
						("fr","en"),
						("fr", "ru"),
						("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
					}),
					DocumentFormat = CardDocumentFormat.PrintAndPlay,
					PageSize = "A4",
					NoBack = true,
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.FallaciesWebThumbnails,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 50,
								WidthMM = 50,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 72,
								WidthMM = 72,
							}
						}
					}),
				},
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_TarotCards_2_fr.pdf",
					Enabled = false,
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.Rules,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.Fallacies2,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						}
					}),
				},
				new CardSetDocumentConfig()
				{
					DocumentName = "Argumentum_TarotCards_3_fr.pdf",
					Enabled = false,
					//Translations = new List<(string sourceLang, string destLang)>(new []
					//{
					// ("fr","en"),
					// ("fr", "ru")
					//}),
					CardSets = new List<DocumentCardSet>(new[]
					{
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.Rules,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
						new DocumentCardSet()
						{
							CardSetName = KnownCardSets.Fallacies3,
							NbCopies = 1,
							SaveOriginalImage = false,
							FrontCards = new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							},
							BackCards =  new DocumentCard()
							{
								BorderMM = 0,
								HeigthMM = 120,
								WidthMM = 70,
							}
						},
					}),
				},
			});


		



		

		

		


		public async Task<bool> Apply(AssetConverterConfig config)
		{
			var generator = new WebBasedGenerator(){AssetConverterConfig = config, Config = this};
			await generator.Run().ConfigureAwait(false);
			return true;
		}


	}
}