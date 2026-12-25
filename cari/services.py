import logging
import re

import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from database import get_db_connection

from mysql.connector import Error


logger = logging.getLogger(__name__)

# Audit işlem kodları veritabanında İngilizce/teknik tutulabilir; kullanıcıya
# gösterilen karşılıklar tek merkezden Türkçeleştirilir.
CARI_AUDIT_OPERATION_LABELS = {
    "CREATE": "Cari kartı oluşturuldu",
    "UPDATE": "Cari kartı güncellendi",
    "DELETE": "Cari kartı silindi",
    "ADDRESS_CREATE": "Adres eklendi",
    "ADDRESS_UPDATE": "Adres güncellendi",
    "ADDRESS_DELETE": "Adres silindi",
    "CONTACT_CREATE": "İletişim bilgisi eklendi",
    "CONTACT_UPDATE": "İletişim bilgisi güncellendi",
    "CONTACT_DELETE": "İletişim bilgisi silindi",
    "CONTACT_PERSON_CREATE": "Firma kontağı eklendi",
    "CONTACT_PERSON_UPDATE": "Firma kontağı güncellendi",
    "CONTACT_PERSON_DELETE": "Firma kontağı silindi",
    "CONTACT_PERSON_DEACTIVATE": "Firma kontağı pasifleştirildi",
    "CONTACT_CHANNEL_VERIFY": "İletişim kanalı doğrulandı",
    "CONTACT_CHANNEL_UNVERIFY": "İletişim kanalı doğrulaması kaldırıldı",
    "MERGE": "Cari birleştirme talebi oluşturuldu",
    "MERGE_APPROVE": "Cari birleştirme onaylandı",
    "CREDIT": "Kredi limiti talebi oluşturuldu",
    "CREDIT_APPROVE": "Kredi limiti onaylandı",
}


def cari_audit_operation_label(operation):
    """İşlem kodunu kullanıcıya gösterilecek Türkçe tanıma çevirir.

    Sözlükte bulunmayan yeni bir kodun teknik biçimde ekrana sızmasını önlemek
    için genel Türkçe ifade döndürülür; yeni kod yalnızca sözlüğe eklenince
    ayrıntılı adıyla görünür.
    """
    code = str(operation or "").strip().upper()
    return CARI_AUDIT_OPERATION_LABELS.get(code, "Değişiklik kaydı")


DOVIZLER_FALLBACK = [
    {"dovizKodu": "TRY", "dovizSembol": "₺", "dovizAdi": "Türk Lirası"},
    {"dovizKodu": "USD", "dovizSembol": "$", "dovizAdi": "Amerikan Doları"},
    {"dovizKodu": "EUR", "dovizSembol": "€", "dovizAdi": "Euro"},
    {"dovizKodu": "GBP", "dovizSembol": "£", "dovizAdi": "İngiliz Sterlini"},
]


def _close_resources(cursor, conn):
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


def _as_int(value, default=None):
    try:
        if value in (None, ""):
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_decimal(value, default=Decimal("0")):
    try:
        if value in (None, ""):
            return default
        raw = str(value).strip().replace(" ", "")
        if "," in raw:
            normalized = raw.replace(".", "").replace(",", ".")
        elif raw.count(".") > 1:
            normalized = raw.replace(".", "")
        elif "." in raw and len(raw.rsplit(".", 1)[1]) > 2:
            normalized = raw.replace(".", "")
        else:
            normalized = raw
        parsed = Decimal(normalized)
        return parsed if parsed >= 0 else default
    except (InvalidOperation, TypeError, ValueError):
        return default


def _normalize_text(value, default=""):
    if value is None:
        return default
    if isinstance(value, str):
        return value.strip()
    return str(value).strip()


def _normalize_cari_code(value):
    code = _normalize_text(value)
    if not code:
        return ""
    normalized = re.sub(r"\s+", "", code.upper())
    return normalized


def _normalize_digits(value):
    if value is None:
        return None
    digits = re.sub(r"\D", "", _normalize_text(value, ""))
    return digits or None


def _safe_db_error(exc):
    """Kullanıcıya şema/SQL ayrıntısı sızdırmadan güvenli mesaj üretir."""
    if getattr(exc, "errno", None) == 1062:
        return "Cari kod zaten kayıtlı. Lütfen farklı bir cari kod kullanın."
    logger.exception("Cari veritabanı işlemi başarısız", exc_info=exc)
    return "Cari işlemi veritabanı hatası nedeniyle tamamlanamadı."


def _code_exists(cursor, cari_code, cari_id=None):
    """Cari kodun başka bir kayıtta kullanılıp kullanılmadığını kontrol eder."""
    query = "SELECT cariID FROM Tbl_100_Cari WHERE cariKod=%s"
    params = [cari_code]
    if cari_id is not None:
        query += " AND cariID<>%s"
        params.append(cari_id)
    cursor.execute(query, tuple(params))
    return cursor.fetchone() is not None


def _safe_lookup_db_error(lookup_key, exc):
    """Merkezi tanım işlemlerinde kullanıcıya teşhis edilebilir, sınırlı hata döndürür."""
    errno = getattr(exc, "errno", None)
    message = str(exc).splitlines()[0][:240]
    logger.exception("Tanım veritabanı işlemi başarısız: %s", lookup_key, exc_info=exc)
    if errno == 1054:
        return f"{lookup_key} için veritabanında beklenen kolon bulunamadı (1054). Migration şeması güncel değil."
    if errno == 1146:
        return f"{lookup_key} tanım tablosu bulunamadı (1146). İlgili migration çalıştırılmalı."
    if errno == 1452:
        return f"{lookup_key} kaydı ilişkili tanım bulunamadığı için kaydedilemedi (1452)."
    if errno == 1062:
        return "Aynı tanım zaten kayıtlı."
    return f"{lookup_key} veritabanı işlemi başarısız oldu ({errno or 'SQL'}): {message}"


def get_helper_data():
    conn = get_db_connection()
    if not conn:
        return {
            "ulkeler": [],
            "iletisim_tipleri": [],
            "adres_tipleri": [],
            "cari_tipleri": [],
            "odeme_tipleri": [],
            "odeme_sekilleri": [],
            "personeller": [],
            "dovizler": DOVIZLER_FALLBACK,
        }

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Tbl_120_Ulkeler ORDER BY ulkeAdi")
        ulkeler = cursor.fetchall()
        cursor.execute("SELECT * FROM Tbl_121_IletisimTipi ORDER BY iletisimAdi")
        iletisim_tipleri = cursor.fetchall()
        cursor.execute("SELECT * FROM Tbl_122_AdresTipi ORDER BY adresTipAdi")
        adres_tipleri = cursor.fetchall()
        cursor.execute("SELECT * FROM Tbl_101_CariTip ORDER BY cariTipAdi")
        cari_tipleri = cursor.fetchall()
        cursor.execute("SELECT * FROM Tbl_123_OdemeTipi ORDER BY odemeTipAdi")
        odeme_tipleri = cursor.fetchall()
        cursor.execute("SELECT * FROM Tbl_124_OdemeSekli ORDER BY odemeSekliAdi")
        odeme_sekilleri = cursor.fetchall()
        cursor.execute(
            'SELECT personelID, CONCAT(ad, " ", soyad) AS adsoyad '
            "FROM Tbl_102_Personel ORDER BY ad, soyad"
        )
        personeller = cursor.fetchall()
        cursor.execute(
            "SELECT dovizKodu, dovizSembol, dovizAdi FROM Tbl_125_DovizTipi ORDER BY dovizAdi"
        )
        dovizler = cursor.fetchall()
        if not dovizler:
            dovizler = DOVIZLER_FALLBACK
        return {
            "ulkeler": ulkeler,
            "iletisim_tipleri": iletisim_tipleri,
            "adres_tipleri": adres_tipleri,
            "cari_tipleri": cari_tipleri,
            "odeme_tipleri": odeme_tipleri,
            "odeme_sekilleri": odeme_sekilleri,
            "personeller": personeller,
            "dovizler": dovizler,
        }
    except Error as exc:
        print(f"Cari yardımcı veri hatası: {exc}")
        return {
            "ulkeler": [],
            "iletisim_tipleri": [],
            "adres_tipleri": [],
            "cari_tipleri": [],
            "odeme_tipleri": [],
            "odeme_sekilleri": [],
            "personeller": [],
            "dovizler": DOVIZLER_FALLBACK,
        }
    finally:
        _close_resources(cursor, conn)


def get_all_cari_kartlari():
    conn = get_db_connection()
    if not conn:
        return []

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT c.*, ct.cariTipAdi, u.ulkeAdi,
                   p.ad AS plasiyerAd, p.soyad AS plasiyerSoyad,
                   COALESCE(b.netBakiye, 0) AS bakiyeNet
            FROM Tbl_100_Cari c
            LEFT JOIN Tbl_101_CariTip ct ON ct.cariTipID=c.cariTipID
            LEFT JOIN Tbl_120_Ulkeler u ON u.ulkeID=c.ulkeID
            LEFT JOIN Tbl_102_Personel p ON p.personelID=c.plasiyerID
            LEFT JOIN (
                SELECT h.cariID,
                       COALESCE(SUM(CASE WHEN h.borcAlacak='B' AND COALESCE(h.bakiyeEtkisi, '')<>'YOK'
                           THEN COALESCE(NULLIF(h.tutarTL, 0), NULLIF(h.yerelTutar, 0), h.tutar) ELSE 0 END), 0)
                     - COALESCE(SUM(CASE WHEN h.borcAlacak='A' AND COALESCE(h.bakiyeEtkisi, '')<>'YOK'
                           THEN COALESCE(NULLIF(h.tutarTL, 0), NULLIF(h.yerelTutar, 0), h.tutar) ELSE 0 END), 0) AS netBakiye
                FROM Tbl_300_CariHareket h
                WHERE COALESCE(h.aktifMi, 1)=1
                GROUP BY h.cariID
            ) b ON b.cariID=c.cariID
            ORDER BY c.cariID DESC
            """
        )
        return cursor.fetchall()
    except Error as exc:
        print(f"Cari listeleme hatası: {exc}")
        return []
    finally:
        _close_resources(cursor, conn)


def get_cari_detay(cari_id):
    conn = get_db_connection()
    if not conn:
        return None

    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT c.*, ct.cariTipAdi, u.ulkeAdi,
                   p.ad AS plasiyerAd, p.soyad AS plasiyerSoyad,
                   ot.odemeTipAdi, os.odemeSekliAdi,
                   d.dovizSembol, d.dovizAdi
            FROM Tbl_100_Cari c
            LEFT JOIN Tbl_101_CariTip ct ON ct.cariTipID=c.cariTipID
            LEFT JOIN Tbl_120_Ulkeler u ON u.ulkeID=c.ulkeID
            LEFT JOIN Tbl_123_OdemeTipi ot ON ot.odemeTipID=c.odemeTipID
            LEFT JOIN Tbl_124_OdemeSekli os ON os.odemeSekliID=c.odemeSekliID
            LEFT JOIN Tbl_102_Personel p ON p.personelID=c.plasiyerID
            LEFT JOIN Tbl_125_DovizTipi d ON d.dovizKodu=c.dovizCinsi
            WHERE c.cariID=%s
            LIMIT 1
            """,
            (cari_id,),
        )
        return cursor.fetchone()
    except Error as exc:
        print(f"Cari detay hatası: {exc}")
        return None
    finally:
        _close_resources(cursor, conn)


