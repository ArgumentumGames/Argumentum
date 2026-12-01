<#
.SYNOPSIS
  #131 (P23-65) - self-test of 131-entetes-durcissement.ps1 on SYNTHETIC web.config files only.

.DESCRIPTION
  The script under test edits the served web.config. This self-test never comes near it: every case
  is a small FICTIVE web.config written here, carrying a fake secret marker (SYNTHETIC-SECRET-MARKER)
  whose absence from every output is itself checked.

  C1  dry-run writes nothing
  C2  apply (palier 1): the bytes written are exactly the expected ones (built here, independently),
      BOM and line endings kept, a backup identical to the original is kept outside the tree
  C3  idempotence: a second apply says DEJA PRESENT, exits 0, writes nothing, adds no backup
  C4  a same-named entry with another value: REFUSE (exit 2), file untouched
  C5  HSTS above 300 s without -HstsConfirmeCertificat: REFUSE (exit 2) ; with it: max-age written,
      no includeSubDomains, no preload
  C6  no <customHeaders>, no <httpCookies>, -Apply without -BackupDir, -BackupDir inside the root:
      REFUSE (exit 2), file untouched
  C7  UTF-16 LE with BOM and LF endings: the same result, in that encoding
  C8  MUTANT 1 (cap of HSTS removed): the refusal of C5 disappears - the test has teeth
  C9  MUTANT 2 (idempotence removed): C3 turns red
  C10 the fake secret marker is printed by NO run

  Windows PowerShell 5.1. Writes ONLY under -Out, which must not exist.

.PARAMETER Script
  The script under test. Default: the file of the same directory.

.PARAMETER Out
  Scratch directory of the test. Created by the script; it must not exist.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\131-entetes-durcissement-autotest.ps1 -Out D:\scratch\131-autotest
#>
param(
    [string]$Script = '',
    [Parameter(Mandatory = $true)][string]$Out
)

$ErrorActionPreference = 'Stop'
if (-not $Script) { $Script = Join-Path $PSScriptRoot '131-entetes-durcissement.ps1' }
$Script = (Resolve-Path -LiteralPath $Script).ProviderPath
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
function Run([string]$scriptPath, [string]$root, [string[]]$extra) {
    $args_ = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $scriptPath, '-Root', $root) + $extra
    $out = & powershell.exe @args_ 2>&1 | Out-String
    if ($out.Contains('SYNTHETIC-SECRET-MARKER')) { $script:Leaked = $true }
    return @{ code = $LASTEXITCODE; out = $out }
}
function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }
function BakCount([string]$dir) { if (Test-Path -LiteralPath $dir) { return @(Get-ChildItem -LiteralPath $dir -Filter '*.bak' -File).Count } return 0 }

$nl = "`r`n"
$base = @(
    '<?xml version="1.0" encoding="utf-8"?>'
    '<configuration>'
    '  <connectionStrings>'
    '    <add name="SiteSqlServer" connectionString="SYNTHETIC-SECRET-MARKER" />'
    '  </connectionStrings>'
    '  <system.web>'
    '    <httpCookies httpOnlyCookies="true" requireSSL="false" />'
    '    <compilation targetFramework="4.8" />'
    '  </system.web>'
    '  <system.webServer>'
    '    <httpProtocol>'
    '      <customHeaders>'
    '        <add name="X-Frame-Options" value="SAMEORIGIN" />'
    '      </customHeaders>'
    '    </httpProtocol>'
    '  </system.webServer>'
    '</configuration>'
) -join $nl
$base = $base + $nl
$frame = '        <add name="X-Frame-Options" value="SAMEORIGIN" />' + $nl
$two = $frame + '        <add name="X-Content-Type-Options" value="nosniff" />' + $nl + '        <add name="Referrer-Policy" value="strict-origin-when-cross-origin" />' + $nl
$expected1 = $base.Replace($frame, $two).Replace('requireSSL="false"', 'requireSSL="true"')

function New-Case([string]$name, [string]$text, [System.Text.Encoding]$enc, [bool]$bom) {
    $dir = Join-Path $Out $name
    $root = Join-Path $dir 'root'
    New-Item -ItemType Directory -Path (Join-Path $root 'bin') -Force | Out-Null
    [System.IO.File]::WriteAllText((Join-Path $root 'bin\DotNetNuke.dll'), 'SYNTHETIC - not an assembly')
    $cfg = Join-Path $root 'web.config'
    $pre = @()
    if ($bom) { $pre = [byte[]]$enc.GetPreamble() }
    [System.IO.File]::WriteAllBytes($cfg, [byte[]]($pre + $enc.GetBytes($text)))
    return @{ root = $root; cfg = $cfg; bak = (Join-Path $dir 'backups') }
}
$utf8 = New-Object System.Text.UTF8Encoding($false)
$utf8bom = New-Object System.Text.UTF8Encoding($true)
$utf16 = New-Object System.Text.UnicodeEncoding($false, $true, $true)

