from flask import jsonify, render_template, request, session

from . import maildesk_bp
from .services import (
    add_maildesk_attachments,
    create_maildesk_contact,
    create_maildesk_draft,
    deactivate_maildesk_contact,
    get_maildesk_caris,
    get_firma_contact_detail,
    get_firma_directory,
    get_maildesk_contacts,
    get_maildesk_counts,
    get_maildesk_message,
    get_maildesk_message_list,
    queue_maildesk_send,
    set_maildesk_contact_verification,
    update_maildesk_contact,
    update_maildesk_draft,
)
from shared.helpers import requires_permission
from services.permission_service import has_permission


# USER tek başına Mail Desk erişimi alamaz; açık kullanıcı izni veya
# atanmış rol matrisi gerekir.
MAILDESK_READ_ROLES = (
    "SA", "ADMIN", "maildesk", "mail_desk",
    "cari", "cari_kartlar", "cari_yonetici", "cari_yoneticisi",
)
MAILDESK_WRITE_ROLES = ("SA", "ADMIN", "maildesk_yonetici")


def _user_id():
    return session.get("user_id") or session.get("User_Id")


@maildesk_bp.route("/")
@requires_permission('MAILDESK', 'GORUNTULE', MAILDESK_READ_ROLES)
def index():
    folder = (request.args.get("folder") or "SENT").upper()
    search = request.args.get("q") or ""
    view = (request.args.get("view") or "mail").lower()
    cari_id = request.args.get("cariID") or request.args.get("cari_id")
    messages_result = get_maildesk_message_list(folder, cari_id, search)
    counts_result = get_maildesk_counts()
    caris_result = get_maildesk_caris()
    contacts_result = get_maildesk_contacts(cari_id=cari_id or None)
    directory_result = get_firma_directory(search) if view == "contacts" else {"success": True, "firms": []}
    firm_detail_result = get_firma_contact_detail(cari_id) if view == "firm" and cari_id else {"success": True, "firma": None, "general_communications": [], "contacts": []}
    roles = (session.get("kullanici_adi"), session.get("YetkiKodu"))
    permission_kwargs = {
        "can_add": has_permission(_user_id(), "MAILDESK", "EKLE", roles),
        "can_update": has_permission(_user_id(), "MAILDESK", "GUNCELLE", roles),
        "can_delete": has_permission(_user_id(), "MAILDESK", "SIL", roles),
    }
    return render_template(
        "maildesk/index.html",
        folder=folder,
        search=search,
        view=view,
        selected_cari_id=cari_id,
        messages=messages_result.get("messages", []),
        message_error=messages_result.get("error"),
        counts=counts_result.get("counts", {}),
        caris=caris_result.get("caris", []),
        contacts=contacts_result.get("contacts", []),
        firms=directory_result.get("firms", []),
        firm_detail=firm_detail_result.get("firma"),
        firm_general_communications=firm_detail_result.get("general_communications", []),
        firm_contacts=firm_detail_result.get("contacts", []),
        **permission_kwargs,
        data_warnings=[
            result.get("error")
            for result in (messages_result, counts_result, caris_result, contacts_result, directory_result, firm_detail_result)
            if result.get("error")
        ],
    )


@maildesk_bp.route("/api/caris", methods=["GET"])
@requires_permission('MAILDESK', 'GORUNTULE', MAILDESK_READ_ROLES)
def api_caris():
    result = get_maildesk_caris(request.args.get("q"), request.args.get("limit"))
    return jsonify(result), 200 if result.get("success") else 503


@maildesk_bp.route("/api/contacts", methods=["GET"])
@requires_permission('MAILDESK', 'GORUNTULE', MAILDESK_READ_ROLES)
def api_contacts():
    result = get_maildesk_contacts(request.args.get("cariID"), request.args.get("q"), request.args.get("limit"))
    return jsonify(result), 200 if result.get("success") else 503


