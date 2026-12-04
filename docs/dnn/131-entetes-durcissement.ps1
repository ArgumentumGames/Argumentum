<#
.SYNOPSIS
  #131 (P23-65, P23-73, P23-67) - harden the response headers and the cookies of the served web.config of a DNN webroot.

.DESCRIPTION
  Dry-run by default: NOTHING is written unless -Apply is given.
  On the model of 2398-remede-codedom.ps1 (encoding and bytes kept, security descriptor put back,
  atomic write, backup outside the served tree).

  Palier 1 (default):
    - <system.webServer><httpProtocol><customHeaders> gains
        <add name="X-Content-Type-Options" value="nosniff" />
        <add name="Referrer-Policy" value="strict-origin-when-cross-origin" />   (or -ReferrerPolicy)
      Existing entries are never rewritten: a same-named entry with another value REFUSES the run.
    - <system.web><httpCookies requireSSL="..."> is set to "true". The node must already exist.

  Palier 2 (-Palier 2): Content-Security-Policy-Report-Only, one entry whose value is -CspPolicy.
    The default is the value measured by P23-66 (2026-12-04, 88 pages, read only), copied verbatim
    from docs/dnn/131-p23-66-origines-csp-2026-12-04.md. Report-Only blocks nothing: without
    report-to / report-uri its reports reach the browser console only, and no collection point has
    been chosen. The value is written verbatim or refused, never repaired: empty, off the printable
    ASCII range, a character an XML attribute cannot carry, no default-src, or an empty directive
    (two ";" in a row) is REFUSED (exit 2). This palier touches neither <httpCookies> nor
    <anonymousIdentification>. A blocking Content-Security-Policy entry is not its business: the two
    headers coexist and a browser applies both.

  Palier 3 (-Palier 3): HSTS, <add name="Strict-Transport-Security" value="max-age=N" />.
    N is -HstsMaxAge (300, 86400 or 31536000). Without -HstsConfirmeCertificat N is CAPPED at 300:
    a longer max-age is remembered by the browsers and cannot be taken back, so it is given only
    once the certificate of every served name is known to renew automatically.
    Never includeSubDomains, never preload.

  Palier anonymousIdentification (-Palier anonymousIdentification), P23-73: that change ALONE.
    <system.web><anonymousIdentification cookieRequireSSL="false"> becomes cookieRequireSSL="true".
    Nothing else is read or written: no header entry, no other attribute. The element must be
    there exactly once, under <configuration><system.web>, carrying the attribute with the value
    "false": absent, duplicated, already "true", placed elsewhere, or with another value REFUSES
    the run (exit 2). One -Palier per run: this one is never combined with another.

  How the edit is made:
    - the file is decoded with its own encoding (UTF-8 with or without BOM, UTF-16 LE or BE),
      the decoded text is re-encoded and compared with the original bytes: any difference
      refuses the run, so every byte outside the added lines and the changed attribute stays
      identical (line endings included);
    - the resulting text is parsed and checked before any write: the entries of <customHeaders>
      are the old ones in their order followed by the new ones, httpCookies has requireSSL="true",
      element count +N, attribute count +2N, same top-level elements, and taking the edits back
      out gives the original text again. For the palier anonymousIdentification (N = 0) the two
      documents are also compared node by node: ONE difference is allowed, the value of
      cookieRequireSSL, and the gap between the two texts is exactly "false" -> "true";
    - the write is a temporary file written in -BackupDir (outside the served tree, same volume)
      and replaced into place atomically, after a byte-verified backup OUTSIDE the served tree;
    - the SECURITY DESCRIPTOR of the file is captured before the write and put back after it
      (module 2398-acl-preserve.ps1, to copy next to this script): "descriptor after ==
      descriptor before" is a condition of SUCCESS and of the automatic rollback.

  Paliers 1 and 3: requested changes already in place are skipped; when all are in place,
  the script says DEJA PRESENT and exits 0 without writing or backup. The anonymousIdentification
  palier instead refuses an already true value (exit 2).

  The order of the document decides what is served (P23-67): the children of <customHeaders> are
  applied one after the other and the last one about a name wins. A <remove> standing AFTER the
  <add> of a wanted name takes that header away although its <add> is there: REFUSED, never read
  "deja en place". A <remove> standing BEFORE the <add> of the same name is harmless, and so is a
  <remove> without any <add> of that name (the new entry goes after it, as every new entry does).

  The rule of case is explicit (P23-67): only the lower-case "add", "remove" and "clear" are known
  inside <customHeaders>. <ADD>, <REMOVE>, <CLEAR> and any other spelling are refused like an
  unknown child. That IIS reads a tag whatever its case is supposed, not measured here.

  Cases NOT covered, REFUSED (exit 2): no <customHeaders>, no <httpCookies>, an empty
  <customHeaders />, requireSSL with another value than true/false, a same-named header with
  another value, a wanted header whose <remove> stands after its <add>, a tag of <customHeaders>
  not written in lower case, a HSTS max-age above 300 without -HstsConfirmeCertificat; for the
  palier anonymousIdentification: no, two or misplaced <anonymousIdentification>, cookieRequireSSL
  already "true", absent, or with another value than "false".

  Stated side effect of -Apply: the change of web.config restarts the application domain of the
  site (a few seconds of cold start). It is NOT an iisreset and never touches IIS.

  Nothing of the file is printed except the added lines: no connection string, no key.

.PARAMETER Root
  The served webroot: the directory that holds web.config and bin\.

.PARAMETER Palier
  1 (default): nosniff, Referrer-Policy, requireSSL. 3: HSTS only.
  2: Content-Security-Policy-Report-Only only, with the value of -CspPolicy.
  anonymousIdentification: cookieRequireSSL="true" on <anonymousIdentification>, nothing else.

.PARAMETER CspPolicy
  Value of the Content-Security-Policy-Report-Only entry (palier 2). Default: the value measured by
  P23-66 and written in docs/dnn/131-p23-66-origines-csp-2026-12-04.md, directive for directive.
  Given as one string, directives separated by "; ". Written verbatim or refused, never repaired.

.PARAMETER ReferrerPolicy
  Value of the Referrer-Policy entry. Default: strict-origin-when-cross-origin.

.PARAMETER HstsMaxAge
  max-age of the HSTS entry, in seconds: 300 (default), 86400 or 31536000.

.PARAMETER HstsConfirmeCertificat
  Allows a HSTS max-age above 300 s. Give it only once the certificate of every served name is
  known to renew automatically (measured, not supposed).

.PARAMETER Apply
  Write. Without it the script only reports what it would do.

.PARAMETER BackupDir
  Directory of the backup, mandatory with -Apply, must be outside -Root. The backup holds
  the real web.config (secrets included): never in a served or shared tree, never attached.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\131-entetes-durcissement.ps1 -Root C:\Production\Argumentum\staging-1041\DNNPlatform