# ---- C1 dry-run
$c = New-Case 'c1' $base $utf8bom $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 0) 'C1 dry-run exit 0' ('exit ' + $r.code)
Check ((Sha $c.cfg) -eq $before) 'C1 dry-run writes nothing' 'file changed'
Check ($r.out -match 'DRY-RUN') 'C1 dry-run says so' 'no DRY-RUN line'
Check ($r.out -match 'X-Content-Type-Options' -and $r.out -match 'Referrer-Policy') 'C1 dry-run names the two entries' 'missing'

# ---- C2 apply palier 1
$c = New-Case 'c2' $base $utf8bom $true
$before = Sha $c.cfg
$r = Run $Script $c.root @('-BackupDir', $c.bak, '-Apply')
$after = [System.IO.File]::ReadAllBytes($c.cfg)
$want = [byte[]](@(0xEF, 0xBB, 0xBF) + $utf8.GetBytes($expected1))
Check ($r.code -eq 0) 'C2 apply exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String($want)) 'C2 written bytes are exactly the expected ones' ('len ' + $after.Length + ' vs ' + $want.Length)
Check ($after.Length -gt 3 -and $after[0] -eq 0xEF -and $after[1] -eq 0xBB -and $after[2] -eq 0xBF) 'C2 BOM kept' 'no BOM'
Check (([regex]::Matches($utf8.GetString($after), "`r`n")).Count -eq ([regex]::Matches($expected1, "`r`n")).Count) 'C2 CRLF kept' 'line endings changed'
$baks = @()
if (Test-Path -LiteralPath $c.bak) { $baks = @(Get-ChildItem -LiteralPath $c.bak -Filter '*.bak' -File) }
Check ($baks.Count -eq 1 -and $baks[0] -and (Sha $baks[0].FullName) -eq $before) 'C2 one backup, identical to the original' ('backups ' + $baks.Count)
Check ($r.out -match 'EFFECTUE') 'C2 says EFFECTUE' 'no EFFECTUE line'
Check (@(Get-ChildItem -LiteralPath $c.root -Filter '*.tmp' -File -Recurse).Count -eq 0) 'C2 no temporary file left in the root' 'tmp left'
$nBaks = $baks.Count

# ---- C3 idempotence
$done = Sha $c.cfg
$r = Run $Script $c.root @('-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 0) 'C3 second apply exit 0' ('exit ' + $r.code)
Check ($r.out -match 'DEJA PRESENT') 'C3 second apply says DEJA PRESENT' 'not said'
Check ((Sha $c.cfg) -eq $done) 'C3 second apply writes nothing' 'file changed'
Check ((BakCount $c.bak) -eq $nBaks) 'C3 second apply adds no backup' 'backup added'

# ---- C4 conflicting value
$c = New-Case 'c4' ($base.Replace($frame, $frame + '        <add name="X-Content-Type-Options" value="something-else" />' + $nl)) $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 2 -and $r.out -match 'REFUSE') 'C4 same name, other value: REFUSE exit 2' ('exit ' + $r.code)
Check ((Sha $c.cfg) -eq $before) 'C4 file untouched' 'file changed'

# ---- C5 HSTS cap
$c = New-Case 'c5' $base $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @('-Palier', '3', '-HstsMaxAge', '86400')
Check ($r.code -eq 2 -and $r.out -match 'REFUSE') 'C5 HSTS 86400 without confirmation: REFUSE exit 2' ('exit ' + $r.code)
Check ((Sha $c.cfg) -eq $before) 'C5 file untouched' 'file changed'
$r = Run $Script $c.root @('-Palier', '3', '-HstsMaxAge', '86400')
Check ($r.code -eq 2) 'C5 HSTS 86400 without confirmation refuses even in dry-run' ('exit ' + $r.code)
$r = Run $Script $c.root @('-Palier', '3', '-HstsMaxAge', '86400', '-HstsConfirmeCertificat', '-BackupDir', $c.bak, '-Apply')
$txt = [System.IO.File]::ReadAllText($c.cfg)
Check ($r.code -eq 0 -and $txt.Contains('name="Strict-Transport-Security" value="max-age=86400" />')) 'C5 HSTS 86400 with confirmation is written' ('exit ' + $r.code)
Check (-not $txt.Contains('includeSubDomains') -and -not $txt.Contains('preload')) 'C5 no includeSubDomains, no preload' 'found'
Check (-not $txt.Contains('nosniff')) 'C5 palier 3 alone does not add the palier 1 entries' 'nosniff found'
$c = New-Case 'c5b' $base $utf8 $true
$r = Run $Script $c.root @('-Palier', '3', '-BackupDir', $c.bak, '-Apply')
$txt = [System.IO.File]::ReadAllText($c.cfg)
Check ($r.code -eq 0 -and $txt.Contains('value="max-age=300"')) 'C5 HSTS default is 300 s' ('exit ' + $r.code)

