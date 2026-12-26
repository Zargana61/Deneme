# ==================================================
# ayarlar/routes.py
# AMAC   : Genel Ayarlar ekranı — menüdeki 8 tanım başlığının
#          (iletişim/adres/cari/ödeme tipi, ödeme şekli, döviz, ülke, personel)
#          yönetildiği sayfa ve AYARLAR yetkili tanım API'leri.
#          Tanım tablosu kuralları cari.services.LOOKUP_DEFINITIONS üzerinden gelir.
# ==================================================
from flask import jsonify, render_template, request, session

from . import ayarlar_bp
from cari.services import (
    create_lookup_row,
    delete_lookup_row,
    get_lookup_data,
    get_lookup_definitions,
    update_lookup_row,
)
from services.permission_service import has_permission
from shared.helpers import requires_permission


# Tbl_900_Menu'deki "Ayarlar" alt başlıklarıyla aynı sıradaki tanım tabloları.
GENEL_TANIMLAR = (
    ("iletisim_tipleri", "İletişim Tipleri", "Cari iletişim kayıtlarında kullanılan iletişim türleri", "fas fa-address-card"),
    ("adres_tipleri", "Adres Tipleri", "Cari adres kayıtlarında kullanılan adres türleri", "fas fa-location-dot"),
    ("cari_tipi", "Cari Tipleri", "Cari kartların müşteri / tedarikçi sınıflandırması", "fas fa-users"),
    ("odeme_tipleri", "Ödeme Tipleri", "Cari kartı ödeme tipi seçenekleri", "fas fa-credit-card"),
    ("odeme_sekilleri", "Ödeme Şekilleri", "Cari kartı ödeme şekli seçenekleri", "fas fa-money-bill-wave"),
    ("dovizler", "Döviz Tipleri", "Cari ve belge ekranlarında kullanılan döviz birimleri", "fas fa-coins"),
    ("ulkeler", "Ülke Tanımları", "Adres ve cari kartı ülke seçenekleri", "fas fa-globe"),
    ("personeller", "Personel", "Plasiyer / personel seçimlerinde kullanılan kayıtlar", "fas fa-user-tie"),
)
GENEL_TANIM_KEYS = tuple(item[0] for item in GENEL_TANIMLAR)


def _ayarlar_can(action):
    """AYARLAR modülü işlem yetkisi (admin bypass has_permission içinde)."""
    user_id = session.get('user_id') or session.get('User_Id')
    roles = (session.get('kullanici_adi'), session.get('YetkiKodu'))
    return bool(has_permission(user_id, 'AYARLAR', action, roles))


def _genel_definitions():
    definitions = get_lookup_definitions() or {}
    return {key: definitions[key] for key in GENEL_TANIM_KEYS if key in definitions}


def _api_error(message, status=400):
    return jsonify({'success': False, 'error': message}), status


@ayarlar_bp.route('/')
@requires_permission('AYARLAR', 'GORUNTULE')
def index():
    selected = (request.args.get('tanim') or '').strip()
    if selected not in GENEL_TANIM_KEYS:
        selected = GENEL_TANIM_KEYS[0]

    definitions = _genel_definitions()
    rows_by_key = {}
    for key in GENEL_TANIM_KEYS:
        result = get_lookup_data(key)
        rows_by_key[key] = result.get('rows') or []
    aktif = next(item for item in GENEL_TANIMLAR if item[0] == selected)

    return render_template(
        'ayarlar/index.html',
        genel_tanimlar=[
            {'key': key, 'title': title, 'description': description, 'icon': icon}
            for key, title, description, icon in GENEL_TANIMLAR
        ],
        tanim_sayilari={key: len(rows) for key, rows in rows_by_key.items()},
        selected_tanim=selected,
        active_tanim={
            'key': aktif[0],
            'title': aktif[1],
            'description': aktif[2],
            'icon': aktif[3],
        },
        active_definition=definitions.get(selected) or {},
        active_rows=rows_by_key.get(selected, []),
        can_add=_ayarlar_can('EKLE'),
        can_update=_ayarlar_can('GUNCELLE'),
        can_delete=_ayarlar_can('SIL'),
    )


@ayarlar_bp.route('/api/tanimlar', methods=['GET'])
@requires_permission('AYARLAR', 'GORUNTULE')
def api_tanim_definitions():
    return jsonify({'success': True, 'lookups': _genel_definitions()})


@ayarlar_bp.route('/api/tanimlar/<lookup_key>', methods=['GET'])
@requires_permission('AYARLAR', 'GORUNTULE')
def api_tanim_rows(lookup_key):
    if lookup_key not in GENEL_TANIM_KEYS:
        return _api_error('Bu tanım Ayarlar ekranından yönetilemez.', 404)
    result = get_lookup_data(lookup_key)
    status = 200 if result.get('success') else 400
    return jsonify({'success': bool(result.get('success')), **result}), status


@ayarlar_bp.route('/api/tanimlar/<lookup_key>', methods=['POST'])
@requires_permission('AYARLAR', 'EKLE')
def api_tanim_add(lookup_key):
    if lookup_key not in GENEL_TANIM_KEYS:
        return _api_error('Bu tanım Ayarlar ekranından yönetilemez.', 404)
    result = create_lookup_row(lookup_key, request.get_json(silent=True) or {})
    status = 201 if result.get('success') else 400
    return jsonify({'success': bool(result.get('success')), **result}), status


@ayarlar_bp.route('/api/tanimlar/<lookup_key>/<path:row_id>', methods=['PUT', 'POST'])
@requires_permission('AYARLAR', 'GUNCELLE')
def api_tanim_update(lookup_key, row_id):
    if lookup_key not in GENEL_TANIM_KEYS:
        return _api_error('Bu tanım Ayarlar ekranından yönetilemez.', 404)
    result = update_lookup_row(lookup_key, row_id, request.get_json(silent=True) or {})
    status = 200 if result.get('success') else 400
    return jsonify({'success': bool(result.get('success')), **result}), status


@ayarlar_bp.route('/api/tanimlar/<lookup_key>/<path:row_id>', methods=['DELETE'])
@requires_permission('AYARLAR', 'SIL')
def api_tanim_delete(lookup_key, row_id):
    if lookup_key not in GENEL_TANIM_KEYS:
        return _api_error('Bu tanım Ayarlar ekranından yönetilemez.', 404)
    result = delete_lookup_row(lookup_key, row_id)
    status = 200 if result.get('success') else 409 if result.get('related_count') else 400
    return jsonify({'success': bool(result.get('success')), **result}), status
