using System;
using System.Collections.Generic;
using System.IO;
using System.Net.Http;
using System.Runtime.Serialization;
using System.Text;
using System.Text.Json.Serialization;
using System.Threading;
using System.Threading.Tasks;
using Microsoft.Playwright;
using Utf8Json;

namespace Argumentum.AssetConverter
{
	public class CardSetInfo
	{
		//[JsonIgnore()]
		//public bool IsSet => (CardSetType == CardSetType.ExampleByName && !string.IsNullOrEmpty(ExampleName))
		//					 || (CardSetType == CardSetType.CustomJson && !string.IsNullOrEmpty(CustomJsonFileName));

		//public CardSetType CardSetType { get; set; }

		//public string ExampleName { get; set; }

		public string DataSet { get; set; }

		public string CsvFilterField { get; set; }
		public List<string> CsvFilterValues { get; set; } = new List<string>();

		public bool SkipDataUpdate { get; set; }


		public string GetJsonFilePath(AssetConverterConfig config)
	{
		var useDebug = config.UseDebugParams;
		Logger.Log($"[CardSetInfo] JsonFilePathDebug='{JsonFilePathDebug}', JsonFilePathRelease='{JsonFilePathRelease}'");
		var selectedPath = useDebug ? JsonFilePathDebug : JsonFilePathRelease;
		Logger.Log($"[CardSetInfo] UseDebugParams={useDebug}, Selected path: '{selectedPath}'");
		return selectedPath;
	}
		public string JsonFilePathRelease { get; set; }
		public string JsonFilePathDebug { get; set; }

		/// <summary>
		/// #2499 (P24-108) — the diagnostics observer of the template download. Null in
		/// production; a test that needs the trace of a failed download hands one in, so the
		/// failure message names the attempts, their boundaries and the inner exception. The
		/// property is INTERNAL on purpose: the observer is an internal contract of the
		/// production assembly, and a public member of internal type does not exist.
		/// </summary>
		internal IDownloadObserver DownloadObserver { get; set; }

		public List<(string sourceFieldName, List<(string Language, string destFieldName)> fieldConversions)> FieldsLocalization { get; set; }
			= new List<(string sourceFieldName, List<(string Language, string destFieldName)> fieldConversions)>();


		public int Dpi { get; set; }
		public string CardSize { get; set; }

		public int RowsetNb { get; set; }


		public async Task<CardSetPayload> GetCardSetDocument(AssetConverterConfig config)
		{
			var jsonFilePath = GetJsonFilePath(config);
			if (string.IsNullOrEmpty(jsonFilePath))
			{
				return null;
			}
			var docPayload = await jsonFilePath.GetDocumentPayload(null, DownloadObserver);
			if (docPayload == null)
			{
				// #1296: a failed template download used to surface as a NullReferenceException
				// at the deserialize line below; fail loud, naming the CardSet and the URL.
				throw new InvalidOperationException(
					$"Failed to load the CardSet document for DataSet '{DataSet}' from '{jsonFilePath}' " +
					$"(download failed after retries or returned a non-success status — see warnings above)");
			}
			//var strContent = Encoding.UTF8.GetString(docPayload.Content);

			var cardSetDoc = JsonSerializer.Deserialize<CardSetDocument>(docPayload.Content);

			// Transform relative filesystem paths to absolute web paths when using local CardPen
			if (config.WebBasedGeneratorConfig.UseLocalCardpen)
			{
				if (!string.IsNullOrEmpty(cardSetDoc.css))
				{
					cardSetDoc.css = cardSetDoc.css.Replace("../../Cards/", "/Cards/");
				}
				if (!string.IsNullOrEmpty(cardSetDoc.mustache))
				{
					cardSetDoc.mustache = cardSetDoc.mustache.Replace("../../Cards/", "/Cards/");
				}
				if (!string.IsNullOrEmpty(cardSetDoc.extCSS))
				{
					cardSetDoc.extCSS = cardSetDoc.extCSS.Replace("../../Cards/", "/Cards/");
				}
				Logger.Log($"[CardSetInfo] Transformed paths from '../../Cards/' to '/Cards/' for local CardPen");
			}

			return new CardSetPayload(){CardSetDocument = cardSetDoc, FileName = docPayload.FileName} ;

		}

	}