# ---- C6 uncovered cases
$c = New-Case 'c6a' ($base.Replace("<customHeaders>$nl$frame      </customHeaders>$nl", '<customHeaders />' + $nl)) $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 2 -and $r.out -match 'REFUSE') 'C6 empty <customHeaders />: REFUSE exit 2' ('exit ' + $r.code)
Check ((Sha $c.cfg) -eq $before) 'C6a file untouched' 'file changed'
$c = New-Case 'c6b' ($base.Replace('    <httpCookies httpOnlyCookies="true" requireSSL="false" />' + $nl, '')) $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 2 -and $r.out -match 'REFUSE') 'C6 no <httpCookies>: REFUSE exit 2' ('exit ' + $r.code)
Check ((Sha $c.cfg) -eq $before) 'C6b file untouched' 'file changed'
$c = New-Case 'c6c' $base $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @('-Apply')
Check ($r.code -eq 2 -and $r.out -match 'BackupDir') 'C6 -Apply without -BackupDir: REFUSE exit 2' ('exit ' + $r.code)
Check ((Sha $c.cfg) -eq $before) 'C6c file untouched' 'file changed'
$r = Run $Script $c.root @('-Apply', '-BackupDir', (Join-Path $c.root 'inside'))
Check ($r.code -eq 2 -and $r.out -match 'arbre servi') 'C6 -BackupDir inside the root: REFUSE exit 2' ('exit ' + $r.code)
Check ((Sha $c.cfg) -eq $before) 'C6d file untouched' 'file changed'

# ---- C7 UTF-16 LE with BOM, LF endings
$c = New-Case 'c7x' ($base -replace "`r`n", "`n") $utf16 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 2 -and $r.out -match 'declaration d encodage incoherente') 'C7 a declaration that contradicts the bytes: REFUSE exit 2' ('exit ' + $r.code)
Check ((Sha $c.cfg) -eq $before) 'C7x file untouched' 'file changed'
$lfText = (($base -replace "`r`n", "`n") -replace 'encoding="utf-8"', 'encoding="utf-16"')
$c = New-Case 'c7' $lfText $utf16 $true
$r = Run $Script $c.root @('-BackupDir', $c.bak, '-Apply')
$after = [System.IO.File]::ReadAllBytes($c.cfg)
$wantLf = $lfText.Replace(($frame -replace "`r`n", "`n"), (($two -replace "`r`n", "`n"))).Replace('requireSSL="false"', 'requireSSL="true"')
$want = [byte[]]($utf16.GetPreamble() + $utf16.GetBytes($wantLf))
Check ($r.code -eq 0) 'C7 UTF-16 apply exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String($want)) 'C7 written bytes are exactly the expected ones' ('len ' + $after.Length + ' vs ' + $want.Length)

# ---- C8 / C9 mutants: copies of the script, ONE change each
$mutDir = Join-Path $Out 'mutant'
New-Item -ItemType Directory -Path $mutDir | Out-Null
Copy-Item -LiteralPath (Join-Path $PSScriptRoot '2398-acl-preserve.ps1') -Destination $mutDir
$srcText = [System.IO.File]::ReadAllText($Script)
$needle1 = 'if ($HstsMaxAge -gt 300 -and -not $HstsConfirmeCertificat) {'
$needle2 = 'if ($toAdd.Count -eq 0 -and -not $needSsl) {'
if (-not $srcText.Contains($needle1) -or -not $srcText.Contains($needle2)) { 'RESULT|FAIL|mutant-needle-absent'; exit 1 }
$m1 = Join-Path $mutDir 'mutant1.ps1'
[System.IO.File]::WriteAllText($m1, $srcText.Replace($needle1, 'if ($HstsMaxAge -gt 31536000 -and -not $HstsConfirmeCertificat) {'), (New-Object System.Text.UTF8Encoding($true)))
$c = New-Case 'c8' $base $utf8 $true
$r = Run $m1 $c.root @('-Palier', '3', '-HstsMaxAge', '86400')
Check ($r.code -eq 0 -and $r.out -notmatch 'REFUSE') 'C8 mutant 1 (cap removed) no longer refuses HSTS 86400' ('exit ' + $r.code)
$m2 = Join-Path $mutDir 'mutant2.ps1'
[System.IO.File]::WriteAllText($m2, $srcText.Replace($needle2, 'if ($false) {'), (New-Object System.Text.UTF8Encoding($true)))
$c = New-Case 'c9' $expected1 $utf8 $true
$r = Run $m2 $c.root @('-BackupDir', $c.bak, '-Apply')
Check (-not ($r.code -eq 0 -and $r.out -match 'DEJA PRESENT')) 'C9 mutant 2 (idempotence removed) no longer says DEJA PRESENT' ('exit ' + $r.code)
Check ((BakCount $c.bak) -eq 1) 'C9 mutant 2 wrote a backup where the script writes none' ('backups ' + (BakCount $c.bak))

# ---- C10 no run printed the fake secret
Check (-not $script:Leaked) 'C10 no run printed the fake secret marker' 'marker printed'

''
'resultats : ' + $script:Runs + ' controle(s), ' + $script:Fails + ' echec(s)'
if ($script:Fails -gt 0) { 'RESULT|FAIL|' + $script:Fails + ' echec(s)'; exit 1 }
'RESULT|OK'
exit 0
