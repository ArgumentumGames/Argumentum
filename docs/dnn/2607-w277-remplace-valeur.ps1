<#
.SYNOPSIS
  W2-77 (#2607 / #131) -- remplace la valeur d'une entree <add> EXISTANTE de <customHeaders>
  dans un web.config servi. N'ajoute et ne retire aucune entree.

.DESCRIPTION
  Pourquoi cet outil. docs/dnn/131-entetes-durcissement.ps1 refuse (exit 2) de reecrire une entree
  <add> deja presente avec une autre valeur. Le passage d'une valeur d'en-tete a une autre (la
  CSP Report-Only de la valeur P23-66 a la valeur corrigee de P23-84) est un cas qu'il ne couvre
  pas. Cet outil ne fait que cela : il remplace la valeur de l'attribut value de l'unique
  <add name="-Name"> de <customHeaders> et rien d'autre. Par defaut -Name vaut
  Content-Security-Policy-Report-Only (W2-76) ; tout autre nom d'en-tete est accepte aux memes
  conditions.

  Dry-run par defaut : rien n'est ecrit sans -Apply.
  Le fichier avant est epingle par -ExpectedSha et -ExpectedSize ; l'ancienne valeur par -OldValue ;
  la nouvelle par -NewValue. Tout ecart refuse avant ecriture (exit 2).
  Codes de sortie : 0 = dry-run, apply reussi, ou deja a la valeur cible (rien ecrit) ;
  2 = REFUS avant toute ecriture du web.config ;
  1 = arret inattendu, ou echec apres une tentative d ecriture (retour arriere alors tente et relu).
  Essai a blanc (W2-122) : sa derniere partie dit ce que -Apply refuserait de ces memes arguments --
  fenetre de pose, reference du feu vert, dossier de sauvegarde (fourni, lisible, volume, arbre servi,
  nature), marqueur du banc -- avec les motifs de -Apply, dans l ordre ou -Apply les lit, et sans rien
  creer pour le savoir ; sa sortie reste 0. Ce sont des lectures a l instant de l essai : -Apply relit
  l horloge et le disque au moment de la pose, l horodatage des fichiers et un echec d ecriture ne se
  savent pas d avance, et la reference du feu vert n est verifiee par personne.
  Encodage attendu : UTF-8 avec BOM ; fins de ligne d une seule forme (CRLF, LF ou CR), comptees par
  forme : tout melange est refuse (CRLF constate sur le fichier servi le 15/12).
  Controles avant toute ecriture : une seule zone <customHeaders> ; une seule balise <add> du nom dans
  cette zone ; ni <remove> du nom ni <clear> APRES cet <add> (un <remove> du nom AVANT est le motif
  ordinaire de remplacement d une entree heritee : accepte) ; la valeur apparait une fois ; XML
  analysable avant et apres ; memes nombres d elements et d'attributs ; l'arbre ne differe qu'une fois,
  par la valeur de value sur cet add ; retirer l'edition redonne le texte d'origine ; une seule ligne
  change. L unicite est verifiee aussi au niveau XML, quel que soit le style de guillemets.
  Valeurs : ASCII imprimable, sans < > & " ; pour un nom Content-Security-Policy*, la valeur doit en
  plus porter une directive default-src et aucune directive vide.
  -Apply exige -GreenLight (reference du feu vert nomme : portee dans la sortie et le dossier
  web.config.<horodatage>.pose.txt a cote de la sauvegarde), -BackupDir hors de l'arbre servi, sur
  le meme volume, et n'ecrit que dans la fenetre 00:00-05:00 UTC. La sauvegarde est verifiee par
  empreinte ; l'ecriture passe par Invoke-FileReplacePreservingDescriptor (module
  2398-acl-preserve.ps1, cherche a cote de cet outil sauf -AclModule) : remplacement atomique,
  descripteur de securite remis et compare. En cas d'echec, la sauvegarde est remise et relue ; si le
  contenu est intact mais que les droits ne sont plus ceux d avant l ecriture (ou ne se lisent plus),
  leur remise est tentee et son resultat ecrit (sortie 1). La sortie distingue un descripteur
  illisible d un descripteur different, et nomme le fichier du descripteur d origine chaque fois
  que les droits ne sont pas remis.
  Aucun fichier de la pose n est jamais ecrase : sauvegarde, descripteur d origine, fiche de pose et
  les deux temporaires portent le meme horodatage, teste sur ses cinq noms ; chacun est cree par un
  appel exclusif (refus si le nom est deja pris), qui tient aussi si le fichier apparait entre le
  test et la creation. Collision presente au debut : refus avant toute ecriture (exit 2), fichier
  nomme. Nom pris ensuite : la sauvegarde et les deux annexes s arretent en refus 2 (sauvegarde
  deja creee conservee pour une annexe) ; la temporaire s arrete en echec d ecriture annonce
  (sortie 1, fichier intact). Dans tous les cas le fichier etranger n est ni ecrase ni retire.
  La ligne "=> rien n a ete ecrit" n est affirmee que si cette execution n a rien cree. Apres la premiere
  creation (sauvegarde, descripteur d origine, fiche de pose ; dossier de sauvegarde neuf), un refus
  dit "web.config non modifie (aucune tentative d ecriture sur lui)" et nomme un par un les fichiers
  crees et conserves, puis le dossier de sauvegarde neuf ; tout arret (sortie 1) et tout echec d ecriture les nomment de
  meme. S il a fallu creer des parents manquants du dossier de sauvegarde, le premier d entre eux est
  nomme aussi (tout ce qui a ete cree est sous lui) ; un dossier qui existait deja n est jamais nomme.
  Pour le dossier de sauvegarde et ce premier parent, la ligne dit ce que l outil a vu -- absent
  avant sa tentative de creation, present apres le retour sans erreur de New-Item --, non qui l a
  cree : New-Item reussit sans erreur aussi quand un tiers vient de creer un parent manquant (mesure
  du 18/12, 23:58Z). Seuls les fichiers de la pose sont dits crees par cette execution (creation
  exclusive).
  Une creation de ces parents qui echoue apres en avoir cree un ou plusieurs les laisse sur disque
  alors que le dossier de sauvegarde lui-meme n existe pas (mesure du 18/12 : New-Item cree le premier
  niveau puis echoue sur un chemin de 300 caracteres) : tout arret les nomme un par un, et un refus
  n affirme pas "rien n a ete ecrit" ; son en-tete dit alors qu aucun fichier de la pose n a ete cree.
  Chaque ligne dit ce que les lectures ont etabli -- niveau absent avant la tentative ; dossier, ou
  non lisible, au moment de la lecture -- jamais qui l a cree.
  Un fichier compte comme cree par cette execution DES que sa creation exclusive reussit, avant la
  premiere ecriture : une ecriture qui echoue ensuite (sauvegarde, annexe) le dit "fichier CREE par
  cette execution, ecriture inachevee (fichier partiel, a ne pas utiliser ; conserve)" et le nomme ;
  "nom deja pris" n est dit que devant un fichier etranger present sur le disque a ce nom. Le retrait
  d une temporaire est verifie : "fichier temporaire retire" n est dit que si le fichier n est plus
  la ; s il reste (verrou, droits), une ligne "ATTENTION : fichier temporaire NON retire" le nomme et
  il rejoint les fichiers conserves.
  Une temporaire (celle de la pose comme celle du retour arriere) est relue avant le remplacement qui
  la consomme : si ses octets ne sont pas ceux que cette execution y a ecrits, ou ne se lisent pas,
  aucun geste n est tente sur web.config (echec d ecriture annonce, fichier intact pour la pose). La
  sauvegarde est relue et comparee a l original avant d etre remise. Au retrait, une temporaire dont
  le contenu relu n est pas celui de cette execution n est pas retiree : sa ligne "ATTENTION :
  fichier temporaire NON retire" dit ce qui a ete lu, et elle ne rejoint pas les fichiers de la pose.
  Un tiers qui substitue la temporaire APRES la relecture et AVANT le remplacement fait ecrire des
  octets non valides : la relecture qui suit le remplacement les voit et la sauvegarde est remise (le
  retour arriere qui echoue dit ce qu il a lu). La fenetre entre la relecture et le geste n est pas
  fermee par cet outil (reserve po-2023 du 19/12, 11:59Z ; mesure du 19/12, 19:10Z).
  Etat apres une tentative de remplacement (ecriture ou retour arriere) : le fichier est relu, avec au
  plus 5 nouvelles tentatives espaces de 500 ms (acces refuse ou verrou transitoire) ; tant que cette
  lecture n a pas reussi, un arret annonce ETAT INDETERMINE avec l adresse de la sauvegarde et celle du
  descripteur d origine, jamais "non modifie". Aucun retour arriere n est tente sur un fichier illisible.
  Empreintes par .NET : la lecture du fichier n a besoin d aucune cmdlette de module. Le module de
  droits, lui, appelle Get-Acl et Set-Acl ; si l une manque dans la session, refus avant lecture du
  fichier (exit 2) avec sa cause.
  -NowForTest (horloge factice du banc) n est honore par -Apply que sur une racine portant le marqueur
  .w277-bench-fixture : il ne peut pas faire passer la racine servie pour etre dans la fenetre.
