#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""web2 / W2-55 (#2471) -- garde cellule par cellule AVANT la publication de l'article 6.

Pour chaque cellule de l'entite 8EC968E1 (toutes les cellules non vides du registre),
compare trois etats :

  base      -- la valeur SERVIE (lecture seule sur la base de production) ;
  avant     -- le registre tel qu'il etait AVANT P24-100 (blob `c18dd522^`) ;
  registre  -- le registre actuel (blob HEAD).

La garde est satisfaite quand, sur chaque cellule que P24-100 a changee, la base vaut
ENCORE le registre d'avant (la seule difference base/registre est donc l'ecriture de
P24-100), et quand, sur les cellules que P24-100 n'a pas changees, la base vaut DEJA le
registre actuel. Une cellule qui s'ecarte de l'un ou de l'autre est signalee : ne pas poser.

Lecture seule PAR CONSTRUCTION : tout SQL passe par `select_seul`, qui refuse, avant
d'atteindre la base, tout lot qui n'est pas un SELECT seul. La chaine de connexion n'est
jamais imprimee. Aucune valeur n'est imprimee : longueurs, empreintes, ValueId.

usage: 2471-w255-garde.py <racine depot> <web.config servi> [--selftest]

Le chemin du web.config servi se donne en argument : ce fichier ne porte rien de propre
a un siege.
"""
import collections
import csv
import hashlib
import importlib.util
import io
import pathlib
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
ARGS = sys.argv[1:]
SELFTEST = "--selftest" in ARGS
POSITIONNELS = [a for a in ARGS if not a.startswith("--")]
if len(POSITIONNELS) != (0 if SELFTEST else 2):
    raise SystemExit("usage: 2471-w255-garde.py <racine depot> <web.config servi> [--selftest]")
ROOT = pathlib.Path(POSITIONNELS[0]) if POSITIONNELS else pathlib.Path(".")
CONFIG = pathlib.Path(POSITIONNELS[1]) if len(POSITIONNELS) > 1 else None
REG_REL = "docs/dnn-localization/eav-content.csv"
AVANT = "c18dd522^"
GUID6 = "8EC968E1-8B0C-47CC-9B9C-FC2892CA6BEF"
LANGS = ["fr", "en", "ru", "pt", "es", "ar", "fa", "zh"]
NUL = object()
MOTS_ECRITURE = re.compile(
    r"\b(INSERT|UPDATE|DELETE|MERGE|DROP|ALTER|CREATE|TRUNCATE|EXEC|EXECUTE|INTO|"
    r"GRANT|REVOKE|DENY|BACKUP|RESTORE|REINDEX)\b|\b(XP|SP)_", re.I)


# ------------------------------------------------------------------ lecture seule

def select_seul(run_query, sql):
    """N'accepte qu'un lot de lecture : NOCOUNT, puis UN SEUL SELECT (ou WITH).

    C'est par construction que ce script ne peut pas ecrire : le refus est pris AVANT
    que le lot n'atteigne la base. Les mots cles d'ecriture sont cherches HORS
    litteraux : un mot dans une chaine SQL (`N'UPDATE'`) n'est pas un mot d'ecriture.
    """
    hors = re.sub(r"N?'(?:[^']|'')*'", "''", sql)
    lots = [s.strip() for s in hors.split(";") if s.strip()]
    if lots and re.sub(r"\s+", " ", lots[0]).upper() == "SET NOCOUNT ON":
        lots = lots[1:]
    if len(lots) != 1 or not re.match(r"(?is)^\(*\s*(SELECT|WITH)\b", lots[0]):
        raise SystemExit("REFUS: le lot n'est pas un SELECT seul")
    if MOTS_ECRITURE.search(lots[0]):
        raise SystemExit("REFUS: mot d'ecriture dans un lot de lecture")
    return run_query(sql)


def blob(ref):
    p = subprocess.run(["git", "-C", str(ROOT), "show", f"{ref}:{REG_REL}"], capture_output=True)
    if p.returncode != 0:
        raise SystemExit(f"git show {ref} a echoue (exit {p.returncode})")
    return p.stdout


def lire(raw):
    with io.StringIO(raw.decode("utf-8-sig"), newline="") as f:
        rows = list(csv.DictReader(f))
    cells = {}
    for r in rows:
        g = r["entity_guid"].upper()
        for lang in LANGS:
            if r.get(lang):
                cells[(g, r["field"], lang)] = r[lang]
    return rows, cells


# ------------------------------------------------------------------ jugement

def juge(base, avant, registre):
    """Verdict d'une cellule. base : str, None (absente) ou NUL (valeur NULL)."""
    if base is NUL:
        return "NULL_BASE"
    if base is None:
        return "ABSENT_BASE"
    if registre is None:
        return "HORS_REGISTRE"
    if base == registre:
        return "IDENTIQUE"
    if avant != registre and base == avant:
        return "GARDE_OK"
    return "HORS_GARDE"