def _get_cari_row_for_audit(cursor, cari_id):
    cursor.execute("SELECT * FROM Tbl_100_Cari WHERE cariID=%s LIMIT 1", (cari_id,))
    row = cursor.fetchone()
    if row is None:
        return None
    if isinstance(row, dict):
        return row
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def _json_snapshot(value):
    return json.dumps(value or {}, ensure_ascii=False, default=str, sort_keys=True)


def _record_cari_version_and_audit(cursor, cari_id, before, after, reason=None, user_id=None, operation="UPDATE"):
    cursor.execute(
        "UPDATE Tbl_100_CariVersiyon SET gecerlilikBitis=NOW() WHERE cariID=%s AND gecerlilikBitis IS NULL",
        (cari_id,),
    )
    cursor.execute("SELECT COALESCE(MAX(versiyonNo), 0) + 1 FROM Tbl_100_CariVersiyon WHERE cariID=%s", (cari_id,))
    version_row = cursor.fetchone()
    if isinstance(version_row, dict):
        version_no = int(next(iter(version_row.values())) if version_row else 1)
    else:
        version_no = int(version_row[0] if version_row else 1)
    cursor.execute(
        """
        INSERT INTO Tbl_100_CariVersiyon
            (cariID, versiyonNo, degisiklikNedeni, snapshotJSON, olusturanKullaniciID)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (cari_id, version_no, reason, _json_snapshot(after), _as_int(user_id)),
    )
    version_id = cursor.lastrowid
    cursor.execute(
        """
        INSERT INTO Tbl_100_CariDegisiklikLog
            (cariID, cariVersiyonID, islemTipi, degisiklikNedeni,
             eskiDegerlerJSON, yeniDegerlerJSON, kullaniciID)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        (cari_id, version_id, operation, reason, _json_snapshot(before), _json_snapshot(after), _as_int(user_id)),
    )
    return version_id


def _fetch_row_dict(cursor, query, params):
    """Audit için normal cursor sonucunu kolon adlarıyla sözlüğe çevirir."""
    cursor.execute(query, params)
    row = cursor.fetchone()
    if row is None:
        return None
    columns = [column[0] for column in cursor.description]
    return dict(zip(columns, row))


def _change_reason(data, default):
    data = data or {}
    return str(data.get("_degisiklikNedeni") or data.get("degisiklikNedeni") or default).strip() or default


def _record_cari_child_audit(cursor, cari_id, operation, before, after, reason=None, user_id=None):
    """Adres/iletişim gibi cari alt kayıtlarını aynı denetim geçmişine ekler."""
    cursor.execute(
        """
        INSERT INTO Tbl_100_CariDegisiklikLog
            (cariID, cariVersiyonID, islemTipi, degisiklikNedeni,
             eskiDegerlerJSON, yeniDegerlerJSON, kullaniciID)
        VALUES (%s, NULL, %s, %s, %s, %s, %s)
        """,
        (
            _as_int(cari_id), operation, reason,
            _json_snapshot(before), _json_snapshot(after), _as_int(user_id),
        ),
    )


def get_cari_change_history(cari_id):
    cari_id = _as_int(cari_id)
    if not cari_id:
        return {"error": "Geçerli bir cari ID gereklidir."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT l.degisiklikID, l.cariID, l.cariVersiyonID, l.islemTipi,
                   l.degisiklikNedeni, l.eskiDegerlerJSON, l.yeniDegerlerJSON,
                   l.kullaniciID, l.olusturmaTarihi,
                   COALESCE(NULLIF(k.AdSoyad, ''), NULLIF(k.KullaniciAdi, ''), CONCAT('Kullanıcı #', l.kullaniciID)) AS kullaniciAdi
            FROM Tbl_100_CariDegisiklikLog l
            LEFT JOIN Tbl_900_Kullanicilar k ON k.User_Id=l.kullaniciID
            WHERE l.cariID=%s
            ORDER BY l.olusturmaTarihi DESC, l.degisiklikID DESC
            """,
            (cari_id,),
        )
        history = cursor.fetchall() or []
        for row in history:
            row["islemEtiketi"] = cari_audit_operation_label(row.get("islemTipi"))
        return {"success": True, "history": history}
    except Error as exc:
        logger.exception("Cari değişiklik geçmişi alınamadı", exc_info=exc)
        return {"error": "Cari değişiklik geçmişi veritabanı hatası nedeniyle alınamadı."}
    finally:
        _close_resources(cursor, conn)


def _cari_values(data):
    data = dict(data or {})
    record_type = _as_int(data.get("sahisMi"))
    is_person = record_type == 1

    firma_adi = _normalize_text(data.get("firmaAdi"), "") or None
    ad = _normalize_text(data.get("ad"), "") or None
    soyad = _normalize_text(data.get("soyad"), "") or None
    tckn = _normalize_digits(data.get("tckn"))
    vergi_no = _normalize_digits(data.get("vergiNo"))
    tax_number_formatted = _normalize_digits(data.get("taxNumberFormatted")) or vergi_no

    data["cariKod"] = _normalize_cari_code(data.get("cariKod"))
    data["vergiNo"] = vergi_no
    data["tckn"] = tckn
    data["taxNumberFormatted"] = tax_number_formatted

    # Kayıt türü tek bir kimlik modelini temsil eder; diğer tipe ait
    # alanların veritabanına taşınmasını engelleyerek eski/yanlış değerleri temizler.
    if is_person:
        firma_adi = None
        vergi_no = None
        tax_number_formatted = None
        data["vergiDairesi"] = None
    else:
        ad = None
        soyad = None
        tckn = None
        data["tckn"] = None

    return (
        _as_int(data.get("cariTipID")),
        data.get("cariKod") or "",
        record_type,
        firma_adi,
        ad,
        soyad,
        _normalize_text(data.get("adres"), "") or None,
        _normalize_text(data.get("il"), "") or None,
        _normalize_text(data.get("ilce"), "") or None,
        _normalize_text(data.get("pk"), "") or None,
        _as_int(data.get("ulkeID"), 1),
        _normalize_text(data.get("vergiDairesi"), "") or None,
        vergi_no,
        tckn,
        tax_number_formatted,
        _as_int(data.get("eFaturaMusterisiMi"), 0),
        _normalize_text(data.get("eFaturaEtiketi"), "") or None,
        _as_int(data.get("vergiMukellefiMi"), 1),
        _normalize_text(data.get("vergiStatusu"), "") or None,
        _as_int(data.get("kdvIstisnaMi"), 0),
        _normalize_text(data.get("kdvIstisnaKodu"), "") or None,
        _as_int(data.get("tevkifatMi"), 0),
        _normalize_text(data.get("tevkifatKodu"), "") or None,
        _normalize_text(data.get("sonDegisiklikNedeni"), "") or None,
        _as_decimal(data.get("riskLimiti")),
        _as_int(data.get("vadeGunu"), 0),
        (_normalize_text(data.get("dovizCinsi"), "TRY") or "TRY").upper(),
        _as_int(data.get("odemeTipID")),
        _as_int(data.get("odemeSekliID")),
        _as_int(data.get("plasiyerID")),
        _as_int(data.get("durum"), 1),
        _normalize_text(data.get("aciklama"), "") or None,
    )


def _validate_cari(data):
    """İstemciden bağımsız, veritabanına yazmadan önce cari verisini doğrular."""
    data = data or {}
    normalized = dict(data)
    normalized["cariKod"] = _normalize_cari_code(data.get("cariKod"))
    normalized["vergiNo"] = _normalize_digits(data.get("vergiNo"))
    normalized["tckn"] = _normalize_digits(data.get("tckn"))
    normalized["taxNumberFormatted"] = _normalize_digits(data.get("taxNumberFormatted")) or normalized["vergiNo"]
    if _as_int(data.get("sahisMi")) == 1:
        normalized["firmaAdi"] = None
        normalized["vergiNo"] = None
        normalized["taxNumberFormatted"] = None
        normalized["vergiDairesi"] = None
    elif _as_int(data.get("sahisMi")) == 0:
        normalized["ad"] = None
        normalized["soyad"] = None
        normalized["tckn"] = None

    values = _cari_values(normalized)
    record_type = values[2]

    if not values[0]:
        return "Cari tipi zorunludur."
    if not values[1]:
        return "Cari kod zorunludur."
    if len(values[1]) > 100:
        return "Cari kod en fazla 100 karakter olabilir."
    if not re.fullmatch(r"^[A-Z0-9\-_/]+$", values[1]):
        return "Cari kod yalnızca harf, rakam ve kısa ayırıcı karakterlerden oluşmalıdır."
    if record_type not in (0, 1):
        return "Kayıt türü seçilmelidir."
    if record_type == 0 and not values[3]:
        return "Firma kaydı için firma adı zorunludur."
    if record_type == 1 and (not values[4] or not values[5]):
        return "Şahıs kaydı için ad ve soyad zorunludur."

    length_rules = (
        ("firmaAdi", data.get("firmaAdi"), 255),
        ("adres", data.get("adres"), 255),
        ("il", data.get("il"), 60),
        ("ilce", data.get("ilce"), 60),
        ("vergiDairesi", data.get("vergiDairesi"), 100),
        ("vergiNo", data.get("vergiNo"), 50),
        ("taxNumberFormatted", data.get("taxNumberFormatted"), 50),
        ("eFaturaEtiketi", data.get("eFaturaEtiketi"), 100),
        ("vergiStatusu", data.get("vergiStatusu"), 50),
        ("kdvIstisnaKodu", data.get("kdvIstisnaKodu"), 30),
        ("tevkifatKodu", data.get("tevkifatKodu"), 30),
        ("sonDegisiklikNedeni", data.get("sonDegisiklikNedeni"), 500),
        ("aciklama", data.get("aciklama"), 2000),
    )
    for field, value, limit in length_rules:
        if value is not None and len(str(value).strip()) > limit:
            return f"{field} alanı en fazla {limit} karakter olabilir."

    pk = str(data.get("pk") or "").strip()
    if pk and (not pk.isdigit() or len(pk) > 8):
        return "PK yalnızca rakamlardan oluşmalı ve en fazla 8 karakter olmalıdır."

    tckn = str(normalized.get("tckn") or "").strip()
    if tckn and (not tckn.isdigit() or len(tckn) != 11):
        return "TCKN girildiyse 11 rakamdan oluşmalıdır."
    if record_type == 1 and (not tckn):
        return "Şahıs kaydı için TCKN zorunludur."
    if record_type == 0 and data.get("tckn") not in (None, "") and normalized.get("tckn") is None:
        return "Şahıs dışı kayıtta TCKN alanı boş olmalıdır; yalnızca rakamlar kabul edilir."

    vergi_no = str(normalized.get("vergiNo") or "").strip()
    if vergi_no and (not vergi_no.isdigit() or len(vergi_no) != 10):
        return "Vergi numarası girildiyse 10 rakamdan oluşmalıdır."
    if record_type == 1 and normalized.get("vergiNo"):
        return "Şahıs kaydında vergi numarası kullanılmaz."

    tax_formatted = str(normalized.get("taxNumberFormatted") or "").strip()
    if tax_formatted and (not tax_formatted.isdigit() or len(tax_formatted) != len(vergi_no or tax_formatted)):
        return "Vergi numarası ve formatlanmış değer aynı olmalıdır."
    if vergi_no and tax_formatted and vergi_no != tax_formatted:
        return "Vergi numarası ve formatlanmış değer aynı olmalıdır."

    raw_risk = data.get("riskLimiti")
    if raw_risk not in (None, "") and _as_decimal(raw_risk, default=None) is None:
        return "Risk limiti 100.000,00 biçiminde geçerli bir sayı olmalıdır."
    if raw_risk not in (None, "") and _as_decimal(raw_risk) < 0:
        return "Risk limiti negatif olamaz."

    for field in ("sahisMi", "eFaturaMusterisiMi", "vergiMukellefiMi", "kdvIstisnaMi", "tevkifatMi", "durum"):
        raw_value = data.get(field)
        if raw_value not in (None, "") and _as_int(raw_value) not in (0, 1):
            return f"{field} için geçersiz değer gönderildi."

    if _as_int(data.get("kdvIstisnaMi"), 0) == 1 and not str(data.get("kdvIstisnaKodu") or "").strip():
        return "KDV istisnası seçildiğinde istisna kodu zorunludur."
    if _as_int(data.get("tevkifatMi"), 0) == 1 and not str(data.get("tevkifatKodu") or "").strip():
        return "Tevkifat seçildiğinde tevkifat kodu zorunludur."

    vade = _as_int(data.get("vadeGunu"), 0)
    if vade is None or vade < 0 or vade > 3650:
        return "Vade günü 0 ile 3650 arasında olmalıdır."

    return None


def create_cari_kart(data):
    error = _validate_cari(data)
    if error:
        return {"error": error}

    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}

    cursor = None
    try:
        cursor = conn.cursor()
        values = _cari_values(data)
        if _code_exists(cursor, values[1]):
            conn.rollback()
            return {"error": "Cari kod zaten kayıtlı. Lütfen farklı bir cari kod kullanın."}
        cursor.execute(
            """
            INSERT INTO Tbl_100_Cari (
                cariTipID, cariKod, sahisMi, firmaAdi, ad, soyad, adres, il, ilce, pk, ulkeID,
                vergiDairesi, vergiNo, tckn, taxNumberFormatted,
                eFaturaMusterisiMi, eFaturaEtiketi, vergiMukellefiMi, vergiStatusu,
                kdvIstisnaMi, kdvIstisnaKodu, tevkifatMi, tevkifatKodu, sonDegisiklikNedeni,
                riskLimiti, vadeGunu, dovizCinsi, odemeTipID, odemeSekliID, plasiyerID, durum, aciklama
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                      %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            values,
        )
        cari_id = cursor.lastrowid
        after = _get_cari_row_for_audit(cursor, cari_id)
        _record_cari_version_and_audit(
            cursor,
            cari_id,
            None,
            after,
            data.get("_degisiklikNedeni") or "İlk cari kart kaydı",
            data.get("_kullaniciID"),
            "CREATE",
        )
        conn.commit()
        return {"success": True, "id": cari_id}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


def update_cari_kart(cari_id, data):
    error = _validate_cari(data)
    if error:
        return {"error": error}

    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}

    cursor = None
    try:
        cursor = conn.cursor()
        values = _cari_values(data)
        before = _get_cari_row_for_audit(cursor, cari_id)
        if before is None:
            conn.rollback()
            return {"error": "Cari kart bulunamadı."}
        if _code_exists(cursor, values[1], cari_id):
            conn.rollback()
            return {"error": "Cari kod zaten kayıtlı. Lütfen farklı bir cari kod kullanın."}
        cursor.execute(
            """
            UPDATE Tbl_100_Cari SET
                cariTipID=%s, cariKod=%s, sahisMi=%s, firmaAdi=%s, ad=%s, soyad=%s,
                adres=%s, il=%s, ilce=%s, pk=%s, ulkeID=%s,
                vergiDairesi=%s, vergiNo=%s, tckn=%s,
                taxNumberFormatted=%s, eFaturaMusterisiMi=%s, eFaturaEtiketi=%s,
                vergiMukellefiMi=%s, vergiStatusu=%s, kdvIstisnaMi=%s, kdvIstisnaKodu=%s,
                tevkifatMi=%s, tevkifatKodu=%s, sonDegisiklikNedeni=%s,
                riskLimiti=%s, vadeGunu=%s, dovizCinsi=%s, odemeTipID=%s,
                odemeSekliID=%s, plasiyerID=%s, durum=%s, aciklama=%s
            WHERE cariID=%s
            """,
            (*values, cari_id),
        )
        after = _get_cari_row_for_audit(cursor, cari_id)
        _record_cari_version_and_audit(
            cursor,
            cari_id,
            before,
            after,
            data.get("_degisiklikNedeni") or "Cari kart güncellemesi",
            data.get("_kullaniciID"),
            "UPDATE",
        )
        conn.commit()
        return {"success": True}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