#>
param(
    [Parameter(Mandatory = $true)][string]$Root,
    [Parameter(Mandatory = $true)][string]$ExpectedSha,
    [Parameter(Mandatory = $true)][int]$ExpectedSize,
    [string]$Name = 'Content-Security-Policy-Report-Only',
    [Parameter(Mandatory = $true)][string]$OldValue,
    [Parameter(Mandatory = $true)][string]$NewValue,
    [string]$BackupDir = '',
    [string]$AclModule = '',
    [string]$GreenLight = '',
    [switch]$Apply,
    [string]$NowForTest = ''
)

$ErrorActionPreference = 'Stop'
# Contenu du web.config tel que la DERNIERE LECTURE REUSSIE l a etabli : 'non' = intact, 'oui' = modifie.
# Des qu un remplacement est tente, et jusqu a ce que son resultat soit lu : 'indetermine-pose' ou
# 'indetermine-retour'. Un arret survenu dans cet intervalle annonce ETAT INDETERMINE avec l adresse de
# la sauvegarde et celle du descripteur d origine -- jamais "non modifie" (contre-lecture po-2023 du
# 16/12 : la relecture qui suivait le remplacement pouvait echouer, et l arret affirmait alors a tort
# que le fichier n avait pas change).
$script:Written = 'non'
$script:Bak = ''
$script:Sddl = ''
$script:Tmp = ''
# Octets que cette execution a ecrits dans la temporaire dont $script:Tmp porte le chemin (pose : le
# texte valide ; retour arriere : la sauvegarde relue). Ils sont notes AVANT le chemin. La temporaire
# est relue par rapport a eux avant tout remplacement et avant tout retrait (reserve po-2023 du
# 19/12, 11:59Z : le retrait verifiait un chemin attribue a l execution, pas un fichier).
$script:TmpBytes = $null
# Fichiers de la pose crees par CETTE execution et laisses en place (sauvegarde, descripteur d origine,
# fiche de pose), et dossier de sauvegarde apparu pendant elle. Un refus ou un arret survenu apres la
# premiere creation les nomme : "rien n a ete ecrit" n est vrai qu avant (contre-revue po-2023 du
# 17/12, 22:26Z : un refus survenu apres la sauvegarde l affirmait encore).
$script:PoseFiles = @()
# Dossier de sauvegarde absent a la lecture qui precede la tentative de creation et present apres le
# retour sans erreur de New-Item. Ce n est pas une note de creation par cette execution : la cmdlette
# reussit sans erreur aussi quand un tiers a cree un parent manquant entre les deux gestes (mesure du
# 18/12, 23:58Z ; reserve po-2023 du 18/12, 22:16Z). Les sorties disent donc l absence vue avant et
# la presence vue apres, jamais qui a cree.
$script:DirNew = ''
# Premier des niveaux qui manquaient avant la tentative (egal au dossier de sauvegarde si son parent
# existait deja) : tout ce que le geste a cree est sous lui.
$script:DirNewTop = ''
# Niveaux manquants du dossier de sauvegarde, du premier sous l ancetre deja present jusqu a -BackupDir,
# notes AVANT la tentative de creation (aucun n est un dossier a cet instant). New-Item les cree tous
# d un coup ; s il en cree un puis echoue sur le suivant (mesure du 18/12 : cible de 300 caracteres,
# premier niveau cree puis DirectoryNotFoundException), ils restent sur disque et $script:DirNew n est
# jamais renseigne. $script:DirTente = la tentative a eu lieu ; toute sortie survenue ensuite relit
# chaque niveau. Les deux lectures n etablissent qu une chose : ce niveau etait absent avant la
# tentative et il est, ou non, un dossier au moment de la lecture. Dire qu il a ete cree par cette
# execution ne s en deduit pas : une creation concurrente laisse les memes traces. La sortie dit ce
# qu elle a vu (contre-lecture po-2023 du 18/12, 15:24Z ; reserve du meme jour, 20:24Z).
$script:DirNiveaux = @()
$script:DirTente = $false
# Mention portee par la ligne d un niveau relu apres une creation interrompue (dossier present, ou
# non lisible : etat indetermine, jamais suppose absent). Elle ne dit que ce que l outil sait de lui
# meme : une ligne n est emise qu apres une tentative de creation restee sans suite et avant toute
# creation de fichier ; l existence du dossier de sauvegarde lui-meme n est pas relue sur un arret.
$script:ParentSeul = '  (creation interrompue : aucun fichier de la pose n a ete cree)'
# Dernier chemin cree par CETTE execution par une creation exclusive reussie (New-FileBytes), '' sinon.
# Contre-lecture po-2023 du 18/12, 05:24Z : la creation exclusive peut reussir et l ecriture echouer
# ensuite -- le fichier existe alors, partiel ; il est note dans les fichiers conserves DES la
# creation reussie, jamais apres l ecriture, et l echec le nomme "fichier CREE par cette
# execution" au lieu de "nom deja pris".
$script:Created = ''
trap {
    $ou = ''
    if ($script:Bak) { $ou = ' | sauvegarde de l original : ' + $script:Bak }
    if ($script:Sddl) { $ou += ' | descripteur d origine : ' + $script:Sddl }
    $controle = ' - controle immediat du site et de web.config'
    $state = 'web.config non modifie'
    if ($script:Written -eq 'oui') { $state = 'ATTENTION : l ecriture avait eu lieu' + $controle + $ou }
    elseif ($script:Written -eq 'indetermine-pose') {
        $state = 'ETAT INDETERMINE : le remplacement du web.config a ete tente et son resultat n a pas pu etre relu' + $controle + $ou
    }
    elseif ($script:Written -eq 'indetermine-retour') {
        $state = 'ETAT INDETERMINE : un retour arriere (remise de la sauvegarde) a ete tente et son resultat n a pas pu etre relu' + $controle + $ou
    }
    Remove-Temp $script:Tmp -Annoncer
    if (Kept-Files) { 'fichiers de la pose crees par cette execution et conserves : ' + (Kept-Files) }
    Kept-Dir
    ''
    'ARRET INATTENDU (1) : ' + $_.Exception.GetType().Name + ' : ' + $_.Exception.Message
    '=> ' + $state
    exit 1
}

