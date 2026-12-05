<#
.SYNOPSIS
  Auto-test synthetique de 2173-w242-pose-redirection-https.ps1 (grain P23-83).
  N'ecrit QUE dans un repertoire temporaire cree pour l'occasion.

.DESCRIPTION
  Chaque cas construit une arborescence servie jetable, lance l'outil de pose en
  processus enfant (& script : le `exit` de l'outil rend la main), puis verifie :
    - le code de sortie ;
    - l'effet sur les OCTETS du fichier servi (inchange, ou pose conforme) ;
    - l'egalite OCTET POUR OCTET entre le texte insere et la tranche du gabarit ;
    - l'absence de temporaires et de sauvegardes parasites ;
    - le message, quand le refus doit nommer une cause precise.

  Les trois mutants exiges par le grain sont presents : module URL Rewrite absent,
  regle de meme nom au contenu different, exemption ACME perdue (inversee ET retiree).
  Ils sont DOUBLES de cas positifs du meme instrument (pose simple, section <rewrite>
  deja presente, sans </httpProtocol>, sans BOM, UTF-16LE) : un refus n'est une preuve
  que si le meme instrument sait dire oui.

  Codes : 0 = PASS, 1 = au moins un cas rouge (les libelles rouges sont imprimes et
  le repertoire temporaire est CONSERVE pour inspection).

.EXAMPLE
  pwsh -NoProfile -File docs/dnn/2173-w242-pose-redirection-https-autotest.ps1
#>
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$script:Tool = Join-Path $PSScriptRoot '2173-w242-pose-redirection-https.ps1'
$script:OnWindows = ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT)
$script:Checks = 0
$script:Fixtures = 0
$script:Failures = New-Object System.Collections.Generic.List[string]
$script:TempRoot = Join-Path ([IO.Path]::GetTempPath()) ('w242-autotest-' + [Guid]::NewGuid().ToString('N'))

function Assert-That {
    param([bool]$Condition, [string]$Label)
    $script:Checks++
    if (-not $Condition) {
        $script:Failures.Add($Label)
        Write-Output ('  [ROUGE] {0}' -f $Label)
    }
}

function Assert-ExitCode {
    param($Result, [int]$Expected, [string]$Label)
    Assert-That ($Result.ExitCode -eq $Expected) ('{0} : sortie {1}, attendue {2}' -f $Label, $Result.ExitCode, $Expected)
}

function Assert-Contains {
    param($Result, [string]$Pattern, [string]$Label)
    Assert-That ($Result.Output -match $Pattern) ('{0} : sortie sans /{1}/' -f $Label, $Pattern)
}

function Invoke-Tool {
    # Un tableau @('...') se splatte POSITIONNELLEMENT : les noms de parametres y sont
    # des valeurs comme les autres (mesure : l outil recevait -Apply comme valeur de
    # -ModuleProbe). On convertit donc la liste en table nommee avant l appel.
    param([string[]]$Arguments)
    $params = @{}
    $i = 0
    while ($i -lt $Arguments.Count) {
        $token = $Arguments[$i]
        if ($token.StartsWith('-')) {
            $key = $token.Substring(1)
            if (($i + 1) -lt $Arguments.Count -and -not $Arguments[$i + 1].StartsWith('-')) {
                $params[$key] = $Arguments[$i + 1]
                $i += 2
            }
            else {
                $params[$key] = $true
                $i += 1
            }
        }
        else { $i += 1 }
    }
    $text = & $script:Tool @params 2>&1 | Out-String
    [pscustomobject]@{ ExitCode = $LASTEXITCODE; Output = $text }
}

function New-Directory {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { New-Item -ItemType Directory -Path $Path -Force | Out-Null }
}

function Write-Fixture {
    param([string]$Path, [string]$Body, [string]$Encoder, [bool]$NewLineLf)
    $nl = if ($NewLineLf) { "`n" } else { "`r`n" }
    $text = ($Body -replace "`r?`n", $nl)
    switch ($Encoder) {
        'utf8bom' { [IO.File]::WriteAllText($Path, $text, (New-Object System.Text.UTF8Encoding($true))) }
        'utf8' { [IO.File]::WriteAllText($Path, $text, (New-Object System.Text.UTF8Encoding($false))) }
        'utf16le' { [IO.File]::WriteAllText($Path, $text, (New-Object System.Text.UnicodeEncoding($false, $true))) }
        default { throw "encodeur inconnu : $Encoder" }
    }
}

