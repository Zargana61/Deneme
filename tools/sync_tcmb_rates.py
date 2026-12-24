import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cari.doviz_services import serialise_rate, sync_tcmb_rates


if __name__ == "__main__":
    result = sync_tcmb_rates()
    print(serialise_rate(result))
    raise SystemExit(0 if result.get("success") else 1)
