#!/bin/sh
set -e

DATA_DIR="${HERMES_HOME:-/opt/data}"
mkdir -p \
  "$DATA_DIR/companies" \
  "$DATA_DIR/divisions/it/scripts" \
  "$DATA_DIR/shared/finance_scripts" \
  "$DATA_DIR/templates" \
  "$DATA_DIR/registry" \
  "$DATA_DIR/incoming_telegram"

# Salin file seed hanya jika belum ada (-rn) agar data perusahaan di volume tidak tertimpa
cp -rn /opt/seed/soul.md "$DATA_DIR/soul.md" 2>/dev/null || true
cp -rn /opt/seed/templates/* "$DATA_DIR/templates/" 2>/dev/null || true
cp -rn /opt/seed/shared/* "$DATA_DIR/shared/" 2>/dev/null || true
cp -rn /opt/seed/divisions/* "$DATA_DIR/divisions/" 2>/dev/null || true
cp -rn /opt/seed/companies/* "$DATA_DIR/companies/" 2>/dev/null || true

# Jika TARGET_COMPANY_SLUG diisi, kunci fokus agent ke satu perusahaan tersebut
if [ -n "$TARGET_COMPANY_SLUG" ]; then
  TARGET_SOUL="$DATA_DIR/companies/$TARGET_COMPANY_SLUG/soul.md"
  if [ -f "$TARGET_SOUL" ]; then
    cat <<EOF > "$DATA_DIR/soul.md"
# Locked Company Agent Mode — $TARGET_COMPANY_SLUG

Agent ini berjalan dalam mode **Bot Khusus Perusahaan** untuk slug \`$TARGET_COMPANY_SLUG\`.
- Hanya boleh membaca, memproses, dan menulis data di \`$DATA_DIR/companies/$TARGET_COMPANY_SLUG/\`.
- Dilarang mengakses atau menampilkan data milik perusahaan lain.
- Dilarang menjalankan pembuatan perusahaan baru, penghapusan folder, atau perubahan kode sistem/IT.

EOF
    cat "$TARGET_SOUL" >> "$DATA_DIR/soul.md"
  fi
fi

# --- TAMBAHAN BARU: auth_guard.py & agents_registry.json ---
# 1. Salin auth_guard.py ke folder skrip agar import dari run_journal.py dan clone_company.py berhasil
if [ -f /opt/seed/auth_guard.py ]; then
  cp -f /opt/seed/auth_guard.py "$DATA_DIR/shared/finance_scripts/auth_guard.py"
  cp -f /opt/seed/auth_guard.py "$DATA_DIR/divisions/it/scripts/auth_guard.py"
fi

# 2. Buat agents_registry.json jika belum ada di folder registry
if [ ! -f "$DATA_DIR/registry/agents_registry.json" ]; then
  if [ -f /opt/seed/agents_registry.json ] && [ -s /opt/seed/agents_registry.json ]; then
    cp /opt/seed/agents_registry.json "$DATA_DIR/registry/agents_registry.json"
  else
    printf '{"superadmins": [], "users": [], "agents": []}\n' > "$DATA_DIR/registry/agents_registry.json"
  fi
fi

export PYTHONPATH="$DATA_DIR/shared/finance_scripts:$DATA_DIR/divisions/it/scripts:${PYTHONPATH:-}"
# --- AKHIR TAMBAHAN BARU ---

exec hermes gateway
