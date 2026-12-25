using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Linq.Dynamic.Core;
using System.Linq.Dynamic.Core.CustomTypeProviders;
using System.Linq.Expressions;
using System.Reflection;
using System.Runtime.Serialization;
using System.Text.Json.Serialization;
using System.Text.RegularExpressions;
using System.Web;
using System.Xml.Linq;
using System.Xml.Serialization;
using System.Xml;
using System.Xml.Xsl;
using ImageMagick;
using Spectre.Console;
using System.Text;
using System.Threading.Tasks;
using System.Diagnostics;
using System.Threading;
using Color = System.Drawing.Color;
using Argumentum.AssetConverter.Entities;

namespace Argumentum.AssetConverter.Mindmapper
{
    public class VirtueMindMapDocumentConfig : VirtueDocumentConfigBase
	{
		public MindMapFormat Format { get; set; } = MindMapFormat.Freemind;
		// Trying to making sure the assemblies get published
		private static readonly System.Diagnostics.StackTrace temp1 = new();
		private static readonly System.Drawing.Color temp2 = Color.AliceBlue;

		// #636 §2: reference the raw FR-suffixed property so MindMapLocalization StaticConversions can rewrite it per language (TitleFr→TitleEn/Ru/Pt/Es). FR is a no-op (item.Text => TitleFr).
		const string DefaultTitleExpression = @"{item.TitleFr}";

		public string TitleExpression { get; set; } = DefaultTitleExpression;

		[IgnoreDataMember]
		[JsonIgnore]
		public Func<IMindMapItem, string> TitleFunc
		{
			get
			{
				return item =>
				{
					
					var expression = TitleExpression;
					var title = expression.Interpolate(new Dictionary<string, object>() { { "item", item } });
					if (AddNodePath)
					{
						title = $"{item.Path} - {title}";
					}
					return title;
				};
			}
		}

		public bool AddNodePath { get; set; } = false;


		const string DefaultFamilleExpression = @"{item.FamilyFr}";
		public string FamilleExpression { get; set; } = DefaultFamilleExpression;

		[IgnoreDataMember]
		[JsonIgnore]
		public Func<IMindMapItem, string> FamilleFunc
		{
			get
			{
				return item => FamilleExpression.Replace("fallacy.", "item.").Interpolate(new Dictionary<string, object>() { { "item", item } }); // $"{item.TextFr}";
			}
		}


		const string DefaultSousFamilleExpression = @"{item.SubfamilyFr}";
		public string SousFamilleExpression { get; set; } = DefaultSousFamilleExpression;

		[IgnoreDataMember]
		[JsonIgnore]
		public Func<IMindMapItem, string> SousFamilleFunc
		{
			get
			{
				return item => SousFamilleExpression.Replace("fallacy.", "item.").Interpolate(new Dictionary<string, object>() { { "item", item } }); // $"{item.TextFr}";
			}
		}


		const string DefaultSoussousFamilleExpression = @"{item.SubsubfamilyFr}";
		public string SoussousFamilleExpression { get; set; } = DefaultSoussousFamilleExpression;

		[IgnoreDataMember]
		[JsonIgnore]
		public Func<IMindMapItem, string> SoussousFamilleFunc
		{
			get
			{
				return item => SoussousFamilleExpression.Replace("fallacy.", "item.").Interpolate(new Dictionary<string, object>() { { "item", item } }); // $"{item.TextFr}";
			}
		}

		public string DescriptionExpression { get; set; } =
@"
<p>
    {HttpUtility.HtmlEncode(item.DescriptionFr)}
</p>
";

		[IgnoreDataMember]
		[JsonIgnore]
		public Func<IMindMapItem, string> DescFunc
		{
			get
			{
				return item => DescriptionExpression.Replace("fallacy.", "item.").Interpolate(new Dictionary<string, object>() { { "item", item } }); // $"<font size='4'>{HttpUtility.HtmlEncode(item.Description)}</font>";
			}
		}


