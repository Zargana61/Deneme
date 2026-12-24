"""
Rol bazlı decorator sistemi
"""

from functools import wraps
from flask import session, redirect, url_for, flash

from shared.helpers import is_admin_user, normalize_username


def role_required(*allowed_roles):
    """
    Belirli rollere izin verir.

    Kullanım:
        @role_required("SA")
        @role_required("SA", "ADMIN")
    """

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):

            # Login kontrolü
            if "user_id" not in session or not is_admin_user():
                flash("Bu işlem için admin veya SA kullanıcısı olmalısınız.", "error")
                return redirect(url_for("auth.login"))

            # Admin alt rotalarında rol kodu tek başına yeterli değildir.
            # SA-only rotalar yalnızca gerçek ``sa`` hesabına, ADMIN/SA ortak
            # rotalar ise iki sistem hesabına açıktır.
            username = normalize_username(session.get("kullanici_adi"))
            allowed = {str(role or "").strip().upper() for role in allowed_roles}
            if "SA" in allowed and "ADMIN" not in allowed and username != "sa":
                flash("Bu işlem yalnızca SA kullanıcısına açıktır.", "error")
                return redirect(url_for("admin.admin_dashboard"))
            if "ADMIN" in allowed and "SA" not in allowed and username != "admin":
                flash("Bu işlem yalnızca admin kullanıcısına açıktır.", "error")
                return redirect(url_for("admin.admin_dashboard"))
            if not ({"SA", "ADMIN"} & allowed):
                flash("Bu işlem için geçerli bir admin rolü tanımlı değil.", "error")
                return redirect(url_for("admin.admin_dashboard"))

            return f(*args, **kwargs)

        return decorated_function
    return decorator
