<#
  Garde memoire de la passe de regeneration Argumentum -- v3, arret sur pression SOUTENUE.

  v1 (2026-12-06 16:41Z) : seuil sur un echantillon unique, pas de 60 s. Arretee a 1,53 Gio.
  v2 (16:48Z) : pas de 15 s + WorkingSet de l'arbre du pipeline. Arretee a 4,82 Gio.

  Ce que la v2 a mesure, et qui change la lecture : sur toute la passe, l'arbre du pipeline
  n'a jamais depasse 2,32 Gio, pendant que la memoire libre du siege descendait de 9,22 a
  4,82 Gio. Les deux arrets ont ete declenches par UN SEUL echantillon sous le seuil, chaque
  fois suivi d'une remontee spontanee (4,82 -> 7,03 Gio en 13 s apres l'arret). Une garde a
  seuil instantane mesure donc le siege, pas la passe, et tue une passe saine parce qu'un
  voisin a alloue -- VM WSL d'une autre lane, build, suite de tests.

  v3 conserve le SEUIL (6 Gio, decision d'ai-01) et change seulement sa PERSISTANCE : il faut
  N echantillons CONSECUTIFS sous le seuil pour arreter (defaut 3, soit 45 s a 15 s de pas).
  Une pression reelle dure ; un transitoire de voisin, non. Le WARN reste instantane.

  Journalisation ajoutee : memoire privee et fichier d'echange de l'arbre, en plus du
  WorkingSet -- le WorkingSet sous-declare sous pression.
#>
param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [Parameter(Mandatory = $true)][string]$Cwd,
    [string]$Csv      = (Join-Path $env:TEMP 'memoire-passe.csv'),
    [string]$Log      = (Join-Path $env:TEMP 'passe-console.log'),
    [string]$GardeLog = (Join-Path $env:TEMP 'garde.log'),
    [string]$ExtraArgs = '--non-interactive',
    [double]$SeuilWarn = 8.0,
    [double]$SeuilStop = 6.0,
    [int]   $Consecutif = 3,
    [int]   $Interval  = 15,
    [int]   $AttenteMaxMinutes = 0,
    [int]   $AttenteIntervalle = 60
)

$ErrorActionPreference = 'Stop'

function Get-GioLibres {
    $os = Get-CimInstance Win32_OperatingSystem
    return [math]::Round($os.FreePhysicalMemory / 1MB, 2)
}

# Arbre du pipeline : WorkingSet, memoire privee et fichier d'echange, par chaine de ParentProcessId.
function Get-Arbre([int]$racine) {
    $procs = Get-CimInstance Win32_Process | Select-Object ProcessId, ParentProcessId, WorkingSetSize, PrivatePageCount, PageFileUsage, Name
    $index = @{}; foreach ($p in $procs) { $index[[int]$p.ProcessId] = $p }
    $vus = New-Object 'System.Collections.Generic.HashSet[int]'
    $pile = New-Object 'System.Collections.Generic.Stack[int]'
    $pile.Push($racine)
    $ws = 0L; $priv = 0L; $pf = 0L; $noms = @{}
    while ($pile.Count -gt 0) {
        $id = $pile.Pop()
        if ($vus.Contains($id)) { continue }
        [void]$vus.Add($id)
        if (-not $index.ContainsKey($id)) { continue }
        $e = $index[$id]
        $ws += [long]$e.WorkingSetSize
        $priv += [long]$e.PrivatePageCount
        $pf += [long]$e.PageFileUsage
        $n = $e.Name
        if ($noms.ContainsKey($n)) { $noms[$n]++ } else { $noms[$n] = 1 }
        foreach ($c in $index.Values) {
            if ([int]$c.ParentProcessId -eq $id -and -not $vus.Contains([int]$c.ProcessId)) { $pile.Push([int]$c.ProcessId) }
        }
    }
    $detail = ($noms.Keys | Sort-Object | ForEach-Object { "$_=$($noms[$_])" }) -join ' '
    return [pscustomobject]@{
        Ws = [math]::Round($ws / 1GB, 2); Priv = [math]::Round($priv / 1GB, 2)
        Pf = [math]::Round($pf / 1GB, 2); Nb = $vus.Count; Detail = $detail
    }
}

