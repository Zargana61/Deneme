# -*- coding: utf-8 -*-
import unittest
from pathlib import Path


class CariListPaginationContractTests(unittest.TestCase):
    """Cari listesi sayfalama (istemci tarafli) sablon sozlesmesi."""

    @classmethod
    def setUpClass(cls):
        cls.index = Path("cari/templates/cari/index.html").read_text(encoding="utf-8")
        cls.css = Path("static/css/cariindex.css").read_text(encoding="utf-8")

    def test_pagination_controls_exist(self):
        for marker in (
            "cariPaginationInfo",
            "cariPagePrev",
            "cariPageNext",
            "cariPageSize",
            "cari-pagination",
        ):
            self.assertIn(marker, self.index, marker)

    def test_page_size_options(self):
        for value in ('value="25" selected', 'value="50"', 'value="100"'):
            self.assertIn(value, self.index, value)

    def test_pagination_js_contract(self):
        for marker in (
            "const renderPagination = () => {",
            "const applyFilters = (keepPage = false) => {",
            "pageSizeSelect.addEventListener('change'",
            "pagePrev.addEventListener('click'",
            "pageNext.addEventListener('click'",
            "applyFilters(true);",
        ):
            self.assertIn(marker, self.index, marker)

    def test_pagination_styles_exist(self):
        for marker in (".cari-pagination ", ".cari-pagination__btn", ".cari-page .cari-pagination select"):
            self.assertIn(marker, self.css, marker)


if __name__ == "__main__":
    unittest.main()
