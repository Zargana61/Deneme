import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cari import doviz_services, hareket_services, services as cari_services
from cari.hareket_services import _normalise_payload, _resolve_currency_and_rate


original_services_db = cari_services.get_db_connection
original_movement_db = hareket_services.get_db_connection
original_get_rates = doviz_services.get_tcmb_rates
original_sync_rates = doviz_services.sync_tcmb_rates
original_query_rates = doviz_services._query_rows
try:
    cari_services.get_db_connection = lambda: None
    hareket_services.get_db_connection = lambda: None
    assert any(row["dovizKodu"] == "USD" for row in cari_services.get_helper_data()["dovizler"])
    assert any(row["dovizKodu"] == "USD" for row in hareket_services.get_hareket_form_data()["dovizler"])
finally:
    cari_services.get_db_connection = original_services_db
    hareket_services.get_db_connection = original_movement_db

try:
    doviz_services.get_tcmb_rates = lambda *args, **kwargs: [{
        "dovizKodu": "USD",
        "kurTarihi": "2026-08-20",
        "birim": "1",
        "forexSatis": "47.9504",
        "forexAlis": "47.8642",
    }]
    usd_rate = doviz_services.get_rate("USD", "2026-08-20", "FOREX_SELLING")
    assert usd_rate.get("success") is True and str(usd_rate.get("kur")) == "47.9504"

    doviz_services.get_tcmb_rates = lambda *args, **kwargs: []
    doviz_services._query_rows = lambda *args, **kwargs: []
    doviz_services.sync_tcmb_rates = lambda *args, **kwargs: {"error": "Tbl_126_DovizKur tablosu bulunamadı.", "error_code": "MIGRATION_REQUIRED"}
    diagnostic_rate = doviz_services.get_rate("USD", "2026-08-20", "FOREX_SELLING")
    assert diagnostic_rate.get("error_code") == "MIGRATION_REQUIRED"
finally:
    doviz_services.get_tcmb_rates = original_get_rates
    doviz_services.sync_tcmb_rates = original_sync_rates
    doviz_services._query_rows = original_query_rates

invoice = _normalise_payload({
    "cariID": 10,
    "belgeTipi": "FATURA",
    "faturaTipi": "Alış",
    "tutar": "100,00",
})
assert invoice["belgeAltTipi"] == "ALIS_FATURA"
assert invoice["bakiyeEtkisi"] == "ALACAK"

try:
    original_movement_rate = hareket_services.get_rate
    hareket_services.get_rate = lambda currency, target_date=None, rate_type="FOREX_SELLING": {
        "success": True, "kurID": 99, "kurTarihi": date(2026, 8, 20), "dovizKodu": currency,
        "kur": Decimal("47.9504"), "kurBirim": Decimal("1"), "kurTuru": rate_type,
    }
    usd_payload = _normalise_payload({"cariID": 10, "belgeTipi": "TAHSILAT", "tutar": "10,00"})
    resolved = _resolve_currency_and_rate(usd_payload, {"dovizCinsi": "USD"})
    assert resolved["success"] is True
    assert usd_payload["dovizCinsi"] == "USD"
    assert usd_payload["tutarTL"] == Decimal("479.50")
finally:
    hareket_services.get_rate = original_movement_rate

try:
    original = doviz_services.get_tcmb_rates
    doviz_services.get_tcmb_rates = lambda target_date=None, currency=None: [{
        "kurID": 12,
        "kurTarihi": date(2026, 8, 20),
        "dovizKodu": "JPY",
        "birim": Decimal("100"),
        "forexSatis": Decimal("30.0000"),
    }]
    rate = doviz_services.get_rate("JPY", "2026-08-20", "FOREX_SELLING")
    assert rate["success"] is True
    assert rate["kur"] == Decimal("0.3000")
    assert rate["kurBirim"] == Decimal("100")
finally:
    doviz_services.get_tcmb_rates = original

print("fx_belge_validation_ok")
