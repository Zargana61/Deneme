from decimal import Decimal, InvalidOperation

from database import get_db_connection
from mysql.connector import Error


STOCK_TABLE = 'Tbl_200_Stoklar'
SUPPLIER_TABLE = 'Tbl_200_StokTedarikcileri'
TYPE_TABLE = 'Tbl_201_StokTipleri'
GROUP_TABLE = 'Tbl_201_StokGruplari'
UNIT_TABLE = 'Tbl_201_OlcuBirimleri'
COLOR_TABLE = 'Tbl_202_Renkler'
SIZE_TABLE = 'Tbl_202_Bedenler'
AUX_SIZE_TABLE = 'Tbl_202_Kavalalar'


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


def _normalise_decimal(value, default=Decimal('0')):
    try:
        if value in (None, ''):
            return default
        parsed = Decimal(str(value).replace(',', '.'))
        return parsed if parsed >= 0 else default
    except (InvalidOperation, ValueError, TypeError):
        return default


def _optional_decimal(value):
    if value in (None, ''):
        return None
    parsed = _normalise_decimal(value, None)
    return parsed.quantize(Decimal('0.01')) if parsed is not None else None


def _normalise_rate(value):
    return _normalise_decimal(value).quantize(Decimal('0.01'))


def _optional_id(value):
    if value in (None, ''):
        return None
    try:
        parsed = int(value)
        return parsed if parsed > 0 else None
    except (ValueError, TypeError):
        return None


def _validate_kdv(cursor, kdv_id):
    kdv_id = _optional_id(kdv_id)
    if not kdv_id:
        return None
    cursor.execute(
        'SELECT KdvID FROM Tbl_900_KdvTanimlari WHERE KdvID=%s AND COALESCE(AktifMi,1)=1 LIMIT 1',
        (kdv_id,),
    )
    return kdv_id if cursor.fetchone() else None


def _with_status(row):
    row = dict(row or {})
    row['Aktifmi'] = int(row.get('AktifMi', row.get('Aktifmi', 1)) or 0)
    return row


def create_stok_kart(stok_kodu, stok_adi, urun_turu=None, aciklama=None,
                     stok_tip_id=None, stok_grup_id=None, olcu_birim_id=None,
                     kdv_id=None, min_miktar=None, max_miktar=None,
                     perakende_iskonto=0, toptan_iskonto=0, fiyatlandirma_kodu=None):
    stok_kodu = str(stok_kodu or '').strip()
    stok_adi = str(stok_adi or '').strip()
    if not stok_kodu or not stok_adi:
        return {'success': False, 'error': 'Stok kodu ve stok adı zorunludur.'}
    kdv_id = _optional_id(kdv_id)
    stok_tip_id = _optional_id(stok_tip_id)
    stok_grup_id = _optional_id(stok_grup_id)
    olcu_birim_id = _optional_id(olcu_birim_id)
    min_miktar = _optional_decimal(min_miktar)
    max_miktar = _optional_decimal(max_miktar)
    if min_miktar is not None and max_miktar is not None and max_miktar < min_miktar:
        return {'success': False, 'error': 'Maksimum miktar minimum miktardan küçük olamaz.'}
    perakende_iskonto = _normalise_rate(perakende_iskonto)
    toptan_iskonto = _normalise_rate(toptan_iskonto)
    if perakende_iskonto > 100 or toptan_iskonto > 100:
        return {'success': False, 'error': 'İskonto oranı 100’den büyük olamaz.'}
    fiyatlandirma_kodu = str(fiyatlandirma_kodu or '').strip()[:50] or None

    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor()
        if kdv_id and not _validate_kdv(cursor, kdv_id):
            conn.rollback()
            return {'success': False, 'error': 'Seçilen KDV tanımı bulunamadı veya pasif durumda.'}
        urun_turu = str(urun_turu or '').strip() or None
        columns = ['StokKodu', 'StokAdi', 'UrunTuru', 'Aciklama', 'KdvID', 'MinMiktar', 'MaxMiktar', 'PerakendeIskonto', 'ToptanIskonto', 'FiyatlandirmaKodu']
        values = [stok_kodu, stok_adi, urun_turu, aciklama or None, kdv_id, min_miktar, max_miktar, perakende_iskonto, toptan_iskonto, fiyatlandirma_kodu]
        optional = [('StokTipID', stok_tip_id), ('StokGrupID', stok_grup_id), ('OlcuBirimID', olcu_birim_id)]
        for column, value in optional:
            if value not in (None, ''):
                columns.append(column)
                values.append(int(value))
        placeholders = ','.join(['%s'] * len(values))
        cursor.execute(
            f"INSERT INTO {STOCK_TABLE} ({','.join(columns)}) VALUES ({placeholders})",
            tuple(values),
        )
        conn.commit()
        return {'success': True, 'id': cursor.lastrowid}
    except Error as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close_resources(cursor, conn)


