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

  Groupes de cas :
    A   positifs (essai a blanc, pose, idempotence, encodages, descripteur) ; A8 a A11 :
        les <location> (W2-42 (3), 07/12) -- un web.config servi porte un <system.webServer>
        par <location>, la regle se pose dans celui de RACINE ;
    M   REFUS — un cas par refus de l'outil (M1 a M25 ; M23 a M25 : la racine introuvable,
        double, ou absente derriere un <location>) ;
    P   la sonde REELLE du module (`-ModuleProbe auto`), sur un dossier Windows et une
        ruche de registre FACTICES (variables du processus, remises ensuite) ; P5 refuse
        une pose pendant que le seam d'auto-test est defini et que la sonde conclut
        « present » (un verdict peut etre FABRIQUE), et pose sans le seam (controle positif) ;
    G   la garde « web.config suivi par git » (depot reel, git absent, .git sans depot) ;
    R   le RETOUR ARRIERE, par un module de droits factice (-AclModule) qui echoue au
        bon endroit : remplacement fait, refuse, droits non remis, octets errones, et
        R6 « rend la main SANS lever » : seul le descripteur RELU par l outil peut le voir.

  Chaque cas de garde a son MUTANT ROUGE de l'outil, joue et mesure : fiche du
  2026-12-05, section 7. La campagne de mutants est REJOUABLE par une commande
  (`tools/2173-w242-mutant-campaign.py`) : chaque mutant porte son ANCRE unique, sa
  forme mutante et le CAS qui doit le tuer. Trois instruments du banc sont eux-memes
  controles, car un cas qui ne peut pas echouer ne prouve rien : la marque laissee par le
  module factice (le remplacement A eu lieu), l'asymetrie de droits du dossier de
  sauvegarde (une perte de droits est VISIBLE), et le dossier / la ruche factices
  (nommes dans la sortie).

  Windows seulement (« non applicable » ailleurs, dont sur la machine d'integration
  ubuntu) : le descripteur de securite (A2), M22 (module de droits), P4 (registre) et
  R1 a R6 (retour arriere). P3 (ni windir ni SystemRoot) tourne sous PowerShell 7 et
  sur ubuntu ; sous Windows PowerShell 5.1 il est declare non applicable (mesure du
  2026-12-06 : sans SystemRoot, Get-FileHash ne charge plus son fournisseur). La ligne
  finale dit sous quel PowerShell le banc a tourne.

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
    try {
        $text = & $script:Tool @params 2>&1 | Out-String -Width 4096
        $code = $LASTEXITCODE
    }
    catch {
        # Un mutant qui fait planter l outil ne doit pas tuer le BANC : sans ce filet le
        # cas disparait et le harnais ne lit qu un rc=1 sans verdict (mesure 2026-12-06).
        $text = ('EXCEPTION NON INTERCEPTEE : ' + ($_ | Out-String))
        $code = -1
    }
    [pscustomobject]@{ ExitCode = $code; Output = $text }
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

# Numero (base 1) de la n-ieme ligne du corps dont le texte ramene est EXACTEMENT $Trimmed.
# Sert aux cas A8 a A11 a nommer, AVANT l appel, la ligne qui doit servir d ancre : un numero
# attendu calcule par le cas ne peut pas etre recopie de la sortie de l outil.
function Get-LineNumber {
    param([string]$Body, [string]$Trimmed, [int]$Nth = 1)
    $seen = 0
    $all = $Body -split "`r?`n"
    for ($i = 0; $i -lt $all.Count; $i++) {
        if ($all[$i].Trim() -ceq $Trimmed) {
            $seen++
            if ($seen -eq $Nth) { return $i + 1 }
        }
    }
    return -1
}

function Get-Sha {
    param([string]$Path)
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
}

# Un refus se lit sur QUATRE choses : le code, la cause nommee, le fichier servi intact,
# et aucune sauvegarde commencee. Un refus qui ne nomme pas sa cause est un refus que
# l'operateur contourne.
function Assert-Refused {
    param([string]$Label, $Result, [int]$Code, [string]$Cause, $Case, [string]$ShaBefore)
    $tag = switch ($Code) { 3 { 'CONFLIT' } 4 { 'ERREUR' } default { 'REFUS' } }
    Assert-ExitCode $Result $Code ('{0} : refus' -f $Label)
    Assert-RefusedLine $Result $tag $Cause ('{0} : nomme la cause' -f $Label)
    Assert-That ((Get-Sha $Case.Config) -ceq $ShaBefore) ('{0} : fichier inchange' -f $Label)
    Assert-That (@(Get-ChildItem $Case.Backups -Force).Count -eq 0) ('{0} : aucune sauvegarde' -f $Label)
}

# La cause doit etre portee par la LIGNE de refus de l'outil, pas par un texte recopie
# n'importe ou dans la sortie. Mesure du 2026-12-06 : les mutations qui remplacent le
# `Fail` d'un garde par un simple `Write-Output` laissent le MESSAGE imprime et un garde
# ulterieur rend le meme code 2 — deux cas restaient VERTS alors que le garde vise ne
# decidait plus rien. Le prefixe `[REFUS]` / `[CONFLIT]` / `[ERREUR]` est ecrit par Fail
# seul : l'exiger rend chaque cas capable de distinguer SON garde.
function Assert-RefusedLine {
    param($Result, [string]$Tag, [string]$Pattern, [string]$Label)
    Assert-Contains $Result ('(?m)^\[' + $Tag + '\] [^\r\n]*' + $Pattern) $Label
}