def toggle_cari_status(cari_id):
    """Durumu tek SQL işlemiyle tersine çevirerek yarış koşulunu azaltır."""
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}

    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE Tbl_100_Cari SET durum = CASE WHEN durum=1 THEN 0 ELSE 1 END WHERE cariID=%s",
            (cari_id,),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return {"error": "Cari kart bulunamadı."}
        cursor.execute("SELECT durum FROM Tbl_100_Cari WHERE cariID=%s", (cari_id,))
        row = cursor.fetchone()
        new_status = int(row[0] or 0) if row else 0
        conn.commit()
        return {"success": True, "new_status": new_status}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)



# Merkezi tanımların bölüm kataloğu. Yeni bir gerçek tablo metadata’ya eklenirken
# yalnızca category alanı verilerek ilgili ERP bölümünde gösterilebilir.
LOOKUP_CATEGORIES = {
    "cari": {
        "title": "Cari Tanımları",
        "description": "Cari kartı, adres ve ödeme seçim alanlarını besleyen gerçek tablolar.",
        "icon": "fas fa-address-book",
    },
    "stok": {
        "title": "Stok ve Tekstil Tanımları",
        "description": "Stok kartı, modelhane ve tekstil varyant seçimlerini besleyen gerçek tablolar.",
        "icon": "fas fa-boxes-stacked",
    },
    "fatura": {
        "title": "Fatura Tanımları",
        "description": "Fatura ve cari hareket ekranlarındaki belge, KDV ve işlem seçimlerini besleyen tablolar.",
        "icon": "fas fa-file-invoice",
    },
    "sistem": {
        "title": "Sistem ve Organizasyon Tanımları",
        "description": "Kullanıcı, departman ve ortak sistem seçimlerini besleyen gerçek tablolar.",
        "icon": "fas fa-gears",
    },
}

LOOKUP_CATEGORY_MAP = {
    "cari_tipi": "cari",
    "iletisim_tipleri": "cari",
    "adres_tipleri": "cari",
    "ulkeler": "cari",
    "odeme_tipleri": "cari",
    "odeme_sekilleri": "cari",
    "dovizler": "cari",
    "personeller": "cari",
    "urun_turleri": "stok",
    "stok_tipleri": "stok",
    "stok_gruplari": "stok",
    "olcu_birimleri": "stok",
    "renkler": "stok",
    "beden_gruplari": "stok",
    "bedenler": "stok",
    "kavalalar": "stok",
    "kdv_tanimlari": "fatura",
    "belge_tipleri": "fatura",
    "departmanlar": "sistem",
}

