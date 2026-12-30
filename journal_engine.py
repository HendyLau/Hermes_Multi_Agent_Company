from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd


@dataclass
class AccountRule:
    code: str
    name: str
    category: str
    normal_balance: str
    role: str
    keywords: tuple[str, ...] = ()
    extra_fields: dict[str, Any] = field(default_factory=dict)


@dataclass
class DynamicCOAConfig:
    company_slug: str = "default_company"
    company_name: str = "Default Company"
    source: str = "indonesian_standard"
    has_custom_coa: bool = False
    accounts: dict[str, AccountRule] = field(default_factory=dict)
    default_roles: dict[str, str] = field(default_factory=dict)
    expense_keywords: tuple[str, ...] = (
        "beban", "biaya", "belanja", "bayar", "tagihan", "sewa", "listrik",
        "internet", "pulsa", "kuota", "vps", "server", "hosting", "domain",
        "ongkir", "pengiriman", "gaji", "salary", "atk"
    )
    paid_statuses: tuple[str, ...] = ("paid", "lunas", "settled", "success", "sukses", "done")
    unpaid_statuses: tuple[str, ...] = ("unpaid", "belum lunas", "piutang", "hutang", "utang", "due")
    review_statuses: tuple[str, ...] = ("pending", "refund", "void", "batal", "cancel", "partial")

    @classmethod
    def indonesian_standard(
        cls,
        company_slug: str = "default_company",
        company_name: str = "Default Company",
    ) -> "DynamicCOAConfig":
        raw_accounts = [
            AccountRule("1-101", "Kas", "aset_lancar", "debit", "cash", ("kas", "tunai", "cash")),
            AccountRule(
                "1-102", "Bank", "aset_lancar", "debit", "bank",
                ("bank", "bca", "mandiri", "bni", "bri", "transfer", "qris", "gateway", "ipaymu", "midtrans", "duitku", "payoneer", "e-wallet", "ewallet")
            ),
            AccountRule("1-103", "Piutang Usaha", "aset_lancar", "debit", "ar", ("piutang", "tagihan", "invoice", "belum lunas")),
            AccountRule("1-104", "Persediaan Barang Dagang", "aset_lancar", "debit", "inventory", ("persediaan", "stok", "barang dagang")),
            AccountRule("1-201", "Peralatan & Perlengkapan", "aset_tetap", "debit", "fixed_asset", ("peralatan", "perlengkapan", "komputer", "printer", "laptop")),
            AccountRule("2-101", "Utang Usaha", "kewajiban_lancar", "credit", "ap", ("utang usaha", "hutang usaha", "utang", "hutang", "tagihan pemasok")),
            AccountRule("2-102", "Utang Pajak", "kewajiban_lancar", "credit", "tax_payable", ("pph", "ppn", "pajak")),
            AccountRule("3-101", "Modal Disetor", "ekuitas", "credit", "equity", ("modal", "setoran modal")),
            AccountRule("3-102", "Prive / Dividen", "ekuitas", "debit", "draw", ("prive", "dividen", "pengambilan pemilik")),
            AccountRule(
                "4-101", "Pendapatan Usaha / Penjualan", "pendapatan", "credit", "revenue",
                ("pendapatan", "penjualan", "jasa", "proyek", "project", "layanan", "omzet")
            ),
            AccountRule(
                "5-101", "Beban Pokok Penjualan (HPP)", "beban", "debit", "cogs",
                ("hpp", "beban pokok", "harga pokok", "ongkir", "pengiriman", "subkon", "bahan baku")
            ),
            AccountRule(
                "5-201", "Beban Operasional & Administrasi", "beban", "debit", "opex",
                ("beban operasional", "biaya operasional", "administrasi", "sewa", "listrik", "internet", "pulsa", "kuota", "gaji", "atk", "server", "hosting", "domain")
            ),
        ]
        return cls(
            company_slug=company_slug,
            company_name=company_name,
            source="indonesian_standard",
            has_custom_coa=False,
            accounts={a.code: a for a in raw_accounts},
            default_roles={
                "income_credit": "4-101",
                "income_debit_unpaid": "1-103",
                "expense_debit_default": "5-201",
                "expense_credit_unpaid": "2-101",
                "default_cash_bank": "1-102",
            },
        )

    @classmethod
    def from_json(cls, config_path: Path) -> "DynamicCOAConfig":
        data = json.loads(config_path.read_text(encoding="utf-8"))
        base = cls.indonesian_standard(
            company_slug=str(data.get("company_slug", "default_company")).strip(),
            company_name=str(data.get("company_name", "Default Company")).strip(),
        )
        base.source = str(data.get("source", "saved_json")).strip()
        base.has_custom_coa = bool(data.get("has_custom_coa", False))

        accounts: dict[str, AccountRule] = {}
        for item in data.get("accounts", []):
            code = str(item["code"]).strip()
            accounts[code] = AccountRule(
                code=code,
                name=str(item["name"]).strip(),
                category=str(item.get("category", "")).strip().lower(),
                normal_balance=str(item.get("normal_balance", "debit")).strip().lower(),
                role=str(item.get("role", "")).strip().lower(),
                keywords=tuple(str(k).strip().lower() for k in item.get("keywords", []) if str(k).strip()),
                extra_fields=dict(item.get("extra_fields", {})) if isinstance(item.get("extra_fields"), dict) else {},
            )
        if accounts:
            base.accounts = accounts
        if isinstance(data.get("default_roles"), dict):
            base.default_roles.update({str(k): str(v) for k, v in data["default_roles"].items() if str(v).strip()})
        flow_hints = data.get("flow_hints", {})
        if isinstance(flow_hints, dict) and flow_hints.get("expense_keywords"):
            base.expense_keywords = tuple(
                str(k).strip().lower() for k in flow_hints["expense_keywords"] if str(k).strip()
            )
        statuses = data.get("statuses", {})
        if isinstance(statuses, dict):
            if statuses.get("paid"):
                base.paid_statuses = tuple(str(s).strip().lower() for s in statuses["paid"] if str(s).strip())
            if statuses.get("unpaid"):
                base.unpaid_statuses = tuple(str(s).strip().lower() for s in statuses["unpaid"] if str(s).strip())
            if statuses.get("review"):
                base.review_statuses = tuple(str(s).strip().lower() for s in statuses["review"] if str(s).strip())
        return base

    def to_dict(self) -> dict[str, Any]:
        return {
            "company_slug": self.company_slug,
            "company_name": self.company_name,
            "source": self.source,
            "has_custom_coa": self.has_custom_coa,
            "accounts": [
                {
                    "code": a.code,
                    "name": a.name,
                    "category": a.category,
                    "normal_balance": a.normal_balance,
                    "role": a.role,
                    "keywords": list(a.keywords),
                    "extra_fields": a.extra_fields,
                }
                for a in self.accounts.values()
            ],
            "default_roles": self.default_roles,
            "flow_hints": {"expense_keywords": list(self.expense_keywords)},
            "statuses": {
                "paid": list(self.paid_statuses),
                "unpaid": list(self.unpaid_statuses),
                "review": list(self.review_statuses),
            },
        }

    def save_json(self, out_path: Path) -> None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    def get_account(self, code: str | None) -> tuple[str, str] | None:
        if not code:
            return None
        acc = self.accounts.get(str(code).strip())
        return (acc.code, acc.name) if acc else None

    def accounts_by_role(self, role: str) -> list[AccountRule]:
        target = role.strip().lower()
        return [acc for acc in self.accounts.values() if acc.role == target]

    def match_by_keywords(self, text: str, roles: set[str] | None = None) -> tuple[str, str] | None:
        low = text.strip().lower()
        if not low:
            return None
        for acc in self.accounts.values():
            if roles is not None and acc.role not in roles:
                continue
            for kw in acc.keywords:
                if kw and kw in low:
                    return (acc.code, acc.name)
        return None


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    return df.rename(columns={col: str(col).strip().lower().replace(" ", "_") for col in df.columns})


