/** Portable Python discovery for stat_run. No machine-specific paths. */

import { execFile } from 'node:child_process'
import { promisify } from 'node:util'

const execFileAsync = promisify(execFile)

const PROBE = 'import sys; print("%d.%d" % sys.version_info[:2])'

const CANDIDATES = [
  { command: 'python3', args: [] },
  { command: 'python', args: [] },
  { command: 'py', args: ['-3'] },
]

/**
 * Pick the first Python that can start. Order: explicit preference, then
 * DSH_STAT_PYTHON, then python3/python/py. Throws PYTHON_NOT_FOUND.
 */
export async function resolvePython(preferred) {
  const candidates = []
  const seen = new Set()
  const add = (candidate) => {
    if (candidate === undefined || candidate === null || candidate === '') return
    const key = `${candidate.command}\u0000${candidate.args.join(' ')}`
    if (seen.has(key)) return
    seen.add(key)
    candidates.push(candidate)
  }
  if (typeof preferred === 'string' && preferred.trim() !== '') add({ command: preferred.trim(), args: [] })
  if (typeof process.env.DSH_STAT_PYTHON === 'string' && process.env.DSH_STAT_PYTHON.trim() !== '') {
    add({ command: process.env.DSH_STAT_PYTHON.trim(), args: [] })
  }
  for (const candidate of CANDIDATES) add(candidate)

  const failures = []
  for (const candidate of candidates) {
    try {
      const { stdout } = await execFileAsync(
        candidate.command,
        [...candidate.args, '-c', PROBE],
        { timeout: 10000, maxBuffer: 1024 * 1024 },
      )
      const version = String(stdout).trim()
      const major = Number(version.split('.')[0])
      if (Number.isFinite(major) && major >= 3) {
        return { ...candidate, version }
      }
      failures.push(`${candidate.command}: Python ${version}`)
    } catch (error) {
      failures.push(`${candidate.command}: ${error.code ?? error.message}`)
    }
  }
  throw new Error(
    'PYTHON_NOT_FOUND: no usable Python 3. Install Python 3.10+ and set config.pythonPath or DSH_STAT_PYTHON. '
    + `Tried: ${failures.join('; ')}`,
  )
}

/** Check that the engine's runtime imports exist. Returns {ok, missing, message}. */
export async function checkDependencies(python, packages = ['pandas', 'numpy', 'scipy']) {
  const code = `import ${packages.join(', ')}`
  try {
    await execFileAsync(python.command, [...python.args, '-c', code], {
      timeout: 30000,
      maxBuffer: 1024 * 1024,
    })
    return { ok: true, missing: [] }
  } catch (error) {
    return {
      ok: false,
      missing: packages,
      message: String(error.stderr ?? error.message ?? error).trim().split('\n').slice(-3).join(' '),
    }
  }
}
