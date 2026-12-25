# -*- coding: utf-8 -*-
import io
import unittest
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

from cari.list_export_services import build_cari_list_export


class CariListExportTests(unittest.TestCase):
    """Cari listesi CSV/Excel disa aktarma sozlesmesi."""

    @staticmethod
    def sample_rows():
        return [
            {
                "cariKod": "MUS-000002",
                "firmaAdi": "Anadolu Tekstil Sanayi A.Ş.",
                "cariTipAdi": "Müşteri",
                "vergiDairesi": "Nilüfer",
                "vergiNo": "1234567890",
                "adres": "Organize Sanayi Bölgesi 5. Cadde No:12",
                "il": "Bursa",
                "ilce": "Nilüfer",
                "durum": 1,
                "bakiyeNet": Decimal("896085.30"),
                "eFaturaMusterisiMi": 1,
            },
            {
                "cariKod": "TED-000002",
                "firmaAdi": "",
                "ad": "Ege",
                "soyad": "İplik",
                "cariTipAdi": "Tedarikçi",
                "durum": 0,
                "bakiyeNet": Decimal("-74043.82"),
                "eFaturaMusterisiMi": 0,
            },
        ]

    def test_csv_export_contains_turkish_headers_and_bom(self):
        result = build_cari_list_export(self.sample_rows(), "csv")
        self.assertTrue(result["success"])
        self.assertEqual(result["mime"], "text/csv; charset=utf-8")
        self.assertTrue(result["filename"].endswith(".csv"))
        text = result["content"].decode("utf-8")
        self.assertTrue(text.startswith("\ufeff"))
        lines = text.strip().split("\n")
        self.assertEqual(
            lines[0],
            "\ufeffCari Kod;Firma / Kişi;Tip;Vergi Dairesi;Vergi No;Adres;İl;İlçe;Durum;Bakiye (TL);e-Fatura",
        )
        self.assertIn("896.085,30", lines[1])
        self.assertIn("Evet", lines[1])
        self.assertIn("-74.043,82", lines[2])
        self.assertIn("Pasif", lines[2])

    def test_csv_export_uses_display_name_fallback(self):
        result = build_cari_list_export(self.sample_rows(), "csv")
        lines = result["content"].decode("utf-8").strip().split("\n")
        self.assertIn("Ege İplik", lines[2])

    def test_xlsx_export_builds_workbook_with_rows(self):
        result = build_cari_list_export(self.sample_rows(), "xlsx")
        self.assertTrue(result["success"])
        self.assertEqual(
            result["mime"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.assertTrue(result["filename"].endswith(".xlsx"))
        workbook = load_workbook(io.BytesIO(result["content"]))
        sheet = workbook.active
        self.assertEqual(sheet.title, "Cari Listesi")
        self.assertEqual(sheet["A1"].value, "Cari Kod")
        self.assertEqual(sheet["K1"].value, "e-Fatura")
        self.assertEqual(sheet.max_row, 3)
        self.assertEqual(sheet["B2"].value, "Anadolu Tekstil Sanayi A.Ş.")
        self.assertEqual(sheet["I3"].value, "Pasif")

    def test_unsupported_format_returns_error(self):
        result = build_cari_list_export(self.sample_rows(), "pdf")
        self.assertFalse(result["success"])
        self.assertIn("CSV", result["error"])

    def test_template_gates_export_buttons_by_permission(self):
        template = Path("cari/templates/cari/index.html").read_text(encoding="utf-8")
        self.assertIn("{% if can_export %}", template)
        self.assertIn("url_for('cari.list_export', export_format='csv')", template)
        self.assertIn("url_for('cari.list_export', export_format='xlsx')", template)

    def test_export_route_requires_login(self):
        from app import app

        app.config.update(TESTING=True)
        with app.test_client() as client:
            response = client.get("/cari/disa-aktar/csv", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth/login", response.headers["Location"])


if __name__ == "__main__":
    unittest.main()
