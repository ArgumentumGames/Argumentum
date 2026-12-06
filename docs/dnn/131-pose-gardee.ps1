<#
.SYNOPSIS
  #131 - a gated pose around 131-entetes-durcissement.ps1 -Apply: four gates that refuse BEFORE any
  write, then a verdict read on the CONTENT of the served file, never on an exit code.

.DESCRIPTION
  Why this launcher exists. The web2 tick fires at :47 and the write window (01:00-06:00 local)
  closes thirteen minutes later; one tool round trip measured 5 to 7 minutes on this seat on
  2026-12-06. A gesture that needs several turns therefore does not fit in the window. This launcher
  holds the gesture in ONE command, gates included, launched as the first call of the tick.

  Gates, in this order, each refusing before the next:
    0  local window 01:00-05:50 (only with -Apply)
    1  the tool is the one whose fingerprint is pinned (-ExpectedToolSha)
    2  the served web.config is the pinned one (-ExpectedSha / -ExpectedSize)
    3  the dry run of this instant equals the published reference (-Reference), clock line excepted,
       and the result it announces is the pinned one (-ResultSha / -ResultSize)
    4  the dry run wrote nothing (content and rights of the served file unchanged)
  Then the write, by the tool alone, -Apply -BackupDir <stamped backup directory>.
  The verdict is read on the CONTENT: the served file must equal the pinned result (EFFECTUE), the
  original (NON POSE), or there is an anomaly. An exit code alone never decides.

  The rights are compared by a FINGERPRINT of the descriptor (owner, group, inheritance flag,
  sorted rules -- the tool's own definition, 2398-acl-preserve.ps1), never by the raw SDDL text:
  its control flags (AI, AR) say how the DACL was built, not who may do what, and the write of an
  inherited file makes AI appear while the ACEs and the owner stay identical (ai-01, 2026-12-06).

  Without -Apply the launcher only runs gates 1 to 4 and never writes into the served root. It
  writes the reference (-SaveReference) and the apply log (LogDir), and nowhere else.

  Windows PowerShell 5.1, ASCII only in this file (no BOM: 5.1 reads it with the machine code page).
  The production values (paths, fingerprints) are NOT in this file: the caller passes them, holding
  them from its own measurement of the day.

.PARAMETER NowForTest
  Fixed clock 'yyyy-MM-dd HH:mm' for gate 0, used by the self-test ONLY. Never passed by a caller.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\131-pose-gardee.ps1 -Root <served root> `
    -Tool .\131-entetes-durcissement.ps1 -ExpectedToolSha <sha> -ExpectedSha <sha> -ExpectedSize 75125 `
    -ResultSha <sha> -ResultSize 75733 -Reference <file> -BackupRoot <outside the served tree> -SaveReference
#>
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [Parameter(Mandatory = $true)][string]$Tool,
    [Parameter(Mandatory = $true)][string]$ExpectedToolSha,
    [Parameter(Mandatory = $true)][string]$ExpectedSha,
    [Parameter(Mandatory = $true)][int]$ExpectedSize,
    [Parameter(Mandatory = $true)][string]$ResultSha,
    [Parameter(Mandatory = $true)][int]$ResultSize,
    [Parameter(Mandatory = $true)][string]$Reference,
    [Parameter(Mandatory = $true)][string]$BackupRoot,
    [string]$BackupName = 'pose-gardee',
    [string]$LogDir = '',
    [string]$Palier = '2',
    [switch]$Apply,
    [switch]$SaveReference,
    [string]$NowForTest = ''
)

$ErrorActionPreference = 'Stop'

function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }
function Refuse([string]$msg, [int]$code) {
    ''
    'REFUS (' + $code + ') : ' + $msg
    '=> rien n a ete ecrit par ce lanceur'
    exit $code
}
function Rights-FingerprintOfAcl($acl) {
    # The rights that MATTER, on the ACL object and not on the SDDL text: owner, group,
    # inheritance flag and the sorted rules. The control flags of the SDDL (AI, AR) are NOT
    # rights: they say how the DACL was built, not who may do what. Measured 2026-12-06
    # (ai-01, PR #2529): the write makes the flag AI appear on an inherited file, the ACEs and
    # the owner being identical -- comparing the raw SDDL then reads a rights change that is
    # not one. This is the very definition the tool uses (2398-acl-preserve.ps1), so the
    # launcher and the tool can no longer disagree about the same file.
    $ownerSid = $acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
    $groupSid = ''
    try { $groupSid = $acl.GetGroup([System.Security.Principal.SecurityIdentifier]).Value } catch { $groupSid = '' }
    $rules = @($acl.GetAccessRules($true, $true, [System.Security.Principal.SecurityIdentifier]) | ForEach-Object {
            '{0}|{1}|{2}|{3}' -f $_.IdentityReference.Value, [long]$_.FileSystemRights, [int]$_.AccessControlType, [int]$_.IsInherited
        } | Sort-Object)
    $text = 'O=' + $ownerSid + '|G=' + $groupSid + '|P=' + [int]$acl.AreAccessRulesProtected + '|' + ($rules -join ';')
    $h = [System.Security.Cryptography.SHA256]::Create()
    try { return ([System.BitConverter]::ToString($h.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($text))) -replace '-', '').ToLowerInvariant() }
    finally { $h.Dispose() }
}
function Rights-Fingerprint([string]$p) {
    return Rights-FingerprintOfAcl (Get-Acl -LiteralPath $p)
}
function Get-Pin([string]$p) {
    $i = Get-Item -LiteralPath $p
    return @{ size = $i.Length; sha = (Sha $p); rights = (Rights-Fingerprint $p); mtime = $i.LastWriteTime.ToString('yyyy-MM-dd HH:mm:ss') }
}
function Invoke-Tool([string[]]$extra) {
    if (-not $extra) { $extra = @() }
    $a = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', $Tool, '-Root', $Root, '-Palier', $Palier) + $extra
    $out = & powershell.exe @a | Out-String
    $code = $LASTEXITCODE
    $norm = @()
    foreach ($l in ($out -split "`r?`n")) {
        if ($l -eq '') { continue }
        if ($l.StartsWith('horloge ')) { $norm += 'horloge <fixe>' } else { $norm += $l.TrimEnd() }
    }
    return @{ code = $code; text = ($norm -join "`n") }
}

