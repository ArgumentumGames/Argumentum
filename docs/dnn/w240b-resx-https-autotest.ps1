<#
.SYNOPSIS
  #2173 - banc d autotest de l outil w240b-resx-https.ps1 (W2-40 volet b, substitution des .resx servis).

.DESCRIPTION
  Banc HORS production : il travaille sur une copie jetable des 8 .resx servis (arbre de test),
  et il verifie l outil par lui-meme (plan, refus, pose, retour arriere, droits) avec une
  implementation independante de la substitution (chaine ISO-8859-1, pas la recherche d octets
  de l outil).

  Aucun fichier de production n est modifie : le dernier controle le prouve (empreintes avant/apres).

  Usage : powershell.exe -NoProfile -ExecutionPolicy Bypass -File w240b-resx-https-autotest.ps1 -Out <dossier inexistant>
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Out,
    [Parameter(Mandatory = $true)][string]$SourceRoot,
    [string]$Tool
)

$ErrorActionPreference = 'Stop'
$cible = 'http://www.cnil.fr/index.php?id=301'
$remplace = 'https://www.cnil.fr/index.php?id=301'
$latin1 = [System.Text.Encoding]::GetEncoding(28591)

if (-not $Tool) { $Tool = Join-Path $PSScriptRoot 'w240b-resx-https.ps1' }
if (-not (Test-Path -LiteralPath $Tool -PathType Leaf)) { 'ECHEC : outil absent : ' + $Tool; exit 2 }
if (Test-Path -LiteralPath $Out) { 'ECHEC : -Out doit designer un dossier inexistant : ' + $Out; exit 2 }

$exe = (Get-Command powershell.exe -ErrorAction SilentlyContinue).Source
if (-not $exe) { $exe = 'powershell.exe' }

$script:ok = 0
$script:ko = 0
function Check([string]$nom, [bool]$cond, [string]$detail) {
    if ($cond) { $script:ok++; '  OK   ' + $nom + ' | ' + $detail } else { $script:ko++; '  ECHEC ' + $nom + ' | ' + $detail }
}
function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }
function LancerOutil([string]$outil, [string[]]$argsOut) {
    $prec = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $o = & $exe -NoProfile -ExecutionPolicy Bypass -File $outil @argsOut 2>&1 | Out-String
        $code = $LASTEXITCODE
    } finally { $ErrorActionPreference = $prec }
    return @($o, $code)
}
function Lancer([string[]]$argsOut) { return LancerOutil $Tool $argsOut }
function Desc([string]$p) {
    $acl = Get-Acl -LiteralPath $p
    $rules = @($acl.GetAccessRules($true, $true, [System.Security.Principal.SecurityIdentifier]) | ForEach-Object {
            '{0}|{1}|{2}|{3}' -f $_.IdentityReference.Value, [long]$_.FileSystemRights, [int]$_.AccessControlType, [int]$_.IsInherited } | Sort-Object)
    $text = 'O=' + $acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value + '|G=' + $acl.GetGroup([System.Security.Principal.SecurityIdentifier]).Value + '|P=' + [int]$acl.AreAccessRulesProtected + '|' + ($rules -join ';')
    $h = [System.Security.Cryptography.SHA256]::Create()
    try { $sha = ([System.BitConverter]::ToString($h.ComputeHash([System.Text.Encoding]::UTF8.GetBytes($text))) -replace '-', '').ToLowerInvariant() } finally { $h.Dispose() }
    return $sha
}
# implementation independante : chaine ISO-8859-1 (1 caractere = 1 octet)
function Attendu([string]$p) {
    $b = [System.IO.File]::ReadAllBytes($p)
    $s = $latin1.GetString($b)
    $i = $s.IndexOf($cible)
    if ($i -lt 0) { return $null }
    $t = $s.Substring(0, $i) + $remplace + $s.Substring($i + $cible.Length)
    return [pscustomobject]@{ Octets = $b.Length; Chaine = $t; Occ = ([regex]::Matches($s, [regex]::Escape($cible))).Count; Https = ([regex]::Matches($s, [regex]::Escape($remplace))).Count }
}

