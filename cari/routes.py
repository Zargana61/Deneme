import io
from decimal import Decimal, InvalidOperation

from flask import flash, jsonify, redirect, render_template, request, send_file, session, url_for


from . import cari_bp
from cari.services import (
    create_cari_address,
    create_cari_communication,
    create_cari_kart,
    create_lookup_row,
    delete_cari_address,
    delete_cari_communication,
    delete_lookup_row,
    get_all_cari_kartlari,
    get_cari_addresses,
    get_cari_communications,
    get_cari_change_history,
    get_cari_detay,
    get_cari_duplicate_candidates,
    get_pending_cari_workflow,
    get_helper_data,
    get_lookup_data,
    get_lookup_definitions,
    get_lookup_definition,
    create_cari_merge_request,
    decide_cari_merge_request,
    create_cari_credit_request,
    decide_cari_credit_request,
    toggle_cari_status,
    update_cari_address,
    update_cari_communication,
    update_cari_kart,
    update_lookup_row,
)
from shared.helpers import requires_roles, requires_permission
from services.permission_service import has_permission
from maildesk.services import get_maildesk_contacts
from cari.ekstre_services import build_export, get_cari_ekstre, send_report_email
from cari.list_export_services import build_cari_list_export


# USER tek başına cari modülüne erişim vermez; erişim kullanıcı-modül
# satırı veya atanmış rol matrisi üzerinden değerlendirilir.
# requires_permission() değerleri normalleştirir ve ADMIN/SA gerçek oturum rolünü ayrıca kontrol eder.
CARI_READ_ROLES = ("SA", "ADMIN", "cari", "cari_kartlar", "cari_yonetici", "cari_yoneticisi")
CARI_WRITE_ROLES = ("SA", "ADMIN", "cari_yonetici", "cari_yoneticisi")


CARI_FIELDS = (
    "cariTipID",
    "cariKod",
    "sahisMi",
    "firmaAdi",
    "ad",
    "soyad",
    "adres",
    "il",
    "ilce",
    "pk",
    "ulkeID",
    "vergiDairesi",
    "vergiNo",
    "tckn",
    "taxNumberFormatted",
    "eFaturaMusterisiMi",
    "eFaturaEtiketi",
    "vergiMukellefiMi",
    "vergiStatusu",
    "kdvIstisnaMi",
    "kdvIstisnaKodu",
    "tevkifatMi",
    "tevkifatKodu",
    "sonDegisiklikNedeni",
    "riskLimiti",
    "vadeGunu",
    "dovizCinsi",
    "odemeTipID",
    "odemeSekliID",
    "plasiyerID",
    "durum",
    "aciklama",
)


def _cari_payload(data):
    data = data or {}
    payload = {field: data.get(field) for field in CARI_FIELDS}
    payload["_kullaniciID"] = session.get("user_id") or session.get("User_Id")
    payload["_degisiklikNedeni"] = data.get("degisiklikNedeni") or data.get("sonDegisiklikNedeni")
    return payload


def _can_cari_action(action, module='CARI'):
    user_id = session.get('user_id') or session.get('User_Id')
    roles = (session.get('kullanici_adi'), session.get('YetkiKodu'))
    return bool(has_permission(user_id, module, action, roles))


def _cari_ui_permissions(module='CARI'):
    return {
        'can_view': _can_cari_action('GORUNTULE', module),
        'can_add': _can_cari_action('EKLE', module),
        'can_update': _can_cari_action('GUNCELLE', module),
        'can_delete': _can_cari_action('SIL', module),
        'can_export': _can_cari_action('EXPORT', module),
        'can_report': _can_cari_action('RAPOR', module),
    }


def _can_write_cari():
    """Geriye dönük şablon uyumluluğu için herhangi bir yazma hakkını döndürür."""
    permissions = _cari_ui_permissions('CARI')
    return permissions['can_add'] or permissions['can_update'] or permissions['can_delete']


def _to_decimal(value):
    """DB'den gelen sayisal degeri guvenli bicimde Decimal'e cevirir."""
    try:
        return Decimal(str(value if value is not None else 0))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def _format_tl(value):
    """Tutari Turkce bicimde (12.345,67 ₺) gosterir."""
    amount = _to_decimal(value)
    body = f"{abs(amount):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{'-' if amount < 0 else ''}{body} ₺"


