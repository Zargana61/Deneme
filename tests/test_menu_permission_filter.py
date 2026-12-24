import unittest
from unittest.mock import patch

from app import app
from shared.menu_service import filter_menu_tree, menu_module_code


class MenuPermissionFilterTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)

    def _menu_tree(self):
        return [
            {"MenuID": 1, "ParentMenuID": None, "MenuAdi": "Cari Kartlar", "MenuUrl": "/cari/", "children": []},
            {"MenuID": 2, "ParentMenuID": None, "MenuAdi": "Faturalar", "MenuUrl": "/fatura/", "children": []},
            {"MenuID": 3, "ParentMenuID": None, "MenuAdi": "Modelhane", "MenuUrl": "/modelhane/", "children": []},
            {"MenuID": 4, "ParentMenuID": None, "MenuAdi": "Eski Menü", "MenuUrl": "/legacy/", "children": []},
        ]

    def _login(self):
        from flask import session

        session['user_id'] = 7
        session['kullanici_adi'] = 'gurkan'
        session['YetkiKodu'] = 'USER'

    def test_modelhane_is_a_first_class_permission_module(self):
        self.assertEqual(menu_module_code('/modelhane/'), 'MODELHANE')

    def test_user_without_role_or_explicit_permission_gets_no_module_view_fallback(self):
        from services.cache_service import cache
        from services.permission_service import has_permission

        cache.store.clear()
        try:
            with patch('services.permission_service.get_db_connection', return_value=None):
                self.assertFalse(has_permission(2, 'CARI', 'GORUNTULE', ('deneme', 'USER')))
                self.assertFalse(has_permission(2, 'STOK', 'GORUNTULE', ('deneme', 'USER')))
        finally:
            cache.store.clear()

    def test_explicit_view_permissions_keep_all_known_module_menus(self):
        with app.test_request_context('/'):
            self._login()
            with patch('shared.menu_service.has_permission', return_value=True) as permission:
                result = filter_menu_tree(self._menu_tree())

        self.assertEqual(
            [item['MenuAdi'] for item in result],
            ['Cari Kartlar', 'Faturalar', 'Modelhane', 'Eski Menü'],
        )
        self.assertEqual(permission.call_count, 3)

    def test_unpermitted_known_modules_are_hidden_but_legacy_menu_remains_for_compatibility(self):
        with app.test_request_context('/'):
            self._login()
            with patch('shared.menu_service.has_permission', return_value=False):
                result = filter_menu_tree(self._menu_tree())

        self.assertEqual([item['MenuAdi'] for item in result], ['Eski Menü'])


if __name__ == '__main__':
    unittest.main()
