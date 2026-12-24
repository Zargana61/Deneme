from pathlib import Path
import unittest

from cari.services import _validate_address, get_lookup_definition

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CariAddressManagementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.routes = (PROJECT_ROOT / "cari/routes.py").read_text(encoding="utf-8")
        cls.services = (PROJECT_ROOT / "cari/services.py").read_text(encoding="utf-8")
        cls.index = (PROJECT_ROOT / "cari/templates/cari/index.html").read_text(encoding="utf-8")
        cls.css = (PROJECT_ROOT / "static/css/cariduzenle.css").read_text(encoding="utf-8")
        cls.migration = (PROJECT_ROOT / "migrations/002_cari_adres.sql").read_text(encoding="utf-8")

    def base_address(self):
        return {
            "cariID": 10,
            "adresTipID": 1,
            "adresBaslik": "Fatura Adresi",
            "adresDetay": "Merkez Mah. Örnek Sok. No: 1",
            "il": "Trabzon",
            "ilce": "Ortahisar",
            "pk": "61080",
            "varsayilanMi": 1,
        }

    def test_valid_address_passes(self):
        self.assertIsNone(_validate_address(self.base_address()))

    def test_address_type_and_detail_are_required(self):
        data = self.base_address()
        data["adresTipID"] = ""
        self.assertIn("Adres tipi", _validate_address(data))
        data = self.base_address()
        data["adresDetay"] = ""
        self.assertIn("Adres detayı", _validate_address(data))

    def test_postal_code_and_default_value_are_validated(self):
        data = self.base_address()
        data["pk"] = "61A80"
        self.assertIn("PK", _validate_address(data))
        data = self.base_address()
        data["varsayilanMi"] = 2
        self.assertIn("Varsayılan", _validate_address(data))

    def test_address_crud_matches_the_attached_schema(self):
        address_start = self.services.index("def _address_payload")
        address_end = self.services.index("def _communication_payload")
        address_service = self.services[address_start:address_end]
        self.assertNotIn("a.ilce", address_service)
        self.assertNotIn("adresDetay, il, ilce", address_service)
        self.assertIn("adresDetay, il, pk", address_service)

    def test_address_type_lookup_definition_exists(self):
        definition = get_lookup_definition("adres_tipleri")
        self.assertIsNotNone(definition)
        self.assertEqual(definition["pk"], "adresTipID")
        self.assertEqual(definition["display"], "adresTipAdi")

    def test_migration_creates_cari_bound_address_table(self):
        self.assertNotIn("GENERATED ALWAYS AS", self.migration)
        for marker in (
            "CREATE TABLE IF NOT EXISTS Tbl_101_CariAdres",
            "cariID INT NOT NULL",
            "adresTipID INT NOT NULL",
            "FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)",
            "FOREIGN KEY (adresTipID) REFERENCES Tbl_122_AdresTipi (adresTipID)",
            "ON DELETE CASCADE",
            "ON DELETE RESTRICT",
            "ix_cari_adres_varsayilan",
            "UNIQUE KEY uq_cari_adres_baslik",
            "Fatura Adresi",
            "Sevkiyat Adresi",
            "Depo / Fabrika",
            "Şube",
        ):
            self.assertIn(marker, self.migration)

    def test_address_crud_routes_and_relation_are_present(self):
        for marker in (
            "def api_get_cari_addresses(cari_id):",
            "def api_add_cari_address():",
            "def api_update_cari_address(address_id):",
            "def api_delete_cari_address(cari_id, address_id):",
            "Tbl_101_CariAdres",
            "Tbl_122_AdresTipi",
            "varsayilanMi",
        ):
            self.assertIn(marker, self.routes + self.services)

    def test_address_type_editor_is_present_in_cari_modal(self):
        for marker in (
            "Adres Tiplerine Göre Adresler",
            "openLookupModal('adres_tipleri')",
            "cariAddressTable",
            "addAddressRow()",
            "loadCariAddresses",
            "deleteAddressRow",
            "Yeni adres ekle",
        ):
            self.assertIn(marker, self.index)
        self.assertIn("cari-address-table", self.css)
        self.assertIn("overflow-x: hidden", self.css)


if __name__ == "__main__":
    unittest.main()