# Joue un bloc avec des variables d'environnement du PROCESSUS remplacees, puis les
# remet EXACTEMENT (leur valeur, ou leur absence). Rend la sortie du bloc.
function Invoke-WithEnvironment {
    param([hashtable]$Variables, [scriptblock]$Body)
    $saved = @{}
    foreach ($name in $Variables.Keys) { $saved[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
    try {
        foreach ($name in $Variables.Keys) {
            $value = if ($null -eq $Variables[$name]) { [NullString]::Value } else { [string]$Variables[$name] }
            [Environment]::SetEnvironmentVariable($name, $value, 'Process')
        }
        & $Body
    }
    finally {
        foreach ($name in $saved.Keys) {
            $value = if ($null -eq $saved[$name]) { [NullString]::Value } else { [string]$saved[$name] }
            [Environment]::SetEnvironmentVariable($name, $value, 'Process')
        }
    }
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

# --- W2-42 (3), 07/12 : un web.config SERVI porte d autres <system.webServer> -------------
# Forme du fichier de production (mesure web2 du 06/12) : UN <system.webServer> de racine,
# puis des <location> qui portent chacun le leur. Chaque fixture met un PIEGE dans un
# <location> -- un </httpProtocol>, un </rewrite> ou un </rules> -- pour prouver que les
# ancres se cherchent dans la racine SEULE. Deux defauts sont ainsi visees : l axe
# descendant, qui lisait 17 elements dans le fichier de production et le refusait, et une
# recherche d ancre « dans tout le fichier », qui prend le premier (ou le dernier) venu.
$LocationBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.web>
    <compilation debug="false" />
  </system.web>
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
  <location path="admin">
    <system.webServer>
      <httpProtocol>
        <customHeaders>
          <add name="X-Frame-Options" value="DENY" />
        </customHeaders>
      </httpProtocol>
      <handlers>
        <add name="AdminHandler" path="admin" verb="*" type="Sample" />
      </handlers>
    </system.webServer>
  </location>
  <location path="api">
    <system.webServer>
      <rewrite>
        <rules>
          <rule name="Location Rule" stopProcessing="true">
            <match url="^api/(.*)$" />
            <action type="Rewrite" url="Default.aspx" />
          </rule>
        </rules>
      </rewrite>
      <security>
        <authentication>
          <anonymousAuthentication enabled="false" />
        </authentication>
      </security>
    </system.webServer>
  </location>
</configuration>
'@

$LocationRewriteBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <location path="before">
    <system.webServer>
      <rewrite>
        <rules>
          <rule name="Before Rule" stopProcessing="true">
            <match url="^before/(.*)$" />
            <action type="Rewrite" url="Default.aspx" />
          </rule>
        </rules>
      </rewrite>
    </system.webServer>
  </location>
  <system.webServer>
    <httpProtocol>
      <customHeaders />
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
  <location path="after">
    <system.webServer>
      <rewrite>
        <rules>
          <rule name="After Rule" stopProcessing="true">
            <match url="^after/(.*)$" />
            <action type="Rewrite" url="Default.aspx" />
          </rule>
        </rules>
      </rewrite>
    </system.webServer>
  </location>
</configuration>
'@

$LocationSameNameBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <httpProtocol>
      <customHeaders />
    </httpProtocol>
  </system.webServer>
  <location path="shop">
    <system.webServer>
      <rewrite>
        <rules>
          <rule name="HTTP to HTTPS" stopProcessing="true">
            <match url="shop/(.*)" />
            <action type="Redirect" url="https://{HTTP_HOST}/{R:1}" redirectType="Found" />
          </rule>
        </rules>
      </rewrite>
    </system.webServer>
  </location>
</configuration>
'@

$CommentedServerBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <!--
  <system.webServer>
    <httpProtocol><customHeaders /></httpProtocol>
  </system.webServer>
  -->
  <system.webServer>
    <httpProtocol>
      <customHeaders />
    </httpProtocol>
  </system.webServer>
</configuration>
'@

$InlineServerBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.web>
    <compilation debug="false" />
  </system.web>
  <system.webServer><httpProtocol><customHeaders /></httpProtocol></system.webServer>
</configuration>
'@

$TwoRootServerBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <httpProtocol><customHeaders /></httpProtocol>
  </system.webServer>
  <location path="admin">
    <system.webServer>
      <handlers />
    </system.webServer>
  </location>
  <system.webServer>
    <modules runAllManagedModulesForAllRequests="true" />
  </system.webServer>
</configuration>
'@

$LocationOnlyBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.web>
    <compilation debug="false" />
  </system.web>
  <location path="admin">
    <system.webServer>
      <handlers />
    </system.webServer>
  </location>
</configuration>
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
#
# Le temporaire nait dans le dossier de SAUVEGARDE : lui donner une ACE heritee que le
# dossier servi n a pas rend la perte visible (mesure 2026-12-05 : un File.Replace nu
# AJOUTE cette ACE au fichier servi — c est l incident du 2026-11-29 sous sa forme
# additive). Sans cette asymetrie, les deux dossiers heritent pareil et le defaut
# reste invisible : une fixture qui ne peut pas perdre ne prouve rien.
# Partagee par A2 et par R1 a R4. Ne fait rien hors Windows.
function Add-BackupAsymmetry {
    param($Case)
    if (-not $script:OnWindows) { return }
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User
$dirAcl = Get-Acl -LiteralPath $Case.Backups
$dirAcl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule($sid, 'Read', 'ContainerInherit, ObjectInherit', 'None', 'Allow')))
Set-Acl -LiteralPath $Case.Backups -AclObject $dirAcl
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
# Le temporaire nait dans le dossier de SAUVEGARDE : sans une asymetrie de droits
# entre ce dossier et le dossier servi, une PERTE de droits reste invisible (mesure
# 2026-12-05). Posee par Add-BackupAsymmetry, partagee avec R1 a R4.
Add-BackupAsymmetry $c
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

# --- W2-42 (3), 07/12 : les <location> --------------------------------------
# Un web.config servi porte UN <system.webServer> de racine et d'autres, un par <location>.
# La regle se pose dans celui de RACINE : c est ce que disent les cas A8 a A11, chacun avec
# son piege. Les numeros de lignes attendus sont CALCULES sur la fixture avant l appel -- un
# numero recopie de la sortie de l outil ne prouverait rien.

# Sur un fichier POSE dont la racine n avait pas de <rewrite> : le bloc du gabarit est insere
# dans le <system.webServer> de RACINE. Dans les fixtures, l element de racine est la ligne a
# DEUX espaces d indentation ; ceux des <location> en ont quatre. Le document apose est rendu
# par [ref], jamais par le pipeline : un [ROUGE] emis dans la fonction serait alors CAPTURE
# par l appelant au lieu d etre imprime (mesure du 07/12 : le cas plantait sans dire pourquoi).
# $OutDoc.Value reste $null si le fichier apose n est pas bien forme.
function Assert-BlockPosedInRoot {
    param([string]$Label, $Case, [string]$BeforeText, [ref]$OutDoc)
    # Nommage : les variables PowerShell sont insensibles a la casse -- un parametre [ref]$Doc
    # et une locale $doc n en font qu une (mesure du 07/12 : le cas rougissait sur XML valide).
    $OutDoc.Value = $null
    $afterText = [IO.File]::ReadAllText($Case.Config, [Text.Encoding]::UTF8)
    $doc = $null
    try { $doc = New-Object System.Xml.XmlDocument; $doc.LoadXml($afterText); $xmlOk = $true } catch { $xmlOk = $false }
    Assert-That $xmlOk ('{0} XML valide' -f $Label)
    $OutDoc.Value = $doc
    $afterBlock = Get-TextBlock $afterText '<rewrite>' '</rewrite>' "`r`n"
    Assert-That ($null -ne $afterBlock) ('{0} le bloc <rewrite> est present' -f $Label)
    if ($null -eq $afterBlock) { return }
    Assert-That ($afterBlock -ceq $templateBlock) ('{0} bloc insere IDENTIQUE a la tranche du gabarit (octet pour octet)' -f $Label)
    $pos = $afterText.IndexOf($afterBlock)
    $rebuilt = if ($pos -gt 0) { $afterText.Remove($pos, $afterBlock.Length + 2) } else { '' }
    Assert-That ($rebuilt -ceq $BeforeText) ('{0} retirer l insertion redonne le fichier d origine (les <location> compris)' -f $Label)
    # Derniere ligne a deux espaces, pas la premiere : un commentaire peut en porter une copie.
    $rootOpenPos = $afterText.LastIndexOf("`r`n  <system.webServer>`r`n", [StringComparison]::Ordinal)
    $rootClosePos = $afterText.LastIndexOf("`r`n  </system.webServer>`r`n", [StringComparison]::Ordinal)
    Assert-That ($pos -gt $rootOpenPos -and $pos -lt $rootClosePos) ('{0} bloc insere DANS le <system.webServer> de racine' -f $Label)
}

Write-Output '== A8 : servi a <location> -- la regle se pose en RACINE ==============='
# Piege : le </httpProtocol> du <location> « admin » (2e ligne </httpProtocol> du fichier).
# L axe descendant lisait 3 <system.webServer> ici (17 dans le fichier de production) et
# refusait ce fichier sain.
$rootHttpLine = Get-LineNumber $LocationBody '</httpProtocol>' 1
$rootOpenLine = Get-LineNumber $LocationBody '<system.webServer>' 1
$rootCloseLine = Get-LineNumber $LocationBody '</system.webServer>' 1
Assert-That (([regex]::Matches($LocationBody, '(?m)^\s*<system\.webServer>\s*$')).Count -eq 3 -and (Get-LineNumber $LocationBody '</httpProtocol>' 2) -gt $rootHttpLine -and (Get-LineNumber $LocationBody '</system.webServer>' 3) -gt $rootCloseLine) 'A8 fixture : 3 <system.webServer> (racine, puis un par <location>), 2 lignes </httpProtocol>'
$c = New-Case 'a8-location-dryrun' $LocationBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A8 essai a blanc'
Assert-Contains $r ('position : ligne {0}, juste apres </httpProtocol>' -f $rootHttpLine) 'A8 ancre = le </httpProtocol> de RACINE'
Assert-Contains $r ('<system.webServer> de racine : lignes {0} a {1}' -f $rootOpenLine, $rootCloseLine) 'A8 nomme la tranche de racine'
Assert-Contains $r '2 autre\(s\), non enfants directs de <configuration> : ignores' 'A8 DIT combien d autres <system.webServer> sont lus et ignores'
Assert-Contains $r '0 section\(s\) <rewrite>' 'A8 le <rewrite> du <location> n est pas compte en racine'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'A8 fichier inchange'
Assert-That (@(Get-ChildItem $c.Backups -Force).Count -eq 0) 'A8 aucune sauvegarde creee'
$c = New-Case 'a8-location-apply' $LocationBody
$beforeText = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A8 pose'
Assert-Contains $r 'regle «HTTP to HTTPS» posee' 'A8 annonce la pose'
$doc = $null
Assert-BlockPosedInRoot 'A8' $c $beforeText ([ref]$doc)
if ($null -ne $doc) {
    $rootRules = @($doc.SelectNodes('/configuration/system.webServer/rewrite/rules/rule'))
    Assert-That ($rootRules.Count -eq 1 -and $rootRules[0].GetAttribute('name') -ceq 'HTTP to HTTPS') 'A8 la racine porte la regle posee, elle seule'
    $locationRules = @($doc.SelectNodes('/configuration/location/system.webServer/rewrite/rules/rule'))
    Assert-That ($locationRules.Count -eq 1 -and $locationRules[0].GetAttribute('name') -ceq 'Location Rule') 'A8 la regle du <location> est intacte'
    Assert-That (@($doc.SelectNodes('/configuration/location/system.webServer')).Count -eq 2) 'A8 les deux <system.webServer> de <location> sont toujours la'
}
$shaPosed = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A8 rejeu'
Assert-Contains $r 'DEJA POSEE' 'A8 rejeu = deja posee'
Assert-That ((Get-Sha $c.Config) -ceq $shaPosed) 'A8 rejeu sans ecriture'

Write-Output '== A9 : <rewrite> en racine, un <location> avant et un apres ========='
# Pieges : les </rules> des deux <location> (1re et 3e lignes </rules> du fichier). Un outil
# qui prend le DERNIER </rewrite> du fichier compose une pose dans « after ».
$beforeRulesLine = Get-LineNumber $LocationRewriteBody '</rules>' 1
$rootRulesLine = Get-LineNumber $LocationRewriteBody '</rules>' 2
Assert-That ($beforeRulesLine -gt 0 -and $rootRulesLine -gt $beforeRulesLine -and (Get-LineNumber $LocationRewriteBody '</rules>' 3) -gt $rootRulesLine) 'A9 fixture : trois lignes </rules>, celle de la racine est la deuxieme'
$c = New-Case 'a9-location-rewrite' $LocationRewriteBody
$beforeText = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)
$r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A9 essai a blanc'
Assert-Contains $r ('position : ligne {0}, a la fin du <rules> existant' -f $rootRulesLine) 'A9 ancre = le </rules> de RACINE'
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A9 pose'
$afterText = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)
$doc = $null
try { $doc = New-Object System.Xml.XmlDocument; $doc.LoadXml($afterText); $xmlOk = $true } catch { $xmlOk = $false }
Assert-That $xmlOk 'A9 XML valide'
if ($null -ne $doc) {
    $rootRules = @($doc.SelectNodes('/configuration/system.webServer/rewrite/rules/rule'))
    Assert-That ($rootRules.Count -eq 2) 'A9 deux regles en racine'
    $names = ($rootRules | ForEach-Object { $_.GetAttribute('name') }) -join '|'
    Assert-That ($names -ceq 'DNN Other|HTTP to HTTPS') 'A9 la regle existante precede, la notre suit -- en RACINE'
    $locationNames = (@($doc.SelectNodes('/configuration/location/system.webServer/rewrite/rules/rule')) | ForEach-Object { $_.GetAttribute('name') }) -join '|'
    Assert-That ($locationNames -ceq 'Before Rule|After Rule') 'A9 les regles des <location> sont intactes'
}
$afterRule = Get-TextBlock $afterText '<rule name="HTTP to HTTPS" stopProcessing="true">' '</rule>' "`r`n"
Assert-That ($null -ne $afterRule) 'A9 la regle inseree est presente'
if ($null -ne $afterRule) {
    Assert-That ($afterRule -ceq $templateRule) 'A9 regle inseree IDENTIQUE a la tranche <rule> du gabarit'
    $posRule = $afterText.IndexOf($afterRule)
    $rebuilt = if ($posRule -gt 0) { $afterText.Remove($posRule, $afterRule.Length + 2) } else { '' }
    Assert-That ($rebuilt -ceq $beforeText) 'A9 retirer l insertion redonne le fichier d origine'
    # Derniere ligne a deux espaces : les <location> en ont quatre, mais un commentaire
    # pourrait porter une copie de la racine.
    $rootOpenPos = $afterText.LastIndexOf("`r`n  <system.webServer>`r`n", [StringComparison]::Ordinal)
    $rootClosePos = $afterText.LastIndexOf("`r`n  </system.webServer>`r`n", [StringComparison]::Ordinal)
    Assert-That ($rootOpenPos -gt 0 -and $posRule -gt $rootOpenPos -and $posRule -lt $rootClosePos) 'A9 regle inseree DANS le <system.webServer> de racine'
}

