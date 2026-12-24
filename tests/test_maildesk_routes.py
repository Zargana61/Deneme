from pathlib import Path
from unittest.mock import patch
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402
from maildesk.services import _validate_recipient  # noqa: E402


class MailDeskRouteTests(unittest.TestCase):
    def _login(self, client):
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["kullanici_adi"] = "admin"
            session["YetkiKodu"] = "ADMIN"

    def test_maildesk_blueprint_routes_are_registered(self):
        endpoints = {rule.endpoint for rule in app.url_map.iter_rules()}
        self.assertIn("maildesk.index", endpoints)
        self.assertIn("maildesk.api_create_message", endpoints)
        self.assertIn("maildesk.api_send_message", endpoints)

    def test_maildesk_mutation_requires_csrf(self):
        with app.test_client() as client:
            self._login(client)
            response = client.post("/maildesk/api/messages", json={"konu": "Test"})
            self.assertEqual(response.status_code, 400)
            self.assertIn("Güvenlik doğrulaması", response.get_json()["message"])

    def test_recipient_validation_requires_email_and_known_type(self):
        recipient, error = _validate_recipient({"address": "not-an-email", "type": "TO"})
        self.assertIsNone(recipient)
        self.assertIn("Geçersiz e-posta", error)
        recipient, error = _validate_recipient({"address": "a@example.com", "type": "SIDE"})
        self.assertIsNone(recipient)
        self.assertIn("TO, CC veya BCC", error)
        recipient, error = _validate_recipient({"address": "a@example.com", "type": "CC"})
        self.assertIsNone(error)
        self.assertEqual(recipient["type"], "CC")

    def test_maildesk_template_can_open_without_database(self):
        with patch("maildesk.routes.get_maildesk_caris", return_value={"success": True, "caris": []}), \
             patch("maildesk.routes.get_maildesk_contacts", return_value={"success": True, "contacts": []}), \
             patch("maildesk.routes.get_maildesk_message_list", return_value={"success": True, "messages": [], "folder": "SENT"}), \
             patch("maildesk.routes.get_maildesk_counts", return_value={"success": True, "counts": {}}):
            with app.test_client() as client:
                self._login(client)
                response = client.get("/maildesk/")
                self.assertEqual(response.status_code, 200)
                self.assertIn("Parazit Mail Desk", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
