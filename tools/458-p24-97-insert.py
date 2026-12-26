#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Insertion triee par slot — la fin des conflits d'index (P24-97, #458).

    python -I tools/458-p24-97-insert.py init-index <README.md>
    python -I tools/458-p24-97-insert.py index-row <README.md> --file <nom.md> --date <AAAA-MM-JJ> \
        --status <current|historical|superseded> --what "<une phrase>"
    python -I tools/458-p24-97-insert.py init-ci <workflow.yml>
    python -I tools/458-p24-97-insert.py ci-job <workflow.yml> --name <cle> --title "<titre>" \
        --run <commande> [--comment "<ligne>"]...
    python -I tools/458-p24-97-insert.py check <fichier> [<fichier>...]

POURQUOI CE FICHIER EXISTE. Mesuré par ai-01 le 06/12 : sur 9 PR prêtes, 5 seulement
passent ensemble, et chaque conflit est une rangée ajoutee AU MEME ENDROIT d'un fichier
partagé — la fin d'un tableau d'index, la fin d'un job, le compteur d'en-tete. Git refuse
deux insertions au même point ; il fusionne sans rien dire deux insertions en deux points
differents. L'outil écrit donc chaque ajout à la place que lui donne SON NOM : le **slot**,
les deux premiers chiffres hexadecimaux du SHA-256 du nom du fichier.

  - index d'un dossier : la rangée d'une fiche va au rang que trie son slot, dans une section
    balisée du README du dossier ; la colonne « Slot » porte la valeur, l'ordre se vérifie à
    l'œil ;
  - CI : chaque suite ajoute SON job, devant l'ancre de son seau (4 slots par ancre, 64
    ancres), dans la section balisée du workflow.

Deux branches qui ajoutent deux fiches de slots differents écrivent sur deux lignes
différentes et fusionnent dans les deux ordres. Le contrat qui l'éprouve, branches témoins
comprises, est `tools/test_458-p24-97-insert.py`.

BALISES. Une section commence par sa balise de début et finit par sa balise de fin, chacune
seule sur sa ligne, et elle apparaît exactement une fois par fichier.

  index :  <!-- grain-fiches:begin -->   …   <!-- grain-fiches:end -->
  CI    :  # === ci-suites:begin ===      …   # === ci-suites:end ===

