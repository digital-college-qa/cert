"""
Генератор пачки печатных бланков сертификатов Digital College (QA-тестирование ПО)
с уникальными номерами и уникальными QR-кодами для последующей активации через Google Таблицу.

Пример запуска:
  python generate_blanks.py --base-url "https://my-site.pages.dev/" --prefix "QA-2026-05-" --start 1 --count 20
"""
import argparse
import base64
import csv
import io
import json
import os
import subprocess
from pathlib import Path
from urllib.parse import urlencode
import segno

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
ASSETS_DIR = DOCS_DIR / "assets"
OUT_DIR = BASE_DIR / "output"
# Persistent headless Chrome profile. With a fresh temp profile every launch Chrome
# re-checks for a blank Windows password via LogonUser(""), which logs a failed
# logon (4625) and locks the Windows account after 10 PDFs in 10 minutes.
CHROME_PROFILE = Path(os.environ.get("LOCALAPPDATA", str(BASE_DIR))) / "qa-cert-chrome-profile"


def load_data_uri(filename: str) -> str:
    raw = (ASSETS_DIR / filename).read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def make_qr_svg(url: str, dark_color: str = "#000000") -> str:
    qr = segno.make(url, error="m")
    buf = io.BytesIO()
    qr.save(buf, kind="svg", xmldecl=False, dark=dark_color, light="#FFFFFF", border=2, scale=1, omitsize=True)
    return buf.getvalue().decode("utf-8")


def logo_svg() -> str:
    return '''<svg class="dc-logo" viewBox="0 0 110 128" fill="none" xmlns="http://www.w3.org/2000/svg" aria-label="Digital College">
  <g stroke="#93C5FD" stroke-width="2.1" stroke-linecap="round" opacity="0.72">
    <line x1="25" y1="45" x2="25" y2="33"/><line x1="30" y1="44" x2="30" y2="25"/>
    <line x1="35" y1="42" x2="35" y2="19"/><line x1="40" y1="40" x2="40" y2="15"/>
    <line x1="45" y1="39" x2="45" y2="12"/><line x1="50" y1="38" x2="50" y2="11"/>
    <line x1="55" y1="38" x2="55" y2="10"/><line x1="60" y1="38" x2="60" y2="11"/>
    <line x1="65" y1="39" x2="65" y2="12"/><line x1="70" y1="40" x2="70" y2="15"/>
    <line x1="75" y1="42" x2="75" y2="19"/><line x1="80" y1="44" x2="80" y2="25"/>
    <line x1="85" y1="45" x2="85" y2="33"/>
  </g>
  <path d="M18 45 C32 49, 43 49, 55 46 C67 49, 78 49, 92 45 C90 67, 79 81, 55 89 C31 81, 20 67, 18 45 Z" fill="#103E78"/>
  <path d="M22.5 48.5 C34 51.5, 44 51.5, 55 49 C66 51.5, 76 51.5, 87.5 48.5 C85.5 66, 75.5 77.8, 55 85 C34.5 77.8, 24.5 66, 22.5 48.5 Z" stroke="#E8C468" stroke-width="1" opacity="0.45" fill="none"/>
  <path d="M55 15.5 C53 15.5, 51.5 17, 51.8 19 L49.5 20.2 L52.2 21.4 C49.5 23.8, 44.5 27.5, 40.5 32.5 C44.5 32.2, 47.8 30.8, 50.2 28.8 C48.8 33.2, 47.2 37.2, 45.8 40.5 C49 39.8, 51.5 38.2, 53 36.2 L52 44.2 L55 41.8 L58 44.2 L57 36.2 C58.5 38.2, 61 39.8, 64.2 40.5 C62.8 37.2, 61.2 33.2, 59.8 28.8 C62.2 30.8, 65.5 32.2, 69.5 32.5 C65.5 27.5, 60.5 23.8, 57.8 21.4 C59.2 20, 59.2 17.4, 57.8 16.3 C57 15.7, 56 15.5, 55 15.5 Z" fill="#F3D27A"/>
  <path d="M15 47 C22 54, 27 56, 33 55" stroke="#E8C468" stroke-width="2" stroke-linecap="round" opacity="0.7"/>
  <path d="M95 47 C88 54, 83 56, 77 55" stroke="#E8C468" stroke-width="2" stroke-linecap="round" opacity="0.7"/>
  <text x="46" y="71.5" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-weight="700" font-size="25" fill="#FFFFFF">D</text>
  <text x="64.5" y="74.5" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-weight="700" font-size="25" fill="#FFFFFF">C</text>
  <rect x="44" y="77.5" width="22" height="2.4" rx="1.2" fill="#E8C468" opacity="0.9"/>
  <text x="55" y="106" text-anchor="middle" font-family="Georgia, Cambria, serif" font-weight="700" font-size="14.5" letter-spacing="1.4" fill="#F8FAFC">DIGITAL</text>
  <text x="55" y="122" text-anchor="middle" font-family="Georgia, Cambria, serif" font-weight="600" font-size="13.5" letter-spacing="1.3" fill="#F8FAFC" opacity="0.92">COLLEGE</text>
</svg>'''


