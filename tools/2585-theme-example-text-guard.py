#!/usr/bin/env python3
"""Guard: the 2shineBS5 theme must not serve the theme's example tooltip text (#2585).

On the live site the logo tooltip (the `title` of the navbar brand) read the
theme's boilerplate "2shine DNN BS5 2sxc (change this in the theme-body.ascx)"
in all eight languages. The two served .ascx files of the theme now carry the
portal name -- PortalSettings.Current.PortalName, the same source the page
<title> already uses in controls/optimize-page-title.ascx -- and this guard
fails if the example text comes back in any served .ascx of the theme.

Scope: every .ascx under the theme directory, recursively, EXCEPT backup
copies (*.ascx.bak), which are not served and may legitimately keep the text
(the committed theme-body.ascx.bak still carries it on two lines).

Exit codes: 0 clean, 1 the example text is present (the offending file:line
pairs are listed), 2 the theme directory is missing (nothing to check is a
measurement failure, not a pass).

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


def find_hits(theme_dir):
    """Return [(path, line_number, line_text)] for every line carrying the marker.

    Reads every .ascx under theme_dir recursively, skipping *.ascx.bak backup
    copies (not served). Sorted by path then line number for a stable report.
    Raises ValueError on a file that cannot be read or decoded."""
    hits = []
    for path in sorted(theme_dir.rglob('*.ascx')):
        if path.name.endswith('.bak'):
            continue
        try:
            text = path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError) as exc:
            raise ValueError('cannot read %s: %s' % (path, exc))
        for number, line in enumerate(text.splitlines(), start=1):
            if MARKER in line:
                hits.append((path, number, line.strip()))
    return hits


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--theme-dir', type=pathlib.Path, default=DEFAULT_THEME,
                        help='theme directory to scan (default: %s)' % DEFAULT_THEME)
    args = parser.parse_args(argv)

    # Resolve a relative theme dir against the repository root (this file lives in tools/).
    root = pathlib.Path(__file__).resolve().parent.parent
    theme_dir = args.theme_dir if args.theme_dir.is_absolute() else root / args.theme_dir

    if not theme_dir.is_dir():
        print('ERROR: theme directory not found: %s' % theme_dir, file=sys.stderr)
        return 2

    hits = find_hits(theme_dir)
    if hits:
        print('FAIL: %d line(s) carry the theme example text %r' % (len(hits), MARKER))
        for path, number, line in hits:
            print('  %s:%d: %s' % (path.relative_to(root), number, line))
        return 1

    print('OK: no %r in the served .ascx of %s' % (MARKER, theme_dir))
    return 0


if __name__ == '__main__':
    sys.exit(main())
