from pathlib import Path
import re
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
from app import app
from flask import render_template

helpers = {
    "cari_tipleri": [{"cariTipID": 1, "cariTipAdi": "Müşteri"}],
    "adres_tipleri": [
        {"adresTipID": 1, "adresTipAdi": "Fatura Adresi"},
        {"adresTipID": 2, "adresTipAdi": "Sevkiyat Adresi"},
    ],
    "iletisim_tipleri": [
        {"iletisimTipID": 1, "iletisimAdi": "Telefon"},
        {"iletisimTipID": 2, "iletisimAdi": "E-posta"},
    ],
    "ulkeler": [{"ulkeID": 1, "ulkeAdi": "Türkiye"}],
    "odeme_tipleri": [{"odemeTipID": 1, "odemeTipAdi": "Peşin"}],
    "odeme_sekilleri": [{"odemeSekliID": 1, "odemeSekliAdi": "Nakit"}],
    "personeller": [{"personelID": 1, "adsoyad": "Test Personel"}],
    "dovizler": [{"dovizKodu": "TRY", "dovizAdi": "Türk Lirası"}],
}

with app.test_request_context("/cari/"):
    html = render_template(
        "cari/index.html",
        cariler=[],
        stats={"total": 0, "active": 0, "passive": 0, "e_invoice": 0},
        helpers=helpers,
        lookup_definitions={},
        can_write=True,
        can_add=True,
        can_update=True,
        can_delete=True,
    )

Path("/tmp/cari-rendered.html").write_text(html, encoding="utf-8")
scripts = re.findall(r"<script(?:\\s[^>]*)?>(.*?)</script>", html, flags=re.S)
if not scripts:
    raise SystemExit("inline script bulunamadı")
Path("/tmp/cari-inline.js").write_text(scripts[-1], encoding="utf-8")
print(f"RENDER_OK scripts={len(scripts)} bytes={len(html)}")
