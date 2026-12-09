"""
Синхронизация реестра сертификатов из Google Таблицы -> docs/data/<token>.json -> GitHub Pages.
Запустите после редактирования ФИО или статусов в Google Таблице:
  python sync_from_sheets.py
"""
import csv
import hashlib
import json
import subprocess
from datetime import date
from pathlib import Path
from urllib.parse import urlparse, parse_qs

SPREADSHEET_ID = "1IVM3TpFaJSKExkQeBXRJc6Vly3hftwsdb06z6JnFb50"
SHEET_NAME = "Реестр"
PORTAL_URL = "https://digital-college-qa.github.io/cert/"
TOKEN_SALT = "dc-qa-2026-verify-v1"

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "docs" / "data"
TMP_CSV = BASE_DIR / "_tmp_sheet_export.csv"
LOCAL_REG = BASE_DIR / "local-registry.json"


def token_for(cert_id: str, verify_url: str) -> str:
    if verify_url:
        qs = parse_qs(urlparse(verify_url).query)
        if qs.get("c"):
            return qs["c"][0].strip()
    return hashlib.sha256(f"{TOKEN_SALT}:{cert_id}".encode("utf-8")).hexdigest()[:10]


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
            status = (row.get("status") or "").strip().lower() or ("issued" if name else "pending")
            tok = token_for(cid, (row.get("verify_url") or "").strip())
            records.append({
                "id": cid,
                "group": (row.get("group") or "").strip(),
                "full_name": name,
                "issue_date": (row.get("issue_date") or "").strip() or "10 декабря 2026",
                "status": status,
                "verify_url": f"{PORTAL_URL}?c={tok}",
                "notes": (row.get("notes") or "").strip(),
                "token": tok,
            })
    TMP_CSV.unlink(missing_ok=True)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for old in DATA_DIR.glob("*.json"):
        old.unlink()
    for r in records:
        item = {k: r[k] for k in ("id", "group", "full_name", "issue_date", "status", "notes")}
        (DATA_DIR / f"{r['token']}.json").write_text(json.dumps(item, ensure_ascii=False, indent=2), encoding="utf-8")

    LOCAL_REG.write_text(
        json.dumps({"portal_url": PORTAL_URL, "updated_at": date.today().isoformat(), "certificates": records}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"2. Обновлено {len(records)} персональных JSON-файлов в docs/data/.")

    print("3. Публикую обновление на GitHub Pages...")
    subprocess.run(["git", "-C", str(BASE_DIR), "add", "docs/data/"], check=True)
    diff = subprocess.run(["git", "-C", str(BASE_DIR), "diff", "--cached", "--quiet"])
    if diff.returncode == 0:
        print("Изменений нет — портал уже актуален.")
        return
    subprocess.run(["git", "-C", str(BASE_DIR), "commit", "-m", "Sync certificate registry from Google Sheets"], check=True)
    subprocess.run(["git", "-C", str(BASE_DIR), "-c", "http.version=HTTP/1.1", "push", "origin", "main"], check=True)
    print("Готово! Обновление появится на портале в течение 30-60 секунд.")


if __name__ == "__main__":
    main()
