<#
.SYNOPSIS
    Build/verify the v2.0.0 PDF bundle manifest (read-only on the bundle; writes only the manifest file).

.DESCRIPTION
    Validates that a release bundle directory contains EXACTLY the expected 8 languages x 10 PDF types
    (80 PDFs): every *.pdf under the bundle is enumerated recursively and compared against the expected
    path set — BOTH missing and unexpected files fail the run (exit 1, both lists printed). Computes
    size and (optionally) sha256 per file, and emits manifest-v2.0.0.md (provenance, explicit A0
    section, langue x type inventory, fingerprints).

    File names: the 10 types are spelled as the published files are. GitHub rewrites '&' to '.' in an
    asset name, so a type such as TarotCards_Print&Play_A4 on disk is TarotCards_Print.Play_A4 in a
    release. Each of the 4 Print & Play types is looked up under both spellings; a document present
    under BOTH fails the run (AMBIGUOUS), like a missing or an unexpected one, so the bundle still
    holds exactly 80 PDFs. The manifest names every file by its published name (Print.Play).

    -NamesFile <path> plays the same check on a LIST of names, one per line, as a release lists its
    assets (Argumentum_<type>_<lang>.pdf, with or without a <lang>/ prefix): no bundle is read, no
    manifest is written and -Freshness is not required. A line that does not end in .pdf (an archive,
    the manifest itself) is not a bundle PDF: it is counted apart and ignored.

    LIMITS OF THE LIST MODE, written down (P24-174): the other parameters are read and have NO effect
    here -BundleDir, -ManifestPath, -SkipHashes, -StaleNote, -BaseCommit; a -Freshness passed along is
    ignored too. And the spelling of a name is matched WITHOUT REGARD TO ITS CASE: the table of the
    expected names is a hash table, whose keys ignore case. A list that writes
    'argumentum_fallacies_web_a0_fr.pdf' or 'PokerCards' in lower case, or with the '.PDF'
    extension in capitals, therefore passes, though no such file is published. The exact comparison
    stays tools/135-downloads-assets-table.py --release <tag>.

    A freshness attestation is MANDATORY for a bundle run (-Freshness final|stale): the script refuses
    to run without it, so a manifest titled v2.0.0 can never be produced without an explicit freshness
    statement.
    -Freshness stale marks the manifest NON FINAL / STALE with a staleness section (-StaleNote
    documents the delta; a generic default note is used otherwise). -Freshness final is the
    operator's attestation that the bundle is the final release material (normal manifest).

    The script NEVER mutates the bundle: it only reads it and writes the manifest file at
    -ManifestPath. The manifest is written UTF-8 without BOM.

.PARAMETER Freshness
    Mandatory for a bundle run (not asked with -NamesFile). 'stale' = bundle known non-final (manifest
    titled NON FINAL / STALE + staleness section). 'final' = operator attests this is the final
    release bundle. Ignored with -NamesFile: a -Freshness passed along with a list has no effect.

