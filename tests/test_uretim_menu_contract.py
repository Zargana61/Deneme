from pathlib import Path
import unittest
from unittest.mock import patch

from app import app
from shared.menu_service import build_menu_tree, menu_module_code


ROOT = Path(__file__).resolve().parents[1]


class UretimMenuContractTests(unittest.TestCase):
    def test_production_screens_render_when_permission_is_granted(self):
        app.config.update(TESTING=True)
        client = app.test_client()
        with client.session_transaction() as session:
            session['user_id'] = 9
            session['kullanici_adi'] = 'gurkan'
            session['YetkiKodu'] = 'USER'
        with patch('shared.helpers.has_permission', return_value=True):
            for path, marker in (
                ('/uretim/', 'Üretim'),
                ('/uretim/planlama/', 'Planlama'),
                ('/uretim/kesimhane/', 'Kesimhane'),
                ('/fason/', 'Fason'),
            ):
                with self.subTest(path=path):
                    response = client.get(path)
                    self.assertEqual(response.status_code, 200)
                    self.assertIn(marker, response.get_data(as_text=True))

    def test_production_routes_are_registered(self):
        rules = {rule.rule for rule in app.url_map.iter_rules()}
        self.assertIn('/uretim/', rules)
        self.assertIn('/uretim/planlama/', rules)
        self.assertIn('/uretim/kesimhane/', rules)
        self.assertIn('/fason/', rules)

    def test_production_children_map_to_uretim_permission(self):
        self.assertEqual(menu_module_code('/uretim/planlama/'), 'URETIM')
        self.assertEqual(menu_module_code('/uretim/kesimhane/'), 'URETIM')

    def test_menu_tree_supports_production_parent_and_children(self):
        tree = build_menu_tree([
            {'MenuID': 70, 'ParentMenuID': None, 'MenuAdi': 'Üretim', 'MenuKodu': 'URETIM', 'MenuUrl': '/uretim/', 'MenuIcon': 'fa-solid fa-gears', 'MenuSirasi': 70},
            {'MenuID': 71, 'ParentMenuID': 70, 'MenuAdi': 'Planlama', 'MenuKodu': 'URETIM_PLANLAMA', 'MenuUrl': '/uretim/planlama/', 'MenuIcon': 'fa-solid fa-list-check', 'MenuSirasi': 10},
            {'MenuID': 72, 'ParentMenuID': 70, 'MenuAdi': 'Kesimhane', 'MenuKodu': 'URETIM_KESIMHANE', 'MenuUrl': '/uretim/kesimhane/', 'MenuIcon': 'fa-solid fa-scissors', 'MenuSirasi': 20},
            {'MenuID': 73, 'ParentMenuID': 70, 'MenuAdi': 'Fason', 'MenuKodu': 'FASON', 'MenuUrl': '/fason/', 'MenuIcon': 'fa-solid fa-industry', 'MenuSirasi': 30},
        ])
        production = next(item for item in tree if item['MenuKodu'] == 'URETIM')
        self.assertEqual([item['MenuKodu'] for item in production['children']], ['URETIM_PLANLAMA', 'URETIM_KESIMHANE', 'FASON'])

    def test_menu_migration_does_not_create_new_table(self):
        migration = (ROOT / 'migrations/023_uretim_menu_hiyerarsisi.sql').read_text(encoding='utf-8')
        self.assertIn('Tbl_900_Menu', migration)
        self.assertIn("'URETIM_PLANLAMA'", migration)
        self.assertIn("'URETIM_KESIMHANE'", migration)
        self.assertNotIn('CREATE TABLE', migration.upper())


if __name__ == '__main__':
    unittest.main()
