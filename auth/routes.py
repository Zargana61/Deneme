# ==================================================
# AUTH BLUEPRINT
# ==================================================
# - Login / Logout işlemleri
# - DB tabanlı kilit mekanizması destekli (services içinde)
# - Audit log entegrasyonu
# - Admin → admin panel
# - Normal kullanıcı → ERP dashboard
# - Back cache koruması
# ==================================================

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    make_response,
)
from auth.services import authenticate_user
from services.audit_service import log_audit
from shared.helpers import is_admin_user, is_sa_user

# -------------------------------------------------
# BLUEPRINT TANIMI
# -------------------------------------------------
auth_bp = Blueprint(
    "auth",
    __name__,
    template_folder="templates",
    url_prefix="/auth"
)

# -------------------------------------------------
# LOGIN
# -------------------------------------------------
@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    # 🔒 Kullanıcı zaten giriş yaptıysa tekrar login'e gelmesin
    if "user_id" in session and "kullanici_adi" in session:
        if is_sa_user():
            return redirect(url_for("sa.dashboard"))
        if is_admin_user():
            return redirect(url_for("admin.admin_dashboard"))
        return redirect(url_for("dashboard.dashboard"))

    # -------------------------------------------------
    # POST → LOGIN DENEMESİ
    # -------------------------------------------------
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = authenticate_user(username, password)

        # ❌ DB bağlantısı hatası
        if isinstance(user, dict) and user.get("error") == "DB_CONNECTION":
            flash("Veritabanına bağlanılamadı. Lütfen sistem yöneticisine haber verin.", "danger")
            return render_template("auth/login.html")

        # ❌ HATALI GİRİŞ
        if not user:
            flash("Kullanıcı adı veya şifre hatalı", "danger")

        # ✅ BAŞARILI GİRİŞ
        else:
            # 🔐 Session temizle
            session.clear()

            # Session bilgilerini yaz
            session["user_id"] = user["User_Id"]
            session["adsoyad"] = user["AdSoyad"]
            session["YetkiKodu"] = user["YetkiKodu"]
            session["departman_id"] = user["DepartmanID"]
            # DB'deki gerçek kullanıcı adını kullan; giriş formundaki boşluk veya
            # harf biçimi admin/sa kararını etkileyemesin.
            session["kullanici_adi"] = str(user.get("KullaniciAdi") or username).strip()

            # 🧾 AUDIT LOG → LOGIN
            log_audit(
                tablo_adi="Tbl_900_Kullanicilar",
                islem_tipi="LOGIN",
                kayit_id=user["User_Id"],
                aciklama="Kullanıcı sisteme giriş yaptı"
            )

            # 🔁 ROL KODUNA GÖRE YÖNLENDİRME
            # SA ayrı sistem yöneticisi paneline, ADMIN admin paneline,
            # diğer kullanıcılar ERP dashboard'una gider.
            if is_sa_user(session.get("kullanici_adi")):
                return redirect(url_for("sa.dashboard"))
            if is_admin_user(session.get("kullanici_adi")):
                return redirect(url_for("admin.admin_dashboard"))
            return redirect(url_for("dashboard.dashboard"))

    # -------------------------------------------------
    # GET → LOGIN SAYFASI (CACHE KAPALI)
    # -------------------------------------------------
    response = make_response(render_template("auth/login.html"))

    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"

    return response


# -------------------------------------------------
# LOGOUT
# -------------------------------------------------
@auth_bp.route("/logout")
def logout():

    user_id = session.get("user_id")

    # Session temizle
    session.clear()

    # 🧾 AUDIT LOG → LOGOUT
    if user_id:
        log_audit(
            tablo_adi="Tbl_900_Kullanicilar",
            islem_tipi="LOGOUT",
            kayit_id=user_id,
            aciklama="Kullanıcı çıkış yaptı"
        )

    # Redirect ve response'u hazırla
    response = make_response(redirect(url_for("auth.login")))
    # Session cookie'sini açıkça sil
    response.delete_cookie('parazit_session')
    return response
