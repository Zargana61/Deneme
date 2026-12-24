from unittest.mock import patch

from app import create_app


def test_manual_contact_verification_route_calls_service():
    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = 7
        session["kullanici_adi"] = "yonetici"
        session["YetkiKodu"] = "ADMIN"
        session["_csrf_token"] = "test-csrf-token"

    result = {"success": True, "changed": True, "verified": True, "message": "İletişim kanalı doğrulandı."}
    with patch("maildesk.routes.set_maildesk_contact_verification", return_value=result) as service:
        response = client.post(
            "/maildesk/api/contacts/channels/11/verification",
            headers={"X-CSRF-Token": "test-csrf-token"},
            json={"verified": True, "reason": "Yetkili kullanıcı tarafından doğrulandı"},
        )

    assert response.status_code == 200
    assert response.get_json() == result
    service.assert_called_once_with(11, True, 7, "Yetkili kullanıcı tarafından doğrulandı")


def test_manual_contact_verification_route_rejects_read_only_user():
    app = create_app()
    app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
    client = app.test_client()
    with client.session_transaction() as session:
        session["user_id"] = 8
        session["kullanici_adi"] = "izleyici"
        session["YetkiKodu"] = "RAPOR"
        session["_csrf_token"] = "test-csrf-token"

    with patch("maildesk.routes.set_maildesk_contact_verification") as service:
        response = client.post("/maildesk/api/contacts/channels/11/verification", headers={"X-CSRF-Token": "test-csrf-token"}, json={"verified": True})

    assert response.status_code in {302, 401, 403}
    service.assert_not_called()
