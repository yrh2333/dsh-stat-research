<p align="center">
  <img src="docs/readme-hero.svg" width="100%" alt="stat-research pipeline: data and request, profile, plan, run, report">
</p>

# dsh-stat-research

<p align="center"><b>Statistical analysis with numbers that can be traced, not guessed.</b></p>

<p align="center">
  English · <a href="./README_ZH.md">简体中文</a>
</p>

<p align="center">
  <img alt="npm version" src="https://img.shields.io/npm/v/dsh-stat-research">
  <img alt="npm downloads" src="https://img.shields.io/npm/dm/dsh-stat-research">
  <img alt="DSH" src="https://img.shields.io/badge/DSH-0.2.2--rc.3%2B-4d6bfe">
  <img alt="Node" src="https://img.shields.io/badge/Node-22%2B-339933">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB">
  <img alt="license" src="https://img.shields.io/badge/license-MIT-green">
</p>

A DeepSeek Harness **skill + bundle** for statistical research. It profiles the data, validates the method, runs a fixed Python engine, and locks every report number to the result file.

- **Skill** — routing, questions, five-stage workflow, report rules.
- **Tools** — `stat_profile`, `stat_plan`, `stat_run`, `stat_report`.
- **Engine** — 15 methods, 5 chart types, `manifest.json`.

---

## Why

| | |
|---|---|
| **Numbers come from execution** | Reports render values from `fit.json`; a draft with an untraced number is rejected. |
| **Methods are gated** | The registry admits 14 methods and rejects unknown or profile-mismatched ones with alternatives. |
| **Assumptions are checked** | Diagnostics return `pass` / `warn` / `fail`; a hard failure blocks inference instead of producing a number. |
| **Everything is reproducible** | `manifest.json` records data, fit and engine hashes, package versions and the seed. |

## Install

### Desktop

Open **Plugins → Add plugin**, then enter the package name or choose this repository directory:

```text
dsh-stat-research
```

### CLI

```sh
dsh plugin --profile web add dsh-stat-research
```

Replace `web` with your profile name (`desktop` for the desktop app). For a local checkout, add its directory instead:

```sh
dsh plugin --profile web add /path/to/dsh-stat-research
```

### Requirements

- DeepSeek Harness **0.2.2-rc.3+**, Node.js **22+**
- Python **3.10+** with the engine dependencies:

```sh
python -m pip install pandas numpy scipy statsmodels matplotlib
```

`stat_run` resolves Python in this order: `python_path` argument → `config.pythonPath` → `DSH_STAT_PYTHON` → `python3` → `python` → `py -3`. Missing Python returns `PYTHON_NOT_FOUND`; missing packages return `PYTHON_DEPS_MISSING` with the install command.

## Quick start

Give the agent a data file and a goal:

> Profile `data.csv`, compare the groups, and produce a statistical report plus a management brief.

The skill then calls:

1. `stat_profile` — writes `profile.json` with types, missing rates, duplicates, outliers and a SHA-256 fingerprint.
2. `stat_plan` — validates the method, profile, parameters and evidence-bearing rationale.
3. `stat_run` — runs the engine; writes `fit.json`, `figures/` and `manifest.json`.
4. `stat_report` — audits the draft and returns a standard results table.

## Methods

| Family | Methods |
|---|---|
| Summary | `descriptive` |
| Compare groups | `t_test`, `welch_t`, `paired_t`, `mann_whitney`, `wilcoxon`, `one_way_anova`, `welch_anova`, `anova` (multi-factor / interaction / ANCOVA), `pairwise` (LSD / Tukey, optional model MSE) |
| Association | `correlation` (Pearson / Spearman) |
| Regression / GLM | `ols`, `logit`, `poisson` |
| Causal | `did` (HC3 or cluster SE) |

## Tools

| Tool | What it does |
|---|---|
| `stat_profile` | CSV/TSV profile; writes `profile.json`; never modifies the source. |
| `stat_plan` | Registry check: method, task profile, required parameters, rationale with a data number. |
| `stat_run` | Fixed engine execution; no free-form code; timeout and dependency preflight. |
| `stat_report` | Number lock: every draft number must trace to `fit.json`; returns a results table. |

## Charts

Group means with 95% CI · coefficient forest · residual Q–Q + residual-vs-fitted · logistic calibration · association scatter. Charts are optional: a failure records `CHARTS_FAILED` and does not block the analysis.

## Configuration

| Field | Default | Meaning |
|---|---|---|
| `pythonPath` | auto-detect | Python interpreter |
| `enginePath` | packaged `assets/engine/stat_run.py` | Engine script |
| `skillsRoot` | packaged `skills/` | Skill directory |
| `workspaceRoot` | session cwd | Outputs must stay inside; escapes return `OUTSIDE_WORKSPACE` |

## How it works

```
data + request
  → profile (facts, SHA-256)
  → plan (registry, rationale)
  → run (fit, diagnostics, charts, manifest)
  → report (number lock, statistical + management)
```

The skill owns sequencing, questions and narrative. The tools own validation, execution and number provenance. A plan cannot reach an engine that does not implement its method; a report cannot include a number that is not in `fit.json`.

## Compatibility

| Component | Requirement |
|---|---|
| DeepSeek Harness | `>= 0.2.2-rc.3` |
| Node.js | `>= 22` |
| Python | `>= 3.10` |
| Python packages | pandas, numpy, scipy, statsmodels, matplotlib |

## Security and limits

- The engine accepts a registry method and parameters; it never runs free-form model code.
- Outputs are confined to `workspaceRoot`; inputs may be read from any path the OS user can access.
- Unsupported in 0.6: panel/mixed models, control charts, reliability/factor models, IV/RDD, complex survey weights, multiple imputation.
- `stat_profile` reads CSV/TSV only; the engine can also read Excel/Parquet/Stata/SPSS when the matching pandas extras are installed.
- The plugin runs with the Harness process permissions; tool approval does not sandbox plugin code. See [SECURITY.md](./SECURITY.md).

## Documentation

| Document | Covers |
|---|---|
| [SKILL.md](./skills/stat-research/SKILL.md) | Workflow, routing, report rules |
| [docs/DETAIL.md](./docs/DETAIL.md) | Plugin detail page |
| [CHANGELOG.md](./CHANGELOG.md) | Release history |
| [CONTRIBUTING.md](./CONTRIBUTING.md) | Layout, tests, release |
| [SECURITY.md](./SECURITY.md) | Permissions and boundaries |
| [test/README.md](./test/README.md) | Golden tests and expected-value sources |

## Development

```sh
$env:DSH_STAT_PYTHON = "F:/path/to/python.exe"   # PowerShell
npm test                                          # 3 report gates + 19 golden tests
npm pack                                          # 37 entries, ~48 KB
```

The repository is publish-ready: `package.json` points at the final paths, `test/` stays out of the npm package, and `CHANGELOG.md` ships with it.

## License

MIT. Built for the [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) ecosystem.