# Cari kartındaki seçim alanlarının yönetilebilir tanım tabloları.
# Dinamik SQL yalnızca bu beyaz listedeki sabit tablo/kolon adlarından üretilir.
LOOKUP_DEFINITIONS = {
    "cari_tipi": {
        "title": "Cari Tipleri",
        "table": "Tbl_101_CariTip",
        "pk": "cariTipID",
        "display": "cariTipAdi",
        "columns": (("cariTipAdi", "Cari Tip Adı", "text", 100, True),),
        "order": "cariTipAdi",
        "relations": (("Tbl_100_Cari", "cariTipID"),),
    },
    "iletisim_tipleri": {
        "title": "İletişim Tipleri",
        "table": "Tbl_121_IletisimTipi",
        "pk": "iletisimTipID",
        "display": "iletisimAdi",
        "columns": (("iletisimAdi", "İletişim Tipi", "text", 100, True),),
        "order": "iletisimAdi",
        "relations": (("Tbl_103_Iletisim", "iletisimTipID"),),
    },
    "adres_tipleri": {
        "title": "Adres Tipleri",
        "table": "Tbl_122_AdresTipi",
        "pk": "adresTipID",
        "display": "adresTipAdi",
        "columns": (("adresTipAdi", "Adres Tipi Adı", "text", 100, True),),
        "order": "adresTipAdi",
        "relations": (("Tbl_101_CariAdres", "adresTipID"),),
    },
    "ulkeler": {
        "title": "Ülkeler",
        "table": "Tbl_120_Ulkeler",
        "pk": "ulkeID",
        "display": "ulkeAdi",
        "columns": (
            ("ulkeAdi", "Ülke Adı", "text", 100, True),
            ("ulkeKodu", "Ülke Kodu", "text", 10, False),
        ),
        "order": "ulkeAdi",
        "relations": (("Tbl_100_Cari", "ulkeID"),),
    },
    "odeme_tipleri": {
        "title": "Ödeme Tipleri",
        "table": "Tbl_123_OdemeTipi",
        "pk": "odemeTipID",
        "display": "odemeTipAdi",
        "columns": (("odemeTipAdi", "Ödeme Tipi Adı", "text", 100, True),),
        "order": "odemeTipAdi",
        "relations": (("Tbl_100_Cari", "odemeTipID"),),
    },
    "odeme_sekilleri": {
        "title": "Ödeme Şekilleri",
        "table": "Tbl_124_OdemeSekli",
        "pk": "odemeSekliID",
        "display": "odemeSekliAdi",
        "columns": (("odemeSekliAdi", "Ödeme Şekli Adı", "text", 100, True),),
        "order": "odemeSekliAdi",
        "relations": (("Tbl_100_Cari", "odemeSekliID"),),
    },
    "dovizler": {
        "title": "Döviz Tanımları",
        "table": "Tbl_125_DovizTipi",
        "pk": "dovizKodu",
        "display": "dovizAdi",
        "columns": (
            ("dovizKodu", "Döviz Kodu", "text", 10, True),
            ("dovizSembol", "Sembol", "text", 10, True),
            ("dovizAdi", "Döviz Adı", "text", 100, True),
        ),
        "order": "dovizAdi",
        "relations": (("Tbl_100_Cari", "dovizCinsi"),),
    },
    "urun_turleri": {
        "title": "Ürün Türleri",
        "table": "Tbl_200_Stoklar",
        "pk": "UrunTuru",
        "display": "UrunTuru",
        "select": "DISTINCT TRIM(UrunTuru) AS UrunTuru",
        "where": "UrunTuru IS NOT NULL AND TRIM(UrunTuru) <> ''",
        "read_only": True,
        "columns": (("UrunTuru", "Ürün Türü", "text", 100, True),),
        "order": "UrunTuru",
        "relations": (),
    },
    "kdv_tanimlari": {
        "title": "KDV Tanımları",
        "table": "Tbl_900_KdvTanimlari",
        "pk": "KdvID",
        "display": "KdvKodu",
        "columns": (
            ("KdvKodu", "KDV Kodu", "text", 30, True),
            ("KdvOrani", "KDV Oranı (%)", "decimal", 6, True),
            ("AktifMi", "Aktif", "boolean", 1, True),
            ("SiraNo", "Sıra No", "number", 6, False),
        ),
        "order": "SiraNo, KdvOrani, KdvKodu",
        "relations": (),
    },
    "stok_tipleri": {
        "title": "Stok Tipleri",
        "table": "Tbl_201_StokTipleri",
        "pk": "StokTipID",
        "display": "StokTipAdi",
        "columns": (
            ("StokTipKodu", "Stok Tipi Kodu", "text", 30, True),
            ("StokTipAdi", "Stok Tipi Adı", "text", 100, True),
            ("Aciklama", "Açıklama", "text", 500, False),
            ("AktifMi", "Aktif", "boolean", 1, True),
            ("SiraNo", "Sıra No", "number", 6, False),
        ),
        "order": "SiraNo, StokTipAdi",
        "relations": (("Tbl_201_StokGruplari", "StokTipID"), ("Tbl_200_Stoklar", "StokTipID")),
    },
    "stok_gruplari": {
        "title": "Stok Grupları",
        "table": "Tbl_201_StokGruplari",
        "pk": "StokGrupID",
        "display": "StokGrupAdi",
        "columns": (
            ("StokGrupKodu", "Stok Grubu Kodu", "text", 30, True),
            ("StokGrupAdi", "Stok Grubu Adı", "text", 100, True),
            ("StokTipID", "Stok Tipi", "number", 10, False),
            ("Aciklama", "Açıklama", "text", 500, False),
            ("AktifMi", "Aktif", "boolean", 1, True),
            ("SiraNo", "Sıra No", "number", 6, False),
        ),
        "field_options": {"StokTipID": "stok_tipleri"},
        "select": "g.StokGrupID, g.StokGrupKodu, g.StokGrupAdi, g.StokTipID, t.StokTipAdi, g.Aciklama, g.AktifMi, g.SiraNo",
        "from": "Tbl_201_StokGruplari g LEFT JOIN Tbl_201_StokTipleri t ON t.StokTipID=g.StokTipID",
        "order": "g.SiraNo, g.StokGrupAdi",
        "relations": (("Tbl_200_Stoklar", "StokGrupID"),),
    },
    "olcu_birimleri": {
        "title": "Ölçü Birimleri",
        "table": "Tbl_201_OlcuBirimleri",
        "pk": "OlcuBirimID",
        "display": "BirimAdi",
        "columns": (
            ("BirimKodu", "Birim Kodu", "text", 20, True),
            ("BirimAdi", "Birim Adı", "text", 80, True),
            ("OndalikHassasiyet", "Ondalık Hassasiyet", "number", 3, True),
            ("TemelBirimMi", "Temel Birim", "boolean", 1, True),
            ("AktifMi", "Aktif", "boolean", 1, True),
            ("SiraNo", "Sıra No", "number", 6, False),
        ),
        "order": "SiraNo, BirimKodu",
        "relations": (("Tbl_200_Stoklar", "OlcuBirimID"),),
    },
    "renkler": {
        "title": "Renkler",
        "table": "Tbl_202_Renkler",
        "pk": "RenkID",
        "display": "RenkAdi",
        "columns": (
            ("RenkKodu", "Renk Kodu", "text", 40, True),
            ("RenkAdi", "Renk Adı", "text", 120, True),
            ("RenkGrubu", "Renk Grubu", "text", 80, False),
            ("PantoneKodu", "Pantone Kodu", "text", 40, False),
            ("MusteriRenkKodu", "Müşteri Renk Kodu", "text", 80, False),
            ("RenkAilesi", "Renk Ailesi", "text", 80, False),
            ("AktifMi", "Aktif", "boolean", 1, True),
            ("SiraNo", "Sıra No", "number", 6, False),
        ),
        "order": "SiraNo, RenkAdi",
        "relations": (("Tbl_203_ModelRenkleri", "RenkID"),),
    },
    "beden_gruplari": {
        "title": "Beden Grupları",
        "table": "Tbl_202_BedenGruplari",
        "pk": "BedenGrupID",
        "display": "BedenGrupAdi",
        "columns": (
            ("BedenGrupKodu", "Beden Grubu Kodu", "text", 40, True),
            ("BedenGrupAdi", "Beden Grubu Adı", "text", 100, True),
            ("Aciklama", "Açıklama", "text", 500, False),
            ("AktifMi", "Aktif", "boolean", 1, True),
            ("SiraNo", "Sıra No", "number", 6, False),
        ),
        "order": "SiraNo, BedenGrupAdi",
        "relations": (("Tbl_202_Bedenler", "BedenGrupID"),),
    },
    "bedenler": {
        "title": "Bedenler",
        "table": "Tbl_202_Bedenler",
        "pk": "BedenID",
        "display": "BedenAdi",
        "columns": (
            ("BedenKodu", "Beden Kodu", "text", 40, True),
            ("BedenAdi", "Beden Adı", "text", 100, True),
            ("BedenGrupID", "Beden Grubu", "number", 10, True),
            ("SiraNo", "Sıra No", "number", 6, False),
            ("AktifMi", "Aktif", "boolean", 1, True),
        ),
        "field_options": {"BedenGrupID": "beden_gruplari"},
        "select": "b.BedenID, b.BedenKodu, b.BedenAdi, b.BedenGrupID, bg.BedenGrupAdi, b.SiraNo, b.AktifMi",
        "from": "Tbl_202_Bedenler b LEFT JOIN Tbl_202_BedenGruplari bg ON bg.BedenGrupID=b.BedenGrupID",
        "order": "b.SiraNo, b.BedenKodu",
        "relations": (("Tbl_203_ModelRenkBedenleri", "BedenID"),),
    },
    "kavalalar": {
        "title": "Kavala / Yardımcı Boyutlar",
        "table": "Tbl_202_Kavalalar",
        "pk": "KavalaID",
        "display": "KavalaAdi",
        "columns": (
            ("KavalaKodu", "Kavala Kodu", "text", 40, True),
            ("KavalaAdi", "Kavala Adı", "text", 100, True),
            ("Aciklama", "Açıklama", "text", 500, False),
            ("AktifMi", "Aktif", "boolean", 1, True),
        ),
        "order": "KavalaAdi",
        "relations": (("Tbl_203_ModelRenkBedenleri", "KavalaID"),),
    },
    "personeller": {
        "title": "Plasiyer / Personeller",
        "table": "Tbl_102_Personel",
        "pk": "personelID",
        "display": "adsoyad",
        "select": "personelID, ad, soyad, eposta, durum, CONCAT(ad, ' ', soyad) AS adsoyad",
        "columns": (
            ("ad", "Ad", "text", 100, True),
            ("soyad", "Soyad", "text", 100, True),
            ("eposta", "E-posta", "email", 150, False),
            ("durum", "Durum", "boolean", 1, True),
        ),
        "order": "ad, soyad",
        "relations": (("Tbl_100_Cari", "plasiyerID"),),
    },
    "departmanlar": {
        "title": "Departmanlar",
        "table": "Tbl_900_Departman",
        "pk": "DepartmanID",
        "display": "DepartmanAdi",
        "columns": (
            ("DepartmanAdi", "Departman Adı", "text", 100, True),
            ("Aciklama", "Açıklama", "text", 500, False),
        ),
        "order": "DepartmanAdi",
        "relations": (("Tbl_900_Kullanicilar", "DepartmanID"), ("Tbl_900_PermissionMatrix", "DepartmanID")),
    },
    "belge_tipleri": {
        "title": "Cari Hareket Belge Tipleri",
        "table": "Tbl_302_CariBelgeTipi",
        "pk": "belgeTipiID",
        "display": "belgeAdi",
        "columns": (
            ("belgeKodu", "Belge Kodu", "text", 60, True),
            ("belgeAdi", "Belge Adı", "text", 150, True),
            ("belgeAilesi", "Belge Ailesi", "text", 30, True),
            ("formKodu", "Form Kodu", "text", 30, True),
            ("bakiyeEtkisi", "Bakiye Etkisi", "text", 10, True),
            ("varsayilanYonu", "Varsayılan Yön", "text", 1, True),
            ("aktifMi", "Aktif", "boolean", 1, True),
            ("menuGrubu", "Menü Grubu", "text", 50, True),
            ("aciklama", "Açıklama", "text", 500, False),
            ("siraNo", "Sıra No", "number", 6, False),
        ),
        "order": "siraNo, belgeAdi",
        "relations": (("Tbl_300_CariHareket", "belgeAltTipi", "belgeKodu"),),
    },
}


def get_lookup_definition(lookup_key):
    """İstemciye güvenli biçimde aktarılabilecek tanım metadata'sını döndürür."""
    definition = LOOKUP_DEFINITIONS.get(str(lookup_key or "").strip())
    if not definition:
        return None
    columns = []
    for key, label, field_type, maxlength, required in definition["columns"]:
        column = {"key": key, "label": label, "type": field_type, "maxlength": maxlength, "required": required, "system": key in ("SiraNo", "siraNo")}
        option_definition = definition.get("field_options", {}).get(key)
        if option_definition:
            option_key = option_definition if isinstance(option_definition, str) else option_definition.get("key")
            option_meta = LOOKUP_DEFINITIONS.get(option_key, {})
            column["type"] = "select"
            column["optionsKey"] = option_key
            column["optionValue"] = (option_definition.get("value") if isinstance(option_definition, dict) else None) or option_meta.get("pk")
            column["optionLabel"] = (option_definition.get("label") if isinstance(option_definition, dict) else None) or option_meta.get("display")
            column["displayKey"] = column["optionLabel"]
        columns.append(column)
    category_key = definition.get("category") or LOOKUP_CATEGORY_MAP.get(lookup_key, "sistem")
    category = LOOKUP_CATEGORIES.get(category_key, LOOKUP_CATEGORIES["sistem"])
    return {
        "key": lookup_key,
        "title": definition["title"],
        "pk": definition["pk"],
        "display": definition["display"],
        "columns": columns,
        "readOnly": bool(definition.get("read_only")),
        "categoryKey": category_key,
        "categoryTitle": category["title"],
        "categoryDescription": category["description"],
        "categoryIcon": category["icon"],
    }


def get_lookup_data(lookup_key):
    """Bir tanım tablosunun satırlarını döndürür; tablo adı kullanıcıdan alınmaz."""
    definition = LOOKUP_DEFINITIONS.get(str(lookup_key or "").strip())
    if not definition:
        return {"error": "Geçersiz tanım alanı."}

    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        select_sql = definition.get("select") or "*"
        from_sql = definition.get("from") or definition["table"]
        where_sql = definition.get("where")
        where_clause = f" WHERE {where_sql}" if where_sql else ""
        cursor.execute(
            f"SELECT {select_sql} FROM {from_sql}{where_clause} ORDER BY {definition['order']}"
        )
        rows = cursor.fetchall() or []
        decimal_keys = [key for key, _label, field_type, _maxlength, _required in definition["columns"] if field_type == "decimal"]
        if decimal_keys:
            rows = [
                {**row, **{key: str(row.get(key)) if row.get(key) is not None else None for key in decimal_keys}}
                for row in rows
            ]
        return {"success": True, "rows": rows, "definition": get_lookup_definition(lookup_key)}
    except Error as exc:
        logger.exception("Tanım listesi alınamadı", exc_info=exc)
        errno = getattr(exc, "errno", None)
        if errno == 1146:
            return {"error": f"{lookup_key} tanım tablosu bulunamadı (1146). 017 veya 020 migration’ı eksik."}
        if errno == 1054:
            return {"error": f"{lookup_key} tablosunda beklenen kolon bulunamadı (1054). Temiz 017 migration’ı gerekli."}
        return {"error": f"{lookup_key} tanım listesi alınamadı ({errno or 'SQL'}): {str(exc).splitlines()[0][:180]}"}
    finally:
        _close_resources(cursor, conn)


