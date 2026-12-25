from decimal import Decimal, InvalidOperation

from flask import flash, jsonify, redirect, render_template, request, url_for

from . import cari_bp
from .doviz_services import (
    get_rate,
    get_rate_board,
    get_rate_series,
    get_tcmb_rates,
    save_manual_rates,
    serialise_rate,
    sync_tcmb_rates,
)
from shared.helpers import requires_permission
from .routes import CARI_READ_ROLES, CARI_WRITE_ROLES, _cari_ui_permissions
from cari.services import get_helper_data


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


@cari_bp.route("/doviz/api/kaydet", methods=["POST"])
@requires_permission('CARI', 'GUNCELLE', CARI_WRITE_ROLES)
def doviz_kur_kaydet():
    """Modal/ekran icin JSON ile manuel kur kaydi (kaynak='MANUEL')."""
    data = request.get_json(silent=True) or {}
    result = save_manual_rates(
        data.get("tarih") or data.get("date"),
        data.get("rows") or data.get("entries") or [],
    )
    if not result.get("success"):
        return jsonify({"success": False, "error": result.get("error") or "Kurlar kaydedilemedi."}), 400
    return jsonify({
        "success": True,
        "kurTarihi": str(result.get("kurTarihi")),
        "count": result.get("count", 0),
        "message": f"{result.get('kurTarihi')} tarihli kurlar kaydedildi ({result.get('count', 0)} döviz).",
    }), 200


def _rate_text(value):
    """Kur degerini okunur Turkce metne cevirir (51.45650000 -> 51,4565)."""
    if value is None:
        return ""
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return str(value)
    return format(amount.normalize(), "f").replace(".", ",")


@cari_bp.route("/doviz/api/seri", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def doviz_kur_seri():
    """Dashboard grafigi icin kur serisi (aylik gunluk / yillik 12 ay)."""
    result = get_rate_series(
        request.args.get("dovizKodu") or request.args.get("currency") or "USD",
        request.args.get("kapsam") or request.args.get("period") or "aylik",
        request.args.get("tarih") or request.args.get("date"),
    )
    status = 200 if result.get("success") else 400
    return jsonify(result), status


@cari_bp.route("/doviz-kurlari", methods=["GET"])
@requires_permission('CARI', 'GORUNTULE', CARI_READ_ROLES)
def doviz_kurlari_page():
    """Gunluk doviz kurlari ekrani: TCMB'den cekme ve manuel duzenleme."""
    target_date = request.args.get("tarih") or None
    board = get_rate_board(target_date)
    target = board["targetDate"]
    kur_tarihi = board["kurTarihi"]
    cached = {str(row.get("dovizKodu") or "").upper(): row for row in board["rows"]}
    helpers = get_helper_data()
    rows = []
    for item in helpers.get("dovizler") or []:
        code = str(item.get("dovizKodu") or "").upper()
        row = cached.get(code) or {}
        rows.append({
            "dovizKodu": code,
            "dovizAdi": item.get("dovizAdi") or row.get("dovizAdi") or code,
            "forexAlis": _rate_text(row.get("forexAlis")),
            "forexSatis": _rate_text(row.get("forexSatis")),
            "efektifAlis": _rate_text(row.get("efektifAlis")),
            "efektifSatis": _rate_text(row.get("efektifSatis")),
            "kaynak": row.get("kaynak") or "",
        })
    return render_template(
        "cari/doviz_kurlari.html",
        target_date=target.isoformat(),
        kur_tarihi=kur_tarihi.isoformat() if kur_tarihi else "",
        is_fresh=board["isFresh"],
        has_rows=bool(board["rows"]),
        rows=rows,
        **_cari_ui_permissions("CARI"),
    )


def _kur_board_redirect(target_date):
    if target_date:
        return redirect(url_for("cari.doviz_kurlari_page", tarih=target_date))
    return redirect(url_for("cari.doviz_kurlari_page"))


@cari_bp.route("/doviz-kurlari/senkronize", methods=["POST"])
@requires_permission('CARI', 'GUNCELLE', CARI_WRITE_ROLES)
def doviz_kurlari_senkronize():
    """Ekrandan TCMB kurlarini secilen tarih icin ceker."""
    target_date = request.form.get("tarih") or None
    result = sync_tcmb_rates(target_date)
    if result.get("success"):
        flash(
            f"TCMB kurları {result.get('kurTarihi')} tarihi için güncellendi ({result.get('count', 0)} kayıt).",
            "success",
        )
    else:
        flash(result.get("error") or "TCMB kurları alınamadı.", "warning")
    return _kur_board_redirect(target_date)


@cari_bp.route("/doviz-kurlari/kaydet", methods=["POST"])
@requires_permission('CARI', 'GUNCELLE', CARI_WRITE_ROLES)
def doviz_kurlari_kaydet():
    """Ekrandan girilen kurlari manuel olarak kaydeder (kaynak='MANUEL')."""
    target_date = request.form.get("tarih") or None
    entries = []
    for code in request.form.getlist("dovizKodu"):
        entries.append({
            "dovizKodu": code,
            "forexAlis": request.form.get(f"forexAlis_{code}"),
            "forexSatis": request.form.get(f"forexSatis_{code}"),
            "efektifAlis": request.form.get(f"efektifAlis_{code}"),
            "efektifSatis": request.form.get(f"efektifSatis_{code}"),
        })
    result = save_manual_rates(target_date, entries)
    if result.get("success"):
        flash(
            f"{result.get('kurTarihi')} tarihli kurlar kaydedildi ({result.get('count', 0)} döviz).",
            "success",
        )
    else:
        flash(result.get("error") or "Kurlar kaydedilemedi.", "danger")
    return _kur_board_redirect(target_date)