Write-Output '== A10 : regle de meme nom dans un <location> seulement =============='
# Le nom « HTTP to HTTPS » existe deja -- dans un <location>, avec un AUTRE contenu. Ce n est
# ni un conflit (la racine ne portait pas cette regle) ni « deja posee » : la regle se pose en
# racine, et celle du <location> n est pas touchee.
$c = New-Case 'a10-location-samename' $LocationSameNameBody
$beforeText = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A10 pose (ni conflit, ni deja posee)'
Assert-Contains $r 'regle «HTTP to HTTPS» posee' 'A10 annonce la pose'
Assert-That ($r.Output -notmatch 'CONFLIT') 'A10 pas de conflit : la racine ne portait pas cette regle'
$doc = $null
Assert-BlockPosedInRoot 'A10' $c $beforeText ([ref]$doc)
if ($null -ne $doc) {
    $rootRules = @($doc.SelectNodes('/configuration/system.webServer/rewrite/rules/rule'))
    Assert-That ($rootRules.Count -eq 1 -and $rootRules[0].GetAttribute('name') -ceq 'HTTP to HTTPS') 'A10 la racine porte UNE regle, « HTTP to HTTPS » (celle du gabarit : bloc identique ci-dessus)'
    $locationRules = @($doc.SelectNodes('/configuration/location/system.webServer/rewrite/rules/rule'))
    Assert-That ($locationRules.Count -eq 1 -and $locationRules[0].SelectSingleNode('match').GetAttribute('url') -ceq 'shop/(.*)') 'A10 la regle du <location> est intacte'
}
$shaPosed = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A10 rejeu'
Assert-Contains $r 'DEJA POSEE' 'A10 rejeu = deja posee (relue en RACINE)'
Assert-That ((Get-Sha $c.Config) -ceq $shaPosed) 'A10 rejeu sans ecriture'

Write-Output '== A11 : <system.webServer> en commentaire AVANT la racine ==========='
# Les lignes <system.webServer> et </system.webServer> du commentaire sont deux candidats de
# plus. La racine n est retenue que si sa tranche, analysee seule, est l element que le XML
# a trouve : l insertion tombe dans la vraie racine, apres la fin du commentaire.
$commentEndLine = Get-LineNumber $CommentedServerBody '-->' 1
$realHttpLine = Get-LineNumber $CommentedServerBody '</httpProtocol>' 1
Assert-That ($commentEndLine -gt 0 -and $realHttpLine -gt $commentEndLine -and (Get-LineNumber $CommentedServerBody '<system.webServer>' 2) -gt $commentEndLine) 'A11 fixture : un <system.webServer> en commentaire, puis la racine'
$c = New-Case 'a11-commented-server' $CommentedServerBody
$r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A11 essai a blanc'
Assert-Contains $r ('position : ligne {0}, juste apres </httpProtocol>' -f $realHttpLine) 'A11 ancre = le </httpProtocol> de la vraie racine'
Assert-Contains $r ('<system.webServer> de racine : lignes {0} a {1}' -f (Get-LineNumber $CommentedServerBody '<system.webServer>' 2), (Get-LineNumber $CommentedServerBody '</system.webServer>' 2)) 'A11 tranche de racine identifiee : la 2e paire, pas le commentaire'
$c = New-Case 'a11-commented-server-apply' $CommentedServerBody
$beforeText = [IO.File]::ReadAllText($c.Config, [Text.Encoding]::UTF8)
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 0 'A11 pose'
$doc = $null
Assert-BlockPosedInRoot 'A11' $c $beforeText ([ref]$doc)
if ($null -ne $doc) {
    Assert-That (@($doc.SelectNodes('/configuration/system.webServer/rewrite/rules/rule')).Count -eq 1) 'A11 la vraie racine porte la regle'
}

Write-Output '== M1 : module URL Rewrite ABSENT (mutant exige) ======================'
$c = New-Case 'm1-nomodule' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'absent')
Assert-ExitCode $r 2 'M1 refuse'
Assert-RefusedLine $r 'REFUS' 'module URL Rewrite n.est pas installe' 'M1 nomme le module'
Assert-RefusedLine $r 'REFUS' '500\.19' 'M1 nomme la consequence (500.19)'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M1 fichier inchange'
Assert-That (@(Get-ChildItem $c.Backups -Force).Count -eq 0) 'M1 aucune sauvegarde'
$r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'absent')
Assert-ExitCode $r 2 'M1 refuse aussi en essai a blanc (on ne prepare pas une pose impossible)'

Write-Output '== M2 : regle de meme nom, contenu DIFFERENT (mutant exige) ==========='
$c = New-Case 'm2-conflict' $ConflictingRuleBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 3 'M2 conflit'
Assert-RefusedLine $r 'CONFLIT' '' 'M2 tag conflit'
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
Assert-RefusedLine $r 'REFUS' 'DANS l arbre servi' 'M4 nomme la cause'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M4 fichier inchange'

Write-Output '== M5 : XML invalide =================================================='
$c = New-Case 'm5-brokenxml' $BrokenXmlBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 2 'M5 refuse un XML casse'
Assert-RefusedLine $r 'REFUS' 'pas du XML valide' 'M5 nomme la cause'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M5 fichier inchange'

Write-Output '== M6 : deux sections <rewrite> ======================================='
$c = New-Case 'm6-tworewrite' $TwoRewriteBody
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-ExitCode $r 2 'M6 refuse une structure ambigue'
Assert-RefusedLine $r 'REFUS' '2 sections <rewrite>' 'M6 nomme le compte'

