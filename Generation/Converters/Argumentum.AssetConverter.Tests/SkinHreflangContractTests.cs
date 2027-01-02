using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Xml.Linq;
using Xunit;

namespace Argumentum.AssetConverter.Tests
{
	/// <summary>
	/// Contract of the #458 hreflang grain: the served skin must emit, for every culture the PORTAL
	/// serves, a <c>&lt;link rel="alternate" hreflang&gt;</c>, plus a self-referencing
	/// <c>&lt;link rel="canonical"&gt;</c> and an <c>x-default</c> pointing at the portal default
	/// language.
	///
	/// Why it exists: this DNN emits none of it — measured 2026-10-25 on 20 routes (preprod + prod),
	/// 0 occurrence, and no compiled emitter in the webroot or in any bin assembly. The skin is the
	/// only emitter, so nothing else can regress it silently. Decision 2 of #458 fixes the shape:
	/// languages derived from the portal (never hardcoded), <c>x-default</c> = portal default,
	/// canonical self-referencing, and prod only at go-live.
	///
	/// The predicates below are pure functions of the emitter's source text, and each is exercised
	/// twice: once on the real file (must hold) and once on a mutated copy of that same text (must
	/// break). A predicate that matched nothing would read as a pass on the real file and would keep
	/// reading as a pass on its mutant — the mutation is what distinguishes the two.
	/// </summary>
	public class SkinHreflangContractTests
	{
		private static readonly string SkinFile = Path.Combine(
			TestRepoRoot.Find(), "DNNPlatform", "Portals", "_default", "Skins", "2shineBS5", "controls", "theme-body.ascx");

		private static readonly string AliasChoiceBenchFile = Path.Combine(
			TestRepoRoot.Find(), "docs", "dnn", "2435-alias-choice-harness.ps1");

		/// <summary>
		/// #2812: the theme's language files for the seven cultures of the site other than its default
		/// (fr-FR, which the base file serves). Each must name the tabs the emitter gates on: the
		/// breadcrumb reads <c>Menu.Tab&lt;id&gt;.Text</c> from exactly these files.
		/// </summary>
		private static readonly string[] ThemeCultureFiles =
		{
			"2shine.en-US.resx", "2shine.es-ES.resx", "2shine.pt-BR.resx", "2shine.ru-RU.resx",
			"2shine.ar-SA.resx", "2shine.fa-IR.resx", "2shine.zh-CN.resx",
		};

		private static readonly string ThemeResxDir = Path.Combine(
			TestRepoRoot.Find(), "DNNPlatform", "Portals", "_default", "Skins", "2shineBS5", "App_LocalResources");

		/// <summary>
		/// #2812: the 2sxc view that serves a fallacy or virtue page, and the page logic it binds
		/// to -- the rule of the key. Both are read as TEXT here; the Python contract
		/// tools/test_2457-p23-70-fallacy-detail.py compiles and executes the latter.
		/// </summary>
		private static readonly string FicheViewFile = Path.Combine(
			TestRepoRoot.Find(), "DNNPlatform", "Portals", "1", "2sxc", "Argumentum", "_FallacyDetail_Root.cshtml");

		private static readonly string EntryPageFile = Path.Combine(
			TestRepoRoot.Find(), "DNNPlatform", "Portals", "1", "2sxc", "Argumentum", "AppCode", "Encyclopedia", "EntryPage.cs");

		private const string EmitterStart = "private void EmitLanguageAlternates()";
		private const string EmitterEnd = "protected string ResourceFilePath";

		/// <summary>
		/// The emitter block only. The file also carries the visible switcher's
		/// <c>Languages="fr-FR:FR,…"</c> attribute, which lists the 8 cultures the switcher exposes —
		/// an assertion scoped to the whole file would read that legitimately hardcoded menu as a
		/// violation, or worse, satisfy a "languages are declared" check it has nothing to do with.
		/// </summary>
		private static string EmitterBlock()
		{
			var text = File.ReadAllText(SkinFile);
			var start = text.IndexOf(EmitterStart, StringComparison.Ordinal);
			Assert.True(start >= 0, "EmitLanguageAlternates() not found in " + SkinFile);
			var end = text.IndexOf(EmitterEnd, start, StringComparison.Ordinal);
			Assert.True(end > start, "could not delimit the emitter block in " + SkinFile);
			var block = text.Substring(start, end - start);
			Assert.True(block.Length > 500, "emitter block looks truncated: " + block.Length + " chars");
			return block;
		}

		private static bool EmitsAlternate(string block) =>
			block.Contains("rel=\\\"alternate\\\"", StringComparison.Ordinal)
			&& block.Contains("hreflang=\\\"", StringComparison.Ordinal);

		private static bool EmitsCanonical(string block) =>
			block.Contains("rel=\\\"canonical\\\"", StringComparison.Ordinal);

		private static bool EmitsXDefault(string block) =>
			block.Contains("hreflang=\\\"x-default\\\"", StringComparison.Ordinal);

		/// <summary>
		/// The culture set comes from the portal, and no culture literal is enumerated: a hardcoded
		/// pair such as <c>"pt-BR","ru-RU"</c> would silently stop tracking the portal the day a
		/// culture is added or retired, which is exactly the failure this grain exists to avoid.
		/// All 8 portal culture codes are banned — the emitter block carries no legitimate literal,
		/// so a partial ban is only a hole (measured in review: a 3-code ban let 5 of 8 through).
		/// </summary>
		private static bool DerivesLanguagesFromPortal(string block) =>
			block.Contains("GetLocales(", StringComparison.Ordinal)
			&& block.Contains("portal.PortalId", StringComparison.Ordinal)
			&& !BannedCultureLiteralSuffixes.Any(suffix => block.Contains(suffix, StringComparison.Ordinal));

		private static readonly string[] BannedCultureLiteralSuffixes =
		{
			"-FR\"", "-US\"", "-ES\"", "-BR\"", "-RU\"", "-CN\"", "-SA\"", "-IR\"",
		};

		private static bool XDefaultUsesPortalDefault(string block) =>
			block.Contains("portal.DefaultLanguage", StringComparison.Ordinal);

		/// <summary>
		/// The canonical names the REQUEST'S OWN PATH, not the tab+culture URL: articles render on
		/// the same tab at /actus/details/&lt;slug&gt; (measured on the prod links), so a
		/// tab-canonical would declare every article a duplicate of the list — the review defect on
		/// #1989. The path comes from <c>Request.RawUrl</c> (query stripped): measured on the
		/// preprod, <c>Request.Url</c> carries the INTERNAL rewritten path (/actus served
		/// /Default.aspx), while RawUrl carries the friendly URL the client asked for.
		/// </summary>
		private static bool CanonicalNamesTheRequestPath(string block) =>
			block.Contains("Request.RawUrl", StringComparison.Ordinal)
			&& block.Contains("Request.Url.GetLeftPart(UriPartial.Path)", StringComparison.Ordinal)
			&& block.Contains("var canonicalUrl = bareView ? currentUrl : requestPath;", StringComparison.Ordinal)
			&& block.Contains(".Append(canonicalUrl)", StringComparison.Ordinal);

		private static bool StripsTheRequestQuery(string block) =>
			block.Contains("var queryAt = raw.IndexOf('?');", StringComparison.Ordinal)
			&& block.Contains("if (queryAt >= 0) { raw = raw.Substring(0, queryAt); }", StringComparison.Ordinal);

		/// <summary>
		/// Alternates are gated to the BARE TAB VIEW: the request path must equal the current
		/// culture's composed URL before any alternate is emitted. A slug has no translation, so an
		/// alternate on a detail view could only point back at the list.
		/// </summary>
		private static bool AlternatesAreGatedToTheBareTabView(string block) =>
			block.Contains("string.Equals(normalizedRequestPath, normalizedCurrentUrl, StringComparison.OrdinalIgnoreCase)", StringComparison.Ordinal);

		private static bool NormalizesOneOptionalTrailingSlash(string block) =>
			block.Contains("DecodedForComparison(requestPath.TrimEnd('/'))", StringComparison.Ordinal)
			&& block.Contains("currentUrl.TrimEnd('/')", StringComparison.Ordinal)
			&& block.Contains("var canonicalUrl = bareView ? currentUrl : requestPath;", StringComparison.Ordinal);

