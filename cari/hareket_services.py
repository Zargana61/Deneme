import json
import logging
import uuid
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from database import get_db_connection
from mysql.connector import Error

from .doviz_services import get_rate

logger = logging.getLogger(__name__)

MONEY = Decimal("0.01")
QUANTITY = Decimal("0.0001")

BELGE_TIPLERI = [
    {"code": "FATURA", "label": "Fatura", "icon": "fa-file-invoice-dollar", "group": "Belge"},
    {"code": "TAHSILAT", "label": "Tahsilat", "icon": "fa-hand-holding-dollar", "group": "Finans"},
    {"code": "TEDIYE", "label": "Tediye / Ödeme", "icon": "fa-money-bill-transfer", "group": "Finans"},
    {"code": "CEK", "label": "Çek", "icon": "fa-money-check", "group": "Kıymetli Evrak"},
    {"code": "SENET", "label": "Senet", "icon": "fa-file-signature", "group": "Kıymetli Evrak"},
    {"code": "KREDI", "label": "Kredi / Finansman", "icon": "fa-building-columns", "group": "Finans"},
    {"code": "DEVIR", "label": "Devir", "icon": "fa-right-left", "group": "Diğer"},
    {"code": "MAHSUP", "label": "Mahsup", "icon": "fa-scale-balanced", "group": "Diğer"},
    {"code": "DIGER", "label": "Diğer", "icon": "fa-ellipsis", "group": "Diğer"},
]
BELGE_TIPLERI_MAP = {item["code"]: item for item in BELGE_TIPLERI}
FATURA_TIPLERI = ("Satış", "Alış", "Alınan Hizmet", "Verilen Hizmet")
DURUM_LERI = ("BEKLEMEDE", "TAMAMLANDI", "KISMI", "IPTAL")
DURUM_LABELS = {
    "BEKLEMEDE": "Beklemede",
    "TAMAMLANDI": "Tamamlandı",
    "KISMI": "Kısmi",
    "IPTAL": "İptal",
}
STATUS_TRANSITIONS = {
    "BEKLEMEDE": {"BEKLEMEDE", "KISMI", "TAMAMLANDI", "IPTAL"},
    "KISMI": {"KISMI", "TAMAMLANDI", "IPTAL"},
    "TAMAMLANDI": {"TAMAMLANDI", "IPTAL"},
    "IPTAL": {"IPTAL"},
}
DOVIZLER_FALLBACK = [
    {"dovizKodu": "TRY", "dovizSembol": "₺", "dovizAdi": "Türk Lirası"},
    {"dovizKodu": "USD", "dovizSembol": "$", "dovizAdi": "Amerikan Doları"},
    {"dovizKodu": "EUR", "dovizSembol": "€", "dovizAdi": "Euro"},
    {"dovizKodu": "GBP", "dovizSembol": "£", "dovizAdi": "İngiliz Sterlini"},
]
BELGE_ALT_TIPLERI_FALLBACK = [
    {"belgeKodu": "SATIS_FATURA", "belgeAdi": "Toptan Satış Faturası", "belgeAilesi": "FATURA", "formKodu": "FATURA", "bakiyeEtkisi": "BORC", "varsayilanYonu": "B", "aktifMi": 1, "menuGrubu": "Satış ve Pazarlama"},
    {"belgeKodu": "ALIS_FATURA", "belgeAdi": "Alım Faturası", "belgeAilesi": "FATURA", "formKodu": "FATURA", "bakiyeEtkisi": "ALACAK", "varsayilanYonu": "A", "aktifMi": 1, "menuGrubu": "Satın Alma"},
    {"belgeKodu": "SATILAN_HIZMET_FATURA", "belgeAdi": "Satılan Hizmet Faturası", "belgeAilesi": "FATURA", "formKodu": "FATURA", "bakiyeEtkisi": "BORC", "varsayilanYonu": "B", "aktifMi": 1, "menuGrubu": "Satış ve Pazarlama"},
    {"belgeKodu": "ALINAN_HIZMET_FATURA", "belgeAdi": "Alınan Hizmet Faturası", "belgeAilesi": "FATURA", "formKodu": "FATURA", "bakiyeEtkisi": "ALACAK", "varsayilanYonu": "A", "aktifMi": 1, "menuGrubu": "Satın Alma"},
    {"belgeKodu": "NAKIT_TAHSILAT", "belgeAdi": "Nakit Tahsilat Makbuzu", "belgeAilesi": "TAHSILAT", "formKodu": "TAHSILAT", "bakiyeEtkisi": "ALACAK", "varsayilanYonu": "A", "aktifMi": 1, "menuGrubu": "Tahsilat"},
    {"belgeKodu": "POS_TAHSILAT", "belgeAdi": "Kredi Kartı Tahsilat Fişi (POS)", "belgeAilesi": "TAHSILAT", "formKodu": "TAHSILAT", "bakiyeEtkisi": "ALACAK", "varsayilanYonu": "A", "aktifMi": 1, "menuGrubu": "Tahsilat"},
    {"belgeKodu": "BANKA_TAHSILAT", "belgeAdi": "Banka Havale / EFT Tahsilat Fişi", "belgeAilesi": "TAHSILAT", "formKodu": "TAHSILAT", "bakiyeEtkisi": "ALACAK", "varsayilanYonu": "A", "aktifMi": 1, "menuGrubu": "Tahsilat"},
    {"belgeKodu": "NAKIT_TEDIYE", "belgeAdi": "Nakit Tediye Makbuzu", "belgeAilesi": "TEDIYE", "formKodu": "TEDIYE", "bakiyeEtkisi": "BORC", "varsayilanYonu": "B", "aktifMi": 1, "menuGrubu": "Tediye / Ödeme"},
    {"belgeKodu": "BANKA_TEDIYE", "belgeAdi": "Banka Havale / EFT Tediye Fişi", "belgeAilesi": "TEDIYE", "formKodu": "TEDIYE", "bakiyeEtkisi": "BORC", "varsayilanYonu": "B", "aktifMi": 1, "menuGrubu": "Tediye / Ödeme"},
    {"belgeKodu": "KREDI_FINANSMAN", "belgeAdi": "Kredi / Finansman Hareketi", "belgeAilesi": "KREDI", "formKodu": "KREDI", "bakiyeEtkisi": "BORC", "varsayilanYonu": "B", "aktifMi": 1, "menuGrubu": "Finansman"},
    {"belgeKodu": "MUSTERI_CEK_GIRIS", "belgeAdi": "Müşteri Çek Giriş Bordrosu", "belgeAilesi": "CEK", "formKodu": "CEK", "bakiyeEtkisi": "ALACAK", "varsayilanYonu": "A", "aktifMi": 1, "menuGrubu": "Tahsilat"},
    {"belgeKodu": "MUSTERI_SENET_GIRIS", "belgeAdi": "Müşteri Senet Giriş Bordrosu", "belgeAilesi": "SENET", "formKodu": "SENET", "bakiyeEtkisi": "ALACAK", "varsayilanYonu": "A", "aktifMi": 1, "menuGrubu": "Tahsilat"},
]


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


def _as_int(value, default=None):
    try:
        if value in (None, ""):
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_decimal(value, default=None, non_negative=True):
    try:
        if value in (None, ""):
            return default
        raw = str(value).strip().replace(" ", "")
        if "," in raw:
            raw = raw.replace(".", "").replace(",", ".")
        elif raw.count(".") > 1:
            raw = raw.replace(".", "")
        parsed = Decimal(raw)
        if non_negative and parsed < 0:
            return default
        return parsed
    except (InvalidOperation, TypeError, ValueError):
        return default