Write-Output '== M7 : fins de ligne differentes du gabarit =========================='
if ($templateNl -ceq "`r`n") {
    $c = New-Case 'm7-lf' $BaseBody 'utf8' $true
    $r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
    Assert-ExitCode $r 2 'M7 refuse LF contre gabarit CRLF'
    Assert-RefusedLine $r 'REFUS' 'fins de ligne differentes' 'M7 nomme la cause'
}
else { Assert-That $true 'M7 non applicable (gabarit en LF)' }

Write-Output '== M8 : sonde du module inexecutable (fail-closed) ===================='
$c = New-Case 'm8-probe-broken' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'broken')
Assert-ExitCode $r 2 'M8 refuse sur sonde indeterminee'
Assert-RefusedLine $r 'REFUS' 'etat INDETERMINE' 'M8 nomme l etat'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'M8 fichier inchange'

Write-Output '== M9 : web.config absent ============================================='
$c = New-Case 'm9-noconfig' $BaseBody
Remove-Item -LiteralPath $c.Config -Force
$r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'present')
Assert-ExitCode $r 2 'M9 refuse une cible sans web.config'
Assert-RefusedLine $r 'REFUS' "absent : il n.y a pas de configuration servie" 'M9 nomme la cause'

Write-Output '== M10 : regle deja posee MAIS module absent =========================='
$c = New-Case 'm10-present-nomodule' $BaseBody
$null = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
$shaPosed = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'absent')
Assert-ExitCode $r 2 'M10 signale l etat degrade'
Assert-Contains $r 'DEJA POSEE' 'M10 dit que la regle est ecrite'
Assert-RefusedLine $r 'REFUS' '500\.19' 'M10 nomme la consequence'
Assert-That ((Get-Sha $c.Config) -ceq $shaPosed) 'M10 ne touche pas au fichier'

# ===========================================================================
# --- la suite des refus : un cas par refus de l outil -----------------------
# ===========================================================================
$NoWebServerBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.web>
    <compilation debug="false" />
  </system.web>
</configuration>
'@

$RewriteNoRulesBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <rewrite>
      <outboundRules />
    </rewrite>
  </system.webServer>
</configuration>
'@

$TwoSameNameBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <rewrite>
      <rules>
        <rule name="HTTP to HTTPS" stopProcessing="true">
          <match url="(.*)" />
          <action type="Redirect" url="https://{HTTP_HOST}/{R:1}" redirectType="Found" />
        </rule>
        <rule name="HTTP to HTTPS" stopProcessing="true">
          <match url="(.*)" />
          <action type="Redirect" url="https://{HTTP_HOST}/{R:1}" redirectType="Permanent" />
        </rule>
      </rules>
    </rewrite>
  </system.webServer>
</configuration>
'@

$CommentAnchorBody = @'
<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <system.webServer>
    <httpProtocol>
      <customHeaders>
        <add name="X-Frame-Options" value="SAMEORIGIN" />
      </customHeaders>
    </httpProtocol>
    <!--
</httpProtocol>
    -->
    <modules runAllManagedModulesForAllRequests="true" />
  </system.webServer>
</configuration>
'@

Write-Output '== M11 : -Apply sans -BackupDir ========================================'
$c = New-Case 'm11-apply-no-backupdir' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M11' $r 2 '-Apply exige -BackupDir' $c $shaBefore

Write-Output '== M12 : repertoire de sauvegarde inexistant =========================='
$c = New-Case 'm12-backupdir-missing' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', (Join-Path $c.Root 'absente'), '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M12' $r 2 'repertoire de sauvegarde inexistant' $c $shaBefore

Write-Output '== M13 : gabarit introuvable ============================================'
$c = New-Case 'm13-template-missing' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-Template', (Join-Path $templates 'no-such.example'), '-ModuleProbe', 'present')
Assert-Refused 'M13' $r 2 'gabarit introuvable' $c $shaBefore

Write-Output '== M14 : -Root inexistant ================================================'
$noRoot = Join-Path $script:TempRoot 'no-such-root'
$r = Invoke-Tool @('-Root', $noRoot, '-ModuleProbe', 'present')
Assert-ExitCode $r 2 'M14 refuse'
Assert-RefusedLine $r 'REFUS' "n.est pas un repertoire" 'M14 nomme la cause'
Assert-That (-not (Test-Path -LiteralPath $noRoot)) 'M14 rien n a ete cree'

Write-Output '== M15 : gabarit a deux sections <rewrite> =============================='
Assert-That (([regex]::Matches($templateText, [regex]::Escape($templateBlock))).Count -eq 1) 'M15 le bloc <rewrite> du gabarit est unique (sinon la fixture est mal construite)'
$twoRewriteTemplate = Join-Path $templates 'two-rewrite.example'
[IO.File]::WriteAllText($twoRewriteTemplate, $templateText.Replace($templateBlock, $templateBlock + $templateNl + $templateBlock), (New-Object System.Text.UTF8Encoding($false)))
Assert-That (([regex]::Matches([IO.File]::ReadAllText($twoRewriteTemplate, [Text.Encoding]::UTF8), '<rewrite>')).Count -eq 2) 'M15 gabarit mutant ecrit (deux sections <rewrite>)'
$c = New-Case 'm15-template-two-rewrite' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-Template', $twoRewriteTemplate, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M15' $r 2 'on attend exactement une section <rewrite> \(trouve 2 ouvrante' $c $shaBefore

Write-Output '== M16 : servi sans <system.webServer> =================================='
$c = New-Case 'm16-no-webserver' $NoWebServerBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M16' $r 2 'on attend exactement un <system.webServer> \(trouve 0\)' $c $shaBefore

Write-Output '== M17 : <rewrite> existant sans <rules> ================================'
$c = New-Case 'm17-rewrite-without-rules' $RewriteNoRulesBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M17' $r 2 "n.a pas exactement un <rules> \(trouve 0\)" $c $shaBefore

Write-Output '== M18 : deux regles portant deja le nom attendu ========================'
$c = New-Case 'm18-two-same-name' $TwoSameNameBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M18' $r 3 '2 regles portent deja le nom' $c $shaBefore
Assert-RefusedLine $r 'CONFLIT' '' 'M18 porte le tag conflit'

Write-Output '== M19 : fins de ligne MIXTES dans le servi =============================='
$c = New-Case 'm19-mixed-eol' $BaseBody
$mixed = $BaseBody -replace "`r?`n", "`r`n"
$firstCr = $mixed.IndexOf("`r`n")
$mixed = $mixed.Remove($firstCr, 2).Insert($firstCr, "`n")
[IO.File]::WriteAllText($c.Config, $mixed, (New-Object System.Text.UTF8Encoding($true)))
Assert-That (([regex]::Matches($mixed, "(?<!`r)`n")).Count -eq 1) 'M19 fixture : exactement un LF seul au milieu de CRLF'
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M19' $r 2 'fins de ligne MIXTES' $c $shaBefore

Write-Output '== M20 : </httpProtocol> aussi dans un commentaire (ancre ambigue) ======'
$c = New-Case 'm20-comment-anchor' $CommentAnchorBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M20' $r 2 '2 lignes </httpProtocol> : ancre ambigue' $c $shaBefore

Write-Output '== M21 : octets non decodables ==========================================='
# L octet 0xFF est place dans une VALEUR d attribut : decode avec perte (U+FFFD), le
# fichier reste du XML valide. C est donc bien la garde d encodage qui doit refuser, et
# pas l analyse XML — mesure du 2026-12-06 : sans elle, l outil POSAIT et reecrivait le
# fichier en y laissant le caractere de remplacement.
$c = New-Case 'm21-undecodable' $BaseBody
$latin = [Text.Encoding]::GetEncoding(28591)
$badText = ($BaseBody -replace "`r?`n", "`r`n").Replace('SAMEORIGIN', ('SAME' + [string][char]0xFF + 'ORIGIN'))
$bodyBytes = $latin.GetBytes($badText)
$all = New-Object byte[] (3 + $bodyBytes.Length)
$all[0] = 0xEF; $all[1] = 0xBB; $all[2] = 0xBF
[Array]::Copy($bodyBytes, 0, $all, 3, $bodyBytes.Length)
[IO.File]::WriteAllBytes($c.Config, $all)
Assert-That ([Array]::IndexOf($all, [byte]255) -ge 0) 'M21 fixture : un octet non decodable (0xFF) dans le fichier servi'
try { $doc = New-Object System.Xml.XmlDocument; $doc.LoadXml([Text.Encoding]::UTF8.GetString($bodyBytes)); $xmlOk = $true } catch { $xmlOk = $false }
Assert-That $xmlOk 'M21 fixture : decode avec perte, le fichier reste du XML VALIDE (ce n est donc pas l analyse XML qui refuse)'
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M21' $r 2 "ne se relit pas a l'identique" $c $shaBefore