		/// <summary>
		/// #2812: a fallacy or virtue page is the ONE detail view whose address is translated — its
		/// key is the same in every culture and each culture serves it at
		/// <c>&lt;its tab URL&gt;/pk/&lt;key&gt;</c> (measured on the served site, 2027-01-01:
		/// /Sophismes/pk/1045 and /Vertus/pk/1 answer 200 in the 8 languages, while an article at
		/// /actus/details/&lt;slug&gt; has no translated address). It therefore gets what a bare view
		/// gets — composed canonical, one alternate per culture, x-default — each URL carrying the
		/// key. <c>FichePart</c> recognizes it: the request path is the current culture's composed
		/// tab URL plus <c>/pk/&lt;key&gt;</c>, and the key obeys the page's own rule
		/// (AppCode/Encyclopedia/EntryPage.cs, <c>IsKey</c>: digits, at most 9, "0" or no leading
		/// zero). The name "pk" is matched case-insensitively because the site serves /PK/1045 and
		/// /pk/1045 alike (measured 2027-01-01); the part returned is the lower-case form, so the
		/// URLs composed from it exist in one form. The key "0" is the ROOT entry: the page serves
		/// /pk/0 as the bare page itself (measured on the served site 2027-01-01: same title,
		/// description and breadcrumb as the bare address), so its part is empty and the request
		/// takes the bare view's canonical address and alternates -- one content, one set. The two
		/// encyclopedia tabs ALONE read the key: on any other tab the page ignores the segment
		/// (measured on the served site 2027-01-01: /en/Actus/pk/1045 answers the news list), so the
		/// gate <c>IsEncyclopediaTab</c> sits before the call (<see cref="FichePartCall"/>). Every
		/// operand is named here; the behavioural proof (and the served-URL equality) is the FICHE
		/// part of the bench.
		/// </summary>
		private static bool ADetailPageWithATranslatedAddressGetsItsAlternates(string block) =>
			block.Contains("private static string FichePart(string normalizedRequestPath, string normalizedCurrentUrl)", StringComparison.Ordinal)
			&& block.Contains(FichePartCall, StringComparison.Ordinal)
			&& block.Contains("var ficheView = fichePart != null;", StringComparison.Ordinal)
			&& block.Contains("if (ficheView) { canonicalUrl = currentUrl + fichePart; }", StringComparison.Ordinal)
			&& block.Contains("else if (ficheView && emitted >= 2)", StringComparison.Ordinal)
			&& block.Contains(".Append(urlByCulture[culture]).Append(fichePart)", StringComparison.Ordinal)
			&& block.Contains(".Append(defaultUrl).Append(fichePart)", StringComparison.Ordinal)
			&& block.Contains("urlByCulture[culture] = url;", StringComparison.Ordinal)
			// Only the part BEHIND the tab is matched, against the current culture's tab URL compared
			// without case (measured on the served site 2027-01-01: /en/sophismes/pk/1045 and
			// /en/SOPHISMES/pk/1045 answer 200 like /en/Sophismes/pk/1045), and the part written into
			// the URLs is the lower-case form -- or null, which is what says "not such a page".
			&& block.Contains("var match = FicheAddress.Match(normalizedRequestPath.Substring(normalizedCurrentUrl.Length));", StringComparison.Ordinal)
			&& block.Contains("normalizedCurrentUrl.Length), normalizedCurrentUrl, StringComparison.OrdinalIgnoreCase))", StringComparison.Ordinal)
			&& block.Contains(FichePartReturn, StringComparison.Ordinal);

		/// <summary>
		/// The line of <c>FichePart</c> that composes the key part: the emitter's convention, read by
		/// the checks below and by their mutants. An empty part for the root key, "/pk/" plus the key
		/// for any other, null for anything that is not such a page.
		/// </summary>
		private const string FichePartReturn =
			"return match.Success ? (match.Groups[1].Value == \"0\" ? \"\" : \"/pk/\" + match.Groups[1].Value) : null;";

		/// <summary>
		/// The call of <c>FichePart</c> in the decision block, behind the gate of the two encyclopedia
		/// tabs (IsEncyclopediaTab). Read by the checks below and by their mutants: the gate is part
		/// of the call, so a mutation of one is a mutation of the other.
		/// </summary>
		private const string FichePartCall =
			"var fichePart = IsEncyclopediaTab ? FichePart(normalizedRequestPath, normalizedCurrentUrl) : null;";

		/// <summary>
		/// The root key must NOT be appended: /pk/0 is the bare page under a second address (measured
		/// on the served site 2027-01-01), and a part of its own would give one content a second
		/// canonical address and a second set of alternates.
		/// </summary>
		private static bool TheRootKeyTakesTheBareViewsUrls(string block) =>
			block.Contains("(match.Groups[1].Value == \"0\" ? \"\" : \"/pk/\" + match.Groups[1].Value)", StringComparison.Ordinal);

		/// <summary>
		/// The line of the gate that decides: the active tab is one of the two named by a constant.
		/// </summary>
		private const string GateReturn =
			"return tab != null && (tab.TabID == FallaciesTabId || tab.TabID == VirtuesTabId);";

		/// <summary>
		/// The key is read on the two encyclopedia tabs ALONE, as the portal's CURRENT tab says
		/// (<c>PortalSettings.Current.ActiveTab.TabID</c>): 173 (the fallacies, /Sophismes) and 174
		/// (the virtues, /Vertus) -- the tabid=173 and tabid=174 of the served site (measured
		/// 2027-01-01). Elsewhere the segment means nothing: the served site answers the news list at
		/// /en/Actus/pk/1045 (measured 2027-01-01), and that address must keep what it has today, a
		/// canonical of its own and no alternate -- instead of a set of nine that would declare it
		/// the twin of every /Actus. The gate reads the tab, never the request path: the path is
		/// what the rule is about.
		/// </summary>
		private static bool TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly(string block) =>
			block.Contains("private const int FallaciesTabId = 173;", StringComparison.Ordinal)
			&& block.Contains("private const int VirtuesTabId = 174;", StringComparison.Ordinal)
			&& block.Contains("var tab = portal == null ? null : portal.ActiveTab;", StringComparison.Ordinal)
			&& block.Contains(GateReturn, StringComparison.Ordinal)
			&& block.Contains(FichePartCall, StringComparison.Ordinal);

		/// <summary>
		/// The tab IDs the gate names, read off its two constants (<c>private const int …TabId =
		/// N;</c>): exactly two, in rising order.
		/// </summary>
		private static int[] GatedTabIds(string block)
		{
			var ids = System.Text.RegularExpressions.Regex.Matches(block, @"private const int \w+TabId = (\d+);");
			Assert.True(ids.Count == 2, "the gate must name exactly two tab IDs (found " + ids.Count + ")");
			return ids.Cast<System.Text.RegularExpressions.Match>()
				.Select(m => int.Parse(m.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture))
				.OrderBy(n => n).ToArray();
		}

		/// <summary>
		/// The key the emitter accepts is the key the page accepts: "0100" and "+100" are not keys
		/// (one page keeps one address), and the page itself answers 404 on them (measured
		/// 2027-01-01). A wider gate would announce alternates for addresses the page refuses —
		/// the same dishonesty as an alternate pointing back at the list. The name "pk" is read
		/// without case for the same reason: /PK/1045 is served like /pk/1045.
		/// </summary>
		private static bool TheKeyRuleIsThePagesOwnRule(string block) =>
			block.Contains("^/pk/(0|[1-9][0-9]{0,8})$", StringComparison.Ordinal)
			&& block.Contains("RegexOptions.IgnoreCase", StringComparison.Ordinal);

		/// <summary>
		/// The emitter's <c>"/pk/"</c> and the page's key must stay one convention. They live in two
		/// carriers of the repository: the skin gates on the path segment, while the 2sxc view
		/// (_FallacyDetail_Root.cshtml, which serves BOTH tabs -- its kind comes from the view
		/// identifier) reads the same segment as its parameter and builds the page's own links with
		/// it. A rename on the view's side would leave the emitter gating a segment the page no
		/// longer serves: every page would silently lose its alternates, which reads exactly like
		/// "the defect was never there".
		/// </summary>
		private static bool TheEmitterAndThePageShareTheKeyName(string block, string view) =>
			block.Contains(FichePartReturn, StringComparison.Ordinal)
			&& view.Contains("MyPage.Parameters.Get(\"pk\")", StringComparison.Ordinal)
			&& view.Contains("Link.To(parameters: \"pk=\" + key)", StringComparison.Ordinal);

		/// <summary>The key bound the emitter's regex carries: ^/pk/(0|[1-9][0-9]{0,N})$ gives N.</summary>
		private static int KeyDigitsAfterTheFirst(string block)
		{
			var gate = System.Text.RegularExpressions.Regex.Match(block, @"\^/pk/\(0\|\[1-9\]\[0-9\]\{0,(\d+)\}\)\$");
			Assert.True(gate.Success, "the emitter no longer gates the key with ^/pk/(0|[1-9][0-9]{0,N})$");
			return int.Parse(gate.Groups[1].Value);
		}