def _money(value):
    return Decimal(value or 0).quantize(MONEY, rounding=ROUND_HALF_UP)


def _quantity(value):
    return Decimal(value or 0).quantize(QUANTITY, rounding=ROUND_HALF_UP)


def _json(value):
    return json.dumps(value or {}, ensure_ascii=False, default=str)


def _date(value, default_today=False):
    raw = str(value or "").strip()
    if not raw and default_today:
        return datetime.now().date().isoformat()
    if not raw:
        return None
    try:
        return datetime.strptime(raw[:10], "%Y-%m-%d").date().isoformat()
    except ValueError:
        return None


def _display_name(cari):
    company = (cari.get("firmaAdi") or "").strip()
    person = " ".join(filter(None, [(cari.get("ad") or "").strip(), (cari.get("soyad") or "").strip()]))
    return company or person or cari.get("cariKod") or f"Cari #{cari.get('cariID')}"


def _normalise_hareket_status(value):
    status = str(value or "").strip().upper()
    return status if status in DURUM_LERI else "BEKLEMEDE"


def _validate_status_transition(current_status, next_status):
    current_status = _normalise_hareket_status(current_status)
    next_status = _normalise_hareket_status(next_status)
    if current_status == "IPTAL":
        return "İptal edilen evrak durumu değiştirilemez."
    if current_status == next_status:
        return None
    allowed = STATUS_TRANSITIONS.get(current_status, set())
    if next_status not in allowed:
        return f"{DURUM_LABELS.get(current_status, current_status)} durumundaki evrak {DURUM_LABELS.get(next_status, next_status)} durumuna geçirilemez."
    return None


def _belge_info(code):
    return BELGE_TIPLERI_MAP.get(str(code or "").strip().upper())


