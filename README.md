<div align="center">
  <a href="https://vera-tag.com">
    <img src="docs/images/vera-tag-wordmark.svg" alt="vera[tag]" width="250">
  </a>

  <h1>AI content disclosures, seamlessly connected to Wagtail.</h1>

  <p>
    The official <strong>vera[tag] app for Wagtail</strong> by <strong>Kladero GmbH</strong>.<br>
    Synchronize disclosure data from vera[tag], manage your integration in the Wagtail administration,
    and deliver language-aware AI content disclosures to your visitors.
  </p>

  <p>
    <a href="https://vera-tag.com"><strong>Explore vera[tag]</strong></a>
    &nbsp;·&nbsp;
    <a href="#getting-started"><strong>Get started</strong></a>
    &nbsp;·&nbsp;
    <a href="#build-from-source"><strong>Build from source</strong></a>
    &nbsp;·&nbsp;
    <a href="#how-it-works"><strong>How it works</strong></a>
  </p>

  <p>
    <img alt="Release 1.0.0" src="https://img.shields.io/badge/release-1.0.0-0066FF?style=flat-square">
    <img alt="Wagtail 7.4.4" src="https://img.shields.io/badge/Wagtail-7.4.4-43B1B0?style=flat-square&logo=wagtail&logoColor=white">
    <img alt="Django 5.2" src="https://img.shields.io/badge/Django-5.2-092E20?style=flat-square&logo=django&logoColor=white">
    <img alt="Python 3.12" src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white">
    <img alt="License GPL version 2 or later" src="https://img.shields.io/badge/license-GPLv2%2B-002255?style=flat-square">
    <img alt="Source available" src="https://img.shields.io/badge/source-available-10B981?style=flat-square">
  </p>
</div>

![vera[tag] for Wagtail — product overview](docs/images/veratag-wagtail-banner.png)

> **Disclosure data belongs in one place.** Manage your AI content disclosures in the vera[tag] platform; let the Wagtail app take care of synchronization and delivery on your site.

---

## At a glance

| Capability | Description |
| :-- | :-- |
| **Centralized disclosure management** | Connect a Wagtail site to its corresponding vera[tag] channel. |
| **Automatic synchronization** | Fetch current disclosure data every 45 minutes through a management command. |
| **Optional push updates** | Receive authenticated changes from vera[tag] without waiting for the next scheduled pull. |
| **Language-aware delivery** | Use the site's language or the visitor's preferred languages, according to the configured mode and available disclosure translations. |
| **Content visibility** | Review synchronized content, disclosure-related issues and render-script status. |
| **Native administration** | General, Content, Synchronization and Settings pages inside the Wagtail administration, with a setup checklist. |

### Explore the admin experience

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/wagtail-general.png" alt="vera[tag] General page showing the channel and connection overview" width="100%"><br>
      <strong>01 — General</strong><br>
      <sub>Connection overview, channel information, and synchronization status.</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/wagtail-content.png" alt="vera[tag] Content page with synchronized content and disclosure information" width="100%"><br>
      <strong>02 — Content</strong><br>
      <sub>Content overview, disclosure status, and render-script information.</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/images/wagtail-synchronization.png" alt="vera[tag] Synchronization page showing pull and push activity" width="100%"><br>
      <strong>03 — Synchronization</strong><br>
      <sub>Latest pull and push activity, with status and diagnostics.</sub>
    </td>
    <td width="50%" valign="top">
      <img src="docs/images/wagtail-settings.png" alt="vera[tag] Settings page with app configuration" width="100%"><br>
      <strong>04 — Settings</strong><br>
      <sub>API connection, domain verification, optional push, language preferences, and setup status.</sub>
    </td>
  </tr>
</table>

---

## Getting started

### Requirements

| For a Wagtail installation | Requirement |
| :-- | :-- |
| **Wagtail** | **7.4.4** |
| **Django** | **5.2** series |
| **Python** | **3.12** series |
| **Database** | The database of your Wagtail site; PostgreSQL is recommended for production |
| **Server** | A working HTTPS site, outbound HTTPS, shell access and a scheduler such as cron |
| **Admin account** | Wagtail admin access and the `veratag.manage_connection` permission |
| **vera[tag]** | A vera[tag] account, a Wagtail-enabled channel, and an API key |
| **Channel verification** | Follow the domain-verification instructions in the vera[tag] platform |

An installed site needs neither Node.js nor Docker.

### 1. Install the app

Install the package from PyPI into the virtual environment of your site:

```sh
python -m pip install kladero-veratag-wagtail-app
```

