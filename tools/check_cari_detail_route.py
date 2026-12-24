from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402

CARI = {
    "cariID": 7, "cariKod": "CR-0007", "cariTipAdi": "Müşteri", "sahisMi": 0,
    "firmaAdi": "Örnek Firma Ltd.", "vergiNo": "1234567890", "vergiMukellefiMi": 1,
    "vergiStatusu": "Normal", "kdvIstisnaMi": 0, "tevkifatMi": 0, "durum": 1,
    "riskLimiti": "1000.00", "vadeGunu": 30, "dovizCinsi": "TRY",
}
HELPERS = {"cari_tipleri": [], "adres_tipleri": [], "iletisim_tipleri": [], "ulkeler": [], "dovizler": [], "odeme_tipleri": [], "odeme_sekilleri": [], "personeller": []}

with patch("cari.routes.get_cari_detay", return_value=CARI), \
     patch("cari.routes.get_helper_data", return_value=HELPERS), \
     patch("cari.routes.get_cari_addresses", return_value={"success": True, "addresses": []}), \
     patch("cari.routes.get_cari_communications", return_value={"success": True, "communications": []}), \
     patch("cari.routes.get_cari_change_history", return_value={"success": True, "history": []}), \
     patch("cari.routes._can_write_cari", return_value=True):
    with app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["kullanici_adi"] = "admin"
            session["YetkiKodu"] = "ADMIN"
        response = client.get("/cari/detay/7")
        assert response.status_code == 200, response.data.decode("utf-8", errors="replace")[:2000]
        assert "Kimlik ve Vergi Bilgileri" in response.get_data(as_text=True)
        print("CARI_DETAIL_ROUTE_OK status=200")

with patch("cari.routes.get_cari_detay", return_value=CARI), \
     patch("cari.routes.get_helper_data", return_value=HELPERS), \
     patch("cari.routes.get_cari_addresses", side_effect=RuntimeError("adres tablosu yok")), \
     patch("cari.routes.get_cari_communications", return_value=None), \
     patch("cari.routes.get_cari_change_history", return_value={"success": False, "error": "Audit migrationı uygulanmamış."}), \
     patch("cari.routes._can_write_cari", return_value=False):
    with app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 2
            session["kullanici_adi"] = "user"
            session["YetkiKodu"] = "USER"
        response = client.get("/cari/detay/7")
        assert response.status_code == 200, response.data.decode("utf-8", errors="replace")[:2000]
        html = response.get_data(as_text=True)
        assert "Adresler şu anda yüklenemedi." in html
        assert "Audit migrationı uygulanmamış." in html
        print("CARI_DETAIL_DEGRADED_ROUTE_OK status=200")