		public string CardExpression { get; set; } =
			@"
<p>
    <img src=""{mindMap.GetThumbnailsPath(item)}"" width=""60"" height=""60""/>" + DefaultTitleExpression + @"
</p>
";


		[IgnoreDataMember]
		[JsonIgnore]
		public Func<IMindMapItem, string> CardFunc
		{
			get
			{
				return item => CardExpression.Replace("fallacy.", "item.").Replace("fallacy", "item").Interpolate(new Dictionary<string, object>() { { "mindMap", this }, { "item", item } }); // $"<font size='4'>{HttpUtility.HtmlEncode(item.Description)}</font>";
			}
		}



		public string ExampleExpression { get; set; } =
@"
<p>
    <i>{HttpUtility.HtmlEncode(item.Example)}</i>
</p>
";


		[IgnoreDataMember]
		[JsonIgnore]
		public Func<IMindMapItem, string> ExampleFunc
		{
			get
			{
				return item => ExampleExpression.Replace("fallacy.", "item.").Interpolate(new Dictionary<string, object>() { { "item", item } }); // $"<i>{HttpUtility.HtmlEncode(item.Example)}</i>";
			}
		}



		public string LinkExpression { get; set; } = @"{item.LinkFrFallback}";


		[IgnoreDataMember]
		[JsonIgnore]
		public Func<IMindMapItem, string> LinkFunc
		{
			get
			{
				return item => LinkExpression.Replace("fallacy.", "item.").Replace("fallacy", "item").Interpolate(new Dictionary<string, object>() { { "item", item } }); // $"{item.Link}";
			}
		}

		public string ThumbnailsPathExpression { get; set; } = @"Target/Images/density-0/Fallacies-Web-Thumbnails/argumentum_{item.Path}_{item.Text.ToLower().Replace("" "",""_"")}.png";


		public string GetThumbnailsPath(IMindMapItem item)
		{
			return ThumbnailsPathFunc(item);
		}


		private Func<IMindMapItem, string> _Thumbnails;
		


		[IgnoreDataMember]
		[JsonIgnore]
		public Func<IMindMapItem, string> ThumbnailsPathFunc
		{
			get
			{
				return _Thumbnails ??= item =>
					ThumbnailsPathExpression.Replace("fallacy.", "item.").Interpolate(new Dictionary<string, object>() { { "item", item } }); // $"{item.Text}";
			}
			set
			{
				_Thumbnails = value;
			}
		}


		public int NbBranchesRight { get; set; } = 2;

		public Dictionary<int, string> Colors { get; set; } = new Dictionary<int, string>()
		{
			{1, "#8605ab"},
			{2, "#ff66eb"},
			{3, "#08af93"},
			{4, "#8dc801"},
			{5, "#0054a4"},
			{6, "#ffc307"},
			{7, "#dc0f0a"},

		};


		public List<int> FontSizes { get; set; } = new List<int>(new[] { 60, 60, 50, 40, 30, 30, 25, 23, 23, 23, 23 });


		public List<int> EdgeSizes { get; set; } = new List<int>(new[] { 20, 10, 5, 1});


		public bool InsertCardsThumbnails { get; set; }


		public string ThumbnailsCardSetName { get; set; }

		/// <summary>
		/// #1197: hard bound on the longest edge (px) of the PNG the .mm references — see
		/// <see cref="MindMapThumbnailVariant"/>. Symmetric with the Fallacies config.
		/// </summary>
		public int ThumbnailsMaxEdge { get; set; } = MindMapThumbnailVariant.DefaultMaxEdge;

		public string ThumbnailsFileNamePattern { get; set; } = "_{item.Path}..";


		public List<SVGFreemindMap> SVGMaps { get; set; } = new List<SVGFreemindMap>();

		public bool KeepOriginalSVG { get; set; } = true;

		public CrossLink CrossLinks { get; set; } = CrossLink.None;

