import {
  loadVeratagAdminConfig,
  BoundaryError,
  record,
  isRecord,
  stringValue,
  numberValue,
  booleanValue,
  literal,
  arrayValue,
  recordValue,
  jsonValue,
} from '../config/loadVeratagAdminConfig'

/** Mirrors the backend's ChannelVisitorDisclosureLanguageModeKey unique_name values exactly. */
export type ChannelVisitorDisclosureLanguageMode =
  | 'visitor_preferred'
  | 'server_preferred'

/** Mirrors the backend's LanguageKey enum's bcp47 values exactly. */
export type SupportedDisclosureLanguage =
  | 'bg'
  | 'hr'
  | 'cs'
  | 'da'
  | 'nl'
  | 'en'
  | 'et'
  | 'fi'
  | 'fr'
  | 'de'
  | 'el'
  | 'hu'
  | 'ga'
  | 'it'
  | 'lv'
  | 'lt'
  | 'mt'
  | 'pl'
  | 'pt'
  | 'ro'
  | 'sk'
  | 'sl'
  | 'es'
  | 'sv'

export const SUPPORTED_DISCLOSURE_LANGUAGES: readonly SupportedDisclosureLanguage[] =
  [
    'bg',
    'hr',
    'cs',
    'da',
    'nl',
    'en',
    'et',
    'fi',
    'fr',
    'de',
    'el',
    'hu',
    'ga',
    'it',
    'lv',
    'lt',
    'mt',
    'pl',
    'pt',
    'ro',
    'sk',
    'sl',
    'es',
    'sv',
  ]

/**
 * The backend-ground-truth visitor disclosure language settings for this
 * channel, synced via /pull-synchronization. `hasBeenSynced` is false only before
 * the very first successful sync has ever populated these — the admin UI
 * must not show the editable section until this is true, since there is no
 * meaningful local default to show or edit before then.
 */
export type ChannelVisitorDisclosureLanguageSettings = {
  preferredMode: ChannelVisitorDisclosureLanguageMode | ''
  fallbackLanguageBcp47: SupportedDisclosureLanguage | ''
  hasBeenSynced: boolean
}

type SettingsResponse = {
  apiKey: string
  channelDashboardUrl: string
  channelDisplayName: string
  channelVisitorDisclosureLanguageSettings: ChannelVisitorDisclosureLanguageSettings
  compatibility: CompatibilityStatus
  hasConnectedSuccessfullyAtLeastOnce: boolean
  /** Setup checklist from hosts that need one-time setup; absent on hosts that do not. */
  hostSetup?: HostSetupStatus
  lastPullSynchronizationStatus: PullSynchronizationAttemptStatus
  veratagDashboardBaseUrl: string
}

/** Whether this app's own release is still accepted by the backend — from backend compatibility status. */
export type CompatibilityStatus = {
  status: 'ok' | 'update_required' | 'disabled'
  message: string | null
}


type VerificationFileState = { exists: boolean; token: string; url: string }

export type HostSetupCheck = {
  id: string
  label: string
  state: 'ok' | 'warning' | 'action_required'
  detail: string
}

/** Host-provided setup checklist. The host words every string; the UI only renders them. */
export type HostSetupStatus = {
  title: string
  checks: HostSetupCheck[]
  actionLabel: string
  actionRequired: boolean
}

type PullSynchronizationAttemptStatus = {
  httpResponseCode: number
  httpStatusText: string
  message: string
  ok: boolean
  receivedDisclosureEntryCount: number | null
  statusSource:
    | 'local-plugin'
    | 'remote-backend-response'
    | 'remote-http-protocol'
  updated_at: string
}

const EMPTY_PULL_SYNCHRONIZATION_STATUS: PullSynchronizationAttemptStatus = {
  httpResponseCode: 0,
  httpStatusText: '',
  message: '',
  ok: false,
  receivedDisclosureEntryCount: null,
  statusSource: 'local-plugin',
  updated_at: '',
}

type PullSynchronizationStatusResponse = {
  entryCount: number | null
  lastPullSynchronizationStatus: PullSynchronizationAttemptStatus
  nextPullSynchronizationAt: string | null
  storedContentCount: number
  storedContentSynchronizedAt: string | null
}

type PullSynchronizationRunResponse = PullSynchronizationStatusResponse & {
  batchId: number | null
  message: string
  ok: boolean
}

type SettingsUpdatePayload = {
  apiKey?: string
}

type RawRenderScriptStatus = {
  fileName: string
  requiredVersion: string
  cachedVersion: string | null
  lastFetchOk: boolean
  lastFetchErrorMessage: string | null
  lastFetchAt: string | null
}

type RenderScriptSyncStatusResponse = {
  ok: boolean
  message: string
  statuses: RawRenderScriptStatus[]
}

type RawIssue = {
  id: number | null
  reason: string
  impact: string
  message: string
  detectedAt: string | null
}

type RawEmbeddedPushApiStatus = {
  configured: boolean
  enabled: boolean
  hasSecret: boolean
  secretStub: string | null
  lastPushAttemptAt: string | null
  lastPushAttemptStatus: string | null
  lastPushAttemptStatusMessage: string | null
  lastSuccessfulPushAt: string | null
  lastSuccessfulPushMessage: string | null
}

type RawConfigurationEntry = {
  name: string
  issues: RawIssue[]
  placementRefs: string[]
  slots: Record<
    string,
    Record<string, { templateRef: string } | { custom: string }>
  >
}

