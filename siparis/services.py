from datetime import date, datetime
import secrets

from database import get_db_connection


ORDER_TYPES = {
    'ALINAN': 'Alınan Sipariş',
    'VERILEN': 'Verilen Sipariş',
}


ORDER_TABLE = 'Tbl_205_Siparisler'
ORDER_LINE_TABLE = 'Tbl_206_SiparisSatirlari'
MODEL_TABLE = 'Tbl_203_Modeller'
MODEL_COLOR_TABLE = 'Tbl_203_ModelRenkleri'
MODEL_SIZE_TABLE = 'Tbl_203_ModelRenkBedenleri'
SKU_TABLE = 'Tbl_204_SKU'
COLOR_TABLE = 'Tbl_202_Renkler'
SIZE_TABLE = 'Tbl_202_Bedenler'
SIZE_GROUP_TABLE = 'Tbl_202_BedenGruplari'
STOCK_TABLE = 'Tbl_200_Stoklar'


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


def _text(value):
    return str(value or '').strip()


def _number(value, default=0):
    try:
        parsed = float(str(value or '0').replace(',', '.'))
        return parsed if parsed >= 0 else default
    except (TypeError, ValueError):
        return default


def get_siparis_list(siparis_tipi=None):
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        query = f"""
            SELECT s.SiparisID AS id, s.SiparisNo AS siparis_no,
                   s.SiparisTipi AS tip_kodu,
                   CASE s.SiparisTipi WHEN 'ALINAN' THEN 'Alınan Sipariş'
                                     WHEN 'VERILEN' THEN 'Verilen Sipariş'
                                     ELSE s.SiparisTipi END AS tip,
                   COALESCE(NULLIF(c.firmaAdi, ''),
                            NULLIF(TRIM(CONCAT_WS(' ', c.ad, c.soyad)), ''),
                            c.cariKod) AS karsi_taraf,
                   COALESCE(NULLIF(c.firmaAdi, ''),
                            NULLIF(TRIM(CONCAT_WS(' ', c.ad, c.soyad)), ''),
                            c.cariKod) AS musteri,
                   s.BelgeTarihi AS tarih, s.TeslimTarihi AS teslim_tarihi,
                   s.ToplamTutar AS toplam, s.Durum AS durum,
                   s.ParaBirimi AS para_birimi, s.Aciklama AS aciklama
            FROM {ORDER_TABLE} s
            JOIN Tbl_100_Cari c ON c.cariID=s.KarsiCariID
        """
        params = []
        if siparis_tipi:
            query += ' WHERE s.SiparisTipi=%s'
            params.append(siparis_tipi)
        query += ' ORDER BY s.BelgeTarihi DESC, s.SiparisID DESC'
        cursor.execute(query, tuple(params))
        return cursor.fetchall()
    except Exception as exc:
        print(f'Sipariş listesi alınamadı: {exc}')
        return []
    finally:
        _close(cursor, conn)


