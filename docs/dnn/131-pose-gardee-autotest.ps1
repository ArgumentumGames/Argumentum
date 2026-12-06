<#
.SYNOPSIS
  #131 - self-test of 131-pose-gardee.ps1 on a DISPOSABLE fixture root (never a served file).

.DESCRIPTION
  Every case builds a fictitious root (bin\DotNetNuke.dll + a fictitious web.config carrying the fake
  secret marker SYNTHETIC-SECRET-MARKER), runs the launcher through Windows PowerShell 5.1, and
  checks the exit code, the content of the file and the backups.

  T1  -SaveReference writes a reference; a second save is identical (the dry run is deterministic
      apart from its clock line)
  T2  the reference announces a result different from the original, with a size
  T3  without -Apply: the gates pass, nothing is written
  T4  -Apply out of the window (fixed clock 00:47): REFUSE (10), nothing written, no backup
  T4b the boundaries of the window: 00:59 and 05:50 refused (10); 01:00 and 05:49 pass gate 0 and
      stop at the next refusal (11, wrong tool fingerprint), still without writing
  T5  -Apply with the real clock: refused when the wall clock is outside the window
  T6  -Apply with another tool fingerprint: REFUSE (11), nothing written
  T7  -Apply with another pin, sha then size: REFUSE (12), nothing written
  T8  -Apply with a reference altered in one character: REFUSE (13), nothing written
  T9  -Apply with another announced result: REFUSE (13), nothing written
  T10 -Apply on the fixture: EFFECTUE, the written bytes are exactly the expected ones (built here,
      independently), one backup identical to the original, rights unchanged
  T11 a second -Apply: REFUSE (12) - the pin moved; nothing written, no second backup
  T12 the verdict branches, through a test double (the real tool in dry-run, scripted in -Apply):
      no write + exit 1 -> NON POSE (4) ; garbage written -> ANOMALIE (5) ; backup removed ->
      EFFECTUE with ATTENTION (3) ; the tool exiting 7 after a valid write -> EFFECTUE + ATTENTION (3)
  T13 MUTANT 1 (gate 0 neutralised): the out-of-window case no longer refuses - T4's criterion falls
  T14 MUTANT 2 (gates 2 AND 4 neutralised: the same pin is read before and after the dry run, so
      neutralising gate 2 alone still refuses at gate 4 - defence in depth, observed): the wrong-pin
      case writes; its backup is then judged against the caller's wrong pin, so the write is reported
      with ATTENTION (3), never as a silent EFFECTUE - T7's criterion falls
  T15 MUTANT 3 (gate 3 comparison neutralised): the altered-reference case writes - T8's criterion falls
  T16 MUTANT 4 (gate 3 pin of the announced result neutralised): the wrong-result case WRITES the
      result; the verdict then says ANOMALIE under the caller's wrong pin - T9's criterion falls
  T19 the rights move DURING the dry run (the double adds one ACE after the tool has printed):
      REFUSE (14), nothing written, no backup
  T20 only a CONTROL FLAG moves during the dry run (the double re-applies the inheritance: AI
      appears, the rules do not move): the gates pass, the write is done, the rights are judged
      identical - this is the case ai-01 met on 2026-12-06
  T21 the rights move AFTER a valid write: EFFECTUE with ATTENTION (3), the content is the result
  T22 MUTANT 5 (the rights refusal of gate 4 neutralised -- ai-01's K3, which survived the bench of
      the first version): the rights-moved case WRITES - T19's criterion falls
  T23 MUTANT 6 (the rights comparison of the verdict neutralised): the rights-moved-after-write case
      is reported EFFECTUE without ATTENTION - T21's criterion falls
  T17 the fake secret marker is printed by NO run

  The rights are those of the tool (2398-acl-preserve.ps1, dot-sourced here): owner, group,
  inheritance flag, sorted rules. The SDDL control flags (AI, AR) are not rights. ai-01 measured on
  2026-12-06 that a file whose DACL does not carry AI gets it with the write, the ACEs and the
  owner being identical: a bench comparing the raw SDDL then fails on such a seat and passes on
  another. So the bench builds its fixture root in a zone whose files do NOT carry AI when the seat
  has one (-Out first, then the temporary directory of the session), and says which one it took.

  Windows PowerShell 5.1. Writes ONLY under -Out, which must not exist -- and, when -Out gives its
  files the AI flag, ONE disposable fixture root under the temporary directory of the session.

  With -SkipMutants the internal mutants are not played, and a NOTE says so: the bench is then used to
  judge an externally mutated copy of the launcher (see .PARAMETER SkipMutants).

.PARAMETER Launcher
  The launcher under test. Default: 131-pose-gardee.ps1 of this directory.

.PARAMETER SkipMutants
  Do not play the internal mutants (T13-T16, T22, T23). Meant for an EXTERNALLY mutated copy given
  through -Launcher: the internal mutants anchor on lines that such a mutation may have removed, and
  their absence must not abort the run. The mutated launcher is then judged on the other cases alone.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\131-pose-gardee-autotest.ps1 -Out D:\scratch\pose-gardee
#>
param(
    [string]$Launcher = '',
    [Parameter(Mandatory = $true)][string]$Out,
    [switch]$SkipMutants
)