def cert_page_html(cert_id: str, full_name: str, issue_date: str, verify_url: str, page_idx: int) -> str:
    qr_svg = make_qr_svg(verify_url)
    logo_uri = load_data_uri("dc-logo.png")
    sig_uri = load_data_uri("mentor-signature.png")
    date_parts = issue_date.rsplit(" ", 1)
    date_html = f"{date_parts[0]}<br>{date_parts[1]}" if len(date_parts) == 2 else issue_date
    pat_id = f"t1grid_{page_idx}"
    return f'''
  <section class="certificate">
    <div class="t1-top-bar"></div>
    <div class="t1-frame-outer"></div>
    <div class="t1-frame-inner"></div>
    <div class="t1-corner tl"></div>
    <div class="t1-corner tr"></div>
    <div class="t1-corner bl"></div>
    <div class="t1-corner br"></div>
    <svg class="t1-bg-svg" viewBox="0 0 1123 794" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <pattern id="{pat_id}" width="36" height="36" patternUnits="userSpaceOnUse">
          <circle cx="2" cy="2" r="1" fill="#93C5FD" fill-opacity="0.11"/>
        </pattern>
      </defs>
      <rect width="1123" height="794" fill="url(#{pat_id})"/>
      <circle cx="980" cy="180" r="240" stroke="#38BDF8" stroke-opacity="0.11" stroke-width="1.2"/>
      <circle cx="980" cy="180" r="185" stroke="#E8C468" stroke-opacity="0.14" stroke-width="1" stroke-dasharray="5 7"/>
      <circle cx="980" cy="180" r="130" stroke="#38BDF8" stroke-opacity="0.12" stroke-width="1"/>
      <defs>
        <linearGradient id="t1WhiteZone_{page_idx}" x1="0" y1="490" x2="0" y2="794" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#F1F6FE"/>
          <stop offset="28%" stop-color="#FFFFFF"/>
          <stop offset="100%" stop-color="#FFFFFF"/>
        </linearGradient>
        <linearGradient id="t1SharpEdge_{page_idx}" x1="0" y1="530" x2="1123" y2="490" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stop-color="#38BDF8"/>
          <stop offset="48%" stop-color="#E8C468"/>
          <stop offset="100%" stop-color="#F5D98B"/>
        </linearGradient>
      </defs>
      <polygon points="0,536 275,556 410,524 1123,516 1123,794 0,794" fill="#38BDF8" fill-opacity="0.18"/>
      <polygon points="0,552 245,530 345,556 760,526 835,544 1123,518 1123,794 0,794" fill="url(#t1WhiteZone_{page_idx})"/>
      <polyline points="0,552 245,530 345,556 760,526 835,544 1123,518" stroke="url(#t1SharpEdge_{page_idx})" stroke-width="2.5" fill="none"/>
    </svg>
    <div class="t1-content">
      <div class="t1-header">
        <div class="t1-logo-badge"><img class="t1-logo-img" src="{logo_uri}" alt="Digital College" /></div>
        <div class="t1-cert-badge">
          <div class="t1-cert-label">СЕРТИФИКАТ</div>
          <div class="t1-cert-num">№ {cert_id}</div>
        </div>
      </div>
      <div class="t1-hero">
        <div class="t1-eyebrow">Настоящий сертификат выдан</div>
        <div class="t1-name-block">
          <div class="t1-name-val">{full_name}</div>
        </div>
        <div class="t1-subtext">за успешное прохождение курса и защиту итогового проекта по дисциплине</div>
        <h1 class="t1-course-title">QA-тестирование программного обеспечения</h1>
      </div>
      <div>
        <div class="t1-metrics">
          <div class="t1-metric"><div class="t1-metric-val">52</div><div class="t1-metric-lbl">академических часа</div></div>
          <div class="t1-metric"><div class="t1-metric-val">26</div><div class="t1-metric-lbl">практических занятий</div></div>
          <div class="t1-metric"><div class="t1-metric-val">Окт — Ноя</div><div class="t1-metric-lbl">2026, очное обучение</div></div>
          <div class="t1-metric"><div class="t1-metric-val">Защищён</div><div class="t1-metric-lbl">итоговый QA-проект</div></div>
        </div>
        <div class="t1-skills">
          <span class="t1-pill"><span class="t1-pill-dot"></span>Тест-дизайн, чек-листы и кейсы</span>
          <span class="t1-pill"><span class="t1-pill-dot"></span>Баг-репорты, Trello и ретест</span>
          <span class="t1-pill"><span class="t1-pill-dot"></span>DevTools, HTTP и API (Bruno)</span>
          <span class="t1-pill"><span class="t1-pill-dot"></span>Автотесты Playwright</span>
          <span class="t1-pill"><span class="t1-pill-dot"></span>UI/UX, регресс и QA-отчёт</span>
        </div>
      </div>
      <div class="t1-footer">
        <div class="t1-sig-col">
          <div class="t1-sig-pad"><img class="t1-sig-img" src="{sig_uri}" alt="Подпись ментора" /></div>
          <div class="t1-sig-line"></div>
          <div class="t1-sig-name">Ж.М. Маратов</div>
          <div class="t1-sig-role">Ментор курса</div>
        </div>
        <div class="t1-sig-col">
          <div class="t1-facsimile-space"></div>
          <div class="t1-sig-name">Е.М. Мамырбеков</div>
          <div class="t1-sig-role">Директор ТОО «Диджитал Колледж»</div>
        </div>
        <div class="t1-date-col">
          <div class="t1-date-label">Дата выдачи</div>
          <div class="t1-date-val">{date_html}</div>
        </div>
        <div class="t1-verify">
          <div class="t1-verify-text">
            <div class="t1-verify-title">Проверить подлинность</div>
            <div class="t1-verify-desc">Наведите камеру телефона на код</div>
            <div class="t1-verify-code">qa-portal · cert ·<br>{cert_id}</div>
          </div>
          <div class="t1-qr-box">{qr_svg}</div>
        </div>
      </div>
    </div>
  </section>'''