type RawPlacementEntry = {
  name: string
  issues: RawIssue[]
  schema: { schemaName: string; schemaVersion: string }
  renderScript: { fileName: string; scriptReleaseVersion: string }
  rawParams: unknown
  slotBindings: Record<string, string>
}

type RawTextTemplateEntry = {
  name: string
  issues: RawIssue[]
  texts: Record<string, string>
}

type RawContentItem = {
  contentId: string
  contentType: string
  contentHtmlTag: string
  contentDisplay: unknown
  disclosureType: string | null
  configurationRef: string | null
  shouldBeDisclosed: boolean | null
  issues: RawIssue[]
}

type RawPage = { pageUrl: string; content: RawContentItem[] }

export type ContentOverviewIssue = RawIssue

export type ContentOverviewItem = {
  id: string
  pageUrl: string
  contentType: string
  contentHtmlTag: string
  contentDisplay: unknown
  disclosureType: string | null
  configurationRef: string | null
  configurationName: string | null
  isDisclosed: boolean | null
  issues: ContentOverviewIssue[]
}

export type ContentOverviewPage = {
  content: ContentOverviewItem[]
  totalPages: number
  totalElements: number
  pageNumber: number
  pageSize: number
  first: boolean
  last: boolean
  numberOfElements: number
  empty: boolean
}

export type ContentOverviewPageUrlOption = {
  pageUrl: string
  contentCount: number
}

export type ContentOverviewSortField =
  | 'ADDED_ORDER'
  | 'CONTENT_TYPE'
  | 'DISCLOSURE_TYPE'
  | 'PAGE_URL'
export type ContentOverviewSortDirection = 'asc' | 'desc'

export type ContentOverviewQuery = {
  searchText: string
  contentTypes: readonly string[]
  disclosureTypes: readonly string[]
  pageUrls: readonly string[]
  isDisclosed: boolean | null
  issueImpacts: readonly string[]
  sortBy: ContentOverviewSortField | null
  sortDir: ContentOverviewSortDirection
  pageNumber: number
  pageSize: number
}

/** Mirrors the backend's CmsPluginChannelPathsDto — every value is a path relative to veratagDashboardBaseUrl. */
type RawChannelPaths = {
  channelDashboardPath: string
  channelDisclosureConfigurationsPath: string
  channelDisclosureTextTemplatesPath: string
  channelDisclosurePlacementsPath: string
  channelContentManagementPath: string
  channelSettingsPath: string
}

type RawDisclosuresResponse = {
  channelDetails: {
    displayName: string | null
    paths: RawChannelPaths
    pushApiStatus: RawEmbeddedPushApiStatus | null
  }
  configurations: Record<string, RawConfigurationEntry>
  placements: Record<string, RawPlacementEntry>
  textTemplates: Record<string, RawTextTemplateEntry>
  pages: RawPage[]
}

type PushApiStatus = {
  configured: boolean
  enabled: boolean
  endpointUrl: string | null
  hasCredential: boolean
  secretStub: string | null
  lastPushAttemptAt: string | null
  lastPushAttemptStatus: 'SUCCESS' | 'FAILURE' | null
  lastPushAttemptStatusMessage: string | null
  lastSuccessfulPushAt: string | null
  lastSuccessfulPushMessage: string | null
  /** The real, fixed HTTP route pushes are received at — always present, independent of `configured`/`endpointUrl`. */
  receivingUrl: string
}

type PushReceivedLogEntry = {
  id: number
  receivedAt: string
  instruction: string
  ref: string | null
  appliedSuccessfully: boolean
  errorMessage: string | null
}

export type PushReceivedLogPage = {
  content: PushReceivedLogEntry[]
  totalPages: number
  totalElements: number
  pageNumber: number
  pageSize: number
  first: boolean
  last: boolean
  numberOfElements: number
  empty: boolean
}

const EMPTY_PUSH_API_STATUS: PushApiStatus = {
  configured: false,
  enabled: false,
  endpointUrl: null,
  hasCredential: false,
  secretStub: null,
  lastPushAttemptAt: null,
  lastPushAttemptStatus: null,
  lastPushAttemptStatusMessage: null,
  lastSuccessfulPushAt: null,
  lastSuccessfulPushMessage: null,
  receivingUrl: '',
}

function dispatchSettingsUpdatedEvent(settings: SettingsResponse): void {
  window.dispatchEvent(
    new CustomEvent<SettingsResponse>('veratag:settings-updated', {
      detail: settings,
    }),
  )
}

async function requestAdminUiBridge<TResponse>(
  decode: (value: unknown, path?: string) => TResponse,
  path: string,
  init?: RequestInit,
): Promise<TResponse> {
  const config = loadVeratagAdminConfig()
  const response = await fetch(`${config.restApiBaseUrl}${path}`, {
    ...init,
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      ...config.authHeaders,
      ...(init?.headers ?? {}),
    },
  })

  const responseData: unknown = await response.json()
  if (!response.ok) {
    const message =
      isRecord(responseData) && typeof responseData.message === 'string'
        ? responseData.message
        : 'Request failed.'
    throw new BoundaryError('HTTP ' + String(response.status), message)
  }
  return decode(responseData)
}

export async function loadAdminSettings(): Promise<SettingsResponse> {
  const response = await requestAdminUiBridge(
    decodeSettingsResponse,
    'settings',
    { method: 'GET' },
  )
  dispatchSettingsUpdatedEvent(response)
  return response
}

export async function updateAdminSettings(
  payload: SettingsUpdatePayload,
): Promise<SettingsResponse> {
  const response = await requestAdminUiBridge(
    decodeSettingsResponse,
    'settings',
    {
      body: JSON.stringify(payload),
      method: 'POST',
    },
  )
  dispatchSettingsUpdatedEvent(response)
  return response
}

