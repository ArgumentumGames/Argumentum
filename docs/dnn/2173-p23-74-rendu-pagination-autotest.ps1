<#
.SYNOPSIS
  #2173 P23-74 - autotest du banc de rendu du pager News5 : temoin rouge, vue corrigee verte, mutants tues.

.DESCRIPTION
  2173-p23-74-rendu-pagination-hors-ligne.ps1 execute une vue et rend un verdict par cas. Un banc
  vert ne prouve rien tant qu on n a pas vu ce banc rougir sur la vue defaillante, et tant qu on n a
  pas vu chacun de ses verdicts tuer le mutant qui le vise. Ce script joue les quatre :

    TEMOIN  la vue D'ORIGINE (avant correctif) : rouge sur `liens` a la page 2/2 (un lien suivant
            vers la page 3) et sur `au-dela-404` a la page 3/2 (statut 200) ;
    SERVI   le temoin rend les memes liens, dans le meme ordre du document, que ceux que le temoin
            HTTP (2173-p23-74-temoin-http-pagination.ps1) a lus sur la preprod le 06/12/2026, avant
            correctif (4 URL, lecture seule) : le banc voit bien le defaut mesure sur le site. Le
            verdict liens du banc porte sur les liens tries ; leur ordre est lu ici, dans le HTML ;
    SAIN    la vue corrigee, passee par le meme chemin d ecriture qu un mutant : 21 cas, tous OK ;
    MUTANTS une copie de la vue corrigee, UNE modification visee par mutant : le banc doit rougir
            sur LE verdict vise et sur LE cas vise, et sur aucun autre verdict ;
    SITE    facultatif (-SiteSource) : une source du cache ASP.NET, generee par le site lui-meme
            pour ce meme texte de vue, contre le C# que le banc genere. Attendu : identique au jeu
            des memes octets (lignes blanches et ce qui doit differer mis a part : en-tete, imports,
            nom de classe, chemin des #line, propriete ApplicationInstance), different de l autre
            jeu. Sans le parametre : NON MESURE, et dit comme tel.

  Le temoin n est pas une seconde copie commitee : il est extrait du depot, au commit d avant
  correctif, et son empreinte est verifiee deux fois (sha256 des octets du blob, puis des octets en
  CRLF - la forme servie). Sur un clone superficiel, ou hors depot : passer -Temoin <fichier>.
  La source du site porte en premiere ligne le sha256 des octets dont le site l a generee
  (#pragma checksum) : c est lui qui dit a quel jeu la confronter.

  Chaque jeu ecrit sous -Out (un dossier banc-<nom>), rien ailleurs. Le webroot n est que lu.
  Sortie : 0 si tout passe, 1 sinon, 2 en refus. Windows PowerShell 5.1 (celui du banc).

  CE QUE CET AUTOTEST NE PROUVE PAS : la reponse HTTP reelle sous DNN et IIS (le statut est lu sur
  l objet HttpResponse ; le drapeau TrySkipIisCustomErrors n y est pas mesurable) ni la pose sur le
  site - voir l en-tete du banc.

.PARAMETER Root
  Le webroot du site (le dossier qui porte bin\). Lecture seule.
.PARAMETER View
  La vue corrigee sous test. Defaut : celle du depot qui porte ce script.
.PARAMETER Temoin
  La vue d origine, en .cshtml : les octets du blob d avant correctif (LF ou CRLF). Defaut : extraite par git.
.PARAMETER Out
  Dossier de travail. Cree par le script ; il ne doit pas exister.
.PARAMETER SiteSource
  Facultatif : une source du cache ASP.NET generee par le site pour ce meme texte de vue
  (App_Web_*.cs, sous Temporary ASP.NET Files). Joue le jeu SITE.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2173-p23-74-rendu-pagination-autotest.ps1 -Root D:\site\DNNPlatform -Out D:\scratch\pager-autotest
#>
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [string]$View = '',
    [string]$Temoin = '',
    [Parameter(Mandatory = $true)][string]$Out,
    [string]$SiteSource = ''
)

$ErrorActionPreference = 'Stop'
$script:Fail = 0
$script:Pass = 0
$script:Played = 0
trap {
    ''
    'ARRET INATTENDU (1) : ' + $_.Exception.GetType().Name + ' : ' + $_.Exception.Message
    '   ligne ' + $_.InvocationInfo.ScriptLineNumber + ' | ' + ($_.InvocationInfo.Line.Trim() -replace '\s+', ' ')
    '=> rien n a ete ecrit hors de ' + $Out
    exit 1
}

function Check([string]$name, [bool]$ok, [string]$detail) {
    if ($ok) { $script:Pass++; '   OK    ' + $name + $(if ($detail) { ' | ' + $detail } else { '' }) }
    else { $script:Fail++; '   ECHEC ' + $name + $(if ($detail) { ' | ' + $detail } else { '' }) }
}
function Sha256([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Write-NoBom([string]$path, [string]$text) {
    $folder = Split-Path $path
    if (-not (Test-Path -LiteralPath $folder)) { New-Item -ItemType Directory -Path $folder -Force | Out-Null }
    [System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))
}
# les octets bruts d un blob, sans passer par du texte (un tube PowerShell recoderait la sortie)
function Read-GitBlob([string]$repo, [string]$spec) {
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = 'git'
    $psi.Arguments = '-C "' + $repo + '" show "' + $spec + '"'
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.CreateNoWindow = $true
    $proc = [System.Diagnostics.Process]::Start($psi)
    $memory = New-Object System.IO.MemoryStream
    $proc.StandardOutput.BaseStream.CopyTo($memory)
    $errText = $proc.StandardError.ReadToEnd()
    $proc.WaitForExit()
    if ($proc.ExitCode -ne 0) { throw ('git show ' + $spec + ' : rc=' + $proc.ExitCode + ' ' + $errText.Trim()) }
    return ,($memory.ToArray())
}

if ($PSVersionTable.PSEdition -ne 'Desktop') { 'REFUSE (2) : edition Desktop (Windows PowerShell 5.1) requise - celle du banc'; exit 2 }
$Root = (Resolve-Path -LiteralPath $Root).ProviderPath.TrimEnd('\')
$Bench = Join-Path $PSScriptRoot '2173-p23-74-rendu-pagination-hors-ligne.ps1'
if (-not (Test-Path -LiteralPath $Bench -PathType Leaf)) { 'REFUSE (2) : banc absent : ' + $Bench; exit 2 }
$Repo = Split-Path (Split-Path $PSScriptRoot)
$RelativeView = 'DNNPlatform/Portals/1/2sxc/News5/shared/_List Paging.cshtml'
if (-not $View) { $View = Join-Path $Repo ($RelativeView -replace '/', '\') }
if (-not (Test-Path -LiteralPath $View -PathType Leaf)) { 'REFUSE (2) : vue sous test absente : ' + $View; exit 2 }
$View = (Resolve-Path -LiteralPath $View).ProviderPath
$Fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$Out = [System.IO.Path]::GetFullPath($Out).TrimEnd('\')
if (-not $Out -or $Out.Length -le 3) { 'REFUSE (2) : -Out doit etre un dossier, pas une racine de volume : ' + $Out; exit 2 }
if (Test-Path -LiteralPath $Out) { 'REFUSE (2) : le dossier de sortie existe deja (aucun nettoyage automatique) : ' + $Out; exit 2 }
if ($Out -match '[^A-Za-z0-9_.:\\ -]') { 'REFUSE (2) : -Out porte un caractere non ASCII'; exit 2 }
foreach ($forbidden in @($Root, $Fx, $env:WINDIR)) {
    if ($Out -ieq $forbidden -or $Out.StartsWith($forbidden + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
        'REFUSE (2) : -Out est dans un dossier qui ne doit pas recevoir d ecriture : ' + $forbidden
        exit 2
    }
}

$WitnessCommit = '09c6e126'
$WitnessLF = '8a1414fc6e0bd4f5049fcbdb64b7e3c79cd5b33d76635aab13551cd621d563ef'
$WitnessCrlf = 'd431476a9cad76ed5781a7dc8a6d38b32ba15c2acae08de982cd8d8825d59964'
# les liens du pager sur la preprod le 06/12/2026 (lecture seule, avant correctif), recopies des lignes
# du temoin HTTP (run de 05:05Z) : /actus, 12 articles, 10 par page ; ordre du document (precedent,
# numeros, suivant). Le banc, lui, imprime les liens tries : la comparaison S0 trie les deux colonnes,
# la comparaison S1 lit l ordre du document dans le HTML que le banc a rendu.
$Served = @(
    @{ Page = 1; Count = 2; Links = '0,1,2,2' },
    @{ Page = 2; Count = 2; Links = '1,1,2,3' },
    @{ Page = 3; Count = 2; Links = '2,1,2,4' },
    @{ Page = 999999; Count = 2; Links = '999998,1,2,1000000' }
)
# un mutant = une modification visee, le verdict qui doit le voir, le cas ou il doit le voir
$Mutants = @(
    @{ Name = 'suivant-sans-garde'; Old = '@if (hasNext) {'; New = '@if (true) {'; Verdict = 'liens'; Page = 2; Count = 2 },
    @{ Name = 'suivant-trop-large'; Old = 'bool hasNext = shown < pageCount;'; New = 'bool hasNext = shown <= pageCount;'; Verdict = 'liens'; Page = 2; Count = 2 },
    @{ Name = 'page-reelle-sans-suivant'; Old = 'bool hasNext = shown < pageCount;'; New = 'bool hasNext = shown < pageCount - 1;'; Verdict = 'liens'; Page = 1; Count = 2 },
    @{ Name = 'precedent-sans-garde'; Old = '@if (hasPrevious) {'; New = '@if (true) {'; Verdict = 'liens'; Page = 1; Count = 2 },
    @{ Name = 'precedent-trop-large'; Old = 'bool hasPrevious = shown > 1;'; New = 'bool hasPrevious = shown >= 1;'; Verdict = 'liens'; Page = 1; Count = 2 },
    @{ Name = 'page-reelle-sans-precedent'; Old = 'bool hasPrevious = shown > 1;'; New = 'bool hasPrevious = shown > 2;'; Verdict = 'liens'; Page = 2; Count = 2 },
    @{ Name = 'au-dela-muet'; Old = 'if (beyondLast) {'; New = 'if (false) {'; Verdict = 'au-dela-404'; Page = 3; Count = 2 },
    @{ Name = 'au-dela-decale'; Old = '&& pageNumber > 1;'; New = '&& pageNumber > 2;'; Verdict = 'au-dela-404'; Page = 2; Count = 1 },
    @{ Name = 'derniere-page-en-404'; Old = 'pageNumber > pageCount &&'; New = 'pageNumber >= pageCount &&'; Verdict = 'pages-reelles-200'; Page = 2; Count = 2 },
    @{ Name = 'page-montree-fausse'; Old = 'int shown = beyondLast ? pageCount : pageNumber;'; New = 'int shown = pageNumber;'; Verdict = 'liens'; Page = 4; Count = 2 },
    @{ Name = 'numero-en-trop'; Old = 'i <= pages.PageCount; i++'; New = 'i <= pages.PageCount + 1; i++'; Verdict = 'liens'; Page = 1; Count = 2; Also = 'actif' },
    @{ Name = 'actif-egare'; Old = '@(i == pageNumber ? "active" : "")'; New = '@(i <= pageNumber ? "active" : "")'; Verdict = 'actif'; Page = 2; Count = 7 }
)

$powershell = Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
$utf8 = New-Object System.Text.UTF8Encoding($false)
'horloge ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion
'webroot (lecture seule) : ' + $Root
'vue sous test : ' + $View + ' | sha256-16 ' + (Sha256 $View).Substring(0, 16)
'banc : ' + $Bench + ' | sha256-16 ' + (Sha256 $Bench).Substring(0, 16)
'mutants declares : ' + $Mutants.Count

# ---------------------------------------------------------------- le temoin : la vue d origine, identifiee par son empreinte
$blob = $null
if ($Temoin) {
    if (-not (Test-Path -LiteralPath $Temoin -PathType Leaf)) { 'REFUSE (2) : temoin absent : ' + $Temoin; exit 2 }
    $blob = [System.IO.File]::ReadAllBytes((Resolve-Path -LiteralPath $Temoin).ProviderPath)
} else {
    try { $blob = Read-GitBlob $Repo ($WitnessCommit + ':' + $RelativeView) }
    catch { 'REFUSE (2) : le temoin n a pas pu etre extrait du depot (' + $_.Exception.Message + ') - passer -Temoin <fichier>'; exit 2 }
}
New-Item -ItemType Directory -Path $Out -Force | Out-Null
$witnessText = ($utf8.GetString($blob)) -replace "`r`n", "`n"
$lfPath = Join-Path $Out 'temoin\blob-lf.cshtml'
Write-NoBom $lfPath $witnessText
$lfHash = Sha256 $lfPath
if ($lfHash -ne $WitnessLF) {
    'REFUSE (2) : le temoin n est pas la vue d origine (blob ' + $WitnessCommit + ') : sha256 lu ' + $lfHash
    exit 2
}
$WitnessPath = Join-Path $Out 'temoin\_List Paging.cshtml'
Write-NoBom $WitnessPath ($witnessText -replace "`n", "`r`n")
$crlfHash = Sha256 $WitnessPath
'temoin : blob ' + $WitnessCommit + ' | LF sha256 ' + $lfHash + ' | CRLF (forme servie) sha256 ' + $crlfHash

# ---------------------------------------------------------------- un jeu = le banc sur une vue, dans son dossier
function Invoke-BenchPlay([string]$label, [string]$viewPath) {
    $script:Played++
    $dir = Join-Path $Out ('banc-' + $label)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    $lines = & $powershell -NoProfile -ExecutionPolicy Bypass -File $Bench -Root $Root -View $viewPath -Out $dir 2>&1 | ForEach-Object { "$_" }
    $rc = $LASTEXITCODE
    $ErrorActionPreference = $previous
    $verdicts = @()
    $links = @{}
    $order = @{}
    $file = Join-Path $dir 'rendu.txt'
    if (Test-Path -LiteralPath $file) {
        # le HTML de chaque cas, tel que le banc l a rendu : les liens y sont lus dans l ordre du document
        $caseKey = ''
        $inHtml = $false
        $html = New-Object System.Text.StringBuilder
        foreach ($line in [System.IO.File]::ReadAllLines($file)) {
            if ($line -like 'CASE *') {
                if ($caseKey) { $order[$caseKey] = Get-HrefOrder ($html.ToString()) }
                $parts = $line.Split(' ')
                $caseKey = $parts[1] + '/' + $parts[2]
                $html = New-Object System.Text.StringBuilder
            } elseif ($line -eq 'HTML<<') { $inHtml = $true
            } elseif ($line -eq 'HTML>>') { $inHtml = $false
            } elseif ($inHtml) { [void]$html.AppendLine($line) }
        }
        if ($caseKey) { $order[$caseKey] = Get-HrefOrder ($html.ToString()) }
    }
    $file = Join-Path $dir 'verdicts.txt'
    if (Test-Path -LiteralPath $file) {
        $verdicts = @(Get-Content -LiteralPath $file | ForEach-Object {
            $parts = $_.Split(' ')
            $names = @()
            if ($parts.Count -gt 4) { $names = @($parts[4].Split(',')) }
            [pscustomobject]@{ Page = [int]$parts[0]; Count = [int]$parts[1]; Status = [int]$parts[2]; Names = $names }
        })
    }
    foreach ($line in @($lines)) {
        $m = [regex]::Match($line, '^page (\d+)/(\d+) : statut (\d+), liens \[([^\]]*)\]')
        if ($m.Success) { $links[$m.Groups[1].Value + '/' + $m.Groups[2].Value] = $m.Groups[4].Value }
    }
    [pscustomobject]@{ Label = $label; Rc = $rc; Lines = @($lines); Verdicts = $verdicts; Links = $links; Order = $order }
}
# les numeros de page des liens du pager rendu, dans l ordre du document
function Get-HrefOrder([string]$html) {
    (@([regex]::Matches($html, 'href="[^"]*\?page=(\d+)"') | ForEach-Object { $_.Groups[1].Value }) -join ',')
}
function Get-VerdictNames($play) { @($play.Verdicts | ForEach-Object { $_.Names } | Sort-Object -Unique) }
function Get-VerdictCase($play, [int]$page, [int]$count) { @($play.Verdicts | Where-Object { $_.Page -eq $page -and $_.Count -eq $count }) }
function Get-CaseVerdicts($play, [int]$page, [int]$count) { $c = Get-VerdictCase $play $page $count; if ($c.Count) { return @($c[0].Names) } else { return @() } }
# le C# genere, reduit au code : sans en-tete, imports, propriete ApplicationInstance du site,
# chemin des #line, nom de classe, ni lignes blanches
function Get-NormalisedCode([string]$path) {
    $t = [System.IO.File]::ReadAllText($path) -replace "`r`n", "`n"
    $t = $t.Substring($t.IndexOf('namespace ASP {'))
    $t = [regex]::Replace($t, '(?m)^[ \t]*using [\w.]+;\n', '')
    $t = [regex]::Replace($t, 'protected ASP\.global_asax ApplicationInstance \{\n.*?\n        \}\n', '', [System.Text.RegularExpressions.RegexOptions]::Singleline)
    $t = [regex]::Replace($t, '#line (\d+) "[^"]*"', '#line $1')
    $t = $t.Replace('_Page_Portals_1_2sxc_News5_shared__List_Paging_cshtml', 'CLASSE').Replace('BenchView', 'CLASSE')
    return @($t.Split("`n") | ForEach-Object { $_.TrimEnd() } | Where-Object { $_.Trim() })
}

# ---------------------------------------------------------------- TEMOIN : le banc rougit-il sur la vue d origine ?
''
'== TEMOIN : la vue d origine (avant correctif)'
$red = Invoke-BenchPlay 'temoin' $WitnessPath
Check 'T0 le temoin a joue jusqu au verdict (rc 1 attendu, 2 = refus du banc)' ($red.Rc -eq 1) ('rc=' + $red.Rc + ' | cas rendus ' + $red.Verdicts.Count)
Check 'T1 temoin rouge sur liens a la page 2/2 : un lien suivant vers la page 3' ((Get-CaseVerdicts $red 2 2) -contains 'liens') ('liens rendus [' + $red.Links['2/2'] + ']')
Check 'T2 temoin rouge sur au-dela-404 a la page 3/2 : statut 200' ((Get-CaseVerdicts $red 3 2) -contains 'au-dela-404') ('liens rendus [' + $red.Links['3/2'] + ']')
Check 'T3 temoin : le dossier de la vue d origine porte l empreinte servie' ($crlfHash -eq $WitnessCrlf) ('sha256 ' + $crlfHash)

# ---------------------------------------------------------------- SERVI : le temoin rend-il ce que le site servait ?
''
'== SERVI : le temoin contre la mesure de la preprod du 06/12/2026 (avant correctif)'
foreach ($s in $Served) {
    $key = '' + $s.Page + '/' + $s.Count
    $sorted = (@($s.Links -split ',' | ForEach-Object { [int]$_ } | Sort-Object) -join ',')
    Check ('S0 /actus?page=' + $s.Page + ' : memes liens (tries) : servis [' + $sorted + '] = rendus par le temoin [' + $red.Links[$key] + ']') ($red.Links[$key] -ceq $sorted) ''
    Check ('S1 /actus?page=' + $s.Page + ' : meme ordre du document : servis [' + $s.Links + '] = rendus par le temoin [' + $red.Order[$key] + ']') ($red.Order[$key] -ceq $s.Links) ''
}
# S1 ne repete pas S0 : a la page 3 l ordre du document (le precedent d abord) differe de la liste triee
Check 'S2 la lecture en ordre du document differe de la liste triee (page 3 : [2,1,2,4] contre [1,2,2,4])' (($red.Order['3/2'] -ceq '2,1,2,4') -and ($red.Links['3/2'] -ceq '1,2,2,4')) ('lu [' + $red.Order['3/2'] + '] | trie [' + $red.Links['3/2'] + ']')

# ---------------------------------------------------------------- SAIN : la vue corrigee, par le chemin d ecriture d un mutant
''
'== SAIN : la vue corrigee'
$text = [System.IO.File]::ReadAllText($View)
$greenPath = Join-Path $Out 'sain\_List Paging.cshtml'
Write-NoBom $greenPath $text
$green = Invoke-BenchPlay 'sain' $greenPath
$okCases = @($green.Verdicts | Where-Object { $_.Names.Count -eq 0 })
Check 'V0 la vue corrigee a joue jusqu au verdict (rc 0 attendu, 2 = refus du banc)' ($green.Rc -eq 0) ('rc=' + $green.Rc)
Check 'V1 vue corrigee verte : chaque cas rendu est conforme' ($green.Verdicts.Count -ge 1 -and $okCases.Count -eq $green.Verdicts.Count) ('' + $okCases.Count + ' cas OK sur ' + $green.Verdicts.Count)
Check 'V2 vue corrigee : aucun verdict ne rougit' (@(Get-VerdictNames $green).Count -eq 0) ('verdicts rouges [' + (@(Get-VerdictNames $green) -join ',') + ']')
Check 'V3 la copie ecrite par l autotest est la vue sous test (controle du chemin d ecriture)' ((Sha256 $greenPath) -eq (Sha256 $View)) ('sha256-16 ' + (Sha256 $greenPath).Substring(0, 16))

# ---------------------------------------------------------------- MUTANTS : chaque verdict voit-il son mutant ?
''
'== MUTANTS : ' + $Mutants.Count + ' modifications visees'
$teeth = @{}
foreach ($m in $Mutants) {
    $found = ([regex]::Matches($text, [regex]::Escape($m.Old))).Count
    if ($found -ne 1) {
        Check ('M ' + $m.Name + ' : le motif a modifier est present une fois') $false ('present ' + $found + ' fois - la vue a change, le mutant est a recibler')
        continue
    }
    $mutantPath = Join-Path $Out ('mutants\' + $m.Name + '\_List Paging.cshtml')
    Write-NoBom $mutantPath ($text.Replace($m.Old, $m.New))
    $play = Invoke-BenchPlay $m.Name $mutantPath
    $names = @(Get-VerdictNames $play)
    $caseNames = @(Get-CaseVerdicts $play $m.Page $m.Count)
    Check ('M ' + $m.Name + ' : le banc rougit (rc 1 attendu)') ($play.Rc -eq 1) ('rc=' + $play.Rc + ' | cas rouges ' + @($play.Verdicts | Where-Object { $_.Names.Count -gt 0 }).Count + ' sur ' + $play.Verdicts.Count)
    Check ('M ' + $m.Name + ' : le cas vise rouge (' + $m.Page + '/' + $m.Count + ', ' + $m.Verdict + ')') ($caseNames -contains $m.Verdict) ('cas [' + ($caseNames -join ',') + '], liens [' + $play.Links['' + $m.Page + '/' + $m.Count] + ']')
    # les verdicts rouges sont le verdict vise, et les voisins declares seulement (numero-en-trop : le
    # numero de trop porte la marque active sur la page au-dela dont c est le numero - vu par actif aussi)
    $also = @()
    if ($m.Also) { $also = @($m.Also) }
    $expected = @(@($m.Verdict) + $also | Sort-Object -Unique)
    Check ('M ' + $m.Name + ' : verdicts rouges = le vise et ses voisins declares') (($names -join ',') -ceq ($expected -join ',')) ('rouges [' + ($names -join ',') + '], attendus [' + ($expected -join ',') + ']')
    if ($names.Count -eq 1) { $teeth[$names[0]] = $m.Name }
}
# chaque verdict doit avoir ses propres dents : au moins un mutant que LUI seul voit
foreach ($verdict in 'liens', 'pages-reelles-200', 'au-dela-404', 'actif') {
    Check ('D ' + $verdict + ' : au moins un mutant que ce verdict seul voit') ($teeth.ContainsKey($verdict)) ('vu seul par ' + $teeth[$verdict])
}

# ---------------------------------------------------------------- SITE (facultatif) : le banc genere-t-il le code que le site a compile ?
''
if (-not $SiteSource) {
    '== SITE : NON MESURE (facultatif) : passer -SiteSource <App_Web_*.cs du cache ASP.NET> pour confronter le banc a la source compilee par le site'
}
else {
    if (-not (Test-Path -LiteralPath $SiteSource -PathType Leaf)) { 'REFUSE (2) : source du site absente : ' + $SiteSource; exit 2 }
    $siteText = [System.IO.File]::ReadAllText($SiteSource)
    $pragma = [regex]::Match($siteText, '(?m)^#pragma checksum "[^"]+" "[^"]+" "([0-9A-Fa-f]{64})"')
    if (-not $pragma.Success) { 'REFUSE (2) : pas de pragma checksum (une source generee par le site est attendue) : ' + $SiteSource; exit 2 }
    $siteHash = $pragma.Groups[1].Value.ToLowerInvariant()
    $greenHash = Sha256 $greenPath
    # les octets dont le site a genere sa source disent a quel jeu la confronter
    if ($siteHash -eq $crlfHash) { $twin = 'temoin' }
    elseif ($siteHash -eq $greenHash) { $twin = 'sain' }
    else {
        'REFUSE (2) : la source du site ne vient ni de la vue d origine (' + $crlfHash + ') ni de la vue sous test (' + $greenHash + ') : aucun jeu a confronter'
        exit 2
    }
    $siteCode = Get-NormalisedCode $SiteSource
    '== SITE : ' + $SiteSource
    '   source generee par le site depuis les octets sha256 ' + $siteHash + ' : jeu des memes octets = ' + $twin
    foreach ($label in 'temoin', 'sain') {
        $code = Get-NormalisedCode (Join-Path $Out ('banc-' + $label + '\src\view.generated.cs'))
        $identical = (($siteCode -join "`n") -ceq ($code -join "`n"))
        $wanted = ($label -eq $twin)
        Check ('X1 source du site contre le C# genere pour le jeu ' + $label + ' : ' + $(if ($wanted) { 'identique attendu' } else { 'different attendu' })) ($identical -eq $wanted) ('' + $siteCode.Count + ' lignes cote site, ' + $code.Count + ' cote banc, ' + $(if ($identical) { 'identiques' } else { 'differentes' }))
    }
}

''
'== resume =='
'   jeux joues : ' + $script:Played + ' | controles passes : ' + $script:Pass + ' | echecs : ' + $script:Fail
if ($script:Fail -gt 0) { 'ECHEC : le banc de rendu ne tient pas ses promesses sur cette vue'; exit 1 }
'OK : le banc rougit sur la vue d origine, la vue corrigee est verte, les ' + $Mutants.Count + ' mutants sont tues'
exit 0
