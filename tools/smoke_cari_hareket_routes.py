import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bs4 import BeautifulSoup

from app import create_app

app = create_app()
app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
client = app.test_client()
with client.session_transaction() as session:
    session["user_id"] = 1
    session["kullanici_adi"] = "admin"
    session["YetkiKodu"] = "ADMIN"
    session["adsoyad"] = "Test Kullanıcı"

endpoints = {rule.endpoint for rule in app.url_map.iter_rules()}
assert "cari.hareketler_duzenle" in endpoints
assert "cari.hareketler_update" in endpoints
assert "cari.hareketler_delete" in endpoints
assert "cari.ekstre" in endpoints
assert "cari.ekstre_export" in endpoints
assert "cari.ekstre_email" in endpoints

for url in ("/cari/hareketler/", "/cari/hareketler/tekli", "/cari/hareketler/toplu"):
    response = client.get(url)
    assert response.status_code == 200, (url, response.status_code, response.data[:500])
    assert b"Cari" in response.data

bulk_response = client.get("/cari/hareketler/toplu")
bulk_soup = BeautifulSoup(bulk_response.data, "html.parser")
assert bulk_soup.select_one("[data-bulk-entry]") is not None
row_template = bulk_soup.select_one("#bulkRowTemplate")
assert row_template is not None
assert row_template.select_one("tr.bulk-entry-row") is not None
assert b"cari-hareketler.js?v=20260820-4" in bulk_response.data
bulk_script = (Path(__file__).resolve().parents[1] / "static/js/cari-hareketler.js").read_text(encoding="utf-8")
assert "const body = qs('#bulkRowsBody', root); const template = qs('#bulkRowTemplate');" in bulk_script
assert "const defaultStatus = ['TAHSILAT', 'TEDIYE'].includes(typeSelect.value) ? 'TAMAMLANDI' : 'BEKLEMEDE';" in bulk_script
print("route_templates_ok")