def _infer_role_and_category(code: str, name: str, raw_cat: str, raw_bal: str) -> tuple[str, str, str]:
    c = code.strip()
    n = name.strip().lower()
    cat = raw_cat.strip().lower()
    bal = raw_bal.strip().lower()

    if any(k in cat for k in ("aset", "asset", "aktiva", "harta")) or c.startswith("1"):
        category = cat or "aset"
        normal_bal = bal if bal in {"debit", "kredit", "credit"} else "debit"
        if any(k in n for k in ("kas", "cash", "tunai")):
            role = "cash"
        elif any(k in n for k in ("piutang", "ar", "receivable")):
            role = "ar"
        else:
            role = "bank"
        return role, category, normal_bal

    if any(k in cat for k in ("kewajiban", "liabilitas", "liability", "utang", "hutang")) or c.startswith("2"):
        category = cat or "kewajiban"
        normal_bal = bal if bal in {"debit", "kredit", "credit"} else "credit"
        return "ap", category, normal_bal

    if any(k in cat for k in ("ekuitas", "equity", "modal")) or c.startswith("3"):
        category = cat or "ekuitas"
        normal_bal = bal if bal in {"debit", "kredit", "credit"} else "credit"
        return "equity", category, normal_bal

    if any(k in cat for k in ("pendapatan", "revenue", "income", "penjualan")) or c.startswith("4"):
        category = cat or "pendapatan"
        normal_bal = bal if bal in {"debit", "kredit", "credit"} else "credit"
        return "revenue", category, normal_bal

    category = cat or "beban"
    normal_bal = bal if bal in {"debit", "kredit", "credit"} else "debit"
    if any(k in n for k in ("hpp", "cogs", "beban pokok", "harga pokok", "ongkir", "pengiriman", "subkon")):
        role = "cogs"
    else:
        role = "opex"
    return role, category, normal_bal


