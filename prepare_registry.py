"""
Подготовка официального реестра сертификатов для 3 групп Digital College:
  - 1к 26-DCPS-04 (15 студентов + 2 запасных бланка)
  - 1к 26-DCPS-05 (16 студентов + 2 запасных бланка)
  - 2к 25-DCPS-01 (18 студентов + 2 запасных бланка)
"""
import csv
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
PORTAL_URL = "https://zhansultan-maratov.github.io/qa-portal/"
ISSUE_DATE = "10 декабря 2026"

GROUPS = [
    {
        "group": "1к 26-DCPS-04",
        "prefix": "QA-2026-04-",
        "slug": "1k-26-DCPS-04",
        "students": [
            "Қамытбек Муслим",
            "Ерасыл Дәуіт",
            "Әділ Айбын",
            "Ілесбек Даниал",
            "Нуралы Кадыркул",
            "Турсуналы Арнур",
            "Ержарықұлы Харун",
            "Ислам Естемесов",
            "Ахмет Дінмұхаммед",
            "Нанбаев Ильяс",
            "Серік Нұрым",
            "Али Аскарулы",
            "Зангар Мукатай",
            "Ешимов Ердос",
        ],
        "spares": 2,
    },
    {
        "group": "1к 26-DCPS-05",
        "prefix": "QA-2026-05-",
        "slug": "1k-26-DCPS-05",
        "students": [
            "Максут Алинур",
            "Ғалымжан Жанайдар",
            "Думан Құрбанбай",
            "Мейрамбекұлы Әбубәкір",
            "Ратджан Дінасыл",
            "Сымбат Етгизген",
            "Төлеген Аян",
            "Нұрдәулет Әкежан",
            "Дүйсенов Ақылбек",
            "Ақтілек Омарова",
            "Хамза Қазыбек",
            "Мухамбет Бейбарыс",
            "Нұртілек Бердібай",
            "Оразалы Жанибек",
            "Нұрбай Гауһар",
            "Чемчедин Ерасыл",
        ],
        "spares": 2,
    },
    {
        "group": "2к 25-DCPS-01",
        "prefix": "QA-2026-01-",
        "slug": "2k-25-DCPS-01",
        "students": [
            "Мансуров Шерхан",
            "Нусипали Алишер",
            "Амади Амхатов",
            "Кобогонов Альтаир",
            "Рамазан Махмудов",
            "Даниал Амангали",
            "Арынбай Ансар",
            "Худайбердиева Тахмина",
            "Ильдар Шарафиев",
            "Тлегенов Еламан",
            "Раззаков Ариф",
            "Назимов Владимир",
            "Мадаминов Саян",
            "Маралбек Сана",
            "Анна Асташкина",
            "Романов Артур",
            "Имран Рузиев",
            "Алеуетдинов Жасур",
        ],
        "spares": 2,
    },
]


def main():
    records = []
    for g in GROUPS:
        idx = 1
        for name in g["students"]:
            cid = f"{g['prefix']}{idx:03d}"
            records.append({
                "id": cid,
                "group": g["group"],
                "full_name": name,
                "issue_date": ISSUE_DATE,
                "status": "issued",
                "verify_url": f"{PORTAL_URL}?id={cid}",
                "notes": "",
            })
            idx += 1
        for _ in range(g["spares"]):
            cid = f"{g['prefix']}{idx:03d}"
            records.append({
                "id": cid,
                "group": g["group"],
                "full_name": "",
                "issue_date": ISSUE_DATE,
                "status": "pending",
                "verify_url": f"{PORTAL_URL}?id={cid}",
                "notes": "Запасной бланк — впишите ФИО после защиты",
            })
            idx += 1

    # 1. docs/registry.json
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    reg_payload = {
        "portal_url": PORTAL_URL,
        "updated_at": "2026-12-07",
        "certificates": [
            {
                "id": r["id"],
                "group": r["group"],
                "full_name": r["full_name"],
                "issue_date": r["issue_date"],
                "status": r["status"],
                "notes": r["notes"],
            }
            for r in records
        ],
    }
    (DOCS_DIR / "registry.json").write_text(
        json.dumps(reg_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # 2. registry-template.csv
    fieldnames = ["id", "group", "full_name", "issue_date", "status", "verify_url", "notes"]
    with open(BASE_DIR / "registry-template.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(records)

    # 3. sheet_batch.json for gsheets mutate batch (append 1 empty row to wipe old row 56 cleanly)
    sheet_rows = [["id", "group", "full_name", "issue_date", "status", "verify_url", "notes"]]
    for r in records:
        sheet_rows.append([r[k] for k in fieldnames])
    sheet_rows.append(["", "", "", "", "", "", ""])

    batch_ops = [
        {"op": "write", "range": "Реестр!A1", "data": sheet_rows}
    ]
    (BASE_DIR / "sheet_batch.json").write_text(
        json.dumps(batch_ops, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    issued = sum(1 for r in records if r["status"] == "issued")
    pending = sum(1 for r in records if r["status"] == "pending")
    print(f"Prepared {len(records)} records: {issued} students + {pending} spare blanks.")


if __name__ == "__main__":
    main()
