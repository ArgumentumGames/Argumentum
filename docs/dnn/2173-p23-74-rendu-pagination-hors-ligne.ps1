<#
.SYNOPSIS
  #2173 P23-74 - rendu hors ligne du pager News5 (shared/_List Paging.cshtml), sous un socle simule.

.DESCRIPTION
  Le banc EXECUTE la vue au lieu de lire son texte. Il genere le C# de la vue avec le moteur Razor
  du site (bin\System.Web.Razor.dll), le compile avec le Roslyn du site (bin\roslyn), instancie la
  classe et joue ExecutePageHierarchy() pour chaque cas demande. Le HTML rendu et le statut de la
  reponse sont alors lus, et non deduits.

  CE QUI EST SIMULE (et rien d'autre) : le socle 2sxc. La vue herite de Custom.Hybrid.Razor12 ; le
  banc lui substitue un double qui ne fournit que ce que le pager lit - Data["Paging"],
  Data["Category"], AsList() et Link.To(). Le double porte le meme nom complet, pour que le C#
  genere par le moteur du site compile sans etre retouche. La classe de base WebPage, elle, est
  la vraie (bin\System.Web.WebPages.dll).

  CE QUE LE BANC NE VOIT PAS :
    - la source de donnees : PageNumber et PageCount sont DONNES a la vue (le banc ne rejoue pas
      la requete 2sxc ni l'URL ?page=N) ;
    - DNN, la peau, IIS : le statut est lu sur l'objet HttpResponse, pas sur une reponse reelle ;
    - le drapeau TrySkipIisCustomErrors : NON MESURE (voir plus bas) ;
    - les listes du site : une seule vue est jouee, celle de -View.

  VERDICTS (un par cas page demandee p / nombre de pages n) :
    liens             : les pages lieees par le pager sont exactement celles attendues - page reelle :
                        precedent si p > 1, les numeros 1..n, suivant si p < n ; au-dela de la
                        derniere : les memes liens que la derniere page (aucun lien vers une page
                        qui n existe pas) ; n <= 1 : aucun lien (pas de pager) ;
                        multi-ensemble : les liens sont tries avant d etre compares, l ordre du
                        document n est pas juge par ce verdict ;
    pages-reelles-200 : une page reelle (p <= n, ou p = 1 quand n = 0) reste 200 - le correctif ne
                        doit retirer aucune page ;
    au-dela-404       : au-dela de la derniere page, la vue declare 404 ;
    actif             : une page reelle porte la classe active sur son numero, une page au-dela
                        n'en porte aucune.

  NON MESURE - le drapeau TrySkipIisCustomErrors (mesure du 06/12/2026) : hors d'IIS, HttpResponse ne
  fait que deleguer le drapeau a la demande de travail (IL lu : HttpWorkerRequest.TrySkipIisCustomErrors,
  interne et virtuelle), et la demande standard ne le garde pas : pose a vrai, relu faux. Le banc
  affiche ce qu il relit, sans en tirer de verdict. Ce que la vue pose est epingle par le contrat
  tools/test_2173-pagination-finie.py ; ce que IIS en fait se voit a la pose.

  TEMOIN OBLIGATOIRE : la vue D'ORIGINE (avant correctif) doit etre rouge sur `liens` (page 2/2) et
  `au-dela-404` (page 3/2). Sans ce temoin rouge, un banc vert ne prouve rien : il pourrait n'avoir
  rien rendu. Le temoin et les mutants sont joues par 2173-p23-74-rendu-pagination-autotest.ps1
  (meme dossier).

  Ecrit UNIQUEMENT sous -Out, qui ne doit pas exister et doit etre hors webroot et hors cache. Le
  webroot n'est que lu (bin\System.Web.Razor.dll charge, bin\roslyn copie). Aucune vue du site
  n'est modifiee, aucun recycle. Sortie : 0 si tous les cas passent, 1 sinon (compilation, rendu,
  verdict), 2 en refus. Windows PowerShell 5.1 (le cadre .NET Framework est requis).
  Out porte aussi rendu.txt (la sortie de l harnais) et verdicts.txt (un cas par ligne :
  p n statut OK, ou p n statut ECHEC suivi des verdicts).

.PARAMETER Root
  Le webroot du site (le dossier qui porte bin\). Lecture seule.

.PARAMETER View
  La vue .cshtml a executer : n'importe quelle copie, dans un depot ou dans un dossier de travail.

.PARAMETER Out
  Dossier de travail du banc. Cree par le script ; il ne doit pas exister.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2173-p23-74-rendu-pagination-hors-ligne.ps1 -Root D:\site\DNNPlatform -View "D:\site\DNNPlatform\Portals\1\2sxc\News5\shared\_List Paging.cshtml" -Out D:\scratch\pager
#>
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [Parameter(Mandatory = $true)][string]$View,
    [Parameter(Mandatory = $true)][string]$Out
)

