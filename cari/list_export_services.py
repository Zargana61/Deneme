# -*- coding: utf-8 -*-
"""Cari listesi disa aktarma (CSV / Excel) yardimcilari.

Ekstre disa aktarimindan (cari/ekstre_services.py) bagimsizdir; liste
ekranindaki carileri ve guncel bakiyelerini tablo olarak indirir.
"""
import csv
import io
from datetime import datetime
from decimal import Decimal, InvalidOperation


LIST_EXPORT_FORMATS = {"csv", "xlsx"}
LIST_EXPORT_HEADERS = [
    "Cari Kod",
    "Firma / Kişi",
    "Tip",
    "Vergi Dairesi",
    "Vergi No",
    "Adres",
    "İl",
    "İlçe",
    "Durum",
    "Bakiye (TL)",
    "e-Fatura",
]


def _to_decimal(value):
    try:
        return Decimal(str(value if value is not None else 0))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def _number(value):
    """Tutari Turkce bicimde (12.345,67) dondurur."""
    amount = _to_decimal(value)
    body = f"{abs(amount):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-" if amount < 0 else "") + body


def _display_name(row):
    name = (row.get("firmaAdi") or "").strip()
    if not name:
        name = f"{row.get('ad') or ''} {row.get('soyad') or ''}".strip()
    return name or "-"


def _rows(cariler):
    data = []
    for row in cariler or []:
        data.append([
            row.get("cariKod") or "",
            _display_name(row),
            row.get("cariTipAdi") or "",
            row.get("vergiDairesi") or "",
            row.get("vergiNo") or "",
            row.get("adres") or "",
            row.get("il") or "",
            row.get("ilce") or "",
            "Aktif" if int(row.get("durum") or 0) == 1 else "Pasif",
            _number(row.get("bakiyeNet")),
            "Evet" if int(row.get("eFaturaMusterisiMi") or 0) == 1 else "Hayır",
        ])
    return data


def _filename(export_format):
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    return f"cari_listesi_{stamp}.{export_format}"


def build_cari_list_export(cariler, export_format):
    """Cari listesini CSV veya Excel (xlsx) olarak uretir."""
    export_format = str(export_format or "xlsx").lower().lstrip(".")
    if export_format not in LIST_EXPORT_FORMATS:
        return {"success": False, "error": "Desteklenen liste formatları CSV ve Excel'dir."}
    data_rows = _rows(cariler)
    if export_format == "csv":
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, delimiter=";", lineterminator="\n")
        writer.writerow(LIST_EXPORT_HEADERS)
        writer.writerows(data_rows)
        content = ("\ufeff" + stream.getvalue()).encode("utf-8")
        return {
            "success": True,
            "content": content,
            "mime": "text/csv; charset=utf-8",
            "filename": _filename("csv"),
        }
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
    except ImportError:
        return {"success": False, "error": "Excel dışa aktarımı için openpyxl paketi kurulmalıdır."}
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Cari Listesi"
    sheet.append(LIST_EXPORT_HEADERS)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    for row in data_rows:
        sheet.append(row)
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:K{max(1, sheet.max_row)}"
    widths = [14, 30, 14, 16, 14, 34, 12, 14, 10, 16, 10]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[chr(64 + index)].width = width
    output = io.BytesIO()
    workbook.save(output)
    return {
        "success": True,
        "content": output.getvalue(),
        "mime": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "filename": _filename("xlsx"),
    }
