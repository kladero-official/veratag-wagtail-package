# vera[tag] for Wagtail

The official [vera[tag]](https://vera-tag.com) app for Wagtail by [Kladero GmbH](https://kladero.com). It synchronizes disclosure data from the vera[tag] platform and delivers language-aware AI content disclosures to the visitors of your Wagtail site.

## Features

- Connect a Wagtail site to its vera[tag] channel and verify the domain.
- Pull disclosure data every 45 minutes through a management command, with optional authenticated push updates.
- Show disclosures in the site's language or the visitor's preferred language, with a configured fallback.
- Review content, issues and render scripts on dedicated pages in the Wagtail administration.
- Serve the render scripts from your own site.

## Requirements

- Wagtail 7.4.4, Django 5.2 and Python 3.12
- A working HTTPS site and a scheduler such as cron
- A vera[tag] account, a Wagtail-enabled channel and an API key

## Installation

Install the package into the virtual environment of your Wagtail site:

```sh
python -m pip install kladero-veratag-wagtail-app
```

Setup also requires changes to your Django settings and URL configuration, database migrations and a scheduled command. Follow the [setup guide](https://github.com/kladero-official/veratag-wagtail-package#getting-started).

## Links

- [Source code](https://github.com/kladero-official/veratag-wagtail-package)
- [Release notes](https://github.com/kladero-official/veratag-wagtail-package/blob/main/docs/CHANGELOG.md)
- [Issues](https://github.com/kladero-official/veratag-wagtail-package/issues)

## License

Copyright © 2026 Kladero GmbH. Published under the GNU General Public License, version 2 or later. The app requires the separately operated vera[tag] service.
