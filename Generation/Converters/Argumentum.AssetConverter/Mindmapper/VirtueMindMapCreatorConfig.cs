using System;
using System.Collections.Generic;
using Argumentum.AssetConverter.Entities;
using ImageMagick;

namespace Argumentum.AssetConverter.Mindmapper
{
    public class VirtueMindMapCreatorConfig : ParallelVirtueDocumentCreatorConfigBase<VirtueMindMapDocumentConfig>
    {
        public override string GetLogTitle()
        {
            return "Generating Virtue Freemind/Freeplane, SVG & Html Mindmaps";
        }

        public override string GetLogMessage()
        {
            return "Generating mindmaps for virtues.";
        }

        public override List<VirtueMindMapDocumentConfig> DocumentConfigs { get; set; } = new List<VirtueMindMapDocumentConfig>(new[]
        {
            new VirtueMindMapDocumentConfig()
            {
                Enabled = true,
                DocumentName = "Argumentum_Virtues_MindMap_fr.mm",
                DataSet = KnownDataSets.VirtuesTaxonomy,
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
                KeepOriginalSVG = false,
                NbBranchesRight = 4,
                SVGMaps = new List<SVGFreemindMap>(new[]
                {
                    new SVGFreemindMap()
                    {
                        Enabled = true,
                        DocumentName = "links.svg",
                        WrapNodeByLink = true,
                        SetSVGNodeAttributes = false,
                        RemoveImages = true
                    },
                    new SVGFreemindMap()
                    {
                        Enabled = true,
                        DocumentName = "content.svg",
                        SvgViewBox = "0 0 6625 5807",
                        SvgWidth = "96vw",
                        SvgHeight = "93vh",
                        WrapNodeByLink = false,
                        SetSVGNodeAttributes = true,
                        RemoveImages = true,
                        HtmlWrapperTitles = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
                        {
                            // #457 T4b: <title> = this map's own central topic (already localized in the sibling
                            // content.svg) + the untranslated brand suffix. Not retyped: derived from the SVG.
                            ["fr"] = "Argument valable \u2014 Argumentum",
                            ["en"] = "Valid argument \u2014 Argumentum",
                            ["ru"] = "\u041E\u0431\u043E\u0441\u043D\u043E\u0432\u0430\u043D\u043D\u044B\u0439 \u0430\u0440\u0433\u0443\u043C\u0435\u043D\u0442 \u2014 Argumentum",
                            ["pt"] = "Argumento v\u00E1lido \u2014 Argumentum",
                            ["es"] = "Argumento v\u00E1lido \u2014 Argumentum",
                            ["ar"] = "\u062D\u062C\u0629 \u0645\u0639\u062A\u0628\u0631\u0629 \u2014 Argumentum",
                            ["fa"] = "\u0627\u0633\u062A\u062F\u0644\u0627\u0644 \u0645\u0639\u062A\u0628\u0631 \u2014 Argumentum",
                            ["zh"] = "\u6709\u6548\u8BBA\u8BC1 \u2014 Argumentum",
                        },
                            // #2652 (P24-153): la description que lisent les apercus de partage - la premiere
                            // phrase du bloc "argumentation" du site pour cette langue (le troisieme paragraphe,
                            // celui de la taxonomie des vertus), reprise telle quelle, jamais ecrite pour le gabarit.
                        HtmlWrapperDescriptions = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
                        {
                            ["fr"] = "La taxonomie des vertus de l\u2019argumentation d\u00E9crit \u00E0 son tour les pratiques qui rendent un \u00E9change solide.",
                            ["en"] = "The taxonomy of argumentative virtues, in turn, describes the practices that make an exchange sound.",
                            ["ru"] = "\u0422\u0430\u043A\u0441\u043E\u043D\u043E\u043C\u0438\u044F \u0434\u043E\u0431\u0440\u043E\u0434\u0435\u0442\u0435\u043B\u0435\u0439 \u0430\u0440\u0433\u0443\u043C\u0435\u043D\u0442\u0430\u0446\u0438\u0438, \u0432 \u0441\u0432\u043E\u044E \u043E\u0447\u0435\u0440\u0435\u0434\u044C, \u043E\u043F\u0438\u0441\u044B\u0432\u0430\u0435\u0442 \u043F\u0440\u0430\u043A\u0442\u0438\u043A\u0438, \u043A\u043E\u0442\u043E\u0440\u044B\u0435 \u0434\u0435\u043B\u0430\u044E\u0442 \u043E\u0431\u043C\u0435\u043D \u043C\u043D\u0435\u043D\u0438\u044F\u043C\u0438 \u043E\u0431\u043E\u0441\u043D\u043E\u0432\u0430\u043D\u043D\u044B\u043C.",
                            ["pt"] = "A taxonomia das virtudes da argumenta\u00E7\u00E3o descreve, por sua vez, as pr\u00E1ticas que tornam s\u00F3lida uma troca de argumentos.",
                            ["es"] = "La taxonom\u00EDa de las virtudes de la argumentaci\u00F3n describe, a su vez, las pr\u00E1cticas que hacen s\u00F3lido un intercambio.",
                            ["ar"] = "\u064A\u0635\u0641 \u062A\u0635\u0646\u064A\u0641 \u0641\u0636\u0627\u0626\u0644 \u0627\u0644\u062D\u062C\u0627\u062C\u060C \u0628\u062F\u0648\u0631\u0647\u060C \u0627\u0644\u0645\u0645\u0627\u0631\u0633\u0627\u062A \u0627\u0644\u062A\u064A \u062A\u062C\u0639\u0644 \u062A\u0628\u0627\u062F\u0644 \u0627\u0644\u062D\u062C\u062C \u0631\u0635\u064A\u0646\u0627\u064B.",
                            ["fa"] = "\u0631\u062F\u0647\u200C\u0628\u0646\u062F\u06CC \u0641\u0636\u0627\u06CC\u0644 \u0627\u0633\u062A\u062F\u0644\u0627\u0644\u200C\u0648\u0631\u0632\u06CC \u0646\u06CC\u0632\u060C \u0628\u0647 \u0646\u0648\u0628\u0647\u0654 \u062E\u0648\u062F\u060C \u0634\u06CC\u0648\u0647\u200C\u0647\u0627\u06CC\u06CC \u0631\u0627 \u0634\u0631\u062D \u0645\u06CC\u200C\u062F\u0647\u062F \u06A9\u0647 \u062A\u0628\u0627\u062F\u0644 \u0627\u0633\u062A\u062F\u0644\u0627\u0644 \u0631\u0627 \u0627\u0633\u062A\u0648\u0627\u0631 \u0645\u06CC\u200C\u06A9\u0646\u0646\u062F.",
                            ["zh"] = "\u8BBA\u8BC1\u7F8E\u5FB7\u5206\u7C7B\u4F53\u7CFB\u5219\u63CF\u8FF0\u4F7F\u4EA4\u6D41\u624E\u5B9E\u53EF\u9760\u7684\u505A\u6CD5\u3002",
                        },
                        HtmlWrappers = new List<DocumentConfig>(new[]
                        {
                            // Issue #196: use [LANGUAGE] placeholder so each language produces its
                            // own file name, mirroring the Fallacies convention. Previous hardcoded
                            // "_fr" caused every language to ship a misnamed file.
                            new DocumentConfig()
                            {
                                DocumentName    = "Argumentation_Virtues_[LANGUAGE].html",
                                TemplatePathRelease =
                                    "https://raw.githubusercontent.com/ArgumentumGames/Argumentum/master/Cards/Fallacies/Mindmaps/included.html",
                                TemplatePathDebug = @"..\..\..\..\..\..\Cards\Fallacies\Mindmaps\included.html"
                            },
                            new DocumentConfig()
                            {
                                DocumentName    = "Argumentation_Virtues_[LANGUAGE]_ext.html",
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