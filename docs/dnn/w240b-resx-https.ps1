<#
.SYNOPSIS
  #2173 - W2-40 (b) : substitution en octets de l URL cnil dans les .resx servis (App_GlobalResources).

.DESCRIPTION
  Feu vert d'ai-01 (#2173, commentaire c.7378251852 du 03/12/2026), volet (b), condition 1 :
    - avant : exactement 1 occurrence de "http://www.cnil.fr/index.php?id=301" et 0 en "https" ;
    - apres : 0 et 1 ; taille +1 octet ; prefixe et suffixe identiques ; BOM et fins de ligne conserves.
  Un fichier qui ne repond pas a cette forme n est PAS touche : il est refuse et rapporte.

  Le script est A BLANC par defaut : il n ecrit rien, il sort avec le plan (taille et empreinte avant/apres
  pour chaque fichier). -Apply exige -BackupDir : dossier de sauvegarde HORS de l arbre servi et sur le meme
  volume (le fichier temporaire contient l integralite du fichier servi ; il ne doit jamais entrer dans
  l arbre servi).

  Ordre de -Apply (geste unique : les 8 fichiers sont poses l un apres l autre dans la meme execution) :
    1. analyse des 8 fichiers (meme controle qu a blanc) ; un fichier non conforme = refus, AUCUNE ecriture ;
    2. sauvegarde des 8 fichiers + de leurs descripteurs + retour arriere ecrit, relu et compile ;
    3. pose des 8 fichiers l un apres l autre (remplacement atomique + descripteur de securite remis) ;
    4. controle final ; en cas d echec, retour arriere des fichiers deja poses.

  Les droits ne sont jamais perdus : le remplacement atomique passe par le module partage
  2398-acl-preserve.ps1 (ce module documente la mesure qui justifie la restauration du descripteur).

  Effet de bord attendu : toucher App_GlobalResources redemarre le domaine d application (pas d iisreset).

  Deux faits mesures le 04/12/2026 sur le lot servi (geste de nuit, 05:58 locale, W2-40 (b)) :
    - le redemarrage du domaine d application est concurrent du lot : IIS tient ouvert le fichier
      suivant pendant que l application se relance, et le remplacement atomique leve
      "Unable to remove the file to be replaced" (5e fichier). Le lot s arrete (exit 1) et le trap
      remet les fichiers deja poses ; aucun second essai n est arme sans la decision d ai-01 sur
      W2-40 (b) a/b/c ;
    - les deux etats du geste ne portent qu UNE variable : $script:Poses (ce que le trap remet).
      Un $poses distinct n existe pas en PowerShell (meme variable, insensible a la casse) : un
      $poses = @() apres la sauvegarde reinitialisait l etat des poses et le trap comptait alors
      les 8 analyses avec les poses (compte faux, 4 + 1). Le script n en tient qu une.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [string]$BackupDir,
    [switch]$Apply
)

$ErrorActionPreference = 'Stop'
# Tout arret inattendu finit ici : jamais de trace d pile sans verdict. Apres la premiere pose,
# les fichiers deja poses (et celui en cours) sont remis a leur etat d avant le geste.
$script:Poses = @()
$script:Encours = ''
$script:Lot = ''
$script:Tmp = ''

$cible = 'http://www.cnil.fr/index.php?id=301'
$remplace = 'https://www.cnil.fr/index.php?id=301'
$nbAttendus = 8
$motif = 'GlobalResources*.resx'

$aclModule = Join-Path $PSScriptRoot '2398-acl-preserve.ps1'
if (-not (Test-Path -LiteralPath $aclModule -PathType Leaf)) {
    'REFUS : module de descripteur absent : 2398-acl-preserve.ps1 (a copier avec ce script) : ' + $aclModule
    exit 2
}
. $aclModule

function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }
function Sha-Octets([byte[]]$b) {
    $h = [System.Security.Cryptography.SHA256]::Create()
    try { ([System.BitConverter]::ToString($h.ComputeHash($b)) -replace '-', '').ToLowerInvariant() } finally { $h.Dispose() }
}
function Refuse([string]$msg, [int]$code) { 'REFUS : ' + $msg; exit $code }