$ErrorActionPreference = 'Stop'
if (-not $Launcher) { $Launcher = Join-Path $PSScriptRoot '131-pose-gardee.ps1' }
$Launcher = (Resolve-Path -LiteralPath $Launcher).ProviderPath
$Out = [System.IO.Path]::GetFullPath($Out)
if (Test-Path -LiteralPath $Out) { 'RESULT|FAIL|out-exists|' + $Out; exit 1 }
New-Item -ItemType Directory -Path $Out | Out-Null

# ASCII only in this file: it carries no BOM, and PowerShell 5.1 reads a BOM-less file with the
# ANSI code page of the machine (65001 on a dev box, 1252 on the CI runner).
$script:Fails = 0
$script:Runs = 0
$script:Leaked = $false

function Check([bool]$ok, [string]$label, [string]$detail) {
    $script:Runs++
    if ($ok) { 'OK|' + $label } else { $script:Fails++; 'KO|' + $label + '|' + $detail }
}
function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }
function Run([string]$launcherPath, [string[]]$extra) {
    $args_ = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $launcherPath) + $extra
    $out = & powershell.exe @args_ | Out-String
    if ($out.Contains('SYNTHETIC-SECRET-MARKER')) { $script:Leaked = $true }
    return @{ code = $LASTEXITCODE; out = $out }
}

# The rights, as the TOOL computes them: 2398-acl-preserve.ps1 is dot-sourced here, so the bench
# compares with the very definition the write uses (owner, group, inheritance flag, sorted rules).
# The SDDL control flags (AI, AR) are NOT rights: they say how the DACL was built.
$aclModule = Join-Path $PSScriptRoot '2398-acl-preserve.ps1'
if (-not (Test-Path -LiteralPath $aclModule -PathType Leaf)) { 'RESULT|FAIL|acl-module-absent'; exit 1 }
. $aclModule
function Dacl-Control([string]$sddl) { [regex]::Match($sddl, 'D:([A-Z]*)\(').Groups[1].Value }
function Norm-Sddl([string]$sddl) {
    $c = Dacl-Control $sddl
    if (-not $c) { return $sddl }
    return $sddl.Replace('D:' + $c + '(', 'D:' + ($c -replace 'AI|AR', '') + '(')
}
function Test-ZoneWithoutAi([string]$dir) {
    $probe = Join-Path $dir ('pose-gardee-probe-' + [guid]::NewGuid().ToString('N') + '.tmp')
    try {
        [System.IO.File]::WriteAllText($probe, 'probe')
        return ((Dacl-Control (Get-Acl -LiteralPath $probe).Sddl) -notmatch 'AI')
    } catch { return $false }
    finally { Remove-Item -LiteralPath $probe -Force -ErrorAction SilentlyContinue }
}

$nl = "`r`n"
$base = @(
    '<?xml version="1.0" encoding="utf-8"?>'
    '<configuration>'
    '  <connectionStrings>'
    '    <add name="SiteSqlServer" connectionString="SYNTHETIC-SECRET-MARKER" />'
    '  </connectionStrings>'
    '  <system.web>'
    '    <httpCookies httpOnlyCookies="true" requireSSL="true" />'
    '    <compilation targetFramework="4.8" />'
    '  </system.web>'
    '  <system.webServer>'
    '    <httpProtocol>'
    '      <customHeaders>'
    '        <clear />'
    '        <remove name="X-Powered-By" />'
    '        <add name="X-Frame-Options" value="SAMEORIGIN" />'
    '        <add name="X-Content-Type-Options" value="nosniff" />'
    '        <add name="Referrer-Policy" value="strict-origin-when-cross-origin" />'
    '      </customHeaders>'
    '    </httpProtocol>'
    '  </system.webServer>'
    '</configuration>'
) -join $nl
$base = $base + $nl

# The expected result is built here, from the P23-66 value, independently of the tool's default:
# the acceptance proves the two agree, it does not copy one into the other.
$cspValue = "script-src 'self' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://d426a943.sibforms.com https://sibforms.com https://www.googletagmanager.com 'unsafe-inline'; style-src 'self' https://cdn.jsdelivr.net https://sibforms.com 'unsafe-inline'; img-src 'self' https://raw.githubusercontent.com https://www.googletagmanager.com; font-src 'self' https://fonts.cdnfonts.com; connect-src 'self' https://region1.google-analytics.com; frame-src 'self' https://d426a943.sibforms.com; object-src 'self'; default-src 'self'; base-uri 'self'"
$cspLine = '        <add name="Content-Security-Policy-Report-Only" value="' + $cspValue + '" />' + $nl
$expectedResult = $base.Replace('      </customHeaders>', $cspLine + '      </customHeaders>')
if ($expectedResult -eq $base) { 'RESULT|FAIL|csp-template-absent'; exit 1 }

