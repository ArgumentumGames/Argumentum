<#
.SYNOPSIS
  #2398 - read-only control of the compilation chain of a DNN webroot.

.DESCRIPTION
  Reads, never writes. For the webroot given by -Root it reports:

    A. what the served web.config declares for compilation: the <system.web><compilation>
       node, the <system.codedom> node and the order of the child elements of
       <configuration>. Whitelisted nodes only - no connection string, no key, no module
       setting is read, printed or copied.
    B. the fingerprints of the compilation chain and of the 2sxc assemblies, compared with
       the preprod reference (montee-2026-11-02/bin-manifest.tsv for bin\, measured values
       for bin\roslyn\).
    C. the fingerprints of the 12 Glossary3 view templates, compared with the preprod.
    D. what the ASP.NET compilation cache holds for Glossary3: the .compiled markers that
       serve the views, the assemblies that carry a Glossary3 page class, whether those page
       classes have an Execute body, the compiler command a failed batch left behind and its
       .err artefacts. A page class whose Execute has NO body is what the production log
       reports as TypeLoadException "method 'Execute' has no implementation (no RVA)".

       A batch whose page class cannot be loaded is DETECTED, not only seen when it is probed:
       the reflection-only loader names the type it could not load in the LoaderException, and
       that name is the only witness of a class that exists but has no body (in Types it is
       null). Three independent signals are used, so that no batch can be silently invisible:
         S1 a loaded type named ASP._Page_*Glossary3* ;
         S2 a loader exception naming such a type (the production case) ;
         S3 a generated source of the same batch mentioning Glossary3.
       Assemblies whose types could not be loaded are always counted, named or not.

  Limits, stated: the script reads the FILE web.config, not the merged configuration. A
  <system.codedom> contributed by a parent level is outside what it sees - the framework root
  web.config declares the in-box Microsoft.CSharp.CSharpCodeProvider, and section D shows
  which compiler actually ran. Nothing is loaded for execution: section D uses reflection-only
  loading. Windows PowerShell 5.1 is required for section D (PowerShell 7 has no
  reflection-only context).

.PARAMETER Root
  The served webroot: the directory that holds web.config and bin\.

.PARAMETER BinManifest
  Reference of the preprod bin\ fingerprints. Default: the manifest shipped in this folder.

.PARAMETER CacheRoots
  Roots of the ASP.NET compilation cache. Default: the 64-bit and 32-bit
  "Temporary ASP.NET Files" of the installed framework.

.PARAMETER FullBin
  Compare every file of bin\ with the manifest, not only the chain files.

.PARAMETER ProbeDll
  Optional: a compiled page assembly to test for the Execute body (inverse control).

.PARAMETER MaxLotsPerFamily
  How many lots of the same family are detailed in section D. The others are counted, not
  printed: a failed batch leaves one assembly per request (465 of them on the production).
  Default: 5.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2398-controle-compilation.ps1 -Root C:\Production\Argumentum\staging-1041\DNNPlatform
#>
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [string]$BinManifest = '',
    [string[]]$CacheRoots = @(),
    [switch]$FullBin,
    [string]$ProbeDll = '',
    [int]$MaxLotsPerFamily = 5
)

$ErrorActionPreference = 'Stop'
$Started = [DateTimeOffset]::UtcNow
'horloge ' + $Started.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion

$Root = (Resolve-Path -LiteralPath $Root).ProviderPath.TrimEnd('\')
'webroot : ' + $Root
if (-not $BinManifest) {
    $BinManifest = Join-Path $PSScriptRoot 'montee-2026-11-02\bin-manifest.tsv'
}
if (-not $CacheRoots -or $CacheRoots.Count -eq 0) {
    $CacheRoots = @()
    foreach ($w in @('Framework64', 'Framework')) {
        $p = Join-Path $env:WINDIR ('Microsoft.NET\' + $w + '\v4.0.30319\Temporary ASP.NET Files')
        if (Test-Path -LiteralPath $p) { $CacheRoots += $p }
    }
}
$fxDir = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'

function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }

function ShaLf([string]$p) {
    $b = [System.IO.File]::ReadAllBytes($p)
    $t = [System.Text.Encoding]::UTF8.GetString($b)
    if ($t.Length -gt 0 -and [int][char]$t[0] -eq 0xFEFF) { $t = $t.Substring(1) }
    $t = $t.Replace("`r`n", "`n").Replace("`r", "`n")
    $h = [System.Security.Cryptography.SHA256]::Create()
    ([System.BitConverter]::ToString($h.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($t)))).Replace('-', '').ToLowerInvariant()
}

