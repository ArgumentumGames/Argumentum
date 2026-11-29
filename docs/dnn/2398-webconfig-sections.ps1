<#
.SYNOPSIS
  #2398 - structural histogram of a web.config: NAMES of the sections, their weight in lines and
  bytes. No value is read, printed or copied.

.DESCRIPTION
  Two web.config of the same application rarely have the same size: the production one and the
  preprod one differ by tens of kilobytes (measured : 74 096 o for the production, 110 419 o for the
  preprod). A size gap alone says nothing about what the gap is made of. This script measures it
  WITHOUT reading a single value: it names the direct children of <configuration>, their line span
  and their weight in bytes.

  It exists so that the same instrument can be run on both sides of the comparison: the numbers of
  the production come from the production machine, the numbers of the preprod from the preprod
  machine, and the two histograms can be put side by side.

  What it NEVER prints: an attribute value, a connection string, a key, a machineKey, a module
  setting. Only the NAME of a section, a line number and a byte count. The <system.codedom> node
  is reported by presence and line span only.

.PARAMETER Path
  The web.config to measure.

.EXAMPLE
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\2398-webconfig-sections.ps1 -Path C:\inetpub\wwwroot\Argumentum\web.config
#>
param(
    [Parameter(Mandatory = $true)][string]$Path
)

$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { 'ABSENT : ' + $Path; exit 1 }
$fi = Get-Item -LiteralPath $Path
$bytes = [System.IO.File]::ReadAllBytes($Path)
$bom = 'aucun'
if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { $bom = 'UTF-8 BOM' }
elseif ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) { $bom = 'UTF-16 LE BOM' }
elseif ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFE -and $bytes[1] -eq 0xFF) { $bom = 'UTF-16 BE BOM' }
$text = [System.IO.File]::ReadAllText($Path)
$cr = ([regex]::Matches($text, "`r")).Count
$lf = ([regex]::Matches($text, "`n")).Count
'fichier : ' + $fi.FullName
'taille  : ' + $bytes.Length + ' o | BOM : ' + $bom + ' | CR ' + $cr + ' / LF ' + $lf + ' | mtime ' + $fi.LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') + 'Z'
'sha256  : ' + (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()

# direct children of <configuration> : name, line span (XmlReader carries the line info), weight
$settings = New-Object System.Xml.XmlReaderSettings
$settings.IgnoreWhitespace = $true
$settings.DtdProcessing = [System.Xml.DtdProcessing]::Prohibit
$settings.XmlResolver = $null
$reader = [System.Xml.XmlReader]::Create((New-Object System.IO.StringReader($text)), $settings)
$li = [System.Xml.IXmlLineInfo]$reader
$top = New-Object System.Collections.Generic.List[object]
try {
    while ($reader.Read()) {
        if ($reader.NodeType -ne [System.Xml.XmlNodeType]::Element -or $reader.Depth -ne 1) { continue }
        $name = $reader.Name
        $start = $li.LineNumber
        $empty = $reader.IsEmptyElement
        if (-not $empty) {
            $sub = $reader.ReadSubtree()
            while ($sub.Read()) { }
            $sub.Close()
        }
        $end = $li.LineNumber
        if ($empty) { $end = $start }
        $top.Add([pscustomobject]@{ Nom = $name; Debut = $start; Fin = $end })
    }
} finally { $reader.Close() }

'--- enfants directs de <configuration> : nom | blocs | lignes | octets | 1re ligne ---'
$lines = [System.IO.File]::ReadAllLines($Path)
$agg = @()
$tot = 0
foreach ($g in ($top | Group-Object Nom)) {
    $n = 0; $b = 0
    foreach ($t in $g.Group) {
        $n += ($t.Fin - $t.Debut + 1)
        for ($k = $t.Debut - 1; $k -lt $t.Fin -and $k -lt $lines.Count; $k++) { $b += $lines[$k].Length + 2 }
    }
    $tot += $b
    $agg += [pscustomobject]@{ Nom = $g.Name; Blocs = $g.Count; Lignes = $n; Octets = $b; Premier = ($g.Group | Measure-Object Debut -Minimum).Minimum }
}
$agg | Sort-Object Octets -Descending | ForEach-Object {
    '   ' + $_.Nom.PadRight(26) + ' x' + $_.Blocs.ToString().PadLeft(2) + ' | lignes ' + $_.Lignes.ToString().PadLeft(5) + ' | octets ' + $_.Octets.ToString().PadLeft(7) + ' | 1re ligne ' + $_.Premier
}
'   total des blocs : ' + $tot + ' o (fichier : ' + $bytes.Length + ' o ; ecart = en-tete, commentaires, blancs entre blocs)'
$cd = @($top | Where-Object { $_.Nom -eq 'system.codedom' })
if ($cd.Count -gt 0) { '   <system.codedom> : PRESENT (lignes ' + $cd[0].Debut + '-' + $cd[0].Fin + ')' }
else { '   <system.codedom> : ABSENT' }
$loc = @($top | Where-Object { $_.Nom -eq 'location' } | Sort-Object Debut)
if ($loc.Count -gt 0) { '   <location> : ' + $loc.Count + ' bloc(s), le premier a la ligne ' + $loc[0].Debut }
exit 0
