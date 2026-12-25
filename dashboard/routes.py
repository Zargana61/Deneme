# ==================================================
# dashboard/routes.py
# ==================================================
# AMAC   : ERP Dashboard blueprint route tanimlari.
#           Normal kullanicilarin (admin/SA haric) ana sayfa yonlendirmesini saglar.
# KAPSAM :
#   - /dashboard URL'sine gelen istekleri isler
#   - Admin/SA kullanicilari admin paneline yonlendirir
#   - Normal kullanicilara dashboard/index.html template'ini gosterir
#   - Sidebar menusu app.py context_processor ile otomatik enjekte edilir
# KULLANAN: app.py blueprint kaydi (register_blueprint)
# TEMPLATE: templates/dashboard/index.html
# LAYOUT  : templates/layout.html (sidebar ve ust menu burada tanimli)
# ==================================================

# dashboard/routes.py
# ==================================================
from flask import Blueprint, render_template, session, redirect, url_for

from cari.services import get_helper_data

dashboard_bp = Blueprint("dashboard", __name__)

# --------------------------------------------------
# ERP DASHBOARD ANA SAYFA
# URL: /dashboard
# Admin kullanıcılar da admin panelindeki “ERP Modüllerine Dön”
# bağlantısıyla bu operasyon dashboard’una erişebilir. Kök `/` route’u
# admin oturumunu varsayılan olarak yine admin paneline yönlendirir.
# --------------------------------------------------
@dashboard_bp.route("/dashboard")
def dashboard():

    # 1. KESIN LOGIN KONTROLU: user_id ve kullanici_adi her ikisi de olmali
    if "user_id" not in session or "kullanici_adi" not in session:
        return redirect(url_for("auth.login"))

    # Admin kullanıcılar da açıkça istenen ERP operasyon görünümünü görebilir.
    # Kök `/` route’u varsayılan girişte admin panelini açmaya devam eder.
    # Bu template 'layout.html'i extend ettiği için sidebar ve üst menü otomatik gelir.
    return render_template(
        "dashboard/index.html",
        layout="layout.html",
        kur_modal_currencies=(get_helper_data() or {}).get("dovizler") or [],
    )
