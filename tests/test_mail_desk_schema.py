from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
MIGRATION = (ROOT / "migrations" / "005_parazit_mail_desk.sql").read_text(encoding="utf-8")


class MailDeskSchemaTests(unittest.TestCase):
    def test_migration_has_no_unsupported_interval_or_generated_column(self):
        upper = MIGRATION.upper()
        self.assertNotIn("INTERVAL", upper)
        self.assertNotIn("GENERATED ALWAYS AS", upper)
        self.assertIn("USE PARAZIT_ERP;", upper)

    def test_migration_is_idempotent_for_tables_and_reference_seed(self):
        self.assertGreaterEqual(MIGRATION.upper().count("CREATE TABLE IF NOT EXISTS"), 9)
        self.assertGreaterEqual(MIGRATION.upper().count("WHERE NOT EXISTS"), 7)

    def test_contact_identity_and_channel_tables_exist(self):
        for table_name in (
            "Tbl_112_CariYetkiliRol",
            "Tbl_104_CariYetkili",
            "Tbl_105_CariYetkiliIletisim",
            "Tbl_106_CariPaylasimTercihi",
        ):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table_name}", MIGRATION)
        self.assertIn("FOREIGN KEY (cariID) REFERENCES Tbl_100_Cari", MIGRATION)
        self.assertIn("FOREIGN KEY (yetkiliID) REFERENCES Tbl_104_CariYetkili", MIGRATION)

    def test_mail_desk_message_and_delivery_tables_exist(self):
        for table_name in (
            "Tbl_106_CariMesaj",
            "Tbl_107_CariMesajAlici",
            "Tbl_108_CariMesajEk",
            "Tbl_109_CariGonderimDenemesi",
            "Tbl_110_CariDosya",
            "Tbl_111_CariMesajAudit",
        ):
            self.assertIn(f"CREATE TABLE IF NOT EXISTS {table_name}", MIGRATION)
        for marker in ("klasor", "durum", "aliciTipi", "providerMessageID", "sha256"):
            self.assertIn(marker, MIGRATION)

    def test_snapshot_and_audit_fields_are_present(self):
        for marker in ("aliciAdresSnapshot", "aliciAdSnapshot", "snapshotID", "eskiDegerlerJSON", "yeniDegerlerJSON"):
            self.assertIn(marker, MIGRATION)

    def test_menu_migration_adds_maildesk_under_cari_group(self):
        menu_sql = (ROOT / "migrations" / "006_maildesk_menu.sql").read_text(encoding="utf-8")
        self.assertIn("Parazit Mail Desk", menu_sql)
        self.assertIn("USE parazit_erp;", menu_sql)
        self.assertIn("/maildesk/", menu_sql)
        self.assertIn("@maildesk_parent_id", menu_sql)
        self.assertIn("NOT EXISTS", menu_sql)


if __name__ == "__main__":
    unittest.main()
