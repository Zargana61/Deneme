from unittest.mock import Mock, patch

import app as app_module
from werkzeug.security import generate_password_hash


class TestSaAdminSecurity:
    @staticmethod
    def set_session(client, username, role, user_id=1, csrf=None):
        with client.session_transaction() as current:
            current.clear()
            current.update({
                "user_id": user_id,
                "kullanici_adi": username,
                "YetkiKodu": role,
                "adsoyad": username,
            })
            if csrf:
                current["_csrf_token"] = csrf

    @staticmethod
    def csrf(client):
        with client.session_transaction() as current:
            current["_csrf_token"] = "sa-test-csrf"
        return "sa-test-csrf"

    def test_sa_login_destination_is_separate_panel(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        with application.test_client() as client:
            self.set_session(client, "sistem", "SA")
            response = client.get("/")
            assert response.status_code == 302
            assert response.headers["Location"].endswith("/sa/")

    def test_sa_panel_renders_for_sa_only(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        with patch("sa.routes.get_db_connection", return_value=None), patch("services.critical_audit_service.get_db_connection", return_value=None):
            with application.test_client() as client:
                self.set_session(client, "sistem", "SA")
                response = client.get("/sa/")
                assert response.status_code == 200
                assert "Sistem Yöneticisi Dashboard" in response.get_data(as_text=True)

    def test_admin_cannot_open_sa_panel(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        with application.test_client() as client:
            self.set_session(client, "admin", "ADMIN")
            response = client.get("/sa/")
            assert response.status_code == 302
            assert response.headers["Location"].endswith("/admin/")

    def test_admin_and_sa_can_open_role_management_page(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        with patch("adminpanel.services.role_service.get_db_connection", return_value=None):
            with application.test_client() as client:
                self.set_session(client, "admin", "ADMIN")
                admin_response = client.get("/admin/roles")
                assert admin_response.status_code == 200
                assert "Rol Yönetimi" in admin_response.get_data(as_text=True)
                assert "Yeni Rol Ekle" in admin_response.get_data(as_text=True)

                self.set_session(client, "sa", "SA")
                sa_response = client.get("/admin/roles")
                assert sa_response.status_code == 200
                assert "Rol Yönetimi" in sa_response.get_data(as_text=True)
                assert "salt-okunurdur" in sa_response.get_data(as_text=True)
                assert "Yeni Rol Ekle" not in sa_response.get_data(as_text=True)

    def test_sa_cannot_change_roles(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        with application.test_client() as client:
            self.set_session(client, "sa", "SA")
            token = self.csrf(client)
            response = client.post(
                "/admin/api/roles/assign",
                headers={"X-CSRF-Token": token},
                json={"user_ids": [4], "role_code": "MANAGER"},
            )
            assert response.status_code == 403
            assert response.get_json()["success"] is False

    def test_admin_can_open_user_permission_matrix(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        with application.test_client() as client:
            self.set_session(client, "admin", "ADMIN")
            response = client.get("/admin/user-permissions")
            assert response.status_code == 200

    def test_admin_can_create_operational_role(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        token = "admin-role-csrf"
        with patch.object(app_module, "get_db_connection", return_value=None), \
             patch.object(app_module, "get_sidebar_menu", return_value=[]), \
             patch("adminpanel.routes.start_critical_action", return_value=11), \
             patch("adminpanel.routes.finish_critical_action"), \
             patch("adminpanel.services.role_service.role_service.create_role", return_value=True):
            with application.test_client() as client:
                self.set_session(client, "admin", "ADMIN", csrf=token)
                response = client.post(
                    "/admin/api/roles/create",
                    headers={"X-CSRF-Token": token},
                    json={"role_code": "PLANLAMA_YONETICI"},
                )
                assert response.status_code == 200
                assert response.get_json()["success"] is True

    def test_sa_cannot_write_to_erp(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        token = "sa-erp-csrf"
        with patch.object(app_module, "get_db_connection", return_value=None), patch.object(app_module, "get_sidebar_menu", return_value=[]):
            with application.test_client() as client:
                self.set_session(client, "sa", "SA", csrf=token)
                response = client.post(
                    "/cari/api/add",
                    headers={"X-CSRF-Token": token},
                    json={"firmaAdi": "Salt okunur test"},
                )
                assert response.status_code == 403
                assert response.get_json()["success"] is False

    def test_admin_self_password_change_requires_current_password_and_does_not_log_secret(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        token = "admin-password-csrf"
        current_password = "Current-Admin-Password-123!"
        new_password = "New-Admin-Password-456!"
        fake_conn = Mock()
        fake_cursor = Mock()
        fake_cursor.fetchone.return_value = {
            "Sifre": generate_password_hash(current_password),
            "KullaniciAdi": "admin",
            "YetkiKodu": "ADMIN",
        }
        fake_conn.cursor.return_value = fake_cursor
        with patch.object(app_module, "get_db_connection", return_value=None), \
             patch.object(app_module, "get_sidebar_menu", return_value=[]), \
             patch("adminpanel.routes.get_db_connection", return_value=fake_conn), \
             patch("adminpanel.routes._safe_admin_audit") as audit:
            with application.test_client() as client:
                self.set_session(client, "admin", "ADMIN", csrf=token)
                response = client.post(
                    "/admin/api/account/change-password",
                    headers={"X-CSRF-Token": token},
                    json={"current_password": current_password, "new_password": new_password, "confirm_password": new_password},
                )
                assert response.status_code == 200
                assert response.get_json()["success"] is True
                assert new_password not in str(audit.call_args)
                assert new_password not in response.get_data(as_text=True)
                fake_conn.commit.assert_called_once()

    def test_admin_self_password_change_rejects_wrong_current_password_and_csrf(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        current_password = "Current-Admin-Password-123!"
        fake_conn = Mock()
        fake_cursor = Mock()
        fake_cursor.fetchone.return_value = {
            "Sifre": generate_password_hash(current_password),
            "KullaniciAdi": "admin",
            "YetkiKodu": "ADMIN",
        }
        fake_conn.cursor.return_value = fake_cursor
        with patch.object(app_module, "get_db_connection", return_value=None), patch.object(app_module, "get_sidebar_menu", return_value=[]), patch("adminpanel.routes.get_db_connection", return_value=fake_conn):
            with application.test_client() as client:
                self.set_session(client, "admin", "ADMIN")
                csrf_response = client.post(
                    "/admin/api/account/change-password",
                    json={"current_password": current_password, "new_password": "New-Admin-Password-456!", "confirm_password": "New-Admin-Password-456!"},
                )
                assert csrf_response.status_code == 400

                self.set_session(client, "admin", "ADMIN", csrf="admin-password-csrf")
                wrong_response = client.post(
                    "/admin/api/account/change-password",
                    headers={"X-CSRF-Token": "admin-password-csrf"},
                    json={"current_password": "wrong-current-password", "new_password": "New-Admin-Password-456!", "confirm_password": "New-Admin-Password-456!"},
                )
                assert wrong_response.status_code == 400
                assert fake_conn.commit.call_count == 0

    def test_admin_system_account_is_not_editable_through_generic_user_update(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        token = "admin-update-csrf"
        fake_conn = Mock()
        fake_cursor = Mock()
        fake_cursor.fetchone.return_value = {
            "User_Id": 1,
            "KullaniciAdi": "admin",
            "YetkiKodu": "ADMIN",
            "Aktifmi": 1,
        }
        fake_conn.cursor.return_value = fake_cursor
        with patch.object(app_module, "get_db_connection", return_value=None), patch.object(app_module, "get_sidebar_menu", return_value=[]), patch("adminpanel.routes.get_db_connection", return_value=fake_conn):
            with application.test_client() as client:
                self.set_session(client, "admin", "ADMIN", csrf=token)
                response = client.post(
                    "/admin/api/users/update",
                    headers={"X-CSRF-Token": token},
                    json={"user_id": 1, "adsoyad": "Admin", "kullanici_adi": "admin", "yetki_kodu": "ADMIN"},
                )
                assert response.status_code == 403
                assert fake_conn.commit.call_count == 0

    def test_sa_system_account_is_not_editable_through_generic_user_update(self):
        application = app_module.create_app()
        application.config.update(TESTING=True, SECRET_KEY="sa-test-secret")
        token = "sa-update-csrf"
        fake_conn = Mock()
        fake_cursor = Mock()
        fake_cursor.fetchone.return_value = {
            "User_Id": 8,
            "KullaniciAdi": "sa",
            "YetkiKodu": "SA",
            "Aktifmi": 1,
        }
        fake_conn.cursor.return_value = fake_cursor
        with patch.object(app_module, "get_db_connection", return_value=None), patch.object(app_module, "get_sidebar_menu", return_value=[]), patch("adminpanel.routes.get_db_connection", return_value=fake_conn):
            with application.test_client() as client:
                self.set_session(client, "admin", "ADMIN", csrf=token)
                response = client.post(
                    "/admin/api/users/update",
                    headers={"X-CSRF-Token": token},
                    json={"user_id": 8, "adsoyad": "SA", "kullanici_adi": "sa", "yetki_kodu": "SA"},
                )
                assert response.status_code == 403
                assert fake_conn.commit.call_count == 0

    def test_sa_read_only_helpers_do_not_grant_write_permission(self):
        from services.permission_service import has_permission

        assert has_permission(1, "CARI", "GORUNTULE", ("sa", "SA"), ()) is True
        assert has_permission(1, "CARI", "EKLE", ("sa", "SA"), ()) is False
        assert has_permission(1, "CARI", "SIL", ("sa", "SA"), ()) is False
        assert has_permission(1, "CARI", "EKLE", ("admin", "ADMIN"), ()) is True