def get_hareket_form_data():
    conn = get_db_connection()
    cariler = []
    dovizler = []
    stoklar = []
    kdv_tanimlari = []
    belge_alt_tipleri = BELGE_ALT_TIPLERI_FALLBACK
    if not conn:
        return {
            "cariler": cariler,
            "dovizler": DOVIZLER_FALLBACK,
            "stoklar": [],
            "kdv_tanimlari": [],
            "belge_tipleri": BELGE_TIPLERI,
            "belge_alt_tipleri": belge_alt_tipleri,
            "fatura_tipleri": FATURA_TIPLERI,
            "durumlar": DURUM_LABELS,
        }
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT c.cariID, c.cariKod, c.firmaAdi, c.ad, c.soyad, c.durum,
                   c.dovizCinsi, c.vadeGunu, c.eFaturaMusterisiMi,
                   ct.cariTipAdi
            FROM Tbl_100_Cari c
            LEFT JOIN Tbl_101_CariTip ct ON ct.cariTipID = c.cariTipID
            ORDER BY COALESCE(c.firmaAdi, c.ad, c.cariKod), c.cariID
            """
        )
        cariler = cursor.fetchall()
        try:
            cursor.execute("SELECT dovizKodu, dovizSembol, dovizAdi FROM Tbl_125_DovizTipi ORDER BY dovizAdi")
            dovizler = cursor.fetchall()
        except Error:
            dovizler = []
        try:
            cursor.execute(
                """
                SELECT belgeKodu, belgeAdi, belgeAilesi, formKodu, bakiyeEtkisi,
                       varsayilanYonu, aktifMi, menuGrubu, aciklama, siraNo
                FROM Tbl_302_CariBelgeTipi
                WHERE aktifMi=1
                ORDER BY menuGrubu, siraNo, belgeAdi
                """
            )
            belge_alt_tipleri = cursor.fetchall() or BELGE_ALT_TIPLERI_FALLBACK
        except Error:
            belge_alt_tipleri = BELGE_ALT_TIPLERI_FALLBACK
        try:
            cursor.execute(
                """
                SELECT s.StokID, s.StokKodu, s.StokAdi, s.UrunTuru,
                       s.OlcuBirimID, ob.BirimKodu, ob.BirimAdi,
                       s.KdvID, kdv.KdvOrani AS StokKdvOrani,
                       s.MinMiktar, s.MaxMiktar, s.PerakendeIskonto,
                       s.ToptanIskonto, s.FiyatlandirmaKodu
                FROM Tbl_200_Stoklar s
                LEFT JOIN Tbl_201_OlcuBirimleri ob ON ob.OlcuBirimID=s.OlcuBirimID
                LEFT JOIN Tbl_900_KdvTanimlari kdv ON kdv.KdvID=s.KdvID
                WHERE COALESCE(s.AktifMi, 1)=1
                ORDER BY s.StokKodu, s.StokAdi
                """
            )
            stoklar = cursor.fetchall() or []
            numeric_stock_fields = ("StokKdvOrani", "MinMiktar", "MaxMiktar", "PerakendeIskonto", "ToptanIskonto")
            stoklar = [
                {**row, **{field: (str(row.get(field)) if row.get(field) is not None else None) for field in numeric_stock_fields}}
                for row in stoklar
            ]
        except Error:
            stoklar = []
        try:
            cursor.execute(
                """
                SELECT KdvID, KdvKodu, KdvOrani
                FROM Tbl_900_KdvTanimlari
                WHERE COALESCE(AktifMi, 1)=1
                ORDER BY SiraNo, KdvOrani, KdvKodu
                """
            )
            kdv_tanimlari = cursor.fetchall() or []
            kdv_tanimlari = [
                {**row, "KdvOrani": str(row.get("KdvOrani") or "0")}
                for row in kdv_tanimlari
            ]
        except Error:
            kdv_tanimlari = []
    except Error as exc:
        logger.exception("Cari hareket form verisi alınamadı", exc_info=exc)
    finally:
        _close(cursor, conn)
    if not dovizler:
        dovizler = DOVIZLER_FALLBACK.copy()
    elif not any(str(item.get("dovizKodu")).upper() == "TRY" for item in dovizler):
        dovizler.insert(0, {"dovizKodu": "TRY", "dovizSembol": "₺", "dovizAdi": "Türk Lirası"})
    return {
        "cariler": cariler,
        "dovizler": dovizler,
        "stoklar": stoklar,
        "kdv_tanimlari": kdv_tanimlari,
        "belge_tipleri": BELGE_TIPLERI,
        "belge_alt_tipleri": belge_alt_tipleri,
        "fatura_tipleri": FATURA_TIPLERI,
        "durumlar": DURUM_LABELS,
    }


def _quantize_places(value, places):
    return Decimal(value or 0).quantize(Decimal("1").scaleb(-places), rounding=ROUND_HALF_UP)


def _price(value, places=4):
    return _quantize_places(value, places)


def _recalculate_line(line):
    quantity = Decimal(line.get("miktar") or 0)
    unit_price = Decimal(line.get("birimFiyat") or 0)
    discount_rate = Decimal(line.get("iskontoOrani") or 0)
    vat_rate = Decimal(line.get("kdvOrani") or 0)
    gross = quantity * unit_price
    discount = gross * discount_rate / Decimal("100")
    taxable = gross - discount
    vat = taxable * vat_rate / Decimal("100")
    line["iskontoTutari"] = _money(discount)
    line["araToplam"] = _money(taxable)
    line["kdvTutari"] = _money(vat)
    line["satirToplami"] = _money(taxable + vat)
    return line


def _normalise_line(line, line_no=1):
    raw_line = line or {}
    discount_supplied = any(raw_line.get(key) not in (None, "") for key in ("iskontoOrani", "iskonto_orani"))
    kdv_supplied = any(raw_line.get(key) not in (None, "") for key in ("kdvID", "kdv_id", "kdvOrani", "kdv_orani"))
    line = raw_line
    name = str(line.get("urunHizmetAdi") or line.get("urun_hizmet_adi") or "").strip()
    quantity = _as_decimal(line.get("miktar"), Decimal("1"))
    unit_price = _as_decimal(line.get("birimFiyat", line.get("birim_fiyat")), Decimal("0"))
    discount_rate = _as_decimal(line.get("iskontoOrani", line.get("iskonto_orani")), Decimal("0"))
    vat_rate = _as_decimal(line.get("kdvOrani", line.get("kdv_orani")), Decimal("0"))
    if discount_rate is not None:
        discount_rate = _quantize_places(discount_rate, 2)
    if vat_rate is not None:
        vat_rate = _quantize_places(vat_rate, 2)
    if quantity is None:
        quantity = Decimal("0")
    if unit_price is None:
        unit_price = Decimal("0")
    if discount_rate is None:
        discount_rate = Decimal("0")
    if vat_rate is None:
        vat_rate = Decimal("0")
    gross = quantity * unit_price
    discount = gross * discount_rate / Decimal("100")
    taxable = gross - discount
    vat = taxable * vat_rate / Decimal("100")
    total = taxable + vat
    return {
        "satirNo": line_no,
        "stokID": _as_int(line.get("stokID", line.get("stok_id"))),
        "kdvID": _as_int(line.get("kdvID", line.get("kdv_id"))),
        "_discountSupplied": discount_supplied,
        "_kdvSupplied": kdv_supplied,
        "stokKodu": str(line.get("stokKodu", line.get("stok_kodu")) or "").strip() or None,
        "urunHizmetAdi": name,
        "aciklama": str(line.get("aciklama") or "").strip() or None,
        "miktar": _quantity(quantity),
        "birim": str(line.get("birim") or "Adet").strip() or "Adet",
        "birimFiyat": _price(unit_price),
        "iskontoOrani": discount_rate,
        "iskontoTutari": _money(discount),
        "kdvOrani": vat_rate,
        "kdvTutari": _money(vat),
        "araToplam": _money(taxable),
        "satirToplami": _money(total),
    }


def _normalise_payload(data, bulk=False):
    data = data or {}
    belge_tipi = str(data.get("belgeTipi") or data.get("belge_tipi") or "").strip().upper()
    fatura_tipi = str(data.get("faturaTipi", data.get("fatura_tipi")) or "Satış").strip()
    alt_code = str(data.get("belgeAltTipi") or data.get("belge_alt_tipi") or "").strip().upper()
    if not alt_code:
        alt_code = {
            ("FATURA", "Satış"): "SATIS_FATURA",
            ("FATURA", "Alış"): "ALIS_FATURA",
            ("FATURA", "Satılan Hizmet"): "SATILAN_HIZMET_FATURA",
            ("FATURA", "Alınan Hizmet"): "ALINAN_HIZMET_FATURA",
            ("TAHSILAT", ""): "NAKIT_TAHSILAT",
            ("TEDIYE", ""): "NAKIT_TEDIYE",
            ("CEK", ""): "MUSTERI_CEK_GIRIS",
            ("SENET", ""): "MUSTERI_SENET_GIRIS",
            ("KREDI", ""): "KREDI_FINANSMAN",
        }.get((belge_tipi, fatura_tipi), "")
    alt_defaults = next((item for item in BELGE_ALT_TIPLERI_FALLBACK if item["belgeKodu"] == alt_code), {})
    bakiye_etkisi = str(data.get("bakiyeEtkisi") or data.get("bakiye_etkisi") or alt_defaults.get("bakiyeEtkisi") or "").strip().upper()
    lines = data.get("lines") or data.get("satirlar") or []
    if isinstance(lines, str):
        try:
            lines = json.loads(lines)
        except (TypeError, ValueError):
            lines = []
    lines = [_normalise_line(item, index + 1) for index, item in enumerate(lines if isinstance(lines, list) else [])]
    amount = _as_decimal(data.get("tutar", data.get("amount")), Decimal("0"))
    if belge_tipi == "FATURA":
        if not lines and amount and bulk:
            lines = [_normalise_line({"urunHizmetAdi": "Toplu fatura girişi", "miktar": 1, "birimFiyat": amount}, 1)]
        amount = _money(sum((line["satirToplami"] for line in lines), Decimal("0")))
    else:
        amount = _money(amount or Decimal("0"))
    direction = str(data.get("borcAlacak") or data.get("borc_alacak") or "").strip().upper()
    if direction not in ("B", "A"):
        direction = alt_defaults.get("varsayilanYonu") or ("B" if belge_tipi in ("FATURA", "CEK", "SENET", "KREDI") else "A")
    rate = _as_decimal(data.get("kur"), Decimal("1")) or Decimal("1")
    raw_currency = data.get("dovizCinsi", data.get("doviz_cinsi"))
    return {
        "cariID": _as_int(data.get("cariID", data.get("cari_id"))),
        "hareketTarihi": _date(data.get("hareketTarihi", data.get("hareket_tarihi")), default_today=True),
        "belgeTipi": belge_tipi,
        "belgeAltTipi": alt_code or None,
        "bakiyeEtkisi": bakiye_etkisi or ("ALACAK" if direction == "A" else "BORC"),
        "belgeNo": str(data.get("belgeNo", data.get("belge_no")) or "").strip() or None,
        "belgeID": str(data.get("belgeID", data.get("belge_id")) or "").strip() or uuid.uuid4().hex,
        "borcAlacak": direction,
        "tutar": amount,
        "dovizCinsi": str(raw_currency or "").strip().upper()[:10] or None,
        "dovizCinsiExplicit": raw_currency not in (None, ""),
        "kur": rate,
        "kurBirim": _as_decimal(data.get("kurBirim", data.get("kur_birim")), Decimal("1")) or Decimal("1"),
        "kurID": _as_int(data.get("kurID", data.get("kur_id"))),
        "kurTarihi": _date(data.get("kurTarihi", data.get("kur_tarihi"))),
        "kurTuru": str(data.get("kurTuru", data.get("kur_turu")) or "FOREX_SELLING").strip().upper(),
        "tutarTL": _money(data.get("tutarTL", data.get("tutar_tl")) or amount * rate),
        "yerelTutar": _money(amount * rate),
        "vadeTarihi": _date(data.get("vadeTarihi", data.get("vade_tarihi"))),
        "durum": str(data.get("durum") or ("TAMAMLANDI" if belge_tipi in ("TAHSILAT", "TEDIYE") else "BEKLEMEDE")).strip().upper(),
        "aciklama": str(data.get("aciklama") or "").strip() or None,
        "faturaTipi": fatura_tipi,
        "details": data.get("details") or data.get("detay") or {},
        "lines": lines,
        "bulk": bulk,
    }


def _validate_payload(payload):
    if payload["belgeTipi"] not in BELGE_TIPLERI_MAP:
        return "Geçerli bir belge tipi seçilmelidir."
    if not payload["cariID"]:
        return "Cari seçimi zorunludur."
    if not payload["hareketTarihi"]:
        return "Geçerli bir hareket tarihi girilmelidir."
    if payload["tutar"] <= 0:
        return "Tutar sıfırdan büyük olmalıdır."
    if payload["kur"] <= 0:
        return "Döviz kuru sıfırdan büyük olmalıdır."
    payload["durum"] = _normalise_hareket_status(payload.get("durum"))
    if payload["durum"] not in DURUM_LERI:
        return "Geçerli bir hareket durumu seçilmelidir."
    if payload["belgeTipi"] == "FATURA":
        if payload["faturaTipi"] not in FATURA_TIPLERI:
            return "Geçerli bir fatura türü seçilmelidir."
        if not payload["lines"]:
            return "Faturada en az bir satır bulunmalıdır."
        for line in payload["lines"]:
            if not line["urunHizmetAdi"]:
                return "Fatura satırında ürün/hizmet adı zorunludur."
            if line["miktar"] <= 0:
                return "Fatura satır miktarı sıfırdan büyük olmalıdır."
            if line["birimFiyat"] < 0:
                return "Fatura satır birim fiyatı negatif olamaz."
            if not 0 <= line["iskontoOrani"] <= 100:
                return "İskonto oranı 0 ile 100 arasında olmalıdır."
            if not 0 <= line["kdvOrani"] <= 100:
                return "KDV oranı 0 ile 100 arasında olmalıdır."
    if payload["belgeTipi"] in ("CEK", "SENET"):
        if not str(payload["details"].get("evrakNo") or payload["belgeNo"] or "").strip():
            return "Çek/senet numarası zorunludur."
    if payload["belgeTipi"] in ("TAHSILAT", "TEDIYE") and not str(payload["details"].get("odemeKanali") or "").strip():
        return "Tahsilat/tediye için ödeme kanalı zorunludur."
    return None


def _ensure_unique_belge_no(cursor, payload, exclude_hareket_id=None):
    belge_no = str(payload.get("belgeNo") or "").strip()
    cari_id = _as_int(payload.get("cariID"))
    belge_tipi = str(payload.get("belgeTipi") or "").strip().upper()
    belge_alt_tipi = str(payload.get("belgeAltTipi") or "").strip().upper()
    if not belge_no or not cari_id:
        return None
    query = (
        "SELECT hareketID FROM Tbl_300_CariHareket "
        "WHERE cariID=%s AND belgeNo=%s AND COALESCE(belgeTipi, '')=%s "
        "AND COALESCE(belgeAltTipi, '')=%s AND aktifMi=1"
    )
    params = [cari_id, belge_no, belge_tipi, belge_alt_tipi]
    if exclude_hareket_id:
        query += " AND hareketID<>%s"
        params.append(exclude_hareket_id)
    query += " LIMIT 1"
    cursor.execute(query, tuple(params))
    duplicate = cursor.fetchone()
    if duplicate:
        return f"{belge_no} numaralı evrak bu cari için zaten kayıtlı."
    return None


def _fetch_cari(cursor, cari_id):
    cursor.execute(
        """
        SELECT c.*, ct.cariTipAdi, d.dovizSembol, d.dovizAdi
        FROM Tbl_100_Cari c
        LEFT JOIN Tbl_101_CariTip ct ON ct.cariTipID=c.cariTipID
        LEFT JOIN Tbl_125_DovizTipi d ON d.dovizKodu=c.dovizCinsi
        WHERE c.cariID=%s LIMIT 1
        """,
        (cari_id,),
    )
    return cursor.fetchone()


def _save_snapshot_cursor(cursor, payload, cari):
    cursor.execute(
        """
        SELECT a.*, t.adresTipAdi
        FROM Tbl_101_CariAdres a
        LEFT JOIN Tbl_122_AdresTipi t ON t.adresTipID=a.adresTipID
        WHERE a.cariID=%s AND t.adresTipAdi='Fatura Adresi'
        ORDER BY a.varsayilanMi DESC, a.adresID
        LIMIT 1
        """,
        (payload["cariID"],),
    )
    address = cursor.fetchone() or {}
    snapshot = {
        "cari": {
            "cariID": cari.get("cariID"),
            "cariKod": cari.get("cariKod"),
            "cariUnvan": _display_name(cari),
            "sahisMi": cari.get("sahisMi"),
            "vergiDairesi": cari.get("vergiDairesi"),
            "vergiNo": cari.get("vergiNo"),
            "tckn": cari.get("tckn"),
            "vergiStatusu": cari.get("vergiStatusu"),
            "dovizCinsi": cari.get("dovizCinsi"),
            "eFaturaMusterisiMi": cari.get("eFaturaMusterisiMi"),
            "eFaturaEtiketi": cari.get("eFaturaEtiketi"),
            "vadeGunu": cari.get("vadeGunu"),
            "kdvIstisnaMi": cari.get("kdvIstisnaMi"),
            "kdvIstisnaKodu": cari.get("kdvIstisnaKodu"),
            "tevkifatMi": cari.get("tevkifatMi"),
            "tevkifatKodu": cari.get("tevkifatKodu"),
        },
        "faturaAdresi": address,
        "fatura": {
            "faturaTipi": payload["faturaTipi"],
            "belgeNo": payload["belgeNo"],
            "hareketTarihi": payload["hareketTarihi"],
            "tutar": str(payload["tutar"]),
        },
    }
    cursor.execute(
        """
        INSERT INTO Tbl_900_CariBelgeSnapshot
            (cariID, belgeTipi, belgeID, belgeNo, belgeTarihi, cariKod, cariUnvan,
             sahisMi, vergiDairesi, vergiNo, vergiStatusu, adresDetay, il, ilce, pk,
             ulkeID, dovizCinsi, vadeGunu, eFaturaMusterisiMi, eFaturaEtiketi,
             kdvIstisnaMi, kdvIstisnaKodu, tevkifatMi, tevkifatKodu, snapshotJSON)
        VALUES (%s, 'FATURA', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE snapshotID=LAST_INSERT_ID(snapshotID),
            belgeNo=VALUES(belgeNo), belgeTarihi=VALUES(belgeTarihi), snapshotJSON=VALUES(snapshotJSON)
        """,
        (
            payload["cariID"], payload["belgeID"], payload["belgeNo"], payload["hareketTarihi"],
            cari.get("cariKod"), _display_name(cari), cari.get("sahisMi"), cari.get("vergiDairesi"),
            cari.get("vergiNo"), cari.get("vergiStatusu"), address.get("adresDetay"), address.get("il"),
            address.get("ilce"), address.get("pk"), address.get("ulkeID"), payload["dovizCinsi"],
            cari.get("vadeGunu"), cari.get("eFaturaMusterisiMi"), cari.get("eFaturaEtiketi"),
            cari.get("kdvIstisnaMi"), cari.get("kdvIstisnaKodu"), cari.get("tevkifatMi"),
            cari.get("tevkifatKodu"), _json(snapshot),
        ),
    )
    return cursor.lastrowid, snapshot


def _active_belge_type(cursor, belge_code):
    if not belge_code:
        return None
    try:
        cursor.execute(
            """
            SELECT belgeKodu, belgeAdi, belgeAilesi, formKodu, bakiyeEtkisi, varsayilanYonu,
                   aktifMi, menuGrubu
            FROM Tbl_302_CariBelgeTipi
            WHERE belgeKodu=%s AND aktifMi=1 LIMIT 1
            """,
            (belge_code,),
        )
        row = cursor.fetchone()
        if row:
            return row
    except Error:
        pass
    return next((item for item in BELGE_ALT_TIPLERI_FALLBACK if item["belgeKodu"] == belge_code and item.get("aktifMi") == 1), None)


def _resolve_currency_and_rate(payload, cari):
    currency = (payload.get("dovizCinsi") if payload.get("dovizCinsiExplicit") else None) or cari.get("dovizCinsi") or "TRY"
    currency = str(currency).strip().upper()
    rate_date = payload.get("kurTarihi") or payload.get("hareketTarihi")
    rate_type = payload.get("kurTuru") or "FOREX_SELLING"
    rate_result = get_rate(currency, rate_date, rate_type)
    if not rate_result.get("success"):
        return {"error": rate_result.get("error") or f"{currency} için kur alınamadı."}
    payload["dovizCinsi"] = currency
    payload["kur"] = rate_result["kur"]
    payload["kurBirim"] = rate_result.get("kurBirim") or Decimal("1")
    payload["kurID"] = rate_result.get("kurID")
    payload["kurTarihi"] = rate_result.get("kurTarihi")
    payload["kurTuru"] = rate_result.get("kurTuru") or rate_type
    payload["tutarTL"] = _money(payload["tutar"] * payload["kur"])
    payload["yerelTutar"] = payload["tutarTL"]
    return {"success": True}


def _enrich_invoice_lines(cursor, payload):
    """Stok ve KDV seçimlerini gerçek master veriden doğrular; satıra snapshot değerlerini yazar."""
    if payload.get("belgeTipi") != "FATURA":
        return None
    for line in payload.get("lines", []):
        stok_id = line.get("stokID")
        stok_kodu = line.get("stokKodu")
        if stok_id or stok_kodu:
            stock_filter = "s.StokID=%s" if stok_id else "s.StokKodu=%s"
            stock_value = stok_id or stok_kodu
            cursor.execute(
                f"""
                SELECT s.StokID, s.StokKodu, s.StokAdi, ob.BirimKodu, ob.BirimAdi,
                       s.KdvID, kdv.KdvOrani AS StokKdvOrani,
                       s.PerakendeIskonto, s.ToptanIskonto, s.FiyatlandirmaKodu
                FROM Tbl_200_Stoklar s
                LEFT JOIN Tbl_201_OlcuBirimleri ob ON ob.OlcuBirimID=s.OlcuBirimID
                LEFT JOIN Tbl_900_KdvTanimlari kdv ON kdv.KdvID=s.KdvID
                WHERE {stock_filter} AND COALESCE(s.AktifMi, 1)=1
                LIMIT 1
                """,
                (stock_value,),
            )
            stock = cursor.fetchone()
            if not stock:
                return "Fatura satırındaki stok kartı bulunamadı veya pasif durumda."
            line["stokID"] = _as_int(stock.get("StokID"))
            line["stokKodu"] = stock.get("StokKodu")
            line["urunHizmetAdi"] = stock.get("StokAdi") or line.get("urunHizmetAdi")
            line["birim"] = stock.get("BirimKodu") or stock.get("BirimAdi") or line.get("birim") or "Adet"
            if not line.get("_kdvSupplied") and stock.get("KdvID"):
                line["kdvID"] = _as_int(stock.get("KdvID"))
                line["kdvOrani"] = _quantize_places(_as_decimal(stock.get("StokKdvOrani"), Decimal("0")) or Decimal("0"), 2)
            if not line.get("_discountSupplied"):
                pricing_code = str(stock.get("FiyatlandirmaKodu") or "").upper()
                if "PERAKENDE" in pricing_code:
                    line["iskontoOrani"] = _as_decimal(stock.get("PerakendeIskonto"), Decimal("0")) or Decimal("0")
                elif "TOPTAN" in pricing_code:
                    line["iskontoOrani"] = _as_decimal(stock.get("ToptanIskonto"), Decimal("0")) or Decimal("0")
        kdv_id = line.get("kdvID")
        if kdv_id:
            cursor.execute(
                """
                SELECT KdvOrani
                FROM Tbl_900_KdvTanimlari
                WHERE KdvID=%s AND COALESCE(AktifMi, 1)=1
                LIMIT 1
                """,
                (kdv_id,),
            )
            kdv = cursor.fetchone()
            if not kdv:
                return "Fatura satırındaki KDV tanımı bulunamadı veya pasif durumda."
            line["kdvOrani"] = _quantize_places(_as_decimal(kdv.get("KdvOrani"), Decimal("0")) or Decimal("0"), 2)
        display_places = 2 if str(payload.get("dovizCinsi") or "TRY").upper() == "TRY" else 4
        line["miktar"] = _quantize_places(line.get("miktar"), display_places)
        line["birimFiyat"] = _price(line.get("birimFiyat"), display_places)
        line["iskontoOrani"] = _quantize_places(line.get("iskontoOrani"), 2)
        line["kdvOrani"] = _quantize_places(line.get("kdvOrani"), 2)
        _recalculate_line(line)
    payload["tutar"] = _money(sum((line["satirToplami"] for line in payload.get("lines", [])), Decimal("0")))
    return None


def _insert_hareket(cursor, payload, user_id):
    enrichment_error = _enrich_invoice_lines(cursor, payload)
    if enrichment_error:
        return {"error": enrichment_error}
    error = _validate_payload(payload)
    if error:
        return {"error": error}
    duplicate_error = _ensure_unique_belge_no(cursor, payload)
    if duplicate_error:
        return {"error": duplicate_error}
    cari = _fetch_cari(cursor, payload["cariID"])
    if not cari:
        return {"error": "Cari kart bulunamadı."}
    if int(cari.get("durum") or 0) != 1:
        return {"error": "Pasif cari için yeni hareket girilemez."}

    belge_meta = _active_belge_type(cursor, payload.get("belgeAltTipi"))
    if not belge_meta:
        return {"error": "Bu belge tipi henüz aktif değil. Önce belge tipi tanımlarından etkinleştirin."}
    if str(belge_meta.get("belgeAilesi") or "").upper() != payload["belgeTipi"]:
        return {"error": "Belge alt tipi ile belge ailesi uyuşmuyor."}
    payload["bakiyeEtkisi"] = str(belge_meta.get("bakiyeEtkisi") or payload["bakiyeEtkisi"]).upper()
    rate_result = _resolve_currency_and_rate(payload, cari)
    if not rate_result.get("success"):
        return rate_result

    belge_ozet = {
        "belgeTipi": payload["belgeTipi"],
        "belgeAltTipi": payload.get("belgeAltTipi"),
        "belgeEtiketi": _belge_info(payload["belgeTipi"])["label"],
        "faturaTipi": payload["faturaTipi"] if payload["belgeTipi"] == "FATURA" else None,
        "detay": payload["details"],
        "satirSayisi": len(payload["lines"]),
        "tutar": str(payload["tutar"]),
        "dovizCinsi": payload["dovizCinsi"],
        "kur": str(payload["kur"]),
        "kurTarihi": str(payload["kurTarihi"]),
        "tutarTL": str(payload["tutarTL"]),
    }
    snapshot_id = None
    snapshot = None
    if payload["belgeTipi"] == "FATURA":
        snapshot_id, snapshot = _save_snapshot_cursor(cursor, payload, cari)

    cursor.execute(
        """
        INSERT INTO Tbl_300_CariHareket
            (cariID, hareketTarihi, belgeTipi, belgeAltTipi, belgeNo, belgeID, borcAlacak, bakiyeEtkisi,
             tutar, dovizCinsi, kur, kurBirim, kurTarihi, kurTuru, yerelTutar, tutarTL,
             vadeTarihi, durum, aciklama, detayJSON, belgeOzetJSON, snapshotID, kurID,
             olusturanKullaniciID)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """,
        (
            payload["cariID"], payload["hareketTarihi"], payload["belgeTipi"], payload["belgeAltTipi"], payload["belgeNo"],
            payload["belgeID"], payload["borcAlacak"], payload["bakiyeEtkisi"], payload["tutar"],
            payload["dovizCinsi"], payload["kur"], payload["kurBirim"], payload["kurTarihi"], payload["kurTuru"],
            payload["yerelTutar"], payload["tutarTL"], payload["vadeTarihi"], payload["durum"], payload["aciklama"],
            _json(payload["details"]), _json(belge_ozet), snapshot_id, payload["kurID"], user_id,
        ),
    )
    hareket_id = cursor.lastrowid
    for line in payload["lines"]:
        cursor.execute(
            """
            INSERT INTO Tbl_301_CariHareketSatir
                (hareketID, satirNo, stokID, stokKodu, urunHizmetAdi, aciklama, miktar,
                 birim, birimFiyat, iskontoOrani, iskontoTutari, kdvOrani, kdvTutari,
                 araToplam, satirToplami)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                hareket_id, line["satirNo"], line["stokID"], line["stokKodu"], line["urunHizmetAdi"],
                line["aciklama"], line["miktar"], line["birim"], line["birimFiyat"], line["iskontoOrani"],
                line["iskontoTutari"], line["kdvOrani"], line["kdvTutari"], line["araToplam"], line["satirToplami"],
            ),
        )
    return {"success": True, "id": hareket_id, "snapshot": snapshot}