.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\131-entetes-durcissement.ps1 -Root C:\Production\Argumentum\staging-1041\DNNPlatform -BackupDir C:\Production\Argumentum\backups-131 -Apply
.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\131-entetes-durcissement.ps1 -Root C:\Production\Argumentum\staging-1041\DNNPlatform -Palier anonymousIdentification -BackupDir C:\Production\Argumentum\backups-131 -Apply
#>
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [ValidateSet('1', '2', '3', 'anonymousIdentification')][string]$Palier = '1',
    # P23-66, measured 2026-12-04 on 88 served pages (read only). Verbatim: see the doc named above.
    [string]$CspPolicy = "script-src 'self' https://cdn.jsdelivr.net https://cdnjs.cloudflare.com https://d426a943.sibforms.com https://sibforms.com https://www.googletagmanager.com 'unsafe-inline'; style-src 'self' https://cdn.jsdelivr.net https://sibforms.com 'unsafe-inline'; img-src 'self' https://raw.githubusercontent.com https://www.googletagmanager.com; font-src 'self' https://fonts.cdnfonts.com; connect-src 'self' https://region1.google-analytics.com; frame-src 'self' https://d426a943.sibforms.com; object-src 'self'; default-src 'self'; base-uri 'self'",
    [ValidateSet('no-referrer', 'no-referrer-when-downgrade', 'same-origin', 'strict-origin', 'strict-origin-when-cross-origin')]
    [string]$ReferrerPolicy = 'strict-origin-when-cross-origin',
    [ValidateSet(300, 86400, 31536000)][int]$HstsMaxAge = 300,
    [switch]$HstsConfirmeCertificat,
    [switch]$Apply,
    [string]$BackupDir = ''
)

$ErrorActionPreference = 'Stop'
# Any unexpected error ends here: never a stack trace without a verdict on web.config.
$script:Written = $false
$script:Tmp = ''
trap {
    $state = 'web.config non modifie'
    if ($script:Written) { $state = 'ATTENTION : l ecriture avait eu lieu - controle immediat du site et de web.config' }
    if ($script:Tmp -and (Test-Path -LiteralPath $script:Tmp)) {
        Remove-Item -LiteralPath $script:Tmp -Force -ErrorAction SilentlyContinue
        'fichier temporaire retire : ' + $script:Tmp
    }
    ''
    'ARRET INATTENDU (1) : ' + $_.Exception.GetType().Name + ' : ' + $_.Exception.Message
    '=> ' + $state
    exit 1
}

function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }
function B64([byte[]]$b) { [System.Convert]::ToBase64String($b) }
function Refuse([string]$msg, [int]$code) {
    ''
    'REFUSE (' + $code + ') : ' + $msg
    '=> rien n a ete ecrit'
    exit $code
}

# ---------------------------------------------------------------- what is asked
$anon = ($Palier -eq 'anonymousIdentification')
if ($Palier -eq '1') {
    $wanted = @(
        [ordered]@{ name = 'X-Content-Type-Options'; value = 'nosniff' }
        [ordered]@{ name = 'Referrer-Policy';        value = $ReferrerPolicy }
    )
} elseif ($anon) {
    $wanted = @()   # that palier adds no header entry
} elseif ($Palier -eq '2') {
    # The value is written verbatim into the attribute of one <add>, or refused: never repaired,
    # never trimmed. Nothing here may be loosened silently - a CSP is a security policy.
    if (-not $CspPolicy -or $CspPolicy.Trim().Length -eq 0) { Refuse 'palier 2 : -CspPolicy est vide' 2 }
    if ($CspPolicy -cne $CspPolicy.Trim()) { Refuse 'palier 2 : -CspPolicy porte un espace au debut ou a la fin' 2 }
    if ($CspPolicy -notmatch '^[\x20-\x7E]+$') { Refuse 'palier 2 : -CspPolicy porte un caractere hors ASCII imprimable (tabulation, saut de ligne, caractere accentue)' 2 }
    # " < > & are refused by XML itself; a double quote would close the attribute. Refused here,
    # by name, rather than by the parser two hundred lines further.
    if ($CspPolicy -match '[<>&"]') { Refuse 'palier 2 : -CspPolicy porte < > & ou " : caractere impossible dans un attribut XML' 2 }
    if ($CspPolicy -notmatch '(^|;\s*)default-src ') { Refuse 'palier 2 : -CspPolicy ne porte pas de directive default-src' 2 }
    if ($CspPolicy -match ';\s*;') { Refuse 'palier 2 : -CspPolicy porte une directive vide (deux ; de suite)' 2 }
    if ($CspPolicy -match ';\s*$') { Refuse 'palier 2 : -CspPolicy se termine par un ; - directive vide' 2 }
    $wanted = @(
        [ordered]@{ name = 'Content-Security-Policy-Report-Only'; value = $CspPolicy }
    )
} else {
    if ($HstsMaxAge -gt 300 -and -not $HstsConfirmeCertificat) {
        Refuse ('HSTS max-age=' + $HstsMaxAge + ' sans -HstsConfirmeCertificat : plafond 300 s (un max-age long est retenu par les navigateurs et ne se reprend pas)') 2
    }
    $wanted = @(
        [ordered]@{ name = 'Strict-Transport-Security'; value = 'max-age=' + $HstsMaxAge }
    )
}

$aclModule = Join-Path $PSScriptRoot '2398-acl-preserve.ps1'
if (-not (Test-Path -LiteralPath $aclModule -PathType Leaf)) { Refuse ('module de descripteur absent : 2398-acl-preserve.ps1 (a copier avec ce script) : ' + $aclModule) 2 }
. $aclModule

$mode = 'DRY-RUN (aucune ecriture)'
if ($Apply) { $mode = 'APPLY' }
'horloge ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion + ' | mode ' + $mode + ' | palier ' + $Palier

