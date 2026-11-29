<#
.SYNOPSIS
  #2398 - self-test of the compilation control: a batch whose page class CANNOT be loaded must be
  seen, and the verdict "Execute without body" must be read from the loader itself.

.DESCRIPTION
  The control (2398-controle-compilation.ps1) was blind to the very batch that fails in production:
  its discovery loop kept only the types that load, and the type of a bodyless page class is the
  null entry of the loader's list - the batch was therefore never a candidate, and the control
  answered "no Glossary3 batch in the cache" while 465 failing batches existed (issue #2398, review
  of PR #2427).

  This self-test builds a FICTIVE cache out of the real artefacts of the offline reproduction
  (2398-reproduction-hors-ligne.ps1):
    - one healthy batch (compiled by Roslyn) served by a .compiled marker ;
    - N failing batches (compiled by the in-box C# 5 compiler), one per request, with DISTINCT
      identities and NO marker - the production case.
  It then checks that:
    C1 the control names the failing batches and reads "Execute SANS CORPS" in them ;
    C2 the number of batches discovered through the loader message (S2) is N, and the two places
       that print it agree (section D and the A3 line) ;
    C3 no batch is "illisible" (an unreadable batch is a hole, not a verdict) ;
    C4 the verdict of A3 is "EXECUTE SANS CORPS" ;
    C5 the healthy batch still reads "Execute avec corps" (the fix does not break the healthy arm) ;
    C6 MUTANT: the discovery rule of the previous version, replayed on the same cache, finds ZERO
       failing batch - the test has teeth: it would have failed before the fix ;
    C7 INVERSE CONTROL: the loader-message pattern matches the English wording ("no RVA") and does
       not match a message naming another type;
    C8 the security descriptor of a written file: [System.IO.File]::Replace loses the rights of a
       target that inherits them (measured on the production the 2026-11-29), and the module that
       puts them back (2398-acl-preserve.ps1) really puts them back - the bench is
       2398-acl-autotest.ps1, which needs no webroot and is run as a child process.

  Writes ONLY under -Out, which must not exist. Nothing is loaded for execution; the failing
  assemblies are read in reflection-only mode. Windows PowerShell 5.1 required (reflection-only).

.PARAMETER Root
  The webroot that holds web.config and bin\ (default: the DNNPlatform of this repository).

.PARAMETER Out
  Scratch directory of the test. Created by the script; it must not exist.

.PARAMETER Copies
  Number of failing batches to build. Default: 4.

.PARAMETER BatchDir
  The directory of the compiled batch in the ASP.NET cache that holds the generated sources of the
  Glossary3 views. Default: discovered in the cache of the framework.

.PARAMETER Fx
  The 64-bit framework directory. Default: %WINDIR%\Microsoft.NET\Framework64\v4.0.30319.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2398-controle-autotest.ps1 -Out D:\scratch\2398-autotest
#>
param(
    [string]$Root = '',
    [Parameter(Mandatory = $true)][string]$Out,
    [int]$Copies = 4,
    [string]$BatchDir = '',
    [string]$Fx = ''
)

$ErrorActionPreference = 'Stop'
$script:Fail = 0
$script:Pass = 0
trap {
    ''
    'ARRET INATTENDU (1) : ' + $_.Exception.GetType().Name + ' : ' + $_.Exception.Message
    if ($_.Exception.InnerException) { '   cause : ' + $_.Exception.InnerException.GetType().Name + ' : ' + $_.Exception.InnerException.Message }
    '   ligne ' + $_.InvocationInfo.ScriptLineNumber + ' | ' + ($_.InvocationInfo.Line.Trim() -replace '\s+', ' ')
    '=> rien n a ete ecrit hors de ' + $Out
    exit 1
}

function Check([string]$name, [bool]$ok, [string]$detail) {
    if ($ok) { $script:Pass++; '   OK   ' + $name + $(if ($detail) { ' | ' + $detail } else { '' }) }
    else { $script:Fail++; '   ECHEC ' + $name + $(if ($detail) { ' | ' + $detail } else { '' }) }
}

'horloge ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion
if ($PSVersionTable.PSEdition -ne 'Desktop') {
    'REFUSE (2) : le chargement en lecture seule exige Windows PowerShell 5.1 (ici : ' + $PSVersionTable.PSEdition + ')'
    exit 2
}
if (-not $Fx) { $Fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319' }
$Fx = $Fx.TrimEnd('\')
if (-not $Root) {
    # the webroot must hold bin\roslyn (the reproduction copies it) : a git worktree of this
    # repository has no bin\ (it is not tracked), so the main clone is searched first.
    $repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
    $cands = @()
    if ($env:ARGUMENTUM_WEBROOT) { $cands += $env:ARGUMENTUM_WEBROOT }
    $parent = $repo
    while ($parent -and (Split-Path -Leaf $parent) -ne '.tmp') { $parent = Split-Path -Parent $parent }
    if ($parent) { $cands += (Join-Path (Split-Path -Parent $parent) 'DNNPlatform') }
    $cands += (Join-Path $repo 'DNNPlatform')
    $cands += 'D:\Dev\Argumentum\DNNPlatform'
    foreach ($c in $cands) {
        if (Test-Path -LiteralPath (Join-Path $c 'bin\roslyn\csc.exe') -PathType Leaf) { $Root = $c; break }
    }
    if (-not $Root) {
        'REFUSE (2) : aucun webroot avec bin\roslyn trouve (candidats : ' + ($cands -join ' | ') + ')'
        '   donner -Root explicitement, ou poser ARGUMENTUM_WEBROOT.'
        exit 2
    }
}
$Root = (Resolve-Path -LiteralPath $Root).ProviderPath.TrimEnd('\')
$Out = [System.IO.Path]::GetFullPath($Out).TrimEnd('\')
if (Test-Path -LiteralPath $Out) { 'REFUSE (2) : le dossier de sortie existe deja (aucun nettoyage automatique) : ' + $Out; exit 2 }
foreach ($forbidden in @($Root, $Fx)) {
    if ($Out -ieq $forbidden -or $Out.StartsWith($forbidden + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
        'REFUSE (2) : -Out est dans un dossier qui ne doit pas recevoir d ecriture : ' + $forbidden
        exit 2
    }
}
$Control = Join-Path $PSScriptRoot '2398-controle-compilation.ps1'
$ReproScript = Join-Path $PSScriptRoot '2398-reproduction-hors-ligne.ps1'
foreach ($f in @($Control, $ReproScript)) {
    if (-not (Test-Path -LiteralPath $f -PathType Leaf)) { 'REFUSE (2) : script absent : ' + $f; exit 2 }
}

# ---------------------------------------------------------------- the batch of the cache
$mainClass = '_Page_Portals_1_2sxc_Glossary3_bs5__Glossary_cshtml'
if (-not $BatchDir) {
    'recherche du lot compile de Glossary3 dans le cache du cadre...'
    foreach ($w in @('Framework64', 'Framework')) {
        $cache = Join-Path $env:WINDIR ('Microsoft.NET\' + $w + '\v4.0.30319\Temporary ASP.NET Files')
        if (-not (Test-Path -LiteralPath $cache)) { continue }
        foreach ($d in @(Get-ChildItem -LiteralPath $cache -Recurse -Directory -ErrorAction SilentlyContinue)) {
            $hit = $false
            foreach ($f in @(Get-ChildItem -LiteralPath $d.FullName -File -Filter 'App_Web_*.cs' -ErrorAction SilentlyContinue)) {
                try { if ([System.IO.File]::ReadAllText($f.FullName).Contains($mainClass)) { $hit = $true; break } } catch { }
            }
            if ($hit) { $BatchDir = $d.FullName; break }
        }
        if ($BatchDir) { break }
    }
    if (-not $BatchDir) {
        'REFUSE (2) : aucun lot compile de Glossary3 dans le cache du cadre.'
        '   La source generee des vues n est plus en cache : il faut un lot actif (preprod ou prod).'
        exit 2
    }
}
$BatchDir = (Resolve-Path -LiteralPath $BatchDir).ProviderPath.TrimEnd('\')
'webroot : ' + $Root
'lot des sources : ' + $BatchDir
'sortie : ' + $Out

# ---------------------------------------------------------------- the offline reproduction
$repro = Join-Path $Out 'repro'
$o = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $ReproScript -Root $Root -BatchDir $BatchDir -Out $repro 2>&1 | Out-String -Stream
$rcRepro = $LASTEXITCODE
if ($rcRepro -ne 0) {
    'REFUSE (2) : la reproduction hors ligne a echoue (rc=' + $rcRepro + ')'
    $o | Select-Object -Last 20 | ForEach-Object { '   ' + $_ }
    exit 2
}
$healthySrc = Join-Path $repro 'out\R-complet.dll'
$bodylessSrc = Join-Path $repro 'out\C-principale.dll'
$bodylessRsp = Join-Path $repro 'C-principale.rsp'
foreach ($f in @($healthySrc, $bodylessSrc, $bodylessRsp)) {
    if (-not (Test-Path -LiteralPath $f -PathType Leaf)) { 'REFUSE (2) : artefact de la reproduction absent : ' + $f; exit 2 }
}

# ---------------------------------------------------------------- the fictitious cache
$cacheDir = Join-Path $Out 'cache\root\aaaa\11111111'
New-Item -ItemType Directory -Path $cacheDir -Force | Out-Null
$healthy = 'App_Web_autotest_avec_corps'
Copy-Item -LiteralPath $healthySrc -Destination (Join-Path $cacheDir ($healthy + '.dll'))
$marker = '<?xml version="1.0" encoding="utf-8"?>' + "`r`n" +
'<preserve asp="false" ext="cshtml" virtualPath="/Portals/1/2sxc/Glossary3/bs5/_Glossary.cshtml" assembly="' + $healthy + '" hash="00000001" />'
[System.IO.File]::WriteAllText((Join-Path $cacheDir 'Portals.1.2sxc.Glossary3.bs5._Glossary.cshtml.00000001.compiled'), $marker, (New-Object System.Text.UTF8Encoding($false)))
$native = Join-Path $Fx 'csc.exe'
$rspText = [System.IO.File]::ReadAllText($bodylessRsp)
$bodyless = @()
for ($i = 0; $i -lt $Copies; $i++) {
    $name = 'App_Web_autotest_sans_corps.' + ('{0:x8}' -f (0x11110000 + $i))
    $target = Join-Path $cacheDir ($name + '.dll')
    $rsp = [regex]::Replace($rspText, '(?m)^/out:"[^\r\n]*"\r?$', ('/out:"' + $target + '"'))
    $rspFile = Join-Path $cacheDir ($name + '.rsp')
    [System.IO.File]::WriteAllText($rspFile, $rsp, (New-Object System.Text.UTF8Encoding($true)))
    & $native ('@' + $rspFile) 2>&1 | Out-Null
    if (Test-Path -LiteralPath $target -PathType Leaf) { $bodyless += $name }
}
Check 'lot sans corps construit' ($bodyless.Count -eq $Copies) ('' + $bodyless.Count + '/' + $Copies + ' compiles par le compilateur integre')
if ($bodyless.Count -eq 0) { 'ARRET : aucun lot sans corps produit - le test ne peut rien prouver'; exit 2 }

# ---------------------------------------------------------------- the control under test
# NOT $out : the parameter $Out is a [string], and PowerShell ignores the case of the variable
# names - assigning the captured lines to $out would convert the array into ONE string.
$controlOut = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $Control -Root $Root -CacheRoots $Out 2>&1 | Out-String -Stream
$rcControl = $LASTEXITCODE
$controlOut | ForEach-Object { $_ }
'--- fin de la sortie du controle (rc=' + $rcControl + ') ---'

# the section D counters (the A3 line repeats them : both places must agree)
$s2D = -1
$s2A3 = -1
$illisible = -1
$a3 = ''
foreach ($l in $controlOut) {
    if ($l -match 'par le message du chargeur \(S2\) : (\d+)') { $s2D = [int]$Matches[1] }
    if ($l -match 'illisibles : (\d+)') { $illisible = [int]$Matches[1] }
    if ($l -match '^\s+A3 ') { $a3 = $l; if ($l -match 'chargeur \(S2\) : (\d+)') { $s2A3 = [int]$Matches[1] } }
}
$bodylessVerdicts = @($controlOut | Where-Object { $_ -match 'Execute SANS CORPS \(verdict lu dans l exception de chargement\)' }).Count
$withBody = @($controlOut | Where-Object { $_ -match 'Execute avec corps \(' }).Count

Check 'C1 le lot qui echoue est vu' ($bodylessVerdicts -gt 0) ('' + $bodylessVerdicts + ' lot(s) avec Execute SANS CORPS lu dans l exception du chargeur')
Check 'C2a S2 = nombre de lots sans corps' ($s2D -eq $bodyless.Count) ('S2 = ' + $s2D + ' (attendu ' + $bodyless.Count + ')')
Check 'C2b les deux compteurs concordent' ($s2D -eq $s2A3) ('section D = ' + $s2D + ' | A3 = ' + $s2A3)
Check 'C3 aucun lot illisible' ($illisible -eq 0) ('illisibles = ' + $illisible)
Check 'C4 verdict A3 = EXECUTE SANS CORPS' ($a3 -match 'EXECUTE SANS CORPS') ('A3 : ' + $a3.Trim())
Check 'C5 le lot sain reste lu avec corps' ($withBody -gt 0) ('' + $withBody + ' classe(s) de page avec corps')

# ---------------------------------------------------------------- C6 : the mutant
# the discovery rule of the previous version, replayed on the same cache : it kept only the types
# that load, and the type of a bodyless page class is exactly the null entry - so the failing
# batches were never candidates.
$script:ProbeDirs = @()
$resolver = [System.ResolveEventHandler] {
    param($source, $resolveArgs)
    $short = ($resolveArgs.Name -split ',')[0]
    foreach ($d in $script:ProbeDirs) {
        $p = Join-Path $d ($short + '.dll')
        if ([System.IO.File]::Exists($p)) { try { return [System.Reflection.Assembly]::ReflectionOnlyLoadFrom($p) } catch { } }
    }
    try { return [System.Reflection.Assembly]::ReflectionOnlyLoad($resolveArgs.Name) } catch { }
    try { return [System.Reflection.Assembly]::ReflectionOnlyLoaded($resolveArgs.Name) } catch { }
    return $null
}
[System.AppDomain]::CurrentDomain.add_ReflectionOnlyAssemblyResolve($resolver)
$mutantFound = 0
$newFound = 0
try {
    foreach ($d in @(Get-ChildItem -LiteralPath $cacheDir -File -Filter 'App_Web_*.dll')) {
        # only the failing lots are of interest here : the healthy one is seen by both rules
        if ($bodyless -notcontains [System.IO.Path]::GetFileNameWithoutExtension($d.Name)) { continue }
        $script:ProbeDirs = @((Join-Path $Root 'bin'), $d.DirectoryName, $Fx)
        $types = @()
        $loaderMsg = ''
        try {
            $asm = [System.Reflection.Assembly]::ReflectionOnlyLoadFrom($d.FullName)
            try { $types = $asm.GetTypes() }
            catch [System.Reflection.ReflectionTypeLoadException] {
                # OLD rule : only the types that load
                $types = @($_.Exception.Types | Where-Object { $_ -ne $null })
                foreach ($le in @($_.Exception.LoaderExceptions)) {
                    if ($le -and $le.Message -match 'ASP\._Page_\S*Glossary3') { $loaderMsg = $le.Message; break }
                }
            }
        } catch { }
        $old = @($types | Where-Object { $_.FullName -like 'ASP._Page_*Glossary3*' -and $_.FullName -notlike '*+<*' }).Count -gt 0
        if ($old) { $mutantFound++ }
        # NEW rule : the loader message names the page class that cannot be loaded
        if ($old -or ($loaderMsg -ne '')) { $newFound++ }
    }
} finally {
    [System.AppDomain]::CurrentDomain.remove_ReflectionOnlyAssemblyResolve($resolver)
}
Check 'C6 le mutant (ancienne regle) ne voit aucun lot qui echoue' ($mutantFound -eq 0) ('ancienne regle : ' + $mutantFound + ' lot(s) sur ' + $bodyless.Count + ' | regle actuelle : ' + $newFound + ' lot(s)')
Check 'C6b la regle actuelle voit les lots qui echouent' ($newFound -eq $bodyless.Count) ('regle actuelle : ' + $newFound + ' lot(s) sur ' + $bodyless.Count)

# ---------------------------------------------------------------- C7 : inverse control
$pattern = 'ASP\._Page_\S*Glossary3'
$known = "Impossible de charger le type 'ASP._Page_Portals_1_2sxc_Glossary3_bs5__Glossary_cshtml' a partir de l assembly, car la methode 'Execute' has no implementation (no RVA)."
$other = "Impossible de charger le type 'ASP._Page_Portals_1_2sxc_Autre_cshtml' a partir de l assembly, car la methode 'Execute' has no implementation (no RVA)."
Check 'C7a controle inverse : le motif voit le cas connu' ($known -match $pattern) 'message anglais (no RVA)'
Check 'C7b controle inverse : le motif ne voit pas un autre type' (-not ($other -match $pattern)) 'message qui nomme une autre vue'

# ---------------------------------------------------------------- C8 : the security descriptor of a written file
# web2 (review of PR #2427, 2026-11-29) : [System.IO.File]::Replace does NOT keep the rights of a
# target that inherits them - on the production the served web.config went from 6 entries of rights
# to 4, with no entry of the application pool. The remedy now captures the descriptor before the
# write and puts it back. The bench below proves it, and needs no webroot : it can be run anywhere.
$aclBench = Join-Path $PSScriptRoot '2398-acl-autotest.ps1'
if (-not (Test-Path -LiteralPath $aclBench -PathType Leaf)) {
    '   ECHEC C8 : banc du descripteur absent : ' + $aclBench
    $script:Fail++
} else {
    $aclLines = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $aclBench -Out (Join-Path $Out 'acl-bench') 2>&1 | Out-String -Stream
    $rcAcl = $LASTEXITCODE
    $aclPass = 0
    $aclFail = 0
    foreach ($l in $aclLines) {
        if ($l -match '^\s+OK\s') { $aclPass++ }
        elseif ($l -match '^\s+ECHEC\s') { $aclFail++ }
    }
    $aclLines | Where-Object { $_ -match '^\s+(OK|ECHEC|NON MESURE)' } | ForEach-Object { '   C8 ' + $_ }
    Check 'C8 le banc du descripteur de securite aboutit (File.Replace perd les droits, le remede les retablit)' ($rcAcl -eq 0 -and $aclFail -eq 0 -and $aclPass -ge 10) ('rc=' + $rcAcl + ' | controles du banc : ' + $aclPass + ' verts, ' + $aclFail + ' rouges')
    $script:Pass += $aclPass
    $script:Fail += $aclFail
}

''
'== resume =='
'   controles passes : ' + $script:Pass + ' | echecs : ' + $script:Fail
if ($script:Fail -gt 0) { 'ECHEC : le controle ne tient pas ses promesses'; exit 1 }
'OK : le lot qui echoue est detecte, compte et qualifie'
exit 0
