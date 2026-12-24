import logging
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from database import get_db_connection
from mysql.connector import Error

logger = logging.getLogger(__name__)

TCMB_TODAY_URL = "https://www.tcmb.gov.tr/kurlar/today.xml"
TCMB_ARCHIVE_URL = "https://www.tcmb.gov.tr/kurlar/{yyyymm}/{ddmmyyyy}.xml"
RATE_FIELDS = {
    "FOREX_BUYING": "forexAlis",
    "FOREX_SELLING": "forexSatis",
    "EFFECTIVE_BUYING": "efektifAlis",
    "EFFECTIVE_SELLING": "efektifSatis",
    "PARITY": "parite",
}
RATE_LABELS = {
    "TRY": "Türk Lirası",
    "FOREX_BUYING": "TCMB Forex Alış",
    "FOREX_SELLING": "TCMB Forex Satış",
    "EFFECTIVE_BUYING": "TCMB Efektif Alış",
    "EFFECTIVE_SELLING": "TCMB Efektif Satış",
    "PARITY": "TCMB Parite",
}


def _close(cursor, conn):
    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            pass
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass


def _decimal(value):
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value).strip().replace(",", "."))
    except (InvalidOperation, TypeError, ValueError):
        return None


def _parse_date(value):
    if isinstance(value, date):
        return value
    raw = str(value or "").strip()[:10]
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return date.today()


def _source_url(target_date):
    target_date = _parse_date(target_date)
    if target_date == date.today():
        return TCMB_TODAY_URL
    return TCMB_ARCHIVE_URL.format(yyyymm=target_date.strftime("%Y%m"), ddmmyyyy=target_date.strftime("%d%m%Y"))


def _fetch_xml(target_date):
    url = _source_url(target_date)
    request = urllib.request.Request(url, headers={"User-Agent": "ParazitERP/1.0 exchange-rate-client"})
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            raw = response.read()
        return raw, url
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
        logger.warning("TCMB kuru alınamadı: %s", exc)
        return None, url


def _parse_xml(raw, source_url):
    if not raw:
        return {"error": "TCMB yanıtı boş döndü."}
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        logger.warning("TCMB XML ayrıştırılamadı: %s", exc)
        return {"error": "TCMB kur verisi okunamadı."}

    effective_date = _parse_date(root.attrib.get("Tarih") or root.attrib.get("Date"))
    rows = [{
        "dovizKodu": "TRY",
        "dovizAdi": "Türk Lirası",
        "birim": Decimal("1"),
        "forexAlis": Decimal("1"),
        "forexSatis": Decimal("1"),
        "efektifAlis": Decimal("1"),
        "efektifSatis": Decimal("1"),
        "parite": None,
    }]
    for node in root.findall("Currency"):
        code = (node.attrib.get("CurrencyCode") or "").strip().upper()
        if not code:
            continue
        rows.append({
            "dovizKodu": code,
            "dovizAdi": (node.findtext("Isim") or node.findtext("CurrencyName") or code).strip(),
            "birim": _decimal(node.findtext("Unit")) or Decimal("1"),
            "forexAlis": _decimal(node.findtext("ForexBuying")),
            "forexSatis": _decimal(node.findtext("ForexSelling")),
            "efektifAlis": _decimal(node.findtext("BanknoteBuying")),
            "efektifSatis": _decimal(node.findtext("BanknoteSelling")),
            "parite": _decimal(node.findtext("CrossRateUSD") or node.findtext("CrossRateOther")),
        })
    return {"success": True, "kurTarihi": effective_date, "rows": rows, "sourceUrl": source_url, "raw": raw.decode("utf-8", errors="replace")}


def _store_rows(parsed):
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        for row in parsed["rows"]:
            cursor.execute(
                """
                INSERT INTO Tbl_126_DovizKur
                    (kurTarihi, dovizKodu, dovizAdi, birim, forexAlis, forexSatis,
                     efektifAlis, efektifSatis, parite, kaynak, kaynakUrl, hamVeri)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'TCMB', %s, %s)
                ON DUPLICATE KEY UPDATE
                    dovizAdi=VALUES(dovizAdi), birim=VALUES(birim), forexAlis=VALUES(forexAlis),
                    forexSatis=VALUES(forexSatis), efektifAlis=VALUES(efektifAlis),
                    efektifSatis=VALUES(efektifSatis), parite=VALUES(parite),
                    kaynakUrl=VALUES(kaynakUrl), hamVeri=VALUES(hamVeri), cekilmeTarihi=CURRENT_TIMESTAMP
                """,
                (
                    parsed["kurTarihi"], row["dovizKodu"], row["dovizAdi"], row["birim"],
                    row["forexAlis"], row["forexSatis"], row["efektifAlis"], row["efektifSatis"],
                    row["parite"], parsed["sourceUrl"], parsed["raw"],
                ),
            )
        conn.commit()
        return {"success": True, "kurTarihi": parsed["kurTarihi"], "count": len(parsed["rows"]), "sourceUrl": parsed["sourceUrl"]}
    except Error as exc:
        conn.rollback()
        logger.exception("TCMB kurları saklanamadı", exc_info=exc)
        if getattr(exc, "errno", None) in (1054, 1146):
            return {"error": "Tbl_126_DovizKur tablosu bulunamadı. Önce düzeltilmiş 010_doviz_ve_belge_tipleri.sql migration’ını çalıştırın.", "error_code": "MIGRATION_REQUIRED"}
        return {"error": "TCMB kurları veritabanına kaydedilemedi.", "error_code": "DATABASE_ERROR"}
    finally:
        _close(cursor, conn)