		/// <summary>
		/// The longest key the page accepts, read off its own rule (AppCode/Encyclopedia/EntryPage.cs,
		/// <c>IsKey</c>): digits only, at most N of them, "0" or no leading zero. The page's text is
		/// a parameter so that the derivation can be exercised on a mutated copy of it.
		/// </summary>
		private static int LongestKeyOfThePage(string page)
		{
			var bounds = System.Text.RegularExpressions.Regex.Matches(page, @"text\.Length <= (\d+)");
			Assert.True(bounds.Count == 1,
				"EntryPage.cs must bound the key with exactly one 'text.Length <= N' (found " + bounds.Count + ")");
			Assert.Contains("text.All(c => c >= '0' && c <= '9')", page, StringComparison.Ordinal);
			Assert.Contains("(text == \"0\" || text[0] != '0')", page, StringComparison.Ordinal);
			return int.Parse(bounds[0].Groups[1].Value);
		}

		/// <summary>
		/// #131 (P23-56): both sides of the bare-view equality are DECODED before they are
		/// compared. IIS hands the request path decoded ("/Règles") while <c>Uri.AbsolutePath</c>
		/// percent-encodes it ("/R%C3%A8gles") — measured 2026-11-30 on .NET Framework and .NET 8 —
		/// so the plain comparison withheld the alternates of every accented tab. The decoded form
		/// is used for the comparison ONLY: the helper is called on the two normalised strings and
		/// nowhere else, so no decoded text is ever written to the page as a URL.
		/// </summary>
		private static bool DecodesBothSidesBeforeComparing(string block) =>
			block.Contains("private static string DecodedForComparison(string value)", StringComparison.Ordinal)
			&& block.Contains("return Uri.UnescapeDataString(value).Normalize();", StringComparison.Ordinal)
			&& block.Contains("DecodedForComparison(requestPath.TrimEnd('/'))", StringComparison.Ordinal)
			&& block.Contains("DecodedForComparison(currentUrl.TrimEnd('/'))", StringComparison.Ordinal)
			&& block.Split(new[] { "DecodedForComparison(" }, StringSplitOptions.None).Length == 4;

		/// <summary>
		/// Per-culture URLs are composed from the portal's CULTURAL ALIAS ROWS — never from
		/// per-culture NavigateURL calls, which #1991 measured return NEUTRAL URLs with content
		/// localization disabled (the 8 alternates would collapse onto one), and never by reading
		/// the localization setting: the alias rows serve the 8 cultures in BOTH states, so they
		/// are the flag-independent anchor. The single NavigateURL call is anchored on the default
		/// culture, whose URL never carries a /&lt;culture&gt; prefix.
		/// </summary>
		private static bool AlternatesAreComposedFromCulturalAliasRows(string block) =>
			block.Contains("GetPortalAliasesByPortalId", StringComparison.Ordinal)
			&& block.Contains("alias.CultureCode", StringComparison.Ordinal)
			&& block.Contains("alias.HTTPAlias", StringComparison.Ordinal)
			&& block.Contains("defaultLanguage, new string[0]", StringComparison.Ordinal)
			&& !block.Contains("ContentLocalizationEnabled", StringComparison.Ordinal);

		/// <summary>
		/// #2435: several alias rows may carry ONE culture. Measured on the served production base
		/// (W2-26, 2026-11-29): fr-FR sits on the primary alias AND on a dev-host row added on
		/// 2026-11-20, and the former "last row wins" assignment let the dev row take fr-FR and
		/// x-default — 7 alternates out of 8 announced a host that does not resolve from outside.
		/// Among the rows of one culture the emitter must now rank: the request's host first, then
		/// the primary alias, then the first encountered. Every operand of that choice is named
		/// here; a source predicate cannot execute the emitter (it is a WebForms skin), so the
		/// behavioural proof is the bench of docs/dnn/2435-alias-choice-harness.ps1 — the emitter's
		/// own text, cut out and compiled by the framework compiler, replayed on the production
		/// table — and, on the served site, the HTML. This pins that the rule cannot be removed silently.
		/// </summary>
		private static bool AliasChoiceRanksRowsOfOneCulture(string block) =>
			block.Contains("var requestAuthority = Request.Url.Authority;", StringComparison.Ordinal)
			&& block.Contains("var rank = AliasRank(alias, requestAuthority);", StringComparison.Ordinal)
			&& block.Contains("if (!aliasRankByCulture.TryGetValue(alias.CultureCode, out held) || rank < held)", StringComparison.Ordinal)
			&& block.Contains("private static int AliasRank(", StringComparison.Ordinal)
			&& block.Contains("AliasAuthority(alias.HTTPAlias), requestAuthority, StringComparison.OrdinalIgnoreCase", StringComparison.Ordinal)
			&& block.Contains("return alias.IsPrimary ? tier : tier + 1;", StringComparison.Ordinal);

		/// <summary>
		/// The request's host outranks the PRIMARY flag, and the primary flag outranks an unrelated
		/// row — the order of the 29/11 coordination decision (ai-01). Read on the rank's own text:
		/// "not on the request's host" is the wider tier (2), and the primary flag only lowers a row
		/// by one inside its tier. An emitter that ranked "primary" first would re-create the defect
		/// for every request that arrives on a non-primary host.
		/// The newline is normalised before matching: the working tree carries CRLF on Windows
		/// (core.autocrlf) and LF on the Linux runner, and a predicate that matched only one of the
		/// two would be green on one machine and red on the other for the same file.
		/// </summary>
		private static bool RequestHostOutranksThePrimaryFlag(string block)
		{
			var normalized = block.Replace("\r\n", "\n");
			var tiers = System.Text.RegularExpressions.Regex.IsMatch(normalized, @"OrdinalIgnoreCase\)\s*\?\s*0\s*:\s*2;");
			var primaryLowersInsideItsTier =
				System.Text.RegularExpressions.Regex.IsMatch(normalized, @"return alias\.IsPrimary \? tier : tier \+ 1;");
			return tiers && primaryLowersInsideItsTier;
		}

		/// <summary>
		/// The canonical target is a value computed at request time. A literal would name one fixed
		/// page for every page of the site — the classic way a canonical does more harm than its
		/// absence. Asserted exactly where it is decidable: the C# string literal that carries
		/// <c>href=</c> must close immediately, leaving the target to an <c>.Append(…)</c>.
		/// </summary>
		private static bool CanonicalHrefIsComputed(string block)
		{
			const string marker = "rel=\\\"canonical\\\" href=\\\"";
			var at = block.IndexOf(marker, StringComparison.Ordinal);
			if (at < 0) { return false; }
			var after = at + marker.Length;
			return block.Length > after + 1 && block[after] == '"' && block[after + 1] == ')';
		}

		/// <summary>
		/// Applies a mutation to the real emitter text. The mutation is asserted to apply: a mutation
		/// that silently did nothing would leave the invariant holding and read as "the control
		/// passed", which is the exact way an inverse control can lie.
		/// </summary>
		private static string Mutate(string block, string from, string to)
		{
			Assert.Contains(from, block, StringComparison.Ordinal);
			return block.Replace(from, to);
		}

		[Fact]
		public void TheServedSkinEmitsAlternatesCanonicalAndXDefault()
		{
			var block = EmitterBlock();
			Assert.True(EmitsAlternate(block), "the emitter does not write rel=\"alternate\" hreflang links");
			Assert.True(EmitsCanonical(block), "the emitter does not write a rel=\"canonical\" link");
			Assert.True(EmitsXDefault(block), "the emitter does not write an x-default alternate");
		}

		[Fact]
		public void LanguagesAreDerivedFromThePortalAndNeverHardcoded()
		{
			var block = EmitterBlock();
			Assert.True(DerivesLanguagesFromPortal(block),
				"the emitter must read the portal's locales (LocaleController.GetLocales) and must not enumerate culture literals");
			Assert.True(XDefaultUsesPortalDefault(block),
				"x-default must target portal.DefaultLanguage, never a literal culture");
			Assert.True(CanonicalHrefIsComputed(block),
				"the canonical target must be computed per request, never a literal URL");
			Assert.True(CanonicalNamesTheRequestPath(block),
				"the canonical must name the request's own path — a tab+culture canonical declares every "
				+ "article a duplicate of the list (measured: articles render at /actus/details/<slug>)");
			Assert.True(AlternatesAreGatedToTheBareTabView(block),
				"alternates must be gated to the bare tab view — a slug has no translation, so an alternate "
				+ "on a detail view can only point back at the list");
			Assert.True(AlternatesAreComposedFromCulturalAliasRows(block),
				"per-culture URLs must be composed from the cultural alias rows, never from per-culture "
				+ "NavigateURL calls (neutral URLs with localization disabled, #1991) and never by reading "
				+ "the localization setting");
			Assert.True(StripsTheRequestQuery(block),
				"the primary RawUrl query removal must be present; checking only the fallback misses its deletion");
			Assert.True(NormalizesOneOptionalTrailingSlash(block),
				"/en and /en/ are the same bare view; the canonical must use the composed form on that view");
		}

