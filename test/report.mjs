import assert from 'node:assert/strict'
import { mkdtemp, writeFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { auditReport } from '../lib/report.js'

const dir = await mkdtemp(join(tmpdir(), 'dsh-report-'))
try {
  const fitPath = join(dir, 'fit.json')
  await writeFile(fitPath, JSON.stringify({ method: 'ols', n: 1, estimates: [], diagnostics: [] }), 'utf8')

  const noFigure = join(dir, 'no-figure.md')
  await writeFile(noFigure, 'No numbers in this draft.\n', 'utf8')
  let result = await auditReport({ draftPath: noFigure, fitPath, minFigures: 2 })
  assert.equal(result.audit.ok, false)
  assert.equal(result.audit.reason, 'FIGURES_MISSING')
  assert.equal(result.audit.figures, 0)

  const twoFigures = join(dir, 'two-figures.md')
  await writeFile(twoFigures, '![a](a.png)\n\n![b](b.png)\n', 'utf8')
  result = await auditReport({ draftPath: twoFigures, fitPath, minFigures: 2 })
  assert.equal(result.audit.ok, true)
  assert.equal(result.audit.figures, 2)

  const untraced = join(dir, 'untraced.md')
  await writeFile(untraced, 'A fabricated value: 12345.\n', 'utf8')
  result = await auditReport({ draftPath: untraced, fitPath })
  assert.equal(result.audit.ok, false)
  assert.equal(result.audit.reason, 'NUMBER_UNTRACED')

  console.log('report gate tests: 3 passed')
} finally {
  await rm(dir, { recursive: true, force: true })
}
