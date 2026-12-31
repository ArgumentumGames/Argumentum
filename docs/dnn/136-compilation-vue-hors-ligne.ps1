# Compilation a blanc d une vue .cshtml hors ligne (#136, grain P23-55). Windows PowerShell 5.1.
#
# Genere le C# d une vue avec le moteur Razor du site (bin\System.Web.Razor.dll), puis le
# compile avec le Roslyn du site, contre le cadre, les assembly geres de bin\ et le
# App_global.asax du cache ASP.NET. Rien n est compile dans le site : la vue est eprouvee
# sans la publier et sans recycler le pool d applications.
#
# TEMoin OBLIGATOIRE : la source GENEREE PAR LE SITE d une vue deja en service, prise dans
# le lot -Batch et compilee avec les memes references. Si le temoin ne compile pas, la
# mesure des vues est nulle (references, compilateur) et le script s arrete.
#
# Ce que le banc voit : les erreurs de type sur l API (membre inexistant, mauvais argument).
# Ce qu il ne voit pas : l affichage, les valeurs, et le nom d un attribut, qui reste une chaine.
#
# Exemple (le lot est le nom du fichier du cache sans son index : App_Web_xxxxxxxx) :
#   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\136-compilation-vue-hors-ligne.ps1 -Root D:\site\DNNPlatform -CacheDir "C:\Windows\Microsoft.NET\Framework64\v4.0.30319\Temporary ASP.NET Files\root\<a>\<b>" -Batch App_Web_dj2y4z2q -Witness __RulesExplorer_RuleList_cshtml -Views D:\scratch\views -Out D:\scratch\bench
#
# Le dossier -Views n a pas besoin d etre celui du site : on peut y copier une vue d une
# branche. Ecrit UNIQUEMENT sous -Out, qui ne doit pas exister et doit etre hors webroot et
# hors cache. Sortie : 0 si le temoin et toutes les vues compilent, 1 sinon, 2 en refus.
#
# -Code (facultatif, #2812) : un dossier PLAT de sources .cs, le code qu une application porte
# avec elle (son dossier AppCode). Il est compile avec le temoin d abord (epreuve
# C-code-application), puis avec chaque vue, comme ces sources accompagnent la vue en service.
# Sans -Code, une vue qui herite d une classe de l application echoue sur cette classe :
# c est une limite du banc, pas un defaut de la vue. Un dossier -Code sans source .cs est refuse.
#
# Une vue que le parseur Razor refuse est une epreuve en echec, meme si le code genere compile :
# son erreur est citee apres le compte (ligne « parse »), ligne et colonne comptees a partir de 1.
param(
  [Parameter(Mandatory)][string]$Root,
  [Parameter(Mandatory)][string]$CacheDir,
  [string]$Batch = 'App_Web_dj2y4z2q',
  [string]$Witness = '__RulesExplorer_RuleList_cshtml',
  [Parameter(Mandatory)][string]$Views,
  [Parameter(Mandatory)][string]$Out,
  [string]$Code = ''
)
$ErrorActionPreference = 'Stop'
$script:Failed = 0
$Root = $Root.TrimEnd('\'); $Out = $Out.TrimEnd('\')
if (Test-Path -LiteralPath $Out) { 'REFUSE : -Out existe deja : ' + $Out; exit 2 }
if ($Out -match '[^A-Za-z0-9_.:\\ -]') { 'REFUSE : -Out porte un caractere non ASCII'; exit 2 }
$Fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
foreach ($forbidden in @($Root, $CacheDir, $Fx)) {
  if ($Out -ieq $forbidden -or $Out.StartsWith($forbidden + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
    'REFUSE : -Out est dans ' + $forbidden; exit 2
  }
}
$cacheFiles = @(Get-ChildItem -LiteralPath $CacheDir -File)
$gax = @($cacheFiles | Where-Object { $_.Name -like 'App_global.asax.*.dll' } | Sort-Object LastWriteTimeUtc -Descending)
if ($gax.Count -lt 1) { 'REFUSE : aucun App_global.asax dans ' + $CacheDir; exit 2 }
# Les variables locales ne portent jamais le nom d un parametre ($Batch, $Witness) :
# PowerShell est insensible a la casse, $batch ecraserait $Batch (mesure 30/11/2026).
$lotSources = New-Object 'System.Collections.Generic.List[string]'
$temoin = New-Object 'System.Collections.Generic.List[string]'
$witnessPattern = '(?m)^    public class \S*' + [regex]::Escape($Witness) + '\s*:'
foreach ($f in $cacheFiles) {
  if ($f.Name -like ($Batch + '.*.cs')) {
    $lotSources.Add($f.FullName)
    if ((Get-Content -LiteralPath $f.FullName -Raw) -match $witnessPattern) { $temoin.Add($f.FullName) }
  }
}
if ($lotSources.Count -lt 1) { 'REFUSE : aucune source du lot ' + $Batch + ' dans ' + $CacheDir; exit 2 }
if ($temoin.Count -ne 1) { 'REFUSE : ' + $temoin.Count + ' source(s) du lot portent le temoin ' + $Witness + ' (attendu : 1)'; exit 2 }
$codeSources = @()
if ($Code) {
  $codeSources = @(Get-ChildItem -LiteralPath $Code -File -Filter '*.cs' | Sort-Object Name | ForEach-Object { $_.FullName })
  if ($codeSources.Count -lt 1) { 'REFUSE : aucune source .cs dans ' + $Code; exit 2 }
  'code de l application : ' + $codeSources.Count + ' source(s), compilees avec le temoin et avec chaque vue'
}

New-Item -ItemType Directory -Path "$Out\src", "$Out\out", "$Out\roslyn" | Out-Null
Copy-Item -Path "$Root\bin\roslyn\*" -Destination "$Out\roslyn" -Recurse

Add-Type -Path "$Root\bin\System.Web.Razor.dll"
$lang = [System.Web.Razor.RazorCodeLanguage]::GetLanguageByExtension('cshtml')
$rhost = New-Object System.Web.Razor.RazorEngineHost $lang
$rhost.DefaultNamespace = 'ASP'
# Le type de retour d une methode @helper. Une source generee par le site le nomme
# System.Web.WebPages.HelperResult (#2812) ; l hote de base n en nomme aucun, et le
# generateur tombe alors sur "typeName" a la premiere vue qui porte un @helper :
# le script s arrete et les vues qui suivent ne sont pas mesurees.
$rhost.GeneratedClassContext = New-Object System.Web.Razor.Generator.GeneratedClassContext 'Execute', 'Write', 'WriteLiteral', 'WriteTo', 'WriteLiteralTo', 'System.Web.WebPages.HelperResult', 'DefineSection'
foreach ($u in 'System','System.Collections.Generic','System.IO','System.Linq','System.Net','System.Web','System.Web.Helpers','System.Web.Security','System.Web.UI','System.Web.WebPages','WebMatrix.Data','Microsoft.Web.Helpers','System.Web.Mvc','System.Web.Routing','DotNetNuke.Web.Mvc.Helpers','WebMatrix.WebData') { [void]$rhost.NamespaceImports.Add($u) }
$engine = New-Object System.Web.Razor.RazorTemplateEngine $rhost
$utf8 = New-Object System.Text.UTF8Encoding($false)

$fxNames = @('Microsoft.VisualBasic','System.Data.Linq','System.Runtime','System.Collections','netstandard','System.Net.Http','System','System.Core','System.Web','System.Configuration','System.Xml','System.Xml.Linq','System.Data','System.Drawing','System.Web.Extensions','System.Web.Services','Microsoft.CSharp','System.Runtime.Serialization','System.ServiceModel','System.Web.Mobile','System.Design','System.Windows.Forms','System.DirectoryServices','System.Management','System.EnterpriseServices','System.Transactions','System.Data.DataSetExtensions','System.Deployment','System.Security','Accessibility','System.Configuration.Install','System.DirectoryServices.Design','System.Drawing.Design','System.Messaging','System.Runtime.Remoting','System.Runtime.Serialization.Formatters.Soap','System.ServiceModel.Web','System.ServiceProcess','System.Web.Extensions.Design','System.Web.RegularExpressions','System.Web.ApplicationServices','System.ComponentModel.DataAnnotations','System.Web.Helpers','System.Web.WebPages','System.Web.Razor','System.Web.WebPages.Razor','System.Web.WebPages.Deployment','System.Net')
$refs = @()
foreach ($n in $fxNames) { $p = "$Fx\$n.dll"; if (Test-Path -LiteralPath $p) { $refs += $p } }
$skip = 0
foreach ($d in @(Get-ChildItem -LiteralPath "$Root\bin" -File -Filter '*.dll' | Sort-Object Name)) {
  try { [void][System.Reflection.AssemblyName]::GetAssemblyName($d.FullName); $refs += $d.FullName } catch { $skip++ }
}
$refs += $gax[0].FullName
'references : ' + $refs.Count + ' (non gerees ignorees ' + $skip + ') | Global.asax : ' + $gax[0].Name + ' | lot : ' + $lotSources.Count + ' source(s)'

function Compile([string]$name, [string[]]$parts) {
  $rsp = @('/noconfig','/nologo','/target:library',"/out:`"$Out\out\$name.dll`"",'/warn:4','/langversion:default')
  $rsp += @($refs | ForEach-Object { "/r:`"$_`"" })
  $rsp += @($parts | ForEach-Object { "`"$_`"" })
  $rp = "$Out\$name.rsp"
  [System.IO.File]::WriteAllLines($rp, [string[]]$rsp, (New-Object System.Text.UTF8Encoding($true)))
  $o = & "$Out\roslyn\csc.exe" "@$rp" 2>&1 | Out-String -Stream
  $errs = @($o | Where-Object { $_ -match ': error ' })
  $rc = $LASTEXITCODE
  if ($rc -ne 0) { $script:Failed++ }
  '{0,-26} {1} | erreurs {2}' -f $name, $(if ($rc -eq 0) { 'COMPILE' } else { 'ECHEC   ' }), $errs.Count
  $errs | Select-Object -First 8 | ForEach-Object { '      ' + $_.Trim() }
}

# temoin : la source du cache, generee par le site lui-meme
Copy-Item -LiteralPath $temoin[0] -Destination "$Out\src\witness.cs"
Compile 'T-temoin-cache' @("$Out\src\witness.cs")
if ($script:Failed) { 'ARRET : le temoin ne compile pas - les vues ne sont pas mesurees'; exit 1 }
if ($codeSources.Count) {
  Compile 'C-code-application' (@("$Out\src\witness.cs") + $codeSources)
  if ($script:Failed) { 'ARRET : le code de l application ne compile pas - les vues ne sont pas mesurees'; exit 1 }
}

foreach ($v in @(Get-ChildItem -LiteralPath $Views -File -Filter '*.cshtml' | Sort-Object Name)) {
  $reader = New-Object System.IO.StreamReader($v.FullName, [System.Text.Encoding]::UTF8)
  $className = '_Page_' + ($v.BaseName -replace '[^A-Za-z0-9]', '_')
  $results = $engine.GenerateCode($reader, $className, 'ASP', $v.Name)
  $reader.Close()
  $parserErrors = @($results.ParserErrors)
  $prov = New-Object Microsoft.CSharp.CSharpCodeProvider
  $sb = New-Object System.Text.StringBuilder
  $w = New-Object System.IO.StringWriter $sb
  $prov.GenerateCodeFromCompileUnit($results.GeneratedCode, $w, (New-Object System.CodeDom.Compiler.CodeGeneratorOptions))
  $w.Close()
  $code = $sb.ToString()
  $src = "$Out\src\" + $v.BaseName + '.generated.cs'
  [System.IO.File]::WriteAllText($src, $code, $utf8)
  $label = $v.BaseName -replace '[^A-Za-z0-9]', '-'
  if ($parserErrors.Count) { $script:Failed++ }
  $label + ' | erreurs de parse Razor : ' + $parserErrors.Count
  $parserErrors | Select-Object -First 8 | ForEach-Object { '      parse ' + $v.Name + '(' + ($_.Location.LineIndex + 1) + ',' + ($_.Location.CharacterIndex + 1) + ') : ' + (($_.Message -replace '\s+', ' ').Trim()) }
  Compile ('V-' + $label) (@($src, "$Out\src\witness.cs") + $codeSources)
}
if ($script:Failed) { 'ECHEC : ' + $script:Failed + ' epreuves en echec'; exit 1 }
'OK : temoin et vues compilent'
exit 0
