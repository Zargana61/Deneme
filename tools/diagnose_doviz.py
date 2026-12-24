import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from database import get_db_connection

REQUIRED_TABLES = ["Tbl_125_DovizTipi", "Tbl_126_DovizKur", "Tbl_300_CariHareket", "Tbl_302_CariBelgeTipi"]
REQUIRED_COLUMNS = {
    "Tbl_300_CariHareket": [
        "belgeAltTipi", "dovizCinsi", "kur", "kurTarihi", "kurTuru",
        "kurBirim", "yerelTutar", "tutarTL", "kurID", "bakiyeEtkisi",
    ],
    "Tbl_125_DovizTipi": ["dovizKodu", "dovizSembol", "dovizAdi"],
    "Tbl_126_DovizKur": ["kurTarihi", "dovizKodu", "birim", "forexSatis"],
}


def main():
    conn = get_db_connection()
    if not conn:
        print(json.dumps({"success": False, "error": "Veritabanı bağlantısı kurulamadı."}, ensure_ascii=False, indent=2))
        return 2
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT DATABASE() AS dbName, VERSION() AS dbVersion")
        meta = cursor.fetchone() or {}
        cursor.execute(
            "SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN (%s,%s,%s,%s)",
            tuple(REQUIRED_TABLES),
        )
        tables = {row["TABLE_NAME"] for row in cursor.fetchall()}
        columns = {}
        for table, names in REQUIRED_COLUMNS.items():
            cursor.execute(
                "SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s",
                (table,),
            )
            available = {row["COLUMN_NAME"] for row in cursor.fetchall()}
            columns[table] = {name: name in available for name in names}
        cursor.execute("SELECT dovizKodu FROM Tbl_125_DovizTipi WHERE dovizKodu IN ('TRY','USD','EUR','GBP') ORDER BY dovizKodu")
        currencies = [row["dovizKodu"] for row in cursor.fetchall()]
        cursor.execute(
            "SELECT kurTarihi, dovizKodu, birim, forexSatis, efektifSatis, kaynak "
            "FROM Tbl_126_DovizKur WHERE dovizKodu='USD' ORDER BY kurTarihi DESC LIMIT 1"
        )
        latest_usd_rate = cursor.fetchone()
        report = {
            "success": True,
            "database": meta,
            "tables": {table: table in tables for table in REQUIRED_TABLES},
            "columns": columns,
            "seedCurrencies": currencies,
            "latestUsdRate": latest_usd_rate,
        }
        print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
        return 0 if all(report["tables"].values()) and all(all(item.values()) for item in columns.values()) and "USD" in currencies and latest_usd_rate else 1
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
