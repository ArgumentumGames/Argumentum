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
- Backup copies (`*.ascx.bak`) are not served: `rglob('*.ascx')` does not return them.
  The committed `controls/theme-body.ascx.bak` still carries the text on lines 15 and 24
  and is expected to.
- The match is the literal, case-sensitive marker `change this in the theme-body.ascx`,
  line by line (see the limits below).

## Execution condition

- Python >= 3, standard library only, offline, **no artefact** (no `Target/`, no bundle,
  no `G:` drive, no API, no `dotnet`).
- Reads the `.ascx` files of the theme directory **of the checkout**; opens files
  read-only, writes nothing.
- Wired into CI by #2596: job `theme-example-text-guard` in
  `.github/workflows/python-tools-tests.yml` (sorted section, slot 35), which runs the
  guard on the checkout, then `tools/test_2585-theme-example-text-guard.py`.

## Exit codes — only 0 is a pass

| Code | Meaning | Output |
|---:|---|---|
| 0 | clean: at least one served `.ascx` was read, none carries the marker | `OK: no '<marker>' in the N served .ascx of <theme>` |
| 1 | the marker is present | `FAIL: K line(s) …` then one `path:line: text` per hit |
| 2 | theme directory missing | `ERROR: theme directory not found: <path>` (never a pass) |
| 3 | a served `.ascx` could not be read or decoded | `ERROR: cannot read <path>: <cause>` — named, no traceback; nothing measured there |
| 4 | no served `.ascx` under the theme directory | `ERROR: no served .ascx under <path>: nothing measured` |

Paths are printed relative to the repository root when inside it, absolute otherwise —
an absolute `--theme-dir` outside the repository is reported, not turned into a
`relative_to` traceback.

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
guard must return 1 naming `file:1`. Neutralising the marker in the guard makes 4 of the
10 tests fail (measured 17/12).

## Known limits of the marker (out of scope for #2585)

| Case | Guard output |
|---|---|
| Marker re-cased (`Change this…`) | 0 — literal, case-sensitive match |
| Marker paraphrased (`Theme-Body.ascx`) | 0 |
| Marker in a `.cshtml` file of the theme | 0 — only `.ascx` are served by this scope |
| Marker split across a line break | 0 — line-by-line match |

The perimeter is #2585's single marker in this single theme; it is not a generic theme
example-value guard. Four other example attributes in `Bootstrap 4 Instant` are #2592.

## References

- #2585 — the defect (logo tooltip), fixed by #2589
- #2596 — CI wiring, exit codes, named unreadable reports, this README
- #2592 — other example attributes in another theme
