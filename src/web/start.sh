#!/bin/sh
set -eu
umask 077
key=/var/lib/capitaltracker/jwt.key
if [ -z "${JWT_SECRET:-}" ]; then
    if [ ! -s "$key" ]; then
        .venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))' > "$key.tmp"
        mv "$key.tmp" "$key"
    fi
    export JWT_SECRET="$(cat "$key")"
fi
.venv/bin/alembic upgrade head
exec .venv/bin/python -m src.main --web