function Position-Octets([byte[]]$h, [byte[]]$n, [int]$depart = 0) {
    for ($i = $depart; $i -le $h.Length - $n.Length; $i++) {
        $ok = $true
        for ($j = 0; $j -lt $n.Length; $j++) { if ($h[$i + $j] -ne $n[$j]) { $ok = $false; break } }
        if ($ok) { return $i }
    }
    return -1
}
function Compte-Octets([byte[]]$h, [byte[]]$n) {
    $c = 0; $i = 0
    while ($true) {
        $i = Position-Octets $h $n $i
        if ($i -lt 0) { break }
        $c++; $i += $n.Length
    }
    return $c
}
function Compte-CR-LF([byte[]]$b) {
    $cr = 0; $lf = 0
    foreach ($x in $b) { if ($x -eq 13) { $cr++ } elseif ($x -eq 10) { $lf++ } }
    return @($cr, $lf)
}
function Est-Bom([byte[]]$b) { return ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF) }

function Analyser([string]$path) {
    $b = [System.IO.File]::ReadAllBytes($path)
    $cb = [System.Text.Encoding]::ASCII.GetBytes($cible)
    $rb = [System.Text.Encoding]::ASCII.GetBytes($remplace)
    $nC = Compte-Octets $b $cb
    $nR = Compte-Octets $b $rb
    $cfl = Compte-CR-LF $b
    $o = [ordered]@{
        Path = $path; Nom = (Split-Path -Leaf $path); Octets = $b.Length; Sha = (Sha $path)
        NCible = $nC; NHttps = $nR; Eligible = $false; Raison = ''
        Offset = -1; TailleApres = 0; ShaApres = ''; Prefix = 0; Suffix = 0
        Bom = (Est-Bom $b); CR = $cfl[0]; LF = $cfl[1]; NewBytes = $null
    }
    if ($nC -ne 1 -or $nR -ne 0) {
        $o.Raison = "occurrence(s) de la cible = $nC (attendu 1), occurrence(s) https = $nR (attendu 0)"
        return [pscustomobject]$o
    }
    $pos = Position-Octets $b $cb
    $pre = $pos
    $suf = $b.Length - $pos - $cb.Length
    $new = New-Object byte[] ($b.Length + $rb.Length - $cb.Length)
    [Array]::Copy($b, 0, $new, 0, $pre)
    [Array]::Copy($rb, 0, $new, $pre, $rb.Length)
    [Array]::Copy($b, $pos + $cb.Length, $new, $pre + $rb.Length, $suf)
    for ($i = 0; $i -lt $pre; $i++) { if ($new[$i] -ne $b[$i]) { $o.Raison = 'prefixe different'; return [pscustomobject]$o } }
    for ($i = 0; $i -lt $suf; $i++) { if ($new[$pre + $rb.Length + $i] -ne $b[$pre + $cb.Length + $i]) { $o.Raison = 'suffixe different'; return [pscustomobject]$o } }
    $ncfl = Compte-CR-LF $new
    if ((Est-Bom $new) -ne (Est-Bom $b)) { $o.Raison = 'BOM non conserve'; return [pscustomobject]$o }
    if ($ncfl[0] -ne $cfl[0] -or $ncfl[1] -ne $cfl[1]) { $o.Raison = 'fins de ligne changees'; return [pscustomobject]$o }
    if ((Compte-Octets $new $cb) -ne 0 -or (Compte-Octets $new $rb) -ne 1) { $o.Raison = 'la substitution ne donne pas la forme attendue'; return [pscustomobject]$o }
    $o.Eligible = $true
    $o.Offset = $pos; $o.Prefix = $pre; $o.Suffix = $suf
    $o.TailleApres = $new.Length; $o.ShaApres = (Sha-Octets $new); $o.NewBytes = $new
    return [pscustomobject]$o
}

