import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app

app = create_app()
app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
client = app.test_client()
with client.session_transaction() as session:
    session["user_id"] = 1
    session["kullanici_adi"] = "admin"
    session["YetkiKodu"] = "ADMIN"
    session["adsoyad"] = "Test Kullanıcı"

with patch("cari.doviz_routes.get_rate", return_value={
    "success": True,
    "kurID": 1,
    "kurTarihi": "2026-08-20",
    "dovizKodu": "USD",
    "kur": "47.9504",
    "kurBirim": "1",
    "kurTuru": "FOREX_SELLING",
}):
    response = client.get("/cari/doviz/api/kur?dovizKodu=USD&tarih=2026-08-20")
    assert response.status_code == 200, response.data
    body = response.get_json()
    assert body["success"] is True
    assert body["dovizKodu"] == "USD"

print("doviz_routes_ok")
