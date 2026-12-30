# -*- coding: utf-8 -*-
import unittest
from pathlib import Path


class CariListScrollLayoutTests(unittest.TestCase):
    """Cari listesi: sayfalama yok; tablo kendi icinde kayar, sayfa sabit kalir."""

    @classmethod
    def setUpClass(cls):
        cls.index = Path("cari/templates/cari/index.html").read_text(encoding="utf-8")
        cls.css = Path("static/css/cariindex.css").read_text(encoding="utf-8")

    def test_sayfalama_kaldirildi(self):
        for marker in (
            "cari-pagination",
            "cariPaginationInfo",
            "cariPagePrev",
            "cariPageNext",
            "cariPageSize",
            "renderPagination",
            "currentPage",
        ):
            self.assertNotIn(marker, self.index, marker)
            self.assertNotIn(marker, self.css, marker)

    def test_filtre_tum_satirlari_gosterir(self):
        self.assertIn("const applyFilters = () => {", self.index)
        self.assertIn("const visibleSet = new Set(visibleRows);", self.index)
        self.assertIn("rows.forEach(row => { row.style.display = visibleSet.has(row) ? '' : 'none'; });", self.index)
        self.assertNotIn("applyFilters(true)", self.index)

    def test_tablo_ic_kaydirma_ve_yapiskan_baslik(self):
        for marker in (
            ".cari-page { display: flex; flex-direction: column; gap: 10px; min-width: 0; height: 100%; min-height: 0;",
            ".cari-content-layout { display: flex; flex: 1 1 auto; min-height: 0; min-width: 0; }",
            ".cari-table-container { flex: 1 1 auto; min-height: 0; min-width: 0; overflow: auto;",
            "#cariTable th { position: sticky; top: 0; z-index: 2;",
        ):
            self.assertIn(marker, self.css, marker)

    def test_dar_ekranda_ic_kaydirma_kapanir(self):
        self.assertIn(".cari-page { height: auto; }", self.css)
        self.assertIn(".cari-table-container { overflow-x: auto; overflow-y: visible; }", self.css)
        self.assertIn("#cariTable th { position: static; }", self.css)

    def test_filtre_sayaci_ve_disa_aktarma_korunur(self):
        self.assertIn('id="cariResultCount"', self.index)
        self.assertIn("syncExportLinks();", self.index)
        for marker in ("cariExportCsv", "cariExportXlsx"):
            self.assertIn(marker, self.index, marker)

    def test_siralama_filtreyi_bozmaz(self):
        self.assertIn("rows.forEach(row => sortBody.appendChild(row));", self.index)
        self.assertIn("th.addEventListener('click', sortByColumn);", self.index)


if __name__ == "__main__":
    unittest.main()
