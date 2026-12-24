from database import get_db_connection


MODEL_TABLE = 'Tbl_203_Modeller'
MODEL_COLOR_TABLE = 'Tbl_203_ModelRenkleri'
MODEL_SIZE_TABLE = 'Tbl_203_ModelRenkBedenleri'
SKU_TABLE = 'Tbl_204_SKU'
BARCODE_TABLE = 'Tbl_204_Barkodlar'
COLOR_TABLE = 'Tbl_202_Renkler'
SIZE_TABLE = 'Tbl_202_Bedenler'
SIZE_GROUP_TABLE = 'Tbl_202_BedenGruplari'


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


def get_model_list():
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            f"""
            SELECT m.*, COALESCE(r.RenkSayisi,0) AS RenkSayisi,
                   COALESCE(s.SKUSayisi,0) AS SKUSayisi
            FROM {MODEL_TABLE} m
            LEFT JOIN (
                SELECT ModelID, COUNT(*) AS RenkSayisi
                FROM {MODEL_COLOR_TABLE}
                WHERE AktifMi=1 GROUP BY ModelID
            ) r ON r.ModelID=m.ModelID
            LEFT JOIN (
                SELECT mr.ModelID, COUNT(*) AS SKUSayisi
                FROM {SKU_TABLE} sku
                JOIN {MODEL_SIZE_TABLE} mrb ON mrb.ModelRenkBedenID=sku.ModelRenkBedenID
                JOIN {MODEL_COLOR_TABLE} mr ON mr.ModelRenkID=mrb.ModelRenkID
                WHERE sku.AktifMi=1 GROUP BY mr.ModelID
            ) s ON s.ModelID=m.ModelID
            ORDER BY m.OlusturmaTarihi DESC, m.ModelID DESC
            """
        )
        return cursor.fetchall()
    except Exception as exc:
        print(f'Model listesi alınamadı: {exc}')
        return []
    finally:
        _close(cursor, conn)


