# -*- coding: utf-8 -*-
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from cari import doviz_services as ds


class DovizKurTazelikTests(unittest.TestCase):
    """get_tcmb_rates gunluk kur tazelik sozlesmesi."""

    def test_fresh_cache_does_not_call_sync(self):
        fresh = [{"kurTarihi": date(2026, 12, 25), "dovizKodu": "USD"}]
        with patch.object(ds, "_query_latest_rows", return_value=fresh), \
             patch.object(ds, "sync_tcmb_rates") as sync:
            rows = ds.get_tcmb_rates("2026-12-25", "USD")
        self.assertEqual(rows, fresh)
        sync.assert_not_called()

    def test_stale_cache_triggers_sync_and_returns_fresh_rows(self):
        stale = [{"kurTarihi": date(2026, 8, 20), "dovizKodu": "USD"}]
        fresh = [{"kurTarihi": date(2026, 12, 25), "dovizKodu": "USD"}]
        with patch.object(ds, "_query_latest_rows", side_effect=[stale, fresh]), \
             patch.object(ds, "sync_tcmb_rates", return_value={"success": True}) as sync:
            rows = ds.get_tcmb_rates("2026-12-25", "USD")
        self.assertEqual(rows, fresh)
        sync.assert_called_once()

    def test_sync_failure_falls_back_to_latest_cached_rows(self):
        stale = [{"kurTarihi": date(2026, 8, 20), "dovizKodu": "USD"}]
        with patch.object(ds, "_query_latest_rows", return_value=stale), \
             patch.object(ds, "sync_tcmb_rates", return_value={"success": False, "error": "x"}):
            rows = ds.get_tcmb_rates("2026-12-25", "USD")
        self.assertEqual(rows, stale)

    def test_empty_cache_and_sync_failure_returns_empty(self):
        with patch.object(ds, "_query_latest_rows", return_value=[]), \
             patch.object(ds, "sync_tcmb_rates", return_value={"success": False}) as sync:
            rows = ds.get_tcmb_rates("2026-12-25", "USD")
        self.assertEqual(rows, [])
        self.assertGreaterEqual(sync.call_count, 1)

    def test_refresh_flag_forces_sync_even_if_cache_fresh(self):
        fresh = [{"kurTarihi": date(2026, 12, 25), "dovizKodu": "USD"}]
        with patch.object(ds, "_query_latest_rows", return_value=fresh), \
             patch.object(ds, "sync_tcmb_rates", return_value={"success": True}) as sync:
            rows = ds.get_tcmb_rates("2026-12-25", "USD", refresh=True)
        self.assertEqual(rows, fresh)
        sync.assert_called_once()


class DovizKurManuelKayitTests(unittest.TestCase):
    """save_manual_rates dogrulama kurallari (DB'ye yazmadan)."""

    def test_empty_entries_returns_error(self):
        result = ds.save_manual_rates("2026-12-25", [])
        self.assertFalse(result["success"])
        self.assertIn("Kaydedilecek", result["error"])

    def test_try_rows_are_ignored(self):
        result = ds.save_manual_rates("2026-12-25", [
            {"dovizKodu": "TRY", "forexAlis": "1", "forexSatis": "1"},
        ])
        self.assertFalse(result["success"])

    def test_invalid_number_returns_error(self):
        result = ds.save_manual_rates("2026-12-25", [
            {"dovizKodu": "USD", "forexSatis": "abc"},
        ])
        self.assertFalse(result["success"])
        self.assertIn("geçersiz", result["error"])

    def test_zero_rate_returns_error(self):
        result = ds.save_manual_rates("2026-12-25", [
            {"dovizKodu": "USD", "forexSatis": "0"},
        ])
        self.assertFalse(result["success"])
        self.assertIn("sıfırdan büyük", result["error"])

    def test_blank_row_is_skipped(self):
        result = ds.save_manual_rates("2026-12-25", [
            {"dovizKodu": "USD", "forexAlis": "", "forexSatis": ""},
        ])
        self.assertFalse(result["success"])


