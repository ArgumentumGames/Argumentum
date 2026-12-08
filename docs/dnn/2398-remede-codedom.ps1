<#
.SYNOPSIS
  #2398 - restore the Roslyn compiler registration (<system.codedom>) in the served web.config of a DNN webroot.

.DESCRIPTION
  Dry-run by default: NOTHING is written unless -Apply is given.
  With -Apply the script inserts into <Root>\web.config the <system.codedom> node of the
  preprod (the Microsoft.CodeDom.Providers.DotNetCompilerPlatform 4.1 registration for C#
  and VB) and changes nothing else in the file.

  How the edit is made:
    - the file is decoded with its own encoding (UTF-8 with or without BOM, UTF-16 LE or BE),
      the decoded text is re-encoded and compared with the original bytes: any difference
      refuses the run, so every byte outside the inserted node stays identical;
    - the node is spliced at a text offset computed from the line / column of the first
      top-level <location> element (the node goes right before it, as on the preprod); when
      the file has no <location>, the node is appended as the last child of <configuration>;
    - the resulting text is parsed and checked before any write: exactly one <system.codedom>,
      two compilers, their attributes equal to the reference, element count +4, attribute
      count +10, same top-level elements in the same order with the node inserted;
    - the write is a temporary file written in -BackupDir (outside the served tree, same volume)
      and replaced into place atomically (no window where a partial file can be read), after a
      byte-verified backup OUTSIDE the served tree (-BackupDir is mandatory for -Apply and refused
      inside -Root);
    - the SECURITY DESCRIPTOR of the file (owner, group, inheritance, explicit rules) is captured
      before the write and put back after it: [System.IO.File]::Replace does NOT keep the
      descriptor of a target that inherits its rights from its directory - measured on the
      production the 2026-11-29 (web2), where the served web.config went from 6 entries of rights
      to 4 with NO entry of the application pool, and its owner changed. "descriptor after ==
      descriptor before" is a condition of SUCCESS and of the automatic rollback. The descriptor is
      also written next to the backup (web.config.<stamp>.acl.sddl) to allow a manual restoration.

  Precondition, checked even in dry-run: the Roslyn chain on disk is byte-identical to the
  preprod (provider DLL, roslyn\csc.exe, vbc.exe, VBCSCompiler.exe, Microsoft.CodeAnalysis*.dll).
  The node names Version=4.1.0.0: registering it against another chain would break every
  dynamic compilation of the site.

  Already registered (a C# compiler of the DotNetCompilerPlatform family) : the script says
  DEJA PRESENT and exits 0 without writing. <system.codedom> present with another C#
  provider : REFUSE, case not covered - back to ai-01.

  Stated side effect of -Apply: the change of web.config restarts the application domain of
  the site (a few seconds of cold start). It is NOT an iisreset and never touches IIS.

  Nothing of the file is printed except the inserted node: no connection string, no key.

.PARAMETER Root
  The served webroot: the directory that holds web.config and bin\.

.PARAMETER Apply
  Write. Without it the script only reports what it would do.

.PARAMETER BackupDir
  Directory of the backup, mandatory with -Apply, must be outside -Root. The backup holds
  the real web.config (secrets included): never in a served or shared tree, never attached.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2398-remede-codedom.ps1 -Root C:\Production\Argumentum\staging-1041\DNNPlatform
.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2398-remede-codedom.ps1 -Root C:\Production\Argumentum\staging-1041\DNNPlatform -BackupDir C:\Production\Argumentum\backups-2398 -Apply
#>
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [switch]$Apply,
    [string]$BackupDir = ''
)

