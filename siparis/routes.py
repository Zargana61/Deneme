from flask import flash, redirect, render_template, request, session, url_for

from . import siparis_bp
from .services import (
    create_siparis,
    get_cari_options,
    get_order_model_sku_options,
    get_order_stock_options,
    get_siparis_detay,
    get_siparis_list,
)
from shared.helpers import requires_permission
from services.permission_service import has_permission


def _can_siparis_action(action):
    roles = (session.get('kullanici_adi'), session.get('YetkiKodu'))
    return has_permission(session.get('user_id') or session.get('User_Id'), 'SIPARIS', action, roles)


@siparis_bp.route('/')
@requires_permission('SIPARIS', 'GORUNTULE')
def index():
    return render_template(
        'siparis/index.html',
        siparisler=get_siparis_list(),
        can_add=_can_siparis_action('EKLE'),
    )


@siparis_bp.route('/alinan')
@requires_permission('SIPARIS', 'GORUNTULE')
def alinan():
    return render_template(
        'siparis/alinan.html',
        siparisler=get_siparis_list('ALINAN'),
        can_add=_can_siparis_action('EKLE'),
    )


@siparis_bp.route('/verilen')
@requires_permission('SIPARIS', 'GORUNTULE')
def verilen():
    return render_template(
        'siparis/verilen.html',
        siparisler=get_siparis_list('VERILEN'),
        can_add=_can_siparis_action('EKLE'),
    )


@siparis_bp.route('/detay/<int:siparis_id>')
@requires_permission('SIPARIS', 'GORUNTULE')
def detay(siparis_id):
    siparis = get_siparis_detay(siparis_id)
    if not siparis:
        flash('Sipariş bulunamadı.', 'warning')
        return redirect(url_for('siparis.index'))
    return render_template('siparis/detay.html', siparis=siparis)


@siparis_bp.route('/yeni', methods=['GET', 'POST'])
@requires_permission('SIPARIS', 'EKLE')
def yeni():
    if request.method == 'POST':
        selected_sku_ids = request.form.getlist('sku_ids')
        sku_selections = [
            {
                'sku_id': sku_id,
                'miktar': request.form.get(f'sku_qty_{sku_id}') or request.form.get('miktar'),
            }
            for sku_id in selected_sku_ids
        ]
        result = create_siparis(
            request.form.get('siparis_tipi'),
            request.form.get('cari_id'),
            request.form.get('belge_tarihi'),
            request.form.get('teslim_tarihi'),
            request.form.get('durum'),
            request.form.get('para_birimi'),
            request.form.get('aciklama'),
            request.form.get('model_id'),
            request.form.get('sku_id'),
            request.form.get('stok_id'),
            request.form.get('tedarikci_cari_id'),
            request.form.get('satir_aciklama'),
            request.form.get('miktar'),
            request.form.get('birim'),
            request.form.get('birim_fiyat'),
            request.form.get('satir_teslim_tarihi'),
            sku_selections=sku_selections or None,
        )
        if result.get('success'):
            flash(f"Sipariş kalıcı olarak kaydedildi: {result['siparis_no']}", 'success')
            return redirect(url_for('siparis.detay', siparis_id=result['id']))
        flash(f"Hata: {result.get('error', 'Sipariş kaydedilemedi.')}", 'danger')
    return render_template(
        'siparis/yeni.html',
        cari_options=get_cari_options(),
        model_sku_options=get_order_model_sku_options(),
        stok_options=get_order_stock_options(),
    )
