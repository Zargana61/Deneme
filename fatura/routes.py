from flask import flash, jsonify, redirect, render_template, request, url_for, session

from . import fatura_bp
from cari.services import (
    build_cari_belge_snapshot,
    get_all_cari_kartlari,
    get_cari_addresses,
    save_cari_belge_snapshot,
)
from shared.helpers import requires_permission
from services.permission_service import has_permission


INVOICE_SEED = [
    {
        'id': 1,
        'fatura_no': 'FAT-2026-001',
        'tip': 'Alış',
        'cari': 'Açık İnşaat',
        'tarih': '2026-08-01',
        'toplam': 24500.00,
        'durum': 'Ödendi',
    },
    {
        'id': 2,
        'fatura_no': 'FAT-2026-010',
        'tip': 'Satış',
        'cari': 'Kaya Lojistik',
        'tarih': '2026-08-04',
        'toplam': 18600.00,
        'durum': 'Beklemede',
    },
    {
        'id': 3,
        'fatura_no': 'FAT-2026-015',
        'tip': 'Alınan Hizmet',
        'cari': 'Teknik Destek Ltd.',
        'tarih': '2026-08-06',
        'toplam': 6400.00,
        'durum': 'Kısmen Ödendi',
    },
    {
        'id': 4,
        'fatura_no': 'FAT-2026-022',
        'tip': 'Verilen Hizmet',
        'cari': 'Merkez A.Ş.',
        'tarih': '2026-08-10',
        'toplam': 9800.00,
        'durum': 'Ödendi',
    },
]


def _get_faturalar(tip=None):
    if tip:
        return [item for item in INVOICE_SEED if item['tip'] == tip]
    return INVOICE_SEED


def _get_fatura_detay(fatura_id):
    for item in INVOICE_SEED:
        if item['id'] == fatura_id:
            return item
    return None


def _can_fatura_action(action):
    roles = (session.get('kullanici_adi'), session.get('YetkiKodu'))
    return has_permission(session.get('user_id') or session.get('User_Id'), 'FATURA', action, roles)


@fatura_bp.route('/')
@requires_permission('FATURA', 'GORUNTULE')
def index():
    return render_template('fatura/index.html', faturalar=_get_faturalar(), can_add=_can_fatura_action('EKLE'))


def _cari_display_name(cari):
    company = (cari.get('firmaAdi') or '').strip()
    person = ' '.join(filter(None, [(cari.get('ad') or '').strip(), (cari.get('soyad') or '').strip()]))
    return company or person or cari.get('cariKod') or f"Cari #{cari.get('cariID')}"


def _get_cari_for_invoice(cari_id, cariler):
    try:
        cari_id = int(cari_id)
    except (TypeError, ValueError):
        return None
    return next((cari for cari in cariler if int(cari.get('cariID') or 0) == cari_id), None)


def _get_billing_address(cari_id, address_id=None):
    result = get_cari_addresses(cari_id)
    if not result.get('success'):
        return None, result.get('error')
    addresses = [item for item in result.get('addresses', []) if item.get('adresTipAdi') == 'Fatura Adresi']
    if address_id:
        try:
            wanted = int(address_id)
            selected = next((item for item in addresses if int(item.get('adresID') or 0) == wanted), None)
        except (TypeError, ValueError):
            selected = None
        if selected:
            return selected, None
    return next((item for item in addresses if int(item.get('varsayilanMi') or 0) == 1), None) or (addresses[0] if addresses else None), None


@fatura_bp.route('/api/cari/<int:cari_id>/fatura-adresleri')
@requires_permission('FATURA', 'GORUNTULE')
def cari_fatura_adresleri(cari_id):
    result = get_cari_addresses(cari_id)
    if not result.get('success'):
        return jsonify({'success': False, 'error': result.get('error')}), 400
    addresses = [item for item in result.get('addresses', []) if item.get('adresTipAdi') == 'Fatura Adresi']
    return jsonify({'success': True, 'addresses': addresses})


