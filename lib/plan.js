/** Method registry validation for stat_plan. Pure Node. */

import { readFile } from 'node:fs/promises'

const REGISTRY_URL = new URL('../registry/methods.json', import.meta.url)

let registryPromise

export function loadRegistry() {
  registryPromise ??= readFile(REGISTRY_URL, 'utf8').then(text => JSON.parse(text))
  return registryPromise
}

function hasDigit(text) {
  return /\d/.test(text ?? '')
}

export async function validatePlan(input) {
  const registry = await loadRegistry()
  const methods = registry.methods ?? {}
  const method = String(input.method ?? '')
  const profile = String(input.task_profile ?? '')
  const parameters = input.parameters ?? {}
  const rationale = String(input.rationale ?? '')
  const warnings = []

  if (!Object.hasOwn(methods, method)) {
    return {
      decision: 'rejected',
      code: 'METHOD_NOT_IN_REGISTRY',
      message: `method not supported: ${method}`,
      alternatives: Object.keys(methods).slice(0, 2),
    }
  }
  const spec = methods[method]
  if (spec.implemented === false) {
    return {
      decision: 'rejected',
      code: 'METHOD_NOT_IMPLEMENTED',
      message: `${method} is in the registry but not implemented in this version`,
      alternatives: Object.entries(methods)
        .filter(([, value]) => value.implemented !== false && value.profiles.includes(profile))
        .map(([key]) => key)
        .slice(0, 2),
    }
  }
  if (!spec.profiles.includes(profile)) {
    return {
      decision: 'rejected',
      code: 'PROFILE_MISMATCH',
      message: `${method} is not allowed for ${profile}`,
      alternatives: Object.entries(methods)
        .filter(([, value]) => value.implemented !== false && value.profiles.includes(profile))
        .map(([key]) => key)
        .slice(0, 2),
    }
  }
  const missing = spec.required.filter((key) => {
    const value = parameters[key]
    return value === undefined || value === null || value === ''
  })
  if (missing.length > 0) {
    return {
      decision: 'rejected',
      code: 'MISSING_PARAMETER',
      message: `missing parameters: ${missing.join(', ')}`,
      alternatives: [],
    }
  }
  if (!hasDigit(rationale)) {
    return {
      decision: 'rejected',
      code: 'RATIONALE_WITHOUT_EVIDENCE',
      message: 'rationale must cite at least one number from the data profile',
      alternatives: [],
    }
  }
  const alpha = parameters.alpha ?? 0.05
  if (typeof alpha !== 'number' || alpha <= 0 || alpha >= 0.5) {
    return {
      decision: 'rejected',
      code: 'INVALID_ALPHA',
      message: 'alpha must be a number between 0 and 0.5',
      alternatives: [],
    }
  }
  if (parameters.predictors !== undefined && !Array.isArray(parameters.predictors)) {
    return {
      decision: 'rejected',
      code: 'INVALID_PREDICTORS',
      message: 'predictors must be an array of column names',
      alternatives: [],
    }
  }
  if (parameters.predictors !== undefined && parameters.predictors.length === 0) {
    return {
      decision: 'rejected',
      code: 'EMPTY_PREDICTORS',
      message: 'predictors must contain at least one column',
      alternatives: [],
    }
  }
  if (['t_test', 'welch_t'].includes(method) && Number(parameters.n_hint) > 0 && Number(parameters.n_hint) < 30) {
    warnings.push({ code: 'SMALL_SAMPLE', message: 'n<30; consider a nonparametric method' })
  }
  return {
    decision: warnings.length > 0 ? 'approved_with_warning' : 'approved',
    method,
    task_profile: profile,
    parameters: { ...parameters, alpha },
    rationale,
    warnings,
    fallback: spec.profiles.length > 0 ? null : null,
  }
}