Write-Output '== M23 : <system.webServer> de racine pas seul sur sa ligne ==========='
# W2-42 (3). L element de racine est lisible en XML (l axe de racine le trouve) et
# introuvable en LIGNE : l outil n ecrit pas a un endroit qu il ne sait pas nommer.
try { $doc = New-Object System.Xml.XmlDocument; $doc.LoadXml(($InlineServerBody -replace "`r?`n", "`r`n")); $xmlOk = $true } catch { $xmlOk = $false }
Assert-That $xmlOk 'M23 fixture : XML VALIDE (ce n est donc pas l analyse XML qui refuse)'
$c = New-Case 'm23-inline-server' $InlineServerBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M23' $r 2 'de racine est introuvable en texte \(lignes <system.webServer> : 0, </system.webServer> : 0\)' $c $shaBefore

Write-Output '== M24 : deux <system.webServer> enfants directs de <configuration> ====='
# Ambigu en RACINE : refus, et le <system.webServer> du <location> est compte a part.
try { $doc = New-Object System.Xml.XmlDocument; $doc.LoadXml(($TwoRootServerBody -replace "`r?`n", "`r`n")); $xmlOk = $true } catch { $xmlOk = $false }
Assert-That $xmlOk 'M24 fixture : XML VALIDE (ce n est donc pas l analyse XML qui refuse)'
$c = New-Case 'm24-two-root-server' $TwoRootServerBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M24' $r 2 'on attend exactement un <system.webServer> \(trouve 2\)' $c $shaBefore
Assert-Contains $r '1 <system.webServer> sans etre enfant direct de <configuration>' 'M24 nomme le <system.webServer> du <location>, compte a part'

Write-Output '== M25 : <system.webServer> seulement sous <location> ================='
# Aucune racine : refus. L axe descendant, lui, en lisait UN -- celui du <location> -- et
# prenait un <location> pour la racine.
try { $doc = New-Object System.Xml.XmlDocument; $doc.LoadXml(($LocationOnlyBody -replace "`r?`n", "`r`n")); $xmlOk = $true } catch { $xmlOk = $false }
Assert-That $xmlOk 'M25 fixture : XML VALIDE (ce n est donc pas l analyse XML qui refuse)'
$c = New-Case 'm25-location-only' $LocationOnlyBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present')
Assert-Refused 'M25' $r 2 'on attend exactement un <system.webServer> \(trouve 0\)' $c $shaBefore
Assert-Contains $r '1 <system.webServer> sans etre enfant direct de <configuration>' 'M25 nomme le <system.webServer> du <location> (il n est pas la racine)'

# ===========================================================================
# --- P : la sonde REELLE du module (-ModuleProbe auto) ----------------------
# ===========================================================================
# La sonde `auto` lit le processus : dossier Windows (windir / SystemRoot), registre
# (ARGUMENTUM_W242_REGISTRY_ROOT, sinon HKLM), appcmd. La machine ne se deroge pas : on
# lui donne des factices NOMMES, et la sortie de l outil doit citer le temoin qui
# decide — sinon un « present » peut venir de la machine, pas du cas.
$windirBefore = [Environment]::GetEnvironmentVariable('windir', 'Process')
$seamBefore = [Environment]::GetEnvironmentVariable('ARGUMENTUM_W242_REGISTRY_ROOT', 'Process')
$emptyHive = 'HKCU:\Software\w242-autotest-' + [Guid]::NewGuid().ToString('N')   # jamais cree : « absent » certain
$registryKey = '\SOFTWARE\Microsoft\IIS Extensions\URL Rewrite'

Write-Output '== P1 : sonde REELLE (auto) — dossier Windows factice AVEC le schema IIS =='
$c = New-Case 'p1-auto-schema' $BaseBody
$shaBefore = Get-Sha $c.Config
$fakeWinSchema = Join-Path $script:TempRoot 'fakewin-with-schema'
New-Directory ([IO.Path]::Combine($fakeWinSchema, 'System32', 'inetsrv', 'config', 'schema'))
$schemaWitness = [IO.Path]::Combine($fakeWinSchema, 'System32', 'inetsrv', 'config', 'schema', 'rewrite_schema.xml')
[IO.File]::WriteAllText($schemaWitness, '<schema />')
$r = Invoke-WithEnvironment @{ 'windir' = $fakeWinSchema; 'ARGUMENTUM_W242_REGISTRY_ROOT' = $emptyHive } { Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'auto') }
Assert-ExitCode $r 0 'P1 essai a blanc'
Assert-Contains $r 'module URL Rewrite : present' 'P1 dit present'
Assert-Contains $r ('schema IIS : ' + [regex]::Escape($schemaWitness)) 'P1 le temoin qui decide est le schema du dossier factice (chemin imprime)'
Assert-Contains $r 'appcmd: absent' 'P1 appcmd absent du dossier factice'
Assert-Contains $r ('registre ' + [regex]::Escape($emptyHive + $registryKey) + ' : (absent|illisible)') 'P1 la ruche de registre lue est la factice (vide) : elle ne decide pas'
Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'P1 fichier inchange'

Write-Output '== P2 : sonde REELLE (auto) — dossier Windows factice VIDE, ruche vide =='
$c = New-Case 'p2-auto-nothing' $BaseBody
$shaBefore = Get-Sha $c.Config
$fakeWinEmpty = Join-Path $script:TempRoot 'fakewin-empty'
New-Directory $fakeWinEmpty
$fakeSchemaPath = [IO.Path]::Combine($fakeWinEmpty, 'System32', 'inetsrv', 'config', 'schema', 'rewrite_schema.xml')
$r = Invoke-WithEnvironment @{ 'windir' = $fakeWinEmpty; 'ARGUMENTUM_W242_REGISTRY_ROOT' = $emptyHive } { Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'auto') }
Assert-Refused 'P2' $r 2 'le module URL Rewrite n.est pas installe' $c $shaBefore
Assert-Contains $r "le module URL Rewrite n.est pas installe" 'P2 nomme la cause (module absent)'
Assert-Contains $r '500\.19' 'P2 nomme la consequence (500.19)'
Assert-Contains $r ('schema IIS : absent \(' + [regex]::Escape($fakeSchemaPath) + '\)') 'P2 le temoin lu est celui du dossier factice (vide)'

Write-Output '== P3 : sonde REELLE (auto) — ni windir ni SystemRoot ===================='
if ($script:OnWindows -and $PSVersionTable.PSVersion.Major -lt 6) {
    # Mesure 2026-12-06 : sous Windows PowerShell 5.1, sans SystemRoot, Get-FileHash ne
    # charge plus son fournisseur (CryptographicException : « La DLL de fournisseur n a
    # pas pu ... ») — l outil meurt avant d atteindre la sonde. La branche se prouve donc
    # sous PowerShell 7 (Windows) et sur ubuntu (CI).
    Assert-That $true 'P3 non applicable sous Windows PowerShell 5.1 (SystemRoot indispensable a Get-FileHash, mesure le 2026-12-06) : couvert sous PowerShell 7 et sur ubuntu'
}
else {
    $c = New-Case 'p3-auto-nowindir' $BaseBody
    $shaBefore = Get-Sha $c.Config
    $r = Invoke-WithEnvironment @{ 'windir' = $null; 'SystemRoot' = $null; 'ARGUMENTUM_W242_REGISTRY_ROOT' = $emptyHive } { Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'auto') }
    Assert-Refused 'P3' $r 2 'sonde du module URL Rewrite inexecutable' $c $shaBefore
    Assert-Contains $r 'module URL Rewrite : INDETERMINE' 'P3 nomme l etat'
    Assert-Contains $r 'dossier Windows : inconnu \(ni windir ni SystemRoot\) : etat indeterminable hors Windows' 'P3 dit POURQUOI (la branche hors Windows)'
    Assert-Contains $r 'appcmd: dossier Windows inconnu' 'P3 ne lance aucune commande appcmd'
    Assert-Contains $r 'Refus \(fail-closed\)' 'P3 dit fail-closed'
}

Write-Output '== P4 : sonde REELLE (auto) — la ruche de registre DECIDE (present) ======'
if ($script:OnWindows) {
    $hive = 'HKCU:\Software\w242-autotest-' + [Guid]::NewGuid().ToString('N')
    try {
        $c = New-Case 'p4-auto-registry' $BaseBody
        $shaBefore = Get-Sha $c.Config
        New-Directory $fakeWinEmpty
        $null = New-Item -Path ($hive + $registryKey + '\7_3_2xxx') -Force
        $r = Invoke-WithEnvironment @{ 'windir' = $fakeWinEmpty; 'ARGUMENTUM_W242_REGISTRY_ROOT' = $hive } { Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'auto') }
        Assert-ExitCode $r 0 'P4 essai a blanc'
        Assert-Contains $r 'module URL Rewrite : present' 'P4 dit present'
        Assert-Contains $r ('registre ' + [regex]::Escape($hive + $registryKey) + ' : versions 7_3_2xxx') 'P4 le temoin qui decide est la ruche factice (chemin et versions imprimes)'
        Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'P4 fichier inchange'
    }
    finally {
        if (Test-Path -LiteralPath $hive) { Remove-Item -LiteralPath $hive -Recurse -Force }
    }
    Assert-That (-not (Test-Path -LiteralPath $hive)) 'P4 la ruche jetable a ete retiree'
}
else { Assert-That $true 'P4 non applicable (registre : Windows seulement)' }

