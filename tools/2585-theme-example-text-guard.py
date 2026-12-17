#!/usr/bin/env python3
"""Guard: the 2shineBS5 theme must not serve the theme's example tooltip text (#2585).

On the live site the logo tooltip (the `title` of the navbar brand) read the
theme's boilerplate "2shine DNN BS5 2sxc (change this in the theme-body.ascx)"
in all eight languages. The two served .ascx files of the theme now carry the
portal name -- PortalSettings.Current.PortalName, the same source the page
<title> already uses in controls/optimize-page-title.ascx -- and this guard
fails if the example text comes back in any served .ascx of the theme.

Scope: every .ascx under the theme directory, recursively -- and nothing else:
the four nav/*/template.cshtml of the theme are not read (none carried the
marker on 2026-12-17). Backup copies (*.ascx.bak) are not served and may
legitimately keep the text: the committed
DNNPlatform/Portals/_default/Skins/2shineBS5/controls/theme-body.ascx.bak
still carries it on lines 15 and 24. The match is literal and case-sensitive,
line by line, on the marker below; a reworded or re-cased instruction, or one
split across two lines, falls outside this guard (#2585's marker only, not a
generic example-value guard -- #2592 covers four other example attributes in
another theme). The suite pins these limits by characterization: widening the
match turns a test red, so a widening is a visible decision.

The tree is walked with os.walk and an onerror collector: a directory that
cannot be listed is named and answers 3, never silently skipped. Path.rglob
swallowed the OSError and the guard then answered OK on the files it had seen
(measured 17/12 on Python 3.13.16, glob._Globber.select_recursive_step).

Exit codes -- only 0 is a pass:
  0  clean: at least one served .ascx was read, none carries the marker
  1  the marker is present (the offending file:line pairs are listed)
  2  the theme directory is missing (nothing to check is not a pass)
  3  a served .ascx could not be read or decoded, or a directory could not be
     listed (each path named with its cause, never a traceback)
  4  no served .ascx under the theme directory (nothing measured is not a pass)

Execution condition: Python >= 3 std-lib only, offline, no artefact -- the
guard reads the .ascx files of the theme directory in the checkout (relative
paths resolve against the repository root, the parent of tools/). Wired into
CI by #2596 (.github/workflows/python-tools-tests.yml), in a step that
captures this exit code and makes it the job's own.

Read-only: opens the files, changes nothing. Safe to run in CI.
"""
import argparse
import fnmatch
import os
import pathlib
import sys

# The theme's boilerplate instruction: the marker that identifies an un-replaced
# example value. The full attribute was
#   title="2shine DNN BS5 2sxc (change this in the theme-body.ascx)"
# ; the distinctive part is the parenthesised instruction naming the file.
MARKER = 'change this in the theme-body.ascx'

# The served theme of the production portal, relative to the repository root.
DEFAULT_THEME = pathlib.Path('DNNPlatform') / 'Portals' / '_default' / 'Skins' / '2shineBS5'

# Served-page name pattern, matched with fnmatch -- the platform's case rule,
# as the earlier rglob('*.ascx') glob had.
ASCX_GLOB = '*.ascx'

EXIT_CLEAN = 0
EXIT_MARKER_PRESENT = 1
EXIT_THEME_MISSING = 2
EXIT_UNREADABLE = 3
EXIT_NOTHING_SCANNED = 4


def display_path(path, root):
    """Path relative to the repository root when inside it, absolute otherwise."""
    resolved = path.resolve()
    try:
        return resolved.relative_to(root).as_posix()
    except ValueError:
        return resolved.as_posix()


def _is_junction(path):
    """True for a Windows directory junction (os.path.isjunction exists since 3.12)."""
    checker = getattr(os.path, 'isjunction', None)
    return bool(checker is not None and checker(path))


def scan(theme_dir, walk=None):
    """Scan theme_dir and return (hits, unreadable, scanned).

    hits:       [(path, line_number, line_text)] for every line carrying the
                marker, sorted by path then line number;
    unreadable: [(path, action, cause)] for every served .ascx that could not
                be read or decoded (action 'read') and for every directory that
                could not be listed (action 'list') -- a named report, never a
                traceback;
    scanned:    number of served .ascx files seen, hits or not.

    Walks the tree with os.walk and an onerror collector (walk is a parameter
    so the suite can hand it an order no filesystem produces). A refused
    listing is reported as 'list': Path.rglob swallowed the OSError and the
    guard answered OK on the files it had seen (measured 17/12 on Python
    3.13.16, glob._Globber.select_recursive_step). Linked folders are not
    descended, as rglob(recurse_symlinks=False) did not; *.ascx.bak backups
    are not served and fall outside the *.ascx name match.
    """
    hits = []
    unreadable = []
    scanned = 0
    candidates = []

    def on_walk_error(error):
        unreadable.append((pathlib.Path(error.filename or theme_dir), 'list',
                           '%s: %s' % (type(error).__name__, error)))

    if walk is None:
        walk = os.walk
    for dirpath, dirnames, filenames in walk(str(theme_dir), onerror=on_walk_error):
        current = pathlib.Path(dirpath)
        dirnames[:] = [name for name in dirnames
                       if not os.path.islink(os.path.join(dirpath, name))
                       and not _is_junction(os.path.join(dirpath, name))]
        for name in dirnames + filenames:
            if fnmatch.fnmatch(name, ASCX_GLOB):
                candidates.append(current / name)
    for path in sorted(candidates):
        scanned += 1
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError) as exc:
            unreadable.append((path, 'read', '%s: %s' % (type(exc).__name__, exc)))
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if MARKER in line:
                hits.append((path, number, line.strip()))
    unreadable.sort(key=lambda item: item[0])
    return hits, unreadable, scanned


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--theme-dir', type=pathlib.Path, default=DEFAULT_THEME,
                        help='theme directory to scan (default: %s)' % DEFAULT_THEME)
    args = parser.parse_args(argv)

    # Resolve a relative theme dir against the repository root (this file lives in tools/).
    root = pathlib.Path(__file__).resolve().parent.parent
    theme_dir = args.theme_dir if args.theme_dir.is_absolute() else root / args.theme_dir
    theme_dir = theme_dir.resolve()

    if not theme_dir.is_dir():
        print('ERROR: theme directory not found: %s' % display_path(theme_dir, root),
              file=sys.stderr)
        return EXIT_THEME_MISSING

    hits, unreadable, scanned = scan(theme_dir)

    if hits:
        print('FAIL: %d line(s) carry the theme example text %r' % (len(hits), MARKER))
        for path, number, line in hits:
            print('  %s:%d: %s' % (display_path(path, root), number, line))
    for path, action, cause in unreadable:
        print('ERROR: cannot %s %s: %s' % (action, display_path(path, root), cause),
              file=sys.stderr)

    if hits:
        return EXIT_MARKER_PRESENT
    if unreadable:
        print('ERROR: %d path(s) could not be read or listed: nothing measured there '
              '(exit %d)' % (len(unreadable), EXIT_UNREADABLE), file=sys.stderr)
        return EXIT_UNREADABLE
    if scanned == 0:
        print('ERROR: no served .ascx under %s: nothing measured (exit %d)'
              % (display_path(theme_dir, root), EXIT_NOTHING_SCANNED), file=sys.stderr)
        return EXIT_NOTHING_SCANNED

    print('OK: no %r in the %d served .ascx of %s'
          % (MARKER, scanned, display_path(theme_dir, root)))
    return EXIT_CLEAN


if __name__ == '__main__':
    sys.exit(main())
