using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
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
