<#
.SYNOPSIS
  #2398 - offline reproduction of the production error, on the generated sources of the healthy preprod batch.

.DESCRIPTION
  Re-compiles, in a scratch directory, the C# sources that ASP.NET generated for the Glossary3 views of the
  preprod (they sit in the compilation cache next to the healthy batch) with the two C# compilers of the
  machine, to see which one produces the two signatures of the production log:
    - CS0570 on 'ToSic.Sxc.Services.ServiceKit14.Page' (System.Web.HttpCompileException) ;
    - a page class whose Execute has no body (TypeLoadException "no RVA").

  Compilers:
    - Roslyn : bin\roslyn\csc.exe of -Root (copied to -Out\roslyn, the webroot is only read). It is the
      chain the preprod web.config registers through <system.codedom>.
    - in-box : csc.exe of the framework (v4.0.30319), C# 5. It is what the framework root web.config
      declares by default when the application web.config carries no <system.codedom>.

  Variants (each with both compilers):
    - complete : every generated source of the batch (4 page classes + 1 closure class) ;
    - principale : the main view _Glossary.cshtml alone.

  The references are an approximation of the batch command line, not the command line itself: the
  framework assemblies, every managed assembly of bin\ and the newest App_global.asax.*.dll of the batch
  directory.

  For every produced assembly, 2398-controle-compilation.ps1 (same folder) is called with -ProbeDll and
  says whether the page classes have an Execute body.

  Writes ONLY under -Out, which must not exist and must be outside the webroot and the cache. No assembly
  produced here is loaded for execution. Windows PowerShell 5.1 recommended (the probe needs it).

.PARAMETER Root
  The preprod webroot (the directory that holds web.config and bin\).

.PARAMETER BatchDir
  The directory of the compiled batch in the ASP.NET cache, as printed by 2398-controle-compilation.ps1
  in its section D ("--- lot App_Web_xxxxxxxx (<directory>) ---").

.PARAMETER Batch
  Name of the batch without extension (App_Web_xxxxxxxx). Default: the batch of the directory whose
  generated sources hold the class of the main view _Glossary.cshtml.

.PARAMETER Fx
  The 64-bit framework directory. Default: %WINDIR%\Microsoft.NET\Framework64\v4.0.30319.

.PARAMETER Out
  Scratch directory of the experiment. Created by the script; it must not exist.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2398-reproduction-hors-ligne.ps1 -Root D:\Dev\Argumentum\DNNPlatform -BatchDir "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\Temporary ASP.NET Files\root\23eddc7c\8192315e" -Out D:\scratch\2398-repro
#>
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [Parameter(Mandatory = $true)][string]$BatchDir,
    [string]$Batch = '',
    [string]$Fx = '',
    [Parameter(Mandatory = $true)][string]$Out
)

$ErrorActionPreference = 'Stop'
$script:Tmp = ''
trap {
    ''
    'ARRET INATTENDU (1) : ' + $_.Exception.GetType().Name + ' : ' + $_.Exception.Message
    if ($_.Exception.InnerException) { '   cause : ' + $_.Exception.InnerException.GetType().Name + ' : ' + $_.Exception.InnerException.Message }
    '   ligne ' + $_.InvocationInfo.ScriptLineNumber + ' | ' + ($_.InvocationInfo.Line.Trim() -replace '\s+', ' ')
    '=> rien n a ete ecrit hors de ' + $(if ($Out) { $Out } else { '(aucun dossier de sortie)' })
    exit 1
}

