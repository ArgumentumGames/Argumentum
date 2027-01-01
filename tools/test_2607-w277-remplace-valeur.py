#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc de docs/dnn/2607-w277-remplace-valeur.ps1 (W2-77, #2607) : fichiers web.config SYNTHETIQUES.

Chaque cas verifie le code de sortie, l'etat des octets et l'absence de fuite du faux secret. Les
mutants verifient que le banc VOIT l'absence d'une garde (un banc qui reussit aussi sans la garde
est inerte). Le resultat attendu est construit par le banc, pas par l'outil.

Deux cas (C43, C44) passent a l outil un module de banc derive du vrai (reserve de la contre-lecture du
16/12) : une ecriture qui echoue APRES avoir touche les droits du fichier, contenu intact -- avec le
vrai Set-Acl (C43), puis avec un faux Set-Acl qui n ecrit aucun droit (C44).
Deux autres (C45, C46 ; revue NanoClaw du 16/12) tiennent les libelles de sortie d un echec d ecriture :
un descripteur illisible juste apres la tentative (C45) est annonce illisible, non different ; un
retour arriere qui restaure le contenu sans les droits (C46) nomme le fichier du descripteur d origine.
Chaque libelle est vu absent par un mutant.
Trois cas (C47, C48, C49 ; contre-lecture po-2023 du 16/12) tiennent la relecture qui suit un
remplacement reussi quand elle echoue : le fichier est tenu en exclusif (FileShare.None) par un module
de banc derive. C47 : le verrou tient -> l arret annonce ETAT INDETERMINE avec la sauvegarde et le
descripteur d origine, jamais "non modifie", alors que le fichier EST modifie. C48 : verrou transitoire
(rendu par un runspace detache) -> la relecture reussit a un essai ulterieur et l outil termine
normalement. C49 : verrou pose apres le remplacement du retour arriere -> ETAT INDETERMINE "retour
arriere". Chaque libelle et la relance sont vus absents par un mutant.
Cinq cas de collision (C50 ; reserve de preservation po-2023 du 17/12) : pour chacune des cinq sortes
de fichiers que la pose cree sous le meme horodatage (sauvegarde, deux annexes, deux temporaires), un
fichier etranger de ce nom est deja la -> refus, dossier de sauvegarde IDENTIQUE. L horodatage etant
l horloge reelle, le banc cree une annexe de collision pour chaque seconde d une fenetre a venir.
C51 : le test des cinq noms retire, la creation exclusive refuse encore (en laissant une sauvegarde
orpheline) ; C52 : ce test ET la creation exclusive retires (double mutant, la course simulee),
l annexe etrangere est ecrasee ou retiree. C53 : temoin unitaire des quatre primitives de creation
exclusive, extraites du texte de l outil, et des trois appels qu elles remplacent (mesures sur
l hote). Un mutant tue par un plantage ou par un arret piege n est pas tue par la pose effective :
la ligne INFO MUTANTS donne la repartition des sorties, le score n en tient pas lieu de preuve.
C54 (contre-revue po-2023 du 17/12, 22:26Z) : verite de la sortie sur ce qui a ete ecrit. Le pied de
refus « => rien n a ete ecrit » etait affiche meme apres une sauvegarde restee sur disque. Desormais un
refus ne l affirme que si l execution n a rien cree ; sinon il dit que le web.config n est pas modifie
et nomme un par un les fichiers (et le dossier) crees et conserves -- compares par le banc a ce qu il
voit dans le dossier, jamais a la sortie. Le refus d empreinte de la sauvegarde est atteint par un
variant a defaut injecte (controle force a vrai) ; les arrets (sortie 1, piege ou non) nomment de meme
les fichiers conserves. Dix mutants, chacun tue par une de ces assertions.
C55 (contre-lecture po-2023 du 18/12, 05:24Z) : un fichier cree par cette execution est nomme des sa
creation. Un module de banc appelle le vrai New-FileBytes puis jette a la place de l ecriture : la
sauvegarde, une annexe ou la fiche de pose reste sur disque, partielle ; le refus dit "fichier CREE
par cette execution, ecriture inachevee" -- jamais "nom deja pris" -- et nomme exactement les
fichiers neufs du dossier. Le retrait d une temporaire est verifie : une temporaire tenue ouverte
(FileShare.Read) reste sur disque et la sortie le dit (sortie 1, "ATTENTION : fichier temporaire NON
retire", listee dans les fichiers conserves) ; deux variantes (catch qui relance vers le trap)
montrent le trap annoncant "fichier temporaire retire" seulement si la temporaire a disparu. Quatre
mutants, chacun tue par une assertion de C55 ou de C51.

C56 (contre-lecture po-2023 du 18/12, 09:39Z) : le dossier de sauvegarde cree par l execution est nomme
par tout arret. Le refus le nommait ; l arret piege et les deux sorties 1 d un echec d ecriture ne le
faisaient pas -- un arret survenu apres la creation du dossier et avant le premier fichier le laissait
neuf sans le dire. S il a fallu creer des parents manquants, le premier d entre eux est nomme aussi
(tout ce qui a ete cree est sous lui), jamais un dossier qui existait deja. L arret entre le dossier et
le premier fichier est atteint par un variant a defaut injecte (lecture remplacee par un jet). Huit
mutants, chacun tue par une assertion qui tient sur l outil (ou son variant) non mute.
C57 (meme contre-lecture, 2e point) : ordre de suivi a l interieur de New-FileBytes. Le module de C55
jette APRES le retour du vrai New-FileBytes : il n atteignait pas un enregistrement place apres
l ecriture. Un variant fait echouer l ecriture DANS la fonction, apres la creation exclusive reussie ;
deux mutants deplacent apres l ecriture l enregistrement parmi les fichiers conserves et la note de
fichier CREE par cette execution. Chacun est tue par une assertion qui tient sur le variant non mute.
C58 (contre-lecture po-2023 du 18/12, 15:24Z) : une creation de parents qui echoue apres en avoir cree un
ou plusieurs. Possibilite REPRODUITE avec la cmdlette reelle dans le PowerShell de l outil (temoin joue
par le banc) : cible de 300 caracteres sous un niveau creable -- premier niveau cree, puis echec ;
l outil non mute, -BackupDir de 300 caracteres, laisse ce niveau sur disque et l arret le nomme. Une
variante a defaut injecte (creation arretee au premier niveau, sans erreur) tient le pied du refus :
il nomme le niveau et n affirme pas "rien n a ete ecrit". Six mutants, chacun tue par une assertion qui
tient sur l outil (ou sa variante) non mute. Si le temoin ne se reproduit pas sur l hote, le banc
l ecrit et ne joue ni les assertions ni les mutants de C58.
C59 (reserve po-2023 du 18/12, 20:24Z) : un niveau qui ne se lit pas apres une creation interrompue.
Dans l outil de la 9e revision, l avertissement du catch sortait sur le flux de sortie de
Partiels-Dir, avec la liste des chemins : le pied d un refus et l arret l imprimaient comme celui d un
parent cree par cette execution, puis un second parent au chemin vide (reproduit le 18/12 a 20:59Z,
defaut injecte). Desormais Partiels-Dir rend deux listes dans un objet ; chaque niveau a sa ligne
propre, qui dit ce que les lectures etablissent -- absent avant la tentative, dossier au moment de la
lecture, ou NON LISIBLE (etat indetermine) -- et non qui l a cree ; un refus n affirme pas "rien n a
ete ecrit" tant qu un niveau ne se lit pas. Le pied d un refus qui n a que des niveaux relus a nommer
porte un en-tete propre -- aucun fichier de la pose n a ete cree --, jamais celui des fichiers crees ;
la mention de fin de ligne dit ce que l outil sait de lui-meme, non l existence du dossier de
sauvegarde. La relecture qui jette et la creation interrompue sont toutes deux injectees (aucune cause
naturelle ; celle de C58 depend de l hote) : C59 se joue sur tout hote Windows, sur un refus (sortie 2)
comme sur un arret piege (sortie 1). Dix mutants, chacun tue par une assertion qui tient sur l outil
(ou sa variante) non mute.
C60 (reserve po-2023 du 18/12, 22:16Z) : apres un New-Item reussi, le premier parent manquant etait
annonce « cree par cette execution » sur la seule base de son absence avant la tentative. Mesure du
18/12, 23:58Z (Windows PowerShell 5.1 et PowerShell 7, dossiers synthetiques) : New-Item -ItemType
Directory reussit sans erreur quand un tiers vient de creer le premier parent manquant, et refuse une
cible deja presente (sans -Force). Les libelles de la reussite disent donc ce que l outil a vu -- absent
avant la tentative, present apres -- et non qui a cree. La creation par un tiers est injectee dans le
texte de l outil, juste avant son propre New-Item : d un parent (refus apres la sauvegarde, echec d
ecriture annonce, arret piege : aucune ligne de dossier ne dit « cree par cette execution » ; celle du
premier parent garde la borne, vraie dans les deux cas), puis de la cible elle-meme (la cmdlette refuse,
l arret piege nomme les deux niveaux comme relus, jamais comme crees). Quatre mutants, chacun retablit
un libelle de la 10e revision ; tue par une assertion qui tient sur l outil (ou sa variante) non mute.
C61 (reserve po-2023 du 19/12, 11:59Z) : un tiers substitue une temporaire ou la sauvegarde pendant
l execution. Mesure du 19/12, 19:10Z sur l outil de la 11e revision : la temporaire substituee etait
retiree sans que la sortie le dise ; une temporaire du retour arriere ou une sauvegarde substituee
faisait ecrire dans web.config les octets du tiers, avec « RESTAURATION ECHOUEE : » sans cause.
Desormais une temporaire est relue avant le remplacement qui la consomme et avant son retrait, et la
sauvegarde avant d etre remise : un contenu different ou illisible arrete avant tout geste sur
web.config ; au retrait, le fichier substitue reste et sa ligne dit ce qui a ete lu. La substitution
est injectee par des modules de banc a trois endroits : avant la relecture de l outil (arret avant
tout geste), a l entree du remplacement (fenetre residuelle : les octets du tiers sont ecrits, la
relecture qui suit les voit et la sauvegarde est remise ; sur le retour arriere, la ligne d echec dit
ce qui a ete lu), au retrait (le fichier reste). Une temporaire tenue en exclusif est dite non
lisible. Depuis cette revision l absence de la garde d ordre de C51 (temporaire declaree avant sa
creation) ne se voit plus par le retrait du fichier etranger -- la relecture l interdit -- mais par
la ligne ATTENTION qui en parle comme d une temporaire de cette execution. Huit mutants, chacun tue
par une assertion qui tient sur l outil non mute.

C62 (W2-122, #2607) : l essai a blanc dit ce que -Apply refuserait de ces arguments. -Apply lit sept gardes
avant sa premiere creation (fenetre de pose, feu vert, dossier de sauvegarde fourni, marqueur du banc, puis
volume, arbre servi, nature du chemin) ; la fonction Annonce-Gardes les relit sans rien creer et ecrit les
motifs de celles qui refuseraient, dans l ordre de -Apply. Chaque scenario joue l essai a blanc PUIS -Apply
avec les memes arguments : les motifs annonces sont ceux du refus reel, la premiere garde annoncee est celle
qui arrete -Apply, le dossier du scenario est identique avant et apres l essai a blanc, et -Apply reussit
quand rien n est annonce. Une entree que l essai a blanc ne lit pas (horloge factice ou chemin illisible)
est dite non lue : -Apply s arrete dessus (sortie 1) s il allait jusqu a elle. Le texte de l outil est tenu
aussi : sept refus d un cote, sept lectures de l autre, chaque motif porte deux fois. Vingt-deux mutants
otent une lecture, un motif, l ordre, un filet ou l absence de creation a l annonce : chacun rougit une
assertion de son scenario, l outil mute sortant encore 0. Le scenario d un autre volume demande une lettre
de lecteur libre ; sans elle sur l hote, il n est pas joue ni ses deux mutants, et le banc l ecrit.

Rien ici ne lit ni n'ecrit un webroot reel : chaque passage cree son propre dossier neuf sous
<racine du checkout>/.tmp/w277-bench-<horodatage>-<pid> (ignore par git ; la racine vient de
l'emplacement du banc, jamais du repertoire courant) et ne supprime rien -- un dossier deja
present n est jamais efface (contre-lecture po-2023 du 17/12 : un dossier fixe retire
recursivement empechait le rejeu independant du banc). Avant de le creer, le banc imprime le
chemin resolu de ce dossier ; a la fin, son empreinte (fichiers, octets) : une lane qui veut le
rejouer voit ou il ecrit et combien. Puis il lance l'outil par powershell.exe -- Windows PowerShell 5.1, l'interprete du
webroot servi. Le banc maitrise le PSModulePath de cet enfant : lance depuis PowerShell 7 via un
tiers, 5.1 herite sinon le PSModulePath de pwsh 7, ou Get-FileHash, Get-Acl et Set-Acl sont
introuvables (mesure du 16/12) -- le banc testerait alors le lanceur, pas l'outil. Quand
l'environnement herite est tout de meme dans ce cas, le banc joue en plus le refus correspondant
de l'outil ; sinon il ecrit que ce cas n a pas ete joue. Hors Windows : sortie 1, aucun cas joue
(le descripteur de securite est NTFS et l'outil cible 5.1 ; un banc qui passerait ailleurs ne
prouverait rien). Processus lances un a la fois, BELOW_NORMAL : le banc peut tourner sur un siege
de production.

    python -I tools/test_2607-w277-remplace-valeur.py      # forme jouee par la CI ; sortie 0 = tout passe
"""
import datetime
import hashlib
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOL = os.path.join(ROOT, "docs", "dnn", "2607-w277-remplace-valeur.ps1")
ACL = os.path.join(ROOT, "docs", "dnn", "2398-acl-preserve.ps1")
RUN_ID = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + str(os.getpid())
BENCH = os.path.join(ROOT, ".tmp", "w277-bench-" + RUN_ID)
MARKER = ".w277-bench-fixture"
NAME = "Content-Security-Policy-Report-Only"
BLOCKING = "Content-Security-Policy"
HSTS = "Strict-Transport-Security"
OLD = ("script-src 'self' https://www.googletagmanager.com 'unsafe-inline'; "
       "connect-src 'self' https://region1.google-analytics.com; "
       "frame-src 'self' https://d426a943.sibforms.com; default-src 'self'; base-uri 'self'")
NEW = ("script-src 'self' https://www.googletagmanager.com 'unsafe-inline'; "
       "connect-src 'self' https://region1.google-analytics.com https://www.googletagmanager.com; "
       "frame-src 'self' https://d426a943.sibforms.com https://www.facebook.com; default-src 'self'; base-uri 'self'")
NO_DEFAULT = "script-src 'self'; base-uri 'self'"
SECRET = "FAKE-SECRET-MARKER"
PRIO = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
POWERSHELL = shutil.which("powershell.exe") or "powershell.exe"
ENV_CLEAN = None      # construit dans __main__ : le PSModulePath que le banc donne a l'enfant 5.1
ENV_INHERITED = None  # l'environnement recu, tel quel (temoin du contexte de lancement)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def ps(args, timeout=120, env=None):
    p = subprocess.run([POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass"] + args,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout, creationflags=PRIO,
                       env=ENV_CLEAN if env is None else env)
    return p.returncode, p.stdout.decode("utf-8", errors="replace")


def fixture(csp_tag=None, dup=False, extra_before="", extra_after="", other=""):
    if csp_tag is None:
        csp_tag = '<add name="%s" value="%s" />' % (NAME, OLD)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<configuration>',
        '  <connectionStrings>',
        '    <add name="SiteSqlServer" connectionString="Data Source=%s;Initial Catalog=FAKE" />' % SECRET,
        '  </connectionStrings>',
        '  <system.web>',
        '    <httpCookies requireSSL="true" />',
        '  </system.web>',
        '  <system.webServer>',
        '    <httpProtocol>',
        '      <customHeaders>',
        '        <remove name="X-Powered-By" />',
        '        <add name="X-Content-Type-Options" value="nosniff" />',
        '        <add name="Referrer-Policy" value="strict-origin-when-cross-origin" />',
        '        <add name="Strict-Transport-Security" value="max-age=300" />',
    ]
    if extra_before:
        lines.append('        ' + extra_before)
    lines.append('        ' + csp_tag)
    if other:
        lines.append('        ' + other)
    if dup:
        lines.append('        ' + csp_tag)
    if extra_after:
        lines.append('        ' + extra_after)
    lines += [
        '      </customHeaders>',
        '    </httpProtocol>',
        '  </system.webServer>',
        '</configuration>',
        '',
    ]
    return b"\xef\xbb\xbf" + "\r\n".join(lines).encode("utf-8")


def expected(raw, old, new):
    """Le resultat attendu, construit par le banc : l'attribut value="old" remplace une fois."""
    a, b = ('value="%s"' % old).encode("utf-8"), ('value="%s"' % new).encode("utf-8")
    assert raw.count(a) == 1, "le temoin attendu doit remplacer exactement une occurrence (%d)" % raw.count(a)
    return raw.replace(a, b)


def setup(name, raw, marker=True):
    d = os.path.join(BENCH, name)
    os.makedirs(os.path.join(d, "root", "bin"))
    os.makedirs(os.path.join(d, "backup"))
    open(os.path.join(d, "root", "bin", "DotNetNuke.dll"), "wb").write(b"")
    if marker:
        open(os.path.join(d, "root", MARKER), "wb").write(b"bench\n")
    cfg = os.path.join(d, "root", "web.config")
    open(cfg, "wb").write(raw)
    return d, cfg


def set_opt(args, flag, value):
    args[args.index(flag) + 1] = value


def base_args(d, raw, newval=NEW, oldval=OLD, name=NAME, acl=ACL):
    a = ["-Root", os.path.join(d, "root"), "-ExpectedSha", sha(raw), "-ExpectedSize", str(len(raw))]
    if name is not False:
        a += ["-Name", name]
    a += ["-OldValue", oldval, "-NewValue", newval]
    if acl is not False:
        a += ["-AclModule", acl]
    return a


def apply_args(d, raw, clock="2026-12-16 02:00", green="TEST-W277", backup=None, **kw):
    a = base_args(d, raw, **kw)
    if backup is not False:
        a += ["-BackupDir", os.path.join(d, "backup") if backup is None else backup]
    if green is not False:
        a += ["-GreenLight", green]
    a += ["-Apply"]
    if clock:
        a += ["-NowForTest", clock]
    return a


def run(args, tool=TOOL, env=None):
    return ps(["-File", tool] + args, env=env)


def descriptor_sha(cfg):
    """Empreinte du descripteur de droits ; 64 hex attendus -- un texte d erreur ne passe pas."""
    rc, out = ps(["-Command", '. "%s"; (Get-FileDescriptor -Path \'%s\').Sha256' % (ACL, cfg)])
    s = out.strip()
    assert re.fullmatch(r"[0-9a-f]{64}", s), "descripteur de droits non lisible (64 hex attendus) :: " + out[-300:]
    return s


def read(cfg):
    return open(cfg, "rb").read()


# Pieds de sortie sur ce qui a ete ecrit (contre-revue po-2023 du 17/12, 22:26Z ; tenus par C43, C47,
# C50, C51, C52, C54) : un refus n affirme « rien n a ete ecrit » que si l execution n a rien cree ;
# sinon il nomme un par un les fichiers (et le dossier) crees et conserves ; tout arret (sortie 1)
# nomme de meme les fichiers conserves.
RIEN_ECRIT = "=> rien n a ete ecrit"
CONSERVES = ("=> web.config non modifie (aucune tentative d ecriture sur lui) ; "
             "fichiers de la pose crees par cette execution et conserves :")
LIGNE_CONSERVES = "fichiers de la pose crees par cette execution et conserves : "
DIR_NEUF = ("  (dossier de sauvegarde absent avant la tentative de creation de cette execution, "
            "present apres son succes)")
# 7e revision (contre-lecture po-2023 du 18/12, 05:24Z) : libelles de Echec-Creation et de Remove-Temp.
CREATION_INACHEVEE = "fichier CREE par cette execution, ecriture inachevee"
NOM_DEJA_PRIS = "nom deja pris par un fichier etranger"
NON_RETIRE = "ATTENTION : fichier temporaire NON retire"
FAUX_INACHEVEE = "FAUX-ECHEC : ecriture inachevee apres creation"
# 8e revision (contre-lecture po-2023 du 18/12, 09:39Z) : le dossier de sauvegarde apparu pendant l execution
# est nomme par tout arret (piege, echec d ecriture annonce, retour arriere), comme il l etait par un refus.
# 11e revision (reserve po-2023 du 18/12, 22:16Z) : ces libelles ne disent plus « cree par cette execution ».
# Un retour sans erreur de New-Item ne l etablit pas : la cmdlette reussit aussi quand un tiers vient de
# creer un parent manquant (mesure du 18/12, 23:58Z, Windows PowerShell 5.1 et PowerShell 7). Ils disent
# ce que l outil a vu -- absent avant sa tentative, present apres -- et la borne « tout ce que ce geste a
# cree est sous lui ». Dans les lignes du banc, un dossier « cree par l execution » est celui du scenario
# (le banc joue seul dans son dossier et mesure le disque), jamais une citation de la sortie.
DIR_CONSERVE = "dossier de sauvegarde absent avant la tentative de creation de cette execution et conserve : "
PARENTS_MEME_GESTE = " | parents manquants avant la tentative, depuis : "
PARENT_NEUF = ("  (premier parent absent avant la tentative de creation de cette execution ; "
               "tout ce que ce geste a cree est sous lui)")
FAUX_LECTURE = "FAUX-ECHEC : lecture du web.config apres la creation du dossier de sauvegarde"
FAUX_ECRITURE_INTERNE = "FAUX-ECHEC : ecriture du fichier de la pose echouee apres sa creation"
# 9e revision (contre-lecture po-2023 du 18/12, 15:24Z) : une creation de parents qui echoue apres en
# avoir cree un ou plusieurs les laisse sur disque alors que le dossier de sauvegarde n existe pas ;
# tout arret les nomme un par un, et un refus n affirme pas « rien n a ete ecrit ».
# 10e revision (reserve po-2023 du 18/12, 20:24Z) : la ligne d un niveau dit ce que les deux lectures
# etablissent -- absent avant la tentative, dossier au moment de la lecture -- et non qui l a cree ; un
# niveau qui ne se lit pas a sa ligne propre, sur le pied d un refus comme sur un arret ; le pied d un
# refus ne dit « fichiers de la pose crees » que s il y en a, et la mention d un niveau relu ne dit
# rien que l outil ne sache de lui-meme.
NIVEAU_LU = ("niveau du dossier de sauvegarde absent avant la tentative de creation de cette execution, "
             "dossier au moment de la lecture : ")
NIVEAU_ILLISIBLE = ("niveau du dossier de sauvegarde absent avant la tentative de creation de cette execution, "
                    "NON LISIBLE au moment de la lecture (etat indetermine) : ")
PARENT_SEUL = "  (creation interrompue : aucun fichier de la pose n a ete cree)"
NIVEAUX_RELUS = ("=> web.config non modifie (aucune tentative d ecriture sur lui) ; aucun fichier de la pose n a ete cree ; "
                 "creation du dossier de sauvegarde interrompue, relecture des niveaux qui manquaient avant la tentative :")
ANCIEN_PARENT_CREE = "parent du dossier de sauvegarde, cree par cette execution et conserve : "


# Temoin unitaire des primitives de creation exclusive (C53) : ASCII, Windows PowerShell 5.1. Le module des
# primitives est donne par le banc ; chaque ligne rendue vaut essai = passe|refus, puis le contenu du
# fichier en hexadecimal, tel que le banc l attend (r1 a r9 : les primitives ; w1 a w4 : les appels
# qu elles remplacent, mesures sur l hote).
HELPERS_RUNNER = r"""param([string]$Helpers, [string]$Dir)
$ErrorActionPreference = 'Stop'
. $Helpers
function Essai([scriptblock]$b) {
    try { & $b | Out-Null; 'passe' } catch { 'refus' }
}
function Hex([string]$p) { [System.BitConverter]::ToString([System.IO.File]::ReadAllBytes($p)) }
function J([string]$n) { Join-Path $Dir $n }
$u8 = New-Object System.Text.UTF8Encoding($false)
function Pose([string]$n, [string]$t) { [System.IO.File]::WriteAllText((J $n), $t, $u8) }
'edition ' + $PSVersionTable.PSEdition + ' ' + $PSVersionTable.PSVersion.ToString()
Pose 'src.txt' 'SS'
$t2 = [string][char]0x00E9 + [string][char]0x20AC
'r1_new_text_cree=' + (Essai { New-FileText (J 'a1.txt') 'abc' }) + '|' + (Hex (J 'a1.txt'))
'r2_new_text_utf8=' + (Essai { New-FileText (J 'a2.txt') $t2 }) + '|' + (Hex (J 'a2.txt'))
Pose 'a3.txt' 'AA'
'r3_new_text_sur_existant=' + (Essai { New-FileText (J 'a3.txt') 'BB' }) + '|' + (Hex (J 'a3.txt'))
Pose 'a4.txt' 'AA'
'r4_new_bytes_sur_existant=' + (Essai { New-FileBytes (J 'a4.txt') ([byte[]](66, 66)) }) + '|' + (Hex (J 'a4.txt'))
'r5_copy_new_copie=' + (Essai { Copy-NewFile (J 'src.txt') (J 'a5.txt') }) + '|' + (Hex (J 'a5.txt'))
Pose 'a6.txt' 'AA'
'r6_copy_new_sur_existant=' + (Essai { Copy-NewFile (J 'src.txt') (J 'a6.txt') }) + '|' + (Hex (J 'a6.txt')) + '|' + (Hex (J 'src.txt'))
Pose 'a7.txt' 'AA'
$r7 = 'refus'
try {
    $f = Open-NewFile (J 'a7.txt')
    try { } finally { $f.Close() }
    $r7 = 'passe'
} catch { }
'r7_open_new_sur_existant=' + $r7 + '|' + (Hex (J 'a7.txt'))
$r8 = 'refus'
try {
    $f = Open-NewFile (J 'a8.txt')
    $f.Write([byte[]](1, 2, 3), 0, 3)
    $f.Close()
    $r8 = 'passe'
} catch { }
'r8_open_new_flux=' + $r8 + '|' + (Hex (J 'a8.txt'))
$r9 = 'refus'
try {
    $f = Open-NewFile (J 'a9.txt')
    try {
        $g = [System.IO.File]::Open((J 'a9.txt'), [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
        $g.Close()
        $r9 = 'passe'
    } finally { $f.Close() }
} catch { }
'r9_open_new_exclusif=' + $r9 + '|' + (Hex (J 'a9.txt'))
Pose 'b1.txt' 'AA'
[System.IO.File]::WriteAllText((J 'b1.txt'), 'BB', $u8)
'w1_writeall_text_sur_existant=' + (Hex (J 'b1.txt'))
Pose 'b2.txt' 'AA'
[System.IO.File]::WriteAllBytes((J 'b2.txt'), [byte[]](66, 66))
'w2_writeall_bytes_sur_existant=' + (Hex (J 'b2.txt'))
Pose 'b3.txt' 'AA'
'w3_copy_item_sur_existant=' + (Essai { Copy-Item -LiteralPath (J 'src.txt') -Destination (J 'b3.txt') }) + '|' + (Hex (J 'b3.txt'))
Pose 'b4.txt' 'AA'
'w4_file_copy_sans_ecrasement=' + (Essai { [System.IO.File]::Copy((J 'src.txt'), (J 'b4.txt'), $false) }) + '|' + (Hex (J 'b4.txt'))
"""


SDDL_EXTRA_SID = "S-1-5-99-277-1"   # present dans aucune liste de droits heritee


def module_ecriture_echoue(d, fake_set_acl=False):
    """Module de banc derive du vrai (reserve du 16/12) : l ecriture echoue APRES avoir touche les
    droits du fichier (une entree explicite ajoutee), contenu intact. fake_set_acl : Set-Acl est
    remplace par une fonction qui n ecrit aucun droit et enregistre son appel dans d."""
    p = os.path.join(d, "acl-ecriture-echoue.ps1")
    t = (
        "# Module de banc (W2-77, reserve du 16/12) : le vrai module, puis UNE ecriture qui echoue\n"
        "# APRES avoir touche les droits du fichier (une entree explicite ajoutee), contenu intact.\n"
        ". '%s'\n"
        "$w277BenchRealSetAcl = @(Get-Command -Name Set-Acl -CommandType Cmdlet)[0]\n"
        "function Invoke-FileReplacePreservingDescriptor {\n"
        "    param($TempFile, $Path, $Descriptor0)\n"
        "    $acl = Get-Acl -LiteralPath $Path\n"
        "    [void]$acl.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier('%s')), [System.Security.AccessControl.FileSystemRights]::Read, [System.Security.AccessControl.AccessControlType]::Allow)))\n"
        "    & $w277BenchRealSetAcl -LiteralPath $Path -AclObject $acl\n"
        "    throw 'FAUX-ECHEC : ecriture simulee par le banc, contenu intact, droits touches'\n"
        "}\n" % (ACL, SDDL_EXTRA_SID))
    if fake_set_acl:
        t += (
            "# Faux Set-Acl : n ecrit aucun droit, enregistre seulement son appel.\n"
            "function Set-Acl {\n"
            "    param($LiteralPath, $Path, $AclObject)\n"
            "    [System.IO.File]::AppendAllText('%s', 'Set-Acl appele : ' + $LiteralPath + $Path + [Environment]::NewLine)\n"
            "}\n" % os.path.join(d, "set-acl.appels.txt"))
    open(p, "w", encoding="utf-8", newline="").write(t)
    return p


def droits_args(d, raw, fake_set_acl=False):
    """Un -Apply passe par le module de banc."""
    a = apply_args(d, raw)
    set_opt(a, "-AclModule", module_ecriture_echoue(d, fake_set_acl))
    return a


def appels_set_acl(d):
    p = os.path.join(d, "set-acl.appels.txt")
    return open(p, encoding="utf-8").read().count("Set-Acl appele") if os.path.isfile(p) else 0


def descriptor_sddl(cfg):
    """Texte SDDL du descripteur de droits, lu par le banc (pas par l outil)."""
    rc, out = ps(["-Command", '. "%s"; (Get-FileDescriptor -Path \'%s\').Sddl' % (ACL, cfg)])
    s = out.strip()
    assert s.startswith("O:") and "G:" in s and "D:" in s, "SDDL non lisible :: " + out[-300:]
    return s


def module_args(d, raw, module):
    """Un -Apply passe par un module de banc donne."""
    a = apply_args(d, raw)
    set_opt(a, "-AclModule", module)
    return a


def module_descripteur_illisible(d):
    """Module de banc derive du vrai (revue NanoClaw du 16/12) : ecriture qui echoue, contenu intact,
    droits non touches ; la PREMIERE lecture du descripteur apres l echec jette (illisible), les
    suivantes lisent normalement."""
    p = os.path.join(d, "acl-descripteur-illisible.ps1")
    t = (
        "# Module de banc (W2-77, revue NanoClaw du 16/12) : le vrai module ; l ecriture echoue, contenu\n"
        "# intact, droits non touches ; la premiere lecture du descripteur APRES l echec est illisible.\n"
        ". '%s'\n"
        "$w277BenchRealGetDescriptor = (Get-Command -Name Get-FileDescriptor -CommandType Function).ScriptBlock\n"
        "$script:w277Illisible = 0\n"
        "function Get-FileDescriptor {\n"
        "    param($Path)\n"
        "    if ($script:w277Illisible -gt 0) { $script:w277Illisible = 0; throw 'FAUX-ILLISIBLE : lecture du descripteur simulee illisible par le banc' }\n"
        "    & $w277BenchRealGetDescriptor -Path $Path\n"
        "}\n"
        "function Invoke-FileReplacePreservingDescriptor {\n"
        "    param($TempFile, $Path, $Descriptor0)\n"
        "    $script:w277Illisible = 1\n"
        "    throw 'FAUX-ECHEC : ecriture simulee par le banc, contenu intact'\n"
        "}\n" % ACL)
    open(p, "w", encoding="utf-8", newline="").write(t)
    return p


def module_droits_touches(d):
    """Module de banc derive du vrai (revue NanoClaw du 16/12) : le vrai remplacement, puis UNE entree
    explicite ajoutee apres CHACUN des remplacements -- l ecriture reussit (contenu nouveau, droits
    differs), le retour arriere restaure le contenu mais pas les droits."""
    p = os.path.join(d, "acl-droits-touches.ps1")
    t = (
        "# Module de banc (W2-77, revue NanoClaw du 16/12) : le vrai remplacement, puis une entree\n"
        "# explicite ajoutee apres CHACUN des remplacements (ecriture, puis retour arriere).\n"
        ". '%s'\n"
        "$w277BenchRealReplace = (Get-Command -Name Invoke-FileReplacePreservingDescriptor -CommandType Function).ScriptBlock\n"
        "function Invoke-FileReplacePreservingDescriptor {\n"
        "    param($TempFile, $Path, $Descriptor0)\n"
        "    & $w277BenchRealReplace -TempFile $TempFile -Path $Path -Descriptor0 $Descriptor0\n"
        "    $acl = Get-Acl -LiteralPath $Path\n"
        "    [void]$acl.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier('%s')), [System.Security.AccessControl.FileSystemRights]::Read, [System.Security.AccessControl.AccessControlType]::Allow)))\n"
        "    Set-Acl -LiteralPath $Path -AclObject $acl\n"
        "}\n" % (ACL, SDDL_EXTRA_SID))
    open(p, "w", encoding="utf-8", newline="").write(t)
    return p


def module_relecture_verrouillee(d, lock_on=1, release=False, touch_first=False):
    """Module de banc derive du vrai (contre-lecture po-2023 du 16/12) : le vrai remplacement, puis le
    fichier est tenu ouvert en EXCLUSIF (FileShare.None) apres le remplacement numero lock_on -- toute
    relecture de l outil echoue (partage refuse). release : un runspace detache rend le fichier apres
    100 ms (verrou transitoire). touch_first : une entree explicite est ajoutee aux droits apres le
    premier remplacement (droits differs -> retour arriere tente -> verrou pose apres le second)."""
    p = os.path.join(d, "acl-relecture-verrouillee.ps1")
    t = (
        "# Module de banc (W2-77, contre-lecture po-2023 du 16/12) : le vrai remplacement, puis un acces\n"
        "# exclusif (FileShare.None) sur le fichier apres le remplacement numero %d.\n"
        ". '%s'\n"
        "$w277BenchRealReplace = (Get-Command -Name Invoke-FileReplacePreservingDescriptor -CommandType Function).ScriptBlock\n"
        "$script:w277N = 0\n"
        "function Invoke-FileReplacePreservingDescriptor {\n"
        "    param($TempFile, $Path, $Descriptor0)\n"
        "    & $w277BenchRealReplace -TempFile $TempFile -Path $Path -Descriptor0 $Descriptor0\n"
        "    $script:w277N++\n" % (lock_on, ACL)
    )
    if touch_first:
        t += (
            "    if ($script:w277N -eq 1) {\n"
            "        $acl = Get-Acl -LiteralPath $Path\n"
            "        [void]$acl.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier('%s')), [System.Security.AccessControl.FileSystemRights]::Read, [System.Security.AccessControl.AccessControlType]::Allow)))\n"
            "        Set-Acl -LiteralPath $Path -AclObject $acl\n"
            "    }\n" % SDDL_EXTRA_SID
        )
    t += (
        "    if ($script:w277N -eq %d) {\n"
        "        $script:w277Lock = [System.IO.File]::Open($Path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None)\n" % lock_on
    )
    if release:
        t += (
            "        $script:w277Ps = [powershell]::Create()\n"
            "        [void]$script:w277Ps.AddScript('param($h) [System.Threading.Thread]::Sleep(100); $h.Dispose()').AddArgument($script:w277Lock).BeginInvoke()\n"
        )
    t += "    }\n}\n"
    open(p, "w", encoding="utf-8", newline="").write(t)
    return p


def module_ecriture_inachevee(d, motif):
    """Module de banc (W2-77, contre-lecture po-2023 du 18/12) : le vrai New-FileBytes, mais pour un
    chemin dont le nom correspond a motif (*.acl.sddl, *.pose.txt, *.bak), la creation a lieu (fichier
    vide, note par le vrai) puis l ecriture echoue : fichier partiel CREE par cette execution."""
    p = os.path.join(d, "acl-ecriture-inachevee.ps1")
    t = (
        "# Module de banc (W2-77, contre-lecture po-2023 du 18/12) : creation reelle puis ecriture qui echoue.\n"
        ". '%s'\n"
        "$w277BenchRealNewFileBytes = (Get-Command -Name New-FileBytes -CommandType Function).ScriptBlock\n"
        "function New-FileBytes {\n"
        "    param([string]$p, [byte[]]$b)\n"
        "    if ($p -like '%s') {\n"
        "        & $w277BenchRealNewFileBytes $p ([byte[]]@())\n"
        "        throw 'FAUX-ECHEC : ecriture inachevee apres creation (simulee par le banc)'\n"
        "    }\n"
        "    & $w277BenchRealNewFileBytes $p $b\n"
        "}\n" % (ACL, motif))
    open(p, "w", encoding="utf-8", newline="").write(t)
    return p


def module_remplacement_echoue(d, tenir=False):
    """Module de banc (W2-77, contre-lecture po-2023 du 18/12) : le remplacement echoue en jetant.
    tenir : la temporaire est tenue ouverte (FileShare.Read, sans partage de suppression) -- Remove-Item
    ne peut pas la retirer ; sinon rien n est tenu et le retrait reussit."""
    p = os.path.join(d, "acl-remplacement-echoue-%s.ps1" % ("tenue" if tenir else "libre"))
    t = (
        "# Module de banc (W2-77, contre-lecture po-2023 du 18/12) : remplacement qui echoue.\n"
        ". '%s'\n"
        "function Invoke-FileReplacePreservingDescriptor {\n"
        "    param($TempFile, $Path, $Descriptor0)\n" % ACL
    )
    if tenir:
        t += ("    $script:w277Hold = [System.IO.File]::Open($TempFile, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::Read)\n")
    t += (
        "    throw 'FAUX-ECHEC : remplacement echoue (simule par le banc)'\n"
        "}\n"
    )
    open(p, "w", encoding="utf-8", newline="").write(t)
    return p


# 12e revision (reserve po-2023 du 19/12, 11:59Z) : un tiers substitue une temporaire ou la sauvegarde
# pendant l execution. Octets du tiers, libelles des retraits refuses apres relecture de la temporaire.
TIER = b"TIER-SUBSTITUE : contenu ecrit par un tiers\r\n"
_TIER_PS = '[System.Text.Encoding]::ASCII.GetBytes("TIER-SUBSTITUE : contenu ecrit par un tiers`r`n")'
NON_RETIRE_DIFF = ("ATTENTION : fichier temporaire NON retire "
                   "(contenu different de celui que cette execution y a ecrit) : ")
NON_RETIRE_ILLISIBLE = ("ATTENTION : fichier temporaire NON retire "
                        "(contenu non lisible apres les essais de lecture) : ")
_TIER_SUBST = ("        [System.IO.File]::Delete($TempFile)\n"
               "        [System.IO.File]::WriteAllBytes($TempFile, %s)\n" % _TIER_PS)
_TIER_APPEL = "        & $w277BenchRealReplace -TempFile $TempFile -Path $Path -Descriptor0 $Descriptor0\n"
_TIER_TETE = (
    ". '%s'\n"
    "$w277BenchRealReplace = (Get-Command -Name Invoke-FileReplacePreservingDescriptor -CommandType Function).ScriptBlock\n"
    "$w277BenchRealSetAcl = @(Get-Command -Name Set-Acl -CommandType Cmdlet)[0]\n"
    "$script:w277N = 0\n"
    "function Invoke-FileReplacePreservingDescriptor {\n"
    "    param($TempFile, $Path, $Descriptor0)\n"
    "    $script:w277N++\n" % ACL)
_TIER_DROITS = (
    "        $acl = Get-Acl -LiteralPath $Path\n"
    "        [void]$acl.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier('%s')), [System.Security.AccessControl.FileSystemRights]::Read, [System.Security.AccessControl.AccessControlType]::Allow)))\n"
    "        & $w277BenchRealSetAcl -LiteralPath $Path -AclObject $acl\n" % SDDL_EXTRA_SID)


def module_tier(d, mode):
    """Module de banc (W2-77, reserve po-2023 du 19/12, 11:59Z) : un tiers substitue une temporaire ou la
    sauvegarde pendant l execution. Tout remplacement passe au vrai Invoke-FileReplacePreservingDescriptor.
      pose-echec         la temporaire de la pose est substituee, puis le remplacement echoue (jet) ;
      pose-apres         remplacement reussi, PUIS un fichier du tiers est pose au chemin de la temporaire ;
      pose-avant         la temporaire de la pose est substituee a l entree du remplacement (apres la
                         relecture de l outil : fenetre residuelle) ;
      pose-illisible     la temporaire de la pose est tenue en exclusif (FileShare.None), puis le
                         remplacement echoue (jet) ;
      retour-avant       pose reelle puis droits touches (retour arriere) ; la temporaire du retour
                         arriere est substituee a l entree de son remplacement (fenetre residuelle) ;
      retour-echec       pose reelle puis droits touches ; le remplacement du retour arriere echoue (jet),
                         sa temporaire reste sur disque jusqu au menage de l outil ;
      retour-sauvegarde  pose reelle puis droits touches ; la sauvegarde est substituee avant d etre relue."""
    t = ("# Module de banc (W2-77, reserve po-2023 du 19/12) : un tiers substitue une temporaire ou la sauvegarde (%s).\n"
         % mode) + _TIER_TETE
    if mode == "pose-echec":
        t += "    if ($script:w277N -eq 1) {\n" + _TIER_SUBST + "        throw 'FAUX-ECHEC : remplacement echoue (simule par le banc)'\n    }\n" + _TIER_APPEL
    elif mode == "pose-apres":
        t += _TIER_APPEL + "    if ($script:w277N -eq 1) { [System.IO.File]::WriteAllBytes($TempFile, %s) }\n" % _TIER_PS
    elif mode == "pose-avant":
        t += "    if ($script:w277N -eq 1) {\n" + _TIER_SUBST + "    }\n" + _TIER_APPEL
    elif mode == "pose-illisible":
        t += ("    if ($script:w277N -eq 1) {\n"
              "        $script:w277Hold = [System.IO.File]::Open($TempFile, [System.IO.FileMode]::Open, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None)\n"
              "        throw 'FAUX-ECHEC : remplacement echoue (simule par le banc)'\n    }\n" + _TIER_APPEL)
    elif mode == "retour-avant":
        t += "    if ($script:w277N -eq 1) {\n" + _TIER_APPEL + _TIER_DROITS + "        return\n    }\n" + _TIER_SUBST + _TIER_APPEL
    elif mode == "retour-echec":
        t += "    if ($script:w277N -eq 1) {\n" + _TIER_APPEL + _TIER_DROITS + "        return\n    }\n"
        t += "    throw 'FAUX-ECHEC : remplacement du retour arriere echoue (simule par le banc)'\n"
    elif mode == "retour-sauvegarde":
        t += ("    if ($script:w277N -eq 1) {\n" + _TIER_APPEL + _TIER_DROITS +
              "        [System.IO.File]::WriteAllBytes(($TempFile.Substring(0, $TempFile.Length - 4) + '.bak'), %s)\n"
              "        return\n    }\n" % _TIER_PS) + _TIER_APPEL
    else:
        raise ValueError(mode)
    t += "}\n"
    p = os.path.join(d, "acl-tier-%s.ps1" % mode)
    open(p, "w", encoding="utf-8", newline="").write(t)
    return p


def module_tier_avant_relecture(d, cible):
    """Module de banc (W2-77, reserve po-2023 du 19/12) : la substitution a lieu entre la fin de l ecriture
    de la temporaire et la relecture que l outil fait avant le remplacement -- injectee a l entree de
    cette relecture (Temp-Lue), avant qu elle lise. cible = 'pose' (premiere relecture) ou 'retour'
    (relecture de la temporaire du retour arriere ; la pose est reelle puis les droits sont touches au
    premier remplacement, pour que l outil tente le retour)."""
    t = ("# Module de banc (W2-77, reserve po-2023 du 19/12) : substitution avant la relecture de l outil (%s).\n"
         ". '%s'\n"
         "$w277BenchRealLue = (Get-Command -Name Temp-Lue -CommandType Function).ScriptBlock\n"
         "$w277BenchRealReplace = (Get-Command -Name Invoke-FileReplacePreservingDescriptor -CommandType Function).ScriptBlock\n"
         "$w277BenchRealSetAcl = @(Get-Command -Name Set-Acl -CommandType Cmdlet)[0]\n"
         "$script:w277Sub = 0\n"
         "$script:w277N = 0\n"
         "function Invoke-FileReplacePreservingDescriptor {\n"
         "    param($TempFile, $Path, $Descriptor0)\n"
         % (cible, ACL)) + _TIER_APPEL + "    $script:w277N++\n"
    if cible == "retour":
        t += "    if ($script:w277N -eq 1) {\n" + _TIER_DROITS + "    }\n"
    elif cible != "pose":
        raise ValueError(cible)
    t += ("}\n"
          "function Temp-Lue {\n"
          "    param([string]$p, [byte[]]$b)\n"
          "    if (%s -and ($script:w277Sub++ -eq 0)) {\n"
          "        [System.IO.File]::Delete($p)\n"
          "        [System.IO.File]::WriteAllBytes($p, %s)\n"
          "    }\n"
          "    & $w277BenchRealLue $p $b\n"
          "}\n" % ("($p -like '*.rollback.tmp')" if cible == "retour" else "($p -notlike '*.rollback.tmp')", _TIER_PS))
    p = os.path.join(d, "acl-tier-avant-relecture-%s.ps1" % cible)
    open(p, "w", encoding="utf-8", newline="").write(t)
    return p


tool_txt = open(TOOL, encoding="utf-8").read()


def mutant(name, needle, repl):
    """Une copie de l'outil ou UNE garde est retiree ; la cible doit exister exactement une fois."""
    n = tool_txt.count(needle)
    assert n == 1, "cible du mutant %s : %d occurrence(s)" % (name, n)
    p = os.path.join(BENCH, "mut-%s.ps1" % name)
    open(p, "w", encoding="utf-8", newline="").write(tool_txt.replace(needle, repl))
    return p


def mutant_multi(name, pairs):
    """Une copie de l outil ou PLUSIEURS gardes sont retirees a la fois (la course, simulee) ; chaque
    cible doit exister exactement une fois dans l outil NON mute."""
    txt = tool_txt
    for needle, repl in pairs:
        n = txt.count(needle)
        assert n == 1, "cible du mutant %s : %d occurrence(s)" % (name, n)
        txt = txt.replace(needle, repl)
    p = os.path.join(BENCH, "mut-%s.ps1" % name)
    open(p, "w", encoding="utf-8", newline="").write(txt)
    return p


results = []
cases = set()


def check(case, name, cond, detail=""):
    cases.add(case)
    results.append((case, name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + case + " " + name + ((" :: " + detail) if detail and not cond else ""))


if __name__ == "__main__":
    if os.name != "nt":
        print("BANC: non joue -- Windows seulement (Windows PowerShell 5.1, descripteur de securite NTFS)")
        sys.exit(1)
    assert tool_txt.isascii(), "l outil doit rester ASCII (PS 5.1 sans BOM)"
    assert open(TOOL, "rb").read(3) != b"\xef\xbb\xbf", "l outil ne doit pas porter de BOM"
    print("BANC: dossier de travail a creer (chemin resolu) : %s" % os.path.realpath(BENCH))
    try:
        os.makedirs(BENCH)
    except FileExistsError:
        print("BANC: dossier de travail deja present, refuse (le banc ne supprime rien) : %s" % BENCH)
        sys.exit(1)
    pmp = os.path.join(BENCH, "pmp-vide")
    os.makedirs(pmp)
    ENV_CLEAN = dict(os.environ)
    ENV_CLEAN["PSModulePath"] = pmp
    ENV_INHERITED = dict(os.environ)
    rc, out = ps(["-Command", "foreach ($n in 'Get-FileHash','Get-Acl','Set-Acl') { if (Get-Command $n -ErrorAction SilentlyContinue) { $n + '=oui' } else { $n + '=non' } }"])
    missing = [n for n in ("Get-FileHash", "Get-Acl", "Set-Acl") if (n + "=non") in out]
    check("C40", "le contexte que le banc donne a l outil expose Get-FileHash, Get-Acl et Set-Acl", not missing, out[-200:])
    rc, out = ps(["-Command", "foreach ($n in 'Get-FileHash','Get-Acl','Set-Acl') { if (Get-Command $n -ErrorAction SilentlyContinue) { $n + '=oui' } else { $n + '=non' } }"], env=ENV_INHERITED)
    ctx = "sain" if "=non" not in out else ("degrade" if out.count("=non") == 3 else "partiel")

    raw = fixture()
    new_raw = expected(raw, OLD, NEW)
    RAW_SQ = fixture(extra_after="<remove name='%s' />" % NAME)
    RAW_MIX = raw.replace(b"\r\n", b"\n", 3)
    # Reserve du 16/12 (garde CR/LF) : un CR isole et un LF isole laissent autant de CR que de LF.
    RAW_CR1LF1 = raw.replace(b"\r\n", b"\r", 1).replace(b"\r\n", b"\n", 1)
    RAW_CRLF_CR = raw.replace(b"\r\n", b"\r", 1)
    RAW_LF = raw.replace(b"\r\n", b"\n")
    RAW_CR = raw.replace(b"\r\n", b"\r")
    assert RAW_CR1LF1.count(b"\r\n") == raw.count(b"\r\n") - 2
    assert RAW_CR1LF1.count(b"\r") == RAW_CR1LF1.count(b"\n") == raw.count(b"\r") - 1
    assert len({raw, RAW_MIX, RAW_CR1LF1, RAW_CRLF_CR, RAW_LF, RAW_CR}) == 6
    text = raw[3:].decode("utf-8")
    line_csp = next(i + 1 for i, l in enumerate(text.split("\r\n")) if ('<add name="%s" value=' % NAME) in l)
    RAW_2ZONES = b"\xef\xbb\xbf" + text.replace(
        "    </httpProtocol>\r\n",
        "    </httpProtocol>\r\n    <httpProtocol>\r\n      <customHeaders>\r\n"
        "        <add name=\"X-Dummy\" value=\"1\" />\r\n      </customHeaders>\r\n    </httpProtocol>\r\n",
    ).encode("utf-8")
    assert RAW_2ZONES != raw and RAW_2ZONES.count(b"<customHeaders>") == 2

    def refuse(case, name, args, rawx, needle=None):
        rc, out = run(args)
        check(case, "%s : exit 2" % name, rc == 2, out[-300:])
        if needle:
            check(case, "%s : motif '%s'" % (name, needle), needle in out, out[-300:])
        check(case, "%s : fichier intact" % name, read(cfg) == rawx)
        return rc, out

    # ---------------- comportement : l'entree par defaut (W2-76)
    d, cfg = setup("c1-dryrun", raw)
    rc, out = run(base_args(d, raw))
    check("C1", "dry-run exit 0", rc == 0, out[-400:])
    check("C1", "dry-run : tourne sous Windows PowerShell 5.1", "edition Desktop 5.1." in out, out[:200])
    check("C1", "dry-run ne modifie pas", read(cfg) == raw)
    check("C1", "dry-run annonce la taille cible", ("taille : %d o -> %d o" % (len(raw), len(new_raw))) in out, out[-500:])
    check("C1", "dry-run annonce le sha cible", sha(new_raw) in out, out[-500:])
    check("C1", "fins de ligne comptees par forme (CRLF / CR seul / LF seul)",
          "fins de ligne : CRLF %d / CR seul 0 / LF seul 0" % raw.count(b"\r\n") in out, out[-600:])
    check("C1", "dry-run n'ecrit aucune sauvegarde", not any(f.startswith("web.config.") for f in os.listdir(os.path.join(d, "backup"))))
    check("C1", "pas de fuite du faux secret", SECRET not in out)

    d, cfg = setup("c2-apply", raw)
    desc_before = descriptor_sha(cfg)
    rc, out = run(apply_args(d, raw))
    check("C2", "apply exit 0", rc == 0, out[-600:])
    check("C2", "octets ecrits = attendu independant", read(cfg) == new_raw)
    bdir = os.path.join(d, "backup")
    baks = [f for f in os.listdir(bdir) if f.endswith(".bak")]
    check("C2", "une sauvegarde creee", len(baks) == 1, str(baks))
    if baks:
        check("C2", "sauvegarde = original", read(os.path.join(bdir, baks[0])) == raw)
    desc_after = descriptor_sha(cfg)
    check("C2", "descripteur de droits identique", desc_before == desc_after and desc_before != "", desc_before + " vs " + desc_after)
    check("C2", "EFFECTUE annonce", "EFFECTUE : web.config modifie" in out)
    poses = [f for f in os.listdir(bdir) if f.endswith(".pose.txt")]
    pose = open(os.path.join(bdir, poses[0]), encoding="utf-8").read() if poses else ""
    check("C2", "fiche de pose ecrite avec le feu vert", len(poses) == 1 and "feu_vert         : TEST-W277" in pose, pose[-300:])
    check("C2", "fiche de pose : nom de l'outil, empreinte de l'outil, entree posee",
          len(poses) == 1 and "outil            : 2607-w277-remplace-valeur.ps1 sha256 " + sha(open(TOOL, "rb").read()) in pose
          and "entree           : " + NAME in pose, pose[-400:])
    check("C2", "aucune temporaire restante", not any(f.endswith(".tmp") for f in os.listdir(bdir)))
    check("C2", "pas de fuite du faux secret", SECRET not in out)

    rc, out = run(["-Root", os.path.join(d, "root"), "-ExpectedSha", sha(new_raw), "-ExpectedSize", str(len(new_raw)),
                   "-OldValue", OLD, "-NewValue", NEW, "-AclModule", ACL])
    check("C3", "deja a la valeur exit 0", rc == 0 and "DEJA A LA VALEUR" in out, out[-300:])
    check("C3", "deja a la valeur ne reecrit pas", read(cfg) == new_raw)
    check("C3", "pas de fuite", SECRET not in out)

    # ---------------- refus avant ecriture
    d, cfg = setup("c4-mauvais-sha", raw); a = base_args(d, raw); set_opt(a, "-ExpectedSha", "0" * 64)
    refuse("C4", "sha epingle faux", a, raw, "sha256")
    d, cfg = setup("c23-mauvaise-taille", raw); a = base_args(d, raw); set_opt(a, "-ExpectedSize", str(len(raw) + 1))
    refuse("C23", "taille epinglee fausse", a, raw, "taille")
    d, cfg = setup("c5-mauvaise-ancienne", raw)
    refuse("C5", "OldValue differente de la valeur servie", base_args(d, raw, oldval=OLD + " x"), raw, "differe de -OldValue")
    d, cfg = setup("c6-nouvelle-invalide", raw)
    refuse("C6", "NewValue invalide (guillemet)", base_args(d, raw, newval=NEW + '"'), raw)
    d, cfg = setup("c7-identiques", raw)
    refuse("C7", "OldValue == NewValue", base_args(d, raw, newval=OLD), raw, "rien a remplacer")

    d, cfg = setup("c8-hors-fenetre", raw)
    refuse("C8", "apply a 05:00Z", apply_args(d, raw, clock="2026-12-16 05:00"), raw, "hors de la fenetre")
    check("C8", "apply a 05:00Z : aucune sauvegarde", not any(f.startswith("web.config.") for f in os.listdir(os.path.join(d, "backup"))))
    d, cfg = setup("c22-avant-fenetre", raw)
    refuse("C22", "apply a 23:59Z", apply_args(d, raw, clock="2026-12-15 23:59"), raw, "hors de la fenetre")
    d, cfg = setup("c21-borne-basse", raw)
    rc, out = run(apply_args(d, raw, clock="2026-12-16 00:00"))
    check("C21", "apply a 00:00Z accepte (borne basse)", rc == 0 and read(cfg) == new_raw, out[-400:])

    hour_utc = datetime.datetime.now(datetime.timezone.utc).hour
    d, cfg = setup("c25-horloge-reelle", raw)
    rc, out = run(apply_args(d, raw, clock=None))
    if hour_utc >= 5:
        check("C25", "horloge REELLE %02dZ : hors fenetre, refuse" % hour_utc, rc == 2 and read(cfg) == raw, out[-300:])
    else:
        check("C25", "horloge REELLE %02dZ : dans la fenetre, applique" % hour_utc, rc == 0 and read(cfg) == new_raw, out[-300:])

    d, cfg = setup("c9-sans-backup", raw)
    refuse("C9", "apply sans BackupDir", apply_args(d, raw, backup=False), raw, "-BackupDir")
    d, cfg = setup("c10-backup-dans-root", raw)
    refuse("C10", "BackupDir dans l arbre servi", apply_args(d, raw, backup=os.path.join(d, "root", "tmp")), raw, "dans l arbre servi")
    d, cfg = setup("c18-sans-feu-vert", raw)
    refuse("C18", "apply sans GreenLight", apply_args(d, raw, green=False), raw, "-GreenLight")
    d, cfg = setup("c19-sans-marqueur", raw, marker=False)
    refuse("C19", "NowForTest sur une racine sans marqueur de banc", apply_args(d, raw), raw, "reserve au banc")

    raw11 = fixture(dup=True)
    d, cfg = setup("c11-double-add", raw11)
    refuse("C11", "deux <add> du meme nom", base_args(d, raw11), raw11, "2 balise(s)")
    raw12 = fixture(extra_after='<remove name="%s" />' % NAME)
    d, cfg = setup("c12-remove-apres", raw12)
    refuse("C12", "<remove> du nom apres l <add>", base_args(d, raw12), raw12, "APRES le <add>")
    d, cfg = setup("c20-remove-guillemets-simples", RAW_SQ)
    refuse("C20", "<remove> a guillemets simples apres l <add> (invisible aux regex)", base_args(d, RAW_SQ), RAW_SQ, "XML : <remove> portant le nom")
    raw24 = fixture(csp_tag='<remove name="%s" />' % NAME)
    d, cfg = setup("c24-sans-add", raw24)
    refuse("C24", "un <remove> du nom sans <add>", base_args(d, raw24), raw24, "0 balise(s)")
    d, cfg = setup("c13-sans-module", raw); a = base_args(d, raw); set_opt(a, "-AclModule", os.path.join(BENCH, "absent-acl-preserve.ps1"))
    refuse("C13", "module ACL absent (-AclModule)", a, raw, "module de descripteur absent")

    check("C14", "controle : le fixture contient bien le faux secret", SECRET.encode() in raw)
    raw16 = b"\xff\xfe" + raw[3:].decode("utf-8").encode("utf-16-le")
    d, cfg = setup("c16-utf16", raw16)
    refuse("C16", "UTF-16 refuse", base_args(d, raw16), raw16, "encodage attendu")
    d, cfg = setup("c17-mixte", RAW_MIX)
    refuse("C17", "fins de ligne mixtes refusees", base_args(d, RAW_MIX), RAW_MIX, "fins de ligne mixtes")

    # ---------------- reserve du 16/12, garde CR/LF : comptees par forme, tout melange refuse
    def eol_counts(b):
        c = b.count(b"\r\n")
        return c, b.count(b"\r") - c, b.count(b"\n") - c

    NDL_FORMES = "if ($nForms -gt 1) { Refuse"
    REP_EGAL = ("if ($crAloneN -eq $lfAloneN -and ($crlfN + $crAloneN) -gt 0) { } "
                "elseif (($crlfN + $crAloneN) -ne 0 -and ($crlfN + $lfAloneN) -ne 0) { Refuse")
    for slug, label, rawx in (("crlf-cr", "CRLF + CR seul", RAW_CRLF_CR), ("crlf-lf", "CRLF + LF seul", RAW_MIX),
                              ("cr-lf", "CR seul + LF seul (autant de CR que de LF)", RAW_CR1LF1)):
        d, cfg = setup("c41-mixte-" + slug, rawx)
        rc, out = refuse("C41", "fins de ligne mixtes, %s" % label, base_args(d, rawx), rawx, "fins de ligne mixtes")
        check("C41", "comptes par forme annonces (%s)" % label, "(CRLF %d / CR seul %d / LF seul %d)" % eol_counts(rawx) in out, out[-400:])
    m_egal = mutant("mixtes-egal", NDL_FORMES, REP_EGAL)   # l ancien critere : autant de CR que de LF
    d, cfg = setup("c41-egal-c17", RAW_MIX)
    rc, out = run(base_args(d, RAW_MIX), tool=m_egal)
    check("C41", "TEMOIN : l ancien critere refuse encore C17 (sortie %d) -- C17 seul ne voyait pas ce defaut" % rc,
          rc == 2 and read(cfg) == RAW_MIX, out[-300:])
    d, cfg = setup("c41-egal-temoin", RAW_CR1LF1)
    rc, out = run(base_args(d, RAW_CR1LF1), tool=m_egal)
    check("C41", "TEMOIN : le meme critere laissait passer le document a un CR isole et un LF isole (sortie %d, au lieu du refus 2)" % rc,
          rc == 0 and read(cfg) == RAW_CR1LF1, out[-300:])

    # formes homogenes acceptees : LF seuls, CR seuls (CRLF : C1, C2) ; la ligne du <add> est comptee pareil
    for label, rawx in (("LF", RAW_LF), ("CR", RAW_CR)):
        wantx = expected(rawx, OLD, NEW)
        d, cfg = setup("c42-%s-seuls" % label.lower(), rawx)
        rc, out = run(base_args(d, rawx))
        check("C42", "fins de ligne %s seuls : dry-run exit 0" % label, rc == 0, out[-400:])
        check("C42", "fins de ligne %s seuls : dry-run ne modifie pas" % label, read(cfg) == rawx)
        check("C42", "fins de ligne %s seuls : ligne du <add> annoncee, la %d" % (label, line_csp),
              rc == 0 and ("ligne modifiee  : %d (une seule)" % line_csp) in out, out[-500:])
        rc, out = run(apply_args(d, rawx))
        check("C42", "fins de ligne %s seuls : apply exit 0, octets ecrits = attendu independant" % label,
              rc == 0 and read(cfg) == wantx, out[-400:])

    # ---------------- retour arriere : MUTANT dont le controle de contenu est force a faux
    needle = "$contentOk = ([System.Convert]::ToBase64String($after) -ceq [System.Convert]::ToBase64String($newBytes))"
    mut = mutant("contentok", needle, "$contentOk = $false")
    d, cfg = setup("c15-retour-arriere", raw)
    desc_before = descriptor_sha(cfg)
    rc, out = run(apply_args(d, raw), tool=mut)
    check("C15", "contenu force en echec : sortie 1", rc == 1, out[-700:])
    check("C15", "fichier remis a l original", read(cfg) == raw)
    check("C15", "droits identiques apres retour", descriptor_sha(cfg) == desc_before and desc_before != "")
    check("C15", "verdict restaure annonce", "restaure : contenu et droits identiques a l original" in out, out[-500:])
    check("C15", "aucune temporaire restante", not any(f.endswith(".tmp") for f in os.listdir(os.path.join(d, "backup"))))
    check("C15", "pas de fuite du faux secret", SECRET not in out)

    # ---------------- reserve du 16/12 : contenu intact, droits touches par une ecriture qui echoue
    # module_ecriture_echoue() : ecriture echouant apres avoir touche les droits, contenu intact. Avec un
    # faux Set-Acl (C44), la remise des droits ne peut pas reussir : le banc mesure alors les droits et
    # lit ce que l outil en ecrit.
    REMIS = "droits : identiques a ceux d avant l ecriture (remise tentee puis verifiee)"
    # Libelles de l etat lu apres la tentative d ecriture (revue NanoClaw du 16/12, point 3) : un
    # descripteur illisible n est pas annonce comme des droits differents.
    ILLISIBLE = "ECHEC : descripteur de droits du fichier illisible apres la tentative d ecriture"
    DIFFERENT = "ECHEC : droits du fichier differents de ceux d avant l ecriture"
    d43, cfg43 = setup("c43-droits-remis", raw)
    desc43 = descriptor_sha(cfg43)
    rc, out = run(droits_args(d43, raw))
    check("C43", "ecriture echouee apres avoir touche les droits : sortie 1", rc == 1, out[-700:])
    check("C43", "contenu intact", read(cfg43) == raw)
    check("C43", "l echec d ecriture est rapporte", "ECHEC d ecriture : FAUX-ECHEC" in out, out[-400:])
    check("C43", "libelle : droits differents de ceux d avant l ecriture, pas illisible",
          DIFFERENT in out and ILLISIBLE not in out, out[-600:])
    check("C43", "droits remis : empreinte du descripteur identique a celle d avant", descriptor_sha(cfg43) == desc43 != "", desc43)
    check("C43", "verdict annonce : remise tentee puis verifiee", REMIS in out, out[-600:])
    check("C43", "aucune temporaire restante", not any(f.endswith(".tmp") for f in os.listdir(os.path.join(d43, "backup"))))
    kept43 = [os.path.join(d43, "backup", f) for f in os.listdir(os.path.join(d43, "backup"))]
    check("C43", "l arret nomme les fichiers de la pose crees par cette execution et conserves (%d sur disque)" % len(kept43),
          len(kept43) == 3 and LIGNE_CONSERVES in out and all(f in out for f in kept43), out[-900:])
    check("C43", "pas de fuite du faux secret", SECRET not in out)

    d44, cfg44 = setup("c44-droits-non-remis", raw)
    desc44 = descriptor_sha(cfg44)
    rc, out = run(droits_args(d44, raw, fake_set_acl=True))
    n44 = appels_set_acl(d44)
    check("C44", "faux Set-Acl : sortie 1", rc == 1, out[-700:])
    check("C44", "contenu intact", read(cfg44) == raw)
    check("C44", "libelle : droits differents de ceux d avant l ecriture, pas illisible",
          DIFFERENT in out and ILLISIBLE not in out, out[-600:])
    check("C44", "la remise des droits a ete tentee : le faux Set-Acl a ete appele (%d appel(s))" % n44, n44 >= 1, out[-600:])
    check("C44", "droits encore differents de ceux d avant (mesure independante)", descriptor_sha(cfg44) != desc44)
    check("C44", "verdict annonce : droits NON remis, jamais announces remis",
          "ATTENTION : droits NON remis" in out and REMIS not in out, out[-600:])
    check("C44", "contenu annonce non modifie", "web.config non modifie (sha256 " + sha(raw) + ")" in out, out[-600:])
    check("C44", "aucune temporaire restante", not any(f.endswith(".tmp") for f in os.listdir(os.path.join(d44, "backup"))))
    check("C44", "pas de fuite du faux secret", SECRET not in out)

    NDL_REMISE = "try { Restore-FileDescriptor -Path $cfg -Descriptor0 $desc0 } catch { $rsErr = $_.Exception.Message }"
    NDL_VERDICT = "try { $rsOk = (Test-FileDescriptorEqual $desc0 (Get-FileDescriptor -Path $cfg)) } catch { }"
    m_remise = mutant("restauration-droits", NDL_REMISE, "try { } catch { }")
    d, cfg = setup("m-restauration-droits-remis", raw)
    desc0 = descriptor_sha(cfg)
    rc, out = run(droits_args(d, raw), tool=m_remise)
    check("C43", "MUTANT restauration-droits : tue (remise des droits retiree : empreinte %s au lieu de %s)"
          % (descriptor_sha(cfg)[:16], desc0[:16]), rc != 1 or descriptor_sha(cfg) != desc0, out[-600:])
    d, cfg = setup("m-restauration-droits-faux", raw)
    rc, out = run(droits_args(d, raw, fake_set_acl=True), tool=m_remise)
    check("C44", "MUTANT restauration-droits : egalement vu par le faux Set-Acl (%d appel(s) au lieu d au moins un)" % appels_set_acl(d),
          rc == 1 and appels_set_acl(d) == 0, out[-600:])
    m_verdict = mutant("resultat-droits", NDL_VERDICT, "try { $rsOk = $true } catch { }")
    d, cfg = setup("m-resultat-droits-faux", raw)
    desc0 = descriptor_sha(cfg)
    rc, out = run(droits_args(d, raw, fake_set_acl=True), tool=m_verdict)
    check("C44", "MUTANT resultat-droits : tue (des droits annonces remis alors que l empreinte est %s au lieu de %s)"
          % (descriptor_sha(cfg)[:16], desc0[:16]), rc == 1 and REMIS in out and descriptor_sha(cfg) != desc0, out[-600:])

    # ---------------- revue NanoClaw du 16/12 (points 2 et 3) : les libelles de sortie d un echec
    # d ecriture. C45 : descripteur illisible a la premiere lecture APRES la tentative -> dit illisible,
    # non different ; remise tentee puis verifiee. C46 : le retour arriere restaure le contenu sans les
    # droits -> l adresse du descripteur d origine est dans la sortie.
    d45, cfg45 = setup("c45-descripteur-illisible", raw)
    desc45 = descriptor_sha(cfg45)
    rc, out = run(module_args(d45, raw, module_descripteur_illisible(d45)))
    check("C45", "descripteur illisible apres la tentative d ecriture : sortie 1", rc == 1, out[-700:])
    check("C45", "contenu intact", read(cfg45) == raw)
    check("C45", "l echec d ecriture est rapporte", "ECHEC d ecriture : FAUX-ECHEC" in out, out[-400:])
    check("C45", "libelle : descripteur illisible apres la tentative d ecriture", ILLISIBLE in out, out[-600:])
    check("C45", "libelle : jamais annonce comme des droits differents", DIFFERENT not in out, out[-600:])
    check("C45", "verdict annonce : remise tentee puis verifiee", REMIS in out, out[-600:])
    check("C45", "droits inchanges : empreinte du descripteur identique a celle d avant",
          descriptor_sha(cfg45) == desc45 != "", desc45)
    check("C45", "aucune temporaire restante", not any(f.endswith(".tmp") for f in os.listdir(os.path.join(d45, "backup"))))
    check("C45", "pas de fuite du faux secret", SECRET not in out)

    d46, cfg46 = setup("c46-retour-arriere-droits", raw)
    desc46 = descriptor_sha(cfg46)
    sddl46 = descriptor_sddl(cfg46)
    rc, out = run(module_args(d46, raw, module_droits_touches(d46)))
    sddls = [f for f in os.listdir(os.path.join(d46, "backup")) if f.endswith(".acl.sddl")]
    check("C46", "retour arriere : contenu restaure sans les droits : sortie 1", rc == 1, out[-700:])
    check("C46", "contenu restaure", read(cfg46) == raw)
    check("C46", "libelle : contenu restaure, MAIS les droits ne sont pas ceux d origine",
          "contenu restaure, MAIS les droits ne sont pas ceux d origine" in out, out[-600:])
    check("C46", "jamais annonce restaure avec ses droits",
          "restaure : contenu et droits identiques a l original" not in out, out[-600:])
    check("C46", "l adresse du descripteur d origine est dans la sortie",
          len(sddls) == 1 and ("descripteur d origine : " + os.path.join(d46, "backup", sddls[0])) in out, out[-600:])
    check("C46", "ce fichier porte le descripteur d avant, lu par le banc (SDDL identique)",
          len(sddls) == 1 and open(os.path.join(d46, "backup", sddls[0]), encoding="utf-8").read().strip() == sddl46,
          sddl46[-120:])
    check("C46", "droits reellement differents (mesure independante)", descriptor_sha(cfg46) != desc46)
    check("C46", "libelle : droits differents de ceux d avant l ecriture, pas illisible",
          DIFFERENT in out and ILLISIBLE not in out, out[-600:])
    check("C46", "aucune temporaire restante", not any(f.endswith(".tmp") for f in os.listdir(os.path.join(d46, "backup"))))
    check("C46", "pas de fuite du faux secret", SECRET not in out)

    NDL_ILLISIBLE = "if ($null -eq $descNow) { '" + ILLISIBLE + "' }"
    NDL_DIFFERENTS = "elseif (-not $descOk) { '" + DIFFERENT + " (lus apres la tentative)' }"
    NDL_ADRESSE = ("'ATTENTION : contenu restaure, MAIS les droits ne sont pas ceux d origine "
                   "(ou ne se lisent plus) | descripteur d origine : ' + $sddlFile")
    m_ill = mutant("libelle-illisible", NDL_ILLISIBLE, "if ($false) { }")
    d, cfg = setup("m-libelle-illisible", raw)
    rc, out = run(module_args(d, raw, module_descripteur_illisible(d)), tool=m_ill)
    check("C45", "MUTANT libelle-illisible : tue (le descripteur illisible est annonce comme des droits differents)",
          rc == 1 and ILLISIBLE not in out and DIFFERENT in out, out[-600:])
    m_dif = mutant("libelle-differents", NDL_DIFFERENTS, "if ($false) { }")
    d, cfg = setup("m-libelle-differents", raw)
    rc, out = run(droits_args(d, raw), tool=m_dif)
    check("C43", "MUTANT libelle-differents : tue (des droits touches apres l ecriture sont annonces sans leur libelle)",
          rc == 1 and "ECHEC d ecriture : FAUX-ECHEC" in out and DIFFERENT not in out and ILLISIBLE not in out, out[-600:])
    m_adr = mutant("adresse-descripteur", NDL_ADRESSE,
                   "'ATTENTION : contenu restaure, MAIS les droits ne sont pas ceux d origine'")
    d, cfg = setup("m-adresse-descripteur", raw)
    rc, out = run(module_args(d, raw, module_droits_touches(d)), tool=m_adr)
    check("C46", "MUTANT adresse-descripteur : tue (retour arriere annonce sans l adresse du descripteur d origine)",
          rc == 1 and "contenu restaure, MAIS" in out and "descripteur d origine : " not in out, out[-600:])

    # ---------------- contre-lecture po-2023 du 16/12 : la relecture qui suit un remplacement echoue
    # C47 : verrou exclusif apres le remplacement commite -> la relecture echoue ; l arret annonce ETAT
    #       INDETERMINE avec la sauvegarde et le descripteur d origine, jamais "non modifie" (le fichier
    #       EST modifie : mesure independante du banc). C48 : verrou transitoire -> relecture retentee.
    # C49 : verrou apres le remplacement du retour arriere -> ETAT INDETERMINE "retour arriere".
    TENTE = "ETAT INDETERMINE : le remplacement du web.config a ete tente et son resultat n a pas pu etre relu"
    TENTE_RB = "ETAT INDETERMINE : un retour arriere (remise de la sauvegarde) a ete tente et son resultat n a pas pu etre relu"
    d47, cfg47 = setup("c47-relecture-verrouillee", raw)
    rc, out = run(module_args(d47, raw, module_relecture_verrouillee(d47)))
    b47 = os.path.join(d47, "backup")
    bak47 = [f for f in os.listdir(b47) if f.endswith(".bak")]
    sddl47 = [f for f in os.listdir(b47) if f.endswith(".acl.sddl")]
    check("C47", "relecture impossible apres le remplacement : sortie 1", rc == 1, out[-900:])
    check("C47", "le fichier EST modifie (mesure independante) : le remplacement a bien eu lieu", read(cfg47) == new_raw)
    check("C47", "l arret annonce ETAT INDETERMINE (remplacement tente, resultat non relu)", TENTE in out, out[-900:])
    check("C47", "l arret n affirme jamais non modifie", "non modifie" not in out, out[-900:])
    check("C47", "l arret nomme la sauvegarde de l original",
          len(bak47) == 1 and ("sauvegarde de l original : " + os.path.join(b47, bak47[0])) in out, out[-900:])
    check("C47", "l arret nomme le descripteur d origine",
          len(sddl47) == 1 and ("descripteur d origine : " + os.path.join(b47, sddl47[0])) in out, out[-900:])
    pose47 = [f for f in os.listdir(b47) if f.endswith(".pose.txt")]
    check("C47", "l arret nomme les fichiers de la pose crees par cette execution et conserves (sauvegarde, descripteur, fiche)",
          len(bak47) == 1 and len(sddl47) == 1 and len(pose47) == 1 and LIGNE_CONSERVES in out
          and all(os.path.join(b47, f) in out for f in bak47 + sddl47 + pose47), out[-900:])
    check("C47", "aucune temporaire restante", not any(f.endswith(".tmp") for f in os.listdir(b47)))
    check("C47", "pas de fuite du faux secret", SECRET not in out)

    d48, cfg48 = setup("c48-relecture-verrou-transitoire", raw)
    desc48 = descriptor_sha(cfg48)
    rc, out = run(module_args(d48, raw, module_relecture_verrouillee(d48, release=True)))
    check("C48", "verrou transitoire : sortie 0, EFFECTUE", rc == 0 and "EFFECTUE : web.config modifie" in out, out[-900:])
    check("C48", "verrou transitoire : octets ecrits = attendu independant", read(cfg48) == new_raw)
    check("C48", "verrou transitoire : la relecture a ete retentee et annoncee",
          re.search(r"relecture apres la tentative d ecriture : reussie a l essai [2-6] \(acces refuse ou verrou transitoire\)", out) is not None, out[-900:])
    check("C48", "verrou transitoire : descripteur de droits identique", descriptor_sha(cfg48) == desc48 != "", desc48)
    check("C48", "verrou transitoire : jamais annonce ETAT INDETERMINE", "ETAT INDETERMINE" not in out, out[-900:])
    check("C48", "verrou transitoire : aucune temporaire restante", not any(f.endswith(".tmp") for f in os.listdir(os.path.join(d48, "backup"))))
    check("C48", "pas de fuite du faux secret", SECRET not in out)

    d49, cfg49 = setup("c49-relecture-retour-verrouillee", raw)
    rc, out = run(module_args(d49, raw, module_relecture_verrouillee(d49, lock_on=2, touch_first=True)))
    b49 = os.path.join(d49, "backup")
    bak49 = [f for f in os.listdir(b49) if f.endswith(".bak")]
    sddl49 = [f for f in os.listdir(b49) if f.endswith(".acl.sddl")]
    check("C49", "relecture impossible apres le retour arriere : sortie 1", rc == 1, out[-900:])
    check("C49", "l arret annonce ETAT INDETERMINE (retour arriere tente, resultat non relu)", TENTE_RB in out, out[-900:])
    check("C49", "l arret n affirme jamais non modifie ni restaure",
          "non modifie" not in out and "web.config restaure" not in out, out[-900:])
    check("C49", "l arret nomme la sauvegarde de l original et le descripteur d origine",
          len(bak49) == 1 and ("sauvegarde de l original : " + os.path.join(b49, bak49[0])) in out
          and len(sddl49) == 1 and ("descripteur d origine : " + os.path.join(b49, sddl49[0])) in out, out[-900:])
    check("C49", "contenu remis a l original (mesure independante : le retour arriere avait bien eu lieu)", read(cfg49) == raw)
    check("C49", "aucune temporaire restante", not any(f.endswith(".tmp") for f in os.listdir(b49)))
    check("C49", "pas de fuite du faux secret", SECRET not in out)

    NDL_INDET_POSE = "$script:Written = 'indetermine-pose'"
    m_indp = mutant("etat-indetermine-pose", NDL_INDET_POSE, "$null = 0")
    d, cfg = setup("m-etat-indetermine-pose", raw)
    rc, out = run(module_args(d, raw, module_relecture_verrouillee(d)), tool=m_indp)
    check("C47", "MUTANT etat-indetermine-pose : tue (l arret annonce web.config non modifie alors que le fichier est modifie)",
          rc == 1 and TENTE not in out and "=> web.config non modifie" in out and read(cfg) == new_raw, out[-900:])
    NDL_RELANCE = "if ($script:Relance -ge 5) { throw }"
    m_rel = mutant("relance-lecture", NDL_RELANCE, "if ($script:Relance -ge 0) { throw }")
    d, cfg = setup("m-relance-lecture", raw)
    rc, out = run(module_args(d, raw, module_relecture_verrouillee(d, release=True)), tool=m_rel)
    check("C48", "MUTANT relance-lecture : tue (un verrou transitoire fait echouer l outil : sortie %d au lieu de 0)" % rc,
          rc == 1 and TENTE in out and read(cfg) == new_raw, out[-900:])
    NDL_INDET_RB = "$script:Written = 'indetermine-retour'"
    m_indr = mutant("etat-indetermine-retour", NDL_INDET_RB, "$null = 0")
    d, cfg = setup("m-etat-indetermine-retour", raw)
    rc, out = run(module_args(d, raw, module_relecture_verrouillee(d, lock_on=2, touch_first=True)), tool=m_indr)
    check("C49", "MUTANT etat-indetermine-retour : tue (l arret sur le retour arriere illisible n annonce pas ETAT INDETERMINE)",
          rc == 1 and TENTE_RB not in out, out[-900:])

    # ---------------- generalisation par nom d'entree
    H_NEW = "max-age=31536000"
    hsts_new = expected(raw, "max-age=300", H_NEW)
    d, cfg = setup("c26-autre-nom", raw)
    rc, out = run(base_args(d, raw, newval=H_NEW, oldval="max-age=300", name=HSTS))
    check("C26", "autre nom (HSTS) : dry-run exit 0", rc == 0, out[-400:])
    check("C26", "autre nom : taille cible annoncee", ("taille : %d o -> %d o" % (len(raw), len(hsts_new))) in out, out[-500:])
    check("C26", "autre nom : dry-run ne modifie pas", read(cfg) == raw)
    rc, out = run(apply_args(d, raw, newval=H_NEW, oldval="max-age=300", name=HSTS))
    check("C26", "autre nom : apply exit 0", rc == 0, out[-500:])
    check("C26", "autre nom : octets ecrits = attendu independant", read(cfg) == hsts_new)
    poses = [f for f in os.listdir(os.path.join(d, "backup")) if f.endswith(".pose.txt")]
    check("C26", "autre nom : la fiche de pose nomme l entree posee",
          len(poses) == 1 and "entree           : " + HSTS in open(os.path.join(d, "backup", poses[0]), encoding="utf-8").read())

    raw27 = fixture(other='<add name="X Bad Name" value="un" />')
    d, cfg = setup("c27-nom-invalide", raw27)
    refuse("C27", "-Name invalide (espace : pas un jeton d en-tete)", base_args(d, raw27, newval="deux", oldval="un", name="X Bad Name"),
           raw27, "n est pas un jeton d en-tete")

    d, cfg = setup("c28-deux-zones", RAW_2ZONES)
    refuse("C28", "deux zones <customHeaders>", base_args(d, RAW_2ZONES), RAW_2ZONES, "element(s) <customHeaders>")

    d, cfg = setup("c29-sans-default-src", raw)
    refuse("C29", "valeur CSP sans directive default-src (nom Report-Only)", base_args(d, raw, newval=NO_DEFAULT), raw, "default-src")

    raw30 = fixture(csp_tag='<add name="%s" value="%s" />' % (BLOCKING, OLD))
    new30 = expected(raw30, OLD, NEW)
    d, cfg = setup("c30-nom-bloquant", raw30)
    rc, out = run(base_args(d, raw30, name=BLOCKING))
    check("C30", "nom CSP bloquant : dry-run exit 0", rc == 0, out[-400:])
    check("C30", "nom CSP bloquant : dry-run ne modifie pas", read(cfg) == raw30)
    rc, out = run(apply_args(d, raw30, name=BLOCKING))
    check("C30", "nom CSP bloquant : apply exit 0", rc == 0, out[-500:])
    check("C30", "nom CSP bloquant : octets ecrits = attendu independant", read(cfg) == new30)

    d, cfg = setup("c31-bloquant-sans-default-src", raw30)
    refuse("C31", "nom CSP bloquant + valeur sans default-src", base_args(d, raw30, newval=NO_DEFAULT, name=BLOCKING), raw30, "default-src")

    d, cfg = setup("c32-name-absent", raw)
    rc, out = run(base_args(d, raw, name=False))
    check("C32", "-Name absent : la valeur par defaut est l entree Report-Only", rc == 0 and sha(new_raw) in out, out[-400:])
    check("C32", "-Name absent : rien modifie", read(cfg) == raw)

    d, cfg = setup("c33-aclmodule-absent", raw)
    rc, out = run(base_args(d, raw, acl=False))
    check("C33", "-AclModule absent : le module est trouve a cote de l outil", rc == 0 and sha(new_raw) in out, out[-400:])
    check("C33", "-AclModule absent : rien modifie", read(cfg) == raw)

    d, cfg = setup("c34-casse-du-nom", raw)
    refuse("C34", "nom d une autre casse que le fichier (la casse du fichier fait foi)", base_args(d, raw, name=NAME.lower()), raw, "0 balise(s)")

    raw35 = fixture(extra_after="<clear />")
    d, cfg = setup("c35-clear-apres", raw35)
    refuse("C35", "<clear> apres l <add>", base_args(d, raw35), raw35, "<clear> APRES le <add>")

    raw36 = fixture(extra_before='<remove name="%s" />' % NAME)
    d, cfg = setup("c36-remove-avant", raw36)
    rc, out = run(base_args(d, raw36))
    check("C36", "<remove> du nom AVANT l <add> (entree heritee remplacee) : dry-run exit 0", rc == 0, out[-400:])
    rc, out = run(apply_args(d, raw36))
    check("C36", "<remove> du nom AVANT l <add> : apply exit 0", rc == 0, out[-500:])
    check("C36", "<remove> du nom AVANT l <add> : octets ecrits = attendu independant", read(cfg) == expected(raw36, OLD, NEW))

    raw37 = fixture(extra_before='<foo name="%s" value="zz" />' % NAME)
    d, cfg = setup("c37-autre-balise", raw37)
    refuse("C37", "une autre balise que <add> ou <remove> porte le nom", base_args(d, raw37), raw37, "XML : <foo> portant le nom")

    alone_dir = os.path.join(BENCH, "outil-seul")
    os.makedirs(alone_dir)
    alone = os.path.join(alone_dir, os.path.basename(TOOL))
    shutil.copyfile(TOOL, alone)
    d, cfg = setup("c38-outil-seul", raw)
    rc, out = run(base_args(d, raw, acl=False), tool=alone)
    check("C38", "outil copie seul (aucun module a cote), sans -AclModule : exit 2", rc == 2, out[-300:])
    check("C38", "outil seul : motif 'module de descripteur absent'", "module de descripteur absent" in out, out[-300:])
    check("C38", "outil seul : fichier intact", read(cfg) == raw)

    text_nozone = text
    for line in ('      <customHeaders>\r\n', '      </customHeaders>\r\n'):
        assert text_nozone.count(line) == 1
        text_nozone = text_nozone.replace(line, '')
    RAW_NOZONE = b"\xef\xbb\xbf" + text_nozone.encode("utf-8")
    d, cfg = setup("c39-sans-zone", RAW_NOZONE)
    refuse("C39", "aucune zone <customHeaders> dans le document", base_args(d, RAW_NOZONE), RAW_NOZONE, "introuvable dans le document")

    # ---------------- contre-revue po-2023 du 17/12 (reserve de preservation) : la collision d horodatage
    # etait testee sur le seul .bak ; les deux annexes etaient ecrites avec ecrasement, et les deux
    # temporaires ecrasees puis retirees par le menage. L horodatage des fichiers de pose est l horloge
    # REELLE a la seconde (-NowForTest ne regle que la fenetre) : le banc cree donc, pour chaque seconde
    # d une fenetre a venir, le fichier de collision dans le dossier de sauvegarde ; une seule de ces
    # secondes est celle ou l outil tourne. Si l outil mettait plus que la fenetre a demarrer, les
    # assertions echouent en rouge (dossier non identique) : elles ne sautent pas.
    ANNEXES = (".bak", ".acl.sddl", ".pose.txt", ".tmp", ".rollback.tmp")
    COL_REFUS = "un fichier de la pose du meme horodatage existe deja, rien n est ecrase"
    NDL_CINQ = "foreach ($c in @($bak, $sddlFile, $poseFile, $tmpPose, $tmpRetour)) {"
    NDL_BYTES = "function New-FileBytes([string]$p, [byte[]]$b) {\n    $script:Created = ''\n    $f = [System.IO.File]::Open($p, [System.IO.FileMode]::CreateNew"
    NDL_OPEN = "function Open-NewFile([string]$p) {\n    [System.IO.File]::Open($p, [System.IO.FileMode]::CreateNew"
    NDL_COPY = "New-FileBytes $dst ([System.IO.File]::ReadAllBytes($src))"
    # 12e revision (reserve po-2023 du 19/12) : les octets attendus de la temporaire sont notes AVANT son chemin.
    NDL_POSE_TMP = "    $tf = Open-NewFile $tmpPose\n    $script:TmpBytes = $newBytes\n    $script:Tmp = $tmpPose\n"
    NDL_RB_TMP = "        $tf = Open-NewFile $tmpRetour\n        $script:TmpBytes = $rbTmpBytes\n        $script:Tmp = $tmpRetour\n"

    def collides(bdir, annex, window=300):
        t0 = datetime.datetime.now(datetime.timezone.utc)
        for i in range(window):
            s = (t0 + datetime.timedelta(seconds=i)).strftime("%Y-%m-%dT%H%M%SZ")
            open(os.path.join(bdir, "web.config." + s + annex), "wb").write(("ETRANGER-" + annex).encode("ascii"))
        return window

    def snapshot(bdir):
        return {f: open(os.path.join(bdir, f), "rb").read() for f in os.listdir(bdir)}

    def intactes(bdir, annex):
        """Fichiers de collision encore a leur contenu d origine (ni ecrases, ni retires)."""
        ref = ("ETRANGER-" + annex).encode("ascii")
        return sum(1 for f in os.listdir(bdir) if f.endswith(annex) and open(os.path.join(bdir, f), "rb").read() == ref)

    def annonces(out):
        """Lignes nommees par le pied d un refus (en-tete CONSERVES puis lignes inductees), telles
        que l outil les ecrit -- a comparer a ce que le banc voit dans le dossier."""
        lignes, apres = [], False
        for l in out.splitlines():
            if not apres:
                apres = l.strip() == CONSERVES
            elif l.startswith("   ") and l.strip():
                lignes.append(l.strip())
            else:
                break
        return lignes

    RANG_POSE = {".bak": 0, ".acl.sddl": 1, ".pose.txt": 2}

    def ordre_pose(bdir, noms):
        """Chemins attendus dans le pied : l ordre ou l outil cree les fichiers de la pose (sauvegarde,
        descripteur d origine, fiche), pas l ordre alphabetique du dossier."""
        return [os.path.join(bdir, f) for f in
                sorted(noms, key=lambda f: RANG_POSE[re.sub(r"^web\.config\.[0-9TZ:-]+", "", f)])]

    def module_pose_puis_droits_touches(d):
        """Module de banc derive du vrai : le vrai remplacement, puis une entree explicite ajoutee aux
        droits du fichier au PREMIER remplacement seulement (contenu modifie et droits differents :
        l outil tente le retour arriere, dont le remplacement doit, lui, rendre les droits d origine)."""
        p = os.path.join(d, "acl-pose-puis-droits-touches.ps1")
        t = (
            "# Module de banc (W2-77, reserve du 17/12) : le vrai remplacement, puis les droits touches\n"
            "# au premier remplacement seulement.\n"
            ". '%s'\n"
            "$w277BenchRealReplace = (Get-Command -Name Invoke-FileReplacePreservingDescriptor -CommandType Function).ScriptBlock\n"
            "$w277BenchRealSetAcl = @(Get-Command -Name Set-Acl -CommandType Cmdlet)[0]\n"
            "$script:w277N = 0\n"
            "function Invoke-FileReplacePreservingDescriptor {\n"
            "    param($TempFile, $Path, $Descriptor0)\n"
            "    & $w277BenchRealReplace -TempFile $TempFile -Path $Path -Descriptor0 $Descriptor0\n"
            "    $script:w277N++\n"
            "    if ($script:w277N -eq 1) {\n"
            "        $acl = Get-Acl -LiteralPath $Path\n"
            "        [void]$acl.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier('%s')), [System.Security.AccessControl.FileSystemRights]::Read, [System.Security.AccessControl.AccessControlType]::Allow)))\n"
            "        & $w277BenchRealSetAcl -LiteralPath $Path -AclObject $acl\n"
            "    }\n"
            "}\n" % (ACL, SDDL_EXTRA_SID))
        open(p, "w", encoding="utf-8", newline="").write(t)
        return p

    def retour_args(d, raw):
        return module_args(d, raw, module_pose_puis_droits_touches(d))

    RESTAURE = "=> web.config restaure : contenu et droits identiques a l original"
    d, cfg = setup("c52-temoin-retour-arriere", raw)
    desc_r = descriptor_sha(cfg)
    rc, out = run(retour_args(d, raw))
    check("C52", "TEMOIN retour arriere (pose reelle puis droits touches) : sortie 1, contenu et droits remis", rc == 1 and RESTAURE in out, out[-600:])
    check("C52", "TEMOIN retour arriere : octets remis a l original (mesure independante)", read(cfg) == raw)
    check("C52", "TEMOIN retour arriere : descripteur de droits identique", descriptor_sha(cfg) == desc_r != "", desc_r)
    check("C52", "TEMOIN retour arriere : aucune temporaire restante", not any(f.endswith(".tmp") for f in os.listdir(os.path.join(d, "backup"))))
    kept_r = [os.path.join(d, "backup", f) for f in os.listdir(os.path.join(d, "backup"))]
    check("C52", "TEMOIN retour arriere : l arret nomme les fichiers de la pose crees par cette execution et conserves (%d sur disque)" % len(kept_r),
          len(kept_r) == 3 and LIGNE_CONSERVES in out and all(f in out for f in kept_r), out[-900:])

    for annex in ANNEXES:
        d, cfg = setup("c50-collision" + annex, raw)
        bdir = os.path.join(d, "backup")
        n_win = collides(bdir, annex)
        before = snapshot(bdir)
        rc, out = run(apply_args(d, raw))
        after = snapshot(bdir)
        nomme = re.search(re.escape("rien n est ecrase : ") + r"(.+)", out)
        check("C50", "collision %s : refus avant toute ecriture (exit 2)" % annex, rc == 2, out[-400:])
        check("C50", "collision %s : motif du refus" % annex, COL_REFUS in out, out[-300:])
        check("C50", "collision %s : le pied dit « rien n a ete ecrit », vrai ici (l execution n a rien cree)" % annex,
              RIEN_ECRIT in out and CONSERVES not in out, out[-400:])
        check("C50", "collision %s : le fichier en collision est nomme, et c est un fichier de la fenetre" % annex,
              nomme is not None and os.path.basename(nomme.group(1).strip()) in before, out[-300:])
        check("C50", "collision %s : dossier de sauvegarde IDENTIQUE (ni sauvegarde orpheline, ni fichier ecrase)" % annex,
              after == before, "%d fichier(s) avant, %d apres ; neufs : %s" % (len(before), len(after), sorted(set(after) - set(before))[:5]))
        check("C50", "collision %s : fichier intact" % annex, read(cfg) == raw)
        check("C50", "collision %s : pas de fuite du faux secret" % annex, SECRET not in out)

    # C51 : sans le test des cinq noms, seule la creation exclusive tient.
    m_cinq = mutant("collision-cinq-noms", NDL_CINQ, "foreach ($c in @($bak)) {")
    m_aucun = mutant("collision-aucun-nom", NDL_CINQ, "foreach ($c in @()) {")
    m_tmp_avant = mutant_multi("tmp-declaree-avant-creation", [(NDL_CINQ, "foreach ($c in @($bak)) {"),
                                                              (NDL_POSE_TMP, "    $script:TmpBytes = $newBytes\n    $script:Tmp = $tmpPose\n    $tf = Open-NewFile $tmpPose\n")])
    m_rb_avant = mutant_multi("rollback-tmp-declaree-avant-creation", [(NDL_CINQ, "foreach ($c in @($bak)) {"),
                                                                       (NDL_RB_TMP, "        $script:TmpBytes = $rbTmpBytes\n        $script:Tmp = $tmpRetour\n        $tf = Open-NewFile $tmpRetour\n")])

    for annex in (".acl.sddl", ".pose.txt"):
        d, cfg = setup("c51-sans-test" + annex, raw)
        bdir = os.path.join(d, "backup")
        n_win = collides(bdir, annex)
        before = snapshot(bdir)
        rc, out = run(apply_args(d, raw), tool=m_cinq)
        after = snapshot(bdir)
        neufs = sorted(set(after) - set(before))
        check("C51", "sans le test des cinq noms, collision %s : la creation exclusive refuse (exit 2, nom deja pris)" % annex,
              rc == 2 and NOM_DEJA_PRIS in out, out[-400:])
        check("C51", "sans le test des cinq noms, collision %s : aucune annexe etrangere ecrasee ni retiree (%d/%d)" % (annex, intactes(bdir, annex), n_win),
              all(after.get(f) == b for f, b in before.items()) and intactes(bdir, annex) == n_win)
        suffixes = sorted(re.sub(r"^web\.config\.[0-9TZ:-]+", "", f) for f in neufs)
        baks51 = [f for f in neufs if f.endswith(".bak")]
        check("C51", "MUTANT collision-cinq-noms : tue (collision %s : creation exclusive en refus 2, sauvegarde orpheline comptee : %s)" % (annex, suffixes),
              rc == 2 and suffixes == ([".bak"] if annex == ".acl.sddl" else [".acl.sddl", ".bak"])
              and len(baks51) == 1 and after[baks51[0]] == raw, str(neufs))
        check("C51", "sans le test des cinq noms, collision %s : fichier intact" % annex, read(cfg) == raw)
        check("C51", "sans le test des cinq noms, collision %s : le pied du refus nomme exactement les fichiers crees et conserves (%s), et jamais « rien n a ete ecrit »" % (annex, suffixes),
              CONSERVES in out and RIEN_ECRIT not in out and annonces(out) == ordre_pose(bdir, neufs),
              str(annonces(out))[-400:])

    d, cfg = setup("c51-sans-test.tmp", raw)
    bdir = os.path.join(d, "backup")
    n_win = collides(bdir, ".tmp")
    before = snapshot(bdir)
    rc, out = run(apply_args(d, raw), tool=m_cinq)
    after = snapshot(bdir)
    neufs = sorted(set(after) - set(before))
    check("C51", "sans le test des cinq noms, collision .tmp : la creation exclusive refuse l ecriture (sortie 1 annonce, fichier intact)",
          rc == 1 and "ECHEC d ecriture : " in out and "=> web.config non modifie" in out and read(cfg) == raw, out[-500:])
    check("C51", "sans le test des cinq noms, collision .tmp : la temporaire etrangere n est ni ecrasee ni retiree (%d/%d)" % (intactes(bdir, ".tmp"), n_win),
          all(after.get(f) == b for f, b in before.items()) and intactes(bdir, ".tmp") == n_win)
    check("C51", "sans le test des cinq noms, collision .tmp : sauvegarde et annexes conservees (%s)" % neufs,
          sorted(re.sub(r"^web\.config\.[0-9TZ:-]+", "", f) for f in neufs) == [".acl.sddl", ".bak", ".pose.txt"], str(neufs))
    check("C51", "sans le test des cinq noms, collision .tmp : l arret nomme ces trois fichiers comme crees par cette execution et conserves",
          LIGNE_CONSERVES in out and all(os.path.join(bdir, f) in out for f in neufs) and len(neufs) == 3, out[-900:])
    # 12e revision (reserve po-2023 du 19/12) : le retrait exige une relecture identique ; l absence de la
    # garde d ordre ne se voit donc plus par le retrait du fichier etranger (elle est interdite de toute
    # facon) mais par une ligne ATTENTION qui parle de lui comme d une temporaire de cette execution.
    check("C51", "sans le test des cinq noms, collision .tmp : la sortie ne parle pas du fichier etranger comme d une temporaire de cette execution (aucune ligne ATTENTION NON retire)",
          NON_RETIRE not in out, out[-500:])
    d, cfg = setup("c51-tmp-declaree-avant", raw)
    bdir = os.path.join(d, "backup")
    n_win = collides(bdir, ".tmp")
    rc, out = run(apply_args(d, raw), tool=m_tmp_avant)
    check("C51", "MUTANT tmp-declaree-avant-creation : tue (la sortie parle du fichier etranger comme d une temporaire de cette execution : ligne ATTENTION NON retire ; le fichier reste intact dans les deux cas depuis la 12e revision, la relecture interdisant son retrait : %d/%d intactes)"
          % (intactes(bdir, ".tmp"), n_win), NON_RETIRE in out and read(cfg) == raw, out[-300:])

    d, cfg = setup("c51-sans-test.rollback.tmp", raw)
    bdir = os.path.join(d, "backup")
    n_win = collides(bdir, ".rollback.tmp")
    rc, out = run(retour_args(d, raw), tool=m_cinq)
    after = snapshot(bdir)
    check("C51", "sans le test des cinq noms, collision .rollback.tmp : le retour arriere est refuse par la creation exclusive (sortie 1 annonce)",
          rc == 1 and "RESTAURATION ECHOUEE : " in out and RESTAURE not in out, out[-500:])
    check("C51", "sans le test des cinq noms, collision .rollback.tmp : le fichier reste a la valeur cible (mesure independante)", read(cfg) == new_raw)
    check("C51", "sans le test des cinq noms, collision .rollback.tmp : la temporaire etrangere n est ni ecrasee ni retiree (%d/%d)" % (intactes(bdir, ".rollback.tmp"), n_win),
          intactes(bdir, ".rollback.tmp") == n_win and any(f.endswith(".pose.txt") for f in after))
    check("C51", "sans le test des cinq noms, collision .rollback.tmp : la sortie ne parle pas du fichier etranger comme d une temporaire de cette execution (aucune ligne ATTENTION NON retire)",
          NON_RETIRE not in out, out[-500:])
    d, cfg = setup("c51-rollback-tmp-declaree-avant", raw)
    bdir = os.path.join(d, "backup")
    n_win = collides(bdir, ".rollback.tmp")
    rc, out = run(retour_args(d, raw), tool=m_rb_avant)
    check("C51", "MUTANT rollback-tmp-declaree-avant-creation : tue (la sortie parle du fichier etranger comme d une temporaire de cette execution : ligne ATTENTION NON retire ; le fichier reste intact dans les deux cas depuis la 12e revision : %d/%d intactes)"
          % (intactes(bdir, ".rollback.tmp"), n_win), NON_RETIRE in out, out[-300:])

    d, cfg = setup("c51-sans-test.bak", raw)
    bdir = os.path.join(d, "backup")
    n_win = collides(bdir, ".bak")
    before = snapshot(bdir)
    rc, out = run(apply_args(d, raw), tool=m_aucun)
    after = snapshot(bdir)
    check("C51", "sans aucun test de nom, collision .bak : la copie sans ecrasement refuse (exit 2), dossier IDENTIQUE",
          rc == 2 and ("sauvegarde non cree : " + NOM_DEJA_PRIS) in out and CREATION_INACHEVEE not in out
          and after == before and read(cfg) == raw, out[-400:])

    # C52 : la course simulee -- plus aucun test de nom ET la creation exclusive retiree.
    SANS_TEST = (NDL_CINQ, "foreach ($c in @($bak)) {")
    SANS_EXCL_BYTES = (NDL_BYTES, NDL_BYTES.replace("CreateNew", "Create"))
    SANS_EXCL_OPEN = (NDL_OPEN, NDL_OPEN.replace("CreateNew", "Create"))
    m_course = [
        (".bak", mutant_multi("course-bak", [(NDL_CINQ, "foreach ($c in @()) {"), (NDL_COPY, "[System.IO.File]::Copy($src, $dst, $true)")])),
        (".acl.sddl", mutant_multi("course-acl-sddl", [SANS_TEST, SANS_EXCL_BYTES])),
        (".pose.txt", mutant_multi("course-pose-txt", [SANS_TEST, SANS_EXCL_BYTES])),
        (".tmp", mutant_multi("course-tmp", [SANS_TEST, SANS_EXCL_OPEN])),
        (".rollback.tmp", mutant_multi("course-rollback-tmp", [SANS_TEST, SANS_EXCL_OPEN])),
    ]
    for annex, mp in m_course:
        d, cfg = setup("c52-course" + annex, raw)
        bdir = os.path.join(d, "backup")
        n_win = collides(bdir, annex)
        if annex == ".rollback.tmp":
            rc, out = run(retour_args(d, raw), tool=mp)
            alle_au_bout = rc == 1 and RESTAURE in out
            cible = raw
        else:
            rc, out = run(apply_args(d, raw), tool=mp)
            alle_au_bout = rc == 0 and "EFFECTUE : web.config modifie" in out
            cible = new_raw
        check("C52", "course simulee %s : sans test ni creation exclusive, l execution va au bout (sortie %d)" % (annex, rc),
              alle_au_bout, out[-400:])
        check("C52", "MUTANT course %s : tue (le fichier etranger est ecrase ou retire : %d/%d intactes)" % (annex, intactes(bdir, annex), n_win),
              intactes(bdir, annex) == n_win - 1 and read(cfg) == cible)

    # ---------------- C53 : temoin unitaire des quatre primitives, extraites du texte de l outil (jamais
    # une copie qui derivait), et des appels qu elles remplacent, mesures sur l hote.
    i0, i1 = tool_txt.index("function New-FileBytes("), tool_txt.index("function Check-Name(")
    helpers = tool_txt[i0:i1]
    assert helpers.isascii() and "function New-FileText(" in helpers and "function Copy-NewFile(" in helpers and "function Open-NewFile(" in helpers
    hdir = os.path.join(BENCH, "c53-primitives")
    os.makedirs(hdir)
    runner = os.path.join(hdir, "runner.ps1")
    open(runner, "w", encoding="utf-8", newline="").write(HELPERS_RUNNER)

    def primitives(tag, src):
        sub = os.path.join(hdir, tag)
        os.makedirs(sub)
        p1 = os.path.join(hdir, tag + "-primitives.ps1")
        open(p1, "w", encoding="utf-8", newline="").write(src)
        rc, out = ps(["-File", runner, "-Helpers", p1, "-Dir", sub])
        kv = dict(m.groups() for m in re.finditer(r"^([a-z][0-9]+_[a-z0-9_]+)=(.*?)\r?$", out, re.M))
        return rc, out, kv

    EXP_PRIM = {
        "r1_new_text_cree": "passe|61-62-63",
        "r2_new_text_utf8": "passe|C3-A9-E2-82-AC",
        "r3_new_text_sur_existant": "refus|41-41",
        "r4_new_bytes_sur_existant": "refus|41-41",
        "r5_copy_new_copie": "passe|53-53",
        "r6_copy_new_sur_existant": "refus|41-41|53-53",
        "r7_open_new_sur_existant": "refus|41-41",
        "r8_open_new_flux": "passe|01-02-03",
        "r9_open_new_exclusif": "refus|",
        "w1_writeall_text_sur_existant": "42-42",
        "w2_writeall_bytes_sur_existant": "42-42",
        "w3_copy_item_sur_existant": "passe|53-53",
        "w4_file_copy_sans_ecrasement": "refus|41-41",
    }
    rc, out, kv = primitives("reference", helpers)
    check("C53", "primitives : le temoin unitaire tourne sous Windows PowerShell 5.1", rc == 0 and "edition Desktop 5.1." in out, out[:300])
    for k, v in EXP_PRIM.items():
        check("C53", "primitives et appels remplaces, %s : %s" % (k, v), kv.get(k) == v, (kv.get(k) or "") + " :: " + out[-200:])
    MUT_PRIM = [
        ("create-new", "CreateNew", "Create", 2, {"r3_new_text_sur_existant", "r4_new_bytes_sur_existant", "r6_copy_new_sur_existant", "r7_open_new_sur_existant"}),
        ("copie-ecrasement", "New-FileBytes $dst ([System.IO.File]::ReadAllBytes($src))", "[System.IO.File]::Copy($src, $dst, $true)", 1, {"r6_copy_new_sur_existant"}),
        ("ouverture-partage", "[System.IO.FileShare]::None)\n}", "[System.IO.FileShare]::ReadWrite)\n}", 1, {"r9_open_new_exclusif"}),
    ]
    for label, ndl, rep, fois, touches in MUT_PRIM:
        assert helpers.count(ndl) == fois, "cible du mutant unitaire %s : %d occurrence(s), %d attendue(s)" % (label, helpers.count(ndl), fois)
        rc, out, kv = primitives("mut-" + label, helpers.replace(ndl, rep))
        bascules = {k for k in EXP_PRIM if kv.get(k) != EXP_PRIM[k]}
        check("C53", "MUTANT primitives-%s : tue (%d cle(s) basculent : %s)" % (label, len(bascules), ", ".join(sorted(bascules))),
              rc == 0 and bascules == touches, "basculees : %s :: %s" % (sorted(bascules), out[-300:]))

    # ---------------- C54 : verite de la sortie sur ce qui a ete ecrit (contre-revue po-2023 du 17/12,
    # 22:26Z). Le pied « => rien n a ete ecrit » etait affiche par tout refus, y compris par ceux qui
    # surviennent APRES la sauvegarde (empreinte differente, collision d une annexe : C51) : la
    # sauvegarde restait sur disque pendant que la sortie disait que rien n avait ete ecrit. Desormais
    # un refus ne l affirme que si l execution n a rien cree ; sinon il dit que le web.config n est pas
    # modifie et nomme un par un les fichiers crees et conserves. Le banc compare ces noms a ce qu il
    # voit dans le dossier (mesure independante), jamais a la sortie elle-meme.
    # Le refus d empreinte de la sauvegarde n a pas de cause naturelle constructible (la copie est
    # exacte) : il est atteint par un variant a DEFAUT INJECTE, le controle force a vrai. Ce variant
    # n est pas un mutant : la garde est toujours la, c est son pied qui est tenu.
    NDL_EMPREINTE = "if ((Sha $bak) -cne $origSha) { Refuse"
    FAUSSEE = "if ($true) { Refuse"
    EMPREINTE = "REFUSE (2) : sauvegarde non identique a l original (fichier conserve, a ne pas utiliser pour un retour arriere)"
    v_empreinte = mutant("defaut-empreinte-sauvegarde", NDL_EMPREINTE, FAUSSEE)
    d, cfg = setup("c54-empreinte-faussee", raw)
    bdir = os.path.join(d, "backup")
    before = snapshot(bdir)
    rc, out = run(apply_args(d, raw), tool=v_empreinte)
    after = snapshot(bdir)
    neufs = sorted(set(after) - set(before))
    check("C54", "defaut injecte (controle d empreinte force a vrai) : sortie 2", rc == 2, out[-600:])
    check("C54", "defaut injecte : le refus dit la sauvegarde conservee et inutilisable pour un retour arriere", EMPREINTE in out, out[-600:])
    check("C54", "defaut injecte : le pied ne dit PAS « rien n a ete ecrit »", RIEN_ECRIT not in out, out[-600:])
    check("C54", "defaut injecte : le pied dit que le web.config n est pas modifie", CONSERVES in out, out[-600:])
    check("C54", "defaut injecte : le pied nomme exactement les fichiers neufs du dossier, un par ligne (%s)" % neufs,
          len(neufs) == 1 and neufs[0].endswith(".bak") and annonces(out) == ordre_pose(bdir, neufs), str(annonces(out))[-400:])
    check("C54", "defaut injecte : la sauvegarde laissee sur disque EST l original (mesure independante : c est le defaut injecte qui la dit differente)",
          len(neufs) == 1 and after[neufs[0]] == raw)
    check("C54", "defaut injecte : arret a la sauvegarde -- ni descripteur d origine, ni fiche de pose, ni temporaire",
          sorted(re.sub(r"^web\.config\.[0-9TZ:-]+", "", f) for f in neufs) == [".bak"], str(neufs))
    check("C54", "defaut injecte : fichier intact", read(cfg) == raw)
    check("C54", "defaut injecte : pas de fuite du faux secret", SECRET not in out)

    d, cfg = setup("c54-empreinte-dossier-neuf", raw)
    bdir = os.path.join(d, "sauvegardes-neuves")
    assert not os.path.exists(bdir)
    rc, out = run(apply_args(d, raw, backup=bdir), tool=v_empreinte)
    neufs = sorted(os.listdir(bdir)) if os.path.isdir(bdir) else []
    check("C54", "defaut injecte, dossier de sauvegarde pas encore existant : sortie 2 ; le dossier a ete cree par l execution et ne contient que la sauvegarde (mesure independante)",
          rc == 2 and len(neufs) == 1 and neufs[0].endswith(".bak"), str(neufs))
    check("C54", "defaut injecte, dossier neuf : le pied nomme la sauvegarde PUIS le dossier cree par cette execution",
          rc == 2 and CONSERVES in out and RIEN_ECRIT not in out
          and annonces(out) == ordre_pose(bdir, neufs) + ([bdir + DIR_NEUF] if os.path.isdir(bdir) else []),
          str(annonces(out))[-500:])
    check("C54", "defaut injecte, dossier neuf : fichier intact", read(cfg) == raw)

    d, cfg = setup("c54-apply-dossier-neuf", raw)
    bdir = os.path.join(d, "sauvegardes-neuves")
    assert not os.path.exists(bdir)
    rc, out = run(apply_args(d, raw, backup=bdir))
    tenus = sorted(os.listdir(bdir)) if os.path.isdir(bdir) else []
    check("C54", "apply reussi, dossier de sauvegarde cree par l execution : sortie 0, octets ecrits = attendu independant",
          rc == 0 and read(cfg) == new_raw, out[-600:])
    check("C54", "apply reussi, dossier neuf : les trois fichiers de la pose, et rien d autre (%s)"
          % [re.sub(r"^web\.config\.[0-9TZ:-]+", "", f) for f in tenus],
          [re.sub(r"^web\.config\.[0-9TZ:-]+", "", f) for f in tenus] == [".acl.sddl", ".bak", ".pose.txt"], str(tenus))

    d, cfg = setup("c54-backupdir-fichier", raw)
    bfile = os.path.join(d, "pas-un-dossier")
    open(bfile, "wb").write(b"ETRANGER-dossier")
    rc, out = run(apply_args(d, raw, backup=bfile))
    check("C54", "-BackupDir est un fichier existant : refus 2 ; pied « rien n a ete ecrit » (vrai : rien n a ete cree) ; le fichier etranger est intact",
          rc == 2 and "-BackupDir n est pas un dossier" in out and RIEN_ECRIT in out and CONSERVES not in out
          and open(bfile, "rb").read() == b"ETRANGER-dossier", out[-500:])
    check("C54", "tenue sur le texte de l outil : aucun appel a Refuse apres la premiere tentative d ecriture sur le web.config (le pied « web.config non modifie (aucune tentative d ecriture sur lui) » ne peut pas mentir)",
          tool_txt.count("$script:Written = 'indetermine-pose'") == 1
          and "Refuse" not in tool_txt[tool_txt.index("$script:Written = 'indetermine-pose'"):])

    NDL_RIEN = "    if ($gardes.Count -eq 0 -and -not $script:DirNew -and $partiels.Count -eq 0 -and $illis.Count -eq 0) {"
    NDL_LISTE = "        foreach ($g in $gardes) { '   ' + $g }\n"
    NDL_EN_TETE = "        '" + CONSERVES + "'\n"
    # 7e revision (contre-lecture po-2023 du 18/12) : le chemin d un fichier cree par New-FileBytes est
    # note des la creation reussie, avant l ecriture. Les mutants ci-dessous retirent la note pour UNE
    # sorte de fichier a la fois.
    NDL_REG_P = "    $script:PoseFiles = @($script:PoseFiles) + $p\n"
    REG_SAUF = "    if ($p -notlike '%s') { $script:PoseFiles = @($script:PoseFiles) + $p }\n"
    NDL_DIR = "if (-not $dirExisted) { $script:DirNew = $BackupDir }"
    LIGNE = "if (Kept-Files) { '" + LIGNE_CONSERVES + "' + (Kept-Files) }\n"
    AVANT_TRAP = "    Remove-Temp $script:Tmp -Annoncer\n    "
    AVANT_RETOUR = "        'RESTAURATION ECHOUEE : ' + $rbVu\n    }\n    "
    AVANT_ECRIT = "        '=> web.config non modifie (sha256 '"
    SANS_CINQ = (NDL_CINQ, "foreach ($c in @($bak)) {")

    def poses(bdir):
        """Fichiers de la pose laisses par l outil : ni fichiers de collision (contenu ETRANGER-), ni temporaires."""
        return [f for f in os.listdir(bdir) if f.endswith((".bak", ".acl.sddl", ".pose.txt"))
                and not open(os.path.join(bdir, f), "rb").read().startswith(b"ETRANGER-")]

    # Chaque mutant est tue par une assertion qui tiendrait encore sur l outil non mute (C54, C47,
    # C51, C52) : il ne l est ni par un plantage ni par un autre refus.
    m_rien = mutant_multi("refus-toujours-rien-ecrit", [(NDL_EMPREINTE, FAUSSEE), (NDL_RIEN, "    if ($true) {")])
    d, cfg = setup("m-refus-toujours-rien-ecrit", raw)
    rc, out = run(apply_args(d, raw), tool=m_rien)
    check("C54", "MUTANT refus-toujours-rien-ecrit : tue (pied « rien n a ete ecrit » alors que %d fichier(s) de la pose sont sur disque)"
          % len(poses(os.path.join(d, "backup"))),
          rc == 2 and RIEN_ECRIT in out and CONSERVES not in out and len(poses(os.path.join(d, "backup"))) == 1, out[-400:])
    m_liste = mutant_multi("refus-sans-liste", [(NDL_EMPREINTE, FAUSSEE), (NDL_LISTE, "")])
    d, cfg = setup("m-refus-sans-liste", raw)
    rc, out = run(apply_args(d, raw), tool=m_liste)
    check("C54", "MUTANT refus-sans-liste : tue (en-tete du pied sans aucun chemin alors que %d fichier(s) de la pose sont sur disque)"
          % len(poses(os.path.join(d, "backup"))),
          rc == 2 and CONSERVES in out and annonces(out) == [] and len(poses(os.path.join(d, "backup"))) == 1, str(annonces(out))[-300:])
    m_tete = mutant_multi("refus-sans-en-tete", [(NDL_EMPREINTE, FAUSSEE), (NDL_EN_TETE, "")])
    d, cfg = setup("m-refus-sans-en-tete", raw)
    rc, out = run(apply_args(d, raw), tool=m_tete)
    check("C54", "MUTANT refus-sans-en-tete : tue (ni « rien n a ete ecrit » ni l en-tete qui dit que le web.config n est pas modifie)",
          rc == 2 and RIEN_ECRIT not in out and CONSERVES not in out and len(poses(os.path.join(d, "backup"))) == 1, out[-400:])
    m_rbak = mutant_multi("sauvegarde-non-annoncee", [(NDL_EMPREINTE, FAUSSEE), (NDL_REG_P, REG_SAUF % "*.bak")])
    d, cfg = setup("m-sauvegarde-non-annoncee", raw)
    rc, out = run(apply_args(d, raw), tool=m_rbak)
    check("C54", "MUTANT sauvegarde-non-annoncee : tue (pied « rien n a ete ecrit » alors que la sauvegarde est sur disque : elle n est pas comptee parmi les fichiers conserves)",
          rc == 2 and RIEN_ECRIT in out and CONSERVES not in out and len(poses(os.path.join(d, "backup"))) == 1, out[-400:])
    m_dir = mutant_multi("dossier-neuf-non-annonce", [(NDL_EMPREINTE, FAUSSEE),
                                                      (NDL_DIR, "if ($false) { $script:DirNew = $BackupDir }")])
    d, cfg = setup("m-dossier-neuf-non-annonce", raw)
    bdir = os.path.join(d, "sauvegardes-neuves")
    rc, out = run(apply_args(d, raw, backup=bdir), tool=m_dir)
    check("C54", "MUTANT dossier-neuf-non-annonce : tue (dossier cree par l execution, absent du pied)",
          rc == 2 and os.path.isdir(bdir) and CONSERVES in out and DIR_NEUF not in out, str(annonces(out))[-400:])
    m_rsddl = mutant_multi("annexe-sddl-non-annoncee", [SANS_CINQ, (NDL_REG_P, REG_SAUF % "*.acl.sddl")])
    d, cfg = setup("m-annexe-sddl-non-annoncee", raw)
    bdir = os.path.join(d, "backup")
    collides(bdir, ".pose.txt")
    rc, out = run(apply_args(d, raw), tool=m_rsddl)
    check("C54", "MUTANT annexe-sddl-non-annoncee : tue (collision de la fiche de pose : %d fichier(s) de la pose sur disque, le pied en nomme %d)"
          % (len(poses(bdir)), len(annonces(out))),
          rc == 2 and len(poses(bdir)) == 2 and CONSERVES in out and len(annonces(out)) == 1
          and annonces(out)[0].endswith(".bak"), str(annonces(out))[-400:])
    m_rpose = mutant_multi("annexe-pose-non-annoncee", [SANS_CINQ, (NDL_REG_P, REG_SAUF % "*.pose.txt")])
    d, cfg = setup("m-annexe-pose-non-annoncee", raw)
    bdir = os.path.join(d, "backup")
    collides(bdir, ".tmp")
    rc, out = run(apply_args(d, raw), tool=m_rpose)
    fiche = [os.path.join(bdir, f) for f in poses(bdir) if f.endswith(".pose.txt")]
    check("C54", "MUTANT annexe-pose-non-annoncee : tue (echec d ecriture annonce : %d fichier(s) de la pose sur disque, la fiche de pose n est pas dans la ligne des fichiers conserves)"
          % len(poses(bdir)),
          rc == 1 and len(poses(bdir)) == 3 and LIGNE_CONSERVES in out and len(fiche) == 1 and fiche[0] not in out, out[-900:])
    m_ltrap = mutant("conserves-trap-absents", AVANT_TRAP + LIGNE, AVANT_TRAP)
    d, cfg = setup("m-conserves-trap-absents", raw)
    rc, out = run(module_args(d, raw, module_relecture_verrouillee(d)), tool=m_ltrap)
    check("C54", "MUTANT conserves-trap-absents : tue (arret piege apres le remplacement : %d fichier(s) de la pose sur disque, aucun nomme)"
          % len(poses(os.path.join(d, "backup"))),
          rc == 1 and "ARRET INATTENDU" in out and len(poses(os.path.join(d, "backup"))) == 3
          and LIGNE_CONSERVES not in out, out[-600:])
    m_lecrit = mutant_multi("conserves-ecrit-absents", [SANS_CINQ, (LIGNE + "        Kept-Dir\n" + AVANT_ECRIT, "        Kept-Dir\n" + AVANT_ECRIT)])
    d, cfg = setup("m-conserves-ecrit-absents", raw)
    bdir = os.path.join(d, "backup")
    collides(bdir, ".tmp")
    rc, out = run(apply_args(d, raw), tool=m_lecrit)
    check("C54", "MUTANT conserves-ecrit-absents : tue (echec d ecriture annonce : %d fichier(s) de la pose sur disque, aucun nomme)" % len(poses(bdir)),
          rc == 1 and len(poses(bdir)) == 3 and LIGNE_CONSERVES not in out, out[-600:])
    m_lretour = mutant("conserves-retour-absents", AVANT_RETOUR + LIGNE, AVANT_RETOUR)
    d, cfg = setup("m-conserves-retour-absents", raw)
    rc, out = run(retour_args(d, raw), tool=m_lretour)
    check("C54", "MUTANT conserves-retour-absents : tue (retour arriere : %d fichier(s) de la pose sur disque, aucun nomme)"
          % len(poses(os.path.join(d, "backup"))),
          rc == 1 and len(poses(os.path.join(d, "backup"))) == 3 and LIGNE_CONSERVES not in out, out[-600:])

    # ---------------- C55 : un fichier cree par cette execution est nomme des sa creation ; le retrait
    # d une temporaire est verifie (contre-lecture po-2023 du 18/12, 05:24Z). Un module de banc appelle
    # le vrai New-FileBytes (creation exclusive reelle, chemin note par l outil) puis jette a la place de
    # l ecriture : sauvegarde, annexe ou fiche de pose restent sur disque, partielles. Le banc compare
    # la sortie a ce qu il voit dans le dossier. Variantes (jamais des mutants) : catch qui relance vers
    # le trap (le trap dit "fichier temporaire retire" seulement si elle a disparu) et module qui tient
    # la temporaire ouverte (FileShare.Read : Remove-Item echoue).
    def neufs_du(bdir, before):
        after = snapshot(bdir)
        n = sorted(set(after) - set(before))
        return after, n, {re.sub(r"^web\.config\.[0-9TZ:-]+", "", f): f for f in n}

    # W-A : descripteur d origine -- creation reussie, ecriture inachevee.
    d, cfg = setup("c55-sddl-partiel", raw)
    bdir = os.path.join(d, "backup")
    before = snapshot(bdir)
    rc, out = run(module_args(d, raw, module_ecriture_inachevee(d, "*.acl.sddl")))
    after, neufs, par = neufs_du(bdir, before)
    check("C55", "annexe sddl partielle : refus 2", rc == 2, out[-500:])
    check("C55", "annexe sddl partielle : la sortie dit le fichier CREE par cette execution, ecriture inachevee",
          CREATION_INACHEVEE in out and FAUX_INACHEVEE in out, out[-500:])
    check("C55", "annexe sddl partielle : la sortie ne dit PAS nom deja pris", NOM_DEJA_PRIS not in out, out[-500:])
    check("C55", "annexe sddl partielle : le pied nomme exactement les fichiers neufs du dossier (%s)" % sorted(par),
          sorted(par) == [".acl.sddl", ".bak"] and CONSERVES in out and RIEN_ECRIT not in out
          and annonces(out) == ordre_pose(bdir, neufs), str(annonces(out))[-400:])
    check("C55", "annexe sddl partielle : disque mesure -- sauvegarde = original, annexe = 0 octet, rien d autre ; fichier intact",
          ".bak" in par and ".acl.sddl" in par and after[par[".bak"]] == raw and after[par[".acl.sddl"]] == b""
          and len(neufs) == 2 and read(cfg) == raw, "neufs : %s" % sorted(neufs))
    check("C55", "annexe sddl partielle : pas de fuite du faux secret", SECRET not in out)

    # W-B : fiche de pose -- creation reussie, ecriture inachevee.
    d, cfg = setup("c55-pose-partielle", raw)
    bdir = os.path.join(d, "backup")
    before = snapshot(bdir)
    rc, out = run(module_args(d, raw, module_ecriture_inachevee(d, "*.pose.txt")))
    after, neufs, par = neufs_du(bdir, before)
    check("C55", "fiche de pose partielle : refus 2 et fichier CREE par cette execution (fiche de pose), ecriture inachevee",
          rc == 2 and ("fiche de pose : " + CREATION_INACHEVEE) in out and NOM_DEJA_PRIS not in out, out[-500:])
    check("C55", "fiche de pose partielle : le pied nomme exactement les fichiers neufs du dossier (%s)" % sorted(par),
          sorted(par) == [".acl.sddl", ".bak", ".pose.txt"] and CONSERVES in out and RIEN_ECRIT not in out
          and annonces(out) == ordre_pose(bdir, neufs), str(annonces(out))[-400:])
    check("C55", "fiche de pose partielle : disque mesure -- sauvegarde = original, descripteur non vide, fiche = 0 octet ; fichier intact",
          ".bak" in par and ".acl.sddl" in par and ".pose.txt" in par and after[par[".bak"]] == raw
          and after[par[".acl.sddl"]].startswith(b"O:") and after[par[".pose.txt"]] == b"" and len(neufs) == 3
          and read(cfg) == raw, "neufs : %s" % sorted(neufs))
    check("C55", "fiche de pose partielle : pas de fuite du faux secret", SECRET not in out)

    # W-C : sauvegarde -- creation reussie, ecriture (copie) inachevee.
    d, cfg = setup("c55-bak-partielle", raw)
    bdir = os.path.join(d, "backup")
    before = snapshot(bdir)
    rc, out = run(module_args(d, raw, module_ecriture_inachevee(d, "*.bak")))
    after, neufs, par = neufs_du(bdir, before)
    check("C55", "sauvegarde partielle : refus 2, fichier CREE par cette execution, ecriture inachevee ; jamais nom deja pris ni rien n a ete ecrit",
          rc == 2 and ("sauvegarde : " + CREATION_INACHEVEE) in out and NOM_DEJA_PRIS not in out
          and CONSERVES in out and RIEN_ECRIT not in out, out[-500:])
    check("C55", "sauvegarde partielle : le pied nomme le seul fichier neuf, la sauvegarde (%s)" % sorted(par),
          sorted(par) == [".bak"] and annonces(out) == ordre_pose(bdir, neufs), str(annonces(out))[-400:])
    check("C55", "sauvegarde partielle : disque mesure -- sauvegarde = 0 octet, ni annexe ni temporaire ; fichier intact",
          ".bak" in par and after[par[".bak"]] == b"" and len(neufs) == 1 and read(cfg) == raw,
          "neufs : %s" % sorted(neufs))
    check("C55", "sauvegarde partielle : pas de fuite du faux secret", SECRET not in out)

    # W-D : temporaire tenue ouverte -- le remplacement echoue (catch ordinaire), le retrait echoue, la
    # sortie le dit et la nomme.
    d, cfg = setup("c55-temp-non-retiree", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_remplacement_echoue(d, tenir=True)))
    tmps = [os.path.join(bdir, f) for f in os.listdir(bdir) if f.endswith(".tmp")]
    ligne = next((l for l in out.splitlines() if l.startswith(LIGNE_CONSERVES)), "")
    poses3 = [os.path.join(bdir, f) for f in os.listdir(bdir) if f.endswith((".bak", ".acl.sddl", ".pose.txt"))]
    check("C55", "temporaire non retiree (echec d ecriture annonce) : sortie 1, sans arret piege",
          rc == 1 and "ARRET INATTENDU" not in out, out[-500:])
    check("C55", "temporaire non retiree : la sortie dit ATTENTION fichier temporaire NON retire, avec son chemin",
          NON_RETIRE in out and len(tmps) == 1 and tmps[0] in out, out[-700:])
    check("C55", "temporaire non retiree : la ligne fichier temporaire retire n est PAS dite",
          "fichier temporaire retire :" not in out, out[-500:])
    check("C55", "temporaire non retiree : elle est sur disque (%d octets = texte resultant, mesure independante) et comptee dans les fichiers conserves"
          % (os.path.getsize(tmps[0]) if len(tmps) == 1 else -1),
          len(tmps) == 1 and os.path.getsize(tmps[0]) == len(new_raw) and len(ligne) > 0 and tmps[0] in ligne
          and len(poses3) == 3 and all(p in ligne for p in poses3), "ligne : %r" % ligne[-300:])
    check("C55", "temporaire non retiree : fichier intact (mesure independante)", read(cfg) == raw)

    # Variantes : le catch de l ecriture relance vers le trap (jamais une garde retiree -- le trap est
    # atteint ici avec une temporaire en place, ce que l outil ne fait pas de lui-meme).
    v_relance = mutant("catch-relance", "} catch { $writeErr = $_.Exception.Message }", "} catch { throw }")
    d, cfg = setup("c55-trap-temp-tenue", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_remplacement_echoue(d, tenir=True)), tool=v_relance)
    tmps = [os.path.join(bdir, f) for f in os.listdir(bdir) if f.endswith(".tmp")]
    ligne = next((l for l in out.splitlines() if l.startswith(LIGNE_CONSERVES)), "")
    check("C55", "VARIANTE trap, temporaire tenue : arret piege (sortie 1), etat INDETERMINE",
          rc == 1 and "ARRET INATTENDU" in out and "ETAT INDETERMINE : le remplacement du web.config a ete tente" in out, out[-700:])
    check("C55", "VARIANTE trap, temporaire tenue : ATTENTION NON retire avec le chemin, jamais retire",
          NON_RETIRE in out and "fichier temporaire retire :" not in out and len(tmps) == 1 and tmps[0] in out, out[-700:])
    check("C55", "VARIANTE trap, temporaire tenue : elle reste sur disque et la ligne des fichiers conserves la nomme",
          len(tmps) == 1 and os.path.exists(tmps[0]) and len(ligne) > 0 and tmps[0] in ligne and read(cfg) == raw, "ligne : %r" % ligne[-300:])

    d, cfg = setup("c55-trap-temp-retiree", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_remplacement_echoue(d, tenir=False)), tool=v_relance)
    tmps = [os.path.join(bdir, f) for f in os.listdir(bdir) if f.endswith(".tmp")]
    ligne = next((l for l in out.splitlines() if l.startswith(LIGNE_CONSERVES)), "")
    poses3 = sorted(os.path.join(bdir, f) for f in os.listdir(bdir) if f.endswith((".bak", ".acl.sddl", ".pose.txt")))
    m_ret = re.search(r"fichier temporaire retire : (.+)", out)
    check("C55", "VARIANTE trap, temporaire libre : arret piege (sortie 1), fichier temporaire retire avec son chemin (disparu), jamais ATTENTION",
          rc == 1 and "ARRET INATTENDU" in out and NON_RETIRE not in out and m_ret is not None
          and m_ret.group(1).strip().startswith(bdir) and m_ret.group(1).strip().endswith(".tmp")
          and not os.path.exists(m_ret.group(1).strip()), out[-700:])
    check("C55", "VARIANTE trap, temporaire libre : elle n est plus sur disque et n est PAS dans les fichiers conserves (%d fichiers de pose)" % len(poses3),
          tmps == [] and len(poses3) == 3 and len(ligne) > 0 and all(p in ligne for p in poses3)
          and len(ligne.split(" ; ")) == 3 and read(cfg) == raw, "ligne : %r" % ligne[-300:])

    # Quatre mutants : chacun retire une des gardes nouvelles ; le banc le tue par une assertion qui
    # tient sur l outil non mute.
    m_reg = mutant("sans-enregistrement-a-la-creation", NDL_REG_P, "    $null = $p\n")
    d, cfg = setup("m-sans-enregistrement", raw)
    bdir = os.path.join(d, "backup")
    before = snapshot(bdir)
    rc, out = run(module_args(d, raw, module_ecriture_inachevee(d, "*.acl.sddl")), tool=m_reg)
    after, neufs, par = neufs_du(bdir, before)
    check("C55", "MUTANT sans-enregistrement-a-la-creation : tue (l annexe partielle est sur disque (%d neuf(s)) et le pied n en nomme que %d, il dit rien n a ete ecrit)"
          % (len(neufs), len(annonces(out))),
          rc == 2 and len(neufs) == 2 and ".bak" in par and ".acl.sddl" in par and annonces(out) == []
          and RIEN_ECRIT in out and CREATION_INACHEVEE in out, str(annonces(out))[-300:])
    m_cas1 = mutant("echec-creation-sans-cas-1", "    if ($script:Created -ceq $p) { return (", "    if ($false) { return (")
    d, cfg = setup("m-echec-creation-cas-1", raw)
    rc, out = run(module_args(d, raw, module_ecriture_inachevee(d, "*.acl.sddl")), tool=m_cas1)
    check("C55", "MUTANT echec-creation-sans-cas-1 : tue (le fichier est la, la sortie dit nom deja pris a la place de fichier CREE)",
          rc == 2 and CREATION_INACHEVEE not in out and NOM_DEJA_PRIS in out, out[-400:])
    m_cas2 = mutant_multi("cas-nom-deja-pris-absent", [SANS_CINQ, ("    if (Test-Path -LiteralPath $p) { return (", "    if ($false) { return (")])
    d, cfg = setup("m-cas-nom-deja-pris-absent", raw)
    bdir = os.path.join(d, "backup")
    collides(bdir, ".acl.sddl")
    rc, out = run(apply_args(d, raw), tool=m_cas2)
    check("C55", "MUTANT cas-nom-deja-pris-absent : tue (annexe etrangere presente, la sortie dit rien cree au lieu de nom deja pris)",
          rc == 2 and NOM_DEJA_PRIS not in out and "non cree : rien cree" in out and "sauvegarde conservee : " in out, out[-400:])
    m_temp = mutant("retrait-temp-sans-verification", "    if (Test-Path -LiteralPath $p) {\n        'ATTENTION", "    if ($false) {\n        'ATTENTION")
    d, cfg = setup("m-retrait-temp-sans-verification", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_remplacement_echoue(d, tenir=True)), tool=m_temp)
    tmps = [os.path.join(bdir, f) for f in os.listdir(bdir) if f.endswith(".tmp")]
    check("C55", "MUTANT retrait-temp-sans-verification : tue (la temporaire reste sur disque (%d) et la sortie ne la nomme plus)" % len(tmps),
          rc == 1 and NON_RETIRE not in out and len(tmps) == 1 and tmps[0] not in out, out[-500:])

    # ---------------- C56 : le dossier de sauvegarde cree par l execution est nomme par tout arret
    # (contre-lecture po-2023 du 18/12, 09:39Z). Le refus le nommait ; l arret piege et les deux sorties 1
    # d un echec d ecriture ne le faisaient pas : un arret survenu apres la creation du dossier et avant le
    # premier fichier le laissait neuf sans le dire. Aucune cause naturelle ne place un arret a cet endroit
    # (lecture du web.config entre le test des cinq noms et la sauvegarde) : il est atteint par un variant
    # a DEFAUT INJECTE, cette lecture remplacee par un jet (meme principe que v_empreinte : la garde est
    # toujours la, c est le pied de l arret qui est tenu). S il a fallu creer des parents manquants,
    # New-Item les cree aussi : le premier d entre eux est nomme, jamais un dossier qui existait deja.
    NDL_LECTURE = "$nowBytes = [System.IO.File]::ReadAllBytes($cfg)"
    JET_LECTURE = "throw '" + FAUX_LECTURE + " (simulee par le banc)'"
    v_lecture = mutant("defaut-lecture-apres-dossier", NDL_LECTURE, JET_LECTURE)

    def lignes_dir(out):
        """Lignes de la sortie qui nomment le dossier cree par cette execution (hors pied d un refus)."""
        return [l for l in out.splitlines() if DIR_CONSERVE in l]

    def ligne_fichiers(out):
        return next((l for l in out.splitlines() if l.startswith(LIGNE_CONSERVES)), "")

    # Un arret piege entre le dossier et le premier fichier : le dossier seul est sur disque.
    d, cfg = setup("c56-arret-dossier-seul", raw)
    bdir = os.path.join(d, "profond", "sauvegardes")
    rc, out = run(apply_args(d, raw, backup=bdir), tool=v_lecture)
    ldir = lignes_dir(out)
    check("C56", "arret piege APRES la creation du dossier de sauvegarde et AVANT le premier fichier (defaut injecte) : sortie 1, ARRET INATTENDU, web.config non modifie",
          rc == 1 and "ARRET INATTENDU (1) : " in out and FAUX_LECTURE in out and "=> web.config non modifie" in out, out[-700:])
    check("C56", "arret piege, dossier seul : la sortie nomme le dossier cree par cette execution et conserve, une seule fois, avec le premier parent cree",
          ldir == [DIR_CONSERVE + bdir + PARENTS_MEME_GESTE + os.path.join(d, "profond")], str(ldir)[-400:])
    check("C56", "arret piege, dossier seul : ni fichier conserve, ni la ligne « rien n a ete ecrit »",
          LIGNE_CONSERVES not in out and RIEN_ECRIT not in out, out[-500:])
    check("C56", "arret piege, dossier seul : disque mesure -- le dossier est vide, deux niveaux ont ete crees et rien d autre ; fichier intact",
          os.path.isdir(bdir) and os.listdir(bdir) == [] and sorted(os.listdir(d)) == ["backup", "profond", "root"]
          and os.listdir(os.path.join(d, "profond")) == ["sauvegardes"] and read(cfg) == raw, str(sorted(os.listdir(d))))

    # Dossier deja present : rien n est dit cree.
    d, cfg = setup("c56-arret-dossier-existant", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(apply_args(d, raw), tool=v_lecture)
    check("C56", "arret piege, dossier de sauvegarde deja present : sortie 1, ARRET INATTENDU ; aucun dossier dit cree par cette execution, aucun fichier nomme, dossier vide, fichier intact",
          rc == 1 and "ARRET INATTENDU (1) : " in out and FAUX_LECTURE in out and DIR_CONSERVE not in out
          and LIGNE_CONSERVES not in out and os.listdir(bdir) == [] and read(cfg) == raw, out[-500:])

    # Outil NON mute : arret piege apres les fichiers de la pose (relecture verrouillee), dossier neuf.
    d, cfg = setup("c56-arret-apres-les-fichiers", raw)
    bdir = os.path.join(d, "sauvegardes-neuves")
    a56 = module_args(d, raw, module_relecture_verrouillee(d))
    set_opt(a56, "-BackupDir", bdir)
    rc, out = run(a56)
    ldir = lignes_dir(out)
    ligne = ligne_fichiers(out)
    poses56 = poses(bdir)
    check("C56", "arret piege APRES les fichiers de la pose (outil non mute), dossier de sauvegarde neuf : sortie 1, ETAT INDETERMINE",
          rc == 1 and "ARRET INATTENDU (1) : " in out and TENTE in out, out[-900:])
    check("C56", "arret piege apres les fichiers : la ligne des fichiers conserves en nomme les 3, PUIS le dossier cree par cette execution est nomme (une fois, sans parent : le sien existait)",
          len(poses56) == 3 and all(p in ligne for p in poses56) and len(ligne.split(" ; ")) == 3
          and ldir == [DIR_CONSERVE + bdir] and out.find(DIR_CONSERVE) > out.find(LIGNE_CONSERVES),
          "%s :: %s" % (str(ldir)[-300:], out[-500:]))

    # Outil NON mute : echec d ecriture annonce (sortie 1), deux parents manquants.
    d, cfg = setup("c56-echec-ecriture-parents-manquants", raw)
    bdir = os.path.join(d, "profond", "sauvegardes")
    a56 = module_args(d, raw, module_remplacement_echoue(d))
    set_opt(a56, "-BackupDir", bdir)
    rc, out = run(a56)
    ldir = lignes_dir(out)
    ligne = ligne_fichiers(out)
    poses56 = poses(bdir)
    check("C56", "echec d ecriture annonce (outil non mute), deux parents manquants : sortie 1 sans arret piege, fichier intact ; les 3 fichiers conserves sont nommes, PUIS le dossier cree par cette execution et le premier parent cree",
          rc == 1 and "ARRET INATTENDU" not in out and "ECHEC d ecriture : " in out and read(cfg) == raw
          and len(poses56) == 3 and all(p in ligne for p in poses56)
          and ldir == [DIR_CONSERVE + bdir + PARENTS_MEME_GESTE + os.path.join(d, "profond")]
          and out.find(DIR_CONSERVE) > out.find(LIGNE_CONSERVES),
          "%s :: %s" % (str(ldir)[-300:], out[-500:]))
    check("C56", "echec d ecriture annonce, deux parents manquants : disque mesure -- sous le premier parent nomme il y a tout ce qui a ete cree, et rien d autre",
          os.path.isdir(bdir) and os.listdir(os.path.join(d, "profond")) == ["sauvegardes"]
          and sorted(f for f in os.listdir(d) if not f.endswith(".ps1")) == ["backup", "profond", "root"]
          and sorted(re.sub(r"^web\.config\.[0-9TZ:-]+", "", f) for f in poses56) == [".acl.sddl", ".bak", ".pose.txt"],
          str(sorted(os.listdir(d))))

    # Outil NON mute : retour arriere (sortie 1), dossier neuf.
    d, cfg = setup("c56-retour-dossier-neuf", raw)
    bdir = os.path.join(d, "sauvegardes-neuves")
    a56 = retour_args(d, raw)
    set_opt(a56, "-BackupDir", bdir)
    rc, out = run(a56)
    ldir = lignes_dir(out)
    ligne = ligne_fichiers(out)
    poses56 = poses(bdir)
    check("C56", "retour arriere (outil non mute), dossier de sauvegarde neuf : sortie 1, web.config restaure ; les 3 fichiers conserves sont nommes, PUIS le dossier cree par cette execution (une fois, sans parent)",
          rc == 1 and RESTAURE in out and read(cfg) == raw and len(poses56) == 3 and all(p in ligne for p in poses56)
          and ldir == [DIR_CONSERVE + bdir] and out.find(DIR_CONSERVE) > out.find(LIGNE_CONSERVES),
          "%s :: %s" % (str(ldir)[-300:], out[-500:]))

    # Refus (variant a defaut injecte), deux parents manquants : le pied nomme le premier parent cree.
    d, cfg = setup("c56-refus-parents-manquants", raw)
    bdir = os.path.join(d, "profond", "sauvegardes")
    rc, out = run(apply_args(d, raw, backup=bdir), tool=v_empreinte)
    neufs = sorted(os.listdir(bdir)) if os.path.isdir(bdir) else []
    check("C56", "refus (defaut injecte), deux parents manquants : sortie 2 ; le dossier cree ne contient que la sauvegarde ; fichier intact",
          rc == 2 and len(neufs) == 1 and neufs[0].endswith(".bak") and read(cfg) == raw, str(neufs))
    check("C56", "refus, deux parents manquants : le pied nomme la sauvegarde, le dossier de sauvegarde cree, puis le premier parent cree -- lui seul, et rien d autre",
          rc == 2 and CONSERVES in out
          and annonces(out) == ordre_pose(bdir, neufs) + [bdir + DIR_NEUF, os.path.join(d, "profond") + PARENT_NEUF]
          and os.listdir(os.path.join(d, "profond")) == ["sauvegardes"], str(annonces(out))[-500:])

    # Huit mutants : chacun retire une des gardes nouvelles ; le banc le tue par une assertion qui tient
    # sur l outil (ou son variant a defaut injecte) non mute.
    m_arret_dir = mutant_multi("arret-sans-dossier", [(NDL_LECTURE, JET_LECTURE), ("    Kept-Dir\n    ''\n", "    ''\n")])
    d, cfg = setup("m-arret-sans-dossier", raw)
    bdir = os.path.join(d, "profond", "sauvegardes")
    rc, out = run(apply_args(d, raw, backup=bdir), tool=m_arret_dir)
    check("C56", "MUTANT arret-sans-dossier : tue (arret piege apres la creation du dossier : il est sur disque, vide, et la sortie ne le nomme pas)",
          rc == 1 and "ARRET INATTENDU (1) : " in out and os.path.isdir(bdir) and os.listdir(bdir) == []
          and DIR_CONSERVE not in out, out[-500:])

    m_ecrit_dir = mutant("echec-ecrit-sans-dossier", "        Kept-Dir\n" + AVANT_ECRIT, AVANT_ECRIT)
    d, cfg = setup("m-echec-ecrit-sans-dossier", raw)
    bdir = os.path.join(d, "sauvegardes-neuves")
    a56 = module_args(d, raw, module_remplacement_echoue(d))
    set_opt(a56, "-BackupDir", bdir)
    rc, out = run(a56, tool=m_ecrit_dir)
    check("C56", "MUTANT echec-ecrit-sans-dossier : tue (echec d ecriture annonce : les fichiers sont nommes, le dossier cree par l execution ne l est pas)",
          rc == 1 and "ECHEC d ecriture : " in out and LIGNE_CONSERVES in out and os.path.isdir(bdir)
          and DIR_CONSERVE not in out, out[-600:])

    m_retour_dir = mutant("retour-sans-dossier", "    Kept-Dir\n    'sauvegarde conservee : ' + $bak\n", "    'sauvegarde conservee : ' + $bak\n")
    d, cfg = setup("m-retour-sans-dossier", raw)
    bdir = os.path.join(d, "sauvegardes-neuves")
    a56 = retour_args(d, raw)
    set_opt(a56, "-BackupDir", bdir)
    rc, out = run(a56, tool=m_retour_dir)
    check("C56", "MUTANT retour-sans-dossier : tue (retour arriere : les fichiers sont nommes, le dossier cree par l execution ne l est pas)",
          rc == 1 and RESTAURE in out and LIGNE_CONSERVES in out and os.path.isdir(bdir) and DIR_CONSERVE not in out, out[-600:])

    # Tete de Kept-Dir quand le dossier de sauvegarde n a pas ete cree : depuis la 9e revision elle nomme
    # les niveaux d une creation interrompue (C58) ; le mutant dit ce dossier cree par cette execution.
    NDL_KEPT_VIDE = ("    if (-not $script:DirNew) {\n"
                     "        # Creation interrompue : les niveaux apparus sont nommes un par un (relus sur le disque).\n"
                     "        Lignes-Partiels-Dir (Partiels-Dir)\n"
                     "        return\n"
                     "    }\n")
    m_faux_dir = mutant("dossier-pretendu-cree", NDL_KEPT_VIDE,
                        "    if (-not $script:DirNew) { '" + DIR_CONSERVE + "le webroot'; return }\n")
    d, cfg = setup("m-dossier-pretendu-cree", raw)
    rc, out = run(module_args(d, raw, module_relecture_verrouillee(d)), tool=m_faux_dir)
    check("C56", "MUTANT dossier-pretendu-cree : tue (arret piege, dossier de sauvegarde deja present : la sortie le dit absent avant la tentative et conserve)",
          rc == 1 and "ARRET INATTENDU (1) : " in out and DIR_CONSERVE in out, out[-500:])

    NDL_PARENTS_KEPT = "if ($script:DirNewTop -and $script:DirNewTop -ine $script:DirNew.TrimEnd('\\')) { $l += '"
    NDL_ANCRE = "while ($dirAnchor -and -not (Test-Path -LiteralPath $dirAnchor -PathType Container)) { $dirAnchor = Split-Path -Parent $dirAnchor }"
    NDL_MARCHE = "while ($dirWalk -and $dirWalk -ine $dirAnchor) {"
    for label, mp, libelle in (
        ("parents-non-nommes", mutant("parents-non-nommes", NDL_PARENTS_KEPT, "if ($false) { $l += '"),
         "aucun parent n est nomme alors que deux niveaux ont ete crees"),
        ("premier-parent-faux", mutant("premier-parent-faux", NDL_ANCRE, "$dirAnchor = Split-Path -Parent $bakNoSlash"),
         "l ancetre deja present est pris pour le parent immediate : aucun parent n est nomme alors que deux niveaux ont ete crees"),
        ("premier-parent-trop-haut", mutant("premier-parent-trop-haut", NDL_MARCHE, "while ($dirWalk) {"),
         "la sortie nomme un dossier qui existait deja comme absent avant la tentative et garde"),
    ):
        d, cfg = setup("m-" + label, raw)
        bdir = os.path.join(d, "profond", "sauvegardes")
        a56 = module_args(d, raw, module_remplacement_echoue(d))
        set_opt(a56, "-BackupDir", bdir)
        rc, out = run(a56, tool=mp)
        ldir = lignes_dir(out)
        check("C56", "MUTANT %s : tue (echec d ecriture annonce, deux parents manquants : %s)" % (label, libelle),
              rc == 1 and "ECHEC d ecriture : " in out and os.path.isdir(os.path.join(d, "profond"))
              and ldir != [DIR_CONSERVE + bdir + PARENTS_MEME_GESTE + os.path.join(d, "profond")], str(ldir)[-400:])

    NDL_PARENTS_REFUS = "if ($script:DirNewTop -and $script:DirNewTop -ine $script:DirNew.TrimEnd('\\')) { '   ' + $script:DirNewTop"
    m_refus_parents = mutant_multi("refus-sans-parents", [(NDL_EMPREINTE, FAUSSEE), (NDL_PARENTS_REFUS, "if ($false) { '   ' + $script:DirNewTop")])
    d, cfg = setup("m-refus-sans-parents", raw)
    bdir = os.path.join(d, "profond", "sauvegardes")
    rc, out = run(apply_args(d, raw, backup=bdir), tool=m_refus_parents)
    check("C56", "MUTANT refus-sans-parents : tue (refus apres la sauvegarde, deux parents crees : le pied nomme le dossier, pas le premier parent)",
          rc == 2 and EMPREINTE in out and annonces(out)[-1:] == [bdir + DIR_NEUF]
          and os.path.isdir(os.path.join(d, "profond")), str(annonces(out))[-400:])

    # ---------------- C57 : ordre de suivi a l interieur de New-FileBytes (contre-lecture po-2023 du
    # 18/12, 09:39Z, 2e point). Le module de C55 appelle le vrai New-FileBytes puis jette : le chemin
    # etait deja note quand il jettait, donc un enregistrement place APRES l ecriture n en etait pas
    # distingue. Variant a defaut injecte : l ecriture jette DANS New-FileBytes, apres la creation
    # exclusive reussie. Deux mutants deplacent apres l ecriture (a) l enregistrement parmi les fichiers
    # conserves, (b) la note de fichier CREE par cette execution : chacun est tue par une assertion qui
    # tient sur le variant non mute (ci-dessus).
    NDL_WRITE = "    try { $f.Write($b, 0, $b.Length) } finally { $f.Close() }\n"
    V_WRITE = ("    try {\n"
               "        if ($p -like '%s') { throw '" + FAUX_ECRITURE_INTERNE + " (simulee par le banc)' }\n"
               "        $f.Write($b, 0, $b.Length)\n"
               "    } finally { $f.Close() }\n")
    NDL_REG = "    $script:PoseFiles = @($script:PoseFiles) + $p\n"
    for tag, motif, quoi, attendus, disque in (
        ("sauvegarde", "*.bak", "sauvegarde", [".bak"], "la sauvegarde est le fichier de 0 octet"),
        ("fiche-de-pose", "*.pose.txt", "fiche de pose", [".acl.sddl", ".bak", ".pose.txt"],
         "fiche de pose de 0 octet, sauvegarde = original")):
        v_int = mutant("defaut-ecriture-interne-" + tag, NDL_WRITE, V_WRITE % motif)
        d, cfg = setup("c57-" + tag + "-ecriture-interne", raw)
        bdir = os.path.join(d, "backup")
        before = snapshot(bdir)
        rc, out = run(apply_args(d, raw), tool=v_int)
        after, neufs, par = neufs_du(bdir, before)
        check("C57", "%s, ecriture echouee DANS New-FileBytes (defaut injecte) : refus 2, fichier CREE par cette execution, ecriture inachevee ; jamais nom deja pris ni rien n a ete ecrit" % tag,
              rc == 2 and (quoi + " : " + CREATION_INACHEVEE) in out and FAUX_ECRITURE_INTERNE in out
              and NOM_DEJA_PRIS not in out and CONSERVES in out and RIEN_ECRIT not in out, out[-600:])
        check("C57", "%s, ecriture interne echouee : disque mesure (%s : %s) et pied nommant exactement les neufs du dossier ; fichier intact" % (tag, motif, disque),
              sorted(par) == attendus and after[par[motif[1:]]] == b""
              and (motif[1:] == ".bak" or after[par[".bak"]] == raw)
              and annonces(out) == ordre_pose(bdir, neufs) and read(cfg) == raw,
              "%s :: %s" % (str(sorted(par)), str(annonces(out))[-300:]))

    m_apres = mutant("enregistrement-apres-ecriture", NDL_REG + NDL_WRITE, V_WRITE % "*.bak" + NDL_REG)
    d, cfg = setup("m-enregistrement-apres-ecriture", raw)
    bdir = os.path.join(d, "backup")
    before = snapshot(bdir)
    rc, out = run(apply_args(d, raw), tool=m_apres)
    after, neufs, par = neufs_du(bdir, before)
    check("C57", "MUTANT enregistrement-apres-ecriture : tue (ecriture echouee dans New-FileBytes : la sauvegarde partielle est sur disque (%d neuf(s)) et le pied dit « rien n a ete ecrit »)" % len(neufs),
          rc == 2 and sorted(par) == [".bak"] and after[par[".bak"]] == b"" and annonces(out) == [] and RIEN_ECRIT in out,
          str(annonces(out))[-300:])
    m_note = mutant("note-de-creation-apres-ecriture", "    $script:Created = $p\n" + NDL_REG + NDL_WRITE,
                    NDL_REG + V_WRITE % "*.bak" + "    $script:Created = $p\n")
    d, cfg = setup("m-note-de-creation-apres-ecriture", raw)
    rc, out = run(apply_args(d, raw), tool=m_note)
    check("C57", "MUTANT note-de-creation-apres-ecriture : tue (la sortie dit « nom deja pris par un fichier etranger » a la place de « fichier CREE par cette execution »)",
          rc == 2 and NOM_DEJA_PRIS in out and CREATION_INACHEVEE not in out, out[-500:])

    # ---------------- C58 : creation interrompue du dossier de sauvegarde (contre-lecture po-2023 du
    # 18/12, 15:24Z). New-Item cree d un coup tout ce qui manque ; s il echoue apres avoir cree un
    # niveau, les niveaux crees restent sur disque et $script:DirNew n est jamais renseigne : ni l arret
    # piege ni le pied d un refus ne les nommaient. Temoins dans le PowerShell de l outil, cmdlette
    # reelle : une cible de 300 caracteres sous un niveau creable -- premier niveau cree, puis echec.
    # L outil joue NON MUTE avec un -BackupDir de 300 caracteres ; puis une variante a defaut injecte
    # (creation arretee au premier niveau, sans erreur) tient le pied d un refus. Six mutants, chacun tue
    # par une assertion qui tient sur l outil (ou sa variante) non mute. Si le temoin ne se reproduit
    # pas sur l hote (LongPathsEnabled : la creation va au bout), rien n est joue et le banc l ecrit.
    TEMOIN_NEWITEM = (
        "param([string]$Dir)\n"
        "$ErrorActionPreference = 'Stop'\n"
        "$l1 = Join-Path $Dir 'profond'\n"
        "$l2 = Join-Path $l1 ('x' * (300 - $l1.Length - 1))\n"
        "try { New-Item -ItemType Directory -Path $l2 | Out-Null; 'creation: retour sans erreur' }\n"
        "catch { 'creation: ' + $_.Exception.GetType().Name }\n"
        "'premier niveau: ' + (Test-Path -LiteralPath $l1 -PathType Container)\n"
        "'cible: ' + (Test-Path -LiteralPath $l2 -PathType Container)\n"
        "'longueur cible: ' + $l2.Length\n")
    p_temoin = os.path.join(BENCH, "c58-temoin-newitem.ps1")
    open(p_temoin, "w", encoding="ascii", newline="").write(TEMOIN_NEWITEM.replace("\n", "\r\n"))
    temoin_dir = os.path.join(BENCH, "c58-temoin")
    os.makedirs(temoin_dir)
    rc, out = ps(["-File", p_temoin, "-Dir", temoin_dir])
    reproduit = ("creation: " in out and "creation: retour sans erreur" not in out
                 and "premier niveau: True" in out and "cible: False" in out and "longueur cible: 300" in out)
    if not reproduit:
        print("INFO C58 : le temoin NE SE REPRODUIT PAS sur cet hote -- New-Item cree jusqu au bout ou n en cree "
              "aucun ; les assertions de l outil (C58) ne sont PAS jouees ici, et leurs 6 mutants non plus :: "
              + out[-400:].replace("\n", " | "))
    else:
        def bdir300(d):
            """-BackupDir de 300 caracteres exactement, deux niveaux sous la racine de la fixture."""
            b = os.path.join(d, "profond", "x" * (300 - len(d) - 9))
            assert len(b) == 300, "-BackupDir de %d caracteres au lieu de 300 (chemin du banc trop long ?)" % len(b)
            return b

        def lignes_parent(out):
            # Libelle compare sans le retrait de la ligne (trois espaces depuis la 10e revision, sur un arret comme sur un refus).
            return [l.strip() for l in out.splitlines() if NIVEAU_LU in l]

        PARENT_ATTENDU = lambda d: NIVEAU_LU + os.path.join(d, "profond") + PARENT_SEUL   # noqa: E731

        # Outil NON mute : New-Item cree le premier niveau puis echoue -- arret piege (sortie 1).
        d, cfg = setup("c58-creation-interrompue", raw)
        bdir = bdir300(d)
        rc, out = run(apply_args(d, raw, backup=bdir))
        parents = lignes_parent(out)
        check("C58", "creation interrompue (outil NON mute, cmdlette reelle, -BackupDir de 300 caracteres) : sortie 1, ARRET INATTENDU, web.config non modifie",
              rc == 1 and "ARRET INATTENDU (1) : " in out and "=> web.config non modifie" in out, out[-700:])
        check("C58", "creation interrompue : disque mesure -- le premier niveau a ete cree et il est vide ; ni dossier de sauvegarde ni fichier de la pose ; fichier intact",
              os.path.isdir(os.path.join(d, "profond")) and os.listdir(os.path.join(d, "profond")) == []
              and not os.path.exists(bdir) and sorted(os.listdir(d)) == ["backup", "profond", "root"]
              and read(cfg) == raw, str(sorted(os.listdir(d))))
        check("C58", "creation interrompue : la sortie nomme ce niveau UNE fois -- absent avant la tentative, dossier au moment de la lecture, dossier de sauvegarde non cree -- et jamais comme cree par cette execution",
              parents == [PARENT_ATTENDU(d)] and ANCIEN_PARENT_CREE not in out, "%s :: %s" % (str(parents)[-400:], out[-300:]))
        check("C58", "creation interrompue : ni « rien n a ete ecrit », ni « dossier de sauvegarde cree », ni fichier conserve",
              RIEN_ECRIT not in out and DIR_CONSERVE not in out and DIR_NEUF not in out and LIGNE_CONSERVES not in out,
              out[-400:])

        # Variante a defaut injecte : la creation s arrete au premier niveau et rend la main sans erreur ;
        # l outil refuse alors (sortie 2) : son pied nomme le niveau apparu et n affirme pas « rien n a ete ecrit ».
        NDL_CREATION = "    New-Item -ItemType Directory -Path $BackupDir | Out-Null\n"
        CREATION_ARRETEE = "    New-Item -ItemType Directory -Path (Split-Path -Parent $bakNoSlash) | Out-Null\n"
        v_partiel = mutant("creation-arretee-au-premier-niveau", NDL_CREATION, CREATION_ARRETEE)
        d, cfg = setup("c58-refus-apres-creation-arretee", raw)
        bdir = os.path.join(d, "profond", "sauvegardes")
        rc, out = run(apply_args(d, raw, backup=bdir), tool=v_partiel)
        parents = lignes_parent(out)
        check("C58", "refus apres une creation arretee au premier niveau (defaut injecte) : sortie 2 ; le niveau apparu est sur disque et vide, le dossier de sauvegarde est absent ; fichier intact",
              rc == 2 and "n est pas un dossier" in out and os.path.isdir(os.path.join(d, "profond"))
              and os.listdir(os.path.join(d, "profond")) == [] and not os.path.exists(bdir) and read(cfg) == raw,
              out[-500:])
        # Sous l en-tete du pied, la ligne est en retrait de trois espaces : le libelle est compare sans ce retrait.
        check("C58", "refus apres une creation arretee : le pied nomme le niveau apparu (une fois), sous l en-tete des niveaux relus -- pas celui des fichiers crees -- et n affirme PAS « rien n a ete ecrit »",
              parents == [PARENT_ATTENDU(d)] and RIEN_ECRIT not in out and NIVEAUX_RELUS in out and CONSERVES not in out
              and DIR_CONSERVE not in out and DIR_NEUF not in out, "%s :: %s" % (str(parents)[-300:], out[-500:]))

        # Six mutants : chacun retire une des gardes nouvelles ; tue par une assertion qui tient sur l outil
        # (ou sa variante a defaut injecte) non mute.
        for label, mp in (
            ("partiels-non-relus", mutant("partiels-non-relus", "        if ($lu) { $l += $n }\n", "        if ($false) { $l += $n }\n")),
            ("tentative-non-notee", mutant("tentative-non-notee", "    $script:DirTente = $true\n", "    $script:DirTente = $false\n")),
            ("arret-sans-parent-partiel", mutant("arret-sans-parent-partiel", NDL_KEPT_VIDE, "    if (-not $script:DirNew) { return }\n")),
        ):
            d, cfg = setup("m-" + label, raw)
            bdir = bdir300(d)
            rc, out = run(apply_args(d, raw, backup=bdir), tool=mp)
            check("C58", "MUTANT %s : tue (creation interrompue : le niveau apparu est sur disque, vide, et l arret ne le nomme pas)" % label,
                  rc == 1 and "ARRET INATTENDU (1) : " in out and os.path.isdir(os.path.join(d, "profond"))
                  and os.listdir(os.path.join(d, "profond")) == [] and NIVEAU_LU not in out, out[-500:])

        m_pretendu = mutant("parent-pretendu-cree", "    while ($dirNiv -and $dirNiv -ine $dirAnchor) { ", "    while ($dirNiv) { ")
        d, cfg = setup("m-parent-pretendu-cree", raw)
        bdir = bdir300(d)
        rc, out = run(apply_args(d, raw, backup=bdir), tool=m_pretendu)
        parents = lignes_parent(out)
        check("C58", "MUTANT parent-pretendu-cree : tue (creation interrompue : la sortie nomme, comme apparu pendant la tentative, un dossier qui existait deja -- un ancetre de la cible, ou plus haut)",
              rc == 1 and len(parents) > 1 and any(l != PARENT_ATTENDU(d) for l in parents), str(parents)[:700])

        m_rien = mutant_multi("refus-rien-ecrit-malgre-parent-cree", [
            (NDL_CREATION, CREATION_ARRETEE),
            (" -and $partiels.Count -eq 0 -and $illis.Count -eq 0) { '=> rien n a ete ecrit' }", ") { '=> rien n a ete ecrit' }"),
        ])
        d, cfg = setup("m-refus-rien-ecrit-malgre-parent-cree", raw)
        bdir = os.path.join(d, "profond", "sauvegardes")
        rc, out = run(apply_args(d, raw, backup=bdir), tool=m_rien)
        check("C58", "MUTANT refus-rien-ecrit-malgre-parent-cree : tue (refus : un niveau est apparu, il est sur disque, et le pied dit « rien n a ete ecrit »)",
              rc == 2 and RIEN_ECRIT in out and os.path.isdir(os.path.join(d, "profond")), out[-400:])

        m_sans_ligne = mutant_multi("refus-sans-parent-partiel", [
            (NDL_CREATION, CREATION_ARRETEE),
            ("        Lignes-Partiels-Dir $r\n", ""),
        ])
        d, cfg = setup("m-refus-sans-parent-partiel", raw)
        bdir = os.path.join(d, "profond", "sauvegardes")
        rc, out = run(apply_args(d, raw, backup=bdir), tool=m_sans_ligne)
        check("C58", "MUTANT refus-sans-parent-partiel : tue (refus : le niveau apparu est sur disque et le pied ne le nomme pas)",
              rc == 2 and os.path.isdir(os.path.join(d, "profond")) and os.listdir(os.path.join(d, "profond")) == []
              and NIVEAU_LU not in out, out[-400:])

    # ---------------- C59 : un niveau qui ne se lit pas apres une creation interrompue (reserve po-2023
    # du 18/12, 20:24Z, deux points, sur l outil de la 9e revision). (i) La ligne disait chaque niveau
    # « cree par cette execution » : deux lectures -- absent avant la tentative, present apres -- ne
    # distinguent pas cette creation d une creation concurrente ; la ligne dit ce qu elle a vu. (ii) Dans
    # Partiels-Dir, l avertissement du catch sortait sur le flux de sortie, avec la liste des chemins :
    # Refuse et Kept-Dir l imprimaient comme celui d un parent cree, puis un second parent au chemin
    # vide (reproduit le 18/12 a 20:59Z sur l outil de la 9e revision, defaut injecte). Desormais
    # Partiels-Dir rend deux listes dans un objet, et chaque niveau a sa ligne propre. Aucune cause
    # naturelle ne rend un niveau illisible juste apres sa creation : la relecture est remplacee, dans
    # les variantes, par un jet pour tout niveau nomme « profond ». La creation interrompue est
    # injectee aussi (celle de C58 depend de l hote) : C59 se joue sur tout hote Windows. Le refus est
    # atteint par une creation arretee sans erreur (sortie 2), l arret par la meme creation suivie d un
    # jet (sortie 1). Quand un refus n a que des niveaux relus a nommer, son en-tete ne dit ni fichier
    # cree, ni qui a cree le niveau ; la mention d un niveau relu dit ce que l outil sait de lui-meme
    # (tentative de creation restee sans suite, avant toute creation de fichier), non l existence du
    # dossier de sauvegarde, qui n est pas relue sur un arret. Dix mutants, chacun tue par une assertion
    # qui tient sur l outil (ou sa variante) non mute.
    NDL_CREATION_59 = "    New-Item -ItemType Directory -Path $BackupDir | Out-Null\n"
    NDL_RELECTURE_59 = "try { $lu = [bool](Test-Path -LiteralPath $n -PathType Container)"
    RELECTURE_JET_59 = ("try { if ($n -like '*\\profond') { throw (New-Object System.UnauthorizedAccessException "
                        "('acces refuse (defaut injecte)')) }; $lu = [bool](Test-Path -LiteralPath $n -PathType Container)")
    # La creation s arrete au parent de la cible (un ou deux niveaux crees, selon la cible).
    ARRET_PARENT_59 = "    New-Item -ItemType Directory -Path (Split-Path -Parent $bakNoSlash) | Out-Null\n"
    JET_APRES_59 = "    throw (New-Object System.IO.IOException ('creation interrompue (defaut injecte)'))\n"

    def variante_59(nom, arret, extra=()):
        return mutant_multi(nom, [(NDL_CREATION_59, arret), (NDL_RELECTURE_59, RELECTURE_JET_59)] + list(extra))

    def niveaux(out):
        """Lignes qui nomment un niveau du dossier de sauvegarde (libelle actuel ou ancien), sans retrait."""
        return [l.strip() for l in out.splitlines()
                if "niveau du dossier de sauvegarde" in l or "parent du dossier de sauvegarde" in l]

    def attendus_59(d):
        return [NIVEAU_LU + os.path.join(d, "a") + PARENT_SEUL,
                NIVEAU_ILLISIBLE + os.path.join(d, "a", "profond") + PARENT_SEUL]

    # Un seul niveau apparu, et il ne se lit pas : refus (sortie 2).
    v_ill = variante_59("c59-un-niveau-non-lisible", ARRET_PARENT_59)
    d, cfg = setup("c59-refus-un-niveau-non-lisible", raw)
    bdir = os.path.join(d, "profond", "sauvegardes")
    rc, out = run(apply_args(d, raw, backup=bdir), tool=v_ill)
    check("C59", "refus, un seul niveau apparu et NON LISIBLE (defauts injectes) : sortie 2 ; le niveau est sur disque et vide, le dossier de sauvegarde est absent ; fichier intact",
          rc == 2 and "n est pas un dossier" in out and os.path.isdir(os.path.join(d, "profond"))
          and os.listdir(os.path.join(d, "profond")) == [] and not os.path.exists(bdir) and read(cfg) == raw, out[-500:])
    check("C59", "refus, niveau non lisible : UNE ligne, la sienne -- absent avant la tentative, NON LISIBLE au moment de la lecture -- et ni « rien n a ete ecrit » ni parent au chemin vide",
          niveaux(out) == [NIVEAU_ILLISIBLE + os.path.join(d, "profond") + PARENT_SEUL] and RIEN_ECRIT not in out and CONSERVES not in out,
          "%s :: %s" % (str(niveaux(out))[-400:], out[-500:]))
    # L en-tete du pied : ni fichier cree (il n y en a aucun), ni la liste des fichiers crees au-dessus d un niveau relu.
    check("C59", "refus, niveau non lisible : l en-tete du pied dit qu aucun fichier de la pose n a ete cree et annonce la relecture des niveaux ; jamais l en-tete « fichiers de la pose crees » au-dessus d un niveau",
          NIVEAUX_RELUS in out and CONSERVES not in out, out[-500:])

    # Deux niveaux apparus, le second ne se lit pas : refus (sortie 2).
    d, cfg = setup("c59-refus-deux-niveaux-le-second-non-lisible", raw)
    bdir = os.path.join(d, "a", "profond", "sauvegardes")
    rc, out = run(apply_args(d, raw, backup=bdir), tool=v_ill)
    check("C59", "refus, deux niveaux apparus dont le second NON LISIBLE (defauts injectes) : sortie 2 ; les deux niveaux sont sur disque, vides ; fichier intact",
          rc == 2 and os.path.isdir(os.path.join(d, "a", "profond")) and os.listdir(os.path.join(d, "a")) == ["profond"]
          and os.listdir(os.path.join(d, "a", "profond")) == [] and not os.path.exists(bdir) and read(cfg) == raw, out[-500:])
    check("C59", "refus, deux niveaux : chacun a SA ligne, dans l ordre du chemin -- le lisible comme dossier au moment de la lecture, le non lisible comme NON LISIBLE ; ni « rien n a ete ecrit » ni « cree par cette execution »",
          niveaux(out) == attendus_59(d) and RIEN_ECRIT not in out and ANCIEN_PARENT_CREE not in out,
          "%s :: %s" % (str(niveaux(out))[-500:], out[-500:]))

    # Les deux memes niveaux, puis un jet : arret piege (sortie 1).
    v_ill_arret = variante_59("c59-arret-deux-niveaux-le-second-non-lisible", ARRET_PARENT_59 + JET_APRES_59)
    d, cfg = setup("c59-arret-deux-niveaux-le-second-non-lisible", raw)
    bdir = os.path.join(d, "a", "profond", "sauvegardes")
    rc, out = run(apply_args(d, raw, backup=bdir), tool=v_ill_arret)
    check("C59", "arret piege apres une creation interrompue, deux niveaux dont le second NON LISIBLE (defauts injectes) : sortie 1, ARRET INATTENDU, web.config non modifie",
          rc == 1 and "ARRET INATTENDU (1) : IOException : creation interrompue (defaut injecte)" in out
          and "=> web.config non modifie" in out, out[-700:])
    check("C59", "arret piege : les deux memes lignes que sur le refus ; aucun fichier conserve nomme, ni « rien n a ete ecrit » ni « cree par cette execution » ; aucun en-tete de refus",
          niveaux(out) == attendus_59(d) and LIGNE_CONSERVES not in out and RIEN_ECRIT not in out and ANCIEN_PARENT_CREE not in out
          and NIVEAUX_RELUS not in out and CONSERVES not in out,
          "%s :: %s" % (str(niveaux(out))[-500:], out[-500:]))

    # Sept mutants : chacun retire une des gardes de cette revision, sur la variante qui l atteint ;
    # tue par une assertion qui tient sur l outil (ou sa variante) non mute.
    CATCH_NOTE = "} catch { $il += $n }"
    LIGNE_ILLISIBLE = "    foreach ($n in @($r.Illisible)) { '   " + NIVEAU_ILLISIBLE + "' + $n + $script:ParentSeul }\n"
    LIGNE_LU = "    foreach ($n in @($r.Lu)) { '   " + NIVEAU_LU + "'"
    CONDITION_RIEN_59 = " -and $partiels.Count -eq 0 -and $illis.Count -eq 0) { '=> rien n a ete ecrit' }"
    UN_NIVEAU = os.path.join("profond", "sauvegardes")
    DEUX_NIVEAUX = os.path.join("a", "profond", "sauvegardes")

    m59 = variante_59("non-lisible-tu", ARRET_PARENT_59, [(CATCH_NOTE, "} catch { }")])
    d, cfg = setup("m-non-lisible-tu", raw)
    rc, out = run(apply_args(d, raw, backup=os.path.join(d, UN_NIVEAU)), tool=m59)
    check("C59", "MUTANT non-lisible-tu : tue (refus : le niveau non lisible est passe sous silence -- ni sa ligne, ni l interdiction d affirmer « rien n a ete ecrit »)",
          rc == 2 and NIVEAU_ILLISIBLE not in out and RIEN_ECRIT in out, out[-500:])

    m59 = variante_59("ligne-non-lisible-tue", ARRET_PARENT_59, [(LIGNE_ILLISIBLE, "")])
    d, cfg = setup("m-ligne-non-lisible-tue", raw)
    rc, out = run(apply_args(d, raw, backup=os.path.join(d, UN_NIVEAU)), tool=m59)
    check("C59", "MUTANT ligne-non-lisible-tue : tue (refus : le niveau non lisible n est plus imprime, alors que le pied n affirme toujours pas « rien n a ete ecrit »)",
          rc == 2 and NIVEAU_ILLISIBLE not in out and RIEN_ECRIT not in out and niveaux(out) == [], out[-500:])

    m59 = variante_59("non-lisible-range-parmi-les-presents", ARRET_PARENT_59, [(CATCH_NOTE, "} catch { $l += $n }")])
    d, cfg = setup("m-non-lisible-range-parmi-les-presents", raw)
    rc, out = run(apply_args(d, raw, backup=os.path.join(d, DEUX_NIVEAUX)), tool=m59)
    check("C59", "MUTANT non-lisible-range-parmi-les-presents : tue (refus : le niveau non lisible est annonce comme un dossier present au moment de la lecture)",
          rc == 2 and NIVEAU_ILLISIBLE not in out and NIVEAU_LU + os.path.join(d, "a", "profond") + PARENT_SEUL in out, out[-500:])

    m59 = variante_59("rien-ecrit-malgre-niveau-non-lisible", ARRET_PARENT_59,
                      [(CONDITION_RIEN_59, " -and $partiels.Count -eq 0) { '=> rien n a ete ecrit' }")])
    d, cfg = setup("m-rien-ecrit-malgre-niveau-non-lisible", raw)
    rc, out = run(apply_args(d, raw, backup=os.path.join(d, UN_NIVEAU)), tool=m59)
    check("C59", "MUTANT rien-ecrit-malgre-niveau-non-lisible : tue (refus : un niveau est non lisible -- etat indetermine -- et le pied affirme « rien n a ete ecrit » sans le nommer)",
          rc == 2 and RIEN_ECRIT in out and niveaux(out) == [], out[-500:])

    # Celui-ci n a pas besoin du niveau non lisible : il retablit l attribution de la 9e revision sur la ligne d un niveau present.
    m59 = mutant_multi("attribution-restauree", [(NDL_CREATION_59, ARRET_PARENT_59),
                                                 (LIGNE_LU, "    foreach ($n in @($r.Lu)) { '   " + ANCIEN_PARENT_CREE + "'")])
    d, cfg = setup("m-attribution-restauree", raw)
    rc, out = run(apply_args(d, raw, backup=os.path.join(d, UN_NIVEAU)), tool=m59)
    check("C59", "MUTANT attribution-restauree : tue (refus : la ligne dit a nouveau le niveau cree par cette execution, alors que les lectures n etablissent que son absence avant la tentative et sa presence apres)",
          rc == 2 and niveaux(out) == [ANCIEN_PARENT_CREE + os.path.join(d, "profond") + PARENT_SEUL], str(niveaux(out))[-400:])

    m59 = variante_59("arret-sans-lignes-partielles", ARRET_PARENT_59 + JET_APRES_59, [("        Lignes-Partiels-Dir (Partiels-Dir)\n", "")])
    d, cfg = setup("m-arret-sans-lignes-partielles", raw)
    rc, out = run(apply_args(d, raw, backup=os.path.join(d, DEUX_NIVEAUX)), tool=m59)
    check("C59", "MUTANT arret-sans-lignes-partielles : tue (arret : les niveaux apparus sont sur disque, l un non lisible, et l arret ne nomme ni l un ni l autre)",
          rc == 1 and "ARRET INATTENDU (1) : " in out and os.path.isdir(os.path.join(d, "a", "profond")) and niveaux(out) == [], out[-500:])

    m59 = variante_59("refus-sans-lignes-partielles", ARRET_PARENT_59,
                      [("        Lignes-Partiels-Dir $r\n", "")])
    d, cfg = setup("m-refus-sans-lignes-partielles", raw)
    rc, out = run(apply_args(d, raw, backup=os.path.join(d, UN_NIVEAU)), tool=m59)
    check("C59", "MUTANT refus-sans-lignes-partielles : tue (refus : le niveau non lisible est sur disque et le pied ne le nomme pas)",
          rc == 2 and os.path.isdir(os.path.join(d, "profond")) and niveaux(out) == [] and RIEN_ECRIT not in out, out[-500:])

    # L en-tete du pied d un refus qui n a que des niveaux relus a nommer.
    EN_TETE_NIVEAUX = "        '" + NIVEAUX_RELUS + "'\n"
    m59 = variante_59("refus-sans-en-tete-niveaux", ARRET_PARENT_59, [(EN_TETE_NIVEAUX, "")])
    d, cfg = setup("m-refus-sans-en-tete-niveaux", raw)
    rc, out = run(apply_args(d, raw, backup=os.path.join(d, UN_NIVEAU)), tool=m59)
    check("C59", "MUTANT refus-sans-en-tete-niveaux : tue (refus : la ligne du niveau est imprimee sans l en-tete qui dit qu aucun fichier n a ete cree)",
          rc == 2 and NIVEAUX_RELUS not in out and len(niveaux(out)) == 1 and RIEN_ECRIT not in out, out[-500:])

    # La branche des niveaux seuls n est jamais prise : ils passeraient sous l en-tete des fichiers crees (et, depuis
    # cette revision, sans etre nommes du tout).
    m59 = variante_59("refus-niveaux-sous-en-tete-fichiers", ARRET_PARENT_59,
                      [("    elseif ($gardes.Count -eq 0 -and -not $script:DirNew) {\n", "    elseif ($false) {\n")])
    d, cfg = setup("m-refus-niveaux-sous-en-tete-fichiers", raw)
    rc, out = run(apply_args(d, raw, backup=os.path.join(d, UN_NIVEAU)), tool=m59)
    check("C59", "MUTANT refus-niveaux-sous-en-tete-fichiers : tue (refus : le pied reprend l en-tete « fichiers de la pose crees » alors qu aucun ne l a ete, et le niveau n est plus nomme)",
          rc == 2 and CONSERVES in out and NIVEAUX_RELUS not in out and niveaux(out) == [], out[-500:])

    # La mention de fin de ligne : ce que l outil sait de lui-meme, pas l existence du dossier de sauvegarde.
    MENTION_59 = "(etat indetermine) : ' + $n + $script:ParentSeul }"
    m59 = variante_59("refus-sans-mention-creation-interrompue", ARRET_PARENT_59, [(MENTION_59, "(etat indetermine) : ' + $n }")])
    d, cfg = setup("m-refus-sans-mention-creation-interrompue", raw)
    rc, out = run(apply_args(d, raw, backup=os.path.join(d, UN_NIVEAU)), tool=m59)
    check("C59", "MUTANT refus-sans-mention-creation-interrompue : tue (refus : la ligne du niveau non lisible est la, sans la mention qui dit que la creation a ete interrompue avant tout fichier)",
          rc == 2 and NIVEAU_ILLISIBLE in out and PARENT_SEUL.strip() not in out and len(niveaux(out)) == 1, out[-500:])

    # ---------------- C60 : apres un New-Item reussi, qui a cree le premier parent manquant ? (reserve
    # po-2023 du 18/12, 22:16Z, sur l outil de la 10e revision). Il etait annonce « cree par cette execution »
    # sur la seule base de son absence avant la tentative. Mesure du 18/12, 23:58Z (Windows PowerShell 5.1
    # et PowerShell 7, dossiers synthetiques) : New-Item -ItemType Directory reussit sans erreur quand un
    # tiers vient de creer le premier parent manquant ; il refuse une cible deja presente (sans -Force).
    # Les libelles de la reussite disent donc ce que l outil a vu -- absent avant la tentative, present
    # apres --, non qui a cree. Ici la creation par un tiers est injectee dans le texte de l outil, juste
    # avant son propre New-Item : le banc SAIT que ce niveau n a pas ete cree par l execution, et la
    # sortie ne peut pas le savoir. Aucun de ces scenarios n a de cause naturelle constructible (un tiers
    # creant un dossier dans la milliseconde entre deux lignes) : ils sont injectes ; les assertions qui
    # les tuent tiennent sur l outil non mute, ou son variant a defaut injecte, sans la creation par un tiers.
    NDL_CREATION_60 = "    New-Item -ItemType Directory -Path $BackupDir | Out-Null\n"
    TIERS_PARENT_60 = ("    New-Item -ItemType Directory -Path $script:DirNiveaux[0] | Out-Null  # banc : un tiers cree le premier niveau qui manquait\n"
                       + NDL_CREATION_60)
    TIERS_CIBLE_60 = ("    New-Item -ItemType Directory -Path $bakNoSlash | Out-Null  # banc : un tiers cree le dossier de sauvegarde lui-meme\n"
                      + NDL_CREATION_60)
    # Libelles de la 10e revision : une attribution que le retour sans erreur de New-Item n etablit pas.
    VIEUX_60 = {
        "refus-dossier": "  (dossier de sauvegarde cree par cette execution)",
        "refus-parent": "  (premier parent manquant cree par cette execution ; tout ce qui est cree est sous lui)",
        "arret-dossier": "dossier de sauvegarde cree par cette execution et conserve : ",
        "arret-parents": " | parents manquants crees par le meme geste, depuis : ",
    }
    NEUF_60 = {
        "refus-dossier": DIR_NEUF,
        "refus-parent": PARENT_NEUF,
        "arret-dossier": DIR_CONSERVE,
        "arret-parents": PARENTS_MEME_GESTE,
    }
    for k in VIEUX_60:
        assert tool_txt.count(NEUF_60[k]) == 1 and tool_txt.count(VIEUX_60[k]) == 0, "libelle %s : %d / %d" % (
            k, tool_txt.count(NEUF_60[k]), tool_txt.count(VIEUX_60[k]))

    def attributions(out):
        """Mots de la 10e revision par lesquels la sortie disait un dossier cree par cette execution."""
        return [k for k, v in VIEUX_60.items() if v in out]

    DEUX_60 = os.path.join("profond", "sauvegardes")

    # (1) Un tiers cree le premier parent, puis refus apres la sauvegarde (defaut d empreinte injecte).
    v60 = mutant_multi("c60-tiers-parent-refus", [(NDL_EMPREINTE, FAUSSEE), (NDL_CREATION_60, TIERS_PARENT_60)])
    d, cfg = setup("c60-tiers-parent-refus", raw)
    bdir = os.path.join(d, DEUX_60)
    rc, out = run(apply_args(d, raw, backup=bdir), tool=v60)
    neufs = sorted(os.listdir(bdir)) if os.path.isdir(bdir) else []
    check("C60", "un tiers a cree le premier parent avant le geste de l outil, refus apres la sauvegarde (defauts injectes) : sortie 2 ; le dossier de sauvegarde ne contient que la sauvegarde ; fichier intact",
          rc == 2 and EMPREINTE in out and len(neufs) == 1 and neufs[0].endswith(".bak") and read(cfg) == raw, str(neufs) + " :: " + out[-400:])
    check("C60", "un tiers a cree le premier parent : le pied nomme la sauvegarde, le dossier de sauvegarde, puis ce niveau -- absent avant la tentative, present apres -- et AUCUNE ligne de dossier ne dit « cree par cette execution » (%s)"
          % attributions(out),
          rc == 2 and CONSERVES in out
          and annonces(out) == ordre_pose(bdir, neufs) + [bdir + DIR_NEUF, os.path.join(d, "profond") + PARENT_NEUF]
          and attributions(out) == [], "%s :: %s" % (str(annonces(out))[-600:], out[-300:]))
    check("C60", "un tiers a cree le premier parent : la ligne de ce niveau garde la borne « tout ce que ce geste a cree est sous lui » -- vraie dans les deux cas -- et le disque la confirme (rien hors de ce niveau)",
          os.path.join(d, "profond") + PARENT_NEUF in annonces(out)
          and sorted(f for f in os.listdir(d) if not f.endswith(".ps1")) == ["backup", "profond", "root"]
          and os.listdir(os.path.join(d, "profond")) == ["sauvegardes"], str(sorted(os.listdir(d))))

    # (2) Meme tiers, echec d ecriture annonce (sortie 1, garde reelle : module de banc).
    v60 = mutant("c60-tiers-parent-echec-ecriture", NDL_CREATION_60, TIERS_PARENT_60)
    d, cfg = setup("c60-tiers-parent-echec-ecriture", raw)
    bdir = os.path.join(d, DEUX_60)
    a60 = module_args(d, raw, module_remplacement_echoue(d))
    set_opt(a60, "-BackupDir", bdir)
    rc, out = run(a60, tool=v60)
    ldir = [l for l in out.splitlines() if DIR_CONSERVE in l]
    check("C60", "un tiers a cree le premier parent, echec d ecriture annonce (outil non mute hors injection) : sortie 1 sans arret piege ; les 3 fichiers de la pose sont nommes, PUIS le dossier -- absent avant la tentative, conserve -- et ce niveau comme premier qui manquait ; AUCUNE ligne ne dit « cree par cette execution » (%s)"
          % attributions(out),
          rc == 1 and "ARRET INATTENDU" not in out and "ECHEC d ecriture : " in out and read(cfg) == raw
          and len(poses(bdir)) == 3 and ldir == [DIR_CONSERVE + bdir + PARENTS_MEME_GESTE + os.path.join(d, "profond")]
          and attributions(out) == [], "%s :: %s" % (str(ldir)[-400:], out[-400:]))

    # (3) Meme tiers, arret piege entre le dossier et le premier fichier (lecture remplacee par un jet).
    v60 = mutant_multi("c60-tiers-parent-arret-piege", [(NDL_LECTURE, JET_LECTURE), (NDL_CREATION_60, TIERS_PARENT_60)])
    d, cfg = setup("c60-tiers-parent-arret-piege", raw)
    bdir = os.path.join(d, DEUX_60)
    rc, out = run(apply_args(d, raw, backup=bdir), tool=v60)
    ldir = [l for l in out.splitlines() if DIR_CONSERVE in l]
    check("C60", "un tiers a cree le premier parent, arret piege APRES le dossier et AVANT le premier fichier (defauts injectes) : sortie 1 ; la sortie nomme le dossier -- absent avant la tentative, conserve -- et ce niveau comme premier qui manquait ; AUCUNE ligne ne dit « cree par cette execution » (%s)"
          % attributions(out),
          rc == 1 and "ARRET INATTENDU (1) : " in out and os.path.isdir(bdir) and os.listdir(bdir) == []
          and ldir == [DIR_CONSERVE + bdir + PARENTS_MEME_GESTE + os.path.join(d, "profond")]
          and attributions(out) == [], "%s :: %s" % (str(ldir)[-400:], out[-400:]))

    # (4) Un tiers cree le dossier de sauvegarde lui-meme : la cmdlette refuse une cible deja presente,
    # l outil s arrete piege et nomme les deux niveaux comme RELUS, jamais comme crees.
    v60 = mutant("c60-tiers-cible-arret-piege", NDL_CREATION_60, TIERS_CIBLE_60)
    d, cfg = setup("c60-tiers-cible-arret-piege", raw)
    bdir = os.path.join(d, DEUX_60)
    rc, out = run(apply_args(d, raw, backup=bdir), tool=v60)
    check("C60", "un tiers a cree le dossier de sauvegarde lui-meme avant le geste de l outil (defaut injecte) : la cmdlette refuse, sortie 1, ARRET INATTENDU ; web.config non modifie, aucun fichier de la pose, dossier vide",
          rc == 1 and "ARRET INATTENDU (1) : " in out and "=> web.config non modifie" in out and read(cfg) == raw
          and os.path.isdir(bdir) and os.listdir(bdir) == [], out[-700:])
    check("C60", "un tiers a cree le dossier de sauvegarde lui-meme : l arret nomme les deux niveaux UNE fois chacun, comme absents avant la tentative et dossiers au moment de la lecture ; ni « cree par cette execution », ni l en-tete « fichiers de la pose crees » au-dessus d eux (%s)"
          % attributions(out),
          niveaux(out) == [NIVEAU_LU + os.path.join(d, "profond") + PARENT_SEUL, NIVEAU_LU + bdir + PARENT_SEUL]
          and attributions(out) == [] and DIR_CONSERVE not in out and CONSERVES not in out and RIEN_ECRIT not in out,
          "%s :: %s" % (str(niveaux(out))[-500:], out[-500:]))

    # Quatre mutants : chacun retablit un libelle de la 10e revision ; tue par une assertion qui tient sur
    # l outil (ou son variant a defaut injecte) non mute, dans le scenario ou un tiers a cree le niveau.
    for label, cle, scenario in (
        ("refus-dossier-attribue", "refus-dossier", "refus"),
        ("refus-parent-attribue", "refus-parent", "refus"),
        ("arret-dossier-attribue", "arret-dossier", "echec"),
        ("arret-parents-attribue", "arret-parents", "echec"),
    ):
        m60 = mutant_multi(label, [(NDL_CREATION_60, TIERS_PARENT_60), (NEUF_60[cle], VIEUX_60[cle])]
                           + ([(NDL_EMPREINTE, FAUSSEE)] if scenario == "refus" else []))
        d, cfg = setup("m-" + label, raw)
        bdir = os.path.join(d, DEUX_60)
        if scenario == "refus":
            rc, out = run(apply_args(d, raw, backup=bdir), tool=m60)
            atteint = rc == 2 and EMPREINTE in out
        else:
            a60 = module_args(d, raw, module_remplacement_echoue(d))
            set_opt(a60, "-BackupDir", bdir)
            rc, out = run(a60, tool=m60)
            atteint = rc == 1 and "ECHEC d ecriture : " in out
        check("C60", "MUTANT %s : tue (%s apres la sauvegarde, un tiers ayant cree le premier parent : la sortie dit de nouveau un dossier cree par cette execution)"
              % (label, "refus" if scenario == "refus" else "echec d ecriture annonce"),
              atteint and cle in attributions(out) and os.path.isdir(os.path.join(d, "profond")),
              "attributions vues : %s :: %s" % (attributions(out), out[-400:]))

    # ---------------- C61 : un tiers substitue une temporaire ou la sauvegarde pendant l execution
    # (reserve po-2023 du 19/12, 11:59Z). Mesure du 19/12, 19:10Z sur l outil de la 11e revision : la
    # temporaire substituee etait retiree sans que la sortie le dise ; une temporaire du retour arriere ou
    # une sauvegarde substituee faisait ecrire dans web.config les octets du tiers, avec « RESTAURATION
    # ECHOUEE : » sans cause. Desormais la temporaire est relue avant le remplacement qui la consomme et
    # avant son retrait, la sauvegarde avant d etre remise. Toutes les substitutions sont injectees par un
    # module de banc. Un tiers qui substitue la temporaire APRES la relecture de l outil et AVANT la
    # lecture qu en fait le remplacement n est pas arrete (fenetre residuelle, non fermee par l outil) :
    # deux variantes nomment ce qui est alors mesure. Huit mutants, chacun tue par une assertion qui tient
    # sur l outil non mute. Les deux mutants « sans-controle-contenu » gardent l appel de relecture et
    # ignorent son verdict : l injection (entree de la relecture) a ainsi lieu avant le remplacement dans
    # le mutant comme dans l outil. Les deux mutants « bytes-non-notes » sont equivalents sur le chemin de
    # succes (la temporaire y est consommee par le remplacement) : ils sont tues sur un remplacement qui
    # echoue, ou la temporaire de l execution reste sur disque jusqu a son menage.
    CAUSE_RETOUR = ("RESTAURATION ECHOUEE : contenu relu apres le retour arriere different de l original "
                    "(sha256 " + sha(TIER) + " au lieu de " + sha(raw) + ")")
    ARRET_POSE = ("ECHEC d ecriture : la temporaire relue avant le remplacement n a pas les octets valides "
                  "(differents) : remplacement non tente")
    ARRET_RETOUR = ("RESTAURATION ECHOUEE : la temporaire du retour arriere relue avant le remplacement "
                    "n a pas les octets de la sauvegarde (differents) : remplacement non tente")
    ARRET_BAK = ("RESTAURATION ECHOUEE : la sauvegarde relue avant le retour arriere n est pas identique "
                 "a l original (fichier conserve, a ne pas utiliser pour un retour arriere) : remplacement non tente")

    def tmps61(bdir):
        return sorted(os.path.join(bdir, f) for f in os.listdir(bdir) if f.endswith(".tmp"))

    def lue61(chemin):
        return open(chemin, "rb").read() if chemin else None

    d, cfg = setup("c61-pose-substituee-echec", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_tier(d, "pose-echec")))
    t61 = tmps61(bdir)
    tmp61a = t61[0] if len(t61) == 1 else ""
    check("C61", "temporaire de la pose substituee, remplacement qui echoue (defaut injecte) : sortie 1 sans arret piege, echec d ecriture annonce, web.config intact",
          rc == 1 and "ARRET INATTENDU" not in out and "ECHEC d ecriture : " in out and read(cfg) == raw, out[-500:])
    check("C61", "temporaire de la pose substituee : le fichier du tiers est CONSERVE octet pour octet (mesure independante : 1 temporaire sur disque, son contenu)",
          lue61(tmp61a) == TIER, str(t61))
    check("C61", "temporaire de la pose substituee : la sortie le dit -- « ATTENTION : fichier temporaire NON retire (contenu different de celui que cette execution y a ecrit) » -- et nomme son chemin",
          bool(tmp61a) and (NON_RETIRE_DIFF + tmp61a) in out and "fichier temporaire retire" not in out, out[-500:])
    l61 = [l for l in out.splitlines() if LIGNE_CONSERVES in l]
    check("C61", "temporaire de la pose substituee : elle ne rejoint pas la ligne des fichiers de la pose (son contenu n est pas celui de cette execution) ; les 3 fichiers de la pose y sont",
          bool(tmp61a) and len(l61) == 1 and tmp61a not in l61[0]
          and all(s in l61[0] for s in (".bak", ".acl.sddl", ".pose.txt")), str(l61)[-500:])
    check("C61", "temporaire de la pose substituee : pas de fuite du faux secret", SECRET not in out)

    d, cfg = setup("c61-pose-substituee-apres", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_tier(d, "pose-apres")))
    t61 = tmps61(bdir)
    tmp61b = t61[0] if len(t61) == 1 else ""
    check("C61", "pose reussie, puis un fichier du tiers au chemin de la temporaire (defaut injecte) : sortie 0, web.config au texte attendu",
          rc == 0 and "EFFECTUE : web.config modifie" in out and read(cfg) == new_raw, out[-500:])
    check("C61", "pose reussie, fichier du tiers au chemin de la temporaire : il est CONSERVE octet pour octet et la sortie le dit (contenu different de celui de cette execution)",
          lue61(tmp61b) == TIER and (NON_RETIRE_DIFF + tmp61b) in out and "fichier temporaire retire" not in out, out[-500:])

    d, cfg = setup("c61-pose-substituee-avant-relecture", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_tier_avant_relecture(d, "pose")))
    t61 = tmps61(bdir)
    tmp61c = t61[0] if len(t61) == 1 else ""
    check("C61", "temporaire de la pose substituee entre l ecriture et la relecture qui precede le remplacement (defaut injecte) : sortie 1 sans arret piege, AUCUN geste sur web.config (intact, pas de retour arriere), echec d ecriture annonce",
          rc == 1 and "ARRET INATTENDU" not in out and read(cfg) == raw and ARRET_POSE in out
          and "restauration de la sauvegarde" not in out, out[-600:])
    check("C61", "temporaire de la pose substituee avant la relecture : le fichier du tiers est conserve et la sortie le dit (contenu different)",
          lue61(tmp61c) == TIER and (NON_RETIRE_DIFF + tmp61c) in out, out[-500:])

    d, cfg = setup("c61-pose-substituee-avant-remplacement", raw)
    rc, out = run(module_args(d, raw, module_tier(d, "pose-avant")))
    check("C61", "FENETRE RESIDUELLE -- temporaire de la pose substituee apres la relecture de l outil, avant la lecture qu en fait le remplacement (defaut injecte) : les octets du tiers sont ecrits, la relecture les voit, la sauvegarde est remise ; sortie 1, web.config a l original",
          rc == 1 and read(cfg) == raw and RESTAURE in out
          and "ECHEC : le fichier ecrit ne correspond pas au texte valide" in out, out[-600:])

    d, cfg = setup("c61-pose-illisible-retrait", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_tier(d, "pose-illisible")))
    t61 = tmps61(bdir)
    tmp61e = t61[0] if len(t61) == 1 else ""
    check("C61", "remplacement qui echoue, temporaire de la pose tenue en exclusif -- illisible au retrait (defaut injecte) : sortie 1, web.config intact ; elle reste sur disque (contenu de cette execution) et la sortie dit « contenu non lisible apres les essais de lecture », jamais « toujours present apres le retrait »",
          rc == 1 and read(cfg) == raw and lue61(tmp61e) == new_raw
          and (NON_RETIRE_ILLISIBLE + tmp61e) in out and "(toujours present apres le retrait)" not in out, out[-600:])

    d, cfg = setup("c61-retour-substituee-avant-relecture", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_tier_avant_relecture(d, "retour")))
    t61 = tmps61(bdir)
    tmp61f = t61[0] if len(t61) == 1 else ""
    check("C61", "retour arriere : sa temporaire est substituee entre l ecriture et la relecture qui precede le remplacement (defaut injecte) : sortie 1 sans arret piege, AUCUN geste sur web.config (il reste au texte de la pose), echec de restauration annonce",
          rc == 1 and "ARRET INATTENDU" not in out and read(cfg) == new_raw and ARRET_RETOUR in out, out[-600:])
    check("C61", "retour arriere, temporaire substituee avant la relecture : le fichier du tiers est conserve et la sortie le dit (contenu different)",
          tmp61f.endswith(".rollback.tmp") and lue61(tmp61f) == TIER and (NON_RETIRE_DIFF + tmp61f) in out, out[-500:])

    d, cfg = setup("c61-retour-sauvegarde-substituee", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_tier(d, "retour-sauvegarde")))
    baks61 = [f for f in os.listdir(bdir) if f.endswith(".bak")]
    check("C61", "retour arriere : la sauvegarde est substituee avant d etre relue (defaut injecte) : sortie 1 sans arret piege, AUCUN geste sur web.config (il reste au texte de la pose), aucune temporaire de retour creee, le fichier de sauvegarde n est pas touche",
          rc == 1 and "ARRET INATTENDU" not in out and read(cfg) == new_raw and tmps61(bdir) == [] and ARRET_BAK in out
          and len(baks61) == 1 and open(os.path.join(bdir, baks61[0]), "rb").read() == TIER, out[-600:])

    d, cfg = setup("c61-retour-substituee-avant-remplacement", raw)
    rc, out = run(module_args(d, raw, module_tier(d, "retour-avant")))
    check("C61", "FENETRE RESIDUELLE -- retour arriere : sa temporaire est substituee apres la relecture de l outil, avant la lecture qu en fait le remplacement (defaut injecte) : les octets du tiers sont ecrits ; sortie 1 et la ligne d echec dit ce qui a ete lu (empreinte lue au lieu de celle de l original), jamais une cause vide",
          rc == 1 and read(cfg) == TIER and (CAUSE_RETOUR + " ;") in out, out[-600:])

    NDL_RETRAIT_LUE = "    $lu = Temp-Lue $p $script:TmpBytes\n    if ($lu -cne 'identiques') {\n"
    NDL_POSE_LUE = "    $lu = Temp-Lue $tmpPose $newBytes\n    if ($lu -cne 'identiques') { throw"
    NDL_RETOUR_LUE = "        $lu = Temp-Lue $tmpRetour $rbTmpBytes\n        if ($lu -cne 'identiques') { throw"
    NDL_RETOUR_BAK = "        if ((ShaBytes $rbTmpBytes) -cne $origSha) { throw"
    NDL_ILLISIBLE = "    try { $lu = Read-BytesAfterAttempt $p } catch { return 'illisible' }"
    NDL_CAUSE = "        if (-not $rbVu) {"

    m_retrait = mutant("retrait-sans-controle-contenu", NDL_RETRAIT_LUE, "    $lu = 'identiques'\n    if ($false) {\n")
    d, cfg = setup("m-retrait-sans-controle-contenu", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_tier(d, "pose-echec")), tool=m_retrait)
    t61 = tmps61(bdir)
    check("C61", "MUTANT retrait-sans-controle-contenu : tue (le fichier du tiers est retire par le menage : %d temporaire(s) restante(s))" % len(t61),
          read(cfg) == raw and not (len(t61) == 1 and lue61(t61[0]) == TIER and NON_RETIRE_DIFF in out), out[-400:])

    m_pose = mutant("pose-sans-controle-contenu", NDL_POSE_LUE, "    $lu = Temp-Lue $tmpPose $newBytes\n    if ($false) { throw")
    d, cfg = setup("m-pose-sans-controle-contenu", raw)
    rc, out = run(module_args(d, raw, module_tier_avant_relecture(d, "pose")), tool=m_pose)
    check("C61", "MUTANT pose-sans-controle-contenu : tue (la temporaire est relue mais son verdict n arrete plus : le remplacement est tente sur la temporaire substituee -- les octets du tiers sont ecrits, puis la sauvegarde remise -- au lieu d aucun geste)",
          "restauration de la sauvegarde" in out or RESTAURE in out, out[-400:])

    m_retour = mutant("retour-sans-controle-contenu", NDL_RETOUR_LUE, "        $lu = Temp-Lue $tmpRetour $rbTmpBytes\n        if ($false) { throw")
    d, cfg = setup("m-retour-sans-controle-contenu", raw)
    rc, out = run(module_args(d, raw, module_tier_avant_relecture(d, "retour")), tool=m_retour)
    check("C61", "MUTANT retour-sans-controle-contenu : tue (la temporaire du retour arriere est relue mais son verdict n arrete plus : les octets du tiers sont remis dans web.config au lieu d aucun geste)",
          read(cfg) == TIER and CAUSE_RETOUR in out, out[-400:])

    m_bak = mutant("retour-sauvegarde-non-relue", NDL_RETOUR_BAK, "        if ($false) { throw")
    d, cfg = setup("m-retour-sauvegarde-non-relue", raw)
    rc, out = run(module_args(d, raw, module_tier(d, "retour-sauvegarde")), tool=m_bak)
    check("C61", "MUTANT retour-sauvegarde-non-relue : tue (les octets du tiers, lus dans la sauvegarde substituee, sont remis dans web.config)",
          read(cfg) == TIER and CAUSE_RETOUR in out, out[-400:])

    m_ill = mutant("illisible-comme-identique", NDL_ILLISIBLE, "    try { $lu = Read-BytesAfterAttempt $p } catch { return 'identiques' }")
    d, cfg = setup("m-illisible-comme-identique", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_tier(d, "pose-illisible")), tool=m_ill)
    check("C61", "MUTANT illisible-comme-identique : tue (une temporaire illisible au retrait est traitee comme identique : la sortie ne dit plus « contenu non lisible » ; %d temporaire(s) restante(s))"
          % len(tmps61(bdir)), NON_RETIRE_ILLISIBLE not in out and read(cfg) == raw, out[-400:])

    # Les octets attendus ne servent qu au retrait d une temporaire que l execution laisse sur disque (son
    # remplacement echoue) : sans eux, l outil garderait sa propre temporaire en la disant d un autre
    # contenu. Deux temoins sur l outil non mute, puis les deux mutants sur les memes scenarios.
    d, cfg = setup("c61-pose-echec-temporaire-retiree", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_remplacement_echoue(d)))
    check("C61", "remplacement qui echoue (defaut injecte), aucune substitution : la temporaire de cette execution est retiree, sans ligne NON retire",
          rc == 1 and read(cfg) == raw and tmps61(bdir) == [] and NON_RETIRE not in out, out[-500:])
    d, cfg = setup("c61-retour-echec-temporaire-retiree", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_tier(d, "retour-echec")))
    check("C61", "retour arriere dont le remplacement echoue (defaut injecte) : echec de restauration annonce, web.config au texte de la pose, la temporaire du retour arriere de cette execution est retiree, sans ligne NON retire",
          rc == 1 and "ARRET INATTENDU" not in out and "RESTAURATION ECHOUEE : " in out and read(cfg) == new_raw
          and tmps61(bdir) == [] and NON_RETIRE not in out, out[-500:])

    m_octp = mutant("pose-bytes-non-notes", "    $script:TmpBytes = $newBytes\n", "    $script:TmpBytes = $null\n")
    d, cfg = setup("m-pose-bytes-non-notes", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_remplacement_echoue(d)), tool=m_octp)
    check("C61", "MUTANT pose-bytes-non-notes : tue (apres un remplacement qui echoue, l outil garde sa propre temporaire en la disant d un contenu different : %d temporaire(s) restante(s))" % len(tmps61(bdir)),
          rc == 1 and len(tmps61(bdir)) == 1 and NON_RETIRE_DIFF in out, out[-400:])

    m_octr = mutant("retour-bytes-non-notes", "        $script:TmpBytes = $rbTmpBytes\n", "        $script:TmpBytes = $null\n")
    d, cfg = setup("m-retour-bytes-non-notes", raw)
    bdir = os.path.join(d, "backup")
    rc, out = run(module_args(d, raw, module_tier(d, "retour-echec")), tool=m_octr)
    check("C61", "MUTANT retour-bytes-non-notes : tue (apres un remplacement du retour arriere qui echoue, l outil garde sa propre temporaire en la disant d un contenu different : %d temporaire(s) restante(s))" % len(tmps61(bdir)),
          rc == 1 and len(tmps61(bdir)) == 1 and NON_RETIRE_DIFF in out, out[-400:])

    m_cause = mutant("retour-echec-sans-cause", NDL_CAUSE, "        if ($false) {")
    d, cfg = setup("m-retour-echec-sans-cause", raw)
    rc, out = run(module_args(d, raw, module_tier(d, "retour-avant")), tool=m_cause)
    check("C61", "MUTANT retour-echec-sans-cause : tue (l echec du retour arriere s affiche sans dire ce qui a ete lu)",
          read(cfg) == TIER and CAUSE_RETOUR not in out, out[-400:])

    # ---------------- W2-122 : l essai a blanc dit ce que -Apply refuserait de ces arguments (C62).
    # Sept refus de -Apply ne dependent que des arguments (fenetre de pose, feu vert, dossier de
    # sauvegarde fourni, marqueur du banc, volume, arbre servi, nature du chemin) ; la fonction
    # Annonce-Gardes les relit sans rien creer et ecrit les motifs de ceux qui refuseraient. Chaque
    # scenario joue l essai a blanc PUIS -Apply avec les memes arguments : les motifs annonces sont ceux
    # du refus reel, la premiere garde annoncee est celle qui arrete -Apply, le dossier du scenario est
    # identique avant et apres l essai a blanc, et -Apply reussit quand rien n est annonce. Les attentes
    # sont construites par le banc. Une entree que l essai a blanc ne lit pas (horloge factice ou chemin
    # illisible) est dite non lue : -Apply s arrete dessus (sortie 1) s il allait jusqu a elle. Des
    # mutants otent une lecture, un motif, l ordre, un filet ou l absence de creation a l annonce :
    # chacun doit rougir une assertion de son scenario, l outil mute sortant encore 0 -- jamais par un
    # plantage. Le scenario d un autre volume demande une lettre de lecteur libre ; sans elle sur l hote,
    # il n est pas joue ni ses deux mutants, et le banc l ecrit.
    ANN_TETE = "function Annonce-Gardes {\n"
    ANN_MODE = "$mode = 'DRY-RUN (aucune ecriture)'\n"
    ANN_APPLY = "# ---------------------------------------------------------------- apply\n"
    ANN_FIN_GARDES = "if (-not $dirExisted) { $script:DirNew = $BackupDir }\n"
    sec_annonce = tool_txt[tool_txt.index(ANN_TETE):tool_txt.index(ANN_MODE)]
    sec_gardes = tool_txt[tool_txt.index(ANN_APPLY):tool_txt.index(ANN_FIN_GARDES)]
    n_gardes = len(re.findall(r"\bRefuse\b", sec_gardes))
    n_annonces = len(re.findall(r"\$refusA \+= ", sec_annonce))
    check("C62", "texte : la section apply porte %d refus avant le premier fichier de la pose, Annonce-Gardes en relit %d (attendu 7 et 7)"
          % (n_gardes, n_annonces), n_gardes == 7 and n_annonces == 7, "gardes %d / lectures %d" % (n_gardes, n_annonces))
    check("C62", "texte : Annonce-Gardes ne refuse pas et ne cree rien (ni Refuse, ni cmdlette qui ecrit, copie ou retire)",
          re.search(r"\bRefuse\b|\bNew-Item\b|\bSet-Content\b|\bAdd-Content\b|\bOut-File\b|\bRemove-Item\b|\bCopy-Item\b"
                    r"|\bMove-Item\b|\[System\.IO\.File\]::Write|\[System\.IO\.Directory\]::Create", sec_annonce) is None,
          sec_annonce[-400:])
    M_FEU = "-Apply exige -GreenLight (reference du feu vert nomme, ASCII imprimable sans espace)"
    M_SAUVEGARDE = "-Apply exige -BackupDir (dossier de sauvegarde hors de l arbre servi)"
    M_MARQUEUR = "-NowForTest est reserve au banc : la racine ne porte pas le marqueur .w277-bench-fixture (horloge reelle imposee)"
    M_ARBRE = "-BackupDir est dans l arbre servi"
    M_DOSSIER = "-BackupDir n est pas un dossier"
    for lit in (M_FEU, M_SAUVEGARDE, M_MARQUEUR, M_ARBRE, M_DOSSIER,
                "'hors de la fenetre de pose 00:00-05:00Z (horloge '", "'-BackupDir doit etre sur le volume du webroot ('"):
        check("C62", "texte : un motif de -Apply est porte tel quel par Annonce-Gardes -- deux occurrences dans l outil, "
              "la garde et l annonce (%s...)" % lit[1:41], tool_txt.count(lit) == 2, str(tool_txt.count(lit)) + " occurrence(s)")
    L_FEN, L_FEU, L_SAUVE, L_MARQ = ("  fenetre de pose       : ", "  feu vert              : ",
                                     "  dossier de sauvegarde : ", "  marqueur du banc      : ")
    ANN_ENTETE = ("ce que -Apply refuserait de ces arguments -- gardes de -Apply relues par cet essai a blanc, "
                  "dans l ordre ou -Apply les lit ; rien n a ete cree pour le savoir :")
    ANN_NON_ANNONCE = ("non annonce ici, ne se sait qu au moment de la pose : l horloge et le disque sont relus par -Apply ; "
                       "un fichier de la pose du meme horodatage deja pris ; web.config modifie depuis cet essai ; "
                       "un echec d ecriture (retour arriere alors tente et relu).")
    ANN_NON_VERIFIE = ("non verifie par l outil : la reference du feu vert -- il l ecrit dans sa sortie de -Apply "
                       "et dans la fiche de pose, sans la controler.")
    V_AUCUN = "=> -Apply ne refuserait sur aucune des gardes lues ici"
    V_REFUS = ("=> -Apply refuserait (sortie 2) sur %d garde(s), dans l ordre ou il les lit ; la premiere l arreterait, "
               "avant toute creation. Motifs tels que -Apply les ecrirait :")
    V_ARRET = "=> -Apply s arreterait en sortie 1 (ARRET INATTENDU), avant toute creation, sur une entree qu il ne lit pas : %s"
    FEU_LU = (" -- ASCII imprimable sans espace ; reference verifiee par personne "
              "(l outil l ecrit dans sa sortie de -Apply et dans la fiche de pose)")
    NON_LUE = "non lue par cet essai (-Apply s arrete avant, sur l horloge factice)"
    NON_LISIBLE = "non lisible par cet essai (%s)"

    def photo62(d):
        """Ce qu un passage a laisse dans le dossier d un scenario : ses repertoires et, par fichier, sa taille
        et son empreinte (chemins relatifs)."""
        etat = ([], {})
        for r, ds, fs in os.walk(d):
            for x in ds:
                etat[0].append(os.path.relpath(os.path.join(r, x), d))
            for f in fs:
                p = os.path.join(r, f)
                etat[1][os.path.relpath(p, d)] = (os.path.getsize(p), sha(open(p, "rb").read()))
        return etat

    def lire62(out):
        """De l annonce dans une sortie : ses lignes de statut, ses motifs, sa ligne de verdict."""
        ls = out.split("\n")
        return ([l.rstrip("\r") for l in ls if l.startswith((L_FEN, L_FEU, L_SAUVE, L_MARQ))],
                [m.rstrip("\r") for m in re.findall(r"^  REFUSERAIT \(2\) : (.*)$", out, re.M)],
                [l.rstrip("\r") for l in ls if l.startswith("=> -Apply ")])

    def sans_appli(a):
        """Les memes arguments, sans -Apply : l essai a blanc de la meme commande."""
        a = list(a)
        del a[a.index("-Apply")]
        return a

    def monter62(nom, kw, marker, fichier, outil=None):
        """Monte le scenario dans son dossier neuf et joue son essai a blanc."""
        d, cfg = setup("c62-" + nom, raw, marker=marker)
        if fichier:
            open(os.path.join(d, "backup", "pas-un-dossier"), "wb").write(b"bench\n")
            kw = {"backup": os.path.join(d, "backup", "pas-un-dossier")}
        kwa = kw(d) if callable(kw) else dict(kw)
        a = apply_args(d, raw, **kwa)
        avant = photo62(d)
        rc, out = run(sans_appli(a), tool=outil or TOOL)
        return {"d": d, "cfg": cfg, "a": a, "avant": avant, "rc": rc, "out": out,
                "clock": kwa.get("clock", "2026-12-16 02:00"), "green": kwa.get("green", "TEST-W277"),
                "backup": kwa.get("backup", os.path.join(d, "backup"))}

    def attendus62(s, marker):
        """Motifs annonces, lignes de statut et verdict attendus de l essai a blanc, construits par le banc --
        les gardes dans l ordre ou -Apply les lit : fenetre, feu vert, sauvegarde fournie, marqueur, puis
        volume, arbre servi, nature du chemin."""
        d, clock, green, backup = s["d"], s["clock"], s["green"], s["backup"]
        motifs, lignes = [], []
        if int(clock[11:13]) >= 5:
            motifs.append("hors de la fenetre de pose 00:00-05:00Z (horloge %sZ)" % clock)
            lignes.append(L_FEN + "hors de la fenetre 00:00-05:00Z (horloge %sZ, factice : -NowForTest)" % clock)
        else:
            lignes.append(L_FEN + "dans la fenetre 00:00-05:00Z (horloge %sZ, factice : -NowForTest)" % clock)
        if green is False:
            motifs.append(M_FEU)
            lignes.append(L_FEU + "absent de la commande")
        elif re.fullmatch(r"[\x21-\x7e]+", green):
            lignes.append(L_FEU + green + FEU_LU)
        else:
            motifs.append(M_FEU)
            lignes.append(L_FEU + green + " -- pas ASCII imprimable sans espace")
        m_chemin = None
        if backup is False:
            motifs.append(M_SAUVEGARDE)
            l_sauve = L_SAUVE + "absent de la commande"
        else:
            # L outil resout le webroot (Resolve-Path) avant d en tirer son volume : il ecrit le nom reel du
            # disque. Le banc en fait autant -- son propre chemin suit l orthographe du dossier de lancement,
            # dont la casse peut differer (mesure 01/01 : trois assertions rouges sous un lancement en chemin
            # relatif depuis un dossier epelle en minuscule). La garde de l outil compare les deux volumes sans
            # tenir compte de la casse (-ine) : la decision du banc aussi ; le texte attendu, lui, est exact.
            volume = os.path.splitdrive(backup)[0] + "\\"
            vol_racine = os.path.splitdrive(os.path.realpath(os.path.join(d, "root")))[0] + "\\"
            racine = os.path.join(d, "root")
            if volume.lower() != vol_racine.lower():
                m_chemin = "-BackupDir doit etre sur le volume du webroot (%s) : %s" % (vol_racine, volume)
                l_sauve = L_SAUVE + backup + " -- autre volume que le webroot (%s au lieu de %s)" % (volume, vol_racine)
            elif backup.rstrip("\\").lower() == racine.lower() or backup.lower().startswith(racine.lower() + "\\"):
                m_chemin = M_ARBRE
                l_sauve = L_SAUVE + backup + " -- dans l arbre servi"
            elif os.path.isfile(backup):
                m_chemin = M_DOSSIER
                l_sauve = L_SAUVE + backup + " -- present et n est pas un dossier"
            elif os.path.isdir(backup):
                l_sauve = L_SAUVE + backup + " -- dossier deja present, sur le volume du webroot, hors de l arbre servi"
            else:
                l_sauve = L_SAUVE + backup + (" -- absent a la lecture : -Apply tenterait de le creer "
                                              "(premiere creation de la pose ; un echec de creation est un arret 1)")
        if marker:
            l_marq = L_MARQ + "present a la racine : -Apply accepte l horloge factice"
        else:
            motifs.append(M_MARQUEUR)
            l_marq = L_MARQ + "absent de la racine, alors que -NowForTest est fourni"
        if m_chemin:
            motifs.append(m_chemin)
        return motifs, lignes + [l_sauve, l_marq], (V_AUCUN if not motifs else V_REFUS % len(motifs))

    def verifier62(nom, s, attendu, appli):
        """Tient l essai a blanc du scenario a ses attentes, puis -Apply a ce que l essai a blanc a annonce.
        appli : 'ok' (la pose reussit), 'refus' (sortie 2 sur le premier motif annonce, rien cree), 'arret'
        (sortie 1 avant toute creation), ou une fonction (sortie, texte) -> (conforme, ce qui a ete vu)."""
        motifs_att, lignes_att, verdict_att = attendu
        d, cfg, a, avant, rc, out = s["d"], s["cfg"], s["a"], s["avant"], s["rc"], s["out"]
        lignes, motifs, verdicts = lire62(out)
        apres = photo62(d)
        check("C62", "%s : essai a blanc sortie 0, web.config intact" % nom, rc == 0 and read(cfg) == raw, out[-400:])
        check("C62", "%s : essai a blanc ne cree rien (repertoires et fichiers du scenario identiques avant et apres)" % nom,
              apres == avant, "repertoires %s -> %s :: fichiers %s -> %s" % (sorted(avant[0]), sorted(apres[0]), sorted(avant[1]), sorted(apres[1])))
        check("C62", "%s : motifs annonces = attendus (%d)" % (nom, len(motifs_att)), motifs == motifs_att,
              str(motifs) + " :: " + out[-700:])
        check("C62", "%s : quatre lignes de statut" % nom, lignes == lignes_att, str(lignes) + " :: " + out[-900:])
        check("C62", "%s : ligne de verdict" % nom, verdicts == [verdict_att], str(verdicts) + " :: " + out[-700:])
        compte = (out.count(ANN_ENTETE), out.count(ANN_NON_ANNONCE), out.count(ANN_NON_VERIFIE))
        check("C62", "%s : en-tete et deux lignes de limite, une fois chacune, apres la fin DRY-RUN" % nom,
              compte == (1, 1, 1) and out.index("DRY-RUN : rien n a ete ecrit") < out.index(ANN_ENTETE),
              str(compte) + " :: " + out[-900:])
        rc2, out2 = run(a)
        reels = [m.rstrip("\r") for m in re.findall(r"^REFUSE \(2\) : (.*)$", out2, re.M)]
        if appli == "ok":
            check("C62", "%s : -Apply reussit (sortie 0, octets attendus), comme l essai a blanc l annoncait" % nom,
                  rc2 == 0 and read(cfg) == new_raw and "EFFECTUE : web.config modifie" in out2, out2[-600:])
        elif appli == "refus":
            check("C62", "%s : -Apply refuse (sortie 2) sur le premier motif annonce, un seul refus, rien cree" % nom,
                  rc2 == 2 and reels == motifs_att[:1] and read(cfg) == raw and photo62(d) == avant,
                  "refus reels %s :: attendu %s :: %s" % (reels, motifs_att[:1], out2[-500:]))
        elif appli == "arret":
            check("C62", "%s : -Apply s arrete (sortie 1, ARRET INATTENDU) avant toute creation, comme l essai a blanc l annoncait" % nom,
                  rc2 == 1 and "ARRET INATTENDU (1) : " in out2 and reels == [] and read(cfg) == raw and photo62(d) == avant, out2[-600:])
        else:
            conforme, vu = appli(rc2, out2)
            check("C62", "%s : -Apply fait ce que sa propre lecture de l horloge commande (%s)" % (nom, vu), conforme, out2[-500:])
        check("C62", "%s : pas de fuite du faux secret" % nom, SECRET not in out and SECRET not in out2)

    LETTRE = next((x for x in "ZYXWVUTSRQPONMLKJIHGFED" if not os.path.exists(x + ":\\")), "")
    SC62 = [
        ("tout-passe", {}, True, False, "ok"),
        ("sauvegarde-neuve", lambda d: {"backup": os.path.join(d, "backup", "neuf")}, True, False, "ok"),
        ("fenetre", {"clock": "2026-12-16 05:00"}, True, False, "refus"),
        ("feu-vert-absent", {"green": False}, True, False, "refus"),
        ("feu-vert-a-espace", {"green": "A B"}, True, False, "refus"),
        ("sauvegarde-absente", {"backup": False}, True, False, "refus"),
        ("marqueur-absent", {}, False, False, "refus"),
        ("dans-arbre-servi", lambda d: {"backup": os.path.join(d, "root", "tmp")}, True, False, "refus"),
        ("pas-un-dossier", None, True, True, "refus"),
        ("trois-failles", lambda d: {"clock": "2026-12-16 05:00", "green": False, "backup": os.path.join(d, "root", "tmp")},
         True, False, "refus"),
    ]
    if LETTRE:
        SC62.insert(7, ("autre-volume", lambda d: {"backup": LETTRE + ":\\w277-absent"}, True, False, "refus"))
    else:
        print("INFO C62 autre volume : aucune lettre de lecteur libre sur l hote -- le scenario et ses deux mutants ne sont pas joues")
    ATTENDU_62, SCENES_62, s_neuf = {}, {}, None
    for nom, kw, marker, fichier, appli in SC62:
        s = monter62(nom, kw, marker, fichier)
        ATTENDU_62[nom], SCENES_62[nom] = attendus62(s, marker), (kw, marker, fichier)
        verifier62(nom, s, ATTENDU_62[nom], appli)
        if nom == "sauvegarde-neuve":
            s_neuf = s
    neuf = os.path.join(s_neuf["d"], "backup", "neuf")
    check("C62", "sauvegarde-neuve : le dossier que l essai a blanc n a pas cree (photo identique, ci-dessus) l a ete par -Apply, qui y a mis les trois fichiers de la pose",
          os.path.isdir(neuf) and len(poses(neuf)) == 3, str(os.listdir(neuf)) if os.path.isdir(neuf) else "absent")

    # Horloge reelle : l essai a blanc et -Apply lis chacun l horloge a leur instant ; le banc attend de
    # chacun ce que sa propre lecture commande (le banc peut tourner a toute heure).
    s = monter62("horloge-reelle", {"clock": None}, True, False)
    m62 = re.search(r"^  fenetre de pose       : (dans la|hors de la) fenetre 00:00-05:00Z \(horloge (\d{4}-\d\d-\d\d \d\d:\d\d)Z, "
                    r"reelle : -Apply la relit au moment de la pose\)\r?$", s["out"], re.M)
    hors62 = bool(m62) and m62.group(1) == "hors de la"
    check("C62", "horloge-reelle : ligne de fenetre lue a l horloge reelle (%s), hors fenetre s il est 05:00Z ou plus"
          % (m62.group(2) + "Z" if m62 else "absente"),
          s["rc"] == 0 and m62 is not None and hors62 == (int(m62.group(2)[11:13]) >= 5), s["out"][-700:])

    def appli_reelle(rc2, out2, cfg=s["cfg"]):
        h2 = re.search(r"^horloge (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)Z \| ", out2, re.M)
        vu = re.findall(r"^REFUSE \(2\) : hors de la fenetre de pose 00:00-05:00Z \(horloge (\d{4}-\d\d-\d\d \d\d:\d\d)Z\)\r?$", out2, re.M)
        if vu:
            return int(vu[0][11:13]) >= 5 and rc2 == 2 and read(cfg) == raw, "refus hors fenetre a %sZ" % vu[0]
        return (rc2 == 0 and read(cfg) == new_raw and "EFFECTUE : web.config modifie" in out2 and (h2 is None or int(h2.group(1)[11:13]) < 5),
                "pose reussie, horloge d entree %s" % (h2.group(1) + "Z" if h2 else "illisible"))

    if m62:
        verifier62("horloge-reelle", s, (["hors de la fenetre de pose 00:00-05:00Z (horloge %sZ)" % m62.group(2)] if hors62 else [],
                                         [m62.group(0).rstrip("\r"), L_FEU + "TEST-W277" + FEU_LU,
                                          L_SAUVE + os.path.join(s["d"], "backup") + " -- dossier deja present, sur le volume du webroot, hors de l arbre servi",
                                          L_MARQ + "sans objet : pas de -NowForTest, -Apply lit l horloge reelle"],
                                         V_REFUS % 1 if hors62 else V_AUCUN), appli_reelle)

    # Entrees que l essai a blanc ne lit pas : dites non lues (sortie 0) ; -Apply s arrete (sortie 1) s il
    # allait jusqu a elles, et refuse (sortie 2) si une garde anterieure le retient.
    ILLISIBLE = NON_LISIBLE % "ArgumentException"
    s = monter62("horloge-illisible", {"clock": "pas-une-horloge"}, True, False)
    att_h = ([], [L_FEN + "non lue par cet essai", L_FEU + NON_LUE, L_SAUVE + NON_LUE, L_MARQ + NON_LUE],
             V_ARRET % "horloge factice -NowForTest (FormatException)")
    verifier62("horloge-illisible", s, att_h, "arret")
    ATTENDU_62["horloge-illisible"], SCENES_62["horloge-illisible"] = att_h, ({"clock": "pas-une-horloge"}, True, False)
    for nom, kw, vert, appli in (
            ("chemin-illisible", lambda d: {"backup": os.path.join(d, "backup", "a|b")},
             V_ARRET % "chemin -BackupDir (ArgumentException)", "arret"),
            ("chemin-illisible-apres-refus", lambda d: {"backup": os.path.join(d, "backup", "a|b"), "green": False}, V_REFUS % 1, "refus")):
        s = monter62(nom, kw, True, False)
        att = attendus62(s, True)
        att = (att[0], att[1][:2] + [L_SAUVE + ILLISIBLE] + att[1][3:], vert)
        verifier62(nom, s, att, appli)
        ATTENDU_62[nom], SCENES_62[nom] = att, (kw, True, False)

    def ecart62(nom, s):
        """Premier ecart de l essai a blanc mute aux attentes de son scenario ; '' s il n y en a aucun."""
        motifs_att, lignes_att, verdict_att = ATTENDU_62[nom]
        if s["rc"] != 0:
            return "sortie %d" % s["rc"]
        lignes, motifs, verdicts = lire62(s["out"])
        if motifs != motifs_att:
            return "%d motif(s) annonce(s) au lieu de %d" % (len(motifs), len(motifs_att))
        if lignes != lignes_att:
            return "lignes de statut : %d differentes sur %d" % (
                sum(1 for x, y in zip(lignes, lignes_att) if x != y) + abs(len(lignes) - len(lignes_att)), len(lignes_att))
        if verdicts != [verdict_att]:
            return "ligne de verdict differente"
        return ""

    ANN_MUT = [
        ("appel", "\n        Annonce-Gardes\n", "\n", "tout-passe",
         "l appel de l annonce est retire"),
        ("fenetre", "if ($nowA.Hour -ge 5) { $refusA += ", "if ($false) { $refusA += ", "fenetre",
         "la fenetre de pose n est plus lue"),
        ("feu-vert", "if ($feuKoA) { $refusA += ", "if ($false) { $refusA += ", "feu-vert-absent",
         "le feu vert n est plus lu"),
        ("sauvegarde", "if (-not $BackupDir) { $refusA += ", "if ($false) { $refusA += ", "sauvegarde-absente",
         "la presence de -BackupDir n est plus lue"),
        ("marqueur", "if (-not (Test-Path -LiteralPath $testMarkerA -PathType Leaf)) {", "if ($false) {", "marqueur-absent",
         "le marqueur du banc n est plus lu"),
        ("volume", "if (-not $bakVolA -or ($bakVolA -ine $rootVolA)) {", "if ($false) {", "autre-volume",
         "le volume du dossier de sauvegarde n est plus lu"),
        ("arbre", "if ($bakNoSlashA -eq $Root -or $bakNoSlashA.StartsWith($Root + '\\', [System.StringComparison]::OrdinalIgnoreCase)) {",
         "if ($false) {", "dans-arbre-servi", "l arbre servi n est plus lu"),
        ("dossier", "if ($existeA -and -not (Test-Path -LiteralPath $backupA -PathType Container)) {",
         "if ($false) {", "pas-un-dossier", "la nature du dossier de sauvegarde n est plus lue"),
        ("motif-fenetre", "$refusA += ('hors de la fenetre de pose 00:00-05:00Z (horloge ' + $nowA.ToString('yyyy-MM-dd HH:mm') + 'Z)')",
         "$refusA += ('hors de la fenetre de pose 00:00-05:00Z (horloge ' + $nowA.ToString('yyyy-MM-dd HH:mm:ss') + 'Z)')", "fenetre",
         "le motif annonce de la fenetre differe de celui de -Apply"),
        ("motif-feu-vert", "if ($feuKoA) { $refusA += '-Apply exige -GreenLight (reference du feu vert nomme, ASCII imprimable sans espace)'",
         "if ($feuKoA) { $refusA += '-Apply exige -GreenLight (mutant : autre texte)'", "feu-vert-absent",
         "le motif annonce du feu vert differe de celui de -Apply"),
        ("motif-volume", "$refusA += ('-BackupDir doit etre sur le volume du webroot (' + $rootVolA + ') : ' + $bakVolA)",
         "$refusA += ('-BackupDir doit etre sur le volume du webroot (' + $rootVolA + ') ; ' + $bakVolA)", "autre-volume",
         "le motif annonce du volume differe de celui de -Apply"),
        ("ordre", "foreach ($rA in @($refusA)) {", "foreach ($rA in @([array]::Reverse($refusA); $refusA)) {", "trois-failles",
         "les motifs sont annonces dans l ordre inverse de celui de -Apply"),
        ("compte", "'=> -Apply refuserait (sortie 2) sur ' + $refusA.Count + ' garde(s),",
         "'=> -Apply refuserait (sortie 2) sur ' + ($refusA.Count - 1) + ' garde(s),", "trois-failles",
         "le nombre de gardes annonce est faux"),
        ("horloge-factice", "    if ($NowForTest) {\n        $horlogeA = 'factice : -NowForTest'\n",
         "    if ($false) {\n        $horlogeA = 'factice : -NowForTest'\n", "fenetre",
         "l horloge factice n est plus lue : l annonce lit l horloge reelle"),
        ("arret-faux", "            $tA = [DateTime]::ParseExact(",
         "            $tA = $null\n            if ($null -eq $tA) { throw 'annonce-arret-faux' }\n            $tA = [DateTime]::ParseExact(",
         "tout-passe", "l annonce dit un arret 1 la ou -Apply reussit"),
        ("arret-chemin", "if ($refusA.Count -eq 0) { $arretA = 'chemin -BackupDir ('",
         "if ($true) { $arretA = 'chemin -BackupDir ('", "chemin-illisible-apres-refus",
         "l annonce dit un arret 1 la ou une garde anterieure refuse (sortie 2)"),
        ("filet-horloge", "} catch { $arretA = 'horloge factice -NowForTest ('",
         "} catch { throw; $arretA = 'horloge factice -NowForTest ('", "horloge-illisible",
         "l horloge factice illisible n est plus dite : l annonce passe par son filet"),
        ("filet-chemin", "catch { $typeA = $_.Exception.GetBaseException().GetType().Name }",
         "catch { throw; $typeA = $_.Exception.GetBaseException().GetType().Name }", "chemin-illisible",
         "le chemin illisible n est plus dit : l annonce passe par son filet"),
        ("creation", "                    $existeA = Test-Path -LiteralPath $backupA\n",
         "                    if (-not (Test-Path -LiteralPath $backupA)) { New-Item -ItemType Directory -Path $backupA | Out-Null }\n"
         "                    $existeA = Test-Path -LiteralPath $backupA\n", "sauvegarde-neuve",
         "l essai a blanc cree le dossier de sauvegarde"),
        ("ligne-fenetre", "$fenetreA = 'dans la fenetre 00:00-05:00Z' }",
         "$fenetreA = 'hors de la fenetre 00:00-05:00Z' }", "tout-passe",
         "la ligne de statut de la fenetre est fausse"),
        ("ligne-feu-vert", "        else { $feuA = $GreenLight + ' -- ASCII imprimable sans espace ; reference verifiee par personne",
         "        else { $feuA = $GreenLight + ' -- lue", "tout-passe",
         "la ligne de statut du feu vert est fausse"),
        ("ligne-dossier", "$dossierA = $backupA + ' -- dossier deja present, sur le volume du webroot, hors de l arbre servi'",
         "$dossierA = $backupA + ' -- lue'", "tout-passe",
         "la ligne de statut du dossier de sauvegarde est fausse"),
    ]
    if not LETTRE:
        ANN_MUT = [m for m in ANN_MUT if m[3] != "autre-volume"]
    for label, ndl, rep, nom, quoi in ANN_MUT:
        kw, marker, fichier = SCENES_62[nom]
        mp = mutant("annonce-" + label, ndl, rep)
        s = monter62("m-annonce-" + label, kw, marker, fichier, outil=mp)
        ecart = ecart62(nom, s)
        cree = label == "creation" and photo62(s["d"]) != s["avant"]
        check("C62", "MUTANT annonce-%s : tue (%s -- %s)" % (label, quoi, ecart or ("dossier cree par l essai a blanc" if cree else "AUCUN ECART")),
              s["rc"] == 0 and bool(ecart or cree), s["out"][-400:])

    # ---------------- environnement herite degrade (joue seulement s il se presente) :
    # Get-Acl ou Set-Acl introuvable => refus avant lecture, rien d ecrit.
    if ctx == "degrade":
        d, cfg = setup("c40-herite-degrade", raw)
        rc, out = run(base_args(d, raw), env=ENV_INHERITED)
        check("C40", "environnement herite degrade : dry-run refuse (exit 2)", rc == 2, out[-400:])
        check("C40", "environnement herite degrade : motif 'introuvable dans cette session'", "introuvable dans cette session" in out, out[-400:])
        check("C40", "environnement herite degrade : fichier intact", read(cfg) == raw)
        rc, out = run(apply_args(d, raw), env=ENV_INHERITED)
        check("C40", "environnement herite degrade : apply refuse (exit 2), aucune sauvegarde",
              rc == 2 and not any(f.startswith("web.config.") for f in os.listdir(os.path.join(d, "backup"))), out[-400:])
        m_nocheck = mutant("precheck", "if (-not (Get-Command -Name $cmd -ErrorAction SilentlyContinue)) {", "if ($false) {")
        d, cfg = setup("c40-herite-degrade-sans-garde", raw)
        rc, out = run(apply_args(d, raw), tool=m_nocheck, env=ENV_INHERITED)
        check("C40", "MUTANT precheck : tue (%d au lieu du refus 2, en environnement degrade)" % rc, rc != 2, out[-400:])
        check("C40", "MUTANT precheck : le fichier reste l original meme sans la garde", read(cfg) == raw)
        m_cmdlet = mutant("sha-cmdlet", "function Sha([string]$p) { ShaBytes ([System.IO.File]::ReadAllBytes($p)) }",
                          "function Sha([string]$p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLowerInvariant() }")
        d, cfg = setup("c40-herite-degrade-temoin", raw)
        rc, out = run(base_args(d, raw), tool=m_cmdlet, env=ENV_INHERITED)
        check("C40", "TEMOIN sha-cmdlet : une empreinte par Get-FileHash (instrument W2-76) echoue ici (sortie %d au lieu de 0)" % rc,
              rc != 0, out[-400:])
        n_op = sum(1 for c, _, ok, _ in results if c == "C40" and ok)
        print("INFO C40 environnement herite degrade : refus de l outil JOUE (%d assertions C40 au total)" % n_op)
    else:
        print("INFO C40 environnement herite %s : le refus en environnement degrade n a PAS ete joue ici" % ctx)

    # ---------------- mutants : le banc voit-il la garde absente ?
    # Tue = sortie differente du refus 2 qu attend le temoin de ce cas sur l outil NON mute (0, 1 ou un
    # plantage : le banc voit les trois) ; une sortie 2 venant d une AUTRE garde laisse le mutant
    # survivre. Le temoin fixe aussi le motif de refus de la garde visee (revue NanoClaw du 16/12, point 1).
    # La nature de la sortie est gardee et rendue en fin de banc (INFO MUTANTS) : un mutant tue par un
    # plantage ou par un arret piege prouve que le banc voit la garde absente, pas que la pose continue
    # sans elle (reserve po-2023 du 17/12).
    def sortie(rc, out):
        if rc == 0:
            return "sortie 0 : execution menee au bout"
        if rc == 1:
            if "ARRET INATTENDU" in out:
                return "sortie 1 : arret piege (ARRET INATTENDU)"
            if any(k in out for k in ("CategoryInfo", "FullyQualifiedErrorId", "ParserError")):
                return "sortie 1 : entree d erreur PowerShell non piegee"
            return "sortie 1 : autre arret annonce"
        return "sortie %d" % rc

    kinds = {}

    def a_sha(d, r):
        a = base_args(d, r); set_opt(a, "-ExpectedSha", "0" * 64); return a

    def a_taille(d, r):
        a = base_args(d, r); set_opt(a, "-ExpectedSize", str(len(r) + 1)); return a

    MUT = [
        ("fenetre", "if ($nowUtc.Hour -ge 5) { Refuse", "if ($false) { Refuse", "C8", raw, True,
         lambda d, r: apply_args(d, r, clock="2026-12-16 05:00")),
        ("sha", "if ($origSha -cne $ExpectedSha.ToLowerInvariant()) { Refuse", "if ($false) { Refuse", "C4", raw, True, a_sha),
        ("taille", "if ($oldBytes.Length -ne $ExpectedSize) { Refuse", "if ($false) { Refuse", "C23", raw, True, a_taille),
        ("oldvalue", "if ($curVal -cne $OldValue) { Refuse", "if ($false) { Refuse", "C5", raw, True,
         lambda d, r: base_args(d, r, oldval=OLD + " x")),
        ("backup-root", "if ($bakNoSlash -eq $Root -or $bakNoSlash.StartsWith($Root + '\\', [System.StringComparison]::OrdinalIgnoreCase)) { Refuse",
         "if ($false) { Refuse", "C10", raw, True,
         lambda d, r: apply_args(d, r, backup=os.path.join(d, "root", "tmp"))),
        ("greenlight", "if (-not $GreenLight -or $GreenLight -notmatch '^[\\x21-\\x7E]+$') { Refuse",
         "if ($false) { Refuse", "C18", raw, True,
         lambda d, r: apply_args(d, r, green=False)),
        ("nowfortest", "if ($NowForTest -and -not (Test-Path -LiteralPath $testMarker -PathType Leaf)) {", "if ($false) {", "C19", raw, False,
         lambda d, r: apply_args(d, r)),
        ("xml-shape", "if ($shapeErr) { Refuse $shapeErr 2 }", "if ($false) { Refuse $shapeErr 2 }", "C20", RAW_SQ, True, base_args),
        ("mixtes", NDL_FORMES, "if ($false) { Refuse", "C17", RAW_MIX, True, base_args),
        ("mixtes-egal", NDL_FORMES, REP_EGAL, "C41", RAW_CR1LF1, True, base_args),
        ("old-eq-new", "if ($OldValue -ceq $NewValue) { Refuse", "if ($false) { Refuse", "C7", raw, True,
         lambda d, r: base_args(d, r, newval=OLD)),
        ("name", "if ($n -cnotmatch '^[A-Za-z0-9!#$%*+.^_|~-]+$') { Refuse", "if ($false) { Refuse", "C27", raw27, True,
         lambda d, r: base_args(d, r, newval="deux", oldval="un", name="X Bad Name")),
        ("csp", "if ($v -notmatch '(^|;\\s*)default-src ') { Refuse", "if ($false) { Refuse", "C29", raw, True,
         lambda d, r: base_args(d, r, newval=NO_DEFAULT)),
        ("zone", "if ($chNodes.Count -ne 1) { Refuse", "if ($false) { Refuse", "C28", RAW_2ZONES, True, base_args),
        ("clear", "if ([regex]::IsMatch($after, '<clear\\b')) { Refuse", "if ($false) { Refuse", "C35", raw35, True, base_args),
    ]
    for label, ndl, rep, case, rawx, marker, argsf in MUT:
        mp = mutant(label, ndl, rep)
        d, cfg = setup("m-" + label, rawx, marker=marker)
        rc, out = run(argsf(d, rawx), tool=mp)
        kinds[label] = sortie(rc, out)
        check(case, "MUTANT %s : tue (sortie %d au lieu du refus 2)" % (label, rc), rc != 2, out[-300:])
        check(case, "MUTANT %s : le fichier est l original ou le resultat attendu, rien d autre" % label,
              read(cfg) in (rawx, new_raw, hsts_new, new30))

    npass = sum(1 for _, _, ok, _ in results if ok)
    n_mut_checks = sum(1 for _, n, _, _ in results if n.startswith("MUTANT") and ": tue (" in n)
    nmut = sum(1 for _, n, ok, _ in results if n.startswith("MUTANT") and ": tue (" in n and ok)
    n_c58 = 6 if reproduit else 0   # C58 : joues seulement si le temoin New-Item se reproduit sur l hote
    n_c59 = 10                     # C59 : defauts injectes seulement, joues sur tout hote Windows
    n_c60 = 4                      # C60 : libelles de la reussite retablies (refus x2, arret x2), defauts injectes seulement
    n_c62 = len(ANN_MUT)           # C62 : annonce de ce que -Apply refuserait (22 mutants au plus : lecture, motif, ordre, filet, absence de creation)
    n_c61 = 8                      # C61 : substitution d une temporaire ou de la sauvegarde (retrait, relecture avant remplacement x2, sauvegarde relue, illisible, octets attendus x2, cause de l echec), defauts injectes seulement
    nmut_total = len(MUT) + 8 + 12 + 10 + 14 + n_c58 + n_c59 + n_c60 + n_c61 + n_c62 + (1 if ctx == "degrade" else 0)   # 12 : reserve du 17/12 (C51 x4, C52 x5, C53 x3) ; 10 : pieds de sortie (C54) ; 14 : 4 = C55 (creation nommee x2, cas 1, cas 2, retrait verifie), 8 = C56 (arret, echec d ecriture, retour, dossier existant, parents x4), 2 = C57 (ordre de suivi x2) ; 6 = C58 (relecture, tentative, arret, parent pretendu, refus x2) ; 7 = C59 (note du non lisible, sa ligne, sa place parmi les presents, refus « rien n a ete ecrit », attribution, lignes de l arret, lignes du refus) ; 4 = C60 (refus x2, arret x2) ; 8 = C61 (retrait, relecture avant remplacement x2, sauvegarde relue, illisible, octets attendus x2, cause de l echec)
    assert n_mut_checks == nmut_total, "denominateur des mutants : %d tues-comptes pour %d attendus" % (n_mut_checks, nmut_total)
    groupes = {}
    for lab, k in kinds.items():
        groupes.setdefault(k, []).append(lab)
    for k, labs in sorted(groupes.items()):
        print("INFO MUTANTS %s : %d (%s)" % (k, len(labs), ", ".join(labs)))
    print("\nBANC: %d/%d assertions OK | %d cas | mutants tues %d/%d | environnement herite : %s"
          % (npass, len(results), len(cases), nmut, nmut_total, ctx))
    for case, name, ok, detail in results:
        if not ok:
            print("  FAIL %s %s :: %s" % (case, name, detail))
    print("\nBANC: dossier de travail conserve (le banc ne supprime rien) : %s" % os.path.realpath(BENCH))
    n_fichiers = n_octets = 0
    for r, _, fs in os.walk(BENCH):
        for f in fs:
            n_fichiers += 1
            n_octets += os.path.getsize(os.path.join(r, f))
    print("BANC: empreinte du passage : %d fichiers, %d octets, tous sous ce dossier" % (n_fichiers, n_octets))
    sys.exit(0 if npass == len(results) else 1)
