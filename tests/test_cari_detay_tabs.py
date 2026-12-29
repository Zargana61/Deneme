# -*- coding: utf-8 -*-
import unittest
from pathlib import Path


class CariDetayBolumDuzeniTests(unittest.TestCase):
    """Cari detay: bölüm başlıkları solda, içerikleri sağda açılan panel düzeni."""

    PANELS = (
        "bakiye",
        "kimlik",
        "ticari",
        "adresler",
        "iletisimler",
        "firma-kontaklari",
        "degisiklik-gecmisi",
        "kalite-onay",
        "aciklama",
    )

    @classmethod
    def setUpClass(cls):
        cls.template = Path("cari/templates/cari/detay.html").read_text(encoding="utf-8")
        cls.css = Path("static/css/caridetay.css").read_text(encoding="utf-8")
        cls.ekstre = Path("cari/templates/cari/ekstre.html").read_text(encoding="utf-8")

    def test_sol_menu_ve_sag_panel_sarmali(self):
        self.assertIn('class="cari-detail-layout"', self.template)
        self.assertIn('class="cari-detail-nav" role="tablist"', self.template)
        self.assertIn('class="cari-detail-panels"', self.template)
        self.assertNotIn("cari-detail-section-grid", self.template)

    def test_dokuz_baslik_ve_dokuz_panel_eslesir(self):
        self.assertEqual(self.template.count("data-detail-tab="), 9)
        self.assertEqual(self.template.count("data-detail-panel="), 9)
        for key in self.PANELS:
            self.assertIn(f'data-detail-tab="{key}"', self.template, key)
            self.assertIn(f'data-detail-panel="{key}"', self.template, key)
            self.assertIn(f'id="{key}"', self.template, key)

    def test_varsayilan_acik_bolum_bakiye(self):
        self.assertIn('class="cari-detail-nav-item is-active" role="tab" id="detayTabBakiye" aria-controls="bakiye" aria-selected="true"', self.template)
        self.assertIn('cari-detail-tabpanel is-active" id="bakiye"', self.template)
        self.assertEqual(self.template.count("cari-detail-tabpanel is-active"), 1)

    def test_baslik_metinleri_sol_menude(self):
        for title in (
            "Bakiye ve Aylık İcmal",
            "Kimlik ve Vergi Bilgileri",
            "Ödeme ve Ticari Bilgiler",
            "Adresler",
            "İletişim Bilgileri",
            "Firma Kontakları",
            "Değişiklik Geçmişi",
            "Mükerrer Cari / Kredi Limiti",
            "Açıklama",
        ):
            self.assertIn(title, self.template, title)

    def test_gecis_davranisi_ve_hash_destegi(self):
        self.assertIn("const activateDetailTab = key =>", self.template)
        self.assertIn("addEventListener('mouseenter'", self.template)
        self.assertIn("addEventListener('focus'", self.template)
        self.assertIn("addEventListener('click'", self.template)
        self.assertIn("tabKeys.includes(initialHash)", self.template)

    def test_derin_baglanti_kimlikleri_korunur(self):
        # Ekstre ekranindaki "Detaya Dön" baglantisi #bakiye adresine gider.
        self.assertIn("url_for('cari.detay', cari_id=report.cari.cariID) }}#bakiye", self.ekstre)

    def test_css_duzen_yazdirma_ve_duyarli_kurallar(self):
        for marker in (
            ".cari-detail-layout { display: grid; grid-template-columns: 252px minmax(0, 1fr);",
            ".cari-detail-tabpanel { display: none; margin-bottom: 0; }",
            ".cari-detail-tabpanel.is-active { display: block; }",
            ".cari-detail-nav-item.is-active { border-color: #bfd7f5; background: #f2f8ff; }",
            "@media (max-width: 960px) {",
            ".cari-detail-nav { display: none !important; }",
            ".cari-detail-tabpanel { display: block !important; margin-bottom: 14px; }",
        ):
            self.assertIn(marker, self.css, marker)

    def test_ekstre_bolumleri_degismedi(self):
        self.assertEqual(self.ekstre.count('data-statement-tab="'), 4)
        self.assertEqual(self.ekstre.count('data-statement-panel="'), 4)


if __name__ == "__main__":
    unittest.main()