DOC_TEMPLATE = '''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8" />
<title>Бланки сертификатов Digital College ({count} шт.)</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;600&family=Montserrat:wght@600;700;800&display=swap" rel="stylesheet">
<style>
  @page {{ size: 297mm 210mm; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
    background: #0F172A;
    -webkit-print-color-adjust: exact !important;
    print-color-adjust: exact !important;
  }}
  .certificate {{
    width: 297mm;
    height: 210mm;
    position: relative;
    overflow: hidden;
    page-break-after: always;
    break-after: page;
    background:
      radial-gradient(circle at 86% 16%, rgba(56, 189, 248, 0.24) 0%, rgba(56, 189, 248, 0.0) 42%),
      radial-gradient(circle at 12% 88%, rgba(37, 99, 235, 0.30) 0%, rgba(37, 99, 235, 0.0) 46%),
      radial-gradient(circle at 52% 48%, rgba(20, 72, 148, 0.45) 0%, rgba(7, 25, 58, 0.0) 62%),
      linear-gradient(132deg, #061634 0%, #0C2E63 46%, #0A2552 74%, #05132C 100%);
    color: #F8FAFC;
    padding: 13mm 16mm;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .certificate:last-child {{ page-break-after: auto; break-after: auto; }}
  .t1-top-bar {{ position: absolute; top: 0; left: 0; right: 0; height: 4.5mm; background: linear-gradient(90deg, #1D4ED8 0%, #38BDF8 35%, #E8C468 68%, #F5D98B 100%); }}
  .t1-frame-outer {{ position: absolute; inset: 8.5mm 9.5mm; border: 1px solid rgba(232, 196, 104, 0.36); border-radius: 3mm; pointer-events: none; }}
  .t1-frame-inner {{ position: absolute; inset: 10.3mm 11.3mm; border: 1px solid rgba(147, 197, 253, 0.16); border-radius: 2mm; pointer-events: none; }}
  .t1-corner {{ position: absolute; width: 7mm; height: 7mm; pointer-events: none; z-index: 3; }}
  .t1-corner.tl {{ top: 7.2mm; left: 8.2mm; border-top: 2px solid #E8C468; border-left: 2px solid #E8C468; border-top-left-radius: 2mm; }}
  .t1-corner.tr {{ top: 7.2mm; right: 8.2mm; border-top: 2px solid #E8C468; border-right: 2px solid #E8C468; border-top-right-radius: 2mm; }}
  .t1-corner.bl {{ bottom: 7.2mm; left: 8.2mm; border-bottom: 2px solid #E8C468; border-left: 2px solid #E8C468; border-bottom-left-radius: 2mm; }}
  .t1-corner.br {{ bottom: 7.2mm; right: 8.2mm; border-bottom: 2px solid #E8C468; border-right: 2px solid #E8C468; border-bottom-right-radius: 2mm; }}
  .t1-bg-svg {{ position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }}
  .t1-content {{ position: relative; z-index: 2; height: 100%; display: flex; flex-direction: column; justify-content: space-between; padding: 3mm 4mm 2mm 4mm; }}
  .t1-header {{ display: flex; justify-content: space-between; align-items: flex-start; }}
  .t1-logo-badge {{ background: #FFFFFF; border-radius: 14px; padding: 8px 13px; box-shadow: 0 10px 26px rgba(0, 0, 0, 0.36), 0 0 0 1.5px rgba(232, 196, 104, 0.55); display: inline-flex; align-items: center; justify-content: center; }}
  .t1-logo-img {{ width: 88px; height: auto; display: block; }}
  .t1-cert-badge {{ text-align: right; background: rgba(255, 255, 255, 0.06); border: 1px solid rgba(232, 196, 104, 0.38); border-radius: 12px; padding: 10px 18px; }}
  .t1-cert-label {{ font-family: 'Montserrat', 'Segoe UI', sans-serif; font-size: 13px; font-weight: 700; letter-spacing: 0.28em; color: #F3D27A; text-transform: uppercase; }}
  .t1-cert-num {{ margin-top: 4px; font-family: 'JetBrains Mono', 'Cascadia Code', monospace; font-size: 13.5px; font-weight: 600; color: #E0F2FE; letter-spacing: 0.06em; }}
  .t1-hero {{ margin-top: 1mm; }}
  .t1-eyebrow {{ font-size: 14.5px; font-weight: 500; color: #BAE6FD; }}
  .t1-name-block {{ margin-top: 6mm; max-width: 82%; }}
  .t1-name-val {{ font-family: 'Cormorant Garamond', Georgia, serif; font-size: 36px; font-weight: 700; color: #FFFFFF; line-height: 1.08; min-height: 40px; padding-bottom: 5px; border-bottom: 1.5px solid rgba(232, 196, 104, 0.65); }}
  .t1-name-caption {{ margin-top: 6px; font-size: 10px; font-weight: 600; letter-spacing: 0.2em; color: rgba(186, 230, 253, 0.72); text-transform: uppercase; }}
  .t1-subtext {{ margin-top: 5mm; font-size: 14.5px; color: #CBD5E1; }}
  .t1-course-title {{ margin-top: 2.5mm; font-family: 'Montserrat', 'Segoe UI', sans-serif; font-size: 31px; font-weight: 800; line-height: 1.15; letter-spacing: -0.015em; background: linear-gradient(90deg, #FFFFFF 0%, #E0F2FE 55%, #7DD3FC 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }}
  .t1-metrics {{ margin-top: 5.5mm; display: grid; grid-template-columns: repeat(4, 1fr); background: linear-gradient(180deg, rgba(255, 255, 255, 0.085) 0%, rgba(255, 255, 255, 0.04) 100%); border: 1px solid rgba(147, 197, 253, 0.24); border-radius: 14px; padding: 13px 6px; }}
  .t1-metric {{ padding: 2px 18px; position: relative; }}
  .t1-metric + .t1-metric::before {{ content: ""; position: absolute; left: 0; top: 12%; bottom: 12%; width: 1px; background: rgba(147, 197, 253, 0.22); }}
  .t1-metric-val {{ font-family: 'Montserrat', 'Segoe UI', sans-serif; font-size: 23px; font-weight: 800; color: #F5D98B; line-height: 1.15; }}
  .t1-metric-lbl {{ margin-top: 4px; font-size: 11.5px; color: #CBD5E1; }}
  .t1-skills {{ margin-top: 5.5mm; display: flex; flex-wrap: nowrap; justify-content: space-between; gap: 8px; align-items: center; }}
  .t1-pill {{ display: inline-flex; align-items: center; justify-content: center; gap: 6px; padding: 6.5px 11px; border-radius: 999px; background: #EFF6FF; border: 1px solid #BFDBFE; color: #0A2552; font-size: 11px; font-weight: 600; white-space: nowrap; box-shadow: 0 2px 6px rgba(10, 37, 82, 0.06); }}
  .t1-pill-dot {{ width: 5.5px; height: 5.5px; border-radius: 50%; background: #0284C7; flex-shrink: 0; }}
  .t1-footer {{ margin-top: 4mm; padding-top: 3.5mm; border-top: 1px solid rgba(10, 37, 82, 0.14); display: grid; grid-template-columns: 1.12fr 1.25fr 0.72fr 1.41fr; gap: 16px; align-items: end; }}
  .t1-sig-col {{ display: flex; flex-direction: column; justify-content: flex-end; }}
  .t1-sig-pad {{ height: 50px; display: flex; align-items: flex-end; justify-content: flex-start; padding-left: 8px; margin-bottom: -6px; position: relative; z-index: 2; }}
  .t1-sig-img {{ height: 52px; width: auto; display: block; object-fit: contain; }}
  .t1-sig-line {{ width: 84%; height: 1px; background: rgba(10, 37, 82, 0.35); margin-bottom: 7px; }}
  .t1-facsimile-space {{ height: 52px; }}
  .t1-sig-name {{ font-size: 13px; font-weight: 700; color: #0A2552; line-height: 1.25; }}
  .t1-sig-role {{ margin-top: 2px; font-size: 10.4px; color: #475569; line-height: 1.3; }}
  .t1-date-col {{ padding-bottom: 2px; }}
  .t1-date-label {{ font-size: 10px; font-weight: 700; color: #64748B; text-transform: uppercase; letter-spacing: 0.09em; }}
  .t1-date-val {{ margin-top: 4px; font-size: 13.5px; font-weight: 800; color: #0A2552; line-height: 1.28; }}
  .t1-verify {{ display: flex; align-items: center; justify-content: flex-end; gap: 12px; }}
  .t1-verify-text {{ text-align: right; }}
  .t1-verify-title {{ font-size: 11.5px; font-weight: 700; color: #0A2552; }}
  .t1-verify-desc {{ margin-top: 2px; font-size: 9.8px; color: #64748B; line-height: 1.3; }}
  .t1-verify-code {{ margin-top: 4px; font-family: 'JetBrains Mono', 'Cascadia Code', monospace; font-size: 9.5px; font-weight: 600; color: #1D4ED8; line-height: 1.3; }}
  .t1-qr-box {{ width: 86px; height: 86px; background: #FFFFFF; border-radius: 10px; padding: 3px; flex-shrink: 0; border: 1.5px solid #CBD5E1; box-shadow: 0 4px 12px rgba(10, 37, 82, 0.08); display: flex; align-items: center; justify-content: center; }}
  .t1-qr-box svg {{ width: 100%; height: 100%; display: block; }}
  @media screen {{
    body {{ padding: 20px; display: flex; flex-direction: column; align-items: center; gap: 20px; }}
    .certificate {{ border-radius: 10px; box-shadow: 0 20px 60px rgba(0,0,0,0.5); }}
  }}
  @media print {{
    body {{ background: none !important; padding: 0 !important; }}
  }}
</style>
</head>
<body>
{pages}
</body>
</html>'''