		public string MatchThumbnailsName(string targetDirectory, IMindMapItem item)
		{
			var fileNames = Directory.GetFiles(targetDirectory);
			var thumbnailsFallacyPattern = ThumbnailsFileNamePattern.Replace("fallacy.", "item.").Interpolate(
				new Dictionary<string, object>() { { "item", item } });
			return fileNames.FirstOrDefault(fileName => fileName.Contains(thumbnailsFallacyPattern));
		}


		public override async Task GenerateMindMapFile(IList objects, AssetConverterConfig config, string targetDirectory, string language)
		{
			var mindMapItems = objects.Cast<IMindMapItem>().ToList();
			if (string.IsNullOrEmpty(language))
				language = config.LocalizationConfig.DefaultLanguage;


			var fileName = DocumentName;
			if (!string.IsNullOrEmpty(targetDirectory))
			{
				fileName = Path.Combine(targetDirectory, fileName);

			}
			var documentPath = Path.Combine(targetDirectory, DocumentName);

			CreateFreemindmap(mindMapItems, config, language, documentPath, fileName);
			
			await ProcessSvgFilesAsync(mindMapItems, fileName, config, config.EnableSVGPrompt, language);
		}

		private void CreateFreemindmap(IList<IMindMapItem> mindMapItems, AssetConverterConfig config, string language, string documentPath, string fileName)
		{
			if (File.Exists(documentPath) && !config.OverwriteExistingDocs)
			{
				Logger.Log($"Skip existing Mindmap: {documentPath}");
			}
			else
			{
				Logger.Log($"Creating Freemind mind map {DocumentName}");
				FreemindMap freemindMap;
				if (Format == MindMapFormat.Freeplane)
				{
					freemindMap = new FreeplaneMap();
				}
				else
				{
					freemindMap = new FreemindMap();
				}
				
				var nodesByPath = new Dictionary<string, Node>(mindMapItems.Count);
				CreateMindMapNodes(freemindMap, mindMapItems, nodesByPath, config, language);


				SerializeMindMapAsync(freemindMap, fileName);

				var svgPath = Path.ChangeExtension(fileName, "svg");
				TryAutomateSvgConversion(fileName, svgPath, config, config.EnableSVGPrompt);
			}
		}

		private bool TryAutomateSvgConversion(string sourceMmPath, string destinationSvgPath, AssetConverterConfig config, bool isInteractive = true)
		{
			// #458 reprise (décision c.5977924514) : le repli XSLT est RETIRÉ — aligné sur
			// les sophismes (75a049d3, même raison). Sa production était la voie morte #184
			// (NaN ×nœuds, page blanche entrée dans #1740 sous un LogSuccess). Une panne
			// FreeMind laisse maintenant 0 SVG, enregistré pour le résumé de fin de passe,
			// et la passe échoue ([MINDMAP-PARTIAL]) au lieu de livrer une page blanche.
			if (FallacyMindMapDocumentConfig.TryFreeMindSvgExport(sourceMmPath, destinationSvgPath, config))
				return true;

			FallacyMindMapDocumentConfig.RecordMissingSvgExport(destinationSvgPath);
			return false;
		}


		private void CreateMindMapNodes(FreemindMap freemindMap, IList<IMindMapItem> mindMapItems, Dictionary<string, Node> nodesByPath, AssetConverterConfig config, string language)
		{
			// #1181: the Identity text-matching branch (previous enum generation, never enabled) was
			// removed with the corpus-verb alignment. The Virtues taxonomy DOES declare the 8
			// crossLink_* columns (mapped in Virtue.cs; Leverages/Allows/IsRelatedTo filled with
			// virtue paths, Opposes with inter-deck Fallacies PKs) — no arrows are drawn because
			// the Virtues creator never enables CrossLinks (stays None by default, unlike
			// FallacyMindMapCreatorConfig which sets CrossLink.All), so the list below stays
			// empty by choice, not by missing data (#1614).
			foreach (var item in mindMapItems)
			{
				if (string.IsNullOrEmpty(item.PK)) continue;

				var localPath = item.Path;

				List<(CrossLink crossLinkType, List<IMindMapItem> targets)> crossLinks = new();

				var itemNode = CreateNode(item, config, language, crossLinks.ToArray());
				nodesByPath[localPath] = itemNode;

				var lastDotIndex = localPath.LastIndexOf('.');
				int familyNb;
				if (lastDotIndex > -1)
				{
					familyNb = int.Parse(item.Path[0].ToString(), CultureInfo.InvariantCulture);
					var parentPath = localPath[..lastDotIndex];
					var parentNode = nodesByPath[parentPath];
					parentNode.Nodes.Add(itemNode);
				}
				else
				{
					familyNb = int.Parse(localPath);
					AddNodeToFreemindMap(freemindMap, itemNode, familyNb);
				}

				SetNodeStyle(itemNode, item, familyNb);
			}
		}

		

