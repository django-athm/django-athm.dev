# Django ATHM Demo

Example Django web app demonstrating [django-athm](https://github.com/django-athm/django-athm) integration for ATH Movil payments. Check it out live: [django-athm.dev](https://django-athm.dev).

For the full package documentation and feature list, see [django-athm](https://github.com/django-athm/django-athm).

## Checkout

The tip page renders the package's `athm_button` tag for a real $3 tip.
Use test credentials for local development. The completion webhook updates the
payment and triggers the admin notification in `athm_tip/core/signals.py`.
Development prints email to the console. Production sends through Amazon SES.

The demo keeps the five most recent tip IDs in the browser's server-side session.
Only that session can open its receipts. Reloading after the completion webhook
arrives shows the fee and net amount. Contact information stays off the page.

## Project Structure

```
django-athm.dev/
├── athm_tip/
│   ├── core/
│   │   ├── signals.py     # Signal handlers for payment events
│   │   ├── views.py       # Payment and success views
│   │   └── urls.py        # URL routing
│   └── theme/             # Tailwind CSS theme app
├── config/
│   ├── settings/          # Django settings (base, production)
│   └── urls.py
├── templates/
│   ├── tip.html           # Payment page with athm_button
│   ├── thank_you.html     # Success page with webhook data
│   └── partials/          # Reusable template fragments
└── static/                # Static assets (images, animations)
```

**Stack:**
- [Django](https://djangoproject.com) 6.1
- [django-tailwind](https://django-tailwind.readthedocs.io) with [DaisyUI](https://daisyui.com) components
- [django-athm](https://github.com/django-athm/django-athm) for ATH Movil payments

## Prerequisites

- Python 3.13+, Node.js 24, and GNU gettext
- [uv](https://docs.astral.sh/uv/) package manager
- ATH Movil Business account with API credentials

## Setup

1. Clone and install dependencies:

```bash
git clone https://github.com/django-athm/django-athm.dev.git
cd django-athm.dev
uv sync --locked
```

2. Configure environment variables:

```bash
cp .env.example .env
```

Edit `.env` with your values:

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | Yes | Django secret key |
| `ATHM_PUBLIC_TOKEN` | Yes | ATH Movil public API token |
| `ATHM_PRIVATE_TOKEN` | Yes | ATH Movil private API token |
| `DEBUG` | No | Enable debug mode (default: false) |
| `ALLOWED_HOSTS` | No | Comma-separated hosts (default: localhost,127.0.0.1) |

3. Run migrations and start the server:

```bash
npm ci --ignore-scripts --prefix athm_tip/theme/static_src
uv run python manage.py compilemessages -i .venv -i node_modules
uv run python manage.py migrate
uv run python manage.py tailwind dev
```

4. Visit http://127.0.0.1:8000/

## Verification

```bash
uv audit --locked
npm audit --prefix athm_tip/theme/static_src
uv run --locked python manage.py test athm_tip.core --settings=config.settings.base
```

The container runs as an unprivileged user. Configure `DATABASE_URL` for
PostgreSQL, provide `SECRET_KEY` at runtime, and run migrations before serving
traffic. Set `AUTO_MIGRATE=True` to run them at startup.
