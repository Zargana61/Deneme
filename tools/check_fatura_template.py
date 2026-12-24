from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app import app  # noqa: E402


fatura = {
    "fatura_no": "FAT-TEST-001",
    "tip": "Satış",
    "cari": "Örnek Firma",
    "tarih": "2026-08-19",
    "toplam": 1000.0,
    "durum": "Beklemede",
    "fatura_adresi": {"adresDetay": "Merkez Mah. No: 1", "il": "Trabzon", "pk": "61080"},
    "cari_snapshot": {
        "cari": {
            "cariUnvan": "Örnek Firma",
            "vergiDairesi": "Ortahisar",
            "vergiNo": "1234567890",
            "dovizCinsi": "TRY",
        },
        "faturaAdresi": {"adresDetay": "Merkez Mah. No: 1", "il": "Trabzon", "pk": "61080"},
    },
}

with app.test_request_context("/fatura/detay/1"):
    html = app.jinja_env.get_template("fatura/detay.html").render(fatura=fatura)
    assert "Belge Anındaki Cari Bilgileri" in html
    assert "Snapshot Adresi" in html
    print(f"FATURA_RENDER_OK bytes={len(html)}")
