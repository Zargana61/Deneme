from pathlib import Path
import unittest

from cari.services import _validate_cari

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class CariProfessionalUpgradeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.migration = (PROJECT_ROOT / "migrations/003_cari_professional.sql").read_text(encoding="utf-8")
        cls.services = (PROJECT_ROOT / "cari/services.py").read_text(encoding="utf-8")
        cls.routes = (PROJECT_ROOT / "cari/routes.py").read_text(encoding="utf-8")
        cls.invoice_routes = (PROJECT_ROOT / "fatura/routes.py").read_text(encoding="utf-8")
        cls.index = (PROJECT_ROOT / "cari/templates/cari/index.html").read_text(encoding="utf-8")

    def test_migration_contains_professional_columns_and_tables(self):
        for marker in (
            "INFORMATION_SCHEMA.COLUMNS",
            "COLUMN_NAME = 'vergiMukellefiMi'",
            "ADD COLUMN vergiMukellefiMi TINYINT(1) NOT NULL DEFAULT 1",
            "ADD COLUMN kdvIstisnaMi TINYINT(1) NOT NULL DEFAULT 0",
            "ADD COLUMN tevkifatMi TINYINT(1) NOT NULL DEFAULT 0",
            "CREATE TABLE IF NOT EXISTS Tbl_100_CariVersiyon",
            "CREATE TABLE IF NOT EXISTS Tbl_100_CariDegisiklikLog",
            "CREATE TABLE IF NOT EXISTS Tbl_900_CariBelgeSnapshot",
            "UNIQUE KEY uq_cari_versiyon",
            "UNIQUE KEY uq_belge_snapshot",
            "FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari (cariID)",
        ):
            self.assertIn(marker, self.migration)

    def test_cari_validation_accepts_professional_tax_fields(self):
        data = {
            "cariTipID": 1,
            "cariKod": "CR-PRO-001",
            "sahisMi": 0,
            "firmaAdi": "Örnek Firma",
            "vergiMukellefiMi": 1,
            "vergiStatusu": "Normal",
            "kdvIstisnaMi": 0,
            "tevkifatMi": 0,
            "durum": 1,
        }
        self.assertIsNone(_validate_cari(data))

    def test_tax_exception_and_withholding_codes_are_required_when_enabled(self):
        base = {
            "cariTipID": 1,
            "cariKod": "CR-TAX-001",
            "sahisMi": 0,
            "firmaAdi": "Vergi Test Firma",
            "durum": 1,
        }
        invalid_exception = dict(base, kdvIstisnaMi=1, kdvIstisnaKodu="")
        self.assertIn("istisna kodu", _validate_cari(invalid_exception))
        invalid_withholding = dict(base, tevkifatMi=1, tevkifatKodu="")
        self.assertIn("tevkifat kodu", _validate_cari(invalid_withholding))

    def test_audit_and_snapshot_services_exist(self):
        for marker in (
            "_record_cari_version_and_audit",
            "get_cari_change_history",
            "build_cari_belge_snapshot",
            "save_cari_belge_snapshot",
            "Tbl_100_CariDegisiklikLog",
            "Tbl_900_CariBelgeSnapshot",
            "eskiDegerlerJSON",
            "yeniDegerlerJSON",
        ):
            self.assertIn(marker, self.services)

    def test_history_route_and_cari_payload_exist(self):
        for marker in (
            "api_get_cari_history",
            "get_cari_change_history",
            "_kullaniciID",
            "_degisiklikNedeni",
            "vergiStatusu",
            "kdvIstisnaKodu",
            "tevkifatKodu",
        ):
            self.assertIn(marker, self.routes + self.index)

    def test_invoice_rejects_passive_cari_and_saves_snapshot(self):
        for marker in (
            "Pasif cari ile yeni fatura oluşturulamaz",
            "build_cari_belge_snapshot",
            "save_cari_belge_snapshot",
            "cari_snapshot",
            "Tbl_900_CariBelgeSnapshot",
        ):
            self.assertIn(marker, self.invoice_routes + self.services)


if __name__ == "__main__":
    unittest.main()
