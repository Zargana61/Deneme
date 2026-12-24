import unittest
from unittest.mock import patch

from siparis import services as siparis_services


class MultiSizeOrderContractTests(unittest.TestCase):
    def test_selected_skus_are_saved_as_separate_order_lines(self):
        class FakeCursor:
            def __init__(self):
                self.current_sql = ''
                self.current_params = ()
                self.lastrowid = 0
                self.line_params = []
                self.header_params = None

            def execute(self, sql, params=()):
                self.current_sql = sql
                self.current_params = params
                if 'INSERT INTO Tbl_205_Siparisler' in sql:
                    self.lastrowid = 900
                    self.header_params = params
                elif 'INSERT INTO Tbl_206_SiparisSatirlari' in sql:
                    self.line_params.append(params)

            def fetchone(self):
                if 'SELECT cariID FROM Tbl_100_Cari' in self.current_sql:
                    return {'cariID': 10}
                if 'SELECT m.ModelID' in self.current_sql:
                    return {'ModelID': 1}
                return None

            def close(self):
                pass

        class FakeConnection:
            def __init__(self):
                self.cursor_instance = FakeCursor()
                self.committed = False
                self.rolled_back = False

            def cursor(self, dictionary=True):
                return self.cursor_instance

            def commit(self):
                self.committed = True

            def rollback(self):
                self.rolled_back = True

            def close(self):
                pass

        connection = FakeConnection()
        with patch.object(siparis_services, 'get_db_connection', return_value=connection):
            result = siparis_services.create_siparis(
                'ALINAN',
                10,
                model_id=1,
                miktar=0,
                birim_fiyat=100,
                sku_selections=[
                    {'sku_id': 11, 'miktar': 2},
                    {'sku_id': 12, 'miktar': 3},
                ],
            )

        self.assertTrue(result['success'])
        self.assertEqual(result['satir_sayisi'], 2)
        self.assertTrue(connection.committed)
        self.assertEqual(len(connection.cursor_instance.line_params), 2)
        self.assertEqual(connection.cursor_instance.line_params[0][1], 1)
        self.assertEqual(connection.cursor_instance.line_params[0][3], 11)
        self.assertEqual(connection.cursor_instance.line_params[0][7], 2)
        self.assertEqual(connection.cursor_instance.line_params[1][1], 2)
        self.assertEqual(connection.cursor_instance.line_params[1][3], 12)
        self.assertEqual(connection.cursor_instance.line_params[1][7], 3)
        self.assertEqual(connection.cursor_instance.header_params[7], 500)


if __name__ == '__main__':
    unittest.main()
