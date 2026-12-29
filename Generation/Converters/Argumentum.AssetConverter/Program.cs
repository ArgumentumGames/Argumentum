﻿using Spectre.Console;
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using Argumentum.AssetConverter.Entities;
using Argumentum.AssetConverter.Mindmapper;
using Utf8Json;

namespace Argumentum.AssetConverter
{
	class Program
	{
		public static bool IsInteractive = true;

		static async Task Main(string[] args)
		{
			try
			{
				var exePath = System.Reflection.Assembly.GetExecutingAssembly().Location;
				var exeDir = Path.GetDirectoryName(exePath);
				Directory.SetCurrentDirectory(exeDir);
				
				Thread.CurrentThread.CurrentCulture = System.Globalization.CultureInfo.InvariantCulture;
				Console.InputEncoding = System.Text.Encoding.UTF8;
				Console.OutputEncoding = System.Text.Encoding.UTF8;
				if (RuntimeInformation.IsOSPlatform(OSPlatform.Windows))
				{
					if (!Console.IsOutputRedirected)
					{
						Console.SetBufferSize(Console.BufferWidth, Int16.MaxValue - 1);
					}
				}
				AnsiConsole.Write(new FigletText("Argumentum").Centered().Color(Color.Blue));

				Logger.LogExplanations("Welcome to Argumentum Swiss army knife. This application does a lot of generation in the background that go \"Brrrrrr...\" on the foreground. \nYou may have occasional instructions to follow, but this is about mainly relaxing and watching files and documents being created. \nEnjoy the ride !");

				Logger.LogTitle("Loading Configuration");

				Logger.LogExplanations("You can control most things that the application does through a large configuration file. \nDefault configuration has pretty much everything enabled for generation, which should take a little north of 1h.");

				// #134 (P23-102): an argument no run would read is refused HERE. Below, a first argument
				// that matches no sub-command falls through to the full generation, option or not.
				if (!CommandLineVocabulary.TryAccept(args, out var commandLineError))
				{
					Logger.Log(commandLineError, MessageType.Problem);
					Environment.ExitCode = 1; // #1609: a run that failed must EXIT non-zero.
					return;
				}

				// Vérifier si des arguments de ligne de commande sont fournis
				if (args.Length > 0)
				{
					if (args.Any(a => a.Equals("--non-interactive", StringComparison.OrdinalIgnoreCase)))
					{
						IsInteractive = false;
					}

				
				if (args[0].Equals("--validate-taxonomy", StringComparison.OrdinalIgnoreCase))
					{
						Logger.LogTitle("Mode de validation de taxonomie");
						
						var taxonomyConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var taxonomyConfig = AssetConverterConfig.GetConfig(taxonomyConfigFileName, out var _);
						
						// Activer uniquement le mode de validation de taxonomie
						taxonomyConfig.Mode = ConverterMode.TaxonomyValidator;
						
						// Configurer les options de validation en fonction des arguments
						if (args.Length > 1)
						{
							foreach (var arg in args.Skip(1))
							{
								if (arg.Equals("--structure", StringComparison.OrdinalIgnoreCase))
								{
									taxonomyConfig.TaxonomyValidatorConfig.ValidateStructure = true;
									taxonomyConfig.TaxonomyValidatorConfig.ValidateTranslations = false;
									taxonomyConfig.TaxonomyValidatorConfig.ValidateTerminology = false;
								}
								else if (arg.Equals("--translations", StringComparison.OrdinalIgnoreCase))
								{
									taxonomyConfig.TaxonomyValidatorConfig.ValidateStructure = false;
									taxonomyConfig.TaxonomyValidatorConfig.ValidateTranslations = true;
									taxonomyConfig.TaxonomyValidatorConfig.ValidateTerminology = false;
								}
								else if (arg.Equals("--terminology", StringComparison.OrdinalIgnoreCase))
								{
									taxonomyConfig.TaxonomyValidatorConfig.ValidateStructure = false;
									taxonomyConfig.TaxonomyValidatorConfig.ValidateTranslations = false;
									taxonomyConfig.TaxonomyValidatorConfig.ValidateTerminology = true;
								}
							}
						}
						
						await taxonomyConfig.Apply().ConfigureAwait(false);
						return;
					}
					else if (args[0].Equals("--validate-owl", StringComparison.OrdinalIgnoreCase))
					{
						Logger.LogTitle("Mode de validation d'ontologie OWL");
						
						var owlConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var owlConfig = AssetConverterConfig.GetConfig(owlConfigFileName, out var _);
						
						// Activer uniquement le mode de validation d'ontologie OWL
						owlConfig.Mode = ConverterMode.OwlValidator;
						
						// Configurer les options de validation en fonction des arguments
						if (args.Length > 1)
						{
							foreach (var arg in args.Skip(1))
							{
								if (arg.Equals("--structure", StringComparison.OrdinalIgnoreCase))
								{
									owlConfig.OwlValidatorConfig.ValidateStructure = true;
									owlConfig.OwlValidatorConfig.ValidateMultilingualAnnotations = false;
									owlConfig.OwlValidatorConfig.ValidateAIFMappings = false;
								}
								else if (arg.Equals("--annotations", StringComparison.OrdinalIgnoreCase))
								{
									owlConfig.OwlValidatorConfig.ValidateStructure = false;
									owlConfig.OwlValidatorConfig.ValidateMultilingualAnnotations = true;
									owlConfig.OwlValidatorConfig.ValidateAIFMappings = false;
								}
								else if (arg.Equals("--mappings", StringComparison.OrdinalIgnoreCase))
								{
									owlConfig.OwlValidatorConfig.ValidateStructure = false;
									owlConfig.OwlValidatorConfig.ValidateMultilingualAnnotations = false;
									owlConfig.OwlValidatorConfig.ValidateAIFMappings = true;
								}
							}
						}
						
						await owlConfig.Apply().ConfigureAwait(false);
						return;
					}
					else if (args[0].Equals("--validate-cards", StringComparison.OrdinalIgnoreCase))
					{
						Logger.LogTitle("Mode de validation des cartes générées");
						
						var cardsConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var cardsConfig = AssetConverterConfig.GetConfig(cardsConfigFileName, out var _);
						
						// Activer uniquement le mode de validation des cartes
						cardsConfig.Mode = ConverterMode.CardValidator;
						
						// Configurer les options de validation en fonction des arguments
						if (args.Length > 1)
						{
							foreach (var arg in args.Skip(1))
							{
								if (arg.Equals("--existence", StringComparison.OrdinalIgnoreCase))
								{
									cardsConfig.CardValidatorConfig.ValidateFileExistence = true;
									cardsConfig.CardValidatorConfig.ValidateImageQuality = false;
									cardsConfig.CardValidatorConfig.ValidateMultilingualConsistency = false;
								}
								else if (arg.Equals("--quality", StringComparison.OrdinalIgnoreCase))
								{
									cardsConfig.CardValidatorConfig.ValidateFileExistence = false;
									cardsConfig.CardValidatorConfig.ValidateImageQuality = true;
									cardsConfig.CardValidatorConfig.ValidateMultilingualConsistency = false;
								}
								else if (arg.Equals("--consistency", StringComparison.OrdinalIgnoreCase))
								{
									cardsConfig.CardValidatorConfig.ValidateFileExistence = false;
									cardsConfig.CardValidatorConfig.ValidateImageQuality = false;
									cardsConfig.CardValidatorConfig.ValidateMultilingualConsistency = true;
								}
							}
						}
						
						await cardsConfig.Apply().ConfigureAwait(false);
						return;
					}
					else if (args[0].Equals("--continuous-validation", StringComparison.OrdinalIgnoreCase))
					{
						Logger.LogTitle("Mode de validation continue");
						
						var continuousConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var continuousConfig = AssetConverterConfig.GetConfig(continuousConfigFileName, out var _);
						
						// Activer uniquement le mode de validation continue
						continuousConfig.Mode = ConverterMode.ContinuousValidator;
						
						// Configurer les options de validation en fonction des arguments
						if (args.Length > 1)
						{
							foreach (var arg in args.Skip(1))
							{
								if (arg.Equals("--interval", StringComparison.OrdinalIgnoreCase) && args.Length > args.ToList().IndexOf(arg) + 1)
								{
									int intervalIndex = args.ToList().IndexOf(arg) + 1;
									if (int.TryParse(args[intervalIndex], out int interval))
									{
										continuousConfig.ContinuousValidationConfig.ValidationInterval = interval;
									}
								}
								else if (arg.Equals("--watch", StringComparison.OrdinalIgnoreCase))
								{
									continuousConfig.ContinuousValidationConfig.ValidateOnChanges = true;
								}
								else if (arg.Equals("--no-watch", StringComparison.OrdinalIgnoreCase))
								{
									continuousConfig.ContinuousValidationConfig.ValidateOnChanges = false;
								}
								else if (arg.Equals("--taxonomy", StringComparison.OrdinalIgnoreCase))
								{
									continuousConfig.ContinuousValidationConfig.ValidateTaxonomy = true;
									continuousConfig.ContinuousValidationConfig.ValidateOwl = false;
									continuousConfig.ContinuousValidationConfig.ValidateCards = false;
								}
								else if (arg.Equals("--owl", StringComparison.OrdinalIgnoreCase))
								{
									continuousConfig.ContinuousValidationConfig.ValidateTaxonomy = false;
									continuousConfig.ContinuousValidationConfig.ValidateOwl = true;
									continuousConfig.ContinuousValidationConfig.ValidateCards = false;
								}
								else if (arg.Equals("--cards", StringComparison.OrdinalIgnoreCase))
								{
									continuousConfig.ContinuousValidationConfig.ValidateTaxonomy = false;
									continuousConfig.ContinuousValidationConfig.ValidateOwl = false;
									continuousConfig.ContinuousValidationConfig.ValidateCards = true;
								}
							}
						}
						
						await continuousConfig.Apply().ConfigureAwait(false);
						return;
					}
					else if (args[0].Equals("--translation-coverage", StringComparison.OrdinalIgnoreCase))
					{
						Logger.LogTitle("Mode de rapport de couverture des traductions");
						
						var translationConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var translationConfig = AssetConverterConfig.GetConfig(translationConfigFileName, out var _);
						
						// Activer uniquement le mode de rapport de couverture des traductions
						translationConfig.Mode = ConverterMode.TranslationCoverage;
						
						// Configurer les options de rapport en fonction des arguments
						if (args.Length > 1)
						{
							foreach (var arg in args.Skip(1))
							{
								if (arg.Equals("--languages", StringComparison.OrdinalIgnoreCase) && args.Length > args.ToList().IndexOf(arg) + 1)
								{
									int languagesIndex = args.ToList().IndexOf(arg) + 1;
									string[] languages = args[languagesIndex].Split(',');
									translationConfig.TranslationCoverageConfig.Languages = languages.ToList();
								}
								else if (arg.Equals("--fields", StringComparison.OrdinalIgnoreCase) && args.Length > args.ToList().IndexOf(arg) + 1)
								{
									int fieldsIndex = args.ToList().IndexOf(arg) + 1;
									string[] fields = args[fieldsIndex].Split(',');
									translationConfig.TranslationCoverageConfig.FieldTypes = fields.ToList();
								}
								else if (arg.Equals("--threshold", StringComparison.OrdinalIgnoreCase) && args.Length > args.ToList().IndexOf(arg) + 1)
								{
									int thresholdIndex = args.ToList().IndexOf(arg) + 1;
									if (int.TryParse(args[thresholdIndex], out int threshold))
									{
										translationConfig.TranslationCoverageConfig.MinimumCoverageThreshold = threshold;
									}
								}
								else if (arg.Equals("--no-charts", StringComparison.OrdinalIgnoreCase))
								{
									translationConfig.TranslationCoverageConfig.GenerateProgressCharts = false;
								}
							}
						}
						
						await translationConfig.Apply().ConfigureAwait(false);
						return;
					}
					else if (args[0].Equals("--optimize-parallelism", StringComparison.OrdinalIgnoreCase))
					{
						Logger.LogTitle("Mode d'optimisation du parallélisme");
						
						var parallelismConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var parallelismConfig = AssetConverterConfig.GetConfig(parallelismConfigFileName, out var _);
						
						// Activer uniquement le mode d'optimisation du parallélisme
						parallelismConfig.Mode = ConverterMode.ParallelismOptimizer;
						
						// Configurer les options d'optimisation en fonction des arguments
						if (args.Length > 1)
						{
							foreach (var arg in args.Skip(1))
							{
								if (arg.Equals("--run-before-generation", StringComparison.OrdinalIgnoreCase))
								{
									parallelismConfig.ParallelismOptimizerConfig.RunBeforeGeneration = true;
								}
								else if (arg.Equals("--no-run-before-generation", StringComparison.OrdinalIgnoreCase))
								{
									parallelismConfig.ParallelismOptimizerConfig.RunBeforeGeneration = false;
								}
								else if (arg.Equals("--dynamic-adjustment", StringComparison.OrdinalIgnoreCase))
								{
									parallelismConfig.ParallelismOptimizerConfig.DynamicAdjustment = true;
								}
								else if (arg.Equals("--no-dynamic-adjustment", StringComparison.OrdinalIgnoreCase))
								{
									parallelismConfig.ParallelismOptimizerConfig.DynamicAdjustment = false;
								}
								else if (arg.Equals("--monitoring-interval", StringComparison.OrdinalIgnoreCase) && args.Length > args.ToList().IndexOf(arg) + 1)
								{
									int intervalIndex = args.ToList().IndexOf(arg) + 1;
									if (int.TryParse(args[intervalIndex], out int interval))
									{
										parallelismConfig.ParallelismOptimizerConfig.MonitoringIntervalSeconds = interval;
									}
								}
								else if (arg.Equals("--target-cpu-usage", StringComparison.OrdinalIgnoreCase) && args.Length > args.ToList().IndexOf(arg) + 1)
								{
									int usageIndex = args.ToList().IndexOf(arg) + 1;
									if (int.TryParse(args[usageIndex], out int usage))
									{
										parallelismConfig.ParallelismOptimizerConfig.TargetCpuUsagePercent = usage;
									}
								}
								else if (arg.Equals("--target-memory-usage", StringComparison.OrdinalIgnoreCase) && args.Length > args.ToList().IndexOf(arg) + 1)
								{
									int usageIndex = args.ToList().IndexOf(arg) + 1;
									if (int.TryParse(args[usageIndex], out int usage))
									{
										parallelismConfig.ParallelismOptimizerConfig.TargetMemoryUsagePercent = usage;
									}
								}
								else if (arg.Equals("--detailed-report", StringComparison.OrdinalIgnoreCase))
								{
									parallelismConfig.ParallelismOptimizerConfig.GenerateDetailedReport = true;
								}
								else if (arg.Equals("--no-detailed-report", StringComparison.OrdinalIgnoreCase))
								{
									parallelismConfig.ParallelismOptimizerConfig.GenerateDetailedReport = false;
								}
							}
						}
						
						await parallelismConfig.Apply().ConfigureAwait(false);
						return;
					}
					else if (args[0].Equals("--generate-documentation", StringComparison.OrdinalIgnoreCase))
					{
						Logger.LogTitle("Mode de génération de documentation");
						
						var docConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var docConfig = AssetConverterConfig.GetConfig(docConfigFileName, out var _);
						
						string inputDir = Path.Combine(Environment.CurrentDirectory, "Documentation");
						string outputDir = Path.Combine(Environment.CurrentDirectory, "Output", "Documentation");
						
						// Configurer les options de génération de documentation en fonction des arguments
						if (args.Length > 1)
						{
							foreach (var arg in args.Skip(1))
							{
								if (arg.StartsWith("--input=", StringComparison.OrdinalIgnoreCase))
								{
									inputDir = arg.Substring("--input=".Length);
								}
								else if (arg.StartsWith("--output=", StringComparison.OrdinalIgnoreCase))
								{
									outputDir = arg.Substring("--output=".Length);
								}
							}
						}
						
						Logger.LogInfoMessage($"Génération de la documentation à partir de {inputDir} vers {outputDir}");
						
						var docGenerator = new Documentation.DocumentationGenerator(inputDir, outputDir);
						await docGenerator.GenerateAsync();
						
						Logger.LogSuccess($"Documentation générée avec succès dans {outputDir}");
						return;
					}
					else if (args[0].Equals("--pdf-cmyk", StringComparison.OrdinalIgnoreCase))
					{
						// #632 - Standalone Ghostscript CMYK + OutputIntent post-pass on an EXISTING bundle.
						// Runs ONLY ConverterMode.PdfCmykPostProcess: no harvest, no PDF regeneration - it
						// discovers the PDFs already under the Target directory and converts them in place.
						// Forces Release params so the pass is enabled even from a Debug build: the whole
						// point of this entry point is to apply Release-quality CMYK to a bundle regenerated
						// on a machine WITHOUT Ghostscript, from the one machine that has GS. Ghostscript must
						// be resolvable: either on PATH, or prepend the GS bin dir to PATH before launching
						// (the .NET child process inherits it). Unless every PDF is converted, the pass throws and
						// the run exits non-zero: a skipped PDF is a valid RGB file that nothing else would tell apart.
						Logger.LogTitle("Mode post-traitement CMYK des PDF (#632)");
						
						var cmykConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var cmykConfig = AssetConverterConfig.GetConfig(cmykConfigFileName, out var _);
						
						// Only the CMYK post-pass - replaces the default harvest+PDF Mode.
						cmykConfig.Mode = ConverterMode.PdfCmykPostProcess;
						// Enable the Release-gated CMYK stage regardless of the build configuration.
						cmykConfig.ForceReleaseParams = true;
						
						await cmykConfig.Apply().ConfigureAwait(false);
						return;
					}
					else if (args[0].Equals("--generate-owl", StringComparison.OrdinalIgnoreCase))
					{
						// Regenerate ONLY the OWL ontologies (Fallacies + Virtues) from the current CSV
						// datasets: no harvest, no PDF, no mindmap. Writes to <Target>/<lang>/Ontology/.
						// This is the reproducible way to refresh the committed docs/ontology/argumentum.owl
						// after taxonomy edits (e.g. the crossLink_* / AIF_attack* relational layers).
						// Mirrors --pdf-cmyk: a single-stage entry point replacing the default harvest+PDF Mode.
						Logger.LogTitle("Mode génération OWL (ontologies Fallacies + Virtues)");

						var owlGenConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var owlGenConfig = AssetConverterConfig.GetConfig(owlGenConfigFileName, out var _);

						owlGenConfig.Mode = ConverterMode.OwlGenerator;

						await owlGenConfig.Apply().ConfigureAwait(false);
						return;
					}
					else if (args[0].Equals("--regen-fallacy-mindmap-nodes", StringComparison.OrdinalIgnoreCase))
					{
						// #820 - Restore Fallacies mind-map click-to-define interactivity for all 8 languages.
						// Injects localized node attributes (class="node" + description/example/link/family/...) directly
						// into the EXISTING text-bearing Cards/Fallacies/Mindmaps/<lang>/Fallacies_<lang>.content.svg and
						// regenerates the integrated + external HTML from it. Standalone on purpose: no FreeMind, and it
						// NEVER runs the normal Mindmapper pipeline (which would re-derive content.svg from the
						// text-as-path canonical .svg and lose every node title). Run in Debug so the local included.html
						// template + FR-source CSV resolve. See #820 (root cause: items dropped + text-as-path source).
						Logger.LogTitle("Mode regen interactivite mindmaps Fallacies (#820)");

						var regenConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var regenConfig = AssetConverterConfig.GetConfig(regenConfigFileName, out var _);
						regenConfig.OverwriteExistingHtmlMaps = true; // force HTML wrappers to be rewritten from the injected SVG

						// Locate the repo root (holds Cards/Fallacies/Mindmaps) from the assembly location - CWD-independent.
						var repoRoot = AppContext.BaseDirectory;
						while (repoRoot != null && !Directory.Exists(Path.Combine(repoRoot, "Cards", "Fallacies", "Mindmaps")))
						{
							repoRoot = Directory.GetParent(repoRoot)?.FullName;
						}
						if (repoRoot == null)
						{
							throw new DirectoryNotFoundException("Could not locate repo root (Cards/Fallacies/Mindmaps).");
						}

						// Load the Fallacy taxonomy once (each item carries all language columns).
						var fallacyDataSet = regenConfig.DataSets.First(d => d.Name == KnownDataSets.FallaciesTaxonomy);
						var fallacyItems = (await Fallacy.LoadAsync(fallacyDataSet, regenConfig.UseDebugParams))
							.Cast<IMindMapItem>().ToList();
						Logger.Log($"Loaded {fallacyItems.Count} Fallacy items for node injection.");

						// The main (non-cards) Fallacies map carries the content.svg map with SetSVGNodeAttributes.
						var mapTemplate = regenConfig.FallacyMindMapCreatorConfig.DocumentConfigs
							.First(d => d.SVGMaps.Any(m => m.SetSVGNodeAttributes));

						var regenLanguages = new[] { "fr", "en", "ru", "pt", "es", "ar", "fa", "zh" };
						foreach (var lang in regenLanguages)
						{
							var contentSvgPath = Path.Combine(repoRoot, "Cards", "Fallacies", "Mindmaps", lang, $"Fallacies_{lang}.content.svg");
							if (!File.Exists(contentSvgPath))
							{
								Logger.LogWarning($"[{lang}] content.svg missing, skipped: {contentSvgPath}");
								continue;
							}

							// Localize a fresh clone of the map for this language (rewrites Desc/Example/Link/Famille expressions).
							var localizedMap = mapTemplate.CloneMindMap();
							foreach (var documentLocalization in regenConfig.LocalizationConfig.MindMapLocalization)
							{
								documentLocalization.DoReflectionTranslate(localizedMap, lang);
							}

							var nodeCount = await localizedMap.RegenerateInteractiveContentSvgAsync(fallacyItems, contentSvgPath, regenConfig, lang);
							Logger.LogSuccess($"[{lang}] injected {nodeCount} class=\"node\" -> {contentSvgPath}");

							// #2455 (P23-105): the links map carries the same link_* column as <a xlink:href>.
							RegenerateLinksSvgIfPresent(Path.Combine(repoRoot, "Cards", "Fallacies", "Mindmaps", lang, $"Fallacies_{lang}.links.svg"),
								lang, path => localizedMap.RegenerateLinksSvg(fallacyItems, path, lang));
						}

						// #2190 lot 2 — the FR-only cards variant (same 1408 nodes and 581 crosslinks as the
						// main map, measured 2026-11-16) must receive the same attribute injection, else its
						// committed wrappers keep the pre-lot-2 template and the rewrite surface stops at 32
						// wrappers instead of the 34 the freshness gate walks. Same mechanism as the main
						// loop, still no FreeMind: in-place injection + wrapper rewrite from the existing SVG.
						var cardsMapTemplate = regenConfig.FallacyMindMapCreatorConfig.DocumentConfigs
							.FirstOrDefault(d => d.InsertCardsThumbnails && d.SVGMaps.Any(m => m.SetSVGNodeAttributes));
						if (cardsMapTemplate != null)
						{
							var cardsContentSvgPath = Path.Combine(repoRoot, "Cards", "Fallacies", "Mindmaps", "fr",
								"Argumentum_Fallacies_MindMap_cards_fr.content.svg");
							if (File.Exists(cardsContentSvgPath))
							{
								var localizedCardsMap = cardsMapTemplate.CloneMindMap();
								foreach (var documentLocalization in regenConfig.LocalizationConfig.MindMapLocalization)
								{
									documentLocalization.DoReflectionTranslate(localizedCardsMap, "fr");
								}

								var cardsNodeCount = await localizedCardsMap.RegenerateInteractiveContentSvgAsync(fallacyItems, cardsContentSvgPath, regenConfig, "fr");
								Logger.LogSuccess($"[fr-cards] injected {cardsNodeCount} class=\"node\" -> {cardsContentSvgPath}");

								RegenerateLinksSvgIfPresent(Path.Combine(repoRoot, "Cards", "Fallacies", "Mindmaps", "fr", "Argumentum_Fallacies_MindMap_cards_fr.links.svg"),
									"fr-cards", path => localizedCardsMap.RegenerateLinksSvg(fallacyItems, path, "fr"));
							}
							else
							{
								Logger.LogWarning($"[fr-cards] content.svg missing, skipped: {cardsContentSvgPath}");
							}
						}

						return;
					}
					else if (args[0].Equals("--regen-virtue-mindmap-nodes", StringComparison.OrdinalIgnoreCase))
					{
						// #2455 (P23-105) - Virtues twin of --regen-fallacy-mindmap-nodes: re-injects the CSV columns
						// (link_* first of all) into the EXISTING content.svg and links.svg of the 8 languages, then
						// rewrites the two HTML wrappers of each. No FreeMind, no harvest: only valid when neither a
						// tree nor a wrapped title moved since the last FreeMind pass. Run in Debug (local templates).
						Logger.LogTitle("Mode regen interactivite et liens mindmaps Virtues (#2455)");

						var virtueNodesConfigFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var virtueNodesConfig = AssetConverterConfig.GetConfig(virtueNodesConfigFileName, out var _);
						virtueNodesConfig.OverwriteExistingHtmlMaps = true; // force HTML wrappers to be rewritten from the injected SVG

						var virtueNodesRepoRoot = AppContext.BaseDirectory;
						while (virtueNodesRepoRoot != null && !Directory.Exists(Path.Combine(virtueNodesRepoRoot, "Cards", "Fallacies", "Mindmaps")))
						{
							virtueNodesRepoRoot = Directory.GetParent(virtueNodesRepoRoot)?.FullName;
						}
						if (virtueNodesRepoRoot == null)
						{
							throw new DirectoryNotFoundException("Could not locate repo root (Cards/Fallacies/Mindmaps).");
						}

						var virtueDataSet = virtueNodesConfig.DataSets.First(d => d.Name == KnownDataSets.VirtuesTaxonomy);
						var virtueItems = (await Virtue.LoadAsync(virtueDataSet, virtueNodesConfig.UseDebugParams))
							.Cast<IMindMapItem>().ToList();
						Logger.Log($"Loaded {virtueItems.Count} Virtue items for node injection.");

						var virtueMapTemplate = virtueNodesConfig.VirtueMindMapCreatorConfig.DocumentConfigs
							.First(d => d.SVGMaps.Any(m => m.SetSVGNodeAttributes));

						foreach (var lang in new[] { "fr", "en", "ru", "pt", "es", "ar", "fa", "zh" })
						{
							var langDir = Path.Combine(virtueNodesRepoRoot, "Cards", "Fallacies", "Mindmaps", lang);
							var contentSvgPath = Path.Combine(langDir, $"Argumentum_Virtues_MindMap_{lang}.content.svg");
							if (!File.Exists(contentSvgPath))
							{
								Logger.LogWarning($"[{lang}] content.svg missing, skipped: {contentSvgPath}");
								continue;
							}

							var localizedMap = virtueMapTemplate.CloneMindMap();
							foreach (var documentLocalization in virtueNodesConfig.LocalizationConfig.MindMapLocalization)
							{
								documentLocalization.DoReflectionTranslate(localizedMap, lang);
							}

							var nodeCount = await localizedMap.RegenerateInteractiveContentSvgAsync(virtueItems, contentSvgPath, virtueNodesConfig, lang);
							Logger.LogSuccess($"[{lang}] injected {nodeCount} class=\"node\" -> {contentSvgPath}");

							RegenerateLinksSvgIfPresent(Path.Combine(langDir, $"Argumentum_Virtues_MindMap_{lang}.links.svg"),
								lang, path => localizedMap.RegenerateLinksSvg(virtueItems, path, lang));
						}

						return;
					}
					else if (args[0].Equals("--regen-virtue-mindmap-html", StringComparison.OrdinalIgnoreCase))
					{
						// #826 follow-up: ai-01 verdict PASS for Fallacies (16 HTML wrappers regenerated from the
						// svg-pan-zoom-restored templates), HOLD on Virtues because the same regen pass did NOT cover
						// Argumentum_Virtues_MindMap_<lang>.content.svg -> HTML. Root cause: --regen-fallacy-mindmap-nodes
						// only calls FallacyMindMapCreatorConfig; VirtueMindMapCreatorConfig uses the same corrected
						// templates (lines 68-77) but was not re-run in the fix cycle. Templates are good; only the
						// wrappers need rewriting.
						//
						// This handler mirrors --regen-fallacy-mindmap-nodes structurally BUT skips the SVG
						// node-attribute injection (Virtues content.svg is already correct; only the .html wrappers
						// need the svg-pan-zoom-bundled template). Run in Debug so the local
						// Cards/Fallacies/Mindmaps/{included,external}.html (already patched in the same branch) resolve
						// via the local repo path.
						Logger.LogTitle("Mode regen wrappers HTML mindmaps Virtues (#826 follow-up)");

						var regenConfigVirtueFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
						var regenConfigVirtue = AssetConverterConfig.GetConfig(regenConfigVirtueFileName, out var _);

						// Locate the repo root (holds Cards/Fallacies/Mindmaps) from the assembly location.
						var repoRootVirtue = AppContext.BaseDirectory;
						while (repoRootVirtue != null && !Directory.Exists(Path.Combine(repoRootVirtue, "Cards", "Fallacies", "Mindmaps")))
						{
							repoRootVirtue = Directory.GetParent(repoRootVirtue)?.FullName;
						}
						if (repoRootVirtue == null)
						{
							throw new DirectoryNotFoundException("Could not locate repo root (Cards/Fallacies/Mindmaps).");
						}

						// Load both templates (local repo paths, already svg-pan-zoom-restored by #826 fix).
						var includedTemplatePath = Path.Combine(repoRootVirtue, "Cards", "Fallacies", "Mindmaps", "included.html");
						var externalTemplatePath = Path.Combine(repoRootVirtue, "Cards", "Fallacies", "Mindmaps", "external.html");
						if (!File.Exists(includedTemplatePath) || !File.Exists(externalTemplatePath))
						{
							throw new FileNotFoundException($"Templates missing: {includedTemplatePath} or {externalTemplatePath}");
						}
						var includedTemplate = await File.ReadAllTextAsync(includedTemplatePath);
						var externalTemplate = await File.ReadAllTextAsync(externalTemplatePath);

						// Sanity: templates must already carry the svg-pan-zoom bundle (#826 fix). Abort loudly if not
						// — better to fail than to regenerate bugged HTML silently.
						if (!includedTemplate.Contains("svg-pan-zoom v3.6.2") || !externalTemplate.Contains("svg-pan-zoom v3.6.2"))
						{
							throw new InvalidOperationException("Templates do not carry svg-pan-zoom v3.6.2 bundle; abort before regenerating bugged HTML. Apply the template fix first.");
						}

						// #457 T4b: the wrapper <title> is declared data, resolved from the same
						// config the production writer reads — never a second hardcoded copy here.
						var virtueWrapperTitles = regenConfigVirtue.VirtueMindMapCreatorConfig.DocumentConfigs
							.SelectMany(d => d.SVGMaps)
							.FirstOrDefault(m => m.HtmlWrapperTitles.Count > 0)?.HtmlWrapperTitles
							?? new Dictionary<string, string>();

							// #2652 (P24-153): the wrapper descriptions are declared data too, read from the
							// same config as the titles - never a second hardcoded copy here.
							var virtueWrapperDescriptions = regenConfigVirtue.VirtueMindMapCreatorConfig.DocumentConfigs
								.SelectMany(d => d.SVGMaps)
								.FirstOrDefault(m => m.HtmlWrapperDescriptions.Count > 0)?.HtmlWrapperDescriptions
								?? new Dictionary<string, string>();

						var regenLanguagesVirtue = new[] { "fr", "en", "ru", "pt", "es", "ar", "fa", "zh" };
						foreach (var lang in regenLanguagesVirtue)
						{
							var langDir = Path.Combine(repoRootVirtue, "Cards", "Fallacies", "Mindmaps", lang);
							var contentSvgPath = Path.Combine(langDir, $"Argumentum_Virtues_MindMap_{lang}.content.svg");
							var extSvgRelative = $"Argumentum_Virtues_MindMap_{lang}.content.svg";

							if (!File.Exists(contentSvgPath))
							{
								Logger.LogWarning($"[{lang}] content.svg missing, skipped: {contentSvgPath}");
								continue;
							}

							var contentSvg = await File.ReadAllTextAsync(contentSvgPath);

							// #457 T4b: dir=<DirectionFor(lang)> and <title> are both applied by the helper.
							var wrapperTitle = MindMapHtmlWrapper.ResolveWrapperTitle(virtueWrapperTitles, lang);
							if (!MindMapHtmlWrapper.HasWrapperTitleFor(virtueWrapperTitles, lang))
							{
								Logger.LogWarning(
									$"[{lang}] no wrapper title declared; resolved '{wrapperTitle ?? "<empty>"}' " +
									$"through the '{MindMapHtmlWrapper.WrapperTitleFallbackLanguage}' fallback (#457 T4b).");
							}

							// #2652 (P24-153): the description (og:description / twitter:description).
							var wrapperDescription = MindMapHtmlWrapper.ResolveWrapperDescription(virtueWrapperDescriptions, lang);
							if (!MindMapHtmlWrapper.HasWrapperDescriptionFor(virtueWrapperDescriptions, lang))
							{
								Logger.LogWarning(
									$"[{lang}] no wrapper description declared; resolved '{wrapperDescription ?? "<empty>"}' " +
									$"through the '{MindMapHtmlWrapper.WrapperTitleFallbackLanguage}' fallback (#2652).");
							}

							// Included (inline SVG) wrapper.
							var includedHtml = MindMapHtmlWrapper.FormatWrapper(includedTemplate, extSvgRelative, contentSvg, lang, wrapperTitle, wrapperDescription);
							var includedOutPath = Path.Combine(langDir, $"Argumentation_Virtues_{lang}.html");
							await File.WriteAllTextAsync(includedOutPath, includedHtml, System.Text.Encoding.UTF8);

							// External (<object data="...">) wrapper.
							var externalHtml = MindMapHtmlWrapper.FormatWrapper(externalTemplate, extSvgRelative, contentSvg, lang, wrapperTitle, wrapperDescription);
							var externalOutPath = Path.Combine(langDir, $"Argumentation_Virtues_{lang}_ext.html");
							await File.WriteAllTextAsync(externalOutPath, externalHtml, System.Text.Encoding.UTF8);

							Logger.LogSuccess($"[{lang}] regenerated 2 wrappers (included + external) for Argumentation_Virtues_{lang}");
						}

						return;
					}
				}

				// #134 (P23-89): the harvest parallelism is read BEFORE the configuration file, so a
				// malformed --harvest-parallelism stops the run before any file is written or any
				// harvest starts. The sub-commands above return earlier; the option is refused after them.
				if (!HarvestParallelismArgument.TryParse(args, out var harvestParallelism, out var harvestParallelismError))
				{
					Logger.Log(harvestParallelismError, MessageType.Problem);
					Environment.ExitCode = 1; // #1609: a run that failed must EXIT non-zero.
					return;
				}

				var configFileName = Path.Combine(Environment.CurrentDirectory, "AssetConverterConfig.json");
				var config = AssetConverterConfig.GetConfig(configFileName, out var newConfig);
				if (newConfig && IsInteractive)
				{
					Logger.LogInstructions($"If you wish to edit the configuration file, then close this window and relaunch application after applying edits to the configuration file.\n If you wish to run the default configuration, press any key.");
					
					Console.ReadKey();
				}
				
				// #134 (P23-89): the argument (if any) overrides the two harvest degrees before anything
				// reads them; the line below states what the harvest will actually run with.
				harvestParallelism?.ApplyTo(config.WebBasedGeneratorConfig);
				Logger.Log(HarvestParallelismArgument.Describe(config.WebBasedGeneratorConfig, harvestParallelism != null));

				await config.Apply().ConfigureAwait(false);

				
				Logger.Log($"Generation finished.");
				// Logger.LogInstructions($"Thanks for the ride. \nLet's now check those files located in {Environment.CurrentDirectory}\nPress any key to close");

				// Afficher l'aide pour la validation de taxonomie, d'ontologie OWL et des cartes
				/* Logger.LogExplanations("Pour exécuter les tests de validation de taxonomie, utilisez la commande suivante :\n" +
					"Argumentum.AssetConverter.exe --validate-taxonomy [options]\n\n" +
					"Options disponibles :\n" +
					"  --structure    : Valide uniquement la structure de la taxonomie\n" +
					"  --translations : Valide uniquement la complétude des traductions\n" +
					"  --terminology  : Valide uniquement la cohérence terminologique\n\n" +
					"Sans option, tous les tests de validation seront exécutés.\n\n" +
					"Pour exécuter les tests de validation de l'ontologie OWL, utilisez la commande suivante :\n" +
					"Argumentum.AssetConverter.exe --validate-owl [options]\n\n" +
					"Options disponibles :\n" +
					"  --structure   : Valide uniquement la structure de l'ontologie\n" +
					"  --annotations : Valide uniquement les annotations multilingues\n" +
					"  --mappings    : Valide uniquement les mappings avec l'ontologie AIF\n\n" +
					"Sans option, tous les tests de validation seront exécutés.\n\n" +
					"Pour exécuter les tests de validation des cartes générées, utilisez la commande suivante :\n" +
					"Argumentum.AssetConverter.exe --validate-cards [options]\n\n" +
					"Options disponibles :\n" +
					"  --existence   : Valide uniquement l'existence des fichiers de cartes\n" +
					"  --quality     : Valide uniquement la qualité des images de cartes\n" +
					"  --consistency : Valide uniquement la cohérence multilingue des cartes\n\n" +
					"Sans option, tous les tests de validation seront exécutés.\n\n" +
					"Pour exécuter le système de validation continue, utilisez la commande suivante :\n" +
					"Argumentum.AssetConverter.exe --continuous-validation [options]\n\n" +
					"Options disponibles :\n" +
					"  --interval N  : Définit l'intervalle de validation automatique en minutes (N)\n" +
					"  --watch       : Active la surveillance des fichiers pour déclencher des validations automatiques\n" +
					"  --no-watch    : Désactive la surveillance des fichiers\n" +
					"  --taxonomy    : Valide uniquement la taxonomie\n" +
					"  --owl         : Valide uniquement l'ontologie OWL\n" +
					"  --cards       : Valide uniquement les cartes générées\n\n" +
					"Sans option, tous les types de validation seront exécutés selon la configuration par défaut.\n\n" +
					"Pour générer un rapport de couverture des traductions, utilisez la commande suivante :\n" +
					"Argumentum.AssetConverter.exe --translation-coverage [options]\n\n" +
					"Options disponibles :\n" +
					"  --languages fr,en,ru,pt : Spécifie les langues à analyser (séparées par des virgules)\n" +
					"  --fields Text,Desc,Example,Link : Spécifie les types de champs à analyser (séparés par des virgules)\n" +
					"  --threshold N : Définit le seuil minimum de couverture acceptable (en pourcentage)\n" +
					"  --no-charts : Désactive la génération des graphiques de progression\n\n" +
					"Sans option, toutes les langues et tous les types de champs seront analysés selon la configuration par défaut.\n\n" +
					"Pour optimiser les paramètres de parallélisme, utilisez la commande suivante :\n" +
					"Argumentum.AssetConverter.exe --optimize-parallelism [options]\n\n" +
					"Options disponibles :\n" +
					"  --run-before-generation    : Exécute l'optimisation avant chaque génération\n" +
					"  --no-run-before-generation : Désactive l'exécution automatique avant génération\n" +
					"  --dynamic-adjustment       : Active l'ajustement dynamique pendant la génération\n" +
					"  --no-dynamic-adjustment    : Désactive l'ajustement dynamique pendant la génération\n" +
					"  --monitoring-interval N    : Définit l'intervalle de surveillance en secondes (N)\n" +
					"  --target-cpu-usage N       : Définit le pourcentage cible d'utilisation du CPU (N)\n" +
					"  --target-memory-usage N    : Définit le pourcentage cible d'utilisation de la mémoire (N)\n" +
					"  --detailed-report          : Active la génération d'un rapport détaillé\n" +
					"  --no-detailed-report       : Désactive la génération d'un rapport détaillé\n\n" +
					"Sans option, l'optimisation sera exécutée avec les paramètres par défaut.\n\n" +
					"Pour générer la documentation HTML à partir des fichiers Markdown, utilisez la commande suivante :\n" +
					"Argumentum.AssetConverter.exe --generate-documentation [options]\n\n" +
					"Options disponibles :\n" +
					"  --input=<chemin>  : Spécifie le répertoire contenant les fichiers Markdown (par défaut: ./Documentation)\n" +
					"  --output=<chemin> : Spécifie le répertoire de sortie pour les fichiers HTML (par défaut: ./Output/Documentation)\n\n" +
					"La documentation générée inclut une table des matières, un index de recherche et une navigation conviviale."); */
			}
			catch (Exception e)
			{
				Logger.LogException(e);
				// #1609: a run that failed must EXIT non-zero — downstream tooling (watchers, schedulers,
				// CMYK passes) reads the exit code, and "the log is the only judge" was the symptom, not the design.
				Environment.ExitCode = 1;

			}
		}

		/// <summary>#2455 (P23-105): refreshes a links.svg in place, or says that it is missing.</summary>
		private static void RegenerateLinksSvgIfPresent(string linksSvgPath, string label, Func<string, int> regenerate)
		{
			if (!File.Exists(linksSvgPath))
			{
				Logger.LogWarning($"[{label}] links.svg missing, skipped: {linksSvgPath}");
				return;
			}
			Logger.LogSuccess($"[{label}] refreshed {regenerate(linksSvgPath)} links -> {linksSvgPath}");
		}

	}
}
