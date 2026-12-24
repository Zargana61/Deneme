from pathlib import Path
import unittest

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CariLookupManagementContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = (PROJECT_ROOT / "cari/routes.py").read_text(encoding="utf-8")
        cls.services = (PROJECT_ROOT / "cari/services.py").read_text(encoding="utf-8")
        cls.index = (PROJECT_ROOT / "cari/templates/cari/index.html").read_text(encoding="utf-8")
        cls.css = (PROJECT_ROOT / "static/css/cariduzenle.css").read_text(encoding="utf-8")

    def test_lookup_endpoints_exist(self):
        for marker in (
            "def api_lookup_definitions():",
            "def api_lookup_rows(lookup_key):",
            "def api_add_lookup_row(lookup_key):",
            "def api_update_lookup_row(lookup_key, row_id):",
            "def api_delete_lookup_row(lookup_key, row_id):",
        ):
            self.assertIn(marker, self.routes)

    def test_supported_lookup_tables_are_whitelisted(self):
        for marker in (
            '"cari_tipi"',
            '"ulkeler"',
            '"odeme_tipleri"',
            '"odeme_sekilleri"',
            '"dovizler"',
            '"personeller"',
            "LOOKUP_DEFINITIONS",
        ):
            self.assertIn(marker, self.services)

    def test_relation_protection_is_server_side(self):
        self.assertIn("related_count", self.services)
        self.assertIn("Bu tanım ilişkili kayıtlar tarafından kullanılıyor", self.services)
        self.assertIn("Bu tanım ilişkili olduğu için anahtar değeri değiştirilemez", self.services)
        self.assertIn("SELECT COUNT(*)", self.services)

    def test_lookup_modal_uses_field_title_and_icon_actions(self):
        self.assertIn("lookupTitleMap", self.index)
        self.assertIn("updateLookupTitle", self.index)
        self.assertNotIn("Tanım Yönetimi", self.index)
        self.assertNotIn("İlişkili tanımları yönetin.", self.index)
        self.assertIn("lookup-icon-button", self.index)
        self.assertIn("title = 'Düzenle'", self.index)
        self.assertIn("title = 'Sil'", self.index)

    def test_editor_has_point_buttons_and_operations_column(self):
        for marker in (
            "lookup-open-button",
            "openLookupModal('cari_tipi')",
            "openLookupModal('ulkeler')",
            "openLookupModal('dovizler')",
            "openLookupModal('odeme_tipleri')",
            "openLookupModal('odeme_sekilleri')",
            "openLookupModal('personeller')",
            "İşlemler",
            "lookup-add-button",
            "edit.title = 'Düzenle'",
            "remove.title = 'Sil'",
        ):
            self.assertIn(marker, self.index)

    def test_lookup_url_does_not_require_endpoint_build(self):
        self.assertIn("url_for('cari.index')", self.index)
        self.assertNotIn("url_for('cari.api_lookup_rows'", self.index)

    def test_page_fallback_data_and_http_error_detail_are_present(self):
        self.assertIn("lookupFallbackDefinitions", self.index)
        self.assertIn("lookupFallbackRows", self.index)
        self.assertIn("Sayfadaki mevcut tanımlar gösteriliyor.", self.index)
        self.assertIn("Sunucu isteği başarısız: ", self.index)

    def test_csrf_and_client_validation_are_present(self):
        self.assertIn("X-CSRF-Token", self.index)
        self.assertIn("checkValidity()", self.index)
        self.assertIn("reportValidity()", self.index)
        self.assertIn("İlişkili kayıtlar varsa silme işlemi engellenir", self.index)

    def test_lookup_styles_are_scoped(self):
        for marker in (".lookup-control", ".lookup-table", ".lookup-row--editing", ".lookup-status.is-error", ".lookup-icon-button", "overflow-x: hidden", "table-layout: fixed"):
            self.assertIn(marker, self.css)


if __name__ == "__main__":
    unittest.main()
