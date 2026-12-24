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
    session["_csrf_token"] = "test-csrf-token"

with patch(
    "maildesk.routes.set_maildesk_contact_verification",
    return_value={"success": True, "changed": True, "verified": True, "message": "İletişim kanalı doğrulandı."},
) as verify_service:
    response = client.post(
        "/maildesk/api/contacts/channels/9/verification",
        headers={"X-CSRF-Token": "test-csrf-token"},
        json={"verified": True, "reason": "Yetkili kullanıcı tarafından doğrulandı"},
    )
    assert response.status_code == 200
    assert response.get_json()["verified"] is True
    verify_service.assert_called_once_with(9, True, 1, "Yetkili kullanıcı tarafından doğrulandı")

template = (Path(__file__).resolve().parents[1] / "cari/templates/cari/detay.html").read_text(encoding="utf-8")
assert "data-contact-verification" in template
assert "api_verify_contact_channel" in template
assert "Doğrula" in template
assert "Doğrulama" in template

print("cari_verification_route_template_ok")