New-Item -ItemType Directory -Path $Out | Out-Null
# L arbre servi du banc porte la forme de production : le dossier des ressources, sous une racine
# de site. Le lot de sauvegarde vit HORS de cette racine (comme en production) ; un lot ecrit sous
# la racine du site est refuse par l outil (C8b), meme quand il est hors de -Root.
$site = Join-Path $Out 'site'
$served = Join-Path $site 'App_GlobalResources'
$backups = Join-Path $Out 'backups'
New-Item -ItemType Directory -Path $served | Out-Null
New-Item -ItemType Directory -Path $backups | Out-Null

# le dossier de sauvegarde porte un descripteur PROTEGE a UNE regle heritable : les fichiers temporaires
# y ont un descripteur different de celui des fichiers de l arbre de test (heritiers), comme en production
# (sauvegarde hors de l arbre servi). Sans cet ecart le banc ne pourrait pas voir la perte des droits
# (meme technique que 2398-acl-autotest.ps1, controle P1).
$me = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
$aclB = Get-Acl -LiteralPath $backups
$aclB.SetAccessRuleProtection($true, $false)
[void]$aclB.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule($me, [System.Security.AccessControl.FileSystemRights]::FullControl, ([System.Security.AccessControl.InheritanceFlags]::ContainerInherit -bor [System.Security.AccessControl.InheritanceFlags]::ObjectInherit), [System.Security.AccessControl.PropagationFlags]::None, [System.Security.AccessControl.AccessControlType]::Allow)))
Set-Acl -LiteralPath $backups -AclObject $aclB

$src = @(Get-ChildItem -LiteralPath $SourceRoot -Filter 'GlobalResources*.resx' -File | Sort-Object Name)
if ($src.Count -ne 8) { 'ECHEC : 8 .resx de reference attendus, trouves : ' + $src.Count; exit 2 }
foreach ($f in $src) { Copy-Item -LiteralPath $f.FullName -Destination (Join-Path $served $f.Name) }

'--- C0 : le banc peut-il voir une perte de droits ? ---'
$sonde = Join-Path $backups 'sonde.tmp'
[System.IO.File]::WriteAllText($sonde, 'x')
$dServi = Desc (Join-Path $served $src[0].Name)
$dTemp = Desc $sonde
Remove-Item -LiteralPath $sonde
$voit = ($dServi -ne $dTemp)
Check 'C0 un fichier de l arbre de test et un fichier du dossier de sauvegarde ont des descripteurs differents' $voit ('empreintes ' + $dServi.Substring(0, 16) + ' / ' + $dTemp.Substring(0, 16))
if (-not $voit) {
    ''
    'ARRET : le banc ne peut pas voir une perte de droits sur cet hote (les deux dossiers donnent le meme heritage) - aucune conclusion a tirer des controles suivants.'
    exit 2
}

$sha0 = @{}
$desc0 = @{}
foreach ($f in $src) {
    $sha0[$f.Name] = (Sha $f.FullName)
    $desc0[$f.Name] = (Desc $f.FullName)
}
'--- etat de reference (production, lecture seule) ---'
foreach ($f in $src) { '   {0} | {1} o | sha256 {2}' -f $f.Name, $f.Length, $sha0[$f.Name] }

''
'--- C1 : mode blanc sur l arbre de test ---'
$r = Lancer @('-Root', $served)
'   sortie : ' + ($r[0].Trim() -replace "`r?`n", ' | ')
Check 'C1 exit 0 en mode blanc' ($r[1] -eq 0) ('code=' + $r[1])
Check 'C1 le plan annonce 8 fichiers conformes' ($r[0] -match 'PLAN : 8 fichiers conformes') 'ligne de plan presente'