def verdict_global(comptes, n_changees, n_total):
    """(verdict, ok) a partir des comptes de verdicts.

    Chaque cellule porte UN verdict : un total de verdicts different du nombre de
    cellules est un instrument incoherent, jamais un OK.
    """
    if sum(comptes.values()) != n_total:
        return (f"GARDE EN ECHEC -- instrument incoherent : {sum(comptes.values())} verdict(s) "
                f"pour {n_total} cellule(s)", False)
    if comptes["GARDE_OK"] == n_changees and comptes["IDENTIQUE"] == n_total - n_changees:
        return (f"GARDE OK -- la base vaut le registre d'avant sur les {n_changees} cellule(s) "
                f"changee(s) par P24-100, et le registre actuel sur les {n_total - n_changees} autres",
                True)
    if comptes["IDENTIQUE"] == n_total:
        return (f"DEJA POSEE -- les {n_total} cellule(s) valent le registre actuel", True)
    return (f"GARDE EN ECHEC -- ne pas poser ({dict(comptes)})", False)


def norm(s):
    return s.replace("\r\n", "\n").strip() if isinstance(s, str) else s


def sha8(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:8] if isinstance(s, str) else "--------"


def extrait(s, i, largeur=40):
    d = max(0, i - largeur)
    return s[d:i + largeur].replace("\r", "\\r").replace("\n", "\\n")


def premier_ecart(a, b):
    n = min(len(a), len(b))
    for i in range(n):
        if a[i] != b[i]:
            return i
    return n if len(a) != len(b) else -1


# ------------------------------------------------------------------ auto-test