Alternatively, download `veratag-wagtail-package-1.0.0.zip` from the [releases](https://github.com/kladero-official/veratag-wagtail-package/releases) and install the file:

```sh
python -m pip install veratag-wagtail-package-1.0.0.zip
```

Or install a published Git tag:

```sh
python -m pip install 'git+https://github.com/kladero-official/veratag-wagtail-package.git@v1.0.0'
```

### 2. Prepare the server (one-time)

A Django app does not change your project settings or register system jobs by itself.

| Step | What to do |
| :-- | :-- |
| **App and middleware** | Add the app to `INSTALLED_APPS` and the middleware to `MIDDLEWARE`. |
| **Routes** | Include the public and admin API URLs before the Wagtail routes. |
| **Public origin** | Set `VERATAG_PUBLIC_ORIGIN` and include its host in `ALLOWED_HOSTS`. |
| **Encryption key** | Set the environment variable `VERATAG_CREDENTIAL_KEY` for the web and scheduled processes. |
| **Database and static files** | Run `migrate` and `collectstatic`. |
| **Scheduled synchronization** | Run `veratag_sync` every minute. |
| **Page caching** | Do not serve disclosed pages from a cache that ignores updates or the visitor's language. |

**Settings.** Place the middleware after Django's locale and compression middleware:

```python
INSTALLED_APPS += ["veratag.apps.VeraTagConfig"]
MIDDLEWARE += ["veratag.middleware.DisclosureMiddleware"]
VERATAG_PUBLIC_ORIGIN = "https://www.example.com"  # no trailing slash
CSRF_FAILURE_VIEW = "veratag.views.csrf_failure"   # structured errors for the vera[tag] admin API
```

Keep the existing session, authentication and CSRF middleware. Grant `veratag.manage_connection` only to administrators who may manage the connection.

**Routes.** Add these before the Wagtail catch-all in your URL configuration:

```python
from django.urls import include, path

urlpatterns = [
    path("", include("veratag.urls")),
    path("admin/veratag/api/", include("veratag.admin_api_urls")),
    # ... your admin and Wagtail routes
]
```

**Encryption key.** Generate it once:

```sh
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Keep it in your secret manager, out of version control, and include it in your backups: stored credentials cannot be decrypted without it.

**Database and static files.**

```sh
python manage.py migrate
python manage.py collectstatic --noinput
```

**Scheduled synchronization.** Run the command every minute under the application account, with the same environment and settings as the site:

```cron
* * * * * cd /path/to/site && VERATAG_CREDENTIAL_KEY=your-key /path/to/venv/bin/python manage.py veratag_sync
```

The command pulls from vera[tag] and refreshes the render scripts only when they are due, every 45 minutes.

### 3. Connect your vera[tag] channel

1. Open **vera[tag]** in the Wagtail sidebar.
2. Follow the connection instructions in the [vera[tag] platform](https://vera-tag.com) to obtain the API key for your channel.
3. Complete domain verification under **Settings** as instructed by the platform. The app serves the verification file at `/.well-known/veratag-verify-<token>.txt`, which must be reachable from outside.
4. Save the API key under **Settings**. Saving the key starts the first pull synchronization.
5. Check **General** or **Synchronization** to confirm that the first pull succeeded.

The **Extension setup** checklist in **Settings** reports the current state:

| Check | Turns to *Done* when |
| :-- | :-- |
| **Django application and routes** | The app is installed, the middleware is correctly ordered and the routes resolve. |
| **Database setup** | The app's migrations are applied. |
| **Public site URL** | `VERATAG_PUBLIC_ORIGIN` is a valid HTTPS origin whose host is allowed. |
| **Credential encryption key** | The key is valid and decrypts the stored credentials. |
| **Recurring synchronization** | `veratag_sync` ran within the last three minutes. |
| **Push endpoint authorization** | Listed only while push is enabled: the receiver has accepted an authenticated request. |

### 4. Choose your synchronization setup

**Pull synchronization is the standard connection mechanism.** It runs when you save the API key, when you start it manually, and every 45 minutes through the scheduled command.

For more immediate updates, you can **optionally configure push synchronization** in Settings. The platform then sends authenticated updates to `POST /veratag/v1/push-api/receive`. If you run a reverse proxy, make sure it passes the `Authorization` header on unchanged.

### 5. Choose the disclosure language

After the first successful synchronization, **Settings** offers the visitor disclosure language:

- **Visitor-preferred:** follow the languages of the visitor's browser.
- **Site-preferred:** use the language of the site (`LANGUAGE_CODE`).

In both cases the configured fallback language is used when no suitable translation is available.

### 6. Review the result

Use the **Content** page to review synchronized content, disclosure state and render scripts. On your Wagtail pages, the middleware supplies the disclosure data registered for a page's address, and the vera[tag] render script draws the disclosures for visitors.

![Example of a vera[tag] disclosure displayed on a Wagtail site](docs/images/wagtail-frontend.png)

If nothing appears, check on the **Content** page that the page URL matches, that the page is requested under `VERATAG_PUBLIC_ORIGIN`, and that the render script was fetched successfully. To inspect the result in the page source, look for the `application/json` element with the id `disclosure-data`.

---

## How it works

The app connects your site to the matching vera[tag] channel. Disclosure information is managed in the vera[tag] platform, synchronized into your database, and used to render the relevant disclosures for visitors.

```mermaid
flowchart TD
    A["vera[tag] platform<br/>Channel & disclosure configuration"]
    B["Scheduled pull<br/>veratag_sync → vera[tag]"]
    C["Optional authenticated push<br/>vera[tag] → Wagtail"]
    D["Wagtail app<br/>Disclosures & render scripts in your database"]
    E["Page request<br/>Match address & language"]
    F["Frontend renderer<br/>Visitor-facing disclosures"]

    A --> B
    A --> C
    B --> D
    C --> D
    D --> E
    E --> F

    classDef platform fill:#002255,color:#fff,stroke:#002255;
    classDef process fill:#F0F6FF,color:#002255,stroke:#99C2FF;
    classDef output fill:#0066FF,color:#fff,stroke:#0066FF;
    class A platform;
    class B,C,D,E process;
    class F output;
```

**Behind the scenes:**

1. **Connect** — An administrator configures domain verification and saves the channel API key.
2. **Synchronize** — The management command fetches disclosure data when it is due; an optional authenticated push endpoint accepts platform-originated changes.
3. **Store** — The app keeps disclosures, synchronization history and render scripts in its own database tables.
4. **Resolve** — A middleware selects the disclosure data for the requested Wagtail page and determines the language according to the configured mode.
5. **Render** — It adds the disclosure data and the render scripts, which are served from your own site, to the HTML response.

**Removing the connection** under **Settings** deletes the locally stored disclosures, credentials, settings, verification token and render scripts; if the platform cannot confirm the removal of the remote configuration, the administration tells you. To remove the app's tables as well, run `python manage.py migrate veratag zero` before you uninstall the package.

For further implementation detail, inspect [`src/python/veratag/`](src/python/veratag/).

---

## Built for transparency

This repository contains the **readable Python implementation**, the **React/TypeScript admin UI source**, the **compiled assets**, the **public release builder**, and a **version-locked npm dependency graph**.

| What you can inspect | Where |
| :-- | :-- |
| Django app, middleware, API and management command | [`src/python/veratag/`](src/python/veratag/) |
| React admin UI and styles | [`src/ui/admin/`](src/ui/admin/) |
| Python package metadata | [`pyproject.toml`](pyproject.toml) · [`MANIFEST.in`](MANIFEST.in) · [`PYPI.md`](PYPI.md) |
| Containerized public release builder | [`scripts/`](scripts/) |
| Third-party dependencies and licenses | [`package-lock.json`](package-lock.json) · [`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt) |