def create_cari_hareket(data, user_id=None):
    payload = _normalise_payload(data)
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        result = _insert_hareket(cursor, payload, _as_int(user_id))
        if not result.get("success"):
            conn.rollback()
            return result
        conn.commit()
        return result
    except Error as exc:
        conn.rollback()
        logger.exception("Cari hareketi oluşturulamadı", exc_info=exc)
        errno = getattr(exc, "errno", None)
        if errno == 1062:
            return {"error": "Aynı belge numarası veya belge bağlantısı zaten kayıtlı."}
        if errno in (1054, 1146):
            return {"error": "Cari hareket/döviz migration’ı eksik veya yarım uygulanmış. Önce 009_cari_hareketler.sql ve düzeltilmiş 010_doviz_ve_belge_tipleri.sql dosyalarını çalıştırın.", "error_code": "MIGRATION_REQUIRED"}
        return {"error": "Cari hareketi veritabanı hatası nedeniyle kaydedilemedi.", "error_code": "DATABASE_ERROR"}
    finally:
        _close(cursor, conn)


def create_cari_hareket_batch(rows, user_id=None):
    if not isinstance(rows, list) or not rows:
        return {"error": "Toplu kayıt için en az bir satır gereklidir."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    created = []
    try:
        cursor = conn.cursor(dictionary=True)
        for index, row in enumerate(rows, start=1):
            payload = _normalise_payload(row, bulk=True)
            result = _insert_hareket(cursor, payload, _as_int(user_id))
            if not result.get("success"):
                conn.rollback()
                return {"error": f"{index}. satır: {result.get('error', 'Kayıt oluşturulamadı.')}"}
            created.append(result["id"])
        conn.commit()
        return {"success": True, "ids": created, "count": len(created)}
    except Error as exc:
        conn.rollback()
        logger.exception("Toplu cari hareketi oluşturulamadı", exc_info=exc)
        errno = getattr(exc, "errno", None)
        if errno in (1054, 1146):
            return {"error": "Cari hareket/döviz migration’ı eksik veya yarım uygulanmış. Önce 009_cari_hareketler.sql ve düzeltilmiş 010_doviz_ve_belge_tipleri.sql dosyalarını çalıştırın.", "error_code": "MIGRATION_REQUIRED"}
        return {"error": "Toplu cari hareketi veritabanı hatası nedeniyle kaydedilemedi.", "error_code": "DATABASE_ERROR"}
    finally:
        _close(cursor, conn)


def get_cari_hareketler(filters=None):
    filters = filters or {}
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    params = []
    where = ["1=1"]
    cari_id = _as_int(filters.get("cariID", filters.get("cari_id")))
    if cari_id:
        where.append("h.cariID=%s")
        params.append(cari_id)
    belge_tipi = str(filters.get("belgeTipi", filters.get("belge_tipi")) or "").strip().upper()
    if belge_tipi in BELGE_TIPLERI_MAP:
        where.append("h.belgeTipi=%s")
        params.append(belge_tipi)
    durum = str(filters.get("durum") or "").strip().upper()
    if durum in DURUM_LERI:
        where.append("h.durum=%s")
        params.append(durum)
    search = str(filters.get("q") or "").strip()
    if search:
        like = f"%{search}%"
        where.append("(c.cariKod LIKE %s OR c.firmaAdi LIKE %s OR c.ad LIKE %s OR c.soyad LIKE %s OR h.belgeNo LIKE %s OR h.aciklama LIKE %s)")
        params.extend([like] * 6)
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                f"""
                SELECT h.*, c.cariKod, bt.belgeAdi AS belgeAltTipiAdi,
                       COALESCE(NULLIF(c.firmaAdi, ''), NULLIF(CONCAT_WS(' ', c.ad, c.soyad), ''), c.cariKod) AS cariUnvan,
                       s.cariUnvan AS snapshotCariUnvan,
                       s.vergiNo AS snapshotVergiNo
                FROM Tbl_300_CariHareket h
                INNER JOIN Tbl_100_Cari c ON c.cariID=h.cariID
                LEFT JOIN Tbl_900_CariBelgeSnapshot s ON s.snapshotID=h.snapshotID
                LEFT JOIN Tbl_302_CariBelgeTipi bt ON bt.belgeKodu=h.belgeAltTipi
                WHERE {' AND '.join(where)}
                ORDER BY h.hareketTarihi DESC, h.hareketID DESC
                LIMIT 1000
                """,
                tuple(params),
            )
        except Error:
            cursor.execute(
                f"""
                SELECT h.*, c.cariKod,
                       COALESCE(NULLIF(c.firmaAdi, ''), NULLIF(CONCAT_WS(' ', c.ad, c.soyad), ''), c.cariKod) AS cariUnvan,
                       s.cariUnvan AS snapshotCariUnvan,
                       s.vergiNo AS snapshotVergiNo
                FROM Tbl_300_CariHareket h
                INNER JOIN Tbl_100_Cari c ON c.cariID=h.cariID
                LEFT JOIN Tbl_900_CariBelgeSnapshot s ON s.snapshotID=h.snapshotID
                WHERE {' AND '.join(where)}
                ORDER BY h.hareketTarihi DESC, h.hareketID DESC
                LIMIT 1000
                """,
                tuple(params),
            )
        rows = cursor.fetchall()
        if rows and "aktifMi" in rows[0]:
            rows = [row for row in rows if int(row.get("aktifMi") or 0) == 1]
        for row in rows:
            try:
                summary = json.loads(row.get("belgeOzetJSON") or "{}")
            except (TypeError, ValueError):
                summary = {}
            row["belgeOzet"] = summary
            if row.get("belgeTipi") == "FATURA":
                fatura_tipi = summary.get("faturaTipi") or "Fatura"
                satir_sayisi = summary.get("satirSayisi") or 0
                ozet_tutar = summary.get("tutar") or row.get("tutar") or 0
                row["faturaOzetMetin"] = f"{fatura_tipi} · {satir_sayisi} satır · {ozet_tutar} {row.get('dovizCinsi') or 'TRY'}"
            else:
                row["faturaOzetMetin"] = None
        return rows
    except Error as exc:
        logger.exception("Cari hareket listesi alınamadı", exc_info=exc)
        return []
    finally:
        _close(cursor, conn)