.PARAMETER BundleDir
    Root of the bundle to inventory. Default: the 06/09 run E bundle on the Drive mount (known
    STALE: 24 Scenarii PDFs precede #1297/#1300/#1308/#1310). Ignored with -NamesFile: list mode
    reads no bundle.

.PARAMETER ManifestPath
    Where to write the manifest. Default: <BundleDir>\manifest-v2.0.0.md. Ignored with -NamesFile:
    list mode writes no manifest.

.PARAMETER SkipHashes
    Skip sha256 computation (useful on slow/network mounts). Sizes are always computed.
    The manifest then carries 'n/a' hashes and is marked HASH-IMPERFECT. Ignored with -NamesFile.

.PARAMETER StaleNote
    Optional markdown note (single line) recorded in the staleness section when -Freshness stale
    (generic default note when omitted). Ignored with -Freshness final. Ignored with -NamesFile.

.PARAMETER BaseCommit
    Provenance commit that generated the bundle (default 2a2e7b32 = run E base). Ignored with
    -NamesFile: list mode writes no manifest.

.PARAMETER NamesFile
    Dry run on a list: text file of file names, one per line (blank lines and lines starting with
    '#' are ignored). No bundle is read, no manifest is written. The names are matched WITHOUT
    REGARD TO THEIR CASE, and the other parameters are ignored in this mode: see LIMITS OF THE
    LIST MODE in .DESCRIPTION.

.EXAMPLE
    .\package-v2.0.0.ps1 -NamesFile v2.0.0-assets.txt
    # dry run on the asset list of a release: published names, Print.Play

.EXAMPLE
    .\package-v2.0.0.ps1 -Freshness stale -SkipHashes
    # fast size-only inventory of the historical (run E) bundle - manifest marked NON FINAL / STALE

.EXAMPLE
    .\package-v2.0.0.ps1 -Freshness final
    # final assembly pass: full sha256 manifest, no staleness section
#>
[CmdletBinding()]
param(
    [ValidateSet('final', 'stale')]
    [string]$Freshness,
    [string]$BundleDir   = "G:\Mon Drive\Argumentum\review-v2.0.0-regen-20260906",
    [string]$ManifestPath = "",
    [switch]$SkipHashes  = $false,
    [string]$StaleNote   = "",
    [string]$BaseCommit  = "2a2e7b32",
    [string]$NamesFile   = ""
)

$ErrorActionPreference = 'Stop'
$langs = @('ar','en','es','fa','fr','pt','ru','zh')
# The 10 types under the real (published) name of their file. GitHub rewrites '&' to '.' in an
# asset name: the Print & Play PDFs are Print&Play in a bundle on disk, Print.Play in a release.
$types = @(
    'TarotCards',
    'TarotCards_Virtues',
    'PokerCards',
    'TarotCards_Print.Play_A4',
    'TarotCards_Print.Play_Light_A4',
    'PokerCards_Print.Play_A4',
    'PokerCards_Print.Play_Light_A4',
    'Fallacies_Web_A0',
    'Fallacies_Web_A4',
    'Fallacies_Web_Thumbnails_A4'
)
$manifestName = 'manifest-v2.0.0.md'

# Every spelling a type's file can carry: the published name, and before upload the same name
# with '&' where the published one has '.'.
function Get-Spellings([string]$t) {
    if ($t.Contains('Print.Play')) { return @($t, $t.Replace('Print.Play', 'Print&Play')) }
    return @($t)
}

$expected = $langs.Count * $types.Count
# flat file name -> "<lang>/<type>", under both spellings (PowerShell hashtable keys ignore case)
$expectedFlat = @{}
foreach ($l in $langs) {
    foreach ($t in $types) {
        foreach ($s in (Get-Spellings $t)) { $expectedFlat["Argumentum_$s`_$l.pdf"] = "$l/$t" }
    }
}

# ---- dry run on a list of names: no bundle read, no manifest written, no -Freshness asked ----
if ($NamesFile) {
    if (-not (Test-Path -LiteralPath $NamesFile)) {
        Write-Host "[package-v2.0.0] NamesFile not found: $NamesFile"; exit 2
    }
    $lines = @(Get-Content -LiteralPath $NamesFile | ForEach-Object { $_.Trim() } |
        Where-Object { $_ -and -not $_.StartsWith('#') } | ForEach-Object { $_ -replace '\\', '/' })
    $pdfNames = @($lines | Where-Object { $_ -match '\.pdf$' })
    $other = $lines.Count - $pdfNames.Count
    $present = @{}
    $unexpected = @()
    $ambiguous = @()
    foreach ($n in $pdfNames) {
        $flat = $n -replace '^[^/]+/', ''
        $dir = if ($flat -ne $n) { $n.Substring(0, $n.Length - $flat.Length).TrimEnd('/') } else { '' }
        if (-not $expectedFlat.ContainsKey($flat)) { $unexpected += $n; continue }
        $key = $expectedFlat[$flat]
        if ($dir -and $dir -ne ($key -split '/')[0]) { $unexpected += $n; continue }
        if ($present.ContainsKey($key)) { $ambiguous += "$key ($($present[$key]) and $flat)" }
        else { $present[$key] = $flat }
    }
    $missing = @()
    foreach ($l in $langs) {
        foreach ($t in $types) { if (-not $present.ContainsKey("$l/$t")) { $missing += "$l/$t" } }
    }
    Write-Host "[package-v2.0.0] names: $($lines.Count) read, $($pdfNames.Count) pdf, $other other (not bundle PDFs)"
    Write-Host "[package-v2.0.0] files: $($present.Count) / $expected (pdf in list: $($pdfNames.Count))"
    if ($missing.Count -gt 0 -or $unexpected.Count -gt 0 -or $ambiguous.Count -gt 0) {
        if ($missing.Count -gt 0)    { Write-Host "[package-v2.0.0] MISSING $($missing.Count): $($missing -join ', ')" }
        if ($ambiguous.Count -gt 0)  { Write-Host "[package-v2.0.0] AMBIGUOUS $($ambiguous.Count): $($ambiguous -join ', ')" }
        if ($unexpected.Count -gt 0) { Write-Host "[package-v2.0.0] UNEXPECTED $($unexpected.Count): $($unexpected -join ', ')" }
        exit 1
    }
    exit 0
}

# a bundle run needs the freshness attestation: no manifest without it
if (-not $Freshness) {
    Write-Host "[package-v2.0.0] -Freshness final|stale is required (or -NamesFile, for a dry run on a list)"
    exit 2
}
if (-not (Test-Path $BundleDir)) { Write-Error "BundleDir not found: $BundleDir"; exit 2 }
if (-not $ManifestPath) { $ManifestPath = Join-Path $BundleDir $manifestName }

$missing = @()
$ambiguous = @()
$inventory = [ordered]@{}
foreach ($l in $langs) {
    $langDir = Join-Path $BundleDir $l
    if (-not (Test-Path $langDir)) { $missing += "dir $l"; continue }
    foreach ($t in $types) {
        # the spellings of this document that are on disk: exactly one is expected
        $hits = @(foreach ($s in (Get-Spellings $t)) {
            if (Test-Path (Join-Path $langDir "Argumentum_$s`_$l.pdf")) { $s }
        })
        if ($hits.Count -eq 0) { $missing += "$l/$t"; continue }
        if ($hits.Count -gt 1) { $ambiguous += "$l/$t ($($hits -join ' and '))"; continue }
        $file = Join-Path $langDir "Argumentum_$($hits[0])`_$l.pdf"
        $f = Get-Item $file
        $hash = 'n/a'
        if (-not $SkipHashes) { $hash = (Get-FileHash $file -Algorithm SHA256).Hash }
        $inventory["$l/$t"] = [pscustomobject]@{ Lang=$l; Type=$t; Size=$f.Length; Hash=$hash }
    }
}

# exact set: unexpected PDFs fail the run just like missing ones; both spellings of a type are expected
$rootLen = (Get-Item $BundleDir).FullName.Length
$foundRel = @(Get-ChildItem -Path $BundleDir -Recurse -Filter *.pdf | ForEach-Object {
    ($_.FullName.Substring($rootLen) -replace '^[\\/]+', '') -replace '\\', '/'
})
$expectedRel = @()
foreach ($l in $langs) {
    foreach ($t in $types) {
        foreach ($s in (Get-Spellings $t)) { $expectedRel += "$l/Argumentum_$s`_$l.pdf" }
    }
}
$unexpected = @($foundRel | Where-Object { $expectedRel -notcontains $_ })

$found = $inventory.Count
Write-Host "[package-v2.0.0] files: $found / $expected (pdf on disk: $($foundRel.Count))"
if ($missing.Count -gt 0 -or $unexpected.Count -gt 0 -or $ambiguous.Count -gt 0) {
    if ($missing.Count -gt 0)    { Write-Host "[package-v2.0.0] MISSING $($missing.Count): $($missing -join ', ')" }
    if ($ambiguous.Count -gt 0)  { Write-Host "[package-v2.0.0] AMBIGUOUS $($ambiguous.Count): $($ambiguous -join ', ')" }
    if ($unexpected.Count -gt 0) { Write-Host "[package-v2.0.0] UNEXPECTED $($unexpected.Count): $($unexpected -join ', ')" }
    exit 1
}

# ---- render manifest ----
$total = ($inventory.Values | Measure-Object -Property Size -Sum).Sum
$sb = New-Object System.Text.StringBuilder
$title = if ($Freshness -eq 'stale') { 'v2.0.0 bundle - NON FINAL / STALE' } else { 'v2.0.0 bundle' }
[void]$sb.AppendLine("# Manifest - $title (generated by docs/release-dossier/package-v2.0.0.ps1)")
[void]$sb.AppendLine("")
[void]$sb.AppendLine("- **Generated**: $((Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))")
[void]$sb.AppendLine("- **BundleDir**: $BundleDir")
[void]$sb.AppendLine("- **Base commit (provenance)**: $BaseCommit")
[void]$sb.AppendLine("- **Files**: $found / $expected (8 langs x 10 types) · **Total size**: $([math]::Round($total/1MB,1)) Mo")
[void]$sb.AppendLine("- **Hashes**: $(if ($SkipHashes) {'n/a (HASH-IMPERFECT — run without -SkipHashes for the final pass)'} else {'sha256 per file'})")
if ($Freshness -eq 'final') {
    [void]$sb.AppendLine("- **Status**: FINAL - attested by operator (-Freshness final)")
} else {
    [void]$sb.AppendLine("- **Status**: NON FINAL / STALE - attested by operator (-Freshness stale); NOT a release package")
    $note = if ($StaleNote) { $StaleNote } else { 'declared non-final by operator - freshness delta not documented' }
    [void]$sb.AppendLine("- **Staleness delta**: $note")
}
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## Affiches A0 (explicit part of the release material)")
[void]$sb.AppendLine("| Fichier | Taille | sha256 |")
[void]$sb.AppendLine("|---|---|---|")
foreach ($l in $langs) {
    $k = "$l/Fallacies_Web_A0"
    $it = $inventory[$k]
    if (-not $it) { continue }
    $short = if ($it.Hash -ne 'n/a') { $it.Hash.Substring(0,16) + '…' } else { 'n/a' }
    [void]$sb.AppendLine("| Argumentum_Fallacies_Web_A0_$l.pdf | $([math]::Round($it.Size/1KB,1)) Ko | $short |")
}
[void]$sb.AppendLine("")
[void]$sb.AppendLine("## Inventaire langue x type (taille en Mo)")
[void]$sb.AppendLine("| | $($langs -join ' | ') | Total |")
[void]$sb.AppendLine(("|---" * ($langs.Count + 2)) + "|")
foreach ($t in $types) {
    $row = @($t)
    $sum = 0
    foreach ($l in $langs) {
        $it = $inventory["$l/$t"]
        if ($it) { $sum += $it.Size; $row += [math]::Round($it.Size/1MB,1) } else { $row += '-' }
    }
    [void]$sb.AppendLine("| $($row -join ' | ') | $([math]::Round($sum/1MB,1)) |")
}
[void]$sb.AppendLine("| **TOTAL** | $(' | ' * ($langs.Count - 1)) | **$([math]::Round($total/1MB,1))** |")
[void]$sb.AppendLine("")

if (-not $SkipHashes) {
    [void]$sb.AppendLine("## Empreintes sha256 (per file)")
    foreach ($k in $inventory.Keys) { [void]$sb.AppendLine("- $k $($inventory[$k].Hash)") }
}

[System.IO.File]::WriteAllText($ManifestPath, $sb.ToString(), [System.Text.UTF8Encoding]::new($false))
Write-Host "[package-v2.0.0] manifest written: $ManifestPath ($((Get-Item $ManifestPath).Length) o)"
exit 0
