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


def _rows_newest_date(rows):
    """Kur satirlarindaki en yeni tarihi dondurur."""
    newest = None
    for row in rows or []:
        value = row.get("kurTarihi")
        if isinstance(value, datetime):
            value = value.date()
        elif not isinstance(value, date):
            value = _parse_date(value)
        if newest is None or value > newest:
            newest = value
    return newest


def _query_latest_rows(target_date, currency=None):
    """Hedef tarihe en yakin (<= hedef) tek kur gunune ait satirlari dondurur."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    target = _parse_date(target_date)
    currency_code = str(currency or "").strip().upper() or None
    inner_params = [target]
    currency_sql = ""
    if currency_code:
        currency_sql = " AND dovizKodu=%s"
        inner_params.append(currency_code)
    outer_sql = " AND dovizKodu=%s" if currency_code else ""
    params = tuple(inner_params + ([currency_code] if currency_code else []))
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            f"""
            SELECT kurID, kurTarihi, dovizKodu, dovizAdi, birim, forexAlis, forexSatis,
                   efektifAlis, efektifSatis, parite, kaynak, kaynakUrl
            FROM Tbl_126_DovizKur
            WHERE kurTarihi = (
                SELECT MAX(kurTarihi) FROM Tbl_126_DovizKur WHERE kurTarihi <= %s{currency_sql}
            ){outer_sql}
            ORDER BY dovizKodu
            """,
            params,
        )
        return cursor.fetchall()
    except Error as exc:
        logger.warning("Kur önbelleği okunamadı: %s", exc)
        return []
    finally:
        _close(cursor, conn)


def get_tcmb_rates(target_date=None, currency=None, refresh=False):
    """Hedef gunun (yoksa en yakin onceki is gununun) kurlarini dondurur.

    Onbellekteki en yeni tarih hedef tarihten eskiyse TCMB senkronu denenir;
    senkron basarisiz olursa (hafta sonu/tatil/cevrimdisi) mevcut en yakin kayit
    kullanilir. Boylece gunluk kur her gun ilk istekte tazelenir.
    """
    target = _parse_date(target_date)
    if refresh:
        sync_result = sync_tcmb_rates(target)
        if sync_result.get("success"):
            rows = _query_latest_rows(target, currency)
            if rows:
                return rows
    rows = _query_latest_rows(target, currency)
    newest = _rows_newest_date(rows)
    if newest is not None and newest >= target:
        return rows
    # Onbellek bos ya da hedef gune gore bayat: TCMB arsivini/bugunu cek.
    sync_result = sync_tcmb_rates(target)
    if sync_result.get("success"):
        synced = _query_latest_rows(target, currency)
        if synced:
            return synced
    if rows:
        return rows
    # Onbellekte hic kayit yok: onceki is gunlerinin arsivini sirayla dene.
    for offset in range(1, 8):
        candidate = target - timedelta(days=offset)
        previous_sync = sync_tcmb_rates(candidate)
        if previous_sync.get("success"):
            previous = _query_latest_rows(candidate, currency)
            if previous:
                return previous
    return []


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
        rows = _query_latest_rows(target, currency)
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


def get_rate_board(target_date=None):
    """Doviz Kurlari ekrani icin hedef tarihe en yakin kurlari ve tazelik bilgisini dondurur."""
    target = _parse_date(target_date)
    rows = _query_latest_rows(target)
    newest = _rows_newest_date(rows)
    return {
        "success": True,
        "targetDate": target,
        "rows": rows,
        "kurTarihi": newest,
        "isFresh": bool(newest and newest >= target),
    }


AY_ADLARI = ("Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara")


def get_rate_series(currency="USD", period="aylik", reference_date=None):
    """Dashboard grafigi icin kur serisi dondurur.

    period='aylik'  -> referans ayindaki gunluk kurlar (gun bazli)
    period='yillik' -> referans yilindaki 12 ayin ortalama kuru
    """
    currency = str(currency or "USD").strip().upper()
    period_key = str(period or "aylik").strip().lower()
    period_key = "yillik" if period_key in {"yillik", "yıllık", "yearly", "year", "yil", "yıl"} else "aylik"
    ref = _parse_date(reference_date)
    conn = get_db_connection()
    if not conn:
        return {"success": False, "error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    value_expr = "COALESCE(NULLIF(forexSatis, 0), forexAlis)"
    try:
        cursor = conn.cursor(dictionary=True)
        if period_key == "aylik":
            month_start = ref.replace(day=1)
            next_month = (month_start.replace(day=28) + timedelta(days=4)).replace(day=1)
            month_end = next_month - timedelta(days=1)
            cursor.execute(
                f"""
                SELECT kurTarihi, {value_expr} AS deger
                FROM Tbl_126_DovizKur
                WHERE dovizKodu=%s AND kurTarihi BETWEEN %s AND %s
                  AND {value_expr} IS NOT NULL
                ORDER BY kurTarihi
                """,
                (currency, month_start, month_end),
            )
            rows = cursor.fetchall() or []
            labels = [row["kurTarihi"].strftime("%d") for row in rows]
            values = [round(float(row["deger"]), 4) for row in rows]
            meta = f"{ref.strftime('%m.%Y')} · günlük kur"
            last_date = rows[-1]["kurTarihi"].isoformat() if rows else ""
        else:
            cursor.execute(
                f"""
                SELECT MONTH(kurTarihi) AS ay, AVG({value_expr}) AS deger
                FROM Tbl_126_DovizKur
                WHERE dovizKodu=%s AND YEAR(kurTarihi)=%s
                  AND {value_expr} IS NOT NULL
                GROUP BY MONTH(kurTarihi)
                ORDER BY ay
                """,
                (currency, ref.year),
            )
            rows = cursor.fetchall() or []
            by_month = {int(row["ay"]): round(float(row["deger"]), 4) for row in rows}
            labels = list(AY_ADLARI)
            values = [by_month.get(month) for month in range(1, 13)]
            meta = f"{ref.year} · 12 aylık ortalama"
            last_date = ""
        points = [value for value in values if value is not None]
        return {
            "success": True,
            "dovizKodu": currency,
            "period": period_key,
            "reference": ref.isoformat(),
            "labels": labels,
            "values": values,
            "count": len(points),
            "last": points[-1] if points else None,
            "min": min(points) if points else None,
            "max": max(points) if points else None,
            "meta": meta,
            "lastDate": last_date,
        }
    except Error as exc:
        logger.warning("Kur serisi okunamadı: %s", exc)
        return {"success": False, "error": "Kur serisi okunamadı."}
    finally:
        _close(cursor, conn)


def save_manual_rates(target_date, entries):
    """Gunluk kurlari manuel olarak kaydeder (kaynak='MANUEL').

    entries: [{"dovizKodu": "USD", "forexAlis": "51,10", "forexSatis": "51,55", ...}]
    Bos birakilan alanlar NULL yazilir; TRY satirlari yok sayilir.
    """
    target = _parse_date(target_date)
    cleaned = []
    for item in entries or []:
        code = str(item.get("dovizKodu") or "").strip().upper()
        if not code or code == "TRY" or len(code) > 10:
            continue
        values = {}
        for field in ("forexAlis", "forexSatis", "efektifAlis", "efektifSatis", "parite"):
            raw = item.get(field)
            if raw in (None, ""):
                values[field] = None
                continue
            try:
                amount = Decimal(str(raw).strip().replace(",", "."))
            except (InvalidOperation, TypeError, ValueError):
                return {"success": False, "error": f"{code} için geçersiz kur değeri: {raw}"}
            if amount <= 0:
                return {"success": False, "error": f"{code} için kur değeri sıfırdan büyük olmalıdır."}
            values[field] = amount
        if all(values[field] is None for field in ("forexAlis", "forexSatis", "efektifAlis", "efektifSatis")):
            continue
        values["dovizKodu"] = code
        cleaned.append(values)
    if not cleaned:
        return {"success": False, "error": "Kaydedilecek kur değeri bulunamadı."}
    conn = get_db_connection()
    if not conn:
        return {"success": False, "error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        for item in cleaned:
            cursor.execute(
                "SELECT dovizAdi, birim FROM Tbl_126_DovizKur WHERE dovizKodu=%s ORDER BY kurTarihi DESC LIMIT 1",
                (item["dovizKodu"],),
            )
            known = cursor.fetchone() or {}
            cursor.execute(
                """
                INSERT INTO Tbl_126_DovizKur
                    (kurTarihi, dovizKodu, dovizAdi, birim, forexAlis, forexSatis,
                     efektifAlis, efektifSatis, parite, kaynak, kaynakUrl, hamVeri)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'MANUEL', NULL, NULL)
                ON DUPLICATE KEY UPDATE
                    dovizAdi=VALUES(dovizAdi), forexAlis=VALUES(forexAlis),
                    forexSatis=VALUES(forexSatis), efektifAlis=VALUES(efektifAlis),
                    efektifSatis=VALUES(efektifSatis), parite=VALUES(parite),
                    kaynak='MANUEL', kaynakUrl=NULL, hamVeri=NULL,
                    cekilmeTarihi=CURRENT_TIMESTAMP
                """,
                (
                    target, item["dovizKodu"], known.get("dovizAdi") or item["dovizKodu"],
                    known.get("birim") or Decimal("1"),
                    item["forexAlis"], item["forexSatis"], item["efektifAlis"], item["efektifSatis"],
                    item["parite"],
                ),
            )
        conn.commit()
        return {"success": True, "kurTarihi": target, "count": len(cleaned)}
    except Error as exc:
        conn.rollback()
        logger.exception("Manuel kurlar kaydedilemedi", exc_info=exc)
        if getattr(exc, "errno", None) in (1054, 1146):
            return {"success": False, "error": "Tbl_126_DovizKur tablosu bulunamadı. Önce döviz kuru migration'ını çalıştırın."}
        return {"success": False, "error": "Kurlar kaydedilemedi."}
    finally:
        _close(cursor, conn)


def serialise_rate(rate):
    result = dict(rate or {})
    for key, value in list(result.items()):
        if isinstance(value, (Decimal, date)):
            result[key] = str(value)
    return result
