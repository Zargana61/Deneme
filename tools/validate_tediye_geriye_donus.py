import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cari.hareket_services import _normalise_payload, _validate_payload

base = {
    "cariID": 1,
    "belgeTipi": "TEDIYE",
    "belgeAltTipi": "NAKIT_TEDIYE",
    "hareketTarihi": "2025-01-15",
    "belgeNo": "TED-2025-001",
    "borcAlacak": "B",
    "tutar": "1250,50",
    "dovizCinsi": "TRY",
    "kurTarihi": "2025-01-15",
    "details": {"odemeKanali": "KASA", "islemNo": "KASA-001"},
}

payload = _normalise_payload(base)
assert payload["belgeTipi"] == "TEDIYE"
assert payload["lines"] == []
assert payload["tutar"] == 1250.50
assert payload["hareketTarihi"] == "2025-01-15"
assert payload["durum"] == "TAMAMLANDI"
assert _validate_payload(payload) is None

missing_channel = dict(base)
missing_channel["details"] = {}
assert "ödeme kanalı" in (_validate_payload(_normalise_payload(missing_channel)) or "").lower()

invoice = _normalise_payload({
    **base,
    "belgeTipi": "FATURA",
    "belgeAltTipi": "ALIS_FATURA",
    "faturaTipi": "Alış",
    "lines": [{"urunHizmetAdi": "Hammadde", "miktar": 2, "birimFiyat": 100, "kdvOrani": 20}],
})
assert len(invoice["lines"]) == 1
assert invoice["durum"] == "BEKLEMEDE"
assert _validate_payload(invoice) is None

status_cases = [
    ("TAHSILAT", "NAKIT_TAHSILAT", "TAMAMLANDI", {"odemeKanali": "KASA"}),
    ("TAHSILAT", "POS_TAHSILAT", "TAMAMLANDI", {"odemeKanali": "POS"}),
    ("TAHSILAT", "BANKA_TAHSILAT", "TAMAMLANDI", {"odemeKanali": "HAVALE"}),
    ("TEDIYE", "NAKIT_TEDIYE", "TAMAMLANDI", {"odemeKanali": "KASA"}),
    ("TEDIYE", "BANKA_TEDIYE", "TAMAMLANDI", {"odemeKanali": "HAVALE"}),
    ("CEK", "MUSTERI_CEK_GIRIS", "BEKLEMEDE", {"evrakNo": "CEK-001"}),
    ("SENET", "MUSTERI_SENET_GIRIS", "BEKLEMEDE", {"evrakNo": "SENET-001"}),
    ("KREDI", "KREDI_FINANSMAN", "BEKLEMEDE", {}),
]
for family, alt_code, expected_status, details in status_cases:
    case = _normalise_payload({
        **base,
        "belgeTipi": family,
        "belgeAltTipi": alt_code,
        "details": details,
    })
    assert case["durum"] == expected_status, (alt_code, case["durum"])
    assert _validate_payload(case) is None, (alt_code, _validate_payload(case))

print("tediye_geriye_donus_validation_ok")
