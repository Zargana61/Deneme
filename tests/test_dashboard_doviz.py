# -*- coding: utf-8 -*-
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from cari import doviz_services as ds


class _FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.executed = []

    def execute(self, sql, params=None):
        self.executed.append((sql, params))

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def close(self):
        pass


class _FakeConn:
    def __init__(self, rows):
        self.cursor_obj = _FakeCursor(rows)

    def cursor(self, dictionary=True):
        return self.cursor_obj

    def close(self):
        pass


class DovizKurSeriTests(unittest.TestCase):
    """get_rate_series: dashboard grafigi icin aylik/yillik seri sozlesmesi."""

    def test_monthly_series_returns_daily_points(self):
        rows = [
            {"kurTarihi": date(2026, 12, 24), "deger": Decimal("51.5072")},
            {"kurTarihi": date(2026, 12, 25), "deger": Decimal("51.5492")},
        ]
        with patch.object(ds, "get_db_connection", return_value=_FakeConn(rows)):
            result = ds.get_rate_series("USD", "aylik", "2026-12-25")
        self.assertTrue(result["success"])
        self.assertEqual(result["period"], "aylik")
        self.assertEqual(result["labels"], ["24", "25"])
        self.assertEqual(result["values"], [51.5072, 51.5492])
        self.assertEqual(result["last"], 51.5492)
        self.assertEqual(result["min"], 51.5072)
        self.assertEqual(result["max"], 51.5492)
        self.assertIn("günlük kur", result["meta"])
        self.assertEqual(result["count"], 2)

    def test_yearly_series_returns_twelve_month_buckets(self):
        rows = [
            {"ay": 1, "deger": Decimal("48.1000")},
            {"ay": 12, "deger": Decimal("51.2000")},
        ]
        with patch.object(ds, "get_db_connection", return_value=_FakeConn(rows)):
            result = ds.get_rate_series("USD", "yillik", "2026-12-25")
        self.assertTrue(result["success"])
        self.assertEqual(result["period"], "yillik")
        self.assertEqual(len(result["labels"]), 12)
        self.assertEqual(result["labels"][0], "Oca")
        self.assertEqual(result["labels"][-1], "Ara")
        self.assertEqual(len(result["values"]), 12)
        self.assertIsNone(result["values"][5])
        self.assertEqual(result["values"][0], 48.1)
        self.assertEqual(result["values"][11], 51.2)
        self.assertEqual(result["count"], 2)
        self.assertIn("12 aylık", result["meta"])

    def test_unknown_period_defaults_to_monthly(self):
        with patch.object(ds, "get_db_connection", return_value=_FakeConn([])):
            result = ds.get_rate_series("USD", "bilinmeyen", "2026-12-25")
        self.assertTrue(result["success"])
        self.assertEqual(result["period"], "aylik")
        self.assertEqual(result["values"], [])
        self.assertIsNone(result["last"])

    def test_db_unavailable_returns_error(self):
        with patch.object(ds, "get_db_connection", return_value=None):
            result = ds.get_rate_series("USD", "aylik", "2026-12-25")
        self.assertFalse(result["success"])
        self.assertIn("Veritabanı", result["error"])


class DashboardDovizWidgetTests(unittest.TestCase):
    """Dashboard sag alt kose doviz karti + modal sozlesmesi."""

    @classmethod
    def setUpClass(cls):
        cls.template = Path("templates/dashboard/index.html").read_text(encoding="utf-8")
        cls.css = Path("static/css/carikur.css").read_text(encoding="utf-8")
        cls.js = Path("static/js/dashboard-doviz.js").read_text(encoding="utf-8")
        cls.modal_js = Path("static/js/cari-hareketler.js").read_text(encoding="utf-8")

    def test_template_has_widget_and_modal(self):
        for marker in (
            "data-dash-rate",
            "dashRateChart",
            "dashRateCurrency",
            'data-rate-period="aylik"',
            'data-rate-period="yillik"',
            "Günlük Döviz Girişi",
            "data-rate-board-open",
            "data-rate-series-url",
            "_doviz_kur_modal.html",
            "dashboard-doviz.js",
            "cari-hareketler.js",
            "carikur.css",
        ):
            self.assertIn(marker, self.template, marker)

    def test_css_has_widget_styles(self):
        for marker in (
            ".dash-rate-wrap { margin-top: auto;",
            ".dash-rate-card {",
            ".dash-rate-chart { height: 118px;",
            ".dash-rate-tab.is-active",
            ".rate-board-modal.is-open { display: flex; }",
        ):
            self.assertIn(marker, self.css, marker)

    def test_chart_js_contract(self):
        for marker in (
            "data-dash-rate",
            "rateSeriesUrl",
            "doviz-kurlari-kaydedildi",
            "kapsam",
            "dovizKodu",
            "polyline",
            "data.labels",
            "<text ",
            "text-anchor",
            "yearly || total <= 10 ? 1 : Math.ceil(total / 8)",
        ):
            self.assertIn(marker, self.js, marker)

    def test_modal_root_init_in_shared_js(self):
        self.assertIn("[data-rate-board-root]", self.modal_js)

    def test_series_api_requires_login(self):
        from app import app

        app.config.update(TESTING=True)
        with app.test_client() as client:
            response = client.get("/cari/doviz/api/seri?dovizKodu=USD&kapsam=aylik", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth/login", response.headers["Location"])


if __name__ == "__main__":
    unittest.main()
