#!/bin/sh
set -e

if [ "$AUTO_MIGRATE" = "True" ]; then
  python manage.py migrate --noinput
fi

exec "$@"