		private Node CreateNode(IMindMapItem item, AssetConverterConfig config, string language, params (CrossLink crossLinkType, List<IMindMapItem> targets)[] crossLinks)
		{
			var itemNode = new Node { TEXT = TitleFunc(item) };
			itemNode.ID = item.Id;
			var link = LinkFunc(item);
			if (!string.IsNullOrEmpty(link))
			{
				itemNode.LINK = link;
				// #1471: badge the node when the served link is a cross-language fallback
				// (link_xx empty, cascade served link_en / link_fr) — same contract as the
				// Fallacies side. #2275: the SVG pairing matches on THIS composed text (see
				// WrittenNodeTextFunc), no longer on the bare title.
				var badge = MindMapLinkBadge.GetBadge(item, language);
				if (badge.Length > 0)
				{
					itemNode.TEXT += badge;
				}
			}

			var descRichContent = CreateRichContent(item);
			itemNode.Richcontents.Add(descRichContent);

			if (item.Carte.HasValue)
			{
				AddCardIcon(item, itemNode, config, language);
			}

			foreach (var crossLink in crossLinks)
			{
				foreach (var target in crossLink.targets)
				{
					var crossLinkNode = new Arrowlink();
					crossLinkNode.StartArrow = "Default";
					crossLinkNode.EndArrow = "Default";
					crossLinkNode.StartInclination = "892;0;";
					crossLinkNode.EndInclination = "892;0;";
					crossLinkNode.Destination = target.Id;
					crossLinkNode.Color = FallacyMindMapDocumentConfig.GetCrossLinkColor(crossLink.crossLinkType);
					itemNode.Arrowlinks.Add(crossLinkNode);

				}
			}


			return itemNode;
		}

		private Richcontent CreateRichContent(IMindMapItem item)
		{
			var descDoc = new XmlDocument();
			descDoc.LoadXml($"{DescFunc(item)}");

			var descRichContent = new Richcontent { TYPE = "NOTE" };
			descRichContent.Html.Body.Elements.Add(descDoc.DocumentElement);

			descDoc.LoadXml($"{ExampleFunc(item)}");
			descRichContent.Html.Body.Elements.Add(descDoc.DocumentElement);

			return descRichContent;
		}

		private void AddNodeToFreemindMap(FreemindMap freemindMap, Node fallacyNode, int familyNb)
		{
			if (familyNb == 0)
			{
				fallacyNode.ID = "ID_706669011";
				freemindMap.Node = fallacyNode;
			}
			else
			{
				fallacyNode.POSITION = familyNb > NbBranchesRight && familyNb <= 6 ? "left" : "right";
				freemindMap.Node.Nodes.Add(fallacyNode);
			}
		}