'--- C2 : le mode blanc n ecrit rien ---'
$ecrit = $false
foreach ($f in $src) { if ((Sha (Join-Path $served $f.Name)) -ne $sha0[$f.Name]) { $ecrit = $true } }
Check 'C2 aucune ecriture en mode blanc' (-not $ecrit) 'les 8 empreintes sont inchangees'

'--- C3 : le plan annonce +1 octet et l empreinte attendue (calcul independant) ---'
$attendus = @{}
$planOk = $true
foreach ($f in $src) {
    $a = Attendu $f.FullName
    $attendus[$f.Name] = $a
    if ($a.Occ -ne 1 -or $a.Https -ne 0) { $planOk = $false }
}
Check 'C3 chaque fichier de reference porte 1 cible et 0 https' $planOk '8 fichiers'
$plus1 = 0
foreach ($f in $src) {
    $a = $attendus[$f.Name]
    if ($a.Chaine.Length -eq $a.Octets + 1) { $plus1++ }
}
Check 'C3 la substitution ajoute exactement 1 octet' ($plus1 -eq 8) ("$plus1/8")

'--- C4 : mutant sans occurrence -> refus ---'
$cibleMut = $src[0].Name
$orig = Join-Path $served $cibleMut
$bakMut = Join-Path $Out 'mutant-0.bak'
Copy-Item -LiteralPath $orig -Destination $bakMut
$b = [System.IO.File]::ReadAllBytes($orig)
$s = $latin1.GetString($b).Replace($cible, 'http://www.cnil.fr/index.php?id=999')
[System.IO.File]::WriteAllBytes($orig, $latin1.GetBytes($s))
$r = Lancer @('-Root', $served)
Check 'C4 exit 2 sur un fichier sans la forme exacte' ($r[1] -eq 2) ('code=' + $r[1])
Check 'C4 le fichier non conforme est nomme' ($r[0] -match [regex]::Escape($cibleMut)) 'nom cite dans la sortie'
Copy-Item -LiteralPath $bakMut -Destination $orig -Force

'--- C5 : mutant a 2 occurrences -> refus ---'
$s = $latin1.GetString([System.IO.File]::ReadAllBytes($orig)).Replace('</root>', '  <data name="w2test"><value>' + $cible + '</value></data>' + "`r`n</root>")
[System.IO.File]::WriteAllBytes($orig, $latin1.GetBytes($s))
$r = Lancer @('-Root', $served)
Check 'C5 exit 2 sur un fichier a 2 occurrences' ($r[1] -eq 2) ('code=' + $r[1])
Copy-Item -LiteralPath $bakMut -Destination $orig -Force

'--- C6 : mutant deja en https -> refus ---'
$s = $latin1.GetString([System.IO.File]::ReadAllBytes($orig)).Replace($cible, $remplace)
[System.IO.File]::WriteAllBytes($orig, $latin1.GetBytes($s))
$r = Lancer @('-Root', $served)
Check 'C6 exit 2 sur un fichier deja en https' ($r[1] -eq 2) ('code=' + $r[1])
Copy-Item -LiteralPath $bakMut -Destination $orig -Force

'--- C7 : une autre URL http ne doit pas etre touchee ---'
$autre = 'http://example.org/autre-url'
$s = $latin1.GetString([System.IO.File]::ReadAllBytes($orig)).Replace('</root>', '  <data name="w2test"><value>' + $autre + '</value></data>' + "`r`n</root>")
[System.IO.File]::WriteAllBytes($orig, $latin1.GetBytes($s))
$r = Lancer @('-Root', $served)
Check 'C7 le plan reste valide avec une autre URL http' ($r[1] -eq 0) ('code=' + $r[1])
# le mutant reste en place pour la pose (C11) : l outil doit substituer la cible et laisser l autre URL

