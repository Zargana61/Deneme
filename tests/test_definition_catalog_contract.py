import unittest
from pathlib import Path

from cari.services import LOOKUP_CATEGORIES, LOOKUP_CATEGORY_MAP, LOOKUP_DEFINITIONS, get_lookup_definition


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class DefinitionCatalogContractTests(unittest.TestCase):
    def test_existing_lookup_definitions_are_assigned_to_erp_categories(self):
        self.assertEqual(set(LOOKUP_CATEGORIES), {'cari', 'stok', 'fatura', 'sistem'})
        for lookup_key in LOOKUP_DEFINITIONS:
            metadata = get_lookup_definition(lookup_key)
            self.assertIn(metadata['categoryKey'], LOOKUP_CATEGORIES)
            self.assertTrue(metadata['categoryTitle'])
            self.assertTrue(metadata['categoryDescription'])
            self.assertTrue(metadata['categoryIcon'])

        self.assertEqual(LOOKUP_CATEGORY_MAP['cari_tipi'], 'cari')
        self.assertEqual(LOOKUP_CATEGORY_MAP['stok_gruplari'], 'stok')
        self.assertEqual(LOOKUP_CATEGORY_MAP['kdv_tanimlari'], 'fatura')
        self.assertEqual(LOOKUP_CATEGORY_MAP['belge_tipleri'], 'fatura')
        self.assertEqual(LOOKUP_CATEGORY_MAP['departmanlar'], 'sistem')

    def test_admin_definitions_templates_use_category_catalog(self):
        markers = (
            'definitionCategoryGrid',
            'definition-category-card',
            'categoryOrder',
            'categoryKey',
            'activeCategoryDescription',
            'activeCategoryLabel',
            'font-size:14px',
            'grid-template-columns:repeat(4',
        )
        for relative_path in (
            'adminpanel/templates/adminpanel/definitions.html',
            'templates/adminpanel/definitions.html',
        ):
            template = (PROJECT_ROOT / relative_path).read_text(encoding='utf-8')
            for marker in markers:
                self.assertIn(marker, template, relative_path)
            self.assertNotIn('textileKeys', template, relative_path)
            self.assertNotIn('Cari ve Sistem Tanımları', template, relative_path)
            self.assertNotIn('Tekstil Stok Tanımları', template, relative_path)

        active_template = (PROJECT_ROOT / 'templates/adminpanel/definitions.html').read_text(encoding='utf-8')
        blueprint_template = (PROJECT_ROOT / 'adminpanel/templates/adminpanel/definitions.html').read_text(encoding='utf-8')
        self.assertEqual(active_template, blueprint_template)


if __name__ == '__main__':
    unittest.main()
