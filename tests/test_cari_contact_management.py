from pathlib import Path
import unittest

from cari.services import _validate_communication, get_lookup_definition

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CariContactManagementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = (PROJECT_ROOT / "cari/routes.py").read_text(encoding="utf-8")
        cls.services = (PROJECT_ROOT / "cari/services.py").read_text(encoding="utf-8")
        cls.index = (PROJECT_ROOT / "cari/templates/cari/index.html").read_text(encoding="utf-8")
        cls.css = (PROJECT_ROOT / "static/css/cariduzenle.css").read_text(encoding="utf-8")

    def base_contact(self):
        return {
            "cariID": 10,
            "iletisimTipID": 1,
            "iletisimAciklama": "0532 000 00 00",
            "varsayilanMi": 1,
        }

    def test_valid_contact_passes(self):
        self.assertIsNone(_validate_communication(self.base_contact()))

    def test_contact_fields_are_required_and_bounded(self):
        data = self.base_contact()
        data["iletisimTipID"] = ""
        self.assertIn("İletişim tipi", _validate_communication(data))
        data = self.base_contact()
        data["iletisimAciklama"] = ""
        self.assertIn("İletişim bilgisi", _validate_communication(data))
        data = self.base_contact()
        data["iletisimAciklama"] = "x" * 256
        self.assertIn("255", _validate_communication(data))

    def test_contact_type_lookup_relation_definition_exists(self):
        definition = get_lookup_definition("iletisim_tipleri")
        self.assertIsNotNone(definition)
        self.assertEqual(definition["pk"], "iletisimTipID")
        self.assertEqual(definition["display"], "iletisimAdi")
        self.assertIn('("Tbl_103_Iletisim", "iletisimTipID")', self.services)

    def test_contact_routes_are_cari_bound(self):
        for marker in (
            "def api_get_cari_communications(cari_id):",
            "def api_add_cari_communication():",
            "def api_update_cari_communication(communication_id):",
            "def api_delete_cari_communication(cari_id, communication_id):",
            "Tbl_103_Iletisim",
            "Tbl_121_IletisimTipi",
            "WHERE i.cariID=%s",
            "varsayilanMi",
            "WHERE cariID=%s AND iletisimTipID=%s AND iletisimID<>%s",
            "AND iletisimTipID=%s ORDER BY iletisimID",
        ):
            self.assertIn(marker, self.routes + self.services)

    def test_contact_button_and_modal_are_present(self):
        for marker in (
            "openCommunicationModal({{ cari.cariID }}, {{ cari_display_name|tojson }})",
            "communicationModal",
            "communication-card-list",
            "communication-card-cell",
            "communicationTypes",
            "addCommunicationRow()",
            "saveCommunicationRow",
            "deleteCommunicationRow",
            "openLookupModal('iletisim_tipleri')",
            "İletişimi düzenle",
            "İletişimi sil",
        ):
            self.assertIn(marker, self.index)
        self.assertIn("communication-table", self.css)
        self.assertIn("communication-actions", self.css)
        self.assertIn("#communicationModal .communication-card-list", self.css)
        self.assertIn("overflow-x: hidden", self.css)


if __name__ == "__main__":
    unittest.main()
