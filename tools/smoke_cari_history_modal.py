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

fake_helpers = {
    "cari_tipleri": [], "iletisim_tipleri": [], "adres_tipleri": [], "ulkeler": [],
    "dovizler": [], "odeme_tipleri": [], "odeme_sekilleri": [], "personeller": [],
}
fake_cari = [{"cariID": 7, "cariKod": "MUS-000007", "firmaAdi": "Örnek Firma", "durum": 1, "eFaturaMusterisiMi": 0}]
with patch("cari.routes.get_all_cari_kartlari", return_value=fake_cari), patch("cari.routes.get_helper_data", return_value=fake_helpers), patch("cari.routes.get_lookup_definitions", return_value={}):
    response = client.get("/cari/")
    assert response.status_code == 200, response.data[:1000]
    html = response.get_data(as_text=True)
    for expected in ("cariHistoryModal", "cariHistoryDetailModal", "cari-history-intro", "Denetim kayıtları", "historyOperationLabel", "cari-history-detail-button"):
        assert expected in html, expected
    assert "cari-action-text" not in html
    assert "cari-history-code" not in html
    assert "cari-history-user" not in html
    assert "CONTACT_CHANNEL_VERIFY" not in html
    assert "CONTACT_PERSON_CREATE" not in html
    assert "openCariHistoryDetail" in html
    assert "cari-actions" in html
    assert "Cari Hareketler" in html
    assert "hareketler/?cariID=7" in html
    assert "cari-more-menu" not in html
    assert "Daha fazla işlem" not in html
    assert "Düzenle" in html and "Detay" in html
    order_tokens = ['title="Düzenle"', 'title="İletişim"', 'title="Cari Hareketler"', 'title="Ekstre"', 'title="Bakiye"', 'title="Değişiklik geçmişi"', 'title="Pasife Al"']
    positions = [html.index(token) for token in order_tokens]
    assert positions == sorted(positions), positions

print("cari_history_modal_template_ok")
