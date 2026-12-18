#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Controle W2-77 (#2607, reserve po-2023 du 18/12 20:24Z) : niveau non lisible apres une creation interrompue.

Joue TROIS variantes a defaut injecte d un outil donne -- l outil du depot par defaut, ou une version
anterieure -- et imprime la sortie de chacune, ligne par ligne. Temoin de la dixieme revision de la
fiche docs/dnn/2607-w277-remplace-valeur-2026-12-16.md. Sur l outil d avant la correction (69e5eb74),
un niveau qui ne se lit pas est imprime comme un parent « cree par cette execution et conserve », le
texte de l avertissement a la place du chemin, puis un second parent au chemin vide ; sur l outil
corrige, chaque niveau a sa ligne propre, qui dit ce que les lectures etablissent.

    python -I tools/2607-w277-controle-niveau-illisible.py [outil.ps1]

Defauts injectes, par remplacement de texte sur une COPIE de l outil joue (l outil passe en argument
n est jamais modifie) : la creation du dossier de sauvegarde s arrete au parent de la cible ; la
relecture d un niveau nomme « profond » jette (acces refuse) ; dans la troisieme variante un jet suit
la creation, d ou un arret piege. Aucune cause naturelle ne rend un niveau illisible juste apres sa
creation : ce temoin tient la SORTIE de l outil devant ce cas, pas l occurrence de la panne.