def _extract_coa_from_excel(excel_file: pd.ExcelFile) -> dict[str, AccountRule]:
    sheet_map = {s.strip().lower().replace(" ", "_"): s for s in excel_file.sheet_names}
    coa_sheet_candidates = ("coa", "akun", "chart_of_accounts", "daftar_akun")
    matched_sheet = next((sheet_map[k] for k in coa_sheet_candidates if k in sheet_map), None)

    parsed_accounts: dict[str, AccountRule] = {}

    if matched_sheet:
        raw_coa_df = excel_file.parse(matched_sheet)
        coa_df = _normalize_columns(raw_coa_df)
        code_col = next((c for c in ("kode_akun", "kode", "account_code", "code", "no_akun") if c in coa_df.columns), None)
        name_col = next((c for c in ("nama_akun", "nama", "account_name", "name", "uraian", "akun") if c in coa_df.columns), None)
        cat_col = next((c for c in ("kategori", "category", "kelompok", "tipe", "golongan") if c in coa_df.columns), None)
        bal_col = next((c for c in ("saldo_normal", "normal_balance", "posisi", "saldo") if c in coa_df.columns), None)
        kw_col = next((c for c in ("keywords", "keyword", "kata_kunci") if c in coa_df.columns), None)

        if code_col and name_col:
            for _, r in coa_df.iterrows():
                code = "" if pd.isna(r.get(code_col)) else str(r.get(code_col)).strip()
                name = "" if pd.isna(r.get(name_col)) else str(r.get(name_col)).strip()
                if not code or not name:
                    continue
                raw_cat = "" if not cat_col or pd.isna(r.get(cat_col)) else str(r.get(cat_col)).strip()
                raw_bal = "" if not bal_col or pd.isna(r.get(bal_col)) else str(r.get(bal_col)).strip()
                role, category, normal_bal = _infer_role_and_category(code, name, raw_cat, raw_bal)

                kws: list[str] = [name.lower()]
                if kw_col and not pd.isna(r.get(kw_col)):
                    kws.extend([k.strip().lower() for k in str(r.get(kw_col)).split(",") if k.strip()])

                extras = {
                    k: (None if pd.isna(v) else v)
                    for k, v in r.to_dict().items()
                    if k not in {code_col, name_col, cat_col, bal_col, kw_col}
                }

                parsed_accounts[code] = AccountRule(
                    code=code,
                    name=name,
                    category=category,
                    normal_balance=normal_bal,
                    role=role,
                    keywords=tuple(dict.fromkeys(kws)),
                    extra_fields=extras,
                )
            if parsed_accounts:
                return parsed_accounts

    tx_df = _normalize_columns(excel_file.parse(excel_file.sheet_names[0]))
    tx_acc_col = next((c for c in ("kode_akun", "akun", "coa") if c in tx_df.columns), None)
    if tx_acc_col:
        for raw_val in tx_df[tx_acc_col].dropna().unique():
            text = str(raw_val).strip()
            if not text:
                continue
            if " - " in text:
                code, name = [p.strip() for p in text.split(" - ", 1)]
            else:
                code, name = text, text
            if code and code not in parsed_accounts:
                role, category, normal_bal = _infer_role_and_category(code, name, "", "")
                parsed_accounts[code] = AccountRule(
                    code=code,
                    name=name,
                    category=category,
                    normal_balance=normal_bal,
                    role=role,
                    keywords=(name.lower(),),
                )

    return parsed_accounts