def _lookup_payload(definition, data):
    data = data or {}
    values = {}
    for key, _label, field_type, _maxlength, _required in definition["columns"]:
        value = data.get(key)
        if isinstance(value, str):
            value = value.strip()
        if field_type in ("boolean", "number", "select"):
            value = _as_int(value)
        elif field_type == "decimal":
            value = _as_decimal(value)
            if value is not None and definition.get("table") == "Tbl_900_KdvTanimlari":
                value = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        values[key] = value
    return values


def _validate_lookup_payload(definition, data):
    values = _lookup_payload(definition, data)
    for key, label, field_type, maxlength, required in definition["columns"]:
        value = values.get(key)
        if required and (value is None or value == ""):
            return f"{label} zorunludur."
        if value not in (None, "") and field_type not in ("boolean", "number", "select") and len(str(value)) > maxlength:
            return f"{label} en fazla {maxlength} karakter olabilir."
        if field_type == "email" and value and ("@" not in str(value) or " " in str(value)):
            return f"{label} geçerli bir e-posta adresi olmalıdır."
        if field_type in ("boolean", "number", "select", "decimal") and value is None:
            return f"{label} için geçerli bir sayı/değer girilmelidir."
        if field_type == "boolean" and value not in (0, 1):
            return f"{label} için geçersiz durum değeri gönderildi."
        if field_type in ("number", "select", "decimal") and value < 0:
            return f"{label} negatif olamaz."
    if definition.get("table") == "Tbl_900_KdvTanimlari" and values.get("KdvOrani") > 100:
        return "KDV oranı 100’den büyük olamaz."
    if definition["pk"] == "dovizKodu" and values.get("dovizKodu"):
        values["dovizKodu"] = str(values["dovizKodu"]).upper()
    return None


def _lookup_exists(cursor, definition, values, row_id=None):
    conditions = []
    params = []
    for key, _label, _field_type, _maxlength, _required in definition["columns"]:
        conditions.append(f"{key}=%s")
        params.append(values.get(key))
    if row_id not in (None, ""):
        conditions.append(f"{definition['pk']}<>%s")
        params.append(row_id)
    cursor.execute(
        f"SELECT {definition['pk']} FROM {definition['table']} WHERE {' AND '.join(conditions)} LIMIT 1",
        tuple(params),
    )
    return cursor.fetchone() is not None


def _assign_next_sequence(cursor, definition, values):
    """Sıra No kullanıcıdan alınmaz; her tanım tablosunda bağımsız olarak artırılır."""
    for sequence_key in ("SiraNo", "siraNo"):
        if any(column[0] == sequence_key for column in definition["columns"]):
            cursor.execute(
                f"SELECT COALESCE(MAX({sequence_key}), 0) + 1 FROM {definition['table']}"
            )
            row = cursor.fetchone()
            values[sequence_key] = int((row[0] if row else 1) or 1)


def _preserve_sequence(cursor, definition, values, row_id):
    """Güncellemede sistemin verdiği sıra korunur; dışarıdan değiştirilemez."""
    for sequence_key in ("SiraNo", "siraNo"):
        if any(column[0] == sequence_key for column in definition["columns"]):
            cursor.execute(
                f"SELECT {sequence_key} FROM {definition['table']} WHERE {definition['pk']}=%s LIMIT 1",
                (row_id,),
            )
            row = cursor.fetchone()
            values[sequence_key] = int((row[0] if row and row[0] is not None else 1) or 1)


def create_lookup_row(lookup_key, data):
    definition = LOOKUP_DEFINITIONS.get(str(lookup_key or "").strip())
    if not definition:
        return {"error": "Geçersiz tanım alanı."}
    if definition.get("read_only"):
        return {"error": "Bu tanım mevcut stok kayıtlarından otomatik oluşturulur; ayrıca kayıt eklenemez."}
    error = _validate_lookup_payload(definition, data)
    if error:
        return {"error": error}
    values = _lookup_payload(definition, data)
    if definition["pk"] == "dovizKodu":
        values["dovizKodu"] = str(values["dovizKodu"]).upper()

    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        _assign_next_sequence(cursor, definition, values)
        if _lookup_exists(cursor, definition, values):
            conn.rollback()
            return {"error": "Aynı tanım zaten kayıtlı."}
        keys = [key for key, *_rest in definition["columns"]]
        placeholders = ", ".join(["%s"] * len(keys))
        cursor.execute(
            f"INSERT INTO {definition['table']} ({', '.join(keys)}) VALUES ({placeholders})",
            tuple(values[key] for key in keys),
        )
        conn.commit()
        return {"success": True, "id": cursor.lastrowid or values.get(definition["pk"])}
    except Error as exc:
        if conn:
            conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            return {"error": "Aynı tanım zaten kayıtlı."}
        return {"error": _safe_lookup_db_error(lookup_key, exc)}
    finally:
        _close_resources(cursor, conn)


def update_lookup_row(lookup_key, row_id, data):
    definition = LOOKUP_DEFINITIONS.get(str(lookup_key or "").strip())
    if not definition:
        return {"error": "Geçersiz tanım alanı."}
    if definition.get("read_only"):
        return {"error": "Bu tanım mevcut stok kayıtlarından otomatik oluşturulur; ayrıca değiştirilemez."}
    if row_id in (None, ""):
        return {"error": "Düzenlenecek kayıt kimliği gereklidir."}
    error = _validate_lookup_payload(definition, data)
    if error:
        return {"error": error}
    values = _lookup_payload(definition, data)
    if definition["pk"] == "dovizKodu":
        values["dovizKodu"] = str(values["dovizKodu"]).upper()

    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT {definition['pk']} FROM {definition['table']} WHERE {definition['pk']}=%s LIMIT 1",
            (row_id,),
        )
        existing_row = cursor.fetchone()
        if existing_row is None:
            conn.rollback()
            return {"error": "Düzenlenecek tanım kaydı bulunamadı."}
        current_key = existing_row[0]
        _preserve_sequence(cursor, definition, values, row_id)
        if str(current_key) != str(values.get(definition["pk"])):
            related_count = 0
            for relation in definition.get("relations", ()):
                relation_table, relation_column = relation[:2]
                relation_value = current_key
                if len(relation) > 2:
                    relation_target = relation[2]
                    cursor.execute(
                        f"SELECT {relation_target} FROM {definition['table']} WHERE {definition['pk']}=%s LIMIT 1",
                        (row_id,),
                    )
                    relation_row = cursor.fetchone()
                    relation_value = relation_row[0] if relation_row else current_key
                cursor.execute(
                    f"SELECT COUNT(*) FROM {relation_table} WHERE {relation_column}=%s",
                    (relation_value,),
                )
                count_row = cursor.fetchone()
                related_count += int((count_row[0] if count_row else 0) or 0)
            if related_count:
                conn.rollback()
                return {"error": "Bu tanım ilişkili olduğu için anahtar değeri değiştirilemez.", "related_count": related_count}
        if _lookup_exists(cursor, definition, values, row_id):
            conn.rollback()
            return {"error": "Aynı tanım zaten kayıtlı."}
        keys = [key for key, *_rest in definition["columns"]]
        cursor.execute(
            f"UPDATE {definition['table']} SET {', '.join(f'{key}=%s' for key in keys)} WHERE {definition['pk']}=%s",
            tuple(values[key] for key in keys) + (row_id,),
        )
        conn.commit()
        return {"success": True}
    except Error as exc:
        if conn:
            conn.rollback()
        if getattr(exc, "errno", None) in (1451, 1452):
            return {"error": "Tanım ilişkili olduğu için güncellenemedi."}
        if getattr(exc, "errno", None) == 1062:
            return {"error": "Aynı tanım zaten kayıtlı."}
        return {"error": _safe_lookup_db_error(lookup_key, exc)}
    finally:
        _close_resources(cursor, conn)


