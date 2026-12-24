import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cari.hareket_services import _normalise_payload, _validate_payload

payload = _normalise_payload({
    "cariID": 1,
    "belgeTipi": "FATURA",
    "hareketTarihi": "2026-08-20",
    "lines": [{"urunHizmetAdi": "Ürün", "miktar": "2", "birimFiyat": "100,00", "kdvOrani": "20"}],
})
assert payload["tutar"] == 240
assert _validate_payload(payload) is None
print("syntax_and_payload_ok")
