<#
.SYNOPSIS
  #131 (P23-65, P23-73, P23-67) - self-test of 131-entetes-durcissement.ps1 on SYNTHETIC web.config files only.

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
  C11 <remove> and <clear> inside <customHeaders>: kept where they are, the new entries come AFTER
      the last child; an unknown child is still refused
  C12 palier anonymousIdentification (P23-73): that attribute ALONE - dry-run, the bytes written,
      the refusals (absent, twice, misplaced, no attribute, another value, already "true"), a file
      without <customHeaders> nor <httpCookies>, an odd tag, two look-alikes, UTF-16 ; six mutants
  C10 the fake secret marker is printed by NO run
  C13 (P23-67) the order of the document: a <remove> AFTER the <add> of a wanted name (REFUSE exit 2,
      file intact, no backup) ; the same two lines the other way round, the shape of the served file
      (read "deja en place", written bytes exact) ; the explicit rule of case (<ADD>, <REMOVE>, <CLEAR>,
      <Remove> refused like an unknown child) ; a <remove> whose NAME differs in case from its <add>
      (P23-80) refused the same way ; three mutants: back to reading the <add> only (the defect
      is reproduced: "deja en place" said of a header that is not served, and the file is written),
      the case ignored again (<CLEAR> and <REMOVE> pass as known, and the file is written),
      and the name comparison made case-sensitive at read time (H1: the name of another case is no
      longer seen, so the header that is not served is read "deja en place" and written)
  C14 palier 2 (P23-66): Content-Security-Policy-Report-Only ALONE - dry-run, the exact bytes written,
      requireSSL and every other header untouched, idempotence, a same-named entry carrying another
      value and a <remove> standing after its <add> (REFUSE exit 2, no backup), five refusals of a
      value (blank, no default-src, a trailing ";", a character an XML attribute cannot carry, two ";"
      in a row), and three mutants: one whose plan loses that entry (the C14a acceptance turns red),
      one whose refusal of < > & " is removed and one whose refusal of the empty directive is removed
      (W2-49: each of the two new cases has teeth)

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
# the shape web2 measured on the served file (tag names only): <clear>, <remove>, then <add>
$mixHead = '        <clear />' + $nl + '        <remove name="X-Powered-By" />' + $nl + '        <remove name="X-Content-Type-Options" />' + $nl
$mix = $base.Replace($frame, $mixHead + $frame)
$expectedMix = $base.Replace($frame, $mixHead + $two).Replace('requireSSL="false"', 'requireSSL="true"')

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
# the needles are written with LF: a checkout in CRLF must not hide them (CI red on 032ccdd8)
$srcText = $srcText.Replace("`r`n", "`n")
$needle1 = 'if ($HstsMaxAge -gt 300 -and -not $HstsConfirmeCertificat) {'
$needle2 = 'if ($toAdd.Count -eq 0 -and -not $needSsl -and -not $needAnon) {'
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

# ---- C11 <remove> and <clear> kept, new entries after the last child
$c = New-Case 'c11' $mix $utf8bom $true
$r = Run $Script $c.root @('-BackupDir', $c.bak, '-Apply')
$after = [byte[]](@(0xEF, 0xBB, 0xBF) + $utf8bom.GetBytes($expectedMix))
Check ($r.code -eq 0) 'C11 <remove> and <clear>: apply exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String([System.IO.File]::ReadAllBytes($c.cfg)) -ceq [System.Convert]::ToBase64String($after)) 'C11 written bytes are exactly the expected ones (entries after the last child)' 'bytes differ'
$doc = New-Object System.Xml.XmlDocument
$doc.LoadXml([System.IO.File]::ReadAllText($c.cfg))
$kids = @($doc.SelectSingleNode('/configuration/system.webServer/httpProtocol/customHeaders').ChildNodes | Where-Object { $_.NodeType -eq 'Element' } | ForEach-Object { $_.LocalName + ':' + $_.GetAttribute('name') })
$wantKids = @('clear:', 'remove:X-Powered-By', 'remove:X-Content-Type-Options', 'add:X-Frame-Options', 'add:X-Content-Type-Options', 'add:Referrer-Policy')
Check (($kids -join '|') -ceq ($wantKids -join '|')) 'C11 <remove>/<clear> kept in place, the 2 new entries are the last children' ($kids -join '|')
$r = Run $Script $c.root @('-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 0 -and $r.out -match 'DEJA PRESENT') 'C11 second apply says DEJA PRESENT' ('exit ' + $r.code)
$c = New-Case 'c11b' ($base.Replace($frame, $frame + '        <mistake name="x" />' + $nl)) $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 2 -and $r.out -match 'REFUSE') 'C11 an unknown child is still REFUSED (exit 2)' ('exit ' + $r.code)
Check ((Sha $c.cfg) -eq $before) 'C11b file untouched' 'file changed'
$needle3 = "'Element' -and `$_.LocalName -cne 'add' -and `$_.LocalName -cne 'remove' -and `$_.LocalName -cne 'clear' })"
$needle4 = '        $endOff = $ls' + "`r" + "`n" + '    } else {'
$needle4 = $needle4.Replace("`r`n", "`n")
if (-not $srcText.Contains($needle3) -or -not $srcText.Contains($needle4)) { 'RESULT|FAIL|mutant-needle-absent-3-4'; exit 1 }
$m3 = Join-Path $mutDir 'mutant3.ps1'
[System.IO.File]::WriteAllText($m3, $srcText.Replace($needle3, "'Element' -and `$_.LocalName -ne 'add' })"), (New-Object System.Text.UTF8Encoding($true)))
$c = New-Case 'c11c' $mix $utf8 $true
$r = Run $m3 $c.root @()
Check ($r.code -eq 2) 'C11 mutant 3 (the refusal of <remove> put back) refuses the mix again' ('exit ' + $r.code)
$m4 = Join-Path $mutDir 'mutant4.ps1'
[System.IO.File]::WriteAllText($m4, $srcText.Replace($needle4, '        $endOff = $lineStarts[(($lineStarts | Where-Object { $_ -gt $chOff })[0])]' + "`n" + '    } else {'), (New-Object System.Text.UTF8Encoding($true)))
$c = New-Case 'c11d' $mix $utf8 $true
$r = Run $m4 $c.root @('-BackupDir', $c.bak, '-Apply')
$doc2 = New-Object System.Xml.XmlDocument
try { $doc2.LoadXml([System.IO.File]::ReadAllText($c.cfg)) } catch { }
$kids2 = @()
if ($doc2.DocumentElement) { $kids2 = @($doc2.SelectSingleNode('/configuration/system.webServer/httpProtocol/customHeaders').ChildNodes | Where-Object { $_.NodeType -eq 'Element' } | ForEach-Object { $_.LocalName + ':' + $_.GetAttribute('name') }) }
Check (($kids2 -join '|') -cne ($wantKids -join '|')) 'C11 mutant 4 (entries written BEFORE the existing children) no longer passes the order check' ($kids2 -join '|')