		[Fact]
		public void TheAlternatesAreAddedToThePageHeadAndGuardedAgainstFailure()
		{
			var block = EmitterBlock();
			Assert.Contains("FindControl(\"Head\")", block, StringComparison.Ordinal);
			Assert.Contains("head.Controls.Add(", block, StringComparison.Ordinal);
			// SEO only: an exception here must never take the page down.
			Assert.Contains("catch", block, StringComparison.Ordinal);
			// One emission per request, whatever the render path.
			Assert.Contains("_alternatesEmitted", block, StringComparison.Ordinal);
		}

		// --- inverse controls: each predicate must go RED on a mutated copy of the real text ---

		[Fact]
		public void WithoutTheXDefaultLineTheXDefaultCheckFails()
		{
			var mutated = Mutate(EmitterBlock(), "hreflang=\\\"x-default\\\"", "hreflang=\\\"default\\\"");
			Assert.True(EmitsAlternate(mutated), "control is broken: the mutation also removed the alternates");
			Assert.False(EmitsXDefault(mutated), "the x-default check passed on text with no x-default — it is vacuous");
		}

		[Fact]
		public void WithoutTheCanonicalLinkTheCanonicalCheckFails()
		{
			var mutated = Mutate(EmitterBlock(), "rel=\\\"canonical\\\"", "rel=\\\"prefetch\\\"");
			Assert.False(EmitsCanonical(mutated), "the canonical check passed on text with no canonical — it is vacuous");
		}

		[Fact]
		public void WithAHardcodedCultureListThePortalDerivationCheckFails()
		{
			// pt-BR/ru-RU: the pair that escaped the earlier 3-code ban (review-observed) — this
			// control bites only because all 8 codes are now banned, proving the hole is closed.
			var mutated = Mutate(EmitterBlock(), "locales.Keys", "new[] { \"pt-BR\", \"ru-RU\" }");
			Assert.False(DerivesLanguagesFromPortal(mutated),
				"the hardcoded-culture check passed on a literal culture list — it is vacuous");
		}

		[Fact]
		public void WithALiteralXDefaultCultureThePortalDefaultCheckFails()
		{
			var mutated = Mutate(EmitterBlock(), "portal.DefaultLanguage", "\"fr-FR\"");
			Assert.False(XDefaultUsesPortalDefault(mutated),
				"the x-default source check passed on a literal culture — it is vacuous");
		}

		[Fact]
		public void WithALiteralCanonicalUrlTheComputedTargetCheckFails()
		{
			var mutated = Mutate(EmitterBlock(),
				"rel=\\\"canonical\\\" href=\\\"\"", "rel=\\\"canonical\\\" href=\\\"https://dnn.argumentum.myia.io/\\\"");
			Assert.False(CanonicalHrefIsComputed(mutated),
				"the computed-canonical check passed on a literal URL — it is vacuous");
		}

		// --- inverse controls for the #1989 rework (canonical on detail views, bare-view gate, alias composition) ---

		[Fact]
		public void WithAnUnconditionalTabCanonicalTheRequestPathCheckFails()
		{
			// A composed canonical is correct ONLY on a bare view. On an article it would name the
			// list, declaring the article a duplicate of /actus (the #1989 review defect).
			var mutated = Mutate(EmitterBlock(),
				"var canonicalUrl = bareView ? currentUrl : requestPath;", "var canonicalUrl = currentUrl;");
			Assert.False(CanonicalNamesTheRequestPath(mutated),
				"the request-path canonical check passed on an unconditional tab-canonical — it is vacuous");
		}

		[Fact]
		public void WithoutThePrimaryQueryRemovalTheQueryCheckFails()
		{
			// This mutates the actual RawUrl branch, not the fallback: the previous inverse control
			// could stay green after this primary removal was deleted (web2 review on #1989).
			var mutated = Mutate(EmitterBlock(),
				"if (queryAt >= 0) { raw = raw.Substring(0, queryAt); }", "if (false) { raw = raw.Substring(0, queryAt); }");
			Assert.False(StripsTheRequestQuery(mutated),
				"the primary query-removal check passed with the removal disabled — it is vacuous");
		}

		[Fact]
		public void WithoutTheQueryStrippingTheRequestPathCheckFails()
		{
			var mutated = Mutate(EmitterBlock(),
				"Request.Url.GetLeftPart(UriPartial.Path)", "Request.Url.GetLeftPart(UriPartial.Query)");
			Assert.False(CanonicalNamesTheRequestPath(mutated),
				"the request-path canonical check passed on a query-bearing canonical — it is vacuous");
		}

		[Fact]
		public void BuiltOnTheRewrittenInternalUrlTheRequestPathCheckFails()
		{
			// Request.Url carries the INTERNAL rewritten path on this portal (measured 2026-10-26:
			// /actus served /Default.aspx) — a canonical built on it names a URL the client never
			// asked for. RawUrl is the friendly URL the client requested.
			var mutated = Mutate(EmitterBlock(), "Request.RawUrl", "Request.FilePath");
			Assert.False(CanonicalNamesTheRequestPath(mutated),
				"the request-path canonical check passed on an internally-rewritten canonical — it is vacuous");
		}

		[Fact]
		public void WithoutTheBareViewGateTheGateCheckFails()
		{
			var mutated = Mutate(EmitterBlock(),
				"string.Equals(normalizedRequestPath, normalizedCurrentUrl, StringComparison.OrdinalIgnoreCase)", "true");
			Assert.False(AlternatesAreGatedToTheBareTabView(mutated),
				"the bare-view gate check passed with the gate removed — it is vacuous");
		}

		[Fact]
		public void WithoutTrailingSlashNormalizationTheSlashCheckFails()
		{
			// Measured 2026-10-26 on preprod: /en emitted 0 alternates while /en/ emitted 9.
			// Removing either normalization must break this predicate, not merely change a comment.
			var withoutRequestNormalization = Mutate(EmitterBlock(),
				"DecodedForComparison(requestPath.TrimEnd('/'))", "DecodedForComparison(requestPath)");
			Assert.False(NormalizesOneOptionalTrailingSlash(withoutRequestNormalization),
				"the slash check passed without request-path normalization — it is vacuous");
			var withoutCurrentNormalization = Mutate(EmitterBlock(),
				"currentUrl.TrimEnd('/')", "currentUrl");
			Assert.False(NormalizesOneOptionalTrailingSlash(withoutCurrentNormalization),
				"the slash check passed without current-URL normalization — it is vacuous");
		}

		/// <summary>
		/// #131 (P23-56). The source predicates pin the shape; this pins the BEHAVIOUR on the
		/// text of the emitter itself: an accented tab (/Règles, /Téléchargements) is read as a
		/// bare view, in the decoded and in the percent-encoded request form, and the comparison
		/// that shipped before must reproduce the reported defect — 0 alternate.
		/// </summary>
		[Fact]
		public void TheAccentedTabsAreReadAsBareViewsOnTheFrameworkCompiler()
		{
			Assert.True(DecodesBothSidesBeforeComparing(EmitterBlock()), "the emitter does not decode both sides");
			var (exit, output) = RunAliasChoiceBench(SkinFile);
			Assert.Equal(0, exit);
			Assert.Contains("RESULT|OK", output, StringComparison.Ordinal);
			Assert.Contains("ACCENT|cases=9|failures=0", output, StringComparison.Ordinal);
			Assert.Contains("ACCENT-OLD|old_bare=false|new_bare=true", output, StringComparison.Ordinal);
		}

