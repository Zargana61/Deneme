from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class ResponsiveUiContractTests(unittest.TestCase):
    def read(self, relative_path):
        return (ROOT / relative_path).read_text(encoding="utf-8")

    def test_normal_layout_has_viewport_and_shared_responsive_css(self):
        layout = self.read("templates/layout.html")
        self.assertIn('name="viewport"', layout)
        self.assertIn("css/erp-responsive-system.css", layout)

    def test_base_layout_has_viewport_for_auth_screens(self):
        layout = self.read("templates/base.html")
        self.assertIn('name="viewport"', layout)

    def test_admin_layouts_have_viewport_and_shared_responsive_css(self):
        for relative_path in (
            "adminpanel/templates/adminpanel/layout_admin.html",
            "adminpanel/templates/adminpanel/layout_admin_new.html",
            "adminpanel/templates/adminpanel/layout_admin_pro.html",
        ):
            with self.subTest(relative_path=relative_path):
                layout = self.read(relative_path)
                self.assertIn('name="viewport"', layout)
                self.assertIn("css/erp-responsive-system.css", layout)

    def test_shared_css_covers_forms_tables_grids_and_breakpoints(self):
        css = self.read("static/css/erp-responsive-system.css")
        required_fragments = (
            ".content .form-control-pro",
            ".content .table-container",
            ".content .row",
            ".admin-content .form-control-pro",
            ".admin-content .table-container",
            ".admin-content .row",
            "@media (max-width: 1280px)",
            "@media (max-width: 900px)",
            "@media (max-width: 600px)",
            ".admin-container,\n    .admin-wrapper,\n    .main-wrapper:has(> .admin-sidebar) { flex-direction: column; }",
        )
        for fragment in required_fragments:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, css)


if __name__ == "__main__":
    unittest.main()
