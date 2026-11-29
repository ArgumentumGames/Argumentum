<#
.SYNOPSIS
  #2398 - bench of the security descriptor of a written file : File.Replace loses the rights of a
  target whose rights are inherited, and 2398-acl-preserve.ps1 puts them back.

.DESCRIPTION
  Measured on the production the 2026-11-29 (web2, review of PR #2427) : right after the write, the
  served web.config had gone from 6 entries of rights to 4, with NO entry of the application pool,
  and its owner had changed. Cause : [System.IO.File]::Replace does not keep the descriptor of a
  target that inherits its rights from its directory - the result carries the descriptor of the
  temporary file, i.e. the inheritance of the directory that file was created in. Neither the
  dry-run nor the reading review could see it : the remedy compared the CONTENT after the write.

  The bench builds, under -Out and nowhere else :
    a\   the working directory of the targets (they inherit their rights) ;
    b\   the directory of the temporary files : a PROTECTED descriptor with ONE inheritable rule
         (the user running the bench), as a backup directory outside the served tree has.
  Every arm uses a FRESH target and a FRESH temporary file, and checks one thing :
    P1  the target and the temporary file do not have the same descriptor (the bench can see) ;
    A1  BRUT, inherited target : File.Replace makes the descriptor of the target change (the risk is
        real on THIS host) and entries are lost ;
    A2  REMEDY, inherited target : Invoke-FileReplacePreservingDescriptor (what the remedy calls)
        leaves the descriptor identical to the one captured before, content replaced ;
    B1  BRUT, protected target (explicit DACL) : the platform keeps the descriptor ;
    B2  REMEDY, protected target : same, through the remedy ;
    F1/F2 the fingerprint : stable on an unchanged file, changed by one more explicit rule.
  A1 is the built-in red of A2 : on a host where A1 holds, skipping the restoration makes A2 fail.
  Give a MUTATED COPY of the module through -Module to see it (restoration emptied => A2 red).

  Limit, stated : in a session that is not elevated, the target and the temporary file have the
  same owner, so the restoration of the OWNER is not distinguished here - it was measured on the
  production by web2, and the fingerprint compares the owner.

  Windows only. Nothing is read outside -Out : no web.config, no site.
.PARAMETER Out
  Scratch directory of the bench. Created by the script ; it must not exist.
.PARAMETER Module
  Module under test. Default : 2398-acl-preserve.ps1, next to this script.
.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2398-acl-autotest.ps1 -Out D:\scratch\2398-acl
#>
param(
    [Parameter(Mandatory = $true)][string]$Out,
    [string]$Module = ''
)

$ErrorActionPreference = 'Stop'
$script:Fail = 0
$script:Pass = 0
trap {
    ''
    'ARRET INATTENDU (1) : ' + $_.Exception.GetType().Name + ' : ' + $_.Exception.Message
    '   ligne ' + $_.InvocationInfo.ScriptLineNumber + ' | ' + ($_.InvocationInfo.Line.Trim() -replace '\s+', ' ')
    '=> rien n a ete ecrit hors de ' + $Out
    exit 1
}

function Check([string]$name, [bool]$ok, [string]$detail) {
    if ($ok) { $script:Pass++; '   OK   ' + $name + $(if ($detail) { ' | ' + $detail } else { '' }) }
    else { $script:Fail++; '   ECHEC ' + $name + $(if ($detail) { ' | ' + $detail } else { '' }) }
}
function Make-File([string]$path, [string]$text) { [System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false))) }
function Make-Protected([string]$path) {
    $acl = Get-Acl -LiteralPath $path
    $acl.SetAccessRuleProtection($true, $true)
    Set-Acl -LiteralPath $path -AclObject $acl
}
function Brief($d) { if ($d) { '' + $d.RuleCount + ' regle(s) (dont ' + $d.ExplicitCount + ' explicite(s)), protege ' + $d.Protected + ', empreinte ' + $d.Sha256.Substring(0, 16) } else { 'descripteur illisible' } }

$elevated = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
'horloge ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion + ' | session elevee : ' + $elevated

if (-not $Module) { $Module = Join-Path $PSScriptRoot '2398-acl-preserve.ps1' }
if (-not (Test-Path -LiteralPath $Module -PathType Leaf)) { 'REFUSE (2) : module absent : ' + $Module; exit 2 }
$Module = (Resolve-Path -LiteralPath $Module).ProviderPath
. $Module
foreach ($fn in @('Get-FileDescriptor', 'Restore-FileDescriptor', 'Invoke-FileReplacePreservingDescriptor', 'Test-FileDescriptorEqual')) {
    if (-not (Get-Command $fn -ErrorAction SilentlyContinue)) { 'REFUSE (2) : fonction absente du module sous test : ' + $fn; exit 2 }
}
'module sous test : ' + $Module + ' | sha256 ' + (Get-FileHash -LiteralPath $Module -Algorithm SHA256).Hash.ToLowerInvariant()

