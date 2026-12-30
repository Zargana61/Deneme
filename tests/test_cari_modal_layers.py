# -*- coding: utf-8 -*-
import re
import unittest
from pathlib import Path


class CariModalKatmanTests(unittest.TestCase):
    """Cari kart modalı açıkken '...' ile açılan tanım/iletişim pencereleri üstte kalmalı."""

    @classmethod
    def setUpClass(cls):
        cls.base_css = Path("static/css/erp-modules.css").read_text(encoding="utf-8")
        cls.detail_css = Path("static/css/cariduzenle.css").read_text(encoding="utf-8")

    @staticmethod
    def _z(css, selector):
        match = re.search(re.escape(selector) + r"\s*\{[^}]*z-index:\s*(\d+)", css)
        return int(match.group(1)) if match else None

    def test_temel_modal_katmani_2000(self):
        self.assertEqual(self._z(self.base_css, ".content .modal"), 2000)

    def test_tanim_ve_iletisim_modallari_cari_modal_uzerinde(self):
        base = self._z(self.base_css, ".content .modal")
        communication = self._z(self.detail_css, "#communicationModal")
        lookup = self._z(self.detail_css, "#lookupModal")
        self.assertIsNotNone(communication)
        self.assertIsNotNone(lookup)
        self.assertGreater(communication, base)
        self.assertGreater(lookup, communication)

    def test_lookup_icerik_katmani_modal_ile_uyumlu(self):
        lookup = self._z(self.detail_css, "#lookupModal")
        content = self._z(self.detail_css, "#lookupModal .lookup-modal-content")
        self.assertEqual(content, lookup + 1)

    def test_cari_modal_uzerinde_acilan_butonlar(self):
        index = Path("cari/templates/cari/index.html").read_text(encoding="utf-8")
        for key in ("iletisim_tipleri", "cari_tipi", "odeme_tipleri", "odeme_sekilleri", "personeller", "dovizler"):
            self.assertIn(f"openLookupModal('{key}')", index, key)


if __name__ == "__main__":
    unittest.main()