def selftest():
    ok = 0
    total = 0

    def attendu(nom, cond):
        nonlocal ok, total
        total += 1
        ok += int(bool(cond))
        print(("  OK    " if cond else "  ECHEC ") + nom)

    appels = []

    def faux_run(sql):
        appels.append(sql)
        return [{"x": 1}]

    for nom, sql, doit_passer in (
        ("SELECT seul : accepte", "SET NOCOUNT ON;\nSELECT 1 AS x", True),
        ("mot d'ecriture DANS un litteral : accepte", "SET NOCOUNT ON; SELECT N'UPDATE' AS mot", True),
        ("UPDATE : refuse", "SET NOCOUNT ON;\nUPDATE TsDynDataValue SET [Value] = N'x'", False),
        ("DELETE : refuse", "DELETE FROM TsDynDataEntity", False),
        ("INSERT : refuse", "INSERT INTO TsDynDataValue (EntityId) VALUES (1)", False),
        ("SELECT INTO : refuse", "SELECT * INTO t2 FROM t", False),
        ("deux instructions : refuse", "SELECT 1 AS x; DROP TABLE t", False),
        ("CTE + UPDATE : refuse", "WITH c AS (SELECT 1 AS a) UPDATE t SET a = 1", False),
        ("EXEC : refuse", "EXEC sp_who", False),
        ("TRUNCATE : refuse", "TRUNCATE TABLE t", False),
        ("MERGE : refuse", "MERGE INTO t USING s ON t.a = s.a WHEN MATCHED THEN UPDATE SET a = 1", False),
        ("DROP : refuse", "DROP TABLE t", False),
    ):
        avant_appels = len(appels)
        try:
            select_seul(faux_run, sql)
        except SystemExit:
            obtenu = False
        else:
            obtenu = True
        if obtenu != doit_passer:
            attendu(nom, False)
        else:
            attendu(nom, len(appels) == avant_appels or doit_passer)

    A, N, X = "<p>avant</p>", "<p>nouveau</p>", "<p>autre</p>"
    attendu("base = avant, registre change : GARDE_OK", juge(A, A, N) == "GARDE_OK")
    attendu("base = registre actuel : IDENTIQUE", juge(N, A, N) == "IDENTIQUE")
    attendu("base = autre chose : HORS_GARDE", juge(X, A, N) == "HORS_GARDE")
    attendu("base absente : ABSENT_BASE", juge(None, A, N) == "ABSENT_BASE")
    attendu("base NULL : NULL_BASE", juge(NUL, A, N) == "NULL_BASE")
    attendu("registre sans la cellule : HORS_REGISTRE", juge(A, A, None) == "HORS_REGISTRE")
    attendu("cellule non changee, base = registre : IDENTIQUE", juge(A, A, A) == "IDENTIQUE")
    attendu("cellule non changee, base differente : HORS_GARDE", juge(X, A, A) == "HORS_GARDE")
    attendu("ecart de retours a la ligne seulement : HORS_GARDE (pas de tolerance silencieuse)",
            juge("<p>a\r\nb</p>", "<p>a\nb</p>", N) == "HORS_GARDE")

    c = collections.Counter({"GARDE_OK": 16, "IDENTIQUE": 11})
    attendu("16 GARDE_OK + 11 IDENTIQUE : GARDE OK", verdict_global(c, 16, 27)[1])
    c = collections.Counter({"GARDE_OK": 15, "IDENTIQUE": 11, "HORS_GARDE": 1})
    attendu("un HORS_GARDE : ECHEC", not verdict_global(c, 16, 27)[1])
    c = collections.Counter({"GARDE_OK": 16, "IDENTIQUE": 10, "ABSENT_BASE": 1})
    attendu("un ABSENT_BASE : ECHEC", not verdict_global(c, 16, 27)[1])
    c = collections.Counter({"GARDE_OK": 15, "IDENTIQUE": 12})
    attendu("une cellule changee deja au registre actuel : ECHEC (etat mixte)",
            not verdict_global(c, 16, 27)[1])
    c = collections.Counter({"IDENTIQUE": 27})
    v, okv = verdict_global(c, 16, 27)
    attendu("27 IDENTIQUE : DEJA POSEE", okv and v.startswith("DEJA POSEE"))
    c = collections.Counter({"GARDE_OK": 15, "IDENTIQUE": 11, "NULL_BASE": 1})
    attendu("un NULL_BASE : ECHEC", not verdict_global(c, 16, 27)[1])
    c = collections.Counter({"GARDE_OK": 16, "IDENTIQUE": 11, "NULL_BASE": 1})
    attendu("28 verdicts pour 27 cellules : ECHEC (instrument incoherent)", not verdict_global(c, 16, 27)[1])
    c = collections.Counter({"GARDE_OK": 16, "IDENTIQUE": 11})
    attendu("16 GARDE_OK + 11 IDENTIQUE : GARDE OK (controle apres ajout de la garde de total)",
            verdict_global(c, 16, 27)[1])

    print(f"SELFTEST: {ok}/{total} OK")
    return 0 if ok == total else 1


# ------------------------------------------------------------------ course

