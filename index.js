/**
 * stat-research Host bundle: profiling, plan validation, engine execution,
 * and report number-lock. Zero dependencies; registered on ctx.tools.
 */

import { readFile } from 'node:fs/promises'
import { join, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { profileFile, profileSummary } from './lib/profile.js'
import { validatePlan } from './lib/plan.js'
import { runEngine } from './lib/run.js'
import { auditReport } from './lib/report.js'
import { resolvePython, checkDependencies } from './lib/python.js'
import { resolveWorkspacePath } from './lib/paths.js'

export const name = 'stat-research'
export const inject = ['tools', 'skills', 'sessions']

const text = (value) => [{ type: 'text', text: String(value) }]

function parseSkill(raw) {
  const match = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?/.exec(raw)
  if (!match) throw new Error('stat-research: SKILL.md has no frontmatter')
  const body = raw.slice(match[0].length).trim()
  const line = match[1].split(/\r?\n/).find(item => item.trimStart().startsWith('description:'))
  let description = line ? line.slice(line.indexOf(':') + 1).trim() : ''
  if ((description.startsWith('"') && description.endsWith('"'))
    || (description.startsWith("'") && description.endsWith("'"))) {
    description = description.slice(1, -1)
  }
  if (description === '') throw new Error('stat-research: SKILL.md has no description')
  return { description, content: body }
}

const profileParameters = {
  type: 'object',
  properties: {
    path: { type: 'string', description: 'Absolute path to a CSV or TSV file.' },
    has_header: { type: 'boolean', description: 'Treat the first row as headers. Default true.' },
    out_path: { type: 'string', description: 'Where to write profile.json. Default analysis/01_data/profile.json.' },
    max_rows: { type: 'integer', description: 'Maximum data rows to profile. Default 200000.' },
  },
  required: ['path'],
  additionalProperties: false,
}

const profileOutput = {
  type: 'object',
  properties: {
    ok: { type: 'boolean' },
    rows: { type: 'integer' },
    cols: { type: 'integer' },
    profile_path: { type: 'string' },
    summary: { type: 'string' },
  },
  required: ['ok', 'summary'],
  additionalProperties: true,
}

const planParameters = {
  type: 'object',
  properties: {
    task_profile: { type: 'string', enum: ['A1', 'A2', 'A3', 'A4', 'A5', 'A6', 'A7', 'A8', 'A9'] },
    method: { type: 'string', description: 'method_id from registry/methods.json.' },
    parameters: {
      type: 'object',
      properties: {
        outcome: { type: 'string' },
        group: { type: 'string' },
        factors: { type: 'array', items: { type: 'string' } },
        covariates: { type: 'array', items: { type: 'string' } },
        interaction: { type: 'boolean' },
        type: { type: 'integer' },
        posthoc: { type: 'string' },
        mse: { type: 'number' },
        df: { type: 'integer' },
        predictors: { type: 'array', items: { type: 'string' } },
        alpha: { type: 'number' },
      },
      additionalProperties: true,
    },
    rationale: { type: 'string', description: 'Why this method; must cite at least one number from the profile.' },
  },
  required: ['task_profile', 'method', 'parameters', 'rationale'],
  additionalProperties: false,
}

const planOutput = {
  type: 'object',
  properties: {
    decision: { type: 'string' },
    method: { type: 'string' },
    code: { type: 'string' },
    message: { type: 'string' },
    warnings: { type: 'array', items: { type: 'object', properties: {}, additionalProperties: true } },
  },
  required: ['decision'],
  additionalProperties: true,
}

const runParameters = {
  type: 'object',
  properties: {
    plan_path: { type: 'string', description: 'Path to plan JSON.' },
    data_path: { type: 'string', description: 'Path to cleaned CSV.' },
    out_path: { type: 'string', description: 'Where to write fit.json. Default analysis/03_fit/fit.json.' },
    python_path: { type: 'string', description: 'Python executable. Default from plugin config or "python".' },
    engine_path: { type: 'string', description: 'Override the packaged stat_run.py path.' },
    timeout_ms: { type: 'integer', description: 'Default 180000.' },
  },
  required: ['plan_path', 'data_path'],
  additionalProperties: false,
}

const runOutput = {
  type: 'object',
  properties: {
    ok: { type: 'boolean' },
    method: { type: 'string' },
    n: { type: 'integer' },
    fit_path: { type: 'string' },
    summary: { type: 'string' },
    python: { type: 'string' },
    python_version: { type: 'string' },
  },
  required: ['ok', 'summary'],
  additionalProperties: true,
}

const reportParameters = {
  type: 'object',
  properties: {
    draft_path: { type: 'string', description: 'Markdown draft to audit.' },
    fit_path: { type: 'string', description: 'fit.json produced by stat_run.' },
    out_path: { type: 'string', description: 'Optional audit JSON path.' },
    allow_numbers: {
      type: 'array',
      items: { type: 'number' },
      description: 'Structural numbers allowed without a fit source (e.g. alpha, 95).',
    },
    min_figures: {
      type: 'integer',
      description: 'Minimum embedded figures; use 2 for management reports.',
    },
  },
  required: ['draft_path', 'fit_path'],
  additionalProperties: false,
}

const reportOutput = {
  type: 'object',
  properties: {
    ok: { type: 'boolean' },
    checked: { type: 'integer' },
    figures: { type: 'integer' },
    min_figures: { type: 'integer' },
    reason: { type: 'string' },
    untraced: { type: 'array', items: { type: 'string' } },
    table: { type: 'string' },
    audit_path: { type: 'string' },
  },
  required: ['ok', 'checked'],
  additionalProperties: true,
}

export function apply(ctx, config = {}) {
  const preferredPython = config.pythonPath
  const enginePath = config.enginePath ?? fileURLToPath(new URL('./assets/engine/stat_run.py', import.meta.url))
  const requirementsPath = fileURLToPath(new URL('./requirements.txt', import.meta.url))
  const skillsRoot = config.skillsRoot ?? fileURLToPath(new URL('./skills/', import.meta.url))
  const workspaceRootFor = (exec) => {
    if (config.workspaceRoot) return config.workspaceRoot
    const session = exec?.agent?.id ? ctx.sessions?.get(exec.agent.id) : undefined
    return session?.header?.cwd ?? session?.cwd ?? process.cwd()
  }

  ctx.skills.registerProvider(() => ({
    name: 'dsh-stat-research',
    async list(options) {
      const dir = join(skillsRoot, 'stat-research')
      const locator = join(dir, 'SKILL.md')
      const raw = await readFile(locator, { encoding: 'utf8', signal: options?.signal })
      const { description } = parseSkill(raw)
      return {
        candidates: [{
          name: 'stat-research',
          description,
          invocation: { modelInvocable: true, userInvocable: true },
          provider: 'dsh-stat-research',
          source: 'bundled',
          rank: 600,
          resourceBase: { kind: 'directory', path: dir.split(sep).join('/') },
          locator,
        }],
        complete: true,
      }
    },
    async get(candidate, options) {
      const raw = await readFile(candidate.locator, { encoding: 'utf8', signal: options?.signal })
      const { content } = parseSkill(raw)
      const { rank: _rank, locator: _locator, ...summary } = candidate
      return { ...summary, content }
    },
  }))

  ctx.tools.register({
    name: 'stat_profile',
    description:
      'Profile a CSV/TSV dataset before analysis: row/column counts, inferred types, missing rates, duplicate rows, IQR outliers, sentinel codes, and a SHA-256 fingerprint. Writes profile.json and returns a short summary. Does not modify data.',
    parameters: profileParameters,
    output: {
      schema: profileOutput,
      render: (_args, value) => text(`${value.summary}\nprofile: ${value.profile_path}`),
    },
    async execute(args, exec) {
      const outPath = resolveWorkspacePath(workspaceRootFor(exec), args.out_path ?? 'analysis/01_data/profile.json')
      const profile = await profileFile({
        path: args.path,
        hasHeader: args.has_header !== false,
        outPath,
        maxRows: args.max_rows,
      })
      return {
        ok: true,
        rows: profile.dataset.rows,
        cols: profile.dataset.cols,
        profile_path: outPath,
        summary: profileSummary(profile),
        issues: profile.issues,
        sha256: profile.dataset.sha256,
      }
    },
  })

  ctx.tools.register({
    name: 'stat_plan',
    description:
      'Validate a proposed statistical method against the method registry and task profile. Returns approved, approved_with_warning, or rejected with a code, message, and alternatives. Rejects methods outside the registry, profile mismatches, missing parameters, and rationales that cite no data number.',
    parameters: planParameters,
    output: {
      schema: planOutput,
      render: (_args, value) => text(JSON.stringify(value, null, 2)),
    },
    async execute(args) {
      return validatePlan({
        task_profile: args.task_profile,
        method: args.method,
        parameters: args.parameters,
        rationale: args.rationale,
      })
    },
  })

  ctx.tools.register({
    name: 'stat_run',
    description:
      'Run one analysis plan through the packaged Python engine and return structured fit.json plus a short summary. Auto-detects python3/python/py or uses config.pythonPath / DSH_STAT_PYTHON; requires pandas, numpy, scipy (statsmodels for regression, matplotlib for charts). Supports descriptive, t tests, Mann-Whitney, Wilcoxon, correlation, one-way/Welch ANOVA, factorial ANOVA (one or more factors via a formula, including interactions), LSD/Tukey pairwise (optionally with a model MSE), OLS, logit, Poisson, and DiD. Never runs free-form code; the plan selects a method and parameters only.',
    parameters: runParameters,
    output: {
      schema: runOutput,
      render: (_args, value) => text(`${value.summary}\nfit: ${value.fit_path}\npython: ${value.python ?? ''} ${value.python_version ?? ''}`),
    },
    async execute(args, exec) {
      const outPath = resolveWorkspacePath(workspaceRootFor(exec), args.out_path ?? 'analysis/03_fit/fit.json')
      const plan = JSON.parse(await readFile(args.plan_path, 'utf8'))
      const python = await resolvePython(args.python_path ?? preferredPython)
      const packages = ['pandas', 'numpy', 'scipy']
      if (['ols', 'logit', 'poisson', 'did'].includes(plan.method)) packages.push('statsmodels')
      const deps = await checkDependencies(python, packages)
      if (!deps.ok) {
        throw new Error(
          `PYTHON_DEPS_MISSING: ${python.command} cannot import ${packages.join(', ')}. `
          + `Install with "${python.command} -m pip install -r ${requirementsPath}" `
          + `or set config.pythonPath to an environment that has them. Detail: ${deps.message}`,
        )
      }
      const { fit } = await runEngine({
        enginePath: args.engine_path ?? enginePath,
        pythonPath: python.command,
        pythonArgs: python.args,
        planPath: args.plan_path,
        dataPath: args.data_path,
        outPath,
        timeoutMs: args.timeout_ms,
        signal: exec?.signal,
      })
      const estimates = Array.isArray(fit.estimates) ? fit.estimates.length : 0
      const diagnostics = Array.isArray(fit.diagnostics) ? fit.diagnostics.length : 0
      return {
        ok: true,
        method: fit.method,
        n: fit.n,
        fit_path: outPath,
        summary: `method=${fit.method} n=${fit.n} estimates=${estimates} diagnostics=${diagnostics}`,
        diagnostics: fit.diagnostics,
        warnings: fit.warnings,
        python: [python.command, ...python.args].join(' '),
        python_version: python.version,
      }
    },
  })

  ctx.tools.register({
    name: 'stat_report',
    description:
      'Audit a Markdown report against fit.json: every number in the draft must trace to a number in fit.json (or an explicitly allowed structural number), and optionally require a minimum number of embedded figures (use min_figures=2 for management reports). Returns a standard results table. Returns ok=false with untraced numbers or FIGURES_MISSING.',
    parameters: reportParameters,
    output: {
      schema: reportOutput,
      render: (_args, value) => text(
        value.ok
          ? `number lock passed: ${value.checked} numbers checked, ${value.figures} figures\n\n${value.table}`
          : value.reason === 'FIGURES_MISSING'
            ? `report rejected: ${value.figures} figures, minimum ${value.min_figures}\n\n${value.table}`
            : `number lock failed: untraced ${value.untraced.join(', ')}\n\n${value.table}`,
      ),
    },
    async execute(args, exec) {
      const { audit, table } = await auditReport({
        draftPath: args.draft_path,
        fitPath: args.fit_path,
        outPath: args.out_path ? resolveWorkspacePath(workspaceRootFor(exec), args.out_path) : undefined,
        allowNumbers: args.allow_numbers,
        minFigures: args.min_figures,
      })
      return { ...audit, table }
    },
  })
}
