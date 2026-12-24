from datetime import date
from decimal import Decimal

from cari.ekstre_services import _build_report, build_export


def sample_report():
    return _build_report(
        {"cariID": 7, "cariKod": "MUS-000007", "firmaAdi": "Örnek Firma", "cariTipAdi": "Müşteri", "dovizCinsi": "TRY"},
        [
            {"hareketID": 1, "hareketTarihi": date(2026, 1, 10), "belgeTipi": "FATURA", "belgeAltTipi": "SATIS_FATURA", "belgeNo": "F-001", "borcAlacak": "B", "bakiyeEtkisi": "BORC", "tutarTL": Decimal("100"), "durum": "TAMAMLANDI"},
            {"hareketID": 2, "hareketTarihi": date(2026, 2, 5), "belgeTipi": "TAHSILAT", "belgeAltTipi": "NAKIT_TAHSILAT", "belgeNo": "T-001", "borcAlacak": "A", "bakiyeEtkisi": "ALACAK", "tutarTL": Decimal("40"), "durum": "TAMAMLANDI"},
            {"hareketID": 3, "hareketTarihi": date(2026, 2, 20), "belgeTipi": "TEDIYE", "belgeAltTipi": "NAKIT_TEDIYE", "belgeNo": "TD-001", "borcAlacak": "B", "bakiyeEtkisi": "BORC", "tutarTL": Decimal("10"), "durum": "TAMAMLANDI"},
        ],
        {"borc": Decimal("50"), "alacak": Decimal("10")},
        date(2026, 1, 1),
        date(2026, 3, 31),
    )


def test_monthly_summary_and_running_totals():
    report = sample_report()
    assert len(report["monthly"]) == 3
    assert report["summary"]["toplamBorc"] == Decimal("160.00")
    assert report["summary"]["toplamAlacak"] == Decimal("50.00")
    assert report["summary"]["borcBakiyesi"] == Decimal("110.00")
    february = next(row for row in report["monthly"] if row["anahtar"] == "2026-02")
    assert february["tahsilat"] == Decimal("40.00")
    assert february["tediye"] == Decimal("10.00")


def test_supported_export_formats_produce_content():
    report = sample_report()
    for export_format in ("txt", "csv", "xlsx", "doc"):
        result = build_export(report, export_format)
        assert result["success"] is True
        assert result["content"]
        assert result["filename"].endswith("." + export_format)
    assert build_export(report, "pdf")["success"] is False