@fatura_bp.route('/yeni', methods=['GET', 'POST'])
@requires_permission('FATURA', 'EKLE')
def yeni():
    cariler = get_all_cari_kartlari()
    if request.method == 'POST':
        cari_id = request.form.get('cari_id')
        cari = _get_cari_for_invoice(cari_id, cariler)
        if not cari:
            flash('Fatura için geçerli bir cari seçmelisiniz.', 'danger')
            return render_template('fatura/yeni.html', cariler=cariler, selected_cari_id=cari_id)
        if int(cari.get('durum') or 0) != 1:
            flash('Pasif cari ile yeni fatura oluşturulamaz. Geçmiş faturalar görüntülenebilir.', 'danger')
            return render_template('fatura/yeni.html', cariler=cariler, selected_cari_id=cari_id)
        address, address_error = _get_billing_address(cari_id, request.form.get('adresID'))
        if address_error:
            flash(address_error, 'danger')
            return render_template('fatura/yeni.html', cariler=cariler, selected_cari_id=cari_id)
        if not address:
            flash('Seçilen cari için Fatura Adresi bulunamadı. Önce cari karttan Fatura Adresi kaydedin.', 'danger')
            return render_template('fatura/yeni.html', cariler=cariler, selected_cari_id=cari_id)
        try:
            total = float(request.form.get('toplam', 0) or 0)
        except (TypeError, ValueError):
            total = 0.0
        invoice_id = len(INVOICE_SEED) + 1
        snapshot_data = build_cari_belge_snapshot(
            cari_id,
            belge_tipi='FATURA',
            belge_id=invoice_id,
            belge_no=request.form.get('fatura_no') or f"FAT-2026-{invoice_id:03d}",
            belge_tarihi=request.form.get('tarih') or '2026-08-16',
            address_id=address.get('adresID'),
        )
        snapshot_result = save_cari_belge_snapshot(snapshot_data)
        if not snapshot_result.get('success'):
            flash(f"Cari belge snapshot kaydedilemedi: {snapshot_result.get('error', 'Bilinmeyen hata')}", 'danger')
            return render_template('fatura/yeni.html', cariler=cariler, selected_cari_id=cari_id)
        yeni_fatura = {
            'id': invoice_id,
            'fatura_no': request.form.get('fatura_no') or f"FAT-2026-{len(INVOICE_SEED) + 1:03d}",
            'tip': request.form.get('tip', 'Satış'),
            'cariID': int(cari['cariID']),
            'cari': _cari_display_name(cari),
            'adresID': address.get('adresID'),
            'fatura_adresi': address,
            'cari_snapshot': snapshot_result.get('snapshot', {}),
            'tarih': request.form.get('tarih') or '2026-08-16',
            'toplam': total,
            'durum': request.form.get('durum', 'Beklemede'),
        }
        INVOICE_SEED.insert(0, yeni_fatura)
        flash('Fatura başarıyla oluşturuldu ve cari Fatura Adresi kullanıldı.', 'success')
        return redirect(url_for('fatura.detay', fatura_id=yeni_fatura['id']))

    return render_template('fatura/yeni.html', cariler=cariler, selected_cari_id=request.args.get('cari_id'))


@fatura_bp.route('/detay/<int:fatura_id>')
@requires_permission('FATURA', 'GORUNTULE')
def detay(fatura_id):
    fatura = _get_fatura_detay(fatura_id)
    return render_template('fatura/detay.html', fatura=fatura)


@fatura_bp.route('/alis')
@requires_permission('FATURA', 'GORUNTULE')
def alis():
    return render_template('fatura/alis.html', faturalar=_get_faturalar('Alış'), can_add=_can_fatura_action('EKLE'))


@fatura_bp.route('/satis')
@requires_permission('FATURA', 'GORUNTULE')
def satis():
    return render_template('fatura/satis.html', faturalar=_get_faturalar('Satış'), can_add=_can_fatura_action('EKLE'))


@fatura_bp.route('/alinan-hizmet')
@requires_permission('FATURA', 'GORUNTULE')
def alinan_hizmet():
    return render_template('fatura/alinan_hizmet.html', faturalar=_get_faturalar('Alınan Hizmet'), can_add=_can_fatura_action('EKLE'))


@fatura_bp.route('/verilen-hizmet')
@requires_permission('FATURA', 'GORUNTULE')
def verilen_hizmet():
    return render_template('fatura/verilen_hizmet.html', faturalar=_get_faturalar('Verilen Hizmet'), can_add=_can_fatura_action('EKLE'))