export async function updateVisitorDisclosureLanguageSettings(
  preferredMode: ChannelVisitorDisclosureLanguageMode,
  fallbackLanguageBcp47: SupportedDisclosureLanguage,
): Promise<ChannelVisitorDisclosureLanguageSettings> {
  return requestAdminUiBridge(
    decodeChannelVisitorDisclosureLanguageSettings,
    'visitor-disclosure-language-settings',
    {
      body: JSON.stringify({ preferredMode, fallbackLanguageBcp47 }),
      method: 'PUT',
    },
  )
}

/** Runs the host's one-click setup action and returns the refreshed checklist. */
export async function runHostSetup(): Promise<HostSetupStatus> {
  return requestAdminUiBridge(decodeHostSetupStatus, 'host-setup', {
    body: JSON.stringify({}),
    method: 'POST',
  })
}

export async function loadVerificationFile(): Promise<{
  verificationFile: VerificationFileState
}> {
  return requestAdminUiBridge(
    decodeLoadVerificationFileResponse,
    'verification-file',
    { method: 'GET' },
  )
}
export async function configureVerificationFile(
  verificationFileToken: string,
): Promise<{ verificationFile: VerificationFileState }> {
  return requestAdminUiBridge(
    decodeConfigureVerificationFileResponse,
    'verification-file',
    {
      body: JSON.stringify({ verificationFileToken }),
      method: 'POST',
    },
  )
}
export async function removeVerificationFile(): Promise<{
  verificationFile: VerificationFileState
}> {
  return requestAdminUiBridge(
    decodeRemoveVerificationFileResponse,
    'verification-file',
    { method: 'DELETE' },
  )
}

export async function runPullSynchronization(): Promise<PullSynchronizationRunResponse> {
  return requestAdminUiBridge(
    decodePullSynchronizationRunResponse,
    'pull-synchronization/run',
    {
      body: JSON.stringify({}),
      method: 'POST',
    },
  )
}
export async function loadPullSynchronizationStatus(): Promise<PullSynchronizationStatusResponse> {
  return requestAdminUiBridge(
    decodePullSynchronizationStatusResponse,
    'pull-synchronization/status',
    { method: 'GET' },
  )
}
export async function loadRawDisclosures(): Promise<RawDisclosuresResponse> {
  return requestAdminUiBridge(decodeRawDisclosuresResponse, 'raw-disclosures', {
    method: 'GET',
  })
}

function buildContentOverviewQueryString(query: ContentOverviewQuery): string {
  const params = new URLSearchParams()
  if (query.searchText.trim() !== '')
    params.set('searchText', query.searchText.trim())
  for (const contentType of query.contentTypes)
    params.append('contentType[]', contentType)
  for (const disclosureType of query.disclosureTypes)
    params.append('disclosureType[]', disclosureType)
  for (const pageUrl of query.pageUrls) params.append('pageUrl[]', pageUrl)
  if (query.isDisclosed !== null)
    params.set('isDisclosed', String(query.isDisclosed))
  for (const issueImpact of query.issueImpacts)
    params.append('issueImpact[]', issueImpact)
  if (query.sortBy !== null) {
    params.set('sortBy', query.sortBy)
    params.set('sortDir', query.sortDir)
  }
  params.set('pageNumber', String(query.pageNumber))
  params.set('pageSize', String(query.pageSize))
  return params.toString()
}

export async function loadContentOverviewPage(
  query: ContentOverviewQuery,
): Promise<ContentOverviewPage> {
  return requestAdminUiBridge(
    decodeContentOverviewPage,
    `content-overview?${buildContentOverviewQueryString(query)}`,
    {
      method: 'GET',
    },
  )
}

export async function loadContentOverviewPageUrls(): Promise<{
  pageUrls: ContentOverviewPageUrlOption[]
}> {
  return requestAdminUiBridge(
    decodeLoadContentOverviewPageUrlsResponse,
    'content-overview/page-urls',
    { method: 'GET' },
  )
}

export async function loadRenderScriptSyncStatus(): Promise<RenderScriptSyncStatusResponse> {
  return requestAdminUiBridge(
    decodeRenderScriptSyncStatusResponse,
    'render-script-sync/status',
    { method: 'GET' },
  )
}
export async function runRenderScriptSync(): Promise<RenderScriptSyncStatusResponse> {
  return requestAdminUiBridge(
    decodeRenderScriptSyncStatusResponse,
    'render-script-sync/pull',
    {
      body: JSON.stringify({}),
      method: 'POST',
    },
  )
}

export async function loadPushApiStatus(): Promise<PushApiStatus> {
  return requestAdminUiBridge(decodePushApiStatus, 'push-api', {
    method: 'GET',
  })
}
export async function configurePushApi(): Promise<PushApiStatus> {
  return requestAdminUiBridge(decodePushApiStatus, 'push-api', {
    body: JSON.stringify({}),
    method: 'PUT',
  })
}
export async function setPushApiEnabled(
  enabled: boolean,
): Promise<PushApiStatus> {
  return requestAdminUiBridge(decodePushApiStatus, 'push-api/enabled', {
    body: JSON.stringify({ enabled }),
    method: 'PATCH',
  })
}
export async function removePushApi(): Promise<PushApiStatus> {
  return requestAdminUiBridge(decodePushApiStatus, 'push-api', {
    method: 'DELETE',
  })
}

export type UnregisterFromChannelResult = {
  ok: boolean
  backendRemovalWarning: string | null
}

