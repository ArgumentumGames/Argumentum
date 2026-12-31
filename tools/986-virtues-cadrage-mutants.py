#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Batterie de mutants du contrat de `tools/986-virtues-cadrage-recount.py` (#986).

    python -I tools/986-virtues-cadrage-mutants.py              # toute la batterie, 4 fils
    python -I tools/986-virtues-cadrage-mutants.py --needles    # les aiguilles seules, sans rien jouer
    python -I tools/986-virtues-cadrage-mutants.py --only bilan # rejouer les mutants dont le nom contient « bilan »

Un contrat vert ne prouve pas qu'il voie quelque chose. Chaque mutant retire ou altère UNE
garde de l'instrument dans une copie jetable ; le contrat
(`tools/test_986-virtues-cadrage-recount.py`) doit devenir rouge.

- ROUGE    le contrat a vu le mutant.
- VERT     survivant : une garde que le contrat ne tient pas.
- PLANTAGE rouge seulement parce qu'une exception autre qu'Instrument est remontée : vu, mais
           pas comme un refus nommé.
- BATTERIE aiguille absente ou trouvée plus d'une fois, mutant qui ne compile pas : un défaut
           de cette batterie, jamais un verdict.

Témoin : l'instrument tel quel rend le contrat vert. Exit 0 si le témoin est vert et qu'aucun
mutant ne survit, 1 sinon. Un dossier jetable par mutant, sous le répertoire temporaire du
système, retiré après la passe. Aucune écriture dans le dépôt.
"""
import concurrent.futures
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
SRC = REPO / "tools" / "986-virtues-cadrage-recount.py"
TEST = REPO / "tools" / "test_986-virtues-cadrage-recount.py"
TOOL_NAME = "986-virtues-cadrage-recount.py"
WORKERS = 4


def L(*lines):
    return "\n".join(lines)


NO = "if False:"
FAILING = L('    print("→ FAIL (%d défaut%s)" % (len(defects), "" if len(defects) == 1 else "s"))',
            "    return 1")

# (ce que FAIT le mutant, texte à remplacer, texte de remplacement)
MUTANTS = [
    # ------------------------------------------------------------ lecture du CSV
    ("csv — un CSV qui n'est pas de l'UTF-8 n'est plus refusé",
     L('    try:', '        text = blob.decode("utf-8-sig")', '    except UnicodeDecodeError as exc:',
       '        raise Instrument("le CSV n\'est pas de l\'UTF-8 (%s)" % exc)'),
     L('    try:', '        text = blob.decode("utf-8-sig")', '    except UnicodeDecodeError as exc:',
       '        ' + NO, '            raise')),
    ("fichier — une source qui n'est pas de l'UTF-8 n'est plus refusée",
     L('            raise Instrument("%s n\'est pas de l\'UTF-8 (%s) — un `>` de Windows PowerShell 5.1 écrit de l\'UTF-16"',
       '                             % (shown(path, root), exc))'),
     '            ' + NO + '\n                pass'),
    ("csv — le BOM devient une lettre du premier nom de colonne",
     r'''blob.decode("utf-8-sig")''', r'''blob.decode("utf-8")'''),
    ("csv — des colonnes en double dans l'en-tête ne sont plus refusées",
     "    if len(set(names)) != len(names):", "    " + NO),
    ("csv — une colonne absente de l'en-tête n'est plus refusée",
     "        if need not in names:", "        " + NO),
    ("csv — un CSV sans rangée n'est plus refusé",
     L("    if not rows:", r'''        raise Instrument("le CSV ne contient aucune rangée")'''),
     L("    " + NO, r'''        raise Instrument("le CSV ne contient aucune rangée")''')),
    ("csv — des pk en double ne sont plus refusés",
     r'''        raise Instrument("le CSV contient des pk en double")''', "        pass"),
    ("csv — le fichier de travail est lu au lieu du blob de la révision",
     "    return done.stdout",
     r'''    return open(os.path.join(root, path.replace("/", os.sep)), "rb").read()'''),
    # ------------------------------------------------------------ tables et blocs de code
    ("note — un tableau cité dans un bloc de code est lu comme un tableau de la note",
     L("            fence = None", '        out.append("")'),
     L("            fence = None", "        out.append(line)")),
    ("note — une en-tête sans ligne de séparation est lue comme une table",
     '        if lines[i].lstrip().startswith("|") and SEPARATOR.match(lines[i + 1]):',
     '        if lines[i].lstrip().startswith("|"):'),
    # ------------------------------------------------------------ typographie
    ("typographie — deux textes qui ne diffèrent que par la typographie sont dits différents",
     '    return TYPOGRAPHY.sub("", left) == TYPOGRAPHY.sub("", right)',
     "    return left == right"),
    ("typographie — la lettre s est ignorée comme une apostrophe (« l’autres » = « l’autre »)",
     r'''«»]+")''', r'''«»s]+")'''),
    # ------------------------------------------------------------ natures de sort
    ("sort — une négation lue de deux façons (réécrire et sortir) est arbitrairement classée",
     L('        if len(found) == 1:', '            return found[0], "C"'),
     L("        if found:", '            return found[0], "C"')),
    ("sort — un libellé qui ne commence pas par « Négation » est lu comme une négation",
     '''    if sort.startswith("Négation"):''', "    if True:"),
    # ------------------------------------------------------------ analyse de la note
    ("note — une table de cartes qui précède toute section de famille n'est plus refusée",
     "            if not owners:", "            " + NO),
    ("note — une ligne de carte à moins de 5 colonnes n'est plus refusée",
     L("                if len(row) != 5:", '                    raise Instrument("ligne %d : 5 colonnes attendues'),
     L("                " + NO, '                    raise Instrument("ligne %d : 5 colonnes attendues')),
    ("note — une table lue deux fois n'est plus refusée",
     "        if kind in where:", "        " + NO),
    ("note — l'absence d'une table (bilan, négations, chiffres) n'est plus refusée",
     "        if kind not in found:", "        " + NO),
    ("note — l'absence de toute table de cartes n'est plus refusée",
     '    if "cartes" not in found:', "    " + NO),
    # ------------------------------------------------------------ analyse de la proposition
    ("proposition — une ligne de carte à moins de 4 colonnes n'est plus refusée",
     L("                if len(row) != 4:", '                    raise Instrument("proposition ligne %d'),
     L("                " + NO, '                    raise Instrument("proposition ligne %d')),
    ("proposition — un pk en double n'est plus refusé",
     "                if row[0] in cards:", "                " + NO),
    ("proposition — une ligne de bilan mal formée n'est plus refusée",
     '''                if len(row) != 5 or not all(cell.strip("*").isdecimal() for cell in row[1:]):''',
     "                " + NO),
    ("proposition — un pk qui n'est pas un nombre est accepté dans sa table",
     '                if not row[0].isdecimal():', "                " + NO),
    ("proposition — son bilan accepte « ² » comme un nombre (isdigit au lieu d'isdecimal)",
     '''                if len(row) != 5 or not all(cell.strip("*").isdecimal() for cell in row[1:]):''',
     '''                if len(row) != 5 or not all(cell.strip("*").isdigit() for cell in row[1:]):'''),
    ("proposition — une annonce introuvable dans le texte ne bloque plus",
     L("        if not found:", '            raise Instrument("proposition : annonce introuvable'),
     L("        " + NO, '            raise Instrument("proposition : annonce introuvable')),
    ("proposition — un mot-nombre (« deux ») est lu comme 1",
     "            anchors[name] = NUMBER_WORDS[group] if group in NUMBER_WORDS else int(group)",
     "            anchors[name] = NUMBER_WORDS.get(group, 1)"),
    # ------------------------------------------------------------ analyse de l'audit
    ("audit — une ligne de carte à moins de 4 colonnes n'est plus refusée",
     L("                if len(row) != 4:", '                    raise Instrument("audit ligne %d'),
     L("                " + NO, '                    raise Instrument("audit ligne %d')),
    ("audit — une famille numérotée dont une colonne n'est pas un nombre n'est plus refusée",
     L('''                if len(row) != 6 or not all(cell.strip("*").isdecimal() for cell in row[1:5]):''',
       '                    raise Instrument("audit ligne %d : « N. famille'),
     L("                " + NO, '                    raise Instrument("audit ligne %d : « N. famille')),
    ("audit — une famille dont une colonne est « ² » est acceptée (isdigit au lieu d'isdecimal)",
     '''                if len(row) != 6 or not all(cell.strip("*").isdecimal() for cell in row[1:5]):''',
     '''                if len(row) != 6 or not all(cell.strip("*").isdigit() for cell in row[1:5]):'''),
    ("audit — une ligne de famille non numérotée (un Total) est lue comme une famille",
     '''                named = re.match(r"^\\d+\\.\\s*(.+)$", row[0])''',
     '''                named = re.match(r"^(.+)$", row[0])'''),
    ("audit — un audit sans aucune ligne de carte ne bloque plus",
     L("    if not cards:", '''        raise Instrument("aucune ligne de carte reconnue dans l'audit")'''),
     L("    " + NO, '''        raise Instrument("aucune ligne de carte reconnue dans l'audit")''')),
    # ------------------------------------------------------------ le compte
    ("compte — la carte racine rangée dans une section n'entre plus dans les cartes de la famille",
     r'''if row["pk"] in by_pk and by_pk[row["pk"]]["depth"] == "0" and by_pk[row["pk"]]["card"] == "1"]''',
     "if False]"),
    ("compte — la carte racine est comptée deux fois quand elle porte la famille de la section",
     r'''row["family_fr"] == section["family"] and row["depth"] != "0"]''',
     r'''row["family_fr"] == section["family"]]'''),
    ("compte — les cartes gardées d'une famille ne sont plus comptées",
     '''            "cartes": len(own), "gardées": sum(kinds[nature] for nature in ("gardée telle quelle", "gardée relue")),''',
     '''            "cartes": len(own), "gardées": 0,'''),
    ("compte — les Repères d'une famille ne sont plus comptés",
     '''            "Repères": kinds["Repère"], "négations": sum(kinds[nature] for nature in NEGATIONS),''',
     '''            "Repères": 0, "négations": sum(kinds[nature] for nature in NEGATIONS),'''),
    ("compte — les négations d'une famille ne sont plus comptées",
     '''            "Repères": kinds["Repère"], "négations": sum(kinds[nature] for nature in NEGATIONS),''',
     '''            "Repères": kinds["Repère"], "négations": 0,'''),
    ("compte — une négation gardée comme geste ne compte plus dans le paquet après",
     '''            "après": sum(kinds[nature] for nature in IN_PACK_AFTER)}''',
     '''            "après": sum(kinds[nature] for nature in IN_PACK_AFTER) - kinds["négation gardée comme geste"]}'''),
    ("compte — le nombre de rangées du CSV est celui des cartes du deck",
     '        "Rangées du CSV": len(nodes),', '        "Rangées du CSV": len(deck),'),
    ("compte — le nombre de cartes du deck est celui des rangées du CSV",
     '        "Cartes du deck": len(deck),', '        "Cartes du deck": len(nodes),'),
    ("compte — la classe C n'est plus comptée",
     '        "Classe C": classes["C"],', '        "Classe C": 0,'),
    ("compte — les gardées ne comptent plus les relues",
     '''        "Gardées (A + B)": kinds["gardée telle quelle"] + kinds["gardée relue"],''',
     '''        "Gardées (A + B)": kinds["gardée telle quelle"],'''),
    ("compte — les négations réécrites ne sont plus comptées",
     '        "Négations réécrites": kinds["négation réécrite"],', '        "Négations réécrites": 0,'),
    ("compte — la négation gardée comme geste n'est plus comptée",
     '        "Négation gardée comme geste": kinds["négation gardée comme geste"],',
     '        "Négation gardée comme geste": 0,'),
    ("compte — les négations hors paquet ne sont plus comptées",
     '        "Négations hors paquet": kinds["négation hors paquet"],', '        "Négations hors paquet": 0,'),
    ("compte — les cartes hors paquet n'incluent plus les négations sorties",
     '''        "Cartes hors paquet": kinds["Repère"] + kinds["négation hors paquet"],''',
     '''        "Cartes hors paquet": kinds["Repère"],'''),
    ("compte — l'option « Raisonnement jalonné » n'ajoute plus sa carte au paquet",
     '''        OPTION + " : paquet": sum(kinds[nature] for nature in IN_PACK_AFTER) + (1 if option else 0),''',
     '''        OPTION + " : paquet": sum(kinds[nature] for nature in IN_PACK_AFTER),'''),
    ("compte — l'option « Raisonnement jalonné » ne retire plus son Repère",
     '''        OPTION + " : Repères": kinds["Repère"] - (1 if option else 0)}''',
     '''        OPTION + " : Repères": kinds["Repère"]}'''),
    ("compte — l'option « Raisonnement jalonné » n'est jamais reconnue",
     '''    option = any(row["pk"] == OPTION_PK and''',
     '''    option = any(False and row["pk"] == OPTION_PK and'''),
    # ------------------------------------------------------------ la note contre le CSV
    ("note — une section lue deux fois n'est plus signalée (sauf à partir de trois)",
     "for section in sections).items() if n > 1]", "for section in sections).items() if n > 2]"),
    ("note — une carte lue deux fois n'est plus signalée (sauf à partir de trois)",
     "seen_pks.items() if n > 1)", "seen_pks.items() if n > 2)"),
    ("note — un pk qui n'est pas un nombre n'est plus nommé : il redevient le plantage du tri",
     L("    for row in rows:                 # avant tout tri : un pk qui n'est pas un nombre est un défaut nommé,",
       "        if not row[\"pk\"].isdecimal():  # jamais le `ValueError` de `key=int`, qui sortirait en traceback",
       '            defects.append("ligne %d : pk %r n\'est pas un nombre" % (row["line"], row["pk"]))'),
     "    pass"),
    ("note — un pk qui n'est pas un nombre plante le tri au lieu d'être trié à part",
     'return (0, int(pk)) if pk.isdecimal() else (1, pk)', 'return (0, int(pk))'),
    ("note — les cartes du deck absentes de la note ne sont plus signalées",
     '''        ("absent de la note", sorted(deck - set(seen_pks), key=pk_order)),''',
     '''        ("absent de la note", []),'''),
    ("note — les pks étrangers au deck ne sont plus signalés",
     '''        ("étranger au deck", sorted(set(seen_pks) - deck, key=pk_order))):''',
     '''        ("étranger au deck", sorted(set(seen_pks) & deck, key=pk_order))):'''),
    ("note — le titre d'une carte de la note n'est plus comparé au CSV",
     '''        if row["title"] != source["title_fr"]:''', "        " + NO),
    ("note — la carte racine n'est plus reconnue : elle est lue comme une carte de famille",
     '''        if source["depth"] == "0":''', "        " + NO),
    ("note — une carte rangée sous la mauvaise famille n'est plus signalée",
     '''        elif source["family_fr"] != row["family"]:''', "        elif False:"),
    ("note — un sort non reconnu n'est plus signalé",
     r'''            defects.append("ligne %d, pk %s : sort non reconnu : %r" % (row["line"], row["pk"], row["sort"]))''',
     "            pass"),
    ("note — une classe qui contredit son sort n'est plus signalée",
     '''        elif row["classe"] != kind[1]:''', "        elif False:"),
    ("note — les titres de section ne sont plus comparés",
     '''            if stated != per_family[section["family"]][key]:''', "            " + NO),
    # ------------------------------------------------------------ le bilan par famille
    ("bilan — une famille inconnue de la note n'est plus signalée",
     r'''            defects.append("ligne %d du bilan : %r n'est pas une famille de la note" % (line, name))''',
     "            pass"),
    ("bilan — la ligne en gras n'est plus reconnue comme le Total",
     L("    for row, line in bilan:", '''        name = row[0].strip("*")'''),
     L("    for row, line in bilan:", "        name = row[0]")),
    ("bilan — la ligne Total n'est plus recalculée",
     "            mine = [sum(entry[key] for entry in per_family.values()) for key in BILAN]",
     "            mine = [0 for key in BILAN]"),
    ("bilan — une ligne à moins de 6 colonnes ou non numérique n'est plus signalée",
     '''        if len(row) != 6 or not all(cell.strip("*").isdecimal() for cell in row[1:]):''',
     "        " + NO),
    ("bilan — une ligne dont un nombre est « ² » n'est plus signalée (isdigit au lieu d'isdecimal)",
     '''        if len(row) != 6 or not all(cell.strip("*").isdecimal() for cell in row[1:]):''',
     '''        if len(row) != 6 or not all(cell.strip("*").isdigit() for cell in row[1:]):'''),
    ("bilan — les nombres du bilan ne sont plus comparés",
     L("            if stated != counted:", '                defects.append("ligne %d du bilan, %s'),
     L("            " + NO, '                defects.append("ligne %d du bilan, %s')),
    ("bilan — une famille absente du bilan n'est plus signalée",
     "    for name in sorted(owed - set(names)):", "    for name in sorted(set()):"),
    ("bilan — la ligne Total n'est plus réclamée",
     "    owed = set(per_family) | {TOTAL}", "    owed = set(per_family)"),
    ("bilan — une ligne en double n'est plus signalée (sauf à partir de trois)",
     "names.count(entry) > 1}):", "names.count(entry) > 2}):"),
    # ------------------------------------------------------------ le tableau des chiffres
    ("chiffres — une rangée à moins de 3 colonnes n'est plus signalée",
     L("        if len(row) != 3:", '            defects.append("ligne %d des chiffres : 3 colonnes attendues'),
     L("        " + NO, '            defects.append("ligne %d des chiffres : 3 colonnes attendues')),
    ("chiffres — un chiffre attendu et absent n'est plus signalé",
     L('''            defects.append("chiffre absent de la note : %s" % name)''', "            continue"),
     "            continue"),
    ("chiffres — un chiffre annoncé en double n'est plus signalé (sauf à partir de trois)",
     "        for _, line in stated[name][1:]:", "        for _, line in stated[name][2:]:"),
    ("chiffres — un chiffre faux n'est plus signalé",
     '''        if not text.strip("*").isdecimal() or int(text.strip("*")) != value:''', "        " + NO),
    ("chiffres — une valeur « ² » est lue comme un nombre (isdigit au lieu d'isdecimal)",
     '''        if not text.strip("*").isdecimal() or int(text.strip("*")) != value:''',
     '''        if not text.strip("*").isdigit() or int(text.strip("*")) != value:'''),
    ("chiffres — un chiffre inconnu n'est plus signalé",
     L("    for name in stated:", "        if name not in figures:"), L("    for name in stated:", "        " + NO)),
    # ------------------------------------------------------------ la table des négations
    ("négations — une rangée à moins de 5 colonnes n'est plus signalée",
     L('''            defects.append("ligne %d des négations : 5 colonnes attendues, %d lues" % (line, len(row)))''',
       "            continue"),
     "            continue"),
    ("négations — un pk qui n'est pas une carte de la note n'est plus signalé",
     r'''            defects.append("ligne %d des négations : %r n'est pas une ligne de la table carte par carte" % (line, pk))''',
     "            pass"),
    ("négations — une carte gardée est acceptée dans la table des négations",
     "        if kind is None or kind[0] not in NEGATIONS:", "        if kind is None:"),
    ("négations — le sort annoncé n'est plus comparé à celui de la table carte par carte",
     '''        elif row[2] != card["sort"]:''', "        elif False:"),
    ("négations — le titre n'est plus comparé au `title_fr` du CSV",
     '''        if title != source["title_fr"]:''', "        " + NO),
    ("négations — la description n'est plus comparée au `description_fr` du CSV",
     '''        if row[1] != source["description_fr"]:''', "        " + NO),
    ("négations — une négation citée deux fois n'est plus signalée (dédupliquée avant le compte)",
     "    for pk in sorted({pk for pk, n in counts.items() if n > 1}, key=pk_order):",
     "    for pk in sorted(set(), key=pk_order):"),
    ("négations — une négation absente de la table des négations n'est plus signalée",
     "    for pk in sorted(announced - listed, key=pk_order):", "    for pk in sorted(set(), key=pk_order):"),
    # ------------------------------------------------------------ la note contre la proposition
    ("proposition — les cartes absentes (d'un côté ou de l'autre) ne sont plus signalées",
     '''            defects.append("proposition — pk %s : %s" % (", ".join(pks), label))''', "            pass"),
    ("proposition — le titre n'est plus comparé au `title_fr` du CSV",
     r'''                defects.append("proposition, pk %s : le titre %r n'est pas le `title_fr` du CSV" % (pk, title))''',
     "                pass"),
    ("proposition — la classe n'est plus comparée",
     r'''            defects.append("pk %s : classe %r dans la note, %r dans la proposition" % (pk, row["classe"], classe))''',
     "            pass"),
    ("proposition — le suffixe « (reco) » n'est plus retiré avant de comparer les sorts",
     "        stated = sort[:len(sort) - len(RECO)] if sort.endswith(RECO) else sort", "        stated = sort"),
    ("proposition — le motif n'est plus comparé",
     r'''                defects.append("pk %s : le motif de la note diffère de la proposition" % pk)''',
     "                pass"),
    ("proposition — une famille inconnue de la note dans son bilan n'est plus signalée",
     r'''            defects.append("proposition, bilan ligne %d : %r n'est pas une famille de la note" % (line, name))''',
     "            pass"),
    ("proposition — les nombres en gras de son bilan ne sont plus lus",
     '''        stated = tuple(int(cell.strip("*")) for cell in row[1:])''',
     '''        stated = tuple(int(cell) for cell in row[1:])'''),
    ("proposition — son bilan est recalculé sur trois nombres au lieu de quatre",
     "        counted = tuple(sum(entry[key] for entry in entries) for key in BILAN[:4])",
     "        counted = tuple(sum(entry[key] for entry in entries) for key in BILAN[:3])"),
    ("proposition — les nombres de son bilan ne sont plus comparés",
     L("        if stated != counted:", '            defects.append("proposition, bilan %s'),
     L("        " + NO, '            defects.append("proposition, bilan %s')),
    ("proposition — les chiffres annoncés dans son texte ne sont plus comparés",
     "        if stated != figures[name]:", "        " + NO),
    # ------------------------------------------------------------ la note contre l'audit
    ("audit — une carte de la note absente de l'audit n'est plus signalée",
     r'''            defects.append("pk %s : absent de l'audit" % row["pk"])''', "            pass"),
    ("audit — la classe n'est plus comparée",
     L('''        title, classe, motif = cards[row["pk"]]''', '''        if classe != row["classe"]:'''),
     L('''        title, classe, motif = cards[row["pk"]]''', "        " + NO)),
    ("audit — le motif n'est plus comparé",
     r'''                defects.append("pk %s : le motif de la note diffère de l'audit" % row["pk"])''',
     "                pass"),
    ("audit — le titre n'est plus comparé au `title_fr` du CSV",
     r'''                defects.append("audit, pk %s : le titre %r n'est pas le `title_fr` du CSV" % (row["pk"], title))''',
     "                pass"),
    ("audit — le compte par famille n'est plus comparé",
     '''        if section["family"] in counted and counted[section["family"]] != counts:''', "        " + NO),
    # ------------------------------------------------------------ ligne de commande
    ("cli — un défaut est imprimé comme un constat",
     '''        print("KO  " + defect)''', '''        print("OK  " + defect)'''),
    ("cli — PASS est imprimé même avec des défauts",
     L("    if not defects:", '''        print("→ PASS")''', "        return 0"),
     L("    if True:", '''        print("→ PASS")''', "        return 0")),
    ("cli — des défauts rendent le code 0", FAILING, FAILING.replace("    return 1", "    return 0")),
    ("cli — un échec d'instrument rend le code 0",
     L('''        print("→ INSTRUMENT : %s" % exc)''', "        return 2"),
     L('''        print("→ INSTRUMENT : %s" % exc)''', "        return 0")),
]


def short(name):
    """« 02 » pour `test_02_…`, le nom sinon (setUp, tearDown…) — jamais d'exception d'affichage."""
    found = re.match(r"^test_(\d+)", name)
    return found.group(1) if found else name


def unlock(function, path, exc):
    os.chmod(path, stat.S_IWRITE)
    function(path)


def wipe(folder):
    if os.path.exists(folder):
        if sys.version_info >= (3, 12):
            shutil.rmtree(folder, onexc=unlock)
        else:
            shutil.rmtree(folder, onerror=unlock)


def trial(text):
    """(code, tests rouges, tests joués, verdict, sortie) du contrat joué contre un instrument donné."""
    folder = pathlib.Path(tempfile.mkdtemp(prefix="986-mutant-"))
    try:
        (folder / TOOL_NAME).write_bytes(text.encode("utf-8"))
        shutil.copyfile(TEST, folder / "test.py")
        done = subprocess.run([sys.executable, "-I", "-X", "utf8", str(folder / "test.py")],
                              capture_output=True, cwd=str(folder))
        out = (done.stdout + done.stderr).decode("utf-8", "replace").replace("\r\n", "\n")
        red = sorted(set("%s:%s" % (state, name) for state, name in re.findall(r"^(FAIL|ERROR): (\S+?) \(", out, re.M)))
        ran = re.search(r"^Ran (\d+) tests?", out, re.M)
        verdict = re.search(r"^(OK.*|FAILED.*)$", out, re.M)
        return (done.returncode, red, int(ran.group(1)) if ran else 0, verdict.group(1) if verdict else "(pas de bilan)", out)
    finally:
        wipe(folder)


def play(index_mutant):
    index, (name, old, new) = index_mutant
    count = SOURCE.count(old)
    if count != 1:
        return index, name, "AIGUILLE×%d" % count, None
    text = SOURCE.replace(old, new)
    try:
        compile(text, "<mutant>", "exec")
    except SyntaxError as exc:
        return index, name, "SYNTAXE (%s)" % exc.msg, None
    try:
        code, red, played, verdict, out = trial(text)
    except Exception as exc:                      # la batterie rend toujours un bilan
        return index, name, "PLANTAGE DE LA BATTERIE (%r)" % (exc,), None
    state = "ROUGE" if code != 0 else "VERT"
    return index, name, state, (code, red, played, verdict)


SOURCE = SRC.read_text(encoding="utf-8")
names = [name for name, _, _ in MUTANTS]
assert len(set(names)) == len(names), "deux mutants portent le même nom"


def chosen_mutants():
    """Tous les mutants, ou ceux dont le nom contient la valeur de `--only` (rejouer un sous-ensemble)."""
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    return [(index, mutant) for index, mutant in enumerate(MUTANTS) if only is None or only in mutant[0]]


if __name__ == "__main__":
    picked = chosen_mutants()
    print("instrument %s — %d lignes, %d octets" % (TOOL_NAME, SOURCE.count("\n"), len(SOURCE.encode("utf-8"))))
    if "--needles" in sys.argv:
        # un seul instrument lit les aiguilles, sans rien jouer : chacune doit se trouver EXACTEMENT une fois
        counts = [(mutant[0], SOURCE.count(mutant[1])) for _, mutant in picked]
        for name, count in counts:
            print("AIGUILLE×%d  %s" % (count, name))
        print("AIGUILLES — %d mutants, %d trouvées une fois, %d hors de 1"
              % (len(counts), sum(1 for _, count in counts if count == 1), sum(1 for _, count in counts if count != 1)))
        sys.exit(0 if all(count == 1 for _, count in counts) else 1)
    witness = trial(SOURCE)
    print("TEMOIN (instrument tel quel) : rc=%d, %d tests, %s" % (witness[0], witness[2], witness[3]))
    rows = [None] * len(picked)
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for position, (index, name, state, detail) in enumerate(pool.map(play, picked)):
            rows[position] = (name, state, detail)
            if detail is None:
                print("%-9s %s" % (state, name))
            else:
                code, red, played, verdict = detail
                crashes = sum(1 for item in red if item.startswith("ERROR:"))
                shown = ", ".join(short(item.split(":", 1)[1]) for item in red[:4])
                print("%-9s rc=%d  %2d test(s) rouge(s)%s  [%s]  %s — %s"
                      % (state, code, len(red), " (%d plantage(s))" % crashes if crashes else "", verdict, name,
                         shown))
    survivors = [name for name, state, _ in rows if state == "VERT"]
    broken = [name for name, state, _ in rows if state not in ("ROUGE", "VERT")]
    crashed = [name for name, state, detail in rows if state == "ROUGE" and detail
               and all(item.startswith("ERROR:") for item in detail[1])]
    print("")
    print("BILAN — mutants : %d ; rouges : %d ; verts (survivants) : %d ; rouges seulement par plantage : %d ; "
          "défauts de la batterie : %d"
          % (len(rows), len(rows) - len(survivors) - len(broken), len(survivors), len(crashed), len(broken)))
    for name in survivors:
        print("SURVIVANT  %s" % name)
    for name in crashed:
        print("PLANTAGE   %s" % name)
    for name in broken:
        print("BATTERIE   %s" % name)
    sys.exit(0 if witness[0] == 0 and not survivors and not broken else 1)