# ---- C12 palier anonymousIdentification (P23-73): that attribute ALONE
$pal = @('-Palier', 'anonymousIdentification')
$compil = '    <compilation targetFramework="4.8" />' + $nl
$anonLine = '    <anonymousIdentification enabled="true" cookieName=".ASPXANONYMOUS" cookiePath="/" cookieRequireSSL="false" cookieProtection="Validation" cookieSlidingExpiration="true" />' + $nl
$anonBase = $base.Replace($compil, $compil + $anonLine)
if ($anonBase -eq $base) { 'RESULT|FAIL|c12-template-absent'; exit 1 }
# built here, independently of the script: the one value
$anonExpected = $anonBase.Replace('cookieRequireSSL="false"', 'cookieRequireSSL="true"')
$anonWant = [byte[]](@(0xEF, 0xBB, 0xBF) + $utf8.GetBytes($anonExpected))
$sha256 = [System.Security.Cryptography.SHA256]::Create()
$anonSha = [System.BitConverter]::ToString($sha256.ComputeHash($anonWant)).Replace('-', '').ToLowerInvariant()
$anonName = 'cookieRequireSSL'
$anonVal = 'false'
# where the VALUE "false" begins in that text: attribute position + name + the '=' and the opening quote.
# Derived from the literals and then CHECKED, never counted by hand (a hand count was wrong by one, twice).
$atAttr = $anonBase.IndexOf($anonName + '="' + $anonVal + '"', [System.StringComparison]::Ordinal)
$atVal = $atAttr + $anonName.Length + 2
if ($atAttr -lt 0 -or $anonBase.Substring($atVal, $anonVal.Length) -cne $anonVal -or $anonBase.Substring($atVal - 1, 1) -cne '"') { 'RESULT|FAIL|c12-offset-derivation|' + $atAttr + '|' + $atVal; exit 1 }

# dry-run: the plan is stated, nothing is written
$c = New-Case 'c12a' $anonBase $utf8bom $true
$before = Sha $c.cfg
$r = Run $Script $c.root $pal
Check ($r.code -eq 0) 'C12 dry-run exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $c.cfg) -eq $before) 'C12 dry-run writes nothing' 'file changed'
Check ($r.out.Contains('DRY-RUN : rien n a ete ecrit') -and -not $r.out.Contains('DEJA PRESENT') -and -not $r.out.Contains('REFUSE')) 'C12 dry-run says so' 'no DRY-RUN line'
Check ($r.out.Contains('a changer : <anonymousIdentification> cookieRequireSSL="false" -> cookieRequireSSL="true"')) 'C12 dry-run names the one change' 'not named'
Check (-not ($r.out.Contains('a ajouter') -or $r.out.Contains('nosniff') -or $r.out.Contains('Referrer-Policy') -or $r.out.Contains('Strict-Transport'))) 'C12 dry-run names no header entry' 'a header is named'
Check ($r.out.Contains('taille : ' + ($anonBase.Length + 3) + ' o -> ' + ($anonExpected.Length + 3) + ' o')) 'C12 dry-run gives the size: one byte less' 'size line other'
Check ($r.out.Contains('empreinte du fichier resultant : sha256 ' + $anonSha)) 'C12 dry-run gives the sha256 of the expected result' 'fingerprint other'
Check ($r.out.Contains('ecart avec le fichier actuel : ' + (3 + $atVal) + ' o identiques, puis 5 o -> 4 o ("false" -> "true"), puis ' + ($anonBase.Length - $atVal - 5) + ' o identiques')) 'C12 dry-run measures the gap: 5 bytes replaced by 4, the rest identical' 'gap line other'
Check ($r.out.Contains('-Palier anonymousIdentification -BackupDir')) 'C12 dry-run repeats the palier in its command to apply' 'not repeated'

# apply: the bytes written are the expected ones
$c = New-Case 'c12b' $anonBase $utf8bom $true
$before = Sha $c.cfg
$r = Run $Script $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
$after = [System.IO.File]::ReadAllBytes($c.cfg)
Check ($r.code -eq 0) 'C12 apply exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String($anonWant)) 'C12 written bytes are exactly the expected ones' ('len ' + $after.Length + ' vs ' + $anonWant.Length)
# inverse control: that comparison must SEE a difference -- here one bit in the last byte
$anonFlipped = [byte[]]$anonWant.Clone(); $anonFlipped[$anonFlipped.Length - 2] = $anonFlipped[$anonFlipped.Length - 2] -bxor 1
Check ([System.Convert]::ToBase64String($after) -cne [System.Convert]::ToBase64String($anonFlipped)) 'C12 inverse control: the byte comparison sees a one-bit difference' 'the comparison is blind'
Check ($after.Length -gt 3 -and $after[0] -eq 0xEF -and $after[1] -eq 0xBB -and $after[2] -eq 0xBF) 'C12 BOM kept' 'no BOM'
Check (([regex]::Matches($utf8.GetString($after), "`r`n")).Count -eq ([regex]::Matches($anonExpected, "`r`n")).Count) 'C12 CRLF kept' 'line endings changed'
Check ((Sha $c.cfg) -ceq $anonSha) 'C12 sha256 of the written file = the one the dry-run announced' 'other'
$baks = @()
if (Test-Path -LiteralPath $c.bak) { $baks = @(Get-ChildItem -LiteralPath $c.bak -Filter '*.bak' -File) }
Check ($baks.Count -eq 1 -and $baks[0] -and (Sha $baks[0].FullName) -eq $before) 'C12 one backup, identical to the original' ('backups ' + $baks.Count)
Check ($r.out.Contains('EFFECTUE : web.config modifie')) 'C12 says EFFECTUE' 'no EFFECTUE line'
Check ($r.out.Contains('epingle de taille du fichier servi a reprendre : ' + ($anonExpected.Length + 3) + ' o')) 'C12 gives the size to pin again' 'not given'
Check (@(Get-ChildItem -LiteralPath $c.root -Filter '*.tmp' -File -Recurse).Count -eq 0) 'C12 no temporary file left in the root' 'tmp left'
$nBaks = $baks.Count
$done = Sha $c.cfg

# already "true": refused, even with -Apply
$r = Run $Script $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
Check ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and $r.out.Contains('deja a "true"')) 'C12 already "true": REFUSE exit 2, said so (even with -Apply)' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $c.cfg) -eq $done) 'C12 already "true": file untouched' 'file changed'
Check ((BakCount $c.bak) -eq $nBaks) 'C12 already "true": no backup added' 'backup added'

