from pathlib import Path
from unittest.mock import patch
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402


class HelpCenterTests(unittest.TestCase):
    def _login(self, client, username="user"):
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["kullanici_adi"] = username
            session["YetkiKodu"] = "ADMIN" if username == "admin" else "USER"

    def test_helpcenter_routes_registered(self):
        endpoints = {rule.endpoint for rule in app.url_map.iter_rules()}
        self.assertIn("helpcenter.index", endpoints)
        self.assertIn("helpcenter.article", endpoints)
        self.assertIn("helpcenter.field_help", endpoints)

    def test_helpcenter_requires_login(self):
        with app.test_client() as client:
            response = client.get("/help/")
            self.assertEqual(response.status_code, 302)
            self.assertIn("/auth/login", response.headers["Location"])

    def test_helpcenter_user_sees_user_articles_but_not_admin_articles(self):
        with app.test_client() as client:
            self._login(client)
            response = client.get("/help/")
            self.assertEqual(response.status_code, 200)
            html = response.get_data(as_text=True)
            self.assertIn("Cari Kart nedir?", html)
            self.assertIn("Cari Hareketler nasıl kullanılır?", html)
            self.assertIn("Firma Kontakları ve yetkili kişiler", html)
            self.assertNotIn("Fernet anahtarı ve secret güvenliği", html)

    def test_helpcenter_admin_sees_admin_articles(self):
        with app.test_client() as client:
            self._login(client, "admin")
            response = client.get("/help/")
            self.assertEqual(response.status_code, 200)
            self.assertIn("SMTP Admin kurulumu", response.get_data(as_text=True))

    def test_helpcenter_search_and_article(self):
        with app.test_client() as client:
            self._login(client)
            response = client.get("/help/?q=snapshot")
            self.assertEqual(response.status_code, 200)
            self.assertIn("Vergi alanları ve belge snapshot’ı", response.get_data(as_text=True))
            response = client.get("/help/article/cari-kart")
            self.assertEqual(response.status_code, 200)
            self.assertIn("Bilmeniz gerekenler", response.get_data(as_text=True))
            response = client.get("/help/article/cari-hareketler")
            self.assertEqual(response.status_code, 200)
            article_html = response.get_data(as_text=True)
            self.assertIn("Tekli Giriş", article_html)
            self.assertIn("Toplu Giriş", article_html)
            self.assertIn("TCMB", article_html)
            self.assertIn("Yardım Merkezi’ne dön", article_html)
            self.assertIn("help-breadcrumb", article_html)
            self.assertIn("help-meta-chip", article_html)
            self.assertIn("Başlamadan önce", article_html)
            self.assertIn("Döviz ve TL karşılığı", article_html)
            self.assertIn("help-guide-section", article_html)

    def test_user_cannot_open_admin_article_or_admin_field_help(self):
        with app.test_client() as client:
            self._login(client)
            self.assertEqual(client.get("/help/article/smtp-kurulumu").status_code, 404)
            response = client.get("/help/api/field/maildesk.smtp.password")
            self.assertEqual(response.status_code, 404)

    def test_admin_field_help_returns_safe_content(self):
        with app.test_client() as client:
            self._login(client, "admin")
            response = client.get("/help/api/field/maildesk.smtp.password")
            self.assertEqual(response.status_code, 200)
            payload = response.get_json()
            self.assertTrue(payload["success"])
            self.assertNotIn("password", payload["field"])
            self.assertIn("fernet-secret", payload["field"]["related"])


if __name__ == "__main__":
    unittest.main()
