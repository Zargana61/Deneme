import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app import app


class ModuleNavigationTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
        self.client = app.test_client()

    def _login_as(self, role):
        with self.client.session_transaction() as session:
            session["user_id"] = 1
            session["kullanici_adi"] = "test_user"
            session["YetkiKodu"] = role

    def test_user_without_assigned_module_permission_cannot_open_cari(self):
        self._login_as("USER")
        with patch("shared.helpers.has_permission", return_value=False):
            response = self.client.get("/cari/", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/dashboard"))

    def test_user_without_assigned_module_permission_cannot_open_stok(self):
        self._login_as("USER")
        with patch("shared.helpers.has_permission", return_value=False):
            response = self.client.get("/stok/", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/dashboard"))

    def test_module_paths_without_trailing_slash_redirect_to_canonical_paths(self):
        self._login_as("USER")
        cari_response = self.client.get("/cari", follow_redirects=False)
        stok_response = self.client.get("/stok", follow_redirects=False)
        self.assertEqual(cari_response.status_code, 308)
        self.assertEqual(cari_response.headers["Location"], "http://localhost/cari/")
        self.assertEqual(stok_response.status_code, 308)
        self.assertEqual(stok_response.headers["Location"], "http://localhost/stok/")

    def test_anonymous_user_is_still_redirected_to_login(self):
        response = self.client.get("/cari/", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/auth/login")


if __name__ == "__main__":
    unittest.main()
