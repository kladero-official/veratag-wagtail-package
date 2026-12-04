export type VeratagAdminPage =
  | 'general'
  | 'disclosures'
  | 'synchronization'
  | 'settings'

export type VeratagAdminConfig = {
  channelDashboardUrl: string
  currentUserDisplayName: string
  currentPage: VeratagAdminPage
  formIcons: { selectChevron: string; server: string; userRound: string }
  iconsBaseUrl: string
  restApiBaseUrl: string
  authHeaders: Readonly<Record<string, string>>
  settingsPageUrl: string
  statusIcons: { failure: string; success: string }
  wordmarkUrl: string
  cmsDisplayName: string
  cmsKind: string
  assetsBaseUrl: string
  userLanguage: string
}

export class BoundaryError extends Error {
  constructor(path: string, expected: string) {
    super(`${path}: expected ${expected}`)
    this.name = 'BoundaryError'
  }
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

export function record(value: unknown, path: string): Record<string, unknown> {
  if (!isRecord(value)) throw new BoundaryError(path, 'object')
  return value
}

export function stringValue(value: unknown, path: string): string {
  if (typeof value !== 'string') throw new BoundaryError(path, 'string')
  return value
}

export function booleanValue(value: unknown, path: string): boolean {
  if (typeof value !== 'boolean') throw new BoundaryError(path, 'boolean')
  return value
}

export function numberValue(value: unknown, path: string): number {
  if (typeof value !== 'number' || !Number.isFinite(value))
    throw new BoundaryError(path, 'finite number')
  return value
}

export function literal<T extends string | number | boolean | null>(
  value: unknown,
  path: string,
  ...choices: readonly T[]
): T {
  for (const choice of choices) if (value === choice) return choice
  throw new BoundaryError(path, `one of ${choices.join(', ')}`)
}

export function arrayValue<T>(
  value: unknown,
  path: string,
  decode: (item: unknown, path: string) => T,
): T[] {
  if (!Array.isArray(value)) throw new BoundaryError(path, 'array')
  return value.map((item: unknown, index: number) =>
    decode(item, `${path}[${index}]`),
  )
}

export function recordValue<T>(
  value: unknown,
  path: string,
  decode: (item: unknown, path: string) => T,
): Record<string, T> {
  return Object.fromEntries(
    Object.entries(record(value, path)).map(([key, item]) => [
      key,
      decode(item, `${path}.${key}`),
    ]),
  )
}

type Json = null | boolean | number | string | Json[] | { [key: string]: Json }
export function jsonValue(value: unknown, path: string): Json {
  if (value === null || typeof value === 'string' || typeof value === 'boolean')
    return value
  if (typeof value === 'number') return numberValue(value, path)
  if (Array.isArray(value)) return arrayValue(value, path, jsonValue)
  return recordValue(value, path, jsonValue)
}

export function loadVeratagAdminConfig(): VeratagAdminConfig {
  const config = record(
    'veratagAdminConfig' in window ? window.veratagAdminConfig : undefined,
    'adminConfig',
  )
  const forms = record(config.formIcons, 'adminConfig.formIcons')
  const statuses = record(config.statusIcons, 'adminConfig.statusIcons')
  return {
    channelDashboardUrl: stringValue(
      config.channelDashboardUrl,
      'channelDashboardUrl',
    ),
    currentUserDisplayName: stringValue(
      config.currentUserDisplayName,
      'currentUserDisplayName',
    ),
    currentPage: literal(
      config.currentPage,
      'currentPage',
      'general',
      'disclosures',
      'synchronization',
      'settings',
    ),
    formIcons: {
      selectChevron: stringValue(
        forms.selectChevron,
        'formIcons.selectChevron',
      ),
      server: stringValue(forms.server, 'formIcons.server'),
      userRound: stringValue(forms.userRound, 'formIcons.userRound'),
    },
    iconsBaseUrl: stringValue(config.iconsBaseUrl, 'iconsBaseUrl'),
    restApiBaseUrl: stringValue(config.restApiBaseUrl, 'restApiBaseUrl'),
    authHeaders: recordValue(config.authHeaders, 'authHeaders', stringValue),
    settingsPageUrl: stringValue(config.settingsPageUrl, 'settingsPageUrl'),
    statusIcons: {
      failure: stringValue(statuses.failure, 'statusIcons.failure'),
      success: stringValue(statuses.success, 'statusIcons.success'),
    },
    wordmarkUrl: stringValue(config.wordmarkUrl, 'wordmarkUrl'),
    cmsDisplayName: stringValue(config.cmsDisplayName, 'cmsDisplayName'),
    cmsKind: stringValue(config.cmsKind, 'cmsKind'),
    assetsBaseUrl: stringValue(config.assetsBaseUrl, 'assetsBaseUrl'),
    userLanguage: stringValue(config.userLanguage, 'userLanguage'),
  }
}
