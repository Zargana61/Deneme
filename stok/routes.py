from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from shared.helpers import requires_permission
from services.permission_service import has_permission
from flask import session
from stok.services import (
    add_stok_varyant,
    create_stok_kart,
    get_all_stok_kartlari,
    get_helper_data,
    get_stok_karti,
    get_stok_varyantlari,
    toggle_stok_status,
    update_stok_kart,
    add_stok_tedarikci,
    get_stok_tedarikcileri,
    get_supplier_options,
    # helpers
    get_all_modeller,
    get_model_renkleri,
    get_model_renk_bedenleri,
    # new helpers
    get_beden_gruplari,
    get_bedenler_by_group,
    get_helper_renkler,
)


stok_bp = Blueprint("stok", __name__, template_folder="templates")
# USER tek başına stok modülüne erişim vermez; erişim kullanıcı-modül
# satırı veya atanmış rol matrisi üzerinden değerlendirilir.
# requires_permission() değerleri normalleştirir.
STOK_ROLES = ("SA", "ADMIN", "stok", "stok_kartlar", "stok_yonetici", "stok_yoneticisi")
STOK_KART_TIPLERI = {
    "1": "Düz stok",
    "2": "Model + Renk",
    "3": "Model + Renk + Beden",
    "4": "Model + Renk + Beden + Kavala",
}


def _with_stock_metadata(data):
    data = dict(data or {})
    urun_turu = (data.get("urun_turu") or "").strip()
    stok_tipo = (data.get("stok_kart_tipi") or data.get("stok_tipi") or "").strip()
    beden_grup_id = data.get("beden_grup_id")
    aciklama = (data.get("aciklama") or "").strip()

    if stok_tipo:
        label = STOK_KART_TIPLERI.get(str(stok_tipo), f"Tip {stok_tipo}")
        if urun_turu and label.lower() not in urun_turu.lower():
            urun_turu = f"{urun_turu} / {label}"
        elif not urun_turu:
            urun_turu = label

    if beden_grup_id:
        beden_grup_label = f"Beden grubu: {beden_grup_id}"
        if aciklama and beden_grup_label.lower() not in aciklama.lower():
            aciklama = f"{aciklama}\n{beden_grup_label}"
        elif not aciklama:
            aciklama = beden_grup_label

    if stok_tipo:
        tip_label = STOK_KART_TIPLERI.get(str(stok_tipo), f"Tip {stok_tipo}")
        if aciklama and f"Stok kart tipi:" not in aciklama:
            aciklama = f"{aciklama}\nStok kart tipi: {tip_label}"
        elif not aciklama:
            aciklama = f"Stok kart tipi: {tip_label}"

    data["urun_turu"] = urun_turu
    data["aciklama"] = aciklama
    return data


def _stock_payload(data):
    data = _with_stock_metadata(data)
    return {
        "stok_kodu": data.get("stok_kodu"),
        "stok_adi": data.get("stok_adi"),
        "urun_turu": data.get("urun_turu"),
        "aciklama": data.get("aciklama"),
        "stok_tip_id": data.get("stok_tip_id"),
        "stok_grup_id": data.get("stok_grup_id"),
        "olcu_birim_id": data.get("olcu_birim_id"),
        "kdv_id": data.get("kdv_id"),
        "min_miktar": data.get("min_miktar"),
        "max_miktar": data.get("max_miktar"),
        "perakende_iskonto": data.get("perakende_iskonto"),
        "toptan_iskonto": data.get("toptan_iskonto"),
        "fiyatlandirma_kodu": data.get("fiyatlandirma_kodu"),
    }


@stok_bp.route("/")
@requires_permission('STOK', 'GORUNTULE', STOK_ROLES)
def index():
    stoklar = get_all_stok_kartlari()
    user_id = session.get('user_id') or session.get('User_Id')
    roles = (session.get('kullanici_adi'), session.get('YetkiKodu'))
    ui_permissions = {
        'can_add': has_permission(user_id, 'STOK', 'EKLE', roles),
        'can_update': has_permission(user_id, 'STOK', 'GUNCELLE', roles),
        'can_delete': has_permission(user_id, 'STOK', 'SIL', roles),
    }
    stats = {
        "total": len(stoklar),
        "active": sum(1 for stok in stoklar if int(stok.get("Aktifmi", 1) or 0) == 1),
        "variants": sum(int(stok.get("VaryantSayisi", 0) or 0) for stok in stoklar),
        "color_tracked": sum(1 for stok in stoklar if int(stok.get("RenkTakibi", 0) or 0) == 1),
        "lot_tracked": sum(1 for stok in stoklar if int(stok.get("LotTakibi", 0) or 0) == 1),
    }
    return render_template("stok/index.html", stoklar=stoklar, stats=stats, helpers=get_helper_data(), **ui_permissions)