'--- C8 : -Apply refuse un -BackupDir dans l arbre servi ---'
$r = Lancer @('-Root', $served, '-Apply', '-BackupDir', (Join-Path $served 'sauvegardes'))
Check 'C8 exit 2 si -BackupDir est dans l arbre servi' ($r[1] -eq 2) ('code=' + $r[1])

'--- C8b : -Apply refuse un -BackupDir sous la racine du site, hors de -Root ---'
# defaut mesure le 03/12 : un lot sous DNNPlatform/ etait accepte, la garde ne comparait qu a -Root.
# Le cas tourne sur une copie dediee : si la garde disparaissait, le mutant poserait CETTE copie et
# non l arbre des cas suivants (un cas doit rougir seul).
$site2 = Join-Path $Out 'site2'
$served2 = Join-Path $site2 'App_GlobalResources'
New-Item -ItemType Directory -Path $served2 | Out-Null
foreach ($f in $src) { Copy-Item -LiteralPath $f.FullName -Destination (Join-Path $served2 $f.Name) }
$r = Lancer @('-Root', $served2, '-Apply', '-BackupDir', (Join-Path $site2 'lot-sous-la-racine'))
Check 'C8b exit 2 si -BackupDir est sous la racine du site' ($r[1] -eq 2) ('code=' + $r[1])
Check 'C8b le refus nomme la racine du site' ($r[0] -match 'racine du site') 'motif nomme'
Check 'C8b le lot refuse n a pas ete cree' (-not (Test-Path -LiteralPath (Join-Path $site2 'lot-sous-la-racine'))) 'aucun dossier'

'--- C9 : -Apply refuse un -BackupDir sur un autre volume ---'
$r = Lancer @('-Root', $served, '-Apply', '-BackupDir', 'Z:\w240b-test')
Check 'C9 exit 2 si -BackupDir est sur un autre volume' ($r[1] -eq 2) ('code=' + $r[1])

'--- C10 : -Apply sans -BackupDir -> refus ---'
$r = Lancer @('-Root', $served, '-Apply')
Check 'C10 exit 2 si -BackupDir est absent' ($r[1] -eq 2) ('code=' + $r[1])

'--- C11 : pose sur l arbre de test ---'
$descAvant = @{}
$avant = @{}
$shaAvant = @{}
foreach ($f in $src) {
    $p = Join-Path $served $f.Name
    $descAvant[$f.Name] = (Desc $p)
    $avant[$f.Name] = [System.IO.File]::ReadAllBytes($p)
    $shaAvant[$f.Name] = (Sha $p)
}
$attendus[$cibleMut] = Attendu $orig
$r = Lancer @('-Root', $served, '-Apply', '-BackupDir', $backups)
'   sortie : ' + ($r[0].Trim() -replace "`r?`n", ' | ')
Check 'C11 exit 0 apres la pose' ($r[1] -eq 0) ('code=' + $r[1])
Check 'C11 l outil annonce EFFECTUE' ($r[0] -match 'EFFECTUE : 8 fichiers') 'ligne EFFECTUE'
$poseOk = 0; $droitsOk = 0; $bomOk = 0; $lfOk = 0; $formeOk = 0; $autreOk = 0
foreach ($f in $src) {
    $p = Join-Path $served $f.Name
    $exp = $latin1.GetBytes($attendus[$f.Name].Chaine)
    $act = [System.IO.File]::ReadAllBytes($p)
    $identique = ($exp.Length -eq $act.Length)
    if ($identique) { for ($i = 0; $i -lt $exp.Length; $i++) { if ($exp[$i] -ne $act[$i]) { $identique = $false; break } } }
    if ($identique) { $poseOk++ }
    if ((Desc $p) -eq $descAvant[$f.Name]) { $droitsOk++ }
    $b0 = $avant[$f.Name]
    $bom0 = ($b0[0] -eq 0xEF -and $b0[1] -eq 0xBB -and $b0[2] -eq 0xBF)
    $bom1 = ($act[0] -eq 0xEF -and $act[1] -eq 0xBB -and $act[2] -eq 0xBF)
    if ($bom0 -and $bom1) { $bomOk++ }
    $cr0 = 0; $lf0 = 0; foreach ($x in $b0) { if ($x -eq 13) { $cr0++ } elseif ($x -eq 10) { $lf0++ } }
    $cr1 = 0; $lf1 = 0; foreach ($x in $act) { if ($x -eq 13) { $cr1++ } elseif ($x -eq 10) { $lf1++ } }
    if ($cr0 -eq $cr1 -and $lf0 -eq $lf1) { $lfOk++ }
    $t = $latin1.GetString($act)
    if (($t.IndexOf($cible) -lt 0) -and ($t.IndexOf($remplace) -ge 0)) { $formeOk++ }
    if ($f.Name -eq $cibleMut -and ([regex]::Matches($t, [regex]::Escape($autre))).Count -eq 1) { $autreOk++ }
}
Check 'C11 les 8 fichiers valent exactement la substitution attendue' ($poseOk -eq 8) ("$poseOk/8")
Check 'C11 apres la pose : 0 cible en http, 1 en https, par fichier' ($formeOk -eq 8) ("$formeOk/8")
Check 'C11 l autre URL http (fichier mutant) est intacte apres la pose' ($autreOk -eq 1) ("$autreOk/1")
Check 'C11 les descripteurs de securite sont inchanges' ($droitsOk -eq 8) ("$droitsOk/8")
Check 'C11 le BOM est conserve' ($bomOk -eq 8) ("$bomOk/8")
Check 'C11 les fins de ligne sont conservees' ($lfOk -eq 8) ("$lfOk/8")