def create_model(model_kodu, model_adi, marka=None, sezon=None, koleksiyon=None,
                 cinsiyet=None, urun_sinifi=None, uretim_tipi=None,
                 teknik_dosya_adi=None, teknik_dosya_versiyonu=None,
                 standart_beden=None, durum='TASLAK', aciklama=None):
    model_kodu = _text(model_kodu)
    model_adi = _text(model_adi)
    if not model_kodu or not model_adi:
        return {'success': False, 'error': 'Model kodu ve model adı zorunludur.'}
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            INSERT INTO {MODEL_TABLE}
                (ModelKodu, ModelAdi, Marka, Sezon, Koleksiyon, Cinsiyet,
                 UrunSinifi, UretimTipi, TeknikDosyaAdi, TeknikDosyaVersiyonu,
                 StandartBeden, Durum, Aciklama, AktifMi)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1)
            """,
            (model_kodu, model_adi, _text(marka) or None, _text(sezon) or None,
             _text(koleksiyon) or None, _text(cinsiyet) or None,
             _text(urun_sinifi) or None, _text(uretim_tipi) or None,
             _text(teknik_dosya_adi) or None, _text(teknik_dosya_versiyonu) or None,
             _text(standart_beden) or None, _text(durum) or 'TASLAK',
             _text(aciklama) or None),
        )
        conn.commit()
        return {'success': True, 'id': cursor.lastrowid}
    except Exception as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close(cursor, conn)


def get_model_detail(model_id):
    conn = get_db_connection()
    if not conn:
        return None
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(f'SELECT * FROM {MODEL_TABLE} WHERE ModelID=%s LIMIT 1', (model_id,))
        model = cursor.fetchone()
        if not model:
            return None
        cursor.execute(
            f"""
            SELECT mr.*, r.RenkAdi
            FROM {MODEL_COLOR_TABLE} mr
            LEFT JOIN {COLOR_TABLE} r ON r.RenkID=mr.RenkID
            WHERE mr.ModelID=%s AND mr.AktifMi=1
            ORDER BY mr.ModelRenkID
            """,
            (model_id,),
        )
        colors = cursor.fetchall()
        cursor.execute(
            f"""
            SELECT sku.*, sku.SKU_Kodu AS SKU, mrb.ModelRenkID, mr.ModelRenkKodu, mr.RenkID, r.RenkAdi,
                   b.BedenKodu, bg.BedenGrupKodu,
                   bc.Barkod
            FROM {SKU_TABLE} sku
            JOIN {MODEL_SIZE_TABLE} mrb ON mrb.ModelRenkBedenID=sku.ModelRenkBedenID
            JOIN {MODEL_COLOR_TABLE} mr ON mr.ModelRenkID=mrb.ModelRenkID
            LEFT JOIN {COLOR_TABLE} r ON r.RenkID=mr.RenkID
            LEFT JOIN {SIZE_TABLE} b ON b.BedenID=mrb.BedenID
            LEFT JOIN {SIZE_GROUP_TABLE} bg ON bg.BedenGrupID=b.BedenGrupID
            LEFT JOIN (
                SELECT SKU_ID, MAX(Barkod) AS Barkod
                FROM {BARCODE_TABLE}
                WHERE AktifMi=1 GROUP BY SKU_ID
            ) bc ON bc.SKU_ID=sku.SKU_ID
            WHERE mr.ModelID=%s AND sku.AktifMi=1
            ORDER BY mr.ModelRenkKodu, bg.BedenGrupKodu, b.BedenKodu
            """,
            (model_id,),
        )
        skus = cursor.fetchall()
        return {'model': model, 'colors': colors, 'skus': skus}
    except Exception as exc:
        print(f'Model detayı alınamadı: {exc}')
        return None
    finally:
        _close(cursor, conn)


def add_model_color(model_id, renk_id=None, model_renk_kodu=None, renk_tipi=None,
                    ton_grubu=None, desen=None, zemin_rengi=None, recete_istisnasi=None):
    model_id = int(model_id or 0)
    model_renk_kodu = _text(model_renk_kodu)
    if not model_id or not model_renk_kodu:
        return {'success': False, 'error': 'Model ve model renk kodu zorunludur.'}
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"""
            INSERT INTO {MODEL_COLOR_TABLE}
                (ModelID, RenkID, ModelRenkKodu, Sezon, RenkTipi, TonGrubu,
                 Desen, ZeminRengi, ReceteIstisnasi, AktifMi)
            SELECT %s, %s, %s, m.Sezon, %s, %s, %s, %s, %s, 1
            FROM {MODEL_TABLE} m
            WHERE m.ModelID=%s
            """,
            (model_id, int(renk_id) if renk_id else None, model_renk_kodu,
             _text(renk_tipi) or None, _text(ton_grubu) or None,
             _text(desen) or None, _text(zemin_rengi) or None,
             _text(recete_istisnasi) or None, model_id),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return {'success': False, 'error': 'Model bulunamadı.'}
        conn.commit()
        return {'success': True, 'id': cursor.lastrowid}
    except Exception as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close(cursor, conn)


def get_color_options():
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(f'SELECT RenkID, RenkKodu, RenkAdi FROM {COLOR_TABLE} WHERE COALESCE(AktifMi,1)=1 ORDER BY RenkAdi')
        return cursor.fetchall()
    except Exception:
        return []
    finally:
        _close(cursor, conn)


def add_model_sku(model_id, model_renk_id, beden_kodu, beden_grubu_kodu='GENEL',
                  sku=None):
    model_id = int(model_id or 0)
    model_renk_id = int(model_renk_id or 0)
    beden_kodu = _text(beden_kodu)
    beden_grubu_kodu = _text(beden_grubu_kodu) or 'GENEL'
    if not model_id or not model_renk_id or not beden_kodu:
        return {'success': False, 'error': 'Model, model renk ve beden kodu zorunludur.'}
    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            f"""
            SELECT m.ModelKodu, mr.ModelRenkKodu
            FROM {MODEL_COLOR_TABLE} mr
            JOIN {MODEL_TABLE} m ON m.ModelID=mr.ModelID
            WHERE mr.ModelRenkID=%s AND mr.ModelID=%s AND mr.AktifMi=1
            LIMIT 1
            """,
            (model_renk_id, model_id),
        )
        owner = cursor.fetchone()
        if not owner:
            conn.rollback()
            return {'success': False, 'error': 'Model rengi bu modele bağlı değil.'}

        cursor.execute(
            f"""
            SELECT mrb.ModelRenkBedenID
            FROM {MODEL_SIZE_TABLE} mrb
            JOIN {SIZE_TABLE} b ON b.BedenID=mrb.BedenID
            JOIN {SIZE_GROUP_TABLE} bg ON bg.BedenGrupID=b.BedenGrupID
            WHERE mrb.ModelRenkID=%s AND b.BedenKodu=%s
              AND bg.BedenGrupKodu=%s AND mrb.AktifMi=1
            LIMIT 1
            """,
            (model_renk_id, beden_kodu, beden_grubu_kodu),
        )
        relation = cursor.fetchone()
        if relation:
            model_renk_beden_id = relation['ModelRenkBedenID']
        else:
            cursor.execute(
                f"""
                SELECT b.BedenID
                FROM {SIZE_TABLE} b
                JOIN {SIZE_GROUP_TABLE} bg ON bg.BedenGrupID=b.BedenGrupID
                WHERE b.BedenKodu=%s AND bg.BedenGrupKodu=%s AND b.AktifMi=1
                LIMIT 1
                """,
                (beden_kodu, beden_grubu_kodu),
            )
            body = cursor.fetchone()
            if not body:
                conn.rollback()
                return {'success': False, 'error': 'Beden kodu ve beden grubu mevcut tanımlarda bulunamadı.'}
            cursor.execute(
                f"""
                INSERT INTO {MODEL_SIZE_TABLE}
                    (ModelRenkID, BedenID, AktifMi)
                VALUES (%s,%s,1)
                """,
                (model_renk_id, body['BedenID']),
            )
            model_renk_beden_id = cursor.lastrowid

        immutable_sku = _text(sku) or f"{owner['ModelKodu']}-{owner['ModelRenkKodu']}-{beden_kodu}"
        cursor.execute(
            f"""
            INSERT INTO {SKU_TABLE}
                (ModelRenkBedenID, SKU_Kodu, SatisaAcikMi, UretilebilirMi, AktifMi)
            VALUES (%s,%s,1,1,1)
            """,
            (model_renk_beden_id, immutable_sku),
        )
        sku_id = cursor.lastrowid
        cursor.execute(
            f"""
            INSERT INTO {BARCODE_TABLE}
                (SKU_ID, BarkodTipi, Barkod, AktifMi)
            VALUES (%s,'SKU',%s,1)
            """,
            (sku_id, immutable_sku),
        )
        conn.commit()
        return {'success': True, 'id': sku_id, 'sku': immutable_sku}
    except Exception as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close(cursor, conn)


def add_model_sku_matrix(model_id, matrix_pairs, beden_grubu_kodu, beden_kodlari=None):
    """İşaretlenen renk–beden hücreleri için idempotent SKU matrisi oluşturur.

    Beden kodları Tbl_202_Bedenler + Tbl_202_BedenGruplari üzerinden doğrulanır
    (BG-STD: XS..XL). Bu skalada bulunmayan kodlar (ör. 2XL/3XL) reddedilir.
    """
    try:
        model_id = int(model_id or 0)
    except (TypeError, ValueError):
        model_id = 0

    group_code = _text(beden_grubu_kodu)
    selected_pairs = []
    if beden_kodlari is not None:
        # Eski çağrı biçimi: renk listesi x beden listesi.
        legacy_colors = matrix_pairs or []
        legacy_sizes = beden_kodlari or []
        for color_id in legacy_colors:
            for size_code in legacy_sizes:
                selected_pairs.append(f'{color_id}::{size_code}')
    else:
        selected_pairs = matrix_pairs or []

    parsed_pairs = []
    seen_pairs = set()
    for raw_pair in selected_pairs:
        raw_pair = _text(raw_pair)
        if '::' not in raw_pair:
            continue
        raw_color_id, raw_size_code = raw_pair.split('::', 1)
        try:
            color_id = int(raw_color_id)
        except (TypeError, ValueError):
            continue
        size_code = _text(raw_size_code)
        pair = (color_id, size_code)
        if color_id and size_code and pair not in seen_pairs:
            parsed_pairs.append(pair)
            seen_pairs.add(pair)

    color_ids = list(dict.fromkeys(color_id for color_id, _ in parsed_pairs))
    size_codes = list(dict.fromkeys(size_code for _, size_code in parsed_pairs))
    if not model_id or not parsed_pairs or not group_code:
        return {'success': False, 'error': 'Model, en az bir renk–beden hücresi ve beden skalası zorunludur.'}

    conn = get_db_connection()
    if not conn:
        return {'success': False, 'error': 'Veritabanı bağlantısı kurulamadı.'}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            f'SELECT ModelKodu FROM {MODEL_TABLE} WHERE ModelID=%s AND AktifMi=1 LIMIT 1',
            (model_id,),
        )
        model = cursor.fetchone()
        if not model:
            conn.rollback()
            return {'success': False, 'error': 'Aktif model bulunamadı.'}

        color_placeholders = ','.join(['%s'] * len(color_ids))
        cursor.execute(
            f"""
            SELECT ModelRenkID, ModelRenkKodu
            FROM {MODEL_COLOR_TABLE}
            WHERE ModelID=%s AND AktifMi=1 AND ModelRenkID IN ({color_placeholders})
            ORDER BY ModelRenkID
            """,
            (model_id, *color_ids),
        )
        colors = cursor.fetchall()
        if len(colors) != len(color_ids):
            conn.rollback()
            return {'success': False, 'error': 'Seçilen model renklerinden biri bu modele bağlı değil.'}

        size_placeholders = ','.join(['%s'] * len(size_codes))
        cursor.execute(
            f"""
            SELECT b.BedenID, b.BedenKodu
            FROM {SIZE_TABLE} b
            JOIN {SIZE_GROUP_TABLE} bg ON bg.BedenGrupID=b.BedenGrupID
            WHERE bg.BedenGrupKodu=%s AND b.AktifMi=1
              AND bg.AktifMi=1 AND b.BedenKodu IN ({size_placeholders})
            ORDER BY b.SiraNo, b.BedenID
            """,
            (group_code, *size_codes),
        )
        sizes = cursor.fetchall()
        if len(sizes) != len(size_codes):
            found = {row['BedenKodu'] for row in sizes}
            missing = ', '.join(code for code in size_codes if code not in found)
            conn.rollback()
            return {'success': False, 'error': f'Beden skalasında bulunmayan seçim var: {missing}.'}

        colors_by_id = {row['ModelRenkID']: row for row in colors}
        sizes_by_code = {row['BedenKodu']: row for row in sizes}
        invalid_pairs = [
            f'{color_id}::{size_code}'
            for color_id, size_code in parsed_pairs
            if color_id not in colors_by_id or size_code not in sizes_by_code
        ]
        if invalid_pairs:
            conn.rollback()
            return {'success': False, 'error': f'Geçersiz renk–beden seçimi var: {", ".join(invalid_pairs)}.'}

        created = []
        skipped = []
        for color_id, size_code in parsed_pairs:
            color = colors_by_id[color_id]
            size = sizes_by_code[size_code]
            cursor.execute(
                f"""
                SELECT ModelRenkBedenID
                FROM {MODEL_SIZE_TABLE}
                WHERE ModelRenkID=%s AND BedenID=%s AND AktifMi=1
                ORDER BY ModelRenkBedenID
                LIMIT 1
                """,
                (color['ModelRenkID'], size['BedenID']),
            )
            relation = cursor.fetchone()
            if relation:
                model_renk_beden_id = relation['ModelRenkBedenID']
            else:
                cursor.execute(
                    f"""
                    INSERT INTO {MODEL_SIZE_TABLE} (ModelRenkID, BedenID, AktifMi)
                    VALUES (%s,%s,1)
                    """,
                    (color['ModelRenkID'], size['BedenID']),
                )
                model_renk_beden_id = cursor.lastrowid

            cursor.execute(
                f"""
                SELECT SKU_ID, SKU_Kodu
                FROM {SKU_TABLE}
                WHERE ModelRenkBedenID=%s
                LIMIT 1
                """,
                (model_renk_beden_id,),
            )
            existing = cursor.fetchone()
            if existing:
                skipped.append(existing['SKU_Kodu'])
                continue

            sku_code = f"{model['ModelKodu']}-{color['ModelRenkKodu']}-{size['BedenKodu']}"
            cursor.execute(
                f"SELECT SKU_ID, ModelRenkBedenID FROM {SKU_TABLE} WHERE SKU_Kodu=%s LIMIT 1",
                (sku_code,),
            )
            code_owner = cursor.fetchone()
            if code_owner and code_owner['ModelRenkBedenID'] != model_renk_beden_id:
                conn.rollback()
                return {'success': False, 'error': f'SKU kodu başka bir varyantta kullanılıyor: {sku_code}.'}

            cursor.execute(
                f"""
                INSERT INTO {SKU_TABLE}
                    (ModelRenkBedenID, SKU_Kodu, SatisaAcikMi, UretilebilirMi, AktifMi)
                VALUES (%s,%s,1,1,1)
                """,
                (model_renk_beden_id, sku_code),
            )
            sku_id = cursor.lastrowid
            cursor.execute(
                f"""
                INSERT INTO {BARCODE_TABLE} (SKU_ID, BarkodTipi, Barkod, AktifMi)
                VALUES (%s,'SKU',%s,1)
                """,
                (sku_id, sku_code),
            )
            created.append(sku_code)

        conn.commit()
        return {
            'success': True,
            'created_count': len(created),
            'skipped_count': len(skipped),
            'created': created,
            'skipped': skipped,
        }
    except Exception as exc:
        if conn:
            conn.rollback()
        return {'success': False, 'error': str(exc)}
    finally:
        _close(cursor, conn)


def get_beden_options():
    conn = get_db_connection()
    if not conn:
        return []
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            f"""
            SELECT b.*, bg.BedenGrupKodu
            FROM {SIZE_TABLE} b
            LEFT JOIN {SIZE_GROUP_TABLE} bg ON bg.BedenGrupID=b.BedenGrupID
            WHERE COALESCE(b.AktifMi,1)=1
            ORDER BY bg.BedenGrupKodu, b.SiraNo, b.BedenKodu
            """
        )
        return cursor.fetchall()
    except Exception:
        return []
    finally:
        _close(cursor, conn)