### Security and service boundaries

- The app communicates with the vera[tag] backend over **HTTPS** with certificate verification, at an address fixed when the release is built, and does not follow redirects.
- The API key and the push credential are stored **encrypted** with your `VERATAG_CREDENTIAL_KEY`. Protect that key, your database and their backups.
- Admin requests require Wagtail admin access, the integration permission and Django's CSRF protection. The push receiver uses a separate credential check and an explicit enable switch.
- The app serves a **publicly reachable verification file** so the platform can verify continued site control.
- Render scripts are validated by file name, version and checksum and delivered from your own site; no writable public folder is needed.
- An active connection requires the external vera[tag] service. It is **not** a standalone disclosure-management platform.

> **Handling credentials:** Never put real API keys, push secrets, verification tokens, encryption keys, or personal information in screenshots, GitHub issues, pull requests, or example configuration files.

Before deploying, also review the applicable vera[tag] service terms and privacy documentation provided by Kladero GmbH.

---

## Build from source

Want to verify the public source or create your own release ZIP? The repository includes everything needed for the **public release build**.

### Prerequisites

- **Docker**
- **Node.js 22.13 or a newer 22.x release, or Node.js 24 or newer**, with npm
- An internet connection for the container images and npm dependencies

The build runs in a container, so you need no local Python.

### Build commands

```bash
# Install the exact dependencies from package-lock.json
npm ci

# Optional: lint the React/TypeScript admin UI
npm run lint:ui

# Compile the admin UI in the pinned container and create the release ZIP
npm run zip:release
```

**Output**