# the expected result's own fingerprints, computed here: the reference the launcher saves must
# announce THESE values - two independent instruments, not one copied into the other
$utf8 = New-Object System.Text.UTF8Encoding($false)
$utf8bom = New-Object System.Text.UTF8Encoding($true)
$bomBytes = [byte[]]$utf8bom.GetPreamble()
$want = [byte[]]($bomBytes + $utf8.GetBytes($expectedResult))
$resSize = $want.Length
$hasher = [System.Security.Cryptography.SHA256]::Create()
$resSha = ([System.BitConverter]::ToString($hasher.ComputeHash($want))).Replace('-', '').ToLowerInvariant()

# Where the fixture root lives. A file whose DACL does not carry the AI control flag gets it with
# the write (ai-01, 2026-12-06) : the ACEs and the owner stay identical, the SDDL text changes.
# A bench that compares the raw SDDL therefore fails on such a seat and passes on another. The
# bench takes a zone whose files do NOT carry AI when the seat has one, and says which one it took.
$zone = $null
foreach ($z in (@($Out, $env:TEMP, $env:TMP) | Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Container) } | Select-Object -Unique)) {
    if (Test-ZoneWithoutAi $z) { $zone = $z; break }
}
$zoneWithoutAi = $false
if ($zone) { $zoneWithoutAi = $true } else { $zone = $Out }
if ($zone -eq $Out) { $root = Join-Path $Out 'root' } else { $root = Join-Path $zone ('pose-gardee-root-' + [guid]::NewGuid().ToString('N')) }
'FIXTURE|racine ' + $root + ' | zone ' + $(if ($zone -eq $Out) { '-Out' } else { $zone }) + ' | zone sans AI : ' + $zoneWithoutAi
$cfg = Join-Path $root 'web.config'

function Reset-Fixture {
    New-Item -ItemType Directory -Path (Join-Path $root 'bin') -Force | Out-Null
    [System.IO.File]::WriteAllText((Join-Path $root 'bin\DotNetNuke.dll'), 'SYNTHETIC - not an assembly')
    # the file is RECREATED, not overwritten : an overwrite keeps the descriptor of the previous
    # case (and the AI flag the write put there), a new file carries the fresh inheritance of its zone
    if (Test-Path -LiteralPath $cfg) { Remove-Item -LiteralPath $cfg -Force }
    [System.IO.File]::WriteAllBytes($cfg, [byte[]]($bomBytes + $utf8.GetBytes($base)))
    # a fixed mtime: the dry run names it, and gate 3 compares that line too - a fixture rewritten
    # at another wall-clock second would make a VALID reference refuse, which is the gate doing
    # its job on a file it must consider untouched
    $fixed = [datetime]::SpecifyKind([datetime]::ParseExact('2026-12-04 07:55:18', 'yyyy-MM-dd HH:mm:ss', [System.Globalization.CultureInfo]::InvariantCulture), [System.DateTimeKind]::Utc)
    (Get-Item -LiteralPath $cfg).LastWriteTimeUtc = $fixed
}
Reset-Fixture
$orig = Sha $cfg
$origSize = (Get-Item -LiteralPath $cfg).Length
$sddl0 = (Get-Acl -LiteralPath $cfg).Sddl
$ctl0 = Dacl-Control $sddl0
$rights0 = (Get-FileDescriptor -Path $cfg).Sha256
'FIXTURE|web.config temoin : D:' + $ctl0 + ' | empreinte outil ' + $rights0.Substring(0, 16) + ' | sans AI : ' + ($ctl0 -notmatch 'AI')

$tool = Join-Path $PSScriptRoot '131-entetes-durcissement.ps1'
if (-not (Test-Path -LiteralPath $tool)) { 'RESULT|FAIL|tool-absent'; exit 1 }
$toolSha = Sha $tool
$ref = Join-Path $Out 'reference.txt'
$ref2 = Join-Path $Out 'reference-2.txt'
$refBad = Join-Path $Out 'reference-mutant.txt'
$logs = Join-Path $Out 'logs'
New-Item -ItemType Directory -Path $logs | Out-Null

$IN = '2026-12-07 05:47'
$OUTW = '2026-12-07 00:47'