/**
 * Tells the backend to remove this channel's push API configuration, then
 * resets this app's own local state back to exactly how it was on a
 * fresh install — same local reset an authenticated CHANNEL_DELETE push
 * from the backend would trigger. After this resolves, every other
 * settings/status value this admin UI holds is stale and the page should
 * reload or re-fetch everything from scratch.
 */
export async function unregisterFromChannel(): Promise<UnregisterFromChannelResult> {
  return requestAdminUiBridge(
    decodeUnregisterFromChannelResult,
    'unregister-from-channel',
    {
      body: JSON.stringify({}),
      method: 'POST',
    },
  )
}
export async function loadPushReceivedLogPage(
  pageNumber: number,
  pageSize: number,
): Promise<PushReceivedLogPage> {
  return requestAdminUiBridge(
    decodePushReceivedLogPage,
    `push-api/recent?pageNumber=${encodeURIComponent(String(pageNumber))}&pageSize=${encodeURIComponent(String(pageSize))}`,
    { method: 'GET' },
  )
}
export async function loadPushReceivedLog(
  limit = 50,
): Promise<PushReceivedLogEntry[]> {
  const page = await loadPushReceivedLogPage(1, limit)
  return page.content
}

export { EMPTY_PUSH_API_STATUS, EMPTY_PULL_SYNCHRONIZATION_STATUS }
export type {
  PullSynchronizationStatusResponse,
  PushApiStatus,
  PushReceivedLogEntry,
  RawChannelPaths,
  RawConfigurationEntry,
  RawContentItem,
  RawDisclosuresResponse,
  RawEmbeddedPushApiStatus,
  RawIssue,
  RawPage,
  RawPlacementEntry,
  RawRenderScriptStatus,
  RawTextTemplateEntry,
  RenderScriptSyncStatusResponse,
  SettingsResponse,
  PullSynchronizationRunResponse,
  PullSynchronizationAttemptStatus,
  VerificationFileState,
}

export function decodeSettingsResponse(
  value: unknown,
  path = '$',
): SettingsResponse {
  return (() => {
    const data0 = record(value, path)
    return {
      apiKey: stringValue(data0.apiKey, path + '.apiKey'),
      channelDashboardUrl: stringValue(
        data0.channelDashboardUrl,
        path + '.channelDashboardUrl',
      ),
      channelDisplayName: stringValue(
        data0.channelDisplayName,
        path + '.channelDisplayName',
      ),
      channelVisitorDisclosureLanguageSettings:
        decodeChannelVisitorDisclosureLanguageSettings(
          data0.channelVisitorDisclosureLanguageSettings,
          path + '.channelVisitorDisclosureLanguageSettings',
        ),
      compatibility: decodeCompatibilityStatus(
        data0.compatibility,
        path + '.compatibility',
      ),
      hasConnectedSuccessfullyAtLeastOnce: booleanValue(
        data0.hasConnectedSuccessfullyAtLeastOnce,
        path + '.hasConnectedSuccessfullyAtLeastOnce',
      ),
      ...(data0.hostSetup === undefined
        ? {}
        : {
            hostSetup: decodeHostSetupStatus(
              data0.hostSetup,
              path + '.hostSetup',
            ),
          }),
      lastPullSynchronizationStatus: decodePullSynchronizationAttemptStatus(
        data0.lastPullSynchronizationStatus,
        path + '.lastPullSynchronizationStatus',
      ),
      veratagDashboardBaseUrl: stringValue(
        data0.veratagDashboardBaseUrl,
        path + '.veratagDashboardBaseUrl',
      ),
    }
  })()
}

function decodeChannelVisitorDisclosureLanguageSettings(
  value: unknown,
  path = '$',
): ChannelVisitorDisclosureLanguageSettings {
  return (() => {
    const data1 = record(value, path)
    return {
      preferredMode:
        data1.preferredMode === ''
          ? ''
          : decodeChannelVisitorDisclosureLanguageMode(
              data1.preferredMode,
              path + '.preferredMode',
            ),
      fallbackLanguageBcp47:
        data1.fallbackLanguageBcp47 === ''
          ? ''
          : decodeSupportedDisclosureLanguage(
              data1.fallbackLanguageBcp47,
              path + '.fallbackLanguageBcp47',
            ),
      hasBeenSynced: booleanValue(data1.hasBeenSynced, path + '.hasBeenSynced'),
    }
  })()
}

function decodeHostSetupStatus(value: unknown, path = '$'): HostSetupStatus {
  return (() => {
    const data2 = record(value, path)
    return {
      title: stringValue(data2.title, path + '.title'),
      checks: arrayValue(data2.checks, path + '.checks', (item, key) =>
        decodeHostSetupCheck(item, key),
      ),
      actionLabel: stringValue(data2.actionLabel, path + '.actionLabel'),
      actionRequired: booleanValue(
        data2.actionRequired,
        path + '.actionRequired',
      ),
    }
  })()
}

function decodeLoadVerificationFileResponse(
  value: unknown,
  path = '$',
): { verificationFile: VerificationFileState } {
  return (() => {
    const data3 = record(value, path)
    return {
      verificationFile: decodeVerificationFileState(
        data3.verificationFile,
        path + '.verificationFile',
      ),
    }
  })()
}

function decodeConfigureVerificationFileResponse(
  value: unknown,
  path = '$',
): { verificationFile: VerificationFileState } {
  return (() => {
    const data4 = record(value, path)
    return {
      verificationFile: decodeVerificationFileState(
        data4.verificationFile,
        path + '.verificationFile',
      ),
    }
  })()
}

