# Contributing

## Layout

```
.
├── index.js                # tools + skill provider
├── lib/                    # Node helpers (profile, plan, run, report, python, paths)
├── registry/methods.json   # method registry
├── assets/engine/          # Python runner, common helpers, templates, charts
├── skills/stat-research/   # SKILL.md and references
├── test/                   # golden tests (not shipped in the npm package)
└── docs/ · locale/ · icon.svg
```

## Prerequisites

- Node.js ≥ 22
- Python ≥ 3.10 with `pip install -r requirements.txt`

## Run tests

```powershell
$env:DSH_STAT_PYTHON = "F:/path/to/python.exe"
npm test
```

Without `DSH_STAT_PYTHON`, the wrapper tries `python3`, `python`, then `py -3`.
The golden suite writes fixtures to a temporary directory and runs the packaged
engine; it does not touch the workspace.

## Change the engine

1. Edit `assets/engine/stat_run.py`, `common.py`, `charts.py`, or a module under `templates/`.
2. Add or update a case in `test/golden.py` when behavior changes.
3. Run `npm test`.
4. Bump `version` in `package.json` and add a `CHANGELOG.md` entry.

## Change a tool

1. Edit the definition in `index.js` and its helper under `lib/`.
2. Keep the output schema in sync; the model sees the declared schema.
3. Run `node test/run.mjs` and a real tool call in a new session.

## Release

```powershell
npm test
npm pack --dry-run
npm publish --access public
```

Do not commit `analysis/`, `figures/`, `.venv/`, `__pycache__/`, or packed
tarballs; `.gitignore` covers them.