# A fixture: the pin pairs, minus any pair the case overrides in $extra (a parameter given twice
# is a binding error, not a test).
function Merge-Args([object[]]$pairs, [string[]]$extra) {
    $a = @()
    foreach ($p in $pairs) { if ($extra -notcontains $p[0]) { $a += $p } }
    return $a + $extra
}
function New-FixtureArgs([string]$bakName, [string[]]$extra) {
    return Merge-Args @(
        @('-Root', $root),
        @('-Tool', $tool),
        @('-ExpectedToolSha', $toolSha),
        @('-ExpectedSha', $orig),
        @('-ExpectedSize', "$origSize"),
        @('-Reference', $ref),
        @('-ResultSha', $resSha),
        @('-ResultSize', "$resSize"),
        @('-BackupRoot', (Join-Path $Out ('backups\' + $bakName))),
        @('-LogDir', $logs)
    ) $extra
}

# ---- T1 the reference, and its determinism
$r = Run $Launcher (New-FixtureArgs 't1' @('-SaveReference', '-NowForTest', $IN))
Check ($r.code -eq 0) 'T1 save-reference exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ($r.out.Contains('PORTES OK') -and $r.out.Contains('reference ecrite')) 'T1 save-reference says PORTES OK and writes the reference' $r.out
Check ((Sha $cfg) -eq $orig) 'T1 save-reference writes nothing in the served file' 'file changed'
Check (Test-Path -LiteralPath $ref) 'T1 the reference file exists' 'absent'
$r = Run $Launcher (New-FixtureArgs 't1b' @('-SaveReference', '-NowForTest', '2026-12-07 02:13', '-Reference', $ref2))

$rt1 = ([System.IO.File]::ReadAllText($ref)) -replace "`r`n", "`n"
$rt2 = ([System.IO.File]::ReadAllText($ref2)) -replace "`r`n", "`n"
Check ($r.code -eq 0 -and $rt1 -ceq $rt2) 'T1b two saves at two clocks are identical (clock line normalised)' ('exit ' + $r.code + ' ; equal ' + ($rt1 -ceq $rt2))

# ---- T2 the reference announces the result this bench computed independently
$m = [regex]::Match($rt1, 'empreinte du fichier resultant : sha256 ([0-9a-f]{64})')
$s = [regex]::Match($rt1, 'taille : (\d+) o -> (\d+) o')
Check ($m.Success -and $s.Success -and [int]$s.Groups[1].Value -eq $origSize) 'T2 the reference announces a size for the file it read' $rt1
Check ($m.Success -and $s.Success -and $m.Groups[1].Value -ceq $resSha -and [int]$s.Groups[2].Value -eq $resSize) 'T2 the announced result is the one this bench computed independently' ('tool ' + $m.Groups[1].Value + ' ' + $s.Groups[2].Value + ' ; bench ' + $resSha + ' ' + $resSize)

# ---- T3 gates only: nothing written
$r = Run $Launcher (New-FixtureArgs 't3' @('-NowForTest', $IN))
Check ($r.code -eq 0 -and $r.out.Contains('PORTES OK') -and $r.out.Contains('ESSAI : rien n a ete ecrit')) 'T3 essay mode passes the gates and writes nothing' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $orig) 'T3 essay mode leaves the served file identical' 'file changed'
Check (-not (Test-Path -LiteralPath (Join-Path $Out 'backups\t3'))) 'T3 essay mode creates no backup directory' 'backup dir exists'

# ---- T4 out of the window
$r = Run $Launcher (New-FixtureArgs 't4' @('-Apply', '-NowForTest', $OUTW))
Check ($r.code -eq 10 -and $r.out.Contains('REFUS (10)')) 'T4 apply at 00:47 : REFUSE (10)' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $orig) 'T4 apply out of the window writes nothing' 'file changed'
Check (-not (Test-Path -LiteralPath (Join-Path $Out 'backups\t4'))) 'T4 apply out of the window creates no backup directory' 'backup dir exists'

# ---- T4b the boundaries of the window (a wrong fingerprint stops right after gate 0)
foreach ($case in @(@('00:59', 10), @('05:50', 10), @('01:00', 11), @('05:49', 11))) {
    $clock = '2026-12-07 ' + $case[0]
    $wantCode = $case[1]
    $r = Run $Launcher (New-FixtureArgs 't4b' @('-Apply', '-NowForTest', $clock, '-ExpectedToolSha', ('0' * 64)))
    Check ($r.code -eq $wantCode) ('T4b at ' + $case[0] + ' : exit ' + $wantCode) ('exit ' + $r.code + ' ' + $r.out)
}
Check ((Sha $cfg) -eq $orig) 'T4b the boundary cases write nothing' 'file changed'

# ---- T5 the real clock, outside the window
$now = Get-Date
$min = $now.Hour * 60 + $now.Minute
if ($min -lt 60 -or $min -ge 350) {
    $r = Run $Launcher (New-FixtureArgs 't5' @('-Apply'))
    Check ($r.code -eq 10 -and (Sha $cfg) -eq $orig) 'T5 apply with the real clock, outside the window : REFUSE (10), nothing written' ('exit ' + $r.code + ' ' + $r.out)
}
else { 'NOTE|T5 not played: the wall clock is inside the window' }

# ---- T6 another tool fingerprint
$r = Run $Launcher (New-FixtureArgs 't6' @('-Apply', '-NowForTest', $IN, '-ExpectedToolSha', ('0' * 64)))
Check ($r.code -eq 11 -and $r.out.Contains('REFUS (11)')) 'T6 another tool fingerprint : REFUSE (11)' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $orig) 'T6 another tool fingerprint writes nothing' 'file changed'

# ---- T7 another pin
$r = Run $Launcher (New-FixtureArgs 't7' @('-Apply', '-NowForTest', $IN, '-ExpectedSha', ('1' * 64)))
Check ($r.code -eq 12 -and $r.out.Contains('REFUS (12)')) 'T7a another pin sha : REFUSE (12)' ('exit ' + $r.code + ' ' + $r.out)
$r = Run $Launcher (New-FixtureArgs 't7' @('-Apply', '-NowForTest', $IN, '-ExpectedSize', "$($origSize + 1)"))
Check ($r.code -eq 12) 'T7b another pin size : REFUSE (12)' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $orig) 'T7 the pin refusals write nothing' 'file changed'

