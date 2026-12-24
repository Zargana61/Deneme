from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from app import app  # noqa: E402
from shared.helpers import csrf_token  # noqa: E402

cari = {
    "cariID": 7,
    "cariKod": "CR-0007",
    "cariTipAdi": "Müşteri",
    "sahisMi": 0,
    "firmaAdi": "Örnek Firma Ltd.",
    "ulkeAdi": "Türkiye",
    "vergiDairesi": "Ortahisar",
    "vergiNo": "1234567890",
    "vergiMukellefiMi": 1,
    "vergiStatusu": "Normal",
    "kdvIstisnaMi": 1,
    "kdvIstisnaKodu": "301",
    "tevkifatMi": 1,
    "tevkifatKodu": "7/10",
    "eFaturaMusterisiMi": 1,
    "eFaturaEtiketi": "urn:mail:ornek@test.local",
    "riskLimiti": "100000.00",
    "vadeGunu": 30,
    "dovizCinsi": "TRY",
    "dovizAdi": "Türk Lirası",
    "odemeTipAdi": "Vadeli",
    "odemeSekliAdi": "Havale",
    "plasiyerAd": "Ayşe",
    "plasiyerSoyad": "Yılmaz",
    "durum": 1,
    "sonDegisiklikNedeni": "Vergi statüsü güncellendi",
    "aciklama": "Detay render kontrolü",
}
addresses = [{
    "adresTipAdi": "Fatura Adresi", "adresBaslik": "Merkez", "adresDetay": "Merkez Mah. No: 1",
    "il": "Trabzon", "pk": "61080", "varsayilanMi": 1,
}]
communications = [{
    "iletisimTipAdi": "E-posta", "iletisimAciklama": "test@example.com", "varsayilanMi": 1,
}]
history = [{
    "olusturmaTarihi": "2026-08-20 10:00:00", "islemTipi": "UPDATE", "kullaniciID": 1,
    "degisiklikNedeni": "Vergi statüsü güncellendi", "eskiDegerlerJSON": "{}", "yeniDegerlerJSON": "{}",
}]

with app.test_request_context("/cari/detay/7"):
    html = app.jinja_env.get_template("cari/detay.html").render(
        cari=cari,
        addresses=addresses,
        communications=communications,
        history=history,
        detail_warnings=[],
        can_write=True,
        csrf_token=csrf_token,
    )
    for marker in ("Kimlik ve Vergi Bilgileri", "Adresler", "İletişim Bilgileri", "Değişiklik Geçmişi", "KDV İstisnası", "Tevkifat"):
        assert marker in html, marker
    print(f"CARI_DETAIL_RENDER_OK bytes={len(html)}")