$ErrorActionPreference = 'Stop'
# Any unexpected error ends here: never a stack trace without a verdict on web.config.
$script:Written = $false
$script:Tmp = ''
trap {
    $state = 'web.config non modifie'
    if ($script:Written) { $state = 'ATTENTION : l ecriture avait eu lieu - controle immediat : 2398-controle-compilation.ps1 -Root "' + $Root + '"' }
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

# the descriptor of the file (owner, group, inheritance, explicit rules) : captured before the
# write, put back after it. Without it, File.Replace leaves the served web.config without the
# rights of the application pool (measured on the production the 2026-11-29).
$aclModule = Join-Path $PSScriptRoot '2398-acl-preserve.ps1'
if (-not (Test-Path -LiteralPath $aclModule -PathType Leaf)) { Refuse ('module de descripteur absent : 2398-acl-preserve.ps1 (a copier avec ce script) : ' + $aclModule) 2 }
. $aclModule

# The node of the preprod, web.config of myia-po-2023 (2026-11-28), as data.
$refCompilers = @(
    [ordered]@{
        language        = 'c#;cs;csharp'
        extension       = '.cs'
        type            = 'Microsoft.CodeDom.Providers.DotNetCompilerPlatform.CSharpCodeProvider, Microsoft.CodeDom.Providers.DotNetCompilerPlatform, Version=4.1.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35'
        warningLevel    = '4'
        compilerOptions = '/langversion:default /nowarn:1659;1699;1701;612;618'
    }
    [ordered]@{
        language        = 'vb;vbs;visualbasic;vbscript'
        extension       = '.vb'
        type            = 'Microsoft.CodeDom.Providers.DotNetCompilerPlatform.VBCodeProvider, Microsoft.CodeDom.Providers.DotNetCompilerPlatform, Version=4.1.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35'
        warningLevel    = '4'
        compilerOptions = '/langversion:default /nowarn:41008,40000,40008 /define:_MYTYPE=\"Web\" /optionInfer+'
    }
)
# on disk the quotes of the VB define are written \&quot; (as the NuGet package writes them)
$optionsOnDisk = @(
    $refCompilers[0].compilerOptions
    '/langversion:default /nowarn:41008,40000,40008 /define:_MYTYPE=\&quot;Web\&quot; /optionInfer+'
)

# the chain the node names - fingerprints of the preprod
$chain = @(
    @{ rel = 'Microsoft.CodeDom.Providers.DotNetCompilerPlatform.dll';   sha = '6c6010122934ff630485cc7bcb84cdc8834fa80de73c40d259741a9d63c34b6d' }
    @{ rel = 'roslyn\csc.exe';                                           sha = '5a2ba3114312ca5bb9e80f227b3f703a097b67fe372566ecd523de906ee48d1d' }
    @{ rel = 'roslyn\vbc.exe';                                           sha = '99efe010915993432a5319c4586bde68793c53d88c1e15e380f21915f42c113c' }
    @{ rel = 'roslyn\VBCSCompiler.exe';                                  sha = '4d5b7e72d959843783ca52de3847462f303318f6baa8155b7f57488c8720f7bd' }
    @{ rel = 'roslyn\Microsoft.CodeAnalysis.CSharp.dll';                  sha = 'dc98e2308ea0ea762100323c9d0f9844df0636721bff28ad1e62fdbf83e69870' }
    @{ rel = 'roslyn\Microsoft.CodeAnalysis.dll';                         sha = 'd52491192548ef9220e739fa06726a18a3e44b45dda1d09cfefdf0dd2ffa737d' }
)

$mode = 'DRY-RUN (aucune ecriture)'
if ($Apply) { $mode = 'APPLY' }
'horloge ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion + ' | mode ' + $mode

# ---------------------------------------------------------------- preconditions
$Root = (Resolve-Path -LiteralPath $Root).ProviderPath.TrimEnd('\')
$cfg = Join-Path $Root 'web.config'
'webroot : ' + $Root
if (-not (Test-Path -LiteralPath $cfg -PathType Leaf)) { Refuse ('web.config absent : ' + $cfg) 2 }
if (-not (Test-Path -LiteralPath (Join-Path $Root 'bin\DotNetNuke.dll'))) { Refuse ('pas une racine DNN (bin\DotNetNuke.dll absent) : ' + $Root) 2 }

$chainOk = $true
foreach ($c in $chain) {
    $p = Join-Path (Join-Path $Root 'bin') $c.rel
    if (-not (Test-Path -LiteralPath $p)) { '   chaine : bin\' + $c.rel + ' : ABSENT'; $chainOk = $false; continue }
    $sha = Sha $p
    if ($sha -ne $c.sha) { '   chaine : bin\' + $c.rel + ' : DIFFERENT de la preprod (sha256-16 ' + $sha.Substring(0, 16) + ')'; $chainOk = $false }
    else { '   chaine : bin\' + $c.rel + ' : identique a la preprod' }
}
$provPath = Join-Path (Join-Path $Root 'bin') 'Microsoft.CodeDom.Providers.DotNetCompilerPlatform.dll'
$provVersion = ''
if (Test-Path -LiteralPath $provPath) {
    try { $provVersion = [System.Reflection.AssemblyName]::GetAssemblyName($provPath).Version.ToString() } catch { $chainOk = $false; '   chaine : version de l assemblage fournisseur illisible : ' + $_.Exception.Message }
}
if ($provVersion -and $provVersion -ne '4.1.0.0') { '   chaine : version de l assemblage fournisseur = ' + $provVersion + ' (le noeud nomme 4.1.0.0)'; $chainOk = $false }
if (-not $chainOk) { Refuse 'chaine Roslyn du disque differente de la preprod : le noeud ne doit pas etre inscrit - remede R2 (redeploiement de la chaine) d abord' 2 }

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
# The encoding declared in the prolog must be the one of the bytes: a file whose declaration contradicts
# its own bytes is not rewritten (the site could not read it back).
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
$topOld = @($xml.DocumentElement.ChildNodes | Where-Object { $_.NodeType -eq 'Element' } | ForEach-Object { $_.Name })
$elemOld = @($xml.SelectNodes('//*')).Count
$attrOld = @($xml.SelectNodes('//@*')).Count
$existing = $xml.SelectSingleNode('/configuration/system.codedom')
if ($existing) {
    $cs = @($existing.SelectNodes('compilers/compiler') | Where-Object { $_.GetAttribute('language') -match 'c#' })
    $roslynCs = @($cs | Where-Object { $_.GetAttribute('type') -like 'Microsoft.CodeDom.Providers.DotNetCompilerPlatform.CSharpCodeProvider*' })
    if ($roslynCs.Count -gt 0) {
        ''
        'DEJA PRESENT : <system.codedom> declare deja le fournisseur Roslyn C# - rien a faire'
        '=> rien n a ete ecrit (sortie 0)'
        exit 0
    }
    Refuse ('<system.codedom> deja present avec ' + $cs.Count + ' compilateur(s) C# non Roslyn (' + $(if ($cs.Count -gt 0) { $cs[0].GetAttribute('type') } else { 'aucun' }) + ') : cas non couvert par ce script - remonter a ai-01') 2
}

# ---------------------------------------------------------------- the node
$nodeLines = @('<system.codedom>', '    <compilers>')
for ($i = 0; $i -lt 2; $i++) {
    $c = $refCompilers[$i]
    $nodeLines += '      <compiler language="' + $c.language + '" extension="' + $c.extension + '" type="' + $c.type + '" warningLevel="' + $c.warningLevel + '" compilerOptions="' + $optionsOnDisk[$i] + '" />'
}
$nodeLines += '    </compilers>'
$nodeLines += '  </system.codedom>'
$nodeText = ($nodeLines -join $nl)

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
function Get-Indent([int]$line, [int]$offset) {
    $ls = $script:lineStarts[$line - 1]
    if ($offset -le $ls) { return '' }
    $lead = $script:text.Substring($ls, $offset - $ls)
    if ($lead -match '^[ \t]*$') { return $lead }
    return ''
}

$settings = New-Object System.Xml.XmlReaderSettings
$settings.DtdProcessing = [System.Xml.DtdProcessing]::Prohibit
$settings.XmlResolver = $null
# the reader walks the text already decoded (one source of truth): line numbers refer to $text itself
$reader = [System.Xml.XmlReader]::Create((New-Object System.IO.StringReader($text)), $settings)
$firstLocLine = 0; $firstLocCol = 0; $lastLine = 0; $lastCol = 0; $lastName = ''
try {
    while ($reader.Read()) {
        if ($reader.NodeType -eq [System.Xml.XmlNodeType]::Element -and $reader.Depth -eq 1) {
            if ($reader.Name -eq 'location' -and $firstLocLine -eq 0) { $firstLocLine = $reader.LineNumber; $firstLocCol = $reader.LinePosition }
            $lastLine = $reader.LineNumber; $lastCol = $reader.LinePosition; $lastName = $reader.Name
        }
    }
} catch { Refuse ('texte illisible par le lecteur XML : ' + $_.Exception.Message) 2 } finally { $reader.Close() }

$offset = -1; $inserted = ''; $where = ''
if ($firstLocLine -gt 0) {
    $offset = Get-Offset $firstLocLine $firstLocCol '<location'
    if ($offset -lt 0) { Refuse 'impossible de localiser le premier <location> dans le texte' 2 }
    $indent = Get-Indent $firstLocLine $offset
    $inserted = $indent + $nodeText + $nl + $indent
    $where = 'avant le premier <location> (ligne ' + $firstLocLine + ', colonne ' + $firstLocCol + ')'
} else {
    $close = $text.LastIndexOf('</configuration>', [System.StringComparison]::Ordinal)
    if ($close -lt 0) { Refuse 'balise fermante </configuration> introuvable' 2 }
    $ws = $close
    while ($ws -gt 0 -and ($text[$ws - 1] -eq ' ' -or $text[$ws - 1] -eq "`t" -or $text[$ws - 1] -eq "`r" -or $text[$ws - 1] -eq "`n")) { $ws-- }
    $offset = $ws
    $indent = ''
    if ($lastLine -gt 0) {
        $lo = Get-Offset $lastLine $lastCol ('<' + $lastName)
        if ($lo -ge 0) { $indent = Get-Indent $lastLine $lo }
    }
    $inserted = $nl + $indent + $nodeText
    $where = 'en fin de <configuration> (aucun <location> dans le fichier)'
}
$newText = $text.Insert($offset, $inserted)

# ---------------------------------------------------------------- check of the resulting text (before any write)
$newXml = New-Object System.Xml.XmlDocument
$newXml.XmlResolver = $null
$newXml.PreserveWhitespace = $true
try { $newXml.LoadXml($newText) } catch { Refuse ('le texte resultant ne serait pas analysable : ' + $_.Exception.Message) 1 }
$nodes = @($newXml.SelectNodes('/configuration/system.codedom'))
if ($nodes.Count -ne 1) { Refuse ('le texte resultant porterait ' + $nodes.Count + ' noeud(s) <system.codedom>') 1 }
$newComps = @($nodes[0].SelectNodes('compilers/compiler'))
if ($newComps.Count -ne 2) { Refuse ('le texte resultant porterait ' + $newComps.Count + ' compilateur(s)') 1 }
$attrsOk = $true
for ($i = 0; $i -lt 2; $i++) {
    foreach ($a in @('language', 'extension', 'type', 'warningLevel', 'compilerOptions')) {
        if ($newComps[$i].GetAttribute($a) -cne $refCompilers[$i][$a]) { $attrsOk = $false; '   attribut different de la reference : compilateur ' + $i + ' ' + $a }
    }
}
if (-not $attrsOk) { Refuse 'les attributs du noeud resultant ne sont pas ceux de la preprod' 1 }
$topNew = @($newXml.DocumentElement.ChildNodes | Where-Object { $_.NodeType -eq 'Element' } | ForEach-Object { $_.Name })
$k = [Array]::IndexOf($topOld, 'location')
if ($k -lt 0) { $k = $topOld.Count }
$expected = New-Object 'System.Collections.Generic.List[string]'
for ($i = 0; $i -lt $k; $i++) { $expected.Add($topOld[$i]) }
$expected.Add('system.codedom')
for ($i = $k; $i -lt $topOld.Count; $i++) { $expected.Add($topOld[$i]) }
$sameTop = ($expected.Count -eq $topNew.Count)
if ($sameTop) {
    for ($i = 0; $i -lt $topNew.Count; $i++) { if ($expected[$i] -cne $topNew[$i]) { $sameTop = $false } }
}
if (-not $sameTop) { Refuse 'les elements de premier niveau ne seraient pas les memes, dans le meme ordre, avec le noeud insere' 1 }
$elemNew = @($newXml.SelectNodes('//*')).Count
$attrNew = @($newXml.SelectNodes('//@*')).Count
if ($elemNew -ne ($elemOld + 4)) { Refuse ('le nombre d elements passerait de ' + $elemOld + ' a ' + $elemNew + ' (attendu +4)') 1 }
if ($attrNew -ne ($attrOld + 10)) { Refuse ('le nombre d attributs passerait de ' + $attrOld + ' a ' + $attrNew + ' (attendu +10)') 1 }
if ($newText.Remove($offset, $inserted.Length) -cne $text) { Refuse 'le retrait du noeud insere ne redonnerait pas le texte d origine' 1 }

# ---------------------------------------------------------------- report
$newBytes = [byte[]]($enc.GetPreamble() + $enc.GetBytes($newText))
''
'noeud a inserer (' + $nodeText.Length + ' caracteres) :'
$nodeLines | ForEach-Object { '   ' + $_ }
'insertion : ' + $where + ' | ' + $inserted.Length + ' caracteres ajoutes'
'controle du texte resultant : XML analysable | <system.codedom> : 1 | compilateurs : 2 | attributs conformes a la preprod : oui | elements ' + $elemOld + ' -> ' + $elemNew + ' | attributs ' + $attrOld + ' -> ' + $attrNew
'taille : ' + $oldBytes.Length + ' o -> ' + $newBytes.Length + ' o'

if (-not $Apply) {
    ''
    'DRY-RUN : rien n a ete ecrit'
    'pour appliquer (web2, apres relecture de ce dry-run par ai-01) :'
    '   powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + $PSCommandPath + '" -Root "' + $Root + '" -BackupDir "<dossier hors de l arbre servi>" -Apply'
    'effet de bord annonce : redemarrage du domaine d application du site (pas d iisreset)'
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
'   verification : 2398-controle-compilation.ps1 -Root "' + $Root + '" puis temoin HTTP sur /Amis dans les 8 langues'
'   retour arriere : Copy-Item -LiteralPath "' + $bak + '" -Destination "' + $cfg + '" -Force   (redemarre aussi le domaine d application ; conserve les droits en place)'
exit 0