# ---- T8 the reference altered in one character
$bad = $rt1.Replace('base-uri', 'base-urX')
if ($bad -ceq $rt1) { 'RESULT|FAIL|reference-mutation-absent'; exit 1 }
[System.IO.File]::WriteAllText($refBad, $bad, $utf8)
$r = Run $Launcher (New-FixtureArgs 't8' @('-Apply', '-NowForTest', $IN, '-Reference', $refBad))
Check ($r.code -eq 13 -and $r.out.Contains('differe de la reference')) 'T8 a reference altered in one character : REFUSE (13)' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $orig) 'T8 the altered reference writes nothing' 'file changed'

# ---- T9 another announced result
$r = Run $Launcher (New-FixtureArgs 't9' @('-Apply', '-NowForTest', $IN, '-ResultSha', ('2' * 64)))
Check ($r.code -eq 13 -and $r.out.Contains('differe du resultat epingle')) 'T9 another announced result : REFUSE (13)' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $orig) 'T9 another announced result writes nothing' 'file changed'

# ---- T10 the apply on the fixture
$sddlBefore = (Get-Acl -LiteralPath $cfg).Sddl
$rightsBefore = (Get-FileDescriptor -Path $cfg).Sha256
$r = Run $Launcher (New-FixtureArgs 't10' @('-Apply', '-NowForTest', $IN))
Check ($r.code -eq 0 -and $r.out.Contains('EFFECTUE')) 'T10 apply exit 0 and says EFFECTUE' ('exit ' + $r.code + ' ' + $r.out)
$after = [System.IO.File]::ReadAllBytes($cfg)
Check ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String($want)) 'T10 the written bytes are exactly the expected ones' ('len ' + $after.Length + ' vs ' + $want.Length)
Check ((Sha $cfg) -eq $resSha) 'T10 the file equals the announced result' (Sha $cfg)
Check ($r.out.Contains('droits identiques : True')) 'T10 the rights are those of before the write' $r.out
Check ($r.out.Contains('sauvegarde valide : True')) 'T10 a backup identical to the original is kept' $r.out
$bakDir = Join-Path $Out 'backups\t10'
$baks = @()
if (Test-Path -LiteralPath $bakDir) { $baks = @(Get-ChildItem -LiteralPath $bakDir -Filter '*.bak' -File -Recurse) }
Check ($baks.Count -eq 1 -and (Sha $baks[0].FullName) -eq $orig) 'T10 exactly one backup, identical to the original' ('backups ' + $baks.Count)
$sddlAfter = (Get-Acl -LiteralPath $cfg).Sddl
$ctlAfter = Dacl-Control $sddlAfter
$rightsAfter = (Get-FileDescriptor -Path $cfg).Sha256
Check ($rightsAfter -ceq $rightsBefore) 'T10 the rights are those of before the write (the tool definition: owner, group, inheritance, rules)' ('avant ' + $rightsBefore + ' apres ' + $rightsAfter)
Check ((Norm-Sddl $sddlAfter) -ceq (Norm-Sddl $sddlBefore)) 'T10 the descriptor of the file is unchanged, control flags excepted' ('avant D:' + (Dacl-Control $sddlBefore) + ' apres D:' + $ctlAfter)
$fp = [regex]::Match($r.out, '\| droits ([0-9a-f]{16}) \|')
Check ($fp.Success -and $rightsBefore.StartsWith($fp.Groups[1].Value)) 'T10 the fingerprint the launcher prints is the tool one' ('lanceur ' + $fp.Groups[1].Value + ' outil ' + $rightsBefore.Substring(0, 16))
if ((Dacl-Control $sddlBefore) -notmatch 'AI' -and $ctlAfter -match 'AI') {
    # the case ai-01 met : the write makes AI appear, the rights do not move
    Check ($r.code -eq 0 -and $r.out.Contains('droits identiques : True')) 'T10c the flag AI APPEARED with the write and the rights were judged identical' ('exit ' + $r.code)
} else {
    'NOTE|T10c not exercised on this seat : the fixture already carried AI before the write (D:' + (Dacl-Control $sddlBefore) + ' -> D:' + $ctlAfter + ')'
}

# ---- T11 a second apply: the pin moved
$r = Run $Launcher (New-FixtureArgs 't10' @('-Apply', '-NowForTest', $IN))
Check ($r.code -eq 12) 'T11 a second apply : REFUSE (12), the pin moved' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $resSha) 'T11 a second apply writes nothing' 'file changed'
if (Test-Path -LiteralPath $bakDir) { $baks = @(Get-ChildItem -LiteralPath $bakDir -Filter '*.bak' -File -Recurse) }
Check ($baks.Count -eq 1) 'T11 a second apply adds no backup' ('backups ' + $baks.Count)