# Extrait un bloc par ses bornes de LIGNE : du debut de la ligne contenant $Open
# a la fin de la ligne contenant $Close (sans le saut de ligne final).
function Get-TextBlock {
    param([string]$Text, [string]$Open, [string]$Close, [string]$NewLine)
    $lines = $Text -split [regex]::Escape($NewLine)
    $openIndex = -1
    $closeIndex = -1
    for ($k = 0; $k -lt $lines.Count; $k++) {
        if ($openIndex -lt 0 -and $lines[$k].Trim() -ceq $Open) { $openIndex = $k }
        elseif ($openIndex -ge 0 -and $lines[$k].Trim() -ceq $Close) { $closeIndex = $k; break }
    }
    if ($openIndex -lt 0 -or $closeIndex -lt 0) { return $null }
    return (($lines[$openIndex..$closeIndex]) -join $NewLine)
}

function Get-Sha {
    param([string]$Path)
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

# --- corps de fixtures -----------------------------------------------------
$BaseBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <defaultDocument>
      <files>
        <clear />
        <add value="Default.aspx" />
      </files>
    </defaultDocument>
    <httpProtocol>
      <customHeaders>
        <add name="X-Frame-Options" value="SAMEORIGIN" />
      </customHeaders>
    </httpProtocol>
    <modules runAllManagedModulesForAllRequests="true" />
  </system.webServer>
</configuration>
'@

$NoHttpBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <modules runAllManagedModulesForAllRequests="true" />
  </system.webServer>
</configuration>
'@

$OtherRuleBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <httpProtocol>
      <customHeaders>
        <add name="X-Frame-Options" value="SAMEORIGIN" />
      </customHeaders>
    </httpProtocol>
    <rewrite>
      <rules>
        <rule name="DNN Other" stopProcessing="false">
          <match url="^portail/(.*)$" />
          <action type="Rewrite" url="Default.aspx" />
        </rule>
      </rules>
    </rewrite>
  </system.webServer>
</configuration>
'@

$ConflictingRuleBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <httpProtocol>
      <customHeaders />
    </httpProtocol>
    <rewrite>
      <rules>
        <rule name="HTTP to HTTPS" stopProcessing="true">
          <match url="(.*)" />
          <conditions logicalGrouping="MatchAll">
            <add input="{HTTPS}" pattern="^OFF$" />
            <add input="{HTTP_HOST}" pattern="^(?:www\.)?argumentum\.games$|^argumentum\.myia\.org$" ignoreCase="true" />
            <add input="{REQUEST_URI}" pattern="^/\.well-known/acme-challenge/" negate="true" />
          </conditions>
          <action type="Redirect" url="https://{HTTP_HOST}/{R:1}" redirectType="Found" appendQueryString="true" />
        </rule>
      </rules>
    </rewrite>
  </system.webServer>
</configuration>
'@

$TwoRewriteBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <httpProtocol><customHeaders /></httpProtocol>
    <rewrite><rules /></rewrite>
    <rewrite><rules /></rewrite>
  </system.webServer>
</configuration>
'@

$BrokenXmlBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <httpProtocol>
  </system.webServer>
'@

# --- montage ---------------------------------------------------------------
New-Directory $script:TempRoot
New-Directory (Join-Path $script:TempRoot 'templates')
$templates = Join-Path $script:TempRoot 'templates'
$defaultTemplate = Join-Path (Join-Path $PSScriptRoot '..\..') 'DNNPlatform\web.config.example'
if (-not (Test-Path -LiteralPath $defaultTemplate)) {
    Write-Output ('[ROUGE] gabarit du depot introuvable : {0}' -f $defaultTemplate)
    Write-Output 'AUTOTEST: FAIL (0 cas)'
    exit 1
}
$defaultTemplate = (Resolve-Path -LiteralPath $defaultTemplate).ProviderPath
$templateText = [IO.File]::ReadAllText($defaultTemplate, [Text.Encoding]::UTF8)
$templateNl = if (([regex]::Matches($templateText, "`r`n")).Count -gt 0) { "`r`n" } else { "`n" }
$templateBlock = Get-TextBlock $templateText '<rewrite>' '</rewrite>' $templateNl
$templateRule = Get-TextBlock $templateText '<rule name="HTTP to HTTPS" stopProcessing="true">' '</rule>' $templateNl
if ($null -eq $templateBlock -or $null -eq $templateRule) {
    Write-Output '[ROUGE] le gabarit ne porte pas les bornes attendues (<rewrite>/<rule>)'
    Write-Output 'AUTOTEST: FAIL (0 cas)'
    exit 1
}

$acmeFlip = Join-Path $templates 'acme-flip.example'
$acmeGone = Join-Path $templates 'acme-gone.example'
[IO.File]::WriteAllText($acmeFlip, ($templateText -replace '(acme-challenge/" )negate="true"', '$1negate="false"'), (New-Object System.Text.UTF8Encoding($false)))
$acmeLines = @($templateText -split [regex]::Escape($templateNl) | Where-Object { $_ -notmatch 'acme-challenge' })
[IO.File]::WriteAllText($acmeGone, ($acmeLines -join $templateNl), (New-Object System.Text.UTF8Encoding($false)))
Assert-That ((Get-Content -LiteralPath $acmeFlip -Raw) -match 'acme-challenge/" negate="false"') 'mutant ACME inverse : ecrit'
Assert-That ((Get-Content -LiteralPath $acmeGone -Raw) -notmatch 'acme-challenge') 'mutant ACME retire : ecrit'

# Fabrique une arborescence servie neuve et rend ses chemins.
function New-Case {
    param([string]$Name, [string]$Body, [string]$Encoder = 'utf8bom', [bool]$Lf = $false)
    $root = Join-Path $script:TempRoot $Name
    $served = Join-Path $root 'served'
    $backups = Join-Path $root 'backups'
    New-Directory $served
    New-Directory $backups
    Write-Fixture (Join-Path $served 'web.config') $Body $Encoder $Lf
    $script:Fixtures++
    [pscustomobject]@{ Name = $Name; Root = $root; Served = $served; Backups = $backups; Config = (Join-Path $served 'web.config') }
}

# ===========================================================================
Write-Output '== A1 : essai a blanc, aucune section rewrite =========================='
$c = New-Case 'a1-dryrun' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A1 essai a blanc'
Assert-Contains $r 'essai a blanc concluant' 'A1 dit ne rien avoir ecrit'
Assert-Contains $r 'position : ligne \d+, juste apres </httpProtocol>' 'A1 nomme la position'
Assert-Contains $r 'module URL Rewrite : present' 'A1 rapporte la sonde'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'A1 fichier inchange'
Assert-That (@(Get-ChildItem $c.Backups -Force).Count -eq 0) 'A1 aucune sauvegarde creee'

Write-Output '== A2 : pose, section rewrite absente =================================='
$c = New-Case 'a2-apply' $BaseBody
if ($script:OnWindows) {
    # Le temporaire nait dans le dossier de SAUVEGARDE : lui donner une ACE heritee que le
    # dossier servi n a pas rend la perte visible (mesure 2026-12-05 : un File.Replace nu
    # AJOUTE cette ACE au fichier servi — c est l incident du 2026-11-29 sous sa forme
    # additive). Sans cette asymetrie, les deux dossiers heritent pareil et le defaut
    # reste invisible : une fixture qui ne peut pas perdre ne prouve rien.
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
    $dirAcl = Get-Acl -LiteralPath $c.Backups
    $dirAcl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule($sid, 'Read', 'ContainerInherit, ObjectInherit', 'None', 'Allow')))
    Set-Acl -LiteralPath $c.Backups -AclObject $dirAcl
}
$shaBefore = Get-Sha $c.Config
$aclBefore = $null
if ($script:OnWindows) { $aclBefore = (Get-Acl -LiteralPath $c.Config).Sddl }
$beforeText = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A2 pose'
Assert-Contains $r 'regle «HTTP to HTTPS» posee' 'A2 annonce la pose'
Assert-Contains $r 'RETOUR_ARRIERE: Copy-Item' 'A2 imprime le retour arriere'
$afterText = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)
$afterBlock = Get-TextBlock $afterText '<rewrite>' '</rewrite>' "`r`n"
Assert-That ($null -ne $afterBlock) 'A2 le bloc <rewrite> est present'
# Les controles suivants DEPENDENT du bloc : les garder, sinon une assertion rouge
# ferait planter le harnais et le rouge ne serait jamais imprime.
if ($null -ne $afterBlock) {
    Assert-That ($afterBlock -ceq $templateBlock) 'A2 bloc insere IDENTIQUE a la tranche du gabarit (octet pour octet)'
    $pos = $afterText.IndexOf($afterBlock)
    Assert-That ($pos -gt 0) 'A2 bloc localisable'
    if ($pos -gt 0) {
        $rebuilt = $afterText.Remove($pos, $afterBlock.Length + 2)
        Assert-That ($rebuilt -ceq $beforeText) 'A2 retirer l insertion redonne le fichier d origine'
    }
}
try { $doc = New-Object System.Xml.XmlDocument; $doc.LoadXml($afterText); $xmlOk = $true } catch { $xmlOk = $false }
Assert-That $xmlOk 'A2 le fichier pose est du XML valide'
$bak = @(Get-ChildItem $c.Backups -Filter '*.bak')
Assert-That ($bak.Count -eq 1) 'A2 exactement une sauvegarde'
Assert-That ($bak.Count -eq 1 -and (Get-Sha $bak[0].FullName) -ceq $shaBefore) 'A2 sauvegarde identique a l original'
Assert-That (@(Get-ChildItem $c.Backups -Force -Filter '.*new*').Count -eq 0) 'A2 aucun temporaire laisse'
$bytesAfter = [IO.File]::ReadAllBytes($c.Config)
Assert-That ($bytesAfter[0] -eq 0xEF -and $bytesAfter[1] -eq 0xBB -and $bytesAfter[2] -eq 0xBF) 'A2 BOM UTF-8 preserve'
Assert-Contains $r ([regex]::Escape((Get-Sha $c.Config))) 'A2 SHA256_APRES imprime = empreinte du fichier ecrit'
if ($script:OnWindows) {
    # Oracle INDEPENDANT du module (qui calcule une empreinte sur les regles) : on compare
    # le SDDL rendu par Get-Acl avant et apres. Perdre l heritage, une ACE ou le proprietaire
    # change ce texte — c est l incident du 2026-11-29 que cette assertion epingle.
    # Seule difference toleree, MESUREE le 2026-12-05 : le drapeau de conteneur « AI »
    # (DACL auto-inherited) apparait apres la reecriture ; proprietaire, groupe, les ACE
    # et l etat d heritage sont identiques. Il est neutralise des deux cotes, tout le
    # reste reste compare a l identique.
    $aclAfter = (Get-Acl -LiteralPath $c.Config).Sddl
    $normBefore = $aclBefore -replace 'D:AI', 'D:'
    $normAfter = $aclAfter -replace 'D:AI', 'D:'
    Assert-That ($normAfter -ceq $normBefore) 'A2 descripteur de securite inchange (proprietaire, droits, heritage ; drapeau AI neutralise)'
    Assert-Contains $r 'droits : descripteur capture' 'A2 le module de preservation des droits a bien ete utilise'
}

