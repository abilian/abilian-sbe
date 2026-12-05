#!/bin/sh
# The `app` service of compose.yaml: a fresh site, its admin and the seed data,
# then the server. The container starts with neither database nor instance.
set -e

: "${E2E_EMAIL:=admin@example.com}"
: "${E2E_PASSWORD:=e2e-password}"

flask initdb
SBE_PASSWORD="$E2E_PASSWORD" flask createuser --role admin --name Admin "$E2E_EMAIL"
flask script seed.py

exec flask run --host 127.0.0.1 --port 8000
