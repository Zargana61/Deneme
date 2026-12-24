import sys
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from cari.ekstre_services import _build_report, build_export

app = create_app()
app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
client = app.test_client()
with client.session_transaction() as session:
    session["user_id"] = 1
    session["kullanici_adi"] = "admin"
    session["YetkiKodu"] = "ADMIN"
    session["adsoyad"] = "Test Kullanıcı"

report = _build_report(
    {"cariID": 7, "cariKod": "MUS-000007", "firmaAdi": "Örnek Firma", "cariTipAdi": "Müşteri", "dovizCinsi": "TRY"},
    [{"hareketID": 1, "hareketTarihi": date(2026, 1, 10), "belgeTipi": "FATURA", "belgeAltTipi": "SATIS_FATURA", "belgeNo": "F-001", "borcAlacak": "B", "bakiyeEtkisi": "BORC", "tutarTL": Decimal("100"), "durum": "TAMAMLANDI"}],
    {"borc": Decimal("0"), "alacak": Decimal("0")},
    date(2026, 1, 1), date(2026, 1, 31),
)
result = {"success": True, "report": report}
with patch("cari.routes.get_cari_ekstre", return_value=result):
    response = client.get("/cari/ekstre/7?baslangic=2026-01-01&bitis=2026-01-31")
    assert response.status_code == 200, response.data[:1000]
    assert "Aylara Göre Hareket Özeti" in response.get_data(as_text=True)
    assert "Standart ekstre" in response.get_data(as_text=True)
    assert "E-posta" in response.get_data(as_text=True)
    export_response = client.get("/cari/ekstre/7/export/csv?baslangic=2026-01-01&bitis=2026-01-31")
    assert export_response.status_code == 200
    assert export_response.mimetype == "text/csv"
    assert "Cari Ekstresi" in export_response.get_data(as_text=True)
    with client.session_transaction() as session:
        csrf_token = session.get("_csrf_token", "")
    with patch("cari.routes.send_report_email", return_value={"success": True, "message": "Gönderildi."}):
        email_response = client.post("/cari/ekstre/7/email", json={"email": "finance@example.com", "format": "xlsx"}, headers={"X-CSRF-Token": csrf_token})
        assert email_response.status_code == 200, email_response.get_data(as_text=True)
        assert email_response.get_json()["success"] is True

print("cari_ekstre_template_ok")