Write-Output '== A3 : rejeu = idempotence ==========================================='
$shaPosed = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A3 rejeu'
Assert-Contains $r 'DEJA POSEE' 'A3 dit deja posee'
Assert-That ((Get-Sha $c.Config) -ceq $shaPosed) 'A3 rejeu sans ecriture'
Assert-That (@(Get-ChildItem $c.Backups -Filter '*.bak').Count -eq 1) 'A3 toujours une seule sauvegarde'

Write-Output '== A4 : pose quand une section <rewrite> existe deja =================='
$c = New-Case 'a4-existing' $OtherRuleBody
$beforeText = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A4 pose avec rewrite existant'
Assert-Contains $r 'a la fin du <rules> existant' 'A4 nomme la position'
$afterText = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)
try { $doc = New-Object System.Xml.XmlDocument; $doc.LoadXml($afterText); $xmlOk = $true } catch { $xmlOk = $false }
Assert-That $xmlOk 'A4 XML valide'
$rules = @($doc.SelectNodes('//*[local-name()="system.webServer"]/*[local-name()="rewrite"]/*[local-name()="rules"]/*[local-name()="rule"]'))
Assert-That ($rules.Count -eq 2) 'A4 deux regles apres pose'
$names = ($rules | ForEach-Object { $_.GetAttribute('name') }) -join '|'
Assert-That ($names -ceq 'DNN Other|HTTP to HTTPS') 'A4 la regle existante precede, la notre suit'
$afterRule = Get-TextBlock $afterText '<rule name="HTTP to HTTPS" stopProcessing="true">' '</rule>' "`r`n"
Assert-That ($null -ne $afterRule) 'A4 la regle inseree est presente'
if ($null -ne $afterRule) {
    Assert-That ($afterRule -ceq $templateRule) 'A4 regle inseree IDENTIQUE a la tranche <rule> du gabarit'
    $posRule = $afterText.IndexOf($afterRule)
    if ($posRule -gt 0) {
        Assert-That (($afterText.Remove($posRule, $afterRule.Length + 2)) -ceq $beforeText) 'A4 retirer l insertion redonne le fichier d origine'
    }
}
Assert-That ((@($doc.SelectNodes('//*[local-name()="rule"]') | Where-Object { $_.GetAttribute('name') -ceq 'DNN Other' })).Count -eq 1) 'A4 regle preexistante intacte'

