import unittest
from unittest.mock import patch

from app import app


class ModelhaneModuleTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def _login(self):
        with self.client.session_transaction() as session:
            session['user_id'] = 9
            session['kullanici_adi'] = 'gurkan'
            session['YetkiKodu'] = 'USER'

    def test_modelhane_route_requires_modelhane_view_permission(self):
        self._login()
        with patch('shared.helpers.has_permission', return_value=False):
            response = self.client.get('/modelhane/', follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['Location'], '/dashboard')

    def test_modelhane_route_opens_when_view_permission_is_granted(self):
        self._login()
        with patch('shared.helpers.has_permission', return_value=True):
            response = self.client.get('/modelhane/', follow_redirects=False)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Modelhane', response.get_data(as_text=True))

    def test_matrix_creates_only_selected_color_size_pairs(self):
        from modelhane import services as modelhane_services

        class FakeCursor:
            def __init__(self):
                self.sql = ''
                self.params = ()
                self.lastrowid = 100
                self.relation_params = []

            def execute(self, sql, params=()):
                self.sql = sql
                self.params = params
                if 'INSERT INTO' in sql and 'ModelRenkID, BedenID' in sql:
                    self.relation_params.append(params)
                    self.lastrowid += 1
                elif 'INSERT INTO' in sql and 'SKU_Kodu' in sql:
                    self.lastrowid += 1

            def fetchone(self):
                if 'SELECT ModelKodu' in self.sql:
                    return {'ModelKodu': '76521'}
                if 'FROM Tbl_203_ModelRenkBedenleri' in self.sql:
                    return None
                if 'FROM Tbl_204_SKU' in self.sql:
                    return None
                return None

            def fetchall(self):
                if 'SELECT ModelRenkID, ModelRenkKodu' in self.sql:
                    return [
                        {'ModelRenkID': 1, 'ModelRenkKodu': 'SIYAH'},
                        {'ModelRenkID': 2, 'ModelRenkKodu': 'MAVI'},
                    ]
                if 'SELECT b.BedenID, b.BedenKodu' in self.sql:
                    return [
                        {'BedenID': 34, 'BedenKodu': '34'},
                        {'BedenID': 36, 'BedenKodu': '36'},
                    ]
                return []

            def close(self):
                pass

        class FakeConnection:
            def __init__(self):
                self.cursor_instance = FakeCursor()
                self.committed = False

            def cursor(self, dictionary=True):
                return self.cursor_instance

            def commit(self):
                self.committed = True

            def rollback(self):
                pass

            def close(self):
                pass

        connection = FakeConnection()
        with patch.object(modelhane_services, 'get_db_connection', return_value=connection):
            result = modelhane_services.add_model_sku_matrix(1, ['1::34', '2::36'], 'KADIN')

        self.assertTrue(result['success'])
        self.assertEqual(result['created_count'], 2)
        self.assertEqual(connection.cursor_instance.relation_params, [(1, 34), (2, 36)])
        self.assertTrue(connection.committed)

    def test_modelhane_detail_route_renders_model_color_sku_screen(self):
        self._login()
        detail = {
            'model': {
                'ModelID': 1,
                'ModelKodu': '76521',
                'ModelAdi': 'Çizgili Pantolon',
                'Marka': 'SKF',
                'Sezon': '2026 SONBAHAR',
                'Koleksiyon': '2026 SK',
                'Durum': 'TASLAK',
            },
            'colors': [],
            'skus': [],
        }
        with patch('shared.helpers.has_permission', return_value=True), \
             patch('modelhane.routes.get_model_detail', return_value=detail), \
             patch('modelhane.routes.get_color_options', return_value=[]), \
             patch('modelhane.routes.get_beden_options', return_value=[]), \
             patch('modelhane.routes.has_permission', return_value=True):
            response = self.client.get('/modelhane/detay/1', follow_redirects=False)
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn('Model + Renk', body)
        self.assertIn('Model + Renk + Beden', body)


if __name__ == '__main__':
    unittest.main()
