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
    public class FallacyMindMapDocumentConfig : FallacyDocumentConfigBase
	{
		public MindMapFormat Format { get; set; } = MindMapFormat.Freemind;
		// Trying to making sure the assemblies get published
		private static readonly System.Diagnostics.StackTrace temp1 = new();
		private static readonly System.Drawing.Color temp2 = Color.AliceBlue;

		//public string DocumentName { get; set; } = @"..\..\..\Data\Mindmap\Argumentum_Fallacies_MindMap_Fr_2.mm";



		const string DefaultTitleExpression = @"{item.TextFr}";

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


		const string DefaultFamilleExpression = @"{item.Famille}";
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


		const string DefaultSousFamilleExpression = @"{item.SousFamille}";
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


		const string DefaultSoussousFamilleExpression = @"{item.Soussousfamille}";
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
    {HttpUtility.HtmlEncode(item.DescFr)}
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
    <img src=""{mindMap.GetThumbnailsPath(item)}"" width=""60"" height=""60""/>" + DefaultTitleExpression + @"{mindMap.GetCardNodeBadge(item)}" + @"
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

		/// <summary>
		/// #1471/P24-30 : badge de repli à append au libellé RENDU des cartes (richcontent NODE).
		/// FreeMind rend le libellé d'un nœud porteur d'un richcontent NODE depuis ce HTML, PAS
		/// depuis l'attribut TEXT : badger uniquement TEXT (CreateNode) rendait le libellé de la
		/// carte nu, et l'appariement SVG (#2275, égalité exacte prioritaire) ne voyait plus qu'un
		/// seul candidat exact pour les paires d'homonymes carte/sans-carte — suite B laissait les
		/// deux items muets (6 nœuds non cliquables, porte d'ordre 1402/1408).
		/// Assigné par AddCardIcon (qui seul connaît la langue), pattern ThumbnailsPathFunc.
		/// </summary>
		[IgnoreDataMember]
		[JsonIgnore]
		public Func<IMindMapItem, string> CardNodeBadgeFunc { get; set; }

		public string GetCardNodeBadge(IMindMapItem item)
		{
			return CardNodeBadgeFunc?.Invoke(item) ?? string.Empty;
		}



		public string ExampleExpression { get; set; } =
@"
<p>
    <i>{HttpUtility.HtmlEncode(item.ExampleFr)}</i>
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
		/// #1197: hard bound on the longest edge (px) of the PNG the .mm references. FreeMind
		/// decodes the source at its real resolution in a 32-bit JVM — the CardSet's Dpi only
		/// drives the capture scale, the written PNG is WidthMM x 300 dpi (590x590 here).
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

			//Task.Run(async () => await ProcessSVGFiles(fallacies, fileName, webBasedGeneratorConfig, webBasedGeneratorConfig.EnableSVGPrompt)).GetAwaiter().GetResult() ;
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
				// Run on thread pool to isolate WinForms SyncContext installed by SendKeys
				Task.Run(() => TryAutomateSvgConversion(fileName, svgPath, config, config.EnableSVGPrompt)).GetAwaiter().GetResult();
				// Clean up any WinForms SyncContext that may have been installed
				System.Threading.SynchronizationContext.SetSynchronizationContext(null);
			}
		}

		[System.Runtime.InteropServices.DllImport("user32.dll")]
		private static extern bool SetForegroundWindow(IntPtr hWnd);
		[System.Runtime.InteropServices.DllImport("user32.dll")]
		private static extern bool ShowWindow(IntPtr hWnd, int nCmdShow);
		[System.Runtime.InteropServices.DllImport("user32.dll")]
		private static extern IntPtr GetForegroundWindow();
		[System.Runtime.InteropServices.DllImport("user32.dll")]
		private static extern uint GetWindowThreadProcessId(IntPtr hWnd, IntPtr processId);
		[System.Runtime.InteropServices.DllImport("user32.dll")]
		private static extern bool AttachThreadInput(uint idAttach, uint idAttachTo, bool fAttach);
		[System.Runtime.InteropServices.DllImport("user32.dll")]
		private static extern bool BringWindowToTop(IntPtr hWnd);
		[System.Runtime.InteropServices.DllImport("kernel32.dll")]
		private static extern uint GetCurrentThreadId();
		[System.Runtime.InteropServices.DllImport("user32.dll", CharSet = System.Runtime.InteropServices.CharSet.Auto)]
		private static extern int GetWindowText(IntPtr hWnd, System.Text.StringBuilder text, int count);
		[System.Runtime.InteropServices.DllImport("user32.dll", SetLastError = true)]
		private static extern IntPtr OpenInputDesktop(uint dwFlags, bool fInherit, uint dwDesiredAccess);
		[System.Runtime.InteropServices.DllImport("user32.dll", SetLastError = true)]
		private static extern bool SetThreadDesktop(IntPtr hDesktop);
		[System.Runtime.InteropServices.DllImport("user32.dll", SetLastError = true)]
		private static extern bool CloseDesktop(IntPtr hDesktop);
		[System.Runtime.InteropServices.DllImport("user32.dll", SetLastError = true)]
		private static extern IntPtr GetThreadDesktop(uint dwThreadId);
		[System.Runtime.InteropServices.DllImport("user32.dll", CharSet = System.Runtime.InteropServices.CharSet.Auto)]
		private static extern bool GetUserObjectInformation(IntPtr hObj, int nIndex, System.Text.StringBuilder pvInfo, uint nLength, out uint lpnLengthNeeded);

		private static string GetDesktopName(IntPtr hDesktop)
		{
			if (hDesktop == IntPtr.Zero) return "<null>";
			var sb = new System.Text.StringBuilder(256);
			return GetUserObjectInformation(hDesktop, 2 /* UOI_NAME */, sb, (uint)sb.Capacity, out _) ? sb.ToString() : "<unknown>";
		}

		/// <summary>
		/// Switches the calling thread to the interactive input desktop (WinSta0\Default).
		/// Returns the new desktop handle (to CloseDesktop later) or IntPtr.Zero if the thread
		/// was already on the input desktop or attaching failed. Required when our process runs
		/// on a non-interactive desktop (e.g. Service-0x0-3e7$\Default): without this switch,
		/// GetForegroundWindow is NULL on our desktop, SetForegroundWindow is a no-op, and
		/// SendKeys.SendWait routes keystrokes to a desktop with no visible window.
		/// </summary>
		// Tracks whether SetThreadDesktop has already been called on the pipeline's main thread.
		// SetThreadDesktop refuses (Win32 ERROR_BUSY = 170) on subsequent calls because the thread
		// retains hooks/windows from the previous SendKeys run — but that's fine: we're already on
		// the right desktop, so we can no-op silently.
		private static bool _threadAttachedToInputDesktop = false;

		private static IntPtr TryAttachToInteractiveDesktop()
		{
			if (_threadAttachedToInputDesktop)
				return IntPtr.Zero; // already on input desktop from a previous call

			var hCurrent = GetThreadDesktop(GetCurrentThreadId());
			var hInput = OpenInputDesktop(0, false, 0x10000000 /* GENERIC_ALL */);
			if (hInput == IntPtr.Zero)
			{
				Logger.LogWarning($"OpenInputDesktop failed (Win32 err {System.Runtime.InteropServices.Marshal.GetLastWin32Error()}). Current desktop: {GetDesktopName(hCurrent)}");
				return IntPtr.Zero;
			}
			if (!SetThreadDesktop(hInput))
			{
				int err = System.Runtime.InteropServices.Marshal.GetLastWin32Error();
				// 170 = ERROR_BUSY: thread already has windows on its current desktop. If the names match,
				// we're already on the input desktop and can proceed silently.
				if (err == 170 && GetDesktopName(hCurrent) == GetDesktopName(hInput))
				{
					_threadAttachedToInputDesktop = true;
					CloseDesktop(hInput);
					return IntPtr.Zero;
				}
				Logger.LogWarning($"SetThreadDesktop failed (Win32 err {err}). From {GetDesktopName(hCurrent)} to {GetDesktopName(hInput)}");
				CloseDesktop(hInput);
				return IntPtr.Zero;
			}
			Logger.Log($"Attached thread to interactive desktop: {GetDesktopName(hCurrent)} → {GetDesktopName(hInput)}");
			_threadAttachedToInputDesktop = true;
			return hInput;
		}

		private static string DescribeWindow(IntPtr hWnd)
		{
			if (hWnd == IntPtr.Zero) return "<null>";
			var sb = new System.Text.StringBuilder(256);
			GetWindowText(hWnd, sb, sb.Capacity);
			return $"hWnd=0x{hWnd.ToInt64():X} title='{sb}'";
		}

		/// <summary>
		/// Forces a window to the foreground reliably. Plain SetForegroundWindow is silently
		/// refused by Windows when the calling process isn't already foreground, so we attach
		/// our input queue to the current foreground thread (AttachThreadInput) for the call,
		/// then verify GetForegroundWindow actually points at the target before returning.
		/// </summary>
		private static bool ForceForeground(IntPtr hWnd)
		{
			ShowWindow(hWnd, 9); // SW_RESTORE
			for (int attempt = 0; attempt < 5; attempt++)
			{
				uint fgThread = GetWindowThreadProcessId(GetForegroundWindow(), IntPtr.Zero);
				uint thisThread = GetCurrentThreadId();
				bool attached = false;
				try
				{
					if (fgThread != 0 && fgThread != thisThread)
						attached = AttachThreadInput(thisThread, fgThread, true);
					BringWindowToTop(hWnd);
					SetForegroundWindow(hWnd);
					ShowWindow(hWnd, 9);
				}
				finally
				{
					if (attached)
						AttachThreadInput(thisThread, fgThread, false);
				}
				Thread.Sleep(400);
				if (GetForegroundWindow() == hWnd)
					return true;
			}
			var fg = GetForegroundWindow();
			Logger.LogWarning($"ForceForeground failed. Target {DescribeWindow(hWnd)} | Actual foreground {DescribeWindow(fg)}");
			return fg == hWnd;
		}

		// Mutex: only one FreeMind GUI automation at a time (shared across Fallacy + Virtue)
		private static readonly object FreeMindLock = new object();

		private bool TryAutomateSvgConversion(string sourceMmPath, string destinationSvgPath, AssetConverterConfig config, bool isInteractive = true)
		{
			// #458 reprise (c.5977924514) : un export attendu sans SVG est enregistré pour
			// le résumé de fin de passe — c'est le trou du §6 du dossier #1744 : avant, une
			// panne FreeMind ici ne laissait aucune trace comptée.
			if (TryFreeMindSvgExport(sourceMmPath, destinationSvgPath, config))
			{
				return true;
			}
			RecordMissingSvgExport(destinationSvgPath);
			return false;
		}

		/// <summary>
		/// Exports a .mm file to SVG by launching FreeMind GUI and automating menu navigation.
		/// FreeMind 1.0.1 File menu (FR): Nouveau, Ouvrir, Fermer, Enregistrer, Enregistrer sous,
		/// ---separator---, Exporter▸, Importer▸, ---separator---, Mise en page, Imprimer, Aperçu,
		/// ---separator---, Quitter.
		/// Export submenu: Branche..., Using XSLT..., As HTML..., As XHTML..., As HTML template...,
		///                 ---separator---, As PDF..., Branch As PDF..., As SVG...
		/// </summary>
		internal static bool TryFreeMindSvgExport(string sourceMmPath, string destinationSvgPath, AssetConverterConfig config)
		{
			lock (FreeMindLock)
			{
				return TryFreeMindSvgExportCore(sourceMmPath, destinationSvgPath, config);
			}
		}

		/// <summary>
		/// Sends keystrokes to the foreground window, swallowing the spurious
		/// Win32Exception "L'opération a réussi" (NativeErrorCode 0) that SendKeys.SendWait
		/// raises as a false negative — see Mindmapper/xslt/Export-FreeMindSvg.ps1.
		/// Without this guard the very first keystroke aborts the whole export.
		/// </summary>
		private static void SendKeysSafe(string keys)
		{
			try
			{
				System.Windows.Forms.SendKeys.SendWait(keys);
			}
			catch (System.ComponentModel.Win32Exception ex)
			{
				// SendKeys.SendWait raises a spurious Win32Exception "L'opération a réussi."
				// (NativeErrorCode 0) as a false negative — the keystroke is actually delivered.
				// The sibling PS1 script (Mindmapper/xslt/Export-FreeMindSvg.ps1) swallows it the same way.
				Logger.Log($"SendKeys spurious Win32Exception ignored ({ex.NativeErrorCode}): {ex.Message}");
			}
		}

		private static void CleanFreeMindRecoveryFiles()
		{
			var freemindUserDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".freemind");
			if (!Directory.Exists(freemindUserDir)) return;
			foreach (var f in Directory.GetFiles(freemindUserDir, "FM_*.mm"))
			{
				try { File.Delete(f); Logger.Log($"Deleted FreeMind recovery file: {Path.GetFileName(f)}"); } catch { }
			}
			foreach (var f in Directory.GetFiles(freemindUserDir, "*.lck"))
			{
				try { File.Delete(f); } catch { }
			}
			ClearFreeMindAutoOpenedTabs(freemindUserDir);
		}

		/// <summary>
		/// Clears the lastOpened / mindmap_last_state_map_storage keys in auto.properties so that
		/// FreeMind opens ONLY the .mm passed on the CLI, not 5 stale tabs from previous runs.
		/// Without this, the keystrokes target whichever tab FreeMind happens to focus on first,
		/// and the SVG export silently writes to the wrong file (or nothing at all).
		/// </summary>
		private static void ClearFreeMindAutoOpenedTabs(string freemindUserDir)
		{
			var propsPath = Path.Combine(freemindUserDir, "auto.properties");
			if (!File.Exists(propsPath)) return;
			try
			{
				var lines = File.ReadAllLines(propsPath);
				bool changed = false;
				for (int i = 0; i < lines.Length; i++)
				{
					if (lines[i].StartsWith("lastOpened=") && lines[i] != "lastOpened=")
					{
						lines[i] = "lastOpened=";
						changed = true;
					}
					else if (lines[i].StartsWith("mindmap_last_state_map_storage="))
					{
						lines[i] = "mindmap_last_state_map_storage=";
						changed = true;
					}
				}
				if (changed)
				{
					File.WriteAllLines(propsPath, lines);
					Logger.Log("Cleared FreeMind auto-restored tabs from auto.properties");
				}
			}
			catch (Exception ex)
			{
				Logger.LogWarning($"Could not clear FreeMind auto.properties: {ex.Message}");
			}
		}

		private static void KillAllFreeMind()
		{
			// Kill ALL javaw processes — we deliberately don't filter on MainWindowTitle.Contains("FreeMind")
			// because a FreeMind that's still loading a large .mm has an empty/unstable title, and
			// would otherwise survive between iterations and steal focus from the next run.
			foreach (var jp in Process.GetProcessesByName("javaw"))
			{
				try
				{
					Logger.Log($"Killing javaw pid={jp.Id} title='{jp.MainWindowTitle}'");
					jp.Kill();
					jp.WaitForExit(5000);
				}
				catch { }
			}
			CleanFreeMindRecoveryFiles();
		}

		private static bool TryFreeMindSvgExportCore(string sourceMmPath, string destinationSvgPath, AssetConverterConfig config)
		{
			// FreeMindPath is machine-specific (absolute Windows path), so the C# default stays "".
			// It resolves at runtime from (1) config.FreeMindPath, then (2) the ARGUMENTUM_FREEMIND_PATH
			// env var. This avoids hardcoding a path that would break on machines where FreeMind isn't
			// installed at that exact location, while still letting an attended run find it.
			var freemindPath = config.FreeMindPath;
			if (string.IsNullOrEmpty(freemindPath))
			{
				freemindPath = Environment.GetEnvironmentVariable("ARGUMENTUM_FREEMIND_PATH");
			}
			if (string.IsNullOrEmpty(freemindPath) || !File.Exists(freemindPath))
			{
				Logger.LogWarning($"FreeMind not found (config.FreeMindPath='{config.FreeMindPath}', env ARGUMENTUM_FREEMIND_PATH unset or invalid). Skipping GUI export.");
				return false;
			}

			// SVG will be saved next to .mm with same name (FreeMind default behavior)
			var generatedSvgPath = System.IO.Path.ChangeExtension(sourceMmPath, ".svg");
			var svgTimeBefore = File.Exists(generatedSvgPath) ? File.GetLastWriteTimeUtc(generatedSvgPath) : DateTime.MinValue;

			// Switch our thread to the interactive input desktop (WinSta0\Default) so that
			// GetForegroundWindow / SetForegroundWindow / SendKeys actually reach the FreeMind
			// window. Without this, a process spawned from a non-interactive context sees a
			// NULL foreground and keystrokes are dropped on its phantom desktop.
			IntPtr hInputDesktop = TryAttachToInteractiveDesktop();
			try
			{
				// #1274 — fail loud BEFORE any FreeMind launch: with no foreground window on the
				// interactive desktop (detached/minimized RDP), every export fails silently and the
				// run exits 0 over stale SVGs. TryAttachToInteractiveDesktop can also no-op silently
				// (ERROR_BUSY with matching desktop names), so the check belongs here, after it.
				InteractiveForegroundGuard.EnsureForegroundWindowExists(() => GetForegroundWindow());

				// 1. Clean slate
				KillAllFreeMind();
				Thread.Sleep(2000);

				// 2. Launch FreeMind
				Logger.Log($"Launching FreeMind: {System.IO.Path.GetFileName(sourceMmPath)}");
				var process = Process.Start(new ProcessStartInfo
				{
					FileName = freemindPath,
					Arguments = $"\"{sourceMmPath}\"",
					UseShellExecute = true
				});
				if (process == null) { Logger.LogWarning("Failed to start FreeMind."); return false; }

				// 3. Poll for window (up to 90s) — wait for title to contain the .mm filename.
				// Large mindmaps (cards-per-fallacy variants ~1MB) take 30-60s to load on FreeMind 1.0.1.
				Process freemindProcess = null;
				var mmFileName = System.IO.Path.GetFileName(sourceMmPath);
				Logger.Log("Waiting for FreeMind window...");
				for (int i = 0; i < 90 && freemindProcess == null; i++)
				{
					Thread.Sleep(1000);
					foreach (var jp in Process.GetProcessesByName("javaw"))
					{
						try
						{
							jp.Refresh();
							if (jp.MainWindowTitle.Contains(mmFileName))
							{
								freemindProcess = jp;
								break;
							}
						}
						catch { }
					}
				}
				if (freemindProcess == null)
				{
					Logger.LogWarning("FreeMind window not found after 90s.");
					try { process.Kill(); } catch { }
					KillAllFreeMind(); // make sure no stray javaw survives to pollute the next iteration
					return false;
				}
				Logger.Log($"FreeMind ready: '{freemindProcess.MainWindowTitle}'");
				Thread.Sleep(5000); // let rendering finish

				// 4. Focus window — robust foreground via AttachThreadInput, verified
				if (ForceForeground(freemindProcess.MainWindowHandle))
					Logger.Log("FreeMind window focused.");
				else
					Logger.LogWarning("Could not confirm FreeMind window focus — keystrokes may misfire.");
				Thread.Sleep(2000);

				// 5. Menu navigation: Alt+F → 8×DOWN → RIGHT → 12×DOWN → ENTER → ENTER → ENTER
				Logger.Log("Sending keystrokes: Alt+F, 8×DOWN, RIGHT, 12×DOWN, ENTER, ENTER, ENTER");

				// Re-assert focus right before typing, in case it drifted during the sleep
				ForceForeground(freemindProcess.MainWindowHandle);
				SendKeysSafe("{ESC}");
				Thread.Sleep(500);

				SendKeysSafe("%f");
				Thread.Sleep(2000);

				for (int i = 0; i < 8; i++)
				{
					SendKeysSafe("{DOWN}");
					Thread.Sleep(300);
				}

				SendKeysSafe("{RIGHT}");
				Thread.Sleep(1500);

				for (int i = 0; i < 12; i++)
				{
					SendKeysSafe("{DOWN}");
					Thread.Sleep(300);
				}

				// ENTER = select "En SVG..."
				SendKeysSafe("{ENTER}");
				Thread.Sleep(3000);

				// ENTER = confirm save dialog (default path = same dir as .mm)
				SendKeysSafe("{ENTER}");
				Thread.Sleep(3000);

				// ENTER = overwrite confirmation (if file exists)
				SendKeysSafe("{ENTER}");
				Thread.Sleep(5000);

				// 6. Check result: file must exist with a newer timestamp
				bool svgGenerated = File.Exists(generatedSvgPath)
					&& File.GetLastWriteTimeUtc(generatedSvgPath) > svgTimeBefore;

				if (svgGenerated)
					Logger.LogSuccess($"FreeMind SVG exported: {generatedSvgPath} ({new FileInfo(generatedSvgPath).Length / 1024} KB)");
				else
					Logger.LogWarning($"FreeMind SVG not detected at '{generatedSvgPath}'");

				// 7. Kill FreeMind + cleanup
				KillAllFreeMind();
				Thread.Sleep(3000);

				// 8. Move to destination if different from generated path
				if (svgGenerated && generatedSvgPath != destinationSvgPath)
				{
					var destDir = System.IO.Path.GetDirectoryName(destinationSvgPath);
					if (!string.IsNullOrEmpty(destDir) && !Directory.Exists(destDir))
						Directory.CreateDirectory(destDir);
					File.Move(generatedSvgPath, destinationSvgPath, true);
				}

				return svgGenerated;
			}
			catch (Exception ex)
			{
				Logger.LogWarning($"FreeMind SVG export error: {ex.Message}");
				KillAllFreeMind();
				return false;
			}
			finally
			{
				if (hInputDesktop != IntPtr.Zero)
					CloseDesktop(hInputDesktop);
			}
		}

		// ── #458 grain 4 (dispatch c.5975630522) — signaux du repli XSLT ─────────────
		// Le repli est une VOIE MORTE mesurée (#184) : sur le triplet zh Vertus de la
		// re-dérivation 3 (#1740, commit 6a10c3ca) il a produit 234 631 o contre
		// 1 148 515 o pour l'export Batik sain, avec 223 x="NaN" sur 223 nœuds — page
		// blanche portant les ids, donc verte aux portes qui comptent les ids. Jusqu'ici
		// il sortait sous un LogSuccess : une carte blanche est entrée dans #1740 sans
		// signal. Compté ici, rendu dans le résumé de fin de passe mindmaps
		// (AssetConverterConfig.Apply) — la porte d'arbre de #1740 reste l'autre filet.
		private static int _xsltFallbackEngagements;
		private static int _xsltFallbackArtifacts;

		/// <summary>Repli XSLT ENGAGÉ (stylesheet mm2svg.xslt trouvée) depuis la dernière remise à zéro.</summary>
		public static int XsltFallbackEngagements => System.Threading.Volatile.Read(ref _xsltFallbackEngagements);

		/// <summary>SVG DÉGRADÉS produits par le repli XSLT depuis la dernière remise à zéro.</summary>
		public static int XsltFallbackArtifacts => System.Threading.Volatile.Read(ref _xsltFallbackArtifacts);

		/// <summary>Ouvre la fenêtre de comptage d'une passe mindmaps (appelée par AssetConverterConfig.Apply).</summary>
		public static void ResetXsltFallbackSignals()
		{
			System.Threading.Interlocked.Exchange(ref _xsltFallbackEngagements, 0);
			System.Threading.Interlocked.Exchange(ref _xsltFallbackArtifacts, 0);
			_missingSvgExports = new System.Collections.Concurrent.ConcurrentQueue<string>();
		}

		// #458 reprise (décision c.5977924514) : un export attendu qui n'a pas produit de
		// SVG fait désormais ÉCHOUER la passe (résumé, puis throw), comme le
		// [HARVEST-PARTIAL] de #613. Avant : une panne FreeMind côté sophismes ne laissait
		// AUCUNE trace comptée (§6 du dossier #1744) — la passe sortait verte avec 0 SVG.
		private static System.Collections.Concurrent.ConcurrentQueue<string> _missingSvgExports
			= new System.Collections.Concurrent.ConcurrentQueue<string>();

		/// <summary>Exports SVG attendus mais non produits depuis la dernière remise à zéro (noms de fichiers).</summary>
		public static IReadOnlyList<string> MissingSvgExports => _missingSvgExports.ToArray();

		/// <summary>Enregistre un export attendu sans SVG (appelé par les DEUX créateurs : Sophismes et Vertus).</summary>
		internal static void RecordMissingSvgExport(string destinationSvgPath)
		{
			_missingSvgExports.Enqueue(Path.GetFileName(destinationSvgPath));
		}

		/// <summary>
		/// Ligne du résumé de fin de passe (#458 reprise, c.5977924514). Fonction pure, épingleable.
		/// </summary>
		internal static string BuildMissingSvgSummaryLine(int count)
		{
			return count == 0
				? "Mindmap pass summary: every expected SVG export was produced (0 missing)."
				: $"Mindmap pass summary: {count} expected SVG export(s) MISSING — FreeMind GUI produced no SVG (see the warnings above).";
		}

		/// <summary>
		/// Termine la passe mindmaps : résume les exports manquants puis, s'il y en a, jette
		/// <c>[MINDMAP-PARTIAL]</c> en nommant les cartes (jusqu'à 10, puis le compte) — le
		/// même contrat que le <c>[HARVEST-PARTIAL]</c> de #613 : une passe incomplète ne
		/// sort pas verte. Appelé par AssetConverterConfig.Apply après LES DEUX créateurs.
		/// </summary>
		internal static void ThrowIfMissingSvgExports()
		{
			var missing = _missingSvgExports.ToArray();
			if (missing.Length == 0)
			{
				return;
			}
			var named = string.Join(", ", missing.Take(10));
			var more = missing.Length > 10 ? $" (+{missing.Length - 10} more)" : string.Empty;
			throw new InvalidOperationException(
				$"[MINDMAP-PARTIAL] {missing.Length} expected mindmap SVG export(s) missing: {named}{more}. "
				+ "FreeMind GUI export produced no SVG and the XSLT fallback is retired (dead path #184) — "
				+ "fix FreeMind (ARGUMENTUM_FREEMIND_PATH) and re-run the pass; do not commit absent or degraded SVGs.");
		}

		/// <summary>
		/// Ligne du résumé de fin de passe mindmaps (#458 grain 4). Fonction pure, épinglable
		/// par la garde : elle ne dit que le MESURÉ (engagements, artefacts) — le cas zéro ne
		/// prétend pas que tous les SVG viennent de Batik (le chemin Fallacies n'a pas de
		/// repli : une panne FreeMind y laisse simplement aucun SVG, rien à compter ici).
		/// </summary>
		internal static string BuildXsltFallbackSummaryLine(int engagements, int artifacts)
		{
			if (artifacts > 0)
				return $"Mindmap pass summary: XSLT fallback engaged {engagements} time(s) and PRODUCED {artifacts} degraded SVG(s) (dead path #184 — NaN coordinates, blank render). Do not copy them into the repository: replace each with a FreeMind/Batik export.";
			if (engagements > 0)
				return $"Mindmap pass summary: XSLT fallback engaged {engagements} time(s) but produced no artifact (stylesheet missing or transform failed — see the warnings above).";
			return "Mindmap pass summary: XSLT fallback never engaged (no degraded fallback artifact).";
		}

		/// <summary>
		/// Fallback SVG conversion using XSLT stylesheets (mm2svg.xslt from tstephen/mindmap).
		/// ⚠ Dead path (#184): its output renders blank (measured 04/10: 223 x="NaN" per 223
		/// nodes on the rd3 zh Virtues triplet). #458 reprise (c.5977924514) : PLUS AUCUN
		/// créateur ne l'appelle — le repli Vertus est retiré (aligné sur les sophismes,
		/// 75a049d3) ; une panne FreeMind fait échouer la passe ([MINDMAP-PARTIAL]) au lieu
		/// de produire une page blanche. Conservée pour un usage EXPLICITE hors passe (les
		/// tests d'intégration l'appellent directement pour épingle la voie morte) : tout
		/// nouvel appelant doit savoir ce qu'il produit.
		/// </summary>
		internal static bool TryXsltSvgConversion(string sourceMmPath, string destinationSvgPath)
		{
			try
			{
				var assemblyDir = Path.GetDirectoryName(Assembly.GetExecutingAssembly().Location) ?? ".";
				string xsltDir = null;

				var candidates = new[]
				{
					Path.Combine(assemblyDir, "Mindmapper", "xslt"),
					Path.GetFullPath(Path.Combine(assemblyDir, "..", "..", "..", "Mindmapper", "xslt")),
					Path.GetFullPath(Path.Combine(assemblyDir, "..", "..", "..", "..", "..", "Mindmapper", "xslt")),
				};

				foreach (var candidate in candidates)
				{
					if (Directory.Exists(candidate) && File.Exists(Path.Combine(candidate, "mm2svg.xslt")))
					{
						xsltDir = candidate;
						break;
					}
				}

				if (xsltDir == null)
				{
					Logger.LogWarning("XSLT stylesheet mm2svg.xslt not found.");
					return false;
				}

				var xsltPath = Path.Combine(xsltDir, "mm2svg.xslt");
				System.Threading.Interlocked.Increment(ref _xsltFallbackEngagements);
				Logger.LogWarning($"Using XSLT fallback for SVG conversion of {Path.GetFileName(sourceMmPath)}: {xsltPath}");

				var xslt = new XslCompiledTransform();
				var xsltSettings = new XsltSettings(enableDocumentFunction: true, enableScript: false);
				xslt.Load(xsltPath, xsltSettings, new XmlUrlResolver());

				var destDir = Path.GetDirectoryName(destinationSvgPath);
				if (!string.IsNullOrEmpty(destDir) && !Directory.Exists(destDir))
					Directory.CreateDirectory(destDir);

				using (var writer = XmlWriter.Create(destinationSvgPath, xslt.OutputSettings))
				{
					xslt.Transform(sourceMmPath, writer);
				}

				if (File.Exists(destinationSvgPath) && new FileInfo(destinationSvgPath).Length > 0)
				{
					System.Threading.Interlocked.Increment(ref _xsltFallbackArtifacts);
					Logger.LogWarning($"SVG produced via XSLT fallback (degraded, dead path #184): {destinationSvgPath} ({new FileInfo(destinationSvgPath).Length / 1024} KB). Replace with a FreeMind/Batik export before committing.");
					return true;
				}

				Logger.LogWarning("XSLT transformation produced empty output.");
				return false;
			}
			catch (Exception ex)
			{
				Logger.LogProblem($"XSLT SVG conversion failed: {ex.Message}");
				return false;
			}
		}

		/// <summary>
		/// Ensures the Groovy export script exists in Freeplane's user scripts directory.
		/// The script uses Freeplane's c.export() API for SVG export.
		/// Freeplane 1.13 uses %APPDATA%\Freeplane\1.13.x\scripts\ for user scripts.
		/// </summary>
		internal static void EnsureGroovyExportScript(AssetConverterConfig config)
		{
			// Freeplane user scripts go in %APPDATA%\Freeplane\{version}\scripts\
			var appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
			var freeplaneUserDirs = new[] { "1.13.x", "1.12.x" };

			foreach (var versionDir in freeplaneUserDirs)
			{
				var scriptsDir = System.IO.Path.Combine(appData, "Freeplane", versionDir, "scripts");
				if (!Directory.Exists(scriptsDir))
					Directory.CreateDirectory(scriptsDir);

				var scriptPath = System.IO.Path.Combine(scriptsDir, "export_to_svg.groovy");
				var groovyScript = @"// Auto-generated by Argumentum pipeline for SVG export
// Usage: freeplane -Xexport_to_svg input.mm
def mapFile = node.map.file
if (mapFile != null) {
    def svgFile = new File(mapFile.path.replaceFirst('\\.mm$', '.svg'))
    c.export(node.map, svgFile, 'Scalable Vector Graphic (SVG) (.svg)', true)
}
";
				File.WriteAllText(scriptPath, groovyScript);
				Logger.Log($"Groovy export script ensured at: {scriptPath}");
			}
		}


		/* Removed duplicate TryXsltSvgConversion — the file-based version at line ~525 is used.
		/// <summary>
		/// XSLT-based mm→SVG conversion (DUPLICATE - DISABLED).
		/// Used as fallback when Freeplane GUI export is not available.
		/// Step 1: polyfill.xslt adds layout bounds to .mm nodes
		/// Step 2: mm2svg.xslt converts the polyfilled .mm to SVG
		/// </summary>
		internal static bool TryXsltSvgConversion(string sourceMmPath, string destinationSvgPath)
		{
			try
			{
				var assembly = Assembly.GetExecutingAssembly();
				var resourcePrefix = "Argumentum.AssetConverter.Mindmapper.xslt.";

				using var polyfillStream = assembly.GetManifestResourceStream(resourcePrefix + "polyfill.xslt");
				using var mm2svgStream = assembly.GetManifestResourceStream(resourcePrefix + "mm2svg.xslt");

				if (polyfillStream == null || mm2svgStream == null)
				{
					Logger.LogWarning("XSLT resources not found in assembly. Skipping XSLT SVG conversion.");
					return false;
				}

				// Step 1: Apply polyfill.xslt to add layout bounds
				var polyfillTransform = new XslCompiledTransform();
				using (var reader = XmlReader.Create(polyfillStream))
				{
					polyfillTransform.Load(reader);
				}

				var polyfillResult = new MemoryStream();
				using (var inputReader = XmlReader.Create(sourceMmPath))
				{
					using var writer = XmlWriter.Create(polyfillResult, polyfillTransform.OutputSettings);
					polyfillTransform.Transform(inputReader, writer);
				}
				polyfillResult.Position = 0;

				// Step 2: Apply mm2svg.xslt to convert to SVG
				var mm2svgTransform = new XslCompiledTransform();
				using (var reader = XmlReader.Create(mm2svgStream))
				{
					mm2svgTransform.Load(reader);
				}

				var destDir = Path.GetDirectoryName(destinationSvgPath);
				if (!string.IsNullOrEmpty(destDir) && !Directory.Exists(destDir))
					Directory.CreateDirectory(destDir);

				using (var inputReader = XmlReader.Create(polyfillResult))
				{
					using var outputStream = File.Create(destinationSvgPath);
					using var writer = XmlWriter.Create(outputStream, mm2svgTransform.OutputSettings);
					mm2svgTransform.Transform(inputReader, writer);
				}

				if (File.Exists(destinationSvgPath) && new FileInfo(destinationSvgPath).Length > 0)
				{
					Logger.LogSuccess($"XSLT SVG conversion successful: {destinationSvgPath}");
					return true;
				}

				Logger.LogWarning($"XSLT SVG conversion produced empty file: {destinationSvgPath}");
				return false;
			}
			catch (Exception ex)
			{
				Logger.LogProblem($"XSLT SVG conversion failed: {ex.Message}");
				return false;
			}
		}
		*/


		private void CreateMindMapNodes(FreemindMap freemindMap, IList<IMindMapItem> mindMapItems, Dictionary<string, Node> nodesByPath, AssetConverterConfig config, string language)
		{
			// #1181: transverse cross-links resolved from the corpus columns (crossLink_*), same
			// semantics as the OWL emitter. The previous Identity text-matching branch predated the
			// corpus vocabulary and was never enabled — the shipped maps carried 0 arrows.
			var itemsByPath = CrossLinks != CrossLink.None
				? CrossLinkResolver.ItemsByPath(mindMapItems)
				: null;

			// #2190 voie B: one unique tint per link, so a Batik export can be mapped back to its
			// (verb, source, target) exactly — the draw order is NOT recoverable (measured, see
			// CrossLinkTintTable). Built BEFORE the node walk, from the same items and the same
			// ResolveOrdered enumeration, so the tint handout below is aligned by construction.
			var tintTable = itemsByPath != null ? CrossLinkTintTable.Build(mindMapItems, CrossLinks) : null;

			foreach (var item in mindMapItems)
			{
				if (string.IsNullOrEmpty(item.PK)) continue;

				var localPath = item.Path;

				List<(CrossLink crossLinkType, List<IMindMapItem> targets, List<string> tints)> crossLinks = new();

				if (itemsByPath != null && item is Fallacy fallacy)
				{
					// ResolveOrdered is the original GroupBy/OrderBy walk moved verbatim — the
					// writer and the tint table share ONE order (CrossLinkResolver.ResolveOrdered).
					var tintsByVerb = tintTable.TintsForItem(item).ToDictionary(pair => pair.Verb, pair => pair.Tints);
					foreach (var (verb, targets) in CrossLinkResolver.ResolveOrdered(fallacy, itemsByPath, CrossLinks))
					{
						crossLinks.Add((verb, targets, tintsByVerb.TryGetValue(verb, out var tints) ? tints : new List<string>()));
					}
				}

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

		

		/// <summary>
		/// One stable color per crossLink verb. The register is PASTEL - owner instruction,
		/// 2026-08-31: "les couleurs des crosslinks sont trop fortes, je les avais choisi plus
		/// legeres, pastel, dans la premiere iteration. Ca a du se perdre quelque part."
		///
		/// It had indeed been lost. The original engine (quoted verbatim in the body of #1181)
		/// carried three pastel verbs on the pre-realignment enum:
		///     Identity -> #dbffd6      AppealTo -> #ccffff      Opposite -> #ffcfcc
		/// The 3 -> 8 verb realignment of #1181 replaced the whole table with dark/muted variants
		/// and dropped the register with it. Those three owner-chosen values are restored here on
		/// the verbs that inherit their meaning (Identity -> Mirrors, AppealTo -> Leverages,
		/// Opposite -> Opposes); the five new verbs are derived in the same idiom - very light,
		/// low saturation, one hue each, channels drawn from the same {cc..ff} range.
		///
		/// TWO CONSTRAINTS bind this table, and both are measured, not assumed:
		///
		/// 1. An arrow must read as a link, not as a family. The 7 family colors used for node
		///    borders are bright and saturated; the pastel register stays clear of them by
		///    construction - the same separation the dark register bought, obtained by going
		///    lighter than the families instead of darker.
		///
		/// 2. Every color must stay COUNTABLE by CrossLinkArrowCountTests, i.e. distinct from
		///    every other stroke color a Batik export can emit. Verified 2026-08-31 against the
		///    union of the 41 shipped SVGs: 29 distinct stroke colors present, of which 6 light
		///    (#ff66eb, #ffe082, #d0fe65, #61f8dd, #ffb0f5, #d75cfa). None of the 8 values below
		///    appears in that union, and the 8 are mutually distinct. Re-run that check before
		///    touching this table - a collision does not fail loudly, it silently inflates the
		///    arrow count of one verb with another shape's strokes.
		///
		/// Shared with the Virtue mindmap config (same enum, same rendering block).
		/// </summary>
		private static readonly Dictionary<CrossLink, string> CrossLinkColors = new Dictionary<CrossLink, string>()
		{
			// #1248 dual palette: this is the DEFAULT (subtle) register, baked into the .mm and
			// therefore present on every export (original .svg, content.svg, cards, wrappers).
			// The links.svg study variant additionally rewrites these to CrossLinkColorsStudy
			// in post-processing (see RecolorCrossLinksToStudy).
			{ CrossLink.PredatesOn, "#ffe0cc" },
			{ CrossLink.Denounces, "#fff4c2" },
			{ CrossLink.Leverages, "#ccffff" },   // owner original, ex-AppealTo
			{ CrossLink.Allows, "#cce0ff" },
			{ CrossLink.Opposes, "#ffcfcc" },     // owner original, ex-Opposite
			{ CrossLink.Inverts, "#e8ccff" },
			{ CrossLink.Mirrors, "#dbffd6" },     // owner original, ex-Identity
			{ CrossLink.IsRelatedTo, "#e0dad4" },
		};

		/// <summary>
		/// #1248 study register — same hues as <see cref="CrossLinkColors"/> with luminance lowered
		/// so every verb contrasts >= 0.24 against white (the subtle register sits at 0.05-0.14:
		/// discreet on the default view, unreadable as the object of study). Applied only to the
		/// links.svg variant via <see cref="SVGFreemindMap.HighContrastCrossLinks"/>. Must stay
		/// collision-free against every stroke color a Batik export can emit, same discipline as
		/// the default table (checked 2026-09-01 against the union of the 41 shipped SVGs).
		/// </summary>
		private static readonly Dictionary<CrossLink, string> CrossLinkColorsStudy = new Dictionary<CrossLink, string>()
		{
			{ CrossLink.PredatesOn, "#e6b46e" },
			{ CrossLink.Denounces, "#d2c850" },
			{ CrossLink.Leverages, "#82d2dc" },
			{ CrossLink.Allows, "#82aae6" },
			{ CrossLink.Opposes, "#e68c8c" },
			{ CrossLink.Inverts, "#c88ce6" },
			{ CrossLink.Mirrors, "#a0dc8c" },
			{ CrossLink.IsRelatedTo, "#b4afa5" },
		};

		public static string GetCrossLinkColor(CrossLink verb) =>
			CrossLinkColors.TryGetValue(verb, out var color)
				? color
				: throw new ArgumentOutOfRangeException(nameof(verb), verb, $"cross link verb {verb} has no assigned color");

		public static string GetStudyCrossLinkColor(CrossLink verb) =>
			CrossLinkColorsStudy.TryGetValue(verb, out var color)
				? color
				: throw new ArgumentOutOfRangeException(nameof(verb), verb, $"cross link verb {verb} has no assigned study color");

		private static string HexToRgb(string hex) =>
			$"{Convert.ToInt32(hex.Substring(1, 2), 16)},{Convert.ToInt32(hex.Substring(3, 2), 16)},{Convert.ToInt32(hex.Substring(5, 2), 16)}";

		/// <summary>
		/// #1248: rewrites the serialized SVG's cross-link strokes from the default (subtle)
		/// register to the study register. Both registers are cross-link-only colors
		/// (collision-checked), so every rgb() hit is a cross-link stroke. String-level on the
		/// final serialized content because the palette is baked into the .mm at generation
		/// time — a single source export serves both registers.
		/// </summary>
		public static string RecolorCrossLinksToStudy(string svgContent)
		{
			var replaced = 0;
			foreach (var verb in CrossLinkColors.Keys)
			{
				var from = $"rgb({HexToRgb(CrossLinkColors[verb])})";
				var to = $"rgb({HexToRgb(CrossLinkColorsStudy[verb])})";
				var count = 0;
				var index = 0;
				while ((index = svgContent.IndexOf(from, index, StringComparison.Ordinal)) >= 0)
				{
					count++;
					index += from.Length;
				}
				if (count > 0)
				{
					svgContent = svgContent.Replace(from, to);
					replaced += count;
				}
			}

			if (replaced == 0)
			{
				Logger.LogProblem(
					"HighContrastCrossLinks requested but no default-palette cross-link stroke found in the SVG - " +
					"either the map carries no cross-link or the serialized colors no longer match CrossLinkColors.");
			}

			return svgContent;
		}

		private Node CreateNode(IMindMapItem item, AssetConverterConfig config, string language, params (CrossLink crossLinkType, List<IMindMapItem> targets, List<string> tints)[] crossLinks)
		{
			var itemNode = new Node { TEXT = TitleFunc(item) };
			itemNode.ID = item.Id;
			var link = LinkFunc(item);
			if (!string.IsNullOrEmpty(link))
			{
				itemNode.LINK = link;
				// #1471: badge the node when the served link is a cross-language fallback
				// (link_xx empty, cascade served link_en / link_fr). Appended to TEXT so the
				// badge flows into the SVGs at the next FreeMind pass. #2275: the SVG pairing
				// matches on THIS composed text (see WrittenNodeTextFunc) — matching on the bare
				// title used to drop every homonym group whose variants carried different badges.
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
				var tintIndex = 0;
				foreach (var target in crossLink.targets)
				{
					var crossLinkNode = new Arrowlink();
					crossLinkNode.StartArrow = "Default";
					crossLinkNode.EndArrow = "Default";
					crossLinkNode.StartInclination = "892;0;";
					crossLinkNode.EndInclination = "892;0;";
					crossLinkNode.Destination = target.Id;
					// #2190 voie B: the tint IS the link's identity through the FreeMind/Batik
					// export; ProcessSvgFilesAsync maps it back and restores the verb pastel.
					// No tint (CrossLinks disabled or an empty handout) = today's behaviour.
					crossLinkNode.Color = tintIndex < crossLink.tints.Count
						? crossLink.tints[tintIndex]
						: GetCrossLinkColor(crossLink.crossLinkType);
					itemNode.Arrowlinks.Add(crossLinkNode);
					tintIndex++;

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
		/// the document directory. #1197: routes at a bounded variant — FreeMind decodes the
		/// referenced PNG at its real source resolution, so the .mm must never reference the
		/// print-resolution originals (590x590 -&gt; 32-bit JVM OOM at export time).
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

				// #1471/P24-30 : le badge doit vivre dans le libellé RENDU (richcontent), pas
				// seulement dans TEXT — voir CardNodeBadgeFunc.
				this.CardNodeBadgeFunc = objItem => MindMapLinkBadge.GetBadge(objItem, language);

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
		public async Task ProcessSvgFilesAsync(IList<IMindMapItem> mindMapItems, string fileName,
			AssetConverterConfig webBasedGeneratorConfig, bool enableSvgUpdates, string language)
		{
			string svgFilePath = Path.ChangeExtension(fileName, "svg");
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

				if (!File.Exists(svgFilePath))
				{
					return;
				}
			}

			// Pass the real mind-map items through so node attributes get injected.
			// (Regression fix #820: the item-less overload below silently dropped them,
			// leaving Fallacy content.svg with 0 class="node" — no click-to-define overlay.)
			var processedDocs = await ProcessSvgFilesAsync(new[] { svgFilePath }, mindMapItems, language);

			foreach (var svgDoc in processedDocs)
			{
				var svgFreemindMap = SVGMaps.FirstOrDefault(s => svgDoc.Key.EndsWith($".{s.DocumentName}", StringComparison.OrdinalIgnoreCase));
				if (svgFreemindMap == null)
				{
					Logger.LogWarning($"No SVGMap matching processed file: {svgDoc.Key}");
					continue;
				}
				await MindMapSvgWrapperWriter.GenerateHtmlSvgWrappers(svgFreemindMap, webBasedGeneratorConfig, svgDoc.Key, () => Task.FromResult(GetSvgContent(svgDoc.Value)), language);
			}

			if (!this.KeepOriginalSVG && File.Exists(svgFilePath))
			{
				File.Delete(svgFilePath);
			}
		}

		// Test-compatibility overload: no items supplied means no node injection is performed
		// (used by SvgPostProcessingTests' approved-snapshot test, which only exercises the
		// viewBox/width/height rewrite, not the item->node matching).
		internal Task<Dictionary<string, XDocument>> ProcessSvgFilesAsync(IEnumerable<string> sourceSvgPaths)
			=> ProcessSvgFilesAsync(sourceSvgPaths, new List<IMindMapItem>());

		internal async Task<Dictionary<string, XDocument>> ProcessSvgFilesAsync(IEnumerable<string> sourceSvgPaths, IList<IMindMapItem> mindMapItems, string language = null)
		{
			var processedDocs = new Dictionary<string, XDocument>();

			// #2190 voie B reader: rebuild the tint table from the same items the .mm was written
			// from (same run, deterministic enumeration) and restore the verb palette per variant.
			// Runs BEFORE RecolorCrossLinksToStudy so the study variant rewrites PASTELS, not tints.
			var tintTable = CrossLinks != CrossLink.None && mindMapItems.Count > 0
				? CrossLinkTintTable.Build(mindMapItems, CrossLinks)
				: null;

			foreach (var svgFilePath in sourceSvgPaths)
			{
				foreach (var svgFreemindMap in SVGMaps)
				{
					var svgSavedFilePath = Path.ChangeExtension(svgFilePath, svgFreemindMap.DocumentName);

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

					if (tintTable != null && tintTable.Count > 0)
					{
						CrossLinkTintTable.RestoreTints(svgDoc, svgNamespace, tintTable,
							Path.GetFileName(svgSavedFilePath));
					}

					UpdateSvgWithItems(svgFreemindMap, mindMapItems, svgDoc, svgNamespace, xlinkNamespace, language);

					var svgContent = GetSvgContent(svgDoc);
					if (svgFreemindMap.HighContrastCrossLinks)
					{
						// #1248: recolor the serialized string only — the XDocument keeps the default
						// register so wrapper generation (which re-serializes content.svg) is unaffected
						svgContent = RecolorCrossLinksToStudy(svgContent);
					}
					File.WriteAllText(svgSavedFilePath, svgContent, Encoding.UTF8);
					Logger.LogSuccess($"SVG file with detailed content {svgSavedFilePath} successfully saved");
					processedDocs.Add(svgSavedFilePath, svgDoc);
				}

				// #2190 PR 2 — the ORIGINAL export ships too (KeepOriginalSVG): restore its verb
				// pastels there as well, or the shipped base is the ONE variant still carrying the
				// per-link tints while every derived variant carries the register — exactly the
				// divergence CrossLinkArrowCountTests (#1238) exists to catch (0 verb pastel on a
				// fresh Fallacies_fr.svg, measured 14/11: HEAD carried 581). The tint carrier lives
				// in this very file — the variants above were derived from it — so the restore finds
				// the same links it just restored per variant, and a legacy pastel-only export is
				// left untouched by RestoreTints' own contract (warning, no mutation).
				if (tintTable != null && tintTable.Count > 0 && File.Exists(svgFilePath))
				{
					var baseDoc = XDocument.Load(svgFilePath);
					CrossLinkTintTable.RestoreTints(baseDoc, baseDoc.Root.Name.Namespace, tintTable, Path.GetFileName(svgFilePath));
					File.WriteAllText(svgFilePath, GetSvgContent(baseDoc), Encoding.UTF8);
				}
			}
			return processedDocs;
		}

		/// <summary>
		/// #820 — Restore Fallacies mind-map click-to-define interactivity by injecting localized
		/// node attributes (class="node" + family/subfamily/subsubfamily/description/example/link/
		/// depth/familyclass) directly into an EXISTING, text-bearing <c>*.content.svg</c>, then
		/// regenerating its HTML wrappers (integrated + external) from the injected SVG.
		///
		/// Deliberately standalone: it does NOT run FreeMind and does NOT read the canonical
		/// <c>Fallacies_&lt;lang&gt;.svg</c> (text-as-path → 0 matchable text). The links.svg has its own
		/// method, <see cref="RegenerateLinksSvg"/>.
		/// Running the normal Mindmapper pipeline would instead re-derive content.svg FROM the
		/// text-as-path canonical and destroy every node title. This method injects in place.
		///
		/// The map config MUST already be localized (DoReflectionTranslate) for
		/// <paramref name="language"/> so the Desc/Example/Link/Famille expressions resolve to the
		/// target-language Fallacy columns. Returns the count of class="node" elements after injection.
		/// </summary>
		public async Task<int> RegenerateInteractiveContentSvgAsync(
			IList<IMindMapItem> items, string contentSvgPath, AssetConverterConfig config, string language)
		{
			var contentMap = MindMapSvgInPlaceInjection.RequireMap(SVGMaps, m => m.SetSVGNodeAttributes, "SetSVGNodeAttributes", DocumentName);
			var source = XDocument.Parse(File.ReadAllText(contentSvgPath));
			pendingTitleChanges = MindMapSvgBadgeReconciler.PlanTitles(source, items, source.Root.Name.Namespace, TitleFunc);
			var svgDoc = MindMapSvgInPlaceInjection.Inject(contentMap, items, contentSvgPath, language, TitleFunc, UpdateSvgWithItems, pendingTitleChanges);

			// Regenerate the integrated (included.html) + external HTML wrappers from the node-bearing SVG.
			await MindMapSvgWrapperWriter.GenerateHtmlSvgWrappers(contentMap, config, contentSvgPath,
				() => Task.FromResult(GetSvgContent(svgDoc)), language);

			return MindMapSvgInPlaceInjection.CountInteractiveNodes(svgDoc);
		}

		/// <summary>
		/// #2455 (P23-105) — re-injects the link targets into an EXISTING <c>*.links.svg</c>, in place.
		/// The committed file already wraps every node in an <c>&lt;a&gt;</c>: only <c>xlink:href</c> moves.
		/// Without it, a dead address emptied in the CSV stayed served by the links map until the next
		/// FreeMind pass, since the content.svg was the only variant this path refreshed.
		/// Same precondition as above (localized map). Returns the count of linked nodes.
		/// </summary>
		public int RegenerateLinksSvg(IList<IMindMapItem> items, string linksSvgPath, string language)
		{
			var linksMap = MindMapSvgInPlaceInjection.RequireMap(SVGMaps, m => m.WrapNodeByLink, "WrapNodeByLink", DocumentName);
			return MindMapSvgInPlaceInjection.CountLinkedNodes(
				MindMapSvgInPlaceInjection.Inject(linksMap, items, linksSvgPath, language, TitleFunc, UpdateSvgWithItems, pendingTitleChanges));
		}

		//private void AdjustSvgViewBox(XDocument svgDoc)
		//{
		//	double minX = double.MaxValue, minY = double.MaxValue;
		//	double maxX = double.MinValue, maxY = double.MinValue;

		//	// Assumer une logique simplifiée pour le traitement des éléments <g> avec translate
		//	var gElements = svgDoc.Descendants().Where(el => el.Name.LocalName == "g");
		//	foreach (var gEl in gElements)
		//	{
		//		var transform = gEl.Attribute("transform")?.Value;
		//		double translateX = 0, translateY = 0;
		//		if (transform != null && transform.StartsWith("translate"))
		//		{
		//			var translateValues = transform.Split('(')[1].Split(')')[0].Split(',');
		//			translateX = double.Parse(translateValues[0]);
		//			translateY = double.Parse(translateValues[1]);
		//		}

		//		// Traiter les éléments enfants comme <text> et <image>
		//		foreach (var child in gEl.Elements())
		//		{
		//			double x = 0, y = 0, width = 0, height = 0;
		//			switch (child.Name.LocalName)
		//			{
		//				case "text":
		//					x = double.Parse(child.Attribute("x")?.Value ?? "0") + translateX;
		//					y = double.Parse(child.Attribute("y")?.Value ?? "0") + translateY;
		//					// Approximation: le texte n'a pas de width/height explicite, ajustement simplifié
		//					minX = Math.Min(minX, x);
		//					minY = Math.Min(minY, y);
		//					break;
		//				case "image":
		//					x = double.Parse(child.Attribute("x")?.Value ?? "0") + translateX;
		//					y = double.Parse(child.Attribute("y")?.Value ?? "0") + translateY;
		//					width = double.Parse(child.Attribute("width")?.Value ?? "0");
		//					height = double.Parse(child.Attribute("height")?.Value ?? "0");
		//					minX = Math.Min(minX, x);
		//					minY = Math.Min(minY, y);
		//					maxX = Math.Max(maxX, x + width);
		//					maxY = Math.Max(maxY, y + height);
		//					break;
		//					// Ajouter des cas pour d'autres types d'éléments ici
		//			}
		//		}
		//	}

		//	// Ajuster les dimensions de la viewBox
		//	string viewBoxValue = $"{minX} {minY} {maxX - minX} {maxY - minY}";
		//	svgDoc.Root.SetAttributeValue("viewBox", viewBoxValue);
		//}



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





		internal void UpdateSvgWithItems(SVGFreemindMap svgMap, IList<IMindMapItem> items, XDocument svgDoc, XNamespace svgNamespace, XNamespace xlinkNamespace, string language = null)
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



		// #458 jumeau Vertus -- l'appariement vit dans MindMapSvgItemPairing, partagé avec
		// VirtueMindMapDocumentConfig. Les forwarders préservent le contrat réflexion des
		// tests (SvgDisambiguationContractTests) : méthodes d'instance privées sur la config.
		// #2275 — `language` traverse jusqu'à l'appariement : c'est LUI qui compose le texte écrit
		// (titre + badge), seul oracle capable de distinguer deux homonymes badgés différemment.
		private Dictionary<IMindMapItem, List<XElement>> CollectPossibleSvgNodes(IList<IMindMapItem> items, XDocument svgDoc,
			XNamespace svgNamespace, string language = null)
			=> MindMapSvgItemPairing.CollectPossibleSvgNodes(items, svgDoc, svgNamespace, TitleFunc,
				MindMapSvgItemPairing.WrittenNodeTextFunc(TitleFunc, language));

		private Dictionary<IMindMapItem, XElement> DisambiguateSvgNodes(
			Dictionary<IMindMapItem, List<XElement>> itemToSvgNodes, IList<IMindMapItem> items, XNamespace svgNamespace,
			string language = null)
			=> MindMapSvgItemPairing.DisambiguateSvgNodes(itemToSvgNodes, items, svgNamespace, TitleFunc,
				MindMapSvgItemPairing.WrittenNodeTextFunc(TitleFunc, language));

		/// <summary>Forwarder vers MindMapSvgItemPairing.CompareBatikDocumentOrder -- conservé ici (interne statique) : les tests l'appellent directement.</summary>
		internal static int CompareBatikDocumentOrder(string leftPath, string rightPath)
			=> MindMapSvgItemPairing.CompareBatikDocumentOrder(leftPath, rightPath);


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
				// #2190 lot 2 — navigation anchors. `pk` backs the #pk=<n> deep link (wrapper JS
				// locates the node from the URL hash); `path` is the taxonomy key the crosslink
				// annotations already use (data-crosslink-source/target, CrossLinkResolver), so
				// the wrapper resolves a link's endpoints without any second corpus. Additive:
				// the wrapper treats a missing/empty value as "capability off" (Virtues maps
				// carry no crosslinks and stay on the search-only path).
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


		internal static string GetSvgContent(XDocument svgDoc)
		{
			// #804 — delegate to MindMapSvgWriter so the emitted XML declaration says UTF-8
			// (matching the physical byte encoding of the written file) instead of the UTF-16
			// default that a bare XmlWriter-on-StringBuilder would produce. The 32 on-disk
			// *.content.svg / *.links.svg realign on the next regeneration (post-tag).
			return MindMapSvgWriter.WriteToString(svgDoc);
		}



		public FallacyMindMapDocumentConfig CloneMindMap()
		{
			// Note: Use MemberwiseClone for shallow copy
			var clone = (FallacyMindMapDocumentConfig)this.MemberwiseClone();

			// Deep copy collections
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

	public enum MindMapFormat
	{
		Freemind,
		Freeplane
	}
}