import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import app as app_module
from adminpanel.services.backup_service import BackupError, create_backup, get_backup_path
from cari.services import LOOKUP_DEFINITIONS, _lookup_payload


class AdminPanelFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = app_module.create_app()
        cls.application.config.update(TESTING=True, SECRET_KEY="admin-feature-test-secret")

    @staticmethod
    def set_admin_session(client):
        with client.session_transaction() as current:
            current.clear()
            current.update({
                "user_id": 1,
                "kullanici_adi": "admin",
                "YetkiKodu": "ADMIN",
                "adsoyad": "Sistem Yöneticisi",
                "_csrf_token": "admin-feature-csrf",
            })

    def test_definitions_include_departments_and_document_types(self):
        self.assertIn("departmanlar", LOOKUP_DEFINITIONS)
        self.assertIn("belge_tipleri", LOOKUP_DEFINITIONS)
        self.assertEqual(LOOKUP_DEFINITIONS["belge_tipleri"]["table"], "Tbl_302_CariBelgeTipi")
        payload = _lookup_payload(LOOKUP_DEFINITIONS["belge_tipleri"], {"siraNo": "55", "aktifMi": "1"})
        self.assertEqual(payload["siraNo"], 55)
        self.assertEqual(payload["aktifMi"], 1)

    def test_backup_path_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"PARAZIT_BACKUP_DIR": directory}, clear=False):
            with self.assertRaises(BackupError):
                get_backup_path("../outside.sql")

    def test_backup_creation_uses_mysqldump_without_logging_password(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"PARAZIT_BACKUP_DIR": directory}, clear=False), patch(
            "adminpanel.services.backup_service.DB_CONFIG",
            {"host": "127.0.0.1", "user": "erp", "password": "secret-value", "database": "parazit_erp"},
        ), patch("adminpanel.services.backup_service.subprocess.run") as run:
            def write_dump(command, stdout, stderr, env, timeout, check):
                stdout.write(b"-- MariaDB dump\n")
                return SimpleNamespace(returncode=0, stderr=b"")

            run.side_effect = write_dump
            backup = create_backup()
            self.assertTrue(backup["name"].endswith(".sql"))
            self.assertEqual(Path(directory, backup["name"]).read_bytes(), b"-- MariaDB dump\n")
            command = run.call_args.args[0]
            self.assertNotIn("secret-value", command)
            self.assertEqual(run.call_args.kwargs["env"]["MYSQL_PWD"], "secret-value")

    def test_admin_definitions_and_data_audit_routes_are_registered(self):
        with self.application.test_client() as client:
            self.set_admin_session(client)
            with patch("adminpanel.routes.get_db_connection", return_value=None):
                definitions_response = client.get("/admin/definitions")
                audit_response = client.get("/admin/data-audit")
            self.assertEqual(definitions_response.status_code, 200)
            self.assertIn("Merkezi Tanımlar", definitions_response.get_data(as_text=True))
            self.assertEqual(audit_response.status_code, 200)
            self.assertIn("Veri Değişiklik Geçmişi", audit_response.get_data(as_text=True))

    def test_users_template_has_non_wrapping_action_toolbar(self):
        template = Path("adminpanel/templates/adminpanel/users_management_pro.html").read_text(encoding="utf-8")
        css = Path("static/css/admin-panel-pro.css").read_text(encoding="utf-8")
        self.assertIn("class=\"action-toolbar\"", template)
        self.assertIn("flex-wrap: nowrap", css)
        self.assertIn("table-container--scroll", template)

    def test_admin_layout_keeps_operations_out_of_admin_navigation(self):
        template = Path("templates/adminpanel/layout_admin_pro.html").read_text(encoding="utf-8")
        self.assertNotIn("Stok Yönetimi", template)
        self.assertNotIn("Cari Yönetimi", template)
        self.assertIn("ERP Panel", template)
        self.assertNotIn("ERP Modüllerine Dön", template)
        self.assertIn("url_for('dashboard.dashboard')", template)
        self.assertIn("url_for('admin.admin_dashboard')", template)
        self.assertIn("url_for('admin.admin_roles')", template)
        self.assertIn("<span>Rol Yönetimi</span>", template)
        self.assertIn("{% if is_sa_user() %}", template)

    def test_sidebar_typography_matches_sa_menu_standard(self):
        sa_layout = Path("templates/sa/layout.html").read_text(encoding="utf-8")
        admin_css = Path("static/css/admin-panel-pro.css").read_text(encoding="utf-8")
        erp_css = Path("static/css/dashboard.css").read_text(encoding="utf-8")

        self.assertRegex(sa_layout, r"\.sa-nav a \{[^}]*font-size:\s*13px;[^}]*font-weight:\s*600;")
        self.assertRegex(admin_css, r"\.nav-link \{[^}]*font-size:\s*13px;[^}]*font-weight:\s*600;")
        self.assertRegex(admin_css, r"\.nav-link span \{[^}]*font-size:\s*inherit;[^}]*font-weight:\s*inherit;")
        self.assertRegex(erp_css, r"\.sidebar-menu a \{[^}]*font-size:\s*13px;[^}]*font-weight:\s*600;")
        self.assertRegex(erp_css, r"\.sidebar-menu a span \{[^}]*font-size:\s*inherit;[^}]*font-weight:\s*inherit;")
        self.assertRegex(erp_css, r"\.sidebar-menu \.submenu a \{[^}]*font-size:\s*13px;[^}]*font-weight:\s*600;")

    def test_admin_can_reach_erp_dashboard_explicitly(self):
        with self.application.test_client() as client:
            self.set_admin_session(client)
            with patch("dashboard.routes.render_template", return_value="ERP DASHBOARD"):
                response = client.get("/dashboard")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_data(as_text=True), "ERP DASHBOARD")


if __name__ == "__main__":
    unittest.main()
