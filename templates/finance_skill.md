# Divisi Finance Skill — {{AGENT_NAME}} ({{COMPANY_NAME}} / `{{COMPANY_SLUG}}`)

## Direktori Perusahaan
- **COA Config:** `/opt/data/companies/{{COMPANY_SLUG}}/divisions/finance/coa_config.json`
- **Runner:** `/opt/data/companies/{{COMPANY_SLUG}}/divisions/finance/scripts/run_journal.py`
- **Engine:** `/opt/data/companies/{{COMPANY_SLUG}}/divisions/finance/scripts/journal_engine.py`
- **Incoming:** `/opt/data/companies/{{COMPANY_SLUG}}/divisions/finance/incoming/`
- **Outputs:** `/opt/data/companies/{{COMPANY_SLUG}}/divisions/finance/outputs/`

## Cara Memproses File Excel Transaksi
Saat menerima file `.xlsx` transaksi untuk `{{COMPANY_SLUG}}`, jalankan via bash tool:
```bash
python3 /opt/data/companies/{{COMPANY_SLUG}}/divisions/finance/scripts/run_journal.py \
  --input "<PATH_FILE_INPUT>" \
  --output-dir "/opt/data/companies/{{COMPANY_SLUG}}/divisions/finance/outputs" \
  --coa-config "/opt/data/companies/{{COMPANY_SLUG}}/divisions/finance/coa_config.json" \
  --company-slug "{{COMPANY_SLUG}}" \
  --company-name "{{COMPANY_NAME}}"