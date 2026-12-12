#!/usr/bin/env bash
# Build script used by the hosting platform (Render): bash build.sh
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
python manage.py seed_demo

# Optional: create the admin account from environment variables (free plans have no shell)
if [[ -n "${DJANGO_SUPERUSER_USERNAME:-}" ]]; then
  python manage.py createsuperuser --noinput || true
fi