# ---- T12 the verdict branches, through a test double
Reset-Fixture
$stub = Join-Path $Out 'stub\131-pose-stub.ps1'
New-Item -ItemType Directory -Path (Join-Path $Out 'stub') | Out-Null
$stubText = @'
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [string]$Palier = '2',
    [string]$BackupDir = '',
    [string]$CspPolicy = '',
    [switch]$Apply
)
$real = $env:W231_REAL_TOOL
if (-not ($Root.StartsWith($env:W231_FIXTURE_PREFIX, [System.StringComparison]::OrdinalIgnoreCase))) { 'STUB REFUSE : racine hors du banc'; exit 9 }
$mode = $env:W231_STUB_MODE
# The hook of the bench on the RIGHTS of the served file : the very write of the tool (a new
# descriptor, the inheritance re-applied -- this is what makes the AI flag appear), with or
# without one more explicit ACE. Nothing else is touched.
function Set-HookRights([string]$p, [bool]$addAce) {
    $o = Get-Acl -LiteralPath $p
    $n = New-Object System.Security.AccessControl.FileSecurity
    $n.SetAccessRuleProtection($o.AreAccessRulesProtected, $false)
    foreach ($r in @($o.GetAccessRules($true, $false, [System.Security.Principal.SecurityIdentifier]))) {
        [void]$n.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule($r.IdentityReference, $r.FileSystemRights, $r.InheritanceFlags, $r.PropagationFlags, $r.AccessControlType)))
    }
    if ($addAce) {
        $sid = New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-545')
        [void]$n.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule($sid, 'ReadAndExecute', 'Allow')))
    }
    $n.SetOwner($o.GetOwner([System.Security.Principal.SecurityIdentifier]))
    $n.SetGroup($o.GetGroup([System.Security.Principal.SecurityIdentifier]))
    Set-Acl -LiteralPath $p -AclObject $n
}
$a = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $real, '-Root', $Root, '-Palier', $Palier)
if ($mode -eq 'rights' -or $mode -eq 'flag' -or $mode -eq 'rightsapply') {
    if ($Apply) { $a += @('-BackupDir', $BackupDir, '-Apply') }
    $out = & powershell.exe @a | Out-String
    $c = $LASTEXITCODE
    # the tool has printed : the dry run still equals the reference, the rights are read AFTER it
    if ((-not $Apply -and $mode -eq 'rights') -or ($Apply -and $mode -eq 'rightsapply')) { Set-HookRights (Join-Path $Root 'web.config') $true }
    if (-not $Apply -and $mode -eq 'flag') { Set-HookRights (Join-Path $Root 'web.config') $false }
    $out
    exit $c
}
if (-not $Apply -or $mode -eq 'real') {
    if ($Apply) { $a += @('-BackupDir', $BackupDir, '-Apply') }
    & powershell.exe @a
    exit $LASTEXITCODE
}
switch ($env:W231_STUB_MODE) {
    'noop' { 'STUB : mode noop, aucune ecriture'; exit 1 }
    'garbage' { [System.IO.File]::WriteAllText((Join-Path $Root 'web.config'), 'garbage'); exit 0 }
    'nobak' {
        $a += @('-BackupDir', $BackupDir, '-Apply')
        & powershell.exe @a
        $c = $LASTEXITCODE
        foreach ($b in (Get-ChildItem -LiteralPath $BackupDir -Filter '*.bak' -File)) { Remove-Item -LiteralPath $b.FullName -Force }
        exit $c
    }
    'badexit' {
        $a += @('-BackupDir', $BackupDir, '-Apply')
        & powershell.exe @a
        exit 7
    }
    default { 'STUB : mode inconnu'; exit 8 }
}
'@
[System.IO.File]::WriteAllText($stub, $stubText, $utf8)
$stubSha = Sha $stub
$env:W231_REAL_TOOL = $tool
$env:W231_FIXTURE_PREFIX = $root
$stubRef = Join-Path $Out 'reference-stub.txt'

