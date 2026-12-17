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

Exit codes -- only 0 is a pass:
  0  clean: at least one served .ascx was read, none carries the marker
  1  the marker is present (the offending file:line pairs are listed)
  2  the theme directory is missing (nothing to check is not a pass)
  3  a served .ascx could not be read or decoded (each file named with its
     cause, never a traceback)
  4  no served .ascx under the theme directory (nothing measured is not a pass)

Execution condition: Python >= 3 std-lib only, offline, no artefact -- the
guard reads the .ascx files of the theme directory in the checkout (relative
paths resolve against the repository root, the parent of tools/). Wired into
CI by #2596 (.github/workflows/python-tools-tests.yml), in a step that
captures this exit code and makes it the job's own.

Read-only: opens the files, changes nothing. Safe to run in CI.
"""
import argparse
import pathlib
import sys

# The theme's boilerplate instruction: the marker that identifies an un-replaced
# example value. The full attribute was
#   title="2shine DNN BS5 2sxc (change this in the theme-body.ascx)"
# ; the distinctive part is the parenthesised instruction naming the file.
MARKER = 'change this in the theme-body.ascx'

# The served theme of the production portal, relative to the repository root.
DEFAULT_THEME = pathlib.Path('DNNPlatform') / 'Portals' / '_default' / 'Skins' / '2shineBS5'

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


def scan(theme_dir):
    """Scan theme_dir and return (hits, unreadable, scanned).

    hits:       [(path, line_number, line_text)] for every line carrying the
                marker, sorted by path then line number;
    unreadable: [(path, cause)] for every served .ascx that could not be read
                or decoded -- a named report, never a traceback;
    scanned:    number of served .ascx files seen, hits or not.

    Reads every .ascx under theme_dir recursively; *.ascx.bak backups are not
    served and fall outside the *.ascx glob.
    """
    hits = []
    unreadable = []
    scanned = 0
    for path in sorted(theme_dir.rglob('*.ascx')):
        scanned += 1
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError) as exc:
            unreadable.append((path, '%s: %s' % (type(exc).__name__, exc)))
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if MARKER in line:
                hits.append((path, number, line.strip()))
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
    for path, cause in unreadable:
        print('ERROR: cannot read %s: %s' % (display_path(path, root), cause), file=sys.stderr)

    if hits:
        return EXIT_MARKER_PRESENT
    if unreadable:
        print('ERROR: %d served .ascx file(s) could not be read: nothing measured there '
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