		private void SetNodeStyle(Node node, IMindMapItem item, int familyNb)
		{
			if (item.Depth < FontSizes.Count)
			{
				node.Font = new Font() { Size = FontSizes[item.Depth].ToString() };
			}

			if (item.Depth < EdgeSizes.Count)
			{



				if (familyNb > 0)
				{
					node.Edge = new Edge() { WIDTH = EdgeSizes[item.Depth - 1].ToString(CultureInfo.InvariantCulture) };
					node.Edge.COLOR = Colors[familyNb];
					node.BACKGROUND_COLOR = HLSColor.GetLighterColor(Colors[familyNb]);
				}

				node.STYLE = "bubble";
			}
			else
			{
				node.STYLE = "fork";
				if (item.Depth == EdgeSizes.Count)
				{
					node.Edge = new Edge() { WIDTH = EdgeSizes[item.Depth - 1].ToString(CultureInfo.InvariantCulture) };
				}
			}

			if (item.Depth <= EdgeSizes.Count)
			{
				node.Font.BOLD = "true";
			}

			if (item.Depth >= EdgeSizes.Count)
			{
				node.COLOR = HLSColor.GetDarkerColor(Colors[familyNb]);
			}
		}

		// Titles found stale in the content SVG; its links twin carries no pk and is retitled from this plan.
		private List<MindMapSvgBadgeReconciler.TitleChange> pendingTitleChanges;

		/// <summary>
		/// Resolves the thumbnail path embedded in the .mm for <paramref name="item"/>, relative to
		/// the document directory. #1197: routes at a bounded variant — see
		/// <see cref="MindMapThumbnailVariant"/>. Symmetric with the Fallacies config.
		/// </summary>
		public string ResolveThumbnailPathForItem(AssetConverterConfig assetConverterConfig, string language, IMindMapItem item)
		{
			var cardSetDirectory = ImageHelper.GetImageFolder(assetConverterConfig, this, language, ThumbnailsCardSetName);
			var imageFileName = MatchThumbnailsName(cardSetDirectory, item);
			if (string.IsNullOrEmpty(imageFileName))
			{
				Logger.LogProblem($"No thumbnail for item {TitleFunc(item)} in directory {cardSetDirectory}");
				return imageFileName;
			}

			imageFileName = MindMapThumbnailVariant.EnsureBoundedVariant(
				imageFileName,
				MindMapThumbnailVariant.GetVariantDirectory(cardSetDirectory),
				ThumbnailsMaxEdge);
			var targetDirectory = assetConverterConfig.GetDocumentDirectory(language);
			return imageFileName.GetRelativePathFrom(targetDirectory);
		}