def _prepare_cari_rows(cariler):
    """Liste satirlarina bakiye yonu ve gosterim metnini ekler."""
    rows = []
    for cari in cariler or []:
        row = dict(cari)
        net = _to_decimal(row.get("bakiyeNet"))
        row["bakiyeNet"] = net
        row["bakiyeText"] = _format_tl(net)
        row["bakiyeYon"] = "borc" if net > 0 else ("alacak" if net < 0 else "sifir")
        rows.append(row)
    return rows


def _cari_stats(cariler):
    borc_bakiye = Decimal("0")
    alacak_bakiye = Decimal("0")
    for cari in cariler:
        net = cari.get("bakiyeNet")
        net = net if isinstance(net, Decimal) else _to_decimal(net)
        if net > 0:
            borc_bakiye += net
        elif net < 0:
            alacak_bakiye += -net
    return {
        "total": len(cariler),
        "active": sum(1 for cari in cariler if int(cari.get("durum") or 0) == 1),
        "passive": sum(1 for cari in cariler if int(cari.get("durum") or 0) == 0),
        "e_invoice": sum(1 for cari in cariler if int(cari.get("eFaturaMusterisiMi") or 0) == 1),
        "borc_bakiye": borc_bakiye,
        "alacak_bakiye": alacak_bakiye,
        "borc_bakiye_text": _format_tl(borc_bakiye),
        "alacak_bakiye_text": _format_tl(alacak_bakiye),
    }


def _filter_cari_rows(cariler, args):
    """Liste disa aktariminda arama/durum/tip filtrelerini uygular."""
    durum = (args.get("durum") or "").strip().lower()
    tip = (args.get("tip") or "").strip().lower()
    query = (args.get("q") or "").strip().lower()
    rows = []
    for cari in cariler:
        if durum in ("active", "passive"):
            is_active = int(cari.get("durum") or 0) == 1
            if is_active != (durum == "active"):
                continue
        if tip and tip != "all" and (cari.get("cariTipAdi") or "").lower() != tip:
            continue
        if query:
            haystack = " ".join(str(cari.get(key) or "") for key in (
                "cariKod", "firmaAdi", "ad", "soyad", "vergiDairesi",
                "vergiNo", "adres", "il", "ilce",
            )).lower()
            if query not in haystack:
                continue
        rows.append(cari)
    return rows


@cari_bp.route("/")
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def index():
    cariler = _prepare_cari_rows(get_all_cari_kartlari())
    return render_template(
        "cari/index.html",
        cariler=cariler,
        stats=_cari_stats(cariler),
        helpers=get_helper_data(),
        lookup_definitions=get_lookup_definitions(),
        can_write=_can_write_cari(),
        **_cari_ui_permissions('CARI'),
    )


@cari_bp.route("/disa-aktar/<string:export_format>")
@requires_permission('CARI', 'EXPORT', CARI_READ_ROLES)
def list_export(export_format):
    """Cari listesini guncel filtrelerle CSV/Excel olarak indirir."""
    cariler = _filter_cari_rows(_prepare_cari_rows(get_all_cari_kartlari()), request.args)
    result = build_cari_list_export(cariler, export_format)
    if not result.get("success"):
        return jsonify(result), 400
    return send_file(
        io.BytesIO(result["content"]),
        mimetype=result["mime"],
        as_attachment=True,
        download_name=result["filename"],
    )


@cari_bp.route("/yeni", methods=["GET", "POST"])
@requires_permission('CARI', 'EKLE', CARI_WRITE_ROLES)
def yeni_cari():
    if request.method == "POST":
        result = create_cari_kart(_cari_payload(request.form))
        if result.get("success"):
            flash("Cari kart başarıyla oluşturuldu.", "success")
            return redirect(url_for("cari.detay", cari_id=result["id"]))
        flash(f"Hata: {result.get('error', 'Cari kart oluşturulamadı.')}", "danger")

    return redirect(url_for("cari.index", new=1))


