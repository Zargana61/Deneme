import unittest
from decimal import Decimal
from pathlib import Path

from flask import render_template

from app import app
from cari.hareket_services import _enrich_invoice_lines, _normalise_line
from cari.services import LOOKUP_DEFINITIONS


class InvoiceLineContractTests(unittest.TestCase):
    def test_kdv_definition_points_to_requested_table(self):
        definition = LOOKUP_DEFINITIONS["kdv_tanimlari"]
        self.assertEqual(definition["table"], "Tbl_900_KdvTanimlari")
        self.assertEqual(definition["pk"], "KdvID")
        self.assertEqual(definition["display"], "KdvKodu")
        self.assertIn(("KdvOrani", "KDV Oranı (%)", "decimal", 6, True), definition["columns"])
        self.assertNotIn("KdvAdi", {column[0] for column in definition["columns"]})
        migration = Path(__file__).parents[1].joinpath("migrations", "021_kdv_tanimlari.sql").read_text(encoding="utf-8")
        self.assertIn("KdvOrani DECIMAL(8,2)", migration)
        self.assertNotIn("KdvAdi VARCHAR", migration)
        self.assertIn(("SiraNo", "Sıra No", "number", 6, False), definition["columns"])

    def test_invoice_line_keeps_four_decimal_price_precision(self):
        line = _normalise_line(
            {
                "miktar": "1.000,0000",
                "birimFiyat": "1.000,0000",
                "iskontoOrani": "2,5000",
                "kdvOrani": "20,0000",
                "urunHizmetAdi": "Test ürün",
            }
        )
        self.assertEqual(line["miktar"], Decimal("1000.0000"))
        self.assertEqual(line["birimFiyat"], Decimal("1000.0000"))
        self.assertEqual(line["iskontoOrani"], Decimal("2.50"))
        self.assertEqual(line["kdvOrani"], Decimal("20.00"))

    def test_invoice_template_renders_stock_and_kdv_data_sources(self):
        form_data = {
            "cariler": [],
            "dovizler": [{"dovizKodu": "TRY", "dovizAdi": "Türk Lirası"}],
            "stoklar": [{"StokID": 12, "StokKodu": "KMS-001", "StokAdi": "Pamuklu kumaş", "BirimKodu": "KG", "BirimAdi": "Kilogram"}],
            "kdv_tanimlari": [{"KdvID": 3, "KdvKodu": "KDV20", "KdvOrani": "20.00"}],
            "belge_tipleri": [],
            "belge_alt_tipleri": [],
            "fatura_tipleri": ["Satış"],
            "durumlar": {"BEKLEMEDE": "Beklemede"},
        }
        with app.test_request_context("/cari/hareketler/tekli"):
            html = render_template(
                "cari/hareketler_tekli.html",
                form_data=form_data,
                selected_cari_id=None,
                selected_belge_tipi="FATURA",
                edit_movement=None,
            )
        self.assertIn("data-stock-options", html)
        self.assertIn("data-kdv-options", html)
        self.assertNotIn("KdvAdi", html)
        js = Path(__file__).parents[1].joinpath("static", "js", "cari-hareketler.js").read_text(encoding="utf-8")
        self.assertIn("const rateText", js)
        self.assertIn("${rateText(kdv.KdvOrani)}", js)

    def test_stock_defaults_fill_invoice_line_when_line_values_are_empty(self):
        class DefaultCursor:
            def __init__(self):
                self.sql = ""

            def execute(self, sql, params=()):
                self.sql = sql

            def fetchone(self):
                if "FROM Tbl_200_Stoklar" in self.sql:
                    return {
                        "StokID": 12, "StokKodu": "KMS-001", "StokAdi": "Pamuklu kumaş",
                        "BirimKodu": "KG", "BirimAdi": "Kilogram", "KdvID": 3,
                        "StokKdvOrani": Decimal("20.00"), "PerakendeIskonto": Decimal("5.00"),
                        "ToptanIskonto": Decimal("2.00"), "FiyatlandirmaKodu": "PERAKENDE",
                    }
                if "FROM Tbl_900_KdvTanimlari" in self.sql:
                    return {"KdvOrani": Decimal("20.00")}
                return None

        line = _normalise_line({
            "stokID": 12, "urunHizmetAdi": "", "miktar": "2,00", "birimFiyat": "100,00",
            "iskontoOrani": "", "kdvID": None, "kdvOrani": "",
        })
        payload = {"belgeTipi": "FATURA", "dovizCinsi": "TRY", "lines": [line]}
        self.assertIsNone(_enrich_invoice_lines(DefaultCursor(), payload))
        resolved = payload["lines"][0]
        self.assertEqual(resolved["kdvID"], 3)
        self.assertEqual(resolved["kdvOrani"], Decimal("20.00"))
        self.assertEqual(resolved["iskontoOrani"], Decimal("5.00"))
        self.assertEqual(resolved["miktar"], Decimal("2.00"))
        self.assertEqual(resolved["birimFiyat"], Decimal("100.00"))

    def test_stok_defaults_migration_contains_only_requested_additions(self):
        migration = Path(__file__).parents[1].joinpath("migrations", "022_stok_kart_varsayilanlari.sql").read_text(encoding="utf-8")
        for column in ("KdvID", "MinMiktar", "MaxMiktar", "PerakendeIskonto", "ToptanIskonto", "FiyatlandirmaKodu"):
            self.assertIn(column, migration)
        self.assertNotIn("DROP TABLE", migration.upper())

    def test_stock_and_kdv_selection_are_resolved_from_master_data(self):
        class Cursor:
            def __init__(self):
                self.sql = ""
                self.params = []

            def execute(self, sql, params=()):
                self.sql = sql
                self.params.append((sql, params))

            def fetchone(self):
                if "FROM Tbl_200_Stoklar" in self.sql:
                    return {
                        "StokID": 12,
                        "StokKodu": "KMS-001",
                        "StokAdi": "Pamuklu kumaş",
                        "BirimKodu": "KG",
                        "BirimAdi": "Kilogram",
                    }
                if "FROM Tbl_900_KdvTanimlari" in self.sql:
                    return {"KdvOrani": Decimal("20.0000")}
                return None

        line = _normalise_line(
            {
                "stokID": 12,
                "kdvID": 3,
                "urunHizmetAdi": "Eski ad",
                "miktar": "2,0000",
                "birimFiyat": "100,0000",
                "iskontoOrani": "0,0000",
                "kdvOrani": "0,0000",
            }
        )
        payload = {"belgeTipi": "FATURA", "lines": [line]}
        cursor = Cursor()
        error = _enrich_invoice_lines(cursor, payload)
        self.assertIsNone(error)
        resolved = payload["lines"][0]
        self.assertEqual(resolved["stokKodu"], "KMS-001")
        self.assertEqual(resolved["urunHizmetAdi"], "Pamuklu kumaş")
        self.assertEqual(resolved["birim"], "KG")
        self.assertEqual(resolved["miktar"], Decimal("2.00"))
        self.assertEqual(resolved["birimFiyat"], Decimal("100.00"))
        self.assertEqual(resolved["kdvOrani"], Decimal("20.00"))
        self.assertEqual(resolved["satirToplami"], Decimal("240.00"))
        self.assertEqual(payload["tutar"], Decimal("240.00"))

        foreign_line = _normalise_line({
            "stokID": 12, "kdvID": 3, "miktar": "1,0000", "birimFiyat": "100,1234",
            "iskontoOrani": "2,3456", "kdvOrani": "0", "urunHizmetAdi": "Test",
        })
        foreign_payload = {"belgeTipi": "FATURA", "dovizCinsi": "USD", "lines": [foreign_line]}
        self.assertIsNone(_enrich_invoice_lines(Cursor(), foreign_payload))
        foreign_resolved = foreign_payload["lines"][0]
        self.assertEqual(foreign_resolved["miktar"], Decimal("1.0000"))
        self.assertEqual(foreign_resolved["birimFiyat"], Decimal("100.1234"))
        self.assertEqual(foreign_resolved["iskontoOrani"], Decimal("2.35"))
        self.assertEqual(foreign_resolved["kdvOrani"], Decimal("20.00"))


if __name__ == "__main__":
    unittest.main()