def get_siparis_detay(siparis_id):
    conn = get_db_connection()
    if not conn:
        return None
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            f"""
            SELECT s.*, c.cariKod,
                   COALESCE(NULLIF(c.firmaAdi, ''),
                            NULLIF(TRIM(CONCAT_WS(' ', c.ad, c.soyad)), ''),
                            c.cariKod) AS KarsiTarafAdi,
                   CASE s.SiparisTipi WHEN 'ALINAN' THEN 'Alınan Sipariş'
                                     WHEN 'VERILEN' THEN 'Verilen Sipariş'
                                     ELSE s.SiparisTipi END AS TipAdi
            FROM {ORDER_TABLE} s
            JOIN Tbl_100_Cari c ON c.cariID=s.KarsiCariID
            WHERE s.SiparisID=%s LIMIT 1
            """,
            (siparis_id,),
        )
        header = cursor.fetchone()
        if not header:
            return None
        cursor.execute(
            f"""
            SELECT sl.*, m.ModelKodu, m.ModelAdi, sku.SKU_Kodu AS SKU,
                   bg.BedenGrupKodu, b.BedenKodu,
                   mr.ModelRenkKodu, r.RenkAdi,
                   st.StokKodu, st.StokAdi,
                   COALESCE(NULLIF(tc.firmaAdi, ''),
                            NULLIF(TRIM(CONCAT_WS(' ', tc.ad, tc.soyad)), ''),
                            tc.cariKod) AS TedarikciAdi
            FROM {ORDER_LINE_TABLE} sl
            LEFT JOIN {MODEL_TABLE} m ON m.ModelID=sl.ModelID
            LEFT JOIN {SKU_TABLE} sku ON sku.SKU_ID=sl.SKU_ID
            LEFT JOIN {MODEL_SIZE_TABLE} mrb ON mrb.ModelRenkBedenID=sku.ModelRenkBedenID
            LEFT JOIN {MODEL_COLOR_TABLE} mr ON mr.ModelRenkID=mrb.ModelRenkID
            LEFT JOIN {COLOR_TABLE} r ON r.RenkID=mr.RenkID
            LEFT JOIN {SIZE_TABLE} b ON b.BedenID=mrb.BedenID
            LEFT JOIN {SIZE_GROUP_TABLE} bg ON bg.BedenGrupID=b.BedenGrupID
            LEFT JOIN {STOCK_TABLE} st ON st.StokID=sl.StokID
            LEFT JOIN Tbl_100_Cari tc ON tc.cariID=sl.TedarikciCariID
            WHERE sl.SiparisID=%s
            ORDER BY sl.SatirNo
            """,
            (siparis_id,),
        )
        return {'header': header, 'lines': cursor.fetchall()}
    except Exception as exc:
        print(f'Sipariş detayı alınamadı: {exc}')
        return None
    finally:
        _close(cursor, conn)


