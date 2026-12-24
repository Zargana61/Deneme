# ==================================================
# app.py
# ==================================================
# AMAC   : Flask uygulama ana giriş noktası.
#           Blueprint kayıtları, global middleware'ler ve hata yönetimi burada yapılır.
# ==================================================

import os
from flask import Flask, jsonify, session, redirect, url_for, render_template, request, flash
from config import Config
from services.audit_service import log_audit
from database import get_db_connection

# Blueprintler
from auth.routes import auth_bp
from dashboard.routes import dashboard_bp
from adminpanel import admin_bp
from sa import sa_bp

AI_ASSISTANT_ENABLED = os.environ.get('ENABLE_AI_ASSISTANT', '0').strip().lower() in {'1', 'true', 'yes', 'on'}
if AI_ASSISTANT_ENABLED:
    try:
        from ai_assistant.routes import ai_bp
    except ImportError as exc:
        # AI paketi dağıtım arşivinde yoksa ERP'nin temel modülleri yine açılabilmelidir.
        print(f"[APP] AI blueprint yüklenemedi, AI modülü devre dışı: {exc}")
        ai_bp = None
else:
    ai_bp = None
from stok.routes import stok_bp
from cari import cari_bp
from maildesk import maildesk_bp
from siparis import siparis_bp
from fatura import fatura_bp
from fason import fason_bp
from uretim import uretim_bp
from modelhane import modelhane_bp
from raporlar import raporlar_bp
from ayarlar.routes import ayarlar_bp
from helpcenter import helpcenter_bp
from shared.menu_service import get_sidebar_menu
from shared.helpers import csrf_token, is_admin_user, is_full_admin_user, is_sa_user, is_valid_csrf_token

# Yapay Zeka Servisi Entegrasyonu
from services.ai_service import AIService


# Veri değiştiren route'lar için ortak CSRF kapsamı. Salt-okuma GET
# istekleri bu middleware tarafından engellenmez.
CSRF_PROTECTED_ENDPOINT_PREFIXES = (
    "admin.",
    "sa.",
    "cari.",
    "maildesk.",
    "ai.",
    "fatura.",
    "stok.",
    "siparis.",
    "fason.",
    "uretim.",
    "modelhane.",
    "raporlar.",
    "ayarlar.",
)


