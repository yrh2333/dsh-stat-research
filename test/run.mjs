import { spawn } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { resolvePython, checkDependencies } from '../lib/python.js'

const root = fileURLToPath(new URL('..', import.meta.url))

const jsTests = spawn(process.execPath, ['test/report.mjs'], { cwd: root, stdio: 'inherit' })
await new Promise((resolve, reject) => {
  jsTests.on('exit', code => code === 0 ? resolve() : reject(new Error(`report gate tests failed (${code})`)))
})

try {
  const python = await resolvePython(process.env.DSH_STAT_PYTHON)
  const deps = await checkDependencies(python, ['pandas', 'numpy', 'scipy', 'statsmodels'])
  if (!deps.ok) {
    console.error(`golden tests need ${deps.missing.join(', ')}: ${deps.message}`)
    process.exit(1)
  }
  console.log(`golden tests with ${python.command} ${python.version}`)
  const child = spawn(python.command, [...python.args, 'test/golden.py'], {
    cwd: root,
    stdio: 'inherit',
    env: { ...process.env, PYTHONDONTWRITEBYTECODE: '1' },
  })
  child.on('exit', code => process.exit(code ?? 1))
} catch (error) {
  console.error(error.message)
  process.exit(1)
}