function Read-Manifest([string]$path) {
    $h = @{}
    if (-not (Test-Path -LiteralPath $path)) { return $h }
    foreach ($line in [System.IO.File]::ReadAllLines($path)) {
        if ($line.Length -eq 0 -or $line.StartsWith('#')) { continue }
        $f = $line.Split("`t")
        if ($f.Count -lt 3) { continue }
        $h[$f[0]] = @{ bytes = $f[1]; sha256 = $f[2].ToLowerInvariant(); version = $f[3] }
    }
    return $h
}

# ---------------------------------------------------------------- A. configuration
'== A. configuration de compilation du fichier web.config servi =='
$cfg = Join-Path $Root 'web.config'
$codedomState = 'WEB_CONFIG_ABSENT'
if (-not (Test-Path -LiteralPath $cfg)) {
    '   web.config ABSENT : ' + $cfg
} else {
    $bytes = [System.IO.File]::ReadAllBytes($cfg)
    $bom = 'aucun'
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { $bom = 'UTF-8 BOM' }
    elseif ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) { $bom = 'UTF-16 LE BOM' }
    elseif ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFE -and $bytes[1] -eq 0xFF) { $bom = 'UTF-16 BE BOM' }
    $text = [System.Text.Encoding]::UTF8.GetString($bytes)
    if ($text.Length -gt 0 -and [int][char]$text[0] -eq 0xFEFF) { $text = $text.Substring(1) }
    $cr = ([regex]::Matches($text, "`r")).Count
    $lf = ([regex]::Matches($text, "`n")).Count
    '   fichier : ' + $bytes.Length + ' o | BOM : ' + $bom + ' | CR ' + $cr + ' / LF ' + $lf + ' | ' + (Get-Item -LiteralPath $cfg).LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') + 'Z'
    $xml = New-Object System.Xml.XmlDocument
    $xml.PreserveWhitespace = $true
    $xml.XmlResolver = $null
    $parsed = $true
    try { $xml.LoadXml($text) } catch { $parsed = $false; '   XML NON ANALYSABLE : ' + $_.Exception.Message }
    if ($parsed) {
        $configOrder = (($xml.DocumentElement.ChildNodes | Where-Object { $_.NodeType -eq 'Element' } | ForEach-Object { $_.Name }) -join ' > ')
        '   ordre des elements de <configuration> : ' + $configOrder
        $comp = $xml.SelectSingleNode('/configuration/system.web/compilation')
        if ($comp) {
            '   <compilation> : ' + (($comp.Attributes | ForEach-Object { $_.Name + '="' + $_.Value + '"' }) -join ' ')
        } else { '   <compilation> : absent' }
        $adds = @($xml.SelectNodes('/configuration/system.web/compilation/assemblies/add'))
        if ($adds.Count -gt 0) {
            '   assemblies declarees (' + $adds.Count + ') : ' + (($adds | ForEach-Object { $_.GetAttribute('assembly') }) -join ', ')
        }
        $locs = @($xml.SelectNodes('/configuration/location'))
        if ($locs.Count -gt 0) { '   <location> : ' + $locs.Count + ' bloc(s) (le noeud de compilation reste au niveau racine)' }
        $cd = $xml.SelectSingleNode('/configuration/system.codedom')
        if (-not $cd) {
            '   <system.codedom> : ABSENT  -> le compilateur C# du cadre (C# 5) reste en vigueur'
            $codedomState = 'ABSENT'
        } else {
            $comps = @($cd.SelectNodes('compilers/compiler'))
            '   <system.codedom> : present, ' + $comps.Count + ' compilateur(s)'
            foreach ($c in $comps) {
                '      language=' + $c.GetAttribute('language') + ' extension=' + $c.GetAttribute('extension') + ' warningLevel=' + $c.GetAttribute('warningLevel')
                '      type=' + $c.GetAttribute('type')
                '      compilerOptions=' + $c.GetAttribute('compilerOptions')
            }
            $csharp = @($comps | Where-Object { $_.GetAttribute('language') -match 'c#' })
            if ($csharp.Count -eq 0) {
                $codedomState = 'NO_CSHARP_COMPILER'
            } elseif ($csharp[0].GetAttribute('type') -like 'Microsoft.CodeDom.Providers.DotNetCompilerPlatform*') {
                $codedomState = 'ROSLYN'
            } else {
                $codedomState = 'INBOX_CSHARP'
            }
        }
    }
}

