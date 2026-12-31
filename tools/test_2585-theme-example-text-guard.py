#!/usr/bin/env python3
"""Tests for tools/2585-theme-example-text-guard.py (#2585, wired into CI by #2596).

Standard library only, offline, no artefact. Synthetic theme trees are built in
a temporary directory; one witness runs the guard on the real checkout and then
on a copy of the served theme where the marker is injected -- the inverse
control: the pre-fix state (marker in a served .ascx) must turn the guard red.

Measured perimeter of the guard (17/12, see #2596): the marker is matched
literally, case-sensitively, line by line; a re-cased or reworded instruction,
a marker split across two lines, a .cshtml file, or a *.ascx.bak backup are
not hits. The last two are by scope. The three text limits are PINS by
characterization: the guard's docstring and its README document them, and the
suite asserts each as it is today (exit 0), so a widening of the match -- a
case-insensitive, a pattern or a multi-line match -- turns a test red and is a
decision that updates the README's limits table in the same change.

Also pinned: the precedence of the exit-code table (a carrier next to an
unreadable file answers 1 and still names the unreadable one); the order of
the listing (sorted by path, whatever order the filesystem traverses -- the
walker is handed to scan() by the suite); and the listing errors: a
sub-directory whose listing is refused answers 3 and is named, never skipped
silently (the OS error is injected at the os.scandir boundary in a fresh
interpreter; at the previous head Path.rglob swallowed it and the guard
answered 0 on the files it had seen).
"""
import importlib.util
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
GUARD = HERE / '2585-theme-example-text-guard.py'
MARKER = 'change this in the theme-body.ascx'
REAL_THEME = (REPO_ROOT / 'DNNPlatform' / 'Portals' / '_default' / 'Skins' / '2shineBS5')


def run_guard(script, *args, cwd=None):
    proc = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(script)] + list(args),
                          cwd=str(cwd) if cwd else None,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True, encoding="utf-8")
    return proc.returncode, proc.stdout, proc.stderr


# Runs the guard unmodified, as __main__, in a fresh interpreter where
# os.scandir raises PermissionError for the one directory named on the command
# line (any other path is listed by the real os.scandir). Patched before the
# guard -- and therefore before pathlib and glob -- is imported, so the same
# injection reaches whichever traversal the guard uses.
INJECTOR = r'''
import os, sys
refused = os.path.normcase(os.path.abspath(sys.argv[1]))
guard = sys.argv[2]
args = sys.argv[3:]
real = os.scandir
def fake(path='.'):
    if os.path.normcase(os.path.abspath(os.fspath(path))) == refused:
        raise PermissionError(13, 'Access is denied (injected witness)', os.fspath(path))
    return real(path)
os.scandir = fake
sys.argv = [guard] + args
import runpy
runpy.run_path(guard, run_name='__main__')
'''


def run_guard_injected(script, refused_dir, *args):
    """Run the guard with the listing of refused_dir raising PermissionError."""
    proc = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-c', INJECTOR, str(refused_dir), str(script)]
                          + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True, encoding="utf-8")
    return proc.returncode, proc.stdout, proc.stderr


def load_guard():
    """The guard as a module, loaded by its path: the suite runs under -I, where the
    script's directory is not on sys.path. Only the tests that need to hand the guard a
    traversal of its own use it; every other case runs the guard as CI does.
    No bytecode cache is written: the suite must leave the checkout as it found it."""
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location('theme_example_text_guard', GUARD)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def write_text(root, rel, text):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')
    return path


class ThemeGuardTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix='theme-guard-')
        self.tmp = pathlib.Path(self._tmp.name)
        # A neutral cwd: the guard must resolve relative paths against the repo root.
        self.neutral = self.tmp / 'cwd'
        self.neutral.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def theme(self, name='theme'):
        path = self.tmp / name
        path.mkdir()
        return path

    def test_clean_theme_is_green_and_counts_only_served_ascx(self):
        theme = self.theme()
        write_text(theme, 'a.ascx', '<div>ok</div>\n')
        write_text(theme, 'sub/b.ascx', '<div>ok</div>\n')
        # A backup copy is not served: it may keep the text and is not counted.
        write_text(theme, 'a.ascx.bak', '<div title="x (%s)">\n' % MARKER)
        rc, out, err = run_guard(GUARD, '--theme-dir', str(theme), cwd=self.neutral)
        self.assertEqual(rc, 0, (out, err))
        self.assertIn('OK: no', out)
        self.assertIn('2 served .ascx', out)
        self.assertNotIn('Traceback', out + err)

    def test_marker_is_reported_with_file_line_and_text(self):
        theme = self.theme()
        write_text(theme, 'a.ascx', '<div>\n<p>\n<span title="(%s)">\n' % MARKER)
        write_text(theme, 'sub/b.ascx', '<a title="(%s)">x</a>\n' % MARKER)
        rc, out, err = run_guard(GUARD, '--theme-dir', str(theme), cwd=self.neutral)
        self.assertEqual(rc, 1, (out, err))
        self.assertIn('FAIL: 2 line(s)', out)
        self.assertRegex(out, r'a\.ascx:3: .*' + re.escape(MARKER))
        self.assertRegex(out, r'sub/b\.ascx:1: .*' + re.escape(MARKER))
        self.assertNotIn('Traceback', out + err)

    def test_hits_are_listed_in_path_order_whatever_the_traversal_order(self):
        # scan() promises hits "sorted by path then line number": the order is the guard's,
        # not the walker's. The walk handed to scan() yields an order no sort produces --
        # z first, a last, the sub-directory between -- so an unsorted traversal cannot pass
        # by luck of the directory (os.walk yields names in the filesystem's order).
        theme = self.theme()
        write_text(theme, 'a.ascx', '<div>\n<p title="(%s)">\n<span title="(%s)">\n' % (MARKER, MARKER))
        write_text(theme, 'z.ascx', '<p title="(%s)">\n' % MARKER)
        write_text(theme, 'sub/m.ascx', '<p title="(%s)">\n' % MARKER)

        def unsorted_walk(top, onerror=None):
            self.assertIsNotNone(onerror, 'scan() must hand os.walk an error collector')
            yield str(theme), ['sub'], ['z.ascx', 'a.ascx']
            yield str(theme / 'sub'), [], ['m.ascx']

        hits, unreadable, scanned = load_guard().scan(theme, walk=unsorted_walk)
        self.assertEqual([(p.relative_to(theme).as_posix(), number) for p, number, _ in hits],
                         [('a.ascx', 2), ('a.ascx', 3), ('sub/m.ascx', 1), ('z.ascx', 1)])
        self.assertEqual(unreadable, [])
        self.assertEqual(scanned, 3)

    def test_unlistable_subdirectory_is_named_never_a_silent_skip(self):
        # At the previous head (bfa09093) Path.rglob swallowed the OSError raised when
        # listing a sub-directory (glob._Globber.select_recursive_step, Python 3.13.16):
        # the guard answered 0 and "OK ... in the 2 served .ascx" while the marker sat in
        # the sub-directory it had never read. The walk is explicit now: the refused
        # listing is named and answers 3.
        theme = self.theme()
        write_text(theme, 'a.ascx', '<div>ok</div>\n')
        write_text(theme, 'locked/c.ascx', '<p title="(%s)">\n' % MARKER)
        rc, out, err = run_guard_injected(GUARD, theme / 'locked', '--theme-dir', str(theme))
        self.assertEqual(rc, 3, (out, err))
        self.assertNotIn('OK:', out)
        self.assertNotIn('FAIL:', out)
        self.assertIn('cannot list', err)
        self.assertIn('locked', err)
        self.assertIn('PermissionError', err)
        self.assertNotIn('Traceback', out + err)

        # Precedence of the exit-code table: a marker that IS seen outranks the listing
        # incident, which is still named on stderr.
        write_text(theme, 'a.ascx', '<p title="(%s)">\n' % MARKER)
        rc, out, err = run_guard_injected(GUARD, theme / 'locked', '--theme-dir', str(theme))
        self.assertEqual(rc, 1, (out, err))
        self.assertIn('FAIL: 1 line(s)', out)
        self.assertIn('cannot list', err)
        self.assertIn('locked', err)
        self.assertIn('PermissionError', err)
        self.assertNotIn('Traceback', out + err)

    def test_marker_match_is_literal_and_case_sensitive(self):
        theme = self.theme()
        write_text(theme, 'a.ascx', '<div title="(Change this in the theme-body.ascx)">\n')
        rc, out, err = run_guard(GUARD, '--theme-dir', str(theme), cwd=self.neutral)
        self.assertEqual(rc, 0, (out, err))
        self.assertIn('1 served .ascx', out)

    def test_reworded_or_folded_marker_is_not_a_hit(self):
        # Characterization of the limits the guard's docstring and README document. The
        # attribute folded after "in the" -- on a newline with an indent, or on a tab: a tab
        # is not a line break for splitlines(), and it is not the space of the marker either.
        theme = self.theme()
        write_text(theme, 'reworded.ascx', '<div title="(change this in the theme-body file)">\n')
        write_text(theme, 'folded-newline.ascx', '<div title="(change this in the\n    theme-body.ascx)">\n')
        write_text(theme, 'folded-tab.ascx', '<div title="(change this in the\ttheme-body.ascx)">\n')
        rc, out, err = run_guard(GUARD, '--theme-dir', str(theme), cwd=self.neutral)
        self.assertEqual(rc, 0, (out, err))
        self.assertIn('3 served .ascx', out)

    def test_cshtml_is_outside_the_served_ascx_scope(self):
        theme = self.theme()
        write_text(theme, 'a.ascx', '<div>ok</div>\n')
        write_text(theme, 'page.cshtml', '<div title="(%s)">\n' % MARKER)
        rc, out, err = run_guard(GUARD, '--theme-dir', str(theme), cwd=self.neutral)
        self.assertEqual(rc, 0, (out, err))
        self.assertIn('1 served .ascx', out)

    def test_missing_theme_directory_is_exit_2_not_a_pass(self):
        rc, out, err = run_guard(GUARD, '--theme-dir', str(self.tmp / 'absent'), cwd=self.neutral)
        self.assertEqual(rc, 2, (out, err))
        self.assertIn('theme directory not found', err)
        self.assertNotIn('Traceback', out + err)

    def test_unreadable_ascx_is_named_without_traceback(self):
        theme = self.theme()
        write_text(theme, 'a.ascx', '<div>ok</div>\n')
        bad = theme / 'bad.ascx'
        bad.write_bytes(b'<div>\xff\xfe\x00</div>\n')
        rc, out, err = run_guard(GUARD, '--theme-dir', str(theme), cwd=self.neutral)
        self.assertEqual(rc, 3, (out, err))
        self.assertIn('cannot read', err)
        self.assertIn('bad.ascx', err)
        self.assertIn('UnicodeDecodeError', err)
        self.assertNotIn('Traceback', out + err)

    def test_marker_present_next_to_an_unreadable_file_is_still_exit_1_and_names_both(self):
        # Precedence of the exit-code table: 1 before 3. A carrier AND an unreadable file:
        # the guard answers 1 (the defect is seen, it is the one to fix) and still names the
        # file it could not read. Answering 3 here would hide a served marker behind a
        # reading incident.
        theme = self.theme()
        write_text(theme, 'a.ascx', '<p title="(%s)">\n' % MARKER)
        (theme / 'bad.ascx').write_bytes(b'<div>\xff\xfe\x00</div>\n')
        rc, out, err = run_guard(GUARD, '--theme-dir', str(theme), cwd=self.neutral)
        self.assertEqual(rc, 1, (out, err))
        self.assertIn('FAIL: 1 line(s)', out)
        self.assertRegex(out, r'a\.ascx:1: .*' + re.escape(MARKER))
        self.assertIn('cannot read', err)
        self.assertIn('bad.ascx', err)
        self.assertIn('UnicodeDecodeError', err)
        self.assertNotIn('Traceback', out + err)

    def test_absolute_theme_dir_outside_repo_with_hit_reports_without_traceback(self):
        # self.tmp lives outside the repository: no relative_to(root) may blow up.
        theme = self.theme('outside')
        write_text(theme, 'outside.ascx', '<div title="(%s)">\n' % MARKER)
        rc, out, err = run_guard(GUARD, '--theme-dir', str(theme), cwd=self.neutral)
        self.assertEqual(rc, 1, (out, err))
        self.assertIn('outside.ascx:1:', out)
        self.assertNotIn('Traceback', out + err)

    def test_empty_theme_dir_is_exit_4_nothing_measured(self):
        theme = self.theme()
        write_text(theme, 'notes.txt', MARKER + '\n')
        rc, out, err = run_guard(GUARD, '--theme-dir', str(theme), cwd=self.neutral)
        self.assertEqual(rc, 4, (out, err))
        self.assertIn('no served .ascx', err)
        self.assertNotIn('Traceback', out + err)

    def test_relative_theme_dir_resolves_against_repository_root_not_cwd(self):
        repo = self.tmp / 'fakerepo'
        (repo / 'tools').mkdir(parents=True)
        script = repo / 'tools' / GUARD.name
        shutil.copyfile(str(GUARD), str(script))
        write_text(repo, 'skins/t/t.ascx', '<div title="(%s)">\n' % MARKER)
        # A same-named tree next to the cwd must be ignored: the guard reads the repo root.
        write_text(self.neutral, 'skins/t/t.ascx', '<div>ok</div>\n')
        rc, out, err = run_guard(script, '--theme-dir', 'skins/t', cwd=self.neutral)
        self.assertEqual(rc, 1, (out, err))
        self.assertIn('skins/t/t.ascx:1:', out)

    def test_real_checkout_theme_is_clean_and_injected_marker_turns_red(self):
        if not REAL_THEME.is_dir():
            self.fail('real theme directory missing: %s' % REAL_THEME)
        served = sorted(p for p in REAL_THEME.rglob('*.ascx'))
        self.assertGreater(len(served), 0)
        rc, out, err = run_guard(GUARD, cwd=self.neutral)
        self.assertEqual(rc, 0, (out, err))
        self.assertNotIn('Traceback', out + err)
        found = re.search(r'OK: no .* in the (\d+) served \.ascx', out)
        self.assertIsNotNone(found, out)
        self.assertEqual(int(found.group(1)), len(served))

        # Inverse control: the pre-fix state (marker in a served .ascx) must be red.
        copy = self.theme('theme-copy')
        shutil.rmtree(str(copy))
        shutil.copytree(str(REAL_THEME), str(copy))
        target = sorted(copy.rglob('*.ascx'))[0]
        original = target.read_text(encoding='utf-8')
        target.write_text('<span title="(%s)">\n' % MARKER + original, encoding='utf-8', newline='\n')
        rel = target.relative_to(copy).as_posix()
        rc, out, err = run_guard(GUARD, '--theme-dir', str(copy), cwd=self.neutral)
        self.assertEqual(rc, 1, (out, err))
        self.assertRegex(out, re.escape(rel) + r':1: .*' + re.escape(MARKER))
        self.assertNotIn('Traceback', out + err)


if __name__ == '__main__':
    unittest.main(verbosity=2)