function decodeRemoveVerificationFileResponse(
  value: unknown,
  path = '$',
): {
  verificationFile: VerificationFileState
} {
  return (() => {
    const data5 = record(value, path)
    return {
      verificationFile: decodeVerificationFileState(
        data5.verificationFile,
        path + '.verificationFile',
      ),
    }
  })()
}

function decodePullSynchronizationRunResponse(
  value: unknown,
  path = '$',
): PullSynchronizationRunResponse {
  return {
    ...decodePullSynchronizationStatusResponse(value, path),
    ...(() => {
      const data6 = record(value, path)
      return {
        batchId:
          data6.batchId === null
            ? null
            : numberValue(data6.batchId, path + '.batchId'),
        message: stringValue(data6.message, path + '.message'),
        ok: booleanValue(data6.ok, path + '.ok'),
      }
    })(),
  }
}

function decodePullSynchronizationStatusResponse(
  value: unknown,
  path = '$',
): PullSynchronizationStatusResponse {
  return (() => {
    const data7 = record(value, path)
    return {
      entryCount:
        data7.entryCount === null
          ? null
          : numberValue(data7.entryCount, path + '.entryCount'),
      lastPullSynchronizationStatus: decodePullSynchronizationAttemptStatus(
        data7.lastPullSynchronizationStatus,
        path + '.lastPullSynchronizationStatus',
      ),
      nextPullSynchronizationAt:
        data7.nextPullSynchronizationAt === null
          ? null
          : stringValue(
              data7.nextPullSynchronizationAt,
              path + '.nextPullSynchronizationAt',
            ),
      storedContentCount: numberValue(
        data7.storedContentCount,
        path + '.storedContentCount',
      ),
      storedContentSynchronizedAt:
        data7.storedContentSynchronizedAt === null
          ? null
          : stringValue(
              data7.storedContentSynchronizedAt,
              path + '.storedContentSynchronizedAt',
            ),
    }
  })()
}

function decodeRawDisclosuresResponse(
  value: unknown,
  path = '$',
): RawDisclosuresResponse {
  return (() => {
    const data8 = record(value, path)
    return {
      channelDetails: (() => {
        const data9 = record(data8.channelDetails, path + '.channelDetails')
        return {
          displayName:
            data9.displayName === null
              ? null
              : stringValue(
                  data9.displayName,
                  path + '.channelDetails' + '.displayName',
                ),
          paths: decodeRawChannelPaths(
            data9.paths,
            path + '.channelDetails' + '.paths',
          ),
          pushApiStatus:
            data9.pushApiStatus === null
              ? null
              : decodeRawEmbeddedPushApiStatus(
                  data9.pushApiStatus,
                  path + '.channelDetails' + '.pushApiStatus',
                ),
        }
      })(),
      configurations: recordValue(
        data8.configurations,
        path + '.configurations',
        (item, key) => decodeRawConfigurationEntry(item, key),
      ),
      placements: recordValue(
        data8.placements,
        path + '.placements',
        (item, key) => decodeRawPlacementEntry(item, key),
      ),
      textTemplates: recordValue(
        data8.textTemplates,
        path + '.textTemplates',
        (item, key) => decodeRawTextTemplateEntry(item, key),
      ),
      pages: arrayValue(data8.pages, path + '.pages', (item, key) =>
        decodeRawPage(item, key),
      ),
    }
  })()
}

function decodeContentOverviewPage(
  value: unknown,
  path = '$',
): ContentOverviewPage {
  return (() => {
    const data10 = record(value, path)
    return {
      content: arrayValue(data10.content, path + '.content', (item, key) =>
        decodeContentOverviewItem(item, key),
      ),
      totalPages: numberValue(data10.totalPages, path + '.totalPages'),
      totalElements: numberValue(data10.totalElements, path + '.totalElements'),
      pageNumber: numberValue(data10.pageNumber, path + '.pageNumber'),
      pageSize: numberValue(data10.pageSize, path + '.pageSize'),
      first: booleanValue(data10.first, path + '.first'),
      last: booleanValue(data10.last, path + '.last'),
      numberOfElements: numberValue(
        data10.numberOfElements,
        path + '.numberOfElements',
      ),
      empty: booleanValue(data10.empty, path + '.empty'),
    }
  })()
}

function decodeLoadContentOverviewPageUrlsResponse(
  value: unknown,
  path = '$',
): {
  pageUrls: ContentOverviewPageUrlOption[]
} {
  return (() => {
    const data11 = record(value, path)
    return {
      pageUrls: arrayValue(data11.pageUrls, path + '.pageUrls', (item, key) =>
        decodeContentOverviewPageUrlOption(item, key),
      ),
    }
  })()
}

function decodeRenderScriptSyncStatusResponse(
  value: unknown,
  path = '$',
): RenderScriptSyncStatusResponse {
  return (() => {
    const data12 = record(value, path)
    return {
      ok: booleanValue(data12.ok, path + '.ok'),
      message: stringValue(data12.message, path + '.message'),
      statuses: arrayValue(data12.statuses, path + '.statuses', (item, key) =>
        decodeRawRenderScriptStatus(item, key),
      ),
    }
  })()
}