function Sha16([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant().Substring(0, 16) }

$Root = (Resolve-Path -LiteralPath $Root).ProviderPath.TrimEnd('\')
$BatchDir = (Resolve-Path -LiteralPath $BatchDir).ProviderPath.TrimEnd('\')
if (-not $Fx) { $Fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319' }
$Fx = $Fx.TrimEnd('\')
$Out = [System.IO.Path]::GetFullPath($Out).TrimEnd('\')
$Control = Join-Path $PSScriptRoot '2398-controle-compilation.ps1'
$roslynSrc = Join-Path (Join-Path $Root 'bin') 'roslyn\csc.exe'
$native = Join-Path $Fx 'csc.exe'

'horloge ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion
'webroot : ' + $Root
'lot : ' + $BatchDir
'sortie : ' + $Out

if (-not (Test-Path -LiteralPath $roslynSrc -PathType Leaf)) { 'REFUSE (2) : compilateur Roslyn absent du webroot : ' + $roslynSrc; exit 2 }
if (-not (Test-Path -LiteralPath $native -PathType Leaf)) { 'REFUSE (2) : compilateur integre absent du cadre : ' + $native; exit 2 }
if (-not (Test-Path -LiteralPath $Control -PathType Leaf)) { 'REFUSE (2) : script de controle absent : ' + $Control; exit 2 }
if (Test-Path -LiteralPath $Out) { 'REFUSE (2) : le dossier de sortie existe deja (aucun nettoyage automatique) : ' + $Out; exit 2 }
foreach ($forbidden in @($Root, $BatchDir, $Fx)) {
    if ($Out -ieq $forbidden -or $Out.StartsWith($forbidden + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
        'REFUSE (2) : -Out est dans un dossier qui ne doit pas recevoir d ecriture : ' + $forbidden
        exit 2
    }
}

# ---------------------------------------------------------------- the batch and its generated sources
$mainClass = 'public class _Page_Portals_1_2sxc_Glossary3_bs5__Glossary_cshtml'
$sources = @{}
foreach ($f in @(Get-ChildItem -LiteralPath $BatchDir -File -Filter 'App_Web_*.cs' | Sort-Object Name)) {
    # the batch name is the part before the first dot (App_Web_xxxxxxxx.0.cs -> App_Web_xxxxxxxx) :
    # the sources of one batch are App_Web_xxxxxxxx.0.cs, .1.cs, ... (measured : a key keeping the index
    # cut the batch down to one file and made every variant compile the main view alone)
    $b = ($f.Name -split '\.')[0]
    $text = [System.IO.File]::ReadAllText($f.FullName)
    if (-not $sources.ContainsKey($b)) { $sources[$b] = New-Object 'System.Collections.Generic.List[object]' }
    $sources[$b].Add([pscustomobject]@{ File = $f; Main = ($text.Contains($mainClass)) })
}
if (-not $Batch) {
    $candidates = @($sources.Keys | Where-Object { @($sources[$_] | Where-Object { $_.Main }).Count -gt 0 })   # pipeline form, never @($list)
    if ($candidates.Count -ne 1) {
        'REFUSE (2) : ' + $candidates.Count + ' lot(s) de ce dossier portent la vue principale (attendu : 1) - donner -Batch. Lots vus : ' + (($sources.Keys | Sort-Object) -join ', ')
        exit 2
    }
    $Batch = $candidates[0]
}
if (-not $sources.ContainsKey($Batch)) { 'REFUSE (2) : aucune source generee pour le lot ' + $Batch + ' dans ' + $BatchDir; exit 2 }
# .ToArray() and not @(...) : under Windows PowerShell 5.1, @() on a List[object] that holds
# PSCustomObjects throws ArgumentException "Argument types do not match" (measured).
$files = $sources[$Batch].ToArray()
$main = @($files | Where-Object { $_.Main })
if ($main.Count -ne 1) { 'REFUSE (2) : ' + $main.Count + ' source(s) portent la vue principale dans le lot ' + $Batch + ' (attendu : 1)'; exit 2 }

New-Item -ItemType Directory -Path (Join-Path $Out 'src'), (Join-Path $Out 'out'), (Join-Path $Out 'roslyn') | Out-Null
foreach ($s in $files) { Copy-Item -LiteralPath $s.File.FullName -Destination (Join-Path $Out ('src\' + $s.File.Name)) }
Copy-Item -Path (Join-Path (Join-Path $Root 'bin') 'roslyn\*') -Destination (Join-Path $Out 'roslyn') -Recurse
$roslyn = Join-Path $Out 'roslyn\csc.exe'
'sources generees copiees : ' + $files.Count + ' (' + (($files | ForEach-Object { $_.File.Name }) -join ', ') + ') | vue principale : ' + $main[0].File.Name
'compilateur Roslyn : fichier ' + (Get-Item -LiteralPath $roslyn).VersionInfo.FileVersion + ' | Microsoft.CodeAnalysis.CSharp.dll ' + (Get-Item -LiteralPath (Join-Path $Out 'roslyn\Microsoft.CodeAnalysis.CSharp.dll')).VersionInfo.FileVersion + ' sha256-16 ' + (Sha16 (Join-Path $Out 'roslyn\Microsoft.CodeAnalysis.CSharp.dll'))
'compilateur integre : ' + $native + ' | fichier ' + (Get-Item -LiteralPath $native).VersionInfo.FileVersion + ' | sha256-16 ' + (Sha16 $native)

# ---------------------------------------------------------------- references
$fxNames = @('Microsoft.VisualBasic', 'System.Data.Linq', 'System.Runtime', 'System.Collections', 'netstandard', 'System.Net.Http', 'System', 'System.Core', 'System.Web', 'System.Configuration', 'System.Xml', 'System.Xml.Linq', 'System.Data', 'System.Drawing', 'System.Web.Extensions', 'System.Web.Services', 'Microsoft.CSharp', 'System.Runtime.Serialization', 'System.ServiceModel', 'System.Web.Mobile', 'System.Design', 'System.Windows.Forms', 'System.DirectoryServices', 'System.Management', 'System.EnterpriseServices', 'System.Transactions', 'System.Data.DataSetExtensions', 'System.Deployment', 'System.Security', 'Accessibility', 'System.Configuration.Install', 'System.DirectoryServices.Design', 'System.Drawing.Design', 'System.Messaging', 'System.Runtime.Remoting', 'System.Runtime.Serialization.Formatters.Soap', 'System.ServiceModel.Web', 'System.ServiceProcess', 'System.Web.Extensions.Design', 'System.Web.RegularExpressions', 'System.Web.ApplicationServices', 'System.ComponentModel.DataAnnotations', 'System.Web.Helpers', 'System.Web.WebPages', 'System.Web.Razor', 'System.Web.WebPages.Razor', 'System.Web.WebPages.Deployment', 'System.Net')
$fxRefs = @()
foreach ($n in $fxNames) { $p = Join-Path $Fx ($n + '.dll'); if (Test-Path -LiteralPath $p) { $fxRefs += $p } }
# managed assemblies of bin\ only : GetAssemblyName reads the metadata, it loads nothing for execution
$binRefs = @()
$unmanaged = 0
foreach ($d in @(Get-ChildItem -LiteralPath (Join-Path $Root 'bin') -File -Filter '*.dll' | Sort-Object Name)) {
    try { [void][System.Reflection.AssemblyName]::GetAssemblyName($d.FullName); $binRefs += $d.FullName } catch { $unmanaged++ }
}
$gax = @(Get-ChildItem -LiteralPath $BatchDir -File -Filter 'App_global.asax.*.dll' | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1)
$all = @($fxRefs) + @($binRefs) + @($gax | ForEach-Object { $_.FullName })
'references : ' + $all.Count + ' (cadre ' + $fxRefs.Count + ', bin gere ' + $binRefs.Count + ' | non gerees ignorees ' + $unmanaged + ', Global.asax ' + $gax.Count + ')'

# ---------------------------------------------------------------- variants
function Write-Rsp([string]$name, [string]$exe, [string[]]$parts) {
    $l = @('/noconfig', '/nologo', '/target:library', ('/out:"' + (Join-Path $Out ('out\' + $name + '.dll')) + '"'), '/warn:4')
    if ($exe -eq 'roslyn') { $l += '/langversion:default' }
    $l += @($all | ForEach-Object { '/r:"' + $_ + '"' })
    $l += @($parts | ForEach-Object { '"' + (Join-Path $Out ('src\' + $_)) + '"' })
    [System.IO.File]::WriteAllLines((Join-Path $Out ($name + '.rsp')), [string[]]$l, (New-Object System.Text.UTF8Encoding($true)))
}
$mainName = $main[0].File.Name
Write-Rsp 'R-complet' 'roslyn' @($files | ForEach-Object { $_.File.Name })
Write-Rsp 'R-principale' 'roslyn' @($mainName)
Write-Rsp 'C-complet' 'in-box' @($files | ForEach-Object { $_.File.Name })
Write-Rsp 'C-principale' 'in-box' @($mainName)

function Verdict([string]$dll) {
    $o = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $Control -Root $Root -ProbeDll $dll 2>&1 | Out-String -Stream
    $rcProbe = $LASTEXITCODE
    # the probe's own section only (between its header and section E) : before it the control prints the
    # description of the batch held in the cache, which carries the same words as the probe's verdict
    $inProbe = $false
    $keep = New-Object 'System.Collections.Generic.List[string]'
    foreach ($l in $o) {
        if ($l -match '^== D-bis\.') { $inProbe = $true; continue }
        if ($l -match '^== E\.') { $inProbe = $false }
        if ($inProbe -and $l.Trim()) { $keep.Add($l.Trim()) }
    }
    if ($keep.Count -eq 0) { '      sonde : aucune ligne rendue par le controle (rc=' + $rcProbe + ') - verdict NON MESURE' }
    foreach ($k in $keep) { '      ' + $k }
}
foreach ($v in @(@('R-complet', 'Roslyn', 'toutes les sources du lot'), @('R-principale', 'Roslyn', 'vue principale seule'), @('C-complet', 'compilateur integre (C# 5)', 'toutes les sources du lot'), @('C-principale', 'compilateur integre (C# 5)', 'vue principale seule'))) {
    $exe = $roslyn; if ($v[1] -like 'compilateur*') { $exe = $native }
    $dll = Join-Path $Out ('out\' + $v[0] + '.dll')
    $o = & $exe ('@' + (Join-Path $Out ($v[0] + '.rsp'))) 2>&1 | Out-String -Stream
    $rc = $LASTEXITCODE
    [System.IO.File]::WriteAllLines((Join-Path $Out ('out\' + $v[0] + '.log')), [string[]]@($o), (New-Object System.Text.UTF8Encoding($false)))
    $errs = @($o | Where-Object { $_ -match 'error CS\d+' })
    $codes = @($errs | ForEach-Object { if ($_ -match 'error (CS\d+)') { $Matches[1] } } | Group-Object | Sort-Object Count -Descending | ForEach-Object { $_.Name + ' x' + $_.Count })
    $size = 'aucune assembly produite'
    if (Test-Path -LiteralPath $dll -PathType Leaf) { $size = 'assembly ' + (Get-Item -LiteralPath $dll).Length + ' o' }
    ''
    '== ' + $v[0] + ' | ' + $v[1] + ' | ' + $v[2] + ' | rc=' + $rc + ' | erreurs=' + $errs.Count + ' | ' + $size + ' =='
    '   codes : ' + $(if ($codes.Count -gt 0) { $codes -join ', ' } else { '(aucune)' })
    $errs | Select-Object -First 3 | ForEach-Object { '   ' + $_.Trim() }
    if (Test-Path -LiteralPath $dll -PathType Leaf) { Verdict $dll }
}
''
'sorties : ' + $Out + ' (a nettoyer apres lecture ; les .rsp portent des chemins locaux, aucun secret)'
exit 0
