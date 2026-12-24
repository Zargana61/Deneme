import io
import unittest
from unittest.mock import Mock, patch

import app as app_module
from ai_assistant.db_helper import ChatDB


class SecurityHardeningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = app_module.create_app()
        cls.application.config.update(TESTING=True, SECRET_KEY="security-test-secret")

    @staticmethod
    def set_session(client, username="admin", role="ADMIN"):
        with client.session_transaction() as current:
            current.clear()
            current.update({
                "user_id": 1,
                "kullanici_adi": username,
                "YetkiKodu": role,
                "adsoyad": username,
            })

    @staticmethod
    def csrf(client):
        with client.session_transaction() as current:
            current["_csrf_token"] = "security-test-csrf"
        return "security-test-csrf"

    def test_ai_mutation_without_csrf_is_rejected(self):
        with patch.object(app_module, "get_db_connection", return_value=None):
            with self.application.test_client() as client:
                self.set_session(client)
                response = client.post("/ai/session/new", json={})
                self.assertEqual(response.status_code, 400)
                self.assertFalse(response.get_json().get("success", True))

    def test_ai_upload_rejects_files_over_five_mb(self):
        with patch.object(app_module, "get_db_connection", return_value=None):
            with self.application.test_client() as client:
                self.set_session(client)
                token = self.csrf(client)
                response = client.post(
                    "/ai/upload",
                    headers={"X-CSRF-Token": token},
                    data={"file": (io.BytesIO(b"x" * (5 * 1024 * 1024 + 1)), "large.txt")},
                    content_type="multipart/form-data",
                )
                self.assertEqual(response.status_code, 413)

    def test_fatura_form_mutation_without_csrf_is_rejected(self):
        with patch.object(app_module, "get_db_connection", return_value=None):
            with self.application.test_client() as client:
                self.set_session(client)
                response = client.post("/fatura/yeni", data={})
                self.assertEqual(response.status_code, 303)
                self.assertTrue(response.headers["Location"].endswith("/dashboard"))

    def test_user_permissions_page_renders_live_template_for_sa(self):
        users = [{"User_Id": 2, "AdSoyad": "Mehmet Test", "KullaniciAdi": "mehmet", "YetkiKodu": "USER"}]
        with patch("adminpanel.routes.get_users_with_departments", return_value=users), patch("services.permission_service.get_db_connection", return_value=None):
            with self.application.test_client() as client:
                self.set_session(client, username="sa", role="SA")
                response = client.get("/admin/user-permissions?user_id=2")
                self.assertEqual(response.status_code, 200)
                self.assertIn("İşlem Yetkisi Atama", response.get_data(as_text=True))

    def test_user_permissions_page_is_available_to_admin(self):
        with self.application.test_client() as client:
            self.set_session(client, username="admin", role="ADMIN")
            response = client.get("/admin/user-permissions")
            self.assertEqual(response.status_code, 200)
            self.assertIn("İşlem Yetkisi Atama", response.get_data(as_text=True))

    def test_user_permissions_page_is_not_available_to_regular_user(self):
        with self.application.test_client() as client:
            self.set_session(client, username="mehmet", role="USER")
            response = client.get("/admin/user-permissions")
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.headers["Location"].endswith("/dashboard"))

    def test_route_denies_user_without_explicit_module_permission(self):
        with patch.object(app_module, "get_sidebar_menu", return_value=[]), patch("shared.helpers.has_permission", return_value=False):
            with self.application.test_client() as client:
                self.set_session(client, username="mehmet", role="USER")
                response = client.get("/cari/")
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.headers["Location"].endswith("/dashboard"))

    def test_route_allows_only_assigned_create_permission(self):
        def allow_create(user_id, module, action, roles, fallback):
            return module == "CARI" and action == "EKLE"

        with patch.object(app_module, "get_sidebar_menu", return_value=[]), patch("shared.helpers.has_permission", side_effect=allow_create), patch("cari.routes.create_cari_kart", return_value={"success": True, "id": 5}):
            with self.application.test_client() as client:
                self.set_session(client, username="mehmet", role="USER")
                token = self.csrf(client)
                response = client.post("/cari/api/add", headers={"X-CSRF-Token": token}, json={"firmaAdi": "Deneme"})
                self.assertEqual(response.status_code, 201)

    def test_explicit_permission_overrides_legacy_role_fallback(self):
        from services.cache_service import cache
        from services.permission_service import has_permission
        cache.store.clear()
        fake_conn = Mock()
        fake_conn.cursor.return_value.fetchone.return_value = {"Guncelle": 0}
        with patch("services.permission_service.get_db_connection", return_value=fake_conn):
            self.assertFalse(has_permission(7, "CARI", "GUNCELLE", ("mehmet", "USER"), ("USER",)))
        cache.store.clear()

    def test_permission_upsert_forces_view_when_write_is_selected(self):
        from services.permission_service import update_user_permission
        fake_conn = Mock()
        fake_cursor = fake_conn.cursor.return_value
        with patch("services.permission_service.get_db_connection", return_value=fake_conn):
            result = update_user_permission(7, "CARI", {"GORUNTULE": 0, "EKLE": 1}, 1)
        self.assertTrue(result["success"])
        self.assertEqual(result["permissions"]["Goruntule"], 1)
        fake_conn.commit.assert_called_once()
        params = fake_cursor.execute.call_args[0][1]
        self.assertEqual(params[0:3], (7, "CARI", 1))

    def test_chatdb_rejects_message_for_foreign_session(self):
        fake_conn = unittest.mock.Mock()
        fake_cursor = fake_conn.cursor.return_value
        fake_cursor.fetchone.return_value = (99,)
        with patch("ai_assistant.db_helper.get_db_connection", return_value=fake_conn):
            self.assertFalse(ChatDB.save_message(4, 1, "user", "yetkisiz"))
            fake_conn.commit.assert_not_called()

    def test_chatdb_title_update_rejects_foreign_session(self):
        fake_conn = unittest.mock.Mock()
        fake_cursor = fake_conn.cursor.return_value
        fake_cursor.fetchone.return_value = (99,)
        with patch("ai_assistant.db_helper.get_db_connection", return_value=fake_conn):
            result = ChatDB.update_session_title(4, 1, "Yetkisiz başlık")
            self.assertFalse(result["success"])
            self.assertEqual(result["status"], 403)
            fake_conn.commit.assert_not_called()

    def test_ai_template_escapes_session_username_and_injects_csrf(self):
        with patch.object(app_module, "get_db_connection", return_value=None), patch.object(app_module, "get_sidebar_menu", return_value=[]), patch("ai_assistant.routes.ChatDB.get_current_session_id", return_value=42):
            with self.application.test_client() as client:
                self.set_session(client, username='x</script><script>alert(1)</script>', role='USER')
                response = client.get('/ai/')
                self.assertEqual(response.status_code, 200)
                body = response.get_data(as_text=True)
                self.assertIn('const csrfToken =', body)
                self.assertNotIn('<script>alert(1)</script>', body)

    def test_security_headers_are_present(self):
        with patch.object(app_module, "get_db_connection", return_value=None):
            with self.application.test_client() as client:
                response = client.get("/auth/login")
                self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
                self.assertEqual(response.headers.get("X-Frame-Options"), "SAMEORIGIN")
                self.assertEqual(response.headers.get("Referrer-Policy"), "strict-origin-when-cross-origin")


if __name__ == "__main__":
    unittest.main()