Write-Output '== P5 : seam d auto-test DEFINI pendant une POSE => refus ================='
# Le seam (ARGUMENTUM_W242_REGISTRY_ROOT) peut FABRIQUER un « present » : P4 le montre.
# En pose, on ne peut pas s appuyer sur un verdict fabrique — sans module reel, IIS
# refuserait le fichier ENTIER (500.19). Refus, AVANT toute sauvegarde.
# Le dossier Windows factice porte le schema (celui de P1) : la sonde conclut « present »
# sur TOUTE plateforme, le cas n est donc pas Windows seulement.
# Contre-revue po-2024 du 2026-12-06 (#2516 c.7452941435, constat C3) : la docstring de
# l outil affirmait que le seam « ne peut que RETIRER des temoignages ».
$c = New-Case 'p5-seam-in-apply' $BaseBody
$shaBefore = Get-Sha $c.Config
$r = Invoke-WithEnvironment @{ 'windir' = $fakeWinSchema; 'ARGUMENTUM_W242_REGISTRY_ROOT' = $emptyHive } { Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'auto') }
Assert-Refused 'P5' $r 2 'ARGUMENTUM_W242_REGISTRY_ROOT est defini' $c $shaBefore
Assert-Contains $r 'module URL Rewrite : present' 'P5 la sonde a bien conclut « present » (sinon le refus serait celui du module, pas celui du seam)'
Assert-Contains $r 'Refus de poser sur un verdict fabrique' 'P5 dit POURQUOI (verdict fabrique)'
Assert-That ($r.Output -notmatch 'sauvegarde :') 'P5 aucune sauvegarde commencee (le refus precede la sauvegarde)'
# Controle positif du MEME instrument : sans le seam, la MEME pose passe.
$c = New-Case 'p5-seam-absent-pose' $BaseBody
Add-BackupAsymmetry $c
$r = Invoke-WithEnvironment @{ 'windir' = $fakeWinSchema; 'ARGUMENTUM_W242_REGISTRY_ROOT' = $null } { Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'auto') }
Assert-ExitCode $r 0 'P5 sans le seam, la meme pose passe (controle positif)'
Assert-Contains $r 'regle «HTTP to HTTPS» posee' 'P5 controle positif : la pose est annoncee'
Assert-Contains $r 'schema IIS : ' 'P5 controle positif : la sonde a mesure le dossier factice'
Assert-That ($r.Output -notmatch 'seam d auto-test') 'P5 controle positif : aucune ligne « seam » sans la variable'

Assert-That ([Environment]::GetEnvironmentVariable('windir', 'Process') -ceq $windirBefore) 'P : windir du processus remis apres les cas'
Assert-That ([Environment]::GetEnvironmentVariable('ARGUMENTUM_W242_REGISTRY_ROOT', 'Process') -ceq $seamBefore) 'P : la variable d auto-test ARGUMENTUM_W242_REGISTRY_ROOT est absente apres les cas'

# ===========================================================================
# --- G : la garde « web.config suivi par git » ------------------------------
# ===========================================================================
# Trois etats, trois cas. SUIVI : refus. Un depot est la et git ne peut pas
# repondre (absent du PATH), ou un .git qui n est pas un depot : la garde ne
# bloque pas (fail-open) MAIS L'IMPRIME. Un deploiement n a pas toujours git.
$gitCommand = Get-Command git -ErrorAction SilentlyContinue
Assert-That ($null -ne $gitCommand) 'G : git est disponible (sans lui les cas G ne prouvent rien)'
if ($null -ne $gitCommand) {
    Write-Output '== G1 : web.config SUIVI par git => refus ============================='
    $c = New-Case 'g1-tracked' $BaseBody
    $null = & git -C $c.Root -c init.defaultBranch=main init -q 2>$null
    Assert-That ($LASTEXITCODE -eq 0) 'G1 depot git cree (fixture)'
    $null = & git -C $c.Root -c core.autocrlf=false add -- served/web.config 2>$null
    Assert-That ($LASTEXITCODE -eq 0) 'G1 web.config suivi par git (fixture)'
    $shaBefore = Get-Sha $c.Config
    $r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'present')
    Assert-Refused 'G1' $r 2 'SUIVI par git' $c $shaBefore
    Assert-Contains $r '#1049' 'G1 nomme la decision (#1049)'

    Write-Output '== G4 : suivi sous Web.config (MAJUSCULE), cible web.config => refus ====='
    # Le depot suivi ecrit `Web.config` (DNNPlatform en porte a sa racine et dans ses
    # sous-dossiers) ; le fichier servi s'ecrit `web.config`. Un motif SENSIBLE A LA
    # CASSE rend code 1 « non suivi » et la garde se tait dans le cas qu'elle existe
    # pour refuser (contre-revue po-2024, #2516 c.7452941435, constat C1). L'entree
    # d'index est fabriquee au nom MAJUSCULE sans toucher au fichier sur disque.
    $c = New-Case 'g4-tracked-caps' $BaseBody
    $null = & git -C $c.Root -c init.defaultBranch=main init -q 2>$null
    Assert-That ($LASTEXITCODE -eq 0) 'G4 depot git cree (fixture)'
    $blob = (& git -C $c.Root hash-object -w -- (Join-Path $c.Served 'web.config')) 2>$null
    Assert-That ($LASTEXITCODE -eq 0) 'G4 blob ecrit (fixture)'
    $null = & git -C $c.Root update-index --add --cacheinfo ("100644,{0},served/Web.config" -f ($blob -join '').Trim()) 2>$null
    Assert-That ($LASTEXITCODE -eq 0) 'G4 entree d index au nom MAJUSCULE (fixture)'
    $icase = (& git -C $c.Served ls-files -- ':(icase)web.config') 2>$null
    Assert-That ((($icase -join '').Trim()) -ne '') 'G4 controle : le motif icase VOIT l entree'
    $cs = (& git -C $c.Served ls-files -- 'web.config') 2>$null
    Assert-That ((($cs -join '').Trim()) -eq '') 'G4 controle : un motif sensible a la casse ne la voit pas'
    $shaBefore = Get-Sha $c.Config
    $r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'present')
    Assert-Refused 'G4' $r 2 'SUIVI par git' $c $shaBefore
    Assert-Contains $r '#1049' 'G4 nomme la decision (#1049)'

    Write-Output '== G2 : depot suivi, mais git ABSENT du PATH => NON EVALUABLE, dit ==='
    $shaBefore = Get-Sha $c.Config
    $pathBefore = [Environment]::GetEnvironmentVariable('PATH', 'Process')
    $r = Invoke-WithEnvironment @{ 'PATH' = $null } { Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'present') }
    Assert-ExitCode $r 0 'G2 la garde ne bloque pas quand elle ne peut pas trancher (fail-open)'
    Assert-Contains $r '(?s)suivi git : NON EVALUABLE \(.+\)' 'G2 l etat est IMPRIME, avec le mot de l echec'
    Assert-That ($r.Output -notmatch 'SUIVI par git :') 'G2 pas de refus'
    Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'G2 fichier inchange'
    Assert-That ([Environment]::GetEnvironmentVariable('PATH', 'Process') -ceq $pathBefore) 'G2 PATH remis apres le cas'

    Write-Output '== G3 : .git est un FICHIER qui pointe vers un gitdir absent =========='
    # Mesure 2026-12-06 : un .git VIDE n est pas une erreur pour git (exit 1, « pas
    # indexe ») ; c est un .git FICHIER pointant vers un gitdir absent qui rend 128.
    # Sous Windows PowerShell 5.1, stderr d un programme natif devient une EXCEPTION
    # avant que le code ne soit lu : le detail est alors le mot de git, pas le code.
    # L etat reste 'unknown' et l appelant l imprime dans les deux cas.
    $c = New-Case 'g3-dangling-gitlink' $BaseBody
    [IO.File]::WriteAllText((Join-Path $c.Served '.git'), "gitdir: /nonexistent/gitdir`n")
    $shaBefore = Get-Sha $c.Config
    $r = Invoke-Tool @('-Root', $c.Served, '-ModuleProbe', 'present')
    Assert-ExitCode $r 0 'G3 ne bloque pas'
    if ($PSVersionTable.PSVersion.Major -ge 6) {
        Assert-Contains $r 'suivi git : NON EVALUABLE \(git ls-files : code 128\)' 'G3 dit le code rendu par git (PowerShell 7)'
    }
    else {
        Assert-Contains $r 'suivi git : NON EVALUABLE \(fatal: not a git repository' 'G3 dit le mot de git (5.1 convertit stderr en exception avant le code)'
    }
    Assert-That ($r.Output -notmatch 'SUIVI par git :') 'G3 pas de refus'
    Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'G3 fichier inchange'
}