		/// <summary>
		/// The mutant keeps every call site: it only makes the helper return its argument. The
		/// shape is intact, the behaviour is the defect — only the behavioural bench can see it.
		/// </summary>
		[Fact]
		public void WithTheDecodingBlindTheAccentedTabsLoseTheirAlternates()
		{
			var mutant = Mutate(File.ReadAllText(SkinFile),
				"return Uri.UnescapeDataString(value).Normalize();", "return value;");
			var path = Path.Combine(Path.GetTempPath(),
				"p2356-mutant-" + Guid.NewGuid().ToString("N") + ".ascx");
			File.WriteAllText(path, mutant);
			try
			{
				var (exit, output) = RunAliasChoiceBench(path);
				Assert.NotEqual(0, exit);
				Assert.Contains("COMPILED|OK", output, StringComparison.Ordinal);
				Assert.Contains("RESULT|FAIL|accent|", output, StringComparison.Ordinal);
				Assert.Contains("failures=4", output, StringComparison.Ordinal);
			}
			finally
			{
				File.Delete(path);
			}
			// And the source predicate sees the same mutant on the emitter block.
			Assert.False(DecodesBothSidesBeforeComparing(
				mutant.Substring(mutant.IndexOf(EmitterStart, StringComparison.Ordinal))),
				"the decoding check passed on a helper that decodes nothing");
		}

		[Fact]
		public void WithPerCultureNavigateUrlsTheAliasCompositionCheckFails()
		{
			// the pre-rework shape: NavigateURL called per culture — neutral URLs with localization
			// disabled (#1991), the 8 alternates collapsing onto one
			var mutated = Mutate(EmitterBlock(),
				"defaultLanguage, new string[0]", "culture, new string[0]");
			Assert.False(AlternatesAreComposedFromCulturalAliasRows(mutated),
				"the alias-composition check passed on per-culture NavigateURL calls — it is vacuous");
		}

		[Fact]
		public void WithoutTheAliasRowsTheAliasCompositionCheckFails()
		{
			var mutated = Mutate(EmitterBlock(), "GetPortalAliasesByPortalId", "GetPortalAlias");
			Assert.False(AlternatesAreComposedFromCulturalAliasRows(mutated),
				"the alias-composition check passed without the cultural alias rows — it is vacuous");
		}

		[Fact]
		public void ReadingTheLocalizationFlagTheAliasCompositionCheckFails()
		{
			// the emitter must work in BOTH states of the localization setting: reading it would
			// pick a winner before the go-live decision is made
			var mutated = Mutate(EmitterBlock(),
				"GetPortalAliasesByPortalId(", "ContentLocalizationEnabled ? GetPortalAliasesByPortalId(");
			Assert.False(AlternatesAreComposedFromCulturalAliasRows(mutated),
				"the flag-independence check passed on a flag-reading emitter — it is vacuous");
		}

		// --- inverse controls for the #2435 alias ranking (several rows may carry ONE culture) ---

		[Fact]
		public void TheAliasChoiceIsRankedAndDoesNotDependOnTheEnumerationOrder()
		{
			// W2-26 measured the production table on 2026-11-29: fr-FR sits on the primary alias
			// (id 8, www.argumentum.games) AND on a dev-host row added on 2026-11-20 (id 12). The
			// shape before this grain — "last row wins" — let the dev row take fr-FR and x-default,
			// and 7 alternates out of 8 announced a host that does not resolve from outside.
			var block = EmitterBlock();
			Assert.True(AliasChoiceRanksRowsOfOneCulture(block),
				"among the rows that carry one culture the emitter must RANK (request host, then primary, "
				+ "then first encountered) — an assignment that keeps the last row wins hands fr-FR to the "
				+ "dev-host row and re-creates #2435");
			Assert.True(RequestHostOutranksThePrimaryFlag(block),
				"the request's host must outrank the primary flag, and the primary flag an unrelated row "
				+ "(the 29/11 coordination decision)");
		}

		[Fact]
		public void WithLastRowWinsTheAliasRankingCheckFails()
		{
			var mutated = Mutate(EmitterBlock(),
				"if (!aliasRankByCulture.TryGetValue(alias.CultureCode, out held) || rank < held)",
				"if (!aliasRankByCulture.TryGetValue(alias.CultureCode, out held) || true)");
			Assert.False(AliasChoiceRanksRowsOfOneCulture(mutated),
				"the ranking check passed on an unconditional assignment — every row overwrote the previous "
				+ "one, which is the #2435 defect, so the check would be vacuous");
		}

		[Fact]
		public void WithAConstantRankTheAliasRankingCheckFails()
		{
			var mutated = Mutate(EmitterBlock(),
				"var rank = AliasRank(alias, requestAuthority);", "var rank = 0;");
			Assert.False(AliasChoiceRanksRowsOfOneCulture(mutated),
				"the ranking check passed with a constant rank — the request's host no longer takes part in "
				+ "the choice, so the check would be vacuous");
		}

		[Fact]
		public void WithThePrimaryFlagDroppedTheRankOrderCheckFails()
		{
			var mutated = Mutate(EmitterBlock(),
				"return alias.IsPrimary ? tier : tier + 1;", "return tier;");
			Assert.False(RequestHostOutranksThePrimaryFlag(mutated),
				"the order check passed with the primary flag dropped — a culture's primary row would then "
				+ "tie with any unrelated row of the same tier, so the check would be vacuous");
		}

		[Fact]
		public void WithTheTiersSwappedTheRankOrderCheckFails()
		{
			// the order that re-creates the defect for every request arriving on a non-primary host
			var swapped = Mutate(Mutate(EmitterBlock(), "? 0", "? 2"), ": 2;", ": 0;");
			Assert.False(RequestHostOutranksThePrimaryFlag(swapped),
				"the order check passed with the tiers swapped — primary-elsewhere would outrank the "
				+ "request's own host, so the check would be vacuous");
		}
		/// <summary>
		/// The behavioural contract of #2435: the emitter's own selection loop and its two helpers
		/// are cut OUT of the skin, verbatim, compiled by the .NET Framework compiler -- the C# 5
		/// one a skin falls back to when the served web.config carries no &lt;system.codedom&gt; node
		/// (#2398) -- and replayed on the production alias table read on 2026-11-29 (W2-26).
		///
		/// A source predicate cannot EXECUTE the emitter (theme-body.ascx is a WebForms inline
		/// &lt;script runat="server"&gt; control the test project cannot compile), so the predicates
		/// above pin the SHAPE of the rule while this bench pins its BEHAVIOUR: a request on
		/// www.argumentum.games must take fr-FR = id 8, a request on the dev host id 12, and the
		/// choice must not depend on the enumeration order.
		///
		/// The bench lives in docs/dnn/2435-alias-choice-harness.ps1, beside the #2398 instruments it
		/// shares its compiler with.
		/// </summary>
		[Fact]
		public void TheVerbatimAliasChoiceReplaysTheW226TableOnTheFrameworkCompiler()
		{
			var (exit, output) = RunAliasChoiceBench(SkinFile);
			Assert.Equal(0, exit);
			Assert.Contains("RESULT|OK", output, StringComparison.Ordinal);
			Assert.Contains("COMPILED|OK", output, StringComparison.Ordinal);
			// The compiler oracle: the very same source plus ONE C# 6 construct must be refused, so
			// "compiled" says something about the language level and not only about the syntax.
			Assert.Contains("CS5_ORACLE|OK", output, StringComparison.Ordinal);
			// The contract case of the coordination decision: the W2-26 rows, in BOTH enumeration
			// orders, for a request on the production host and on the dev host. The WHOLE choice is
			// compared (8 cultures), not only fr-FR.
			Assert.Contains(
				"ar-SA=14,en-US=13,es-ES=15,fa-IR=16,fr-FR=8,pt-BR=17,ru-RU=18,zh-CN=19|OK",
				output, StringComparison.Ordinal);
			Assert.Contains(
				"ar-SA=14,en-US=13,es-ES=15,fa-IR=16,fr-FR=12,pt-BR=17,ru-RU=18,zh-CN=19|OK",
				output, StringComparison.Ordinal);
			Assert.DoesNotContain("UNEXPECTED", output, StringComparison.Ordinal);
			Assert.Contains("failures=0", output, StringComparison.Ordinal);
			// The rule must agree with the 3-step rule of the decision on every table of the
			// exhaustive domain, and must not depend on the enumeration order.
			Assert.Contains("mismatch_reading=0", output, StringComparison.Ordinal);
			// Every divergence from the LITERAL reading of the decision must have the on-host-tie
			// form: two equal counts would also be given by two different sets of the same size.
			Assert.Contains("literal_set_equal=true", output, StringComparison.Ordinal);
			Assert.Contains("order_dependent=0", output, StringComparison.Ordinal);
			// And the rule BEFORE the fix must reproduce the reported defect, otherwise this bench
			// would be telling a wrong story about it.
			Assert.Contains("MASTER-MODEL|reported|", output, StringComparison.Ordinal);
		}