@maildesk_bp.route("/api/messages", methods=["GET"])
@requires_permission('MAILDESK', 'GORUNTULE', MAILDESK_READ_ROLES)
def api_messages():
    result = get_maildesk_message_list(
        request.args.get("folder", "SENT"),
        request.args.get("cariID"),
        request.args.get("q"),
        request.args.get("limit"),
    )
    return jsonify(result), 200 if result.get("success") else 503


@maildesk_bp.route("/api/messages/<int:message_id>", methods=["GET"])
@requires_permission('MAILDESK', 'GORUNTULE', MAILDESK_READ_ROLES)
def api_message(message_id):
    result = get_maildesk_message(message_id)
    return jsonify(result), 200 if result.get("success") else 404


@maildesk_bp.route("/api/messages", methods=["POST"])
@requires_permission('MAILDESK', 'EKLE', MAILDESK_WRITE_ROLES)
def api_create_message():
    result = create_maildesk_draft(request.get_json(silent=True) or {}, _user_id())
    return jsonify(result), 201 if result.get("success") else 400


@maildesk_bp.route("/api/messages/<int:message_id>", methods=["PUT", "POST"])
@requires_permission('MAILDESK', 'GUNCELLE', MAILDESK_WRITE_ROLES)
def api_update_message(message_id):
    result = update_maildesk_draft(message_id, request.get_json(silent=True) or {}, _user_id())
    return jsonify(result), 200 if result.get("success") else 400


@maildesk_bp.route("/api/messages/<int:message_id>/send", methods=["POST"])
@requires_permission('MAILDESK', 'EKLE', MAILDESK_WRITE_ROLES)
def api_send_message(message_id):
    result = queue_maildesk_send(message_id, _user_id())
    return jsonify(result), 202 if result.get("success") else 400


@maildesk_bp.route("/api/contacts", methods=["POST"])
@requires_permission('MAILDESK', 'EKLE', MAILDESK_WRITE_ROLES)
def api_create_contact():
    result = create_maildesk_contact(request.get_json(silent=True) or {}, _user_id())
    return jsonify(result), 201 if result.get("success") else 400


@maildesk_bp.route("/api/contacts/<int:contact_id>", methods=["PUT", "POST"])
@requires_permission('MAILDESK', 'GUNCELLE', MAILDESK_WRITE_ROLES)
def api_update_contact(contact_id):
    result = update_maildesk_contact(contact_id, request.get_json(silent=True) or {}, _user_id())
    return jsonify(result), 200 if result.get("success") else 400


@maildesk_bp.route("/api/contacts/channels/<int:channel_id>/verification", methods=["POST"])
@requires_permission('MAILDESK', 'GUNCELLE', MAILDESK_WRITE_ROLES)
def api_verify_contact_channel(channel_id):
    data = request.get_json(silent=True) or {}
    if "verified" not in data:
        return jsonify({"success": False, "error": "Doğrulama kararı belirtilmelidir."}), 400
    verified = data.get("verified")
    if isinstance(verified, str):
        verified = verified.strip().lower() in {"1", "true", "on", "yes", "dogrulandi", "doğrulandı"}
    result = set_maildesk_contact_verification(channel_id, bool(verified), _user_id(), data.get("reason"))
    return jsonify(result), 200 if result.get("success") else 400


@maildesk_bp.route("/api/contacts/<int:contact_id>", methods=["DELETE"])
@requires_permission('MAILDESK', 'SIL', MAILDESK_WRITE_ROLES)
def api_deactivate_contact(contact_id):
    data = request.get_json(silent=True) or {}
    result = deactivate_maildesk_contact(contact_id, _user_id(), data.get("reason"))
    return jsonify(result), 200 if result.get("success") else 400


@maildesk_bp.route("/api/messages/<int:message_id>/attachments", methods=["POST"])
@requires_permission('MAILDESK', 'EKLE', MAILDESK_WRITE_ROLES)
def api_upload_attachments(message_id):
    files = request.files.getlist("files")
    if not files and request.files.get("file"):
        files = [request.files.get("file")]
    result = add_maildesk_attachments(message_id, files, _user_id())
    return jsonify(result), 201 if result.get("success") else 400
