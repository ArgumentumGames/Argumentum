<#
.SYNOPSIS
  #2435 - behavioural bench of the skin's culture -> alias choice (P23-53).

.DESCRIPTION
  Cuts the selection loop and its two helpers OUT OF theme-body.ascx, VERBATIM, compiles them with
  the .NET Framework compiler (csc.exe of %WINDIR%\Microsoft.NET\Framework64\v4.0.30319 -- the C# 5
  compiler a skin falls back to when the served web.config carries no <system.codedom> node, #2398)
  and replays:

    W2-26      the production alias table of portal 1 (13 rows, TWO of them fr-FR), in the reported
               enumeration order AND in the reversed one, for a request on www.argumentum.games and
               for a request on the dev host argumentum2.dnndev.me;
    EXHAUSTIVE an exhaustive comparison of the shipped rule against the 3-step rule of the
               coordination decision (#2435), over every table of 1..3 rows drawn from 8 row kinds
               and both request hosts;
    RESIDUAL   the one tie no rule can break: two rows of one culture, same host, same primary
               flag -- the first encountered wins, in the shipped rule and in the decision alike.

  The bench also PROVES which compiler ran, with an inverse control: the very same source plus ONE
  C# 6 construct (the null-conditional operator) must be REFUSED, with a CS error code that is not
  a duplicate-definition code. Without that control, "it compiled" says nothing about the language
  level -- and the level is the point: the skin must compile where the served web.config has no
  <system.codedom> node (#2398).

  Reads only the .ascx given by -Ascx. Writes only under a fresh temporary directory it creates
  itself and removes at the end. No webroot, no database, no network.

  OUTPUT: ASCII only, one KEY|VALUE line per check; the last line is "RESULT|OK" or
  "RESULT|FAIL|<why>". Exit code 0 means every check holds.

  The caller is the xunit contract test
  Generation/Converters/Argumentum.AssetConverter.Tests/SkinHreflangContractTests.cs, which also
  replays this bench against a MUTANT of the skin: a bench that cannot see a broken skin is worse
  than no bench.

.PARAMETER Ascx
  The skin to bench: the path of theme-body.ascx (the served copy or a copy of it).

.PARAMETER Fx
  The 64-bit framework directory holding csc.exe. Default: %WINDIR%\Microsoft.NET\Framework64\v4.0.30319.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2435-alias-choice-harness.ps1 -Ascx D:\Dev\Argumentum\DNNPlatform\Portals\_default\Skins\2shineBS5\controls\theme-body.ascx
#>
param(
    [Parameter(Mandatory = $true)][string]$Ascx,
    [string]$Fx = ''
)

$ErrorActionPreference = 'Stop'

# The output is read by a test on any code page: ASCII only, one KEY|VALUE line per check.
function Write-Key([string]$key, [string]$value) {
    $line = $key + '|' + $value
    $safe = ''
    foreach ($ch in $line.ToCharArray()) {
        $code = [int]$ch
        if ($code -lt 32 -or $code -gt 126) { $safe += '?' } else { $safe += $ch }
    }
    Write-Output $safe
}

function Fail([string]$why) {
    Write-Key 'RESULT' ('FAIL|' + $why)
    exit 1
}

function OneLine([string]$text) {
    return ($text -replace '[\r\n]+', ' ')
}

if (-not (Test-Path -LiteralPath $Ascx)) { Fail ('ascx-absent|' + $Ascx) }
if ([string]::IsNullOrEmpty($Fx)) { $Fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319' }
$csc = Join-Path $Fx 'csc.exe'
if (-not (Test-Path -LiteralPath $csc)) { Fail ('csc-absent|' + $csc) }

$text = [System.IO.File]::ReadAllText($Ascx)

# --- cut the emitter's loop and its helpers, VERBATIM ------------------------------
function Cut([string]$t, [string]$from, [string]$to) {
    $i = $t.IndexOf($from, [StringComparison]::Ordinal)
    if ($i -lt 0) { Fail ('start-marker-absent|' + $from) }
    $j = $t.IndexOf($to, $i, [StringComparison]::Ordinal)
    if ($j -le $i) { Fail ('end-marker-absent|' + $to) }
    return $t.Substring($i, $j - $i)
}

$helpers = Cut $text '  // #2435: rank of an alias row' '  // #458: the breadcrumb''s node label'
$loop = Cut $text '      var requestAuthority = Request.Url.Authority;' '      // the neutral tab path, anchored on the default culture''s URL'
# #131 (P23-56): the tab-path composition, the bare-view comparison and its decoding helper.
$tabpath = Cut $text '      var tabPath = neutralUrl.StartsWith' '      var scheme = Request.Url.Scheme;'
$bare = Cut $text '      var normalizedRequestPath = DecodedForComparison' '      var canonicalUrl = bareView'
# DecodedForComparison needs no cut of its own: it sits inside the helpers block above.
$decoded = ''

# --- the C# harness: the emitter's own text, plus the models it is compared to --------
$template = @'
using System;
using System.Collections.Generic;
using System.Linq;

namespace DotNetNuke.Entities.Portals
{
    // The four members the skin reads -- nothing else.
    public class PortalAliasInfo
    {
        public int PortalAliasID;
        public string HTTPAlias;
        public string CultureCode;
        public bool IsPrimary;
    }
}

public class FakeUrl { public string Authority; }
public class FakeRequest { public FakeUrl Url = new FakeUrl(); }

public static class Program
{
    public static FakeRequest Request = new FakeRequest();

    // THE EMITTER LOOP -- VERBATIM FROM THE .ascx
    public static Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo> ChooseNew(
        DotNetNuke.Entities.Portals.PortalAliasInfo[] aliases, string authority)
    {
        Request.Url.Authority = authority;
<<LOOP>>
        return aliasByCulture;
    }

<<HELPERS>>

    // THE RULE BEFORE THE FIX (master), modelled statement for statement: every cultural row
    // overwrites the previous one.
    public static Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo> ChooseOld(
        DotNetNuke.Entities.Portals.PortalAliasInfo[] aliases)
    {
        var aliasByCulture = new System.Collections.Generic.Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo>(
            StringComparer.OrdinalIgnoreCase);
        foreach (var alias in aliases)
        {
            if (string.IsNullOrWhiteSpace(alias.CultureCode)) { continue; }
            aliasByCulture[alias.CultureCode] = alias;
        }
        return aliasByCulture;
    }

    // THE 3-STEP RULE OF THE COORDINATION DECISION (#2435): 1. the row whose host is the request's
    // host; 2. otherwise the primary alias; 3. otherwise the first encountered.
    // preferPrimaryWithinHost resolves the only case that text leaves open (two rows of one
    // culture on the request's host): false = first encountered (the literal reading),
    // true = the primary one (the reading the shipped rule implements).
    public static Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo> ChooseDecision(
        DotNetNuke.Entities.Portals.PortalAliasInfo[] aliases, string authority, bool preferPrimaryWithinHost)
    {
        var first = new Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo>(StringComparer.OrdinalIgnoreCase);
        var onHost = new Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo>(StringComparer.OrdinalIgnoreCase);
        var primary = new Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo>(StringComparer.OrdinalIgnoreCase);
        foreach (var alias in aliases)
        {
            if (string.IsNullOrWhiteSpace(alias.CultureCode)) { continue; }
            var culture = alias.CultureCode;
            if (!first.ContainsKey(culture)) { first[culture] = alias; }
            if (string.Equals(AliasAuthority(alias.HTTPAlias), authority, StringComparison.OrdinalIgnoreCase))
            {
                if (!onHost.ContainsKey(culture)) { onHost[culture] = alias; }
                else if (preferPrimaryWithinHost && alias.IsPrimary && !onHost[culture].IsPrimary) { onHost[culture] = alias; }
            }
            if (alias.IsPrimary && !primary.ContainsKey(culture)) { primary[culture] = alias; }
        }
        var result = new Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo>(StringComparer.OrdinalIgnoreCase);
        foreach (var culture in first.Keys)
        {
            if (onHost.ContainsKey(culture)) { result[culture] = onHost[culture]; }
            else if (primary.ContainsKey(culture)) { result[culture] = primary[culture]; }
            else { result[culture] = first[culture]; }
        }
        return result;
    }

    // #131 (P23-56): THE TAB PATH, THE BARE-VIEW COMPARISON AND ITS HELPER -- VERBATIM FROM
    // THE .ascx. Parameter names are the emitter's own so the cut text needs no rewrite.
    public static string TabPath(string neutralUrl)
    {
<<TABPATH>>
        return tabPath;
    }

    public static bool Bare(string requestPath, string currentUrl)
    {
<<BARE>>
        return bareView;
    }

<<DECODED>>

    // The rule BEFORE the fix (master, before #131 P23-56): TrimEnd, then the plain comparison.
    public static bool BareOld(string requestPath, string currentUrl)
    {
        var normalizedRequestPath = requestPath.TrimEnd('/');
        var normalizedCurrentUrl = currentUrl == null ? null : currentUrl.TrimEnd('/');
        return normalizedCurrentUrl != null
            && string.Equals(normalizedRequestPath, normalizedCurrentUrl, StringComparison.OrdinalIgnoreCase);
    }

    // #131 (P23-56): the accented tabs of the site, as each side hands its path. The request
    // path comes DECODED from IIS, the tab URL percent-ENCODED from Uri.AbsolutePath.
    // The accented characters are written as C# escapes: this file carries no BOM, and Windows PowerShell
    // 5.1 reads a BOM-less file with the ANSI code page of the machine (65001 on the dev box, 1252 on the
    // CI runner) -- a literal accent is mangled there and the bench fails for the wrong reason (#2445).
    public static string Accent()
    {
        var host = "https://www.argumentum.games";
        // One anonymous type for the whole array (C# 5 has no common type for differing shapes).
        var decoded = false;
        var cases = new[]
        {
            new { Name = "regles_decoded", Raw = "/R\u00e8gles", Tab = "/R\u00e8gles", Bare = true, Relative = decoded },
            new { Name = "regles_encoded", Raw = "/R%C3%A8gles", Tab = "/R\u00e8gles", Bare = true, Relative = decoded },
            new { Name = "regles_trailing", Raw = "/R\u00e8gles/", Tab = "/R\u00e8gles", Bare = true, Relative = decoded },
            new { Name = "regles_relative", Raw = "/R\u00e8gles", Tab = "/R\u00e8gles", Bare = true, Relative = true },
            new { Name = "regles_decomposed", Raw = "/Re\u0300gles", Tab = "/R\u00e8gles", Bare = true, Relative = decoded },
            new { Name = "telechargements", Raw = "/T\u00e9l\u00e9chargements", Tab = "/T\u00e9l\u00e9chargements", Bare = true, Relative = decoded },
            new { Name = "argumentation_control", Raw = "/Argumentation", Tab = "/Argumentation", Bare = true, Relative = decoded },
            new { Name = "regles_detail", Raw = "/R\u00e8gles/details/une-regle/mid/602", Tab = "/R\u00e8gles", Bare = false, Relative = decoded },
            new { Name = "regles_other_tab", Raw = "/T\u00e9l\u00e9chargements", Tab = "/R\u00e8gles", Bare = false, Relative = decoded },
        };
        var failures = 0;
        foreach (var c in cases)
        {
            var neutral = c.Relative ? c.Tab : host + c.Tab;
            var bare = Bare(host + c.Raw, host + TabPath(neutral));
            if (bare != c.Bare) { failures++; }
        }
        return "cases=" + cases.Length + "|failures=" + failures;
    }

    public static string AccentOld()
    {
        var host = "https://www.argumentum.games";
        var old = BareOld(host + "/R\u00e8gles", host + TabPath(host + "/R\u00e8gles"));
        var current = Bare(host + "/R\u00e8gles", host + TabPath(host + "/R\u00e8gles"));
        return "old_bare=" + old.ToString().ToLowerInvariant() + "|new_bare=" + current.ToString().ToLowerInvariant();
    }

    // The anchor of the compiler oracle: a line the EMITTER DOES NOT OWN. The probe replaces it
    // with ONE C# 6 construct; the compiler that compiled the emitter must then refuse the file.
    // Anchoring it here (not in the emitter) keeps the oracle independent of any mutation of the
    // skin: a mutant must fail on its BEHAVIOUR, never on a missing probe needle.
    public static string ProbeAnchor(string value)
    {
        return value.Trim();
    }

    public static string Compact(Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo> chosen)
    {
        return string.Join(",", chosen.OrderBy(k => k.Key, StringComparer.OrdinalIgnoreCase)
            .Select(k => k.Key + "=" + k.Value.PortalAliasID));
    }

    public static bool SameRow(DotNetNuke.Entities.Portals.PortalAliasInfo x, DotNetNuke.Entities.Portals.PortalAliasInfo y)
    {
        return x.PortalAliasID == y.PortalAliasID
            && string.Equals(x.HTTPAlias, y.HTTPAlias, StringComparison.Ordinal)
            && string.Equals(x.CultureCode, y.CultureCode, StringComparison.OrdinalIgnoreCase)
            && x.IsPrimary == y.IsPrimary;
    }

    public static bool Same(Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo> a,
        Dictionary<string, DotNetNuke.Entities.Portals.PortalAliasInfo> b)
    {
        if (a.Count != b.Count) { return false; }
        foreach (var k in a.Keys)
        {
            if (!b.ContainsKey(k)) { return false; }
            if (!SameRow(a[k], b[k])) { return false; }
        }
        return true;
    }

    // W2-26: the production alias table of portal 1, read on 2026-11-29 (web2, read only), in the
    // order the query returned it. Thirteen rows; TWO carry fr-FR.
    public static DotNetNuke.Entities.Portals.PortalAliasInfo[] W226Table()
    {
        var rows = new List<DotNetNuke.Entities.Portals.PortalAliasInfo>();
        Action<int, string, string, bool> add = (rid, alias, culture, primary) =>
            rows.Add(new DotNetNuke.Entities.Portals.PortalAliasInfo
            {
                PortalAliasID = rid, HTTPAlias = alias, CultureCode = culture, IsPrimary = primary
            });
        add(7, "argumentum2.dnndev.me", "", false);
        add(8, "www.argumentum.games", "fr-FR", true);
        add(9, "argumentum.myia.org", "", false);
        add(10, "localhost:8123", "", false);
        add(11, "myia-web2:8123", "", false);
        add(12, "argumentum2.dnndev.me/fr-fr", "fr-FR", false);
        add(13, "www.argumentum.games/en", "en-US", false);
        add(14, "www.argumentum.games/ar", "ar-SA", false);
        add(15, "www.argumentum.games/es", "es-ES", false);
        add(16, "www.argumentum.games/fa", "fa-IR", false);
        add(17, "www.argumentum.games/pt", "pt-BR", false);
        add(18, "www.argumentum.games/ru", "ru-RU", false);
        add(19, "www.argumentum.games/zh", "zh-CN", false);
        return rows.ToArray();
    }

    // The shipped rule on that table: both enumeration orders x both request hosts, the WHOLE
    // choice compared (8 cultures), not only fr-FR.
    public static string W226()
    {
        var table = W226Table();
        var reversed = table.Reverse().ToArray();
        var expectedWww = "ar-SA=14,en-US=13,es-ES=15,fa-IR=16,fr-FR=8,pt-BR=17,ru-RU=18,zh-CN=19";
        var expectedDev = "ar-SA=14,en-US=13,es-ES=15,fa-IR=16,fr-FR=12,pt-BR=17,ru-RU=18,zh-CN=19";

        var lines = new List<string>();
        var failures = 0;
        var orders = new List<KeyValuePair<string, DotNetNuke.Entities.Portals.PortalAliasInfo[]>>();
        orders.Add(new KeyValuePair<string, DotNetNuke.Entities.Portals.PortalAliasInfo[]>("reported", table));
        orders.Add(new KeyValuePair<string, DotNetNuke.Entities.Portals.PortalAliasInfo[]>("reversed", reversed));
        foreach (var order in orders)
        {
            foreach (var authority in new[] { "www.argumentum.games", "argumentum2.dnndev.me" })
            {
                var compact = Compact(ChooseNew(order.Value, authority));
                var expected = authority == "www.argumentum.games" ? expectedWww : expectedDev;
                var ok = compact == expected;
                if (!ok) { failures++; }
                lines.Add(order.Key + "|" + authority + "|" + compact + "|"
                    + (ok ? "OK" : "UNEXPECTED expected=" + expected));
            }
        }
        return string.Join(";", lines.ToArray()) + ";failures=" + failures;
    }

    // The rule before the fix (master), on the same table: it reproduces the reported defect in
    // the reported order and the opposite answer in the reversed order. That IS the defect -- the
    // choice depended on an enumeration order that is not established.
    public static string MasterModel()
    {
        var table = W226Table();
        var reversed = table.Reverse().ToArray();
        return "reported|" + Compact(ChooseOld(table)) + "|reversed|" + Compact(ChooseOld(reversed));
    }

    // Exhaustive: every table of 1..3 rows over 8 kinds (2 cultures x 2 authorities x 2 primary
    // flags) x 2 request hosts, compared with the 3-step rule of the decision.
    public static string Exhaustive()
    {
        var kinds = new List<DotNetNuke.Entities.Portals.PortalAliasInfo>();
        int nextId = 1;
        foreach (var culture in new[] { "fr-FR", "en-US" })
            foreach (var alias in new[] { "h1", "h2/fr-fr" })
                foreach (var primary in new[] { false, true })
                    kinds.Add(new DotNetNuke.Entities.Portals.PortalAliasInfo
                    {
                        PortalAliasID = nextId++, CultureCode = culture, HTTPAlias = alias, IsPrimary = primary
                    });

        int tables = 0, comparisons = 0, mismatchReading = 0, mismatchLiteral = 0, literalExpected = 0, orderDependent = 0;
        string firstLiteral = "";
        // The SET of pairs (table, host) where the two readings diverge, and the SET where the
        // on-host-tie form predicts a divergence. Comparing the COUNTS would be satisfied by two
        // different sets of the same size; only the sets say that every divergence has that form.
        var literalSet = new List<string>();
        var expectedSet = new List<string>();
        for (int n = 1; n <= 3; n++)
        {
            int count = (int)Math.Pow(kinds.Count, n);
            for (int code = 0; code < count; code++)
            {
                var table = new DotNetNuke.Entities.Portals.PortalAliasInfo[n];
                int rest = code;
                for (int k = 0; k < n; k++) { table[k] = kinds[rest % kinds.Count]; rest /= kinds.Count; }
                var reversed = table.Reverse().ToArray();
                tables++;
                foreach (var authority in new[] { "h1", "h2" })
                {
                    var mine = ChooseNew(table, authority);
                    var mineReversed = ChooseNew(reversed, authority);
                    var decisionReading = ChooseDecision(table, authority, true);
                    var decisionLiteral = ChooseDecision(table, authority, false);
                    comparisons++;
                    if (!Same(mine, decisionReading)) { mismatchReading++; }
                    if (!Same(mine, decisionLiteral))
                    {
                        mismatchLiteral++;
                        literalSet.Add(Signature(table, authority));
                        if (firstLiteral == "")
                        {
                            firstLiteral = Compact(mine) + " vs " + Compact(decisionLiteral) + " @" + authority;
                        }
                    }
                    if (!Same(mine, mineReversed)) { orderDependent++; }
                    if (ExpectsLiteralDivergence(table, authority))
                    {
                        literalExpected++;
                        expectedSet.Add(Signature(table, authority));
                    }
                }
            }
        }
        var onlyFound = literalSet.Where(s => !expectedSet.Contains(s)).ToList();
        var onlyExpected = expectedSet.Where(s => !literalSet.Contains(s)).ToList();
        return "tables=" + tables + ";comparisons=" + comparisons
            + ";mismatch_reading=" + mismatchReading
            + ";mismatch_literal=" + mismatchLiteral
            + ";literal_expected=" + literalExpected
            + ";order_dependent=" + orderDependent
            + ";literal_set_equal=" + ((onlyFound.Count == 0 && onlyExpected.Count == 0) ? "true" : "false")
            + ";literal_only_found=" + onlyFound.Count
            + ";literal_only_expected=" + onlyExpected.Count
            + ";first_literal=" + firstLiteral
            + ";first_only_found=" + (onlyFound.Count > 0 ? onlyFound[0] : "")
            + ";first_only_expected=" + (onlyExpected.Count > 0 ? onlyExpected[0] : "");
    }

    // The identity of a (table, host) pair, used to compare the two sets above.
    public static string Signature(DotNetNuke.Entities.Portals.PortalAliasInfo[] table, string authority)
    {
        return string.Join(",", table.Select(r => r.PortalAliasID + ":" + r.HTTPAlias + ":"
            + r.CultureCode + ":" + (r.IsPrimary ? "1" : "0")).ToArray()) + "@" + authority;
    }

    // The only case the shipped rule and the literal reading of the decision can differ on: two
    // rows of one culture, both on the request's host, one of them primary.
    public static bool ExpectsLiteralDivergence(DotNetNuke.Entities.Portals.PortalAliasInfo[] table, string authority)
    {
        foreach (var culture in table.Select(r => r.CultureCode).Distinct(StringComparer.OrdinalIgnoreCase))
        {
            var onHost = table.Where(r => string.Equals(r.CultureCode, culture, StringComparison.OrdinalIgnoreCase)
                && string.Equals(AliasAuthority(r.HTTPAlias), authority, StringComparison.OrdinalIgnoreCase)).ToList();
            if (onHost.Count < 2) { continue; }
            bool anyPrimary = false, anyNonPrimary = false;
            foreach (var r in onHost) { if (r.IsPrimary) { anyPrimary = true; } else { anyNonPrimary = true; } }
            if (!anyPrimary || !anyNonPrimary) { continue; }
            if (!onHost[0].IsPrimary) { return true; }
        }
        return false;
    }

    // The tie NO rule can break: two rows of one culture, same host, same primary flag.
    public static string ResidualTie()
    {
        var a = new DotNetNuke.Entities.Portals.PortalAliasInfo { PortalAliasID = 1, HTTPAlias = "h1/fr", CultureCode = "fr-FR", IsPrimary = false };
        var b = new DotNetNuke.Entities.Portals.PortalAliasInfo { PortalAliasID = 2, HTTPAlias = "h1/fr-fr", CultureCode = "fr-FR", IsPrimary = false };
        return "order=a,b->" + ChooseNew(new[] { a, b }, "h1")["fr-FR"].HTTPAlias
            + ";order=b,a->" + ChooseNew(new[] { b, a }, "h1")["fr-FR"].HTTPAlias;
    }

    // The single divergence from the literal reading of the decision, shown with its numbers.
    public static string OnHostTieReading()
    {
        var nonPrimary = new DotNetNuke.Entities.Portals.PortalAliasInfo { PortalAliasID = 1, HTTPAlias = "h1/fr", CultureCode = "fr-FR", IsPrimary = false };
        var primary = new DotNetNuke.Entities.Portals.PortalAliasInfo { PortalAliasID = 2, HTTPAlias = "h1/fr-fr", CultureCode = "fr-FR", IsPrimary = true };
        var table = new[] { nonPrimary, primary };
        return "shipped=" + Compact(ChooseNew(table, "h1"))
            + ";decision_literal=" + Compact(ChooseDecision(table, "h1", false))
            + ";decision_reading=" + Compact(ChooseDecision(table, "h1", true));
    }
}
'@

$source = $template.Replace('<<LOOP>>', $loop).Replace('<<HELPERS>>', $helpers).Replace('<<TABPATH>>', $tabpath).Replace('<<BARE>>', $bare).Replace('<<DECODED>>', $decoded)

# --- compile and replay -------------------------------------------------------------
$tmp = Join-Path ([System.IO.Path]::GetTempPath()) ('p2353-' + [Guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $tmp | Out-Null
try {
    $srcFile = Join-Path $tmp 'source.cs'
    # UTF-8 WITH BOM: the cut blocks carry the skin's own non-ASCII characters (em dashes), and
    # csc.exe reads a BOM-less file with the ANSI code page of the machine.
    [System.IO.File]::WriteAllText($srcFile, $source, (New-Object System.Text.UTF8Encoding($true)))

    $dll = Join-Path $tmp 'source.dll'
    $compileOut = & $csc /target:library "/out:$dll" $srcFile 2>&1 | Out-String
    $compileCode = $LASTEXITCODE
    if ($compileCode -ne 0) { Fail ('compile-failed|' + (OneLine $compileOut)) }
    Write-Key 'COMPILED' 'OK'
    $banner = ''
    foreach ($line in ($compileOut -split "`r?`n")) {
        if ($line.Trim().Length -gt 0) { $banner = $line.Trim(); break }
    }
    Write-Key 'CSC' $banner

    # Inverse control of the compiler oracle: the SAME source plus ONE C# 6 construct must be
    # refused, with a CS error code that is not a duplicate-definition code. Without it, "compiled"
    # would say nothing about the language level.
    $needle = 'return value.Trim();'
    $hits = ([regex]::Matches($source, [regex]::Escape($needle))).Count
    if ($hits -ne 1) { Fail ('probe-needle-count|' + $hits) }
    $probeSource = $source.Replace($needle, 'return value?.Trim();')
    $probeFile = Join-Path $tmp 'probe.cs'
    [System.IO.File]::WriteAllText($probeFile, $probeSource, (New-Object System.Text.UTF8Encoding($true)))
    $probeOut = & $csc /nologo /target:library "/out:$(Join-Path $tmp 'probe.dll')" $probeFile 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) { Fail 'oracle-broken-cs6-accepted' }
    $codes = @()
    foreach ($m in [regex]::Matches($probeOut, 'CS(\d{4})')) {
        if ($codes -notcontains $m.Groups[1].Value) { $codes += $m.Groups[1].Value }
    }
    if ($codes.Count -eq 0) { Fail ('oracle-no-cs-code|' + (OneLine $probeOut)) }
    if (($codes -contains '0101') -or ($codes -contains '0102') -or ($codes -contains '0111')) {
        Fail ('oracle-duplicate-type|' + ($codes -join ','))
    }
    Write-Key 'CS5_ORACLE' ('OK|cs6_rejected_with_' + ($codes -join ','))

    # Load the compiled assembly from memory (no file lock) and run the checks.
    $asm = [System.Reflection.Assembly]::Load([System.IO.File]::ReadAllBytes($dll))
    $program = $asm.GetType('Program')
    $w226 = [string]$program.GetMethod('W226').Invoke($null, @())
    $exhaustive = [string]$program.GetMethod('Exhaustive').Invoke($null, @())
    $master = [string]$program.GetMethod('MasterModel').Invoke($null, @())
    $residual = [string]$program.GetMethod('ResidualTie').Invoke($null, @())
    $onHostTie = [string]$program.GetMethod('OnHostTieReading').Invoke($null, @())
    Write-Key 'W2-26' $w226
    Write-Key 'EXHAUSTIVE' $exhaustive
    Write-Key 'MASTER-MODEL' $master
    Write-Key 'RESIDUAL_TIE' $residual
    Write-Key 'ON_HOST_TIE' $onHostTie

    if ($w226 -match 'UNEXPECTED') { Fail ('w226-unexpected|' + $w226) }
    if ($w226 -notmatch 'failures=0') { Fail ('w226-failures|' + $w226) }
    # The model of the rule before the fix must reproduce the reported defect (the dev row takes
    # fr-FR in the reported order) and its opposite in the reversed order -- otherwise the story
    # this bench tells about the defect would be wrong.
    if ($master -notmatch 'reported\|[^;|]*fr-FR=12') { Fail ('master-model-reported|' + $master) }
    if ($master -notmatch 'reversed\|[^;|]*fr-FR=8,') { Fail ('master-model-reversed|' + $master) }
    if ($exhaustive -notmatch 'mismatch_reading=0') { Fail ('exhaustive-reading|' + $exhaustive) }
    if ($exhaustive -notmatch 'order_dependent=0') { Fail ('exhaustive-order|' + $exhaustive) }
    $literal = [regex]::Match($exhaustive, 'mismatch_literal=(\d+)')
    $expected = [regex]::Match($exhaustive, 'literal_expected=(\d+)')
    if (-not $literal.Success -or -not $expected.Success) { Fail ('exhaustive-literal-unread|' + $exhaustive) }
    if ($literal.Groups[1].Value -ne $expected.Groups[1].Value) {
        Fail ('exhaustive-literal|' + $exhaustive)
    }
    # Equal COUNTS would also be satisfied by two different sets of the same size: the sets must
    # be equal, so that every divergence between the two readings really has the on-host-tie form.
    if ($exhaustive -notmatch 'literal_set_equal=true') { Fail ('exhaustive-literal-set|' + $exhaustive) }
    if ($exhaustive -notmatch 'literal_only_found=0') { Fail ('exhaustive-literal-only-found|' + $exhaustive) }
    if ($exhaustive -notmatch 'literal_only_expected=0') { Fail ('exhaustive-literal-only-expected|' + $exhaustive) }

    # #131 (P23-56): the accented tabs must be read as bare views, and the comparison BEFORE the
    # fix must reproduce the reported defect (0 alternate on /Règles) -- otherwise the bench would
    # be telling a wrong story about it.
    $accent = [string]$program.GetMethod('Accent').Invoke($null, @())
    $accentOld = [string]$program.GetMethod('AccentOld').Invoke($null, @())
    Write-Key 'ACCENT' $accent
    Write-Key 'ACCENT-OLD' $accentOld
    if ($accent -notmatch 'failures=0') { Fail ('accent|' + $accent) }
    if ($accentOld -notmatch 'old_bare=false\|new_bare=true') { Fail ('accent-old-model|' + $accentOld) }

    Write-Key 'RESULT' 'OK'
    exit 0
}
finally {
    if (Test-Path -LiteralPath $tmp) {
        try { Remove-Item -LiteralPath $tmp -Recurse -Force -ErrorAction Stop } catch { }
    }
}
