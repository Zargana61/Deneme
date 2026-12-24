from unittest.mock import patch
import unittest

from maildesk.email_provider import MailProviderError, SmtpMailProvider


class FakeSMTP:
    sent = None

    def __init__(self, host, port, timeout=20):
        self.host = host
        self.port = port
        self.timeout = timeout

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self):
        return None

    def login(self, username, password):
        return None

    def send_message(self, message):
        FakeSMTP.sent = message


class MailDeskEmailProviderTests(unittest.TestCase):
    def test_unconfigured_provider_fails_before_network(self):
        provider = SmtpMailProvider({"MAIL_SMTP_HOST": "", "MAIL_FROM": ""})
        with self.assertRaises(MailProviderError):
            provider.send(subject="Test", body_text="Merhaba", recipients=[{"type": "TO", "address": "a@example.com"}])

    @patch("maildesk.email_provider.smtplib.SMTP", FakeSMTP)
    def test_smtp_provider_builds_message_and_attachment(self):
        provider = SmtpMailProvider({
            "MAIL_SMTP_HOST": "smtp.example.com",
            "MAIL_SMTP_PORT": "587",
            "MAIL_SMTP_USERNAME": "sender@example.com",
            "MAIL_SMTP_PASSWORD": "secret",
            "MAIL_FROM": "sender@example.com",
            "MAIL_SMTP_USE_TLS": "1",
        })
        result = provider.send(
            subject="Ekstre",
            body_text="Merhaba",
            recipients=[{"type": "TO", "address": "a@example.com"}, {"type": "CC", "address": "b@example.com"}],
            attachments=[{"filename": "ekstre.pdf", "mimeType": "application/pdf", "content": b"pdf"}],
        )
        self.assertEqual(result["provider"], "SMTP")
        self.assertEqual(FakeSMTP.sent["To"], "a@example.com")
        self.assertEqual(FakeSMTP.sent["Cc"], "b@example.com")
        self.assertEqual(FakeSMTP.sent.get_content_maintype(), "multipart")


if __name__ == "__main__":
    unittest.main()
