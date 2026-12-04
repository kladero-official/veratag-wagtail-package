export type CmsUiText = Readonly<{
  documentTitle: string
  compatibilityUnknown: string
  compatibilityCheckFailed: string
  compatibilitySpinner: string
  compatibilityErrorTitle: string
  compatibilityUpdateRequired: string
  welcomeIntro: string
  welcomeHowTitle: string
  welcomeConnect: string
  welcomeSynchronize: string
  welcomeServe: string
  setupRequired: readonly [string]
  channelOverview: string
  contentIntro: string
  contentCount: readonly [string]
  rendererIntro: string
  rendererCacheExplanation: string
  pullIntro: string
  pullMissingKey: string
  pullNext: readonly [string]
  pushIntro: string
  verificationAccess: string
  verificationConnect: string
  verificationCreate: readonly [string]
  verificationKeep: string
  pullKeyIntro: string
  pullKeyUsage: readonly [string]
  pullKeySchedule: string
  pushKeyIntro: string
  pushReceivingUrl: string
  languageSitePreferred: readonly [string]
  languageFallback: string
  removeConfirm: string
  removeSuccess: string
  removeWarning: string
  removeFailure: string
  removeTitle: string
  removeIntro: string
  removeDetail: string
  removePlatform: string
  removeButton: string
}>

