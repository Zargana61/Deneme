from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ModelhaneUiContractTests(unittest.TestCase):
    def read(self, relative_path):
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_model_list_uses_inline_brand_season_format(self):
        template = self.read("modelhane/templates/modelhane/index.html")
        self.assertIn('class="model-brand-season"', template)
        self.assertIn("{% if marka and sezon %} - {% endif %}", template)
        self.assertNotIn("<br><small>{{ model.Sezon", template)

    def test_model_detail_contains_two_step_variant_flow(self):
        template = self.read("modelhane/templates/modelhane/detay.html")
        for fragment in (
            "Model + Renk",
            "Model + Renk + Beden",
            'name="variant_mode"',
            'id="modelColorForm"',
            'id="modelSkuMatrixForm"',
            'id="matrixPreview"',
            'name="matrix_pairs"',
            'class="variant-matrix-table"',
            'class="matrix-cell-mark"',
            "data-model-code=",
            "model-support-grid",
            "Model görseli",
        ):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, template)

    def test_model_detail_sku_query_exposes_template_key(self):
        services = self.read("modelhane/services.py")
        self.assertIn("sku.SKU_Kodu AS SKU", services)


if __name__ == "__main__":
    unittest.main()
