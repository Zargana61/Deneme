from unittest.mock import patch
import unittest

import app as app_module


class CariSecurityBehaviorTests(unittest.TestCase):
    """Cari mutation endpointlerinin CSRF ve yazma rolü sözleşmesini doğrular."""

    @classmethod
    def setUpClass(cls):
        cls.application = app_module.create_app()
        cls.application.config.update(TESTING=True, SECRET_KEY="test-secret")

    @staticmethod
    def set_session(client, username, role):
        with client.session_transaction() as current:
            current.clear()
            current.update({
                "user_id": 1,
                "kullanici_adi": username,
                "YetkiKodu": role,
                "adsoyad": username,
            })

    def test_mutation_without_csrf_is_rejected(self):
        with patch.object(app_module, "get_db_connection", return_value=None):
            with self.application.test_client() as client:
                self.set_session(client, "admin", "ADMIN")
                response = client.post("/cari/api/toggle-status", json={"cari_id": 1})
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.get_json()["success"])

    def test_user_can_read_but_cannot_write(self):
        with patch.object(app_module, "get_db_connection", return_value=None):
            with self.application.test_client() as client:
                self.set_session(client, "mehmet", "USER")
                with client.session_transaction() as current:
                    current["_csrf_token"] = "test-token"
                response = client.post(
                    "/cari/api/toggle-status",
                    headers={"X-CSRF-Token": "test-token"},
                    json={"cari_id": 1},
                )
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.headers["Location"].endswith("/dashboard"))


if __name__ == "__main__":
    unittest.main()
