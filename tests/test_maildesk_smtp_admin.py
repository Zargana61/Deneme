import os
import pathlib
import unittest
from unittest.mock import patch

from cryptography.fernet import Fernet

import app as app_module
from adminpanel.services import mail_config_service
from maildesk.email_provider import SmtpMailProvider


PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]


class FakeSMTP:
    instances = []

    def __init__(self, host, port, timeout=20, context=None):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.context = context
        self.did_starttls = False
        self.did_login = False
        self.sent = None
        FakeSMTP.instances.append(self)

    def ehlo(self):
        return None

    def starttls(self):
        self.did_starttls = True

    def login(self, username, password):
        self.did_login = True

    def send_message(self, message):
        self.sent = message

    def quit(self):
        return None

    def close(self):
        return None


class MaildeskSmtpProviderTests(unittest.TestCase):
    def setUp(self):
        FakeSMTP.instances.clear()

    @patch("maildesk.email_provider.smtplib.SMTP", FakeSMTP)
    def test_starttls_connection_uses_login_and_does_not_send(self):
        provider = SmtpMailProvider({
            "host": "smtp.example.com",
            "port": 587,
            "securityMode": "STARTTLS",
            "username": "sender@example.com",
            "password": "secret",
            "senderAddress": "sender@example.com",
        })
        result = provider.test_connection()
        self.assertTrue(result["success"])
        self.assertTrue(FakeSMTP.instances[0].did_starttls)
        self.assertTrue(FakeSMTP.instances[0].did_login)
        self.assertIsNone(FakeSMTP.instances[0].sent)

    def test_invalid_host_and_missing_secret_are_rejected(self):
        with self.assertRaises(Exception):
            SmtpMailProvider({
                "host": "https://127.0.0.1",
                "port": 587,
                "securityMode": "STARTTLS",
                "senderAddress": "sender@example.com",
            })
        provider = SmtpMailProvider({
            "host": "smtp.example.com",
            "port": 587,
            "securityMode": "STARTTLS",
            "username": "sender@example.com",
            "password": "",
            "senderAddress": "sender@example.com",
        })
        with self.assertRaises(Exception):
            provider.test_connection()


class MaildeskSmtpSecretTests(unittest.TestCase):
    def test_public_config_never_exposes_password(self):
        row = {
            "mailConfigID": 4,
            "providerCode": "SMTP",
            "profilAdi": "Test",
            "host": "smtp.example.com",
            "port": 587,
            "securityMode": "STARTTLS",
            "username": "sender@example.com",
            "senderAddress": "sender@example.com",
            "senderName": "Parazit ERP",
            "replyTo": None,
            "encryptedSecret": "ciphertext",
            "secretVersion": 1,
            "aktifMi": 1,
            "sonTestDurumu": "SUCCESS",
            "sonTestTarihi": None,
            "sonTestMesaji": None,
        }
        with patch.object(mail_config_service, "get_active_row", return_value=row):
            public = mail_config_service.get_public_config()
        self.assertNotIn("password", public)
        self.assertTrue(public["hasSecret"])

    def test_secret_encrypts_and_decrypts_with_external_key(self):
        key = Fernet.generate_key().decode("ascii")
        with patch.dict(os.environ, {"MAIL_SMTP_ENCRYPTION_KEY": key}, clear=False):
            encrypted = mail_config_service._encrypt_secret("very-secret")
            self.assertNotEqual(encrypted, "very-secret")
            self.assertEqual(mail_config_service._decrypt_secret(encrypted), "very-secret")


class MaildeskSmtpMigrationContractTests(unittest.TestCase):
    def test_migrations_are_idempotent_and_use_database(self):
        config_sql = (PROJECT_ROOT / "migrations" / "007_maildesk_smtp_config.sql").read_text(encoding="utf-8")
        outbox_sql = (PROJECT_ROOT / "migrations" / "008_maildesk_outbox_hardening.sql").read_text(encoding="utf-8")
        self.assertIn("USE parazit_erp;", config_sql)
        self.assertIn("CREATE TABLE IF NOT EXISTS Tbl_900_MailProviderConfig", config_sql)
        self.assertIn("encryptedSecret", config_sql)
        self.assertIn("USE parazit_erp;", outbox_sql)
        for marker in ("claimToken", "claimBaslangicTarihi", "nextAttemptAt", "ix_mail_outbox_claim"):
            self.assertIn(marker, outbox_sql)

    def test_outbox_service_has_lease_and_backoff_contract(self):
        source = (PROJECT_ROOT / "maildesk" / "services.py").read_text(encoding="utf-8")
        for marker in ("def _claim_maildesk_message", "claimToken", "PROCESSING", "_retry_delay_seconds", "nextAttemptAt", "body_html"):
            self.assertIn(marker, source)


class MaildeskSmtpAdminRouteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = app_module.create_app()
        cls.application.config.update(TESTING=True, SECRET_KEY="smtp-admin-test-secret")

    @staticmethod
    def login(client, username="admin"):
        with client.session_transaction() as current:
            current.clear()
            current.update({
                "user_id": 1,
                "kullanici_adi": username,
                "YetkiKodu": "ADMIN",
                "_csrf_token": "smtp-test-token",
            })

    def test_smtp_mutations_require_csrf_and_admin_identity(self):
        with patch.object(app_module, "get_db_connection", return_value=None):
            with self.application.test_client() as client:
                self.login(client)
                no_csrf = client.post("/admin/api/mail/config", json={})
                self.assertEqual(no_csrf.status_code, 400)
                self.assertIn("Güvenlik doğrulaması", no_csrf.get_json()["message"])

                with client.session_transaction() as current:
                    current["_csrf_token"] = "smtp-test-token"
                not_admin = client.post(
                    "/admin/api/mail/config",
                    headers={"X-CSRF-Token": "smtp-test-token"},
                    json={},
                )
                self.assertEqual(not_admin.status_code, 400)

    def test_public_config_endpoint_does_not_return_password(self):
        with patch.object(app_module, "get_db_connection", return_value=None), patch(
            "adminpanel.routes.get_public_config",
            return_value={"success": True, "host": "smtp.example.com", "hasSecret": True},
        ):
            with self.application.test_client() as client:
                self.login(client)
                response = client.get("/admin/api/mail/config")
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("password", response.get_json())

    def test_system_config_renders_smtp_controls(self):
        with patch.object(app_module, "get_db_connection", return_value=None), patch(
            "adminpanel.routes.get_public_config",
            return_value={"host": "smtp.example.com", "port": 587, "securityMode": "STARTTLS", "active": True, "hasSecret": True, "source": "DB"},
        ):
            with self.application.test_client() as client:
                self.login(client)
                response = client.get("/admin/system-config")
                self.assertEqual(response.status_code, 200)
                html = response.get_data(as_text=True)
                self.assertIn("SMTP Ayarları", html)
                self.assertIn("smtp-test-address", html)
                self.assertIn("adminCsrfToken", html)
                self.assertNotRegex(html, r'id="smtp-password"[^>]*value=')


if __name__ == "__main__":
    unittest.main()