def create_app(config_class=Config):
    template_folder = os.path.abspath(os.path.join(os.path.dirname(__file__), 'templates'))
    app = Flask(__name__, template_folder=template_folder)

    # =============================================
    # CONFIG YÜKLE
    # =============================================
    app.config.from_object(config_class)
    app.config['ENABLE_AI_ASSISTANT'] = app.config.get('ENABLE_AI_ASSISTANT', False)

    # SECRET_KEY üretimde ortam değişkeninden kalıcı verilmelidir. Değerin
    # kendisi hiçbir koşulda loglanmaz.
    if not os.environ.get("SECRET_KEY") and not app.config.get("TESTING"):
        app.logger.warning("SECRET_KEY ortam değişkeni tanımlı değil; üretimde kalıcı anahtar zorunludur.")

    # güvenlikli oturum
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SECURE'] = os.environ.get('SESSION_COOKIE_SECURE', '0') == '1'
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['PERMANENT_SESSION_LIFETIME'] = 3600
    app.config['SESSION_REFRESH_EACH_REQUEST'] = True
    app.config['SESSION_COOKIE_NAME'] = 'parazit_session'
    app.config['SESSION_COOKIE_PATH'] = '/'  # Tüm path'lerde cookie geçerli olsun
    # Mail Desk dosya başına 15 MB sınırını koruyacak makul istek üst sınırı.
    # AI endpointi ayrıca 5 MB dosya sınırı uygular.
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
    app.config['TEMPLATES_AUTO_RELOAD'] = True
    app.jinja_env.auto_reload = True

    # Yapay Zeka Servisini Başlatma (yalnızca etkinse)
    ai_service = AIService() if app.config.get('ENABLE_AI_ASSISTANT', False) else None


    # ------------------------------------------------------------------
    # Cari mutation endpointleri için session tabanlı CSRF koruması.
    # GET istekleri okunabilir; POST form/JSON istekleri token taşımak zorunda.
    # ------------------------------------------------------------------
    @app.context_processor
    def inject_security_helpers():
        return {
            "csrf_token": csrf_token,
            "is_sa_user": is_sa_user,
            "is_admin_user": is_admin_user,
            "is_full_admin_user": is_full_admin_user,
        }

    @app.before_request
    def protect_mutations():
        endpoint = request.endpoint or ""
        if not endpoint.startswith(CSRF_PROTECTED_ENDPOINT_PREFIXES) or request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None
        candidate = request.headers.get("X-CSRF-Token") or request.form.get("_csrf_token")
        if is_valid_csrf_token(candidate):
            return None
        message = "Güvenlik doğrulaması başarısız. Sayfayı yenileyip tekrar deneyin."
        if request.is_json:
            return jsonify({"success": False, "message": message}), 400
        flash(message, "danger")
        target = "cari.index" if endpoint.startswith("cari.") else "dashboard.dashboard"
        return redirect(url_for(target)), 303

    @app.before_request
    def protect_sa_read_only():
        """SA’nın Admin/ERP geçişlerinde tüm veri değiştiren isteklerini keser.

        SA panelinin kendi audit inceleme akışları bu korumanın dışındadır; Admin
        ve ERP blueprint’lerinde GET dışındaki tüm istekler açık bir 403 ile
        reddedilir. Route seviyesindeki izin dekoratörleri bu kontrolün yanında
        çalışmaya devam eder.
        """
        if not is_sa_user() or request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None
        endpoint = request.endpoint or ""
        if not endpoint.startswith(CSRF_PROTECTED_ENDPOINT_PREFIXES) or endpoint.startswith("sa."):
            return None
        message = "SA hesabı Admin ve ERP işlemlerinde salt-okunurdur."
        if request.is_json or request.accept_mimetypes.best == "application/json":
            return jsonify({"success": False, "message": message}), 403
        flash(message, "warning")
        return redirect(url_for("dashboard.dashboard")), 303

    # ----------------------------------------------
    # GLOBAL BEFORE_REQUEST: PASİF KULLANICI KONTROLÜ
    # ----------------------------------------------
    @app.before_request
    def check_user_still_active():
        if request.endpoint and request.endpoint.startswith('static'):
            return
        if request.endpoint and request.endpoint.startswith('auth.'):
            return

        user_id = session.get('user_id')
        if not user_id:
            return

        try:
            conn = get_db_connection()
            if conn:
                cursor = conn.cursor()
                try:
                    cursor.execute(
                        "SELECT Aktifmi, YetkiKodu FROM Tbl_900_Kullanicilar WHERE User_Id = %s LIMIT 1",
                        (user_id,)
                    )
                    result = cursor.fetchone()
                    if result and result[0] == 0:
                        session.clear()
                        flash("Hesabınız pasif duruma getirilmiştir. Lütfen yönetici ile iletişime geçiniz.", "error")
                        return redirect(url_for('auth.login'))
                    if result and result[1] and session.get('YetkiKodu') != result[1]:
                        # Rol değişikliği bir sonraki istekte eski session yetkisini taşımasın.
                        session['YetkiKodu'] = result[1]
                except Exception as db_err:
                    print(f"[before_request] Aktifmi kontrolü atlandı (Hata: {db_err})")
                finally:
                    cursor.close()
                    conn.close()
        except Exception as e:
            print(f"[before_request] Genel hata: {e}")

    # ----------------------------------------------
    # GLOBAL CONTEXT: SIDEBAR MENU
    # ----------------------------------------------
    @app.context_processor
    def inject_sidebar_menu():
        if "user_id" not in session:
            return dict(sidebar_menu=[])
        try:
            menu_list = get_sidebar_menu() or []
        except Exception as e:
            print(f"[APP_PY] Sidebar menu enjeksiyon hatasi: {e}")
            menu_list = []
        return dict(sidebar_menu=menu_list)

    # ----------------------------------------------
    # GENEL HTTP GÜVENLİK BAŞLIKLARI
    # ----------------------------------------------
    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if request.is_secure:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response

    # ----------------------------------------------
    # BLUEPRINT KAYITLARI
    # ----------------------------------------------
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp)
    app.register_blueprint(sa_bp)
    app.register_blueprint(dashboard_bp)
    if ai_bp is not None:
        app.register_blueprint(ai_bp, url_prefix='/ai')
    app.register_blueprint(stok_bp, url_prefix='/stok')
    app.register_blueprint(cari_bp, url_prefix='/cari')
    app.register_blueprint(maildesk_bp, url_prefix='/maildesk')
    app.register_blueprint(siparis_bp, url_prefix='/siparis')
    app.register_blueprint(fatura_bp, url_prefix='/fatura')
    app.register_blueprint(fason_bp, url_prefix='/fason')
    app.register_blueprint(uretim_bp, url_prefix='/uretim')
    app.register_blueprint(modelhane_bp, url_prefix='/modelhane')
    app.register_blueprint(raporlar_bp, url_prefix='/raporlar')
    app.register_blueprint(ayarlar_bp, url_prefix='/ayarlar')
    app.register_blueprint(helpcenter_bp)

       # ----------------------------------------------
    # YAPAY ZEKA ROTASI (AI ROUTE) - GÜNCELLENDİ
    # ----------------------------------------------
    @app.route('/parazit-ai', methods=['GET', 'POST'])
    def parazit_ai():
        # Oturum kontrolü
        if 'user_id' not in session:
            if request.is_json:
                return jsonify({"error": "Oturum süreniz doldu, lütfen tekrar giriş yapın."}), 401
            return redirect(url_for('auth.login'))

        # İstek doğrudan ai_assistant paketindeki rotaya aktarılıyor
        if ai_bp is not None:
            from ai_assistant.routes import parazit_ai as ai_assistant_view
            return ai_assistant_view()
        
        return "Yapay Zeka modülü yüklenemedi.", 500

        
    # ----------------------------------------------
    # ANA YÖNLENDİRME
    # ----------------------------------------------
    @app.route('/')
    def home():
        if 'user_id' not in session or 'kullanici_adi' not in session:
            return redirect(url_for('auth.login'))

        if is_sa_user():
            return redirect(url_for('sa.dashboard'))
        if is_admin_user():
            return redirect(url_for('admin.admin_dashboard'))
        return redirect(url_for('dashboard.dashboard'))

    # ----------------------------------------------
    # ERROR HANDLERS
    # ----------------------------------------------
    @app.errorhandler(500)
    def internal_error(error):
        log_audit(tablo_adi='SYSTEM', islem_tipi='ERROR_500', kayit_id=None, aciklama=str(error))
        return render_template('errors/500.html'), 500

    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template('errors/403.html'), 403

    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404

    @app.after_request
    def add_header(response):
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response

    return app


app = create_app()

if __name__ == '__main__':
    # Flask test sunucusunu tüm ağa (0.0.0.0) açıyoruz
    app.run(host='0.0.0.0', port=5000)
