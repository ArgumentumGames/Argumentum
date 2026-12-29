using System;
using System.Collections;
using System.Collections.Generic;
using System.ComponentModel;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading.Tasks;
using System.Xml;
using System.Xml.Linq;
using System.Xml.Serialization;
using Argumentum.AssetConverter.Entities;
using CsvHelper;
using ImageMagick;
using Utf8Json;
using Utf8Json.Formatters;
using Utf8Json.Resolvers;

namespace Argumentum.AssetConverter.Mindmapper
{
	public class FallacyMindMapCreatorConfig : ParallelFallacyDocumentCreatorConfigBase<FallacyMindMapDocumentConfig>
	{

		public override string GetLogTitle()
		{
			return "Generating Fallacy Freemind/Freeplane, SVG & Html Mindmaps";
		}

		public override string GetLogMessage()
		{
			return "In this last stage, Freemind mindmaps are generated from the same dataset that was used for cards pdfs. \nOptional Manual intervention is required for SVG processing. Once a Freemind mindmap is generated, you get prompted to use the free tool to generate an SVG file, which is then further processed for HTML generation. \nNote that Html files with the svg file embedded externally will only display properly when hosted behind a URL, whereas html documents with svg embedded inside will also display properly when opened locally";
		}

		public override List<FallacyMindMapDocumentConfig> DocumentConfigs { get; set; } = new List<FallacyMindMapDocumentConfig>(new[]
			{
				new FallacyMindMapDocumentConfig()
				{
					Enabled = true,
					DocumentName = "Fallacies_fr.mm",
					// #1181: draw the transverse cross-links (8 corpus verbs) on every language map
					CrossLinks = CrossLink.All,
					DataSet = KnownDataSets.FallaciesTaxonomy,
					Translations = new List<(string sourceLang, string destLang)>(new[]
					{
						("fr", "en"),
						("fr", "ru"),
						("fr", "pt"),
						("fr", "es"),
						("fr", "ar"),
						("fr", "fa"),
						("fr", "zh")
					}),
					ImageFormat = MagickFormat.Png,
					TargetDensity = 0,
					KeepOriginalSVG = true,
					SVGMaps = new List<SVGFreemindMap>(new[]
					{
						new SVGFreemindMap()
						{
							Enabled = true,
							DocumentName = "links.svg",
							SvgWidth = "200vh",
							SvgHeight = "450vh",
							SvgViewBox = "0 0 8500 20000",
							WrapNodeByLink = true,
							SetSVGNodeAttributes = false,
							RemoveImages = true,
							// #1248: this tall variant is the study view of the cross-link layer
							HighContrastCrossLinks = true
						},
						new SVGFreemindMap()
						{
							Enabled = true,
							DocumentName = "content.svg",
							SvgWidth = "96vw",
							SvgHeight = "93vh",
							SvgViewBox = "0 0 8500 20000",
							WrapNodeByLink = false,
							SetSVGNodeAttributes = true,
							RemoveImages = true,
							HtmlWrapperTitles = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
							{
								// #457 T4b: <title> = this map's own central topic (already localized in the sibling
								// content.svg) + the untranslated brand suffix. Not retyped: derived from the SVG.
								["fr"] = "Argument fallacieux \u2014 Argumentum",
								["en"] = "Fallacy \u2014 Argumentum",
								["ru"] = "\u0421\u043E\u0444\u0438\u0437\u043C\u044B (\u043B\u043E\u0436\u043D\u044B\u0435 \u0430\u0440\u0433\u0443\u043C\u0435\u043D\u0442\u044B) \u2014 Argumentum",
								["pt"] = "Fal\u00E1cia \u2014 Argumentum",
								["es"] = "Falacia \u2014 Argumentum",
								["ar"] = "\u0627\u0644\u0633\u0641\u0633\u0637\u0629 \u2014 Argumentum",
								["fa"] = "\u0628\u062D\u062B \u0648 \u062C\u062F\u0644 \u0633\u0641\u0633\u0637\u0647\u200C\u0622\u0645\u06CC\u0632 \u2014 Argumentum",
								["zh"] = "\u8C2C\u8BBA \u2014 Argumentum",
							},
								// #2652 (P24-153): la description que lisent les apercus de partage - la premiere
								// phrase du bloc "argumentation" du site pour cette langue
								// (docs/publication/argumentation-bloc-<lang>.md), reprise telle quelle, jamais ecrite
								// pour le gabarit.
							HtmlWrapperDescriptions = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
							{
								["fr"] = "La carte mentale se parcourt comme un arbre\u00A0: chaque famille se d\u00E9ploie en sous-familles jusqu\u2019aux sophismes eux-m\u00EAmes, et chaque n\u0153ud porte ses liens de r\u00E9f\u00E9rence.",
								["en"] = "The mind map can be explored as a tree: each family unfolds into subfamilies, down to the fallacies themselves, and every node carries its reference links.",
								["ru"] = "\u0418\u043D\u0442\u0435\u043B\u043B\u0435\u043A\u0442-\u043A\u0430\u0440\u0442\u0443 \u043C\u043E\u0436\u043D\u043E \u0447\u0438\u0442\u0430\u0442\u044C \u043A\u0430\u043A \u0434\u0435\u0440\u0435\u0432\u043E: \u043A\u0430\u0436\u0434\u043E\u0435 \u0441\u0435\u043C\u0435\u0439\u0441\u0442\u0432\u043E \u0440\u0430\u0441\u043A\u0440\u044B\u0432\u0430\u0435\u0442\u0441\u044F \u0432 \u043F\u043E\u0434\u0441\u0435\u043C\u0435\u0439\u0441\u0442\u0432\u0430 \u0432\u043F\u043B\u043E\u0442\u044C \u0434\u043E \u0441\u0430\u043C\u0438\u0445 \u0441\u043E\u0444\u0438\u0437\u043C\u043E\u0432, \u0430 \u043A\u0430\u0436\u0434\u044B\u0439 \u0443\u0437\u0435\u043B \u0441\u043E\u0434\u0435\u0440\u0436\u0438\u0442 \u0441\u043F\u0440\u0430\u0432\u043E\u0447\u043D\u044B\u0435 \u0441\u0441\u044B\u043B\u043A\u0438.",
								["pt"] = "O mapa mental percorre-se como uma \u00E1rvore: cada fam\u00EDlia desdobra-se em subfam\u00EDlias at\u00E9 aos pr\u00F3prios sofismas, e cada n\u00F3 cont\u00E9m as suas liga\u00E7\u00F5es de refer\u00EAncia.",
								["es"] = "El mapa mental se recorre como un \u00E1rbol: cada familia se despliega en subfamilias hasta llegar a los propios sofismas, y cada nodo contiene sus enlaces de referencia.",
								["ar"] = "\u062A\u064F\u0633\u062A\u0643\u0634\u0641 \u0627\u0644\u062E\u0631\u064A\u0637\u0629 \u0627\u0644\u0630\u0647\u0646\u064A\u0629 \u0643\u0634\u062C\u0631\u0629: \u062A\u062A\u0641\u0631\u0639 \u0643\u0644 \u0639\u0627\u0626\u0644\u0629 \u0625\u0644\u0649 \u0639\u0627\u0626\u0644\u0627\u062A \u0641\u0631\u0639\u064A\u0629 \u0648\u0635\u0648\u0644\u0627\u064B \u0625\u0644\u0649 \u0627\u0644\u0645\u063A\u0627\u0644\u0637\u0627\u062A \u0646\u0641\u0633\u0647\u0627\u060C \u0648\u062A\u062D\u0645\u0644 \u0643\u0644 \u0639\u0642\u062F\u0629 \u0631\u0648\u0627\u0628\u0637\u0647\u0627 \u0627\u0644\u0645\u0631\u062C\u0639\u064A\u0629.",
								["fa"] = "\u0646\u0642\u0634\u0647\u0654 \u0630\u0647\u0646\u06CC \u0645\u0627\u0646\u0646\u062F \u062F\u0631\u062E\u062A\u06CC \u0645\u0631\u0648\u0631 \u0645\u06CC\u200C\u0634\u0648\u062F: \u0647\u0631 \u062E\u0627\u0646\u0648\u0627\u062F\u0647 \u0628\u0647 \u0632\u06CC\u0631\u062E\u0627\u0646\u0648\u0627\u062F\u0647\u200C\u0647\u0627\u06CC\u06CC \u06AF\u0634\u0648\u062F\u0647 \u0645\u06CC\u200C\u0634\u0648\u062F \u062A\u0627 \u0628\u0647 \u062E\u0648\u062F \u0645\u063A\u0627\u0644\u0637\u0647\u200C\u0647\u0627 \u0628\u0631\u0633\u062F\u060C \u0648 \u0647\u0631 \u06AF\u0631\u0647 \u067E\u06CC\u0648\u0646\u062F\u0647\u0627\u06CC \u0645\u0631\u062C\u0639 \u062E\u0648\u062F \u0631\u0627 \u062F\u0627\u0631\u062F.",
								["zh"] = "\u601D\u7EF4\u5BFC\u56FE\u53EF\u4EE5\u50CF\u6811\u4E00\u6837\u6D4F\u89C8\uFF1A\u6BCF\u4E2A\u7C7B\u522B\u5C55\u5F00\u4E3A\u82E5\u5E72\u5B50\u7C7B\uFF0C\u76F4\u81F3\u8C2C\u8BEF\u672C\u8EAB\uFF0C\u6BCF\u4E2A\u8282\u70B9\u90FD\u5E26\u6709\u53C2\u8003\u94FE\u63A5\u3002",
							},
							HtmlWrappers = new List<DocumentConfig>(new[]
							{
								new DocumentConfig()
								{
									DocumentName	= "Fallacies_[LANGUAGE].html",
									TemplatePathRelease =
										"https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Mindmaps/included.html",
									TemplatePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Mindmaps\included.html"
								},
								new DocumentConfig()
								{
									DocumentName    = "Fallacies_[LANGUAGE]_ext.html",
									TemplatePathRelease =
										"https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Mindmaps/external.html",
									TemplatePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Mindmaps\external.html"
								},

							})

						},
					})
				},
				new FallacyMindMapDocumentConfig()
				{
					Enabled = true,
					DocumentName = "Argumentum_Fallacies_MindMap_cards_fr.mm",
					CrossLinks = CrossLink.All,
					Format = MindMapFormat.Freemind,
					DataSet = KnownDataSets.FallaciesTaxonomy,
					InsertCardsThumbnails = true,
					ThumbnailsCardSetName = KnownCardSets.FallaciesWebThumbnails,
					//Translations = new List<(string sourceLang, string destLang)>(new[]
					//{
					//	("fr", "en"),
					//	("fr", "ru"),
					//	("fr", "pt")
					//}),
					ImageFormat = MagickFormat.Png,
					TargetDensity = 0,
					// #1253 §1: this document is the only one embedding the card thumbnails, and it was the
					// only one with no viewer at all — its single variant declared no viewBox and carried no
					// HTML wrapper, so the 176 cards shipped as a 5.3 MB raw Batik export nothing referenced.
					// The variants below mirror Fallacies_fr / Argumentum_Virtues_MindMap: a study links.svg
					// plus a content.svg carrying the wrappers. RemoveImages strips the FreeMind node icons
					// but deliberately spares width="60" elements (FallacyMindMapDocumentConfig.RemoveImages),
					// which is exactly the card box declared by CardExpression — so the cards survive it.
					SVGMaps = new List<SVGFreemindMap>(new[]
					{
						new SVGFreemindMap()
						{
							Enabled = true,
							DocumentName = "links.svg",
							SvgWidth = "200vh",
							SvgHeight = "450vh",
							SvgViewBox = "0 0 8500 20500",
							WrapNodeByLink = true,
							RemoveImages = true,
							SetSVGNodeAttributes = false,
						},
						new SVGFreemindMap()
						{
							Enabled = true,
							DocumentName = "content.svg",
							SvgWidth = "96vw",
							SvgHeight = "93vh",
							// Superset of the measured raw export (8293 x 20229). preserveAspectRatio defaults
							// to meet, so rounding up only adds margin — undersizing would clip.
							SvgViewBox = "0 0 8500 20500",
							WrapNodeByLink = false,
							SetSVGNodeAttributes = true,
							RemoveImages = true,
							HtmlWrapperTitles = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
							{
								// #457 T4b: <title> = this map's own central topic (already localized in the sibling
								// content.svg) + the untranslated brand suffix. Not retyped: derived from the SVG.
								["fr"] = "Argument fallacieux \u2014 Argumentum",
							},
								// #2652 (P24-153): la description que lisent les apercus de partage - la premiere
								// phrase du bloc "argumentation" du site pour cette langue
								// (docs/publication/argumentation-bloc-<lang>.md), reprise telle quelle, jamais ecrite
								// pour le gabarit.
							HtmlWrapperDescriptions = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
							{
								["fr"] = "La carte mentale se parcourt comme un arbre\u00A0: chaque famille se d\u00E9ploie en sous-familles jusqu\u2019aux sophismes eux-m\u00EAmes, et chaque n\u0153ud porte ses liens de r\u00E9f\u00E9rence.",
							},
							HtmlWrappers = new List<DocumentConfig>(new[]
							{
								new DocumentConfig()
								{
									DocumentName    = "Fallacies_cards_[LANGUAGE].html",
									TemplatePathRelease =
										"https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Mindmaps/included.html",
									TemplatePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Mindmaps\included.html"
								},
								new DocumentConfig()
								{
									DocumentName    = "Fallacies_cards_[LANGUAGE]_ext.html",
									TemplatePathRelease =
										"https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Mindmaps/external.html",
									TemplatePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Mindmaps\external.html"
								},
							})
						},
					})
				}
			});

	}

}