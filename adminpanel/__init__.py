"""
Admin Blueprint Ana Tanımı
Bu dosya:
- Admin blueprint oluşturur
- Global güvenlik kontrolü yapar
- Alt blueprint'leri register eder
- Cache kapatır (geri tuşu ERP'ye dönmesin)
"""

from flask import Blueprint, session, redirect, url_for

from shared.helpers import is_admin_user

# --------------------------------------------------
# ANA ADMIN BLUEPRINT
# --------------------------------------------------
admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/admin",
    template_folder="templates",
)

# --------------------------------------------------
# GLOBAL ADMIN KORUMA
# Admin altındaki TÜM route'lar için çalışır
# --------------------------------------------------
@admin_bp.before_request
def restrict_admin_panel():

    # KESIN LOGIN KONTROLU: user_id ve kullanici_adi her ikisi de olmali
    if "user_id" not in session or "kullanici_adi" not in session:
        return redirect(url_for("auth.login"))

    # Güvenlik politikası: admin paneli yalnızca gerçek sistem
    # kullanıcıları olan admin ve sa hesaplarına açıktır. YetkiKodu alanı
    # tek başına panel erişimi vermez.
    if not is_admin_user():
        return redirect(url_for("dashboard.dashboard"))


# --------------------------------------------------
# CACHE KAPATMA → GERİ TUŞU ERP'Yİ AÇAMAZ
# --------------------------------------------------
@admin_bp.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


# --------------------------------------------------
# ALT BLUEPRINT'LER
# --------------------------------------------------
from .users import users_bp
admin_bp.register_blueprint(users_bp)

# --------------------------------------------------
# ANA ADMIN ROUTE'LARI
# --------------------------------------------------
from . import routes
