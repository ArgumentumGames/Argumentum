#!/usr/bin/env python3
"""Tests for tools/2585-theme-example-text-guard.py (#2585, wired into CI by #2596).

Standard library only, offline, no artefact. Synthetic theme trees are built in
a temporary directory; one witness runs the guard on the real checkout and then
on a copy of the served theme where the marker is injected -- the inverse
control: the pre-fix state (marker in a served .ascx) must turn the guard red.

Measured perimeter of the guard (17/12, see #2596): the marker is matched
literally, case-sensitively, line by line; a paraphrased or re-cased
instruction, a marker split across two lines, a .cshtml file, or a *.ascx.bak
backup are not hits. The last two are by scope and asserted below; the others
are documented in the guard's docstring and left unpinned so a future widening
does not have to fight a test.
"""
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
    proc = subprocess.run([sys.executable, '-I', str(script)] + list(args),
                          cwd=str(cwd) if cwd else None,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True)
    return proc.returncode, proc.stdout, proc.stderr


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

    def test_marker_match_is_literal_and_case_sensitive(self):
        theme = self.theme()
        write_text(theme, 'a.ascx', '<div title="(Change this in the theme-body.ascx)">\n')
        rc, out, err = run_guard(GUARD, '--theme-dir', str(theme), cwd=self.neutral)
        self.assertEqual(rc, 0, (out, err))
        self.assertIn('1 served .ascx', out)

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