@stok_bp.route("/yeni", methods=["GET", "POST"])
@requires_permission('STOK', 'EKLE', STOK_ROLES)
def yeni_stok():
    if request.method == "POST":
        payload = _stock_payload(request.form)
        result = create_stok_kart(
            payload["stok_kodu"],
            payload["stok_adi"],
            payload["urun_turu"],
            payload["aciklama"],
            payload["stok_tip_id"],
            payload["stok_grup_id"],
            payload["olcu_birim_id"],
            payload["kdv_id"],
            payload["min_miktar"],
            payload["max_miktar"],
            payload["perakende_iskonto"],
            payload["toptan_iskonto"],
            payload["fiyatlandirma_kodu"],
        )
        if result.get("success"):
            flash("Stok kartı başarıyla oluşturuldu.", "success")
            return redirect(url_for("stok.detay", id=result["id"]))
        flash(f"Hata: {result.get('error', 'Stok kartı oluşturulamadı.')}", "danger")
    return render_template("stok/yeni.html", helpers=get_helper_data())


@stok_bp.route("/detay/<int:id>")
@requires_permission('STOK', 'GORUNTULE', STOK_ROLES)
def detay(id):
    stok = get_stok_karti(id)
    helpers = get_helper_data()
    # augment helpers with new textile helper tables (Tbl_210..Tbl_215) so templates can use them directly
    try:
        helpers['beden_gruplari'] = get_beden_gruplari()
        # override renkler with helper renkler if present
        helper_renkler = get_helper_renkler()
        if helper_renkler:
            helpers['renkler'] = helper_renkler
    except Exception:
        # non-fatal: keep original helpers if these calls fail
        pass
    user_id = session.get('user_id') or session.get('User_Id')
    roles = (session.get('kullanici_adi'), session.get('YetkiKodu'))
    can_add = has_permission(user_id, 'STOK', 'EKLE', roles)
    if not stok:
        flash("Stok kartı bulunamadı.", "warning")
        return render_template("stok/detay.html", stok=None, id=id, varyantlar=[], helpers=helpers, tedarikciler=[], supplier_options=[]), 404
    return render_template(
        "stok/detay.html",
        stok=stok,
        id=id,
        varyantlar=get_stok_varyantlari(id),
        helpers=helpers,
        can_add=can_add,
        tedarikciler=get_stok_tedarikcileri(id),
        supplier_options=get_supplier_options(),
    )


@stok_bp.route("/varyant_ekle/<int:id>", methods=["POST"])
@requires_permission('STOK', 'EKLE', STOK_ROLES)
def varyant_ekle(id):
    result = add_stok_varyant(
        id,
        request.form.get("renk_id"),
        request.form.get("beden_id"),
        request.form.get("kavala_id"),
        request.form.get("miktar", 0),
        request.form.get("birim_fiyat", 0),
    )
    if result.get("success"):
        flash(f"Varyant eklendi. Barkod: {result['barkod']}", "success")
    else:
        flash(f"Hata: {result.get('error', 'Varyant eklenemedi.')}", "danger")
    return redirect(url_for("stok.detay", id=id))


@stok_bp.route("/api/get/<int:stok_id>", methods=["GET"])
@requires_permission('STOK', 'GORUNTULE', STOK_ROLES)
def api_get_stok(stok_id):
    stok = get_stok_karti(stok_id)
    if not stok:
        return jsonify({"success": False, "message": "Stok kartı bulunamadı."}), 404
    return jsonify({"success": True, "stok": stok})


@stok_bp.route("/api/add", methods=["POST"])
@requires_permission('STOK', 'EKLE', STOK_ROLES)
def api_add_stok():
    result = create_stok_kart(**_stock_payload(request.get_json(silent=True)))
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@stok_bp.route("/api/update", methods=["POST"])
@requires_permission('STOK', 'GUNCELLE', STOK_ROLES)
def api_update_stok():
    data = request.get_json(silent=True) or {}
    stok_id = data.get("stok_id")
    if not stok_id:
        return jsonify({"success": False, "message": "Stok kartı ID gereklidir."}), 400

    result = update_stok_kart(stok_id, **_stock_payload(data))
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@stok_bp.route("/api/toggle-status", methods=["POST"])
@requires_permission('STOK', 'SIL', STOK_ROLES)
def api_toggle_stok_status():
    data = request.get_json(silent=True) or {}
    stok_id = data.get("stok_id")
    if not stok_id:
        return jsonify({"success": False, "message": "Stok kartı ID gereklidir."}), 400

    result = toggle_stok_status(stok_id)
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@stok_bp.route("/api/variants/<int:stok_id>", methods=["GET"])
@requires_permission('STOK', 'GORUNTULE', STOK_ROLES)
def api_get_variants(stok_id):
    return jsonify({"success": True, "variants": get_stok_varyantlari(stok_id)})


