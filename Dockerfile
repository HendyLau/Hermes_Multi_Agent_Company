#!/usr/bin/env sh
set -e

# Buat direktori utama di /opt/data
mkdir -p /opt/data/shared/finance_scripts
mkdir -p /opt/data/divisions/it/scripts
mkdir -p /opt/data/registry
mkdir -p /opt/data/companies
mkdir -p /opt/data/outputs

# 1. Sinkronkan soul.md
if [ -f /opt/seed/soul.md ]; then
  cp -f /opt/seed/soul.md /opt/data/soul.md
fi

# 2. Sinkronkan folder shared, divisions, templates, dan companies
if [ -d /opt/seed/shared ]; then
  cp -rf /opt/seed/shared/. /opt/data/shared/
fi

if [ -d /opt/seed/divisions ]; then
  cp -rf /opt/seed/divisions/. /opt/data/divisions/
fi

if [ -d /opt/seed/templates ]; then
  mkdir -p /opt/data/templates
  cp -rf /opt/seed/templates/. /opt/data/templates/
fi

if [ -d /opt/seed/companies ]; then
  cp -rf /opt/seed/companies/. /opt/data/companies/
fi

# 3. Pastikan run_journal.py & journal_engine.py ada di folder finance_scripts
if [ -f /opt/seed/run_journal.py ] && [ ! -f /opt/data/shared/finance_scripts/run_journal.py ]; then
  cp -f /opt/seed/run_journal.py /opt/data/shared/finance_scripts/run_journal.py
fi

if [ -f /opt/seed/journal_engine.py ] && [ ! -f /opt/data/shared/finance_scripts/journal_engine.py ]; then
  cp -f /opt/seed/journal_engine.py /opt/data/shared/finance_scripts/journal_engine.py
fi

# 4. Pastikan auth_guard.py tersedia di folder skrip yang meng-import-nya
if [ -f /opt/seed/auth_guard.py ]; then
  cp -f /opt/seed/auth_guard.py /opt/data/shared/finance_scripts/auth_guard.py
  cp -f /opt/seed/auth_guard.py /opt/data/divisions/it/scripts/auth_guard.py
fi

# 5. Pastikan agents_registry.json tersedia di /opt/data/registry/
if [ -f /opt/seed/agents_registry.json ] && [ -s /opt/seed/agents_registry.json ]; then
  cp -f /opt/seed/agents_registry.json /opt/data/registry/agents_registry.json
elif [ ! -f /opt/data/registry/agents_registry.json ]; then
  printf '{"superadmins": [], "users": [], "agents": []}\n' > /opt/data/registry/agents_registry.json
fi

# Pastikan direktori skrip ada di PYTHONPATH
export PYTHONPATH="/opt/data/shared/finance_scripts:/opt/data/divisions/it/scripts:${PYTHONPATH:-}"

# Jalankan perintah argumen jika diberikan, atau jalankan hermes gateway
if [ "$#" -gt 0 ]; then
  exec "$@"
fi

if command -v hermes >/dev/null 2>&1; then
  exec hermes gateway
fi

tail -f /dev/null