		/// <summary>
		/// The bench must be able to SEE a broken skin. This mutant leaves every source predicate
		/// GREEN -- the call site of the helper is unchanged -- and breaks the choice: the helper
		/// returns the raw alias, path included, where it must return the authority, so the dev row
		/// stops matching the request's host and a request on the dev host takes the primary row
		/// (id 8) instead of id 12. Only a behavioural bench can see it.
		/// </summary>
		[Fact]
		public void WithTheAuthorityHelperBlindTheBehaviouralBenchSeesIt()
		{
			var mutant = Mutate(File.ReadAllText(SkinFile),
				"return slashAt >= 0 ? value.Substring(0, slashAt) : value;",
				"return httpAlias;");
			var path = Path.Combine(Path.GetTempPath(),
				"p2435-mutant-" + Guid.NewGuid().ToString("N") + ".ascx");
			File.WriteAllText(path, mutant);
			try
			{
				var (exit, output) = RunAliasChoiceBench(path);
				Assert.NotEqual(0, exit);
				Assert.Contains("RESULT|FAIL", output, StringComparison.Ordinal);
				// The failure must be the BEHAVIOUR, not an accident of the bench (a missing marker,
				// a compile error): the mutant compiles, and the bench must say it chose the wrong row.
				Assert.Contains("UNEXPECTED", output, StringComparison.Ordinal);
			}
			finally
			{
				File.Delete(path);
			}
		}

		// --- #2812: a fallacy or virtue page is the one detail view whose address is translated ---

		[Fact]
		public void AFallacyOrVirtuePageGetsItsAlternatesInEveryLanguage()
		{
			var block = EmitterBlock();
			Assert.True(ADetailPageWithATranslatedAddressGetsItsAlternates(block),
				"a fallacy or virtue page (<its tab URL>/pk/<key>) has one address per culture: it must get the "
				+ "composed canonical, one alternate per culture and x-default, each carrying the key");
			Assert.True(TheKeyRuleIsThePagesOwnRule(block),
				"the key the emitter accepts must be the key the page accepts (EntryPage.IsKey), read without case");
			Assert.True(TheEmitterAndThePageShareTheKeyName(block, File.ReadAllText(FicheViewFile)),
				"the emitter's /pk/ and the view's parameter \"pk\" must stay one convention");
			Assert.True(TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly(block),
				"the key must be read on the two encyclopedia tabs alone (173, 174): any other tab ignores the segment");
		}

		/// <summary>
		/// The tabs the emitter gates on are the tabs the theme names. Two carriers of the grain,
		/// one pair of IDs: the emitter's constants (this grain's hreflang half) and the labels
		/// <c>Menu.Tab&lt;id&gt;.Text</c> of the theme's seven language files (its breadcrumb and menu
		/// half). A tab ID moved on one side alone would leave the emitter gating a tab that no
		/// longer serves the pages -- every page silently losing its alternates -- or a label that
		/// names a tab nobody gates.
		/// </summary>
		[Fact]
		public void TheGatedTabsAreTheTabsTheThemeNamesInEveryLanguage()
		{
			var ids = GatedTabIds(EmitterBlock());
			Assert.Equal(new[] { 173, 174 }, ids);
			foreach (var file in ThemeCultureFiles)
			{
				var resx = XDocument.Load(Path.Combine(ThemeResxDir, file));
				foreach (var id in ids)
				{
					var label = resx.Descendants("data")
						.Where(d => (string?)d.Attribute("name") == "Menu.Tab" + id + ".Text")
						.Select(d => (string?)d.Element("value"))
						.SingleOrDefault();
					Assert.False(string.IsNullOrWhiteSpace(label), file + " carries no Menu.Tab" + id + ".Text");
				}
			}
		}

		/// <summary>
		/// The gate check distinguishes: a gate that forgets one of the two tabs -- or names another
		/// tab in its place -- must fail it. The fiche check does NOT see the first mutant (asserted):
		/// its call and every pinned literal are intact, which is why this check exists.
		/// </summary>
		[Fact]
		public void WithTheGateTakenOffOneTabTheGateCheckFails()
		{
			var withoutTheVirtues = Mutate(EmitterBlock(), GateReturn, "return tab != null && tab.TabID == FallaciesTabId;");
			Assert.False(TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly(withoutTheVirtues),
				"the gate check passed on an emitter that no longer reads the virtues tab -- it is vacuous");
			Assert.True(ADetailPageWithATranslatedAddressGetsItsAlternates(withoutTheVirtues),
				"control is broken: the fiche check sees this mutant, so the gate check has no reason to exist");
			var anotherTab = Mutate(EmitterBlock(), "private const int FallaciesTabId = 173;", "private const int FallaciesTabId = 172;");
			Assert.False(TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly(anotherTab),
				"the gate check passed on an emitter that gates another tab than the fallacies' -- it is vacuous");
			Assert.Equal(new[] { 172, 174 }, GatedTabIds(anotherTab));
			Assert.True(TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly(EmitterBlock()),
				"control is broken: the gate check is red on the skin itself");
		}

		/// <summary>
		/// The emitter's key gate is checked against the page's rule rather than trusted: the page
		/// bounds the key by a length (EntryPage.IsKey) and refuses a leading zero, and the emitter's
		/// regex must admit exactly the same keys -- a page the emitter announces that the page
		/// refuses (404) is an alternate to nowhere.
		/// </summary>
		[Fact]
		public void TheLongestKeyTheEmitterAcceptsIsTheLongestKeyThePageAccepts()
		{
			Assert.Equal(LongestKeyOfThePage(File.ReadAllText(EntryPageFile)), KeyDigitsAfterTheFirst(EmitterBlock()) + 1);
		}

		[Fact]
		public void WithAWiderKeyGateTheKeyRuleChecksFail()
		{
			// the emitter side of the derivation: one more digit than the page accepts
			var digits = KeyDigitsAfterTheFirst(EmitterBlock());
			var mutated = Mutate(EmitterBlock(), "{0," + digits + "})$", "{0," + (digits + 1) + "})$");
			Assert.False(TheKeyRuleIsThePagesOwnRule(mutated),
				"the key-rule check passed on a gate wider than the page's rule -- it is vacuous");
			Assert.NotEqual(LongestKeyOfThePage(File.ReadAllText(EntryPageFile)), KeyDigitsAfterTheFirst(mutated) + 1);
		}

		[Fact]
		public void WithThePageBoundingTheKeyDifferentlyTheDerivationFails()
		{
			// the page side of the derivation: the bound read from EntryPage.cs must be what is compared
			var page = LongestKeyOfThePage(File.ReadAllText(EntryPageFile));
			var mutatedPage = Mutate(File.ReadAllText(EntryPageFile), "text.Length <= " + page, "text.Length <= " + (page + 1));
			Assert.NotEqual(LongestKeyOfThePage(mutatedPage), KeyDigitsAfterTheFirst(EmitterBlock()) + 1);
		}

		[Fact]
		public void WithACaseSensitiveKeyNameTheKeyRuleCheckFails()
		{
			// /PK/1045 is served like /pk/1045 (measured 2027-01-01): read with case, the upper-case
			// spelling would keep its own canonical and lose its alternates
			var mutated = Mutate(EmitterBlock(),
				"RegexOptions.IgnoreCase | System.Text.RegularExpressions.RegexOptions.Compiled",
				"System.Text.RegularExpressions.RegexOptions.Compiled");
			Assert.False(TheKeyRuleIsThePagesOwnRule(mutated),
				"the key-rule check passed on a case-sensitive /pk/ -- it is vacuous");
		}

		[Fact]
		public void WithoutTheKeyOnTheAlternatesTheFicheCheckFails()
		{
			var mutated = Mutate(EmitterBlock(),
				".Append(urlByCulture[culture]).Append(fichePart)", ".Append(urlByCulture[culture])");
			Assert.False(ADetailPageWithATranslatedAddressGetsItsAlternates(mutated),
				"the fiche check passed while the alternates of a page pointed at the bare tab -- it is vacuous");
		}

		[Fact]
		public void WithoutTheKeyOnXDefaultTheFicheCheckFails()
		{
			var mutated = Mutate(EmitterBlock(),
				".Append(defaultUrl).Append(fichePart)", ".Append(defaultUrl)");
			Assert.False(ADetailPageWithATranslatedAddressGetsItsAlternates(mutated),
				"the fiche check passed while x-default pointed at the bare tab -- it is vacuous");
		}

