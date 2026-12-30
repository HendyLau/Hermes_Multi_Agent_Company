from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

from auth_guard import enforce_or_exit

BASE_DIR_DEFAULT = Path("/opt/data")


def slugify(text: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower()).strip("_")
    return clean or "perusahaan_baru"


def _replace_company_refs(
    file_path: Path,
    old_slug: str,
    old_name: str,
    new_slug: str,
    new_name: str,
    agent_name: str,
) -> None:
    if not file_path.exists():
        return
    content = file_path.read_text(encoding="utf-8")
    updated = (
        content.replace(f"/opt/data/companies/{old_slug}", f"/opt/data/companies/{new_slug}")
        .replace(f"companies/{old_slug}", f"companies/{new_slug}")
        .replace("{{AGENT_NAME}}", agent_name)
        .replace(old_name, new_name)
        .replace(old_slug, new_slug)
    )
    file_path.write_text(updated, encoding="utf-8")


def _register_agent(
    base_dir: Path,
    agent_name: str,
    company_slug: str,
    company_name: str,
    allowed_users: list[str] | None = None,
) -> dict[str, object]:
    registry_path = base_dir / "registry" / "agents_registry.json"
    registry_path.parent.mkdir(parents=True, exist_ok=True)

    if registry_path.exists():
        try:
            data = json.loads(registry_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                data = {}
        except Exception:
            data = {}
    else:
        data = {}

    # Normalisasi schema: auth_guard.py membaca superadmins (list) dan users (dict).
    # Jangan pernah menghilangkan key yang sudah ada saat menulis ulang file.
    if not isinstance(data.get("superadmins"), list):
        data["superadmins"] = []
    if not isinstance(data.get("users"), dict):
        data["users"] = {}
    if not isinstance(data.get("companies"), dict):
        data["companies"] = {}
    if not isinstance(data.get("agents"), list):
        data["agents"] = []

    agents_list: list[dict[str, object]] = data["agents"]
    agent_slug = slugify(agent_name)
    entry: dict[str, object] = {
        "agent_name": agent_name,
        "agent_slug": agent_slug,
        "company_slug": company_slug,
        "company_name": company_name,
        "allowed_telegram_users": allowed_users or [],
        "status": "active",
    }

    replaced = False
    for idx, item in enumerate(agents_list):
        if item.get("company_slug") == company_slug or item.get("agent_slug") == agent_slug:
            agents_list[idx] = entry
            replaced = True
            break
    if not replaced:
        agents_list.append(entry)

    data["agents"] = agents_list
    data.setdefault("superadmins", [])
    data.setdefault("users", {})
    data.setdefault("companies", {})
    registry_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return entry


def clone_company(
    base_dir: Path,
    source_slug: str,
    new_slug: str,
    new_name: str,
    agent_name: str = "",
    business_field: str = "Umum / Jasa & Perdagangan",
    location: str = "Indonesia",
    coa_excel: Path | None = None,
    allowed_users: list[str] | None = None,
) -> dict[str, object]:
    src_dir = base_dir / "companies" / slugify(source_slug)
    if not src_dir.exists():
        raise FileNotFoundError(f"Folder perusahaan sumber tidak ditemukan: {src_dir}")

    target_slug = slugify(new_slug or new_name)
    target_name = new_name.strip() or target_slug.replace("_", " ").title()
    resolved_agent_name = agent_name.strip() if agent_name and agent_name.strip() else f"{target_name} Agent"

    dst_dir = base_dir / "companies" / target_slug
    if dst_dir.exists():
        raise FileExistsError(f"Folder perusahaan tujuan sudah ada: {dst_dir}")

    shutil.copytree(src_dir, dst_dir)

    finance_dir = dst_dir / "divisions" / "finance"
    for sub in ("incoming", "outputs"):
        sub_dir = finance_dir / sub
        sub_dir.mkdir(parents=True, exist_ok=True)
        for item in sub_dir.iterdir():
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()

    old_coa_json = finance_dir / "coa_config.json"
    if old_coa_json.exists():
        old_coa_json.unlink()

    master_scripts = base_dir / "shared" / "finance_scripts"
    target_scripts = finance_dir / "scripts"
    target_scripts.mkdir(parents=True, exist_ok=True)
    for fname in ("journal_engine.py", "run_journal.py"):
        src_script = master_scripts / fname
        if src_script.exists():
            shutil.copy2(src_script, target_scripts / fname)

    old_name = source_slug.replace("_", " ").title()
    profile_path = dst_dir / "profile.json"
    if profile_path.exists():
        try:
            old_profile = json.loads(profile_path.read_text(encoding="utf-8"))
            old_name = str(old_profile.get("company_name") or old_name)
        except Exception:
            pass

    new_profile = {
        "company_slug": target_slug,
        "company_name": target_name,
        "agent_name": resolved_agent_name,
        "agent_slug": slugify(resolved_agent_name),
        "business_field": business_field,
        "location": location,
        "currency": "IDR",
        "cloned_from": slugify(source_slug),
    }
    profile_path.write_text(json.dumps(new_profile, ensure_ascii=False, indent=2), encoding="utf-8")

    _replace_company_refs(
        dst_dir / "soul.md", slugify(source_slug), old_name, target_slug, target_name, resolved_agent_name
    )
    _replace_company_refs(
        finance_dir / "SKILL.md", slugify(source_slug), old_name, target_slug, target_name, resolved_agent_name
    )
    _replace_company_refs(
        dst_dir / "divisions" / "it" / "SKILL.md",
        slugify(source_slug),
        old_name,
        target_slug,
        target_name,
        resolved_agent_name,
    )

    if str(target_scripts) not in sys.path:
        sys.path.insert(0, str(target_scripts))
    from journal_engine import DynamicCOAConfig, build_coa_from_excel  # noqa: E402

    if coa_excel and coa_excel.exists():
        coa_cfg = build_coa_from_excel(
            input_path=coa_excel,
            existing_config=DynamicCOAConfig.indonesian_standard(target_slug, target_name),
            config_exists=False,
            company_slug=target_slug,
            company_name=target_name,
        )
        coa_cfg.source = f"excel_initial:{coa_excel.name}"
        coa_cfg.has_custom_coa = True
    else:
        coa_cfg = DynamicCOAConfig.indonesian_standard(target_slug, target_name)
        coa_cfg.source = "indonesian_standard"
        coa_cfg.has_custom_coa = False

    coa_cfg.save_json(old_coa_json)
    reg_entry = _register_agent(base_dir, resolved_agent_name, target_slug, target_name, allowed_users)

    return {
        "status": "ok",
        "cloned_from": slugify(source_slug),
        "agent": reg_entry,
        "company_slug": target_slug,
        "company_name": target_name,
        "company_dir": str(dst_dir),
        "coa_config": str(old_coa_json),
        "coa_source": coa_cfg.source,
        "has_custom_coa": coa_cfg.has_custom_coa,
        "total_accounts": len(coa_cfg.accounts),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Copy struktur perusahaan yang ada untuk membuat perusahaan baru")
    parser.add_argument("--base-dir", default=str(BASE_DIR_DEFAULT), help="Direktori root data")
    parser.add_argument("--source-slug", default="startech_partner_solution", help="Slug perusahaan sumber yang di-copy")
    parser.add_argument("--new-slug", required=True, help="Slug perusahaan baru")
    parser.add_argument("--new-name", required=True, help="Nama resmi perusahaan baru")
    parser.add_argument("--agent-name", default="", help="Nama agent khusus untuk perusahaan baru")
    parser.add_argument("--business-field", default="Umum / Jasa & Perdagangan", help="Bidang usaha")
    parser.add_argument("--location", default="Indonesia", help="Lokasi usaha")
    parser.add_argument("--coa-excel", required=False, help="Path file Excel COA jika disertakan")
    parser.add_argument("--allowed-users", default="", help="Daftar User ID Telegram dipisah koma")
    parser.add_argument("--user-id", required=True, help="Telegram User ID pengirim perintah")
    parser.add_argument("--registry", default=None, help="Path custom ke agents_registry.json")
    args = parser.parse_args()

    resolved_base_dir = Path(args.base_dir).expanduser().resolve()
    resolved_registry = args.registry or str(resolved_base_dir / "registry" / "agents_registry.json")

    enforce_or_exit(
        user_id=args.user_id,
        action="clone_company",
        registry_path=resolved_registry,
    )

    coa_excel_path = Path(args.coa_excel).expanduser().resolve() if args.coa_excel else None
    users = [u.strip() for u in args.allowed_users.split(",") if u.strip()]

    result = clone_company(
        base_dir=resolved_base_dir,
        source_slug=args.source_slug,
        new_slug=args.new_slug,
        new_name=args.new_name,
        agent_name=args.agent_name,
        business_field=args.business_field,
        location=args.location,
        coa_excel=coa_excel_path,
        allowed_users=users,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())