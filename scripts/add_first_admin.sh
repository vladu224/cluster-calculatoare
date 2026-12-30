#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

env_value() {
    grep -E "^$1=" .env | tail -n 1 | cut -d '=' -f 2-
}

POSTGRES_USER=$(env_value POSTGRES_USER)
ADMIN_USERNAME=$(env_value ADMIN_USERNAME)
ADMIN_PASSWORD=$(env_value ADMIN_PASSWORD)

if [ -z "$POSTGRES_USER" ] || [ -z "$ADMIN_USERNAME" ] || [ -z "$ADMIN_PASSWORD" ]; then
    echo "POSTGRES_USER, ADMIN_USERNAME and ADMIN_PASSWORD must be set in .env" >&2
    exit 1
fi

docker compose exec -T postgres psql -U "$POSTGRES_USER" -d auth_db \
    -v ON_ERROR_STOP=1 \
    -v username="$ADMIN_USERNAME" \
    -v password="$ADMIN_PASSWORD" <<'SQL'
CREATE EXTENSION IF NOT EXISTS pgcrypto;
INSERT INTO users (uid, username, password, role, is_active)
VALUES (uuidv7(), :'username', crypt(:'password', gen_salt('bf')), 'administrator', TRUE);
SELECT uid, username, role, is_active FROM users;
SQL
