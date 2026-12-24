import unittest

from app import app
from siparis.services import create_siparis
from modelhane.services import add_model_sku, create_model


class TekstilFaz1ValidationTests(unittest.TestCase):
    def test_model_requires_code_and_name(self):
        result = create_model('', '')
        self.assertFalse(result['success'])
        self.assertIn('Model kodu', result['error'])

    def test_sku_requires_body_code(self):
        result = add_model_sku(1, 1, '')
        self.assertFalse(result['success'])
        self.assertIn('beden kodu', result['error'])

    def test_received_order_requires_model_or_sku(self):
        result = create_siparis('ALINAN', 10, miktar=1)
        self.assertFalse(result['success'])
        self.assertIn('model veya SKU', result['error'])

    def test_issued_order_requires_raw_material(self):
        result = create_siparis('VERILEN', 10, miktar=1)
        self.assertFalse(result['success'])
        self.assertIn('hammadde stok kartı', result['error'])

    def test_matrix_requires_color_size_group_and_sizes(self):
        from modelhane.services import add_model_sku_matrix

        result = add_model_sku_matrix(1, [], '', [])
        self.assertFalse(result['success'])
        self.assertIn('renk–beden hücresi', result['error'])

    def test_new_routes_are_registered(self):
        rules = {rule.rule for rule in app.url_map.iter_rules()}
        expected = {
            '/modelhane/yeni',
            '/modelhane/renk_ekle/<int:model_id>',
            '/modelhane/sku_ekle/<int:model_id>',
            '/modelhane/sku_matrisi_ekle/<int:model_id>',
            '/uretim/planlama/',
            '/uretim/kesimhane/',
            '/stok/tedarikci_ekle/<int:id>',
            '/siparis/yeni',
        }
        self.assertTrue(expected.issubset(rules))


if __name__ == '__main__':
    unittest.main()
