import csv
import html
import io
import re
from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from database import get_db_connection
from mysql.connector import Error


REPORT_FORMATS = {"txt", "csv", "xlsx", "doc"}
MONTH_NAMES = (
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
)
FAMILY_LABELS = {
    "FATURA": "Fatura",
    "TAHSILAT": "Tahsilat",
    "TEDIYE": "Tediye",
    "CEK": "Çek",
    "SENET": "Senet",
    "KREDI": "Kredi",
    "DEVIR": "Devir",
    "MAHSUP": "Mahsup",
    "DIGER": "Diğer",
}
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _close(cursor, conn):
    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            pass
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass


def _as_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_date(value, default):
    if isinstance(value, date):
        return value
    raw = str(value or "").strip()
    if raw:
        try:
            return datetime.strptime(raw[:10], "%Y-%m-%d").date()
        except ValueError:
            pass
    return default


def _money(value):
    try:
        return Decimal(str(value or 0)).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal("0.00")


def _amount(row):
    return _money(row.get("tutarTL") or row.get("yerelTutar") or row.get("tutar"))


def _display_name(cari):
    company = str(cari.get("firmaAdi") or "").strip()
    person = " ".join(filter(None, [str(cari.get("ad") or "").strip(), str(cari.get("soyad") or "").strip()]))
    return company or person or str(cari.get("cariKod") or "Cari")


def _month_key(value):
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        return value.strftime("%Y-%m")
    raw = str(value or "")[:7]
    return raw if re.match(r"^\d{4}-\d{2}$", raw) else ""


def _month_label(key):
    try:
        year, month = (int(part) for part in key.split("-", 1))
        return f"{MONTH_NAMES[month - 1]} {year}"
    except (AttributeError, IndexError, TypeError, ValueError):
        return key


def _month_keys(start_date, end_date):
    current_year, current_month = start_date.year, start_date.month
    result = []
    while (current_year, current_month) <= (end_date.year, end_date.month):
        result.append(f"{current_year:04d}-{current_month:02d}")
        if current_month == 12:
            current_year += 1
            current_month = 1
        else:
            current_month += 1
    return result


def _family(row):
    return str(row.get("belgeTipi") or "DIGER").strip().upper() or "DIGER"


def _is_excluded(row):
    return str(row.get("bakiyeEtkisi") or "").strip().upper() == "YOK" or int(row.get("aktifMi", 1) or 0) != 1


def _normalise_row(row):
    row = dict(row or {})
    amount = _amount(row)
    direction = "B" if str(row.get("borcAlacak") or "B").upper() == "B" else "A"
    family = _family(row)
    row["raporTutari"] = amount
    row["raporYonu"] = direction
    row["belgeAilesi"] = family
    row["belgeAilesiAdi"] = FAMILY_LABELS.get(family, family.title())
    row["belgeEtiketi"] = row.get("belgeEtiketi") or row.get("belgeAltTipi") or family
    row["ayAnahtari"] = _month_key(row.get("hareketTarihi"))
    return row


def _empty_month(key):
    return {
        "anahtar": key,
        "etiket": _month_label(key),
        "islemSayisi": 0,
        "fatura": Decimal("0.00"),
        "tahsilat": Decimal("0.00"),
        "tediye": Decimal("0.00"),
        "cek": Decimal("0.00"),
        "senet": Decimal("0.00"),
        "kredi": Decimal("0.00"),
        "diger": Decimal("0.00"),
        "borc": Decimal("0.00"),
        "alacak": Decimal("0.00"),
        "net": Decimal("0.00"),
    }


