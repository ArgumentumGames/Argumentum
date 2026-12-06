<#
  Garde memoire d'une passe de regeneration Argumentum — instrument de mesure.

  Ecrit pour la passe v2.0.0 (P23-71) apres que l'arbitrage d'ai-01 du 2026-12-06 a
  remplace l'ancien seuil de 16 Gio par un depart a 8 Gio et un arret sous 6 Gio.
  Le pic memoire de la passe n'avait jamais ete mesure ; ce script existe pour le mesurer.

  Deux choses qu'il ajoute a une garde naive, toutes deux apprises a la premiere passe
  du 2026-12-06 (12,17 -> 1,53 Gio libres en 3 min 25) :

  1. PAS DE 15 s, pas 60. Sur la premiere passe, la memoire libre est tombee de 6,12 a
     1,53 Gio DANS UN SEUL intervalle de 60 s : le depassement du seuil atteint ~4,6 Gio
     par minute dans le transitoire, donc un pas de 60 s ne peut pas arreter pres du seuil.

  2. CONSOMMATION ATTRIBUEE. Une garde qui n'echantillonne que FreePhysicalMemory ne sait
     pas dire ce que le pipeline prend : elle mesure le systeme entier, donc aussi les
     autres processus du siege. Ce script journalise a chaque echantillon le WorkingSet de
     l'ARBRE du pipeline (somme recursive des descendants par ParentProcessId), ce qui
     attribue la consommation au processus mesure.

  Sortie : 0 = passe terminee normalement ; 2 = refus de depart (sous le seuil WARN) ;
  3 = arret par la garde (memoire libre passee sous le seuil STOP) ; sinon le code de la passe.

  Exemple (lancement depuis PowerShell, jamais Git-Bash : voir #1179) :

    .\2026-12-06-garde-memoire-passe.ps1 `
        -Exe  'D:\A1114\...\Argumentum.AssetConverter.exe' `
        -Cwd  'D:\A1114' `
        -Csv  "$env:TEMP\memoire-passe.csv" `
        -Log  "$env:TEMP\passe-console.log" `
        -GardeLog "$env:TEMP\garde.log"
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
    [int]   $Interval  = 15
)

$ErrorActionPreference = 'Stop'

function Get-GioLibres {
    $os = Get-CimInstance Win32_OperatingSystem
    return [math]::Round($os.FreePhysicalMemory / 1MB, 2)
}

# Somme des WorkingSet de l'arbre du pipeline : descendants par chaine de ParentProcessId.
function Get-ArbreGio([int]$racine) {
    $procs = Get-CimInstance Win32_Process | Select-Object ProcessId, ParentProcessId, WorkingSetSize, Name
    $index = @{}; foreach ($p in $procs) { $index[[int]$p.ProcessId] = $p }
    $vus = New-Object 'System.Collections.Generic.HashSet[int]'
    $pile = New-Object 'System.Collections.Generic.Stack[int]'
    $pile.Push($racine)
    $octets = 0L; $noms = @{}
    while ($pile.Count -gt 0) {
        $id = $pile.Pop()
        if ($vus.Contains($id)) { continue }
        [void]$vus.Add($id)
        if ($index.ContainsKey($id)) {
            $octets += [long]$index[$id].WorkingSetSize
            $n = $index[$id].Name
            if ($noms.ContainsKey($n)) { $noms[$n]++ } else { $noms[$n] = 1 }
            foreach ($e in $index.Values) {
                if ([int]$e.ParentProcessId -eq $id -and -not $vus.Contains([int]$e.ProcessId)) { $pile.Push([int]$e.ProcessId) }
            }
        }
    }
    $detail = ($noms.Keys | Sort-Object | ForEach-Object { "$_=$($noms[$_])" }) -join ' '
    return [pscustomobject]@{ Gio = [math]::Round($octets / 1GB, 2) ; Nb = $vus.Count ; Detail = $detail }
}

function Say([string]$ligne) {
    $h = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    "$h $ligne" | Out-File -FilePath $GardeLog -Encoding utf8 -Append
}

Say "GARDE|demarrage|exe=$Exe|cwd=$Cwd|args=$ExtraArgs|warn=$SeuilWarn|stop=$SeuilStop|interval=$Interval"
"horaire,memoire_libre_gio,pipeline_gio,pipeline_procs,seuil_stop,action" | Out-File -FilePath $Csv -Encoding utf8

$gioDepart = Get-GioLibres
Say "GARDE|libre_au_depart|$gioDepart|gib"
if ($gioDepart -lt $SeuilWarn) {
    Say "GARDE|REFUS_DEPART|libre=$gioDepart|gib|seuil_warn=$SeuilWarn"
    exit 2
}

$proc = Start-Process -FilePath $Exe -WorkingDirectory $Cwd -PassThru -NoNewWindow `
        -ArgumentList $ExtraArgs -RedirectStandardOutput $Log -RedirectStandardError "$Log.err"
Say "PIPELINE|pid=$($proc.Id)|lance"

$arret = 'non'; $picPipeline = 0.0; $picLibre = 999.0
while ($true) {
    Start-Sleep -Seconds $Interval
    if ($proc.HasExited) { break }
    $gio = Get-GioLibres
    $arb = Get-ArbreGio $proc.Id
    if ($arb.Gio -gt $picPipeline) { $picPipeline = $arb.Gio }
    if ($gio -lt $picLibre) { $picLibre = $gio }
    $action = 'rien'
    if ($gio -lt $SeuilStop) { $action = 'ARRET' ; $arret = 'seuil_stop' }
    elseif ($gio -lt $SeuilWarn) { $action = 'WARN' }
    $h = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    "$h,$gio,$($arb.Gio),$($arb.Nb),$SeuilStop,$action" | Out-File -FilePath $Csv -Encoding utf8 -Append
    if ($action -ne 'rien') { Say "GARDE|$action|$h|libre=$gio|gib|pipeline=$($arb.Gio)|gib|procs=$($arb.Nb)|$($arb.Detail)" }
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
Say "GARDE|pics|pipeline=$picPipeline|gib|libre_min=$picLibre|gib"
Say "GARDE|fin|code=$code|libre=$gioFin|gib|arret=$arret"
if ($arret -eq 'seuil_stop') { exit 3 }
exit $code
