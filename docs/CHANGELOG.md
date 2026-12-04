# Changelog

All notable changes to the vera[tag] app for Wagtail are documented in this file. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-04

Initial release of the vera[tag] app for Wagtail.

### Added

- A **vera[tag]** menu in the Wagtail administration, with General, Content, Synchronization and Settings pages and its own permission.
- Domain verification through a verification file served by the app.
- Pull synchronization when the API key is saved, on request, and every 45 minutes through the `veratag_sync` management command.
- Optional authenticated push synchronization.
- Language-aware disclosures, following either the site language or the visitor's browser languages, with a configured fallback.
- A verified, database-backed cache of the render scripts, served from your own site.
- An **Extension setup** checklist for the application configuration, the database, the public site URL, the credential encryption key, the recurring synchronization and, while push is enabled, the push endpoint authorization.
- Removal of the connection, which deletes the locally stored disclosures, credentials, settings, verification token and render scripts.
- Encrypted storage of the API key and the push credential.

It requires Wagtail 7.4.4, Django 5.2 and Python 3.12.