def build_coa_from_excel(
    input_path: Path,
    existing_config: DynamicCOAConfig | None,
    config_exists: bool,
    company_slug: str = "default_company",
    company_name: str = "Default Company",
) -> DynamicCOAConfig:
    excel_file = pd.ExcelFile(input_path)
    excel_accounts = _extract_coa_from_excel(excel_file)

    if config_exists and existing_config is not None:
        cfg = existing_config
        cfg.company_slug = company_slug
        cfg.company_name = company_name
    else:
        cfg = DynamicCOAConfig.indonesian_standard(company_slug, company_name)
        cfg.has_custom_coa = False

    if not config_exists and excel_accounts:
        cfg.accounts = excel_accounts
        cfg.has_custom_coa = True
        cfg.source = f"excel_initial:{input_path.name}"
        for role_key, default_code_key in [
            ("revenue", "income_credit"),
            ("ar", "income_debit_unpaid"),
            ("opex", "expense_debit_default"),
            ("ap", "expense_credit_unpaid"),
            ("bank", "default_cash_bank"),
        ]:
            role_accs = cfg.accounts_by_role(role_key)
            if role_accs:
                cfg.default_roles[default_code_key] = role_accs[0].code
        return cfg

    if not config_exists and not excel_accounts:
        cfg.has_custom_coa = False
        cfg.source = "indonesian_standard"
        return cfg

    if config_exists and excel_accounts:
        added = 0
        for code, rule in excel_accounts.items():
            if code not in cfg.accounts:
                cfg.accounts[code] = rule
                added += 1
            else:
                merged_kw = tuple(dict.fromkeys(list(cfg.accounts[code].keywords) + list(rule.keywords)))
                cfg.accounts[code].keywords = merged_kw
        if added > 0:
            cfg.has_custom_coa = True
            cfg.source = f"excel_merged(+{added})"
        else:
            cfg.source = "existing_saved_coa"
        return cfg

    cfg.source = "existing_saved_coa"
    return cfg