$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop') { 'REFUSE (2) : edition Desktop (Windows PowerShell 5.1) requise - le banc charge le cadre .NET Framework'; exit 2 }
$Root = (Resolve-Path -LiteralPath $Root).ProviderPath.TrimEnd('\')
$View = (Resolve-Path -LiteralPath $View).ProviderPath
$Fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$Out = [System.IO.Path]::GetFullPath($Out).TrimEnd('\')

if (Test-Path -LiteralPath $Out) { 'REFUSE (2) : le dossier de sortie existe deja (aucun nettoyage automatique) : ' + $Out; exit 2 }
if ($Out -match '[^A-Za-z0-9_.:\\ -]') { 'REFUSE (2) : -Out porte un caractere non ASCII'; exit 2 }
foreach ($forbidden in @($Root, $Fx)) {
    if ($Out -ieq $forbidden -or $Out.StartsWith($forbidden + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
        'REFUSE (2) : -Out est dans un dossier qui ne doit pas recevoir d ecriture : ' + $forbidden
        exit 2
    }
}
if ([System.IO.Path]::GetExtension($View) -ne '.cshtml') { 'REFUSE (2) : -View doit etre un fichier .cshtml : ' + $View; exit 2 }
$razorDll = Join-Path $Root 'bin\System.Web.Razor.dll'
$roslynSrc = Join-Path $Root 'bin\roslyn\csc.exe'
if (-not (Test-Path -LiteralPath $razorDll -PathType Leaf)) { 'REFUSE (2) : moteur Razor absent du webroot : ' + $razorDll; exit 2 }
if (-not (Test-Path -LiteralPath $roslynSrc -PathType Leaf)) { 'REFUSE (2) : compilateur Roslyn absent du webroot : ' + $roslynSrc; exit 2 }

'horloge ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion
'webroot (lecture seule) : ' + $Root
'vue : ' + $View + ' | sha256-16 ' + (Get-FileHash -LiteralPath $View -Algorithm SHA256).Hash.ToLowerInvariant().Substring(0, 16)
'Razor : ' + $razorDll + ' | fichier ' + (Get-Item -LiteralPath $razorDll).VersionInfo.FileVersion
'Roslyn : fichier ' + (Get-Item -LiteralPath $roslynSrc).VersionInfo.FileVersion

New-Item -ItemType Directory -Path "$Out\src", "$Out\out", "$Out\roslyn" | Out-Null
Copy-Item -Path (Join-Path $Root 'bin\roslyn\*') -Destination "$Out\roslyn" -Recurse

# ---------------------------------------------------------------- le C# genere par le moteur Razor du site
Add-Type -Path $razorDll
$lang = [System.Web.Razor.RazorCodeLanguage]::GetLanguageByExtension('cshtml')
$rhost = New-Object System.Web.Razor.RazorEngineHost $lang
$rhost.DefaultNamespace = 'ASP'
# les importations que l hote du site ajoute a chaque vue, reduites aux assemblies que le banc charge
# (une importation dont l assembly est absente est une erreur de compilation, pas une ligne morte)
foreach ($u in 'System', 'System.Collections.Generic', 'System.IO', 'System.Linq', 'System.Web', 'System.Web.WebPages') { [void]$rhost.NamespaceImports.Add($u) }
$engine = New-Object System.Web.Razor.RazorTemplateEngine $rhost
$reader = New-Object System.IO.StreamReader($View, [System.Text.Encoding]::UTF8)
$results = $engine.GenerateCode($reader, 'BenchView', 'ASP', (Split-Path $View -Leaf))
$reader.Close()
$parserErrors = @($results.ParserErrors)
$prov = New-Object Microsoft.CSharp.CSharpCodeProvider
$sb = New-Object System.Text.StringBuilder
$w = New-Object System.IO.StringWriter $sb
$prov.GenerateCodeFromCompileUnit($results.GeneratedCode, $w, (New-Object System.CodeDom.Compiler.CodeGeneratorOptions))
$w.Close()
$generated = "$Out\src\view.generated.cs"
[System.IO.File]::WriteAllText($generated, $sb.ToString(), (New-Object System.Text.UTF8Encoding($false)))
'vue generee : ' + $sb.Length + ' car., erreurs de parse Razor : ' + $parserErrors.Count
if ($parserErrors.Count) { $parserErrors | Select-Object -First 8 | ForEach-Object { '      ' + $_.ToString() }; exit 1 }

# ---------------------------------------------------------------- le double du socle et l harnais
$benchSource = @'
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using System.Web;
using System.Web.Hosting;
using System.Web.WebPages;

// la vue porte `@using ToSic.Razor.Blade;` : l espace de noms doit exister, le pager n en lit aucun type
namespace ToSic.Razor.Blade { internal static class BenchNamespaceMarker { } }

namespace Custom {
    // Le double du socle 2sxc : uniquement les membres que le pager lit. Meme nom complet que la
    // classe reelle, pour que le C# genere par le site compile sans etre retouche.
    public class Hybrid {
        public class Razor12 : WebPage {
            public override void Execute() { }
            public BenchData Data { get { return Bench.Current.Data; } }
            public BenchLink Link { get { return Bench.Current.Link; } }
            public IEnumerable<dynamic> AsList(dynamic stream) {
                return (IEnumerable<dynamic>)(object)stream;
            }
        }
    }
}

public class BenchPaging {
    public int PageNumber { get; set; }
    public int PageCount { get; set; }
    public int PageSize { get; set; }
}

public class BenchData {
    public Dictionary<string, object> Streams = new Dictionary<string, object>();
    public object this[string name] {
        get { object found; return Streams.TryGetValue(name, out found) ? found : new List<object>(); }
    }
}

public class BenchLink {
    public List<string> Calls = new List<string>();
    public string To(string parameters = null) {
        Calls.Add(parameters);
        return "/bench.aspx?" + parameters;
    }
}

public static class Bench {
    public sealed class State { public BenchData Data; public BenchLink Link; }
    public static State Current;

    sealed class Rendered {
        public int PageNumber;
        public int PageCount;
        public int Status;
        public bool Skip;
        public string Html;
        public string Calls;
        public string Error;
        public string Step;
    }

    static Rendered Render(int pageNumber, int pageCount) {
        Rendered r = new Rendered { PageNumber = pageNumber, PageCount = pageCount };
        BenchLink link = new BenchLink();
        BenchData data = new BenchData();
        data.Streams["Paging"] = new List<BenchPaging> { new BenchPaging { PageNumber = pageNumber, PageCount = pageCount, PageSize = 10 } };
        data.Streams["Category"] = new List<object>();
        Current = new State { Data = data, Link = link };
        StringWriter writer = new StringWriter(CultureInfo.InvariantCulture);
        SimpleWorkerRequest request = new SimpleWorkerRequest("/bench", Path.GetTempPath(), "bench.aspx", "", new StringWriter());
        HttpContext context = new HttpContext(request);
        HttpContext.Current = context;
        try {
            // une etape nommee : l intraconnu se dit (la pile seule nomme Render, la ou le JIT a inline les cadres)
            r.Step = "instanciation";
            WebPageRenderingBase page = (WebPageRenderingBase)Activator.CreateInstance(typeof(Bench).Assembly.GetType("ASP.BenchView", true));
            r.Step = "contexte-de-page";
            WebPageContext pageContext = new WebPageContext(new HttpContextWrapper(context), page, null);
            // l API reelle, lue par reflexion sur bin\System.Web.WebPages.dll (mesure du 06/12/2026) : PageContext a un
            // setteur internal, WebPageContext.OutputStack un accesseur internal, et ExecutePageHierarchy() est SANS
            // parametre. C est ce chemin que le banc emprunte, comme le fait le gestionnaire de pages du site.
            BindingFlags any = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance;
            typeof(WebPageRenderingBase).GetProperty("PageContext", any).SetValue(page, pageContext, null);
            r.Step = "ecrivain";
            Stack<TextWriter> outputStack = (Stack<TextWriter>)typeof(WebPageContext).GetProperty("OutputStack", any).GetValue(pageContext, null);
            outputStack.Push(writer);
            r.Step = "ExecutePageHierarchy";
            page.ExecutePageHierarchy();
            r.Step = "lecture-reponse";
            r.Status = context.Response.StatusCode;
            r.Skip = context.Response.TrySkipIisCustomErrors;
        } catch (Exception ex) {
            Exception inner = ex.InnerException ?? ex;
            // la pile est gardee : une vue qui leve ne se diagnostique pas par son seul message
            string[] frames = (inner.StackTrace ?? "").Replace("\r", "").Split('\n');
            r.Error = "[" + r.Step + "] " + inner.GetType().Name + " : " + inner.Message;
            for (int f = 0; f < frames.Length && f < 6; f++) { r.Error += " <- " + frames[f].Trim(); }
        }
        r.Html = writer.ToString();
        r.Calls = string.Join("|", link.Calls.ToArray());
        return r;
    }

    public static int Main() {
        StringBuilder output = new StringBuilder();
        int errors = 0;
        foreach (int count in new[] { 2, 7, 1, 0 }) {
            SortedSet<int> asked = new SortedSet<int> { 1, 2, count - 1, count, count + 1, count + 2, 999999 };
            foreach (int number in asked) {
                if (number < 0) { continue; }
                Rendered r = Render(number, count);
                output.AppendLine("CASE " + r.PageNumber + " " + r.PageCount);
                output.AppendLine("STATUS " + r.Status);
                output.AppendLine("SKIP " + r.Skip);
                output.AppendLine("LINKS " + r.Calls);
                if (r.Error != null) { errors++; output.AppendLine("ERREUR " + r.Error); continue; }
                output.AppendLine("HTML<<");
                output.Append(r.Html.Replace("\r", ""));
                output.AppendLine("");
                output.AppendLine("HTML>>");
            }
        }
        Console.Write(output.ToString());
        return errors == 0 ? 0 : 3;
    }
}
'@
$utf8 = New-Object System.Text.UTF8Encoding($false)
[System.IO.File]::WriteAllText("$Out\src\bench.cs", $benchSource, $utf8)

$fxNames = @('System', 'System.Core', 'System.Web', 'Microsoft.CSharp', 'System.Configuration', 'System.Xml', 'System.Data', 'System.Runtime', 'System.Collections', 'netstandard')
# System.Web.WebPages n est pas dans le cadre : il est dans bin\ du site, a la version de System.Web.Razor
# (mesure du 06/12/2026 : 3.0.61130.707 tous les deux) - la paire du site, jamais une paire melangee
$binNames = @('System.Web.WebPages')
$refs = @()
foreach ($n in $fxNames) { $p = "$Fx\$n.dll"; if (Test-Path -LiteralPath $p) { $refs += $p } }
foreach ($n in $binNames) {
    $p = "$Root\bin\$n.dll"
    if (-not (Test-Path -LiteralPath $p -PathType Leaf)) { 'REFUSE (2) : assembly absente du webroot : ' + $p; exit 2 }
    $refs += $p
}
# au chargement, l executable resout System.Web.WebPages a cote de lui : une COPIE (dans -Out), jamais bin\ du site
Copy-Item -LiteralPath "$Root\bin\System.Web.WebPages.dll" -Destination "$Out\out\"
$exe = "$Out\out\bench.exe"
$rsp = @('/noconfig', '/nologo', '/target:exe', "/out:`"$exe`"", '/warn:4', '/langversion:default') + @($refs | ForEach-Object { "/r:`"$_`"" }) + @("`"$generated`"", "`"$Out\src\bench.cs`"")
$rp = "$Out\bench.rsp"
[System.IO.File]::WriteAllLines($rp, [string[]]$rsp, (New-Object System.Text.UTF8Encoding($true)))
# ErrorActionPreference releve autour d un executable natif : sous Stop, une ligne sur stderr avec 2>&1
# arrete le script (NativeCommandError) avant que le banc puisse la lire
$previous = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
$compile = & "$Out\roslyn\csc.exe" "@$rp" 2>&1 | ForEach-Object { "$_" }
$rcCompile = $LASTEXITCODE
$ErrorActionPreference = $previous
$errs = @($compile | Where-Object { $_ -match ': error ' })
'compilation : rc=' + $rcCompile + ' | references ' + $refs.Count + ' | erreurs ' + $errs.Count
if ($rcCompile -ne 0) { $errs | Select-Object -First 12 | ForEach-Object { '      ' + $_.Trim() }; exit 1 }

# ---------------------------------------------------------------- execution et verdicts
$ErrorActionPreference = 'Continue'
$run = & $exe 2>&1 | ForEach-Object { "$_" }
$rcRun = $LASTEXITCODE
$ErrorActionPreference = 'Stop'
'execution : rc=' + $rcRun + ' | lignes ' + @($run).Count
if ($rcRun -eq 3) { @($run | Where-Object { $_ -like 'ERREUR *' }) | Select-Object -First 8 | ForEach-Object { '      ' + $_ }; exit 1 }
if ($rcRun -ne 0) { $run | Select-Object -First 12 | ForEach-Object { '      ' + $_ }; exit 1 }

[System.IO.File]::WriteAllLines("$Out\rendu.txt", [string[]]@($run), $utf8)

$cases = New-Object 'System.Collections.Generic.List[object]'
$current = $null
$inHtml = $false
foreach ($line in @($run)) {
    if ($line -like 'CASE *') {
        $parts = $line.Split(' ')
        $current = [pscustomobject]@{ Page = [int]$parts[1]; Count = [int]$parts[2]; Status = 0; Skip = $false; Links = ''; Html = '' }
        $cases.Add($current)
        $inHtml = $false
    } elseif ($line -eq 'HTML<<') { $inHtml = $true
    } elseif ($line -eq 'HTML>>') { $inHtml = $false
    } elseif ($inHtml) { $current.Html += $line + "`n"
    } elseif ($line -like 'STATUS *') { $current.Status = [int]$line.Substring(7)
    } elseif ($line -like 'SKIP *') { $current.Skip = ($line.Substring(5) -eq 'True')
    } elseif ($line -like 'LINKS *') { $current.Links = $line.Substring(6)
    }
}
if ($cases.Count -lt 1) { 'ECHEC : aucun cas rendu - la sortie de l harnais n est pas lisible'; exit 1 }

$failed = 0
$beyond = 0
$skipSeen = 0
$verdictLines = New-Object 'System.Collections.Generic.List[string]'
foreach ($c in $cases) {
    $p = $c.Page
    $n = $c.Count
    $last = [Math]::Max($n, 1)          # n = 0 (aucun article) : la page 1 est reelle, il n y a rien au-dela de 1
    $real = ($p -le $last)
    $served = New-Object 'System.Collections.Generic.List[int]'
    foreach ($m in [regex]::Matches($c.Html, 'href="[^"]*\?page=(\d+)"')) { $served.Add([int]$m.Groups[1].Value) }
    $wanted = New-Object 'System.Collections.Generic.List[int]'
    if ($n -gt 1) {
        # la page que le pager montre comme courante : la page demandee, ou la derniere au-dela d elle
        $shown = if ($real) { $p } else { $n }
        if ($shown -gt 1) { $wanted.Add($shown - 1) }
        for ($i = 1; $i -le $n; $i++) { $wanted.Add($i) }
        if ($shown -lt $n) { $wanted.Add($shown + 1) }
    }
    $wantedText = ($wanted | Sort-Object) -join ','
    $servedText = ($served | Sort-Object) -join ','
    $names = New-Object 'System.Collections.Generic.List[string]'
    if ($wantedText -ne $servedText) { $names.Add('liens') }
    if ($real -and $c.Status -ne 200) { $names.Add('pages-reelles-200') }
    if (-not $real -and $c.Status -ne 404) { $names.Add('au-dela-404') }
    $active = [regex]::Match($c.Html, "page-item active'[^>]*>\s*<a[^>]*\?page=(\d+)").Groups[1].Value
    $activeWanted = if ($real -and $n -gt 1) { "$p" } else { '' }
    if ($active -ne $activeWanted) { $names.Add('actif') }
    if (-not $real) { $beyond++; if ($c.Skip) { $skipSeen++ } }
    $why = ''
    if ($names -contains 'liens') { $why += ' ; liens (attendus {' + $wantedText + '}, rendus {' + $servedText + '})' }
    if ($names -contains 'pages-reelles-200') { $why += ' ; pages-reelles-200 (statut ' + $c.Status + ')' }
    if ($names -contains 'au-dela-404') { $why += ' ; au-dela-404 (statut ' + $c.Status + ')' }
    if ($names -contains 'actif') { $why += ' ; actif (marquee [' + $active + '], attendue [' + $activeWanted + '])' }
    $line = 'page {0}/{1} : statut {2}, liens [{3}]' -f $p, $n, $c.Status, $servedText
    if ($names.Count) {
        $failed++
        $line += '  ECHEC' + $why
        $verdictLines.Add(('{0} {1} {2} ECHEC {3}' -f $p, $n, $c.Status, ($names -join ',')))
    } else {
        $line += '  OK'
        $verdictLines.Add(('{0} {1} {2} OK' -f $p, $n, $c.Status))
    }
    $line
}
[System.IO.File]::WriteAllLines("$Out\verdicts.txt", [string[]]$verdictLines.ToArray(), $utf8)
'NON MESURE : le drapeau TrySkipIisCustomErrors - relu vrai sur ' + $skipSeen + ' cas au-dela de la derniere page sur ' + $beyond + ' (la demande de travail standard ne garde pas la pose ; voir en-tete)'
if ($failed) { 'ECHEC : ' + $failed + ' cas sur ' + $cases.Count; exit 1 }
'OK : ' + $cases.Count + ' cas rendus, tous conformes'
exit 0