def _load_detail_relation(loader, cari_id, result_key, label):
    """Detay ekranı için ilişkili veriyi güvenli yükler; tek tablo arızası tüm sayfayı düşürmez."""
    try:
        result = loader(cari_id)
    except Exception as exc:
        print(f"[CARI_DETAIL] {label} yüklenemedi: {exc}")
        return [], f"{label} şu anda yüklenemedi."
    if not isinstance(result, dict):
        return [], f"{label} yanıtı geçersiz."
    if not result.get("success"):
        return [], result.get("error") or f"{label} alınamadı."
    return result.get(result_key) or [], None


@cari_bp.route("/detay/<int:cari_id>")
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def detay(cari_id):
    cari = get_cari_detay(cari_id)
    helpers = get_helper_data()
    if not cari:
        flash("Cari kart bulunamadı.", "warning")
        return render_template("cari/detay.html", cari=None, helpers=helpers), 404

    addresses, address_warning = _load_detail_relation(get_cari_addresses, cari_id, "addresses", "Adresler")
    communications, communication_warning = _load_detail_relation(get_cari_communications, cari_id, "communications", "İletişimler")
    history, history_warning = _load_detail_relation(get_cari_change_history, cari_id, "history", "Değişiklik geçmişi")
    maildesk_contacts, contact_warning = _load_detail_relation(get_maildesk_contacts, cari_id, "contacts", "Firma kontakları")
    account_result = get_cari_ekstre(cari_id)
    account_report = account_result.get("report") if account_result.get("success") else None
    account_warning = None if account_result.get("success") else (account_result.get("error") or "Bakiye icmali alınamadı.")
    return render_template(
        "cari/detay.html",
        cari=cari,
        helpers=helpers,
        addresses=addresses,
        communications=communications,
        history=history,
        maildesk_contacts=maildesk_contacts,
        account_report=account_report,
        can_write=_can_write_cari(),
        **_cari_ui_permissions('CARI'),
        detail_warnings=[warning for warning in (address_warning, communication_warning, history_warning, contact_warning, account_warning) if warning],
    )


@cari_bp.route("/ekstre/<int:cari_id>")
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def ekstre(cari_id):
    result = get_cari_ekstre(cari_id, request.args.get("baslangic"), request.args.get("bitis"))
    if not result.get("success"):
        flash(result.get("error") or "Cari ekstresi alınamadı.", "warning")
        return redirect(url_for("cari.detay", cari_id=cari_id))
    return render_template("cari/ekstre.html", report=result["report"], can_write=_can_write_cari(), **_cari_ui_permissions('CARI'))


@cari_bp.route("/ekstre/<int:cari_id>/export/<string:export_format>")
@requires_permission('CARI', 'EXPORT', CARI_READ_ROLES)
def ekstre_export(cari_id, export_format):
    result = get_cari_ekstre(cari_id, request.args.get("baslangic"), request.args.get("bitis"))
    if not result.get("success"):
        return jsonify({"success": False, "error": result.get("error") or "Cari ekstresi alınamadı."}), 400
    export_result = build_export(result["report"], export_format)
    if not export_result.get("success"):
        return jsonify(export_result), 400
    return send_file(
        io.BytesIO(export_result["content"]),
        mimetype=export_result["mime"],
        as_attachment=True,
        download_name=export_result["filename"],
    )


@cari_bp.route("/ekstre/<int:cari_id>/email", methods=["POST"])
@requires_permission('CARI', 'EXPORT', CARI_WRITE_ROLES)
def ekstre_email(cari_id):
    data = request.get_json(silent=True) or {}
    result = get_cari_ekstre(cari_id, data.get("baslangic"), data.get("bitis"))
    if not result.get("success"):
        return jsonify(result), 400
    email_result = send_report_email(result["report"], data.get("email"), data.get("format") or "xlsx")
    return jsonify(email_result), 200 if email_result.get("success") else 400