def _parse_nominal(val: Any) -> float | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    text = str(val).strip()
    if not text:
        return None
    text = text.replace("Rp", "").replace("rp", "").replace("IDR", "").replace("idr", "").strip()
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif text.count(".") > 1:
        text = text.replace(".", "")
    elif "," in text:
        parts = text.split(",")
        if len(parts[-1]) == 3 and len(parts[0]) >= 1:
            text = text.replace(",", "")
        else:
            text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def _parse_date(val: Any) -> str | None:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    parsed = pd.to_datetime(val, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.strftime("%Y-%m-%d")


def _detect_flow_type(row_dict: dict[str, Any], item: str, cfg: DynamicCOAConfig) -> str:
    for col in ("tipe", "jenis", "arus_kas", "flow"):
        if col in row_dict and row_dict[col] is not None and not pd.isna(row_dict[col]):
            val = str(row_dict[col]).strip().lower()
            if val in ("expense", "pengeluaran", "keluar", "biaya", "beban", "out"):
                return "expense"
            if val in ("income", "pemasukan", "masuk", "pendapatan", "penjualan", "in"):
                return "income"

    item_low = item.lower()
    if any(k in item_low for k in cfg.expense_keywords):
        return "expense"
    if cfg.match_by_keywords(item, roles={"cogs", "opex", "expense"}) is not None:
        return "expense"
    return "income"


def _resolve_cash_or_bank(metode: str, cfg: DynamicCOAConfig) -> tuple[str, str] | None:
    matched = cfg.match_by_keywords(metode, roles={"cash", "bank"})
    if matched:
        return matched
    if metode.strip():
        default_cb = cfg.default_roles.get("default_cash_bank")
        acc = cfg.get_account(default_cb)
        if acc:
            return acc
        for role in ("bank", "cash"):
            role_accs = cfg.accounts_by_role(role)
            if role_accs:
                return (role_accs[0].code, role_accs[0].name)
    return None


def _map_transaction(
    row_dict: dict[str, Any],
    flow_type: str,
    item: str,
    status: str,
    metode: str,
    cfg: DynamicCOAConfig,
) -> tuple[tuple[str, str] | None, tuple[str, str] | None, str | None]:
    st = status.strip().lower()
    if any(k in st for k in cfg.review_statuses):
        return None, None, f"Status '{status}' perlu review/konfirmasi"

    is_unpaid = any(k in st for k in cfg.unpaid_statuses)
    is_paid = (not st) or any(k in st for k in cfg.paid_statuses)
    if not is_paid and not is_unpaid:
        return None, None, f"Status tidak dikenali: '{status}'"

    if flow_type == "income":
        credit_acc = cfg.match_by_keywords(item, roles={"revenue", "income"}) or cfg.get_account(
            cfg.default_roles.get("income_credit")
        )
        if credit_acc is None:
            return None, None, "Akun pendapatan tidak ditemukan di COA"

        if is_unpaid:
            debit_acc = cfg.get_account(cfg.default_roles.get("income_debit_unpaid"))
            if debit_acc is None:
                ar_list = cfg.accounts_by_role("ar")
                debit_acc = (ar_list[0].code, ar_list[0].name) if ar_list else None
            if debit_acc is None:
                return None, None, "Akun piutang (AR) tidak ditemukan di COA"
            return debit_acc, credit_acc, None

        debit_acc = _resolve_cash_or_bank(metode, cfg)
        if debit_acc is None:
            return None, None, "Metode pembayaran kosong/tidak cocok dengan akun kas/bank di COA"
        return debit_acc, credit_acc, None

    debit_acc = cfg.match_by_keywords(item, roles={"cogs", "opex", "expense"}) or cfg.get_account(
        cfg.default_roles.get("expense_debit_default")
    )
    if debit_acc is None:
        return None, None, "Akun beban/biaya tidak ditemukan di COA"

    if is_unpaid:
        credit_acc = cfg.get_account(cfg.default_roles.get("expense_credit_unpaid"))
        if credit_acc is None:
            ap_list = cfg.accounts_by_role("ap")
            credit_acc = (ap_list[0].code, ap_list[0].name) if ap_list else None
        if credit_acc is None:
            return None, None, "Akun utang (AP) tidak ditemukan di COA"
        return debit_acc, credit_acc, None

    credit_acc = _resolve_cash_or_bank(metode, cfg)
    if credit_acc is None:
        return None, None, "Metode pembayaran kosong/tidak cocok dengan akun kas/bank di COA"
    return debit_acc, credit_acc, None


def process_transactions(input_path: Path, cfg: DynamicCOAConfig) -> dict[str, pd.DataFrame]:
    excel_file = pd.ExcelFile(input_path)
    df = _normalize_columns(excel_file.parse(excel_file.sheet_names[0]))

    required_cols = {"tanggal", "item", "nominal", "status", "metode"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan di file input: {sorted(missing)}")

    journal_rows: list[dict[str, Any]] = []
    sales_rows: list[dict[str, Any]] = []
    review_rows: list[dict[str, Any]] = []
    cashflow_rows: list[dict[str, Any]] = []
    ar_ap_rows: list[dict[str, Any]] = []

    cash_bank_codes = {acc.code for acc in cfg.accounts.values() if acc.role in {"cash", "bank"}}
    ar_codes = {acc.code for acc in cfg.accounts.values() if acc.role == "ar"}
    ap_codes = {acc.code for acc in cfg.accounts.values() if acc.role == "ap"}
    cogs_codes = {acc.code for acc in cfg.accounts.values() if acc.role == "cogs"}

    total_revenue = 0.0
    total_cogs = 0.0
    total_opex = 0.0
    cash_in = 0.0
    cash_out = 0.0

    for idx, row in df.iterrows():
        row_no = idx + 2
        row_dict = row.to_dict()

        tgl_str = _parse_date(row_dict.get("tanggal"))
        item_str = "" if pd.isna(row_dict.get("item")) else str(row_dict.get("item")).strip()
        nominal_val = _parse_nominal(row_dict.get("nominal"))
        status_str = "" if pd.isna(row_dict.get("status")) else str(row_dict.get("status")).strip()
        metode_str = "" if pd.isna(row_dict.get("metode")) else str(row_dict.get("metode")).strip()

        reasons: list[str] = []
        if not tgl_str:
            reasons.append("Tanggal tidak valid / kosong")
        if not item_str:
            reasons.append("Item kosong")
        if nominal_val is None or nominal_val <= 0:
            reasons.append(f"Nominal tidak valid / <= 0 ({row_dict.get('nominal')})")

        flow_type = _detect_flow_type(row_dict, item_str, cfg)
        debit_acc, credit_acc, map_reason = _map_transaction(
            row_dict, flow_type, item_str, status_str, metode_str, cfg
        )
        if map_reason:
            reasons.append(map_reason)

        if reasons or debit_acc is None or credit_acc is None:
            review_item = dict(row_dict)
            review_item["baris_excel"] = row_no
            review_item["alasan_review"] = "; ".join(reasons)
            review_rows.append(review_item)
            continue

        amount = round(float(nominal_val), 2)
        ref_id = f"TRX-{row_no:04d}"
        d_code, d_name = debit_acc
        c_code, c_name = credit_acc

        journal_rows.append({
            "tanggal": tgl_str,
            "no_ref": ref_id,
            "kode_akun": d_code,
            "nama_akun": d_name,
            "keterangan": f"{item_str} [{metode_str or status_str or flow_type}]",
            "debit": amount,
            "kredit": 0.0,
        })
        journal_rows.append({
            "tanggal": tgl_str,
            "no_ref": ref_id,
            "kode_akun": c_code,
            "nama_akun": c_name,
            "keterangan": f"{item_str} [{status_str or flow_type}]",
            "debit": 0.0,
            "kredit": amount,
        })

        if flow_type == "income":
            total_revenue += amount
            sales_rows.append({
                "tanggal": tgl_str,
                "no_ref": ref_id,
                "item": item_str,
                "metode": metode_str or "N/A",
                "status": status_str or "paid",
                "akun_debit": f"{d_code} - {d_name}",
                "akun_kredit": f"{c_code} - {c_name}",
                "nominal": amount,
            })
            if d_code in cash_bank_codes:
                cash_in += amount
                cashflow_rows.append({
                    "tanggal": tgl_str,
                    "no_ref": ref_id,
                    "jenis_arus": "Kas Masuk",
                    "item": item_str,
                    "akun_kas_bank": f"{d_code} - {d_name}",
                    "masuk": amount,
                    "keluar": 0.0,
                })
            elif d_code in ar_codes:
                ar_ap_rows.append({
                    "tanggal": tgl_str,
                    "no_ref": ref_id,
                    "posisi": "Piutang Usaha (AR)",
                    "item": item_str,
                    "status": status_str or "unpaid",
                    "nominal": amount,
                })
        else:
            if d_code in cogs_codes:
                total_cogs += amount
            else:
                total_opex += amount

            if c_code in cash_bank_codes:
                cash_out += amount
                cashflow_rows.append({
                    "tanggal": tgl_str,
                    "no_ref": ref_id,
                    "jenis_arus": "Kas Keluar",
                    "item": item_str,
                    "akun_kas_bank": f"{c_code} - {c_name}",
                    "masuk": 0.0,
                    "keluar": amount,
                })
            elif c_code in ap_codes:
                ar_ap_rows.append({
                    "tanggal": tgl_str,
                    "no_ref": ref_id,
                    "posisi": "Utang Usaha (AP)",
                    "item": item_str,
                    "status": status_str or "unpaid",
                    "nominal": amount,
                })

    journal_df = pd.DataFrame(
        journal_rows,
        columns=["tanggal", "no_ref", "kode_akun", "nama_akun", "keterangan", "debit", "kredit"],
    )
    sales_df = pd.DataFrame(
        sales_rows,
        columns=["tanggal", "no_ref", "item", "metode", "status", "akun_debit", "akun_kredit", "nominal"],
    )
    review_df = pd.DataFrame(review_rows)

    if journal_df.empty:
        ledger_df = pd.DataFrame(columns=["kode_akun", "nama_akun", "total_debit", "total_kredit", "mutasi_bersih"])
    else:
        ledger_df = (
            journal_df.groupby(["kode_akun", "nama_akun"], as_index=False)[["debit", "kredit"]]
            .sum()
            .rename(columns={"debit": "total_debit", "kredit": "total_kredit"})
        )
        ledger_df["mutasi_bersih"] = ledger_df["total_debit"] - ledger_df["total_kredit"]

    gross_profit = total_revenue - total_cogs
    net_income = gross_profit - total_opex
    net_cashflow = cash_in - cash_out
    total_ar = sum(x["nominal"] for x in ar_ap_rows if x["posisi"].startswith("Piutang"))
    total_ap = sum(x["nominal"] for x in ar_ap_rows if x["posisi"].startswith("Utang"))

    summary_df = pd.DataFrame([
        {"kategori": "Laba Rugi", "pos": "Pendapatan Usaha", "nilai": round(total_revenue, 2)},
        {"kategori": "Laba Rugi", "pos": "Beban Langsung / HPP", "nilai": round(total_cogs, 2)},
        {"kategori": "Laba Rugi", "pos": "Laba / Rugi Kotor", "nilai": round(gross_profit, 2)},
        {"kategori": "Laba Rugi", "pos": "Beban Operasional & Admin", "nilai": round(total_opex, 2)},
        {"kategori": "Laba Rugi", "pos": "Laba / Rugi Bersih Indikatif", "nilai": round(net_income, 2)},
        {"kategori": "Arus Kas", "pos": "Total Kas Masuk", "nilai": round(cash_in, 2)},
        {"kategori": "Arus Kas", "pos": "Total Kas Keluar", "nilai": round(cash_out, 2)},
        {"kategori": "Arus Kas", "pos": "Arus Kas Bersih", "nilai": round(net_cashflow, 2)},
        {"kategori": "Piutang & Utang", "pos": "Total Piutang Usaha (AR)", "nilai": round(total_ar, 2)},
        {"kategori": "Piutang & Utang", "pos": "Total Utang Usaha (AP)", "nilai": round(total_ap, 2)},
    ])

    cashflow_df = pd.DataFrame(
        cashflow_rows,
        columns=["tanggal", "no_ref", "jenis_arus", "item", "akun_kas_bank", "masuk", "keluar"],
    )
    ar_ap_df = pd.DataFrame(
        ar_ap_rows,
        columns=["tanggal", "no_ref", "posisi", "item", "status", "nominal"],
    )

    return {
        "jurnal_umum": journal_df,
        "rekap_penjualan": sales_df,
        "buku_besar": ledger_df,
        "ringkasan_keuangan": summary_df,
        "arus_kas_detail": cashflow_df,
        "piutang_utang": ar_ap_df,
        "needs_review": review_df,
    }


def _write_styled_excel(path: Path, sheets: dict[str, pd.DataFrame], currency_cols: set[str]) -> None:
    with pd.ExcelWriter(path, engine="xlsxwriter") as writer:
        workbook = writer.book
        header_fmt = workbook.add_format({
            "bold": True,
            "font_color": "#FFFFFF",
            "bg_color": "#1F4E78",
            "border": 1,
            "align": "center",
            "valign": "vcenter",
        })
        money_fmt = workbook.add_format({"num_format": "#,##0", "border": 1, "align": "right"})
        text_fmt = workbook.add_format({"border": 1, "align": "left"})

        for sheet_name, df in sheets.items():
            safe_name = sheet_name[:31]
            if df.empty:
                pd.DataFrame({"info": ["Tidak ada data pada bagian ini"]}).to_excel(
                    writer, sheet_name=safe_name, index=False
                )
                continue

            df.to_excel(writer, sheet_name=safe_name, index=False, startrow=1, header=False)
            ws = writer.sheets[safe_name]

            for col_idx, col_name in enumerate(df.columns):
                ws.write(0, col_idx, str(col_name), header_fmt)
                is_money = str(col_name).strip().lower() in currency_cols
                max_len = max(len(str(col_name)), 12)

                for row_idx, val in enumerate(df[col_name], start=1):
                    if pd.isna(val):
                        ws.write(row_idx, col_idx, "", text_fmt)
                        continue
                    if is_money and isinstance(val, (int, float)):
                        ws.write_number(row_idx, col_idx, float(val), money_fmt)
                        max_len = max(max_len, len(f"{val:,.0f}"))
                    else:
                        ws.write(row_idx, col_idx, str(val), text_fmt)
                        max_len = max(max_len, len(str(val)))

                ws.set_column(col_idx, col_idx, min(max_len + 4, 45))


def export_outputs(results: dict[str, pd.DataFrame], output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    money_cols = {"debit", "kredit", "nominal", "total_debit", "total_kredit", "mutasi_bersih", "nilai", "masuk", "keluar"}

    paths = {
        "jurnal_umum": output_dir / "jurnal_umum.xlsx",
        "rekap_penjualan": output_dir / "rekap_penjualan.xlsx",
        "buku_besar": output_dir / "buku_besar.xlsx",
        "laporan_keuangan": output_dir / "laporan_keuangan.xlsx",
        "needs_review": output_dir / "needs_review.xlsx",
    }

    _write_styled_excel(paths["jurnal_umum"], {"Jurnal Umum": results["jurnal_umum"]}, money_cols)
    _write_styled_excel(paths["rekap_penjualan"], {"Rekap Penjualan": results["rekap_penjualan"]}, money_cols)
    _write_styled_excel(paths["buku_besar"], {"Buku Besar": results["buku_besar"]}, money_cols)
    _write_styled_excel(
        paths["laporan_keuangan"],
        {
            "Ringkasan Keuangan": results["ringkasan_keuangan"],
            "Arus Kas Detail": results["arus_kas_detail"],
            "Piutang & Utang": results["piutang_utang"],
        },
        money_cols,
    )
    _write_styled_excel(paths["needs_review"], {"Needs Review": results["needs_review"]}, money_cols)

    return paths