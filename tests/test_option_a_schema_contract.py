import inspect
import unittest
from unittest.mock import patch

from cari.services import LOOKUP_DEFINITIONS, get_lookup_definition
from stok import routes as stok_routes
from stok import services as stok_services
from siparis import services as siparis_services


class OptionASchemaContractTests(unittest.TestCase):
    def test_product_type_uses_existing_stock_text_column(self):
        definition = LOOKUP_DEFINITIONS["urun_turleri"]
        self.assertEqual(definition["table"], "Tbl_200_Stoklar")
        self.assertEqual(definition["pk"], "UrunTuru")
        self.assertEqual(definition["display"], "UrunTuru")
        self.assertEqual(definition["select"], "DISTINCT TRIM(UrunTuru) AS UrunTuru")
        self.assertTrue(definition["read_only"])
        self.assertEqual(get_lookup_definition("urun_turleri")["readOnly"], True)

    def test_stock_service_signatures_have_no_removed_entities(self):
        create_params = list(inspect.signature(stok_services.create_stok_kart).parameters)
        update_params = list(inspect.signature(stok_services.update_stok_kart).parameters)
        self.assertEqual(
            create_params,
            ["stok_kodu", "stok_adi", "urun_turu", "aciklama", "stok_tip_id", "stok_grup_id", "olcu_birim_id", "kdv_id", "min_miktar", "max_miktar", "perakende_iskonto", "toptan_iskonto", "fiyatlandirma_kodu"],
        )
        self.assertEqual(
            update_params,
            ["stok_kart_id", "stok_kodu", "stok_adi", "urun_turu", "aciklama", "stok_tip_id", "stok_grup_id", "olcu_birim_id", "kdv_id", "min_miktar", "max_miktar", "perakende_iskonto", "toptan_iskonto", "fiyatlandirma_kodu"],
        )
        self.assertNotIn("Tbl_201_UrunTurleri", inspect.getsource(stok_services))
        self.assertNotIn("Tbl_201_StokAltGruplari", inspect.getsource(stok_services))
        self.assertNotIn("UrunTuruID", inspect.getsource(stok_services))
        self.assertNotIn("StokAltGrupID", inspect.getsource(stok_services))
        order_source = inspect.getsource(siparis_services)
        self.assertIn("s.UrunTuru AS Hammadde_Tipi", order_source)
        self.assertNotIn("Tbl_201_UrunTurleri", order_source)
        self.assertNotIn("UrunTuruID", order_source)

    def test_sequence_fields_are_system_fields(self):
        for lookup_key in ("stok_tipleri", "stok_gruplari", "olcu_birimleri", "renkler", "bedenler"):
            definition = get_lookup_definition(lookup_key)
            sequence_fields = [field for field in definition["columns"] if field["key"] in ("SiraNo", "siraNo")]
            self.assertEqual(len(sequence_fields), 1, lookup_key)
            self.assertTrue(sequence_fields[0]["system"], lookup_key)

    def test_stock_helper_sources_are_independent_and_real(self):
        class FakeCursor:
            def __init__(self):
                self.queries = []
                self.current_sql = ""

            def execute(self, sql):
                self.current_sql = sql
                self.queries.append(sql)

            def fetchall(self):
                if "Tbl_201_StokTipleri" in self.current_sql:
                    return [{"StokTipID": 1, "StokTipAdi": "Kumaş"}]
                return []

            def close(self):
                pass

        class FakeConnection:
            def __init__(self, cursor):
                self.fake_cursor = cursor

            def cursor(self, dictionary=True):
                return self.fake_cursor

            def close(self):
                pass

        fake_cursor = FakeCursor()
        with patch.object(stok_services, "get_db_connection", return_value=FakeConnection(fake_cursor)):
            helpers = stok_services.get_helper_data()

        self.assertEqual(helpers["stok_tipleri"], [{"StokTipID": 1, "StokTipAdi": "Kumaş"}])
        self.assertEqual(helpers["urun_turleri"], [])
        self.assertTrue(any("Tbl_200_Stoklar" in query and "UrunTuru" in query for query in fake_cursor.queries))
        self.assertTrue(any("Tbl_201_StokTipleri" in query for query in fake_cursor.queries))
        self.assertFalse(any("Tbl_201_UrunTurleri" in query or "Tbl_201_StokAltGruplari" in query for query in fake_cursor.queries))

    def test_stock_route_payload_uses_text_product_type(self):
        payload = stok_routes._stock_payload({"urun_turu": "HAMMADDE"})
        self.assertEqual(payload["urun_turu"], "HAMMADDE")
        self.assertNotIn("urun_turu_id", payload)


if __name__ == "__main__":
    unittest.main()