def delete_lookup_row(lookup_key, row_id):
    definition = LOOKUP_DEFINITIONS.get(str(lookup_key or "").strip())
    if not definition:
        return {"error": "Geçersiz tanım alanı."}
    if definition.get("read_only"):
        return {"error": "Bu tanım mevcut stok kayıtlarından otomatik oluşur; ayrıca silinemez."}
    if row_id in (None, ""):
        return {"error": "Silinecek kayıt kimliği gereklidir."}

    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        relation_counts = []
        for relation in definition.get("relations", ()):
            relation_table, relation_column = relation[:2]
            relation_value = row_id
            if len(relation) > 2:
                relation_target = relation[2]
                cursor.execute(
                    f"SELECT {relation_target} FROM {definition['table']} WHERE {definition['pk']}=%s LIMIT 1",
                    (row_id,),
                )
                relation_row = cursor.fetchone()
                relation_value = relation_row[0] if relation_row else row_id
            cursor.execute(
                f"SELECT COUNT(*) FROM {relation_table} WHERE {relation_column}=%s",
                (relation_value,),
            )
            count_row = cursor.fetchone()
            relation_counts.append(int((count_row[0] if count_row else 0) or 0))
        total_relations = sum(relation_counts)
        if total_relations:
            conn.rollback()
            return {
                "error": "Bu tanım ilişkili kayıtlar tarafından kullanılıyor; silinemez.",
                "related_count": total_relations,
            }
        cursor.execute(
            f"DELETE FROM {definition['table']} WHERE {definition['pk']}=%s",
            (row_id,),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return {"error": "Silinecek tanım kaydı bulunamadı."}
        conn.commit()
        return {"success": True}
    except Error as exc:
        if conn:
            conn.rollback()
        if getattr(exc, "errno", None) in (1451, 1452):
            return {"error": "Bu tanım ilişkili kayıtlar tarafından kullanılıyor; silinemez."}
        return {"error": _safe_lookup_db_error(lookup_key, exc)}
    finally:
        _close_resources(cursor, conn)


def get_lookup_definitions(include_option_rows=False):
    definitions = {key: get_lookup_definition(key) for key in LOOKUP_DEFINITIONS}
    if not include_option_rows:
        return definitions
    option_keys = set()
    for definition in definitions.values():
        for column in definition.get("columns", []):
            if column.get("optionsKey"):
                option_keys.add(column["optionsKey"])
    for option_key in option_keys:
        option_result = get_lookup_data(option_key)
        if option_result.get("success"):
            definitions[option_key]["rows"] = option_result.get("rows", [])
    return definitions


# Cari kartın çoklu adres yapısı: adres tipi FK'si ve tekil varsayılan adres kuralı.
def _address_payload(data):
    data = data or {}
    raw_default = data.get("varsayilanMi")
    try:
        default_value = int(raw_default) if raw_default not in (None, "") else 0
    except (TypeError, ValueError):
        default_value = None
    return {
        "cariID": _as_int(data.get("cariID")),
        "adresTipID": _as_int(data.get("adresTipID")),
        "adresBaslik": (data.get("adresBaslik") or "").strip(),
        "adresDetay": (data.get("adresDetay") or "").strip(),
        "il": (data.get("il") or "").strip() or None,
        "pk": (data.get("pk") or "").strip() or None,
        "varsayilanMi": default_value,
    }


def _validate_address(data, require_cari=True):
    values = _address_payload(data)
    if require_cari and not values["cariID"]:
        return "Geçerli bir cari ID gereklidir."
    if not values["adresTipID"]:
        return "Adres tipi zorunludur."
    if not values["adresBaslik"]:
        return "Adres başlığı zorunludur."
    if not values["adresDetay"]:
        return "Adres detayı zorunludur."
    if len(values["adresBaslik"]) > 100:
        return "Adres başlığı en fazla 100 karakter olabilir."
    if len(values["adresDetay"]) > 2000:
        return "Adres detayı en fazla 2000 karakter olabilir."
    if values["il"] and len(values["il"]) > 60:
        return "İl en fazla 60 karakter olabilir."
    if values["pk"] and (not values["pk"].isdigit() or len(values["pk"]) > 8):
        return "Adres PK yalnızca rakamlardan oluşmalı ve en fazla 8 karakter olmalıdır."
    if values["varsayilanMi"] not in (0, 1):
        return "Varsayılan adres değeri geçersiz."
    return None


def _address_exists(cursor, cari_id, address_id):
    cursor.execute(
        "SELECT adresID FROM Tbl_101_CariAdres WHERE adresID=%s AND cariID=%s LIMIT 1",
        (address_id, cari_id),
    )
    return cursor.fetchone() is not None


def _address_type_exists(cursor, address_type_id):
    cursor.execute(
        "SELECT adresTipID FROM Tbl_122_AdresTipi WHERE adresTipID=%s LIMIT 1",
        (address_type_id,),
    )
    return cursor.fetchone() is not None


def get_cari_addresses(cari_id):
    cari_id = _as_int(cari_id)
    if not cari_id:
        return {"error": "Geçerli bir cari ID gereklidir."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT a.adresID, a.cariID, a.adresTipID, t.adresTipAdi,
                   a.adresBaslik, a.adresDetay, a.il, a.pk,
                   a.varsayilanMi
            FROM Tbl_101_CariAdres a
            LEFT JOIN Tbl_122_AdresTipi t ON t.adresTipID=a.adresTipID
            WHERE a.cariID=%s
            ORDER BY a.varsayilanMi DESC, t.adresTipAdi, a.adresBaslik, a.adresID
            """,
            (cari_id,),
        )
        return {"success": True, "addresses": cursor.fetchall()}
    except Error as exc:
        logger.exception("Cari adresleri alınamadı", exc_info=exc)
        return {"error": "Cari adresleri veritabanı hatası nedeniyle alınamadı."}
    finally:
        _close_resources(cursor, conn)


def _set_default_address(cursor, cari_id, address_id):
    cursor.execute(
        "UPDATE Tbl_101_CariAdres SET varsayilanMi=0 WHERE cariID=%s AND adresID<>%s",
        (cari_id, address_id),
    )


def create_cari_address(data):
    error = _validate_address(data)
    if error:
        return {"error": error}
    values = _address_payload(data)
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT cariID FROM Tbl_100_Cari WHERE cariID=%s LIMIT 1", (values["cariID"],))
        if cursor.fetchone() is None:
            conn.rollback()
            return {"error": "Cari kart bulunamadı."}
        if not _address_type_exists(cursor, values["adresTipID"]):
            conn.rollback()
            return {"error": "Seçilen adres tipi bulunamadı."}
        cursor.execute(
            """
            INSERT INTO Tbl_101_CariAdres
                (cariID, adresTipID, adresBaslik, adresDetay, il, pk, varsayilanMi)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                values["cariID"], values["adresTipID"], values["adresBaslik"],
                values["adresDetay"], values["il"], values["pk"],
                values["varsayilanMi"],
            ),
        )
        address_id = cursor.lastrowid
        if values["varsayilanMi"] == 1:
            _set_default_address(cursor, values["cariID"], address_id)
        after = _fetch_row_dict(
            cursor,
            "SELECT * FROM Tbl_101_CariAdres WHERE adresID=%s AND cariID=%s LIMIT 1",
            (address_id, values["cariID"]),
        )
        _record_cari_child_audit(
            cursor, values["cariID"], "ADDRESS_CREATE", None, after,
            _change_reason(data, "Adres eklendi"), data.get("_kullaniciID"),
        )
        conn.commit()
        return {"success": True, "id": address_id}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


def update_cari_address(address_id, data):
    address_id = _as_int(address_id)
    if not address_id:
        return {"error": "Geçerli bir adres ID gereklidir."}
    error = _validate_address(data)
    if error:
        return {"error": error}
    values = _address_payload(data)
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        before = _fetch_row_dict(
            cursor,
            "SELECT * FROM Tbl_101_CariAdres WHERE adresID=%s AND cariID=%s LIMIT 1",
            (address_id, values["cariID"]),
        )
        if before is None:
            conn.rollback()
            return {"error": "Güncellenecek cari adresi bulunamadı."}
        if not _address_type_exists(cursor, values["adresTipID"]):
            conn.rollback()
            return {"error": "Seçilen adres tipi bulunamadı."}
        cursor.execute(
            """
            UPDATE Tbl_101_CariAdres SET
                adresTipID=%s, adresBaslik=%s, adresDetay=%s,
                il=%s, pk=%s, varsayilanMi=%s
            WHERE adresID=%s AND cariID=%s
            """,
            (
                values["adresTipID"], values["adresBaslik"], values["adresDetay"],
                values["il"], values["pk"], values["varsayilanMi"],
                address_id, values["cariID"],
            ),
        )
        if values["varsayilanMi"] == 1:
            _set_default_address(cursor, values["cariID"], address_id)
        after = _fetch_row_dict(
            cursor,
            "SELECT * FROM Tbl_101_CariAdres WHERE adresID=%s AND cariID=%s LIMIT 1",
            (address_id, values["cariID"]),
        )
        _record_cari_child_audit(
            cursor, values["cariID"], "ADDRESS_UPDATE", before, after,
            _change_reason(data, "Adres güncellendi"), data.get("_kullaniciID"),
        )
        conn.commit()
        return {"success": True}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


