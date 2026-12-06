/** Number lock and results table for stat_report. Pure Node. */

import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { dirname } from 'node:path'

function flattenNumbers(value, out = []) {
  if (typeof value === 'number' && Number.isFinite(value)) out.push(value)
  else if (Array.isArray(value)) for (const item of value) flattenNumbers(item, out)
  else if (value !== null && typeof value === 'object') {
    for (const item of Object.values(value)) flattenNumbers(item, out)
  }
  return out
}

function extractNumbers(text) {
  const found = []
  const pattern = /-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g
  let match
  while ((match = pattern.exec(text)) !== null) {
    const value = Number(match[0])
    if (Number.isFinite(value)) found.push({ raw: match[0], value })
  }
  return found
}

function matches(value, candidates) {
  return candidates.some((candidate) => {
    const diff = Math.abs(value - candidate)
    return diff <= 1e-6 || diff <= Math.abs(candidate) * 0.005 || diff <= 0.0005
  })
}

function fmt(value, digits = 4) {
  if (typeof value !== 'number' || !Number.isFinite(value)) return ''
  return Number(value.toFixed(digits)).toString()
}

function fmtP(value) {
  if (typeof value !== 'number' || !Number.isFinite(value)) return ''
  if (value < 0.0001) return value.toExponential(2)
  return String(Number(value.toPrecision(4)))
}

export function resultsTable(fit) {
  const estimates = Array.isArray(fit?.estimates) ? fit.estimates : []
  if (estimates.length === 0) return '（无估计值）'
  const anova = estimates.some(item => typeof item.f === 'number' && item.estimate === undefined)
  if (anova) {
    const rows = estimates.map((item) => {
      const effect = item.effect_size
        ? `${item.effect_size.name}=${fmt(item.effect_size.value, 3)}`
        : ''
      const df = Array.isArray(item.df) ? item.df.join(', ') : ''
      return `| ${item.term ?? ''} | ${fmt(item.f)} | ${df} | ${fmtP(item.p)} | ${effect} |`
    })
    return [
      '| term | F | df | p | effect_size |',
      '| --- | --- | --- | --- | --- |',
      ...rows,
    ].join('\n')
  }
  const columns = ['term', 'estimate', 'se', 'ci95', 'p', 'effect_size']
  const rows = estimates.map((item) => {
    const ci = Array.isArray(item.ci95) ? `[${fmt(item.ci95[0], 3)}, ${fmt(item.ci95[1], 3)}]` : ''
    const effect = item.effect_size
      ? `${item.effect_size.name}=${fmt(item.effect_size.value, 3)}`
      : ''
    const cells = [item.term ?? '', item.estimate ?? '', item.se ?? '', ci, fmtP(item.p), effect]
    return `| ${cells.map(cell => typeof cell === 'number' ? fmt(cell) : cell).join(' | ')} |`
  })
  return [
    `| ${columns.join(' | ')} |`,
    `| ${columns.map(() => '---').join(' | ')} |`,
    ...rows,
  ].join('\n')
}

function countFigures(text) {
  const markdown = text.match(/!\[[^\]]*\]\([^)]+\)/g) ?? []
  const html = text.match(/<img\b[^>]*\bsrc\s*=/gi) ?? []
  return markdown.length + html.length
}

export async function auditReport(options) {
  const draft = await readFile(options.draftPath, 'utf8')
  const fit = JSON.parse(await readFile(options.fitPath, 'utf8'))
  const allow = Array.isArray(options.allowNumbers) ? options.allowNumbers : []
  const minFigures = Number.isInteger(options.minFigures) && options.minFigures > 0
    ? options.minFigures
    : 0
  const allowed = [...flattenNumbers(fit), ...allow]
  const numbers = extractNumbers(draft)
  const untraced = numbers
    .filter(({ value }) => !matches(value, allowed))
    .map(({ raw }) => raw)
  const unique = [...new Set(untraced)]
  const figures = countFigures(draft)
  const reason = unique.length > 0
    ? 'NUMBER_UNTRACED'
    : figures < minFigures
      ? 'FIGURES_MISSING'
      : null
  const audit = {
    ok: reason === null,
    checked: numbers.length,
    figures,
    min_figures: minFigures,
    untraced: unique.slice(0, 20),
    fit_method: fit.method ?? null,
    fit_n: fit.n ?? null,
  }
  if (reason) audit.reason = reason
  if (options.outPath) {
    await mkdir(dirname(options.outPath), { recursive: true })
    await writeFile(options.outPath, JSON.stringify(audit, null, 2), 'utf8')
  }
  return { audit, table: resultsTable(fit) }
}