if (-not $LogDir) { $LogDir = Split-Path -Parent ([System.IO.Path]::GetFullPath($Reference)) }
$ExpectedToolSha = $ExpectedToolSha.ToLowerInvariant()
$ExpectedSha = $ExpectedSha.ToLowerInvariant()
$ResultSha = $ResultSha.ToLowerInvariant()

if ($NowForTest) { $t0 = [datetime]::ParseExact($NowForTest, 'yyyy-MM-dd HH:mm', [System.Globalization.CultureInfo]::InvariantCulture) }
else { $t0 = Get-Date }
'horloge ' + $t0.ToString('yyyy-MM-dd HH:mm:ss') + ' | mode ' + $(if ($Apply) { 'APPLY' } else { 'ESSAI (aucune ecriture)' }) + ' | racine ' + $Root

# ---- gate 0: the window (01:00-05:50 local), only when writing
if ($Apply) {
    $min = $t0.Hour * 60 + $t0.Minute
    if ($min -lt 60 -or $min -ge 350) { Refuse ('hors fenetre 01:00-05:50 locale : ' + $t0.ToString('HH:mm')) 10 }
}

# ---- gate 1: the tool is the reviewed one (fingerprint pinned)
if (-not (Test-Path -LiteralPath $Tool -PathType Leaf)) { Refuse ('outil introuvable : ' + $Tool) 11 }
$toolSha = Sha $Tool
if ($toolSha -cne $ExpectedToolSha) { Refuse ('l outil differe de son empreinte epinglee : ' + $toolSha) 11 }

# ---- gate 2: the served file is the pinned one
$cfg = Join-Path $Root 'web.config'
if (-not (Test-Path -LiteralPath $cfg -PathType Leaf)) { Refuse ('web.config introuvable : ' + $cfg) 12 }
$pin0 = Get-Pin $cfg
if ($pin0.size -ne $ExpectedSize -or $pin0.sha -cne $ExpectedSha) { Refuse ('le fichier servi differe de l epingle : ' + $pin0.size + ' o ' + $pin0.sha + ' (epingle ' + $ExpectedSize + ' o ' + $ExpectedSha.Substring(0, 16) + ')') 12 }
'porte 2 OK : epingle ' + $pin0.size + ' o ' + $pin0.sha.Substring(0, 16) + ' | droits ' + $pin0.rights.Substring(0, 16) + ' | mtime ' + $pin0.mtime