function decodePushApiStatus(value: unknown, path = '$'): PushApiStatus {
  return (() => {
    const data13 = record(value, path)
    return {
      configured: booleanValue(data13.configured, path + '.configured'),
      enabled: booleanValue(data13.enabled, path + '.enabled'),
      endpointUrl:
        data13.endpointUrl === null
          ? null
          : stringValue(data13.endpointUrl, path + '.endpointUrl'),
      hasCredential: booleanValue(
        data13.hasCredential,
        path + '.hasCredential',
      ),
      secretStub:
        data13.secretStub === null
          ? null
          : stringValue(data13.secretStub, path + '.secretStub'),
      lastPushAttemptAt:
        data13.lastPushAttemptAt === null
          ? null
          : stringValue(data13.lastPushAttemptAt, path + '.lastPushAttemptAt'),
      lastPushAttemptStatus: literal(
        data13.lastPushAttemptStatus,
        path + '.lastPushAttemptStatus',
        'SUCCESS',
        'FAILURE',
        null,
      ),
      lastPushAttemptStatusMessage:
        data13.lastPushAttemptStatusMessage === null
          ? null
          : stringValue(
              data13.lastPushAttemptStatusMessage,
              path + '.lastPushAttemptStatusMessage',
            ),
      lastSuccessfulPushAt:
        data13.lastSuccessfulPushAt === null
          ? null
          : stringValue(
              data13.lastSuccessfulPushAt,
              path + '.lastSuccessfulPushAt',
            ),
      lastSuccessfulPushMessage:
        data13.lastSuccessfulPushMessage === null
          ? null
          : stringValue(
              data13.lastSuccessfulPushMessage,
              path + '.lastSuccessfulPushMessage',
            ),
      receivingUrl: stringValue(data13.receivingUrl, path + '.receivingUrl'),
    }
  })()
}

function decodeUnregisterFromChannelResult(
  value: unknown,
  path = '$',
): UnregisterFromChannelResult {
  return (() => {
    const data14 = record(value, path)
    return {
      ok: booleanValue(data14.ok, path + '.ok'),
      backendRemovalWarning:
        data14.backendRemovalWarning === null
          ? null
          : stringValue(
              data14.backendRemovalWarning,
              path + '.backendRemovalWarning',
            ),
    }
  })()
}

function decodePushReceivedLogPage(
  value: unknown,
  path = '$',
): PushReceivedLogPage {
  return (() => {
    const data15 = record(value, path)
    return {
      content: arrayValue(data15.content, path + '.content', (item, key) =>
        decodePushReceivedLogEntry(item, key),
      ),
      totalPages: numberValue(data15.totalPages, path + '.totalPages'),
      totalElements: numberValue(data15.totalElements, path + '.totalElements'),
      pageNumber: numberValue(data15.pageNumber, path + '.pageNumber'),
      pageSize: numberValue(data15.pageSize, path + '.pageSize'),
      first: booleanValue(data15.first, path + '.first'),
      last: booleanValue(data15.last, path + '.last'),
      numberOfElements: numberValue(
        data15.numberOfElements,
        path + '.numberOfElements',
      ),
      empty: booleanValue(data15.empty, path + '.empty'),
    }
  })()
}

function decodeCompatibilityStatus(
  value: unknown,
  path = '$',
): CompatibilityStatus {
  return (() => {
    const data16 = record(value, path)
    return {
      status: literal(
        data16.status,
        path + '.status',
        'ok',
        'update_required',
        'disabled',
      ),
      message:
        data16.message === null
          ? null
          : stringValue(data16.message, path + '.message'),
    }
  })()
}


function decodePullSynchronizationAttemptStatus(
  value: unknown,
  path = '$',
): PullSynchronizationAttemptStatus {
  return (() => {
    const data18 = record(value, path)
    return {
      httpResponseCode: numberValue(
        data18.httpResponseCode,
        path + '.httpResponseCode',
      ),
      httpStatusText: stringValue(
        data18.httpStatusText,
        path + '.httpStatusText',
      ),
      message: stringValue(data18.message, path + '.message'),
      ok: booleanValue(data18.ok, path + '.ok'),
      receivedDisclosureEntryCount:
        data18.receivedDisclosureEntryCount === null
          ? null
          : numberValue(
              data18.receivedDisclosureEntryCount,
              path + '.receivedDisclosureEntryCount',
            ),
      statusSource: literal(
        data18.statusSource,
        path + '.statusSource',
        'local-plugin',
        'remote-backend-response',
        'remote-http-protocol',
      ),
      updated_at: stringValue(data18.updated_at, path + '.updated_at'),
    }
  })()
}

function decodeChannelVisitorDisclosureLanguageMode(
  value: unknown,
  path = '$',
): ChannelVisitorDisclosureLanguageMode {
  return literal(value, path, 'visitor_preferred', 'server_preferred')
}

function decodeSupportedDisclosureLanguage(
  value: unknown,
  path = '$',
): SupportedDisclosureLanguage {
  return literal(
    value,
    path,
    'bg',
    'hr',
    'cs',
    'da',
    'nl',
    'en',
    'et',
    'fi',
    'fr',
    'de',
    'el',
    'hu',
    'ga',
    'it',
    'lv',
    'lt',
    'mt',
    'pl',
    'pt',
    'ro',
    'sk',
    'sl',
    'es',
    'sv',
  )
}

function decodeHostSetupCheck(value: unknown, path = '$'): HostSetupCheck {
  return (() => {
    const data19 = record(value, path)
    return {
      id: stringValue(data19.id, path + '.id'),
      label: stringValue(data19.label, path + '.label'),
      state: literal(
        data19.state,
        path + '.state',
        'ok',
        'warning',
        'action_required',
      ),
      detail: stringValue(data19.detail, path + '.detail'),
    }
  })()
}

function decodeVerificationFileState(
  value: unknown,
  path = '$',
): VerificationFileState {
  return (() => {
    const data20 = record(value, path)
    return {
      exists: booleanValue(data20.exists, path + '.exists'),
      token: stringValue(data20.token, path + '.token'),
      url: stringValue(data20.url, path + '.url'),
    }
  })()
}