function New-StubArgs([string]$bakName, [string[]]$extra) {
    return Merge-Args @(
        @('-Root', $root),
        @('-Tool', $stub),
        @('-ExpectedToolSha', $stubSha),
        @('-ExpectedSha', $orig),
        @('-ExpectedSize', "$origSize"),
        @('-Reference', $stubRef),
        @('-ResultSha', $resSha),
        @('-ResultSize', "$resSize"),
        @('-BackupRoot', (Join-Path $Out ('backups\' + $bakName))),
        @('-LogDir', $logs)
    ) $extra
}
$r = Run $Launcher (New-StubArgs 'stub0' @('-SaveReference', '-NowForTest', $IN))
Check ($r.code -eq 0) 'T12 the double answers the dry run' ('exit ' + $r.code + ' ' + $r.out)
$rt3 = ([System.IO.File]::ReadAllText($stubRef)) -replace "`r`n", "`n"
Check ($rt3 -ceq $rt1) 'T12 the double is faithful: its dry run is the reference' ('equal ' + ($rt3 -ceq $rt1))
$stubBase = New-StubArgs 'stub' @()

$env:W231_STUB_MODE = 'noop'
$r = Run $Launcher ($stubBase + @('-Apply', '-NowForTest', $IN))
Check ($r.code -eq 4 -and $r.out.Contains('NON POSE')) 'T12 no write + exit 1 : NON POSE (4)' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $orig) 'T12 NON POSE leaves the file identical to the original' 'file changed'

$env:W231_STUB_MODE = 'garbage'
$r = Run $Launcher ($stubBase + @('-Apply', '-NowForTest', $IN))
Check ($r.code -eq 5 -and $r.out.Contains('ANOMALIE')) 'T12 garbage written : ANOMALIE (5)' ('exit ' + $r.code + ' ' + $r.out)

Reset-Fixture
$env:W231_STUB_MODE = 'nobak'
$r = Run $Launcher ($stubBase + @('-Apply', '-NowForTest', $IN))
Check ($r.code -eq 3 -and $r.out.Contains('EFFECTUE') -and $r.out.Contains('sauvegarde valide : False')) 'T12 a removed backup : EFFECTUE with ATTENTION (3)' ('exit ' + $r.code + ' ' + $r.out)

Reset-Fixture
$env:W231_STUB_MODE = 'badexit'
$r = Run $Launcher ($stubBase + @('-Apply', '-NowForTest', $IN))
Check ($r.code -eq 3 -and $r.out.Contains('EFFECTUE') -and $r.out.Contains('ATTENTION : l outil a sorti 7')) 'T12 a tool exiting 7 after a valid write : EFFECTUE + ATTENTION (3)' ('exit ' + $r.code + ' ' + $r.out)
$env:W231_STUB_MODE = ''

# ---- T19 the rights move DURING the dry run : REFUSE (14), nothing written
Reset-Fixture
$rightsT19 = (Get-FileDescriptor -Path $cfg).Sha256
$env:W231_STUB_MODE = 'rights'
$r = Run $Launcher ((New-StubArgs 't19' @()) + @('-Apply', '-NowForTest', $IN))
Check ($r.code -eq 14 -and $r.out.Contains('REFUS (14)') -and $r.out.Contains('les droits du fichier servi ont bouge pendant l essai a blanc')) 'T19 the rights move during the dry run : REFUSE (14)' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $orig) 'T19 the rights-moved case writes nothing' 'file changed'
Check (-not (Test-Path -LiteralPath (Join-Path $Out 'backups\t19'))) 'T19 the rights-moved case creates no backup directory' 'backup dir exists'
Check ((Get-FileDescriptor -Path $cfg).Sha256 -cne $rightsT19) 'T19 the hook really moved the rights (one more explicit rule)' 'the hook was inert'

# ---- T20 only a CONTROL FLAG moves during the dry run : the gates pass, rights judged identical
Reset-Fixture
$sddlT20 = (Get-Acl -LiteralPath $cfg).Sddl
$ctlT20 = Dacl-Control $sddlT20
$env:W231_STUB_MODE = 'flag'
$r = Run $Launcher ((New-StubArgs 't20a' @()) + @('-NowForTest', $IN))
Check ($r.code -eq 0 -and $r.out.Contains('PORTES OK') -and $r.out.Contains('ESSAI : rien n a ete ecrit')) 'T20 only a control flag moves during the dry run : the gates pass' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $orig) 'T20 the flag-moved case writes nothing in essay mode' 'file changed'
$sddlT20b = (Get-Acl -LiteralPath $cfg).Sddl
if ($ctlT20 -notmatch 'AI') {
    Check ((Dacl-Control $sddlT20b) -match 'AI') 'T20 the flag AI really appeared with the dry run' ('D:' + $ctlT20 + ' -> D:' + (Dacl-Control $sddlT20b))
    Check ((Norm-Sddl $sddlT20b) -ceq (Norm-Sddl $sddlT20)) 'T20 nothing but the control flag moved' 'the descriptor moved more than a flag'
    Check ((Get-FileDescriptor -Path $cfg).Sha256 -ceq $rights0) 'T20 the rights are the same before and after the flag moved' 'the rights moved'
} else {
    'NOTE|T20 the flag case is not exercised on this seat : the fixture already carried AI'
}
$r = Run $Launcher ((New-StubArgs 't20b' @()) + @('-Apply', '-NowForTest', $IN))
Check ($r.code -eq 0 -and $r.out.Contains('EFFECTUE') -and $r.out.Contains('droits identiques : True')) 'T20 the write is done and the rights are judged identical' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $resSha) 'T20 the file equals the announced result' (Sha $cfg)

# ---- T21 the rights move AFTER a valid write : EFFECTUE with ATTENTION (3)
Reset-Fixture
$env:W231_STUB_MODE = 'rightsapply'
$r = Run $Launcher ((New-StubArgs 't21' @()) + @('-Apply', '-NowForTest', $IN))
Check ($r.code -eq 3 -and $r.out.Contains('EFFECTUE') -and $r.out.Contains('ATTENTION : les droits du fichier ne sont pas ceux d avant l ecriture')) 'T21 the rights move after a valid write : EFFECTUE with ATTENTION (3)' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $cfg) -eq $resSha) 'T21 the content is the valid result' (Sha $cfg)
$env:W231_STUB_MODE = ''
Reset-Fixture

# ---- the mutants: each must make the corresponding acceptance criterion fall
$launcherText = [System.IO.File]::ReadAllText($Launcher)
New-Item -ItemType Directory -Path (Join-Path $Out 'mutants') | Out-Null
function Mutant([int]$n, [string]$from, [string]$to, [string]$from2 = '', [string]$to2 = '') {
    if (-not $launcherText.Contains($from)) { 'RESULT|FAIL|mutant-source-absent|' + $n; exit 1 }
    $t2 = $launcherText.Replace($from, $to)
    if ($from2) {
        if (-not $t2.Contains($from2)) { 'RESULT|FAIL|mutant-source-absent|' + $n + 'b'; exit 1 }
        $t2 = $t2.Replace($from2, $to2)
    }
    $p = Join-Path $Out ('mutants\m' + $n + '.ps1')
    [System.IO.File]::WriteAllText($p, $t2, $utf8)
    return $p
}