Write-Output '== A5 : rejeu sur <rewrite> existant =================================='
$shaPosed = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A5 rejeu'
Assert-Contains $r 'DEJA POSEE' 'A5 dit deja posee'
Assert-That ((Get-Sha $c.Config) -ceq $shaPosed) 'A5 rejeu sans ecriture'

Write-Output '== A6 : sans </httpProtocol> (ancre de repli) ========================='
$c = New-Case 'a6-nohttp' $NoHttpBody
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A6 pose sans httpProtocol'
Assert-Contains $r 'juste avant </system.webServer>' 'A6 nomme l ancre de repli'
$afterText = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)
try { $doc = New-Object System.Xml.XmlDocument; $doc.LoadXml($afterText); $xmlOk = $true } catch { $xmlOk = $false }
Assert-That $xmlOk 'A6 XML valide'
Assert-That ((Get-TextBlock $afterText '<rewrite>' '</rewrite>' "`r`n") -ceq $templateBlock) 'A6 bloc identique au gabarit'

Write-Output '== A7 : fichier sans BOM et fichier UTF-16LE =========================='
$c = New-Case 'a7-nobom' $BaseBody 'utf8'
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A7 pose sans BOM'
$bytes = [IO.File]::ReadAllBytes($c.Config)
Assert-That (-not ($bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF)) 'A7 aucun BOM ajoute'
Assert-That (([IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)) -match '<rule name="HTTP to HTTPS"') 'A7 regle lisible'
$c = New-Case 'a7-utf16' $BaseBody 'utf16le'
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A7 pose UTF-16LE'
$bytes = [IO.File]::ReadAllBytes($c.Config)
Assert-That ($bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) 'A7 BOM UTF-16LE preserve'
$decoded = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::Unicode)
Assert-That ($decoded -match '<rule name="HTTP to HTTPS"') 'A7 regle lisible en UTF-16'

