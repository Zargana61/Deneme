from unittest import TestCase

from cari.services import _as_decimal, _cari_values, _validate_cari


class CariServiceValidationTests(TestCase):
    """Cari servisindeki Türkçe sayı ve sunucu doğrulama kurallarını test eder."""

    def base_data(self):
        return {
            "cariTipID": "1",
            "cariKod": "TED-000001",
            "sahisMi": "0",
            "firmaAdi": "Örnek Firma",
            "adres": "Adres",
            "pk": "61080",
            "riskLimiti": "100.000,00",
            "vadeGunu": "30",
            "durum": "1",
            "eFaturaMusterisiMi": "0",
        }

    def test_turkish_decimal_format(self):
        self.assertEqual(_as_decimal("100.000,00"), _as_decimal("100000.00"))
        self.assertEqual(str(_as_decimal("1.250,50")), "1250.50")

    def test_pk_must_be_numeric_and_max_eight(self):
        data = self.base_data()
        data["pk"] = "123456789"
        self.assertIn("PK", _validate_cari(data))
        data["pk"] = "61A80"
        self.assertIn("PK", _validate_cari(data))

    def test_invalid_tckn_is_rejected(self):
        data = self.base_data()
        data["tckn"] = "123"
        self.assertIn("TCKN", _validate_cari(data))

    def test_long_address_is_rejected(self):
        data = self.base_data()
        data["adres"] = "x" * 256
        self.assertIn("adres", _validate_cari(data))

    def test_person_and_tax_fields_are_normalized(self):
        data = {
            "cariTipID": "1",
            "cariKod": " ted 000001 ",
            "sahisMi": "1",
            "firmaAdi": "Örnek Firma",
            "ad": "  Ali ",
            "soyad": " Yılmaz ",
            "tckn": "12345678901",
            "vergiNo": "1234567890",
            "taxNumberFormatted": "123-456-7890",
            "durum": "1",
        }
        self.assertIsNone(_validate_cari(data))
        values = _cari_values(data)
        self.assertEqual(values[1], "TED000001")
        self.assertIsNone(values[3])
        self.assertEqual(values[4], "Ali")
        self.assertEqual(values[5], "Yılmaz")
        self.assertIsNone(values[12])

    def test_negative_risk_limit_is_rejected(self):
        data = self.base_data()
        data["riskLimiti"] = "-1000,00"
        self.assertIn("Risk limiti", _validate_cari(data))

    def test_valid_cari_passes(self):
        self.assertIsNone(_validate_cari(self.base_data()))


if __name__ == "__main__":
    import unittest
    unittest.main()