function decodeRawChannelPaths(value: unknown, path = '$'): RawChannelPaths {
  return (() => {
    const data21 = record(value, path)
    return {
      channelDashboardPath: stringValue(
        data21.channelDashboardPath,
        path + '.channelDashboardPath',
      ),
      channelDisclosureConfigurationsPath: stringValue(
        data21.channelDisclosureConfigurationsPath,
        path + '.channelDisclosureConfigurationsPath',
      ),
      channelDisclosureTextTemplatesPath: stringValue(
        data21.channelDisclosureTextTemplatesPath,
        path + '.channelDisclosureTextTemplatesPath',
      ),
      channelDisclosurePlacementsPath: stringValue(
        data21.channelDisclosurePlacementsPath,
        path + '.channelDisclosurePlacementsPath',
      ),
      channelContentManagementPath: stringValue(
        data21.channelContentManagementPath,
        path + '.channelContentManagementPath',
      ),
      channelSettingsPath: stringValue(
        data21.channelSettingsPath,
        path + '.channelSettingsPath',
      ),
    }
  })()
}

function decodeRawEmbeddedPushApiStatus(
  value: unknown,
  path = '$',
): RawEmbeddedPushApiStatus {
  return (() => {
    const data22 = record(value, path)
    return {
      configured: booleanValue(data22.configured, path + '.configured'),
      enabled: booleanValue(data22.enabled, path + '.enabled'),
      hasSecret: booleanValue(data22.hasSecret, path + '.hasSecret'),
      secretStub:
        data22.secretStub === null
          ? null
          : stringValue(data22.secretStub, path + '.secretStub'),
      lastPushAttemptAt:
        data22.lastPushAttemptAt === null
          ? null
          : stringValue(data22.lastPushAttemptAt, path + '.lastPushAttemptAt'),
      lastPushAttemptStatus:
        data22.lastPushAttemptStatus === null
          ? null
          : stringValue(
              data22.lastPushAttemptStatus,
              path + '.lastPushAttemptStatus',
            ),
      lastPushAttemptStatusMessage:
        data22.lastPushAttemptStatusMessage === null
          ? null
          : stringValue(
              data22.lastPushAttemptStatusMessage,
              path + '.lastPushAttemptStatusMessage',
            ),
      lastSuccessfulPushAt:
        data22.lastSuccessfulPushAt === null
          ? null
          : stringValue(
              data22.lastSuccessfulPushAt,
              path + '.lastSuccessfulPushAt',
            ),
      lastSuccessfulPushMessage:
        data22.lastSuccessfulPushMessage === null
          ? null
          : stringValue(
              data22.lastSuccessfulPushMessage,
              path + '.lastSuccessfulPushMessage',
            ),
    }
  })()
}

function decodeRawConfigurationEntry(
  value: unknown,
  path = '$',
): RawConfigurationEntry {
  return (() => {
    const data23 = record(value, path)
    return {
      name: stringValue(data23.name, path + '.name'),
      issues: arrayValue(data23.issues, path + '.issues', (item, key) =>
        decodeRawIssue(item, key),
      ),
      placementRefs: arrayValue(
        data23.placementRefs,
        path + '.placementRefs',
        (item, key) => stringValue(item, key),
      ),
      slots: recordValue(data23.slots, path + '.slots', (item, key) =>
        recordValue(item, key, (item, key) =>
          'templateRef' in record(item, key)
            ? (() => {
                const data24 = record(item, key)
                return {
                  templateRef: stringValue(
                    data24.templateRef,
                    key + '.templateRef',
                  ),
                }
              })()
            : (() => {
                const data25 = record(item, key)
                return {
                  custom: stringValue(data25.custom, key + '.custom'),
                }
              })(),
        ),
      ),
    }
  })()
}

function decodeRawPlacementEntry(
  value: unknown,
  path = '$',
): RawPlacementEntry {
  return (() => {
    const data26 = record(value, path)
    return {
      name: stringValue(data26.name, path + '.name'),
      issues: arrayValue(data26.issues, path + '.issues', (item, key) =>
        decodeRawIssue(item, key),
      ),
      schema: (() => {
        const data27 = record(data26.schema, path + '.schema')
        return {
          schemaName: stringValue(
            data27.schemaName,
            path + '.schema' + '.schemaName',
          ),
          schemaVersion: stringValue(
            data27.schemaVersion,
            path + '.schema' + '.schemaVersion',
          ),
        }
      })(),
      renderScript: (() => {
        const data28 = record(data26.renderScript, path + '.renderScript')
        return {
          fileName: stringValue(
            data28.fileName,
            path + '.renderScript' + '.fileName',
          ),
          scriptReleaseVersion: stringValue(
            data28.scriptReleaseVersion,
            path + '.renderScript' + '.scriptReleaseVersion',
          ),
        }
      })(),
      rawParams: jsonValue(data26.rawParams, path + '.rawParams'),
      slotBindings: recordValue(
        data26.slotBindings,
        path + '.slotBindings',
        (item, key) => stringValue(item, key),
      ),
    }
  })()
}

function decodeRawTextTemplateEntry(
  value: unknown,
  path = '$',
): RawTextTemplateEntry {
  return (() => {
    const data29 = record(value, path)
    return {
      name: stringValue(data29.name, path + '.name'),
      issues: arrayValue(data29.issues, path + '.issues', (item, key) =>
        decodeRawIssue(item, key),
      ),
      texts: recordValue(data29.texts, path + '.texts', (item, key) =>
        stringValue(item, key),
      ),
    }
  })()
}

