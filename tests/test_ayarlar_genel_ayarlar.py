# -*- coding: utf-8 -*-
import os
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import app
from ayarlar.routes import GENEL_TANIM_KEYS, GENEL_TANIMLAR


class GenelAyarlarSozlesmeTests(unittest.TestCase):
    """Menüdeki 8 Ayarlar başlığı -> /ayarlar/?tanim=<key> Genel Ayarlar ekranı."""

    @classmethod
    def setUpClass(cls):
        cls.template = Path("ayarlar/templates/ayarlar/index.html").read_text(encoding="utf-8")
        cls.css = Path("static/css/ayarlar.css").read_text(encoding="utf-8")
        cls.js = Path("static/js/ayarlar-tanimlar.js").read_text(encoding="utf-8")
        cls.migration = Path("migrations/024_menu_baglanti_onarim.sql").read_text(encoding="utf-8")

    def test_sekiz_genel_tanim_menu_sirasinda(self):
        self.assertEqual(
            GENEL_TANIM_KEYS,
            (
                "iletisim_tipleri",
                "adres_tipleri",
                "cari_tipi",
                "odeme_tipleri",
                "odeme_sekilleri",
                "dovizler",
                "ulkeler",
                "personeller",
            ),
        )
        self.assertEqual(len(GENEL_TANIMLAR), 8)

    def test_migration_her_ayarlar_menusunu_kendi_tanimina_baglar(self):
        for key in GENEL_TANIM_KEYS:
            self.assertIn(f"'/ayarlar/?tanim={key}'", self.migration, key)

    def test_migration_eksik_doviz_kurlari_menusunu_ekler(self):
        self.assertIn("'Döviz Kurları'", self.migration)
        self.assertIn("'/cari/doviz-kurlari'", self.migration)
        self.assertIn("MenuKodu = 'DovizKurlari'", self.migration)

    def test_migration_yer_tutucu_menuleri_silmeden_pasiflestirir(self):
        self.assertIn("SET AktifMi = 0", self.migration)
        self.assertNotIn("DELETE FROM Tbl_900_Menu", self.migration)

    def test_migration_hedef_url_leri_kayitli_route_lara_denk_gelir(self):
        targets = set(re.findall(r"'(/[A-Za-z0-9_\-/]*(?:\?[^']*)?)'", self.migration))
        self.assertTrue(targets)
        rules = {str(rule) for rule in app.url_map.iter_rules()}
        for target in sorted(targets):
            path = target.split("?", 1)[0]
            if path not in rules and (path + "/") in rules:
                continue  # strict-slash yonlendirmesi olan modul koku (or. /cari -> /cari/)
            self.assertIn(path, rules, target)

    def test_ayarlar_route_lari_kayitli(self):
        rules = {str(rule) for rule in app.url_map.iter_rules()}
        self.assertIn("/ayarlar/", rules)
        self.assertIn("/ayarlar/api/tanimlar", rules)
        self.assertIn("/ayarlar/api/tanimlar/<lookup_key>", rules)
        self.assertIn("/ayarlar/api/tanimlar/<lookup_key>/<path:row_id>", rules)

    def test_sablon_sozlesmesi(self):
        for marker in (
            "data-ayarlar",
            'data-lookup-key="{{ selected_tanim }}"',
            "url_for('ayarlar.index', tanim=item.key)",
            'id="ayarlarModal"',
            'id="ayarlarAddButton"',
            "data-ayarlar-edit",
            "data-ayarlar-delete",
            "js/ayarlar-tanimlar.js",
            "css/ayarlar.css",
        ):
            self.assertIn(marker, self.template, marker)

    def test_js_api_ve_csrf_sozlesmesi(self):
        self.assertIn("/ayarlar/api/tanimlar/", self.js)
        self.assertIn("X-CSRF-Token", self.js)
        self.assertIn("isEdit ? 'PUT' : 'POST'", self.js)
        self.assertIn("method: 'DELETE'", self.js)

    def test_css_modal_kapsami_ve_duyarli_duzen(self):
        for marker in (
            ".content .ayarlar-modal { display: none;",
            ".content .ayarlar-modal.is-open { display: flex; }",
            ".content .ayarlar-modal .ayarlar-modal-content {",
            "@media (max-width: 960px)",
        ):
            self.assertIn(marker, self.css, marker)


class GenelAyarlarEkraniTests(unittest.TestCase):
    """Sayfa ve API davranışı: DB'ye dokunmadan mock'lu servislerle sınanır."""

    SAMPLE_DEFINITION = {
        "pk": "odemeTipID",
        "title": "Ödeme Tipleri",
        "display": "odemeTipAdi",
        "columns": [
            {"key": "odemeTipAdi", "label": "Ödeme Tipi Adı", "type": "text", "maxlength": 100, "required": True}
        ],
    }
    SAMPLE_ROWS = [
        {"odemeTipID": 1, "odemeTipAdi": "Peşin"},
        {"odemeTipID": 2, "odemeTipAdi": "Vadeli"},
    ]

    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()
        with self.client.session_transaction() as session:
            session["user_id"] = 1
            session["kullanici_adi"] = "admin"
            session["YetkiKodu"] = "ADMIN"

    def _get_page(self, url):
        definitions = {key: self.SAMPLE_DEFINITION for key in GENEL_TANIM_KEYS}
        with patch("ayarlar.routes.get_lookup_definitions", return_value=definitions), \
                patch("ayarlar.routes.get_lookup_data", return_value={"success": True, "rows": self.SAMPLE_ROWS}), \
                patch("ayarlar.routes.has_permission", return_value=True):
            return self.client.get(url)

    def test_secilen_tanim_satirlariyla_render_edilir(self):
        response = self._get_page("/ayarlar/?tanim=odeme_tipleri")
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('data-lookup-key="odeme_tipleri"', body)
        self.assertIn("Peşin", body)
        self.assertIn("Vadeli", body)
        self.assertIn("ayarlar-nav-item is-active", body)

    def test_bilinmeyen_tanim_ilk_tanima_duser(self):
        response = self._get_page("/ayarlar/?tanim=olmayan_tanim")
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('data-lookup-key="iletisim_tipleri"', body)

    def test_api_genel_ayarlar_disindaki_anahtari_reddeder(self):
        response = self.client.get("/ayarlar/api/tanimlar/renkler")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.get_json()["success"])

    def test_api_liste_yalniz_sekiz_genel_tanimi_dondurur(self):
        definitions = {key: self.SAMPLE_DEFINITION for key in GENEL_TANIM_KEYS}
        with patch("ayarlar.routes.get_lookup_definitions", return_value=definitions):
            response = self.client.get("/ayarlar/api/tanimlar")
        payload = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(sorted(payload["lookups"].keys()), sorted(GENEL_TANIM_KEYS))


if __name__ == "__main__":
    unittest.main()