def get_cari_options():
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
                            cariKod) AS CariAdi
            FROM Tbl_100_Cari
            WHERE COALESCE(durum,1)=1
            ORDER BY CariAdi, cariID
            """
        )
        return cursor.fetchall()
    except Exception as exc:
        print(f'Cari seçenekleri alınamadı: {exc}')
        return []
    finally:
        _close(cursor, conn)


def get_order_model_sku_options():
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            f"""
            SELECT sku.SKU_ID AS sku_id, m.ModelID AS model_id,
                   m.ModelKodu, m.ModelAdi, mr.ModelRenkKodu, r.RenkAdi,
                   bg.BedenGrupKodu, b.BedenKodu, sku.SKU_Kodu AS SKU
            FROM {SKU_TABLE} sku
            JOIN {MODEL_SIZE_TABLE} mrb ON mrb.ModelRenkBedenID=sku.ModelRenkBedenID
            JOIN {MODEL_COLOR_TABLE} mr ON mr.ModelRenkID=mrb.ModelRenkID
            JOIN {MODEL_TABLE} m ON m.ModelID=mr.ModelID
            LEFT JOIN {COLOR_TABLE} r ON r.RenkID=mr.RenkID
            LEFT JOIN {SIZE_TABLE} b ON b.BedenID=mrb.BedenID
            LEFT JOIN {SIZE_GROUP_TABLE} bg ON bg.BedenGrupID=b.BedenGrupID
            WHERE sku.AktifMi=1 AND mr.AktifMi=1 AND m.AktifMi=1
            ORDER BY m.ModelKodu, mr.ModelRenkKodu, bg.BedenGrupKodu, b.BedenKodu
            """
        )
        return cursor.fetchall()
    except Exception as exc:
        print(f'Model/SKU seçenekleri alınamadı: {exc}')
        return []
    finally:
        _close(cursor, conn)


def get_order_stock_options():
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            f"""
            SELECT s.StokID AS stok_id, s.StokKodu, s.StokAdi,
                   s.UrunTuru AS Hammadde_Tipi, s.UrunTuru
            FROM {STOCK_TABLE} s
            WHERE COALESCE(s.AktifMi,1)=1
            ORDER BY StokKodu, StokAdi
            """
        )
        return cursor.fetchall()
    except Exception as exc:
        print(f'Stok seçenekleri alınamadı: {exc}')
        return []
    finally:
        _close(cursor, conn)


def create_siparis(siparis_tipi, cari_id, belge_tarihi=None, teslim_tarihi=None,
                   durum='TASLAK', para_birimi='TRY', aciklama=None,
                   model_id=None, sku_id=None, stok_id=None,
                   tedarikci_cari_id=None, satir_aciklama=None, miktar=0,
                   birim='ADET', birim_fiyat=0, satir_teslim_tarihi=None,
                   sku_selections=None):
    siparis_tipi = _text(siparis_tipi).upper()
    cari_id = int(cari_id or 0)
    miktar = _number(miktar)
    birim_fiyat = _number(birim_fiyat)
    raw_sku_selections = list(sku_selections or [])
    normalized_sku_selections = []
    seen_sku_ids = set()
    for selection in (sku_selections or []):
        try:
            selected_sku_id = int(selection.get('sku_id') or 0)
        except (AttributeError, TypeError, ValueError):
            selected_sku_id = 0
        selected_quantity = _number(selection.get('miktar') if isinstance(selection, dict) else 0)
        if selected_sku_id and selected_quantity > 0 and selected_sku_id not in seen_sku_ids:
            normalized_sku_selections.append({'sku_id': selected_sku_id, 'miktar': selected_quantity})
            seen_sku_ids.add(selected_sku_id)
    if siparis_tipi not in ORDER_TYPES:
        return {'success': False, 'error': 'Sipariş tipi ALINAN veya VERILEN olmalıdır.'}
    if not cari_id or (miktar <= 0 and not normalized_sku_selections):
        return {'success': False, 'error': 'Cari ve sıfırdan büyük miktar zorunludur.'}
    if siparis_tipi == 'ALINAN' and raw_sku_selections and not normalized_sku_selections:
        return {'success': False, 'error': 'En az bir geçerli beden/SKU seçilmelidir.'}
    if siparis_tipi == 'ALINAN' and not (model_id or sku_id or normalized_sku_selections):
        return {'success': False, 'error': 'Alınan sipariş satırı model veya SKU’ya bağlanmalıdır.'}
    if siparis_tipi == 'VERILEN' and not stok_id:
        return {'success': False, 'error': 'Verilen sipariş satırı hammadde stok kartına bağlanmalıdır.'}

    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute('SELECT cariID FROM Tbl_100_Cari WHERE cariID=%s AND COALESCE(durum,1)=1 LIMIT 1', (cari_id,))
        if cursor.fetchone() is None:
            conn.rollback()
            return {'success': False, 'error': 'Aktif cari bulunamadı.'}

        resolved_model_id = int(model_id or 0) or None
        resolved_sku_id = int(sku_id or 0) or None
        resolved_stok_id = int(stok_id or 0) or None
        resolved_supplier_id = int(tedarikci_cari_id or 0) or (cari_id if siparis_tipi == 'VERILEN' else None)
        if resolved_sku_id:
            cursor.execute(
                f"""
                SELECT m.ModelID
                FROM {SKU_TABLE} sku
                JOIN {MODEL_SIZE_TABLE} mrb ON mrb.ModelRenkBedenID=sku.ModelRenkBedenID
                JOIN {MODEL_COLOR_TABLE} mr ON mr.ModelRenkID=mrb.ModelRenkID
                JOIN {MODEL_TABLE} m ON m.ModelID=mr.ModelID
                WHERE sku.SKU_ID=%s AND sku.AktifMi=1 LIMIT 1
                """,
                (resolved_sku_id,),
            )
            sku_row = cursor.fetchone()
            if not sku_row:
                conn.rollback()
                return {'success': False, 'error': 'Aktif SKU bulunamadı.'}
            resolved_model_id = resolved_model_id or sku_row['ModelID']
        if siparis_tipi == 'ALINAN' and normalized_sku_selections:
            selected_model_ids = set()
            for selection in normalized_sku_selections:
                cursor.execute(
                    f"""
                    SELECT m.ModelID
                    FROM {SKU_TABLE} sku
                    JOIN {MODEL_SIZE_TABLE} mrb ON mrb.ModelRenkBedenID=sku.ModelRenkBedenID
                    JOIN {MODEL_COLOR_TABLE} mr ON mr.ModelRenkID=mrb.ModelRenkID
                    JOIN {MODEL_TABLE} m ON m.ModelID=mr.ModelID
                    WHERE sku.SKU_ID=%s AND sku.AktifMi=1 LIMIT 1
                    """,
                    (selection['sku_id'],),
                )
                selection_model = cursor.fetchone()
                if not selection_model:
                    conn.rollback()
                    return {'success': False, 'error': f"Aktif SKU bulunamadı: {selection['sku_id']}."}
                selection['model_id'] = selection_model['ModelID']
                selected_model_ids.add(selection_model['ModelID'])
            if len(selected_model_ids) > 1:
                conn.rollback()
                return {'success': False, 'error': 'Aynı siparişte farklı modellerin bedenleri birlikte seçilemez.'}
            selected_model_id = next(iter(selected_model_ids))
            if resolved_model_id and resolved_model_id != selected_model_id:
                conn.rollback()
                return {'success': False, 'error': 'Seçilen SKU’lar model seçimiyle eşleşmiyor.'}
            resolved_model_id = selected_model_id
        if resolved_supplier_id:
            cursor.execute('SELECT cariID FROM Tbl_100_Cari WHERE cariID=%s AND COALESCE(durum,1)=1 LIMIT 1', (resolved_supplier_id,))
            if cursor.fetchone() is None:
                conn.rollback()
                return {'success': False, 'error': 'Satır tedarikçisi bulunamadı.'}

        prefix = 'ALN' if siparis_tipi == 'ALINAN' else 'VRL'
        order_no = f"{prefix}-{datetime.utcnow():%Y%m%d%H%M%S}-{secrets.token_hex(2).upper()}"
        line_items = normalized_sku_selections if siparis_tipi == 'ALINAN' and normalized_sku_selections else [
            {'sku_id': resolved_sku_id if siparis_tipi == 'ALINAN' else None,
             'model_id': resolved_model_id if siparis_tipi == 'ALINAN' else None,
             'miktar': miktar}
        ]
        total = sum(item['miktar'] * birim_fiyat for item in line_items)
        cursor.execute(
            f"""
            INSERT INTO {ORDER_TABLE}
                (SiparisNo, SiparisTipi, KarsiCariID, BelgeTarihi,
                 TeslimTarihi, Durum, ParaBirimi, ToplamTutar, Aciklama)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """,
            (order_no, siparis_tipi, cari_id, belge_tarihi or date.today(),
             teslim_tarihi or None, _text(durum) or 'TASLAK',
             _text(para_birimi) or 'TRY', total, _text(aciklama) or None),
        )
        order_id = cursor.lastrowid
        line_sql = f"""
            INSERT INTO {ORDER_LINE_TABLE}
                (SiparisID, SatirNo, ModelID, SKU_ID, StokID,
                 TedarikciCariID, SatirAciklama, Miktar, Birim, BirimFiyat,
                 ParaBirimi, TeslimTarihi)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """
        for line_no, item in enumerate(line_items, start=1):
            cursor.execute(
                line_sql,
                (order_id, line_no,
                 item.get('model_id') if siparis_tipi == 'ALINAN' else None,
                 item.get('sku_id') if siparis_tipi == 'ALINAN' else None,
                 resolved_stok_id if siparis_tipi == 'VERILEN' else None,
                 resolved_supplier_id,
                 _text(satir_aciklama) or ('Model/SKU' if siparis_tipi == 'ALINAN' else 'Hammadde'),
                 item['miktar'], _text(birim) or 'ADET', birim_fiyat,
                 _text(para_birimi) or 'TRY', satir_teslim_tarihi or teslim_tarihi or None),
            )
        conn.commit()
        return {'success': True, 'id': order_id, 'siparis_no': order_no, 'satir_sayisi': len(line_items)}
    except Exception as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close(cursor, conn)
