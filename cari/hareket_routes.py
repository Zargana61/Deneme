from flask import jsonify, render_template, request, session

from . import cari_bp
from .hareket_services import (
    create_cari_hareket,
    create_cari_hareket_batch,
    get_cari_hareket_detay,
    get_cari_hareket_stats,
    movement_edit_payload,
    update_cari_hareket,
    delete_cari_hareket,
    get_cari_hareketler,
    get_hareket_form_data,
)
from shared.helpers import requires_permission
from .routes import CARI_READ_ROLES, CARI_WRITE_ROLES, _cari_ui_permissions


@cari_bp.route("/hareketler/", methods=["GET"])
@requires_permission('CARI_HAREKET', 'GORUNTULE', CARI_READ_ROLES)
def hareketler_index():
    rows = get_cari_hareketler(request.args)
    form_data = get_hareket_form_data()
    permissions = _cari_ui_permissions('CARI_HAREKET')
    return render_template(
        "cari/hareketler.html",
        rows=rows,
        stats=get_cari_hareket_stats(rows),
        form_data=form_data,
        can_write=permissions['can_add'] or permissions['can_update'] or permissions['can_delete'],
        **permissions,
        selected_filters=request.args,
    )


@cari_bp.route("/hareketler/tekli", methods=["GET"])
@requires_permission('CARI_HAREKET', 'EKLE', CARI_WRITE_ROLES)
def hareketler_tekli():
    return render_template(
        "cari/hareketler_tekli.html",
        **_cari_ui_permissions('CARI_HAREKET'),
        form_data=get_hareket_form_data(),
        selected_cari_id=request.args.get("cari_id"),
        selected_belge_tipi=request.args.get("belge_tipi", "FATURA"),
        selected_belge_alt_tipi=request.args.get("belge_alt_tipi"),
    )


@cari_bp.route("/hareketler/toplu", methods=["GET"])
@requires_permission('CARI_HAREKET', 'EKLE', CARI_WRITE_ROLES)
def hareketler_toplu():
    return render_template(
        "cari/hareketler_toplu.html",
        **_cari_ui_permissions('CARI_HAREKET'),
        form_data=get_hareket_form_data(),
        selected_cari_id=request.args.get("cari_id"),
        selected_belge_tipi=request.args.get("belge_tipi", "FATURA"),
        selected_belge_alt_tipi=request.args.get("belge_alt_tipi"),
    )


@cari_bp.route("/hareketler/duzenle/<int:hareket_id>", methods=["GET"])
@requires_permission('CARI_HAREKET', 'GUNCELLE', CARI_WRITE_ROLES)
def hareketler_duzenle(hareket_id):
    detail = get_cari_hareket_detay(hareket_id)
    if not detail:
        return redirect(url_for("cari.hareketler_index"))
    return render_template(
        "cari/hareketler_tekli.html",
        form_data=get_hareket_form_data(),
        selected_cari_id=detail.get("cariID"),
        selected_belge_tipi=detail.get("belgeTipi") or "FATURA",
        edit_movement=movement_edit_payload(detail),
    )


@cari_bp.route("/hareketler/api/save", methods=["POST"])
@requires_permission('CARI_HAREKET', 'EKLE', CARI_WRITE_ROLES)
def hareketler_save():
    data = request.get_json(silent=True) or request.form.to_dict(flat=True)
    result = create_cari_hareket(data, session.get("user_id") or session.get("User_Id"))
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/hareketler/api/save-batch", methods=["POST"])
@requires_permission('CARI_HAREKET', 'EKLE', CARI_WRITE_ROLES)
def hareketler_save_batch():
    data = request.get_json(silent=True) or {}
    result = create_cari_hareket_batch(
        data.get("rows") or data.get("hareketler") or [],
        session.get("user_id") or session.get("User_Id"),
    )
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/hareketler/api/<int:hareket_id>", methods=["GET"])
@requires_permission('CARI_HAREKET', 'GORUNTULE', CARI_READ_ROLES)
def hareketler_detail(hareket_id):
    detail = get_cari_hareket_detay(hareket_id)
    if not detail:
        return jsonify({"success": False, "error": "Cari hareket bulunamadı."}), 404
    return jsonify({"success": True, "hareket": detail})


@cari_bp.route("/hareketler/api/<int:hareket_id>/update", methods=["POST", "PUT"])
@requires_permission('CARI_HAREKET', 'GUNCELLE', CARI_WRITE_ROLES)
def hareketler_update(hareket_id):
    data = request.get_json(silent=True) or request.form.to_dict(flat=True)
    result = update_cari_hareket(
        hareket_id,
        data,
        session.get("user_id") or session.get("User_Id"),
    )
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/hareketler/api/<int:hareket_id>/delete", methods=["POST", "DELETE"])
@requires_permission('CARI_HAREKET', 'SIL', CARI_WRITE_ROLES)
def hareketler_delete(hareket_id):
    data = request.get_json(silent=True) or request.form.to_dict(flat=True)
    result = delete_cari_hareket(
        hareket_id,
        session.get("user_id") or session.get("User_Id"),
        data.get("reason") if isinstance(data, dict) else None,
    )
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status