# ---------------------------------------------------------------- B. chaine de compilation
'== B. chaine de compilation sur le disque (reference : preprod) =='
$manifest = Read-Manifest $BinManifest
'   reference bin\ : ' + $BinManifest + ' (' + $manifest.Count + ' entrees)'
$roslynRef = @{
    'roslyn\csc.exe'                               = @{ bytes = '60528'; sha = '5a2ba3114312ca5bb9e80f227b3f703a097b67fe372566ecd523de906ee48d1d'; version = '4.100.22.11411' }
    'roslyn\vbc.exe'                               = @{ bytes = '60528'; sha = '99efe010915993432a5319c4586bde68793c53d88c1e15e380f21915f42c113c'; version = '4.100.22.11411' }
    'roslyn\VBCSCompiler.exe'                      = @{ bytes = '94840'; sha = '4d5b7e72d959843783ca52de3847462f303318f6baa8155b7f57488c8720f7bd'; version = '4.100.22.11411' }
    'roslyn\Microsoft.CodeAnalysis.CSharp.dll'     = @{ bytes = '6420120'; sha = 'dc98e2308ea0ea762100323c9d0f9844df0636721bff28ad1e62fdbf83e69870'; version = '4.100.22.11411' }
    'roslyn\Microsoft.CodeAnalysis.dll'            = @{ bytes = '4543640'; sha = 'd52491192548ef9220e739fa06726a18a3e44b45dda1d09cfefdf0dd2ffa737d'; version = '4.100.22.11411' }
}
$binChain = @(
    'Microsoft.CodeDom.Providers.DotNetCompilerPlatform.dll',
    'ToSic.Sxc.Services.dll',
    'ToSic.Sxc.Core.dll',
    'ToSic.Sys.Core.dll',
    'ToSic.Sxc.Custom.dll',
    'ToSic.Sxc.Dnn.Razor.dll',
    'ToSic.Razor.dll',
    'DotNetNuke.dll'
)
$roslynState = 'INDETERMINE'
$chainDiff = 0
foreach ($n in $binChain) {
    $p = Join-Path (Join-Path $Root 'bin') $n
    if (-not (Test-Path -LiteralPath $p)) { '   bin\' + $n + ' : ABSENT'; $chainDiff++; continue }
    $fi = Get-Item -LiteralPath $p
    $sha = Sha $p
    $ref = $manifest[$n]
    if ($ref) {
        $verdict = 'identique'
        if ($ref.sha256 -ne $sha) { $verdict = 'DIFFERENT (sha256-16 ' + $sha.Substring(0, 16) + ' au lieu de ' + $ref.sha256.Substring(0, 16) + ')'; $chainDiff++ }
        elseif ($ref.bytes -ne ('' + $fi.Length)) { $verdict = 'taille differente (' + $fi.Length + ' au lieu de ' + $ref.bytes + ')'; $chainDiff++ }
        '   bin\' + $n + ' : ' + $fi.Length + ' o | sha256-16 ' + $sha.Substring(0, 16) + ' | ref ' + $verdict + ' | version fichier ' + $fi.VersionInfo.FileVersion
    } else {
        '   bin\' + $n + ' : ' + $fi.Length + ' o | sha256-16 ' + $sha.Substring(0, 16) + ' | reference absente du manifeste'
    }
}
$roslynDir = Join-Path (Join-Path $Root 'bin') 'roslyn'
if (-not (Test-Path -LiteralPath $roslynDir)) {
    '   bin\roslyn : ABSENT -> aucun compilateur Roslyn sur le disque'
    $roslynState = 'ABSENT'
} else {
    $roslynFiles = @(Get-ChildItem -LiteralPath $roslynDir -File)
    '   bin\roslyn : ' + $roslynFiles.Count + ' fichier(s) (preprod : 32)'
    $roslynState = 'COMPLET'
    foreach ($k in ($roslynRef.Keys | Sort-Object)) {
        $p = Join-Path $Root ('bin\' + $k)
        if (-not (Test-Path -LiteralPath $p)) { '      ' + $k + ' : ABSENT'; $roslynState = 'INCOMPLET'; continue }
        $fi = Get-Item -LiteralPath $p
        $sha = Sha $p
        $verdict = 'identique'
        if ($sha -ne $roslynRef[$k].sha) { $verdict = 'DIFFERENT (sha256-16 ' + $sha.Substring(0, 16) + ')'; $roslynState = 'DIFFERENT' }
        '      ' + $k + ' : ' + $fi.Length + ' o | sha256-16 ' + $sha.Substring(0, 16) + ' | ref ' + $verdict + ' | version fichier ' + $fi.VersionInfo.FileVersion
    }
}
if ($FullBin) {
    $same = 0; $diff = @(); $missing = @()
    foreach ($k in $manifest.Keys) {
        $p = Join-Path (Join-Path $Root 'bin') $k
        if (-not (Test-Path -LiteralPath $p)) { $missing += $k; continue }
        if ((Sha $p) -eq $manifest[$k].sha256) { $same++ } else { $diff += $k }
    }
    $onDisk = @(Get-ChildItem -LiteralPath (Join-Path $Root 'bin') -File | ForEach-Object { $_.Name })
    $extra = @($onDisk | Where-Object { -not $manifest.ContainsKey($_) })
    '   bin\ complet : ' + $same + ' identique(s) | ' + $diff.Count + ' different(s) | ' + $missing.Count + ' manquant(s) | ' + $extra.Count + ' en trop'
    if ($diff.Count -gt 0) { '      differents : ' + ($diff -join ', ') }
    if ($missing.Count -gt 0) { '      manquants : ' + ($missing -join ', ') }
    if ($extra.Count -gt 0) { '      en trop : ' + ($extra -join ', ') }
}

# ---------------------------------------------------------------- C. gabarits
'== C. gabarits Glossary3 (reference : preprod) =='
$templateRef = [ordered]@{
    'Portals\1\2sxc\Glossary3\bs3\_Glossary.cshtml'                 = @('b4b6a0b350ac8b3a', '9912a2a28d5913bc')
    'Portals\1\2sxc\Glossary3\bs3\_Glossary.PartAssets.cshtml'      = @('7779379789505c4a', 'f0b4ad4e6a9f1350')
    'Portals\1\2sxc\Glossary3\bs3\_Glossary.PartTermDetails.cshtml' = @('a7f6438ab9fa6569', '198b31f630d79566')
    'Portals\1\2sxc\Glossary3\bs3\_Glossary.PartTermGroups.cshtml'  = @('7458b2b4bbb410ee', '08dea0909591281f')
    'Portals\1\2sxc\Glossary3\bs4\_Glossary.cshtml'                 = @('52c997477594b2d6', '2895130fbe7d0ef5')
    'Portals\1\2sxc\Glossary3\bs4\_Glossary.PartAssets.cshtml'      = @('c3ad0d1337d88ec5', 'e358d260861bdc37')
    'Portals\1\2sxc\Glossary3\bs4\_Glossary.PartTermDetails.cshtml' = @('62deaaa9fea5053e', '1332591a0b3360cb')
    'Portals\1\2sxc\Glossary3\bs4\_Glossary.PartTermGroups.cshtml'  = @('8385c059fda9924f', 'ba4374b27b5e7da2')
    'Portals\1\2sxc\Glossary3\bs5\_Glossary.cshtml'                 = @('4acaf1ef3bc3576c', '45ce2da255a3ed10')
    'Portals\1\2sxc\Glossary3\bs5\_Glossary.PartAssets.cshtml'      = @('f8521dfb5a337c13', '58ac5136bb9c9322')
    'Portals\1\2sxc\Glossary3\bs5\_Glossary.PartTermDetails.cshtml' = @('62deaaa9fea5053e', '1332591a0b3360cb')
    'Portals\1\2sxc\Glossary3\bs5\_Glossary.PartTermGroups.cshtml'  = @('011777529d9b1915', '011777529d9b1915')
}
$templatesOk = 0
foreach ($k in $templateRef.Keys) {
    $p = Join-Path $Root $k
    if (-not (Test-Path -LiteralPath $p)) { '   ' + $k + ' : ABSENT'; continue }
    $raw = (Sha $p).Substring(0, 16)
    $lf = (ShaLf $p).Substring(0, 16)
    $verdict = 'identique'
    if ($raw -ne $templateRef[$k][0] -and $lf -ne $templateRef[$k][1]) {
        $verdict = 'DIFFERENT (brut ' + $raw + ', LF ' + $lf + ')'
    } else { $templatesOk++ }
    '   ' + $k + ' : ' + $verdict
}
'   gabarits identiques a la preprod : ' + $templatesOk + '/' + $templateRef.Count

# ---------------------------------------------------------------- D. cache de compilation
'== D. cache de compilation ASP.NET =='
$batchState = 'NON MESURE'
$errState = 'aucune erreur conservee'
$script:Seen = 0; $script:WithBody = 0; $script:Bodyless = 0; $script:Unmeasured = 0
$script:ByLoader = 0; $script:BySource = 0; $script:GlossaryLots = 0
$script:ProbeDirs = @()
$script:Resolver = [System.ResolveEventHandler] {
    param($source, $resolveArgs)
    $short = ($resolveArgs.Name -split ',')[0]
    foreach ($d in $script:ProbeDirs) {
        $p = Join-Path $d ($short + '.dll')
        if ([System.IO.File]::Exists($p)) {
            try { return [System.Reflection.Assembly]::ReflectionOnlyLoadFrom($p) } catch { }
        }
    }
    try { return [System.Reflection.Assembly]::ReflectionOnlyLoad($resolveArgs.Name) } catch { }
    try { return [System.Reflection.Assembly]::ReflectionOnlyLoaded($resolveArgs.Name) } catch { }
    return $null
}

# The name of a Glossary3 page class as the reflection loader spells it in its messages.
# Deliberately NOT keyed on the wording: the loader message is localized ("no RVA" in
# English, "pas de RVA" in French) but the type name never changes.
$script:GlossaryPagePattern = 'ASP\._Page_\S*Glossary3'

# The first loader exception that names a Glossary3 page class ('' if there is none).
function Get-LoaderGlossaryMessage($ex) {
    foreach ($le in @($ex.LoaderExceptions)) {
        if ($le -and $le.Message -match $script:GlossaryPagePattern) { return $le.Message }
    }
    return ''
}

# True when the loader states that the method has NO implementation - the "Execute" without
# body. Only the two wordings measured are recognized; in any other wording the batch stays
# "NON MESURE": the instrument never invents a verdict it has not read.
function Test-NoImplementation([string]$message) {
    if (-not $message) { return $false }
    return ($message -match '(no RVA|pas de RVA)')
}

# S3 : the generated sources of the batch, when they are still next to the assembly. An
# independent witness of the view a batch carries, when the loader message names nothing.
function Test-GeneratedSourceGlossary([string]$dir, [string]$assemblyName) {
    try {
        foreach ($f in @(Get-ChildItem -LiteralPath $dir -File -Filter ($assemblyName + '.*.cs') -ErrorAction SilentlyContinue)) {
            $t = ''
            try { $t = [System.IO.File]::ReadAllText($f.FullName) } catch { }
            if ($t -match 'Glossary3') { return $true }
        }
    } catch { }
    return $false
}

# Reflection-only read of a compiled page assembly. Fills the script-scope counters
# (Seen / WithBody / Bodyless / Unmeasured) and returns the lines to print.
# The assembly is never loaded for execution.
function Get-BatchDescription([string]$dllPath, [string[]]$probeDirs, [string]$pageFilter) {
    $script:ProbeDirs = $probeDirs
    $lines = @()
    $fi = Get-Item -LiteralPath $dllPath
    $lines += '      lot : ' + $fi.Name + ' | ' + $fi.Length + ' o | ' + $fi.LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | sha256-16 ' + (Sha $dllPath).Substring(0, 16)
    try {
        $asm = [System.Reflection.Assembly]::ReflectionOnlyLoadFrom($dllPath)
        $types = $null
        try { $types = $asm.GetTypes() }
        catch [System.Reflection.ReflectionTypeLoadException] {
            $types = @($_.Exception.Types | Where-Object { $_ -ne $null })
            $n = @($_.Exception.Types | Where-Object { $_ -eq $null }).Count
            $msg = Get-LoaderGlossaryMessage $_.Exception
            if ((Test-NoImplementation $msg)) {
                # The loader itself states that the method has no implementation: the page
                # class exists and its Execute has NO BODY. That is the verdict, not a hole.
                $script:Seen++
                $script:Bodyless++
                $lines += '        classe de page NON CHARGEABLE, Execute SANS CORPS (verdict lu dans l exception de chargement) : ' + $msg
            } else {
                $script:Unmeasured += $n
                $first = ''
                foreach ($le in @($_.Exception.LoaderExceptions)) { if ($le) { $first = $le.Message; break } }
                $lines += '      ATTENTION : ' + $n + ' type(s) NON CHARGE(S) - le verdict peut etre incomplet : ' + $first
            }
        }
        # closure classes generated by the compiler ("+<>c") are listed by ASP._Page_* too: skipped
        $pages = @($types | Where-Object { $_.FullName -like 'ASP._Page_*' -and $_.FullName -notlike '*+<*' })
        $lines += '      types charges : ' + @($types).Count + ' | classes de page ASP._Page_* : ' + $pages.Count
        foreach ($t in $pages) {
            if ($pageFilter -and $t.FullName -notlike $pageFilter) { continue }
            $script:Seen++
            $m = $t.GetMethod('Execute', [System.Reflection.BindingFlags]'Instance,Public,NonPublic,DeclaredOnly')
            if ($null -eq $m) { $script:Unmeasured++; $lines += '        ' + $t.FullName + ' : Execute NON MESUREE (non declaree sur la classe)'; continue }
            try {
                $body = $m.GetMethodBody()
                if ($null -eq $body) { $script:Bodyless++; $lines += '        ' + $t.FullName + ' : Execute SANS CORPS  << empreinte du compilateur integre (C# 5)' }
                else { $script:WithBody++; $lines += '        ' + $t.FullName + ' : Execute avec corps (' + $body.GetILAsByteArray().Length + ' octets de IL)' }
            } catch { $script:Unmeasured++; $lines += '        ' + $t.FullName + ' : Execute NON MESUREE : ' + $_.Exception.Message }
        }
    } catch {
        $lines += '      lot ILLISIBLE : ' + $_.Exception.Message
    }
    return $lines
}

if ($PSVersionTable.PSEdition -ne 'Desktop') {
    '   SECTION D SAUTEE : le chargement en lecture seule exige Windows PowerShell 5.1 (ici : ' + $PSVersionTable.PSEdition + ')'
} else {
    [System.AppDomain]::CurrentDomain.add_ReflectionOnlyAssemblyResolve($script:Resolver)
    try {
        foreach ($cr in $CacheRoots) {
            if (-not (Test-Path -LiteralPath $cr)) { '   racine de cache absente : ' + $cr; continue }
            $allDll = @(Get-ChildItem -LiteralPath $cr -Recurse -File -Filter 'App_Web_*.dll' -ErrorAction SilentlyContinue)
            $markers = @(Get-ChildItem -LiteralPath $cr -Recurse -File -Filter '*.compiled' -ErrorAction SilentlyContinue)
            if ($allDll.Count -eq 0 -and $markers.Count -eq 0) { '   cache vide ou absent : ' + $cr; continue }
            '   cache : ' + $cr
            '   assemblages de code en cache (App_Web_*.dll) : ' + $allDll.Count + ' | marqueurs .compiled : ' + $markers.Count
            # the markers are FLAT in the cache directory of the application, with a lower-cased
            # file name: the view is in the virtualPath of their content, not in their path.
            $serving = @{}
            foreach ($m in $markers) {
                $vp = ''
                try {
                    [xml]$x = [System.IO.File]::ReadAllText($m.FullName)
                    $vp = $x.preserve.virtualPath
                    if ($vp -like '*Glossary3*') { $serving[$vp] = $x.preserve.assembly }
                } catch { }
            }
            '   vues Glossary3 servies par un lot compile (marqueurs) : ' + $serving.Count
            foreach ($vp in ($serving.Keys | Sort-Object)) { '      ' + $vp + ' -> ' + $serving[$vp] }
            # batches to describe: those serving a Glossary3 view (marker), and those carrying a
            # Glossary3 page class (the single-file fallback of a failed batch has no marker)
            $candidates = @{}
            $loaderMessages = @{}
            foreach ($a in $serving.Values) { $candidates[[string]$a] = $true }
            $byMarker = $candidates.Count
            $unread = 0
            $unloadedTypes = 0
            # the local counters carry a different name from the script-scope accumulators: at the
            # top level of a script $x and $script:x are the SAME variable, so "$script:ByLoader
            # += $byLoader" would count every discovery twice (measured : S2 = 1 in section D,
            # S2 = 2 in the A3 line).
            $byLoaderCount = 0
            $bySourceCount = 0
            foreach ($d in $allDll) {
                $a = [System.IO.Path]::GetFileNameWithoutExtension($d.Name)
                if ($candidates.ContainsKey($a)) { continue }
                $types = @()
                $loaderMsg = ''
                $unnamed = 0
                try {
                    $script:ProbeDirs = @((Join-Path $Root 'bin'), $d.DirectoryName, $fxDir)
                    $asm = [System.Reflection.Assembly]::ReflectionOnlyLoadFrom($d.FullName)
                    try { $types = $asm.GetTypes() }
                    catch [System.Reflection.ReflectionTypeLoadException] {
                        $types = @($_.Exception.Types | Where-Object { $_ -ne $null })
                        $unnamed = @($_.Exception.Types | Where-Object { $_ -eq $null }).Count
                        # S2 : the loader names the type it could not load. Keeping only the
                        # non-null types (as the first version did) erased exactly the page
                        # class that fails, and the batch was never a candidate.
                        $loaderMsg = Get-LoaderGlossaryMessage $_.Exception
                    }
                } catch { $unread++ }
                $isGlossary = @($types | Where-Object { $_.FullName -like 'ASP._Page_*Glossary3*' -and $_.FullName -notlike '*+<*' }).Count -gt 0
                if (-not $isGlossary -and $loaderMsg) {
                    $isGlossary = $true
                    $byLoaderCount++
                    $loaderMessages[$a] = $loaderMsg
                }
                if (-not $isGlossary -and $unnamed -gt 0 -and (Test-GeneratedSourceGlossary $d.DirectoryName $a)) {
                    $isGlossary = $true
                    $bySourceCount++
                }
                if ($unnamed -gt 0 -and -not $isGlossary) { $unloadedTypes += $unnamed }
                if ($isGlossary) { $candidates[$a] = $true }
            }
            '   assemblages examines : ' + $allDll.Count + ' | lots porteurs de Glossary3 : ' + $candidates.Count + ' | illisibles : ' + $unread
            '      retenus par un marqueur .compiled (M) : ' + $byMarker + ' | decouverts par un type charge (S1) : ' + ($candidates.Count - $byMarker - $byLoaderCount - $bySourceCount) + ' | par le message du chargeur (S2) : ' + $byLoaderCount + ' | par la source generee (S3) : ' + $bySourceCount
            $script:ByLoader += $byLoaderCount; $script:BySource += $bySourceCount
            $script:GlossaryLots += $candidates.Count
            if ($unread -gt 0) { '      ATTENTION : ' + $unread + ' assemblage(s) illisible(s) - NON MESURE, un lot mal compile peut etre parmi eux'; $script:Unmeasured += $unread }
            if ($unloadedTypes -gt 0) { '      ATTENTION : ' + $unloadedTypes + ' type(s) non charge(s) sans nom exploitable, dans des lots hors Glossary3 - NON MESURE' }
            # Lots of one family (same name without its random suffix) are detailed only up to
            # -MaxLotsPerFamily, but ALL of them are measured: a failed batch leaves one assembly
            # per request (465 on the production), and the verdict has to count every one.
            $families = @{}
            foreach ($a in $candidates.Keys) {
                $i = $a.LastIndexOf('.')
                if ($i -gt 0) { $fam = $a.Substring(0, $i) } else { $fam = $a }
                if (-not $families.ContainsKey($fam)) { $families[$fam] = @() }
                $families[$fam] += $a
            }
            foreach ($fam in ($families.Keys | Sort-Object)) {
                $members = @($families[$fam] | Sort-Object)
                $famDll = @($allDll | Where-Object { $members -contains [System.IO.Path]::GetFileNameWithoutExtension($_.Name) } | Sort-Object LastWriteTimeUtc)
                $famBytes = 0
                foreach ($fd in $famDll) { $famBytes += $fd.Length }
                '      === famille ' + $fam + ' : ' + $members.Count + ' lot(s)' + $(if ($famDll.Count -gt 0) { ' | ' + $famBytes + ' o | du ' + $famDll[0].LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') + 'Z au ' + $famDll[$famDll.Count - 1].LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') + 'Z' } else { '' }) + ' ==='
                $shown = 0
                $undetailed = 0
                foreach ($a in $members) {
                    $dlls = @($allDll | Where-Object { [System.IO.Path]::GetFileNameWithoutExtension($_.Name) -eq $a })
                    if ($dlls.Count -eq 0) {
                        '      --- lot ' + $a + ' : AUCUNE DLL en cache (marqueur sans assemblage : compilation en echec ou cache purge) ---'
                        $script:Unmeasured++
                        continue
                    }
                    $detail = ($shown -lt $MaxLotsPerFamily)
                    if (-not $detail) { $undetailed++ }
                    foreach ($d in $dlls) {
                        $bd = $d.DirectoryName
                        $desc = @(Get-BatchDescription $d.FullName @((Join-Path $Root 'bin'), $bd, $fxDir) '*Glossary3*')
                        if (-not $detail) { continue }
                        $shown++
                        '      --- lot ' + $a + ' (' + $bd + ') ---'
                        $desc | ForEach-Object { $_ }
                        if ($loaderMessages.ContainsKey($a)) { '      decouvert par le message du chargeur (S2)' }
                    foreach ($f in @(Get-ChildItem -LiteralPath $bd -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -like ($a + '.*') } | Sort-Object Name)) {
                        '      artefact : ' + $f.Name + ' | ' + $f.Length + ' o | ' + $f.LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') + 'Z'
                        if ($f.Extension -eq '.cmdline') {
                            $cmd = ''
                            try { $cmd = @([System.IO.File]::ReadAllText($f.FullName) -split "`r?`n" | Where-Object { $_.Trim() } | Select-Object -First 1) } catch { }
                            if ($cmd.Count -gt 0) { $c = $cmd[0].Trim(); '         commande conservee : ' + $c.Substring(0, [Math]::Min(170, $c.Length)) }
                        }
                        if ($f.Extension -eq '.err') {
                            $errLines = @()
                            try { $errLines = @([System.IO.File]::ReadAllLines($f.FullName) | Where-Object { $_ -match 'error CS\d+' }) } catch { }
                            '         erreurs de compilation conservees : ' + $errLines.Count
                            $errLines | Select-Object -First 8 | ForEach-Object { '            ' + $_.Trim() }
                            if ($errLines.Count -gt 0) { $errState = 'ERREURS CS CONSERVEES (' + $errLines.Count + ' lignes)' }
                        }
                    }
                }
                }
                if ($undetailed -gt 0) { '      ... ' + $undetailed + ' lot(s) de cette famille mesure(s) mais non detaille(s) (-MaxLotsPerFamily ' + $MaxLotsPerFamily + ')' }
            }
            '   -- fichiers .err du cache mentionnant Glossary3 --'
            $errs = @(Get-ChildItem -LiteralPath $cr -Recurse -File -Filter '*.err' -ErrorAction SilentlyContinue)
            $hits = 0
            foreach ($e in $errs) {
                $txt = ''
                try { $txt = [System.IO.File]::ReadAllText($e.FullName) } catch { }
                if ($txt -match 'Glossary3') {
                    $hits++
                    '      ' + $e.FullName + ' | ' + $e.Length + ' o | ' + $e.LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') + 'Z'
                    ($txt -split "`r?`n") | Where-Object { $_ -match 'error CS\d+' } | Select-Object -First 8 | ForEach-Object { '         ' + $_.Trim() }
                    $errState = 'ERREURS CS CONSERVEES (' + $hits + ' fichier(s) .err)'
                }
            }
            if ($hits -eq 0) { '      aucun (' + $errs.Count + ' fichiers .err dans le cache)' }
        }
    } finally {
        [System.AppDomain]::CurrentDomain.remove_ReflectionOnlyAssemblyResolve($script:Resolver)
    }
    if ($script:Seen -eq 0 -and $script:Unmeasured -eq 0) { $batchState = 'AUCUN LOT GLOSSARY3 EN CACHE' }
    elseif ($script:Bodyless -gt 0) { $batchState = 'EXECUTE SANS CORPS sur ' + $script:Bodyless + ' classe(s) de page sur ' + $script:Seen + ' mesuree(s)  << le corps de la methode Execute est absent (RVA 0)' }
    elseif ($script:Unmeasured -gt 0) { $batchState = 'PARTIELLEMENT MESURE (' + $script:WithBody + ' classe(s) avec corps, ' + $script:Unmeasured + ' non mesuree(s))' }
    else { $batchState = 'LOT COMPILE AVEC CORPS (' + $script:WithBody + '/' + $script:Seen + ' classe(s) de page)' }
}

