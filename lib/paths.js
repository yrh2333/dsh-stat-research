/** Workspace path guard for tool outputs. */

import { isAbsolute, resolve, sep } from 'node:path'

/**
 * Resolve a target path under a workspace root and reject escapes.
 * Relative targets resolve against the root; absolute targets must stay inside.
 */
export function resolveWorkspacePath(root, target) {
  const base = resolve(root)
  const full = isAbsolute(target) ? resolve(target) : resolve(base, target)
  const prefix = base.endsWith(sep) ? base : base + sep
  const fold = value => process.platform === 'win32' ? value.toLowerCase() : value
  if (fold(full) !== fold(base) && !fold(full).startsWith(fold(prefix))) {
    throw new Error(`OUTSIDE_WORKSPACE: ${target} is outside ${base}`)
  }
  return full
}
