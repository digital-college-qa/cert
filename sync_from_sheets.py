"""
Синхронизация реестра сертификатов из Google Таблицы -> docs/registry.json -> GitHub Pages.
Запустите после редактирования ФИО или статусов в Google Таблице:
  python sync_from_sheets.py
"""
import csv
import json
import subprocess
from datetime import date
from pathlib import Path

SPREADSHEET_ID = "1IVM3TpFaJSKExkQeBXRJc6Vly3hftwsdb06z6JnFb50"
SHEET_NAME = "Реестр"
BASE_DIR = Path(__file__).resolve().parent
TMP_CSV = BASE_DIR / "_tmp_sheet_export.csv"
REG_JSON = BASE_DIR / "docs" / "registry.json"
PORTAL_URL = "https://zhansultan-maratov.github.io/qa-portal/"


def main():
    print("1. Выгружаю актуальные данные из Google Таблицы...")
    subprocess.run(
        ["gsheets", "readonly", "export", SPREADSHEET_ID, str(TMP_CSV), "--format", "csv", "--sheet", SHEET_NAME],
        check=True,
    )

    records = []
    with open(TMP_CSV, "r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            cid = (row.get("id") or "").strip().upper()
            if not cid:
                continue
            name = (row.get("full_name") or "").strip()
            status = (row.get("status") or "").strip().lower()
            if not status:
                status = "issued" if name else "pending"
            records.append({
                "id": cid,
                "group": (row.get("group") or "").strip(),
                "full_name": name,
                "issue_date": (row.get("issue_date") or "").strip() or "10 декабря 2026",
                "status": status,
                "notes": (row.get("notes") or "").strip(),
            })
    TMP_CSV.unlink(missing_ok=True)

    payload = {
        "portal_url": PORTAL_URL,
        "updated_at": date.today().isoformat(),
        "certificates": records,
    }
    REG_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"2. Обновлён {REG_JSON} ({len(records)} записей).")

    print("3. Публикую обновление на GitHub Pages...")
    subprocess.run(["git", "-C", str(BASE_DIR), "add", "docs/registry.json"], check=True)
    diff = subprocess.run(["git", "-C", str(BASE_DIR), "diff", "--cached", "--quiet"])
    if diff.returncode == 0:
        print("Изменений нет — портал уже актуален.")
        return
    subprocess.run(["git", "-C", str(BASE_DIR), "commit", "-m", "Sync certificate registry from Google Sheets"], check=True)
    subprocess.run(["git", "-C", str(BASE_DIR), "push"], check=True)
    print("Готово! Обновление появится на портале в течение 30-60 секунд.")


if __name__ == "__main__":
    main()
