from pathlib import Path
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402

CARIS = [
    {"cariID": 7, "cariKod": "CR-0007", "firmaAdi": "Örnek Firma Ltd.", "ad": "", "soyad": "", "vergiNo": "123", "vergiStatusu": "Normal"}
]
CONTACTS = [
    {"yetkiliID": 10, "cariID": 7, "ad": "Ayşe", "soyad": "Yılmaz", "unvan": "Muhasebe", "firmaAdi": "Örnek Firma Ltd.", "yetkiliIletisimID": 20, "kanalTipi": "EMAIL", "kanalDegeri": "ayse@example.com", "birincilMi": 1, "dogrulandiMi": 1}
]
MESSAGES = [
    {"mesajID": 1, "cariID": 7, "cariKod": "CR-0007", "firmaAdi": "Örnek Firma Ltd.", "konu": "Ekstre", "durum": "SENT", "aliciSayisi": 1, "ekSayisi": 0, "guncellemeTarihi": "2026-08-20"}
]
FIRMS = [{"cariID": 7, "cariKod": "CR-0007", "firmaAdi": "Örnek Firma Ltd.", "vergiNo": "123", "durum": 1, "yetkiliSayisi": 1, "genelIletisimSayisi": 2}]
FIRM_DETAIL = {"cariID": 7, "cariKod": "CR-0007", "firmaAdi": "Örnek Firma Ltd.", "vergiNo": "123", "vergiDairesi": "Şişli", "vergiStatusu": "Normal", "durum": 1, "adres": "Merkez adres", "il": "İstanbul"}
GENERAL_CONTACTS = [{"iletisimTipAdi": "E-posta", "iletisimAciklama": "info@example.com", "varsayilanMi": 1}]

with patch("maildesk.routes.get_maildesk_caris", return_value={"success": True, "caris": CARIS}), \
     patch("maildesk.routes.get_maildesk_contacts", return_value={"success": True, "contacts": CONTACTS}), \
     patch("maildesk.routes.get_maildesk_message_list", return_value={"success": True, "messages": MESSAGES, "folder": "SENT"}), \
     patch("maildesk.routes.get_maildesk_counts", return_value={"success": True, "counts": {"SENT": 1}}), \
     patch("maildesk.routes.get_firma_directory", return_value={"success": True, "firms": FIRMS}), \
     patch("maildesk.routes.get_firma_contact_detail", return_value={"success": True, "firma": FIRM_DETAIL, "general_communications": GENERAL_CONTACTS, "contacts": CONTACTS}):
    with app.test_client() as client:
        with client.session_transaction() as session:
            session["user_id"] = 1
            session["kullanici_adi"] = "admin"
            session["YetkiKodu"] = "ADMIN"
        response = client.get("/maildesk/")
        assert response.status_code == 200, response.data.decode("utf-8", errors="replace")[:3000]
        html = response.get_data(as_text=True)
        for marker in ("Parazit Mail Desk", "Yeni İleti", "Taslaklar", "Gönderilenler", "Firma Kontakları", "Ekstre"):
            assert marker in html, marker
        contacts_response = client.get("/maildesk/?view=contacts")
        assert contacts_response.status_code == 200, contacts_response.data.decode("utf-8", errors="replace")[:3000]
        contacts_html = contacts_response.get_data(as_text=True)
        for marker in ("Yeni Kayıt", "Yeni Firma Kontağı", "contactForm", "Kaydet", "contactDepartment", "Örnek Firma Ltd."):
            assert marker in contacts_html, marker
        detail_response = client.get("/maildesk/?view=firm&cariID=7")
        assert detail_response.status_code == 200, detail_response.data.decode("utf-8", errors="replace")[:3000]
        detail_html = detail_response.get_data(as_text=True)
        for marker in ("Genel İletişim Bilgileri", "Yetkili Kişiler", "Yeni İleti", "Merkez adres"):
            assert marker in detail_html, marker
        print("MAILDESK_TEMPLATE_OK status=200 contacts=200 firm=200")
