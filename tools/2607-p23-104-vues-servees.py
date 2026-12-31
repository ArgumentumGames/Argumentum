#!/usr/bin/env python3
"""P23-104 (#2607) -- comparer les octets SERVIS aux blobs epingles des vues 2sxc.

Lecture seule : l'outil ne lit que des fichiers et n'ecrit que le fichier de sortie
demandé (--sortie). Il ne suit aucune jonction : un point d'analyse sur le chemin
est signale, pas franchi.

La comparaison se fait sur les **octets bruts** du fichier servi, convertis en
**blob Git** (`sha1("blob <taille>\\0" + octets)`) et compares a l'oid epingle.
Aucune conversion de fin de ligne n'est appliquee avant la comparaison : une
difference de CRLF est une difference, elle est signalee comme telle.

Usage :

    python tools/2607-p23-104-vues-servees.py --racine <dossier servi>
                                              [--liste <fichier liste>]
                                              [--depot <dossier du depot>]
                                              [--sortie <tsv>]

--liste   fichier au format `<oid git> <taille> <chemin depuis la racine du depot>`
          (la liste de po-2023, c.8155322381 de #2607). Sans --liste, la liste
          est construite depuis <depot> : toutes les vues `.cshtml` de
          `DNNPlatform/Portals/1/2sxc` portant le marqueur Razor12.
--racine  racine de l'arbre servi ; les chemins de la liste y sont repris tels
          quels (la racine doit contenir le premier segment de la liste).
--depot   depot local, pour lire les blobs epingles (defaut : le depot courant).

Statuts : IDENTIQUE | DIFFERE_FDL | DIFFERE_BOM | DIFFERE | ABSENT | NON_ACCESSIBLE
          | JONCTION | NON_COMPARE.
  ABSENT          le fichier n'existe pas, ou un dossier de son chemin n'existe
                  pas (la note dit lequel : « dossier absent : ... ») ;
  NON_ACCESSIBLE  un element du chemin existe mais ne peut pas etre lu (la note
                  nomme l'element et la cause) ;
  JONCTION        un dossier du chemin, ou le fichier lui-meme, est un point
                  d'analyse : rien n'est lu a travers.
Une racine absente est annoncee avant le resume : tous les ABSENT viennent alors
de la racine, pas de l'arbre servi.

Sortie : un tableau TSV (statut par vue) et un resume sur stdout. Code de sortie
0 meme si des ecarts sont mesures : l'outil mesure, il ne juge pas.
"""

import argparse
import hashlib
import os
import re
import stat
import subprocess
import sys

RE_LINE = re.compile(r"^([0-9a-f]{40}) (\d+) (.+?)\s*$")
MARK = re.compile(rb"razor12", re.IGNORECASE)
APP_PREFIX = "DNNPlatform/Portals/1/2sxc/"
EMPTY_BLOB = "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"


def git_blob_sha1(data):
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def eol_class(data):
    crlf = data.count(b"\r\n")
    lf = data.count(b"\n")
    if lf == 0:
        return "sans-saut"
    if crlf == 0:
        return "LF"
    if crlf == lf:
        return "CRLF"
    return "mixte(%d/%d)" % (crlf, lf)


def git(repo, args, data=None):
    return subprocess.run(["git", "-C", repo] + args, input=data,
                          capture_output=True, check=True).stdout


def read_blobs(repo, oids):
    """oid -> octets bruts du blob (git cat-file --batch)."""
    out = git(repo, ["cat-file", "--batch"], "\n".join(oids).encode() + b"\n")
    blobs = {}
    pos = 0
    for oid in oids:
        nl = out.index(b"\n", pos)
        parts = out[pos:nl].decode().split()
        if len(parts) == 3 and parts[1] == "blob":
            size = int(parts[2])
            blobs[parts[0]] = out[nl + 1: nl + 1 + size]
            pos = nl + 1 + size + 1
        else:
            blobs[parts[0]] = None
            pos = nl + 1
    return blobs


def build_list_from_repo(repo, ref):
    """Toutes les vues .cshtml de Portals/1/2sxc portant le marqueur Razor12."""
    ls = git(repo, ["ls-tree", "-r", ref, "--", APP_PREFIX]).decode("utf-8")
    items = []
    for line in ls.splitlines():
        meta, path = line.split("\t", 1)
        mode, typ, oid = meta.split()
        if typ == "blob" and path.lower().endswith(".cshtml"):
            items.append((oid, path))
    blobs = read_blobs(repo, [o for o, _ in items])
    rows = []
    for oid, path in items:
        data = blobs.get(oid)
        if data is not None and MARK.search(data):
            rows.append((oid, len(data), path))
    return rows