export const cmsUiText: CmsUiText = {
  documentTitle: 'vera[tag] Wagtail | Kladero',
  compatibilityUnknown: 'The app compatibility status could not be determined.',
  compatibilityCheckFailed: 'Could not check app compatibility.',
  compatibilitySpinner: 'Checking app compatibility',
  compatibilityErrorTitle: 'Unable to verify app compatibility',
  compatibilityUpdateRequired:
    'This app version is no longer supported. Please update.',
  welcomeIntro:
    'Welcome aboard! The vera[tag] Wagtail app connects your Wagtail site to the vera[tag] platform to automatically serve language-aware AI content disclosures to your visitors.',
  welcomeHowTitle: 'How the vera[tag] Wagtail App Works',
  welcomeConnect:
    'Once you connect the vera[tag] Wagtail app to the corresponding channel in the vera[tag] platform, the app continuously synchronizes the AI content disclosures registered for that channel with the vera[tag] platform.',
  welcomeSynchronize:
    'For synchronization, the vera[tag] Wagtail app either periodically pulls the latest AI content disclosure data from the vera[tag] platform or, if push synchronization is configured, receives updates from the vera[tag] platform whenever the relevant content disclosures change.',
  welcomeServe:
    'When a visitor requests a page on your site, the vera[tag] Wagtail app delivers the applicable AI content disclosures in either the site’s primary language or the visitor’s preferred language, depending on the configured language settings. A disclosure is delivered in the selected language only if the applicable disclosure configuration provides the required disclosure information in that language.',
  setupRequired: [
    'The vera[tag] Wagtail app is not fully configured because no API key for connecting to the vera[tag] platform has been configured. To complete the connection between your Wagtail site and the vera[tag] platform, follow the setup instructions on the vera[tag] dashboard and configure the required API key in the',
  ],
  channelOverview:
    'Below are the details registered on the vera[tag] platform for this Wagtail site running the vera[tag] app.',
  contentIntro:
    'Below you can see the content items and their disclosure configurations currently registered in the local database of the vera[tag] Wagtail app. These items are kept up to date through pull and push synchronization with the vera[tag] platform, while their AI content disclosures are managed in the vera[tag] dashboard.',
  contentCount: [
    'The local database of the vera[tag] Wagtail app currently contains',
  ],
  rendererIntro:
    'In addition to storing content items and their AI content disclosures, the vera[tag] Wagtail app also stores the vera[tag] render engine locally. The render engine is required to display AI content disclosures to visitors in their browsers, including the disclosure designs assigned through the applicable disclosure configurations.',
  rendererCacheExplanation:
    'The table below shows the render engines currently stored in the local database of the vera[tag] Wagtail app.',
  pullIntro:
    'The vera[tag] Wagtail app regularly retrieves data from the vera[tag] platform (e.g., AI content disclosures) using the Pull Synchronization API Key to keep its local database synchronized.',
  pullMissingKey:
    'A Pull Synchronization API Key is required to automatically synchronize the vera[tag] Wagtail app with the vera[tag] platform. Please configure a Pull Synchronization API Key in the',
  pullNext: [
    'The vera[tag] Wagtail app will perform the next pull synchronization at',
  ],
  pushIntro:
    'Once configured, the vera[tag] platform pushes live data updates to the vera[tag] Wagtail app, which updates its local database to keep the synchronized data up to date.',
  verificationAccess:
    'This verification file must remain publicly accessible at this URL because the vera[tag] platform periodically retrieves it to verify that you continue to have administrative access to the Wagtail site.',
  verificationConnect:
    'To connect this Wagtail site to the vera[tag] platform, vera[tag] must verify that you have administrative access to the site at the URL specified when the channel was created in the vera[tag] dashboard. To verify the site, host a verification file at',
  verificationCreate: [
    'To host the verification file, enter your verification token below and let the vera[tag] Wagtail app serve the required file under',
  ],
  verificationKeep:
    'The verification file must remain publicly accessible at this URL because the vera[tag] platform periodically retrieves it to verify that you continue to have administrative access to the Wagtail site.',
  pullKeyIntro:
    'A Pull Synchronization API key is unique to a specific channel and allows the vera[tag] Wagtail app to securely retrieve the channel’s data from the vera[tag] platform. Once the site has been successfully verified using the verification file above, the API key is issued for that channel in the vera[tag] dashboard.',
  pullKeyUsage: [
    'Configuring this API key is required because pull synchronization is the default method used by the vera[tag] Wagtail app to retrieve data from the vera[tag] platform.',
  ],
  pullKeySchedule:
    'Once you save the Pull Synchronization API key using the button below, the vera[tag] Wagtail app will begin synchronizing with the vera[tag] platform at regular intervals to retrieve data for the corresponding channel.',
  pushKeyIntro:
    'A Push Synchronization API Key is unique to a specific vera[tag] Wagtail app installation and allows the vera[tag] platform to securely push data directly to the app, enabling live updates when channel data changes. Unlike pull synchronization, push synchronization is not mandatory. Therefore, configuring a Push Synchronization API Key is optional.',
  pushReceivingUrl:
    'The vera[tag] platform pushes data to this Wagtail site at the following URL and authenticates each push synchronization request using the Push Synchronization API Key (this URL must therefore remain publicly accessible):',
  languageSitePreferred: [
    "Serves AI content disclosures in your Wagtail site's primary language.",
  ],
  languageFallback:
    'To ensure that an AI content disclosure can always be served to visitors, you need to specify a fallback language. The fallback language is used whenever the required disclosure information is not available in the language selected by the current language mode. In visitor-preferred mode, it applies when the disclosure information is not available in the visitor’s preferred browser language. In site-preferred mode, it applies when the disclosure information is not available in the Wagtail site’s primary language.',
  removeConfirm:
    'This removes the connection and push synchronization configuration, and permanently deletes all locally stored vera[tag] disclosures and API keys on this Wagtail site. The app will be reset. This cannot be undone. Data on the vera[tag] platform is not deleted, except for its push configuration.',
  removeSuccess:
    'Successfully removed the connection between this vera[tag] Wagtail app and the vera[tag] platform, including the push synchronization configuration on the vera[tag] platform.',
  removeWarning:
    'The connection was successfully removed from this vera[tag] Wagtail app, but the vera[tag] platform did not confirm the corresponding removal. No data was removed from the vera[tag] platform.',
  removeFailure:
    'Failed to remove the connection from this vera[tag] Wagtail app.',
  removeTitle: 'Remove App Connection to the vera[tag] Platform',
  removeIntro:
    'Remove the connection between this vera[tag] Wagtail app and the vera[tag] platform.',
  removeDetail:
    'This also removes the push synchronization configuration. All locally stored vera[tag] data, including AI content disclosures and API keys, will be deleted from this Wagtail site, and the vera[tag] Wagtail app will be reset to its initial state, as if it had just been installed.',
  removePlatform:
    "Except for the push synchronization configuration, this action does not delete any data from the vera[tag] platform. It only removes this Wagtail site's local connection and associated data. To reconnect the vera[tag] Wagtail app, configure a new Pull Synchronization API Key.",
  removeButton: 'Remove app connection',
}