'--- C12 : le retour arriere genere rejoue les 8 fichiers ---'
$lot = @(Get-ChildItem -LiteralPath $backups -Directory | Sort-Object Name | Select-Object -Last 1)
Check 'C12 un lot de sauvegarde a ete cree' ($lot.Count -eq 1) ('lot = ' + (($lot | ForEach-Object { $_.Name }) -join ', '))
$rb = ''
if ($lot.Count -eq 1) { $rb = Join-Path $lot[0].FullName 'rollback-w2-40b.ps1' }
Check 'C12 le retour arriere existe' ($rb -ne '' -and (Test-Path -LiteralPath $rb)) $rb
$sortieRb = ''
if ($rb -ne '' -and (Test-Path -LiteralPath $rb)) {
    $prec2 = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try { $sortieRb = & $exe -NoProfile -ExecutionPolicy Bypass -File $rb 2>&1 | Out-String } finally { $ErrorActionPreference = $prec2 }
}
$backOk = 0; $backDroits = 0
foreach ($f in $src) {
    if ((Sha (Join-Path $served $f.Name)) -eq $shaAvant[$f.Name]) { $backOk++ }
    if ((Desc (Join-Path $served $f.Name)) -eq $descAvant[$f.Name]) { $backDroits++ }
}
Check 'C12 les 8 fichiers sont revenus a leur empreinte d avant-pose' ($backOk -eq 8) ("$backOk/8")
Check 'C12 les descripteurs sont revenus a leur valeur d avant-pose' ($backDroits -eq 8) ("$backDroits/8")
'   sortie du retour arriere : ' + (($sortieRb.Trim()) -replace "`r?`n", ' | ')