def _build_report(cari, rows, opening, start_date=None, end_date=None):
    rows = [_normalise_row(row) for row in rows if not _is_excluded(row)]
    opening_borc = _money(opening.get("borc"))
    opening_alacak = _money(opening.get("alacak"))
    min_date = start_date or min((_as_date(row.get("hareketTarihi"), date.today()) for row in rows), default=date.today().replace(month=1, day=1))
    max_date = end_date or max((_as_date(row.get("hareketTarihi"), date.today()) for row in rows), default=date.today())
    monthly = {_month_key(item): _empty_month(item) for item in _month_keys(min_date, max_date)}
    type_totals = defaultdict(lambda: {"islemSayisi": 0, "borc": Decimal("0.00"), "alacak": Decimal("0.00"), "tutar": Decimal("0.00")})
    period_borc = Decimal("0.00")
    period_alacak = Decimal("0.00")
    for row in rows:
        amount = row["raporTutari"]
        family = row["belgeAilesi"]
        direction = row["raporYonu"]
        month = monthly.setdefault(row["ayAnahtari"], _empty_month(row["ayAnahtari"]))
        month["islemSayisi"] += 1
        month[family.lower() if family.lower() in {"fatura", "tahsilat", "tediye", "cek", "senet", "kredi"} else "diger"] += amount
        type_total = type_totals[family]
        type_total["islemSayisi"] += 1
        type_total["tutar"] += amount
        if direction == "B":
            period_borc += amount
            month["borc"] += amount
            type_total["borc"] += amount
        else:
            period_alacak += amount
            month["alacak"] += amount
            type_total["alacak"] += amount
        month["net"] = month["borc"] - month["alacak"]
    total_borc = opening_borc + period_borc
    total_alacak = opening_alacak + period_alacak
    net = total_borc - total_alacak
    summary = {
        "acilisBorc": opening_borc,
        "acilisAlacak": opening_alacak,
        "donemBorc": period_borc,
        "donemAlacak": period_alacak,
        "toplamBorc": total_borc,
        "toplamAlacak": total_alacak,
        "netBakiye": net,
        "borcBakiyesi": max(net, Decimal("0.00")),
        "alacakBakiyesi": max(-net, Decimal("0.00")),
        "islemSayisi": len(rows),
    }
    return {
        "cari": {**cari, "cariAdi": _display_name(cari)},
        "rows": rows,
        "monthly": list(monthly.values()),
        "typeTotals": [
            {"belgeTipi": family, "belgeAdi": FAMILY_LABELS.get(family, family.title()), **values}
            for family, values in sorted(type_totals.items(), key=lambda item: FAMILY_LABELS.get(item[0], item[0]))
        ],
        "summary": summary,
        "startDate": min_date,
        "endDate": max_date,
    }