def get_cari_hareket_stats(rows):
    def amount(row):
        return Decimal(str(row.get("tutarTL") or row.get("yerelTutar") or row.get("tutar") or 0))

    effective_rows = [row for row in rows if str(row.get("bakiyeEtkisi") or "").upper() != "YOK"]
    borc = sum((amount(row) for row in effective_rows if (row.get("bakiyeEtkisi") or ("BORC" if row.get("borcAlacak") == "B" else "ALACAK")) == "BORC"), Decimal("0"))
    alacak = sum((amount(row) for row in effective_rows if (row.get("bakiyeEtkisi") or ("BORC" if row.get("borcAlacak") == "B" else "ALACAK")) == "ALACAK"), Decimal("0"))
    return {
        "total": len(rows),
        "borc": _money(borc),
        "alacak": _money(alacak),
        "bakiye": _money(borc - alacak),
        "fatura": sum(1 for row in rows if row.get("belgeTipi") == "FATURA"),
    }


def get_cari_hareket_detay(hareket_id):
    hareket_id = _as_int(hareket_id)
    if not hareket_id:
        return None
    conn = get_db_connection()
    if not conn:
        return None
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT h.*, c.cariKod,
                   COALESCE(NULLIF(c.firmaAdi, ''), NULLIF(CONCAT_WS(' ', c.ad, c.soyad), ''), c.cariKod) AS cariUnvan,
                   s.snapshotJSON, s.cariUnvan AS snapshotCariUnvan, s.vergiNo AS snapshotVergiNo,
                   s.adresDetay AS snapshotAdres, s.il AS snapshotIl, s.ilce AS snapshotIlce
            FROM Tbl_300_CariHareket h
            INNER JOIN Tbl_100_Cari c ON c.cariID=h.cariID
            LEFT JOIN Tbl_900_CariBelgeSnapshot s ON s.snapshotID=h.snapshotID
            WHERE h.hareketID=%s LIMIT 1
            """,
            (hareket_id,),
        )
        hareket = cursor.fetchone()
        if not hareket:
            return None
        cursor.execute("SELECT * FROM Tbl_301_CariHareketSatir WHERE hareketID=%s ORDER BY satirNo, hareketSatirID", (hareket_id,))
        hareket["satirlar"] = cursor.fetchall()
        for key in ("detayJSON", "belgeOzetJSON", "snapshotJSON"):
            raw = hareket.get(key)
            try:
                hareket[key + "Obj"] = json.loads(raw) if raw else {}
            except (TypeError, ValueError):
                hareket[key + "Obj"] = {}
        return hareket
    except Error as exc:
        logger.exception("Cari hareket detayı alınamadı", exc_info=exc)
        return None
    finally:
        _close(cursor, conn)


# ---------------------------------------------------------------------------
# Güvenli düzenleme / silme akışları
# ---------------------------------------------------------------------------

def _movement_snapshot_cursor(cursor, hareket_id, for_update=False):
    lock = " FOR UPDATE" if for_update else ""
    cursor.execute(f"SELECT * FROM Tbl_300_CariHareket WHERE hareketID=%s LIMIT 1{lock}", (hareket_id,))
    header = cursor.fetchone()
    if not header:
        return None
    cursor.execute(
        "SELECT * FROM Tbl_301_CariHareketSatir WHERE hareketID=%s ORDER BY satirNo, hareketSatirID",
        (hareket_id,),
    )
    lines = cursor.fetchall()
    return {"header": header, "lines": lines}


def _write_hareket_audit(cursor, hareket_id, action, before, after, user_id, reason=None):
    cursor.execute(
        """
        INSERT INTO Tbl_303_CariHareketAudit
            (hareketID, islemTuru, oncekiJSON, sonrakiJSON, aciklama, kullaniciID)
        VALUES (%s, %s, %s, %s, %s, %s)
        """,
        (hareket_id, action, _json(before), _json(after), reason, _as_int(user_id)),
    )


def _movement_summary(payload):
    return {
        "belgeTipi": payload["belgeTipi"],
        "belgeAltTipi": payload.get("belgeAltTipi"),
        "belgeEtiketi": _belge_info(payload["belgeTipi"])["label"],
        "faturaTipi": payload["faturaTipi"] if payload["belgeTipi"] == "FATURA" else None,
        "detay": payload["details"],
        "satirSayisi": len(payload["lines"]),
        "tutar": str(payload["tutar"]),
        "dovizCinsi": payload["dovizCinsi"],
        "kur": str(payload["kur"]),
        "kurTarihi": str(payload["kurTarihi"]),
        "tutarTL": str(payload["tutarTL"]),
    }


def _insert_hareket_lines(cursor, hareket_id, lines):
    for line in lines:
        cursor.execute(
            """
            INSERT INTO Tbl_301_CariHareketSatir
                (hareketID, satirNo, stokID, stokKodu, urunHizmetAdi, aciklama, miktar,
                 birim, birimFiyat, iskontoOrani, iskontoTutari, kdvOrani, kdvTutari,
                 araToplam, satirToplami)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                hareket_id, line["satirNo"], line["stokID"], line["stokKodu"], line["urunHizmetAdi"],
                line["aciklama"], line["miktar"], line["birim"], line["birimFiyat"], line["iskontoOrani"],
                line["iskontoTutari"], line["kdvOrani"], line["kdvTutari"], line["araToplam"], line["satirToplami"],
            ),
        )


