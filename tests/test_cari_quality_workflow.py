from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SERVICES = (ROOT / "cari" / "services.py").read_text(encoding="utf-8")
ROUTES = (ROOT / "cari" / "routes.py").read_text(encoding="utf-8")
DETAIL = (ROOT / "cari" / "templates" / "cari" / "detay.html").read_text(encoding="utf-8")
MIGRATION = (ROOT / "migrations" / "004_cari_quality_workflow.sql").read_text(encoding="utf-8")


class CariQualityWorkflowTests(unittest.TestCase):
    def test_detail_route_loads_related_data(self):
        for marker in ("get_cari_addresses(cari_id)", "get_cari_communications(cari_id)", "get_cari_change_history(cari_id)", "addresses=", "communications=", "history="):
            self.assertIn(marker, ROUTES)

    def test_detail_template_contains_professional_panels(self):
        for marker in ("Kimlik ve Vergi Bilgileri", "Adresler", "İletişim Bilgileri", "Değişiklik Geçmişi", "Mükerrer Cari Kontrolü", "Kredi Limiti Onay Talebi"):
            self.assertIn(marker, DETAIL)

    def test_child_audit_contract_exists(self):
        for marker in ("_record_cari_child_audit", "ADDRESS_CREATE", "ADDRESS_UPDATE", "ADDRESS_DELETE", "CONTACT_CREATE", "CONTACT_UPDATE", "CONTACT_DELETE"):
            self.assertIn(marker, SERVICES)

    def test_p2_routes_and_services_exist(self):
        for marker in ("get_cari_duplicate_candidates", "create_cari_merge_request", "decide_cari_merge_request", "create_cari_credit_request", "decide_cari_credit_request", "/duplicates", "/merge-requests", "/credit-requests"):
            self.assertTrue(marker in SERVICES or marker in ROUTES, marker)

    def test_workflow_migration_is_mariadb_safe(self):
        for marker in ("Tbl_100_CariBirlesmeTalep", "Tbl_100_CariKrediOnay", "CURRENT_TIMESTAMP", "ENGINE=InnoDB", "generated column"):
            self.assertIn(marker, MIGRATION)
        self.assertNotIn("INTERVAL", MIGRATION.upper())
        self.assertIn("FOR UPDATE", SERVICES)

    def test_merge_is_logical_and_does_not_delete_source(self):
        self.assertIn("birlesmeDurumu='BIRLESTI'", SERVICES)
        self.assertIn("birlesmeHedefCariID", SERVICES)
        self.assertNotIn("DELETE FROM Tbl_100_Cari", SERVICES)

    def test_version_audit_supports_dictionary_cursor(self):
        from cari.services import _record_cari_version_and_audit

        class FakeCursor:
            lastrowid = 11

            def __init__(self):
                self.result = {"nextVersion": 2}

            def execute(self, query, params=None):
                if "MAX(versiyonNo)" in query:
                    self.result = {"nextVersion": 2}

            def fetchone(self):
                return self.result

        version_id = _record_cari_version_and_audit(
            FakeCursor(), 7, {"riskLimiti": "0"}, {"riskLimiti": "100"}, "Test", 1, "TEST"
        )
        self.assertEqual(version_id, 11)



if __name__ == "__main__":
    unittest.main()
