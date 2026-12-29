#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batterie de mutants du jumeau `tools/2654-rewrap-mindmap-wrappers.py` — std-lib, hors ligne.

    python -I tools/2652-p24-153-mutants-jumeau.py [<banc> <jumeau>] [--only N,...]

POURQUOI CE FICHIER EXISTE. Le grain P24-153 (#2652) dit « douze mutants du jumeau, tous
tués, le tueur nommé ». Tant que les mutations vivaient dans un scratch hors dépôt, un
relecteur ne pouvait pas les rejouer (contre-revue web2 sur #2796). Les voici, une ligne
chacune : chaîne remplacée → chaîne de remplacement.

  M1  la description n'est jamais lue (vide)
  M2  la locale n'est jamais lue (vide)
  M3  pas d'aveugle si la description manque
  M4  pas d'aveugle si la locale manque
  M5  la description est posée AVANT le titre
  M6  la description n'est lue que sur les pages qui inlinent
  M7  la locale vient d'une table dans l'outil, pas de la page
  M8  la description lue est celle de la locale
  M9  la locale n'est lue que sur les pages qui inlinent
  M10 locale et description interverties dans les valeurs posées
  M11 l'aveugle ne dit rien : code 0 sans message BLIND
  M12 les deux gardes sont échangées ([LOCALE] ↔ [DESCRIPTION]) — le mutant de la contre-revue.
      Il a SURVÉCU au banc de la première poussée (15/15, 9/9) : tous les gabarits que le
      banc jouait portaient les deux jetons, où l'échange ne change rien de visible. Le banc
      a depuis un troisième arbre synthétique, au gabarit à un seul jeton.

RÈGLES.
  - Chaque mutant est une copie du jumeau dans laquelle UN fragment exact — compté UNE fois
    dans la source à l'étape où on le cherche, sinon « NON APPLIQUÉ » — est remplacé ; le banc
    est rejoué tel quel, son `TOOL` pointé sur la copie, écrite dans un répertoire temporaire.
    La source du jumeau est ramenée à LF avant la recherche : un checkout en CRLF ne change
    ni ce que compte la batterie, ni son code de sortie.
  - Un mutant est TUÉ par un fait : le banc rend un code non nul ET nomme un contrôle en
    échec. Le tueur est le PREMIER contrôle en échec, lu sur la sortie — jamais prédit.
  - Un plantage n'est PAS une mise à mort : une exception qui sort du banc, ou l'échec par
    lequel le banc nomme lui-même l'incident d'une de ses parties, est lu « PLANTÉ ».

CODE DE SORTIE : `0` les douze sont tués ; `1` un mutant survit ; `2` témoin rouge, mutant
non appliqué ou planté.
"""

import contextlib
import importlib.util
import io
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
BENCH = HERE / "test_2654-rewrap-mindmap-wrappers.py"
TOOL = HERE / "2654-rewrap-mindmap-wrappers.py"
PLANTAGE = "le banc s'est termin\u00e9 sans incident"  # les mots du banc pour l'incident d'une de ses parties


LOCALE_TABLE = ('{"ar": "ar_SA", "en": "en_US", "es": "es_ES", "fa": "fa_IR", "fr": "fr_FR", '
                '"pt": "pt_BR", "ru": "ru_RU", "zh": "zh_CN"}')

MUTANTS = [
    ("M1 la description n'est jamais lue (vide)", [
        ("                description = found.group(1)", '                description = ""')]),
    ("M2 la locale n'est jamais lue (vide)", [
        ("                locale = found.group(1)", '                locale = ""')]),
    ("M3 pas d'aveugle si la description manque : description vide, page réécrite", [(
        '                if not found:\n'
        '                    raise Blind(f"no <meta property=\\"og:description\\"> in {wrapper} "\n'
        '                                f"— the template carries [DESCRIPTION]")',
        '                if not found:\n'
        '                    found = re.match(r"()", text)')]),
    ("M4 pas d'aveugle si la locale manque : locale vide, page réécrite", [(
        '                if not found:\n'
        '                    raise Blind(f"no <meta property=\\"og:locale\\"> in {wrapper} "\n'
        '                                f"— the template carries [LOCALE]")',
        '                if not found:\n'
        '                    found = re.match(r"()", text)')]),
    ("M5 la description est posée AVANT le titre", [
        ("    for token, value in zip(TOKENS, values):",
         '    template = template.replace("[DESCRIPTION]", description or "")\n'
         "    for token, value in zip(TOKENS, values):")]),
    ("M6 la description n'est lue que sur les pages qui inlinent", [
        ('            if "[DESCRIPTION]" in template:',
         '            if "[DESCRIPTION]" in template and not external:')]),
    ("M7 la locale vient d'une table dans l'outil, pas de la page", [
        ("                locale = found.group(1)",
         "                locale = " + LOCALE_TABLE + ".get(lang_dir.name, \"\")")]),
    ("M8 la description lue est celle de la locale", [
        ("                found = SHARE_DESCRIPTION.search(text)",
         "                found = SHARE_LOCALE.search(text)")]),
    ("M9 la locale n'est lue que sur les pages qui inlinent", [
        ('            if "[LOCALE]" in template:',
         '            if "[LOCALE]" in template and not external:')]),
    ("M10 locale et description interverties dans les valeurs posées", [
        ('        locale or "",', '        @@A@@ or "",'),
        ('        description or "",', '        locale or "",'),
        ('        @@A@@ or "",', '        description or "",')]),
    ("M11 l'aveugle ne dit rien : code 0 sans message BLIND", [
        ("        return 2\n\n    summary = f\"wrappers={checked}",
         '        print(f"wrappers={checked} identical=0 drifted=0")\n        return 0\n\n    summary = f"wrappers={checked}')]),
    ("M12 les deux gardes sont échangées ([LOCALE] et [DESCRIPTION])", [
        ('            if "[DESCRIPTION]" in template:',
         '            if "@@A@@" in template:'),
        ('            if "[LOCALE]" in template:',
         '            if "[DESCRIPTION]" in template:'),
        ('            if "@@A@@" in template:',
         '            if "[LOCALE]" in template:')]),
]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def play(bench_path, tool_path, tag):
    """Le banc tel quel, son `TOOL` pointé sur `tool_path` : (code, échecs, bilans, plantage)."""
    try:
        bench = load(bench_path, f"bench_{tag}")
        bench.TOOL = pathlib.Path(tool_path)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = bench.main()
    except Exception as exc:  # un plantage est un échec nommé, pas une trace qui arrête la batterie
        return None, [], [], f"{type(exc).__name__}: {exc}"
    lines = out.getvalue().splitlines()
    return (rc, [line for line in lines if line.startswith("FAIL")],
            [line for line in lines if line.startswith("BANC:")], None)


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--only")]
    only = {int(n) for n in argv[argv.index("--only") + 1].split(",")} if "--only" in argv else None
    if len(args) not in (0, 2):
        print(__doc__)
        return 2
    bench_path = pathlib.Path(args[0]) if args else BENCH
    tool_path = pathlib.Path(args[1]) if args else TOOL
    for path in (bench_path, tool_path):
        if not path.exists():
            print(f"NON APPLIQUÉ : instrument absent : {path}")
            return 2
    attendus = len(MUTANTS)
    if only and not only <= set(range(1, attendus + 1)):
        print(f"NON APPLIQUÉ : --only hors 1..{attendus}")
        return 2

    # Témoin : le banc est vert sur le jumeau sain — sinon aucune lecture de mutant ne vaut.
    rc, fails, summary, plante = play(bench_path, tool_path, "temoin")
    vert = rc == 0 and not fails and not plante
    print(f"TEMOIN banc sur le jumeau sain : code={rc} | {summary[-1] if summary else 'pas de ligne BANC'}"
          + "".join("\n  " + line for line in fails) + (f"\n  PLANTÉ : {plante}" if plante else ""))
    if not vert:
        print("NON APPLIQUÉ : le banc n'est pas vert sur le jumeau sain — aucun mutant joué")
        return 2

    # Un checkout Windows peut être en CRLF (`core.autocrlf=true`) ; les fragments multilignes
    # (M3, M4, M11) sont écrits en LF. Sans ce retrait, ils sont comptés 0 fois et la batterie
    # sort en 2 sur ce checkout (lu sur #2796 par web2, reproduit ici sur un checkout CRLF).
    source = tool_path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    tues = joues = 0
    non_appliques = plantes = 0
    with tempfile.TemporaryDirectory(prefix="mutants-2652-") as tmp:
        for number, (name, replacements) in enumerate(MUTANTS, 1):
            if only and number not in only:
                continue
            joues += 1
            text, applique = source, True
            for old, new in replacements:
                count = text.count(old)
                if count != 1:
                    print(f"NON APPLIQUÉ {name} : fragment compté {count} fois :: {old[:70]!r}")
                    applique = False
                    break
                text = text.replace(old, new)
            if not applique:
                non_appliques += 1
                continue
            mutant = pathlib.Path(tmp) / f"m{number:02d}-2654-rewrap-mindmap-wrappers.py"
            mutant.write_bytes(text.encode("utf-8"))
            rc, fails, summary, plante = play(bench_path, mutant, f"m{number}")
            faits = [line for line in fails if PLANTAGE not in line]
            if plante or len(faits) != len(fails):
                plantes += 1
                cause = plante or next(line for line in fails if PLANTAGE in line)
                print(f"PLANTÉ   {name} — {cause}")
            elif rc != 0 and faits:
                tues += 1
                print(f"TUÉ      {name}\n           premier en échec : {faits[0]}"
                      f"\n           en échec : {len(faits)} | {summary[-1] if summary else ''}")
            else:
                print(f"SURVIT   {name} — code={rc} | {summary[-1] if summary else ''}")
    print(f"BATTERIE : {joues} mutants joués, {tues} tués"
          + ("" if joues == attendus else f" — attendus : {attendus}"))
    if non_appliques or plantes or joues != len(only or range(1, attendus + 1)):
        return 2
    return 0 if tues == joues else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