def sync_tcmb_rates(target_date=None):
    parsed = _parse_xml(*_fetch_xml(_parse_date(target_date)))
    if not parsed.get("success"):
        return parsed
    return _store_rows(parsed)


def _query_rows(target_date, currency=None):
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    params = [_parse_date(target_date)]
    where = "kurTarihi<=%s"
    if currency:
        where += " AND dovizKodu=%s"
        params.append(str(currency).upper())
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            f"""
            SELECT kurID, kurTarihi, dovizKodu, dovizAdi, birim, forexAlis, forexSatis,
                   efektifAlis, efektifSatis, parite, kaynak, kaynakUrl
            FROM Tbl_126_DovizKur
            WHERE {where}
            ORDER BY kurTarihi DESC, dovizKodu
            """,
            tuple(params),
        )
        return cursor.fetchall()
    except Error as exc:
        logger.warning("Kur önbelleği okunamadı: %s", exc)
        return []
    finally:
        _close(cursor, conn)


def get_tcmb_rates(target_date=None, currency=None, refresh=False):
    target = _parse_date(target_date)
    rows = [] if refresh else _query_rows(target, currency)
    if not rows:
        sync_result = sync_tcmb_rates(target)
        if not sync_result.get("success"):
            # Arşiv XML’i hafta sonu/resmi tatil için bulunamazsa önceki
            # iş günlerinin arşivini sırayla dene; varsa önbelleğe de bak.
            for offset in range(1, 8):
                candidate = target - timedelta(days=offset)
                rows = _query_rows(candidate, currency)
                if rows:
                    break
                previous_sync = sync_tcmb_rates(candidate)
                if previous_sync.get("success"):
                    rows = _query_rows(candidate, currency)
                    if rows:
                        break
        else:
            rows = _query_rows(target, currency)
    return rows


def get_rate(currency, target_date=None, rate_type="FOREX_SELLING"):
    currency = str(currency or "TRY").upper()
    target = _parse_date(target_date)
    if currency == "TRY":
        return {"success": True, "kurID": None, "kurTarihi": target, "dovizKodu": "TRY", "kur": Decimal("1"), "kurBirim": Decimal("1"), "kaynakKur": Decimal("1"), "kurTuru": "TRY", "source": "SABIT"}
    rate_type = rate_type if rate_type in RATE_FIELDS else "FOREX_SELLING"
    rows = get_tcmb_rates(target, currency)
    row = next((item for item in rows if str(item.get("dovizKodu")).upper() == currency), None)
    if not row:
        # get_tcmb_rates liste sözleşmesini korur; burada ikinci deneme ile
        # eksik tablo/izin hatasını kullanıcıya kaybetmeden iletiyoruz.
        sync_result = sync_tcmb_rates(target)
        if not sync_result.get("success"):
            return {
                "error": sync_result.get("error") or f"{currency} için TCMB kuru alınamadı.",
                "error_code": sync_result.get("error_code") or "TCMB_SYNC_ERROR",
            }
        rows = _query_rows(target, currency)
        row = next((item for item in rows if str(item.get("dovizKodu")).upper() == currency), None)
    if not row:
        return {"error": f"{currency} için TCMB kuru bulunamadı.", "error_code": "RATE_NOT_FOUND"}
    value = row.get(RATE_FIELDS[rate_type]) or row.get("forexSatis") or row.get("forexAlis")
    if value in (None, ""):
        return {"error": f"{currency} için seçilen kur türünde değer bulunamadı."}
    quoted_value = Decimal(str(value))
    unit = Decimal(str(row.get("birim") or 1)) or Decimal("1")
    return {
        "success": True,
        "kurID": row.get("kurID"),
        "kurTarihi": row.get("kurTarihi") or target,
        "dovizKodu": currency,
        "kur": quoted_value / unit,
        "kurBirim": unit,
        "kaynakKur": quoted_value,
        "kurTuru": rate_type,
        "source": "TCMB",
    }


def serialise_rate(rate):
    result = dict(rate or {})
    for key, value in list(result.items()):
        if isinstance(value, (Decimal, date)):
            result[key] = str(value)
    return result
