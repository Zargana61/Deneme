from flask import jsonify, redirect, render_template, url_for

from database import get_db_connection
from services.critical_audit_service import get_critical_actions
from shared.helpers import requires_sa

from . import sa_bp


def _count(cursor, query):
    try:
        cursor.execute(query)
        row = cursor.fetchone()
        return int(next(iter(row.values())) if isinstance(row, dict) else row[0]) if row else 0
    except Exception:
        return 0


def _system_metrics():
    conn = get_db_connection()
    if not conn:
        return {"users": 0, "admins": 0, "pending": 0, "audit": 0}
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        return {
            "users": _count(cursor, "SELECT COUNT(*) AS total FROM Tbl_900_Kullanicilar WHERE Aktifmi=1"),
            "admins": _count(cursor, "SELECT COUNT(*) AS total FROM Tbl_900_Kullanicilar WHERE YetkiKodu IN ('ADMIN','SA') AND Aktifmi=1"),
            "pending": _count(cursor, "SELECT COUNT(*) AS total FROM Tbl_900_KritikIslemLog WHERE Durum='BEKLIYOR'"),
            "audit": _count(cursor, "SELECT COUNT(*) AS total FROM Tbl_900_KritikIslemLog"),
        }
    except Exception:
        return {"users": 0, "admins": 0, "pending": 0, "audit": 0}
    finally:
        if cursor is not None:
            cursor.close()
        conn.close()


@sa_bp.route("/")
@requires_sa
def dashboard():
    return render_template(
        "sa/dashboard.html",
        metrics=_system_metrics(),
        critical_actions=get_critical_actions(limit=12),
    )


@sa_bp.route("/critical-audit")
@requires_sa
def critical_audit():
    return render_template(
        "sa/critical_audit.html",
        critical_actions=get_critical_actions(limit=200),
    )


@sa_bp.route("/admin-panel")
@requires_sa
def admin_panel():
    return redirect(url_for("admin.admin_dashboard"))


@sa_bp.route("/health")
@requires_sa
def health():
    return jsonify({"success": True, "role": "SA", "message": "Sistem Yöneticisi oturumu doğrulandı."})
