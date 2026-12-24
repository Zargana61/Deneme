import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from cari.hareket_services import BELGE_ALT_TIPLERI_FALLBACK, BELGE_TIPLERI, DURUM_LABELS, DOVIZLER_FALLBACK, FATURA_TIPLERI

app = create_app()
app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)

fake_detail = {
    "hareketID": 7,
    "cariID": 1,
    "belgeID": "H-7",
    "belgeTipi": "FATURA",
    "belgeAltTipi": "ALIS_FATURA",
    "belgeNo": "FAT-2026-0001",
    "hareketTarihi": date(2026, 8, 20),
    "borcAlacak": "A",
    "dovizCinsi": "USD",
    "kur": "47.9504",
    "kurBirim": "1",
    "kurID": 12,
    "kurTarihi": date(2026, 8, 20),
    "kurTuru": "FOREX_SELLING",
    "tutar": "1000.00",
    "tutarTL": "47950.40",
    "vadeTarihi": None,
    "durum": "BEKLEMEDE",
    "aciklama": "Test düzenleme",
    "belgeOzetJSONObj": {"faturaTipi": "Alış", "detay": {}},
    "detayJSONObj": {},
    "satirlar": [{
        "stokKodu": "STK-1", "urunHizmetAdi": "Test hizmet", "miktar": "2",
        "birim": "Adet", "birimFiyat": "100", "iskontoOrani": "0",
        "kdvOrani": "20", "aciklama": "",
    }],
}

form_data = {
    "cariler": [{"cariID": 1, "cariKod": "MUS-0001", "firmaAdi": "Test Cari", "durum": 1, "dovizCinsi": "USD"}],
    "dovizler": DOVIZLER_FALLBACK,
    "belge_tipleri": BELGE_TIPLERI,
    "belge_alt_tipleri": BELGE_ALT_TIPLERI_FALLBACK,
    "fatura_tipleri": FATURA_TIPLERI,
    "durumlar": DURUM_LABELS,
}

client = app.test_client()
with client.session_transaction() as session:
    session["user_id"] = 1
    session["kullanici_adi"] = "admin"
    session["YetkiKodu"] = "ADMIN"

with patch("cari.hareket_routes.get_cari_hareket_detay", return_value=fake_detail), patch("cari.hareket_routes.get_hareket_form_data", return_value=form_data):
    response = client.get("/cari/hareketler/duzenle/7")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Cari Hareket Düzenle" in html
    assert "Değişiklikleri Kaydet" in html
    assert "H-7" in html
    assert "Test hizmet" in html
    assert "data-update-url" in html

print("crud_edit_template_ok")