		[Fact]
		public void WithoutTheComposedCanonicalTheFicheCheckFails()
		{
			var mutated = Mutate(EmitterBlock(),
				"if (ficheView) { canonicalUrl = currentUrl + fichePart; }", "if (false) { canonicalUrl = currentUrl + fichePart; }");
			Assert.False(ADetailPageWithATranslatedAddressGetsItsAlternates(mutated),
				"the fiche check passed while a page kept the request's own spelling as canonical -- it is vacuous");
		}

		[Fact]
		public void WithoutTheFicheBranchTheFicheCheckFails()
		{
			var mutated = Mutate(EmitterBlock(),
				"else if (ficheView && emitted >= 2)", "else if (false && emitted >= 2)");
			Assert.False(ADetailPageWithATranslatedAddressGetsItsAlternates(mutated),
				"the fiche check passed with the branch that emits a page's alternates disabled -- it is vacuous");
		}

		[Fact]
		public void WithTheRecognitionDisconnectedTheFicheCheckFails()
		{
			// the helper and its regex are intact; only its call no longer uses it
			var mutated = Mutate(EmitterBlock(),
				FichePartCall, "var fichePart = (string)null;");
			Assert.False(ADetailPageWithATranslatedAddressGetsItsAlternates(mutated),
				"the fiche check passed on an emitter that never recognises a page -- it is vacuous");
		}

		[Fact]
		public void WithTheKeyRenamedOnEitherSideTheKeyNameCheckFails()
		{
			var block = EmitterBlock();
			var view = File.ReadAllText(FicheViewFile);
			var renamedOnThePage = Mutate(view, "MyPage.Parameters.Get(\"pk\")", "MyPage.Parameters.Get(\"id\")");
			Assert.False(TheEmitterAndThePageShareTheKeyName(block, renamedOnThePage),
				"the key-name check passed on a view that reads another parameter -- it is vacuous");
			var renamedInTheEmitter = Mutate(block,
				FichePartReturn, FichePartReturn.Replace("/pk/", "/key/", StringComparison.Ordinal));
			Assert.False(TheEmitterAndThePageShareTheKeyName(renamedInTheEmitter, view),
				"the key-name check passed on an emitter gating another segment -- it is vacuous");
		}

		[Fact]
		public void WithEitherHalfOfTheAddressKeptInItsRequestCaseTheFicheCheckFails()
		{
			// The tab is served in any case (/en/sophismes, /en/SOPHISMES) and so is the segment
			// (/PK): the comparison must ignore case on both, and the part written into the URLs
			// must be the composed, lower-case one. One mutant per half.
			var tabComparedWithCase = Mutate(EmitterBlock(),
				"normalizedCurrentUrl.Length), normalizedCurrentUrl, StringComparison.OrdinalIgnoreCase))",
				"normalizedCurrentUrl.Length), normalizedCurrentUrl, StringComparison.Ordinal))");
			Assert.False(ADetailPageWithATranslatedAddressGetsItsAlternates(tabComparedWithCase),
				"the fiche check passed on a tab prefix compared with case -- it is vacuous");
			var partKeptAsRequested = Mutate(EmitterBlock(),
				FichePartReturn, "return match.Success ? (match.Groups[1].Value == \"0\" ? \"\" : match.Value) : null;");
			Assert.False(ADetailPageWithATranslatedAddressGetsItsAlternates(partKeptAsRequested),
				"the fiche check passed while the request's spelling of the key was written into the URLs -- it is vacuous");
		}

		/// <summary>
		/// The source predicates pin the shape; this pins the BEHAVIOUR on the emitter's own text.
		/// The bench cuts the decision block and its helper out of the skin, compiles them with the
		/// framework compiler and replays them on the production alias table: 26 cases -- 10 pages
		/// (both tabs, fr/en/zh, /PK, a percent-encoded key, a trailing slash, nine digits, a single
		/// culture emitted), 6 bare views (4 of the bare tab, and the root key /pk/0 on both tabs:
		/// the served site gives it the bare page's content, 2027-01-01) and 10 addresses that are
		/// NOT such a page (three keys the page refuses, an extra segment, another detail shape, a
		/// foreign tab, an article, a host without alias row, and the key asked on ANOTHER tab --
		/// /en/Actus/pk/1045 and /en/Actus/pk/0, which must keep a canonical of their own and no
		/// alternate). Each case names its active tab (173, 174 or 148, the tabid= of the served
		/// site). Each head is compared whole with a three-line model, and the composed tab URLs must
		/// equal the 8 the served site gives for the bare tab.
		/// And the rule BEFORE the fix must reproduce the reported defect of #2812: on a page, the
		/// request's own path as canonical and 0 alternate.
		/// </summary>
		[Fact]
		public void ThePagesGetTheirAlternatesOnTheFrameworkCompiler()
		{
			var (exit, output) = RunAliasChoiceBench(SkinFile);
			Assert.Equal(0, exit);
			Assert.Contains("COMPILED|OK", output, StringComparison.Ordinal);
			Assert.Contains("RESULT|OK", output, StringComparison.Ordinal);
			Assert.Contains("FICHE|cases=26|failures=0|served_urls=true", output, StringComparison.Ordinal);
			Assert.Contains("FICHE-OLD|old_alternates=0|new_alternates=9|old_canonical_self=true", output, StringComparison.Ordinal);
		}

		/// <summary>
		/// Bench-ONLY: every source predicate stays GREEN on this mutant (asserted below). The helper,
		/// its call and each pinned literal are intact -- the composed canonical is still COMPUTED --
		/// but the line that writes it in place of the fallback is narrowed back to the bare view, so
		/// a page asked in another spelling (a trailing slash, a lower-case tab, /PK, percent-encoded
		/// digits) keeps the request's own path as canonical while its alternates point at the
		/// composed addresses. The 6 pages asked in the composed spelling cannot tell: only a bench
		/// that reads the emitted head can. Neither can the 4 bare views (they still take the branch)
		/// nor the 10 addresses that are not a page. The 2 root-key addresses lose the bare view's
		/// canonical as well.
		/// </summary>
		[Fact]
		public void WithTheComposedCanonicalNeverWrittenTheBehaviouralBenchSeesIt()
		{
			var (exit, output, mutant) = BenchOfMutant("if (bareView || ficheView)", "if (bareView)");
			var block = mutant.Substring(mutant.IndexOf(EmitterStart, StringComparison.Ordinal));
			Assert.True(ADetailPageWithATranslatedAddressGetsItsAlternates(block), "control is broken: the source sees this mutant");
			Assert.True(TheKeyRuleIsThePagesOwnRule(block), "control is broken: the source sees this mutant");
			Assert.True(TheRootKeyTakesTheBareViewsUrls(block), "control is broken: the source sees this mutant");
			Assert.True(TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly(block), "control is broken: the source sees this mutant");
			Assert.NotEqual(0, exit);
			// The failure must be the BEHAVIOUR, not an accident of the bench: the mutant compiles.
			Assert.Contains("COMPILED|OK", output, StringComparison.Ordinal);
			Assert.Contains("RESULT|FAIL|fiche|cases=26|failures=6|served_urls=true|first=fiche_trailing_slash ", output, StringComparison.Ordinal);
		}

		/// <summary>
		/// Bench-ONLY as well (asserted): the branch that emits a BARE view's alternates is disabled.
		/// Every literal the fiche check and the gate check pin is intact, and the links are still
		/// written somewhere in the emitter (the fiche branch), so no predicate that reads the text
		/// can tell. The 3 bare views that emit alternates lose them (the fourth emits a single
		/// culture: nothing to lose); the 2 root-key addresses keep theirs, since they take the fiche
		/// branch, whose part is empty -- the same links; the pages are not concerned.
		/// </summary>
		[Fact]
		public void WithTheBareViewSilencedTheBehaviouralBenchSeesIt()
		{
			var (exit, output, mutant) = BenchOfMutant("if (bareView && emitted >= 2)", "if (false && emitted >= 2)");
			var block = mutant.Substring(mutant.IndexOf(EmitterStart, StringComparison.Ordinal));
			Assert.True(EmitsAlternate(block), "control is broken: the source sees this mutant");
			Assert.True(ADetailPageWithATranslatedAddressGetsItsAlternates(block), "control is broken: the source sees this mutant");
			Assert.True(TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly(block), "control is broken: the source sees this mutant");
			Assert.NotEqual(0, exit);
			Assert.Contains("COMPILED|OK", output, StringComparison.Ordinal);
			Assert.Contains("RESULT|FAIL|fiche|cases=26|failures=3|served_urls=true|first=bare_en ", output, StringComparison.Ordinal);
		}

