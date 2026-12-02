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

exec hermes gateway