def delete_cari_address(address_id, cari_id, reason=None, user_id=None):
    address_id = _as_int(address_id)
    cari_id = _as_int(cari_id)
    if not address_id or not cari_id:
        return {"error": "Geçerli cari ve adres ID bilgisi gereklidir."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        before = _fetch_row_dict(
            cursor,
            "SELECT * FROM Tbl_101_CariAdres WHERE adresID=%s AND cariID=%s LIMIT 1",
            (address_id, cari_id),
        )
        if before is None:
            conn.rollback()
            return {"error": "Silinecek cari adresi bulunamadı."}
        was_default = int(before.get("varsayilanMi") or 0) == 1
        cursor.execute(
            "DELETE FROM Tbl_101_CariAdres WHERE adresID=%s AND cariID=%s",
            (address_id, cari_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return {"error": "Cari adresi silinemedi."}
        if was_default:
            cursor.execute(
                "SELECT adresID FROM Tbl_101_CariAdres WHERE cariID=%s ORDER BY adresID LIMIT 1",
                (cari_id,),
            )
            replacement = cursor.fetchone()
            if replacement:
                cursor.execute(
                    "UPDATE Tbl_101_CariAdres SET varsayilanMi=1 WHERE adresID=%s AND cariID=%s",
                    (replacement[0], cari_id),
                )
        _record_cari_child_audit(
            cursor, cari_id, "ADDRESS_DELETE", before, None,
            reason or "Adres silindi", user_id,
        )
        conn.commit()
        return {"success": True}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


# Cari iletişimleri: iletişim tipi FK'si ve cari + iletişim tipi bazında tek varsayılan kayıt.
def _communication_payload(data):
    data = data or {}
    try:
        default_value = int(data.get("varsayilanMi")) if data.get("varsayilanMi") not in (None, "") else 0
    except (TypeError, ValueError):
        default_value = None
    return {
        "cariID": _as_int(data.get("cariID")),
        "iletisimTipID": _as_int(data.get("iletisimTipID")),
        "iletisimAciklama": (data.get("iletisimAciklama") or "").strip(),
        "varsayilanMi": default_value,
    }


def _validate_communication(data):
    values = _communication_payload(data)
    if not values["cariID"]:
        return "Geçerli bir cari ID gereklidir."
    if not values["iletisimTipID"]:
        return "İletişim tipi zorunludur."
    if not values["iletisimAciklama"]:
        return "İletişim bilgisi zorunludur."
    if len(values["iletisimAciklama"]) > 255:
        return "İletişim bilgisi en fazla 255 karakter olabilir."
    if values["varsayilanMi"] not in (0, 1):
        return "Varsayılan iletişim değeri geçersiz."
    return None


def _communication_type_exists(cursor, communication_type_id):
    cursor.execute(
        "SELECT iletisimTipID FROM Tbl_121_IletisimTipi WHERE iletisimTipID=%s LIMIT 1",
        (communication_type_id,),
    )
    return cursor.fetchone() is not None


def get_cari_communications(cari_id):
    cari_id = _as_int(cari_id)
    if not cari_id:
        return {"error": "Geçerli bir cari ID gereklidir."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT i.iletisimID, i.cariID, i.iletisimTipID,
                   t.iletisimAdi AS iletisimTipAdi,
                   i.iletisimAciklama, i.varsayilanMi
            FROM Tbl_103_Iletisim i
            LEFT JOIN Tbl_121_IletisimTipi t ON t.iletisimTipID=i.iletisimTipID
            WHERE i.cariID=%s
            ORDER BY i.varsayilanMi DESC, t.iletisimAdi, i.iletisimID
            """,
            (cari_id,),
        )
        return {"success": True, "communications": cursor.fetchall()}
    except Error as exc:
        logger.exception("Cari iletişimleri alınamadı", exc_info=exc)
        return {"error": "Cari iletişimleri veritabanı hatası nedeniyle alınamadı."}
    finally:
        _close_resources(cursor, conn)


def _communication_exists(cursor, cari_id, communication_id):
    cursor.execute(
        "SELECT iletisimID FROM Tbl_103_Iletisim WHERE iletisimID=%s AND cariID=%s LIMIT 1",
        (communication_id, cari_id),
    )
    return cursor.fetchone() is not None


def _set_default_communication(cursor, cari_id, communication_type_id, communication_id):
    cursor.execute(
        """
        UPDATE Tbl_103_Iletisim
        SET varsayilanMi=0
        WHERE cariID=%s AND iletisimTipID=%s AND iletisimID<>%s
        """,
        (cari_id, communication_type_id, communication_id),
    )


def create_cari_communication(data):
    error = _validate_communication(data)
    if error:
        return {"error": error}
    values = _communication_payload(data)
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT cariID FROM Tbl_100_Cari WHERE cariID=%s LIMIT 1", (values["cariID"],))
        if cursor.fetchone() is None:
            conn.rollback()
            return {"error": "Cari kart bulunamadı."}
        if not _communication_type_exists(cursor, values["iletisimTipID"]):
            conn.rollback()
            return {"error": "Seçilen iletişim tipi bulunamadı."}
        cursor.execute(
            """
            INSERT INTO Tbl_103_Iletisim
                (cariID, iletisimTipID, iletisimAciklama, varsayilanMi)
            VALUES (%s, %s, %s, %s)
            """,
            (values["cariID"], values["iletisimTipID"], values["iletisimAciklama"], values["varsayilanMi"]),
        )
        communication_id = cursor.lastrowid
        if values["varsayilanMi"] == 1:
            _set_default_communication(cursor, values["cariID"], values["iletisimTipID"], communication_id)
        after = _fetch_row_dict(
            cursor,
            "SELECT * FROM Tbl_103_Iletisim WHERE iletisimID=%s AND cariID=%s LIMIT 1",
            (communication_id, values["cariID"]),
        )
        _record_cari_child_audit(
            cursor, values["cariID"], "CONTACT_CREATE", None, after,
            _change_reason(data, "İletişim eklendi"), data.get("_kullaniciID"),
        )
        conn.commit()
        return {"success": True, "id": communication_id}
    except Error as exc:
        if conn:
            conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            return {"error": "Aynı iletişim kaydı zaten mevcut."}
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


def update_cari_communication(communication_id, data):
    communication_id = _as_int(communication_id)
    if not communication_id:
        return {"error": "Geçerli bir iletişim ID gereklidir."}
    error = _validate_communication(data)
    if error:
        return {"error": error}
    values = _communication_payload(data)
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        before = _fetch_row_dict(
            cursor,
            "SELECT * FROM Tbl_103_Iletisim WHERE iletisimID=%s AND cariID=%s LIMIT 1",
            (communication_id, values["cariID"]),
        )
        if before is None:
            conn.rollback()
            return {"error": "Güncellenecek iletişim kaydı bulunamadı."}
        if not _communication_type_exists(cursor, values["iletisimTipID"]):
            conn.rollback()
            return {"error": "Seçilen iletişim tipi bulunamadı."}
        cursor.execute(
            """
            UPDATE Tbl_103_Iletisim SET
                iletisimTipID=%s, iletisimAciklama=%s, varsayilanMi=%s
            WHERE iletisimID=%s AND cariID=%s
            """,
            (values["iletisimTipID"], values["iletisimAciklama"], values["varsayilanMi"], communication_id, values["cariID"]),
        )
        if values["varsayilanMi"] == 1:
            _set_default_communication(cursor, values["cariID"], values["iletisimTipID"], communication_id)
        after = _fetch_row_dict(
            cursor,
            "SELECT * FROM Tbl_103_Iletisim WHERE iletisimID=%s AND cariID=%s LIMIT 1",
            (communication_id, values["cariID"]),
        )
        _record_cari_child_audit(
            cursor, values["cariID"], "CONTACT_UPDATE", before, after,
            _change_reason(data, "İletişim güncellendi"), data.get("_kullaniciID"),
        )
        conn.commit()
        return {"success": True}
    except Error as exc:
        if conn:
            conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            return {"error": "Aynı iletişim kaydı zaten mevcut."}
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


def delete_cari_communication(communication_id, cari_id, reason=None, user_id=None):
    communication_id = _as_int(communication_id)
    cari_id = _as_int(cari_id)
    if not communication_id or not cari_id:
        return {"error": "Geçerli cari ve iletişim ID bilgisi gereklidir."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        before = _fetch_row_dict(
            cursor,
            "SELECT * FROM Tbl_103_Iletisim WHERE iletisimID=%s AND cariID=%s LIMIT 1",
            (communication_id, cari_id),
        )
        if before is None:
            conn.rollback()
            return {"error": "Silinecek iletişim kaydı bulunamadı."}
        was_default = int(before.get("varsayilanMi") or 0) == 1
        communication_type_id = int(before.get("iletisimTipID") or 0)
        cursor.execute(
            "DELETE FROM Tbl_103_Iletisim WHERE iletisimID=%s AND cariID=%s",
            (communication_id, cari_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return {"error": "İletişim kaydı silinemedi."}
        if was_default:
            cursor.execute(
                "SELECT iletisimID FROM Tbl_103_Iletisim WHERE cariID=%s AND iletisimTipID=%s ORDER BY iletisimID LIMIT 1",
                (cari_id, communication_type_id),
            )
            replacement = cursor.fetchone()
            if replacement:
                cursor.execute(
                    "UPDATE Tbl_103_Iletisim SET varsayilanMi=1 WHERE iletisimID=%s AND cariID=%s",
                    (replacement[0], cari_id),
                )
        _record_cari_child_audit(
            cursor, cari_id, "CONTACT_DELETE", before, None,
            reason or "İletişim silindi", user_id,
        )
        conn.commit()
        return {"success": True}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)



def build_cari_belge_snapshot(cari_id, belge_tipi="FATURA", belge_id=None, belge_no=None, belge_tarihi=None, address_id=None):
    """Belge oluşturulduğu andaki cari, vergi, ticari ve fatura adresi bilgilerini toplar."""
    cari_id = _as_int(cari_id)
    if not cari_id:
        return {"error": "Geçerli bir cari ID gereklidir."}
    cari = get_cari_detay(cari_id)
    if not cari:
        return {"error": "Cari kart bulunamadı."}
    address_result = get_cari_addresses(cari_id)
    addresses = address_result.get("addresses", []) if address_result.get("success") else []
    billing_addresses = [item for item in addresses if item.get("adresTipAdi") == "Fatura Adresi"]
    selected_address = None
    if address_id:
        selected_address = next((item for item in billing_addresses if _as_int(item.get("adresID")) == _as_int(address_id)), None)
    if selected_address is None:
        selected_address = next((item for item in billing_addresses if _as_int(item.get("varsayilanMi")) == 1), None)
    if selected_address is None and billing_addresses:
        selected_address = billing_addresses[0]
    person_name = " ".join(filter(None, [(cari.get("ad") or "").strip(), (cari.get("soyad") or "").strip()]))
    cari_unvan = (cari.get("firmaAdi") or "").strip() or person_name or cari.get("cariKod")
    snapshot = {
        "cari": {
            "cariID": cari.get("cariID"),
            "cariKod": cari.get("cariKod"),
            "cariUnvan": cari_unvan,
            "sahisMi": cari.get("sahisMi"),
            "vergiDairesi": cari.get("vergiDairesi"),
            "vergiNo": cari.get("vergiNo"),
            "tckn": cari.get("tckn"),
            "vergiMukellefiMi": cari.get("vergiMukellefiMi"),
            "vergiStatusu": cari.get("vergiStatusu"),
            "kdvIstisnaMi": cari.get("kdvIstisnaMi"),
            "kdvIstisnaKodu": cari.get("kdvIstisnaKodu"),
            "tevkifatMi": cari.get("tevkifatMi"),
            "tevkifatKodu": cari.get("tevkifatKodu"),
            "dovizCinsi": cari.get("dovizCinsi"),
            "odemeTipID": cari.get("odemeTipID"),
            "odemeSekliID": cari.get("odemeSekliID"),
            "vadeGunu": cari.get("vadeGunu"),
            "eFaturaMusterisiMi": cari.get("eFaturaMusterisiMi"),
            "eFaturaEtiketi": cari.get("eFaturaEtiketi"),
        },
        "faturaAdresi": selected_address or {},
    }
    return {
        "success": True,
        "cariID": cari_id,
        "belgeTipi": belge_tipi,
        "belgeID": str(belge_id) if belge_id is not None else None,
        "belgeNo": belge_no,
        "belgeTarihi": belge_tarihi,
        "snapshot": snapshot,
    }


def save_cari_belge_snapshot(snapshot_data):
    if not snapshot_data or not snapshot_data.get("success"):
        return snapshot_data or {"error": "Snapshot verisi oluşturulamadı."}
    if not snapshot_data.get("belgeID"):
        return {"error": "Snapshot için belge ID gereklidir."}
    snapshot = snapshot_data["snapshot"]
    cari = snapshot.get("cari", {})
    address = snapshot.get("faturaAdresi", {}) or {}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO Tbl_900_CariBelgeSnapshot
                (cariID, belgeTipi, belgeID, belgeNo, belgeTarihi,
                 cariKod, cariUnvan, sahisMi, vergiDairesi, vergiNo,
                 vergiStatusu, adresDetay, il, ilce, pk, ulkeID,
                 dovizCinsi, odemeTipID, odemeSekliID, vadeGunu,
                 eFaturaMusterisiMi, eFaturaEtiketi, kdvIstisnaMi,
                 kdvIstisnaKodu, tevkifatMi, tevkifatKodu, snapshotJSON)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                belgeNo=VALUES(belgeNo), belgeTarihi=VALUES(belgeTarihi),
                snapshotJSON=VALUES(snapshotJSON)
            """,
            (
                snapshot_data["cariID"], snapshot_data["belgeTipi"], snapshot_data["belgeID"],
                snapshot_data.get("belgeNo"), snapshot_data.get("belgeTarihi"),
                cari.get("cariKod"), cari.get("cariUnvan"), cari.get("sahisMi"),
                cari.get("vergiDairesi"), cari.get("vergiNo"), cari.get("vergiStatusu"),
                address.get("adresDetay"), address.get("il"), address.get("ilce"), address.get("pk"), address.get("ulkeID"),
                cari.get("dovizCinsi"), cari.get("odemeTipID"), cari.get("odemeSekliID"), cari.get("vadeGunu"),
                cari.get("eFaturaMusterisiMi"), cari.get("eFaturaEtiketi"), cari.get("kdvIstisnaMi"),
                cari.get("kdvIstisnaKodu"), cari.get("tevkifatMi"), cari.get("tevkifatKodu"), _json_snapshot(snapshot),
            ),
        )
        conn.commit()
        return {"success": True, "snapshotID": cursor.lastrowid, "snapshot": snapshot}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


# P2: cari kalite, birleştirme ve kredi limiti onay servisleri.
def _cari_display_name_from_row(row):
    company = (row.get("firmaAdi") or "").strip()
    person = " ".join(filter(None, [(row.get("ad") or "").strip(), (row.get("soyad") or "").strip()]))
    return company or person or row.get("cariKod") or f"Cari #{row.get('cariID')}"


def get_cari_duplicate_candidates(cari_id):
    cari_id = _as_int(cari_id)
    if not cari_id:
        return {"error": "Geçerli bir cari ID gereklidir."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT c.cariID, c.cariKod, c.firmaAdi, c.ad, c.soyad,
                   c.vergiNo, c.tckn, c.durum, c.birlesmeDurumu,
                   ct.cariTipAdi
            FROM Tbl_100_Cari c
            LEFT JOIN Tbl_101_CariTip ct ON ct.cariTipID=c.cariTipID
            WHERE c.cariID=%s
            LIMIT 1
            """,
            (cari_id,),
        )
        source = cursor.fetchone()
        if source is None:
            return {"error": "Cari kart bulunamadı."}
        source_name = _cari_display_name_from_row(source)
        source_name_normalized = "".join(source_name.casefold().split())
        cursor.execute(
            """
            SELECT c.cariID, c.cariKod, c.firmaAdi, c.ad, c.soyad,
                   c.vergiNo, c.tckn, c.durum, c.birlesmeDurumu,
                   ct.cariTipAdi
            FROM Tbl_100_Cari c
            LEFT JOIN Tbl_101_CariTip ct ON ct.cariTipID=c.cariTipID
            WHERE c.cariID<>%s
              AND c.birlesmeDurumu='AKTIF'
              AND (
                    (c.vergiNo IS NOT NULL AND c.vergiNo<>'' AND c.vergiNo=%s)
                 OR (c.tckn IS NOT NULL AND c.tckn<>'' AND c.tckn=%s)
                 OR LOWER(REPLACE(REPLACE(TRIM(COALESCE(c.firmaAdi, CONCAT(COALESCE(c.ad, ''), ' ', COALESCE(c.soyad, '')))), ' ', ''), '.', ''))=%s
              )
            ORDER BY c.cariID DESC
            LIMIT 25
            """,
            (cari_id, source.get("vergiNo"), source.get("tckn"), source_name_normalized.replace(".", "")),
        )
        candidates = cursor.fetchall()
        for candidate in candidates:
            candidate["displayName"] = _cari_display_name_from_row(candidate)
        return {"success": True, "source": source, "candidates": candidates}
    except Error as exc:
        logger.exception("Mükerrer cari adayları alınamadı", exc_info=exc)
        return {"error": "Mükerrer cari adayları veritabanı hatası nedeniyle alınamadı."}
    finally:
        _close_resources(cursor, conn)


def create_cari_merge_request(source_cari_id, target_cari_id, reason, user_id=None):
    source_cari_id = _as_int(source_cari_id)
    target_cari_id = _as_int(target_cari_id)
    reason = str(reason or "").strip()
    if not source_cari_id or not target_cari_id or source_cari_id == target_cari_id:
        return {"error": "Kaynak ve hedef cari farklı ve geçerli olmalıdır."}
    if not reason:
        return {"error": "Birleştirme nedeni zorunludur."}
    if len(reason) > 500:
        return {"error": "Birleştirme nedeni en fazla 500 karakter olabilir."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT cariID, durum, birlesmeDurumu FROM Tbl_100_Cari WHERE cariID IN (%s, %s) FOR UPDATE",
            (source_cari_id, target_cari_id),
        )
        rows = {int(row["cariID"]): row for row in cursor.fetchall()}
        if source_cari_id not in rows or target_cari_id not in rows:
            conn.rollback()
            return {"error": "Kaynak veya hedef cari bulunamadı."}
        if rows[source_cari_id].get("birlesmeDurumu") != "AKTIF":
            conn.rollback()
            return {"error": "Kaynak cari zaten birleştirilmiş veya pasif durumdadır."}
        if rows[target_cari_id].get("birlesmeDurumu") != "AKTIF" or int(rows[target_cari_id].get("durum") or 0) != 1:
            conn.rollback()
            return {"error": "Hedef cari aktif ve birleştirmeye uygun olmalıdır."}
        cursor.execute(
            "SELECT talepID FROM Tbl_100_CariBirlesmeTalep WHERE kaynakCariID=%s AND durum='BEKLEMEDE' LIMIT 1",
            (source_cari_id,),
        )
        if cursor.fetchone():
            conn.rollback()
            return {"error": "Bu kaynak cari için bekleyen birleştirme talebi zaten var."}
        cursor.execute(
            """
            INSERT INTO Tbl_100_CariBirlesmeTalep
                (kaynakCariID, hedefCariID, durum, talepNedeni, talepEdenKullaniciID)
            VALUES (%s, %s, 'BEKLEMEDE', %s, %s)
            """,
            (source_cari_id, target_cari_id, reason, _as_int(user_id)),
        )
        conn.commit()
        return {"success": True, "talepID": cursor.lastrowid}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


def decide_cari_merge_request(talep_id, decision, user_id=None, note=None):
    talep_id = _as_int(talep_id)
    decision = str(decision or "").strip().upper()
    note = str(note or "").strip() or None
    if decision not in {"ONAYLA", "REDDET"}:
        return {"error": "Geçersiz birleştirme kararı."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Tbl_100_CariBirlesmeTalep WHERE talepID=%s FOR UPDATE", (talep_id,))
        request_row = cursor.fetchone()
        if request_row is None:
            conn.rollback()
            return {"error": "Birleştirme talebi bulunamadı."}
        if request_row.get("durum") != "BEKLEMEDE":
            conn.rollback()
            return {"error": "Bu birleştirme talebi daha önce karara bağlandı."}
        if decision == "REDDET":
            cursor.execute(
                "UPDATE Tbl_100_CariBirlesmeTalep SET durum='REDDEDILDI', kararVerenKullaniciID=%s, kararTarihi=NOW(), kararNotu=%s WHERE talepID=%s",
                (_as_int(user_id), note, talep_id),
            )
            conn.commit()
            return {"success": True, "status": "REDDEDILDI"}
        cursor.execute(
            "SELECT * FROM Tbl_100_Cari WHERE cariID IN (%s, %s) FOR UPDATE",
            (request_row["kaynakCariID"], request_row["hedefCariID"]),
        )
        rows = {int(row["cariID"]): row for row in cursor.fetchall()}
        source = rows.get(int(request_row["kaynakCariID"]))
        target = rows.get(int(request_row["hedefCariID"]))
        if source is None or target is None:
            conn.rollback()
            return {"error": "Birleştirme carilerinden biri bulunamadı."}
        if source.get("birlesmeDurumu") != "AKTIF" or target.get("birlesmeDurumu") != "AKTIF" or int(target.get("durum") or 0) != 1:
            conn.rollback()
            return {"error": "Kaynak ve hedef carinin güncel durumu birleştirmeye uygun değil."}
        cursor.execute(
            """
            UPDATE Tbl_100_Cari
            SET durum=0, birlesmeDurumu='BIRLESTI', birlesmeHedefCariID=%s,
                birlesmeTarihi=NOW(), birlesmeNedeni=%s
            WHERE cariID=%s
            """,
            (target["cariID"], request_row["talepNedeni"], source["cariID"]),
        )
        after_source = dict(source)
        after_source.update({"durum": 0, "birlesmeDurumu": "BIRLESTI", "birlesmeHedefCariID": target["cariID"], "birlesmeNedeni": request_row["talepNedeni"]})
        _record_cari_version_and_audit(
            cursor, source["cariID"], source, after_source,
            request_row["talepNedeni"], user_id, "MERGE_APPROVE",
        )
        cursor.execute(
            "UPDATE Tbl_100_CariBirlesmeTalep SET durum='ONAYLANDI', kararVerenKullaniciID=%s, kararTarihi=NOW(), kararNotu=%s WHERE talepID=%s",
            (_as_int(user_id), note, talep_id),
        )
        conn.commit()
        return {"success": True, "status": "ONAYLANDI", "sourceCariID": source["cariID"], "targetCariID": target["cariID"]}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


def create_cari_credit_request(cari_id, requested_limit, requested_days, reason, user_id=None):
    cari_id = _as_int(cari_id)
    requested_limit = _as_decimal(requested_limit, default=None)
    requested_days = _as_int(requested_days)
    reason = str(reason or "").strip()
    if not cari_id or requested_limit is None or requested_limit < 0:
        return {"error": "Geçerli bir kredi limiti gereklidir."}
    if requested_days is None or requested_days < 0 or requested_days > 3650:
        return {"error": "Vade günü 0 ile 3650 arasında olmalıdır."}
    if not reason:
        return {"error": "Kredi limiti onay nedeni zorunludur."}
    if len(reason) > 500:
        return {"error": "Kredi limiti onay nedeni en fazla 500 karakter olabilir."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT cariID, riskLimiti, vadeGunu FROM Tbl_100_Cari WHERE cariID=%s FOR UPDATE", (cari_id,))
        cari = cursor.fetchone()
        if cari is None:
            conn.rollback()
            return {"error": "Cari kart bulunamadı."}
        cursor.execute("SELECT krediOnayID FROM Tbl_100_CariKrediOnay WHERE cariID=%s AND durum='BEKLEMEDE' LIMIT 1", (cari_id,))
        if cursor.fetchone():
            conn.rollback()
            return {"error": "Bu cari için bekleyen kredi limiti onayı zaten var."}
        cursor.execute(
            """
            INSERT INTO Tbl_100_CariKrediOnay
                (cariID, mevcutRiskLimiti, talepRiskLimiti, mevcutVadeGunu, talepVadeGunu,
                 durum, talepNedeni, talepEdenKullaniciID)
            VALUES (%s, %s, %s, %s, %s, 'BEKLEMEDE', %s, %s)
            """,
            (cari_id, cari.get("riskLimiti"), requested_limit, cari.get("vadeGunu"), requested_days, reason, _as_int(user_id)),
        )
        conn.commit()
        return {"success": True, "krediOnayID": cursor.lastrowid}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


def decide_cari_credit_request(approval_id, decision, user_id=None, note=None):
    approval_id = _as_int(approval_id)
    decision = str(decision or "").strip().upper()
    note = str(note or "").strip() or None
    if decision not in {"ONAYLA", "REDDET"}:
        return {"error": "Geçersiz kredi limiti kararı."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Tbl_100_CariKrediOnay WHERE krediOnayID=%s FOR UPDATE", (approval_id,))
        approval = cursor.fetchone()
        if approval is None:
            conn.rollback()
            return {"error": "Kredi limiti onayı bulunamadı."}
        if approval.get("durum") != "BEKLEMEDE":
            conn.rollback()
            return {"error": "Bu kredi limiti talebi daha önce karara bağlandı."}
        if decision == "REDDET":
            cursor.execute(
                "UPDATE Tbl_100_CariKrediOnay SET durum='REDDEDILDI', kararVerenKullaniciID=%s, kararTarihi=NOW(), kararNotu=%s WHERE krediOnayID=%s",
                (_as_int(user_id), note, approval_id),
            )
            conn.commit()
            return {"success": True, "status": "REDDEDILDI"}
        cursor.execute("SELECT * FROM Tbl_100_Cari WHERE cariID=%s FOR UPDATE", (approval["cariID"],))
        before = cursor.fetchone()
        if before is None:
            conn.rollback()
            return {"error": "Cari kart bulunamadı."}
        cursor.execute(
            "UPDATE Tbl_100_Cari SET riskLimiti=%s, vadeGunu=%s WHERE cariID=%s",
            (approval["talepRiskLimiti"], approval["talepVadeGunu"], approval["cariID"]),
        )
        after = dict(before)
        after.update({"riskLimiti": approval["talepRiskLimiti"], "vadeGunu": approval["talepVadeGunu"]})
        _record_cari_version_and_audit(
            cursor, approval["cariID"], before, after,
            approval["talepNedeni"], user_id, "CREDIT_APPROVE",
        )
        cursor.execute(
            "UPDATE Tbl_100_CariKrediOnay SET durum='ONAYLANDI', kararVerenKullaniciID=%s, kararTarihi=NOW(), kararNotu=%s WHERE krediOnayID=%s",
            (_as_int(user_id), note, approval_id),
        )
        conn.commit()
        return {"success": True, "status": "ONAYLANDI"}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)


def get_pending_cari_workflow():
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT m.talepID, 'MERGE' AS islemTipi, m.kaynakCariID AS cariID,
                   m.hedefCariID, m.talepNedeni, m.talepTarihi,
                   s.cariKod AS kaynakCariKod, t.cariKod AS hedefCariKod
            FROM Tbl_100_CariBirlesmeTalep m
            JOIN Tbl_100_Cari s ON s.cariID=m.kaynakCariID
            JOIN Tbl_100_Cari t ON t.cariID=m.hedefCariID
            WHERE m.durum='BEKLEMEDE'
            ORDER BY m.talepTarihi ASC
            """
        )
        merges = cursor.fetchall()
        cursor.execute(
            """
            SELECT k.krediOnayID AS talepID, 'CREDIT' AS islemTipi, k.cariID,
                   k.talepRiskLimiti, k.talepVadeGunu, k.talepNedeni,
                   k.talepTarihi, c.cariKod
            FROM Tbl_100_CariKrediOnay k
            JOIN Tbl_100_Cari c ON c.cariID=k.cariID
            WHERE k.durum='BEKLEMEDE'
            ORDER BY k.talepTarihi ASC
            """
        )
        credits = cursor.fetchall()
        return {"success": True, "mergeRequests": merges, "creditRequests": credits}
    except Error as exc:
        return {"error": _safe_db_error(exc)}
    finally:
        _close_resources(cursor, conn)
