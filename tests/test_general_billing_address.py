from pathlib import Path
from unittest.mock import patch
import unittest

from fatura.routes import _cari_display_name, _get_billing_address

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class GeneralBillingAddressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cari_template = (PROJECT_ROOT / "cari/templates/cari/index.html").read_text(encoding="utf-8")
        cls.fatura_route = (PROJECT_ROOT / "fatura/routes.py").read_text(encoding="utf-8")
        cls.fatura_template = (PROJECT_ROOT / "fatura/templates/fatura/yeni.html").read_text(encoding="utf-8")
        cls.fatura_detail = (PROJECT_ROOT / "fatura/templates/fatura/detay.html").read_text(encoding="utf-8")

    def test_checkbox_payload_and_general_address_sync_contract_exist(self):
        for marker in (
            "genelAdresFaturaMi",
            "Fatura Adresi olarak kullan",
            "syncGeneralAddressToRows",
            "adresTipAdi: billingType.adresTipAdi",
            "adresBaslik: 'Genel Adres'",
            "varsayilanMi: 1",
        ):
            self.assertIn(marker, self.cari_template)

    @patch("fatura.routes.get_cari_addresses")
    def test_invoice_uses_default_billing_address(self, get_addresses):
        get_addresses.return_value = {
            "success": True,
            "addresses": [
                {"adresID": 10, "adresTipAdi": "Fatura Adresi", "adresBaslik": "Genel Adres", "varsayilanMi": 1},
                {"adresID": 11, "adresTipAdi": "Sevkiyat Adresi", "adresBaslik": "Depo", "varsayilanMi": 0},
            ],
        }
        address, error = _get_billing_address(7)
        self.assertIsNone(error)
        self.assertEqual(address["adresID"], 10)
        get_addresses.assert_called_once_with(7)

    @patch("fatura.routes.get_cari_addresses")
    def test_invoice_can_select_specific_billing_address(self, get_addresses):
        get_addresses.return_value = {
            "success": True,
            "addresses": [
                {"adresID": 10, "adresTipAdi": "Fatura Adresi", "adresBaslik": "Merkez", "varsayilanMi": 1},
                {"adresID": 12, "adresTipAdi": "Fatura Adresi", "adresBaslik": "Şube", "varsayilanMi": 0},
            ],
        }
        address, error = _get_billing_address(7, 12)
        self.assertIsNone(error)
        self.assertEqual(address["adresID"], 12)

    def test_invoice_template_binds_cari_and_address(self):
        for marker in (
            'name="cari_id"',
            'name="adresID"',
            "fatura.cari_fatura_adresleri",
            "Fatura Adresi olarak kullan",
            "faturaAdresPreview",
        ):
            self.assertIn(marker, self.fatura_template)
        self.assertIn("fatura_adresi", self.fatura_route)
        self.assertIn("fatura.fatura_adresi", self.fatura_detail)

    def test_cari_display_name_supports_company_and_person(self):
        self.assertEqual(_cari_display_name({"firmaAdi": "Örnek Ltd.", "cariID": 1}), "Örnek Ltd.")
        self.assertEqual(_cari_display_name({"ad": "Ayşe", "soyad": "Yılmaz", "cariID": 2}), "Ayşe Yılmaz")


if __name__ == "__main__":
    unittest.main()