function Restaurer([string[]]$noms, [string]$lot, [string]$serveur) {
    foreach ($n in $noms) {
        $bak = Join-Path $lot ($n + '.bak')
        $dest = Join-Path $serveur $n
        try {
            Copy-Item -LiteralPath $bak -Destination $dest -Force
            $sddl = [System.IO.File]::ReadAllText((Join-Path $lot ($n + '.acl.sddl'))).Trim()
            $acl = Get-Acl -LiteralPath $dest
            if ($acl.Sddl.Trim() -ne $sddl) { $acl.SetSecurityDescriptorSddlForm($sddl); Set-Acl -LiteralPath $dest -AclObject $acl }
            '   retour arriere : ' + $n + ' | sha ' + (Sha $dest)
        } catch { '   ECHEC du retour arriere sur ' + $n + ' : ' + $_.Exception.Message }
    }
}

trap {
    $err = $_.Exception.GetType().Name + ' : ' + $_.Exception.Message
    if ($script:Tmp -and (Test-Path -LiteralPath $script:Tmp)) { Remove-Item -LiteralPath $script:Tmp -Force -ErrorAction SilentlyContinue }
    ''
    'ARRET INATTENDU (1) : ' + $err
    if (-not $script:Lot) {
        '=> aucune ecriture (l analyse ou la sauvegarde a echoue avant la premiere pose)'
    } else {
        $aRemettre = @(@($script:Poses) + @($script:Encours) | Where-Object { $_ } | Select-Object -Unique)
        if ($aRemettre.Count -eq 0) { '=> aucun fichier pose' }
        else {
            '=> ' + $aRemettre.Count + ' fichier(s) pose(s) ou en cours : retour arriere'
            [array]::Reverse($aRemettre)
            Restaurer $aRemettre $script:Lot $Root
        }
        'sauvegarde conservee : ' + $script:Lot
    }
    exit 1
}

# ---------------------------------------------------------------- analyse
if (-not (Test-Path -LiteralPath $Root -PathType Container)) { Refuse ('racine introuvable : ' + $Root) 2 }
$Root = [System.IO.Path]::GetFullPath($Root)
$files = @(Get-ChildItem -LiteralPath $Root -Filter $motif -File | Sort-Object Name)
if ($files.Count -ne $nbAttendus) { Refuse ("$nbAttendus fichiers $motif attendus, trouve(s) : " + $files.Count + ' dans ' + $Root) 2 }

$analyses = @($files | ForEach-Object { Analyser $_.FullName })
'=== PLAN (aucune ecriture a ce stade) ==='
'racine : ' + $Root
'cible : ' + $cible + '  ->  ' + $remplace
foreach ($a in $analyses) {
    $a.Nom
    '   avant : {0} o | sha256 {1}' -f $a.Octets, $a.Sha
    if ($a.Eligible) {
        '   apres : {0} o | sha256 {1} | +{2} o' -f $a.TailleApres, $a.ShaApres, ($a.TailleApres - $a.Octets)
        '   substitution : offset {0} | prefixe {1} o identique | suffixe {2} o identique | occurrences avant {3} / {4} apres 0 / 1' -f $a.Offset, $a.Prefix, $a.Suffix, $a.NCible, $a.NHttps
        '   BOM {0} | CR {1} | LF {2} (conserves)' -f $a.Bom, $a.CR, $a.LF
    } else {
        '   NON CONFORME : ' + $a.Raison + '  -> fichier non touche'
    }
}
$refuses = @($analyses | Where-Object { -not $_.Eligible })
if ($refuses.Count -gt 0) {
    ''
    'REFUS : ' + $refuses.Count + ' fichier(s) ne repondent pas a la forme exigee (aucune ecriture) : ' + (($refuses | ForEach-Object { $_.Nom }) -join ', ')
    exit 2
}
if (-not $Apply) {
    ''
    'PLAN : ' + $analyses.Count + ' fichiers conformes ; aucune ecriture (mode blanc).'
    'Pour poser : -Apply -BackupDir <dossier hors de l arbre servi, meme volume>.'
    exit 0
}