function decodeRawPage(value: unknown, path = '$'): RawPage {
  return (() => {
    const data30 = record(value, path)
    return {
      pageUrl: stringValue(data30.pageUrl, path + '.pageUrl'),
      content: arrayValue(data30.content, path + '.content', (item, key) =>
        decodeRawContentItem(item, key),
      ),
    }
  })()
}

function decodeContentOverviewItem(
  value: unknown,
  path = '$',
): ContentOverviewItem {
  return (() => {
    const data31 = record(value, path)
    return {
      id: stringValue(data31.id, path + '.id'),
      pageUrl: stringValue(data31.pageUrl, path + '.pageUrl'),
      contentType: stringValue(data31.contentType, path + '.contentType'),
      contentHtmlTag: stringValue(
        data31.contentHtmlTag,
        path + '.contentHtmlTag',
      ),
      contentDisplay: jsonValue(
        data31.contentDisplay,
        path + '.contentDisplay',
      ),
      disclosureType:
        data31.disclosureType === null
          ? null
          : stringValue(data31.disclosureType, path + '.disclosureType'),
      configurationRef:
        data31.configurationRef === null
          ? null
          : stringValue(data31.configurationRef, path + '.configurationRef'),
      configurationName:
        data31.configurationName === null
          ? null
          : stringValue(data31.configurationName, path + '.configurationName'),
      isDisclosed:
        data31.isDisclosed === null
          ? null
          : booleanValue(data31.isDisclosed, path + '.isDisclosed'),
      issues: arrayValue(data31.issues, path + '.issues', (item, key) =>
        decodeContentOverviewIssue(item, key),
      ),
    }
  })()
}

function decodeContentOverviewPageUrlOption(
  value: unknown,
  path = '$',
): ContentOverviewPageUrlOption {
  return (() => {
    const data32 = record(value, path)
    return {
      pageUrl: stringValue(data32.pageUrl, path + '.pageUrl'),
      contentCount: numberValue(data32.contentCount, path + '.contentCount'),
    }
  })()
}

function decodeRawRenderScriptStatus(
  value: unknown,
  path = '$',
): RawRenderScriptStatus {
  return (() => {
    const data33 = record(value, path)
    return {
      fileName: stringValue(data33.fileName, path + '.fileName'),
      requiredVersion: stringValue(
        data33.requiredVersion,
        path + '.requiredVersion',
      ),
      cachedVersion:
        data33.cachedVersion === null
          ? null
          : stringValue(data33.cachedVersion, path + '.cachedVersion'),
      lastFetchOk: booleanValue(data33.lastFetchOk, path + '.lastFetchOk'),
      lastFetchErrorMessage:
        data33.lastFetchErrorMessage === null
          ? null
          : stringValue(
              data33.lastFetchErrorMessage,
              path + '.lastFetchErrorMessage',
            ),
      lastFetchAt:
        data33.lastFetchAt === null
          ? null
          : stringValue(data33.lastFetchAt, path + '.lastFetchAt'),
    }
  })()
}

function decodePushReceivedLogEntry(
  value: unknown,
  path = '$',
): PushReceivedLogEntry {
  return (() => {
    const data34 = record(value, path)
    return {
      id: numberValue(data34.id, path + '.id'),
      receivedAt: stringValue(data34.receivedAt, path + '.receivedAt'),
      instruction: stringValue(data34.instruction, path + '.instruction'),
      ref: data34.ref === null ? null : stringValue(data34.ref, path + '.ref'),
      appliedSuccessfully: booleanValue(
        data34.appliedSuccessfully,
        path + '.appliedSuccessfully',
      ),
      errorMessage:
        data34.errorMessage === null
          ? null
          : stringValue(data34.errorMessage, path + '.errorMessage'),
    }
  })()
}

function decodeRawIssue(value: unknown, path = '$'): RawIssue {
  return (() => {
    const data35 = record(value, path)
    return {
      id: data35.id === null ? null : numberValue(data35.id, path + '.id'),
      reason: stringValue(data35.reason, path + '.reason'),
      impact: stringValue(data35.impact, path + '.impact'),
      message: stringValue(data35.message, path + '.message'),
      detectedAt:
        data35.detectedAt === null
          ? null
          : stringValue(data35.detectedAt, path + '.detectedAt'),
    }
  })()
}

function decodeRawContentItem(value: unknown, path = '$'): RawContentItem {
  return (() => {
    const data36 = record(value, path)
    return {
      contentId: stringValue(data36.contentId, path + '.contentId'),
      contentType: stringValue(data36.contentType, path + '.contentType'),
      contentHtmlTag: stringValue(
        data36.contentHtmlTag,
        path + '.contentHtmlTag',
      ),
      contentDisplay: jsonValue(
        data36.contentDisplay,
        path + '.contentDisplay',
      ),
      disclosureType:
        data36.disclosureType === null
          ? null
          : stringValue(data36.disclosureType, path + '.disclosureType'),
      configurationRef:
        data36.configurationRef === null
          ? null
          : stringValue(data36.configurationRef, path + '.configurationRef'),
      shouldBeDisclosed:
        data36.shouldBeDisclosed === null
          ? null
          : booleanValue(data36.shouldBeDisclosed, path + '.shouldBeDisclosed'),
      issues: arrayValue(data36.issues, path + '.issues', (item, key) =>
        decodeRawIssue(item, key),
      ),
    }
  })()
}

function decodeContentOverviewIssue(
  value: unknown,
  path = '$',
): ContentOverviewIssue {
  return decodeRawIssue(value, path)
}
