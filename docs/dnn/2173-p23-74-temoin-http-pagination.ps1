<#
.SYNOPSIS
  #2173 P23-74 - temoin HTTP de la pagination finie : GET seuls sur les listes paginees du site.

.DESCRIPTION
  Pour chaque liste jouee : lit la page 1, y lit N (le plus grand numero du pager), puis les pages
  2 a N, N+1 et 999999. Dit, URL par URL, ce qui est servi : statut, nombre d articles, numero
  marque actif, liens du pager (ordre du document). Puis un verdict par regle :

    R1  les pages 1 a N repondent 200 ;
    R2  la page 1 ne porte pas de lien vers page=0 ;
    R3  la page N ne porte pas de lien suivant ;
    R4  les pages au-dela de N repondent 404 ;
    R5  au-dela de N, tous les liens du pager menent a une page reelle (1 a N).

  Une liste sans pager est lue comme une liste d une page (N = 1) : les pages 2 et au-dela sont
  alors jouees, et les regles sur les liens n ont rien a lire.

  Lecture seule : des GET, aucune ecriture, aucune redirection suivie. Sortie : 0 si toutes les
  regles passent sur toutes les listes, 1 sinon, 2 en refus.

  MESURE du 06/12/2026 sur la preprod (https://dnn.argumentum.myia.io), AVANT la pose de la
  correction : les 16 listes par defaut repondent 200 avec 10 articles, le meme pager sur la page 1
  [0, 1, 2, 2] ; /actus?page=2 : [1, 1, 2, 3] ; /actus?page=3 : 200, 0 article, [2, 1, 2, 4] ;
  /actus?page=999999 : 200, [999998, 1, 2, 1000000]. R1 passe, R2 a R5 echouent : c est le
  temoin rouge attendu. Vert seulement APRES la pose - et il reste a le mesurer.

  CE QUE CE TEMOIN NE PROUVE PAS : qu un moteur de recherche ne gardera pas les anciennes URL vides
  dans son index ; ni la cause (la vue partagee de News5) - il lit ce qui est servi, pas le code.

.PARAMETER BaseUrl
  Racine du site, http(s) obligatoire. Defaut : la preprod.
.PARAMETER ListPath
  Chemins des listes a jouer (racine comprise). Defaut : accueil et Actus, 8 langues.
.PARAMETER UserAgent
  User-Agent envoye. Defaut : un Chrome de bureau (le site peut servir autre chose a un robot).
.PARAMETER Marker
  Ce qui compte un article dans la vue de liste. Defaut : le titre de la liste News5.
.PARAMETER Far
  Page lointaine jouee en plus de N+1. Defaut : 999999.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2173-p23-74-temoin-http-pagination.ps1
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2173-p23-74-temoin-http-pagination.ps1 -ListPath /actus
#>
param(
    [string]$BaseUrl = 'https://dnn.argumentum.myia.io',
    [string[]]$ListPath = @('/', '/actus', '/en', '/en/Actus', '/ru', '/ru/Actus', '/pt', '/pt/Actus',
        '/es', '/es/Actus', '/ar', '/ar/Actus', '/fa', '/fa/Actus', '/zh', '/zh/Actus'),
    [string]$UserAgent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    [string]$Marker = "<h2 class='app-news5-list'",
    [int]$Far = 999999
)
$ErrorActionPreference = 'Stop'
$script:Fail = 0
$script:Pass = 0
$script:BadLists = 0
trap {
    ''
    'ARRET INATTENDU (1) : ' + $_.Exception.GetType().Name + ' : ' + $_.Exception.Message
    '   ligne ' + $_.InvocationInfo.ScriptLineNumber + ' | ' + ($_.InvocationInfo.Line.Trim() -replace '\s+', ' ')
    '=> rien n a ete ecrit : ce temoin n ecrit nulle part'
    exit 1
}
function Check([string]$name, [bool]$ok, [string]$detail) {
    if ($ok) { $script:Pass++; '   OK    ' + $name + $(if ($detail) { ' | ' + $detail } else { '' }) }
    else { $script:Fail++; '   ECHEC ' + $name + $(if ($detail) { ' | ' + $detail } else { '' }) }
}
# un GET, sans suivre les redirections : le statut lu est celui de l URL demandee
function Get-Page([string]$url) {
    $request = [System.Net.HttpWebRequest]::Create($url)
    $request.Method = 'GET'
    $request.ProtocolVersion = [System.Net.HttpVersion]::Version11
    $request.UserAgent = $UserAgent
    $request.AllowAutoRedirect = $false
    $request.Timeout = 60000
    $request.ReadWriteTimeout = 60000
    $response = $null
    try { $response = $request.GetResponse() }
    catch [System.Net.WebException] {
        if (-not $_.Exception.Response) { throw }
        $response = $_.Exception.Response
    }
    try {
        $status = [int]$response.StatusCode
        $reader = New-Object System.IO.StreamReader($response.GetResponseStream(), [System.Text.Encoding]::UTF8)
        $html = $reader.ReadToEnd()
        $reader.Close()
    }
    finally { $response.Close() }
    $pager = [regex]::Match($html, '(?s)<ul class="pagination[^"]*">(.*?)</ul>')
    return [pscustomobject]@{
        Status = $status
        Articles = ([regex]::Matches($html, [regex]::Escape($Marker))).Count
        Links = @([regex]::Matches($pager.Groups[1].Value, '[?&]page=(-?\d+)') | ForEach-Object { [int]$_.Groups[1].Value })
        Active = @([regex]::Matches($pager.Groups[1].Value, 'page-item active[^>]*>\s*<a[^>]*[?&]page=(-?\d+)') | ForEach-Object { [int]$_.Groups[1].Value })
    }
}
function Join-Url([string]$path, [int]$number) {
    $BaseUrl.TrimEnd('/') + $path + $(if ($path.Contains('?')) { '&' } else { '?' }) + 'page=' + $number
}

if ($BaseUrl -notmatch '^https?://') { 'REFUSE (2) : -BaseUrl doit commencer par http:// ou https:// : ' + $BaseUrl; exit 2 }
foreach ($path in $ListPath) {
    if ($path -notmatch '^/') { 'REFUSE (2) : -ListPath attend des chemins a partir de la racine : ' + $path; exit 2 }
}
[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.SecurityProtocolType]::Tls12

'horloge ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion
'site : ' + $BaseUrl + ' | listes : ' + $ListPath.Count + ' | GET seuls, aucune redirection suivie, aucune ecriture'
foreach ($path in $ListPath) {
    ''
    '== ' + $path
    $first = Get-Page (Join-Url $path 1)
    $max = 1
    if ($first.Links.Count) { $max = [int]($first.Links | Measure-Object -Maximum).Maximum }
    $pages = @{ 1 = $first }
    if ($max -ge 2) { foreach ($number in 2..$max) { $pages[$number] = Get-Page (Join-Url $path $number) } }
    $beyond = @(($max + 1), $Far)
    foreach ($number in $beyond) { $pages[$number] = Get-Page (Join-Url $path $number) }
    foreach ($number in (@(1..$max) + $beyond)) {
        $page = $pages[$number]
        '   GET ' + $path + '?page=' + $number + ' : ' + $page.Status + ' | articles ' + $page.Articles + ' | actif ' + $(if ($page.Active.Count) { $page.Active -join ',' } else { '-' }) + ' | liens [' + ($page.Links -join ', ') + ']'
    }
    $last = $pages[$max]
    $failuresBefore = $script:Fail
    $firstBad = @(1..$max | Where-Object { $pages[$_].Status -ne 200 })
    Check ('R1 ' + $path + ' : les pages 1 a ' + $max + ' repondent 200') ($firstBad.Count -eq 0) ('statuts [' + ((1..$max | ForEach-Object { $pages[$_].Status }) -join ', ') + ']')
    $toZero = @($first.Links | Where-Object { $_ -lt 1 })
    Check ('R2 ' + $path + ' : la page 1 ne porte pas de lien vers page=0') ($toZero.Count -eq 0) ('liens [' + ($first.Links -join ', ') + ']')
    $after = @($last.Links | Where-Object { $_ -gt $max })
    Check ('R3 ' + $path + ' : la page ' + $max + ' ne porte pas de lien suivant') ($after.Count -eq 0) ('liens [' + ($last.Links -join ', ') + ']')
    $not404 = @($beyond | Where-Object { $pages[$_].Status -ne 404 })
    Check ('R4 ' + $path + ' : les pages au-dela de ' + $max + ' repondent 404') ($not404.Count -eq 0) ('statuts ' + ((@($beyond) | ForEach-Object { '' + $_ + '=' + $pages[$_].Status }) -join ' '))
    $stray = @($beyond | ForEach-Object { $pages[$_].Links } | Where-Object { $_ -lt 1 -or $_ -gt $max })
    Check ('R5 ' + $path + ' : au-dela de ' + $max + ', les liens du pager menent a une page reelle') ($stray.Count -eq 0) ('liens de la page ' + ($max + 1) + ' [' + ($pages[$max + 1].Links -join ', ') + ']')
    '   page ' + ($max + 1) + ' : ' + $(if ($pages[$max + 1].Links.Count) { 'le pager y est rendu (page du site)' } else { 'aucun pager dans le corps' })
    if ($script:Fail -gt $failuresBefore) { $script:BadLists++ }
}
''
'== resume =='
'   listes jouees : ' + $ListPath.Count + ' | en echec : ' + $script:BadLists + ' | controles passes : ' + $script:Pass + ' | echecs : ' + $script:Fail
if ($script:Fail -gt 0) { 'ECHEC : la pagination finie n est pas servie sur ' + $script:BadLists + ' liste(s) sur ' + $ListPath.Count + ' jouee(s) - voir les lignes ECHEC ci-dessus'; exit 1 }
'OK : la pagination finie est servie sur toutes les listes jouees'
exit 0