Independant du banc et de l outil : ni l un ni l autre ne sont importes ; la fixture, les arguments et
les defauts sont ecrits ici. Fixture synthetique (faux secret factice) sous
<racine du checkout>/.tmp/w277-ctrl-<horodatage>-<pid>/, un dossier neuf par passage, jamais supprime.
Rien n est lu ni ecrit sur un webroot reel. Windows seulement (Windows PowerShell 5.1). Sortie 0 quand
les trois variantes ont ete jouees : un temoin affiche, il ne juge pas ; sortie 2 sinon.
"""
import datetime
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
POWERSHELL = shutil.which("powershell.exe") or "powershell.exe"
OUTIL = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "dnn", "2607-w277-remplace-valeur.ps1")
MODULE = os.path.join(ROOT, "docs", "dnn", "2398-acl-preserve.ps1")
BANC = os.path.join(ROOT, ".tmp", "w277-ctrl-" + datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + str(os.getpid()))
MARQUEUR = ".w277-bench-fixture"
ENTREE = "Content-Security-Policy-Report-Only"
ANCIENNE = ("script-src 'self' https://www.googletagmanager.com 'unsafe-inline'; "
            "connect-src 'self' https://region1.google-analytics.com; "
            "frame-src 'self' https://d426a943.sibforms.com; default-src 'self'; base-uri 'self'")
NOUVELLE = ("script-src 'self' https://www.googletagmanager.com 'unsafe-inline'; "
            "connect-src 'self' https://region1.google-analytics.com https://www.googletagmanager.com; "
            "frame-src 'self' https://d426a943.sibforms.com https://www.facebook.com; default-src 'self'; base-uri 'self'")

# Cibles du remplacement : communes a l outil d avant et a l outil corrige.
NDL_CREATION = "    New-Item -ItemType Directory -Path $BackupDir | Out-Null\n"
NDL_RELECTURE = "try { $lu = [bool](Test-Path -LiteralPath $n -PathType Container)"
CREATION_ARRETEE = "    New-Item -ItemType Directory -Path (Split-Path -Parent $bakNoSlash) | Out-Null\n"
JET_APRES_CREATION = "    throw (New-Object System.IO.IOException ('creation interrompue (defaut injecte)'))\n"
RELECTURE_JET = ("try { if ($n -like '*\\profond') { throw (New-Object System.UnauthorizedAccessException "
                 "('acces refuse (defaut injecte)')) }; $lu = [bool](Test-Path -LiteralPath $n -PathType Container)")

# (nom, niveaux de la cible sous la fixture, remplacements)
VARIANTES = (
    ("refus -- un niveau apparu, non lisible",
     ("profond", "sauvegardes"), [(NDL_CREATION, CREATION_ARRETEE), (NDL_RELECTURE, RELECTURE_JET)]),
    ("refus -- deux niveaux apparus, le second non lisible",
     ("a", "profond", "sauvegardes"), [(NDL_CREATION, CREATION_ARRETEE), (NDL_RELECTURE, RELECTURE_JET)]),
    ("arret piege -- deux niveaux apparus, le second non lisible",
     ("a", "profond", "sauvegardes"), [(NDL_CREATION, CREATION_ARRETEE + JET_APRES_CREATION), (NDL_RELECTURE, RELECTURE_JET)]),
)


def fixture():
    """web.config synthetique : BOM UTF-8, CRLF, faux secret factice, une entree Report-Only."""
    lignes = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<configuration>',
        '  <connectionStrings>',
        '    <add name="SiteSqlServer" connectionString="Data Source=FAKE-SECRET-MARKER;Initial Catalog=FAKE" />',
        '  </connectionStrings>',
        '  <system.webServer>',
        '    <httpProtocol>',
        '      <customHeaders>',
        '        <add name="X-Content-Type-Options" value="nosniff" />',
        '        <add name="%s" value="%s" />' % (ENTREE, ANCIENNE),
        '      </customHeaders>',
        '    </httpProtocol>',
        '  </system.webServer>',
        '</configuration>',
        '',
    ]
    return b"\xef\xbb\xbf" + "\r\n".join(lignes).encode("utf-8")


def principal():
    if os.name != "nt":
        print("CONTROLE: non joue -- Windows seulement (Windows PowerShell 5.1)")
        return 2
    if not os.path.isfile(OUTIL) or not os.path.isfile(MODULE):
        print("CONTROLE: outil ou module de descripteur introuvable :: %s | %s" % (OUTIL, MODULE))
        return 2
    texte = open(OUTIL, encoding="utf-8").read()
    for ndl in (NDL_CREATION, NDL_RELECTURE):
        if texte.count(ndl) != 1:
            print("CONTROLE: cible %r : %d occurrence(s) dans l outil joue, une attendue -- version inconnue de l outil" % (ndl[:60], texte.count(ndl)))
            return 2
    print("CONTROLE: outil joue : %s" % os.path.abspath(OUTIL))
    print("CONTROLE: empreinte sha256 de ses octets sur disque : %s" % hashlib.sha256(open(OUTIL, "rb").read()).hexdigest())
    print("CONTROLE: dossier de travail a creer (chemin resolu) : %s" % os.path.realpath(BANC))
    try:
        os.makedirs(BANC)
    except FileExistsError:
        print("CONTROLE: dossier de travail deja present, refuse (le controle ne supprime rien) : %s" % BANC)
        return 2
    vide = os.path.join(BANC, "modules-vide")
    os.makedirs(vide)
    env = dict(os.environ)
    env["PSModulePath"] = vide
    brut = fixture()
    for i, (nom, niveaux, remplacements) in enumerate(VARIANTES, 1):
        variante = texte
        for ndl, remplacement in remplacements:
            assert variante.count(ndl) == 1, (nom, ndl[:40], variante.count(ndl))
            variante = variante.replace(ndl, remplacement)
        d = os.path.join(BANC, "v%d" % i)
        os.makedirs(os.path.join(d, "root", "bin"))
        open(os.path.join(d, "root", "bin", "DotNetNuke.dll"), "wb").write(b"")
        open(os.path.join(d, "root", MARQUEUR), "wb").write(b"controle\n")
        cfg = os.path.join(d, "root", "web.config")
        open(cfg, "wb").write(brut)
        cible = os.path.join(d, *niveaux)
        copie = os.path.join(BANC, "v%d.ps1" % i)
        open(copie, "w", encoding="utf-8", newline="").write(variante)
        args = [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", copie,
                "-Root", os.path.join(d, "root"), "-ExpectedSha", hashlib.sha256(brut).hexdigest(),
                "-ExpectedSize", str(len(brut)), "-Name", ENTREE,
                "-OldValue", ANCIENNE, "-NewValue", NOUVELLE, "-AclModule", MODULE,
                "-BackupDir", cible, "-GreenLight", "TEST-W277", "-Apply", "-NowForTest", "2026-12-16 02:00"]
        p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120,
                           creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0), env=env)
        out = p.stdout.decode("utf-8", errors="replace")
        exclus = (d, os.path.join(d, "root"), os.path.join(d, "root", "bin"))
        presents = sorted(os.path.relpath(r, d) for r, _, _ in os.walk(d) if r not in exclus)
        print("=" * 96)
        print("VARIANTE %s" % nom)
        print("sortie : %d | fichier de la fixture intact : %s | dossiers apparus sous la fixture : %s" % (
            p.returncode, open(cfg, "rb").read() == brut, presents))
        for ligne in out.splitlines():
            print("   | " + ligne.replace(d, "<fixture>").replace(copie, "<variante>").replace(MODULE, "<module>"))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
