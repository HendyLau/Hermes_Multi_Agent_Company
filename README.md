# Hermes Multi-Agent Company

> **English** | [Bahasa Indonesia](#bahasa-indonesia)

A **multi-company & multi-division** system built on Hermes Agent, running in Docker and driven from Telegram.
Each company has its own data folder (chart of accounts, incoming transactions, report outputs) and each division has its own agent & scripts.
Every accounting figure and Excel file is computed by Python scripts (`pandas` + `XlsxWriter`) — **never** by the LLM.

## Features

- **Isolated multi-company** — data lives in `$HERMES_HOME/companies/<company_slug>/` (`coa_config.json`, `incoming/`, `outputs/`).
- **Dynamic chart of accounts** — uses the Indonesian standard COA (`indonesian_standard`) or a custom COA from an uploaded Excel file. Custom COAs sent later are *merged* into `coa_config.json` without removing existing accounts.
- **Automatic journaling** — from a transaction Excel file it produces `jurnal_umum.xlsx`, `rekap_penjualan.xlsx`, `buku_besar.xlsx`, `laporan_keuangan.xlsx` (income statement, cash flow, AR/AP), and `needs_review.xlsx` for questionable rows.
- **Clone a new company** — `clone_company.py` copies an existing company structure, fills in the company `soul.md`, and registers the agent in `agents_registry.json`.
- **Telegram access control** — `auth_guard.py` distinguishes `superadmins` (all companies, may clone/add users) from `users` (only their `allowed_companies`, cannot clone). Unregistered users are rejected.
- **Company-locked bot mode** — set `TARGET_COMPANY_SLUG` to lock the bot to a single company.

## Repo Structure

```
.
├── Dockerfile                  # Hermes agent image + pandas/openpyxl/xlsxwriter, copies seed to /opt/seed
├── entrypoint.sh               # prepares $HERMES_HOME (default /opt/data), copies seed, then `exec hermes gateway`
├── soul.md                     # global system soul: multi-company, divisions, access rules
├── auth_guard.py               # Telegram user authorization check (superadmin vs regular user)
├── agents_registry.json        # registry template: superadmins, users, companies, agents
├── journal_engine.py           # (root copy) accounting engine
├── run_journal.py              # (root copy) accounting CLI
├── templates/
│   ├── company_soul.md         # company soul template ({{COMPANY_SLUG}}, {{AGENT_NAME}}, ...)
│   ├── finance_skill.md        # Finance division skill
│   └── it_skill.md             # IT division skill
├── divisions/
│   └── it/scripts/clone_company.py
├── shared/
│   └── finance_scripts/
│       ├── journal_engine.py   # accounting engine (COA, account matching, journal, reports)
│       └── run_journal.py      # CLI: transaction Excel → 5 output files
├── companies/
│   └── startech_partner_solution/profile.json
└── outputs/                    # sample output for the sample company
```

## How It Works in the Container

`Dockerfile` copies the repo files to `/opt/seed`. On startup, `entrypoint.sh`:

1. Creates folders under `$HERMES_HOME` (default `/opt/data`): `companies/`, `divisions/it/scripts/`, `shared/finance_scripts/`, `templates/`, `registry/`, `incoming_telegram/`.
2. Copies seed files **only if missing** (`cp -rn`, safe for persistent volumes) so company data is never overwritten.
3. Copies `auth_guard.py` into the script folders.
4. Creates `registry/agents_registry.json` from the template if absent.
5. Runs `hermes gateway`.

> Note: `/opt/seed` is only the **initial seed**. The agent reads/writes data under `$HERMES_HOME` (default `/opt/data`).

## Running

```bash
docker build -t hermes-multi-agent-company .
docker run -d --name hermes \
  -e HERMES_HOME=/opt/data \
  -v hermes-data:/opt/data \
  hermes-multi-agent-company
```

### Environment

| Variable | Default | Description |
|---|---|---|
| `HERMES_HOME` | `/opt/data` | Data folder: `companies/`, `registry/`, `divisions/`, `shared/`, `soul.md` |
| `TARGET_COMPANY_SLUG` | (empty) | If set, the bot is locked to one company and uses `companies/<slug>/soul.md` |

## Registry & Access Control

`$HERMES_HOME/registry/agents_registry.json`:

```json
{
  "superadmins": [123456789],
  "users": {
    "111222333": { "allowed_companies": ["startech_partner_solution"] }
  },
  "companies": {},
  "agents": []
}
```

- `superadmins` — list of Telegram user IDs (int/string); may run `run_journal.py` for all companies and `clone_company.py`.
- `users` — **object**, key = Telegram ID, value `{"allowed_companies": [...]}`. May only process companies they are allowed.
- `companies`, `agents` — populated automatically by `clone_company.py`.
- Unregistered Telegram ID → request rejected. If the registry file is empty/corrupt, `auth_guard.py` automatically copies the template from the repo.

## Finance Division — `run_journal.py`

The input Excel must have these columns (names are normalized to lowercase with `_`, e.g. `Tanggal`, `Item`, `Nominal`, `Status`, `Metode`, `Tipe`):

| Column | Description |
|---|---|
| `tanggal` | transaction date |
| `item` | transaction description (used to match COA accounts) |
| `nominal` | amount |
| `status` | `lunas` / `belum lunas` (settled & unknown status → `needs_review`) |
| `metode` | `transfer`, `kas/tunai`, etc. — must match a cash/bank account in the COA |
| `tipe` | `income` / `expense` |

```bash
python run_journal.py \
  --input /path/transaksi.xlsx \
  --output-dir /opt/data/companies/startech_partner_solution/outputs \
  --coa-config /opt/data/companies/startech_partner_solution/coa_config.json \
  --company-slug startech_partner_solution \
  --company-name "StarTech Partner Solution" \
  --user-id 123456789 \
  --registry /opt/data/registry/agents_registry.json
```

Outputs in `--output-dir`: `jurnal_umum.xlsx`, `rekap_penjualan.xlsx`, `buku_besar.xlsx`, `laporan_keuangan.xlsx`, `needs_review.xlsx`.
Unclear rows go to `needs_review.xlsx` with a `alasan_review` reason; the journal stays balanced (debit = credit).

## IT Division — `clone_company.py`

```bash
python divisions/it/scripts/clone_company.py \
  --base-dir /opt/data \
  --source-slug startech_partner_solution \
  --new-slug nama_perusahaan \
  --new-name "Nama PT" \
  --agent-name "Nama Agent" \
  --business-field "Bidang Usaha" \
  --location "Jakarta" \
  --user-id 123456789 \
  --allowed-users 111222333
```

Result: new company folder at `companies/<new_slug>/` (fresh `coa_config.json` + filled `soul.md`), new entry in `registry/agents_registry.json`, and the referenced users' `allowed_companies` are updated. Use `--coa-excel` to load the COA from an Excel file.

## Local Development

```bash
pip install pandas openpyxl xlsxwriter
python run_journal.py --input t.xlsx --output-dir out --company-slug acme --company-name "Acme" --user-id 123
```

Outside the container, an `admin` registered in `--registry` or `HERMES_HOME/registry/agents_registry.json` is required for `run_journal.py` to pass the access check.

---

# Bahasa Indonesia

Sistem **multi-perusahaan & multi-divisi** berbasis Hermes Agent, berjalan di Docker dan dikendalikan lewat Telegram.
Setiap perusahaan punya folder data sendiri (COA, transaksi masuk, hasil laporan), dan setiap divisi punya agent & script sendiri.
Semua angka pembukuan dan file Excel dihitung oleh script Python (`pandas` + `XlsxWriter`) — **bukan** oleh LLM.

## Fitur

- **Multi-perusahaan terisolasi** — data di `$HERMES_HOME/companies/<company_slug>/` (`coa_config.json`, `incoming/`, `outputs/`).
- **COA dinamis** — memakai COA standar Indonesia (`indonesian_standard`) atau COA custom dari Excel yang diunggah. COA custom yang dikirim belakangan di-*merge* ke `coa_config.json` tanpa menghapus akun lama.
- **Jurnal otomatis** — dari file Excel transaksi dihasilkan `jurnal_umum.xlsx`, `rekap_penjualan.xlsx`, `buku_besar.xlsx`, `laporan_keuangan.xlsx` (laba rugi, arus kas, AR/AP), dan `needs_review.xlsx` untuk baris meragukan.
- **Clone perusahaan baru** — `clone_company.py` menyalin struktur perusahaan yang ada, mengisi `soul.md` perusahaan, dan mendaftarkan agent di `agents_registry.json`.
- **Hak akses Telegram** — `auth_guard.py` membedakan `superadmins` (semua perusahaan, boleh clone/tambah user) dan `users` (hanya `allowed_companies`-nya, tidak boleh clone). User tak terdaftar ditolak.
- **Mode bot khusus perusahaan** — set `TARGET_COMPANY_SLUG` agar bot dikunci ke satu perusahaan.

## Struktur Repo

```
.
├── Dockerfile                  # image Hermes agent + pandas/openpyxl/xlsxwriter, menyalin seed ke /opt/seed
├── entrypoint.sh               # menyiapkan $HERMES_HOME (default /opt/data), menyalin seed, lalu `exec hermes gateway`
├── soul.md                     # system soul global: aturan multi-perusahaan, divisi, dan hak akses
├── auth_guard.py               # cek otorisasi Telegram user (superadmin vs user biasa)
├── agents_registry.json        # template registry: superadmins, users, companies, agents
├── journal_engine.py           # (salinan root) engine pembukuan
├── run_journal.py              # (salinan root) CLI pembukuan
├── templates/
│   ├── company_soul.md         # template soul perusahaan ({{COMPANY_SLUG}}, {{AGENT_NAME}}, ...)
│   ├── finance_skill.md        # skill Divisi Finance
│   └── it_skill.md             # skill Divisi IT
├── divisions/
│   └── it/scripts/clone_company.py
├── shared/
│   └── finance_scripts/
│       ├── journal_engine.py   # engine pembukuan (COA, match akun, jurnal, laporan)
│       └── run_journal.py      # CLI: proses Excel transaksi → 5 file output
├── companies/
│   └── startech_partner_solution/profile.json
└── outputs/                    # contoh hasil untuk perusahaan contoh
```

## Cara Kerja di Container

`Dockerfile` menyalin file repo ke `/opt/seed`. Saat container jalan, `entrypoint.sh`:

1. Membuat folder di `$HERMES_HOME` (default `/opt/data`): `companies/`, `divisions/it/scripts/`, `shared/finance_scripts/`, `templates/`, `registry/`, `incoming_telegram/`.
2. Menyalin seed **hanya jika belum ada** (`cp -rn`, aman untuk volume persisten) supaya data perusahaan tidak tertimpa.
3. Menyalin `auth_guard.py` ke folder script.
4. Membuat `registry/agents_registry.json` dari template bila belum ada.
5. Menjalankan `hermes gateway`.

> Catatan: isi `/opt/seed` hanyalah **seed awal**. Agent membaca/menulis data di `$HERMES_HOME` (default `/opt/data`).

## Menjalankan

```bash
docker build -t hermes-multi-agent-company .
docker run -d --name hermes \
  -e HERMES_HOME=/opt/data \
  -v hermes-data:/opt/data \
  hermes-multi-agent-company
```

### Environment

| Variabel | Default | Keterangan |
|---|---|---|
| `HERMES_HOME` | `/opt/data` | Folder data: `companies/`, `registry/`, `divisions/`, `shared/`, `soul.md` |
| `TARGET_COMPANY_SLUG` | (kosong) | Jika diisi, bot dikunci ke satu perusahaan dan memakai `companies/<slug>/soul.md` |

## Registry & Hak Akses

`$HERMES_HOME/registry/agents_registry.json`:

```json
{
  "superadmins": [123456789],
  "users": {
    "111222333": { "allowed_companies": ["startech_partner_solution"] }
  },
  "companies": {},
  "agents": []
}
```

- `superadmins` — list Telegram user ID (int/string), boleh menjalankan `run_journal.py` untuk semua perusahaan dan `clone_company.py`.
- `users` — **object**, key = Telegram ID, value `{"allowed_companies": [...]}`. Hanya boleh memproses perusahaan yang terdaftar.
- `companies`, `agents` — diisi otomatis oleh `clone_company.py`.
- User ID Telegram tidak terdaftar → permintaan ditolak. Bila file registry kosong/rusak, `auth_guard.py` otomatis menyalin template dari repo.

## Divisi Finance — `run_journal.py`

Input Excel wajib memiliki kolom (nama dinormalisasi lowercase dengan `_`, mis. `Tanggal`, `Item`, `Nominal`, `Status`, `Metode`, `Tipe`):

| Kolom | Keterangan |
|---|---|
| `tanggal` | tanggal transaksi |
| `item` | deskripsi transaksi (dipakai untuk mencocokkan akun COA) |
| `nominal` | jumlah |
| `status` | `lunas` / `belum lunas` (lunasi & status tak dikenal → `needs_review`) |
| `metode` | `transfer`, `kas/tunai`, dll. — harus cocok dengan akun kas/bank di COA |
| `tipe` | `income` / `expense` |

```bash
python run_journal.py \
  --input /path/transaksi.xlsx \
  --output-dir /opt/data/companies/startech_partner_solution/outputs \
  --coa-config /opt/data/companies/startech_partner_solution/coa_config.json \
  --company-slug startech_partner_solution \
  --company-name "StarTech Partner Solution" \
  --user-id 123456789 \
  --registry /opt/data/registry/agents_registry.json
```

Output di `--output-dir`: `jurnal_umum.xlsx`, `rekap_penjualan.xlsx`, `buku_besar.xlsx`, `laporan_keuangan.xlsx`, `needs_review.xlsx`.
Baris yang tidak jelas masuk `needs_review.xlsx` dengan `alasan_review`; jurnal tetap balance (debit = kredit).

## Divisi IT — `clone_company.py`

```bash
python divisions/it/scripts/clone_company.py \
  --base-dir /opt/data \
  --source-slug startech_partner_solution \
  --new-slug nama_perusahaan \
  --new-name "Nama PT" \
  --agent-name "Nama Agent" \
  --business-field "Bidang Usaha" \
  --location "Jakarta" \
  --user-id 123456789 \
  --allowed-users 111222333
```

Hasil: folder perusahaan baru di `companies/<new_slug>/` (dengan `coa_config.json` hasil reset + `soul.md` terisi), entry baru di `registry/agents_registry.json`, dan `allowed_companies` user yang disebut di-*update*. Opsi `--coa-excel` untuk memakai COA dari file Excel.

## Pengembangan Lokal

```bash
pip install pandas openpyxl xlsxwriter
python run_journal.py --input t.xlsx --output-dir out --company-slug acme --company-name "Acme" --user-id 123
```

Di luar container, `admin` yang terdaftar di `--registry` atau `HERMES_HOME/registry/agents_registry.json` diperlukan agar `run_journal.py` lolos cek akses.