if ($ProbeDll) {
    # The probe is a COMFORT, never a condition of the verdict : whatever it does (absent path,
    # directory instead of a file, invalid characters, assembly that cannot be read), the section E
    # below must still be printed - the probe used to be able to swallow the whole verdict A3.
    try {
        '== D-bis. sonde directe sur un lot : ' + $ProbeDll + ' =='
        if (Test-Path -LiteralPath $ProbeDll -PathType Container) { '   REFUSE : -ProbeDll doit nommer un FICHIER .dll, pas un repertoire : ' + $ProbeDll }
        elseif (-not (Test-Path -LiteralPath $ProbeDll -PathType Leaf)) { '   DLL absente : ' + $ProbeDll }
        elseif ($PSVersionTable.PSEdition -ne 'Desktop') { '   SONDE SAUTEE : Windows PowerShell 5.1 requis' }
        else {
            # the counters of the probe are reset: the verdict of A3 was computed before (section D)
            $script:Seen = 0; $script:WithBody = 0; $script:Bodyless = 0; $script:Unmeasured = 0
            [System.AppDomain]::CurrentDomain.add_ReflectionOnlyAssemblyResolve($script:Resolver)
            try { (Get-BatchDescription $ProbeDll @((Join-Path $Root 'bin'), (Split-Path -Parent $ProbeDll), $fxDir) '') | ForEach-Object { $_ } }
            finally { [System.AppDomain]::CurrentDomain.remove_ReflectionOnlyAssemblyResolve($script:Resolver) }
        }
    } catch {
        '   SONDE ECHOUEE : ' + $_.Exception.GetType().Name + ' : ' + $_.Exception.Message
        '   (le verdict A3 ci-dessous ne depend pas de cette sonde)'
    }
}

