import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cari.doviz_services import _fetch_xml, _parse_xml

raw, url = _fetch_xml(None)
parsed = _parse_xml(raw, url)
assert parsed.get("success") is True, parsed
codes = {row["dovizKodu"] for row in parsed["rows"]}
assert "USD" in codes, codes
assert "TRY" in codes, codes
print(f"tcmb_source_ok {parsed['kurTarihi']} {len(parsed['rows'])} {url}")
