/** Spawn the Python engine for stat_run. Pure Node. */

import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
import { readFile, mkdir } from 'node:fs/promises'
import { dirname } from 'node:path'

const execFileAsync = promisify(execFile)

export async function runEngine(options) {
  const {
    enginePath,
    pythonPath = 'python',
    pythonArgs = [],
    planPath,
    dataPath,
    outPath,
    signal,
    timeoutMs = 180000,
  } = options
  await mkdir(dirname(outPath), { recursive: true })
  try {
    const result = await execFileAsync(
      pythonPath,
      [...pythonArgs, enginePath, '--plan', planPath, '--data', dataPath, '--out', outPath],
      {
        timeout: timeoutMs,
        signal,
        maxBuffer: 16 * 1024 * 1024,
        env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' },
      },
    )
    const text = await readFile(outPath, 'utf8')
    return { fit: JSON.parse(text), stdout: result.stdout, stderr: result.stderr }
  } catch (error) {
    const stdout = typeof error.stdout === 'string' ? error.stdout.trim() : ''
    if (stdout !== '') {
      try {
        const parsed = JSON.parse(stdout)
        if (parsed?.error?.code) {
          throw new Error(`${parsed.error.code}: ${parsed.error.message}`)
        }
      } catch (parseError) {
        if (parseError instanceof Error && parseError.message.includes(':') && !parseError.message.startsWith('JSON')) {
          throw parseError
        }
      }
    }
    throw new Error(`ENGINE_FAILED: ${error.message}`)
  }
}