$Out = [System.IO.Path]::GetFullPath($Out).TrimEnd('\')
if (-not $Out -or $Out.Length -le 3) { 'REFUSE (2) : -Out doit etre un dossier, pas une racine de volume : ' + $Out; exit 2 }
if ($Out.StartsWith($env:WINDIR, [System.StringComparison]::OrdinalIgnoreCase)) { 'REFUSE (2) : -Out est sous le repertoire de Windows : ' + $Out; exit 2 }
if (Test-Path -LiteralPath $Out) { 'REFUSE (2) : le dossier de sortie existe deja (aucun nettoyage automatique) : ' + $Out; exit 2 }
$dirA = Join-Path $Out 'a'
$dirB = Join-Path $Out 'b'
New-Item -ItemType Directory -Path $dirA -Force | Out-Null
New-Item -ItemType Directory -Path $dirB -Force | Out-Null
'module sous test charge | cibles : ' + $dirA + ' | temporaires : ' + $dirB

# the directory of the temporary files : a protected descriptor with ONE inheritable rule, as a
# backup directory outside the served tree has (the production measured : 1 entry).
$me = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
$aclB = Get-Acl -LiteralPath $dirB
$aclB.SetAccessRuleProtection($true, $false)
[void]$aclB.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule($me, [System.Security.AccessControl.FileSystemRights]::FullControl, ([System.Security.AccessControl.InheritanceFlags]::ContainerInherit -bor [System.Security.AccessControl.InheritanceFlags]::ObjectInherit), [System.Security.AccessControl.PropagationFlags]::None, [System.Security.AccessControl.AccessControlType]::Allow)))
Set-Acl -LiteralPath $dirB -AclObject $aclB

# one arm = a fresh target in a\, a fresh temporary file in b\, one way of replacing it
function Arm([string]$label, [bool]$protectedTarget, [bool]$remedy) {
    $target = Join-Path $dirA ('cible-' + $label + '.txt')
    $tmp = Join-Path $dirB ('tmp-' + $label + '.txt')
    Make-File $target 'AVANT'
    if ($protectedTarget) { Make-Protected $target }
    Make-File $tmp 'APRES'
    $d0 = Get-FileDescriptor -Path $target
    $t0 = Get-FileDescriptor -Path $tmp
    $err = ''
    try {
        if ($remedy) { Invoke-FileReplacePreservingDescriptor -TempFile $tmp -Path $target -Descriptor0 $d0 }
        else { [System.IO.File]::Replace($tmp, $target, [NullString]::Value) }
    } catch { $err = $_.Exception.GetType().Name + ' : ' + $_.Exception.Message }
    $d1 = $null
    try { $d1 = Get-FileDescriptor -Path $target } catch { }
    [pscustomobject]@{
        Before = $d0; Temp = $t0; After = $d1; Error = $err
        Content = [System.IO.File]::ReadAllText($target)
        TmpConsumed = (-not (Test-Path -LiteralPath $tmp))
    }
}

# ---------------------------------------------------------------- P1 : can the bench see ?
$p = Arm 'P1' $false $false
'   cible heritee avant : ' + (Brief $p.Before)
'   temporaire         : ' + (Brief $p.Temp)
Check 'P1 la cible heritee et le temporaire n ont pas le meme descripteur (le banc peut voir)' (-not (Test-FileDescriptorEqual $p.Before $p.Temp)) ('cible ' + $p.Before.RuleCount + ' regle(s) | temporaire ' + $p.Temp.RuleCount + ' regle(s)')
if (Test-FileDescriptorEqual $p.Before $p.Temp) {
    ''
    'ARRET : le banc ne peut rien voir sur cet hote (les deux dossiers donnent le meme heritage) - aucune conclusion a tirer des bras ci-dessous'
    '   controles passes : ' + $script:Pass + ' | echecs : ' + $script:Fail
    exit 2
}