		/// <summary>
		/// The other half of the contract: an address that is NOT a page must stay one. This mutant
		/// makes the helper answer the root key for anything behind the tab, so the keys the page
		/// refuses (404) and every other detail shape of the encyclopedia tab are announced as the
		/// root page. The 6 bare views (the root key matches, so it is not answered by the mutant's
		/// half) and the 10 pages still pass, and so do the 5 addresses asked on another tab (3 of
		/// them: the gate is closed there, so the helper is not even asked), on a foreign path behind
		/// the tab or without an alias row (2: the helper's own prefix check answers null): the bench
		/// sees exactly the half that broke.
		/// </summary>
		[Fact]
		public void WithTheGateOpenedBehindTheTabTheBehaviouralBenchSeesIt()
		{
			var (exit, output, _) = BenchOfMutant(FichePartReturn, FichePartReturn.Replace(": null;", ": \"/pk/0\";", StringComparison.Ordinal));
			Assert.NotEqual(0, exit);
			Assert.Contains("COMPILED|OK", output, StringComparison.Ordinal);
			Assert.Contains("RESULT|FAIL|fiche|cases=26|failures=5|served_urls=true|first=refused_leading_zero ", output, StringComparison.Ordinal);
		}

		/// <summary>
		/// The reported defect itself, re-created: the helper and its regex are intact, only the
		/// call no longer uses it -- the shape a revert of the wiring would have. The 15 addresses
		/// that then behave alike (the 4 bare views, the 10 that are not a page, and the one page
		/// asked in the composed spelling with a single culture emitted) still pass; the 9 pages
		/// that emit alternates lose them with their composed canonical, and the 2 root-key
		/// addresses lose the bare view's canonical and alternates.
		/// </summary>
		[Fact]
		public void WithTheRecognitionDisconnectedTheBehaviouralBenchSeesIt()
		{
			var (exit, output, _) = BenchOfMutant(
				FichePartCall, "var fichePart = (string)null;");
			Assert.NotEqual(0, exit);
			Assert.Contains("COMPILED|OK", output, StringComparison.Ordinal);
			Assert.Contains("RESULT|FAIL|fiche|cases=26|failures=11|served_urls=true|first=fiche_en ", output, StringComparison.Ordinal);
		}

		/// <summary>
		/// The third half of the contract, found before the first pose: the same segment on another
		/// tab is NOT a page. This mutant removes the gate (the helper is asked on every tab): the
		/// fiche check sees it (asserted -- its call is one of its operands), and the bench names the
		/// two addresses that would change on the served site -- /en/Actus/pk/1045, which would get
		/// a composed canonical and nine alternates, and /en/Actus/pk/0, which the helper answers as
		/// the root (its part is empty), i.e. as the bare news tab. The 24 others do not move.
		/// </summary>
		[Fact]
		public void WithTheGateTakenOffTheTabsTheBehaviouralBenchSeesIt()
		{
			var (exit, output, mutant) = BenchOfMutant(
				FichePartCall, "var fichePart = FichePart(normalizedRequestPath, normalizedCurrentUrl);");
			var block = mutant.Substring(mutant.IndexOf(EmitterStart, StringComparison.Ordinal));
			Assert.False(TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly(block), "control is broken: the gate check does not see the gate removed");
			Assert.False(ADetailPageWithATranslatedAddressGetsItsAlternates(block), "control is broken: the fiche check does not see the gate removed");
			Assert.NotEqual(0, exit);
			Assert.Contains("COMPILED|OK", output, StringComparison.Ordinal);
			Assert.Contains("RESULT|FAIL|fiche|cases=26|failures=2|served_urls=true|first=other_tab_with_a_key ", output, StringComparison.Ordinal);
		}

		/// <summary>
		/// Invisible to the fiche check (asserted): the gate narrowed to the fallacies tab. The
		/// call, the helper and every literal the fiche check pins are intact; what breaks is the
		/// virtues tab, where a page (/Vertus/pk/1) and the root key (/Vertus/pk/0) are no longer
		/// read. The gate check sees it; so does the bench, on exactly those two addresses.
		/// </summary>
		[Fact]
		public void WithTheVirtuesTabOutOfTheGateTheBehaviouralBenchSeesIt()
		{
			var (exit, output, mutant) = BenchOfMutant(GateReturn, "return tab != null && tab.TabID == FallaciesTabId;");
			var block = mutant.Substring(mutant.IndexOf(EmitterStart, StringComparison.Ordinal));
			Assert.True(ADetailPageWithATranslatedAddressGetsItsAlternates(block), "control is broken: the fiche check sees this mutant");
			Assert.False(TheFicheViewIsReadOnTheTwoEncyclopediaTabsOnly(block), "control is broken: the gate check does not see the gate narrowed");
			Assert.NotEqual(0, exit);
			Assert.Contains("COMPILED|OK", output, StringComparison.Ordinal);
			Assert.Contains("RESULT|FAIL|fiche|cases=26|failures=2|served_urls=true|first=fiche_virtue ", output, StringComparison.Ordinal);
		}

		[Fact]
		public void WithTheRootKeyTakenForAnEntryTheRootKeyCheckFails()
		{
			// the key is still appended for every key, the root one included: one content would get
			// a second canonical address and a second set of alternates under /pk/0
			var takenForAnEntry = Mutate(EmitterBlock(),
				"(match.Groups[1].Value == \"0\" ? \"\" : \"/pk/\" + match.Groups[1].Value)",
				"\"/pk/\" + match.Groups[1].Value");
			Assert.False(TheRootKeyTakesTheBareViewsUrls(takenForAnEntry),
				"the root-key check passed on an emitter that appends the root key -- it is vacuous");
			Assert.False(ADetailPageWithATranslatedAddressGetsItsAlternates(takenForAnEntry),
				"the fiche check passed on an emitter that appends the root key -- it is vacuous");
			Assert.True(TheRootKeyTakesTheBareViewsUrls(EmitterBlock()), "control is broken: the check is red on the skin itself");
		}

		/// <summary>
		/// Runs the behavioural bench on a mutated copy of the WHOLE skin, written in the runner's
		/// temp folder and deleted afterwards. Returns the verdict and the mutant's text, so that a
		/// fact can also say what the source predicates see -- or do not see -- on it.
		/// </summary>
		private static (int exit, string output, string mutant) BenchOfMutant(string from, string to)
		{
			var mutant = Mutate(File.ReadAllText(SkinFile), from, to);
			var path = Path.Combine(Path.GetTempPath(),
				"p2812-mutant-" + Guid.NewGuid().ToString("N") + ".ascx");
			File.WriteAllText(path, mutant);
			try
			{
				var (exit, output) = RunAliasChoiceBench(path);
				return (exit, output, mutant);
			}
			finally
			{
				File.Delete(path);
			}
		}

		/// <summary>
		/// Runs the behavioural bench on a skin file. Windows PowerShell 5.1 is named EXPLICITLY:
		/// PowerShell 7 compiles with Roslyn, which accepts C# 6 and would silently void the C# 5
		/// oracle the bench asserts (#2398) -- the bench would then prove nothing about the level.
		/// </summary>
		private static (int exit, string output) RunAliasChoiceBench(string ascxPath)
		{
			var psi = new ProcessStartInfo
			{
				FileName = "powershell.exe",
				RedirectStandardOutput = true,
				RedirectStandardError = true,
				UseShellExecute = false,
				CreateNoWindow = true,
				WorkingDirectory = TestRepoRoot.Find(),
			};
			// The bench prints ASCII only. Decoded as ASCII, a stray non-ASCII byte becomes '?'
			// instead of shifting the rest of the line.
			psi.StandardOutputEncoding = Encoding.ASCII;
			psi.StandardErrorEncoding = Encoding.ASCII;
			psi.ArgumentList.Add("-NoProfile");
			psi.ArgumentList.Add("-ExecutionPolicy");
			psi.ArgumentList.Add("Bypass");
			psi.ArgumentList.Add("-File");
			psi.ArgumentList.Add(AliasChoiceBenchFile);
			psi.ArgumentList.Add("-Ascx");
			psi.ArgumentList.Add(ascxPath);

			using var process = Process.Start(psi);
			if (process is null)
			{
				throw new InvalidOperationException(
					"could not start powershell.exe for the #2435 alias-choice bench");
			}
			var stdout = process.StandardOutput.ReadToEnd();
			var stderr = process.StandardError.ReadToEnd();
			if (!process.WaitForExit(TimeSpan.FromSeconds(180)))
			{
				process.Kill();
				throw new TimeoutException(
					"the #2435 alias-choice bench timed out (180s) -- stdout='" + stdout + "' stderr='" + stderr + "'");
			}
			return (process.ExitCode, stdout + stderr);
		}
	}
}