def update_stok_kart(stok_kart_id, stok_kodu, stok_adi, urun_turu=None, aciklama=None,
                     stok_tip_id=None, stok_grup_id=None, olcu_birim_id=None,
                     kdv_id=None, min_miktar=None, max_miktar=None,
                     perakende_iskonto=0, toptan_iskonto=0, fiyatlandirma_kodu=None):
    stok_kodu = str(stok_kodu or '').strip()
    stok_adi = str(stok_adi or '').strip()
    if not stok_kart_id or not stok_kodu or not stok_adi:
        return {'success': False, 'error': 'Stok ID, stok kodu ve stok adı zorunludur.'}
    kdv_id = _optional_id(kdv_id)
    stok_tip_id = _optional_id(stok_tip_id)
    stok_grup_id = _optional_id(stok_grup_id)
    olcu_birim_id = _optional_id(olcu_birim_id)
    min_miktar = _optional_decimal(min_miktar)
    max_miktar = _optional_decimal(max_miktar)
    if min_miktar is not None and max_miktar is not None and max_miktar < min_miktar:
        return {'success': False, 'error': 'Maksimum miktar minimum miktardan küçük olamaz.'}
    perakende_iskonto = _normalise_rate(perakende_iskonto)
    toptan_iskonto = _normalise_rate(toptan_iskonto)
    if perakende_iskonto > 100 or toptan_iskonto > 100:
        return {'success': False, 'error': 'İskonto oranı 100’den büyük olamaz.'}
    fiyatlandirma_kodu = str(fiyatlandirma_kodu or '').strip()[:50] or None

    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor()
        if kdv_id and not _validate_kdv(cursor, kdv_id):
            conn.rollback()
            return {'success': False, 'error': 'Seçilen KDV tanımı bulunamadı veya pasif durumda.'}
        cursor.execute(
            f"""
            UPDATE {STOCK_TABLE}
            SET StokKodu=%s, StokAdi=%s, UrunTuru=%s, Aciklama=%s,
                StokTipID=%s, StokGrupID=%s, OlcuBirimID=%s,
                KdvID=%s, MinMiktar=%s, MaxMiktar=%s,
                PerakendeIskonto=%s, ToptanIskonto=%s, FiyatlandirmaKodu=%s
            WHERE StokID=%s
            """,
            (stok_kodu, stok_adi,
             str(urun_turu or '').strip() or None,
             aciklama or None,
             int(stok_tip_id) if stok_tip_id not in (None, '') else None,
             int(stok_grup_id) if stok_grup_id not in (None, '') else None,
             int(olcu_birim_id) if olcu_birim_id not in (None, '') else None,
             kdv_id,
             min_miktar, max_miktar, perakende_iskonto, toptan_iskonto,
             fiyatlandirma_kodu, stok_kart_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return {'success': False, 'error': 'Stok kartı bulunamadı.'}
        conn.commit()
        return {'success': True}
    except Error as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close_resources(cursor, conn)


def toggle_stok_status(stok_kart_id):
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(f'SELECT AktifMi FROM {STOCK_TABLE} WHERE StokID=%s', (stok_kart_id,))
        row = cursor.fetchone()
        if not row:
            return {'success': False, 'error': 'Stok kartı bulunamadı.'}
        new_status = 0 if int(row.get('AktifMi') or 0) else 1
        cursor.execute(f'UPDATE {STOCK_TABLE} SET AktifMi=%s WHERE StokID=%s', (new_status, stok_kart_id))
        conn.commit()
        return {'success': True, 'new_status': new_status}
    except Error as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close_resources(cursor, conn)


def _stock_query(where_clause='', params=()):
    return (
        f"""
        SELECT s.StokID AS StokKartID, s.StokID, s.StokKodu, s.StokAdi,
               s.UrunTuru, s.UrunTuru AS Hammadde_Tipi,
               s.StokTipID, s.StokGrupID,
               s.OlcuBirimID, s.KdvID, kdv.KdvKodu, kdv.KdvOrani AS StokKdvOrani,
               s.MinMiktar, s.MaxMiktar, s.PerakendeIskonto, s.ToptanIskonto,
               s.FiyatlandirmaKodu, s.RenkTakibi, s.LotTakibi,
               s.KaliteKontrolGerekli, s.AktifMi, s.Aciklama,
               s.OlusturmaTarihi, s.GuncellemeTarihi,
               st.StokTipAdi, sg.StokGrupAdi,
               ob.BirimKodu, ob.BirimAdi,
               0 AS VaryantSayisi, 0 AS ToplamMiktar
        FROM {STOCK_TABLE} s
        LEFT JOIN {TYPE_TABLE} st ON st.StokTipID=s.StokTipID
        LEFT JOIN {GROUP_TABLE} sg ON sg.StokGrupID=s.StokGrupID
        LEFT JOIN {UNIT_TABLE} ob ON ob.OlcuBirimID=s.OlcuBirimID
        LEFT JOIN Tbl_900_KdvTanimlari kdv ON kdv.KdvID=s.KdvID
        """ + where_clause + ' ORDER BY s.OlusturmaTarihi DESC, s.StokID DESC'
    ), params


def get_all_stok_kartlari():
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        query, params = _stock_query()
        cursor.execute(query, params)
        return [_with_status(row) for row in cursor.fetchall()]
    except Error as exc:
        print(f'Stok kartı listeleme hatası: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)


def get_stok_karti(stok_kart_id):
    conn = get_db_connection()
    if not conn:
        return None
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        query, params = _stock_query(' WHERE s.StokID=%s', (stok_kart_id,))
        cursor.execute(query, params)
        row = cursor.fetchone()
        return _with_status(row) if row else None
    except Error as exc:
        print(f'Stok kartı detay hatası: {exc}')
        return None
    finally:
        _close_resources(cursor, conn)


def _generate_sku_and_barcode(stok_id, renk_id, beden_id, cursor):
    """Try to generate SKU and a simple barcode using stok code, renk code and beden code if available."""
    sku = None
    barcode = None
    try:
        stok_kodu = None
        cursor.execute('SELECT StokKodu FROM Tbl_200_Stoklar WHERE StokID=%s LIMIT 1', (stok_id,))
        row = cursor.fetchone()
        if row:
            stok_kodu = row.get('StokKodu') if isinstance(row, dict) else row[0]
        renk_kodu = None
        if renk_id:
            cursor.execute('SELECT RenkKodu FROM Tbl_212_Renkler_Helper WHERE RenkID=%s LIMIT 1', (renk_id,))
            r = cursor.fetchone()
            if r:
                renk_kodu = r.get('RenkKodu') if isinstance(r, dict) else r[0]
        beden_kodu = None
        if beden_id:
            cursor.execute('SELECT BedenKodu FROM Tbl_211_Bedenler WHERE BedenID=%s LIMIT 1', (beden_id,))
            b = cursor.fetchone()
            if b:
                beden_kodu = b.get('BedenKodu') if isinstance(b, dict) else b[0]
        parts = [p for p in [stok_kodu, renk_kodu, beden_kodu] if p]
        if parts:
            sku = '-'.join(parts)[:140]
            # simple barcode: 13 digits using hash of parts + stok_id
            import hashlib
            h = hashlib.sha1(('|'.join(parts) + str(stok_id)).encode('utf-8')).hexdigest()
            digits = ''.join(str(int(x,16)) for x in h[:10])
            barcode = ('9' + digits)[:13]
        else:
            # fallback
            import time
            sku = f'VARYANT-{stok_id}-{int(time.time())}'
            barcode = f'9{int(time.time())}'[:13]
    except Exception:
        sku = f'VARYANT-{stok_id}'
        barcode = None
    return sku, barcode


def add_stok_varyant(stok_id, renk_id=None, beden_id=None, kavala_id=None, miktar=0, birim_fiyat=0):
    """Insert a variant row into Tbl_216_StokVaryantlari and return barcode and success."""
    try:
        stok_id = int(stok_id or 0)
    except Exception:
        return {'success': False, 'error': 'Geçersiz stok ID.'}
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor()
        sku, barcode = _generate_sku_and_barcode(stok_id, renk_id, beden_id, cursor)
        cursor.execute(
            'INSERT INTO Tbl_216_StokVaryantlari (StokID, RenkID, BedenID, KavalaID, SKU, BarkodEAN13, Fiyat, AktifMi) VALUES (%s,%s,%s,%s,%s,%s,%s,1)',
            (stok_id, renk_id or None, beden_id or None, kavala_id or None, sku, barcode, _optional_decimal(birim_fiyat) if birim_fiyat not in (None, '') else None),
        )
        conn.commit()
        return {'success': True, 'id': cursor.lastrowid, 'barkod': barcode, 'sku': sku}
    except Exception as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close_resources(cursor, conn)


def create_kavala_ratio(stok_id, ratio_name, carton_barcode, total_qty, items):
    """Create a kavala ratio and its items. items is list of dicts: [{'beden_id':.., 'quantity':..}, ...]"""
    try:
        stok_id = int(stok_id or 0)
    except Exception:
        return {'success': False, 'error': 'Geçersiz stok ID.'}
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute('INSERT INTO Tbl_217_KavalaRatios (StokID, RatioName, CartonBarcodeITF14, TotalQuantityPerCarton, AktifMi) VALUES (%s,%s,%s,%s,1)',
                       (stok_id, ratio_name, carton_barcode or None, int(total_qty or 0)))
        kavala_id = cursor.lastrowid
        for it in items or []:
            bid = int(it.get('beden_id') or 0)
            qty = int(it.get('quantity') or 0)
            if bid and qty:
                cursor.execute('INSERT INTO Tbl_218_KavalaItems (KavalaID, BedenID, QuantityPerCarton) VALUES (%s,%s,%s)', (kavala_id, bid, qty))
        conn.commit()
        return {'success': True, 'kavala_id': kavala_id}
    except Exception as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close_resources(cursor, conn)



def get_stok_varyantlari(stok_kart_id):
    # Return variants stored in Tbl_216_StokVaryantlari if present
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT v.VaryantID, v.StokID, v.SKU, v.BarkodEAN13 AS Barkod, v.Fiyat, v.AktifMi,
                   v.RenkID, r.RenkKodu, COALESCE(r.RenkAdiTR, r.RenkAdi) AS RenkAdi,
                   v.BedenID, b.BedenKodu, b.BedenAdi
            FROM Tbl_216_StokVaryantlari v
            LEFT JOIN Tbl_212_Renkler_Helper r ON r.RenkID = v.RenkID
            LEFT JOIN Tbl_211_Bedenler b ON b.BedenID = v.BedenID
            WHERE v.StokID=%s
            ORDER BY v.VaryantID
            """,
            (stok_kart_id,),
        )
        return cursor.fetchall() or []
    except Exception as exc:
        print(f'Stok varyantları alınamadı: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)


def get_helper_data():
    empty = {
        'renkler': [], 'bedenler': [], 'kavalalar': [],
        'urun_turleri': [], 'stok_tipleri': [], 'stok_gruplari': [],
        'stok_alt_gruplari': [], 'olcu_birimleri': [], 'kdv_tanimlari': [],
    }
    conn = get_db_connection()
    if not conn:
        return empty
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)

        def fetch(sql, label):
            try:
                cursor.execute(sql)
                return cursor.fetchall() or []
            except Error as exc:
                # Bir tanım tablosu eksik olsa bile diğer dropdown’lar çalışmaya devam eder.
                print(f'Stok tanımı okunamadı ({label}): {exc}')
                return []

        return {
            'urun_turleri': fetch(f"SELECT DISTINCT TRIM(UrunTuru) AS UrunTuru FROM {STOCK_TABLE} WHERE UrunTuru IS NOT NULL AND TRIM(UrunTuru) <> '' ORDER BY UrunTuru", 'urun_turleri'),
            'stok_tipleri': fetch(f'SELECT * FROM {TYPE_TABLE} WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, StokTipAdi', 'stok_tipleri'),
            'stok_gruplari': fetch(f'SELECT * FROM {GROUP_TABLE} WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, StokGrupAdi', 'stok_gruplari'),
            'stok_alt_gruplari': [],
            'beden_gruplari': fetch('SELECT * FROM Tbl_202_BedenGruplari WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, BedenGrupAdi', 'beden_gruplari'),
            'olcu_birimleri': fetch(f'SELECT * FROM {UNIT_TABLE} WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, BirimKodu', 'olcu_birimleri'),
            'kdv_tanimlari': fetch("SELECT KdvID, KdvKodu, KdvOrani FROM Tbl_900_KdvTanimlari WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, KdvOrani, KdvKodu", 'kdv_tanimlari'),
            'renkler': fetch(f'SELECT * FROM {COLOR_TABLE} WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, RenkAdi', 'renkler'),
            'bedenler': fetch(f'SELECT * FROM {SIZE_TABLE} WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, BedenKodu', 'bedenler'),
            'kavalalar': fetch(f'SELECT * FROM {AUX_SIZE_TABLE} WHERE COALESCE(AktifMi,1)=1 ORDER BY KavalaAdi', 'kavalalar'),
        }
    except Error as exc:
        print(f'Stok yardımcı veri bağlantı hatası: {exc}')
        return empty
    finally:
        _close_resources(cursor, conn)


# Faz 1 tedarikçi ilişkileri: Tbl_200_Stoklar ile Tbl_100_Cari arasında
# çoktan çoğa bağ kurar; fiziksel stok miktarı oluşturmaz.
def get_supplier_options():
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT cariID, cariKod,
                   COALESCE(NULLIF(firmaAdi, ''),
                            NULLIF(TRIM(CONCAT_WS(' ', ad, soyad)), ''),
                            cariKod) AS CariAdi,
                   durum
            FROM Tbl_100_Cari
            WHERE COALESCE(durum, 1) = 1
            ORDER BY CariAdi, cariID
            """
        )
        return cursor.fetchall()
    except Exception as exc:
        print(f'Tedarikçi seçenekleri alınamadı: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)


# -----------------------------
# Model / Renk / Beden yardımcıları
# -----------------------------

def _seed_model_renk_data(cursor, model_id):
    """Ensure a model has at least default color rows so dropdowns are not empty."""
    model_id = int(model_id or 0)
    if not model_id:
        return

    cursor.execute('SELECT ModelID FROM Tbl_203_Modeller WHERE ModelID=%s LIMIT 1', (model_id,))
    if cursor.fetchone() is None:
        return

    cursor.execute('SELECT RenkID, RenkKodu, RenkAdi FROM Tbl_202_Renkler WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, RenkAdi')
    renkler = cursor.fetchall()
    if not renkler:
        cursor.execute('SELECT RenkID, RenkKodu, COALESCE(RenkAdiTR, RenkAdiEN, RenkKodu) AS RenkAdi FROM Tbl_212_Renkler_Helper WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, RenkAdiTR')
        renkler = cursor.fetchall()
    if not renkler:
        return

    for renk in renkler:
        cursor.execute('SELECT ModelRenkID FROM Tbl_203_ModelRenkleri WHERE ModelID=%s AND RenkID=%s LIMIT 1', (model_id, renk['RenkID']))
        if cursor.fetchone() is None:
            cursor.execute(
                'INSERT INTO Tbl_203_ModelRenkleri (ModelID, RenkID, ModelRenkKodu, AktifMi) VALUES (%s,%s,%s,1)',
                (model_id, renk['RenkID'], f'{model_id}-{renk["RenkKodu"]}')
            )


def _seed_model_renk_beden_data(cursor, model_renk_id):
    """Ensure a model-color combination has at least standard sizes."""
    model_renk_id = int(model_renk_id or 0)
    if not model_renk_id:
        return

    cursor.execute('SELECT ModelRenkID FROM Tbl_203_ModelRenkleri WHERE ModelRenkID=%s LIMIT 1', (model_renk_id,))
    if cursor.fetchone() is None:
        return

    cursor.execute('SELECT BedenID, BedenKodu FROM Tbl_202_Bedenler WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, BedenKodu')
    bedens = cursor.fetchall()
    if not bedens:
        cursor.execute('SELECT BedenID, BedenKodu FROM Tbl_211_Bedenler WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, BedenKodu')
        bedens = cursor.fetchall()
    if not bedens:
        return

    for beden in bedens:
        cursor.execute('SELECT ModelRenkBedenID FROM Tbl_203_ModelRenkBedenleri WHERE ModelRenkID=%s AND BedenID=%s LIMIT 1', (model_renk_id, beden['BedenID']))
        if cursor.fetchone() is None:
            cursor.execute(
                'INSERT INTO Tbl_203_ModelRenkBedenleri (ModelRenkID, BedenID, KavalaID, AktifMi) VALUES (%s,%s,NULL,1)',
                (model_renk_id, beden['BedenID'])
            )


def get_all_modeller():
    """Return active models for dropdowns and helper UI."""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            'SELECT ModelID, ModelKodu, ModelAdi, AktifMi, %s AS Kaynak FROM Tbl_203_Modeller WHERE COALESCE(AktifMi,1)=1 ORDER BY ModelAdi',
            ('legacy',)
        )
        rows = cursor.fetchall()
        cursor.execute(
            'SELECT ModelID, ModelKodu, ModelAdi, AktifMi, %s AS Kaynak FROM Tbl_213_Modeller WHERE COALESCE(AktifMi,1)=1 ORDER BY ModelAdi',
            ('helper',)
        )
        rows.extend(cursor.fetchall())
        rows.sort(key=lambda row: (str(row.get('ModelAdi') or '').lower(), int(row.get('ModelID') or 0)))
        return rows
    except Exception as exc:
        print(f'Modeller alınamadı: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)


def get_model_renkleri(model_id):
    """Return color variants for a model."""
    model_id = int(model_id or 0)
    if not model_id:
        return []
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT mr.ModelRenkID, mr.ModelID, mr.RenkID, mr.ModelRenkKodu, mr.RenkTipi,
                   r.RenkAdi AS RenkAdi
            FROM Tbl_203_ModelRenkleri mr
            LEFT JOIN Tbl_202_Renkler r ON r.RenkID = mr.RenkID
            WHERE mr.ModelID=%s AND COALESCE(mr.AktifMi,1)=1
            ORDER BY mr.ModelRenkKodu, r.RenkAdi
            """,
            (model_id,)
        )
        rows = cursor.fetchall()
        if rows:
            return rows

        _seed_model_renk_data(cursor, model_id)
        conn.commit()

        cursor.execute(
            """
            SELECT mr.ModelRenkID, mr.ModelID, mr.RenkID, mr.ModelRenkKodu, mr.RenkTipi,
                   r.RenkAdi AS RenkAdi
            FROM Tbl_203_ModelRenkleri mr
            LEFT JOIN Tbl_202_Renkler r ON r.RenkID = mr.RenkID
            WHERE mr.ModelID=%s AND COALESCE(mr.AktifMi,1)=1
            ORDER BY mr.ModelRenkKodu, r.RenkAdi
            """,
            (model_id,)
        )
        rows = cursor.fetchall()
        if rows:
            return rows

        cursor.execute(
            """
            SELECT mr.ModelRenkID, mr.ModelID, mr.RenkID, mr.ModelRenkKodu, NULL AS RenkTipi,
                   COALESCE(r.RenkAdiTR, r.RenkAdiEN, r.RenkKodu) AS RenkAdi
            FROM Tbl_214_ModelRenkleri mr
            LEFT JOIN Tbl_212_Renkler_Helper r ON r.RenkID = mr.RenkID
            WHERE mr.ModelID=%s AND COALESCE(mr.AktifMi,1)=1
            ORDER BY mr.ModelRenkKodu, COALESCE(r.RenkAdiTR, r.RenkAdiEN, r.RenkKodu)
            """,
            (model_id,)
        )
        return cursor.fetchall()
    except Exception as exc:
        print(f'Model renkleri alınamadı: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)


def get_model_renk_bedenleri(model_renk_id):
    """Return size + kavala mapping for a given model-color combination."""
    model_renk_id = int(model_renk_id or 0)
    if not model_renk_id:
        return []
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT mrb.ModelRenkBedenID, mrb.ModelRenkID, mrb.BedenID, b.BedenKodu, b.BedenAdi,
                   mrb.KavalaID, k.KavalaKodu, k.KavalaAdi
            FROM Tbl_203_ModelRenkBedenleri mrb
            JOIN Tbl_202_Bedenler b ON b.BedenID = mrb.BedenID
            LEFT JOIN Tbl_202_Kavalalar k ON k.KavalaID = mrb.KavalaID
            WHERE mrb.ModelRenkID=%s AND COALESCE(mrb.AktifMi,1)=1
            ORDER BY b.SiraNo, b.BedenKodu
            """,
            (model_renk_id,)
        )
        rows = cursor.fetchall()
        if rows:
            return rows

        _seed_model_renk_beden_data(cursor, model_renk_id)
        conn.commit()

        cursor.execute(
            """
            SELECT mrb.ModelRenkBedenID, mrb.ModelRenkID, mrb.BedenID, b.BedenKodu, b.BedenAdi,
                   mrb.KavalaID, k.KavalaKodu, k.KavalaAdi
            FROM Tbl_203_ModelRenkBedenleri mrb
            JOIN Tbl_202_Bedenler b ON b.BedenID = mrb.BedenID
            LEFT JOIN Tbl_202_Kavalalar k ON k.KavalaID = mrb.KavalaID
            WHERE mrb.ModelRenkID=%s AND COALESCE(mrb.AktifMi,1)=1
            ORDER BY b.SiraNo, b.BedenKodu
            """,
            (model_renk_id,)
        )
        rows = cursor.fetchall()
        if rows:
            return rows

        cursor.execute(
            """
            SELECT mrb.ModelRenkBedenID, mrb.ModelRenkID, mrb.BedenID, b.BedenKodu, b.BedenAdi,
                   mrb.KavalaID, k.KavalaKodu, k.KavalaAdi
            FROM Tbl_215_ModelRenkBedenleri mrb
            JOIN Tbl_211_Bedenler b ON b.BedenID = mrb.BedenID
            LEFT JOIN Tbl_202_Kavalalar k ON k.KavalaID = mrb.KavalaID
            WHERE mrb.ModelRenkID=%s AND COALESCE(mrb.AktifMi,1)=1
            ORDER BY b.SiraNo, b.BedenKodu
            """,
            (model_renk_id,)
        )
        return cursor.fetchall()
    except Exception as exc:
        print(f'Model renk bedenleri alınamadı: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)


# -----------------------------
# New helper accessors for created textile helper tables (Tbl_210..Tbl_215)
# -----------------------------

def get_beden_gruplari():
    """Return all active bedengruplari from Tbl_210_BedenGruplari"""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT BedenGrupID, BedenGrupKodu, BedenGrupAdi, AktifMi, SiraNo FROM Tbl_210_BedenGruplari WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, BedenGrupAdi')
        return cursor.fetchall()
    except Exception as exc:
        print(f'Beden gruplari alınamadı: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)


def get_bedenler_by_group(beden_grup_id):
    """Return sizes for a given bedengrup id from Tbl_211_Bedenler"""
    try:
        bgid = int(beden_grup_id or 0)
    except Exception:
        return []
    if not bgid:
        return []
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT BedenID, BedenKodu, BedenAdi, SiraNo, AktifMi FROM Tbl_211_Bedenler WHERE BedenGrupID=%s AND COALESCE(AktifMi,1)=1 ORDER BY SiraNo, BedenKodu', (bgid,))
        return cursor.fetchall()
    except Exception as exc:
        print(f'Bedenler alınamadı: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)


def get_helper_renkler():
    """Return colors from Tbl_212_Renkler_Helper"""
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT RenkID, RenkKodu, RenkAdiTR AS RenkAdi, RenkAdiEN, HexCode, AktifMi, SiraNo FROM Tbl_212_Renkler_Helper WHERE COALESCE(AktifMi,1)=1 ORDER BY SiraNo, RenkAdiTR')
        return cursor.fetchall()
    except Exception as exc:
        print(f'Helper renkler alınamadı: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)


def get_stok_tedarikcileri(stok_id):
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT st.StokTedarikciID, st.StokID, st.CariID,\n                   st.TedarikciStokKodu, st.TedarikciUrunAdi,\n                   st.Oncelik, st.SatinAlmaBirimi, st.MinimumSiparis, st.TopOlcusu,\n                   st.OrtalamaTerminGun, st.BirimFiyat, st.ParaBirimi, st.FiyatBaslangic,\n                   st.FiyatBitis, st.KaliteSertifika, st.AktifMi, st.Notlar,\n                   c.cariKod, COALESCE(NULLIF(c.firmaAdi, ''),\n                       NULLIF(TRIM(CONCAT_WS(' ', c.ad, c.soyad)), ''),\n                       c.cariKod) AS CariAdi\n            FROM Tbl_200_StokTedarikcileri st\n            JOIN Tbl_100_Cari c ON c.cariID = st.CariID\n            WHERE st.StokID=%s\n            ORDER BY st.Oncelik, CariAdi, st.StokTedarikciID",
            (stok_id,),
        )
        return cursor.fetchall()
    except Exception as exc:
        print(f'Stok tedarikçi ilişkileri alınamadı: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)

    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT st.StokTedarikciID, st.StokID, st.CariID,
                   st.TedarikciStokKodu, st.TedarikciUrunAdi,
                   st.Oncelik, st.SatinAlmaBirimi, st.MinimumSiparis,
                   st.TopOlcusu, st.OrtalamaTerminGun, st.BirimFiyat,
                   st.ParaBirimi, st.FiyatBaslangic, st.FiyatBitis,
                   st.KaliteSertifika, st.AktifMi, st.Notlar,
                   c.cariKod, COALESCE(NULLIF(c.firmaAdi, ''),
                       NULLIF(TRIM(CONCAT_WS(' ', c.ad, c.soyad)), ''),
                       c.cariKod) AS CariAdi
            FROM Tbl_200_StokTedarikcileri st
            JOIN Tbl_100_Cari c ON c.cariID = st.CariID
            WHERE st.StokID=%s
            ORDER BY st.Oncelik, CariAdi, st.StokTedarikciID
            """,
            (stok_id,),
        )
        return cursor.fetchall()
    except Exception as exc:
        print(f'Stok tedarikçi ilişkileri alınamadı: {exc}')
        return []
    finally:
        _close_resources(cursor, conn)


def add_stok_tedarikci(stok_id, cari_id, tedarikci_stok_kodu, tedarikci_urun_adi,
                       oncelik='ALTERNATIF', satin_alma_birimi='ADET',
                       minimum_siparis=0, top_olcusu=None, ortalama_termin_gun=0,
                       birim_fiyat=0, para_birimi='TRY', fiyat_baslangic=None,
                       fiyat_bitis=None, kalite_sertifika=None, notlar=None):
    stok_id = int(stok_id or 0)
    cari_id = int(cari_id or 0)
    code = str(tedarikci_stok_kodu or '').strip()
    if not stok_id or not cari_id or not code:
        return {'success': False, 'error': 'Stok, tedarikçi cari ve tedarikçi stok kodu zorunludur.'}

    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(f'SELECT StokID FROM {STOCK_TABLE} WHERE StokID=%s LIMIT 1', (stok_id,))
        if cursor.fetchone() is None:
            conn.rollback()
            return {'success': False, 'error': 'Stok kartı bulunamadı.'}
        cursor.execute('SELECT cariID FROM Tbl_100_Cari WHERE cariID=%s AND COALESCE(durum,1)=1 LIMIT 1', (cari_id,))
        if cursor.fetchone() is None:
            conn.rollback()
            return {'success': False, 'error': 'Aktif tedarikçi cari bulunamadı.'}
        cursor.execute(
            f"""
            INSERT INTO {SUPPLIER_TABLE}
                (StokID, CariID, TedarikciStokKodu, TedarikciUrunAdi,
                 Oncelik, SatinAlmaBirimi, MinimumSiparis, TopOlcusu,
                 OrtalamaTerminGun, BirimFiyat, ParaBirimi, FiyatBaslangic,
                 FiyatBitis, KaliteSertifika, AktifMi, Notlar)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1,%s)
            ON DUPLICATE KEY UPDATE
                TedarikciUrunAdi=VALUES(TedarikciUrunAdi),
                Oncelik=VALUES(Oncelik), SatinAlmaBirimi=VALUES(SatinAlmaBirimi),
                MinimumSiparis=VALUES(MinimumSiparis), TopOlcusu=VALUES(TopOlcusu),
                OrtalamaTerminGun=VALUES(OrtalamaTerminGun), BirimFiyat=VALUES(BirimFiyat),
                ParaBirimi=VALUES(ParaBirimi), FiyatBaslangic=VALUES(FiyatBaslangic),
                FiyatBitis=VALUES(FiyatBitis), KaliteSertifika=VALUES(KaliteSertifika),
                AktifMi=1, Notlar=VALUES(Notlar)
            """,
            (stok_id, cari_id, code, str(tedarikci_urun_adi or '').strip() or None,
             str(oncelik or 'ALTERNATIF').strip(), str(satin_alma_birimi or 'ADET').strip(),
             _normalise_decimal(minimum_siparis),
             _normalise_decimal(top_olcusu) if top_olcusu not in (None, '') else None,
             int(ortalama_termin_gun or 0), _normalise_decimal(birim_fiyat),
             str(para_birimi or 'TRY').strip(), fiyat_baslangic or None,
             fiyat_bitis or None, str(kalite_sertifika or '').strip() or None,
             str(notlar or '').strip() or None),
        )
        conn.commit()
        return {'success': True, 'id': cursor.lastrowid}
    except Exception as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close_resources(cursor, conn)
