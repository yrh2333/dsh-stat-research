# Changelog

All notable changes to `dsh-stat-research` are recorded here. Versions follow
semantic versioning; DSH compatibility is declared in `package.json`.

## 0.7.1

- Fix factorial ANOVA when a factor is named `A`, `B` or `C`: internally rename columns so `C` does not shadow patsy's `C()` helper.
- Add a three-factor golden test (`A/B/C`) covering the Tutorial 3 / 6-2 design.

## 0.7.0

- Add the factorial `anova` family (one/multi-factor, interactions, covariates, Type I/II/III) as the first composed method: OLS design matrix + ANOVA table + partial eta squared + diagnostics.
- Allow `pairwise` to consume an external model `mse`/`df`, so Tukey can use the factorial error term.
- Add the Method Synthesis Protocol (`references/method-synthesis.md`), method cards, G7–G10 gates and a two-way ANOVA card.
- Golden tests now cover two-way interaction, two-way no-interaction and model-MSE Tukey (18 total).

## 0.6.4

- Rewrite the management-report contract around the decision-maker reader: mandatory skeleton, ≥2 figures, figure-level "how to read / what it means", chart selection matrix, language and number rules.
- Add the G6 visual gate: `stat_report` accepts `min_figures` and returns `FIGURES_MISSING` when a management report has too few embedded figures.
- Add `test/report.mjs` covering the number lock, the figure gate and the untraced-number path.

## 0.6.3

- Refresh the npm package README: remove the stale staged-review note and keep the npm badges. No runtime changes.

## 0.6.2

- Rewrite the README in English (`README.md`) and Simplified Chinese (`README_ZH.md`), following the structure of high-star DSH plugins: badges, hero, install paths, quick start, methods, tools, compatibility, security and documentation.
- Add `docs/readme-hero.svg` and ship `README_ZH.md` in the npm package.
- Published as `dsh-stat-research@0.6.2` on npm.

## 0.6.1

- Engine sets `sys.dont_write_bytecode = True` so imports of `common`/`templates` never create `__pycache__` inside the package.

## 0.6.0

- Add `pairwise` (Fisher LSD / Tukey HSD) after one-way ANOVA.
- Fix `stat_plan` rejecting `correlation` plans: the nested parameter schema no longer requires `outcome`.
- Preflight statsmodels for `poisson` and `did` as well as `ols`/`logit`.
- Fix workspace path comparison on POSIX (case folding is now Windows-only).

## 0.5.0

- Add 13 golden tests (`test/golden.py`, `test/run.mjs`) covering all methods and one error path.
- Add standard repository files: `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, `.editorconfig`.
- Add `npm test` entry that resolves Python and runs the golden suite.
- Declare `engines.node >= 22`.

## 0.4.2

- Prevent `__pycache__` in the package: engine subprocesses run with `PYTHONDONTWRITEBYTECODE=1`.

## 0.4.1

- Output path allowlist: `workspaceRoot` defaults to the session cwd; escapes return `OUTSIDE_WORKSPACE`.

## 0.4.0

- Split the engine into `common.py` + `templates/` modules.
- Add five methods: Mann-Whitney, Wilcoxon, Welch ANOVA, Poisson, DiD.
- Add chart layer and `manifest.json`.

## 0.3.0

- Merge the skill and the plugin into one repository.
- Add the built-in skill provider.
- Package metadata for npm and the plugin market.

## 0.2.0

- Remove machine-specific paths; auto-detect Python; add `requirements.txt` and dependency preflight.

## 0.1.0

- First installable bundle: profiling, plan validation, engine execution, report number lock.