# ---------------------------------------------------------------- preconditions
$Root = (Resolve-Path -LiteralPath $Root).ProviderPath.TrimEnd('\')
$cfg = Join-Path $Root 'web.config'
'webroot : ' + $Root
if (-not (Test-Path -LiteralPath $cfg -PathType Leaf)) { Refuse ('web.config absent : ' + $cfg) 2 }
if (-not (Test-Path -LiteralPath (Join-Path $Root 'bin\DotNetNuke.dll'))) { Refuse ('pas une racine DNN (bin\DotNetNuke.dll absent) : ' + $Root) 2 }

# ---------------------------------------------------------------- bytes, encoding, round trip
$oldBytes = [System.IO.File]::ReadAllBytes($cfg)
$fi = Get-Item -LiteralPath $cfg
$enc = $null; $encName = ''
if ($oldBytes.Length -ge 3 -and $oldBytes[0] -eq 0xEF -and $oldBytes[1] -eq 0xBB -and $oldBytes[2] -eq 0xBF) {
    $enc = New-Object System.Text.UTF8Encoding($true, $true); $encName = 'UTF-8 avec BOM'
} elseif ($oldBytes.Length -ge 2 -and $oldBytes[0] -eq 0xFF -and $oldBytes[1] -eq 0xFE) {
    if ($oldBytes.Length -ge 4 -and $oldBytes[2] -eq 0 -and $oldBytes[3] -eq 0) { Refuse 'encodage UTF-32 non gere' 2 }
    $enc = New-Object System.Text.UnicodeEncoding($false, $true, $true); $encName = 'UTF-16 LE avec BOM'
} elseif ($oldBytes.Length -ge 2 -and $oldBytes[0] -eq 0xFE -and $oldBytes[1] -eq 0xFF) {
    $enc = New-Object System.Text.UnicodeEncoding($true, $true, $true); $encName = 'UTF-16 BE avec BOM'
} else {
    $enc = New-Object System.Text.UTF8Encoding($false, $true); $encName = 'UTF-8 sans BOM'
}
try { $text = $enc.GetString($oldBytes) } catch { Refuse ('encodage non decodable (' + $encName + ') : ' + $_.Exception.Message) 2 }
if ($text.Length -gt 0 -and [int][char]$text[0] -eq 0xFEFF) { $text = $text.Substring(1) }
$crN = ([regex]::Matches($text, "`r")).Count
$lfN = ([regex]::Matches($text, "`n")).Count
$nl = "`n"
if ($crN -gt 0 -and $crN -eq $lfN) { $nl = "`r`n" }
'web.config : ' + $oldBytes.Length + ' o | ' + $encName + ' | CR ' + $crN + ' / LF ' + $lfN + ' | ' + $fi.LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | attributs ' + $fi.Attributes + ' | sha256 ' + (Sha $cfg)
$roundTrip = [byte[]]($enc.GetPreamble() + $enc.GetBytes($text))
if ((B64 $roundTrip) -ne (B64 $oldBytes)) { Refuse 'le texte decode ne se re-encode pas a l identique : ecriture refusee' 2 }
'aller-retour d encodage : identique (' + $roundTrip.Length + ' o)'
$decl = ''
if ($text -match '^\s*<\?xml\s[^>]*?encoding\s*=\s*"?([A-Za-z0-9._\-]+)') { $decl = $Matches[1] }
$declOk = $true
if ($decl) {
    if ($encName -like 'UTF-16 LE*') { $declOk = ($decl -match '^(utf-16|utf-16le|unicode)$') }
    elseif ($encName -like 'UTF-16 BE*') { $declOk = ($decl -match '^(utf-16|utf-16be)$') }
    else { $declOk = ($decl -match '^(utf-8|utf8)$') }
}
if (-not $declOk) { Refuse ('declaration d encodage incoherente avec les octets (declare ' + $decl + ', octets ' + $encName + ') : fichier non reecrit') 2 }

# ---------------------------------------------------------------- structure of the current file
$xml = New-Object System.Xml.XmlDocument
$xml.XmlResolver = $null
$xml.PreserveWhitespace = $true
try { $xml.LoadXml($text) } catch { Refuse ('XML non analysable : ' + $_.Exception.Message) 2 }
if ($xml.DocumentElement.Name -ne 'configuration') { Refuse ('element racine inattendu : <' + $xml.DocumentElement.Name + '>') 2 }
$topOld = @($xml.DocumentElement.ChildNodes | Where-Object { $_.NodeType -eq 'Element' } | ForEach-Object { $_.LocalName })
$elemOld = @($xml.SelectNodes('//*')).Count
$attrOld = @($xml.SelectNodes('//@*')).Count
# <customHeaders> is read by the two header paliers only: anonymousIdentification never is.
$oldAdds = @()
# names of the wanted headers whose <remove> stands AFTER their <add> (P23-67): not served
$removedAfter = @()
if (-not $anon) {
    $ch = $xml.SelectSingleNode('/configuration/system.webServer/httpProtocol/customHeaders')
    if (-not $ch) { Refuse 'pas de <system.webServer><httpProtocol><customHeaders> dans ce web.config : cas non couvert - remonter a ai-01' 2 }
    if ($ch.IsEmpty) { Refuse '<customHeaders> vide (<customHeaders />) : cas non couvert - remonter a ai-01' 2 }
    $oldAdds = @($ch.SelectNodes('add'))
    # LocalName, never Name: on an XmlElement PowerShell's .Name is the ADAPTED attribute "name"
    # (measured 2026-12-01: <add name="X-Frame-Options"> read as an element named X-Frame-Options).
    # <remove> and <clear> are left exactly where they are (measured 2026-12-01 by web2: the served file
    # opens its <customHeaders> with 3 <remove>). The new entries go AFTER the last existing child, so
    # that no <remove> placed before them can cancel them.
    # -cne, never -ne: the rule of case is EXPLICIT. Only the lower-case "add", "remove" and "clear" are
    # known. PowerShell's -ne ignores the case, the XPath above ('add') does not: with -ne an upper-case
    # <REMOVE> or <CLEAR> passed as known while <ADD> was refused (measured 2026-12-01 by po-2024).
    $chOther = @($ch.ChildNodes | Where-Object { $_.NodeType -eq 'Element' -and $_.LocalName -cne 'add' -and $_.LocalName -cne 'remove' -and $_.LocalName -cne 'clear' })
    if ($chOther.Count -gt 0) {
        Refuse ('<customHeaders> contient ' + $chOther.Count + ' element(s) inconnus (<' + $chOther[0].LocalName + '>) : cas non couvert - remonter a ai-01') 2
    }
    # The order of the document decides what is served: the children of <customHeaders> are applied one
    # after the other, the last one about a name wins. A <remove> standing AFTER the <add> of the same
    # name takes that header away although its <add> is there: such a wanted name is refused by the plan
    # below, never read "deja en place". Before the <add>, or without any <add> of that name, a <remove>
    # is harmless. Measured 2026-12-04 on the served file (read only): its 5 <remove> all stand before
    # the <add> of the same names, and every tag is lower case.
    $addNames = @()
    foreach ($el in @($ch.ChildNodes | Where-Object { $_.NodeType -eq 'Element' })) {
        if ($el.LocalName -ceq 'add') { $addNames += $el.GetAttribute('name') }
        elseif ($el.LocalName -ceq 'remove') {
            $rmName = $el.GetAttribute('name')
            if ($addNames -contains $rmName) { $removedAfter += $rmName }
        }
    }
}

# ---------------------------------------------------------------- the plan (idempotence)
$toAdd = New-Object 'System.Collections.Generic.List[object]'
$deja = 0
foreach ($w in $wanted) {
    $same = @($oldAdds | Where-Object { $_.GetAttribute('name') -ieq $w.name })
    # A <remove> of that name stands AFTER its <add>: the header is not served, although this <add> is
    # here. Refused, never read "deja en place" and never doubled by a second <add> (P23-67).
    if ($same.Count -gt 0 -and ($removedAfter -contains $w.name)) {
        Refuse ('<customHeaders> porte un <remove name="' + $w.name + '"> APRES le <add> du meme nom : cet en-tete n est pas servi, les enfants sont appliques dans l ordre du document - cas non couvert, le script ne reecrit aucune entree existante - remonter a ai-01') 2
    }
    if ($same.Count -eq 0) { $toAdd.Add($w); continue }
    if ($same.Count -gt 1) { Refuse ('<customHeaders> porte ' + $same.Count + ' entrees du meme nom : ' + $w.name) 2 }
    if ($same[0].GetAttribute('value') -cne $w.value) {
        Refuse ('une entree <add name="' + $w.name + '"> existe deja avec une autre valeur : cas non couvert, le script ne reecrit aucune entree existante - remonter a ai-01') 2
    }
    'deja en place : <add name="' + $w.name + '" />'
    $deja++
}
$needSsl = $false
if ($Palier -eq '1') {
    $ck = $xml.SelectSingleNode('/configuration/system.web/httpCookies')
    if (-not $ck) { Refuse 'pas de <system.web><httpCookies> dans ce web.config : cas non couvert - remonter a ai-01' 2 }
    $ssl = $ck.GetAttribute('requireSSL')
    if ($ssl -eq 'true') { 'deja en place : <httpCookies requireSSL="true" />'; $deja++ }
    elseif ($ssl -eq 'false') { $needSsl = $true }
    else { Refuse ('<httpCookies requireSSL="' + $ssl + '"> : cas non couvert (attendu "true" ou "false") - remonter a ai-01') 2 }
}
# anonymousIdentification: exactly one element, under <configuration><system.web>, its attribute at "false".
# Nothing is ADDED there: a file without the element, or without the attribute, is not this palier's case.
$needAnon = $false
if ($anon) {
    $anonNodes = @($xml.SelectNodes('//anonymousIdentification'))
    if ($anonNodes.Count -eq 0) { Refuse 'pas de <anonymousIdentification> dans ce web.config : cas non couvert - remonter a ai-01' 2 }
    if ($anonNodes.Count -gt 1) { Refuse ('<anonymousIdentification> present ' + $anonNodes.Count + ' fois : cas non couvert - remonter a ai-01') 2 }
    if (-not $xml.SelectSingleNode('/configuration/system.web/anonymousIdentification')) { Refuse '<anonymousIdentification> hors de <configuration><system.web> : cas non couvert - remonter a ai-01' 2 }
    $cookieSsl = $anonNodes[0].GetAttribute('cookieRequireSSL')
    if ($cookieSsl -ceq 'true') { Refuse '<anonymousIdentification cookieRequireSSL="true"> : deja a "true", rien a changer' 2 }
    if ($cookieSsl -cne 'false') { Refuse '<anonymousIdentification> sans cookieRequireSSL="false" (attribut absent, ou d une autre valeur) : cas non couvert - remonter a ai-01' 2 }
    $needAnon = $true
}
if ($toAdd.Count -eq 0 -and -not $needSsl -and -not $needAnon) {
    ''
    'DEJA PRESENT : les ' + $deja + ' changement(s) demande(s) sont deja en place - rien a faire'
    '=> rien n a ete ecrit (sortie 0)'
    exit 0
}

# ---------------------------------------------------------------- where to splice
$lineStarts = New-Object 'System.Collections.Generic.List[int]'
$lineStarts.Add(0)
for ($i = 0; $i -lt $text.Length; $i++) {
    if ($text[$i] -eq "`n") { $lineStarts.Add($i + 1) }
    elseif ($text[$i] -eq "`r" -and ($i + 1 -ge $text.Length -or $text[$i + 1] -ne "`n")) { $lineStarts.Add($i + 1) }
}
function Get-Offset([int]$line, [int]$col, [string]$mustStart) {
    $base = $script:lineStarts[$line - 1] + ($col - 1)
    # the reader may report the column of "<" or of the tag name: both are accepted, nothing else
    for ($k = -1; $k -lt 3; $k++) {
        $o = $base + $k
        if ($o -ge 0 -and $o -lt $script:text.Length -and $script:text.Substring($o).StartsWith($mustStart)) { return $o }
    }
    return -1
}
# The end (">") of the start tag opened at $from, quotes respected: a ">" inside an attribute
# value does not end the tag.
function Get-TagEnd([string]$t, [int]$from) {
    $q = [char]0
    for ($i = $from; $i -lt $t.Length; $i++) {
        $c = $t[$i]
        if ($q -ne [char]0) { if ($c -eq $q) { $q = [char]0 } }
        elseif ($c -eq '"' -or $c -eq "'") { $q = $c }
        elseif ($c -eq '>') { return $i }
    }
    return -1
}
# One attribute of a start tag ($tag runs from "<" to ">" inclusive), found by walking the
# attributes one by one: a look-alike inside the VALUE of another attribute is never taken for
# the attribute. Returns $null when $attr is not there, or when the tag is not a plain list of
# name="value" attributes.
function Find-Attr([string]$tag, [string]$attr) {
    $blank = @(' ', "`t", "`r", "`n")
    $stop = @(' ', "`t", "`r", "`n", '=', '/', '>')
    $i = 1
    while ($i -lt $tag.Length -and $tag[$i] -notin $blank -and $tag[$i] -ne '/' -and $tag[$i] -ne '>') { $i++ }
    while ($i -lt $tag.Length) {
        while ($i -lt $tag.Length -and $tag[$i] -in $blank) { $i++ }
        if ($i -ge $tag.Length -or $tag[$i] -eq '/' -or $tag[$i] -eq '>') { break }
        $nameAt = $i
        while ($i -lt $tag.Length -and $tag[$i] -notin $stop) { $i++ }
        $name = $tag.Substring($nameAt, $i - $nameAt)
        while ($i -lt $tag.Length -and $tag[$i] -in $blank) { $i++ }
        if ($i -ge $tag.Length -or $tag[$i] -ne '=') { return $null }
        $i++
        while ($i -lt $tag.Length -and $tag[$i] -in $blank) { $i++ }
        if ($i -ge $tag.Length -or ($tag[$i] -ne '"' -and $tag[$i] -ne "'")) { return $null }
        $q = $tag[$i]
        $i++
        $valAt = $i
        while ($i -lt $tag.Length -and $tag[$i] -ne $q) { $i++ }
        if ($i -ge $tag.Length) { return $null }
        if ($name -ceq $attr) { return @{ offset = $nameAt; length = ($i + 1 - $nameAt); valueOffset = $valAt; valueLength = ($i - $valAt) } }
        $i++
    }
    return $null
}
# Two documents node by node (elements, their attributes in order, text, comments): returns the
# number of structural differences (another node, name, attribute or child count, text) and
# counts in $script:anDiff every attribute whose VALUE differs, the last one named in
# $script:anDiffWhere (element and attribute names only, never a value). get_Name() and never
# .Name: on an XmlElement PowerShell's .Name is the adapted attribute "name" (see above).
function Compare-Trees($a, $b) {
    if ($a.NodeType -ne $b.NodeType) { return 1 }
    if ($a.NodeType -eq [System.Xml.XmlNodeType]::Element) {
        $d = 0
        if ($a.get_Name() -cne $b.get_Name()) { $d++ }
        $attrsA = @($a.Attributes); $attrsB = @($b.Attributes)
        if ($attrsA.Count -ne $attrsB.Count) { $d++ }
        for ($i = 0; $i -lt [Math]::Min($attrsA.Count, $attrsB.Count); $i++) {
            if ($attrsA[$i].get_Name() -cne $attrsB[$i].get_Name()) { $d++ }
            elseif ($attrsA[$i].Value -cne $attrsB[$i].Value) { $script:anDiff++; $script:anDiffWhere = $a.get_Name() + '/' + $attrsA[$i].get_Name() }
        }
        $kidsA = @($a.ChildNodes); $kidsB = @($b.ChildNodes)
        if ($kidsA.Count -ne $kidsB.Count) { $d++ }
        else { for ($i = 0; $i -lt $kidsA.Count; $i++) { $d = $d + (Compare-Trees $kidsA[$i] $kidsB[$i]) } }
        return $d
    }
    if ($a.Value -cne $b.Value) { return 1 }
    return 0
}
# The length of the common beginning of two texts, character by character.
function Get-CommonPrefix([string]$a, [string]$b) {
    $max = [Math]::Min($a.Length, $b.Length)
    $p = 0
    while ($p -lt $max -and $a[$p] -ceq $b[$p]) { $p++ }
    return $p
}
$settings = New-Object System.Xml.XmlReaderSettings
$settings.DtdProcessing = [System.Xml.DtdProcessing]::Prohibit
$settings.XmlResolver = $null
# the reader walks the text already decoded (one source of truth): line numbers refer to $text itself
$reader = [System.Xml.XmlReader]::Create((New-Object System.IO.StringReader($text)), $settings)
$chLine = 0; $chCol = 0; $ckLine = 0; $ckCol = 0; $anLine = 0; $anCol = 0
try {
    while ($reader.Read()) {
        if ($reader.NodeType -eq [System.Xml.XmlNodeType]::Element) {
            if ($reader.Depth -eq 3 -and $reader.Name -eq 'customHeaders' -and $chLine -eq 0) { $chLine = $reader.LineNumber; $chCol = $reader.LinePosition }
            if ($reader.Depth -eq 2 -and $reader.Name -eq 'httpCookies' -and $ckLine -eq 0) { $ckLine = $reader.LineNumber; $ckCol = $reader.LinePosition }
            if ($reader.Depth -eq 2 -and $reader.Name -ceq 'anonymousIdentification' -and $anLine -eq 0) { $anLine = $reader.LineNumber; $anCol = $reader.LinePosition }
        }
    }
} catch { Refuse ('texte illisible par le lecteur XML : ' + $_.Exception.Message) 2 } finally { $reader.Close() }
if ($chLine -eq 0 -and -not $anon) { Refuse 'impossible de localiser <customHeaders> dans le texte' 2 }

$edits = New-Object 'System.Collections.Generic.List[object]'   # offset, length, inserted, old, kind
$newText = $text

# the header entries, right before </customHeaders> = after the last <add>, <remove> or <clear>
$chOff = -1; $endOff = -1
if (-not $anon) {
    $chOff = Get-Offset $chLine $chCol '<customHeaders'
    if ($chOff -lt 0) { Refuse 'impossible de localiser <customHeaders> dans le texte' 2 }
    $endOff = $text.IndexOf('</customHeaders', $chOff, [System.StringComparison]::Ordinal)
    if ($endOff -lt 0) { Refuse 'balise fermante </customHeaders> introuvable' 2 }
}
if ($toAdd.Count -gt 0) {
    $lines = New-Object 'System.Collections.Generic.List[string]'
    foreach ($w in $toAdd) { $lines.Add('<add name="' + $w.name + '" value="' + $w.value + '" />') }
    $ls = $lineStarts[$lineStarts.Count - 1]
    for ($i = $lineStarts.Count - 1; $i -ge 0; $i--) { if ($lineStarts[$i] -le $endOff) { $ls = $lineStarts[$i]; break } }
    $lead = $text.Substring($ls, $endOff - $ls)
    if ($lead -match '^[ \t]*$') {
        # the closing tag is alone on its line: one entry per line, indented one step further.
        # The entries go at the START of that line, each followed by a newline; the line of the closing
        # tag (alignment included) is pushed after them, untouched.
        $childIndent = $lead + '  '
        $inserted = (($lines | ForEach-Object { $childIndent + $_ }) -join $nl) + $nl
        $endOff = $ls
    } else {
        # the closing tag follows the last entry on the same line: nothing is invented
        $inserted = ($lines -join '')
    }
    $edits.Add(@{ offset = $endOff; length = 0; inserted = $inserted; old = ''; kind = 'headers' })
}

# requireSSL, inside the <httpCookies ... /> tag
if ($needSsl) {
    if ($ckLine -eq 0) { Refuse 'impossible de localiser <httpCookies> dans le texte' 2 }
    $ckOff = Get-Offset $ckLine $ckCol '<httpCookies'
    if ($ckOff -lt 0) { Refuse 'impossible de localiser <httpCookies> dans le texte' 2 }
    $tagEnd = $text.IndexOf('>', $ckOff, [System.StringComparison]::Ordinal)
    if ($tagEnd -lt 0) { Refuse 'fin de la balise <httpCookies> introuvable' 2 }
    $tag = $text.Substring($ckOff, $tagEnd - $ckOff)
    $m = [regex]::Match($tag, '\brequireSSL\s*=\s*(["''])false\1')
    if (-not $m.Success) { Refuse 'attribut requireSSL="false" introuvable dans la balise <httpCookies> du texte' 2 }
    $inserted = $tag.Substring(0, $m.Index) + 'requireSSL=' + $m.Groups[1].Value + 'true' + $m.Groups[1].Value + $tag.Substring($m.Index + $m.Length)
    $edits.Add(@{ offset = $ckOff; length = $tag.Length; inserted = $inserted; old = $tag; kind = 'requireSSL' })
}

# cookieRequireSSL, inside the <anonymousIdentification ...> tag: the VALUE "false" becomes "true";
# the attribute around it and every other attribute of the tag stay character for character
if ($needAnon) {
    $anOff = Get-Offset $anLine $anCol '<anonymousIdentification'
    if ($anOff -lt 0) { Refuse 'impossible de localiser <anonymousIdentification> dans le texte' 2 }
    $anEnd = Get-TagEnd $text $anOff
    if ($anEnd -lt 0) { Refuse 'fin de la balise <anonymousIdentification> introuvable' 2 }
    $tag = $text.Substring($anOff, $anEnd - $anOff)
    $attr = Find-Attr $tag 'cookieRequireSSL'
    if (-not $attr -or $tag.Substring($attr.valueOffset, $attr.valueLength) -cne 'false') { Refuse 'attribut cookieRequireSSL="false" introuvable dans la balise <anonymousIdentification> du texte' 2 }
    $edits.Add(@{ offset = ($anOff + $attr.valueOffset); length = 5; inserted = 'true'; old = 'false'; kind = 'cookieRequireSSL' })
}

# each edit keeps the offset it has IN THE RESULTING TEXT ("false" -> "true" shifts what follows by one)
$ordered = @($edits | Sort-Object { $_.offset })
$shift = 0
foreach ($e in $ordered) {
    $e.newOffset = $e.offset + $shift
    $shift = $shift + ($e.inserted.Length - $e.length)
}
$newText = $text
foreach ($e in $ordered) { $newText = $newText.Remove($e.newOffset, $e.length).Insert($e.newOffset, $e.inserted) }

# ---------------------------------------------------------------- check of the resulting text (before any write)
$n = $toAdd.Count
$newXml = New-Object System.Xml.XmlDocument
$newXml.XmlResolver = $null
$newXml.PreserveWhitespace = $true
try { $newXml.LoadXml($newText) } catch { Refuse ('le texte resultant ne serait pas analysable : ' + $_.Exception.Message) 1 }
$newAdds = @()
$anAt = 0
if ($anon) {
    # the two documents node by node: ONE difference allowed, the value of cookieRequireSSL
    $script:anDiff = 0; $script:anDiffWhere = ''
    $anStruct = Compare-Trees $xml.DocumentElement $newXml.DocumentElement
    $anNode = $newXml.SelectSingleNode('/configuration/system.web/anonymousIdentification')
    $anOnce = @($newXml.SelectNodes('//anonymousIdentification')).Count
    $anValueOk = ($anNode -and $anNode.GetAttribute('cookieRequireSSL') -ceq 'true')
    $anWhy = @()
    # Cast BEFORE "+": Windows PowerShell 5.1 otherwise converts the right-hand
    # string to Int32 and the named refusal ends in PSInvalidCastException.
    if ($anStruct -ne 0) { $anWhy += ([string]$anStruct + ' difference(s) de structure') }
    if ($script:anDiff -ne 1) { $anWhy += ([string]$script:anDiff + ' valeur(s) d attribut differente(s), attendu 1') }
    elseif ($script:anDiffWhere -cne 'anonymousIdentification/cookieRequireSSL') { $anWhy += ('la valeur differente n est pas celle de anonymousIdentification/cookieRequireSSL mais de ' + $script:anDiffWhere) }
    if (-not $anValueOk) { $anWhy += 'cookieRequireSSL ne serait pas "true" sur <configuration><system.web><anonymousIdentification>' }
    if ($anOnce -ne 1) { $anWhy += ([string]$anOnce + ' element(s) <anonymousIdentification> dans le resultat, attendu 1') }
    if ($anWhy.Count -gt 0) {
        Refuse ('le document resultant ne serait pas l origine avec pour seule difference cookieRequireSSL="false" -> "true" : ' + ($anWhy -join ' ; ')) 1
    }
    # and measured on the two texts, without the list of edits: the same beginning, then
    # "false" -> "true", then the same end
    $anAt = Get-CommonPrefix $text $newText
    $anGapOk = $false
    if ($newText.Length -eq ($text.Length - 1) -and ($anAt + 5) -le $text.Length) {
        $anGapOk = -not (($text.Substring($anAt, 5) -cne 'false') -or ($newText.Substring($anAt, 4) -cne 'true') -or ($text.Substring($anAt + 5) -cne $newText.Substring($anAt + 4)))
    }
    if (-not $anGapOk) { Refuse 'l ecart entre le texte d origine et le texte resultant ne serait pas exactement "false" -> "true" a une seule place' 1 }
} else {
    $newCh = $newXml.SelectSingleNode('/configuration/system.webServer/httpProtocol/customHeaders')
    $newAdds = @($newCh.SelectNodes('add'))
    if ($newAdds.Count -ne ($oldAdds.Count + $n)) { Refuse ('le texte resultant porterait ' + $newAdds.Count + ' entree(s) <add> (attendu ' + ($oldAdds.Count + $n) + ')') 1 }
    $listOk = $true
    for ($i = 0; $i -lt $oldAdds.Count; $i++) {
        if ($newAdds[$i].OuterXml -cne $oldAdds[$i].OuterXml) { $listOk = $false; '   entree differente de l origine : rang ' + $i }
    }
    for ($i = 0; $i -lt $n; $i++) {
        $w = $toAdd[$i]; $a = $newAdds[$oldAdds.Count + $i]
        if ($a.GetAttribute('name') -cne $w.name -or $a.GetAttribute('value') -cne $w.value -or -not $a.IsEmpty) { $listOk = $false; '   entree ajoutee non conforme : ' + $w.name }
    }
    if (-not $listOk) { Refuse 'les entrees de <customHeaders> ne seraient pas les anciennes suivies des nouvelles' 1 }
    if ($Palier -eq '1' -and $newXml.SelectSingleNode('/configuration/system.web/httpCookies').GetAttribute('requireSSL') -cne 'true') { Refuse 'requireSSL ne serait pas "true" dans le texte resultant' 1 }
}
$topNew = @($newXml.DocumentElement.ChildNodes | Where-Object { $_.NodeType -eq 'Element' } | ForEach-Object { $_.LocalName })
$sameTop = ($topNew.Count -eq $topOld.Count)
if ($sameTop) { for ($i = 0; $i -lt $topNew.Count; $i++) { if ($topNew[$i] -cne $topOld[$i]) { $sameTop = $false } } }
if (-not $sameTop) { Refuse 'les elements de premier niveau ne seraient pas les memes, dans le meme ordre' 1 }
$elemNew = @($newXml.SelectNodes('//*')).Count
$attrNew = @($newXml.SelectNodes('//@*')).Count
$sslAttrDelta = 0
if ($needSsl) { $sslAttrDelta = 0 }   # a changed VALUE adds no attribute
if ($elemNew -ne ($elemOld + $n)) { Refuse ('le nombre d elements passerait de ' + $elemOld + ' a ' + $elemNew + ' (attendu +' + $n + ')') 1 }
if ($attrNew -ne ($attrOld + 2 * $n + $sslAttrDelta)) { Refuse ('le nombre d attributs passerait de ' + $attrOld + ' a ' + $attrNew + ' (attendu +' + (2 * $n + $sslAttrDelta) + ')') 1 }
# taking the edits back out must give the text of origin, character for character
$back = $newText
foreach ($e in @($ordered | Sort-Object { $_.newOffset } -Descending)) {
    $at = $e.newOffset
    if (-not $back.Substring($at, $e.inserted.Length).Equals($e.inserted, [System.StringComparison]::Ordinal)) { Refuse 'le texte ecrit pour une modification est introuvable a sa place dans le texte resultant' 1 }
    $back = $back.Remove($at, $e.inserted.Length).Insert($at, $e.old)
}
if ($back -cne $text) { Refuse 'le retrait des modifications ne redonnerait pas le texte d origine' 1 }

# ---------------------------------------------------------------- report
$newBytes = [byte[]]($enc.GetPreamble() + $enc.GetBytes($newText))
$sha256 = [System.Security.Cryptography.SHA256]::Create()
$newSha = [System.BitConverter]::ToString($sha256.ComputeHash($newBytes)).Replace('-', '').ToLowerInvariant()
$sha256.Dispose()
''
foreach ($e in $edits) {
    if ($e.kind -eq 'headers') { 'a ajouter avant </customHeaders> (' + $n + ' entree(s)) :'; $e.inserted -split ([regex]::Escape($nl)) | Where-Object { $_ -match '<add' } | ForEach-Object { '   ' + $_.Trim() } }
    elseif ($e.kind -eq 'requireSSL') { 'a changer : <httpCookies> requireSSL="false" -> requireSSL="true"' }
    else { 'a changer : <anonymousIdentification> cookieRequireSSL="false" -> cookieRequireSSL="true"' }
}
if ($anon) {
    # the gap in BYTES (encoding marks included): everything before and after the value is identical
    $anAtB = $enc.GetPreamble().Length + $enc.GetByteCount($text.Substring(0, $anAt))
    $anZoneOld = $enc.GetByteCount('false'); $anZoneNew = $enc.GetByteCount('true')
    'controle du texte resultant : XML analysable | elements ' + $elemOld + ' -> ' + $elemNew + ' | attributs ' + $attrOld + ' -> ' + $attrNew + ' | documents compares noeud par noeud : une seule valeur d attribut differente | retrait des modifications = texte d origine'
    'ecart avec le fichier actuel : ' + $anAtB + ' o identiques, puis ' + $anZoneOld + ' o -> ' + $anZoneNew + ' o ("false" -> "true"), puis ' + ($oldBytes.Length - $anAtB - $anZoneOld) + ' o identiques'
} else {
    'controle du texte resultant : XML analysable | entrees <add> : ' + $oldAdds.Count + ' -> ' + $newAdds.Count + ' | elements ' + $elemOld + ' -> ' + $elemNew + ' | attributs ' + $attrOld + ' -> ' + $attrNew + ' | retrait des modifications = texte d origine'
}
'taille : ' + $oldBytes.Length + ' o -> ' + $newBytes.Length + ' o'
'empreinte du fichier resultant : sha256 ' + $newSha

if (-not $Apply) {
    ''
    'DRY-RUN : rien n a ete ecrit'
    'pour appliquer (web2, apres relecture de ce dry-run par ai-01) :'
    $cspArg = ''
    if ($Palier -eq '2') { $cspArg = ' -CspPolicy "' + $CspPolicy + '"' }
    '   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + $PSCommandPath + '" -Root "' + $Root + '" -Palier ' + $Palier + $cspArg + ' -BackupDir "<dossier hors de l arbre servi>" -Apply'
    'effet de bord annonce : redemarrage du domaine d application du site (pas d iisreset)'
    if ($anon) { 'effet attendu, a mesurer par le temoin HTTP : attribut Secure sur le cookie .ASPXANONYMOUS' }
    if ($Palier -eq '2') {
        'rappels palier 2 : Report-Only ne bloque RIEN ; sans report-to / report-uri ses rapports ne vont'
        'qu a la console du navigateur (aucun point de collecte choisi, P23-66) ; les pages d administration'
        'connectees n ont pas ete mesurees et rapporteront des violations des qu un administrateur les ouvrira.'
    }
    'retour arriere : Copy-Item -LiteralPath "<sauvegarde>" -Destination "' + $cfg + '" -Force'
    exit 0
}

# ---------------------------------------------------------------- apply
if (-not $BackupDir) { Refuse '-Apply exige -BackupDir (dossier de sauvegarde hors de l arbre servi)' 2 }
$BackupDir = [System.IO.Path]::GetFullPath($BackupDir)
# The temporary file holds the whole future web.config (secrets included): it is never written inside the
# served tree. File.Replace needs one volume, so -BackupDir must be on the volume of the webroot.
$rootVol = [System.IO.Path]::GetPathRoot($Root)
$bakVol = [System.IO.Path]::GetPathRoot($BackupDir)
if (-not $bakVol -or ($bakVol -ine $rootVol)) { Refuse ('-BackupDir doit etre sur le volume du webroot (' + $rootVol + ') : ' + $bakVol) 2 }
$bakNoSlash = $BackupDir.TrimEnd('\')
if ($bakNoSlash -eq $Root -or $bakNoSlash.StartsWith($Root + '\', [System.StringComparison]::OrdinalIgnoreCase)) { Refuse '-BackupDir est dans l arbre servi' 2 }
if (-not (Test-Path -LiteralPath $BackupDir)) { New-Item -ItemType Directory -Path $BackupDir | Out-Null }
if (-not (Test-Path -LiteralPath $BackupDir -PathType Container)) { Refuse '-BackupDir n est pas un dossier' 2 }
$origSha = Sha $cfg
$stamp = [DateTimeOffset]::UtcNow.ToString('yyyy-MM-ddTHHmmssZ')
$bak = Join-Path $BackupDir ('web.config.' + $stamp + '.bak')
if (Test-Path -LiteralPath $bak) { Refuse 'une sauvegarde du meme nom existe deja' 2 }
$now = [System.IO.File]::ReadAllBytes($cfg)
if ((B64 $now) -ne (B64 $oldBytes)) { Refuse 'web.config a change pendant l analyse - relancer' 2 }
Copy-Item -LiteralPath $cfg -Destination $bak
if ((Sha $bak) -ne $origSha) { Refuse 'sauvegarde non identique a l original' 1 }
'sauvegarde : ' + $bak + ' | sha256 ' + $origSha + ' (identique a l original)'

# The SECURITY DESCRIPTOR of the file (owner, group, inheritance, explicit rules), captured BEFORE
# the write. File.Replace does not keep it when the file inherits its rights (measured on the
# production the 2026-11-29 : 6 entries -> 4, no entry of the application pool, owner changed).
$desc0 = Get-FileDescriptor -Path $cfg
$sddlFile = Join-Path $BackupDir ('web.config.' + $stamp + '.acl.sddl')
[System.IO.File]::WriteAllText($sddlFile, $desc0.Sddl, (New-Object System.Text.UTF8Encoding($false)))
function Rights-Brief($d) { if ($d) { '' + $d.RuleCount + ' entree(s) (' + $d.ExplicitCount + ' explicite(s)), heritage ' + $(if ($d.Protected) { 'coupe' } else { 'du repertoire' }) + ', proprietaire ' + $d.Owner + ', empreinte ' + $d.Sha256.Substring(0, 16) } else { 'descripteur illisible' } }
function Manual-Restore([bool]$content, [bool]$rights) {
    if ($content) { '   contenu, a la main : Copy-Item -LiteralPath "' + $bak + '" -Destination "' + $cfg + '" -Force' }
    if ($rights) {
        if ($desc0.Protected) { '   droits, a la main (session elevee) : powershell.exe -NoProfile -Command "$a = New-Object System.Security.AccessControl.FileSecurity; $a.SetSecurityDescriptorSddlForm([System.IO.File]::ReadAllText(''' + $sddlFile + ''')); Set-Acl -LiteralPath ''' + $cfg + ''' -AclObject $a"' }
        else { '   droits, a la main (session elevee) : icacls "' + $cfg + '" /reset ; icacls "' + $cfg + '" /setowner "*' + $desc0.Acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value + '"   (heritage du repertoire retabli ; proprietaire d origine ' + $desc0.Owner + ' retabli ; descripteur d origine : ' + $sddlFile + ')' }
    }
}
'droits avant : ' + (Rights-Brief $desc0) + ' | descripteur sauvegarde : ' + $sddlFile

$tmp = Join-Path $BackupDir ('web.config.' + $stamp + '.tmp')
$script:Tmp = $tmp
$writeErr = ''
try {
    [System.IO.File]::WriteAllBytes($tmp, $newBytes)
    # the replace, then the descriptor put back ; throws if the replace fails or the rights are not back
    Invoke-FileReplacePreservingDescriptor -TempFile $tmp -Path $cfg -Descriptor0 $desc0
} catch { $writeErr = $_.Exception.Message }
if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
$script:Tmp = ''
$after = [System.IO.File]::ReadAllBytes($cfg)
$contentOk = ((B64 $after) -ceq (B64 $newBytes))
$descNow = $null
try { $descNow = Get-FileDescriptor -Path $cfg } catch { }
$descOk = (Test-FileDescriptorEqual $desc0 $descNow)
$script:Written = ((Sha $cfg) -ne $origSha)
if (-not $contentOk -or -not $descOk) {
    ''
    if ($writeErr) { 'ECHEC d ecriture : ' + $writeErr }
    if (-not $contentOk) { 'ECHEC : le fichier ecrit ne correspond pas au texte valide' }
    if (-not $descOk) { 'ECHEC : les droits du fichier ne sont pas ceux d avant l ecriture | apres : ' + (Rights-Brief $descNow) }
    if ((Sha $cfg) -eq $origSha) {
        '=> web.config non modifie (sha256 ' + $origSha + ') | sauvegarde conservee : ' + $bak
        if (-not $descOk) { Manual-Restore $false $true }
        exit 1
    }
    'restauration de la sauvegarde (meme chemin : remplacement atomique puis droits remis)...'
    $tmp2 = Join-Path $BackupDir ('web.config.' + $stamp + '.rollback.tmp')
    $script:Tmp = $tmp2
    $rbErr = ''
    try {
        Copy-Item -LiteralPath $bak -Destination $tmp2
        Invoke-FileReplacePreservingDescriptor -TempFile $tmp2 -Path $cfg -Descriptor0 $desc0
    } catch { $rbErr = $_.Exception.Message }
    if (Test-Path -LiteralPath $tmp2) { Remove-Item -LiteralPath $tmp2 -Force -ErrorAction SilentlyContinue }
    $script:Tmp = ''
    $rbContent = ((Sha $cfg) -eq $origSha)
    $rbDesc = $false
    try { $rbDesc = (Test-FileDescriptorEqual $desc0 (Get-FileDescriptor -Path $cfg)) } catch { }
    $script:Written = (-not $rbContent)
    ''
    if ($rbContent -and $rbDesc) { '=> web.config restaure : contenu et droits identiques a l original' }
    elseif ($rbContent) {
        'ATTENTION : contenu restaure, MAIS les droits ne sont pas ceux d origine | apres : ' + (Rights-Brief (Get-FileDescriptor -Path $cfg))
        Manual-Restore $false $true
    } else {
        'RESTAURATION ECHOUEE : ' + $rbErr
        '=> web.config ni valide ni identique a l original (sha256 ' + (Sha $cfg) + ')'
        Manual-Restore $true (-not $rbDesc)
    }
    'sauvegarde conservee : ' + $bak
    exit 1
}
''
'EFFECTUE : web.config modifie'
'   avant  : ' + $oldBytes.Length + ' o | sha256 ' + $origSha
'   apres  : ' + $after.Length + ' o | sha256 ' + (Sha $cfg)
'   droits  : identiques a ceux d avant - ' + (Rights-Brief $descNow)
'   sauvegarde : ' + $bak + ' | descripteur : ' + $sddlFile
'   redemarrage du domaine d application attendu (pas d iisreset)'
if ($anon) { '   verification : temoin HTTP sur l attribut Secure du cookie .ASPXANONYMOUS des 9 routes (8 accueils + /Login) ; epingle de taille du fichier servi a reprendre : ' + $after.Length + ' o' }
elseif ($Palier -eq '2') { '   verification : l en-tete Content-Security-Policy-Report-Only sur la reponse de / dans les 8 langues ; Report-Only : aucune page ne doit changer de rendu' }
else { '   verification : temoin HTTP sur les en-tetes de reponse de / dans les 8 langues' }
'   retour arriere : Copy-Item -LiteralPath "' + $bak + '" -Destination "' + $cfg + '" -Force   (redemarre aussi le domaine d application ; conserve les droits en place)'
exit 0