def _immutable_edit_error(existing, payload):
    if _as_int(existing.get("cariID")) != _as_int(payload.get("cariID")):
        return "Kayıtlı evrakta cari kart değiştirilemez. Yeni hareket oluşturun."
    if str(existing.get("belgeTipi") or "").upper() != str(payload.get("belgeTipi") or "").upper():
        return "Kayıtlı evrakın belge ailesi değiştirilemez."
    if str(existing.get("belgeAltTipi") or "").upper() != str(payload.get("belgeAltTipi") or "").upper():
        return "Kayıtlı evrakın belge alt türü değiştirilemez."
    if str(existing.get("dovizCinsi") or "TRY").upper() != str(payload.get("dovizCinsi") or "TRY").upper():
        return "Kayıtlı evrakın döviz cinsi değiştirilemez; yeni hareket oluşturun."
    return None


def update_cari_hareket(hareket_id, data, user_id=None):
    hareket_id = _as_int(hareket_id)
    if not hareket_id:
        return {"error": "Geçerli bir cari hareket seçilmelidir."}
    payload = _normalise_payload(data)
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        before = _movement_snapshot_cursor(cursor, hareket_id, for_update=True)
        if not before:
            return {"error": "Cari hareket bulunamadı."}
        existing = before["header"]
        if "aktifMi" in existing and int(existing.get("aktifMi") or 0) != 1:
            return {"error": "İptal edilmiş/silinmiş hareket düzenlenemez."}
        immutable_error = _immutable_edit_error(existing, payload)
        if immutable_error:
            return {"error": immutable_error}
        status_error = _validate_status_transition(existing.get("durum"), payload.get("durum"))
        if status_error:
            return {"error": status_error}
        duplicate_error = _ensure_unique_belge_no(cursor, payload, exclude_hareket_id=hareket_id)
        if duplicate_error:
            return {"error": duplicate_error}
        payload["belgeID"] = existing.get("belgeID")
        existing_date = _date(existing.get("hareketTarihi")) or payload.get("hareketTarihi")
        requested_date = payload.get("hareketTarihi") or existing_date
        existing_currency = str(existing.get("dovizCinsi") or payload.get("dovizCinsi") or "TRY").upper()
        payload["dovizCinsi"] = existing_currency
        payload["kur"] = _as_decimal(existing.get("kur"), Decimal("1")) or Decimal("1")
        payload["kurBirim"] = _as_decimal(existing.get("kurBirim"), Decimal("1")) or Decimal("1")
        payload["kurID"] = existing.get("kurID")
        payload["kurTarihi"] = _date(existing.get("kurTarihi")) or requested_date
        payload["kurTuru"] = existing.get("kurTuru") or payload.get("kurTuru") or "FOREX_SELLING"
        date_changed = str(requested_date or "")[:10] != str(existing_date or "")[:10]
        snapshot_missing = existing_currency != "TRY" and not payload.get("kurID")
        if date_changed or snapshot_missing:
            rate_result = get_rate(existing_currency, requested_date, payload["kurTuru"])
            if not rate_result.get("success"):
                return {"error": rate_result.get("error") or "Geçmiş tarihli evrak kuru alınamadı.", "error_code": rate_result.get("error_code") or "RATE_NOT_FOUND"}
            payload["kur"] = rate_result["kur"]
            payload["kurBirim"] = rate_result.get("kurBirim") or Decimal("1")
            payload["kurID"] = rate_result.get("kurID")
            payload["kurTarihi"] = rate_result.get("kurTarihi") or requested_date
            payload["kurTuru"] = rate_result.get("kurTuru") or payload["kurTuru"]
        payload["tutarTL"] = _money(payload["tutar"] * payload["kur"])
        payload["yerelTutar"] = payload["tutarTL"]
        enrichment_error = _enrich_invoice_lines(cursor, payload)
        if enrichment_error:
            return {"error": enrichment_error}
        payload["tutarTL"] = _money(payload["tutar"] * payload["kur"])
        payload["yerelTutar"] = payload["tutarTL"]
        error = _validate_payload(payload)
        if error:
            return {"error": error}
        meta = _active_belge_type(cursor, payload.get("belgeAltTipi"))
        if not meta:
            return {"error": "Bu belge tipi artık aktif değil; mevcut kayıt yalnızca yöneticinin müdahalesiyle düzenlenebilir."}
        payload["bakiyeEtkisi"] = str(meta.get("bakiyeEtkisi") or payload["bakiyeEtkisi"]).upper()
        summary = _movement_summary(payload)
        if payload["belgeTipi"] == "FATURA" and existing.get("snapshotID"):
            cari = _fetch_cari(cursor, payload["cariID"])
            if cari:
                _save_snapshot_cursor(cursor, payload, cari)
        cursor.execute(
            """
            UPDATE Tbl_300_CariHareket SET
                hareketTarihi=%s, belgeNo=%s, borcAlacak=%s, bakiyeEtkisi=%s,
                tutar=%s, dovizCinsi=%s, kur=%s, kurBirim=%s, kurTarihi=%s, kurTuru=%s,
                kurID=%s, yerelTutar=%s, tutarTL=%s, vadeTarihi=%s, durum=%s,
                aciklama=%s, detayJSON=%s, belgeOzetJSON=%s
            WHERE hareketID=%s AND aktifMi=1
            """,
            (
                payload["hareketTarihi"], payload["belgeNo"], payload["borcAlacak"], payload["bakiyeEtkisi"],
                payload["tutar"], payload["dovizCinsi"], payload["kur"], payload["kurBirim"], payload["kurTarihi"], payload["kurTuru"],
                payload["kurID"], payload["yerelTutar"], payload["tutarTL"], payload["vadeTarihi"], payload["durum"],
                payload["aciklama"], _json(payload["details"]), _json(summary), hareket_id,
            ),
        )
        if payload["belgeTipi"] == "FATURA":
            cursor.execute("DELETE FROM Tbl_301_CariHareketSatir WHERE hareketID=%s", (hareket_id,))
            _insert_hareket_lines(cursor, hareket_id, payload["lines"])
        after = _movement_snapshot_cursor(cursor, hareket_id)
        _write_hareket_audit(cursor, hareket_id, "UPDATE", before, after, user_id, "Cari evrak düzenlendi")
        conn.commit()
        return {"success": True, "id": hareket_id}
    except Error as exc:
        conn.rollback()
        logger.exception("Cari hareketi güncellenemedi", exc_info=exc)
        if getattr(exc, "errno", None) in (1054, 1146):
            return {"error": "Düzenleme için 013_cari_hareket_crud.sql migration’ı eksik.", "error_code": "MIGRATION_REQUIRED"}
        return {"error": "Cari hareket güncellenemedi.", "error_code": "DATABASE_ERROR"}
    finally:
        _close(cursor, conn)


