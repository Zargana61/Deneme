import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, session

from shared.helpers import requires_roles, _normalize_role_value
from shared.menu_service import normalize_menu_url, build_menu_tree


class MenuRoleHelperTests(unittest.TestCase):
    def test_normalize_role_value(self):
        self.assertEqual(_normalize_role_value('Stok_Yoneticisi'), 'stok_yoneticisi')
        self.assertEqual(_normalize_role_value('  ADMIN  '), 'admin')

    def test_normalize_menu_url_for_stock_aliases(self):
        self.assertEqual(normalize_menu_url('stok'), '/stok/')
        self.assertEqual(normalize_menu_url('stok kartlar'), '/stok/')
        self.assertEqual(normalize_menu_url('stok/stok-kartlar'), '/stok/')

    def test_normalize_menu_url_for_cari_aliases(self):
        self.assertEqual(normalize_menu_url('cari'), '/cari/')
        self.assertEqual(normalize_menu_url('cari kartlar'), '/cari/')
        self.assertEqual(normalize_menu_url('cari/cari-kartlar'), '/cari/')

    def test_normalize_menu_url_for_genel_ayarlar_and_module_aliases(self):
        self.assertEqual(normalize_menu_url('/GenelAyarlar'), '/ayarlar/')
        self.assertEqual(normalize_menu_url('/fatura'), '/fatura/')
        self.assertEqual(normalize_menu_url('/siparis'), '/siparis/')
        self.assertEqual(normalize_menu_url('/uretim'), '/uretim/')

    def test_build_menu_tree_handles_string_parent_ids_and_nested_rows(self):
        menu_rows = [
            {'MenuID': 1, 'ParentMenuID': '', 'MenuAdi': 'Dashboard', 'MenuUrl': '/dashboard', 'MenuIcon': 'fa-gauge', 'MenuSirasi': 1},
            {'MenuID': 2, 'ParentMenuID': '', 'MenuAdi': 'Cari', 'MenuUrl': '/cari', 'MenuIcon': 'fa-users', 'MenuSirasi': 2},
            {'MenuID': 10, 'ParentMenuID': '', 'MenuAdi': 'Genel Ayarlar', 'MenuUrl': '/GenelAyarlar', 'MenuIcon': 'fa-gear', 'MenuSirasi': 10},
            {'MenuID': 11, 'ParentMenuID': '2', 'MenuAdi': 'Cari Kartlar', 'MenuUrl': '/cari', 'MenuIcon': 'fa-id-card', 'MenuSirasi': 1},
            {'MenuID': 26, 'ParentMenuID': '10', 'MenuAdi': 'İletişim Tipi', 'MenuUrl': '/GenelAyarlar', 'MenuIcon': '', 'MenuSirasi': 0},
        ]

        tree = build_menu_tree(menu_rows)
        self.assertEqual(tree[0]['MenuAdi'], 'Dashboard')
        self.assertEqual(tree[1]['MenuAdi'], 'Cari')
        self.assertEqual(tree[1]['children'][0]['MenuAdi'], 'Cari Kartlar')
        self.assertEqual(tree[2]['MenuAdi'], 'Genel Ayarlar')
        self.assertEqual(tree[2]['children'][0]['MenuAdi'], 'İletişim Tipi')

    def test_requires_roles_accepts_case_insensitive_roles(self):
        app = Flask(__name__)
        app.secret_key = 'test'

        @app.route('/test')
        @requires_roles('ADMIN', 'Stok_Yoneticisi')
        def view():
            return 'ok'

        with app.test_request_context('/test'):
            session['user_id'] = 1
            session['YetkiKodu'] = 'stok_yoneticisi'
            session['kullanici_adi'] = 'user'
            self.assertEqual(view(), 'ok')


if __name__ == '__main__':
    unittest.main()