		private void AddCardIcon(IMindMapItem item, Node node, AssetConverterConfig assetConverterConfig, string language)
		{
			node.Icons.Add(new Icon() { BUILTIN = $"full-{item.Carte}" });

			if (InsertCardsThumbnails )
			{
				var cardSetConfig = assetConverterConfig.WebBasedGeneratorConfig.CardSets.FirstOrDefault(c => c.Name == this.ThumbnailsCardSetName, null);
				if (cardSetConfig != null)
				{
					this.ThumbnailsPathFunc = objItem => ResolveThumbnailPathForItem(assetConverterConfig, language, item);
				}

				var cardDoc = new XmlDocument();
				cardDoc.LoadXml($"{CardFunc(item)}");
				var cardRichContent = new Richcontent();
				node.Richcontents.Add(cardRichContent);
				cardRichContent.TYPE = "NODE";
				cardRichContent.Html.Body.Elements.Add(cardDoc.DocumentElement);
			}
		}


		
		private static void SerializeMindMapAsync(FreemindMap toReturn, string fileName)
		{
			var serializer = new XmlSerializer(typeof(FreemindMap));

			using (var fs = File.Create(fileName))
			{
				XmlWriterSettings writerSettings = new() { Indent = true, OmitXmlDeclaration = true };
				using var writer = XmlWriter.Create(fs, writerSettings);
				serializer.Serialize(writer, toReturn);
			}


			Logger.LogSuccess($"Mind map {fileName} successfully generated!");
		}
		private async Task ProcessSvgFilesAsync(IList<IMindMapItem> mindMapItems, string fileName,
			AssetConverterConfig webBasedGeneratorConfig, bool enableSvgUpdates, string language)
		{
			string svgFilePath = Path.ChangeExtension(fileName, "svg");


			foreach (var svgFreemindMap in SVGMaps)
			{
				var svgSavedFilePath = Path.ChangeExtension(svgFilePath, svgFreemindMap.DocumentName);
				Func<Task<string>> svgLoader;
				if (File.Exists(svgSavedFilePath) && !webBasedGeneratorConfig.OverwriteExistingDocs)
				{
					Logger.Log($"Skipping existing processed SVG: {svgSavedFilePath}");
					svgLoader = async () => await File.ReadAllTextAsync(svgSavedFilePath);
				}
				else
				{

					if (!File.Exists(svgFilePath))
					{
						if (enableSvgUpdates)
						{
							await DisplaySvgFileNotFoundMessage(svgFilePath);
						}
						else
						{
							Logger.LogWarning($"File {svgFilePath} not found and skipped. Automatic conversion failed. Switch \"EnableSVGPrompt\" on for Freemind-assisted SVG generation.");
						}
					}

					if (!File.Exists(svgFilePath))
					{
						return;
					}
					XDocument svgDoc = XDocument.Load(svgFilePath);

					if (!string.IsNullOrEmpty(svgFreemindMap.SvgViewBox))
					{
						svgDoc.Root.SetAttributeValue("viewBox", svgFreemindMap.SvgViewBox);
					}
					if (!string.IsNullOrEmpty(svgFreemindMap.SvgWidth))
					{
						svgDoc.Root.SetAttributeValue("width", svgFreemindMap.SvgWidth);
					}
					if (!string.IsNullOrEmpty(svgFreemindMap.SvgHeight))
					{
						svgDoc.Root.SetAttributeValue("height", svgFreemindMap.SvgHeight);
					}

					XNamespace svgNamespace = "http://www.w3.org/2000/svg";
					XNamespace xlinkNamespace = "http://www.w3.org/1999/xlink";

					UpdateSvgWithItems(svgFreemindMap, mindMapItems, svgDoc, svgNamespace, xlinkNamespace, language);


					svgLoader = () => Task.FromResult(GetSvgContent(svgDoc));


					File.WriteAllText(svgSavedFilePath, svgLoader().GetAwaiter().GetResult(), Encoding.UTF8);
					Logger.LogSuccess($"SVG file with detailed content {svgSavedFilePath} successfully saved");

				}

				await MindMapSvgWrapperWriter.GenerateHtmlSvgWrappers(svgFreemindMap, webBasedGeneratorConfig, svgSavedFilePath, svgLoader, language);



			}

			if (!this.KeepOriginalSVG && File.Exists(svgFilePath))
			{
				File.Delete(svgFilePath);
			}

		}
		
		/// <summary>
		/// #2455 (P23-105) — twin of <see cref="FallacyMindMapDocumentConfig.RegenerateInteractiveContentSvgAsync"/>:
		/// re-injects the localized node attributes into an EXISTING <c>*.content.svg</c> and rewrites its two
		/// HTML wrappers. No FreeMind. The map MUST already be localized for <paramref name="language"/>.
		/// </summary>
		public async Task<int> RegenerateInteractiveContentSvgAsync(
			IList<IMindMapItem> items, string contentSvgPath, AssetConverterConfig config, string language)
		{
			var contentMap = MindMapSvgInPlaceInjection.RequireMap(SVGMaps, m => m.SetSVGNodeAttributes, "SetSVGNodeAttributes", DocumentName);
			var source = XDocument.Parse(File.ReadAllText(contentSvgPath));
			pendingTitleChanges = MindMapSvgBadgeReconciler.PlanTitles(source, items, source.Root.Name.Namespace, TitleFunc);
			var svgDoc = MindMapSvgInPlaceInjection.Inject(contentMap, items, contentSvgPath, language, TitleFunc, UpdateSvgWithItems, pendingTitleChanges);

			await MindMapSvgWrapperWriter.GenerateHtmlSvgWrappers(contentMap, config, contentSvgPath,
				() => Task.FromResult(GetSvgContent(svgDoc)), language);

			return MindMapSvgInPlaceInjection.CountInteractiveNodes(svgDoc);
		}