	public class CardSetPayload
	{
		public string FileName { get; set; }
		public CardSetDocument CardSetDocument { get; set; }

		[JsonIgnore]
		public System.Type CsvType { get; set; }

		public string GetMimeType()
		{
			return "application/json";
		}
	}

	public class CardSetPayloadDto
	{
		public string FileName { get; set; }
		public CardSetDocument CardSetDocument { get; set; }
		public string CsvTypeName { get; set; }

		public static CardSetPayloadDto FromCardSetPayload(CardSetPayload payload)
		{
			// Assurer que les champs textuels ne sont jamais nuls pour éviter les erreurs JavaScript.
			var doc = payload.CardSetDocument;
			if (doc != null)
			{
				doc.csv = Convert.ToBase64String(System.Text.Encoding.UTF8.GetBytes(doc.csv ?? string.Empty));
				doc.css = doc.css ?? string.Empty;
				doc.mustache = doc.mustache ?? string.Empty;
			}

			return new CardSetPayloadDto
			{
				FileName = payload.FileName,
				CardSetDocument = payload.CardSetDocument,
				CsvTypeName = payload.CsvType?.FullName
			};
		}
	}


	public static class KnownCardSets
	{
		public static readonly string Fallacies = "Fallacies";
		public static readonly string Scenarii = "Scenarii";
		public static readonly string Rules = "Rules";
		public static readonly string Memo = "Memo";
		public static readonly string Fallacies2 = "Fallacies-2";
		public static readonly string Fallacies3 = "Fallacies-3";
		public static readonly string FallaciesPrintAndPlay = "Fallacies-Print&Play";
		public static readonly string ScenariiPrintAndPlay = "Scenarii-Print&Play";
		public static readonly string RulesPrintAndPlay = "Rules-Print&Play";
		// #2548 (décision owner 07/12/2026) — jeu Print&Play COMPLET : les 15 règles du deck imprimeur
		// (jeu de base + 4 variantes, « Argumentum Rules - Cards.csv »), là où `RulesPrintAndPlay` ne
		// porte que les 6 du jeu de base. Nom distinct obligatoire : la config est globale par nom, et
		// le Tarot imprimé (`Rules`) doit rester SANS dos (379 pages, règles recto seul) alors que le
		// Print&Play reçoit le dos du deck (décision (i) #2045).
		public static readonly string RulesPrintAndPlayFull = "Rules-Print&Play-Full";
		public static readonly string MemoPrintAndPlay = "Memo-Print&Play";
		// #645 — Print&Play "Light" (historical sample, print_and_play=1) vs "Standard" (all cards, free digital game).
		// FallaciesPrintAndPlayLight = the 35 Feb-2022 demo fallacies (filter print_and_play=1), vs FallaciesPrintAndPlay = all 175 real cards (post-#1288).
		// ScenariiPrintAndPlayFull = all 167 scenarii (no filter), vs ScenariiPrintAndPlay = the 27 demo scenarii (print_and_play=1).
		public static readonly string FallaciesPrintAndPlayLight = "Fallacies-Print&Play-Light";
		public static readonly string ScenariiPrintAndPlayFull = "Scenarii-Print&Play-Full";
		// #645 (Virtues subset) — Light P&P includes a compact "virtue families overview": the root + 7 family heads (8 cards, print_and_play=1), vs Virtues = all 113 cards.
		public static readonly string VirtuesPrintAndPlayLight = "Virtues-Print&Play-Light";
		public static readonly string FallaciesWeb = "Fallacies-Web";
		public static readonly string FallaciesWebLight = "Fallacies-Web-Light";
		public static readonly string FallaciesWebThumbnails = "Fallacies-Web-Thumbnails";
		public static readonly string Virtues = "Virtues";
	}


}
