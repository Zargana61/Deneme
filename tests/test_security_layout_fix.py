import sys
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import app as app_module


def build_app():
    application = app_module.create_app()
    application.config.update(TESTING=True, SECRET_KEY="test-secret")
    return application


def set_session(client, username, yetki_kodu="USER"):
    with client.session_transaction() as current:
        current.clear()
        current["user_id"] = 1
        current["kullanici_adi"] = username
        current["YetkiKodu"] = yetki_kodu
        current["adsoyad"] = username


def run():
    application = build_app()
    patches = [
        patch.object(app_module, "get_db_connection", return_value=None),
        patch.object(app_module, "get_sidebar_menu", return_value=[]),
        patch("stok.routes.get_all_stok_kartlari", return_value=[]),
        patch("cari.routes.get_all_cari_kartlari", return_value=[]),
        patch("cari.routes.get_helper_data", return_value={}),
        patch("adminpanel.routes.get_db_connection", return_value=None),
    ]

    for item in patches:
        item.start()
    try:
        with application.test_client() as client:
            anonymous = client.get("/stok/")
            assert anonymous.status_code == 302
            assert "/auth/login" in anonymous.headers["Location"]

            set_session(client, "mehmet", "USER")
            stock = client.get("/stok/")
            assert stock.status_code == 302
            assert stock.headers["Location"].endswith("/dashboard")

            cari = client.get("/cari/")
            assert cari.status_code == 302
            assert cari.headers["Location"].endswith("/dashboard")

            admin_bypass = client.get("/admin/")
            assert admin_bypass.status_code == 302
            assert admin_bypass.headers["Location"].endswith("/dashboard")

            # Yönetim erişiminin kaynağı kullanıcı adı değil, DB'den gelen
            # YetkiKodu'dur. Bu nedenle ADMIN rolü verilen bir hesap yönetim
            # paneline erişebilir.
            set_session(client, "mehmet", "ADMIN")
            role_code_admin = client.get("/admin/")
            assert role_code_admin.status_code == 200
            assert "admin-sidebar" in role_code_admin.get_data(as_text=True)

            # Gerçek ADMIN normal ERP modüllerini açabilmeli; modül admin
            # shell'i değil, normal ERP shell'ini kullanmalıdır.
            admin_stock = client.get("/stok/")
            assert admin_stock.status_code == 200
            assert "admin-sidebar" not in admin_stock.get_data(as_text=True)
            assert "admin-container" not in admin_stock.get_data(as_text=True)

            admin_dashboard = client.get("/dashboard")
            assert admin_dashboard.status_code == 200
            assert "admin-sidebar" not in admin_dashboard.get_data(as_text=True)
            assert "admin-container" not in admin_dashboard.get_data(as_text=True)
    finally:
        for item in reversed(patches):
            item.stop()


if __name__ == "__main__":
    run()
    print("security/layout checks: OK")
