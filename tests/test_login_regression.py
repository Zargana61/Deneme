from unittest.mock import patch
import unittest

import app as app_module


class LoginRegressionTests(unittest.TestCase):
    """Hardening sonrası login session ve dashboard yönlendirmesini korur."""

    @classmethod
    def setUpClass(cls):
        cls.application = app_module.create_app()
        cls.application.config.update(TESTING=True, SECRET_KEY="login-test-secret")

    def test_successful_user_login_sets_session_and_redirects(self):
        fake_user = {
            "User_Id": 7,
            "AdSoyad": "Test Kullanıcı",
            "YetkiKodu": "USER",
            "DepartmanID": 1,
            "KullaniciAdi": "testuser",
        }
        with patch("auth.routes.authenticate_user", return_value=fake_user), patch("auth.routes.log_audit"), patch("auth.routes.is_admin_user", return_value=False):
            with self.application.test_client() as client:
                response = client.post("/auth/login", data={"username": "testuser", "password": "secret"})
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.headers["Location"].endswith("/dashboard"))
                with client.session_transaction() as current:
                    self.assertEqual(current["user_id"], 7)
                    self.assertEqual(current["kullanici_adi"], "testuser")


if __name__ == "__main__":
    unittest.main()
