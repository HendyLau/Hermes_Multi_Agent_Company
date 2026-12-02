import json
import os
import shutil
import sys
from pathlib import Path


REPO_REGISTRY_TEMPLATE = Path(__file__).resolve().parent / "agents_registry.json"


def get_registry_path(registry_path: str | None = None) -> Path:
    if registry_path:
        return Path(registry_path)
    if os.environ.get("AGENTS_REGISTRY_PATH"):
        return Path(os.environ["AGENTS_REGISTRY_PATH"])
    return Path(os.environ.get("HERMES_HOME", "/opt/data")) / "agents_registry.json"


def load_registry(registry_path: str | None = None) -> dict:
    path = get_registry_path(registry_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    # Auto-seed dari template repo jika file registry belum ada
    if not path.exists():
        if REPO_REGISTRY_TEMPLATE.exists():
            shutil.copy2(REPO_REGISTRY_TEMPLATE, path)
        else:
            default_data = {"superadmins": [], "users": {}}
            path.write_text(json.dumps(default_data, indent=2), encoding="utf-8")

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    data.setdefault("superadmins", [])
    data.setdefault("users", {})
    return data


def authorize_action(
    user_id: int | str,
    action: str,
    company_slug: str | None = None,
    registry_path: str | None = None,
) -> tuple[bool, str]:
    """
    action: "clone_company" atau "run_journal"
    """
    try:
        uid_int = int(str(user_id).strip())
    except (ValueError, TypeError):
        return False, "Akses ditolak: Telegram User ID tidak valid."

    uid_str = str(uid_int)
    registry = load_registry(registry_path)

    superadmins = [int(x) for x in registry.get("superadmins", [])]
    if uid_int in superadmins:
        return True, f"Diizinkan sebagai superadmin ({action})."

    user_entry = registry.get("users", {}).get(uid_str)
    if not user_entry:
        return False, f"Akses ditolak: Telegram ID {uid_str} belum terdaftar."

    if action == "clone_company":
        return False, "Akses ditolak: hanya superadmin yang boleh membuat perusahaan baru."

    if action == "run_journal":
        allowed = [str(c).strip() for c in user_entry.get("allowed_companies", [])]
        target_slug = (company_slug or "").strip()
        if not target_slug:
            return False, "Akses ditolak: company_slug wajib diisi."
        if target_slug not in allowed:
            return (
                False,
                f"Akses ditolak: Telegram ID {uid_str} tidak punya izin ke '{target_slug}'.",
            )
        return True, f"Diizinkan memproses jurnal untuk '{target_slug}'."

    return False, f"Akses ditolak: aksi '{action}' tidak dikenali."


def enforce_or_exit(
    user_id: int | str,
    action: str,
    company_slug: str | None = None,
    registry_path: str | None = None,
) -> None:
    allowed, message = authorize_action(user_id, action, company_slug, registry_path)
    if not allowed:
        print(f"[AUTH ERROR] {message}", file=sys.stderr)
        sys.exit(1)