# the other refusals: exit 2, file untouched, no backup
function Check-Refusal([string]$name, [string]$text, [string]$label, [string]$words) {
    $c = New-Case $name $text $utf8 $true
    $before = Sha $c.cfg
    $r = Run $Script $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
    Check ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and (-not $words -or $r.out.Contains($words)) -and -not $r.out.Contains('EFFECTUE')) $label ('exit ' + $r.code + ' ' + $r.out)
    Check ((Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) ($label + ' - file untouched, no backup') 'file changed or backup written'
}
$noAttr = $anonBase.Replace(' cookieRequireSSL="false"', '')
$otherValue = $anonBase.Replace('cookieRequireSSL="false"', 'cookieRequireSSL="False"')
$anonTwice = $anonBase.Replace($anonLine, $anonLine + '    <anonymousIdentification cookieRequireSSL="false" />' + $nl)
$misplaced = $base.Replace('  <system.webServer>' + $nl, '  <system.webServer>' + $nl + '    <anonymousIdentification cookieRequireSSL="false" />' + $nl)
Check-Refusal 'c12d1' $base 'C12 no <anonymousIdentification>: REFUSE exit 2' 'pas de <anonymousIdentification>'
Check-Refusal 'c12d2' $noAttr 'C12 no cookieRequireSSL on the tag: REFUSE exit 2' 'sans cookieRequireSSL'
Check-Refusal 'c12d3' $otherValue 'C12 cookieRequireSSL="False" (another value): REFUSE exit 2' 'sans cookieRequireSSL'
Check-Refusal 'c12d4' $misplaced 'C12 <anonymousIdentification> outside <system.web>: REFUSE exit 2' 'hors de <configuration><system.web>'
Check-Refusal 'c12d5' $anonTwice 'C12 two <anonymousIdentification>: REFUSE exit 2' 'present 2 fois'

# that palier reads neither <customHeaders> nor <httpCookies>: it applies where palier 1 refuses
$bare = '<?xml version="1.0" encoding="utf-8"?>' + $nl + '<configuration>' + $nl + '  <connectionStrings>' + $nl + '    <add name="SiteSqlServer" connectionString="SYNTHETIC-SECRET-MARKER" />' + $nl + '  </connectionStrings>' + $nl + '  <system.web>' + $nl + '    <anonymousIdentification enabled="true" cookieRequireSSL="false" />' + $nl + '  </system.web>' + $nl + '</configuration>' + $nl
$c = New-Case 'c12f0' $bare $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 2 -and $r.out.Contains('pas de <system.webServer><httpProtocol><customHeaders>') -and (Sha $c.cfg) -eq $before) 'C12 witness: palier 1 still refuses that file (no <customHeaders>)' ('exit ' + $r.code)
$c = New-Case 'c12f' $bare $utf8 $true
$r = Run $Script $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
$after = [System.IO.File]::ReadAllBytes($c.cfg)
Check ($r.code -eq 0) 'C12 no <customHeaders>, no <httpCookies>: the palier still applies (it reads neither)' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String([byte[]]$utf8.GetBytes($bare.Replace('cookieRequireSSL="false"', 'cookieRequireSSL="true"')))) 'C12 bytes are exactly the expected ones (no BOM, no headers section)' 'bytes differ'

# an odd tag: spaces around "=" , single quotes, a ">" inside another attribute's value
$oddLine = '    <anonymousIdentification cookieName="a>b" cookieRequireSSL = ''false'' />' + $nl
$oddBase = $base.Replace($compil, $compil + $oddLine)
$c = New-Case 'c12g' $oddBase $utf8 $true
$r = Run $Script $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
$after = [System.IO.File]::ReadAllBytes($c.cfg)
Check ($r.code -eq 0) 'C12 spaces around "=" and a ">" inside a value: apply exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String([byte[]]$utf8.GetBytes($oddBase.Replace('cookieRequireSSL = ''false''', 'cookieRequireSSL = ''true''')))) 'C12 only the value changes (spaces and quotes kept)' 'bytes differ'

# two look-alikes BEFORE the attribute, in a comment and in the value of another attribute
$comment = '<!-- look-alike, not an element: <anonymousIdentification cookieRequireSSL="false"/> -->' + $nl
$decoyLine = '    <anonymousIdentification cookieName=''cookieRequireSSL="false"'' cookieRequireSSL="false" />' + $nl
$decoyBase = $base.Replace('<configuration>' + $nl, '<configuration>' + $nl + $comment).Replace($compil, $compil + $decoyLine)
$c = New-Case 'c12h' $decoyBase $utf8 $true
$r = Run $Script $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
$after = [System.IO.File]::ReadAllBytes($c.cfg)
Check ($r.code -eq 0) 'C12 a look-alike in a comment and one in another attribute, both before the attribute: apply exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String([byte[]]$utf8.GetBytes($decoyBase.Replace(' cookieRequireSSL="false" />', ' cookieRequireSSL="true" />')))) 'C12 the attribute alone changes: both look-alikes are untouched' 'bytes differ'

# UTF-16 LE with BOM and LF endings
$anon16 = ($anonBase -replace "`r`n", "`n") -replace 'encoding="utf-8"', 'encoding="utf-16"'
$c = New-Case 'c12i' $anon16 $utf16 $true
$r = Run $Script $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
$after = [System.IO.File]::ReadAllBytes($c.cfg)
$want16 = [byte[]]($utf16.GetPreamble() + $utf16.GetBytes($anon16.Replace('cookieRequireSSL="false"', 'cookieRequireSSL="true"')))
Check ($r.code -eq 0) 'C12 UTF-16 LE with BOM and LF endings: apply exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String($want16)) 'C12 written bytes are exactly the expected ones, in that encoding' ('len ' + $after.Length + ' vs ' + $want16.Length)
Check ($r.out.Contains(', puis 10 o -> 8 o ("false" -> "true"), puis ')) 'C12 the gap is counted in bytes of that encoding' 'gap line other'

# witness the other way round: palier 1, on a file that carries that element, leaves cookieRequireSSL alone
# (String.Replace is ordinal: 'requireSSL="false"' does not match 'cookieRequireSSL="false"')
$c = New-Case 'c12k' $anonBase $utf8bom $true
$r = Run $Script $c.root @('-BackupDir', $c.bak, '-Apply')
$after = [System.IO.File]::ReadAllBytes($c.cfg)
$wantK = [byte[]](@(0xEF, 0xBB, 0xBF) + $utf8.GetBytes($anonBase.Replace($frame, $two).Replace('requireSSL="false"', 'requireSSL="true"')))
Check ($r.code -eq 0) 'C12 witness: palier 1 still applies to that file' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String($wantK)) 'C12 witness: palier 1 does not touch cookieRequireSSL (the bytes are those of palier 1 alone)' 'bytes differ'
Check ([System.Text.Encoding]::UTF8.GetString($after).Contains('cookieRequireSSL="false"')) 'C12 witness: cookieRequireSSL is still "false" after palier 1' 'value changed'