Write-Output '== M1 : module URL Rewrite ABSENT (mutant exige) ======================'
$c = New-Case 'm1-nomodule' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'absent')
Assert-ExitCode $r 2 'M1 refuse'
Assert-Contains $r 'module URL Rewrite n.est pas installe' 'M1 nomme le module'
Assert-Contains $r '500\.19' 'M1 nomme la consequence (500.19)'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M1 fichier inchange'
Assert-That (@(Get-ChildItem $c.Backups -Force).Count -eq 0) 'M1 aucune sauvegarde'
$r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'absent')
Assert-ExitCode $r 2 'M1 refuse aussi en essai a blanc (on ne prepare pas une pose impossible)'

Write-Output '== M2 : regle de meme nom, contenu DIFFERENT (mutant exige) ==========='
$c = New-Case 'm2-conflict' $ConflictingRuleBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 3 'M2 conflit'
Assert-Contains $r 'CONFLIT' 'M2 tag conflit'
Assert-Contains $r 'RedirectType: attendu «Permanent», trouve «Found»' 'M2 nomme le champ qui differe'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M2 fichier inchange'
Assert-That (@(Get-ChildItem $c.Backups -Force).Count -eq 0) 'M2 aucune sauvegarde'

Write-Output '== M3 : exemption ACME perdue (mutant exige, deux formes) ============='
$c = New-Case 'm3-acme-flip' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-Template', $acmeFlip, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 2 'M3a negate inverse refuse'
Assert-Contains $r 'condition \{REQUEST_URI\}\.Negate' 'M3a nomme la condition ACME'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M3a fichier inchange'
$c = New-Case 'm3-acme-gone' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-Template', $acmeGone, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 2 'M3b condition ACME retiree refusee'
Assert-Contains $r 'condition \{REQUEST_URI\}: absente' 'M3b nomme la condition absente'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M3b fichier inchange'

