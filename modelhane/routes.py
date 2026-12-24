from flask import flash, redirect, render_template, request, session, url_for

from . import modelhane_bp
from shared.helpers import requires_permission
from services.permission_service import has_permission
from modelhane.services import (
    add_model_color,
    add_model_sku,
    add_model_sku_matrix,
    create_model,
    get_beden_options,
    get_color_options,
    get_model_detail,
    get_model_list,
)


@modelhane_bp.route('/')
@requires_permission('MODELHANE', 'GORUNTULE')
def index():
    return render_template(
        'modelhane/index.html',
        modeller=get_model_list(),
        renkler=get_color_options(),
        bedenler=get_beden_options(),
    )


@modelhane_bp.route('/yeni', methods=['GET', 'POST'])
@requires_permission('MODELHANE', 'EKLE')
def yeni_model():
    if request.method == 'POST':
        result = create_model(
            request.form.get('model_kodu'),
            request.form.get('model_adi'),
            request.form.get('marka'),
            request.form.get('sezon'),
            request.form.get('koleksiyon'),
            request.form.get('cinsiyet'),
            request.form.get('urun_sinifi'),
            request.form.get('uretim_tipi'),
            request.form.get('teknik_dosya_adi'),
            request.form.get('teknik_dosya_versiyonu'),
            request.form.get('standart_beden'),
            request.form.get('durum'),
            request.form.get('aciklama'),
        )
        if result.get('success'):
            flash('Model kartı oluşturuldu. Model–renk ve SKU matrisi artık ayrı yönetilebilir.', 'success')
            return redirect(url_for('modelhane.detay', model_id=result['id']))
        flash(f"Hata: {result.get('error', 'Model oluşturulamadı.')}", 'danger')
    return render_template('modelhane/yeni.html')


@modelhane_bp.route('/detay/<int:model_id>')
@requires_permission('MODELHANE', 'GORUNTULE')
def detay(model_id):
    detail = get_model_detail(model_id)
    if not detail:
        flash('Model bulunamadı.', 'warning')
        return redirect(url_for('modelhane.index'))
    user_id = session.get('user_id') or session.get('User_Id')
    roles = (session.get('kullanici_adi'), session.get('YetkiKodu'))
    can_add = has_permission(user_id, 'MODELHANE', 'EKLE', roles)
    return render_template(
        'modelhane/detay.html',
        detail=detail,
        renkler=get_color_options(),
        bedenler=get_beden_options(),
        can_add=can_add,
    )


@modelhane_bp.route('/renk_ekle/<int:model_id>', methods=['POST'])
@requires_permission('MODELHANE', 'EKLE')
def renk_ekle(model_id):
    result = add_model_color(
        model_id,
        request.form.get('renk_id'),
        request.form.get('model_renk_kodu'),
        request.form.get('renk_tipi'),
        request.form.get('ton_grubu'),
        request.form.get('desen'),
        request.form.get('zemin_rengi'),
        request.form.get('recete_istisnasi'),
    )
    if result.get('success'):
        flash('Model–renk bağlantısı kaydedildi.', 'success')
    else:
        flash(f"Hata: {result.get('error', 'Model–renk bağlantısı kaydedilemedi.')}", 'danger')
    return redirect(url_for('modelhane.detay', model_id=model_id))


@modelhane_bp.route('/sku_matrisi_ekle/<int:model_id>', methods=['POST'])
@requires_permission('MODELHANE', 'EKLE')
def sku_matrisi_ekle(model_id):
    result = add_model_sku_matrix(
        model_id,
        request.form.getlist('matrix_pairs'),
        request.form.get('beden_grubu_kodu'),
    )
    if result.get('success'):
        flash(
            f"SKU matrisi tamamlandı: {result.get('created_count', 0)} yeni, "
            f"{result.get('skipped_count', 0)} mevcut kayıt atlandı.",
            'success',
        )
    else:
        flash(f"Hata: {result.get('error', 'SKU matrisi oluşturulamadı.')}", 'danger')
    return redirect(url_for('modelhane.detay', model_id=model_id))


@modelhane_bp.route('/sku_ekle/<int:model_id>', methods=['POST'])
@requires_permission('MODELHANE', 'EKLE')
def sku_ekle(model_id):
    result = add_model_sku(
        model_id,
        request.form.get('model_renk_id'),
        request.form.get('beden_kodu'),
        request.form.get('beden_grubu_kodu'),
        request.form.get('sku'),
    )
    if result.get('success'):
        flash(f"SKU oluşturuldu: {result['sku']}", 'success')
    else:
        flash(f"Hata: {result.get('error', 'SKU oluşturulamadı.')}", 'danger')
    return redirect(url_for('modelhane.detay', model_id=model_id))