Reset-Fixture
if ($SkipMutants) {
    'NOTE|mutants internes non joues (-SkipMutants) : le lanceur passe par -Launcher est juge sur les seuls cas'
}
else {
    $m1 = Mutant 1 "if (`$min -lt 60 -or `$min -ge 350) { Refuse ('hors fenetre 01:00-05:50 locale : ' + `$t0.ToString('HH:mm')) 10 }" "if (`$false) { Refuse 'neutralise' 10 }"
    $r = Run $m1 (New-FixtureArgs 'm1' @('-Apply', '-NowForTest', $OUTW))
    Check ($r.code -eq 0 -and (Sha $cfg) -eq $resSha) 'T13 MUTANT 1 (gate 0 neutralised) : the out-of-window case WRITES the pinned result, T4 falls' ('exit ' + $r.code + ' ' + (Sha $cfg))
    Reset-Fixture

    $m2 = Mutant 2 'if ($pin0.size -ne $ExpectedSize -or $pin0.sha -cne $ExpectedSha) {' 'if ($false) {' 'if ($pin1.sha -cne $ExpectedSha) { Refuse' 'if ($false) { Refuse'
    $r = Run $m2 (New-FixtureArgs 'm2' @('-Apply', '-NowForTest', $IN, '-ExpectedSha', ('1' * 64)))
    Check ((Sha $cfg) -eq $resSha) 'T14 MUTANT 2 (gates 2 and 4 neutralised) : the wrong-pin case WRITES; the backup is then judged against the caller wrong pin, exit 3, T7 falls' ('exit ' + $r.code + ' ' + (Sha $cfg))
    Reset-Fixture

    $m3 = Mutant 3 'if ($diff -ge 0) {' 'if ($false) {'
    $r = Run $m3 (New-FixtureArgs 'm3' @('-Apply', '-NowForTest', $IN, '-Reference', $refBad))
    Check ($r.code -eq 0 -and (Sha $cfg) -eq $resSha) 'T15 MUTANT 3 (reference comparison neutralised) : the altered-reference case WRITES, T8 falls' ('exit ' + $r.code + ' ' + (Sha $cfg))
    Reset-Fixture

    $m4 = Mutant 4 'if ($m.Groups[1].Value -cne $ResultSha -or [int]$s.Groups[2].Value -ne $ResultSize -or [int]$s.Groups[1].Value -ne $ExpectedSize) {' 'if ($false) {'
    $r = Run $m4 (New-FixtureArgs 'm4' @('-Apply', '-NowForTest', $IN, '-ResultSha', ('2' * 64)))
    Check ((Sha $cfg) -eq $resSha) 'T16 MUTANT 4 (announced-result pin neutralised) : the wrong-result case WRITES the result, T9 falls' ('exit ' + $r.code + ' ' + (Sha $cfg))
    Reset-Fixture

    $m5 = Mutant 5 'if ($pin1.rights -cne $pin0.rights) { Refuse' 'if ($false) { Refuse'
    $env:W231_STUB_MODE = 'rights'
    $r = Run $m5 ($stubBase + @('-Apply', '-NowForTest', $IN))
    Check ((Sha $cfg) -eq $resSha) 'T22 MUTANT 5 (the rights refusal of gate 4 neutralised -- ai-01 K3) : the rights-moved case WRITES, T19 falls' ('exit ' + $r.code + ' ' + (Sha $cfg))
    Reset-Fixture

    $m6 = Mutant 6 "if (`$pin2.rights -cne `$pin0.rights) { `$warn += 'les droits du fichier ne sont pas ceux d avant l ecriture' }" "if (`$false) { `$warn += 'les droits du fichier ne sont pas ceux d avant l ecriture' }"
    $env:W231_STUB_MODE = 'rightsapply'
    $r = Run $m6 ($stubBase + @('-Apply', '-NowForTest', $IN))
    Check ($r.code -eq 0 -and $r.out.Contains('EFFECTUE') -and -not $r.out.Contains('ATTENTION : les droits du fichier')) 'T23 MUTANT 6 (the rights comparison of the verdict neutralised) : EFFECTUE without ATTENTION, T21 falls' ('exit ' + $r.code + ' ' + $r.out)
    $env:W231_STUB_MODE = ''
    Reset-Fixture
}

# ---- T17 the fake secret marker is printed by no run
Check (-not $script:Leaked) 'T17 the fake secret marker is printed by NO run' 'marker leaked'

''
if ($script:Fails -eq 0 -and -not $script:Leaked) {
    'RESULT|OK|' + $script:Runs + '/' + $script:Runs + ', 0 echec(s)'
    exit 0
}
'RESULT|FAIL|' + $script:Runs + ' controle(s), ' + $script:Fails + ' echec(s)' + $(if ($script:Leaked) { ', marker leaked' } else { '' })
exit 1