Write-Output '== M4 : sauvegarde DANS l arbre servi ================================='
$c = New-Case 'm4-backup-inside' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Served, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 2 'M4 refuse une sauvegarde servie'
Assert-Contains $r 'DANS l arbre servi' 'M4 nomme la cause'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M4 fichier inchange'

Write-Output '== M5 : XML invalide =================================================='
$c = New-Case 'm5-brokenxml' $BrokenXmlBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 2 'M5 refuse un XML casse'
Assert-Contains $r 'pas du XML valide' 'M5 nomme la cause'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M5 fichier inchange'

Write-Output '== M6 : deux sections <rewrite> ======================================='
$c = New-Case 'm6-tworewrite' $TwoRewriteBody
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 2 'M6 refuse une structure ambigue'
Assert-Contains $r '2 sections <rewrite>' 'M6 nomme le compte'

Write-Output '== M7 : fins de ligne differentes du gabarit =========================='
if ($templateNl -ceq "`r`n") {
    $c = New-Case 'm7-lf' $BaseBody 'utf8' $true
    $r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
    Assert-ExitCode $r 2 'M7 refuse LF contre gabarit CRLF'
    Assert-Contains $r 'fins de ligne differentes' 'M7 nomme la cause'
}
else { Assert-That $true 'M7 non applicable (gabarit en LF)' }

Write-Output '== M8 : sonde du module inexecutable (fail-closed) ===================='
$c = New-Case 'm8-probe-broken' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'broken')
Assert-ExitCode $r 2 'M8 refuse sur sonde indeterminee'
Assert-Contains $r 'INDETERMINE' 'M8 nomme l etat'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M8 fichier inchange'

Write-Output '== M9 : web.config absent ============================================='
$c = New-Case 'm9-noconfig' $BaseBody
Remove-Item -LiteralPath $c.Config -Force
$r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'present')
Assert-ExitCode $r 2 'M9 refuse une cible sans web.config'
Assert-Contains $r "absent : il n.y a pas de configuration servie" 'M9 nomme la cause'

Write-Output '== M10 : regle deja posee MAIS module absent =========================='
$c = New-Case 'm10-present-nomodule' $BaseBody
$null = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
$shaPosed = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'absent')
Assert-ExitCode $r 2 'M10 signale l etat degrade'
Assert-Contains $r 'DEJA POSEE' 'M10 dit que la regle est ecrite'
Assert-Contains $r '500\.19' 'M10 nomme la consequence'
Assert-That ((Get-Sha $c.Config) -ceq $shaPosed) 'M10 ne touche pas au fichier'

# --- bilan -----------------------------------------------------------------
Write-Output ''
if ($script:Failures.Count -eq 0) {
    Write-Output ('AUTOTEST: PASS ({0} controles, {1} fixtures)' -f $script:Checks, $script:Fixtures)
    Remove-Item -LiteralPath $script:TempRoot -Recurse -Force
    exit 0
}
Write-Output ('AUTOTEST: FAIL ({0} controles, {1} rouges)' -f $script:Checks, $script:Failures.Count)
foreach ($f in $script:Failures) { Write-Output ('  - {0}' -f $f) }
Write-Output ('repertoire conserve : {0}' -f $script:TempRoot)
exit 1