Dans la section d'index, une rangée est `| \`<slot>\` | [\`<nom>\`](<nom>) | <date> | \`<statut>\` | <texte> |`.
Dans la section CI, un job est `  <cle>:` ou `  <cle>: {…}` en une ligne ; tout ce qui precede
le premier job (commentaires) reste en tête de section. Un ajout deja présent est refusé (rien
n'est ecrit), jamais double. L'outil ne lit une cle de job que sous ces deux ecritures, a deux
espaces d'indentation, sans commentaire de fin de ligne ni guillemets. Mesure P24-166 : dix
ecritures d'une cle de job sur douze ne sont pas vues ; un job ainsi ajouté à la main n'est ni vu
ni compté (la liste est dans la fiche du grain).

La casse ne distingue pas les identifiants de job : deux cles qui ne different que par la casse
sont le meme job pour GitHub Actions, qui refuse alors le workflow entier (mesure P24-166 du
25/12 : le parseur de GitHub repond 422 "is already defined"). `check` le signale, et `ci-job`
refuse d'ecrire la seconde.

CE QUE L'OUTIL NE FAIT PAS : il ne déplace rien d'existant, ne trie pas une section qui ne
l'est pas (il le dit, `check` sort 1), n'ecrit ni dans une base ni sur le site. Il ne lit
aucun fichier hors de celui qu'on lui donne.
Condition d'execution : std-lib seule, hors ligne, aucun artefact.
"""
import argparse
import hashlib
import io
import pathlib
import re
import sys

INDEX_BEGIN = "<!-- grain-fiches:begin -->"
INDEX_END = "<!-- grain-fiches:end -->"
CI_BEGIN = "# === ci-suites:begin ==="
CI_END = "# === ci-suites:end ==="

ROW = re.compile(r"^\|\s*`([0-9a-f]{2})`\s*\|\s*\[`([^`]+)`\]\(([^)]+)\)\s*\|")
# Un job se declare en bloc, `  cle:` seul sur sa ligne (JOB), ou en une ligne, `  cle: {…}`
# (JOB_INLINE) : deux ecritures du meme noeud YAML. P24-166 : le lecteur ne voyait que la
# premiere — un doublon ou un identifiant refuse ecrit en une ligne passait `check`.
JOB_HEAD = r"[A-Za-z0-9_][A-Za-z0-9._-]*"
JOB = re.compile(r"^  (%s):\s*$" % JOB_HEAD)
JOB_INLINE = re.compile(r"^  (%s):\s*\{.*\}\s*$" % JOB_HEAD)
ANCHOR = re.compile(r"^# --- slots ([0-9a-f]{2})-([0-9a-f]{2}) ---$")
JOBS_KEY = re.compile(r"^jobs:\s*$")
# Ce que GitHub Actions accepte comme identifiant de job (`jobs.<job_id>`) : une lettre ou `_`
# en tete, puis lettres, chiffres, `-` ou `_`. Un identifiant refuse n'est pas une erreur de
# job : le workflow n'est pas analyse, le run meurt sans AUCUN job (mesure #2717, 24/12 : un
# identifiant en `134-` a laisse un push en echec a la seconde). Les motifs JOB et JOB_INLINE
# reconnaissent TOUT ce que JOB_KEY accepte (P24-166 : `_` en tete manquait a JOB, un identifiant
# que GitHub Actions accepte) et seulement du large en plus, a dessein : ils doivent RECONNAITRE
# un identifiant refuse pour que `check` le nomme.
JOB_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")

STATUSES = ("current", "historical", "superseded")
BUCKET_WIDTH = 4          # 4 slots par ancre -> 64 ancres dans la section CI
CUTOFF = "2026-12-07"      # date de bascule imposee par le contrat (cf. la fiche)

INDEX_HEADER = [
    "| Slot | File | Date | Status | What it is |",
    "|---|---|---|---|---|",
]


# --- le slot -----------------------------------------------------------------

def slot_of(name):
    """Les deux premiers chiffres hexadecimaux du SHA-256 du nom — le rang de l'ajout."""
    return hashlib.sha256(name.encode("utf-8")).hexdigest()[:2]


def bucket_label(slot):
    """Le seau du slot : 4 slots par seau, 64 seaux."""
    low = (int(slot, 16) // BUCKET_WIDTH) * BUCKET_WIDTH
    return "%02x-%02x" % (low, low + BUCKET_WIDTH - 1)


def bucket_of_name(name):
    return bucket_label(slot_of(name))


# --- les sections ------------------------------------------------------------

def find_section(lines, begin, end):
    """(debut, fin) des lignes de l'unique section — leve si elle est absente ou double."""
    starts = [i for i, l in enumerate(lines) if l.strip() == begin]
    stops = [i for i, l in enumerate(lines) if l.strip() == end]
    if len(starts) != 1 or len(stops) != 1 or stops[0] <= starts[0]:
        raise ValueError("section %s absente, dupliquee ou mal fermee (debut %d, fin %d)"
                         % (begin, len(starts), len(stops)))
    return starts[0], stops[0]


def index_rows(lines):
    """[(indice, slot, nom, cible)] des rangees de la section d'index, dans l'ordre du fichier."""
    begin, end = find_section(lines, INDEX_BEGIN, INDEX_END)
    rows = []
    for i in range(begin + 1, end):
        match = ROW.match(lines[i])
        if match:
            rows.append((i, match.group(1), match.group(2), match.group(3)))
    return rows


def job_key_of(line):
    """La cle du job qu'une ligne declare, ou None — les deux formes, en bloc ou en une ligne."""
    match = JOB.match(line)
    if match:
        return match.group(1)
    match = JOB_INLINE.match(line)
    if match:
        return match.group(1)
    return None


def ci_jobs(lines):
    """[(indice, cle)] des jobs de la section CI, dans l'ordre du fichier."""
    begin, end = find_section(lines, CI_BEGIN, CI_END)
    jobs = []
    for i in range(begin + 1, end):
        key = job_key_of(lines[i])
        if key:
            jobs.append((i, key))
    return jobs


def jobs_block_range(lines):
    """(premiere, arret) des lignes du bloc `jobs:` : de la ligne qui suit la cle jusqu'a la
    fin du fichier ou a la premiere ligne de premier niveau rencontree (ni espace ni commentaire
    en tete) — un bloc `env:` ou `permissions:` ecrit APRES `jobs:` n'est pas fait de jobs
    (P24-166)."""
    for i, line in enumerate(lines):
        if JOBS_KEY.match(line):
            for j in range(i + 1, len(lines)):
                if lines[j] and not lines[j][0].isspace() and not lines[j].startswith("#"):
                    return i + 1, j
            return i + 1, len(lines)
    raise ValueError("aucune cle `jobs:` dans le workflow")


def workflow_jobs(lines):
    """[(indice, cle)] de TOUS les jobs du workflow — le bloc `jobs:`, et rien apres lui."""
    start, stop = jobs_block_range(lines)
    jobs = []
    for i in range(start, stop):
        key = job_key_of(lines[i])
        if key:
            jobs.append((i, key))
    return jobs


# --- les ecritures ------------------------------------------------------------

def row_line(name, date, status, what):
    return "| `%s` | [`%s`](%s) | %s | `%s` | %s |" % (slot_of(name), name, name, date, status, what)


def job_block(name, title, run_cmd, comments, checkout):
    lines = ["  %s:" % name,
             "    name: %s" % title,
             "    runs-on: ubuntu-latest",
             "    timeout-minutes: 5",
             "    steps:",
             "      - name: Checkout",
             "        uses: %s" % checkout,
             "      - name: %s" % title]
    lines.extend("        # %s" % comment for comment in comments)
    lines.append("        run: %s" % run_cmd)
    lines.append("")
    return lines


def insert_index_row(text, name, date, status, what):
    """Le texte apres insertion de la rangee de `name`, au rang que trie son slot."""
    if "/" in name or "\\" in name:
        raise ValueError("le nom est un nom de fichier du dossier, pas un chemin : %s" % name)
    if status not in STATUSES:
        raise ValueError("statut inconnu : %s" % status)
    if "|" in what or "\n" in what:
        raise ValueError("le texte ne doit contenir ni `|` ni de saut de ligne")
    if re.search(r"`(current|historical|superseded)`", what):
        raise ValueError("le texte ne doit pas porter un statut entre accents graves : "
                         "la ligne en porterait deux")
    lines = text.split("\n")
    rows = index_rows(lines)
    if any(row[2] == name for row in rows):
        raise ValueError("%s est deja dans la section : rien ecrit" % name)
    key = (slot_of(name), name)
    at = None
    for i, slot, other, _ in rows:
        if (slot, other) > key:
            at = i
            break
    if at is None:
        at = rows[-1][0] + 1 if rows else find_section(lines, INDEX_BEGIN, INDEX_END)[1]
    return "\n".join(lines[:at] + [row_line(name, date, status, what)] + lines[at:])


def insert_ci_job(text, name, title, run_cmd, comments, checkout):
    """Le texte apres insertion du job `name`, devant l'ancre de son seau — refuse un
    identifiant que GitHub Actions refuse, et un identifiant deja present : rien n'est ecrit."""
    if not JOB_KEY.match(name):
        raise ValueError("identifiant de job refuse par GitHub Actions (une lettre ou `_` en tete, "
                         "puis lettres, chiffres, `-` ou `_`) : %s" % name)
    deja = [other for _, other in workflow_jobs(text.split("\n"))
            if other.lower() == name.lower()]
    if deja:
        if deja[0] == name:
            raise ValueError("le job %s est deja dans le workflow : rien ecrit "
                             "(GitHub Actions refuse un workflow qui declare deux fois le meme job)"
                             % name)
        # La casse ne distingue pas les identifiants de job (mesure P24-166 du 25/12 : le
        # parseur de GitHub refuse le workflow, 422 "is already defined"). Ecrire la variante
        # de casse serait poser deux fois le meme job.
        raise ValueError("le job %s est deja dans le workflow sous le nom %s : rien ecrit "
                         "(la casse ne distingue pas les identifiants de job : GitHub Actions "
                         "refuse le workflow)"
                         % (name, deja[0]))
    lines = text.split("\n")
    begin, end = find_section(lines, CI_BEGIN, CI_END)
    label = bucket_of_name(name)
    anchor = None
    for i in range(begin + 1, end):
        match = ANCHOR.match(lines[i])
        if not match:
            continue
        if "%s-%s" % (match.group(1), match.group(2)) == label:
            anchor = i
            break
    if anchor is None:
        raise ValueError("aucune ancre pour le seau %s : la section CI est-elle complete ?" % label)
    # Le job se pose devant l'ancre de son seau, point. Le balayage precedent partait du
    # dernier job du seau pour s'arreter a la PREMIERE ligne vide : un job en plusieurs
    # pas separes par des lignes vides (w278-liens-owl-bench, 2026-12-21) recevait le
    # job neuf EN SON MILIEU, ses pas restants tombant dans le job neuf (defaut mesure
    # par P24-134 en posant p24-134-reponse-due ; contrat : test_15).
    at = anchor
    block = job_block(name, title, run_cmd, comments, checkout)
    return "\n".join(lines[:at] + block + lines[at:])


def init_index(text):
    """Le texte avec la section d'index ajoutee — refuse si elle existe deja."""
    if INDEX_BEGIN in text:
        raise ValueError("la section d'index existe deja : rien ecrit")
    block = INDEX_PROSE + "\n" + INDEX_BEGIN + "\n" + "\n".join(INDEX_HEADER) + "\n" + INDEX_END + "\n"
    return (text if text.endswith("\n") else text + "\n") + block


def init_ci(text):
    """Le texte avec la section CI ajoutee apres `jobs:` — refuse si elle existe deja."""
    if CI_BEGIN in text:
        raise ValueError("la section CI existe deja : rien ecrit")
    lines = text.split("\n")
    start = None
    for i, line in enumerate(lines):
        if JOBS_KEY.match(line):
            start = i
            break
    if start is None:
        raise ValueError("aucune cle `jobs:` dans le workflow")
    block = [CI_BEGIN, CI_PROSE]
    for i in range(64):
        low = i * BUCKET_WIDTH
        block.append("# --- slots %02x-%02x ---" % (low, low + BUCKET_WIDTH - 1))
    block.append(CI_END)
    return "\n".join(lines[:start + 1] + block + lines[start + 1:])


# --- les controles -------------------------------------------------------------

def index_problems(text):
    """Les defauts de la section d'index — liste vide = elle tient."""
    lines = text.split("\n")
    try:
        rows = index_rows(lines)
    except ValueError as exc:
        return [str(exc)]
    begin, end = find_section(lines, INDEX_BEGIN, INDEX_END)
    problems = []
    seen = {}
    for offset, expected in enumerate(INDEX_HEADER):
        if begin + 1 + offset >= end or lines[begin + 1 + offset] != expected:
            problems.append("index : en-tete de section inattendu (attendu : %s)" % expected)
    for i in range(begin + 1 + len(INDEX_HEADER), end):
        line = lines[i]
        if line.startswith("|") and not ROW.match(line):
            problems.append("index : rangee mal formee en ligne %d : %s" % (i + 1, line[:60]))
    for i, slot, name, target in rows:
        if slot != slot_of(name):
            problems.append("index : slot %s faux pour %s (attendu %s)" % (slot, name, slot_of(name)))
        if name in seen:
            problems.append("index : %s cite deux fois" % name)
        seen[name] = i
        if target != name:
            problems.append("index : %s pointe vers %s (le lien doit viser le fichier de son nom)"
                            % (name, target))
    keys = [(slot, name) for _, slot, name, _ in rows]
    for n, (a, b) in enumerate(zip(keys, keys[1:]), 1):
        if b <= a:
            problems.append("index : %r puis %r — rangee mal placee (position %d)" % (a[1], b[1], n))
    return problems


def ci_problems(text, legacy=()):
    """Les defauts de la section CI — liste vide = elle tient."""
    lines = text.split("\n")
    try:
        begin, end = find_section(lines, CI_BEGIN, CI_END)
    except ValueError as exc:
        return [str(exc)]
    problems = []
    anchors = []
    for i in range(begin + 1, end):
        match = ANCHOR.match(lines[i])
        if match:
            anchors.append((i, "%s-%s" % (match.group(1), match.group(2))))
    expected = ["%02x-%02x" % (i * BUCKET_WIDTH, i * BUCKET_WIDTH + BUCKET_WIDTH - 1) for i in range(64)]
    got = [label for _, label in anchors]
    if got != expected:
        missing = [label for label in expected if label not in got]
        extra = [label for label in got if label not in expected]
        problems.append("ci : ancres absentes %s / en trop %s" % (missing[:4], extra[:4]))
    current = None
    for i in range(begin + 1, end):
        match = ANCHOR.match(lines[i])
        if match:
            current = "%s-%s" % (match.group(1), match.group(2))
            continue
        name = job_key_of(lines[i])
        if name:
            want = bucket_of_name(name)
            # le job est dans le seau de l'ancre qui le suit
            following = None
            for j in range(i + 1, end):
                nxt = ANCHOR.match(lines[j])
                if nxt:
                    following = "%s-%s" % (nxt.group(1), nxt.group(2))
                    break
            if following != want:
                problems.append("ci : job %s mal pose (devrait etre devant l'ancre du seau %s, "
                                "il est devant celle du seau %s)" % (name, want, following))
    for _, name in ci_jobs(lines):
        if name in legacy:
            problems.append("ci : le job %s est dans la section ET dans la liste des anciens : "
                            "il n'y a qu'une place" % name)
    # Les identifiants de TOUT le workflow (la section et les anciens) : un identifiant qui
    # commence par un chiffre arrete GitHub Actions avant le premier job, et deux jobs de meme
    # identifiant ne font lever aucune erreur au lecteur YAML : la seconde declaration remplace
    # la premiere (mesure P24-160, PyYAML safe_load : 53 jobs avant et apres un doublon, le job
    # reel devenu le bloc d'appel). L'un et l'autre etaient muents pour 'check' (mesure : 0
    # probleme sur un workflow porteant l'un puis l'autre).
    # La casse ne distingue pas les identifiants de job : deux jobs dont l'identifiant ne
    # differe que par la casse sont le meme job pour GitHub Actions, qui refuse alors le
    # workflow (mesure P24-166 du 25/12 : le parseur de GitHub repond 422 "is already
    # defined" sur une sonde portant les deux ecritures). 'check' le nomme, et 'ci-job'
    # refuse d'ecrire la seconde.
    try:
        seen = {}
        for i, name in workflow_jobs(lines):
            if not JOB_KEY.match(name):
                problems.append("ci : identifiant de job refuse par GitHub Actions en ligne %d : %s "
                                "(une lettre ou `_` en tete : le workflow n'est pas analyse)"
                                % (i + 1, name))
            # La comparaison est INSENSIBLE a la casse : GitHub Actions ne distingue pas les
            # identifiants de job (mesure P24-166 du 25/12 : le parseur de GitHub refuse le
            # workflow, 422 "is already defined"). Deux cles qui ne different que par la casse
            # sont le meme job — et le workflow ne serait pas analyse.
            clef = name.lower()
            if clef in seen:
                premiere, ligne = seen[clef]
                if premiere == name:
                    problems.append("ci : le job %s est declare deux fois (lignes %d et %d) : "
                                    "GitHub Actions refuse le workflow (mesure du 25/12 : "
                                    "422 \"is already defined\")"
                                    % (name, ligne + 1, i + 1))
                else:
                    problems.append("ci : les jobs %s (ligne %d) et %s (ligne %d) ne different que "
                                    "par la casse : GitHub Actions refuse le workflow (mesure du "
                                    "25/12 : 422 \"is already defined\")"
                                    % (premiere, ligne + 1, name, i + 1))
            seen[clef] = (name, i)
    except ValueError as exc:
        problems.append(str(exc))
    return problems


def ci_legacy_problems(text, legacy=()):
    """Les jobs du workflow hors de la section qui ne sont pas dans la liste des anciens."""
    lines = text.split("\n")
    try:
        begin, end = find_section(lines, CI_BEGIN, CI_END)
    except ValueError as exc:
        return [str(exc)]
    inside = set(range(begin, end + 1))
    problems = []
    for i, name in workflow_jobs(lines):
        if i in inside:
            continue
        if name not in legacy:
            problems.append("ci : le job %s est hors de la section balisee — le poser avec "
                            "`python -I tools/458-p24-97-insert.py ci-job`" % name)
    return problems


# --- le texte des sections ------------------------------------------------------

INDEX_PROSE = """
---

## Files added from 2026-12-07 on — inserted by slot

From 2026-12-07 on, a file whose name carries a date is indexed **here**, not in the tables
above: the contract `tools/test_458-p24-97-insert.py` goes red otherwise. The row is placed at
the rank of its **slot** — the first two hexadecimal digits of the SHA-256 of its file name —
so that two branches adding two files write to two different lines and merge in either order:

```
python -I tools/458-p24-97-insert.py index-row <this README> --file <name> --date <YYYY-MM-DD> --status <current|historical|superseded> --what "<one sentence>"
```

The first column carries the slot, so the order of the table can be checked by eye. **The
limit**: the rows already here are what cut the table into intervals, so an EMPTY table has a
single one — its first two additions still meet on the same line (measured: 100 % of the
pairs while the table is empty, 14 % after a dozen rows, 3 % after fifty). A conflict is then
resolved by keeping both rows and re-running `check`, which names the one to move. The rows
of the tables above stay where they are.
"""

CI_PROSE = """# DEPUIS P24-97 (#458) : une suite NOUVELLE ajoute SON PROPRE job ici, pose par l'outil
# devant l'ancre de son seau (les deux premiers chiffres hexadecimaux du SHA-256 de la cle du
# job ; 4 slots par seau, 64 ancres) :
#
#   python -I tools/458-p24-97-insert.py ci-job .github/workflows/python-tools-tests.yml \\
#       --name <cle> --title "<titre>" --run <commande> [--comment "<ligne>"]...
#
# Deux branches qui ajoutent deux suites ecrivent donc sur deux lignes differentes et
# fusionnent dans les deux ordres. Le contrat tools/test_458-p24-97-insert.py rougit sur un job
# declare hors de cette section et sur un job mal pose dedans. La liste numerotee et le
# compteur de l'en-tete decrivent les suites cablees avant P24-97 : ils ne s'etendent plus."""


# --- le disque ---------------------------------------------------------------------

def read(path):
    return pathlib.Path(path).read_text(encoding="utf-8")


def write(path, text):
    with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def checkout_line(text):
    """La ligne `uses: actions/checkout@…` a reprendre — le pin du depot, pas le mien."""
    match = re.search(r"^(\s*)uses: (actions/checkout@[0-9a-f]+(?: # v[0-9.]+)?)\s*$", text, re.M)
    if not match:
        raise ValueError("aucune ligne `uses: actions/checkout@…` a reprendre")
    return match.group(2)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    init = sub.add_parser("init-index")
    init.add_argument("path")
    row = sub.add_parser("index-row")
    row.add_argument("path")
    row.add_argument("--file", required=True)
    row.add_argument("--date", required=True)
    row.add_argument("--status", required=True, choices=STATUSES)
    row.add_argument("--what", required=True)
    initci = sub.add_parser("init-ci")
    initci.add_argument("path")
    job = sub.add_parser("ci-job")
    job.add_argument("path")
    job.add_argument("--name", required=True)
    job.add_argument("--title", required=True)
    job.add_argument("--run", dest="run_cmd", required=True)
    job.add_argument("--comment", action="append", default=[])
    check = sub.add_parser("check")
    check.add_argument("paths", nargs="+")
    args = parser.parse_args()

    try:
        if args.cmd == "init-index":
            write(args.path, init_index(read(args.path)))
            print("index : section ajoutee dans %s" % args.path)
            return 0
        if args.cmd == "init-ci":
            write(args.path, init_ci(read(args.path)))
            print("ci : section ajoutee dans %s" % args.path)
            return 0
        if args.cmd == "index-row":
            if "/" in args.file or "\\" in args.file:
                raise ValueError("--file est un nom de fichier du dossier, pas un chemin : %s" % args.file)
            if "|" in args.what or "\n" in args.what:
                raise ValueError("--what ne doit contenir ni `|` ni de saut de ligne")
            if re.search(r"`(current|historical|superseded)`", args.what):
                raise ValueError("--what ne doit pas porter un statut entre accents graves : "
                                 "la ligne en porterait deux")
            write(args.path, insert_index_row(read(args.path), args.file, args.date,
                                              args.status, args.what))
            print("index : %s ecrit dans %s (slot %s)" % (args.file, args.path, slot_of(args.file)))
            return 0
        if args.cmd == "ci-job":
            # La garde vit dans insert_ci_job (une seule place) : identifiant que GitHub Actions
            # refuse, identifiant deja present. Un refus n'ecrit rien.
            text = read(args.path)
            write(args.path, insert_ci_job(text, args.name, args.title, args.run_cmd,
                                           args.comment, checkout_line(text)))
            print("ci : job %s ecrit dans %s (slot %s)" % (args.name, args.path, slot_of(args.name)))
            return 0
        bad = 0
        for path in args.paths:
            text = read(path)
            found = []
            if path.endswith("README.md"):
                found = index_problems(text)
            else:
                found = ci_problems(text)
            for line in found:
                print("FAIL %s — %s" % (path, line))
            bad += len(found)
        print("check : %s" % ("VERT" if not bad else "ROUGE (%d)" % bad))
        return 1 if bad else 0
    except ValueError as exc:
        print("REFUS : %s" % exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
