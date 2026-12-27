# -*- coding: utf-8 -*-
import os
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import app
from shared.menu_service import build_menu_tree, filter_menu_tree, menu_permission_rule


class MenuYetkiKuraliTests(unittest.TestCase):
    """Menüdeki veri girişi sayfaları EKLE yetkisine, listeler GÖRÜNTÜLE'ye bağlıdır."""

    def test_yeni_sayfalari_ekle_yetkisiyle_eslesir(self):
        for url in (
            "/cari/yeni",
            "/cari/hareketler/tekli",
            "/cari/hareketler/toplu",
            "/fatura/yeni",
            "/siparis/yeni",
            "/stok/yeni",
            "/modelhane/yeni",
        ):
            _module, action = menu_permission_rule(url)
            self.assertEqual(action, "EKLE", url)

    def test_liste_sayfalari_goruntule_ile_eslesir(self):
        self.assertEqual(menu_permission_rule("/cari/"), ("CARI", "GORUNTULE"))
        self.assertEqual(menu_permission_rule("/cari/doviz-kurlari"), ("CARI", "GORUNTULE"))
        self.assertEqual(menu_permission_rule("/ayarlar/?tanim=ulkeler"), ("AYARLAR", "GORUNTULE"))
        self.assertEqual(menu_permission_rule("/uretim/planlama/"), ("URETIM", "GORUNTULE"))

    def test_modul_disi_hedef_icin_kural_yok(self):
        self.assertEqual(menu_permission_rule("/help/"), (None, None))
        self.assertEqual(menu_permission_rule(None), (None, None))

    def test_filter_menu_tree_ekle_yetkisi_olmayan_yeni_sayfayi_gizler(self):
        tree = build_menu_tree(
            [
                {"MenuID": 2, "ParentMenuID": None, "MenuAdi": "Cari Kartlar", "MenuUrl": "/cari/", "MenuIcon": "", "MenuSirasi": 10},
                {"MenuID": 11, "ParentMenuID": 2, "MenuAdi": "Cari Kartlar", "MenuUrl": "/cari/", "MenuIcon": "", "MenuSirasi": 1},
                {"MenuID": 36, "ParentMenuID": 2, "MenuAdi": "Yeni Cari Kartı", "MenuUrl": "/cari/yeni", "MenuIcon": "", "MenuSirasi": 6},
            ]
        )

        def fake_permission(_user_id, _module, action, _roles=None, _fallback=None):
            return action == "GORUNTULE"

        with patch("shared.menu_service.session", {"user_id": 1, "kullanici_adi": "u", "YetkiKodu": "USER"}), \
                patch("shared.menu_service.has_permission", side_effect=fake_permission):
            filtered = filter_menu_tree(tree)

        self.assertEqual(len(filtered), 1)
        child_urls = [child["MenuUrl"] for child in filtered[0]["children"]]
        self.assertIn("/cari/", child_urls)
        self.assertNotIn("/cari/yeni", child_urls)


class MenuEksikSayfaMigrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.migration = Path("migrations/025_menu_eksik_sayfalar.sql").read_text(encoding="utf-8")

    def test_migration_hedefleri_kayitli_route_lara_denk_gelir(self):
        targets = set(re.findall(r"'(/[A-Za-z0-9_\-/]*(?:\?[^']*)?)'", self.migration))
        self.assertTrue(targets)
        rules = {str(rule) for rule in app.url_map.iter_rules()}
        for target in sorted(targets):
            path = target.split("?", 1)[0]
            self.assertIn(path, rules, target)

    def test_beklenen_menu_kodlari_tanimli(self):
        for code in (
            "CariYeni",
            "StokYeni",
            "ModelYeni",
            "SiparisYeni",
            "FaturaYeni",
            "UretimPlanlama",
            "UretimKesimhane",
            "Yardim",
        ):
            self.assertIn(f"'{code}'", self.migration, code)

    def test_menu_kaydi_silinmez_ve_idempotent_calisir(self):
        self.assertNotIn("DELETE FROM Tbl_900_Menu", self.migration)
        self.assertEqual(self.migration.count("NOT EXISTS"), 8)


class GezinmeKilidiSozlesmeTests(unittest.TestCase):
    """Menü tabanlı tekil geçmiş: geri/ileri ile sayfa değişimi engellenir."""

    LAYOUTS = (
        "templates/layout.html",
        "templates/base.html",
        "templates/sa/layout.html",
        "templates/adminpanel/layout_admin_pro.html",
    )

    @classmethod
    def setUpClass(cls):
        cls.js = Path("static/js/app-navigation.js").read_text(encoding="utf-8")

    def test_layoutlar_gezinme_kilidi_scriptini_yukler(self):
        for rel in self.LAYOUTS:
            with self.subTest(layout=rel):
                self.assertIn("js/app-navigation.js", Path(rel).read_text(encoding="utf-8"))

    def test_script_gecmisi_buyutmez_ve_geri_ileri_yutar(self):
        for marker in (
            "window.location.replace(",
            "history.replaceState(",
            "window.addEventListener('popstate'",
            "window.addEventListener('hashchange'",
            "document.addEventListener('click'",
            "document.addEventListener('submit'",
            "document.open()",
            "document.write(html)",
        ):
            self.assertIn(marker, self.js, marker)
        for forbidden in ("history.pushState", "location.assign"):
            self.assertNotIn(forbidden, self.js, forbidden)
        self.assertIsNone(re.search(r"location\.href\s*=(?!=)", self.js), "location.href atamasi olmamali")

    def test_disa_aktarma_baglantilari_ve_formlar_atlanir(self):
        self.assertIn("anchor.hasAttribute('download')", self.js)
        self.assertIn("dataset.keepHistory", self.js)
        self.assertIn("dataset.nativeSubmit", self.js)
        self.assertIn("applyPageHash", self.js)

    def test_dogrudan_location_href_atamasi_kalmadi(self):
        pattern = re.compile(r"location\.href\s*=(?!=)")
        paths = list(Path("static/js").glob("*.js")) + [Path("cari/templates/cari/index.html")]
        for path in paths:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(pattern.search(text), str(path))

    def test_disa_aktarma_baglantilari_download_isaretli(self):
        cari = Path("cari/templates/cari/index.html").read_text(encoding="utf-8")
        ekstre = Path("cari/templates/cari/ekstre.html").read_text(encoding="utf-8")
        for text, token in ((cari, "cari.list_export"), (ekstre, "cari.ekstre_export")):
            marked = [line for line in text.splitlines() if token in line and "<a " in line]
            self.assertTrue(marked, token)
            for line in marked:
                self.assertIn("download", line, line)


if __name__ == "__main__":
    unittest.main()