def build_verify_url(base_url: str, cert_id: str) -> str:
    sep = "&" if "?" in base_url else "?"
    return f"{base_url}{sep}{urlencode({'id': cert_id})}"


def render_pdf(html_path: Path, pdf_path: Path):
    chrome = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    if not os.path.exists(chrome):
        chrome = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    subprocess.run(
        [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--user-data-dir={CHROME_PROFILE}",
            "--virtual-time-budget=5000",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def main():
    parser = argparse.ArgumentParser(description="Генератор пачки бланков сертификатов с уникальными QR-кодами")
    parser.add_argument("--base-url", default="https://digital-college-qa.pages.dev/", help="URL вашего сайта проверки сертификатов")
    parser.add_argument("--prefix", default="QA-2026-05-", help="Префикс номера сертификата")
    parser.add_argument("--start", type=int, default=1, help="Начальный номер (например 1 -> 001)")
    parser.add_argument("--count", type=int, default=15, help="Количество бланков")
    parser.add_argument("--date", default="10 декабря 2026", help="Дата выдачи на бланке")
    parser.add_argument("--from-csv", default="", help="Опционально: путь к CSV с уже заполненными ФИО")
    parser.add_argument("--no-sync-registry", action="store_true", help="Не обновлять docs/registry.json и registry-template.csv")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    items = []
    if args.from_csv:
        with open(args.from_csv, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                cid = (row.get("id") or "").strip().upper()
                if not cid:
                    continue
                items.append({
                    "id": cid,
                    "full_name": (row.get("full_name") or "").strip(),
                    "issue_date": (row.get("issue_date") or "").strip() or args.date,
                    "status": (row.get("status") or "").strip().lower() or ("issued" if (row.get("full_name") or "").strip() else "pending"),
                    "notes": (row.get("notes") or "").strip(),
                })
    else:
        for i in range(args.start, args.start + args.count):
            cid = f"{args.prefix}{i:03d}"
            items.append({
                "id": cid,
                "full_name": "",
                "issue_date": args.date,
                "status": "pending",
                "notes": "",
            })

    pages_html = []
    for idx, item in enumerate(items):
        vurl = build_verify_url(args.base_url, item["id"])
        pages_html.append(cert_page_html(item["id"], item["full_name"], item["issue_date"], vurl, idx))

    html_path = OUT_DIR / "blanks_print_all.html"
    pdf_path = OUT_DIR / "blanks_print_all.pdf"
    html_path.write_text(DOC_TEMPLATE.format(count=len(items), pages="\n".join(pages_html)), encoding="utf-8")

    print(f"Рендер PDF на {len(items)} стр.: {pdf_path.name} ...")
    render_pdf(html_path, pdf_path)
    print(f"Готово: {pdf_path} ({pdf_path.stat().st_size:,} байт)")

    if not args.no_sync_registry:
        # Preserve existing entries (e.g. already filled student names) in docs/registry.json
        reg_json = DOCS_DIR / "registry.json"
        existing = {}
        if reg_json.exists():
            try:
                old = json.loads(reg_json.read_text(encoding="utf-8"))
                for rec in (old.get("certificates") if isinstance(old, dict) else old):
                    existing[rec["id"].upper()] = rec
            except Exception:
                pass

        merged = []
        seen = set()
        for item in items:
            cid = item["id"].upper()
            seen.add(cid)
            if cid in existing and existing[cid].get("full_name") and not item["full_name"]:
                merged.append(existing[cid])
            else:
                merged.append(item)
        for cid, rec in existing.items():
            if cid not in seen:
                merged.append(rec)

        reg_json.write_text(json.dumps({"certificates": merged}, ensure_ascii=False, indent=2), encoding="utf-8")

        # Write Google Sheets ready CSV template (UTF-8 BOM for seamless Excel/Sheets Cyrillic)
        csv_path = BASE_DIR / "registry-template.csv"
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "full_name", "issue_date", "status", "notes"])
            writer.writeheader()
            for rec in merged:
                writer.writerow({
                    "id": rec.get("id", ""),
                    "full_name": rec.get("full_name", ""),
                    "issue_date": rec.get("issue_date", args.date),
                    "status": rec.get("status", "pending"),
                    "notes": rec.get("notes", ""),
                })
        print(f"Обновлены реестры: {reg_json.name} и {csv_path.name} ({len(merged)} записей)")


if __name__ == "__main__":
    main()
