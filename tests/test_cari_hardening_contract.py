from pathlib import Path
import unittest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CariHardeningContractTests(unittest.TestCase):
    """Cari güvenlik ve ekran sözleşmesinin temel kaynak kurallarını doğrular."""

    @classmethod
    def setUpClass(cls):
        cls.routes = (PROJECT_ROOT / "cari/routes.py").read_text(encoding="utf-8")
        cls.services = (PROJECT_ROOT / "cari/services.py").read_text(encoding="utf-8")
        cls.index = (PROJECT_ROOT / "cari/templates/cari/index.html").read_text(encoding="utf-8")
        cls.config = (PROJECT_ROOT / "config.py").read_text(encoding="utf-8")
        cls.database = (PROJECT_ROOT / "database.py").read_text(encoding="utf-8")

    def test_read_write_roles_are_separated(self):
        self.assertIn("CARI_READ_ROLES", self.routes)
        self.assertIn("CARI_WRITE_ROLES", self.routes)
        self.assertIn("@requires_permission('CARI', 'GUNCELLE', CARI_WRITE_ROLES)\ndef api_update_cari()", self.routes)
        self.assertIn("@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)\ndef api_get_cari(cari_id)", self.routes)

    def test_legacy_edit_routes_bridge_to_single_modal(self):
        self.assertIn('url_for("cari.index", new=1)', self.routes)
        self.assertIn('url_for("cari.index", edit=cari_id)', self.routes)
        self.assertIn("initialParams.get('new')", self.index)
        self.assertIn("initialParams.get('edit')", self.index)

    def test_csrf_contract_is_present(self):
        self.assertIn("id=\"cariCsrfToken\"", self.index)
        self.assertIn("X-CSRF-Token", self.index)
        self.assertIn("csrf_token()", self.index)

    def test_backend_validation_contract_is_present(self):
        for marker in (
            "length_rules",
            "PK yalnızca rakamlardan oluşmalı",
            "def _code_exists(",
            "def _safe_db_error(",
            "CASE WHEN durum=1 THEN 0 ELSE 1 END",
        ):
            self.assertIn(marker, self.services)

    def test_accessibility_contract_is_present(self):
        self.assertIn('role="dialog"', self.index)
        self.assertIn('aria-modal="true"', self.index)
        self.assertIn('aria-labelledby="cariModalTitle"', self.index)
        self.assertIn('Escape modalı kapatır', self.index)
        self.assertIn('<button type="button" class="cari-editor-nav-item', self.index)

    def test_hardcoded_security_fallbacks_are_absent(self):
        self.assertNotIn("parazit_erp_super_secret_key_123", self.config)
        # Eski yerel Docker kurulumu için uyumluluk fallback’i korunur; gerçek
        # kurulumlarda DB_PASSWORD veya MYSQL_ROOT_PASSWORD önceliklidir.
        self.assertIn("os.environ.get('DB_PASSWORD')", self.config)
        self.assertIn("MYSQL_ROOT_PASSWORD", self.config)
        self.assertNotIn("!AxYTk3?zaRGana61Tr", self.database)
        self.assertIn("FLASK_DEBUG', '0'", self.config)


if __name__ == "__main__":
    unittest.main()