'--- C15 : chemin d echec - mutant genere par le banc : pose interrompue au 4e fichier ---'
$outilTxt = [System.IO.File]::ReadAllText($Tool)
$ligne = '[System.IO.File]::WriteAllBytes($tmp, $a.NewBytes)'
$nbLigne = ([regex]::Matches($outilTxt, [regex]::Escape($ligne))).Count
Check 'C15 la ligne d ecriture de l outil est trouvee une seule fois (sinon ce chemin n est plus teste)' ($nbLigne -eq 1) ("$nbLigne occurrence(s)")
if ($nbLigne -eq 1) {
    $dirM = Join-Path $Out 'outil-mutant'
    New-Item -ItemType Directory -Path $dirM | Out-Null
    $module = Join-Path (Split-Path -Parent $Tool) '2398-acl-preserve.ps1'
    if (Test-Path -LiteralPath $module -PathType Leaf) { Copy-Item -LiteralPath $module -Destination $dirM }
    $mutant = Join-Path $dirM (Split-Path -Leaf $Tool)
    $nom4 = ($src | Select-Object -Skip 3 | Select-Object -First 1).Name
    $txt = $outilTxt.Replace($ligne, '[System.IO.File]::WriteAllBytes($tmp, $(if ($a.Nom -eq ''' + $nom4 + ''') { $a.NewBytes[0..($a.NewBytes.Length - 2)] } else { $a.NewBytes }))')
    [System.IO.File]::WriteAllText($mutant, $txt, (New-Object System.Text.UTF8Encoding($false)))
    $r = LancerOutil $mutant @('-Root', $served, '-Apply', '-BackupDir', $backups)
    '   sortie : ' + ($r[0].Trim() -replace "`r?`n", ' | ')
    Check 'C15 le mutant sort en 1' ($r[1] -eq 1) ('code=' + $r[1])
    Check 'C15 le mutant annonce ARRET INATTENDU' ($r[0] -match 'ARRET INATTENDU') 'verdict'
    Check 'C15 le mutant annonce le retour arriere' ($r[0] -match 'retour arriere') 'retour arriere'
    # le trap ne doit compter que les poses (3 faites + celle en cours), jamais les analyses.
    # Avec un $poses distinct du $script:Poses, ce compte valait 12 (8 analyses + 3 poses + 1).
    Check 'C15 le compte du trap est exact (4 : 3 posees + celle en cours)' ($r[0] -match '=> 4 fichier\(s\) pose\(s\) ou en cours') 'compte du trap'
    $revOk = 0; $revDroits = 0
    foreach ($f in $src) {
        if ((Sha (Join-Path $served $f.Name)) -eq $shaAvant[$f.Name]) { $revOk++ }
        if ((Desc (Join-Path $served $f.Name)) -eq $descAvant[$f.Name]) { $revDroits++ }
    }
    Check 'C15 apres l arret, les 8 fichiers sont revenus a leur empreinte d avant-pose' ($revOk -eq 8) ("$revOk/8")
    Check 'C15 apres l arret, les descripteurs sont revenus a leur valeur d avant-pose' ($revDroits -eq 8) ("$revDroits/8")
}

'--- C16 : 7 fichiers dans le dossier des ressources -> refus de compte, aucune ecriture ---'
$sept = Join-Path $Out 'sept\App_GlobalResources'
New-Item -ItemType Directory -Path $sept | Out-Null
foreach ($f in ($src | Select-Object -Skip 1)) { Copy-Item -LiteralPath $f.FullName -Destination (Join-Path $sept $f.Name) }
$r = Lancer @('-Root', $sept)
'   sortie : ' + ($r[0].Trim() -replace "`r?`n", ' | ')
Check 'C16 exit 2 avec 7 fichiers dans le dossier' ($r[1] -eq 2) ('code=' + $r[1])
Check 'C16 le refus dit 8 attendus et 7 trouves' ($r[0] -match 'trouve\(s\) : 7') 'motif de compte'
$septIntact = @(Get-ChildItem -LiteralPath $sept -Filter 'GlobalResources*.resx' -File | Where-Object { (Sha $_.FullName) -ne $sha0[$_.Name] })
Check 'C16 les 7 fichiers du cas sont intacts' ($septIntact.Count -eq 0) ('fichiers modifies : ' + $septIntact.Count)

'--- C17 : descripteur altere apres l ecriture -> arret et retour arriere (modele C15) ---'
$lignePose = 'Invoke-FileReplacePreservingDescriptor -TempFile $tmp -Path $a.Path -Descriptor0 $d0'
$nbPose = ([regex]::Matches($outilTxt, [regex]::Escape($lignePose))).Count
Check 'C17 la pose de l outil est trouvee une seule fois (sinon ce chemin n est plus teste)' ($nbPose -eq 1) ("$nbPose occurrence(s)")
if ($nbPose -eq 1) {
    $dirD = Join-Path $Out 'outil-descripteur'
    New-Item -ItemType Directory -Path $dirD | Out-Null
    $moduleD = Join-Path (Split-Path -Parent $Tool) '2398-acl-preserve.ps1'
    if (Test-Path -LiteralPath $moduleD -PathType Leaf) { Copy-Item -LiteralPath $moduleD -Destination $dirD }
    $mutantD = Join-Path $dirD (Split-Path -Leaf $Tool)
    # le mutant pose le fichier PUIS altere son descripteur (une regle explicite ajoutee) : le
    # controle reel de l outil doit le voir, et le trap doit remettre contenu ET descripteur.
    $ajout = $lignePose + "`r`n" + '    $aclD = Get-Acl -LiteralPath $a.Path; [void]$aclD.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule([System.Security.Principal.WindowsIdentity]::GetCurrent().User, [System.Security.AccessControl.FileSystemRights]::Read, [System.Security.AccessControl.AccessControlType]::Allow))); Set-Acl -LiteralPath $a.Path -AclObject $aclD'
    $txtD = $outilTxt.Replace($lignePose, $ajout)
    [System.IO.File]::WriteAllText($mutantD, $txtD, (New-Object System.Text.UTF8Encoding($false)))
    $r = LancerOutil $mutantD @('-Root', $served, '-Apply', '-BackupDir', $backups)
    '   sortie : ' + ($r[0].Trim() -replace "`r?`n", ' | ')
    Check 'C17 le mutant sort en 1' ($r[1] -eq 1) ('code=' + $r[1])
    Check 'C17 le mutant nomme le descripteur different' ($r[0] -match 'descripteur de securite different') 'verdict'
    Check 'C17 le mutant annonce le retour arriere' ($r[0] -match 'retour arriere') 'retour arriere'
    $rev2Ok = 0; $rev2Droits = 0
    foreach ($f in $src) {
        if ((Sha (Join-Path $served $f.Name)) -eq $shaAvant[$f.Name]) { $rev2Ok++ }
        if ((Desc (Join-Path $served $f.Name)) -eq $descAvant[$f.Name]) { $rev2Droits++ }
    }
    Check 'C17 apres l arret, les 8 fichiers sont revenus a leur empreinte d avant-pose' ($rev2Ok -eq 8) ("$rev2Ok/8")
    Check 'C17 apres l arret, les descripteurs sont revenus a leur valeur d avant-pose' ($rev2Droits -eq 8) ("$rev2Droits/8")
}

'--- C13 : le blanc sur l arbre REEL (lecture seule) ---'
$r = Lancer @('-Root', $SourceRoot)
Check 'C13 exit 0 sur l arbre servi' ($r[1] -eq 0) ('code=' + $r[1])
Check 'C13 le plan reel annonce 8 fichiers conformes' ($r[0] -match 'PLAN : 8 fichiers conformes') 'plan'

'--- C14 : la production n a pas ete modifiee par le banc ---'
$intact = 0
foreach ($f in $src) { if ((Sha $f.FullName) -eq $sha0[$f.Name]) { $intact++ } }
Check 'C14 les 8 .resx de production ont leurs empreintes d origine' ($intact -eq 8) ("$intact/8")

''
'resultats : ' + ($script:ok + $script:ko) + ' controle(s), ' + $script:ko + ' echec(s) / ' + $(if ($script:ko -eq 0) { 'RESULT|OK' } else { 'RESULT|KO' })
exit $(if ($script:ko -eq 0) { 0 } else { 1 })
