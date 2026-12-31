FROM node:24-bookworm-slim AS styles
WORKDIR /app/athm_tip/theme/static_src
COPY athm_tip/theme/static_src/package*.json ./
RUN npm ci --ignore-scripts
COPY athm_tip/theme/static_src/ ./
COPY templates/ /app/templates/
RUN npm run build

FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production \
    PATH="/app/.venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends gettext \
    && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project \
    && (cd .venv/lib/python*/site-packages/django_athm && env -u DJANGO_SETTINGS_MODULE django-admin compilemessages)
COPY . .
COPY --from=styles /app/athm_tip/theme/static/ athm_tip/theme/static/
RUN SECRET_KEY=build-only python manage.py compilemessages -i .venv \
    && SECRET_KEY=build-only python manage.py collectstatic --noinput

USER nobody
ENTRYPOINT ["sh", "entrypoint.sh"]
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "1", "--access-logfile", "-", "--error-logfile", "-", "config.wsgi:application"]
