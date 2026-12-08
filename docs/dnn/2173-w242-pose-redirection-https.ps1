<#
.SYNOPSIS
  Pose (ou verifie, a blanc par defaut) la regle « HTTP to HTTPS » de W2-44 dans le
  web.config SERVI d'un site IIS.

.DESCRIPTION
  Grain P23-83 (#2173 / #458). W2-44 a ecrit la regle dans le seul porteur versionne de
  la configuration IIS du site, DNNPlatform/web.config.example (le fichier vivant n'est
  jamais suivi : #972 / #1049). W2-42 etape 3 doit la POSER sur le serveur. Ce script
  fait ce geste, avec les gardes qui vont avec :

    - ESSAI A BLANC PAR DEFAUT : sans -Apply, rien n'est ecrit. Le rapport montre la
      position d'insertion, le texte insere et les empreintes.
    - MODULE URL REWRITE : sonde en LECTURE SEULE (registre, schema IIS, appcmd). S'il
      manque, IIS refuse le fichier ENTIER (500.19) : le script refuse de poser.
      Sonde impossible a executer = refus aussi (fail-closed), jamais un feu vert muet.
    - SEAM D AUTO-TEST, EN POSE : ARGUMENTUM_W242_REGISTRY_ROOT est une variable reservee
      a l'auto-test (voir .PARAMETER ModuleProbe). Elle peut FABRIQUER un verdict
      « module present » — une ruche factice suffit. En POSE (-Apply), le script REFUSE
      (code 2) de poser sur un verdict fabrique ; en essai a blanc, il IMPRIME que ce
      verdict peut etre celui d une ruche factice, pas de la machine.
    - REGLE DEJA PRESENTE, AUTRE CONTENU : refus (code 3) avec le diff champ par champ.
      Meme contenu = deja posee, code 0, aucune ecriture (idempotence).
    - REGLE ECRITE = CELLE DU GABARIT, OCTET POUR OCTET : le texte insere est la tranche
      du gabarit, avec son indentation, et le controle d'identite est `retirer l'insertion
      redonne le fichier d'origine` (comparaison ordinale du texte entier).
    - FINS DE LIGNE : refus si le fichier servi est en style different du gabarit
      (evite un fichier a fins de ligne mixtes).
    - RACINE : la regle se pose dans le <system.webServer> ENFANT DIRECT de
      <configuration>. Un web.config servi en porte d'autres, un par <location>, avec
      leurs propres </httpProtocol> ou </rewrite> : ils sont lus a part, ignores, et la
      tranche texte de la racine est IDENTIFIEE (sa tranche, analyse seule, est l'element
      que le XML a trouve), jamais devinee. Racine pas seule sur sa ligne : refus.
    - SAUVEGARDE HORS DE L'ARBRE SERVI, meme volume, verifiee par empreinte, puis
      remplacement atomique. Le retour arriere est IMPRIME avec son empreinte.
    - VERIFICATION APRES ECRITURE : octets attendus, XML bien forme, regle lisible ;
      tout ecart restaure la sauvegarde et sort en code 4.
    - RETOUR ARRIERE MESURE : la sauvegarde est remise en OCTETS, puis le descripteur de
      securite d'origine est remis, et les deux sont RELUS avant d'etre annonces. Le code 4
      dit lequel des trois etats a ete mesure : « octets et droits », « octets, droits non
      remis », ou « restauration non verifiee ».

  Ce que ce script NE prouve PAS : qu'IIS a charge le module, ni qu'une reponse servie
  obeit a la regle. La preuve d'effet est une sonde HTTP du jour J (W2-42 etape 3).

  UNE GARDE EST FAIL-OPEN, ET LE DIT : « web.config suivi par git » ne s'evalue pas sans
  git. Quand git n'est pas executable, ou refuse de repondre, l'outil IMPRIME
  « suivi git : NON EVALUABLE » et continue : ce refus protege un checkout (securite
  faible, guerissable), pas la disponibilite du site.

  L'AUTO-TEST (2173-w242-pose-redirection-https-autotest.ps1) donne un cas a CHAQUE refus
  de l'outil, et un a chaque etat du retour arriere : les trois mutants exiges par le
  grain (module absent, regle de meme nom au contenu different, exemption ACME perdue),
  la sonde REELLE (`-ModuleProbe auto`, sur un dossier Windows et une ruche de registre
  factices), la garde « suivi par git », et les retours arriere (par un module de droits
  factice qui echoue au bon endroit). Les mutants de l'outil et ce qui les tue : fiche
  du 2026-12-05, section 7 — REJOUABLES par une commande,
  `tools/2173-w242-mutant-campaign.py` : chaque mutant y porte son ANCRE (verifiee :
  exactement une occurrence), sa FORME mutante et le CAS qui doit le tuer.

.PARAMETER Root
  Repertoire servi qui contient `web.config`.

.PARAMETER Template
  Gabarit porteur de la regle. Par defaut : <depot>/DNNPlatform/web.config.example,
  resolu depuis l'emplacement de ce script.

.PARAMETER BackupDir
  Repertoire de sauvegarde. Obligatoire avec -Apply ; doit etre HORS de -Root et sur le
  meme volume (le remplacement atomique l'exige).

.PARAMETER Apply
  Ecrit. Sans ce commutateur : essai a blanc.

.PARAMETER RuleName
  Nom de la regle attendue. Par defaut « HTTP to HTTPS ».

.PARAMETER ModuleProbe
  auto (defaut) = sonde reelle. present / absent / broken = injecte par l'auto-test.

  Une variable d'environnement, ARGUMENTUM_W242_REGISTRY_ROOT, est elle aussi reservee a
  l'auto-test : racine de registre lue par la sonde `auto` a la place de HKLM (une ruche
  jetable rend le verdict deterministe sur toute machine). Ne jamais la definir pour une
  vraie pose.

  LE SEAM INVENTE AUSSI DES TEMOIGNAGES (correction du 2026-12-06, contre-revue po-2024,
  #2516 c.7452941435, constat C3). Ce paragraphe affirmait « elle ne peut que RETIRER des
  temoignages, jamais en inventer » : FAUX. Une ruche factice qui porte une sous-cle fait
  conclure « module present » a la sonde — le cas P4 de l'auto-test s'en sert. En POSE
  (-Apply), le seam est donc REFUSE (code 2) des que la sonde conclut « present » : une
  pose ne peut pas s appuyer sur un verdict fabrique, sinon IIS refuse le fichier entier
  (500.19). En ESSAI A BLANC il reste autorise, et l outil IMPRIME que ce verdict peut
  etre celui d une ruche factice, pas de la machine.

.PARAMETER AclModule
  Module de preservation des droits a charger. Auto-test SEULEMENT : l'auto-test y
  substitue un module factice, qui echoue au bon endroit pour exercer le retour arriere.
  Par defaut : 2398-acl-preserve.ps1, a cote de ce script. Ne pas changer pour une pose.

.OUTPUTS
  Lignes prefixees [INFO] / [OK] / [REFUS] / [CONFLIT] / [ERREUR], puis
  `RESULTAT: <code>`.

.EXITCODE
  0 = posee, deja posee, ou essai a blanc concluant
  2 = refus (environnement, gabarit, structure, encodage, arguments)
  3 = conflit (regle de meme nom, contenu different)
  4 = ecriture ou verification echouee : retour arriere joue, son etat MESURE est imprime

.EXAMPLE
  .\2173-w242-pose-redirection-https.ps1 -Root 'D:\Sites\Argumentum'

.EXAMPLE
  .\2173-w242-pose-redirection-https.ps1 -Root 'D:\Sites\Argumentum' `
      -Apply -BackupDir 'D:\Sauvegardes\webconfig'
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [string]$Template,
    [string]$BackupDir,
    [switch]$Apply,
    [string]$RuleName = 'HTTP to HTTPS',
    [ValidateSet('auto', 'present', 'absent', 'broken')][string]$ModuleProbe = 'auto',
    [string]$AclModule
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$EXIT_OK = 0
$EXIT_REFUS = 2
$EXIT_CONFLIT = 3
$EXIT_ERREUR = 4

# ---------------------------------------------------------------------------
# Semantique attendue de la regle (W2-44). Duplication ASSUMEE des constantes du
# contrat Python tools/test_2173-w244-https-rewrite.py : le contrat dit ce que le
# gabarit DOIT porter, ce script dit ce qu'il accepte de POSER. Deux organes, deux
# moments ; si le gabarit derive, les deux doivent rougir.
# ---------------------------------------------------------------------------
$ExpectedRule = [ordered]@{
    StopProcessing    = 'true'
    MatchUrl          = '(.*)'
    ActionType        = 'Redirect'
    ActionUrl         = 'https://{HTTP_HOST}/{R:1}'
    RedirectType      = 'Permanent'
    AppendQueryString = 'true'
    LogicalGrouping   = 'MatchAll'
    ConditionCount    = 3
}
$ExpectedConditions = @(
    @{ Input = '{HTTPS}';       Pattern = '^OFF$';                                    Negate = 'false'; IgnoreCase = 'false' },
    @{ Input = '{HTTP_HOST}';   Pattern = '^(?:www\.)?argumentum\.games$|^argumentum\.myia\.org$'; Negate = 'false'; IgnoreCase = 'true' },
    @{ Input = '{REQUEST_URI}'; Pattern = '^/\.well-known/acme-challenge/';          Negate = 'true';  IgnoreCase = 'false' }
)

function Fail {
    param([int]$Code, [string]$Tag, [string]$Message)
    Write-Output ("[{0}] {1}" -f $Tag, $Message)
    Write-Output ("RESULTAT: {0}" -f $Code)
    exit $Code
}

function Read-TextFile {
    param([string]$Path)
    $bytes = [IO.File]::ReadAllBytes($Path)
    $bomLength = 0
    $encoder = New-Object System.Text.UTF8Encoding($false)
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
        $bomLength = 3
        $encoder = New-Object System.Text.UTF8Encoding($true)
    }
    elseif ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) {
        $bomLength = 2
        $encoder = New-Object System.Text.UnicodeEncoding($false, $false)
    }
    elseif ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFE -and $bytes[1] -eq 0xFF) {
        $bomLength = 2
        $encoder = New-Object System.Text.UnicodeEncoding($true, $false)
    }
    $body = New-Object byte[] ($bytes.Length - $bomLength)
    [Array]::Copy($bytes, $bomLength, $body, 0, $body.Length)
    $text = $encoder.GetString($body)
    # RELIT EN OCTETS : le texte decode, re-encode, doit rendre les OCTETS du corps,
    # octet pour octet. Comparer les CHAINES ne suffit pas (mesure 2026-12-06) : un octet
    # non decodable devient U+FFFD, qui se re-encode et se re-decode en U+FFFD — la chaine
    # « se relit a l identique » alors que l octet est perdu. La garde ecrite ainsi ne
    # pouvait jamais refuser : l outil aurait reecrit le fichier servi en y laissant un
    # caractere de remplacement, hors de toute pose.
    $rebuilt = $encoder.GetBytes($text)
    $sameBytes = ($rebuilt.Length -eq $body.Length)
    if ($sameBytes) {
        for ($k = 0; $k -lt $body.Length; $k++) { if ($rebuilt[$k] -ne $body[$k]) { $sameBytes = $false; break } }
    }
    if (-not $sameBytes) {
        Fail $EXIT_REFUS 'REFUS' ("'{0}' ne se relit pas a l'identique : encodage non reconnu (octets non decodables, qui seraient remplaces a l ecriture)." -f $Path)
    }
    $bomBytes = New-Object System.Collections.Generic.List[byte]
    for ($k = 0; $k -lt $bomLength; $k++) { $bomBytes.Add($bytes[$k]) }
    [pscustomobject]@{
        Path      = $Path
        Text      = $text
        Encoder   = $encoder
        HasBOM    = ($bomLength -gt 0)
        BomBytes  = $bomBytes.ToArray()
        ByteCount = $bytes.Length
        Sha256    = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
    }
}

function Get-NewLineStyle {
    param([string]$Text, [string]$Label)
    $crlf = ([regex]::Matches($Text, "`r`n")).Count
    $lfOnly = ([regex]::Matches($Text, "(?<!`r)`n")).Count
    if ($crlf -gt 0 -and $lfOnly -gt 0) {
        Fail $EXIT_REFUS 'REFUS' ("'{0}' a des fins de ligne MIXTES ({1} CRLF / {2} LF seuls) : refus, on ne pose pas dans un fichier deja incoherent." -f $Label, $crlf, $lfOnly)
    }
    if ($lfOnly -gt 0) { return "`n" }
    return "`r`n"
}

function Get-Lines {
    param([string]$Text, [string]$NewLine)
    $list = New-Object System.Collections.Generic.List[object]
    $start = 0
    $index = 0
    while ($true) {
        $nl = $Text.IndexOf($NewLine, $start)
        if ($nl -lt 0) {
            $raw = $Text.Substring($start)
            $list.Add([pscustomobject]@{ Index = $index; Start = $start; End = $Text.Length; Trimmed = $raw.Trim() })
            break
        }
        $raw = $Text.Substring($start, $nl - $start)
        $list.Add([pscustomobject]@{ Index = $index; Start = $start; End = $nl; Trimmed = $raw.Trim() })
        $start = $nl + $NewLine.Length
        $index++
    }
    return $list.ToArray()
}

function Select-ChildElement {
    param($Node, [string]$LocalName)
    foreach ($child in $Node.ChildNodes) {
        if ($child.NodeType -eq [Xml.XmlNodeType]::Element -and $child.LocalName -eq $LocalName) { return $child }
    }
    return $null
}

function Get-ChildElements {
    param($Node, [string]$LocalName)
    $out = New-Object System.Collections.Generic.List[object]
    foreach ($child in $Node.ChildNodes) {
        if ($child.NodeType -eq [Xml.XmlNodeType]::Element -and $child.LocalName -eq $LocalName) { $out.Add($child) }
    }
    return $out.ToArray()
}

function Get-Attr {
    param($Node, [string]$Name)
    if ($null -eq $Node) { return '' }
    return $Node.GetAttribute($Name)
}

function Read-RuleXml {
    param([string]$RuleXml, [string]$Label)
    $wrapper = '<root xmlns:r="urn:w242">' + $RuleXml + '</root>'
    try {
        $doc = New-Object System.Xml.XmlDocument
        $doc.PreserveWhitespace = $true
        $doc.LoadXml($wrapper)
    }
    catch {
        Fail $EXIT_REFUS 'REFUS' ("{0} : XML illisible ({1})." -f $Label, $_.Exception.Message)
    }
    $rule = $null
    foreach ($node in $doc.DocumentElement.ChildNodes) {
        if ($node.NodeType -eq [Xml.XmlNodeType]::Element -and $node.LocalName -eq 'rule') { $rule = $node }
    }
    if ($null -eq $rule) { Fail $EXIT_REFUS 'REFUS' ("{0} : aucun element <rule>." -f $Label) }
    return $rule
}

function Get-RuleSemantics {
    param($RuleNode)
    $match = Select-ChildElement $RuleNode 'match'
    $action = Select-ChildElement $RuleNode 'action'
    $conditions = Select-ChildElement $RuleNode 'conditions'
    $adds = @()
    if ($null -ne $conditions) { $adds = @(Get-ChildElements $conditions 'add') }
    $items = @()
    foreach ($add in $adds) {
        $negate = Get-Attr $add 'negate'
        $ignore = Get-Attr $add 'ignoreCase'
        if ($negate -eq '') { $negate = 'false' }
        if ($ignore -eq '') { $ignore = 'false' }
        $items += [pscustomobject]@{
            Input      = (Get-Attr $add 'input')
            Pattern    = (Get-Attr $add 'pattern')
            Negate     = $negate
            IgnoreCase = $ignore
        }
    }
    [pscustomobject]@{
        Name              = (Get-Attr $RuleNode 'name')
        StopProcessing    = (Get-Attr $RuleNode 'stopProcessing')
        MatchUrl          = (Get-Attr $match 'url')
        ActionType        = (Get-Attr $action 'type')
        ActionUrl         = (Get-Attr $action 'url')
        RedirectType      = (Get-Attr $action 'redirectType')
        AppendQueryString = (Get-Attr $action 'appendQueryString')
        LogicalGrouping   = (Get-Attr $conditions 'logicalGrouping')
        Conditions        = $items
    }
}

function Get-SemanticSignature {
    param($Sem)
    $parts = @(
        'name=' + $Sem.Name,
        'stop=' + $Sem.StopProcessing,
        'match.url=' + $Sem.MatchUrl,
        'action.type=' + $Sem.ActionType,
        'action.url=' + $Sem.ActionUrl,
        'action.redirectType=' + $Sem.RedirectType,
        'action.appendQueryString=' + $Sem.AppendQueryString,
        'conditions.grouping=' + $Sem.LogicalGrouping,
        'conditions.count=' + $Sem.Conditions.Count
    )
    foreach ($c in ($Sem.Conditions | Sort-Object -Property Input)) {
        $parts += ('cond:' + $c.Input + '|' + $c.Pattern + '|neg=' + $c.Negate + '|ic=' + $c.IgnoreCase)
    }
    return ($parts -join ';')
}

function Get-SemanticDiff {
    param($Expected, $Actual)
    $diff = @()
    foreach ($name in @('StopProcessing', 'MatchUrl', 'ActionType', 'ActionUrl', 'RedirectType', 'AppendQueryString', 'LogicalGrouping')) {
        if (-not ($Expected.$name -ceq $Actual.$name)) {
            $diff += ('{0}: attendu «{1}», trouve «{2}»' -f $name, $Expected.$name, $Actual.$name)
        }
    }
    if (-not ($Expected.Name -ceq $Actual.Name)) {
        $diff += ('Name: attendu «{0}», trouve «{1}»' -f $Expected.Name, $Actual.Name)
    }
    for ($k = 0; $k -lt $Expected.Conditions.Count; $k++) {
        $exp = $Expected.Conditions[$k]
        $act = $Actual.Conditions | Where-Object { $_.Input -ceq $exp.Input } | Select-Object -First 1
        if ($null -eq $act) {
            $diff += ('condition {0}: absente' -f $exp.Input)
            continue
        }
        foreach ($field in @('Pattern', 'Negate', 'IgnoreCase')) {
            if (-not ($exp.$field -ceq $act.$field)) {
                $diff += ('condition {0}.{1}: attendu «{2}», trouve «{3}»' -f $exp.Input, $field, $exp.$field, $act.$field)
            }
        }
    }
    $unknown = @($Actual.Conditions | Where-Object { $_.Input -notin ($Expected.Conditions | ForEach-Object { $_.Input }) })
    foreach ($u in $unknown) { $diff += ('condition inattendue: {0}' -f $u.Input) }
    return $diff
}

function Get-ExpectedSemantics {
    $items = @()
    foreach ($e in $ExpectedConditions) {
        $items += [pscustomobject]@{ Input = $e.Input; Pattern = $e.Pattern; Negate = $e.Negate; IgnoreCase = $e.IgnoreCase }
    }
    [pscustomobject]@{
        Name              = $RuleName
        StopProcessing    = $ExpectedRule.StopProcessing
        MatchUrl          = $ExpectedRule.MatchUrl
        ActionType        = $ExpectedRule.ActionType
        ActionUrl         = $ExpectedRule.ActionUrl
        RedirectType      = $ExpectedRule.RedirectType
        AppendQueryString = $ExpectedRule.AppendQueryString
        LogicalGrouping   = $ExpectedRule.LogicalGrouping
        Conditions        = $items
    }
}

function Get-TemplateSpans {
    param([string]$Text, [string]$NewLine, [string]$Label)
    $lines = Get-Lines $Text $NewLine
    $open = @($lines | Where-Object { $_.Trimmed -ceq '<rewrite>' })
    $close = @($lines | Where-Object { $_.Trimmed -ceq '</rewrite>' })
    if ($open.Count -ne 1 -or $close.Count -ne 1) {
        Fail $EXIT_REFUS 'REFUS' ("{0} : on attend exactement une section <rewrite> (trouve {1} ouvrante(s), {2} fermante(s))." -f $Label, $open.Count, $close.Count)
    }
    if ($close[0].Index -le $open[0].Index) {
        Fail $EXIT_REFUS 'REFUS' ("{0} : balise </rewrite> avant <rewrite>." -f $Label)
    }
    $rewriteStart = $open[0].Start
    $rewriteEnd = $close[0].End
    $rewriteBlock = $Text.Substring($rewriteStart, $rewriteEnd - $rewriteStart)

    $ruleLines = @($lines | Where-Object { $_.Trimmed -match '^<rule\s' -and $_.Index -gt $open[0].Index -and $_.Index -lt $close[0].Index })
    if ($ruleLines.Count -ne 1) {
        Fail $EXIT_REFUS 'REFUS' ("{0} : on attend exactement une regle dans <rewrite> (trouve {1})." -f $Label, $ruleLines.Count)
    }
    $ruleOpenIndex = $ruleLines[0].Index
    $ruleClose = $null
    foreach ($line in $lines) {
        if ($line.Index -gt $ruleOpenIndex -and $line.Trimmed -ceq '</rule>') { $ruleClose = $line; break }
    }
    if ($null -eq $ruleClose) { Fail $EXIT_REFUS 'REFUS' ("{0} : </rule> introuvable." -f $Label) }
    $ruleBlock = $Text.Substring($ruleLines[0].Start, $ruleClose.End - $ruleLines[0].Start)

    [pscustomobject]@{
        RewriteBlock = $rewriteBlock
        RuleBlock    = $ruleBlock
        RewriteStart = $rewriteStart
        RewriteEnd   = $rewriteEnd
        RewriteLine  = $open[0].Index + 1
        RuleLine     = $ruleOpenIndex + 1
    }
}

function Find-RootSystemWebServerLines {
    # W2-42 (3), 07/12. Lignes TEXTUELLES du <system.webServer> de racine, c'est-a-dire de
    # l'element que le XML a trouve ($Root). L insertion se fait dans les OCTETS du fichier :
    # il faut donc ses lignes, pas seulement son noeud. Un web.config servi porte d'autres
    # <system.webServer>, un par <location>, et une ligne « <system.webServer> » peut aussi
    # etre dans un commentaire : la premiere trouvee en texte n est donc PAS la racine. On ne
    # devine pas. Chaque paire (ouvrante, fermante) est essayee, et une paire n est retenue
    # que si sa tranche, analysee SEULE, est exactement l element de racine (meme XML).
    # Aucune ne l est : $null, et l appelant refuse.
    param([string]$Text, $Lines, $Root)
    $openers = @($Lines | Where-Object { $_.Trimmed -ceq '<system.webServer>' })
    $closers = @($Lines | Where-Object { $_.Trimmed -ceq '</system.webServer>' })
    $expected = $Root.OuterXml
    foreach ($open in $openers) {
        foreach ($close in $closers) {
            if ($close.Start -lt $open.End) { continue }
            $probe = New-Object System.Xml.XmlDocument
            $probe.PreserveWhitespace = $true
            try { $probe.LoadXml($Text.Substring($open.Start, $close.End - $open.Start)) } catch { continue }
            if ($probe.DocumentElement.OuterXml -ceq $expected) {
                return [pscustomobject]@{ Open = $open; Close = $close }
            }
        }
    }
    return $null
}

function Test-UrlRewriteModule {
    param([string]$Mode)
    $evidence = New-Object System.Collections.Generic.List[string]
    if ($Mode -eq 'present') { return [pscustomobject]@{ Present = $true; Determined = $true; Evidence = @('injecte par l auto-test : present') } }
    if ($Mode -eq 'absent') { return [pscustomobject]@{ Present = $false; Determined = $true; Evidence = @('injecte par l auto-test : absent') } }
    if ($Mode -eq 'broken') { return [pscustomobject]@{ Present = $false; Determined = $false; Evidence = @('injecte par l auto-test : sonde en echec') } }

    $present = $false
    $determined = $true
    # Auto-test seulement : ARGUMENTUM_W242_REGISTRY_ROOT deplace la lecture du registre
    # vers une ruche jetable (defaut : HKLM). Le chemin lu est IMPRIME dans les temoignages.
    $registryRoot = [Environment]::GetEnvironmentVariable('ARGUMENTUM_W242_REGISTRY_ROOT')
    if ([string]::IsNullOrEmpty($registryRoot)) { $registryRoot = 'HKLM:' }
    $registryRoot = $registryRoot.TrimEnd('\', '/')
    foreach ($key in @("$registryRoot\SOFTWARE\Microsoft\IIS Extensions\URL Rewrite", "$registryRoot\SOFTWARE\WOW6432Node\Microsoft\IIS Extensions\URL Rewrite")) {
        try {
            if (Test-Path -LiteralPath $key) {
                $subs = @(Get-ChildItem -LiteralPath $key -ErrorAction Stop)
                if ($subs.Count -gt 0) {
                    $present = $true
                    $evidence.Add(('registre {0} : versions {1}' -f $key, (($subs | ForEach-Object { $_.PSChildName }) -join ', ')))
                }
                else { $evidence.Add(('registre {0} : cle presente, aucune version' -f $key)) }
            }
            else { $evidence.Add(('registre {0} : absent' -f $key)) }
        }
        catch { $evidence.Add(('registre {0} : illisible ({1})' -f $key, $_.Exception.Message)) }
    }

    $windir = $env:windir
    if ([string]::IsNullOrEmpty($windir)) { $windir = $env:SystemRoot }
    # Chemins construits par le systeme d exploitation (pas de separateur en dur) : la
    # sonde reelle peut ainsi etre exercee sur une machine d integration sans Windows.
    $inetsrv = $null
    if (-not [string]::IsNullOrEmpty($windir)) {
        $inetsrv = [IO.Path]::Combine($windir, 'System32', 'inetsrv')
        $schema = [IO.Path]::Combine($inetsrv, 'config', 'schema', 'rewrite_schema.xml')
        if (Test-Path -LiteralPath $schema) { $present = $true; $evidence.Add(('schema IIS : {0}' -f $schema)) }
        else { $evidence.Add(('schema IIS : absent ({0})' -f $schema)) }
        $dll = [IO.Path]::Combine($inetsrv, 'rewrite.dll')
        if (Test-Path -LiteralPath $dll) { $present = $true; $evidence.Add(('module : {0}' -f $dll)) }
        else { $evidence.Add(('module : absent ({0})' -f $dll)) }
    }
    else { $determined = $false; $evidence.Add('dossier Windows : inconnu (ni windir ni SystemRoot) : etat indeterminable hors Windows') }

    if ($null -ne $inetsrv) {
        try {
            $appcmd = [IO.Path]::Combine($inetsrv, 'appcmd.exe')
            if (Test-Path -LiteralPath $appcmd) {
                $listed = & $appcmd list modules 2>$null | Select-String -Pattern 'RewriteModule' -SimpleMatch
                if ($null -ne $listed) { $present = $true; $evidence.Add('appcmd: RewriteModule liste') }
                else { $evidence.Add('appcmd: RewriteModule non liste') }
            }
            else { $evidence.Add('appcmd: absent') }
        }
        catch { $evidence.Add(('appcmd: echec ({0})' -f $_.Exception.Message)) }
    }
    else { $evidence.Add('appcmd: dossier Windows inconnu') }

    return [pscustomobject]@{ Present = $present; Determined = $determined; Evidence = $evidence.ToArray() }
}

function Assert-NoFabricatedPresence {
    <#
      Le seam d auto-test (ARGUMENTUM_W242_REGISTRY_ROOT) deplace la lecture du registre de
      la sonde `auto`. Une ruche factice qui porte une sous-cle fait conclure « module
      present » : le seam INVENTE un verdict, il ne se contente pas d en retirer (constat
      C3 de la contre-revue po-2024, #2516 c.7452941435 — la docstring affirmait l inverse).
      En pose, un verdict fabrique ferait ecrire une regle que IIS ne peut pas lire
      (500.19 sur tout le site).
        en POSE   : sonde `auto` + seam defini + verdict « present » => REFUS (code 2) ;
        sinon     : rien n est ecrit, le seam reste l outil de l auto-test — et l outil
                    IMPRIME que le verdict peut etre fabrique.
      Quand la sonde conclut « absent » ou « indetermine », le refus du module suit
      immediatement : on ne le double pas d un second motif.
      Rend toujours : soit un [REFUS] (et l outil sort), soit une ligne [INFO], soit rien.
    #>
    param($Module)
    $seam = [Environment]::GetEnvironmentVariable('ARGUMENTUM_W242_REGISTRY_ROOT')
    if ([string]::IsNullOrEmpty($seam)) { return }
    if ($ModuleProbe -ne 'auto') { return }
    if (-not $Module.Present) { return }
    if ($Apply) {
        Fail $EXIT_REFUS 'REFUS' ("ARGUMENTUM_W242_REGISTRY_ROOT est defini ('{0}') : c est le seam d auto-test de la sonde, et une ruche factice peut FABRIQUER un « module present ». Refus de poser sur un verdict fabrique (sans module reel, IIS refuse le fichier entier : 500.19). Retirer la variable, puis rejouer." -f $seam)
    }
    Write-Output '[INFO] seam d auto-test : ARGUMENTUM_W242_REGISTRY_ROOT est defini — le verdict « present » de la sonde peut etre celui d une ruche factice : il ne garantit pas le module sur cette machine.'
}

function Test-TrackedByGit {
    <#
      Rend un objet a trois etats : State = 'tracked' / 'untracked' / 'unknown'.
      FAIL-OPEN, ET LE DIT. Hors de tout depot git, la cible ne peut pas etre suivie :
      pas besoin de git pour le dire. Quand un depot est la et que git ne peut pas
      repondre (absent du PATH, depot refuse), l'etat est 'unknown' et l'APPELANT
      L'IMPRIME : une garde qui se tait vaut une absence de garde. Ce refus protege un
      checkout (securite faible, guerissable), pas la disponibilite du site : il ne
      bloque donc pas quand il ne peut pas trancher.
      Detail : le code rendu par git, ou le mot de l'exception.
    #>
    param([string]$RootPath)
    $dir = $RootPath
    $inRepository = $false
    while (-not [string]::IsNullOrEmpty($dir)) {
        if (Test-Path -LiteralPath (Join-Path $dir '.git')) { $inRepository = $true; break }
        $parent = [IO.Directory]::GetParent($dir)
        if ($null -eq $parent) { break }
        $dir = $parent.FullName
    }
    if (-not $inRepository) {
        return [pscustomobject]@{ State = 'untracked'; Detail = 'hors de tout depot git' }
    }
    try {
        # Motif INSENSIBLE A LA CASSE (`:(icase)`) : le depot suivi porte `Web.config`
        # (majuscule) a la racine de DNNPlatform et dans ses sous-dossiers, tandis que le
        # fichier servi s'ecrit `web.config`. Un motif sensible a la casse rend code 1
        # (« non suivi ») sur un fichier bel et bien suivi : la garde se taisait donc
        # exactement dans le cas qu'elle existe pour refuser (releve par la contre-revue
        # po-2024, #2516 c.7452941435, constat C1).
        $out = & git -C $RootPath ls-files --error-unmatch -- ':(icase)web.config' 2>$null
        if ($LASTEXITCODE -eq 0) {
            if (-not [string]::IsNullOrWhiteSpace(($out -join ''))) { return [pscustomobject]@{ State = 'tracked'; Detail = '' } }
            return [pscustomobject]@{ State = 'unknown'; Detail = 'git ls-files : code 0 sans chemin' }
        }
        if ($LASTEXITCODE -eq 1) { return [pscustomobject]@{ State = 'untracked'; Detail = '' } }
        return [pscustomobject]@{ State = 'unknown'; Detail = ('git ls-files : code {0}' -f $LASTEXITCODE) }
    }
    catch { return [pscustomobject]@{ State = 'unknown'; Detail = $_.Exception.Message } }
}

function Restore-BackupToTarget {
    <#
      Le SEUL retour arriere de l'outil (deux appelants, trois chemins). Remet les
      OCTETS de la sauvegarde, puis le descripteur de securite d origine, puis RELIT
      les deux. Rend l etat MESURE, jamais une promesse :
        BytesOk  = l empreinte de la cible relue est celle de l original ;
        RightsOk = $null : pas de moitie « droits » (hors Windows, ou descripteur non
                   capture) ; $true / $false : le descripteur relu est / n est pas
                   celui d origine ;
        Detail   = le mot de l echec, s il y en a un.
      N imprime rien et ne sort pas : l appelant garde le mot de la fin.
    #>
    param([string]$Backup, [string]$Target, $Original, $Descriptor0)
    $bytesOk = $false
    $rightsOk = $null
    $detail = ''
    try {
        [IO.File]::WriteAllBytes($Target, [IO.File]::ReadAllBytes($Backup))
        $bytesOk = ((Get-FileHash -LiteralPath $Target -Algorithm SHA256).Hash -ceq $Original.Sha256)
    }
    catch { $detail = ('octets : {0}' -f $_.Exception.Message) }
    if ($null -ne $Descriptor0) {
        $rightsOk = $false
        try {
            if ($bytesOk) {
                Restore-FileDescriptor -Path $Target -Descriptor0 $Descriptor0
                $rightsOk = [bool](Test-FileDescriptorEqual $Descriptor0 (Get-FileDescriptor -Path $Target))
            }
        }
        catch { $detail = ('droits : {0}' -f $_.Exception.Message) }
    }
    [pscustomobject]@{ BytesOk = $bytesOk; RightsOk = $rightsOk; Detail = $detail }
}

function Get-RestoreMessage {
    # La phrase du retour arriere : ce que Restore-BackupToTarget a MESURE, rien d autre.
    param($Restore, [string]$Target, [string]$Backup)
    $detail = ''
    if (-not [string]::IsNullOrEmpty($Restore.Detail)) { $detail = ' ({0})' -f $Restore.Detail }
    if (-not $Restore.BytesOk) { return ('RESTAURATION NON VERIFIEE{0} — remettre a la main depuis {1}.' -f $detail, $Backup) }
    if ($null -eq $Restore.RightsOk) { return 'SAUVEGARDE RESTAUREE et verifiee : octets (pas de descripteur capture).' }
    if ($Restore.RightsOk) { return 'SAUVEGARDE RESTAUREE et verifiee : octets et droits.' }
    return ('OCTETS restaures et verifies ; DROITS NON REMIS{0} — controler le descripteur de securite de {1} ; sauvegarde : {2}.' -f $detail, $Target, $Backup)
}

function Invoke-Main {
    # --- arguments et cibles ------------------------------------------------
    if (-not (Test-Path -LiteralPath $Root -PathType Container)) {
        Fail $EXIT_REFUS 'REFUS' ("'{0}' n'est pas un repertoire." -f $Root)
    }
    $rootFull = (Resolve-Path -LiteralPath $Root).ProviderPath
    $target = Join-Path $rootFull 'web.config'

    if ([string]::IsNullOrEmpty($Template)) {
        $Template = Join-Path (Join-Path $PSScriptRoot '..\..') 'DNNPlatform\web.config.example'
    }
    if (-not (Test-Path -LiteralPath $Template -PathType Leaf)) {
        Fail $EXIT_REFUS 'REFUS' ("gabarit introuvable : '{0}'. Passer -Template explicitement." -f $Template)
    }
    $templateFull = (Resolve-Path -LiteralPath $Template).ProviderPath

    if (-not (Test-Path -LiteralPath $target -PathType Leaf)) {
        Fail $EXIT_REFUS 'REFUS' ("'{0}' absent : il n'y a pas de configuration servie a modifier." -f $target)
    }
    $tracked = Test-TrackedByGit $rootFull
    if ($tracked.State -eq 'tracked') {
        Fail $EXIT_REFUS 'REFUS' ("'{0}' est SUIVI par git : le fichier servi ne doit jamais l'etre (#1049). Refus." -f $target)
    }
    if ($tracked.State -eq 'unknown') {
        # Fail-open, DIT : sans cette ligne, un serveur sans git poserait sans que la garde existe.
        Write-Output ('[INFO] suivi git : NON EVALUABLE ({0}) — la garde « fichier suivi par git » n a pas d effet sur cette cible.' -f $tracked.Detail)
    }

    Write-Output ('[INFO] cible    : {0}' -f $target)
    Write-Output ('[INFO] gabarit  : {0}' -f $templateFull)
    Write-Output ('[INFO] mode     : {0}' -f $(if ($Apply) { 'APPLIQUER' } else { 'essai a blanc (aucune ecriture)' }))

    # --- lecture ------------------------------------------------------------
    $tpl = Read-TextFile $templateFull
    $tgt = Read-TextFile $target
    $tplNewLine = Get-NewLineStyle $tpl.Text 'gabarit'
    $tgtNewLine = Get-NewLineStyle $tgt.Text 'web.config servi'
    if (-not ($tplNewLine -ceq $tgtNewLine)) {
        Fail $EXIT_REFUS 'REFUS' ("fins de ligne differentes : gabarit {0}, fichier servi {1}. Refus (le fichier deviendrait mixte)." -f $(if ($tplNewLine -eq "`r`n") { 'CRLF' } else { 'LF' }), $(if ($tgtNewLine -eq "`r`n") { 'CRLF' } else { 'LF' }))
    }
    $nl = $tgtNewLine

    $spans = Get-TemplateSpans $tpl.Text $tplNewLine 'gabarit'
    $tplRule = Read-RuleXml $spans.RuleBlock 'gabarit'
    $tplSem = Get-RuleSemantics $tplRule
    $expected = Get-ExpectedSemantics
    $templateDiff = @(Get-SemanticDiff $expected $tplSem)
    if ($templateDiff.Count -gt 0) {
        Write-Output '[REFUS] le gabarit ne porte PAS la regle attendue de W2-44 :'
        foreach ($d in $templateDiff) { Write-Output ('        - {0}' -f $d) }
        Fail $EXIT_REFUS 'REFUS' 'on ne pose pas une regle que le contrat refuse. Corriger le gabarit d abord.'
    }
    Write-Output ('[INFO] gabarit  : regle «{0}» conforme ({1} conditions), bloc de {2} caracteres' -f $tplSem.Name, $tplSem.Conditions.Count, $spans.RewriteBlock.Length)

    # --- etat du fichier servi ---------------------------------------------
    try {
        $tgtDoc = New-Object System.Xml.XmlDocument
        $tgtDoc.PreserveWhitespace = $true
        $tgtDoc.LoadXml($tgt.Text)
    }
    catch {
        Fail $EXIT_REFUS 'REFUS' ("le web.config servi n'est pas du XML valide : {0}. Refus (on ne pose pas dans un fichier deja casse)." -f $_.Exception.Message)
    }

    # RACINE (W2-42 (3), 07/12) : l enfant DIRECT de <configuration>, pas « tous les
    # descendants ». Un web.config servi porte un autre <system.webServer> par <location> ;
    # lus par l axe descendant, ils rendent le compte different de 1 et le fichier de
    # production etait refuse. Ils sont comptes a part, NOMMES dans la sortie, et ignores :
    # un outil qui en lit dix-sept pour en utiliser un le dit.
    $webServerNodes = @($tgtDoc.SelectNodes('/*[local-name()="configuration"]/*[local-name()="system.webServer"]'))
    $nestedCount = @($tgtDoc.SelectNodes('//*[local-name()="system.webServer"]')).Count - $webServerNodes.Count
    if ($webServerNodes.Count -ne 1) {
        if ($nestedCount -gt 0) {
            Write-Output ('[INFO] servi    : {0} <system.webServer> sans etre enfant direct de <configuration> (dans des <location>, d ordinaire) : la regle ne se pose pas dans ceux-la' -f $nestedCount)
        }
        Fail $EXIT_REFUS 'REFUS' ("on attend exactement un <system.webServer> (trouve {0})." -f $webServerNodes.Count)
    }
    $webServer = $webServerNodes[0]
    $rewriteNodes = @(Get-ChildElements $webServer 'rewrite')
    if ($rewriteNodes.Count -gt 1) {
        Fail $EXIT_REFUS 'REFUS' ("{0} sections <rewrite> dans <system.webServer> : ambigu, refus." -f $rewriteNodes.Count)
    }

    $existingRules = @()
    if ($rewriteNodes.Count -eq 1) {
        $rulesNodes = @(Get-ChildElements $rewriteNodes[0] 'rules')
        if ($rulesNodes.Count -ne 1) {
            Fail $EXIT_REFUS 'REFUS' ("la section <rewrite> existante n'a pas exactement un <rules> (trouve {0})." -f $rulesNodes.Count)
        }
        $existingRules = @(Get-ChildElements $rulesNodes[0] 'rule')
    }
    Write-Output ('[INFO] servi    : {0} section(s) <rewrite>, {1} regle(s) existante(s)' -f $rewriteNodes.Count, $existingRules.Count)

    $sameName = @($existingRules | Where-Object { (Get-Attr $_ 'name') -ceq $RuleName })
    if ($sameName.Count -gt 1) {
        Fail $EXIT_CONFLIT 'CONFLIT' ("{0} regles portent deja le nom «{1}» : ambigu, refus." -f $sameName.Count, $RuleName)
    }
    if ($sameName.Count -eq 1) {
        $actualSem = Get-RuleSemantics $sameName[0]
        if ((Get-SemanticSignature $actualSem) -ceq (Get-SemanticSignature $tplSem)) {
            # La sonde passe AVANT la ligne « DEJA POSEE » : un refus ne doit pas suivre un OK.
            $module = Test-UrlRewriteModule $ModuleProbe
            Write-Output ('[INFO] module URL Rewrite : {0}' -f $(if (-not $module.Determined) { 'INDETERMINE' } elseif ($module.Present) { 'present' } else { 'ABSENT' }))
            foreach ($e in $module.Evidence) { Write-Output ('        {0}' -f $e) }
            Assert-NoFabricatedPresence $module
            Write-Output ('[OK] la regle «{0}» est DEJA POSEE, au contenu du gabarit. Aucune ecriture.' -f $RuleName)
            Write-Output ('SHA256: {0}' -f $tgt.Sha256)
            # Etat different de « rien a faire » : la regle est ecrite mais le serveur ne
            # peut pas lire le fichier. Le geste n'est pas de reecrire la regle.
            if (-not $module.Present) {
                Fail $EXIT_REFUS 'REFUS' "la regle est DEJA ecrite MAIS le module URL Rewrite manque : IIS ne peut pas lire ce fichier (500.19). Installer le module ; le fichier n a pas a etre modifie."
            }
            Write-Output 'RESULTAT: 0'
            exit $EXIT_OK
        }
        Write-Output ('[CONFLIT] une regle «{0}» existe deja, avec un AUTRE contenu :' -f $RuleName)
        foreach ($d in @(Get-SemanticDiff $tplSem $actualSem)) { Write-Output ('        - {0}' -f $d) }
        Fail $EXIT_CONFLIT 'CONFLIT' 'refus : deux regles de meme nom au contenu different ne se succedent pas en silence. Arbitrer a la main.'
    }

    # --- module URL Rewrite : garde fail-closed ------------------------------
    $module = Test-UrlRewriteModule $ModuleProbe
    Write-Output ('[INFO] module URL Rewrite : {0}' -f $(if (-not $module.Determined) { 'INDETERMINE' } elseif ($module.Present) { 'present' } else { 'ABSENT' }))
    foreach ($e in $module.Evidence) { Write-Output ('        {0}' -f $e) }
    Assert-NoFabricatedPresence $module
    if (-not $module.Determined) {
        Fail $EXIT_REFUS 'REFUS' 'sonde du module URL Rewrite inexecutable : etat INDETERMINE. Refus (fail-closed) : sans module, IIS refuse le fichier entier (500.19).'
    }
    if (-not $module.Present) {
        Fail $EXIT_REFUS 'REFUS' "le module URL Rewrite n'est pas installe : IIS refuserait le fichier ENTIER (500.19, section rewrite illisible). Installer le module, puis rejouer."
    }

    # --- plan d'insertion ---------------------------------------------------
    $lines = Get-Lines $tgt.Text $nl
    # Les ancres se cherchent dans la SEULE tranche du <system.webServer> de RACINE : les
    # <system.webServer> des <location> ont leurs propres </httpProtocol> et </rewrite>.
    $rootSpan = Find-RootSystemWebServerLines $tgt.Text $lines $webServer
    if ($null -eq $rootSpan) {
        $openLineCount = @($lines | Where-Object { $_.Trimmed -ceq '<system.webServer>' }).Count
        $closeLineCount = @($lines | Where-Object { $_.Trimmed -ceq '</system.webServer>' }).Count
        Fail $EXIT_REFUS 'REFUS' ("le <system.webServer> de racine est introuvable en texte (lignes <system.webServer> : {0}, </system.webServer> : {1}) : structure inattendue." -f $openLineCount, $closeLineCount)
    }
    $webServerOpen = @($rootSpan.Open)
    $webServerClose = @($rootSpan.Close)
    $inRoot = @($lines | Where-Object { $_.Index -ge $webServerOpen[0].Index -and $_.Index -le $webServerClose[0].Index })
    $nestedNote = ''
    if ($nestedCount -gt 0) { $nestedNote = (' ; {0} autre(s), non enfants directs de <configuration> : ignores' -f $nestedCount) }
    Write-Output ('[INFO] servi    : <system.webServer> de racine : lignes {0} a {1}{2}' -f ($webServerOpen[0].Index + 1), ($webServerClose[0].Index + 1), $nestedNote)
    $insertText = $null
    $insertPos = -1
    $where = $null

    if ($rewriteNodes.Count -eq 0) {
        $httpClose = @($inRoot | Where-Object { $_.Trimmed -ceq '</httpProtocol>' })
        if ($httpClose.Count -eq 1) {
            $anchor = $httpClose[0]
            $insertPos = $anchor.End + $nl.Length
            $where = ('ligne {0}, juste apres </httpProtocol>' -f ($anchor.Index + 1))
        }
        elseif ($httpClose.Count -eq 0) {
            $anchor = $webServerClose[0]
            $insertPos = $anchor.Start
            $where = ('ligne {0}, juste avant </system.webServer>' -f ($anchor.Index + 1))
        }
        else {
            Fail $EXIT_REFUS 'REFUS' ("{0} lignes </httpProtocol> : ancre ambigue, refus." -f $httpClose.Count)
        }
        # Egalite acceptee : l ancre de repli insere A la position de </system.webServer>.
        if ($insertPos -gt $webServerClose[0].Start) {
            Fail $EXIT_REFUS 'REFUS' ("position d insertion ({0}) hors de <system.webServer> (fermeture a {1}) : structure inattendue." -f $insertPos, $webServerClose[0].Start)
        }
        $insertText = $spans.RewriteBlock + $nl
    }
    else {
        $rewriteLine = $null
        foreach ($line in $inRoot) { if ($line.Trimmed -ceq '</rewrite>') { $rewriteLine = $line } }
        if ($null -eq $rewriteLine) { Fail $EXIT_REFUS 'REFUS' 'section <rewrite> lisible en XML mais </rewrite> introuvable en texte : structure inattendue.' }
        $rulesClose = $null
        foreach ($line in $inRoot) { if ($line.Index -lt $rewriteLine.Index -and $line.Trimmed -ceq '</rules>') { $rulesClose = $line } }
        if ($null -eq $rulesClose) { Fail $EXIT_REFUS 'REFUS' '</rules> introuvable avant </rewrite> : structure inattendue.' }
        $insertPos = $rulesClose.Start
        $insertText = $spans.RuleBlock + $nl
        $where = ('ligne {0}, a la fin du <rules> existant (section <rewrite> deja presente)' -f ($rulesClose.Index + 1))
    }

    $newText = $tgt.Text.Insert($insertPos, $insertText)
    if (-not ($newText.Remove($insertPos, $insertText.Length) -ceq $tgt.Text)) {
        Fail $EXIT_ERREUR 'ERREUR' 'controle d identite echoue : retirer l insertion ne redonne pas le fichier d origine. Aucune ecriture.'
    }

    # --- verification sur le texte compose ----------------------------------
    try {
        $newDoc = New-Object System.Xml.XmlDocument
        $newDoc.PreserveWhitespace = $true
        $newDoc.LoadXml($newText)
    }
    catch {
        Fail $EXIT_ERREUR 'ERREUR' ("le fichier compose n'est pas du XML valide : {0}. Aucune ecriture." -f $_.Exception.Message)
    }
    # Meme axe qu a la lecture : l enfant direct de <configuration> (W2-42 (3)).
    $newWebServer = @($newDoc.SelectNodes('/*[local-name()="configuration"]/*[local-name()="system.webServer"]'))
    if ($newWebServer.Count -ne 1) { Fail $EXIT_ERREUR 'ERREUR' ("apres insertion : {0} <system.webServer> de racine (1 attendu). Aucune ecriture." -f $newWebServer.Count) }
    $newWebServer = $newWebServer[0]
    $newRewrite = @(Get-ChildElements $newWebServer 'rewrite')
    if ($newRewrite.Count -ne 1) { Fail $EXIT_ERREUR 'ERREUR' ("apres insertion : {0} <rewrite> sous <system.webServer> (1 attendu). L insertion n a pas atteint sa place. Aucune ecriture." -f $newRewrite.Count) }
    $newRules = @(Get-ChildElements $newRewrite[0] 'rules')
    if ($newRules.Count -ne 1) { Fail $EXIT_ERREUR 'ERREUR' ("apres insertion : {0} <rules> dans <rewrite> (1 attendu). Aucune ecriture." -f $newRules.Count) }
    $newRuleNodes = @(Get-ChildElements $newRules[0] 'rule')
    $expectedRuleCount = $existingRules.Count + 1
    if ($newRuleNodes.Count -ne $expectedRuleCount) {
        Fail $EXIT_ERREUR 'ERREUR' ("apres insertion : {0} regle(s), {1} attendue(s). Aucune ecriture." -f $newRuleNodes.Count, $expectedRuleCount)
    }
    $inserted = @($newRuleNodes | Where-Object { (Get-Attr $_ 'name') -ceq $RuleName })
    if ($inserted.Count -ne 1) { Fail $EXIT_ERREUR 'ERREUR' 'la regle inseree est introuvable ou multiple apres relecture. Aucune ecriture.' }
    $insertedSem = Get-RuleSemantics $inserted[0]
    if (-not ((Get-SemanticSignature $insertedSem) -ceq (Get-SemanticSignature $tplSem))) {
        Fail $EXIT_ERREUR 'ERREUR' 'la regle relue ne porte pas la semantique du gabarit. Aucune ecriture.'
    }
    # Octets exacts du fichier a ecrire (corps encode + BOM d'origine), puis empreinte
    # calculee SUR CES OCTETS : c'est le fichier entier qu'on compare, pas le corps.
    $newBytes = $tgt.Encoder.GetBytes($newText)
    if ($tgt.HasBOM) {
        $withBom = New-Object byte[] ($tgt.BomBytes.Length + $newBytes.Length)
        [Array]::Copy($tgt.BomBytes, 0, $withBom, 0, $tgt.BomBytes.Length)
        [Array]::Copy($newBytes, 0, $withBom, $tgt.BomBytes.Length, $newBytes.Length)
        $newBytes = $withBom
    }
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $newSha = ([BitConverter]::ToString($sha.ComputeHash($newBytes)) -replace '-', '') }
    finally { $sha.Dispose() }

    # --- rapport ------------------------------------------------------------
    Write-Output ('[INFO] position : {0}' -f $where)
    Write-Output ('[INFO] insere   : {0} caracteres, octet pour octet la tranche du gabarit' -f $insertText.Length)
    Write-Output '--- texte insere (debut et fin) ---'
    $preview = if ($insertText.Length -le 900) { $insertText } else { $insertText.Substring(0, 400) + "`n...`n" + $insertText.Substring($insertText.Length - 400) }
    foreach ($l in ($preview -split [regex]::Escape($nl))) { Write-Output ('    ' + $l) }
    Write-Output '--- fin du texte insere ---'
    Write-Output ('SHA256_AVANT: {0}' -f $tgt.Sha256)
    Write-Output ('SHA256_APRES: {0} (calcule, non ecrit)' -f $newSha)

    if (-not $Apply) {
        Write-Output '[OK] essai a blanc concluant : la pose est possible et verifiee. Rien n a ete ecrit.'
        Write-Output 'RESULTAT: 0'
        exit $EXIT_OK
    }

    # --- ecriture -----------------------------------------------------------
    if ([string]::IsNullOrWhiteSpace($BackupDir)) {
        Fail $EXIT_REFUS 'REFUS' '-Apply exige -BackupDir hors de l arbre servi (la sauvegarde precede l ecriture).'
    }
    if (-not (Test-Path -LiteralPath $BackupDir -PathType Container)) {
        Fail $EXIT_REFUS 'REFUS' ("repertoire de sauvegarde inexistant : '{0}'." -f $BackupDir)
    }
    $backupFull = (Resolve-Path -LiteralPath $BackupDir).ProviderPath
    $rootWithSep = $rootFull.TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
    $backupWithSep = $backupFull.TrimEnd('\', '/') + [IO.Path]::DirectorySeparatorChar
    if (([string]::Compare($backupWithSep, $rootWithSep, [StringComparison]::OrdinalIgnoreCase) -eq 0) -or
        $backupWithSep.StartsWith($rootWithSep, [StringComparison]::OrdinalIgnoreCase)) {
        Fail $EXIT_REFUS 'REFUS' ("la sauvegarde '{0}' est DANS l arbre servi '{1}'. Refus : elle serait servie avec le reste." -f $backupFull, $rootFull)
    }
    if ([string]::Compare([IO.Path]::GetPathRoot($backupFull), [IO.Path]::GetPathRoot($target), [StringComparison]::OrdinalIgnoreCase) -ne 0) {
        Fail $EXIT_REFUS 'REFUS' ("la sauvegarde '{0}' est sur un autre volume que '{1}' : le remplacement atomique l exige." -f $backupFull, $target)
    }

    # Droits du fichier servi : [IO.File]::Replace ne les garde pas quand la cible herite de
    # son dossier (mesure en production le 2026-11-29 : 6 entrees -> 4, aucune du pool, et
    # proprietaire devenu BUILTIN\Administrators). Le depot porte UNE implementation eprouvee,
    # 2398-acl-preserve.ps1 — on la charge au lieu d en reecrire une plus faible, et son
    # absence est un refus (fail-closed), pas un repli silencieux.
    $onWindows = ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT)
    if ($onWindows) {
        if ([string]::IsNullOrEmpty($AclModule)) { $AclModule = Join-Path $PSScriptRoot '2398-acl-preserve.ps1' }
        $aclModule = $AclModule
        if (-not (Test-Path -LiteralPath $aclModule)) {
            Fail $EXIT_REFUS 'REFUS' ("module de preservation des droits absent : '{0}'. Refus : sans lui File.Replace perd les droits et le proprietaire du fichier servi (incident du 2026-11-29)." -f $aclModule)
        }
        . $aclModule
    }

    $stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
    $baseName = Split-Path -Leaf $target
    $backup = Join-Path $backupFull ($baseName + '.' + $stamp + '.bak')
    $temp = Join-Path $backupFull ('.' + $baseName + '.new.' + $PID)
    if (Test-Path -LiteralPath $backup) { Fail $EXIT_ERREUR 'ERREUR' ("sauvegarde deja presente : '{0}'. Relancer dans une seconde." -f $backup) }

    [IO.File]::WriteAllBytes($backup, [IO.File]::ReadAllBytes($target))
    $backupSha = (Get-FileHash -LiteralPath $backup -Algorithm SHA256).Hash
    if (-not ($backupSha -ceq $tgt.Sha256)) {
        Fail $EXIT_ERREUR 'ERREUR' 'la sauvegarde ne porte pas l empreinte de l original : arret avant toute ecriture.'
    }
    Write-Output ('[OK] sauvegarde : {0}' -f $backup)
    Write-Output ('     sha256     : {0}' -f $backupSha)

    $newBytes = $tgt.Encoder.GetBytes($newText)
    if ($tgt.HasBOM) {
        $withBom = New-Object byte[] ($tgt.BomBytes.Length + $newBytes.Length)
        [Array]::Copy($tgt.BomBytes, 0, $withBom, 0, $tgt.BomBytes.Length)
        [Array]::Copy($newBytes, 0, $withBom, $tgt.BomBytes.Length, $newBytes.Length)
        $newBytes = $withBom
    }
    [IO.File]::WriteAllBytes($temp, $newBytes)
    $tempSha = (Get-FileHash -LiteralPath $temp -Algorithm SHA256).Hash
    if (-not ($tempSha -ceq $newSha)) {
        try { [IO.File]::Delete($temp) } catch { }
        Fail $EXIT_ERREUR 'ERREUR' 'le fichier temporaire ne porte pas l empreinte calculee : arret, original intact.'
    }

    $descriptor0 = $null   # initialise AVANT le try : le catch le lit (StrictMode)
    try {
        if ($onWindows) {
            $descriptor0 = Get-FileDescriptor -Path $target
            Invoke-FileReplacePreservingDescriptor -TempFile $temp -Path $target -Descriptor0 $descriptor0
            # Relu par l outil lui-meme : la ligne qui suit est une MESURE, pas la promesse du module.
            $dAfter = Get-FileDescriptor -Path $target
            if (-not (Test-FileDescriptorEqual $descriptor0 $dAfter)) { throw 'apres le remplacement, le descripteur relu n est pas le descripteur capture' }
            Write-Output ('[INFO] droits : descripteur capture ({0} regle(s), proprietaire {1}), remis et RELU identique.' -f $descriptor0.RuleCount, $descriptor0.Owner)
        }
        else {
            [IO.File]::Copy($temp, $target, $true)
            [IO.File]::Delete($temp)
        }
    }
    catch {
        try { if (Test-Path -LiteralPath $temp) { [IO.File]::Delete($temp) } } catch { }
        # Une exception ici couvre deux etats distincts : remplacement non fait (cible
        # intacte) OU droits non remis (fichier ecrit). On joue le retour arriere dans
        # les deux cas, puis on RELIT — ne jamais annoncer une restauration qu'on n a
        # pas lue. Le message dit l etat MESURE (octets, droits), rien d autre.
        $why = $_.Exception.Message
        $rb = Restore-BackupToTarget -Backup $backup -Target $target -Original $tgt -Descriptor0 $descriptor0
        Fail $EXIT_ERREUR 'ERREUR' ("remplacement echoue : {0}. {1}" -f $why, (Get-RestoreMessage $rb $target $backup))
    }
    $afterSha = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
    if (-not ($afterSha -ceq $newSha)) {
        $rb = Restore-BackupToTarget -Backup $backup -Target $target -Original $tgt -Descriptor0 $descriptor0
        Fail $EXIT_ERREUR 'ERREUR' ("empreinte ecrite {0} != attendue {1} : {2}" -f $afterSha, $newSha, (Get-RestoreMessage $rb $target $backup))
    }
    try {
        $check = New-Object System.Xml.XmlDocument
        $check.LoadXml([IO.File]::ReadAllText($target, $tgt.Encoder))
    }
    catch {
        $why = $_.Exception.Message
        $rb = Restore-BackupToTarget -Backup $backup -Target $target -Original $tgt -Descriptor0 $descriptor0
        Fail $EXIT_ERREUR 'ERREUR' ("le fichier ecrit ne se relit pas en XML ({0}) : {1}" -f $why, (Get-RestoreMessage $rb $target $backup))
    }

    Write-Output ('[OK] regle «{0}» posee dans {1}' -f $RuleName, $target)
    Write-Output ('SHA256_APRES: {0}' -f $afterSha)
    Write-Output ('RETOUR_ARRIERE: Copy-Item -LiteralPath ''{0}'' -Destination ''{1}'' -Force' -f $backup, $target)
    Write-Output ('               puis verifier : (Get-FileHash -LiteralPath ''{0}'' -Algorithm SHA256).Hash -eq ''{1}''' -f $target, $tgt.Sha256)
    Write-Output 'RESULTAT: 0'
    exit $EXIT_OK
}

Invoke-Main