# ---------------------------------------------------------------- E. lecture
'== E. lecture =='
'   A1 compilateur C# declare par le web.config servi : ' + $codedomState
'   A2 chaine Roslyn sur le disque : ' + $roslynState + ' | fichiers de chaine bin\ differents de la preprod : ' + $chainDiff
'   A3 lot Glossary3 en cache : ' + $batchState + ' | lots porteurs de Glossary3 : ' + $script:GlossaryLots + ' | decouverts par le message du chargeur (S2) : ' + $script:ByLoader + ' | par la source generee (S3) : ' + $script:BySource
'   A4 erreurs de compilation conservees : ' + $errState
'   A5 gabarits Glossary3 identiques a la preprod : ' + $templatesOk + '/' + $templateRef.Count
if ($codedomState -eq 'ABSENT' -or $codedomState -eq 'INBOX_CSHARP') {
    '   -> le remede R1 s applique : inserer le noeud <system.codedom> Roslyn (2398-remede-codedom.ps1, dry-run par defaut)'
} elseif ($codedomState -eq 'ROSLYN') {
    '   -> le web.config declare deja Roslyn : R1 ne s applique pas ; le tableau de decision du document 2398 prend le relais'
} else {
    '   -> cas non couvert par ce script : remonter a ai-01 avant toute ecriture'
}
'fin ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z'
exit 0