@cari_bp.route("/duzenle/<int:cari_id>", methods=["GET", "POST"])
@requires_permission('CARI', 'GUNCELLE', CARI_WRITE_ROLES)
def duzenle(cari_id):
    cari = get_cari_detay(cari_id)
    if not cari:
        flash("Düzenlenecek cari kart bulunamadı.", "warning")
        return redirect(url_for("cari.index"))

    if request.method == "POST":
        result = update_cari_kart(cari_id, _cari_payload(request.form))
        if result.get("success"):
            flash("Cari kart başarıyla güncellendi.", "success")
            return redirect(url_for("cari.detay", cari_id=cari_id))
        flash(f"Hata: {result.get('error', 'Cari kart güncellenemedi.')}", "danger")

    return redirect(url_for("cari.index", edit=cari_id))


@cari_bp.route("/api/get/<int:cari_id>", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def api_get_cari(cari_id):
    cari = get_cari_detay(cari_id)
    if not cari:
        return jsonify({"success": False, "message": "Cari kart bulunamadı."}), 404
    return jsonify({"success": True, "cari": cari})


@cari_bp.route("/api/add", methods=["POST"])
@requires_permission('CARI', 'EKLE', CARI_WRITE_ROLES)
def api_add_cari():
    result = create_cari_kart(_cari_payload(request.get_json(silent=True)))
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/update", methods=["POST"])
@requires_permission('CARI', 'GUNCELLE', CARI_WRITE_ROLES)
def api_update_cari():
    data = request.get_json(silent=True) or {}
    try:
        cari_id = int(data.get("cari_id"))
    except (TypeError, ValueError):
        cari_id = 0
    if cari_id <= 0:
        return jsonify({"success": False, "message": "Geçerli bir cari ID gereklidir."}), 400

    result = update_cari_kart(cari_id, _cari_payload(data))
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/<int:cari_id>/history", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def api_get_cari_history(cari_id):
    result = get_cari_change_history(cari_id)
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/communications/<int:cari_id>", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def api_get_cari_communications(cari_id):
    result = get_cari_communications(cari_id)
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/communications", methods=["POST"])
@requires_permission('CARI', 'EKLE', CARI_WRITE_ROLES)
def api_add_cari_communication():
    data = request.get_json(silent=True) or {}
    data["_kullaniciID"] = session.get("user_id") or session.get("User_Id")
    result = create_cari_communication(data)
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/communications/<int:communication_id>", methods=["PUT", "POST"])
@requires_permission('CARI', 'GUNCELLE', CARI_WRITE_ROLES)
def api_update_cari_communication(communication_id):
    data = request.get_json(silent=True) or {}
    data["_kullaniciID"] = session.get("user_id") or session.get("User_Id")
    result = update_cari_communication(communication_id, data)
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/communications/<int:cari_id>/<int:communication_id>", methods=["DELETE"])
@requires_permission('CARI', 'SIL', CARI_WRITE_ROLES)
def api_delete_cari_communication(cari_id, communication_id):
    data = request.get_json(silent=True) or {}
    result = delete_cari_communication(
        communication_id,
        cari_id,
        reason=data.get("degisiklikNedeni") or data.get("_degisiklikNedeni"),
        user_id=session.get("user_id") or session.get("User_Id"),
    )
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/addresses/<int:cari_id>", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def api_get_cari_addresses(cari_id):
    result = get_cari_addresses(cari_id)
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/addresses", methods=["POST"])
@requires_permission('CARI', 'EKLE', CARI_WRITE_ROLES)
def api_add_cari_address():
    data = request.get_json(silent=True) or {}
    data["_kullaniciID"] = session.get("user_id") or session.get("User_Id")
    result = create_cari_address(data)
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/addresses/<int:address_id>", methods=["PUT", "POST"])
@requires_permission('CARI', 'GUNCELLE', CARI_WRITE_ROLES)
def api_update_cari_address(address_id):
    data = request.get_json(silent=True) or {}
    data["_kullaniciID"] = session.get("user_id") or session.get("User_Id")
    result = update_cari_address(address_id, data)
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/addresses/<int:cari_id>/<int:address_id>", methods=["DELETE"])
@requires_permission('CARI', 'SIL', CARI_WRITE_ROLES)
def api_delete_cari_address(cari_id, address_id):
    data = request.get_json(silent=True) or {}
    result = delete_cari_address(
        address_id,
        cari_id,
        reason=data.get("degisiklikNedeni") or data.get("_degisiklikNedeni"),
        user_id=session.get("user_id") or session.get("User_Id"),
    )
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/workflow/pending", methods=["GET"])
@requires_permission('CARI', 'RAPOR')
def api_get_pending_cari_workflow():
    result = get_pending_cari_workflow()
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/<int:cari_id>/duplicates", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def api_get_cari_duplicates(cari_id):
    result = get_cari_duplicate_candidates(cari_id)
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/merge-requests", methods=["POST"])
@requires_permission('CARI', 'EKLE', CARI_WRITE_ROLES)
def api_create_cari_merge_request():
    data = request.get_json(silent=True) or {}
    result = create_cari_merge_request(
        data.get("kaynakCariID") or data.get("sourceCariID"),
        data.get("hedefCariID") or data.get("targetCariID"),
        data.get("talepNedeni") or data.get("reason"),
        session.get("user_id") or session.get("User_Id"),
    )
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/merge-requests/<int:talep_id>/decision", methods=["POST"])
@requires_permission('CARI', 'RAPOR')
def api_decide_cari_merge_request(talep_id):
    data = request.get_json(silent=True) or {}
    result = decide_cari_merge_request(
        talep_id,
        data.get("karar") or data.get("decision"),
        session.get("user_id") or session.get("User_Id"),
        data.get("kararNotu") or data.get("note"),
    )
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/credit-requests", methods=["POST"])
@requires_permission('CARI', 'EKLE', CARI_WRITE_ROLES)
def api_create_cari_credit_request():
    data = request.get_json(silent=True) or {}
    result = create_cari_credit_request(
        data.get("cariID") or data.get("cari_id"),
        data.get("talepRiskLimiti") or data.get("requestedLimit"),
        data.get("talepVadeGunu") if data.get("talepVadeGunu") is not None else data.get("requestedDays"),
        data.get("talepNedeni") or data.get("reason"),
        session.get("user_id") or session.get("User_Id"),
    )
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/credit-requests/<int:approval_id>/decision", methods=["POST"])
@requires_permission('CARI', 'RAPOR')
def api_decide_cari_credit_request(approval_id):
    data = request.get_json(silent=True) or {}
    result = decide_cari_credit_request(
        approval_id,
        data.get("karar") or data.get("decision"),
        session.get("user_id") or session.get("User_Id"),
        data.get("kararNotu") or data.get("note"),
    )
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/lookups", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def api_lookup_definitions():
    return jsonify({"success": True, "lookups": get_lookup_definitions()})


@cari_bp.route("/api/lookups/<lookup_key>", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def api_lookup_rows(lookup_key):
    result = get_lookup_data(lookup_key)
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/lookups/<lookup_key>", methods=["POST"])
@requires_permission('CARI', 'EKLE', CARI_WRITE_ROLES)
def api_add_lookup_row(lookup_key):
    result = create_lookup_row(lookup_key, request.get_json(silent=True) or {})
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/lookups/<lookup_key>/<path:row_id>", methods=["PUT", "POST"])
@requires_permission('CARI', 'GUNCELLE', CARI_WRITE_ROLES)
def api_update_lookup_row(lookup_key, row_id):
    result = update_lookup_row(lookup_key, row_id, request.get_json(silent=True) or {})
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/lookups/<lookup_key>/<path:row_id>", methods=["DELETE"])
@requires_permission('CARI', 'SIL', CARI_WRITE_ROLES)
def api_delete_lookup_row(lookup_key, row_id):
    result = delete_lookup_row(lookup_key, row_id)
    status = 200 if result.get("success") else 409 if result.get("related_count") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@cari_bp.route("/api/toggle-status", methods=["POST"])
@requires_permission('CARI', 'SIL', CARI_WRITE_ROLES)
def api_toggle_cari_status():
    data = request.get_json(silent=True) or {}
    try:
        cari_id = int(data.get("cari_id"))
    except (TypeError, ValueError):
        cari_id = 0
    if cari_id <= 0:
        return jsonify({"success": False, "message": "Geçerli bir cari ID gereklidir."}), 400

    result = toggle_cari_status(cari_id)
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status
