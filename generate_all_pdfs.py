"""
Генератор всех печатных PDF-пакетов для 3 групп Digital College
с персональными QR-кодами (доступ только по QR):
  https://digital-college-qa.github.io/cert/?c=<token>
"""
import json
import re
from pathlib import Path
from generate_blanks import cert_page_html, DOC_TEMPLATE, render_pdf

BASE_DIR = Path(__file__).resolve().parent
REG_PATH = BASE_DIR / "local-registry.json"
OUT_NAMED = BASE_DIR / "output" / "named"
OUT_BLANKS = BASE_DIR / "output" / "blanks"

GROUP_SLUGS = {
    "1к 26-DCPS-04": "1k-26-DCPS-04",
    "1к 26-DCPS-05": "1k-26-DCPS-05",
    "2к 25-DCPS-01": "2k-25-DCPS-01",
}


def build_pack(items, out_pdf: Path, blank_names: bool = False):
    pages = []
    for idx, rec in enumerate(items):
        name = "" if blank_names else rec.get("full_name", "")
        vurl = rec["verify_url"]
        pages.append(cert_page_html(rec["id"], name, rec.get("issue_date", "10 декабря 2026"), vurl, idx))
    tmp_html = out_pdf.with_suffix(".html")
    tmp_html.write_text(DOC_TEMPLATE.format(count=len(items), pages="\n".join(pages)), encoding="utf-8")
    render_pdf(tmp_html, out_pdf)
    tmp_html.unlink(missing_ok=True)
    page_count = len(re.findall(rb"/Type\s*/Page\b", out_pdf.read_bytes()))
    print(f"  ✓ {out_pdf.relative_to(BASE_DIR)} — {page_count} стр. ({out_pdf.stat().st_size:,} байт)")


def main():
    OUT_NAMED.mkdir(parents=True, exist_ok=True)
    OUT_BLANKS.mkdir(parents=True, exist_ok=True)

    data = json.loads(REG_PATH.read_text(encoding="utf-8"))
    all_recs = data["certificates"]
    named_recs = [r for r in all_recs if r.get("full_name")]

    print("=== 1. Именные сертификаты (с ФИО студентов + живые QR) ===")
    for old in OUT_NAMED.glob("ALL-*-students-named.pdf"):
        old.unlink(missing_ok=True)
    for grp, slug in GROUP_SLUGS.items():
        grp_named = [r for r in named_recs if r.get("group") == grp]
        build_pack(grp_named, OUT_NAMED / f"{slug}-named.pdf", blank_names=False)
    build_pack(named_recs, OUT_NAMED / f"ALL-{len(named_recs)}-students-named.pdf", blank_names=False)

    print("\n=== 2. Пустые бланки (те же номера и QR + по 2 запасных на группу) ===")
    for old in OUT_BLANKS.glob("ALL-*-blanks.pdf"):
        old.unlink(missing_ok=True)
    for grp, slug in GROUP_SLUGS.items():
        grp_all = [r for r in all_recs if r.get("group") == grp]
        build_pack(grp_all, OUT_BLANKS / f"{slug}-blanks.pdf", blank_names=True)
    build_pack(all_recs, OUT_BLANKS / f"ALL-{len(all_recs)}-blanks.pdf", blank_names=True)


if __name__ == "__main__":
    main()
