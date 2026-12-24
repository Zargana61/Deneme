import unittest
from decimal import Decimal
from pathlib import Path

from stok.services import _normalise_rate, _optional_decimal


ROOT = Path(__file__).parents[1]


class StockDefaultsContractTests(unittest.TestCase):
    def test_rates_are_two_decimal_values(self):
        self.assertEqual(_normalise_rate("5,678"), Decimal("5.68"))
        self.assertEqual(str(_normalise_rate("5,678")), "5.68")

    def test_optional_stock_thresholds_allow_blank_values(self):
        self.assertIsNone(_optional_decimal(""))
        self.assertEqual(str(_optional_decimal("10,0000")), "10.00")

    def test_stock_service_and_routes_carry_new_fields(self):
        service = (ROOT / "stok" / "services.py").read_text(encoding="utf-8")
        routes = (ROOT / "stok" / "routes.py").read_text(encoding="utf-8")
        for field in ("KdvID", "MinMiktar", "MaxMiktar", "PerakendeIskonto", "ToptanIskonto", "FiyatlandirmaKodu"):
            self.assertIn(field, service)
        for field in ("kdv_id", "min_miktar", "max_miktar", "perakende_iskonto", "toptan_iskonto", "fiyatlandirma_kodu"):
            self.assertIn(field, routes)

    def test_stock_list_hides_defaults_summary_column(self):
        index_template = (ROOT / "stok" / "templates" / "stok" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<th>Varsayılanlar</th>", index_template)
        self.assertIn('class="stock-table"', index_template)
        self.assertIn('class="stock-name-cell"', index_template)
        self.assertIn('class="stock-type-group-cell"', index_template)
        self.assertIn("justify-content:flex-end", index_template)

    def test_stock_forms_expose_new_fields(self):
        for template_name in ("index.html", "yeni.html"):
            template = (ROOT / "stok" / "templates" / "stok" / template_name).read_text(encoding="utf-8")
            for field in ("kdv_id", "min_miktar", "max_miktar", "perakende_iskonto", "toptan_iskonto", "fiyatlandirma_kodu"):
                self.assertIn(field, template)

    def test_stock_forms_use_symmetric_modern_layout_classes(self):
        index_template = (ROOT / "stok" / "templates" / "stok" / "index.html").read_text(encoding="utf-8")
        new_template = (ROOT / "stok" / "templates" / "stok" / "yeni.html").read_text(encoding="utf-8")
        for css_class in ("modal-form-intro", "form-grid-label", "form-control-pro"):
            self.assertIn(css_class, index_template)
        self.assertIn("color:#fff !important", index_template)
        self.assertIn("max-height:calc(100vh - 12px)", index_template)
        self.assertIn("overflow:hidden", index_template)
        self.assertIn("stock-form-actions", new_template)
        for css_class in ("stock-form-card", "stock-form-hero", "stock-form-section", "stock-form-grid", "stock-form-control"):
            self.assertIn(css_class, new_template)

    def test_migration_is_direct_and_uses_two_decimal_thresholds(self):
        migration = (ROOT / "migrations" / "022_stok_kart_varsayilanlari.sql").read_text(encoding="utf-8")
        self.assertNotIn("PREPARE", migration.upper())
        self.assertNotIn("EXECUTE", migration.upper())
        self.assertIn("ADD COLUMN IF NOT EXISTS", migration.upper())
        self.assertIn("MINMIKTAR DECIMAL(18,2)", migration.upper())
        self.assertIn("MAXMIKTAR DECIMAL(18,2)", migration.upper())
        self.assertNotIn("DROP TABLE", migration.upper())

    def test_invoice_uses_stock_defaults_but_keeps_fields_editable(self):
        invoice_js = (ROOT / "static" / "js" / "cari-hareketler.js").read_text(encoding="utf-8")
        self.assertIn("applyStockDefaults", invoice_js)
        self.assertIn("stock.KdvID", invoice_js)
        self.assertIn("stock.PerakendeIskonto", invoice_js)
        self.assertIn("stock.ToptanIskonto", invoice_js)
        self.assertIn("stock.FiyatlandirmaKodu", invoice_js)
        self.assertIn("syncStockRow(row, true)", invoice_js)


if __name__ == "__main__":
    unittest.main()