class DovizKurEkranSozlesmesiTests(unittest.TestCase):
    """Doviz Kurlari ekrani sablon/rota sozlesmesi."""

    @classmethod
    def setUpClass(cls):
        cls.template = Path("cari/templates/cari/doviz_kurlari.html").read_text(encoding="utf-8")
        cls.css = Path("static/css/carikur.css").read_text(encoding="utf-8")

    def test_template_markers(self):
        for marker in (
            "TCMB'den Çek",
            "Kurları Kaydet",
            'name="_csrf_token"',
            'name="tarih"',
            "forexSatis_{{ row.dovizKodu }}",
            "kur-table",
        ):
            self.assertIn(marker, self.template, marker)

    def test_css_markers(self):
        for marker in (".kur-toolbar", ".kur-table", ".kur-input", ".kur-source--manuel"):
            self.assertIn(marker, self.css, marker)

    def test_entry_screens_link_to_rate_board(self):
        tekli = Path("cari/templates/cari/hareketler_tekli.html").read_text(encoding="utf-8")
        liste = Path("cari/templates/cari/hareketler.html").read_text(encoding="utf-8")
        self.assertIn("url_for('cari.doviz_kurlari_page')", tekli)
        self.assertIn("url_for('cari.doviz_kurlari_page')", liste)

    def test_page_requires_login(self):
        from app import app

        app.config.update(TESTING=True)
        with app.test_client() as client:
            response = client.get("/cari/doviz-kurlari", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth/login", response.headers["Location"])

    def test_modal_css_beats_base_rules(self):
        """Temel .content .modal-content / input kurallarini ezmek icin
        modal stilleri #rateBoardModal ozgullugu ile yazilmalidir."""
        css = Path("static/css/carikur.css").read_text(encoding="utf-8")
        self.assertIn("#rateBoardModal .rate-board-content", css)
        self.assertIn("width: min(960px, calc(100vw - 1.5rem));", css)
        self.assertIn("#rateBoardModal .rate-board-input {", css)
        self.assertIn("#rateBoardModal .modal-footer {", css)

    def test_rate_board_modal_partial_markup(self):
        partial = Path("cari/templates/cari/_doviz_kur_modal.html").read_text(encoding="utf-8")
        for marker in (
            "rateBoardModal",
            "rateBoardDate",
            "rateBoardSync",
            "rateBoardSave",
            "data-close-rate-board",
            'data-rate-code="{{ code }}"',
            "data-rate-field=\"forexSatis\"",
        ):
            self.assertIn(marker, partial, marker)

    def test_entry_screens_open_modal_in_same_page(self):
        tekli = Path("cari/templates/cari/hareketler_tekli.html").read_text(encoding="utf-8")
        liste = Path("cari/templates/cari/hareketler.html").read_text(encoding="utf-8")
        for template in (tekli, liste):
            self.assertIn("data-rate-board-open", template)
            self.assertIn("_doviz_kur_modal.html", template)
            self.assertIn("data-rate-save-url", template)
            self.assertIn("carikur.css", template)
        self.assertNotIn('target="_blank"', tekli)

    def test_js_modal_contract(self):
        js = Path("static/js/cari-hareketler.js").read_text(encoding="utf-8")
        for marker in (
            "function initRateBoardModal",
            "data-rate-board-open",
            "rateBoardModal",
            "/cari/doviz/api/kaydet",
            "initRateBoardModal(root, {});",
        ):
            self.assertIn(marker, js, marker)

    def test_rate_save_api_requires_login(self):
        from app import app

        app.config.update(TESTING=True)
        with app.test_client() as client:
            with client.session_transaction() as session:
                session["_csrf_token"] = "test-csrf"
            response = client.post(
                "/cari/doviz/api/kaydet",
                json={"tarih": "2026-12-25", "rows": [{"dovizKodu": "USD", "forexSatis": "50"}]},
                headers={"X-CSRF-Token": "test-csrf"},
                follow_redirects=False,
            )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth/login", response.headers["Location"])


if __name__ == "__main__":
    unittest.main()
