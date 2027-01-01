# django-athm demo

[django-athm.dev](https://django-athm.dev) uses the `athm_button` template tag to accept a $3 tip. See the [package documentation](https://github.com/django-athm/django-athm) for setup and API details.

## Checkout

**Approving the tip charges $3 to your ATH Móvil account.** [Evertec](https://github.com/evertec/ATHM-Payment-Button-API) has no sandbox. Leave both merchant tokens blank to disable checkout. Tests use simulated replies.

Only the browser session that started checkout can open the receipt. Each session keeps its five most recent tip IDs. Receipts omit customer contact details and show any refund and remaining charge.

When Django verifies the payment webhook, `athm_tip/core/signals.py` emails the admins. Development prints the email to the console. Production uses Amazon SES.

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
- An ATH Business account with API credentials for live checkout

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
(cd .venv/lib/python*/site-packages/django_athm && env -u DJANGO_SETTINGS_MODULE ../../../../bin/django-admin compilemessages)
uv run python manage.py compilemessages -i .venv -i node_modules
uv run python manage.py migrate
uv run python manage.py tailwind dev
```

4. Visit http://127.0.0.1:8000/

## Local payment check

The site pins the source revision of [django-athm 2.0.0rc1](https://github.com/django-athm/django-athm/pull/296). After publication, remove the archive override and refresh the lockfile against PyPI.

1. Put both merchant tokens in the ignored `.env` file and restart the server.
2. Enter the payer's phone number on the local tip page.
3. Check the business name and the $3 amount in ATH Móvil before approving.
4. Match the receipt to the reference and amount in ATH Business. If the result is unclear, check ATH Business before retrying.

A local receipt confirms the payment. Evertec cannot deliver webhooks to localhost. Keep the live webhook URL in place and check delivery on the public server.

## Verification

```bash
uv audit --locked
npm audit --prefix athm_tip/theme/static_src
uv run --locked python manage.py test athm_tip.core --settings=config.settings.base
```

The container runs as an unprivileged user. Configure `DATABASE_URL` for
PostgreSQL, provide `SECRET_KEY` at runtime, and run migrations before serving
traffic. Set `AUTO_MIGRATE=True` to run them at startup.