def read_list(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            m = RE_LINE.match(line.rstrip("\r\n"))
            if m:
                rows.append((m.group(1), int(m.group(2)), m.group(3)))
    return rows


def _classer_element(cur):
    """Ce que dit un element du chemin : (statut, element, cause), ou None.

      ("JONCTION", element, ...)         l'element est un point d'analyse ;
      ("ABSENT", element, cause)         l'element n'existe pas ;
      ("NON_ACCESSIBLE", element, cause) l'element existe mais ne peut pas etre lu.

    Un element introuvable n'est pas une jonction. La premiere version rendait une
    chaine pour toute erreur de lecture, et l'appelant lisait « jonction » (W2-115).
    """
    try:
        st = os.lstat(cur)
    except FileNotFoundError as exc:
        return ("ABSENT", cur, exc.__class__.__name__)
    except OSError as exc:
        return ("NON_ACCESSIBLE", cur, exc.__class__.__name__)
    if st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return ("JONCTION", cur, "dossier du chemin")
    return None


def reparse_on_path(root, abs_path):
    """Ce que les dossiers du chemin disent avant le fichier lui-meme.

    Rend le triplet de _classer_element pour le premier element du chemin qui
    n'est pas franchissable, ou None quand le chemin est franchissable jusqu'au
    fichier (le fichier lui-meme est lu par l'appelant).
    """
    r = _classer_element(root)
    if r is not None:
        return r
    cur = root
    rest = os.path.relpath(abs_path, root).replace("\\", "/").split("/")
    for part in rest[:-1]:
        cur = os.path.join(cur, part)
        r = _classer_element(cur)
        if r is not None:
            return r
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--racine", required=True, help="racine de l'arbre servi")
    ap.add_argument("--liste", help="liste <oid> <taille> <chemin>")
    ap.add_argument("--depot", default=".", help="depot local (defaut : le depot courant)")
    ap.add_argument("--ref", default="origin/master", help="reference du depot (defaut : origin/master)")
    ap.add_argument("--sortie", help="fichier TSV de sortie (defaut : stdout seul)")
    args = ap.parse_args(argv)

    root = os.path.abspath(args.racine)
    repo = os.path.abspath(args.depot)

    # --- temoins de l'instrument -------------------------------------------
    assert git_blob_sha1(b"") == EMPTY_BLOB, "temoin 1 : le blob vide n'a pas son empreinte connue"
    assert git_blob_sha1(b"a\n") != git_blob_sha1(b"a\r\n"), "temoin 2 : CRLF et LF doivent differer"
    print("C1 fonction de hachage : blob vide et CRLF/LF distincts, OK")

    if args.liste:
        entries = read_list(args.liste)
        source = "liste %s" % args.liste
    else:
        entries = build_list_from_repo(repo, args.ref)
        source = "%s (%s)" % (args.ref, APP_PREFIX)
    print("source : %s -- %d entrees" % (source, len(entries)))

    blobs = read_blobs(repo, [e[0] for e in entries])
    manquants = [o for o in blobs if blobs.get(o) is None]
    ctl = sum(1 for oid, size, _ in entries
              if blobs.get(oid) is None or git_blob_sha1(blobs[oid]) != oid or len(blobs[oid]) != size)
    print("C2 blobs epingles relus (empreinte et taille recalculees) : %d ecart(s) sur %d ; objets absents : %d"
          % (ctl, len(entries), len(manquants)))
    if ctl:
        print("C2 ROUGE : la fonction de hachage ou la lecture des blobs est en cause")

    # la liste epinglee vaut-elle encore sur la reference ?
    ls = git(repo, ["ls-tree", "-r", args.ref, "--", APP_PREFIX]).decode("utf-8")
    on_ref = {}
    for line in ls.splitlines():
        meta, path = line.split("\t", 1)
        on_ref[path] = meta.split()[2]
    derive = [(oid, path) for oid, _, path in entries if on_ref.get(path) != oid]
    ref_name = git(repo, ["rev-parse", args.ref]).decode().strip()
    print("C3 derive par rapport a %s (%s) : %d chemin(s) portent un autre blob que la liste"
          % (args.ref, ref_name[:8], len(derive)))
    for oid, path in derive[:20]:
        print("     DERIVE %s  liste=%s ref=%s" % (path, oid[:10], (on_ref.get(path) or "ABSENT")[:10]))

    rows = []
    existants = []
    for oid, size, path in entries:
        abs_path = os.path.join(root, path.replace("/", os.sep))
        app = path[len(APP_PREFIX):].split("/")[0] if path.startswith(APP_PREFIX) else path.split("/")[0]
        rel = path[len("DNNPlatform/"):] if path.startswith("DNNPlatform/") else path
        rp = reparse_on_path(root, abs_path)
        if rp is not None and rp[0] == "JONCTION":
            rows.append([app, rel, oid, size, "JONCTION", "", "", "", rp[1]])
            continue
        if rp is not None and rp[0] == "NON_ACCESSIBLE":
            rows.append([app, rel, oid, size, "NON_ACCESSIBLE", "", "", "", "%s (%s)" % (rp[1], rp[2])])
            continue
        note_absent = ""
        if rp is not None:
            note_absent = "racine absente" if rp[1] == root else "dossier absent : %s" % os.path.relpath(rp[1], root).replace(os.sep, "/")
        try:
            st = os.lstat(abs_path)
        except FileNotFoundError:
            rows.append([app, rel, oid, size, "ABSENT", "", "", "", note_absent])
            continue
        except OSError as exc:
            rows.append([app, rel, oid, size, "NON_ACCESSIBLE", "", "", "", exc.__class__.__name__])
            continue
        if st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            rows.append([app, rel, oid, size, "JONCTION", "", "", "", "le fichier lui-meme"])
            continue
        try:
            with open(abs_path, "rb") as fh:
                data = fh.read()
        except OSError as exc:
            rows.append([app, rel, oid, size, "NON_ACCESSIBLE", "", "", "", exc.__class__.__name__])
            continue
        existants.append(abs_path)
        served_oid = git_blob_sha1(data)
        pinned = blobs.get(oid)
        if served_oid == oid:
            statut, note = "IDENTIQUE", ""
        elif pinned is None:
            statut, note = "NON_COMPARE", "blob epingle absent du depot local"
        else:
            norm = lambda b: b.replace(b"\r\n", b"\n")
            a, b = norm(data), norm(pinned)
            if a == b:
                statut = "DIFFERE_FDL"
                note = "servi=%s blob=%s" % (eol_class(data), eol_class(pinned))
            elif a.lstrip(b"\xef\xbb\xbf") == b or a == b.lstrip(b"\xef\xbb\xbf"):
                statut, note = "DIFFERE_BOM", ""
            else:
                la, lb = a.split(b"\n"), b.split(b"\n")
                ndiff = sum(1 for x, y in zip(la, lb) if x != y) + abs(len(la) - len(lb))
                statut = "DIFFERE"
                note = "lignes_differentes=%d (servi %d lignes, blob %d)" % (ndiff, len(la), len(lb))
        rows.append([app, rel, oid, size, statut, str(len(data)), served_oid, eol_class(data), note])

    # temoin croise : git hash-object --no-filters sur les octets servis
    if existants:
        ho = git(repo, ["hash-object", "--no-filters", "--stdin-paths"],
                 "\n".join(existants).encode("utf-8") + b"\n").decode().split()
        mine = [r[6] for r in rows if r[6]]
        ecarts = sum(1 for a, b in zip(ho, mine) if a != b)
        print("C4 controle croise git hash-object --no-filters : %d empreinte(s), %d ecart(s) avec le calcul"
              % (len(ho), ecarts))
    else:
        print("C4 controle croise : aucun fichier present a comparer")

    if args.sortie:
        with open(args.sortie, "w", encoding="utf-8", newline="") as fh:
            fh.write("application\tchemin\tblob_epingle\ttaille_epinglee\tstatut\ttaille_servie\t"
                     "blob_servi\tfins_de_ligne_servi\tnote\n")
            for r in rows:
                fh.write("\t".join(str(x) for x in r) + "\n")
        print("sortie : %s" % args.sortie)

    if not os.path.isdir(root):
        print("AVERTISSEMENT : la racine n'existe pas ou n'est pas un dossier -- tout ABSENT "
              "vient de la racine, pas de l'arbre servi : %s" % root)
    comptes = {}
    for r in rows:
        comptes[r[4]] = comptes.get(r[4], 0) + 1
    print("STATUTS : %s" % dict(sorted(comptes.items())))
    par_app = {}
    for r in rows:
        par_app.setdefault(r[0], {})
        par_app[r[0]][r[4]] = par_app[r[0]].get(r[4], 0) + 1
    for app in sorted(par_app):
        print("  %-20s %s" % (app, dict(sorted(par_app[app].items()))))
    ecarts = [r for r in rows if r[4] not in ("IDENTIQUE",)]
    if ecarts:
        print("ECARTS (%d) :" % len(ecarts))
        for r in ecarts:
            print("  %-14s %s  epingle=%s/%s  servi=%s/%s  %s"
                  % (r[4], r[1], r[2][:10], r[3], r[6][:10], r[5], r[8]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