```text
dist/
└── veratag-wagtail-package-<version>.zip
```

<details>
<summary><strong>What's inside the generated ZIP?</strong></summary>

The ZIP is an installable Python source package:

```text
pyproject.toml
MANIFEST.in
PYPI.md
src/python/veratag/       # app, migrations, templates and compiled static files
LICENSE
TRADEMARKS.md
THIRD_PARTY_NOTICES.txt
```

</details>

<details>
<summary><strong>How reproducible is the release build?</strong></summary>

- The container images are pinned by digest, and `npm ci` installs the dependency versions locked in `package-lock.json`.
- The ZIP writer uses a fixed entry order and fixed timestamps.
- The public build regenerates the compiled admin assets instead of relying on the included ones.

</details>

### Repository map

```text
.
├── assets/                      # Brand assets, icons, fonts + compiled admin UI
├── docs/                        # Changelog and README images
├── scripts/                     # Public build container and ZIP tools
├── src/
│   ├── python/veratag/          # Django app for Wagtail
│   └── ui/admin/                # React + TypeScript + Vite
├── pyproject.toml               # Python package metadata
├── PYPI.md                      # Package description
├── package.json                 # Build scripts and release version
├── package-lock.json            # Locked npm dependency graph
├── LICENSE
├── TRADEMARKS.md
└── THIRD_PARTY_NOTICES.txt
```

---

## FAQ

<details>
<summary><strong>Is a vera[tag] account required?</strong></summary>

Yes. The app connects a Wagtail site to a channel on the external vera[tag] platform. You need the relevant channel and API key to synchronize disclosures.

</details>

<details>
<summary><strong>Do I need to enable push synchronization?</strong></summary>

No. Pull synchronization runs independently. Push synchronization is an optional mechanism for receiving platform changes more directly.

</details>

<details>
<summary><strong>Do disclosures update automatically?</strong></summary>

Yes, once the scheduled command is in place. The app pulls the disclosures every 45 minutes.

</details>

<details>
<summary><strong>Why are some disclosures not shown?</strong></summary>

A disclosure appears only when it is mapped to the current page address, has a usable configuration and a cached render script, and its mandatory texts and at least one placement can be resolved. The **Content** page shows the state of each item.

</details>

<details>
<summary><strong>Domain verification fails. Why?</strong></summary>

The platform fetches `https://your-site/.well-known/veratag-verify-<token>.txt` from outside. Make sure the vera[tag] URLs are included and that no web server rule, firewall or maintenance page blocks `/.well-known/`.

</details>

<details>
<summary><strong>Does my server need Node.js or Docker?</strong></summary>

No. The admin UI ships already compiled. Node.js and Docker are only needed to rebuild it from source.

</details>

<details>
<summary><strong>What happens if my app version is no longer supported?</strong></summary>

The admin UI checks compatibility with the vera[tag] backend. When the backend reports an unsupported version, the app shows an update-required screen instead of the normal pages.

</details>

---

## Contributing and reporting issues

Source transparency is an important part of vera[tag]. You can inspect the implementation, reproduce the release build, and use this repository to discuss code-level issues or potential improvements. Please [open an issue](https://github.com/kladero-official/veratag-wagtail-package/issues) for bug reports. See [`docs/CHANGELOG.md`](docs/CHANGELOG.md) for release notes.

For a useful report, include your Wagtail, Django and Python versions, the vera[tag] app version, the affected screen or feature, and steps to reproduce the problem. **Redact all credentials and personal data.**

**Security issues:** Please report suspected vulnerabilities privately to Kladero GmbH through the [official company website](https://kladero.com), rather than publicly disclosing exploit details in an issue.

## Licensing and trademarks

Copyright © 2026 Kladero GmbH.

The app is published under the **GNU General Public License, version 2 or later**. See [`LICENSE`](LICENSE) for the complete license text. Wagtail and Django are separate products with their own licenses.

Additional details:

- [`THIRD_PARTY_NOTICES.txt`](THIRD_PARTY_NOTICES.txt) lists relevant third-party components and their licenses.
- [`TRADEMARKS.md`](TRADEMARKS.md) explains the trademark and branding status of **vera[tag]** and **Kladero**.
- The app is an integration with the separately operated vera[tag] service. Publishing the app source does not mean that the service itself is part of this repository.

---

<div align="center">
  <img src="docs/images/vera-tag-wordmark.svg" alt="vera[tag]" width="155">
  <p><strong>Content transparency, connected.</strong></p>
  <p>
    Developed and maintained by <a href="https://kladero.com"><strong>Kladero GmbH</strong></a>.<br>
    <a href="https://vera-tag.com">vera-tag.com</a>
  </p>
</div>