def delete_cari_hareket(hareket_id, user_id=None, reason=None):
    hareket_id = _as_int(hareket_id)
    if not hareket_id:
        return {"error": "Geçerli bir cari hareket seçilmelidir."}
    conn = get_db_connection()
    if not conn:
        return {"error": "Veritabanı bağlantısı kurulamadı."}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        before = _movement_snapshot_cursor(cursor, hareket_id, for_update=True)
        if not before:
            return {"error": "Cari hareket bulunamadı."}
        if "aktifMi" in before["header"] and int(before["header"].get("aktifMi") or 0) != 1:
            return {"error": "Cari hareket zaten iptal edilmiş."}
        cursor.execute(
            """
            UPDATE Tbl_300_CariHareket
            SET aktifMi=0, durum='IPTAL', silinmeTarihi=CURRENT_TIMESTAMP, silenKullaniciID=%s
            WHERE hareketID=%s AND aktifMi=1
            """,
            (_as_int(user_id), hareket_id),
        )
        after = _movement_snapshot_cursor(cursor, hareket_id)
        _write_hareket_audit(cursor, hareket_id, "DELETE", before, after, user_id, reason or "Cari evrak iptal edildi")
        conn.commit()
        return {"success": True, "id": hareket_id, "message": "Cari hareket iptal edildi; kayıt audit geçmişinde korundu."}
    except Error as exc:
        conn.rollback()
        logger.exception("Cari hareketi iptal edilemedi", exc_info=exc)
        if getattr(exc, "errno", None) in (1054, 1146):
            return {"error": "Silme için 013_cari_hareket_crud.sql migration’ı eksik.", "error_code": "MIGRATION_REQUIRED"}
        return {"error": "Cari hareket iptal edilemedi.", "error_code": "DATABASE_ERROR"}
    finally:
        _close(cursor, conn)