# ===========================================================================
# --- R : le RETOUR ARRIERE, par un module de droits factice ----------------
# ===========================================================================
# Quatre endroits ou l ecriture peut echouer APRES la sauvegarde. Dans les quatre,
# l outil doit remettre les OCTETS, remettre les DROITS, RELIRE, et n imprimer que
# ce qu il a mesure. Un module factice (-AclModule) echoue a l endroit voulu et
# laisse une MARQUE quand le remplacement a eu lieu : sans elle, « fichier
# inchange » ne prouverait pas que le cas est passe par l ecriture.
$script:Stubs = Join-Path $script:TempRoot 'stubs'
$script:StubMarker = Join-Path $script:Stubs 'remplacement-fait.marker'
$script:RealModule = Join-Path $PSScriptRoot '2398-acl-preserve.ps1'

function Clear-Marker {
    if (Test-Path -LiteralPath $script:StubMarker) { [IO.File]::Delete($script:StubMarker) }
}

function New-Stub {
    # Un module factice charge le VRAI module puis n ecrase que la fonction a faire
    # echouer. Rend son chemin.
    param([string]$Name, [string]$Body)
    New-Directory $script:Stubs
    $path = Join-Path $script:Stubs $Name
    $text = ". '" + $script:RealModule + "'`r`n" + $Body.Replace('__MARKER__', $script:StubMarker)
    [IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))
    Assert-That (Test-Path -LiteralPath $path) ('module factice ecrit : {0}' -f $Name)
    return $path
}