def main():
    if SELFTEST:
        return selftest()

    rows_now, now = lire(blob("HEAD"))
    _, avant = lire(blob(AVANT))
    changees = {k for k in set(avant) | set(now) if avant.get(k) != now.get(k)}

    spec = importlib.util.spec_from_file_location("exp", ROOT / "tools" / "458-eav-content-export.py")
    EXP = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(EXP)
    conn_str = EXP.read_connection_string(CONFIG)

    def q(sql):
        return select_seul(lambda s: EXP.run_query(conn_str, s), sql)

    lignes = q(f"""
SET NOCOUNT ON;
SELECT e.AppId AS app, CONVERT(nvarchar(64), e.EntityGuid) AS g, a.StaticName AS field,
       vd.DimensionId AS dim, v.ValueId AS vid, CONVERT(nvarchar(max), v.Value) AS val
FROM TsDynDataEntity e
JOIN TsDynDataValue v ON v.EntityId = e.EntityId
JOIN TsDynDataAttribute a ON a.AttributeId = v.AttributeId AND a.TransDeletedId IS NULL
LEFT JOIN TsDynDataValueDimension vd ON vd.ValueId = v.ValueId
WHERE e.TransDeletedId IS NULL
  AND CONVERT(nvarchar(64), e.EntityGuid) = '{GUID6}';
""")
    dims = q("""
SET NOCOUNT ON;
SELECT DimensionId AS id, ExternalKey AS ext FROM TsDynDataDimension WHERE Active = 1;
""")
    ext_to_lang = {v: k for k, v in EXP.DIM_EXTERNAL_KEY.items()}
    lang_by_dim = {int(r["id"]): ext_to_lang.get(r["ext"]) for r in dims}

    base = collections.defaultdict(list)
    for r in lignes:
        d = r["dim"]
        lang = "fr" if d in (None, "") else lang_by_dim.get(int(d))
        val = r["val"]
        base[(str(r["g"]).upper(), r["field"], lang)].append(
            (int(r["vid"]), NUL if val is None else str(val)))

    cellules = sorted(k for k in now if k[0] == GUID6)
    print(f"cellules de l'entite au registre: {len(cellules)} | dont changees par P24-100: "
          f"{len([k for k in cellules if k in changees])}")
    comptes = collections.Counter()
    for k in cellules:
        g, champ, lang = k
        registre = now.get(k)
        avant_v = avant.get(k)
        lus = sorted(base.get(k, []))
        if not lus:
            verdict = "ABSENT_BASE"
            vid = None
            base_v = None
        else:
            vid, base_v = lus[-1]
            verdict = juge(base_v, avant_v, registre)
        comptes[verdict] += 1
        nature = "changee" if k in changees else "inchangee"
        marque = "[MULTI]" if len(lus) > 1 else "       "
        print(f"{marque}[{verdict}] {g[:8]} {champ} [{lang}] {nature} "
              f"base={len(base_v) if isinstance(base_v, str) else '-'}{'c' if isinstance(base_v, str) else ''}"
              f":{sha8(base_v) if isinstance(base_v, str) else '--------'} "
              f"avant={len(avant_v) if avant_v else 0}c:{sha8(avant_v) if avant_v else '--------'} "
              f"registre={len(registre) if registre else 0}c:{sha8(registre) if registre else '--------'} "
              f"vid={vid}")
        if verdict in ("HORS_GARDE",):
            a = base_v if isinstance(base_v, str) else ""
            b = registre or ""
            i = premier_ecart(a, b)
            print(f"        premier ecart a {i} | ecart_retours_ligne_seuls="
                  f"{norm(a) == norm(b)}")
            print(f"        base    : {extrait(a, i)!r}")
            print(f"        registre: {extrait(b, i)!r}")

    n_changees = len([k for k in cellules if k in changees])
    verdict, ok = verdict_global(comptes, n_changees, len(cellules))
    print(f"\nRESUME: {dict(comptes)} | cellules examinees: {len(cellules)} "
          f"| changees par P24-100: {n_changees}")
    print("VERDICT:", verdict)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
