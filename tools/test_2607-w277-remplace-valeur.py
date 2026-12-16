#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banc de docs/dnn/2607-w277-remplace-valeur.ps1 (W2-77, #2607) : fichiers web.config SYNTHETIQUES.

Chaque cas verifie le code de sortie, l'etat des octets et l'absence de fuite du faux secret. Les
mutants verifient que le banc VOIT l'absence d'une garde (un banc qui reussit aussi sans la garde
est inerte). Le resultat attendu est construit par le banc, pas par l'outil.

Rien ici ne lit ni n'ecrit un webroot reel : le banc construit ses racines sous .tmp/w277-bench
(ignore par git) et lance l'outil par powershell.exe -- Windows PowerShell 5.1, l'interprete du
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
BENCH = os.path.join(ROOT, ".tmp", "w277-bench")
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
    if os.path.isdir(d):
        shutil.rmtree(d)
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


tool_txt = open(TOOL, encoding="utf-8").read()


def mutant(name, needle, repl):
    """Une copie de l'outil ou UNE garde est retiree ; la cible doit exister exactement une fois."""
    n = tool_txt.count(needle)
    assert n == 1, "cible du mutant %s : %d occurrence(s)" % (name, n)
    p = os.path.join(BENCH, "mut-%s.ps1" % name)
    open(p, "w", encoding="utf-8", newline="").write(tool_txt.replace(needle, repl))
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
    if os.path.isdir(BENCH):
        shutil.rmtree(BENCH)
    os.makedirs(BENCH)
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
    text = raw[3:].decode("utf-8")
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
        ("mixtes", "elseif ($crN -ne 0 -and $lfN -ne 0) { Refuse", "elseif ($false) { Refuse", "C17", RAW_MIX, True, base_args),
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
        check(case, "MUTANT %s : tue (sortie %d au lieu du refus 2)" % (label, rc), rc != 2, out[-300:])
        check(case, "MUTANT %s : le fichier est l original ou le resultat attendu, rien d autre" % label,
              read(cfg) in (rawx, new_raw, hsts_new, new30))

    npass = sum(1 for _, _, ok, _ in results if ok)
    nmut = sum(1 for c, n, ok, _ in results if n.startswith("MUTANT") and ": tue (" in n and ok)
    nmut_total = len(MUT) + (1 if ctx == "degrade" else 0)
    print("\nBANC: %d/%d assertions OK | %d cas | mutants tues %d/%d | environnement herite : %s"
          % (npass, len(results), len(cases), nmut, nmut_total, ctx))
    for case, name, ok, detail in results:
        if not ok:
            print("  FAIL %s %s :: %s" % (case, name, detail))
    sys.exit(0 if npass == len(results) else 1)
