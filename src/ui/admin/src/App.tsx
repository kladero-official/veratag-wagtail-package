import { cmsUiText } from './app/config/cmsUiText'
import { useEffect, useState, type ComponentType } from 'react'
import {
  loadAdminSettings,
  type CompatibilityStatus,
  decodeSettingsResponse,
} from './app/api/adminUiBridge'
import {
  loadVeratagAdminConfig,
  type VeratagAdminPage,
} from './app/config/loadVeratagAdminConfig'
import { AdminPageLayout } from './app/ui-components/layout/AdminPageLayout'
import { ContentPage } from './app/ui-components/pages/content-page/ContentPage'
import { ErrorPage } from './app/ui-components/shared/error-page/ErrorPage'
import { GeneralPage } from './app/ui-components/pages/general-page/GeneralPage'
import { SettingsPage } from './app/ui-components/pages/settings-page/SettingsPage'
import { SynchronizationPage } from './app/ui-components/pages/synchronization-page/SynchronizationPage'
import { Spinner } from './app/ui-components/shared/misc/spinner/Spinner'
import { NotificationProvider } from './app/ui-components/shared/notifications/notification-provider/NotificationProvider'
import { DialogProvider } from './app/ui-components/shared/overlays/dialog/DialogProvider'
import './app/ui-components/shared/panel/panel.css'

// Keep the existing host route key stable; only the UI component is renamed.
const pageRegistry: Record<VeratagAdminPage, ComponentType> = {
  general: GeneralPage,
  disclosures: ContentPage,
  synchronization: SynchronizationPage,
  settings: SettingsPage,
}

type CompatibilityGateState =
  | { kind: 'checking' }
  | { kind: 'error'; message: string }
  | { kind: 'ready'; compatibility: CompatibilityStatus }

function App() {
  const config = loadVeratagAdminConfig()
  const [channelDashboardUrl, setChannelDashboardUrl] = useState(
    config.channelDashboardUrl,
  )
  const [gateState, setGateState] = useState<CompatibilityGateState>({
    kind: 'checking',
  })
  const [loadAttempt, setLoadAttempt] = useState(0)
  const ActivePage = pageRegistry[config.currentPage]

  useEffect(() => {
    let isMounted = true

    async function loadCompatibility(): Promise<void> {
      try {
        const settings = await loadAdminSettings()
        if (!isMounted) {
          return
        }

        if (
          !settings.compatibility ||
          !['ok', 'update_required', 'disabled'].includes(
            settings.compatibility.status,
          )
        ) {
          throw new Error(cmsUiText.compatibilityUnknown)
        }

        setChannelDashboardUrl(settings.channelDashboardUrl)
        setGateState({ kind: 'ready', compatibility: settings.compatibility })
      } catch (error) {
        if (!isMounted) {
          return
        }

        setGateState({
          kind: 'error',
          message:
            error instanceof Error
              ? error.message
              : cmsUiText.compatibilityCheckFailed,
        })
      }
    }

    function handleSettingsUpdated(event: Event): void {
      try {
        if (!(event instanceof CustomEvent))
          throw new Error('Invalid settings event.')
        const settings = decodeSettingsResponse(event.detail)
        setChannelDashboardUrl(settings.channelDashboardUrl)
        setGateState({ kind: 'ready', compatibility: settings.compatibility })
      } catch (error) {
        setGateState({
          kind: 'error',
          message:
            error instanceof Error
              ? error.message
              : cmsUiText.compatibilityCheckFailed,
        })
      }
    }

    void loadCompatibility()
    window.addEventListener('veratag:settings-updated', handleSettingsUpdated)

    return () => {
      isMounted = false
      window.removeEventListener(
        'veratag:settings-updated',
        handleSettingsUpdated,
      )
    }
  }, [loadAttempt])

  function retryCompatibilityCheck(): void {
    setGateState({ kind: 'checking' })
    setLoadAttempt((currentAttempt) => currentAttempt + 1)
  }

  if (gateState.kind === 'checking') {
    return (
      <div className="veratag-admin-app">
        <div className="veratag-admin-app__loading">
          <Spinner
            ariaLabel={cmsUiText.compatibilitySpinner}
            color="brand"
            size="lg"
          />
        </div>
      </div>
    )
  }

  if (gateState.kind === 'error') {
    return (
      <div className="veratag-admin-app">
        <ErrorPage
          title={cmsUiText.compatibilityErrorTitle}
          message={gateState.message}
          onRetry={retryCompatibilityCheck}
          retryLabel="Try again"
        />
      </div>
    )
  }

  if (gateState.compatibility.status === 'update_required') {
    return (
      <div className="veratag-admin-app">
        <ErrorPage
          code="426"
          title="Update required"
          message={
            gateState.compatibility.message ??
            cmsUiText.compatibilityUpdateRequired
          }
        />
      </div>
    )
  }

  if (gateState.compatibility.status === 'disabled') {
    return (
      <div className="veratag-admin-app">
        <ErrorPage
          code="403"
          title="Integration disabled"
          message={
            gateState.compatibility.message ??
            'This integration is currently disabled on the vera[tag] platform.'
          }
        />
      </div>
    )
  }

  return (
    <div className="veratag-admin-app">
      <NotificationProvider>
        <DialogProvider>
          <AdminPageLayout
            channelDashboardUrl={channelDashboardUrl}
            wordmarkUrl={config.wordmarkUrl}
          >
            <ActivePage />
          </AdminPageLayout>
        </DialogProvider>
      </NotificationProvider>
    </div>
  )
}

export default App
