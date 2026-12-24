import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cari.ekstre_services import _build_report, build_export

cari = {"cariID": 7, "cariKod": "MUS-000007", "firmaAdi": "Örnek Firma", "dovizCinsi": "TRY"}
rows = [
    {"hareketID": 1, "hareketTarihi": date(2026, 1, 10), "belgeTipi": "FATURA", "belgeAltTipi": "SATIS_FATURA", "belgeNo": "F-001", "borcAlacak": "B", "bakiyeEtkisi": "BORC", "tutarTL": Decimal("100.00"), "dovizCinsi": "TRY", "durum": "TAMAMLANDI"},
    {"hareketID": 2, "hareketTarihi": date(2026, 2, 5), "belgeTipi": "TAHSILAT", "belgeAltTipi": "NAKIT_TAHSILAT", "belgeNo": "T-001", "borcAlacak": "A", "bakiyeEtkisi": "ALACAK", "tutarTL": Decimal("40.00"), "dovizCinsi": "TRY", "durum": "TAMAMLANDI"},
    {"hareketID": 3, "hareketTarihi": date(2026, 2, 20), "belgeTipi": "TEDIYE", "belgeAltTipi": "NAKIT_TEDIYE", "belgeNo": "TD-001", "borcAlacak": "B", "bakiyeEtkisi": "BORC", "tutarTL": Decimal("10.00"), "dovizCinsi": "TRY", "durum": "TAMAMLANDI"},
    {"hareketID": 4, "hareketTarihi": date(2026, 3, 3), "belgeTipi": "CEK", "belgeAltTipi": "MUSTERI_CEK_GIRIS", "belgeNo": "C-001", "borcAlacak": "A", "bakiyeEtkisi": "ALACAK", "tutarTL": Decimal("20.00"), "dovizCinsi": "TRY", "durum": "BEKLEMEDE"},
]
report = _build_report(cari, rows, {"borc": Decimal("50.00"), "alacak": Decimal("10.00")}, date(2026, 1, 1), date(2026, 3, 31))
summary = report["summary"]
assert len(report["monthly"]) == 3
assert summary["acilisBorc"] == Decimal("50.00")
assert summary["acilisAlacak"] == Decimal("10.00")
assert summary["toplamBorc"] == Decimal("160.00")
assert summary["toplamAlacak"] == Decimal("70.00")
assert summary["borcBakiyesi"] == Decimal("90.00")
assert summary["alacakBakiyesi"] == Decimal("0.00")
assert next(item for item in report["monthly"] if item["anahtar"] == "2026-02")["tahsilat"] == Decimal("40.00")
assert next(item for item in report["monthly"] if item["anahtar"] == "2026-02")["tediye"] == Decimal("10.00")
for export_format in ("txt", "csv", "xlsx", "doc"):
    exported = build_export(report, export_format)
    assert exported["success"], (export_format, exported)
    assert exported["content"]
assert build_export(report, "pdf")["success"] is False
print("cari_ekstre_validation_ok")