# the guards shared with the other paliers
$c = New-Case 'c12j' $anonBase $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root ($pal + @('-Apply'))
Check ($r.code -eq 2 -and $r.out.Contains('BackupDir') -and (Sha $c.cfg) -eq $before) 'C12 -Apply without -BackupDir: REFUSE exit 2, file untouched' ('exit ' + $r.code)
# Parameter binding errors are written to stderr; capture them without promoting native stderr to a terminating error.
$oldPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = 'Continue'
    $r = Run $Script $c.root @('-Palier', 'anonymous')
} finally { $ErrorActionPreference = $oldPreference }
Check ($r.code -ne 0 -and (Sha $c.cfg) -eq $before) 'C12 an unknown palier is refused by the parameter itself' ('exit ' + $r.code)

# ---- C12 mutants 5 to 10: copies of the script, ONE change each, all run WITH -Apply.
# What they show: none of the six ends in a write. Five are stopped by ANOTHER guard of the script
# (5, 7 and 10: the verification of the resulting document; 9: the check of the textual gap;
# 8: a reason other than the right one), and 6 refuses a file the real script handles. They prove
# that these cases notice the change; a mutant stopped by another guard is
# not evidence of a write gone wrong. Each refusal must be the NAMED one: a fragment found in an
# exception text is not a refusal (three int + string messages once ended in PSInvalidCastException).
$needle5 = 'if ($anonNodes.Count -gt 1) { Refuse'
$needle6 = '$anEnd = Get-TagEnd $text $anOff'
$needle7 = '$anOff = Get-Offset $anLine $anCol ''<anonymousIdentification'''
$needle8 = 'if ($cookieSsl -ceq ''true'') { Refuse'
$needle9 = 'foreach ($e in $ordered) { $newText = $newText.Remove($e.newOffset, $e.length).Insert($e.newOffset, $e.inserted) }'
if (-not ($srcText.Contains($needle5) -and $srcText.Contains($needle6) -and $srcText.Contains($needle7) -and $srcText.Contains($needle8) -and $srcText.Contains($needle9))) { 'RESULT|FAIL|mutant-needle-absent-5-10'; exit 1 }
$bomEnc = New-Object System.Text.UTF8Encoding($true)
$m5 = Join-Path $mutDir 'mutant5.ps1'
[System.IO.File]::WriteAllText($m5, $srcText.Replace($needle5, 'if ($false) { Refuse'), $bomEnc)
$c = New-Case 'c12m5' $anonTwice $utf8 $true
$before = Sha $c.cfg
$r = Run $m5 $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
Check ($r.code -eq 1 -and $r.out.Contains('REFUSE (1) : le document resultant') -and $r.out.Contains('element(s) <anonymousIdentification> dans le resultat, attendu 1') -and -not $r.out.Contains('ARRET INATTENDU') -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C12 mutant 5 (the refusal of the double taken away): with -Apply still nothing written - the resulting document is refused by name, not by a crash' ('exit ' + $r.code + ' ' + $r.out)
$m6 = Join-Path $mutDir 'mutant6.ps1'
[System.IO.File]::WriteAllText($m6, $srcText.Replace($needle6, '$anEnd = $text.IndexOf(''>'', $anOff, [System.StringComparison]::Ordinal)'), $bomEnc)
$c = New-Case 'c12m6' $oddBase $utf8 $true
$before = Sha $c.cfg
$r = Run $m6 $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
Check ($r.code -eq 2 -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C12 mutant 6 (the tag ended at its first ">"): a tag the real script handles is now REFUSED, nothing written' ('exit ' + $r.code)
$m7 = Join-Path $mutDir 'mutant7.ps1'
[System.IO.File]::WriteAllText($m7, $srcText.Replace($needle7, '$anOff = $text.IndexOf(''<anonymousIdentification'', [System.StringComparison]::Ordinal)'), $bomEnc)
$c = New-Case 'c12m7' $decoyBase $utf8 $true
$before = Sha $c.cfg
$r = Run $m7 $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
Check ($r.code -eq 1 -and $r.out.Contains('REFUSE (1) : le document resultant') -and $r.out.Contains('difference(s) de structure') -and -not $r.out.Contains('ARRET INATTENDU') -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C12 mutant 7 (the tag looked up by a text search: the edit lands in the comment): with -Apply still nothing written - the resulting document is refused by name, not by a crash' ('exit ' + $r.code + ' ' + $r.out)
$m8 = Join-Path $mutDir 'mutant8.ps1'
[System.IO.File]::WriteAllText($m8, $srcText.Replace($needle8, 'if ($false) { Refuse'), $bomEnc)
$c = New-Case 'c12m8' $anonExpected $utf8 $true
$before = Sha $c.cfg
$r = Run $m8 $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
Check ($r.code -ne 0 -and -not $r.out.Contains('deja a "true"') -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C12 mutant 8 (the refusal of "already true" taken away): with -Apply still nothing written, but the reason given is no longer the right one' ('exit ' + $r.code + ' ' + $r.out)
# 9: the resulting TEXT differs by more than the value (the attribute now carries single quotes),
# while its XML tree is the same. Only the check of the textual gap can name that.
$m9 = Join-Path $mutDir 'mutant9.ps1'
[System.IO.File]::WriteAllText($m9, $srcText.Replace($needle9, $needle9 + "`n" + 'if ($anon) { $newText = $newText.Replace(''cookieRequireSSL="true"'', (''cookieRequireSSL='' + [char]39 + ''true'' + [char]39)) }'), $bomEnc)
$c = New-Case 'c12m9' $anonBase $utf8 $true
$before = Sha $c.cfg
$r = Run $m9 $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
Check ($r.code -eq 1 -and $r.out.Contains('REFUSE (1) : l ecart entre le texte d origine et le texte resultant ne serait pas exactement "false" -> "true" a une seule place') -and -not $r.out.Contains('ARRET INATTENDU') -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C12 mutant 9 (a second textual difference the XML tree cannot see): with -Apply nothing written - the check of the textual gap names it' ('exit ' + $r.code + ' ' + $r.out)
# 10: the resulting value is "1", not "true", at the place the two documents are allowed to differ.
$m10 = Join-Path $mutDir 'mutant10.ps1'
[System.IO.File]::WriteAllText($m10, $srcText.Replace($needle9, $needle9 + "`n" + 'if ($anon) { $newText = $newText.Replace(''cookieRequireSSL="true"'', ''cookieRequireSSL="1"'') }'), $bomEnc)
$c = New-Case 'c12m10' $anonBase $utf8 $true
$before = Sha $c.cfg
$r = Run $m10 $c.root ($pal + @('-BackupDir', $c.bak, '-Apply'))
Check ($r.code -eq 1 -and $r.out.Contains('REFUSE (1) : le document resultant') -and $r.out.Contains('cookieRequireSSL ne serait pas "true"') -and -not $r.out.Contains('ARRET INATTENDU') -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C12 mutant 10 (the resulting value is "1"): with -Apply nothing written - the check of the value names it' ('exit ' + $r.code + ' ' + $r.out)

# ---- C13 (P23-67) the order of the document, and the explicit rule of case
$nosniff = '        <add name="X-Content-Type-Options" value="nosniff" />' + $nl
$rmNosniff = '        <remove name="X-Content-Type-Options" />' + $nl
$referrer = '        <add name="Referrer-Policy" value="strict-origin-when-cross-origin" />' + $nl
$afterText = $base.Replace($frame, $frame + $nosniff + $rmNosniff)
$served = $base.Replace($frame, $rmNosniff + $nosniff + $frame)
if ($afterText -eq $base -or $served -eq $base) { 'RESULT|FAIL|c13-template-absent'; exit 1 }
$rmMsg = '<remove name="X-Content-Type-Options"> APRES le <add> du meme nom'
# <add X/> then <remove X/>: the header is not served. REFUSE (exit 2), file intact, no backup.
$c = New-Case 'c13a' $afterText $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and $r.out.Contains($rmMsg) -and -not $r.out.Contains('deja en place') -and -not $r.out.Contains('ARRET INATTENDU')) 'C13 <add X/> puis <remove X/> : REFUSE exit 2 (dry-run)' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $c.cfg) -eq $before) 'C13 <add X/> puis <remove X/> : fichier intact (dry-run)' 'file changed'
$r = Run $Script $c.root @('-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and $r.out.Contains($rmMsg) -and -not $r.out.Contains('EFFECTUE')) 'C13 <add X/> puis <remove X/> : REFUSE exit 2 avec -Apply' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C13 <add X/> puis <remove X/> avec -Apply : fichier intact, aucune sauvegarde' 'file changed or backup written'
# the other wanted name, Referrer-Policy, and palier 3: the same refusal
$c = New-Case 'c13a2' ($base.Replace($frame, $frame + $referrer + '        <remove name="Referrer-Policy" />' + $nl)) $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 2 -and $r.out.Contains('<remove name="Referrer-Policy"> APRES le <add> du meme nom') -and (Sha $c.cfg) -eq $before) 'C13 <add Referrer-Policy/> puis <remove Referrer-Policy/> : REFUSE exit 2, fichier intact' ('exit ' + $r.code + ' ' + $r.out)
$c = New-Case 'c13a3' ($base.Replace($frame, $frame + '        <add name="Strict-Transport-Security" value="max-age=300" />' + $nl + '        <remove name="Strict-Transport-Security" />' + $nl)) $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @('-Palier', '3')
Check ($r.code -eq 2 -and $r.out.Contains('<remove name="Strict-Transport-Security"> APRES le <add> du meme nom') -and (Sha $c.cfg) -eq $before) 'C13 palier 3, <add HSTS/> puis <remove HSTS/> : REFUSE exit 2, fichier intact' ('exit ' + $r.code + ' ' + $r.out)
# the NAME of the <remove> carries another case than its <add> (P23-80): IIS compares the names without
# the case, so this header is not served either and the same refusal applies.
$caseRm = '        <remove name="x-content-type-options" />' + $nl
$caseText = $base.Replace($frame, $frame + $nosniff + $caseRm)
if ($caseText -eq $base) { 'RESULT|FAIL|c13e-template-absent'; exit 1 }
$c = New-Case 'c13e' $caseText $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @('-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and $r.out.Contains($rmMsg) -and -not $r.out.Contains('deja en place') -and -not $r.out.Contains('EFFECTUE') -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C13 <add X/> puis <remove name="x-content-type-options"/> (autre casse du nom) : REFUSE exit 2, fichier intact' ('exit ' + $r.code + ' ' + $r.out)

# the same two lines the other way round -- the shape of the served file (its 5 <remove> all stand
# before the <add> of the same names, measured 2026-12-04): harmless, read "deja en place"
$c = New-Case 'c13b' $served $utf8bom $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 0 -and $r.out.Contains('deja en place : <add name="X-Content-Type-Options" />') -and -not $r.out.Contains('REFUSE') -and (Sha $c.cfg) -eq $before) 'C13 <remove X/> AVANT <add X/> : lu deja en place, sortie 0, rien ecrit' ('exit ' + $r.code + ' ' + $r.out)
$r = Run $Script $c.root @('-BackupDir', $c.bak, '-Apply')
$afterB = [System.IO.File]::ReadAllBytes($c.cfg)
Check ($r.code -eq 0) 'C13 <remove X/> AVANT <add X/> : apply exit 0' ('exit ' + $r.code + ' ' + $r.out)
$wantServed = $base.Replace($frame, $rmNosniff + $nosniff + $frame + $referrer).Replace('requireSSL="false"', 'requireSSL="true"')
Check ([System.Convert]::ToBase64String($afterB) -ceq [System.Convert]::ToBase64String([byte[]](@(0xEF, 0xBB, 0xBF) + $utf8.GetBytes($wantServed)))) 'C13 <remove X/> AVANT <add X/> : les octets ecrits sont exactement les attendus (seul Referrer-Policy est ajoute)' 'bytes differ'
$doc3 = New-Object System.Xml.XmlDocument
$doc3.LoadXml([System.IO.File]::ReadAllText($c.cfg))
$kids3 = @($doc3.SelectSingleNode('/configuration/system.webServer/httpProtocol/customHeaders').ChildNodes | Where-Object { $_.NodeType -eq 'Element' } | ForEach-Object { $_.LocalName + ':' + $_.GetAttribute('name') })
Check (($kids3 -join '|') -ceq (@('remove:X-Content-Type-Options', 'add:X-Content-Type-Options', 'add:X-Frame-Options', 'add:Referrer-Policy') -join '|')) 'C13 <remove X/> AVANT <add X/> : les deux lignes restent a leur place, l entree nouvelle vient en dernier' ($kids3 -join '|')

# the rule of case is explicit: another spelling than the lower-case one is refused like an unknown child
function Check-CaseRefusal([string]$name, [string]$text, [string]$tag, [string]$label) {
    $c = New-Case $name $text $utf8 $true
    $before = Sha $c.cfg
    $r = Run $Script $c.root @('-BackupDir', $c.bak, '-Apply')
    Check ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and $r.out.Contains('element(s) inconnus (<' + $tag + '>)') -and -not $r.out.Contains('EFFECTUE') -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) $label ('exit ' + $r.code + ' ' + $r.out)
}
Check-CaseRefusal 'c13c1' ($mix.Replace('<clear />', '<CLEAR />')) 'CLEAR' 'C13 <CLEAR /> : REFUSE exit 2, fichier intact'
Check-CaseRefusal 'c13c2' ($mix.Replace('<remove name="X-Powered-By" />', '<REMOVE name="X-Powered-By" />')) 'REMOVE' 'C13 <REMOVE> : REFUSE exit 2, fichier intact'
Check-CaseRefusal 'c13c3' ($mix.Replace('<remove name="X-Powered-By" />', '<Remove name="X-Powered-By" />')) 'Remove' 'C13 <Remove> : REFUSE exit 2, fichier intact'
Check-CaseRefusal 'c13c4' ($base.Replace('<add name="X-Frame-Options"', '<ADD name="X-Frame-Options"')) 'ADD' 'C13 <ADD> : REFUSE exit 2, fichier intact'

# a synthetic replica of the shape of the SERVED file (measured 2026-12-04, read only: 5 <remove> then
# 6 <add>, every tag lower case; the values of the entries the script does not touch are dummies here):
# the new refusal must NOT fire on it, and the palier 3 entry goes after the <remove> of its name.
$servedShape = $base.Replace($frame, (
    '        <remove name="X-Powered-By" />' + $nl +
    '        <remove name="X-XSS-Protection" />' + $nl +
    '        <remove name="X-Frame-Options" />' + $nl +
    '        <remove name="X-Content-Type-Options" />' + $nl +
    '        <remove name="Strict-Transport-Security" />' + $nl +
    '        <add name="X-XSS-Protection" value="dummy" />' + $nl +
    $frame + $nosniff +
    '        <add name="Content-Security-Policy" value="dummy" />' + $nl +
    $referrer +
    '        <add name="Permissions-Policy" value="dummy" />' + $nl))
if ($servedShape -eq $base) { 'RESULT|FAIL|c13d-template-absent'; exit 1 }
$c = New-Case 'c13d1' $servedShape $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @()
Check ($r.code -eq 0 -and -not $r.out.Contains('REFUSE') -and $r.out.Contains('deja en place : <add name="X-Content-Type-Options" />') -and $r.out.Contains('deja en place : <add name="Referrer-Policy" />') -and $r.out.Contains('a changer : <httpCookies>') -and (Sha $c.cfg) -eq $before) 'C13 replica of the served shape, palier 1 : the two wanted entries read deja en place, exit 0, nothing written' ('exit ' + $r.code + ' ' + $r.out)
$c = New-Case 'c13d2' $servedShape $utf8 $true
$r = Run $Script $c.root @('-Palier', '3')
Check ($r.code -eq 0 -and -not $r.out.Contains('REFUSE') -and $r.out.Contains('a ajouter avant </customHeaders>') -and $r.out.Contains('Strict-Transport-Security')) 'C13 replica of the served shape, palier 3 : the entry is planned (the <remove> of its name stands before), exit 0' ('exit ' + $r.code + ' ' + $r.out)
$c = New-Case 'c13d3' $servedShape $utf8bom $true
$r = Run $Script $c.root @('-Palier', '3', '-BackupDir', $c.bak, '-Apply')
$hsts = '        <add name="Strict-Transport-Security" value="max-age=300" />' + $nl
$wantShape = $servedShape.Replace('        <add name="Permissions-Policy" value="dummy" />' + $nl, '        <add name="Permissions-Policy" value="dummy" />' + $nl + $hsts)
$afterD = [System.IO.File]::ReadAllBytes($c.cfg)
Check ($r.code -eq 0) 'C13 replica of the served shape, palier 3 with -Apply : exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String($afterD) -ceq [System.Convert]::ToBase64String([byte[]](@(0xEF, 0xBB, 0xBF) + $utf8.GetBytes($wantShape)))) 'C13 replica of the served shape, palier 3 : the HSTS entry is written AFTER the <remove> of its name - the header will be served' 'bytes differ'
$r = Run $Script $c.root @('-Palier', '3', '-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 0 -and $r.out.Contains('DEJA PRESENT')) 'C13 replica of the served shape, palier 3 : the second apply says DEJA PRESENT' ('exit ' + $r.code + ' ' + $r.out)

# ---- C13 mutants 11 and 12: copies of the script, ONE change each. Each must FAIL the acceptance.
# 11: back to reading the <add> only. The defect is reproduced: with -Apply the mutant says "deja
# en place" a header that is not served, and writes.
$needle11 = 'if ($same.Count -gt 0 -and ($removedAfter -contains $w.name)) {'
if (-not $srcText.Contains($needle11)) { 'RESULT|FAIL|mutant-needle-absent-11'; exit 1 }
$m11 = Join-Path $mutDir 'mutant11.ps1'
[System.IO.File]::WriteAllText($m11, $srcText.Replace($needle11, 'if ($false) {'), $bomEnc)
$c = New-Case 'c13m11' $afterText $utf8 $true
$before = Sha $c.cfg
$r = Run $m11 $c.root @('-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 0 -and $r.out.Contains('deja en place : <add name="X-Content-Type-Options" />') -and $r.out.Contains('EFFECTUE') -and -not $r.out.Contains('REFUSE') -and -not $r.out.Contains('ARRET INATTENDU')) 'C13 mutant 11 (retour a la lecture des seuls <add>) : avec -Apply il dit deja en place un en-tete qui n est pas servi, et ecrit' ('exit ' + $r.code + ' ' + $r.out)
$docM = New-Object System.Xml.XmlDocument
try { $docM.LoadXml([System.IO.File]::ReadAllText($c.cfg)) } catch { }
$kidsM = @()
if ($docM.DocumentElement) { $kidsM = @($docM.SelectSingleNode('/configuration/system.webServer/httpProtocol/customHeaders').ChildNodes | Where-Object { $_.NodeType -eq 'Element' } | ForEach-Object { $_.LocalName + ':' + $_.GetAttribute('name') }) }
Check (($kidsM -join '|') -ceq 'add:X-Frame-Options|add:X-Content-Type-Options|remove:X-Content-Type-Options|add:Referrer-Policy') 'C13 mutant 11 : dans le fichier ecrit le <remove> suit toujours le <add> - l en-tete n est pas servi' ($kidsM -join '|')
$mutantRefused = ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and (Sha $c.cfg) -eq $before)
Check (-not $mutantRefused) 'C13 mutant 11 (retour a la lecture des seuls <add>) : le cas <add X/> puis <remove X/> n est plus refuse - le mutant echoue au critere d acceptation' ('exit ' + $r.code + ' ' + $r.out)
# 12: the case ignored again (-ne in the place of -cne). <CLEAR> and <REMOVE> pass as known, the file is written.
$m12 = Join-Path $mutDir 'mutant12.ps1'
[System.IO.File]::WriteAllText($m12, $srcText.Replace($needle3, "'Element' -and `$_.LocalName -ne 'add' -and `$_.LocalName -ne 'remove' -and `$_.LocalName -ne 'clear' })"), $bomEnc)
$c = New-Case 'c13m12' ($mix.Replace('<clear />', '<CLEAR />').Replace('<remove name="X-Powered-By" />', '<REMOVE name="X-Powered-By" />')) $utf8 $true
$before = Sha $c.cfg
$r = Run $m12 $c.root @('-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 0 -and $r.out.Contains('EFFECTUE') -and -not $r.out.Contains('REFUSE') -and -not $r.out.Contains('ARRET INATTENDU') -and (Sha $c.cfg) -cne $before) 'C13 mutant 12 (la casse ignoree a nouveau) : <CLEAR> et <REMOVE> passent pour connus et le fichier est ecrit - le mutant echoue au critere d acceptation' ('exit ' + $r.code + ' ' + $r.out)

# ---- C14 palier 2 (Content-Security-Policy-Report-Only, P23-66): that entry ALONE, its value verbatim
# The value below is built here, independently of the script's default: the acceptance proves the two
# agree, it does not copy one into the other.
$cspDefault = "script-src 'self' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://d426a943.sibforms.com https://sibforms.com https://www.googletagmanager.com 'unsafe-inline'; style-src 'self' https://cdn.jsdelivr.net https://sibforms.com 'unsafe-inline'; img-src 'self' https://raw.githubusercontent.com https://www.googletagmanager.com; font-src 'self' https://fonts.cdnfonts.com; connect-src 'self' https://region1.google-analytics.com; frame-src 'self' https://d426a943.sibforms.com; object-src 'self'; default-src 'self'; base-uri 'self'"
$cspLine = '        <add name="Content-Security-Policy-Report-Only" value="' + $cspDefault + '" />' + $nl
$expected2 = $base.Replace('      </customHeaders>', $cspLine + '      </customHeaders>')
if ($expected2 -eq $base) { 'RESULT|FAIL|c14-template-absent'; exit 1 }

$c = New-Case 'c14a' $base $utf8bom $true
$before = Sha $c.cfg
$r = Run $Script $c.root @('-Palier', '2')
Check ($r.code -eq 0) 'C14a palier 2 dry-run exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $c.cfg) -eq $before) 'C14a palier 2 dry-run writes nothing' 'file changed'
Check ($r.out.Contains('Content-Security-Policy-Report-Only') -and $r.out.Contains('DRY-RUN')) 'C14a palier 2 dry-run plans the entry' 'entry not named'
Check (-not $r.out.Contains('a changer : <httpCookies>')) 'C14a palier 2 leaves requireSSL alone' 'requireSSL planned'
Check ($r.out.Contains('Report-Only ne bloque RIEN')) 'C14a palier 2 restates that Report-Only blocks nothing' 'reminder absent'

$c = New-Case 'c14b' $base $utf8bom $true
$before = Sha $c.cfg
$r = Run $Script $c.root @('-Palier', '2', '-BackupDir', $c.bak, '-Apply')
$after = [System.IO.File]::ReadAllBytes($c.cfg)
$want = [byte[]](@(0xEF, 0xBB, 0xBF) + $utf8.GetBytes($expected2))
Check ($r.code -eq 0) 'C14b palier 2 apply exit 0' ('exit ' + $r.code + ' ' + $r.out)
Check ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String($want)) 'C14b palier 2 written bytes are exactly the expected ones' ('len ' + $after.Length + ' vs ' + $want.Length)
$txt2 = [System.Text.Encoding]::UTF8.GetString($after)
Check ($txt2.Contains('requireSSL="false"')) 'C14b palier 2 does not touch <httpCookies>' 'requireSSL changed'
Check (-not $txt2.Contains('X-Content-Type-Options')) 'C14b palier 2 does not add another header' 'extra header written'
Check ((BakCount $c.bak) -eq 1) 'C14b palier 2 keeps one backup' ('backups ' + (BakCount $c.bak))

$done = Sha $c.cfg
$nB = BakCount $c.bak
$r = Run $Script $c.root @('-Palier', '2', '-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 0 -and $r.out.Contains('DEJA PRESENT')) 'C14c second palier 2 apply says DEJA PRESENT' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $c.cfg) -eq $done -and (BakCount $c.bak) -eq $nB) 'C14c second palier 2 apply writes nothing and adds no backup' ('backups ' + (BakCount $c.bak))

function Check-CspRefusal([string]$name, [string]$text, [string]$label) {
    $c = New-Case $name $text $utf8 $true
    $before = Sha $c.cfg
    $r = Run $Script $c.root @('-Palier', '2', '-BackupDir', $c.bak, '-Apply')
    Check ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and -not $r.out.Contains('EFFECTUE') -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) $label ('exit ' + $r.code + ' ' + $r.out)
}
$cspOther = '        <add name="Content-Security-Policy-Report-Only" value="' + "default-src 'none'" + '" />' + $nl
Check-CspRefusal 'c14d' ($base.Replace($frame, $frame + $cspOther)) 'C14d une entree du meme nom avec une AUTRE valeur : REFUSE exit 2, fichier intact, aucune sauvegarde'
Check-CspRefusal 'c14e' ($base.Replace($frame, $frame + $cspOther + '        <remove name="Content-Security-Policy-Report-Only" />' + $nl)) 'C14e un <remove> du meme nom APRES son <add> : REFUSE exit 2, fichier intact'
$c = New-Case 'c14f1' $base $utf8 $true
$before = Sha $c.cfg
# a single space: PowerShell 5.1 drops an EMPTY argument of a native command, so the empty policy
# cannot travel through this harness - a blank one takes the same branch of the script.
$r = Run $Script $c.root @('-Palier', '2', '-CspPolicy', ' ')
Check ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and $r.out.Contains('vide') -and (Sha $c.cfg) -eq $before) 'C14f -CspPolicy vide (un espace) : REFUSE exit 2, fichier intact' ('exit ' + $r.code + ' ' + $r.out)
$c = New-Case 'c14f2' $base $utf8 $true
$r = Run $Script $c.root @('-Palier', '2', '-CspPolicy', 'script-src https://cdn.jsdelivr.net')
Check ($r.code -eq 2 -and $r.out.Contains('default-src')) 'C14f -CspPolicy sans default-src : REFUSE exit 2' ('exit ' + $r.code + ' ' + $r.out)
$c = New-Case 'c14f3' $base $utf8 $true
$r = Run $Script $c.root @('-Palier', '2', '-CspPolicy', "default-src 'self';")
Check ($r.code -eq 2 -and $r.out.Contains('directive vide')) 'C14f -CspPolicy finissant par ; : REFUSE exit 2' ('exit ' + $r.code + ' ' + $r.out)
# W2-49: two refusals of a value that had no case - a character an XML attribute cannot carry, and
# two ";" in a row (an empty directive in the middle of the policy).
$c = New-Case 'c14g' $base $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @('-Palier', '2', '-CspPolicy', "default-src 'self'; img-src <none>", '-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and $r.out.Contains('caractere impossible dans un attribut XML') -and -not $r.out.Contains('EFFECTUE') -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C14g -CspPolicy portant < : REFUSE exit 2, fichier intact, aucune sauvegarde' ('exit ' + $r.code + ' ' + $r.out)
$c = New-Case 'c14h' $base $utf8 $true
$before = Sha $c.cfg
$r = Run $Script $c.root @('-Palier', '2', '-CspPolicy', "default-src 'self';; img-src 'self'", '-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 2 -and $r.out.Contains('REFUSE (2)') -and $r.out.Contains('directive vide (deux ; de suite)') -and -not $r.out.Contains('EFFECTUE') -and (Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C14h -CspPolicy portant deux ; de suite : REFUSE exit 2, fichier intact, aucune sauvegarde' ('exit ' + $r.code + ' ' + $r.out)

# mutant 13: the palier 2 entry removed from the plan. The acceptance of C14a must go red.
$needle13 = "[ordered]@{ name = 'Content-Security-Policy-Report-Only'; value = `$CspPolicy }"
if (-not $srcText.Contains($needle13)) { 'RESULT|FAIL|mutant-needle-absent-13'; exit 1 }
$m13 = Join-Path $mutDir 'mutant13.ps1'
[System.IO.File]::WriteAllText($m13, $srcText.Replace($needle13, "[ordered]@{ name = 'X-Mutant-No-Csp'; value = `$CspPolicy }"), $bomEnc)
$c = New-Case 'c14m13' $base $utf8bom $true
$before = Sha $c.cfg
$r = Run $m13 $c.root @('-Palier', '2')
Check (-not ($r.code -eq 0 -and $r.out.Contains('Content-Security-Policy-Report-Only') -and (Sha $c.cfg) -eq $before)) 'C14 mutant 13 (entree du palier 2 retiree du plan) : echoue au critere d acceptation de C14a' ('exit ' + $r.code + ' ' + $r.out)

# mutants 14 and 15 (W2-49): ONE refusal of a value removed each. 14: < > & " - the value then makes
# the resulting text unparsable, which another guard refuses by name; 15: ";;" - the value is written.
$needle14 = 'if ($CspPolicy -match ''[<>&"]'') {'
$needle15 = 'if ($CspPolicy -match '';\s*;'') {'
$needle16 = 'if ($addNames -contains $rmName) {'
if (-not ($srcText.Contains($needle14) -and $srcText.Contains($needle15) -and $srcText.Contains($needle16))) { 'RESULT|FAIL|mutant-needle-absent-14-16'; exit 1 }
$m14 = Join-Path $mutDir 'mutant14.ps1'
[System.IO.File]::WriteAllText($m14, $srcText.Replace($needle14, 'if ($false) {'), $bomEnc)
$c = New-Case 'c14m14' $base $utf8 $true
$before = Sha $c.cfg
$r = Run $m14 $c.root @('-Palier', '2', '-CspPolicy', "default-src 'self'; img-src <none>", '-BackupDir', $c.bak, '-Apply')
Check (-not ($r.code -eq 2 -and $r.out.Contains('caractere impossible dans un attribut XML'))) 'C14 mutant 14 (le refus des caracteres < > & " retire) : echoue au critere d acceptation de C14g' ('exit ' + $r.code + ' ' + $r.out)
Check ((Sha $c.cfg) -eq $before -and (BakCount $c.bak) -eq 0) 'C14 mutant 14 : rien n est ecrit - le texte resultant n est pas analysable et il est refuse par son nom' 'file changed or backup written'
$m15 = Join-Path $mutDir 'mutant15.ps1'
[System.IO.File]::WriteAllText($m15, $srcText.Replace($needle15, 'if ($false) {'), $bomEnc)
$c = New-Case 'c14m15' $base $utf8 $true
$before = Sha $c.cfg
$r = Run $m15 $c.root @('-Palier', '2', '-CspPolicy', "default-src 'self';; img-src 'self'", '-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 0 -and $r.out.Contains('EFFECTUE') -and -not $r.out.Contains('REFUSE') -and (Sha $c.cfg) -cne $before) 'C14 mutant 15 (le refus de la directive vide retire) : la valeur passe et le fichier est ecrit - le mutant echoue au critere d acceptation de C14h' ('exit ' + $r.code + ' ' + $r.out)

# mutant 16 (P23-80, H1): the comparison of the names made case-SENSITIVE at read time (-ccontains).
# The <remove> of another case is no longer seen: a header that is not served is read "deja en place".
$m16 = Join-Path $mutDir 'mutant16.ps1'
[System.IO.File]::WriteAllText($m16, $srcText.Replace($needle16, 'if ($addNames -ccontains $rmName) {'), $bomEnc)
$c = New-Case 'c13m16' $caseText $utf8 $true
$before = Sha $c.cfg
$r = Run $m16 $c.root @('-BackupDir', $c.bak, '-Apply')
Check ($r.code -eq 0 -and $r.out.Contains('deja en place : <add name="X-Content-Type-Options" />') -and $r.out.Contains('EFFECTUE') -and -not $r.out.Contains('REFUSE') -and -not $r.out.Contains('ARRET INATTENDU') -and (Sha $c.cfg) -cne $before) 'C13 mutant 16 (comparaison des noms sensible a la casse, H1) : il dit deja en place un en-tete qui n est pas servi, et ecrit - le mutant echoue au critere d acceptation de C13e' ('exit ' + $r.code + ' ' + $r.out)

# ---- C10 no run printed the fake secret
Check (-not $script:Leaked) 'C10 no run printed the fake secret marker' 'marker printed'

''
'resultats : ' + $script:Runs + ' controle(s), ' + $script:Fails + ' echec(s)'
if ($script:Fails -gt 0) { 'RESULT|FAIL|' + $script:Fails + ' echec(s)'; exit 1 }
'RESULT|OK'
exit 0