# Helper API endpoints for textile workflows
@stok_bp.route("/api/helper/modeller", methods=["GET"])
@requires_permission('STOK', 'GORUNTULE', STOK_ROLES)
def api_get_modeller():
    return jsonify({"success": True, "modeller": get_all_modeller()})


@stok_bp.route("/api/helper/model-renkleri/<int:model_id>", methods=["GET"])
@requires_permission('STOK', 'GORUNTULE', STOK_ROLES)
def api_get_model_renkleri(model_id):
    return jsonify({"success": True, "model_renkleri": get_model_renkleri(model_id)})


@stok_bp.route("/api/helper/model-renk-bedenleri/<int:model_renk_id>", methods=["GET"])
@requires_permission('STOK', 'GORUNTULE', STOK_ROLES)
def api_get_model_renk_bedenleri(model_renk_id):
    return jsonify({"success": True, "model_renk_bedenleri": get_model_renk_bedenleri(model_renk_id)})


# New helper endpoints for created helper tables
@stok_bp.route("/api/helper/beden-gruplari", methods=["GET"])
@requires_permission('STOK', 'GORUNTULE', STOK_ROLES)
def api_get_beden_gruplari():
    return jsonify({"success": True, "beden_gruplari": get_beden_gruplari()})


@stok_bp.route("/api/helper/bedenler/<int:beden_grup_id>", methods=["GET"])
@requires_permission('STOK', 'GORUNTULE', STOK_ROLES)
def api_get_bedenler(beden_grup_id):
    return jsonify({"success": True, "bedenler": get_bedenler_by_group(beden_grup_id)})


@stok_bp.route("/api/helper/renkler", methods=["GET"])
@requires_permission('STOK', 'GORUNTULE', STOK_ROLES)
def api_get_helper_renkler():
    return jsonify({"success": True, "renkler": get_helper_renkler()})


@stok_bp.route("/tedarikci_ekle/<int:id>", methods=["POST"])
@requires_permission('STOK', 'EKLE', STOK_ROLES)
def tedarikci_ekle(id):
    result = add_stok_tedarikci(
        id,
        request.form.get("cari_id"),
        request.form.get("tedarikci_stok_kodu"),
        request.form.get("tedarikci_urun_adi"),
        request.form.get("oncelik"),
        request.form.get("satin_alma_birimi"),
        request.form.get("minimum_siparis"),
        request.form.get("top_olcusu"),
        request.form.get("ortalama_termin_gun"),
        request.form.get("birim_fiyat"),
        request.form.get("para_birimi"),
        request.form.get("fiyat_baslangic"),
        request.form.get("fiyat_bitis"),
        request.form.get("kalite_sertifika"),
        request.form.get("notlar"),
    )
    if result.get("success"):
        flash("Stok–tedarikçi ilişkisi kaydedildi.", "success")
    else:
        flash(f"Hata: {result.get('error', 'Tedarikçi ilişkisi kaydedilemedi.')}", "danger")
    return redirect(url_for("stok.detay", id=id))


@stok_bp.route("/api/variants/add", methods=["POST"])
@requires_permission('STOK', 'EKLE', STOK_ROLES)
def api_add_variant():
    data = request.get_json(silent=True) or {}
    result = add_stok_varyant(
        data.get("stok_id"),
        data.get("renk_id"),
        data.get("beden_id"),
        data.get("kavala_id"),
        data.get("miktar", 0),
        data.get("birim_fiyat", 0),
    )
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@stok_bp.route('/api/variants/bulk_add', methods=['POST'])
@requires_permission('STOK', 'EKLE', STOK_ROLES)
def api_bulk_add_variants():
    payload = request.get_json(silent=True) or {}
    stok_id = payload.get('stok_id')
    rows = payload.get('rows') or []
    created = []
    errors = []
    for row in rows:
        res = add_stok_varyant(stok_id, row.get('renk_id'), row.get('beden_id'), row.get('kavala_id'), row.get('miktar',0), row.get('birim_fiyat',0))
        if res.get('success'):
            created.append(res)
        else:
            errors.append(res.get('error'))
    status = 201 if created and not errors else (207 if created and errors else 400)
    return jsonify({'success': bool(created), 'created': created, 'errors': errors}), status


@stok_bp.route('/api/kavala/add', methods=['POST'])
@requires_permission('STOK', 'EKLE', STOK_ROLES)
def api_add_kavala():
    data = request.get_json(silent=True) or {}
    stok_id = data.get('stok_id')
    ratio_name = data.get('ratio_name')
    carton_barcode = data.get('carton_barcode')
    total_qty = data.get('total_qty')
    items = data.get('items') or []
    result = create_kavala_ratio(stok_id, ratio_name, carton_barcode, total_qty, items)
    status = 201 if result.get('success') else 400
    return jsonify({'success': bool(result.get('success')), **result}), status
