from flask import jsonify, request, session

from . import cari_bp
from .doviz_services import get_rate, get_tcmb_rates, serialise_rate, sync_tcmb_rates
from shared.helpers import requires_permission
from .routes import CARI_READ_ROLES, CARI_WRITE_ROLES


@cari_bp.route("/doviz/api/kurlar", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def doviz_kurlar():
    currency = request.args.get("dovizKodu") or request.args.get("currency")
    target_date = request.args.get("tarih") or request.args.get("date")
    refresh = request.args.get("yenile") in {"1", "true", "True"}
    rows = get_tcmb_rates(target_date, currency, refresh=refresh)
    return jsonify({"success": True, "rows": [serialise_rate(row) for row in rows]})


@cari_bp.route("/doviz/api/kur", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def doviz_kur():
    result = get_rate(
        request.args.get("dovizKodu") or request.args.get("currency") or "TRY",
        request.args.get("tarih") or request.args.get("date"),
        request.args.get("kurTuru") or request.args.get("rateType") or "FOREX_SELLING",
    )
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **serialise_rate(result)}), status


@cari_bp.route("/doviz/api/senkronize", methods=["POST"])
@requires_permission('CARI', 'GUNCELLE', CARI_WRITE_ROLES)
def doviz_senkronize():
    data = request.get_json(silent=True) or {}
    result = sync_tcmb_rates(data.get("tarih") or data.get("date"))
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **serialise_rate(result)}), status
