/** CSV/TSV profiling for stat_profile. Pure Node, no dependencies. */

import { createHash } from 'node:crypto'
import { readFile, writeFile, mkdir } from 'node:fs/promises'
import { dirname } from 'node:path'

const MISSING = new Set(['', 'na', 'n/a', 'null', 'none', 'nan', '未知', '缺失'])
const SENTINELS = new Set(['-99', '-999', '999', '9999'])

export function parseDelimited(text, delimiter) {
  const rows = []
  let row = []
  let field = ''
  let quoted = false
  for (let i = 0; i < text.length; i++) {
    const ch = text[i]
    if (quoted) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          field += '"'
          i++
        } else {
          quoted = false
        }
      } else {
        field += ch
      }
      continue
    }
    if (ch === '"') {
      quoted = true
    } else if (ch === delimiter) {
      row.push(field)
      field = ''
    } else if (ch === '\n') {
      row.push(field)
      rows.push(row)
      row = []
      field = ''
    } else if (ch !== '\r') {
      field += ch
    }
  }
  if (field.length > 0 || row.length > 0) {
    row.push(field)
    rows.push(row)
  }
  return rows.filter(r => r.length > 0 && !(r.length === 1 && r[0] === ''))
}

function detectDelimiter(text) {
  const first = text.split(/\r?\n/, 1)[0] ?? ''
  const tabs = (first.match(/\t/g) ?? []).length
  const commas = (first.match(/,/g) ?? []).length
  return tabs > commas ? '\t' : ','
}

function numeric(value) {
  if (value === undefined) return undefined
  const trimmed = value.trim()
  if (trimmed === '' || MISSING.has(trimmed.toLowerCase())) return undefined
  const n = Number(trimmed)
  return Number.isFinite(n) ? n : undefined
}

function quantile(sorted, q) {
  if (sorted.length === 0) return undefined
  const pos = (sorted.length - 1) * q
  const base = Math.floor(pos)
  const rest = pos - base
  return sorted[base + 1] === undefined
    ? sorted[base]
    : sorted[base] + rest * (sorted[base + 1] - sorted[base])
}

export async function profileFile(options) {
  const path = options.path
  const hasHeader = options.hasHeader !== false
  const maxRows = Number.isFinite(options.maxRows) ? options.maxRows : 200000
  const raw = await readFile(path)
  const text = raw.toString('utf8')
  const delimiter = detectDelimiter(text)
  const rows = parseDelimited(text, delimiter)
  if (rows.length === 0 || (rows.length === 1 && rows[0].length === 1)) {
    throw new Error('EMPTY_DATASET: no rows found')
  }
  const header = hasHeader ? rows[0].map((h, i) => h.trim() || `col_${i + 1}`) : rows[0].map((_, i) => `col_${i + 1}`)
  const body = (hasHeader ? rows.slice(1) : rows).slice(0, maxRows)
  const columns = header.map((name, index) => {
    const values = body.map(r => r[index] ?? '')
    let missing = 0
    let sentinel = 0
    const numbers = []
    const unique = new Set()
    for (const value of values) {
      const trimmed = String(value).trim()
      if (trimmed === '' || MISSING.has(trimmed.toLowerCase())) {
        missing++
        continue
      }
      if (SENTINELS.has(trimmed)) sentinel++
      if (unique.size < 5000) unique.add(trimmed)
      const n = numeric(trimmed)
      if (n !== undefined) numbers.push(n)
    }
    const nonMissing = values.length - missing
    const uniqueNumeric = new Set(numbers).size
    const allIntegers = numbers.length > 0 && numbers.every(n => Number.isInteger(n))
    const binary = allIntegers && uniqueNumeric === 2 && numbers.every(n => n === 0 || n === 1)
    const factorLike = allIntegers && uniqueNumeric > 2 && uniqueNumeric <= 10 && !binary
    const dtype = nonMissing > 0 && numbers.length / nonMissing >= 0.9 && !factorLike ? 'numeric' : 'category'
    const column = {
      name,
      dtype,
      missing_rate: values.length === 0 ? 0 : Number((missing / values.length).toFixed(4)),
      unique: unique.size,
      sample: values.slice(0, 3),
      suspicious: [],
    }
    if (sentinel > 0) {
      column.suspicious.push({ code: 'SENTINEL_CODE', count: sentinel })
    }
    if (dtype === 'numeric' && numbers.length > 3) {
      const sorted = [...numbers].sort((a, b) => a - b)
      const q1 = quantile(sorted, 0.25)
      const q3 = quantile(sorted, 0.75)
      const iqr = q3 - q1
      const low = q1 - 1.5 * iqr
      const high = q3 + 1.5 * iqr
      const outliers = numbers.filter(n => n < low || n > high).length
      column.outliers = { iqr: outliers }
      column.mean = Number((numbers.reduce((a, b) => a + b, 0) / numbers.length).toFixed(4))
      column.min = sorted[0]
      column.max = sorted[sorted.length - 1]
    }
    if (values.length > 0 && missing / values.length >= 0.4) {
      column.suspicious.push({ code: 'HIGH_MISSING', rate: Number((missing / values.length).toFixed(3)) })
    }
    return column
  })
  const signatures = new Map()
  for (const row of body) {
    const key = row.join('\u0001')
    signatures.set(key, (signatures.get(key) ?? 0) + 1)
  }
  let duplicates = 0
  for (const count of signatures.values()) if (count > 1) duplicates += count - 1
  const issues = []
  if (duplicates > 0) issues.push({ level: 'warn', code: 'DUPLICATE_ROWS', count: duplicates })
  for (const column of columns) {
    for (const item of column.suspicious) {
      issues.push({ level: item.code === 'SENTINEL_CODE' ? 'warn' : 'info', code: item.code, column: column.name })
    }
  }
  const profile = {
    dataset: {
      path,
      rows: body.length,
      cols: header.length,
      sha256: createHash('sha256').update(raw).digest('hex'),
      encoding: 'utf-8',
      delimiter: delimiter === '\t' ? 'tab' : 'comma',
    },
    columns,
    issues,
    suggested_questions: [],
  }
  if (options.outPath) {
    await mkdir(dirname(options.outPath), { recursive: true })
    await writeFile(options.outPath, JSON.stringify(profile, null, 2), 'utf8')
  }
  return profile
}

export function profileSummary(profile) {
  const missing = profile.columns
    .filter(c => c.missing_rate > 0)
    .sort((a, b) => b.missing_rate - a.missing_rate)
    .slice(0, 3)
    .map(c => `${c.name} ${(c.missing_rate * 100).toFixed(1)}%`)
  const numeric = profile.columns.filter(c => c.dtype === 'numeric').length
  return [
    `rows=${profile.dataset.rows} cols=${profile.dataset.cols} numeric=${numeric} category=${profile.columns.length - numeric}`,
    missing.length > 0 ? `top missing: ${missing.join(', ')}` : 'no missing values',
    profile.issues.length > 0 ? `issues: ${profile.issues.map(i => i.code).join(', ')}` : 'no issues',
  ].join('\n')
}