# ---------------------------------------------------------------- apply : garde-fous
if (-not $BackupDir) { Refuse '-Apply exige -BackupDir (dossier de sauvegarde hors de l arbre servi)' 2 }
$BackupDir = [System.IO.Path]::GetFullPath($BackupDir)
$rootVol = [System.IO.Path]::GetPathRoot($Root)
$bakVol = [System.IO.Path]::GetPathRoot($BackupDir)
if (-not $bakVol -or ($bakVol -ine $rootVol)) { Refuse ('-BackupDir doit etre sur le volume de l arbre servi (' + $rootVol + ') : ' + $bakVol) 2 }
$bakNoSlash = $BackupDir.TrimEnd('\')
if ($bakNoSlash -eq $Root -or $bakNoSlash.StartsWith($Root + '\', [System.StringComparison]::OrdinalIgnoreCase)) { Refuse '-BackupDir est dans l arbre servi' 2 }
# La racine du SITE : le parent du dossier de ressources (App_GlobalResources). Tout ce qui est
# dessous peut etre servi par IIS (mesure d ai-01 : un lot accepte sous DNNPlatform/) : un lot de
# sauvegarde n y entre pas, meme quand il est hors de -Root.
$siteRoot = Split-Path -Parent $Root
if ($siteRoot) {
    $siteRoot = [System.IO.Path]::GetFullPath($siteRoot).TrimEnd('\')
    if ($bakNoSlash -eq $siteRoot -or $bakNoSlash.StartsWith($siteRoot + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
        Refuse ('-BackupDir est sous la racine du site (' + $siteRoot + ') : un lot ecrit la serait servi par IIS') 2
    }
}
if (Test-Path -LiteralPath $BackupDir -PathType Leaf) { Refuse '-BackupDir existe deja en tant que fichier' 2 }
if (-not (Test-Path -LiteralPath $BackupDir)) { New-Item -ItemType Directory -Path $BackupDir | Out-Null }
$stamp = [DateTimeOffset]::UtcNow.ToString('yyyy-MM-ddTHHmmssZ')
$lot = Join-Path $BackupDir ('w240b-' + $stamp)
New-Item -ItemType Directory -Path $lot | Out-Null
'lot de sauvegarde : ' + $lot

# ---------------------------------------------------------------- sauvegarde des 8 + descripteurs + retour arriere
# Une seule variable d etat : $script:Poses (initialisee plus haut, lue par le trap). Ne jamais en
# declarer une seconde orthographe : PowerShell les fusionne et le trap compterait des analyses.
foreach ($a in $analyses) {
    $bak = Join-Path $lot ($a.Nom + '.bak')
    Copy-Item -LiteralPath $a.Path -Destination $bak
    if ((Sha $bak) -ne $a.Sha) { Refuse ('sauvegarde non identique a l original : ' + $a.Nom) 1 }
    $d0 = Get-FileDescriptor -Path $a.Path
    [System.IO.File]::WriteAllText((Join-Path $lot ($a.Nom + '.acl.sddl')), $d0.Sddl, (New-Object System.Text.UTF8Encoding($false)))
    'sauvegarde : ' + $a.Nom + ' | ' + $a.Octets + ' o | sha256 ' + $a.Sha + ' | descripteur ' + $d0.RuleCount + ' entree(s), empreinte ' + $d0.Sha256.Substring(0, 16)
}
$manifeste = @(($analyses | ForEach-Object { $_.Nom + "`t" + $_.Sha + "`t" + $_.Octets + "`t" + $_.ShaApres + "`t" + $_.TailleApres }))
[System.IO.File]::WriteAllLines((Join-Path $lot 'manifeste.tsv'), $manifeste, (New-Object System.Text.UTF8Encoding($false)))

$rbPath = Join-Path $lot 'rollback-w2-40b.ps1'
$rb = @"
# web2 - W2-40 (b) : retour arriere des 8 .resx servis.
# Genere le $stamp AVANT la pose. A jouer seulement si un controle d apres-pose echoue.
# Il rejoue les sauvegardes (contenu), remet les descripteurs, puis verifie.
`$ErrorActionPreference = 'Continue'
`$lot = '$lot'
`$serveur = '$Root'
foreach (`$f in Get-ChildItem -LiteralPath `$lot -Filter '*.bak' | Sort-Object Name) {
    `$nom = `$f.Name -replace '\.bak`$',''
    `$dest = Join-Path `$serveur `$nom
    Copy-Item -LiteralPath `$f.FullName -Destination `$dest -Force
    `$sddl = [System.IO.File]::ReadAllText((Join-Path `$lot (`$nom + '.acl.sddl'))).Trim()
    `$acl = Get-Acl -LiteralPath `$dest
    if (`$acl.Sddl.Trim() -ne `$sddl) { `$acl.SetSecurityDescriptorSddlForm(`$sddl); Set-Acl -LiteralPath `$dest -AclObject `$acl }
    `$sha = (Get-FileHash -LiteralPath `$dest -Algorithm SHA256).Hash.ToLowerInvariant()
    `$attendu = `$null
    foreach (`$ligne in [System.IO.File]::ReadAllLines((Join-Path `$lot 'manifeste.tsv'))) {
        `$c = `$ligne -split ([char]9)
        if (`$c[0] -eq `$nom) { `$attendu = `$c[1] }
    }
    ('{0} | sha {1} | attendu {2} | identique {3} | droits identiques {4}' -f `$nom, `$sha, `$attendu, (`$sha -eq `$attendu), ((Get-Acl -LiteralPath `$dest).Sddl.Trim() -eq `$sddl))
}
"@
[System.IO.File]::WriteAllText($rbPath, $rb, (New-Object System.Text.UTF8Encoding($false)))
$relu = [System.IO.File]::ReadAllText($rbPath)
$tokens = $null; $errs = $null
[void][System.Management.Automation.Language.Parser]::ParseInput($relu, [ref]$tokens, [ref]$errs)
if ($errs -and $errs.Count -gt 0) { Refuse ('le retour arriere ne compile pas : ' + $errs[0].Message + ' | ' + $rbPath) 1 }
'retour arriere ecrit et relu : ' + $rbPath + ' (' + $relu.Length + ' car., compilation OK)'

# ---------------------------------------------------------------- pose des 8 (geste unique)
$script:Lot = $lot
foreach ($a in $analyses) {
    $d0 = Get-FileDescriptor -Path $a.Path
    $tmp = Join-Path $lot ($a.Nom + '.tmp')
    $script:Encours = $a.Nom
    $script:Tmp = $tmp
    [System.IO.File]::WriteAllBytes($tmp, $a.NewBytes)
    Invoke-FileReplacePreservingDescriptor -TempFile $tmp -Path $a.Path -Descriptor0 $d0
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
    $script:Tmp = ''
    $apres = [System.IO.File]::ReadAllBytes($a.Path)
    if ((Sha-Octets $apres) -ne $a.ShaApres) { throw ('contenu inattendu apres la pose de ' + $a.Nom) }
    if (-not (Test-FileDescriptorEqual $d0 (Get-FileDescriptor -Path $a.Path))) { throw ('descripteur de securite different apres la pose de ' + $a.Nom) }
    $script:Poses += $a.Nom
    $script:Encours = ''
    'pose : {0} | {1} o -> {2} o | sha256 {3} | droits identiques' -f $a.Nom, $a.Octets, $a.TailleApres, $a.ShaApres
}
''
'EFFECTUE : ' + $analyses.Count + ' fichiers .resx poses (' + (($analyses | ForEach-Object { $_.Nom }) -join ', ') + ')'
'   redemarrage du domaine d application attendu (App_GlobalResources touche ; pas d iisreset)'
'   lot de sauvegarde : ' + $lot
'   retour arriere : powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + $rbPath + '"'
'   controles d apres-pose : sonde 1105 (pin de taille du fichier servi) ; /privacy dans les 8 langues (0 http cnil, 1 https cnil) ; journal Application (0 FileLoadException) ; gel #972 intact'
exit 0