		/// <summary>#2455 (P23-105) — twin of <see cref="FallacyMindMapDocumentConfig.RegenerateLinksSvg"/>.</summary>
		public int RegenerateLinksSvg(IList<IMindMapItem> items, string linksSvgPath, string language)
		{
			var linksMap = MindMapSvgInPlaceInjection.RequireMap(SVGMaps, m => m.WrapNodeByLink, "WrapNodeByLink", DocumentName);
			return MindMapSvgInPlaceInjection.CountLinkedNodes(
				MindMapSvgInPlaceInjection.Inject(linksMap, items, linksSvgPath, language, TitleFunc, UpdateSvgWithItems, pendingTitleChanges));
		}

		private static async Task DisplaySvgFileNotFoundMessage(string svgFilePath)
		{
			if (Program.IsInteractive)
			{
				Logger.LogInstructions($"SVG mindmap {svgFilePath} was not found.\n Please download open-source software freemind to generate a SVG export from the original .mm file.\n" +
									   $"[link]https://sourceforge.net/projects/freemind/[/]\nSvg export will be further edited to include fields and links\nPress any key to resume and update or skip the SVG file...");

				await UtilityExtensions.ConsoleKeyPressAsync();
			}
			//await UtilityExtensions.KeyPressSemaphore.WaitAsync();
		}
		
		private void UpdateSvgWithItems(SVGFreemindMap svgMap, IList<IMindMapItem> items, XDocument svgDoc, XNamespace svgNamespace, XNamespace xlinkNamespace, string language = null)
		{


			var itemToSVGNodes = CollectPossibleSvgNodes(items, svgDoc, svgNamespace, language);
			var disambiguatedItemToSVGNode = DisambiguateSvgNodes(itemToSVGNodes, items, svgNamespace, language);
			var warned = false;
			foreach (var pair in disambiguatedItemToSVGNode)
			{
				UpdateSvgMatch(svgMap, pair.Value, pair.Key, svgNamespace, xlinkNamespace, ref warned);
			}

			// Optionally remove all SVG images
			if (svgMap.RemoveImages)
			{
				switch (this.Format)
				{
					case MindMapFormat.Freemind:
						var imageTags = svgDoc.Descendants(svgNamespace + "image").ToList();
						imageTags = imageTags.Where(i => i.Attributes("width").All(wAttr => wAttr.Value != "60")).ToList();
						imageTags.Remove();
						break;
					case MindMapFormat.Freeplane:
						var iconGroups = svgDoc.Descendants(svgNamespace + "g").Where(g => g.Elements(svgNamespace + "path").Any(x => x.Attributes("stroke").Any(att => att.Value == "none"))).ToList();
						iconGroups.Remove();
						break;
					default:
						throw new ArgumentOutOfRangeException();
				}
				
			}
		}



		// #458 jumeau Vertus -- portage de la génération #1700 + #1704 par code partagé
		// (arbitrage ai-01 c.5961901512). L'ancienne génération (préfixe Substring(0, 3),
		// candidat unique sans exclusion, écrasement svgNodeToItem[candidate] = item) est
		// retirée au profit de MindMapSvgItemPairing -- la MÊME implémentation que Fallacies,
		// jamais une copie divergente (une copie divergente est ce qui a laissé passer #1698).
		// #2275 — `language` traverse jusqu'à l'appariement, comme côté Fallacies : c'est LUI
		// qui compose le texte écrit (titre + badge), seul oracle capable de distinguer deux
		// homonymes badgés différemment.
		private Dictionary<IMindMapItem, List<XElement>> CollectPossibleSvgNodes(IList<IMindMapItem> items, XDocument svgDoc,
			XNamespace svgNamespace, string language = null)
			=> MindMapSvgItemPairing.CollectPossibleSvgNodes(items, svgDoc, svgNamespace, TitleFunc,
				MindMapSvgItemPairing.WrittenNodeTextFunc(TitleFunc, language));