# ---------------------------------------------------------------- A : inherited target
$r = Arm 'A1' $false $false
'   cible apres le remplacement brut : ' + (Brief $r.After) + $(if ($r.Error) { ' | erreur : ' + $r.Error } else { '' })
Check 'A1a BRUT : File.Replace change le descripteur de la cible heritee (le risque existe sur cet hote)' ($r.Error -eq '' -and -not (Test-FileDescriptorEqual $r.Before $r.After)) ('avant ' + (Brief $r.Before) + ' | apres ' + (Brief $r.After))
Check 'A1b BRUT : la cible heritee perd des entrees de droits' ($null -ne $r.After -and $r.After.RuleCount -lt $r.Before.RuleCount) ('avant ' + $r.Before.RuleCount + ' | apres ' + $(if ($r.After) { $r.After.RuleCount } else { '?' }) + ' regle(s)')
Check 'A1c BRUT : le remplacement a eu lieu (contenu)' ($r.Content -ceq 'APRES') ('contenu lu : ' + $r.Content)
Check 'A1d BRUT : le resultat porte le descripteur du temporaire, pas celui de la cible' ($null -ne $r.After -and (Test-FileDescriptorEqual $r.Temp $r.After)) ('temporaire ' + (Brief $r.Temp))

$s = Arm 'A2' $false $true
'   cible apres le remede              : ' + (Brief $s.After) + $(if ($s.Error) { ' | erreur : ' + $s.Error } else { '' })
Check 'A2a REMEDE : apres Replace + restauration le descripteur est celui d avant' ($s.Error -eq '' -and (Test-FileDescriptorEqual $s.Before $s.After)) ('avant ' + (Brief $s.Before) + ' | apres ' + (Brief $s.After))
Check 'A2b REMEDE : le contenu est remplace' ($s.Error -eq '' -and $s.Content -ceq 'APRES') ('contenu lu : ' + $s.Content)
Check 'A2c REMEDE : l heritage est retablie depuis le repertoire' ($null -ne $s.After -and -not $s.After.Protected -and $s.After.InheritedCount -eq $s.Before.InheritedCount) ('heritees avant ' + $s.Before.InheritedCount + ' | apres ' + $(if ($s.After) { $s.After.InheritedCount } else { '?' }))
Check 'A2d REMEDE : le temporaire est consomme par le remplacement' $s.TmpConsumed ''

# ---------------------------------------------------------------- B : protected target
$u = Arm 'B1' $true $false
Check 'B1a la cible dite protegee l est (regles explicites, aucune heritee)' ($u.Before.Protected -and $u.Before.InheritedCount -eq 0) (Brief $u.Before)
Check 'B1b BRUT : sur une cible au descripteur protege la plateforme conserve le descripteur' ($u.Error -eq '' -and (Test-FileDescriptorEqual $u.Before $u.After)) ('avant ' + (Brief $u.Before) + ' | apres ' + (Brief $u.After))
$v = Arm 'B2' $true $true
Check 'B2a REMEDE : sur une cible protegee le descripteur reste identique' ($v.Error -eq '' -and (Test-FileDescriptorEqual $v.Before $v.After)) ('avant ' + (Brief $v.Before) + ' | apres ' + (Brief $v.After))
Check 'B2b REMEDE : la cible protegee reste protegee et son contenu est remplace' ($null -ne $v.After -and $v.After.Protected -and $v.Content -ceq 'APRES') (Brief $v.After)

# ---------------------------------------------------------------- F : the fingerprint
$f = Join-Path $dirA 'empreinte.txt'
Make-File $f 'X'
$e1 = Get-FileDescriptor -Path $f
$e2 = Get-FileDescriptor -Path $f
Check 'F1 l empreinte est stable a fichier inchange' ($e1.Sha256 -ceq $e2.Sha256) ($e1.Sha256.Substring(0, 16))
$aclF = Get-Acl -LiteralPath $f
[void]$aclF.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule($me, [System.Security.AccessControl.FileSystemRights]::Read, [System.Security.AccessControl.AccessControlType]::Allow)))
Set-Acl -LiteralPath $f -AclObject $aclF
$e3 = Get-FileDescriptor -Path $f
Check 'F2 controle inverse : une regle explicite de plus change l empreinte' (($e1.Sha256 -cne $e3.Sha256) -and ($e3.RuleCount -eq ($e1.RuleCount + 1))) ('' + $e1.RuleCount + ' -> ' + $e3.RuleCount + ' regle(s)')

# ---------------------------------------------------------------- limit, stated
if (-not $elevated) { '   NON MESURE : le proprietaire (cible et temporaire ont le meme proprietaire dans une session non elevee ; sur la prod il a change, mesure web2 - l empreinte le compare)' }

''
'== resume =='
'   controles passes : ' + $script:Pass + ' | echecs : ' + $script:Fail
if ($script:Fail -gt 0) { 'ECHEC : la conservation du descripteur ne tient pas ses promesses'; exit 1 }
'OK : le remplacement brut fait perdre les droits d une cible heritee, le remede les retablit'
exit 0
