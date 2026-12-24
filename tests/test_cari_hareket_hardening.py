import unittest

from cari.hareket_services import _normalise_hareket_status, _validate_status_transition


class CariHareketHardeningTests(unittest.TestCase):
    def test_status_normalization_keeps_supported_values(self):
        self.assertEqual(_normalise_hareket_status(" beklemede "), "BEKLEMEDE")
        self.assertEqual(_normalise_hareket_status("kismi"), "KISMI")
        self.assertEqual(_normalise_hareket_status("not-a-status"), "BEKLEMEDE")

    def test_valid_transitions_are_allowed(self):
        self.assertIsNone(_validate_status_transition("BEKLEMEDE", "KISMI"))
        self.assertIsNone(_validate_status_transition("KISMI", "TAMAMLANDI"))

    def test_invalid_transitions_are_rejected(self):
        error = _validate_status_transition("TAMAMLANDI", "BEKLEMEDE")
        self.assertIn("geçirilemez", error.lower())
        cancelled = _validate_status_transition("IPTAL", "BEKLEMEDE")
        self.assertIn("değiştirilemez", cancelled.lower().replace("İ", "i").replace("ı", "i"))


if __name__ == "__main__":
    unittest.main()
