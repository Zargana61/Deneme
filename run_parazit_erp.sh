#!/usr/bin/env bash
set -Eeuo pipefail

PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
CONTAINER_NAME="${MARIADB_CONTAINER_NAME:-parazit-mariadb}"

cd "$PROJECT_DIR"

if [[ ! -d "venv" ]]; then
    echo "Hata: venv klasörü bulunamadı: $PROJECT_DIR/venv" >&2
    echo "Önce sanal ortamı oluşturup bağımlılıkları kurun." >&2
    exit 1
fi

# Activate virtualenv for the script
# shellcheck disable=SC1091
source "$PROJECT_DIR/venv/bin/activate"

# DB defaults
export DB_HOST="${DB_HOST:-127.0.0.1}"
export DB_PORT="${DB_PORT:-3306}"
export DB_USER="${DB_USER:-root}"
export DB_NAME="${DB_NAME:-parazit_erp}"
export ENABLE_AI_ASSISTANT="${ENABLE_AI_ASSISTANT:-0}"

if [[ -z "${DB_PASSWORD:-}" ]]; then
    read -r -s -p "MariaDB parolası: " DB_PASSWORD
    printf '\n'
    if [[ -z "$DB_PASSWORD" ]]; then
        echo "Hata: MariaDB parolası boş bırakılamaz." >&2
        exit 1
    fi
    export DB_PASSWORD
fi

# Docker container start if present
if command -v docker >/dev/null 2>&1 && sudo docker container inspect "$CONTAINER_NAME" >/dev/null 2>&1; then
    running="$(sudo docker inspect -f '{{.State.Running}}' "$CONTAINER_NAME" 2>/dev/null || true)"
    if [[ "$running" != "true" ]]; then
        echo "MariaDB container başlatılıyor: $CONTAINER_NAME"
        sudo docker start "$CONTAINER_NAME" >/dev/null
    fi
fi

# Wait for mariadb if client present
if command -v mariadb >/dev/null 2>&1; then
    ready=0
    for _ in {1..20}; do
        if MYSQL_PWD="$DB_PASSWORD" mariadb -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -D "$DB_NAME" -e "SELECT 1" >/dev/null 2>&1; then
            ready=1
            break
        fi
        sleep 1
    done
    if [[ "$ready" != "1" ]]; then
        echo "Uyarı: MariaDB bağlantısı henüz doğrulanamadı; Flask yine de başlatılacak." >&2
    fi
fi

echo "Parazit ERP başlatılıyor: http://127.0.0.1:5000"
echo "Durdurmak için Ctrl+C kullanın."

# Prefer explicit venv python executables first (direct path checks), then fall back to system python
venv_candidates=(
  "$PROJECT_DIR/venv/bin/python3.13"
  "$PROJECT_DIR/venv/bin/python3"
  "$PROJECT_DIR/venv/bin/python"
)
system_candidates=(
  "$(command -v python3.13 2>/dev/null || true)"
  "$(command -v python3 2>/dev/null || true)"
  "$(command -v python 2>/dev/null || true)"
)
PY_EXEC=""
for c in "${venv_candidates[@]}"; do
    [[ -z "$c" ]] && continue
    if [[ -x "$c" ]]; then
        PY_EXEC="$c"
        break
    fi
done
if [[ -z "$PY_EXEC" ]]; then
    for c in "${system_candidates[@]}"; do
        [[ -z "$c" ]] && continue
        if [[ -x "$c" ]]; then
            PY_EXEC="$c"
            break
        fi
    done
fi

if [[ -z "$PY_EXEC" ]]; then
    echo "ERROR: No usable python interpreter found in venv or system. Please install Python 3.13/3.10+ and recreate the venv." >&2
    exit 1
fi

# Start application using the chosen Python executable
if [[ -x "$PY_EXEC" ]]; then
    exec "$PY_EXEC" app.py
else
    echo "ERROR: Selected python executable not found: $PY_EXEC" >&2
    echo "List venv/bin:" >&2
    ls -la "$PROJECT_DIR/venv/bin" >&2 || true
    exit 1
fi
