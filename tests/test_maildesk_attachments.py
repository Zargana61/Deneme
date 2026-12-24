import io
import os
import tempfile
import unittest
from unittest.mock import patch

from werkzeug.datastructures import FileStorage

from maildesk.attachments import persist_upload, validate_upload


class MailDeskAttachmentTests(unittest.TestCase):
    def _file(self, name, content):
        return FileStorage(stream=io.BytesIO(content), filename=name, content_type="application/octet-stream")

    def test_pdf_requires_real_pdf_signature_and_persists_outside_webroot(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"PARAZIT_MAIL_STORAGE": directory}):
            result = persist_upload(self._file("ekstre.pdf", b"%PDF-1.7\nbody"))
            self.assertTrue(result["success"])
            self.assertTrue(result["storage_key"].startswith("maildesk/"))
            self.assertTrue(result["target"].exists())

    def test_extension_and_signature_mismatch_is_rejected(self):
        result, error = validate_upload(self._file("ekstre.pdf", b"not a pdf"))
        self.assertIsNone(result)
        self.assertIn("imzası", error)
        result = persist_upload(self._file("script.exe", b"MZ"))
        self.assertFalse(result["success"])
        self.assertIn("izin verilmiyor", result["error"])

    def test_attachment_size_limit_is_enforced(self):
        with patch("maildesk.attachments.MAX_ATTACHMENT_BYTES", 3):
            result = persist_upload(self._file("note.txt", b"1234"))
        self.assertFalse(result["success"])
        self.assertIn("15 MB", result["error"])


if __name__ == "__main__":
    unittest.main()
