from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.insert(0, str(CURRENT_DIR))

# Pastikan folder root repo masuk sys.path saat run_journal.py dijalankan dari subfolder perusahaan.
# Jaga-jaga jika file ini berada di path yang lebih dangkal (mis. root repo saat development):
# JANGAN pakai Path.parents[4] langsung karena akan IndexError.
for candidate in (Path(__file__).resolve().parent, *Path(__file__).resolve().parents):
    if str(candidate) not in sys.path:
        sys.path.insert(0, str(candidate))

from auth_guard import enforce_or_exit  # noqa: E402
from journal_engine import (  # noqa: E402
    DynamicCOAConfig,
    build_coa_from_excel,
    export_outputs,
    process_transactions,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Jalankan proses jurnal & laporan keuangan lengkap")
    parser.add_argument("--input", required=True, help="Path ke file Excel (.xlsx) transaksi input")
    parser.add_argument("--output-dir", required=True, help="Folder tujuan output file Excel")
    parser.add_argument("--coa-config", required=False, help="Path ke coa_config.json")
    parser.add_argument("--company-slug", default="default_company", help="Slug perusahaan")
    parser.add_argument("--company-name", default="Default Company", help="Nama resmi perusahaan")
    parser.add_argument("--user-id", required=True, help="Telegram User ID pengirim perintah")
    parser.add_argument("--registry", required=False, help="Path ke agents_registry.json")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    input_path = Path(args.input).expanduser().resolve()
    output_dir = Path(args.output_dir).expanduser().resolve()
    coa_path = (
        Path(args.coa_config).expanduser().resolve()
        if args.coa_config
        else (output_dir.parent / "coa_config.json").resolve()
    )

    # Lokasi registry: pakai --registry jika ada. Kalau tidak, utamakan HERMES_HOME
    # (sama dengan auth_guard.get_registry_path), lalu cari root data dari path
    # companies/<slug>/... , terakhir fallback /opt/data/registry/agents_registry.json.
    base_dir = Path(os.environ.get("HERMES_HOME", "/opt/data"))
    for parent in (output_dir, coa_path.parent):
        parts = parent.parts
        if "companies" in parts:
            idx = parts.index("companies")
            if idx > 0:
                base_dir = Path(*parts[:idx])
                break

    registry_path = (
        Path(args.registry).expanduser().resolve()
        if args.registry
        else (base_dir / "registry" / "agents_registry.json").resolve()
    )

    enforce_or_exit(
        user_id=args.user_id,
        action="run_journal",
        company_slug=args.company_slug,
        registry_path=str(registry_path),
    )

    if not input_path.exists():
        print(json.dumps({"status": "error", "message": f"File input tidak ditemukan: {input_path}"}))
        return 1

    try:
        config_exists = coa_path.exists()
        existing_cfg = (
            DynamicCOAConfig.from_json(coa_path)
            if config_exists
            else DynamicCOAConfig.indonesian_standard(args.company_slug, args.company_name)
        )
        coa_cfg = build_coa_from_excel(
            input_path=input_path,
            existing_config=existing_cfg,
            config_exists=config_exists,
            company_slug=args.company_slug,
            company_name=args.company_name,
        )
        coa_cfg.save_json(coa_path)

        results = process_transactions(input_path, coa_cfg)
        out_paths = export_outputs(results, output_dir)

        summary_map = {
            row["pos"]: float(row["nilai"])
            for _, row in results["ringkasan_keuangan"].iterrows()
        }

        summary = {
            "status": "ok",
            "company_slug": coa_cfg.company_slug,
            "company_name": coa_cfg.company_name,
            "coa_source": coa_cfg.source,
            "has_custom_coa": coa_cfg.has_custom_coa,
            "coa_config": str(coa_path),
            "total_accounts_in_coa": len(coa_cfg.accounts),
            "input_file": str(input_path),
            "jurnal_rows": int(len(results["jurnal_umum"])),
            "rekap_penjualan_rows": int(len(results["rekap_penjualan"])),
            "needs_review_rows": int(len(results["needs_review"])),
            "total_debit": float(results["jurnal_umum"]["debit"].sum()) if not results["jurnal_umum"].empty else 0.0,
            "total_kredit": float(results["jurnal_umum"]["kredit"].sum()) if not results["jurnal_umum"].empty else 0.0,
            "pendapatan_usaha": summary_map.get("Pendapatan Usaha", 0.0),
            "beban_langsung_hpp": summary_map.get("Beban Langsung / HPP", 0.0),
            "beban_operasional": summary_map.get("Beban Operasional & Admin", 0.0),
            "laba_rugi_bersih": summary_map.get("Laba / Rugi Bersih Indikatif", 0.0),
            "kas_masuk": summary_map.get("Total Kas Masuk", 0.0),
            "kas_keluar": summary_map.get("Total Kas Keluar", 0.0),
            "arus_kas_bersih": summary_map.get("Arus Kas Bersih", 0.0),
            "piutang_ar": summary_map.get("Total Piutang Usaha (AR)", 0.0),
            "utang_ap": summary_map.get("Total Utang Usaha (AP)", 0.0),
            "outputs": {k: str(v) for k, v in out_paths.items()},
        }
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())