function Say([string]$ligne) {
    $h = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    "$h $ligne" | Out-File -FilePath $GardeLog -Encoding utf8 -Append
}

Say "GARDE|demarrage|exe=$Exe|cwd=$Cwd|args=$ExtraArgs|warn=$SeuilWarn|stop=$SeuilStop|consecutif=$Consecutif|interval=$Interval"
"horaire,memoire_libre_gio,pipeline_ws_gio,pipeline_priv_gio,pipeline_pf_gio,pipeline_procs,seuil_stop,action" | Out-File -FilePath $Csv -Encoding utf8

$gioDepart = Get-GioLibres
Say "GARDE|libre_au_depart|$gioDepart|gib"

# Le seuil de depart est celui d'ai-01 (8 Gio). Quand le siege est occupe par d'autres lanes,
# il n'est pas atteint a l'instant : dans ce cas on ATTEND, on n'abaisse pas le seuil.
if ($gioDepart -lt $SeuilWarn -and $AttenteMaxMinutes -gt 0) {
    $fin = (Get-Date).AddMinutes($AttenteMaxMinutes)
    Say "GARDE|attente_depart|libre=$gioDepart|gib|seuil_warn=$SeuilWarn|jusqu_a=$($fin.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'))"
    while ($gioDepart -lt $SeuilWarn -and (Get-Date) -lt $fin) {
        Start-Sleep -Seconds $AttenteIntervalle
        $gioDepart = Get-GioLibres
        Say "GARDE|attente|libre=$gioDepart|gib"
    }
}
if ($gioDepart -lt $SeuilWarn) {
    Say "GARDE|REFUS_DEPART|libre=$gioDepart|gib|seuil_warn=$SeuilWarn"
    exit 2
}

$proc = Start-Process -FilePath $Exe -WorkingDirectory $Cwd -PassThru -NoNewWindow `
        -ArgumentList $ExtraArgs -RedirectStandardOutput $Log -RedirectStandardError "$Log.err"
Say "PIPELINE|pid=$($proc.Id)|lance"

$arret = 'non'; $picWs = 0.0; $picPriv = 0.0; $picLibre = 999.0; $suite = 0
while ($true) {
    Start-Sleep -Seconds $Interval
    if ($proc.HasExited) { break }
    $gio = Get-GioLibres
    $arb = Get-Arbre $proc.Id
    if ($arb.Ws -gt $picWs) { $picWs = $arb.Ws }
    if ($arb.Priv -gt $picPriv) { $picPriv = $arb.Priv }
    if ($gio -lt $picLibre) { $picLibre = $gio }
    $action = 'rien'
    if ($gio -lt $SeuilStop) { $suite++ } else { $suite = 0 }
    if ($suite -ge $Consecutif) { $action = 'ARRET' ; $arret = 'seuil_stop_soutenu' }
    elseif ($gio -lt $SeuilWarn) { $action = 'WARN' }
    $h = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    "$h,$gio,$($arb.Ws),$($arb.Priv),$($arb.Pf),$($arb.Nb),$SeuilStop,$action" | Out-File -FilePath $Csv -Encoding utf8 -Append
    if ($action -ne 'rien' -or $suite -gt 0) {
        Say "GARDE|$action|$h|libre=$gio|gib|suite=$suite|pipeline_ws=$($arb.Ws)|priv=$($arb.Priv)|pf=$($arb.Pf)|procs=$($arb.Nb)|$($arb.Detail)"
    }
    if ($action -eq 'ARRET') {
        Say "GARDE|arret_du_processus|pid=$($proc.Id)"
        & taskkill.exe /PID $proc.Id /T /F | Out-Null
        Start-Sleep -Seconds 10
        break
    }
}

if (-not $proc.HasExited) { & taskkill.exe /PID $proc.Id /T /F | Out-Null }
$code = $proc.ExitCode
$gioFin = Get-GioLibres
Say "GARDE|pics|pipeline_ws=$picWs|gib|pipeline_priv=$picPriv|gib|libre_min=$picLibre|gib"
Say "GARDE|fin|code=$code|libre=$gioFin|gib|arret=$arret"
if ($arret -ne 'non') { exit 3 }
exit $code
