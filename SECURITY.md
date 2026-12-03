# Security

## What this plugin does

`dsh-stat-research` runs inside the DeepSeek Harness Host process. It registers
four tools and a skill provider. Its Python engine is spawned as a child
process with the Python interpreter you configure.

A plugin runs with the same operating-system permissions as the Harness
process. It can read files and use credentials the process can access. Tool
approval does not sandbox plugin code.

## Boundaries implemented here

- The engine accepts a fixed method registry and parameters; it does not run
  free-form model code.
- `stat_run` resolves Python and checks imports before execution.
- Output paths must stay inside the session workspace; escapes return
  `OUTSIDE_WORKSPACE`.
- Engine subprocesses run with `PYTHONDONTWRITEBYTECODE=1` and a timeout.
- `stat_report` only reads a draft and a fit file; it does not execute code.

## Known limits

- Input files may be read from any path the process can access; the allowlist
  applies to outputs.
- The Python environment is external. Install dependencies from a trusted
  source and pin versions in production.
- The plugin does not audit third-party packages in your Python environment.

## Reporting

Open an issue in the repository with the version, a minimal reproduction, and
the expected/actual behavior. Do not include credentials or private data.
