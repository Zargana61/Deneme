# -*- coding: utf-8 -*-
import unittest
from pathlib import Path


class CariEkstreTabSozlesmesiTests(unittest.TestCase):
    """Cari ekstre: soldaki 4 bolum basligi + sagda detay (hover/click) sozlesmesi."""

    @classmethod
    def setUpClass(cls):
        cls.template = Path("cari/templates/cari/ekstre.html").read_text(encoding="utf-8")
        cls.css = Path("static/css/caridetay.css").read_text(encoding="utf-8")

    def test_four_nav_items_and_panels(self):
        self.assertEqual(self.template.count('data-statement-tab="'), 4)
        self.assertEqual(self.template.count('data-statement-panel="'), 4)
        self.assertEqual(self.template.count('class="cari-statement-nav-item'), 4)

    def test_section_titles_present(self):
        for title in (
            "Aylık icmal",
            "Aylara Göre Hareket Özeti",
            "Belge aileleri",
            "İşlem Türü İcmali",
            "Standart ekstre",
            "Borç / Alacak Hareketleri",
        ):
            self.assertIn(title, self.template, title)

    def test_panel_ids_and_default_active(self):
        for panel_id in ("ekstrePanelAylik", "ekstrePanelBelge", "ekstrePanelStandart", "ekstrePanelHareket"):
            self.assertIn(f'id="{panel_id}"', self.template, panel_id)
        self.assertIn('cari-statement-tabpanel is-active" id="ekstrePanelAylik"', self.template)
        self.assertIn('id="ekstreTabAylik" aria-controls="ekstrePanelAylik" aria-selected="true"', self.template)

    def test_standart_panel_has_summary_and_balances(self):
        self.assertIn("Ekstre Özeti ve Bakiyeler", self.template)
        for label in ("Dönem Borç", "Dönem Alacak", "Toplam Borç", "Toplam Alacak", "Net Bakiye"):
            self.assertIn(label, self.template, label)
        self.assertIn("cari-statement-summary-table", self.template)

    def test_hover_and_click_wiring(self):
        self.assertIn("addEventListener('mouseenter'", self.template)
        self.assertIn("addEventListener('focus'", self.template)
        self.assertIn("addEventListener('click'", self.template)
        self.assertIn("=== '#hareketler'", self.template)

    def test_css_layout_and_print(self):
        for marker in (
            ".cari-statement-layout { display: grid; grid-template-columns: 252px minmax(0, 1fr);",
            ".cari-statement-nav-item.is-active {",
            ".cari-statement-tabpanel { display: none; margin-bottom: 0; }",
            ".cari-statement-tabpanel.is-active { display: block; }",
            ".cari-statement-tabpanel { display: block !important; margin-bottom: 14px; }",
        ):
            self.assertIn(marker, self.css, marker)


if __name__ == "__main__":
    unittest.main()
