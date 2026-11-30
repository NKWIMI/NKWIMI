#!/usr/bin/env bash
# Render build step (see render.yaml). Runs on Linux.
set -o errexit

pip install --upgrade pip
pip install -r requirements-prod.txt

python manage.py collectstatic --no-input
python manage.py migrate --no-input