# ---- gate 3: the dry run of this instant equals the published reference, clock line excepted
$dry = Invoke-Tool @()
if ($dry.code -ne 0) { Refuse ('l essai a blanc sort ' + $dry.code + ' au lieu de 0') 13 }
if ($SaveReference) {
    [System.IO.File]::WriteAllText($Reference, $dry.text + "`n", (New-Object System.Text.UTF8Encoding($false)))
    'reference ecrite : ' + $Reference
}
if (-not (Test-Path -LiteralPath $Reference -PathType Leaf)) { Refuse ('reference absente : ' + $Reference + ' -- la poser d abord par -SaveReference') 13 }
$ref = ([System.IO.File]::ReadAllText($Reference)) -replace "`r`n", "`n"
$a1 = $dry.text.Split("`n")
$b1 = $ref.TrimEnd("`n").Split("`n")
$diff = -1
if ($a1.Count -ne $b1.Count) { $diff = [math]::Min($a1.Count, $b1.Count) }
else { for ($i = 0; $i -lt $a1.Count; $i++) { if ($a1[$i] -cne $b1[$i]) { $diff = $i; break } } }
if ($diff -ge 0) {
    $la = $(if ($diff -lt $a1.Count) { $a1[$diff] } else { '<absente>' })
    $lb = $(if ($diff -lt $b1.Count) { $b1[$diff] } else { '<absente>' })
    Refuse ('l essai a blanc differe de la reference (ligne ' + ($diff + 1) + ') | maintenant : ' + $la + ' | reference : ' + $lb) 13
}
# the result the dry run announces must be the pinned result
$m = [regex]::Match($dry.text, 'empreinte du fichier resultant : sha256 ([0-9a-f]{64})')
$s = [regex]::Match($dry.text, 'taille : (\d+) o -> (\d+) o')
if (-not $m.Success -or -not $s.Success) { Refuse 'l essai a blanc n annonce ni empreinte ni taille de resultat' 13 }
if ($m.Groups[1].Value -cne $ResultSha -or [int]$s.Groups[2].Value -ne $ResultSize -or [int]$s.Groups[1].Value -ne $ExpectedSize) {
    Refuse ('le resultat annonce par l essai a blanc differe du resultat epingle : ' + $s.Groups[1].Value + ' o -> ' + $s.Groups[2].Value + ' o ' + $m.Groups[1].Value) 13
}
'porte 3 OK : essai a blanc = reference (' + $a1.Count + ' lignes) | resultat attendu ' + $ExpectedSize + ' o -> ' + $ResultSize + ' o ' + $ResultSha.Substring(0, 16)

# ---- gate 4: the dry run wrote nothing
$pin1 = Get-Pin $cfg
if ($pin1.sha -cne $ExpectedSha) { Refuse 'le fichier servi a bouge pendant l essai a blanc -- arret' 14 }
if ($pin1.rights -cne $pin0.rights) { Refuse 'les droits du fichier servi ont bouge pendant l essai a blanc (proprietaire, groupe, heritage, regles) -- arret' 14 }

''
if (-not $Apply) {
    'PORTES OK (fenetre non verifiee : mode essai) -- ESSAI : rien n a ete ecrit'
    exit 0
}
'PORTES OK : fenetre, outil, epingle, essai a blanc = reference, epingle apres le blanc'

# ---- the write: by the reviewed tool only
$stamp = [DateTimeOffset]::UtcNow.ToString('yyyyMMddTHHmmssZ')
$dir = Join-Path $BackupRoot ($BackupName + '-' + $stamp)
$ap = Invoke-Tool @('-BackupDir', $dir, '-Apply')
$log = Join-Path $LogDir ('pose-gardee-' + $stamp + '.log')
[System.IO.File]::WriteAllText($log, $ap.text + "`n", (New-Object System.Text.UTF8Encoding($false)))
''
'--- sortie de l outil (journal : ' + $log + ') ---'
$ap.text
'--- fin de la sortie de l outil (exit ' + $ap.code + ') ---'
''

# ---- verdict on the content
$pin2 = Get-Pin $cfg
if ($pin2.sha -ceq $ResultSha -and $pin2.size -eq $ResultSize) {
    $warn = @()
    if ($ap.code -ne 0) { $warn += ('l outil a sorti ' + $ap.code + ' alors que le contenu est le resultat valide') }
    if ($pin2.rights -cne $pin0.rights) { $warn += 'les droits du fichier ne sont pas ceux d avant l ecriture' }
    $bakOk = $false
    $bakName = ''
    if (Test-Path -LiteralPath $dir -PathType Container) {
        foreach ($b in (Get-ChildItem -LiteralPath $dir -Filter '*.bak' -File)) {
            if ($b.Length -eq $ExpectedSize -and (Sha $b.FullName) -ceq $ExpectedSha) { $bakOk = $true; $bakName = $b.FullName }
        }
    }
    if (-not $bakOk) { $warn += 'AUCUNE sauvegarde identique a l original dans ' + $dir }
    'EFFECTUE : web.config servi ' + $ExpectedSize + ' o -> ' + $pin2.size + ' o | sha256 ' + $pin2.sha.Substring(0, 16) + ' | droits identiques : ' + ($pin2.rights -ceq $pin0.rights) + ' ' + $pin2.rights.Substring(0, 16) + ' | sauvegarde valide : ' + $bakOk + ' ' + $bakName
    'redemarrage du domaine d application attendu (pas d iisreset) | retour arriere : Copy-Item -LiteralPath "' + $bakName + '" -Destination "' + $cfg + '" -Force'
    foreach ($w in $warn) { 'ATTENTION : ' + $w }
    if ($warn.Count -gt 0) { exit 3 }
    exit 0
}
if ($pin2.sha -ceq $ExpectedSha) {
    'NON POSE : le fichier servi est identique a l original (' + $pin2.sha.Substring(0, 16) + ') | l outil a sorti ' + $ap.code + ' | sauvegarde : ' + $dir
    exit 4
}
'ANOMALIE : le fichier servi n est NI l original NI le resultat valide | taille ' + $pin2.size + ' o | sha256 ' + $pin2.sha
'controle immediat du site requis ; sauvegarde d origine a chercher dans : ' + $dir
exit 5