function Sha([string]$p) { ShaBytes ([System.IO.File]::ReadAllBytes($p)) }
function ShaBytes([byte[]]$b) {
    $s = [System.Security.Cryptography.SHA256]::Create()
    $h = [System.BitConverter]::ToString($s.ComputeHash($b)).Replace('-', '').ToLowerInvariant()
    $s.Dispose()
    $h
}
# Octets du fichier, lus juste apres une tentative de remplacement. Un acces refuse ou un verrou
# transitoire (analyse du fichier remplace, indexation) fait echouer la lecture : elle est retentee,
# 6 essais espaces de 500 ms au plus. Si la derniere echoue encore, l erreur est relancee et atteint le
# trap, dont l etat est alors INDETERMINE. $script:Relance = nombre d essais echoues avant la lecture.
# Aucun retour arriere n est tente sur un fichier qu on ne peut pas lire : on remplacerait un etat
# inconnu par un autre ; l arret donne l adresse de la sauvegarde et celle du descripteur d origine.
function Read-BytesAfterAttempt([string]$p) {
    $script:Relance = 0
    while ($true) {
        try { $b = [System.IO.File]::ReadAllBytes($p); break }
        catch {
            if ($script:Relance -ge 5) { throw }
            $script:Relance++
            [System.Threading.Thread]::Sleep(500)
        }
    }
    return ,$b
}
# Niveaux du dossier de sauvegarde apparus quand la creation n est pas allee jusqu au bout
# (contre-lecture po-2023 du 18/12, 15:24Z). Relit le disque et rend deux listes : ceux qui sont des
# dossiers au moment de la lecture alors qu aucun ne l etait avant la tentative, et ceux qui ne se
# lisent pas (etat indetermine : jamais suppose absent). Rien tant que la creation n a pas ete
# tentee ; rien des que le dossier de sauvegarde existe (il est alors nomme, avec son premier parent
# manquant, par Kept-Dir et le pied d un refus). Les deux listes sortent par la valeur de la
# fonction, dans un objet : un texte ecrit sur le flux de sortie etait pris pour un chemin par les
# appelants (reserve po-2023 du 18/12, 20:24Z).
function Partiels-Dir {
    $l = @()
    $il = @()
    if (-not $script:DirTente -or $script:DirNew) { return , @{ Lu = $l; Illisible = $il } }
    foreach ($n in $script:DirNiveaux) {
        $lu = $false
        try { $lu = [bool](Test-Path -LiteralPath $n -PathType Container) } catch { $il += $n }
        if ($lu) { $l += $n }
    }
    return , @{ Lu = $l; Illisible = $il }
}
# Lignes des niveaux rendus par Partiels-Dir, pour le pied d un refus comme pour un arret (arret
# piege, echec d ecriture, retour arriere) : les dossiers presents d abord, les non lisibles ensuite.
# Une ligne dit ce que les lectures ont etabli, jamais qui a cree le niveau.
function Lignes-Partiels-Dir($r) {
    foreach ($n in @($r.Lu)) { '   niveau du dossier de sauvegarde absent avant la tentative de creation de cette execution, dossier au moment de la lecture : ' + $n + $script:ParentSeul }
    foreach ($n in @($r.Illisible)) { '   niveau du dossier de sauvegarde absent avant la tentative de creation de cette execution, NON LISIBLE au moment de la lecture (etat indetermine) : ' + $n + $script:ParentSeul }
}
# Verite des sorties (contre-revue po-2023 du 17/12, 22:26Z) : un refus survenu APRES la premiere
# creation d un fichier de la pose ne dit pas "rien n a ete ecrit". Le web.config, lui, n est pas
# modifie : aucun refus n est possible apres la premiere tentative d ecriture sur lui (tenue par le
# banc sur le texte de l outil). Ce que cette execution a cree et laisse est nomme, un par ligne.
function Refuse([string]$msg, [int]$code = 2) {
    ''
    'REFUSE (' + $code + ') : ' + $msg
    $gardes = @($script:PoseFiles)
    $r = Partiels-Dir
    $partiels = @($r.Lu)
    $illis = @($r.Illisible)
    # Un niveau qui ne se lit pas interdit d affirmer "rien n a ete ecrit" : son etat est indetermine.
    if ($gardes.Count -eq 0 -and -not $script:DirNew -and $partiels.Count -eq 0 -and $illis.Count -eq 0) { '=> rien n a ete ecrit' }
    elseif ($gardes.Count -eq 0 -and -not $script:DirNew) {
        # Des niveaux relus et rien d autre (une creation interrompue precede toujours ce refus) : cet
        # en-tete ne dit ni fichier cree, ni qui a cree le niveau.
        '=> web.config non modifie (aucune tentative d ecriture sur lui) ; aucun fichier de la pose n a ete cree ; creation du dossier de sauvegarde interrompue, relecture des niveaux qui manquaient avant la tentative :'
        Lignes-Partiels-Dir $r
    }
    else {
        '=> web.config non modifie (aucune tentative d ecriture sur lui) ; fichiers de la pose crees par cette execution et conserves :'
        foreach ($g in $gardes) { '   ' + $g }
        if ($script:DirNew) {
            '   ' + $script:DirNew + '  (dossier de sauvegarde absent avant la tentative de creation de cette execution, present apres son succes)'
            if ($script:DirNewTop -and $script:DirNewTop -ine $script:DirNew.TrimEnd('\')) { '   ' + $script:DirNewTop + '  (premier parent absent avant la tentative de creation de cette execution ; tout ce que ce geste a cree est sous lui)' }
        }
    }
    exit $code
}
function Kept-Files { return ((@($script:PoseFiles) -join ' ; ')) }
# Ligne du dossier de sauvegarde cree par cette execution (contre-lecture po-2023 du 18/12, 09:39Z :
# le refus le nommait, l arret piege et les deux sorties 1 non -- un arret survenu apres la creation
# du dossier et avant le premier fichier le laissait neuf sans le dire). Rien n est dit d un dossier
# qui existait deja. S il manquait des parents, le premier d entre eux est nomme. Les deux lignes
# disent l absence vue avant la tentative et la presence vue apres, jamais qui a cree : un retour sans
# erreur de New-Item n etablit pas la creation par cette execution (reserve po-2023 du 18/12, 22:16Z ;
# mesure du meme jour, 23:58Z). La borne "tout ce que ce geste a cree est sous lui" tient dans tous
# les cas : ce niveau est le premier qui manquait sous l ancetre deja present.
function Kept-Dir {
    if (-not $script:DirNew) {
        # Creation interrompue : les niveaux apparus sont nommes un par un (relus sur le disque).
        Lignes-Partiels-Dir (Partiels-Dir)
        return
    }
    $l = 'dossier de sauvegarde absent avant la tentative de creation de cette execution et conserve : ' + $script:DirNew
    if ($script:DirNewTop -and $script:DirNewTop -ine $script:DirNew.TrimEnd('\')) { $l += ' | parents manquants avant la tentative, depuis : ' + $script:DirNewTop }
    $l
}
# Message d un echec de creation d un fichier de la pose (contre-lecture po-2023 du 18/12, 05:24Z).
# Trois cas mesures sur le disque, jamais confondus : (1) la creation exclusive a reussi et l ecriture
# a echoue ensuite -> fichier partiel CREE par cette execution, deja compte dans les fichiers
# conserves ; (2) un fichier porte deja ce nom (apparu entre le test des cinq noms et la creation)
# -> etranger, ni ecrase ni retire ; (3) rien n existe -> rien cree. "nom deja pris" n est dit
# qu au cas 2.
function Echec-Creation([string]$quoi, [string]$p, [string]$err) {
    if ($script:Created -ceq $p) { return ($quoi + ' : fichier CREE par cette execution, ecriture inachevee (fichier partiel, a ne pas utiliser ; conserve) : ' + $err) }
    if (Test-Path -LiteralPath $p) { return ($quoi + ' non cree : nom deja pris par un fichier etranger (apparu entre le test et la creation), ni ecrase ni retire : ' + $err) }
    return ($quoi + ' non cree : rien cree (dossier non inscriptible ?) : ' + $err)
}
# Reserve po-2023 du 19/12, 11:59Z : le chemin a ete attribue a cette execution par sa creation
# exclusive, mais un tiers peut substituer le fichier avant le retrait (reproduit le 19/12, 19:10Z :
# le fichier substitue etait retire sans que la sortie le dise). Le retrait n a lieu que si la
# temporaire relue porte encore les octets que cette execution y a ecrits ; sinon le fichier reste,
# sa ligne dit ce qui a ete lu, et il ne rejoint pas les fichiers de la pose (cette execution n en a
# pas ecrit le contenu, ou n a pas pu le lire). La relecture et le retrait ne sont pas un seul geste
# du systeme : la fenetre entre les deux reste, et n est pas fermee par cet outil.
function Temp-Lue([string]$p, [byte[]]$b) {
    if ($null -eq $b) { return 'differents' }
    try { $lu = Read-BytesAfterAttempt $p } catch { return 'illisible' }
    if ([System.Convert]::ToBase64String($lu) -ceq [System.Convert]::ToBase64String($b)) { return 'identiques' }
    return 'differents'
}
# Retrait d une temporaire (contre-lecture po-2023 du 18/12, 05:24Z) : le retrait est VERIFIE. La
# ligne "fichier temporaire retire" n est dite que si le fichier n est plus la ; s il reste
# (verrou, droits), il est nomme, ajoute aux fichiers conserves, et jamais oublie. Le trap annonce
# (-Annoncer), les fins d echec d ecriture non (seul un reste est signale).
function Remove-Temp([string]$p, [switch]$Annoncer) {
    if (-not $p -or $script:Tmp -cne $p) { return }
    if (-not (Test-Path -LiteralPath $p)) { $script:Tmp = ''; return }
    $lu = Temp-Lue $p $script:TmpBytes
    if ($lu -cne 'identiques') {
        $vu = 'contenu different de celui que cette execution y a ecrit'
        if ($lu -ceq 'illisible') { $vu = 'contenu non lisible apres les essais de lecture' }
        'ATTENTION : fichier temporaire NON retire (' + $vu + ') : ' + $p
        $script:Tmp = ''
        return
    }
    Remove-Item -LiteralPath $p -Force -ErrorAction SilentlyContinue
    if (Test-Path -LiteralPath $p) {
        'ATTENTION : fichier temporaire NON retire (toujours present apres le retrait) : ' + $p
        if (@($script:PoseFiles) -notcontains $p) { $script:PoseFiles = @($script:PoseFiles) + $p }
    }
    elseif ($Annoncer) { 'fichier temporaire retire : ' + $p }
    $script:Tmp = ''
}
# Creation EXCLUSIVE (contre-revue po-2023 du 17/12) : rien de la pose n ecrase jamais un fichier
# existant. Sauvegarde, annexes et temporaires du dossier de sauvegarde sont creees par des appels qui
# refusent un nom deja pris (FileMode CreateNew ; Copy-NewFile passe par New-FileBytes depuis la
# contre-lecture po-2023 du 18/12 : File.Copy cree puis copie, une copie interrompue pouvait laisser
# une sauvegarde partielle non nommee), en un seul geste du systeme : le test d existence qui precede
# n est qu un refus lisible, pas la garde. Une ecriture par WriteAllText ou WriteAllBytes ecrase ;
# Copy-Item ecrase aussi un fichier ordinaire deja present.
# Le chemin d un fichier cree par New-FileBytes rejoint les fichiers conserves DES que la creation
# exclusive a reussi, avant la premiere ecriture (contre-lecture po-2023 du 18/12, 05:24Z) : une
# ecriture qui echoue ensuite laisse un fichier partiel, cree par cette execution, deja nomme.
function New-FileBytes([string]$p, [byte[]]$b) {
    $script:Created = ''
    $f = [System.IO.File]::Open($p, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
    $script:Created = $p
    $script:PoseFiles = @($script:PoseFiles) + $p
    try { $f.Write($b, 0, $b.Length) } finally { $f.Close() }
}
function New-FileText([string]$p, [string]$t) {
    New-FileBytes $p ((New-Object System.Text.UTF8Encoding($false)).GetBytes($t))
}
function Copy-NewFile([string]$src, [string]$dst) {
    New-FileBytes $dst ([System.IO.File]::ReadAllBytes($src))
}
function Open-NewFile([string]$p) {
    [System.IO.File]::Open($p, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
}
function Check-Name([string]$n) {
    if (-not $n -or $n -cne $n.Trim()) { Refuse '-Name est vide ou porte un espace au debut ou a la fin' 2 }
    if ($n -cnotmatch '^[A-Za-z0-9!#$%*+.^_|~-]+$') { Refuse ('-Name n est pas un jeton d en-tete HTTP (lettres, chiffres et ! # $ % * + . ^ _ | ~ - seulement ; ni espace, ni apostrophe, ni guillemet) : ' + $n) 2 }
}
function Check-Value([string]$v, [string]$label) {
    if (-not $v -or $v.Trim().Length -eq 0) { Refuse ($label + ' est vide') 2 }
    if ($v -cne $v.Trim()) { Refuse ($label + ' porte un espace au debut ou a la fin') 2 }
    if ($v -notmatch '^[\x20-\x7E]+$') { Refuse ($label + ' porte un caractere hors ASCII imprimable') 2 }
    if ($v -match '[<>&"]') { Refuse ($label + ' porte < > & ou " : impossible dans un attribut XML') 2 }
}
function Check-CspValue([string]$v, [string]$label) {
    if ($v -notmatch '(^|;\s*)default-src ') { Refuse ($label + ' ne porte pas de directive default-src') 2 }
    if ($v -match ';\s*;') { Refuse ($label + ' porte une directive vide (deux ; de suite)') 2 }
    if ($v -match ';\s*$') { Refuse ($label + ' se termine par un ; - directive vide') 2 }
}

# Count structural differences between two XML trees and count changed attribute values.
function Compare-Trees($a, $b) {
    if ($a.NodeType -ne $b.NodeType) { return 1 }
    if ($a.NodeType -eq [System.Xml.XmlNodeType]::Element) {
        $d = 0
        if ($a.get_Name() -cne $b.get_Name()) { $d++ }
        $aa = @($a.Attributes); $ab = @($b.Attributes)
        if ($aa.Count -ne $ab.Count) { $d++ }
        for ($i = 0; $i -lt [Math]::Min($aa.Count, $ab.Count); $i++) {
            if ($aa[$i].get_Name() -cne $ab[$i].get_Name()) { $d++ }
            elseif ($aa[$i].Value -cne $ab[$i].Value) {
                $script:anDiff++
                $script:anDiffWhere = $a.get_Name() + '/' + $aa[$i].get_Name()
            }
        }
        $ka = @($a.ChildNodes); $kb = @($b.ChildNodes)
        if ($ka.Count -ne $kb.Count) { $d++ }
        else { for ($i = 0; $i -lt $ka.Count; $i++) { $d = $d + (Compare-Trees $ka[$i] $kb[$i]) } }
        return $d
    }
    if ($a.Value -cne $b.Value) { return 1 }
    return 0
}

# W2-122 : ce que -Apply refuserait, dit par l essai a blanc (appelee seulement sans -Apply). Les sept
# refus que -Apply lit avant le premier fichier de la pose sont relus ici, dans le meme ordre et avec
# les memes motifs ; rien n est cree pour le savoir, et la sortie reste 0 : un essai a blanc qui annonce
# un refus n est pas un refus. Six precedent sa tentative de creation du dossier de sauvegarde ; le
# septieme (chemin deja present qui n est pas un dossier) la suit et ne refuse que sur un chemin deja
# present, donc sans rien avoir cree. Ce sont des lectures a l instant de l essai : -Apply relit l horloge
# et le disque au moment de la pose, et la reference du feu vert n est verifiee par personne. Une entree
# que cet essai ne lit pas (horloge factice ou chemin de sauvegarde illisible) est dite non lue : -Apply
# s arreterait dessus (sortie 1) s il allait jusqu a elle. Tout refus de -Apply qui ne depend que des
# arguments a sa lecture ici ; le banc (cas C62) tient l egalite des motifs annonces et des refus reels,
# et le compte des deux cotes.
function Annonce-Gardes {
    $refusA = @()
    $arretA = ''
    # L horloge, lue comme -Apply la lit en premier : factice (-NowForTest), sinon reelle.
    $nowA = [DateTimeOffset]::UtcNow
    $horlogeA = 'reelle : -Apply la relit au moment de la pose'
    if ($NowForTest) {
        $horlogeA = 'factice : -NowForTest'
        try {
            $tA = [DateTime]::ParseExact($NowForTest, 'yyyy-MM-dd HH:mm', [System.Globalization.CultureInfo]::InvariantCulture)
            $nowA = New-Object DateTimeOffset($tA, [TimeSpan]::Zero)
        } catch { $arretA = 'horloge factice -NowForTest (' + $_.Exception.GetBaseException().GetType().Name + ')' }
    }
    if ($arretA) {
        # -Apply lit l horloge factice avant toute garde : il n irait pas plus loin.
        $fenetreA = 'non lue par cet essai'
        $feuA = 'non lue par cet essai (-Apply s arrete avant, sur l horloge factice)'
        $dossierA = 'non lue par cet essai (-Apply s arrete avant, sur l horloge factice)'
        $marqueurA = 'non lue par cet essai (-Apply s arrete avant, sur l horloge factice)'
    } else {
        # Garde 1 : la fenetre de pose.
        if ($nowA.Hour -ge 5) { $refusA += ('hors de la fenetre de pose 00:00-05:00Z (horloge ' + $nowA.ToString('yyyy-MM-dd HH:mm') + 'Z)') }
        $fenetreA = 'hors de la fenetre 00:00-05:00Z'
        if ($nowA.Hour -lt 5) { $fenetreA = 'dans la fenetre 00:00-05:00Z' }
        $fenetreA += ' (horloge ' + $nowA.ToString('yyyy-MM-dd HH:mm') + 'Z, ' + $horlogeA + ')'
        # Garde 2 : le feu vert.
        $feuKoA = (-not $GreenLight -or $GreenLight -notmatch '^[\x21-\x7E]+$')
        if ($feuKoA) { $refusA += '-Apply exige -GreenLight (reference du feu vert nomme, ASCII imprimable sans espace)' }
        if (-not $GreenLight) { $feuA = 'absent de la commande' }
        elseif ($GreenLight -notmatch '^[\x21-\x7E]+$') { $feuA = $GreenLight + ' -- pas ASCII imprimable sans espace' }
        else { $feuA = $GreenLight + ' -- ASCII imprimable sans espace ; reference verifiee par personne (l outil l ecrit dans sa sortie de -Apply et dans la fiche de pose)' }
        # Garde 3 : le dossier de sauvegarde est fourni.
        if (-not $BackupDir) { $refusA += '-Apply exige -BackupDir (dossier de sauvegarde hors de l arbre servi)' }
        # Garde 4 : l horloge factice n est honoree que sur une racine portant le marqueur du banc.
        $testMarkerA = Join-Path $Root '.w277-bench-fixture'
        $marqueurA = 'sans objet : pas de -NowForTest, -Apply lit l horloge reelle'
        if ($NowForTest) {
            if (-not (Test-Path -LiteralPath $testMarkerA -PathType Leaf)) {
                $refusA += '-NowForTest est reserve au banc : la racine ne porte pas le marqueur .w277-bench-fixture (horloge reelle imposee)'
                $marqueurA = 'absent de la racine, alors que -NowForTest est fourni'
            } else { $marqueurA = 'present a la racine : -Apply accepte l horloge factice' }
        }
        # Gardes 5 a 7 : le chemin du dossier de sauvegarde, resolu comme -Apply le resout. Un chemin que cet
        # essai ne lit pas est dit non lisible : -Apply s arreterait dessus (sortie 1) si aucune garde
        # anterieure ne refusait. Un dossier absent n est pas cree ici : -Apply tenterait de le creer.
        $dossierA = 'absent de la commande'
        if ($BackupDir) {
            $backupA = ''
            $typeA = ''
            try { $backupA = [System.IO.Path]::GetFullPath($BackupDir) } catch { $typeA = $_.Exception.GetBaseException().GetType().Name }
            if ($typeA) {
                $dossierA = 'non lisible par cet essai (' + $typeA + ')'
                if ($refusA.Count -eq 0) { $arretA = 'chemin -BackupDir (' + $typeA + ')' }
            } else {
                $rootVolA = [System.IO.Path]::GetPathRoot($Root)
                $bakVolA = [System.IO.Path]::GetPathRoot($backupA)
                $bakNoSlashA = $backupA.TrimEnd('\')
                if (-not $bakVolA -or ($bakVolA -ine $rootVolA)) {
                    $refusA += ('-BackupDir doit etre sur le volume du webroot (' + $rootVolA + ') : ' + $bakVolA)
                    $dossierA = $backupA + ' -- autre volume que le webroot (' + $bakVolA + ' au lieu de ' + $rootVolA + ')'
                } elseif ($bakNoSlashA -eq $Root -or $bakNoSlashA.StartsWith($Root + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
                    $refusA += '-BackupDir est dans l arbre servi'
                    $dossierA = $backupA + ' -- dans l arbre servi'
                } else {
                    $existeA = Test-Path -LiteralPath $backupA
                    if ($existeA -and -not (Test-Path -LiteralPath $backupA -PathType Container)) {
                        $refusA += '-BackupDir n est pas un dossier'
                        $dossierA = $backupA + ' -- present et n est pas un dossier'
                    } elseif ($existeA) { $dossierA = $backupA + ' -- dossier deja present, sur le volume du webroot, hors de l arbre servi' }
                    else { $dossierA = $backupA + ' -- absent a la lecture : -Apply tenterait de le creer (premiere creation de la pose ; un echec de creation est un arret 1)' }
                }
            }
        }
    }
    ''
    'ce que -Apply refuserait de ces arguments -- gardes de -Apply relues par cet essai a blanc, dans l ordre ou -Apply les lit ; rien n a ete cree pour le savoir :'
    '  fenetre de pose       : ' + $fenetreA
    '  feu vert              : ' + $feuA
    '  dossier de sauvegarde : ' + $dossierA
    '  marqueur du banc      : ' + $marqueurA
    if ($arretA) { '=> -Apply s arreterait en sortie 1 (ARRET INATTENDU), avant toute creation, sur une entree qu il ne lit pas : ' + $arretA }
    elseif ($refusA.Count -eq 0) { '=> -Apply ne refuserait sur aucune des gardes lues ici' }
    else {
        '=> -Apply refuserait (sortie 2) sur ' + $refusA.Count + ' garde(s), dans l ordre ou il les lit ; la premiere l arreterait, avant toute creation. Motifs tels que -Apply les ecrirait :'
        foreach ($rA in @($refusA)) { '  REFUSERAIT (2) : ' + $rA }
    }
    'non annonce ici, ne se sait qu au moment de la pose : l horloge et le disque sont relus par -Apply ; un fichier de la pose du meme horodatage deja pris ; web.config modifie depuis cet essai ; un echec d ecriture (retour arriere alors tente et relu).'
    'non verifie par l outil : la reference du feu vert -- il l ecrit dans sa sortie de -Apply et dans la fiche de pose, sans la controler.'
}

$mode = 'DRY-RUN (aucune ecriture)'
if ($Apply) { $mode = 'APPLY' }
'horloge ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion + ' | mode ' + $mode

Check-Name $Name
Check-Value $OldValue 'OldValue'
Check-Value $NewValue 'NewValue'
$isCsp = ($Name -like 'Content-Security-Policy*')
if ($isCsp) {
    Check-CspValue $OldValue 'OldValue'
    Check-CspValue $NewValue 'NewValue'
}
if ($OldValue -ceq $NewValue) { Refuse 'OldValue egale NewValue : rien a remplacer' 2 }
'entree : <add name="' + $Name + '"> de <customHeaders>'

if (-not $AclModule) { $AclModule = Join-Path $PSScriptRoot '2398-acl-preserve.ps1' }
if (-not (Test-Path -LiteralPath $AclModule -PathType Leaf)) { Refuse ('module de descripteur absent : ' + $AclModule + ' (-AclModule : 2398-acl-preserve.ps1, par defaut a cote de l outil)') 2 }
. $AclModule
# Le module de droits appelle Get-Acl et Set-Acl. Leur absence se refuse ici, avant toute lecture du
# fichier, avec sa cause (cas constate le 16/12 : Windows PowerShell 5.1 lance via un tiers depuis
# PowerShell 7 herite un PSModulePath ou ces cmdlettes sont introuvables).
foreach ($cmd in 'Get-Acl', 'Set-Acl') {
    if (-not (Get-Command -Name $cmd -ErrorAction SilentlyContinue)) {
        Refuse ('cmdlette ' + $cmd + ' introuvable dans cette session : le module de droits ne peut ni lire ni remettre les droits. Cas constate : Windows PowerShell 5.1 lance via un tiers depuis PowerShell 7 (PSModulePath herite). Relancer powershell.exe sans intermediaire.') 2
    }
}

$Root = (Resolve-Path -LiteralPath $Root).ProviderPath.TrimEnd('\')
$cfg = Join-Path $Root 'web.config'
'webroot : ' + $Root
if (-not (Test-Path -LiteralPath $cfg -PathType Leaf)) { Refuse ('web.config absent : ' + $cfg) 2 }
if (-not (Test-Path -LiteralPath (Join-Path $Root 'bin\DotNetNuke.dll'))) { Refuse ('pas une racine DNN (bin\DotNetNuke.dll absent) : ' + $Root) 2 }

$oldBytes = [System.IO.File]::ReadAllBytes($cfg)
$fi = Get-Item -LiteralPath $cfg
$origSha = (Sha $cfg)
'web.config : ' + $oldBytes.Length + ' o | ' + $fi.LastWriteTimeUtc.ToString('yyyy-MM-dd HH:mm:ss') + 'Z | sha256 ' + $origSha
if ($oldBytes.Length -ne $ExpectedSize) { Refuse ('taille ' + $oldBytes.Length + ' o au lieu de ' + $ExpectedSize + ' attendus (epingle)') 2 }
if ($origSha -cne $ExpectedSha.ToLowerInvariant()) { Refuse ('sha256 ' + $origSha + ' au lieu de ' + $ExpectedSha.ToLowerInvariant() + ' attendu (epingle)') 2 }

if ($oldBytes.Length -lt 3 -or $oldBytes[0] -ne 0xEF -or $oldBytes[1] -ne 0xBB -or $oldBytes[2] -ne 0xBF) { Refuse 'encodage attendu : UTF-8 avec BOM' 2 }
$enc = New-Object System.Text.UTF8Encoding($false, $true)
try { $text = $enc.GetString($oldBytes, 3, $oldBytes.Length - 3) } catch { Refuse ('UTF-8 non decodable : ' + $_.Exception.Message) 2 }
$bom = [byte[]](0xEF, 0xBB, 0xBF)
$roundTrip = [byte[]]($bom + $enc.GetBytes($text))
if ([System.Convert]::ToBase64String($roundTrip) -ne [System.Convert]::ToBase64String($oldBytes)) { Refuse 'aller-retour UTF-8 non identique : ecriture refusee' 2 }
# Fins de ligne comptees par FORME. Un document a un CR isole et un LF isole a autant de CR que de LF :
# l'egalite des deux nombres ne prouvait pas l'homogeneite (contre-lecture po-2023 du 16/12).
$crlfN = ([regex]::Matches($text, "`r`n")).Count
$crAloneN = ([regex]::Matches($text, "`r")).Count - $crlfN
$lfAloneN = ([regex]::Matches($text, "`n")).Count - $crlfN
$nForms = 0
foreach ($cnt in $crlfN, $crAloneN, $lfAloneN) { if ($cnt -gt 0) { $nForms++ } }
if ($nForms -gt 1) { Refuse ('fins de ligne mixtes (CRLF ' + $crlfN + ' / CR seul ' + $crAloneN + ' / LF seul ' + $lfAloneN + ')') 2 }
'encodage : UTF-8 avec BOM | fins de ligne : CRLF ' + $crlfN + ' / CR seul ' + $crAloneN + ' / LF seul ' + $lfAloneN

$NameEsc = [regex]::Escape($Name)
$chOff = $text.IndexOf('<customHeaders', [System.StringComparison]::Ordinal)
if ($chOff -lt 0) { Refuse 'zone <customHeaders> introuvable dans le document' 2 }
$chEnd = $text.IndexOf('</customHeaders', [System.StringComparison]::Ordinal)
if ($chEnd -lt $chOff) { Refuse 'balise de fin </customHeaders> introuvable ou avant la balise d ouverture' 2 }
$zone = $text.Substring($chOff, $chEnd - $chOff)
$rxAdd = [regex]('<add\b[^>]*\bname\s*=\s*"' + $NameEsc + '"[^>]*>')
$adds = @($rxAdd.Matches($zone))
if ($adds.Count -ne 1) { Refuse ('' + $adds.Count + ' balise(s) <add> du nom (attendu 1)') 2 }
$m = $adds[0]
$tagTxt = $m.Value
if (-not $tagTxt.TrimEnd().EndsWith('/>')) { Refuse 'la balise <add> n est pas auto-fermante' 2 }
$after = $zone.Substring($m.Index + $m.Length)
if ([regex]::IsMatch($after, '<remove\b[^>]*\bname\s*=\s*"' + $NameEsc + '"')) { Refuse ('<remove> du nom APRES le <add> : en-tete non servi') 2 }
if ([regex]::IsMatch($after, '<clear\b')) { Refuse '<clear> APRES le <add> : les entrees posees avant lui sont retirees - en-tete non servi' 2 }
$rxVal = [regex]'\bvalue\s*=\s*"([^"]*)"'
$vm = $rxVal.Match($tagTxt)
if (-not $vm.Success) { Refuse 'attribut value introuvable dans la balise <add>' 2 }
$curVal = $vm.Groups[1].Value
if ($curVal -ceq $NewValue) {
    ''
    'DEJA A LA VALEUR : la valeur servie est deja la valeur cible - rien a faire'
    '=> rien n a ete ecrit (sortie 0)'
    exit 0
}
if ($curVal -cne $OldValue) { Refuse 'la valeur servie dans web.config differe de -OldValue (epingle)' 2 }

$absTag = $chOff + $m.Index
$valIdx = $vm.Groups[1].Index
$valLen = $vm.Groups[1].Length
$newTag = $tagTxt.Substring(0, $valIdx) + $NewValue + $tagTxt.Substring($valIdx + $valLen)
$newText = $text.Substring(0, $absTag) + $newTag + $text.Substring($absTag + $tagTxt.Length)

# 1) retrait de l'edition = texte d'origine
$back = $newText.Substring(0, $absTag) + $tagTxt + $newText.Substring($absTag + $newTag.Length)
if ($back -cne $text) { Refuse 'le retrait de l edition ne redonne pas le texte d origine' 2 }

# 2) occurrences de la nouvelle valeur : une seule
if (([regex]::Matches($newText, [regex]::Escape($NewValue))).Count -ne 1) { Refuse 'la nouvelle valeur n apparait pas exactement une fois dans le texte resultant' 2 }

# 3) XML avant / apres
$xml = New-Object System.Xml.XmlDocument; $xml.XmlResolver = $null; $xml.PreserveWhitespace = $true
try { $xml.LoadXml($text) } catch { Refuse ('XML d origine non analysable : ' + $_.Exception.Message) 2 }
$newXml = New-Object System.Xml.XmlDocument; $newXml.XmlResolver = $null; $newXml.PreserveWhitespace = $true
try { $newXml.LoadXml($newText) } catch { Refuse ('texte resultant non analysable : ' + $_.Exception.Message) 2 }
$elemOld = @($xml.SelectNodes('//*')).Count; $elemNew = @($newXml.SelectNodes('//*')).Count
$attrOld = @($xml.SelectNodes('//@*')).Count; $attrNew = @($newXml.SelectNodes('//@*')).Count
if ($elemNew -ne $elemOld) { Refuse ('nombre d elements ' + $elemOld + ' -> ' + $elemNew) 2 }
if ($attrNew -ne $attrOld) { Refuse ('nombre d attributs ' + $attrOld + ' -> ' + $attrNew) 2 }
# Sous <customHeaders>, quel que soit le style de guillemets (un <remove name='...'> est invisible
# aux regex a guillemets doubles) : un seul <add> porte le nom ; tout autre enfant qui le porte est
# un <remove> situe AVANT cet <add>. Les noms de balises sont sensibles a la casse : seuls les
# minuscules add, remove et clear sont connus.
$chNodes = @($xml.SelectNodes('//customHeaders'))
if ($chNodes.Count -ne 1) { Refuse ('XML : ' + $chNodes.Count + ' element(s) <customHeaders> (attendu 1)') 2 }
$kids = @($chNodes[0].ChildNodes)
$addAt = -1
$shapeErr = ''
for ($i = 0; $i -lt $kids.Count -and -not $shapeErr; $i++) {
    $k = $kids[$i]
    if ($k.NodeType -ne [System.Xml.XmlNodeType]::Element) { continue }
    $kn = $k.get_Name()
    if ($kn -ceq 'add' -and $k.GetAttribute('name') -ceq $Name) {
        if ($addAt -ge 0) { $shapeErr = 'XML : deux <add> portent le nom ' + $Name }
        else { $addAt = $i }
    }
    elseif ($k.GetAttribute('name') -ceq $Name) {
        if ($kn -cne 'remove' -or $addAt -ge 0) { $shapeErr = 'XML : <' + $kn + '> portant le nom ' + $Name + ' apres ou hors motif (<add> en position ' + $addAt + ', cet enfant en position ' + $i + ')' }
    }
}
if ($shapeErr) { Refuse $shapeErr 2 }
if ($addAt -lt 0) { Refuse ('XML : aucun <add> de <customHeaders> ne porte le nom ' + $Name) 2 }
$script:anDiff = 0; $script:anDiffWhere = ''
$struct = Compare-Trees $xml.DocumentElement $newXml.DocumentElement
if ($struct -ne 0) { Refuse ('structure differente (' + $struct + ' difference(s))') 2 }
if ($script:anDiff -ne 1 -or $script:anDiffWhere -cne 'add/value') { Refuse ('attendu une seule valeur d attribut changee sur add/value, vu ' + $script:anDiff + ' (' + $script:anDiffWhere + ')') 2 }
$newAdd = $newXml.SelectSingleNode("//customHeaders/add[@name='" + $Name + "']")
if (-not $newAdd -or $newAdd.GetAttribute('value') -cne $NewValue) { Refuse 'l add du texte resultant ne porte pas la nouvelle valeur' 2 }

# 4) une seule ligne changee -- lignes comptees comme le fait XML : CRLF, CR seul ou LF seul (un
# document a CR seuls fait plus d une ligne, et la ligne du <add> n est pas la premiere)
$eolRx = '\r\n|\r|\n'
$oldLines = [regex]::Split($text, $eolRx)
$newLines = [regex]::Split($newText, $eolRx)
if ($oldLines.Count -ne $newLines.Count) { Refuse ('nombre de lignes ' + $oldLines.Count + ' -> ' + $newLines.Count) 2 }
$changed = @()
for ($i = 0; $i -lt $oldLines.Count; $i++) { if ($oldLines[$i] -cne $newLines[$i]) { $changed += ($i + 1) } }
$lineNo = ([regex]::Matches($text.Substring(0, $absTag + $valIdx), $eolRx)).Count + 1
if ($changed.Count -ne 1 -or $changed[0] -ne $lineNo) { Refuse ('lignes modifiees ' + ($changed -join ',') + ' au lieu de la seule ligne ' + $lineNo) 2 }

$newBytes = [byte[]]($bom + $enc.GetBytes($newText))
$newSha = ShaBytes $newBytes
$valOldSha = ShaBytes ($enc.GetBytes($OldValue))
$valNewSha = ShaBytes ($enc.GetBytes($NewValue))
''
'valeur actuelle : ' + $OldValue.Length + ' c | sha256 ' + $valOldSha.Substring(0, 16)
'valeur cible    : ' + $NewValue.Length + ' c | sha256 ' + $valNewSha.Substring(0, 16)
'ligne modifiee  : ' + $lineNo + ' (une seule)'
'controle du texte resultant : XML analysable | elements ' + $elemOld + ' -> ' + $elemNew + ' | attributs ' + $attrOld + ' -> ' + $attrNew + ' | une seule valeur d attribut changee (add/value) | retrait de l edition = texte d origine'
'taille : ' + $oldBytes.Length + ' o -> ' + $newBytes.Length + ' o (+' + ($newBytes.Length - $oldBytes.Length) + ')'
'empreinte du fichier resultant : sha256 ' + $newSha

if (-not $Apply) {
    ''
    'DRY-RUN : rien n a ete ecrit'
    'effet de bord annonce de -Apply : redemarrage du domaine d application du site (pas d iisreset)'
    'retour arriere : Copie de la sauvegarde vers web.config (Copy-Item -Force sur le fichier existant), puis relecture HTTP'
    try {
        Annonce-Gardes
    } catch {
        'ce que -Apply refuserait : NON LU par cet essai (' + $_.Exception.GetBaseException().GetType().Name + ') -- les gardes de -Apply restent a lire par -Apply lui-meme'
    }
    exit 0
}

# ---------------------------------------------------------------- apply
$nowUtc = [DateTimeOffset]::UtcNow
if ($NowForTest) {
    $t = [DateTime]::ParseExact($NowForTest, 'yyyy-MM-dd HH:mm', [System.Globalization.CultureInfo]::InvariantCulture)
    $nowUtc = New-Object DateTimeOffset($t, [TimeSpan]::Zero)
}
if ($nowUtc.Hour -ge 5) { Refuse ('hors de la fenetre de pose 00:00-05:00Z (horloge ' + $nowUtc.ToString('yyyy-MM-dd HH:mm') + 'Z)') 2 }
if (-not $GreenLight -or $GreenLight -notmatch '^[\x21-\x7E]+$') { Refuse '-Apply exige -GreenLight (reference du feu vert nomme, ASCII imprimable sans espace)' 2 }
if (-not $BackupDir) { Refuse '-Apply exige -BackupDir (dossier de sauvegarde hors de l arbre servi)' 2 }
$testMarker = Join-Path $Root '.w277-bench-fixture'
if ($NowForTest -and -not (Test-Path -LiteralPath $testMarker -PathType Leaf)) {
    Refuse '-NowForTest est reserve au banc : la racine ne porte pas le marqueur .w277-bench-fixture (horloge reelle imposee)' 2
}
$BackupDir = [System.IO.Path]::GetFullPath($BackupDir)
$rootVol = [System.IO.Path]::GetPathRoot($Root)
$bakVol = [System.IO.Path]::GetPathRoot($BackupDir)
if (-not $bakVol -or ($bakVol -ine $rootVol)) { Refuse ('-BackupDir doit etre sur le volume du webroot (' + $rootVol + ') : ' + $bakVol) 2 }
$bakNoSlash = $BackupDir.TrimEnd('\')
if ($bakNoSlash -eq $Root -or $bakNoSlash.StartsWith($Root + '\', [System.StringComparison]::OrdinalIgnoreCase)) { Refuse '-BackupDir est dans l arbre servi' 2 }
$dirExisted = Test-Path -LiteralPath $BackupDir
if (-not $dirExisted) {
    # Premier ancetre deja present (contre-lecture po-2023 du 18/12, 09:39Z) : New-Item cree aussi
    # tout ce qui manque entre cet ancetre et -BackupDir.
    $dirAnchor = $bakNoSlash
    while ($dirAnchor -and -not (Test-Path -LiteralPath $dirAnchor -PathType Container)) { $dirAnchor = Split-Path -Parent $dirAnchor }
    # Niveaux qui manquent, du premier sous l ancetre jusqu a -BackupDir, notes avant la tentative.
    $dirNiv = $bakNoSlash
    while ($dirNiv -and $dirNiv -ine $dirAnchor) { $script:DirNiveaux = @($dirNiv) + $script:DirNiveaux; $dirNiv = Split-Path -Parent $dirNiv }
    $script:DirTente = $true
    # Un retour sans erreur de cette cmdlette ne dit pas qui a cree les niveaux : elle reussit aussi si
    # un tiers vient de creer un parent manquant (mesure du 18/12, 23:58Z). Elle refuse une cible deja
    # presente (sans -Force) : l arret piege qui suit nomme alors les niveaux relus (creation interrompue).
    New-Item -ItemType Directory -Path $BackupDir | Out-Null
}
if (-not (Test-Path -LiteralPath $BackupDir -PathType Container)) { Refuse '-BackupDir n est pas un dossier' 2 }
if (-not $dirExisted) { $script:DirNew = $BackupDir }
# Le premier des niveaux qui manquaient (egal au dossier de sauvegarde si son parent existait) : tout ce
# que le geste a cree est sous lui.
if ($script:DirNew) {
    $script:DirNewTop = $BackupDir.TrimEnd('\')
    $dirWalk = $script:DirNewTop
    while ($dirWalk -and $dirWalk -ine $dirAnchor) { $script:DirNewTop = $dirWalk; $dirWalk = Split-Path -Parent $dirWalk }
}
$stamp = [DateTimeOffset]::UtcNow.ToString('yyyy-MM-ddTHHmmssZ')
$bak = Join-Path $BackupDir ('web.config.' + $stamp + '.bak')
$sddlFile = Join-Path $BackupDir ('web.config.' + $stamp + '.acl.sddl')
$poseFile = Join-Path $BackupDir ('web.config.' + $stamp + '.pose.txt')
# Noms tmpPose / tmpRetour et non tmp / tmp2 : au niveau du script, $script:Tmp et $tmp sont LA MEME
# variable (les noms sont insensibles a la casse) ; remettre l appartenance a vide vidait le chemin.
$tmpPose = Join-Path $BackupDir ('web.config.' + $stamp + '.tmp')
$tmpRetour = Join-Path $BackupDir ('web.config.' + $stamp + '.rollback.tmp')
# Les CINQ noms de l horodatage sont testes, pas seulement la sauvegarde : un .bak absent ne dit pas
# que l horodatage est libre, et une annexe ou une temporaire restee la serait ecrasee (contre-revue
# po-2023 du 17/12). La garde reelle est la creation exclusive qui suit.
foreach ($c in @($bak, $sddlFile, $poseFile, $tmpPose, $tmpRetour)) {
    if (Test-Path -LiteralPath $c) { Refuse ('un fichier de la pose du meme horodatage existe deja, rien n est ecrase : ' + $c) 2 }
}
$nowBytes = [System.IO.File]::ReadAllBytes($cfg)
if ([System.Convert]::ToBase64String($nowBytes) -ne [System.Convert]::ToBase64String($oldBytes)) { Refuse 'web.config a change pendant l analyse - relancer' 2 }
$stepErr = ''
try { Copy-NewFile $cfg $bak } catch { $stepErr = $_.Exception.Message }
if ($stepErr) { Refuse (Echec-Creation 'sauvegarde' $bak $stepErr) 2 }
$script:Bak = $bak
if ((Sha $bak) -cne $origSha) { Refuse 'sauvegarde non identique a l original (fichier conserve, a ne pas utiliser pour un retour arriere)' 2 }
'sauvegarde : ' + $bak + ' | sha256 ' + $origSha + ' (identique a l original)'

$desc0 = Get-FileDescriptor -Path $cfg
$stepErr = ''
try { New-FileText $sddlFile $desc0.Sddl } catch { $stepErr = $_.Exception.Message }
if ($stepErr) { Refuse ((Echec-Creation 'descripteur d origine' $sddlFile $stepErr) + ' | sauvegarde conservee : ' + $bak) 2 }
$script:Sddl = $sddlFile
$poseTxt = @(
    'outil            : ' + (Split-Path -Leaf $PSCommandPath) + ' sha256 ' + (Sha $PSCommandPath)
    'feu_vert         : ' + $GreenLight
    'horloge_utc      : ' + [DateTimeOffset]::UtcNow.ToString('yyyy-MM-dd HH:mm:ss') + 'Z'
    'racine           : ' + $Root
    'entree           : ' + $Name
    'avant            : ' + $oldBytes.Length + ' o | sha256 ' + $origSha
    'apres_prevu      : ' + $newBytes.Length + ' o | sha256 ' + $newSha
    'valeur_avant     : sha256 ' + $valOldSha
    'valeur_apres     : sha256 ' + $valNewSha
    'sauvegarde       : ' + $bak
) -join "`r`n"
$stepErr = ''
try { New-FileText $poseFile ($poseTxt + "`r`n") } catch { $stepErr = $_.Exception.Message }
if ($stepErr) { Refuse ((Echec-Creation 'fiche de pose' $poseFile $stepErr) + ' | sauvegarde conservee : ' + $bak) 2 }
'droits avant : ' + $desc0.RuleCount + ' entree(s) (' + $desc0.ExplicitCount + ' explicite(s)), proprietaire ' + $desc0.Owner + ', empreinte ' + $desc0.Sha256.Substring(0, 16)

# La temporaire n est dite a cette execution (donc retirable) qu APRES sa creation exclusive reussie,
# et elle n est remplacante que si, relue juste avant, elle porte encore les octets valides : un
# contenu different ou illisible arrete avant tout geste sur web.config (echec d ecriture annonce,
# fichier intact). Un tiers qui substitue la temporaire APRES cette relecture fait ecrire dans
# web.config des octets qui ne sont pas ceux valides : la relecture qui suit le remplacement les voit
# (ECHEC) et la sauvegarde est remise (reserve po-2023 du 19/12).
$script:TmpBytes = $null
$script:Tmp = ''
$writeErr = ''
try {
    $tf = Open-NewFile $tmpPose
    $script:TmpBytes = $newBytes
    $script:Tmp = $tmpPose
    try { $tf.Write($newBytes, 0, $newBytes.Length) } finally { $tf.Close() }
    $lu = Temp-Lue $tmpPose $newBytes
    if ($lu -cne 'identiques') { throw ('la temporaire relue avant le remplacement n a pas les octets valides (' + $lu + ') : remplacement non tente') }
    $script:Written = 'indetermine-pose'
    Invoke-FileReplacePreservingDescriptor -TempFile $tmpPose -Path $cfg -Descriptor0 $desc0
} catch { $writeErr = $_.Exception.Message }
Remove-Temp $tmpPose
$script:Tmp = ''
$after = Read-BytesAfterAttempt $cfg
if ($script:Relance -gt 0) { 'relecture apres la tentative d ecriture : reussie a l essai ' + ($script:Relance + 1) + ' (acces refuse ou verrou transitoire)' }
$contentOk = ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String($newBytes))
# Etat etabli par la lecture qui precede, jamais par une lecture supplementaire : elle pourrait echouer.
$intact = ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String($oldBytes))
$script:Written = 'oui'
if ($intact) { $script:Written = 'non' }
$descNow = $null
try { $descNow = Get-FileDescriptor -Path $cfg } catch { }
$descOk = (Test-FileDescriptorEqual $desc0 $descNow)
if (-not $contentOk -or -not $descOk) {
    ''
    if ($writeErr) { 'ECHEC d ecriture : ' + $writeErr }
    if (-not $contentOk) { 'ECHEC : le fichier ecrit ne correspond pas au texte valide' }
    # Etat lu juste apres la tentative d ecriture, AVANT le verdict de la remise (ligne droits :) : un
    # descripteur illisible n est pas un descripteur different (revue NanoClaw du 16/12, point 3).
    if ($null -eq $descNow) { 'ECHEC : descripteur de droits du fichier illisible apres la tentative d ecriture' }
    elseif (-not $descOk) { 'ECHEC : droits du fichier differents de ceux d avant l ecriture (lus apres la tentative)' }
    if ($intact) {
        $rights = 'droits : identiques a ceux d avant l ecriture'
        if (-not $descOk) {
            # Contenu intact mais droits differs (ou non lisibles) apres la tentative d ecriture :
            # la remise des droits est tentee et son resultat ecrit (contre-lecture po-2023 du 16/12 :
            # sortir sans la tenter laissait le fichier a droits modifies sans le dire).
            $rsErr = ''
            try { Restore-FileDescriptor -Path $cfg -Descriptor0 $desc0 } catch { $rsErr = $_.Exception.Message }
            $rsOk = $false
            try { $rsOk = (Test-FileDescriptorEqual $desc0 (Get-FileDescriptor -Path $cfg)) } catch { }
            if ($rsOk) { $rights = 'droits : identiques a ceux d avant l ecriture (remise tentee puis verifiee)' }
            elseif ($rsErr) { $rights = 'ATTENTION : droits NON remis, remise echouee (' + $rsErr + ') | descripteur d origine : ' + $sddlFile }
            else { $rights = 'ATTENTION : droits NON remis, encore differents de ceux d avant l ecriture apres la remise | descripteur d origine : ' + $sddlFile }
        }
        if (Kept-Files) { 'fichiers de la pose crees par cette execution et conserves : ' + (Kept-Files) }
        Kept-Dir
        '=> web.config non modifie (sha256 ' + $origSha + ') | ' + $rights + ' | sauvegarde conservee : ' + $bak
        exit 1
    }
    'restauration de la sauvegarde (meme chemin : remplacement atomique puis droits remis)...'
    $rbErr = ''
    try {
        # Meme regle pour la temporaire du retour arriere : le texte de la sauvegarde est lu AVANT la
        # creation exclusive, et la temporaire n est dite a cette execution qu une fois creee.
        $rbTmpBytes = [System.IO.File]::ReadAllBytes($bak)
        # La sauvegarde est relue et comparee a l original AVANT d etre ecrite dans la temporaire (elle
        # etait verifiee une seule fois, a sa creation) ; la temporaire du retour arriere est relue
        # avant le remplacement, comme celle de la pose. Un contenu different ou illisible arrete avant
        # tout geste sur web.config : rien n est remis a la place d un etat inconnu.
        if ((ShaBytes $rbTmpBytes) -cne $origSha) { throw 'la sauvegarde relue avant le retour arriere n est pas identique a l original (fichier conserve, a ne pas utiliser pour un retour arriere) : remplacement non tente' }
        $tf = Open-NewFile $tmpRetour
        $script:TmpBytes = $rbTmpBytes
        $script:Tmp = $tmpRetour
        try { $tf.Write($rbTmpBytes, 0, $rbTmpBytes.Length) } finally { $tf.Close() }
        $lu = Temp-Lue $tmpRetour $rbTmpBytes
        if ($lu -cne 'identiques') { throw ('la temporaire du retour arriere relue avant le remplacement n a pas les octets de la sauvegarde (' + $lu + ') : remplacement non tente') }
        $script:Written = 'indetermine-retour'
        Invoke-FileReplacePreservingDescriptor -TempFile $tmpRetour -Path $cfg -Descriptor0 $desc0
    } catch { $rbErr = $_.Exception.Message }
    Remove-Temp $tmpRetour
    $script:Tmp = ''
    $rbBytes = Read-BytesAfterAttempt $cfg
    if ($script:Relance -gt 0) { 'relecture apres le retour arriere : reussie a l essai ' + ($script:Relance + 1) + ' (acces refuse ou verrou transitoire)' }
    $rbContent = ((ShaBytes $rbBytes) -ceq $origSha)
    $rbDesc = $false
    try { $rbDesc = (Test-FileDescriptorEqual $desc0 (Get-FileDescriptor -Path $cfg)) } catch { }
    $script:Written = 'oui'
    if ($rbContent) { $script:Written = 'non' }
    ''
    if ($rbContent -and $rbDesc) { '=> web.config restaure : contenu et droits identiques a l original' }
    elseif ($rbContent) { 'ATTENTION : contenu restaure, MAIS les droits ne sont pas ceux d origine (ou ne se lisent plus) | descripteur d origine : ' + $sddlFile }
    else {
        # Un remplacement tente sans erreur puis un contenu relu different : la ligne dit ce qui a ete
        # lu (mesure du 19/12, 19:10Z : elle ne portait aucune cause).
        $rbVu = $rbErr
        if (-not $rbVu) { $rbVu = 'contenu relu apres le retour arriere different de l original (sha256 ' + (ShaBytes $rbBytes) + ' au lieu de ' + $origSha + ') ; sauvegarde conservee, a remettre a la main si elle est encore identique a l original' }
        'RESTAURATION ECHOUEE : ' + $rbVu
    }
    if (Kept-Files) { 'fichiers de la pose crees par cette execution et conserves : ' + (Kept-Files) }
    Kept-Dir
    'sauvegarde conservee : ' + $bak
    exit 1
}
''
'EFFECTUE : web.config modifie'
'   entree  : <add name="' + $Name + '">'
'   avant  : ' + $oldBytes.Length + ' o | sha256 ' + $origSha
'   apres  : ' + $after.Length + ' o | sha256 ' + (Sha $cfg)
'   droits  : identiques a ceux d avant - ' + $descNow.RuleCount + ' entree(s), empreinte ' + $descNow.Sha256.Substring(0, 16)
'   sauvegarde : ' + $bak + ' | descripteur : ' + $sddlFile + ' | fiche de pose : ' + $poseFile
'   feu vert   : ' + $GreenLight
'   redemarrage du domaine d application attendu (pas d iisreset)'
'   verification : en-tete ' + $Name + ' sur les pages temoins (relecture HTTP)'
'   retour arriere : sauvegarde remise en place, puis relecture HTTP'
exit 0