if ($script:OnWindows) {
    $stubR1 = New-Stub 'r1-remplace-puis-echoue.ps1' @'
# STUB d auto-test : remplacement FAIT (marque ecrite), echec AVANT la remise des droits.
function Invoke-FileReplacePreservingDescriptor {
    param($TempFile, $Path, $Descriptor0)
    [System.IO.File]::Replace($TempFile, $Path, [NullString]::Value)
    [IO.File]::WriteAllText('__MARKER__', 'remplace')
    throw 'STUB : remplacement fait, droits non remis'
}
'@

    $stubR2 = New-Stub 'r2-refuse-avant.ps1' @'
# STUB d auto-test : le remplacement est REFUSE avant d etre fait. La cible est intacte.
function Invoke-FileReplacePreservingDescriptor {
    param($TempFile, $Path, $Descriptor0)
    throw 'STUB : remplacement refuse avant d etre fait'
}
'@

    $stubR3 = New-Stub 'r3-droits-non-remissables.ps1' @'
# STUB d auto-test : remplacement FAIT, mais AUCUNE remise des droits ne reussit.
function Restore-FileDescriptor {
    param($Path, $Descriptor0)
    throw 'STUB : remise des droits impossible'
}
function Invoke-FileReplacePreservingDescriptor {
    param($TempFile, $Path, $Descriptor0)
    [System.IO.File]::Replace($TempFile, $Path, [NullString]::Value)
    [IO.File]::WriteAllText('__MARKER__', 'remplace')
    Restore-FileDescriptor -Path $Path -Descriptor0 $Descriptor0
    throw 'STUB : inatteignable tant que la remise des droits echoue'
}
'@

    $stubR4 = New-Stub 'r4-octets-errones.ps1' @'
# STUB d auto-test : remplacement FAIT, droits remis, puis les OCTETS derapent.
function Invoke-FileReplacePreservingDescriptor {
    param($TempFile, $Path, $Descriptor0)
    [System.IO.File]::Replace($TempFile, $Path, [NullString]::Value)
    Restore-FileDescriptor -Path $Path -Descriptor0 $Descriptor0
    [IO.File]::AppendAllText($Path, ' ')
    [IO.File]::WriteAllText('__MARKER__', 'remplace')
}
'@

    $stubR5 = New-Stub 'r5-droits-jamais-remis.ps1' @'
# STUB d auto-test : le remplacement passe, la remise des droits ne fait RIEN et ne leve
# pas. Seule la RELECTURE du descripteur peut voir que les droits ne sont pas revenus
# (R1 de NanoClaw, 2026-12-05 : une restauration annoncee sans etre relue).
function Restore-FileDescriptor {
    param($Path, $Descriptor0)
    # RIEN sur le flux de sortie : l outil lit la valeur rendue par
    # Invoke-FileReplacePreservingDescriptor et en tire une propriete. Un Write-Output
    # ici lui rend une CHAINE, et l outil meurt sur « propriete Detail introuvable »
    # (mesure 2026-12-06 : le banc rendait code -1 au lieu de 4).
}
function Invoke-FileReplacePreservingDescriptor {
    param($TempFile, $Path, $Descriptor0)
    [System.IO.File]::Replace($TempFile, $Path, [NullString]::Value)
    [IO.File]::WriteAllText('__MARKER__', 'remplace')
    Restore-FileDescriptor -Path $Path -Descriptor0 $Descriptor0
    throw 'STUB : remplacement fait, droits non remis'
}
'@

    $stubR6 = New-Stub 'r6-module-rend-la-main-droits-non-remis.ps1' @'
# STUB d auto-test : le remplacement FAIT, les droits ne sont PAS remes, et le module
# RENDE LA MAIN SANS LEVER. Personne ne signale l echec : le seul temoin capable de la
# voir est l OUTIL lui-meme, en RELISANT le descripteur apres le remplacement (X1 de
# po-2024 : ce quadrant n etait couvert par AUCUN cas, le mutant X1 survivait vert).
function Restore-FileDescriptor {
    param($Path, $Descriptor0)
    # RIEN : les droits ne sont pas remes.
}
function Invoke-FileReplacePreservingDescriptor {
    param($TempFile, $Path, $Descriptor0)
    [System.IO.File]::Replace($TempFile, $Path, [NullString]::Value)
    [IO.File]::WriteAllText('__MARKER__', 'remplace')
    # rend la main SANS lever : l appelant croit que tout s est bien passe.
}
'@

    Write-Output '== R1 : remplacement FAIT, droits non remis => retour arriere complet =='
    $c = New-Case 'r1-replaced-then-failed' $BaseBody
    Add-BackupAsymmetry $c
    Clear-Marker
    $shaBefore = Get-Sha $c.Config
    $sddlBefore = (Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:'
    $r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present', '-AclModule', $stubR1)
    Assert-ExitCode $r 4 'R1 sort en code 4'
    Assert-That (Test-Path -LiteralPath $script:StubMarker) 'R1 le remplacement A eu lieu (marque du module factice) : le cas passe par l ecriture'
    Assert-Contains $r 'remplacement echoue : STUB : remplacement fait, droits non remis\. SAUVEGARDE RESTAUREE et verifiee : octets et droits\.' 'R1 imprime la cause, puis l etat MESURE du retour arriere'
    Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'R1 octets remis : empreinte = originale'
    Assert-That (((Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:') -ceq $sddlBefore) 'R1 droits remis : descripteur = original'
    $bak = @(Get-ChildItem $c.Backups -Filter '*.bak')
    Assert-That ($bak.Count -eq 1 -and (Get-Sha $bak[0].FullName) -ceq $shaBefore) 'R1 une sauvegarde, identique a l original'
    Assert-That (@(Get-ChildItem $c.Backups -Force -Filter '.*new*').Count -eq 0) 'R1 aucun temporaire laisse'
    Clear-Marker

    Write-Output '== R2 : remplacement REFUSE avant d etre fait => cible intacte, relue =='
    $c = New-Case 'r2-refused-before' $BaseBody
    Add-BackupAsymmetry $c
    $shaBefore = Get-Sha $c.Config
    $sddlBefore = (Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:'
    $r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present', '-AclModule', $stubR2)
    Assert-ExitCode $r 4 'R2 sort en code 4'
    Assert-That (-not (Test-Path -LiteralPath $script:StubMarker)) 'R2 le remplacement n a PAS eu lieu (pas de marque)'
    Assert-Contains $r 'remplacement echoue : STUB : remplacement refuse avant d etre fait\. SAUVEGARDE RESTAUREE et verifiee : octets et droits\.' 'R2 imprime la cause, puis l etat MESURE'
    Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'R2 octets : empreinte = originale'
    Assert-That (((Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:') -ceq $sddlBefore) 'R2 droits : descripteur = original'
    $bak = @(Get-ChildItem $c.Backups -Filter '*.bak')
    Assert-That ($bak.Count -eq 1 -and (Get-Sha $bak[0].FullName) -ceq $shaBefore) 'R2 une sauvegarde, identique a l original'
    Assert-That (@(Get-ChildItem $c.Backups -Force -Filter '.*new*').Count -eq 0) 'R2 aucun temporaire laisse'

    Write-Output '== R3 : droits NON remissables => octets remis, dit VRAI ============'
    $c = New-Case 'r3-rights-lost' $BaseBody
    Add-BackupAsymmetry $c
    Clear-Marker
    $shaBefore = Get-Sha $c.Config
    $sddlBefore = (Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:'
    $r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present', '-AclModule', $stubR3)
    Assert-ExitCode $r 4 'R3 sort en code 4'
    Assert-That (Test-Path -LiteralPath $script:StubMarker) 'R3 le remplacement A eu lieu (marque du module factice)'
    Assert-Contains $r 'remplacement echoue : STUB : remise des droits impossible\. OCTETS restaures et verifies ; DROITS NON REMIS \(droits : STUB : remise des droits impossible\)' 'R3 dit VRAI : octets remis, droits non remis'
    Assert-That ($r.Output -notmatch 'SAUVEGARDE RESTAUREE et verifiee') 'R3 n annonce PAS une restauration complete'
    Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'R3 octets remis : empreinte = originale'
    Assert-That (((Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:') -cne $sddlBefore) 'R3 les droits sont EFFECTIVEMENT perdus (sinon ce cas ne prouve rien)'
    Assert-That (@(Get-ChildItem $c.Backups -Filter '*.bak').Count -eq 1) 'R3 une sauvegarde, conservee'
    Clear-Marker

    Write-Output '== R4 : octets errones apres la pose => retour arriere complet ======='
    $c = New-Case 'r4-bytes-drifted' $BaseBody
    Add-BackupAsymmetry $c
    Clear-Marker
    $shaBefore = Get-Sha $c.Config
    $sddlBefore = (Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:'
    $r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present', '-AclModule', $stubR4)
    Assert-ExitCode $r 4 'R4 sort en code 4'
    Assert-That (Test-Path -LiteralPath $script:StubMarker) 'R4 le remplacement A eu lieu (marque du module factice)'
    Assert-Contains $r 'empreinte ecrite [0-9A-F]{64} != attendue [0-9A-F]{64} : SAUVEGARDE RESTAUREE et verifiee : octets et droits\.' 'R4 dit l ecart d empreinte, puis l etat MESURE du retour arriere'
    Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'R4 octets remis : empreinte = originale'
    Assert-That (((Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:') -ceq $sddlBefore) 'R4 droits remis : descripteur = original'
    Assert-That (@(Get-ChildItem $c.Backups -Filter '*.bak').Count -eq 1) 'R4 une sauvegarde, conservee'
    Assert-That (@(Get-ChildItem $c.Backups -Force -Filter '.*new*').Count -eq 0) 'R4 aucun temporaire laisse'
    Clear-Marker

    Write-Output '== R5 : droits NON remis SILENCIEUSEMENT => le message doit le dire ====='
    $c = New-Case 'r5-rights-silently-lost' $BaseBody
    Add-BackupAsymmetry $c
    Clear-Marker
    $shaBefore = Get-Sha $c.Config
    $sddlBefore = (Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:'
    $r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present', '-AclModule', $stubR5)
    Assert-ExitCode $r 4 'R5 sort en code 4'
    Assert-That (Test-Path -LiteralPath $script:StubMarker) 'R5 le remplacement A eu lieu (marque du module factice)'
    Assert-Contains $r 'remplacement echoue : STUB : remplacement fait, droits non remis\. OCTETS restaures et verifies ; DROITS NON REMIS' 'R5 dit VRAI : octets remis, droits non remis (relu, pas annonce)'
    Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'R5 octets remis : empreinte = originale'
    Assert-That (((Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:') -ne $sddlBefore) 'R5 le descripteur a bien DERAPE (sinon la fixture ne peut pas perdre, et le cas ne prouve rien)'
    Clear-Marker

    Write-Output '== R6 : module REND LA MAIN sans lever, droits non remis ================'
    # Le quadrant que R5 ne couvre pas : R5 leve (le module signale l echec), R6 ne leve
    # PAS (le module rend la main comme si tout allait bien). Aucun signal ne vient de
    # l outside : le seul temoin est l OUTIL, qui RELIT le descripteur apres le
    # remplacement et doit s en apercevoir (constat C2 de la contre-revue po-2024 du
    # 2026-12-06, #2516 c.7452941435 : le mutant X1 survivait VERT, ce quadrant n etait
    # couvert par aucun cas).
    $c = New-Case 'r6-module-returns-silently' $BaseBody
    Add-BackupAsymmetry $c
    Clear-Marker
    $shaBefore = Get-Sha $c.Config
    $sddlBefore = (Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:'
    $r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present', '-AclModule', $stubR6)
    Assert-ExitCode $r 4 'R6 sort en code 4'
    Assert-That (Test-Path -LiteralPath $script:StubMarker) 'R6 le remplacement A eu lieu (marque du module factice)'
    Assert-Contains $r 'remplacement echoue : apres le remplacement, le descripteur relu n est pas le descripteur capture' 'R6 la cause est la RELECTURE du descripteur par l outil'
    Assert-Contains $r 'OCTETS restaures et verifies ; DROITS NON REMIS' 'R6 dit VRAI : octets remis, droits non remis'
    Assert-That ($r.Output -notmatch 'regle «HTTP to HTTPS» posee') 'R6 n annonce PAS la pose (le module a rendu la main sans lever)'
    Assert-That ((Get-Sha $c.Config) -ceq $shaBefore) 'R6 octets remis : empreinte = originale'
    Assert-That (((Get-Acl -LiteralPath $c.Config).Sddl -replace 'D:AI', 'D:') -ne $sddlBefore) 'R6 les droits n ont PAS ete remis (sinon la fixture ne peut pas perdre)'
    Clear-Marker
}
else { Assert-That $true 'R1 a R6 non applicables (descripteur de securite : Windows seulement)' }

Write-Output '== M22 : module de preservation des droits absent ===================='
if ($script:OnWindows) {
    $c = New-Case 'm22-aclmodule-missing' $BaseBody
    $shaBefore = Get-Sha $c.Config
    $r = Invoke-Tool @('-Root', $c.Served, '-BackupDir', $c.Backups, '-Apply', '-ModuleProbe', 'present', '-AclModule', (Join-Path $script:Stubs 'absent.ps1'))
    Assert-Refused 'M22' $r 2 'module de preservation des droits absent' $c $shaBefore
}
else { Assert-That $true 'M22 non applicable (module de droits : Windows seulement)' }

# Plancher anti-effondrement (R2 de NanoClaw, 2026-12-05) : un cas qui cesserait de
# s'executer -- une condition devenue fausse, une plateforme qui saute un bloc -- laisserait
# la CI VERTE en comptant moins. Ce controle ne compte pas dans le total : il PORTE sur le
# total, et il rougit le banc si le compte tombe sous le plancher.
# Deux planchers, deux mesures : Windows en joue 324 (317 sous Windows PowerShell 5.1), la CI
# ubuntu 270 (DERIVE : 196 + les 74 controles de A8 a A11 et M23 a M25, sans partie reservee
# a Windows ; le bloc descripteur -- A2, M22, P4, R1 a R6 -- est declare non applicable la-bas).
# Mesures du 07/12 (W2-42 (3)) : 324 et 317 joues sur le siege ; avant, 250 et 243.
# Un plancher unique de 200 rougissait la CI sur un banc SAIN : mesure 2026-12-06, run
# 47594772661, 175/175 verts.
$script:Floor = $(if ($script:OnWindows) { 274 } else { 234 })
if ($script:Checks -lt $script:Floor) {
    $script:Failures.Add(('plancher anti-effondrement : {0} controles joues, {1} attendus au moins' -f $script:Checks, $script:Floor))
    Write-Output ('  [ROUGE] plancher anti-effondrement : {0} controles joues, {1} attendus au moins' -f $script:Checks, $script:Floor)
}
# --- bilan -----------------------------------------------------------------
Write-Output ''
if ($script:Failures.Count -eq 0) {
    Write-Output ('AUTOTEST: PASS ({0} controles, {1} fixtures) — PowerShell {2}, {3}' -f $script:Checks, $script:Fixtures, $PSVersionTable.PSVersion, $(if ($script:OnWindows) { 'Windows' } else { 'autre OS' }))
    Remove-Item -LiteralPath $script:TempRoot -Recurse -Force
    exit 0
}
Write-Output ('AUTOTEST: FAIL ({0} controles, {1} rouges)' -f $script:Checks, $script:Failures.Count)
foreach ($f in $script:Failures) { Write-Output ('  - {0}' -f $f) }
Write-Output ('repertoire conserve : {0}' -f $script:TempRoot)
exit 1