def movement_edit_payload(hareket):
    if not hareket:
        return None
    summary = hareket.get("belgeOzetJSONObj") or {}
    details = hareket.get("detayJSONObj") or summary.get("detay") or {}
    return {
        "hareketID": hareket.get("hareketID"),
        "cariID": hareket.get("cariID"),
        "belgeID": hareket.get("belgeID"),
        "belgeTipi": hareket.get("belgeTipi"),
        "belgeAltTipi": hareket.get("belgeAltTipi"),
        "belgeNo": hareket.get("belgeNo"),
        "hareketTarihi": str(hareket.get("hareketTarihi") or "")[:10],
        "borcAlacak": hareket.get("borcAlacak"),
        "dovizCinsi": hareket.get("dovizCinsi") or "TRY",
        "kur": str(hareket.get("kur") or "1"),
        "kurBirim": str(hareket.get("kurBirim") or "1"),
        "kurID": hareket.get("kurID"),
        "kurTarihi": str(hareket.get("kurTarihi") or "")[:10],
        "kurTuru": hareket.get("kurTuru") or "FOREX_SELLING",
        "tutar": str(hareket.get("tutar") or "0"),
        "tutarTL": str(hareket.get("tutarTL") or hareket.get("yerelTutar") or "0"),
        "vadeTarihi": str(hareket.get("vadeTarihi") or "")[:10],
        "durum": hareket.get("durum") or "BEKLEMEDE",
        "aciklama": hareket.get("aciklama") or "",
        "faturaTipi": summary.get("faturaTipi") or "Satış",
        "details": details,
        "lines": [
            {
                "stokID": line.get("stokID"),
                "stokKodu": line.get("stokKodu") or "",
                "urunHizmetAdi": line.get("urunHizmetAdi") or "",
                "miktar": str(line.get("miktar") or "1"),
                "birim": line.get("birim") or "Adet",
                "birimFiyat": str(line.get("birimFiyat") or "0"),
                "iskontoOrani": str(line.get("iskontoOrani") or "0"),
                "kdvOrani": str(line.get("kdvOrani") or "0"),
                "aciklama": line.get("aciklama") or "",
            }
            for line in (hareket.get("satirlar") or [])
        ],
    }