def get_cari_ekstre(cari_id, start_date=None, end_date=None):
    cari_id = _as_int(cari_id)
    if not cari_id:
        return {"success": False, "error": "Geçerli bir cari ID gereklidir."}
    today = date.today()
    start_date = _as_date(start_date, today.replace(month=1, day=1))
    end_date = _as_date(end_date, today)
    if start_date > end_date:
        return {"success": False, "error": "Başlangıç tarihi bitiş tarihinden sonra olamaz."}
    conn = cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return {"success": False, "error": "Veritabanı bağlantısı kurulamadı."}
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT c.cariID, c.cariKod, c.firmaAdi, c.ad, c.soyad, c.dovizCinsi,
                   c.vergiDairesi, c.vergiNo, c.tckn, c.adres, c.il, c.ilce,
                   ct.cariTipAdi
            FROM Tbl_100_Cari c
            LEFT JOIN Tbl_101_CariTip ct ON ct.cariTipID=c.cariTipID
            WHERE c.cariID=%s LIMIT 1
            """,
            (cari_id,),
        )
        cari = cursor.fetchone()
        if not cari:
            return {"success": False, "error": "Cari kart bulunamadı."}
        cursor.execute(
            """
            SELECT h.hareketID, h.cariID, h.hareketTarihi, h.belgeTipi, h.belgeAltTipi,
                   h.belgeNo, h.borcAlacak, h.bakiyeEtkisi, h.tutar, h.dovizCinsi,
                   h.kur, h.kurBirim, h.yerelTutar, h.tutarTL, h.vadeTarihi,
                   h.durum, h.aciklama, h.detayJSON, h.aktifMi,
                   bt.belgeAdi AS belgeEtiketi
            FROM Tbl_300_CariHareket h
            LEFT JOIN Tbl_302_CariBelgeTipi bt ON bt.belgeKodu=h.belgeAltTipi
            WHERE h.cariID=%s
              AND h.hareketTarihi BETWEEN %s AND %s
              AND COALESCE(h.aktifMi, 1)=1
            ORDER BY h.hareketTarihi, h.hareketID
            """,
            (cari_id, start_date, end_date),
        )
        rows = cursor.fetchall() or []
        cursor.execute(
            """
            SELECT
                COALESCE(SUM(CASE WHEN h.borcAlacak='B' AND COALESCE(h.bakiyeEtkisi, '')<>'YOK'
                    THEN COALESCE(NULLIF(h.tutarTL, 0), NULLIF(h.yerelTutar, 0), h.tutar) ELSE 0 END), 0) AS borc,
                COALESCE(SUM(CASE WHEN h.borcAlacak='A' AND COALESCE(h.bakiyeEtkisi, '')<>'YOK'
                    THEN COALESCE(NULLIF(h.tutarTL, 0), NULLIF(h.yerelTutar, 0), h.tutar) ELSE 0 END), 0) AS alacak
            FROM Tbl_300_CariHareket h
            WHERE h.cariID=%s AND h.hareketTarihi<%s AND COALESCE(h.aktifMi, 1)=1
            """,
            (cari_id, start_date),
        )
        opening = cursor.fetchone() or {}
        report = _build_report(cari, rows, opening, start_date, end_date)
        report["startDate"] = start_date
        report["endDate"] = end_date
        return {"success": True, "report": report}
    except Error as exc:
        return {"success": False, "error": f"Cari ekstresi alınamadı: {str(exc)[:300]}"}
    finally:
        _close(cursor, conn)


def _filename(report, extension):
    code = re.sub(r"[^A-Za-z0-9_-]+", "_", str(report.get("cari", {}).get("cariKod") or "cari"))
    return f"{code}_ekstre_{report.get('startDate')}_{report.get('endDate')}.{extension}"


def _number(value):
    return f"{_money(value):.2f}".replace(".", ",")


def _export_rows(report):
    return [
        [
            row.get("hareketTarihi") or "",
            row.get("belgeEtiketi") or row.get("belgeAilesiAdi") or "",
            row.get("belgeNo") or "",
            "Borç" if row.get("raporYonu") == "B" else "Alacak",
            _number(row.get("raporTutari")),
            row.get("dovizCinsi") or "TRY",
            row.get("durum") or "",
            row.get("aciklama") or "",
        ]
        for row in report.get("rows", [])
    ]


def build_export(report, export_format):
    export_format = str(export_format or "xlsx").lower().lstrip(".")
    if export_format not in REPORT_FORMATS:
        return {"success": False, "error": "Desteklenen ekstre formatları TXT, CSV, Excel ve Word’dür."}
    headers = ["Tarih", "Belge", "Belge No", "Yön", "Tutar", "Döviz", "Durum", "Açıklama"]
    data_rows = _export_rows(report)
    summary = report["summary"]
    if export_format == "csv":
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, delimiter=";", lineterminator="\n")
        writer.writerow(["Cari Ekstresi", report["cari"].get("cariAdi"), report["cari"].get("cariKod")])
        writer.writerow(["Dönem", report["startDate"], report["endDate"]])
        writer.writerow([])
        writer.writerow(["Standart Özet", "Borç", _number(summary["toplamBorc"]), "Alacak", _number(summary["toplamAlacak"]), "Borç bakiyesi", _number(summary["borcBakiyesi"]), "Alacak bakiyesi", _number(summary["alacakBakiyesi"])])
        writer.writerow([])
        writer.writerow(headers)
        writer.writerows(data_rows)
        content = ("\ufeff" + stream.getvalue()).encode("utf-8")
        return {"success": True, "content": content, "mime": "text/csv; charset=utf-8", "filename": _filename(report, "csv")}
    if export_format == "txt":
        lines = [
            "CARİ EKSTRESİ",
            f"Cari: {report['cari'].get('cariAdi')} ({report['cari'].get('cariKod')})",
            f"Dönem: {report['startDate']} - {report['endDate']}",
            "",
            f"Toplam Borç       : {_number(summary['toplamBorc'])}",
            f"Toplam Alacak     : {_number(summary['toplamAlacak'])}",
            f"Borç Bakiyesi     : {_number(summary['borcBakiyesi'])}",
            f"Alacak Bakiyesi   : {_number(summary['alacakBakiyesi'])}",
            "",
            "Tarih | Belge | Belge No | Yön | Tutar | Döviz | Durum | Açıklama",
            "-" * 120,
        ]
        lines.extend(" | ".join(str(value) for value in row) for row in data_rows)
        return {"success": True, "content": ("\n".join(lines) + "\n").encode("utf-8"), "mime": "text/plain; charset=utf-8", "filename": _filename(report, "txt")}
    if export_format == "doc":
        body_rows = "".join(
            "<tr>" + "".join(f"<td>{html.escape(str(value))}</td>" for value in row) + "</tr>"
            for row in data_rows
        )
        document = f"""<!doctype html><html><head><meta charset='utf-8'><title>Cari Ekstresi</title><style>body{{font-family:Arial,sans-serif;font-size:10pt}}table{{border-collapse:collapse;width:100%}}th,td{{border:1px solid #999;padding:5px;text-align:left}}th{{background:#e9eef2}}.summary{{margin:12px 0}}</style></head><body><h1>Cari Ekstresi</h1><p><strong>{html.escape(str(report['cari'].get('cariAdi')))}</strong> · {html.escape(str(report['cari'].get('cariKod')))}</p><p>Dönem: {report['startDate']} - {report['endDate']}</p><div class='summary'>Toplam Borç: {_number(summary['toplamBorc'])} · Toplam Alacak: {_number(summary['toplamAlacak'])} · Borç Bakiyesi: {_number(summary['borcBakiyesi'])} · Alacak Bakiyesi: {_number(summary['alacakBakiyesi'])}</div><table><thead><tr>{''.join(f'<th>{html.escape(header)}</th>' for header in headers)}</tr></thead><tbody>{body_rows}</tbody></table></body></html>"""
        return {"success": True, "content": document.encode("utf-8"), "mime": "application/msword; charset=utf-8", "filename": _filename(report, "doc")}
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
    except ImportError:
        return {"success": False, "error": "Excel dışa aktarımı için openpyxl paketi kurulmalıdır."}
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Ekstre"
    sheet.append(["Cari Ekstresi", report["cari"].get("cariAdi"), report["cari"].get("cariKod")])
    sheet.append(["Dönem", str(report["startDate"]), str(report["endDate"])])
    sheet.append([])
    sheet.append(["Toplam Borç", float(summary["toplamBorc"]), "Toplam Alacak", float(summary["toplamAlacak"]), "Borç Bakiyesi", float(summary["borcBakiyesi"]), "Alacak Bakiyesi", float(summary["alacakBakiyesi"])])
    sheet.append([])
    sheet.append(headers)
    for cell in sheet[6]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    for row in data_rows:
        sheet.append(row)
    sheet.freeze_panes = "A7"
    sheet.auto_filter.ref = f"A6:H{max(6, sheet.max_row)}"
    widths = [14, 28, 18, 12, 16, 10, 16, 42]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[chr(64 + index)].width = width
    output = io.BytesIO()
    workbook.save(output)
    return {"success": True, "content": output.getvalue(), "mime": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "filename": _filename(report, "xlsx")}


def send_report_email(report, address, export_format="xlsx"):
    address = str(address or "").strip()
    if not EMAIL_RE.match(address):
        return {"success": False, "error": "Geçerli bir e-posta adresi girilmelidir."}
    export_result = build_export(report, export_format)
    if not export_result.get("success"):
        return export_result
    from maildesk.email_provider import MailProviderError, get_mail_provider

    subject = f"Cari Ekstresi - {report['cari'].get('cariKod') or report['cari'].get('cariAdi')}"
    summary = report["summary"]
    body = (
        f"Merhaba,\n\n{report['cari'].get('cariAdi')} cari kartının "
        f"{report['startDate']} - {report['endDate']} dönem ekstresi ekte yer almaktadır.\n\n"
        f"Toplam borç: {_number(summary['toplamBorc'])}\n"
        f"Toplam alacak: {_number(summary['toplamAlacak'])}\n"
        f"Borç bakiyesi: {_number(summary['borcBakiyesi'])}\n"
        f"Alacak bakiyesi: {_number(summary['alacakBakiyesi'])}\n"
    )
    try:
        provider = get_mail_provider()
        provider_result = provider.send(
            subject=subject,
            body_text=body,
            recipients=[{"type": "TO", "address": address}],
            attachments=[{"filename": export_result["filename"], "mimeType": export_result["mime"].split(";", 1)[0], "content": export_result["content"]}],
        )
        return {"success": True, "message": "Ekstre e-posta ile gönderildi.", "provider": provider_result}
    except MailProviderError as exc:
        return {"success": False, "error": str(exc)[:500]}
