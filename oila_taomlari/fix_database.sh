#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python manage.py migrate --noinput
python manage.py seed_saas --demo
python manage.py runserver 127.0.0.1:8000
