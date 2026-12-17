# `2585-theme-example-text-guard.py` — served theme example-text guard (#2585, wired by #2596)

Read-only guard: the served `.ascx` files of the `2shineBS5` theme must not carry the
theme's example tooltip instruction again. On the live site the navbar brand `title`
read `2shine DNN BS5 2sxc (change this in the theme-body.ascx)` in all eight languages
(#2585, fixed by #2589).

## Scope

- Every `.ascx` under the theme directory, recursively — default
  `DNNPlatform/Portals/_default/Skins/2shineBS5` (12 served `.ascx` measured 17/12 on
  `master`), relative to the repository root (the parent of `tools/`), or the path given
  by `--theme-dir`. A relative `--theme-dir` is resolved against the repository root,
  never against the current directory.
- Nothing else is read: the four `nav/*/template.cshtml` of the theme are outside the scope
  (`.ascx` only); none carried the marker on 17/12 (`git grep -i` on the theme).
- The tree is walked with `os.walk` and an `onerror` collector: a directory that cannot be
  listed is named (`ERROR: cannot list <path>: <cause>`) and the guard answers 3 — never
  skipped silently. At the previous head `bfa09093`, `Path.rglob` swallowed the `OSError`
  (measured 17/12 on Python 3.13.16) and the guard answered `OK … in the 2 served .ascx`
  while a served `.ascx` carrying the marker sat in the sub-directory it had never read.
  Linked folders are not descended, as `rglob(recurse_symlinks=False)` did not; the
  extension keeps the platform's case rule (`fnmatch`, as the earlier glob had).
- Backup copies (`*.ascx.bak`) are not served: the `*.ascx` name match does not take them.
  The committed `DNNPlatform/Portals/_default/Skins/2shineBS5/controls/theme-body.ascx.bak`
  still carries the text on lines 15 and 24 and is expected to.
- The match is the literal, case-sensitive marker `change this in the theme-body.ascx`,
  line by line (see the limits below).

## Execution condition

- Python >= 3, standard library only, offline, **no artefact** (no `Target/`, no bundle,
  no `G:` drive, no API, no `dotnet`).
- Reads the `.ascx` files of the theme directory **of the checkout**; opens files
  read-only, writes nothing.
- Wired into CI by #2596: job `theme-example-text-guard` in
  `.github/workflows/python-tools-tests.yml` (sorted section, slot 35). The step
  **captures** the guard's exit code (`python -I … && rc=0 || rc=$?`), prints the line
  `guard exit=N (…)` on every outcome, makes that code the job's own, and runs
  `tools/test_2585-theme-example-text-guard.py` only when the guard is clean — a red suite
  makes the job red all the same. A single-line `run:` with `; rc=$?` stopped at the first
  non-zero code under GitHub's `bash -e`, so the `guard exit=N` line was printed only when
  the guard was green (measured 17/12 on six scenarios replayed under
  `bash --noprofile --norc -eo pipefail`: clean, marker served, theme directory missing,
  unreadable `.ascx`, no `.ascx`, red suite).

## Exit codes — only 0 is a pass

| Code | Meaning | Output |
|---:|---|---|
| 0 | clean: at least one served `.ascx` was read, none carries the marker | `OK: no '<marker>' in the N served .ascx of <theme>` |
| 1 | the marker is present | `FAIL: K line(s) …` then one `path:line: text` per hit |
| 2 | theme directory missing | `ERROR: theme directory not found: <path>` (never a pass) |
| 3 | a served `.ascx` could not be read or decoded, or a directory could not be listed | `ERROR: cannot read <path>: <cause>` / `ERROR: cannot list <dir>: <cause>` — named, no traceback; nothing measured there |
| 4 | no served `.ascx` under the theme directory | `ERROR: no served .ascx under <path>: nothing measured` |

Paths are printed relative to the repository root when inside it, absolute otherwise —
an absolute `--theme-dir` outside the repository is reported, not turned into a
`relative_to` traceback. The hits are listed sorted by path, then line number. When the
marker is present and a served `.ascx` is unreadable — or a directory could not be listed —
in the same run, the guard answers 1 and still names the unreadable path on stderr: the
defect that is seen outranks the reading or listing incident.

## Usage

```bash
python -I tools/2585-theme-example-text-guard.py
python -I tools/2585-theme-example-text-guard.py --theme-dir DNNPlatform/Portals/_default/Skins/2shineBS5
python -I tools/test_2585-theme-example-text-guard.py
```

The test suite is std-lib only, offline, no artefact: synthetic theme trees in a
temporary directory, a check that a relative `--theme-dir` resolves against the
repository root, the real checkout (clean, count of served `.ascx` compared to the tree),
and the inverse control — the marker is injected into a copy of the served theme and the
guard must return 1 naming `file:1`. Four cases pin what the first ten left open: a
carrier next to an unreadable file answers 1 and still names the unreadable one (the
precedence of the exit-code table), the hits are listed in path order whatever order the
walker yields them (the suite hands `scan()` a walker of its own), the limits below give 0,
and a sub-directory whose listing is refused — `os.scandir` raising `PermissionError` for
that one directory, injected in a fresh interpreter — answers 3 and is named, never skipped
silently; the same injection played against the previous head returned 0 with `OK … in the
1 served .ascx` (measured 17/12). Neutralising the marker in the guard makes 7 of the 14
tests fail (measured 17/12); eleven mutants of the guard measured at the previous head —
among them `if hits and not unreadable:` and an unsorted traversal, both of which survived
the ten-test suite — are each killed by at least one case; two more mutants of the walk —
dropping `onerror`, and an `onerror` that collects nothing — are killed by the new case.

## Known limits of the marker (out of scope for #2585)

| Case | Guard output |
|---|---|
| Marker re-cased (`Change this in the theme-body.ascx`) | 0 — literal, case-sensitive match |
| Marker reworded (`change this in the theme-body file`) | 0 — a literal, not a pattern |
| Marker split across a line break (`change this in the` / `theme-body.ascx`) | 0 — line-by-line match |
| Marker in a `.cshtml` file of the theme | 0 — only `.ascx` are read |

Each line is asserted by the suite as the guard behaves today — a characterization, not a
wish: a widening of the match turns a test red and is a decision that updates this table in
the same change.

The perimeter is #2585's single marker in this single theme; it is not a generic theme
example-value guard. Four other example attributes in `Bootstrap 4 Instant` are #2592.

## References

- #2585 — the defect (logo tooltip), fixed by #2589
- #2596 — CI wiring, exit codes, named unreadable reports, this README
- #2592 — other example attributes in another theme