		private Dictionary<IMindMapItem, XElement> DisambiguateSvgNodes(
			Dictionary<IMindMapItem, List<XElement>> itemToSvgNodes, IList<IMindMapItem> items, XNamespace svgNamespace,
			string language = null)
			=> MindMapSvgItemPairing.DisambiguateSvgNodes(itemToSvgNodes, items, svgNamespace, TitleFunc,
				MindMapSvgItemPairing.WrittenNodeTextFunc(TitleFunc, language));


		private void UpdateSvgMatch(SVGFreemindMap svgMap, XElement match, IMindMapItem item, XNamespace svgNamespace,
			XNamespace xlinkNamespace, ref bool warned)
		{
			if (match.Parent.Name.LocalName == "a" && !warned)
			{
				Logger.LogWarning($"Existing refined content found in SVG file {DocumentName}. Updates will be applied, but some nodes might be missing. Please delete processed SVG file for a fresh processing");
				warned = true;
			}

			string description = DescFunc(item);
			string example = ExampleFunc(item);
			string link = LinkFunc(item);
			string family = FamilleFunc(item);
			string subfamily = SousFamilleFunc(item);
			string subsubfamily = SoussousFamilleFunc(item);


			if (svgMap.SetSVGNodeAttributes)
			{
				match.SetAttributeValue("id", item.Id);
				match.SetAttributeValue("class", "node");
				match.SetAttributeValue(nameof(family), family);
				match.SetAttributeValue(nameof(subfamily), subfamily);
				match.SetAttributeValue(nameof(subsubfamily), subsubfamily);
				match.SetAttributeValue(nameof(description), description);
				match.SetAttributeValue(nameof(example), example);
				match.SetAttributeValue(nameof(link), link);
				match.SetAttributeValue("depth", item.Depth);
				match.SetAttributeValue("familyclass", item.Family.Replace(" ", ""));
				// #2190 lot 2 — same navigation anchors as the Fallacies twin: `pk` backs the
				// #pk=<n> deep link, `path` lets the wrapper resolve family ancestors for the
				// card's clickable family line. Virtues carry no crosslinks, so the link layer
				// stays off by construction (0 data-crosslink-* elements in these maps).
				match.SetAttributeValue("pk", item.PK);
				match.SetAttributeValue("path", item.Path);
			}

			if (svgMap.WrapNodeByLink)
			{
				XElement linkElem = match.Parent.Name.LocalName == "a"
					? match.Parent
					: new XElement(XName.Get("a", svgNamespace.NamespaceName));

				linkElem.SetAttributeValue(XName.Get("href", xlinkNamespace.NamespaceName), link);
				linkElem.SetAttributeValue("target", "_blank");

				if (match.Parent.Name.LocalName != "a")
				{
					match.ReplaceWith(linkElem);
					linkElem.Add(match);
				}
			}


		}


		private static string GetSvgContent(XDocument svgDoc)
		{
			// #804 — delegate to MindMapSvgWriter so the emitted XML declaration says UTF-8
			// (matching the physical byte encoding of the written file) instead of the UTF-16
			// default that a bare XmlWriter-on-StringBuilder would produce. The 32 on-disk
			// *.content.svg / *.links.svg realign on the next regeneration (post-tag).
			return MindMapSvgWriter.WriteToString(svgDoc);
		}



		public VirtueMindMapDocumentConfig CloneMindMap()
		{
			var clone = (VirtueMindMapDocumentConfig)this.MemberwiseClone();
			
			clone.Colors = new Dictionary<int, string>(this.Colors);
			clone.FontSizes = new List<int>(this.FontSizes);
			clone.EdgeSizes = new List<int>(this.EdgeSizes);
			clone.SVGMaps = this.SVGMaps.Select(map => (SVGFreemindMap)map.Clone()).ToList();

			return clone;
		}


		protected override DocumentConfig GetClone()
		{
			return CloneMindMap();
		}
	}
}