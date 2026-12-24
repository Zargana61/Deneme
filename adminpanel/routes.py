# -*- coding: utf-8 -*-
# ==================================================
# adminpanel/routes.py
# ==================================================
# AMAÇ   : Admin panelinin ana route ve API endpoint'lerini tanımlar.
# KAPSAM :
#   - Admin Dashboard sayfası
#   - Kullanıcı Yönetimi sayfası
#   - Kullanıcı Ekle API (POST JSON)
#   - Kullanıcı Güncelle API (POST JSON)
#   - Kullanıcı Getir API (GET JSON) → güncelleme formu için
#   - Kullanıcı Aktif/Pasif Toggle API (POST JSON) → pasif yapılınca oturum sonlandırılır
#   - Rol, Log, Kilitli Hesaplar, Sistem Ayarları sayfaları
# NOT    : Silme API'si kaldırıldı. Kullanıcılar artık sadece aktif/pasif yapılabilir.
# ==================================================

# Flask'tan gerekli yardımcı fonksiyonlar import edilir
from flask import render_template, session, redirect, url_for, request, jsonify, send_file
# Admin blueprint ana nesnesi (adminpanel/__init__.py'de tanımlı)
from . import admin_bp
# Veritabanı bağlantısı için merkezi fonksiyon
from database import get_db_connection
# MySQL hata sınıfı: try/except bloklarında hata yakalamak için
from mysql.connector import Error
# Şifre hash'leme: yeni kullanıcı eklerken veya şifre güncellenirken kullanılır
from werkzeug.security import check_password_hash, generate_password_hash
# datetime: kayıt tarihi gibi zaman damgaları için
from datetime import datetime

from shared.helpers import is_admin_user, is_full_admin_user, is_sa_user, is_valid_csrf_token
from services.role_policy import can_assign_role, can_change_role_definition, normalize_role
from services.critical_audit_service import finish_critical_action, start_critical_action
from adminpanel.services.mail_config_service import (
    MailConfigError,
    build_candidate_config,
    get_public_config,
    record_test_result,
    save_config,
    validate_email,
)
from maildesk.email_provider import MailProviderError, SmtpMailProvider
from time import monotonic
from adminpanel.services.backup_service import list_backups
from adminpanel.services.schema_service import get_table_status


_SMTP_TEST_LAST_CALL = {}
_SMTP_TEST_COOLDOWN_SECONDS = 15


def check_admin_access():
    """Yalnızca ADMIN veya SA sistem rolündeki kullanıcıları kabul eder."""
    return is_admin_user()


def _current_role():
    return normalize_role(session.get("YetkiKodu"))


def _is_system_user_record(user):
    return normalize_role(user.get("YetkiKodu")) in {"SA", "ADMIN"} or is_admin_user(user.get("KullaniciAdi"))


def _reject_system_account_mutation(target_role=None, username=None, message="Sistem hesapları genel kullanıcı düzenleme ekranından değiştirilemez."):
    if target_role is not None and normalize_role(target_role) in {"SA", "ADMIN"}:
        return jsonify({"success": False, "message": message}), 403
    if username is not None and normalize_role(username) in {"SA", "ADMIN"}:
        return jsonify({"success": False, "message": message}), 403
    return None


def _critical_failure(message):
    return jsonify({"success": False, "message": message}), 503


def _require_sa_access():
    if not is_sa_user():
        return jsonify({"success": False, "message": "Bu kritik yönetim işlemi yalnızca SA tarafından yapılabilir."}), 403
    return _require_admin_csrf()


def _require_admin_write():
    """Admin/SA ortak ekranlarında yalnızca operasyonel ADMIN yazabilir."""
    if not is_full_admin_user():
        return jsonify({"success": False, "message": "SA hesabı Admin Paneli işlemlerinde salt-okunurdur."}), 403
    return _require_admin_csrf()


def _require_admin_csrf():
    candidate = request.headers.get("X-CSRF-Token") or request.form.get("_csrf_token")
    if is_valid_csrf_token(candidate):
        return None
    return jsonify({"success": False, "message": "Güvenlik doğrulaması başarısız. Sayfayı yenileyip tekrar deneyin."}), 400


def _smtp_test_rate_limited():
    user_id = session.get("user_id") or session.get("User_Id") or "anonymous"
    now = monotonic()
    previous = _SMTP_TEST_LAST_CALL.get(str(user_id), 0)
    if now - previous < _SMTP_TEST_COOLDOWN_SECONDS:
        return True
    _SMTP_TEST_LAST_CALL[str(user_id)] = now
    return False


def _safe_admin_audit(action, detail):
    try:
        from adminpanel.services.admin_log_service import log_admin_action
        log_admin_action(action, detail[:500])
    except Exception as exc:
        print(f"[ADMIN_AUDIT] SMTP audit yazılamadı: {exc}")


# Veritabanı bağlantısı merkezi `database.py` içindeki `get_db_connection` fonksiyonu üzerinden sağlanır.
# Bu dosya içindeki fonksiyonlara doğrudan `get_db_connection()` çağrıları yapılır.


def get_users_with_departments():
    """
    Tbl_900_Kullanicilar tablosunu Tbl_900_Departman ile JOIN ederek
    tüm kullanıcıları (aktif ve pasif) departman bilgisiyle birlikte döndürür.
    SA kullanıcıları yalnızca SA oturumunda listelenir.

    Döndürülen her satır şu alanları içerir:
    - User_Id, AdSoyad, KullaniciAdi, YetkiKodu
    - Aktifmi (1=Aktif, 0=Pasif)
    - KayitTarihi, SistemeGirisTarihi, SistemdenCikisTarihi
    - DepartmanID, DepartmanAdi (JOIN'den gelir, NULL olabilir)
    - e-mail, TenantID
    - BasarisizGirisSayisi, KilitBitisTarihi
    """
    conn = get_db_connection()
    if not conn:
        # Bağlantı yoksa boş liste döndür
        return []

    try:
        # dictionary=True: her satır dict olarak gelir (sütun adı → değer)
        cursor = conn.cursor(dictionary=True)
        query = """
        SELECT
            u.User_Id,
            u.AdSoyad,
            u.KullaniciAdi,
            u.YetkiKodu,
            u.Aktifmi, # Aktifmi
            u.KayitTarihi,
            u.SistemeGirisTarihi,
            u.SistemdenCikisTarihi,
            u.DepartmanID,
            d.DepartmanAdi,
            u.`e-mail`,
            u.TenantID,
            u.BasarisizGirisSayisi,
            u.KilitBitisTarihi
        FROM Tbl_900_Kullanicilar u
        LEFT JOIN Tbl_900_Departman d ON u.DepartmanID = d.DepartmanID
        ORDER BY u.User_Id DESC
        """
        cursor.execute(query)
        users = cursor.fetchall()
        # ADMIN ve SA sistem hesaplarını korumalı bilgi satırı olarak görebilir;
        # mutasyon endpointleri bu hesapları ayrıca reddeder.
        return users
    except Error as e:
        # Sorgu hatası: konsola yazdır, boş liste döndür
        print(f"Kullanıcı sorgu hatası: {e}")
        return []
    finally:
        # Her durumda cursor ve bağlantı kapatılır
        cursor.close()
        conn.close()


def get_departments():
    """
    Tbl_900_Departman tablosundan tüm departmanları alfabetik sırayla döndürür.
    Kullanıcı ekleme/güncelleme formundaki departman dropdown'ı için kullanılır.
    """
    conn = get_db_connection()
    if not conn:
        return []

    try:
        cursor = conn.cursor(dictionary=True)
        query = "SELECT DepartmanID, DepartmanAdi FROM Tbl_900_Departman ORDER BY DepartmanAdi"
        cursor.execute(query)
        departments = cursor.fetchall()
        return departments
    except Error as e:
        print(f"Departman sorgu hatası: {e}")
        return []
    finally:
        cursor.close()
        conn.close()


# --------------------------------------------------
# ADMIN DASHBOARD
# URL     : /admin/
# ENDPOINT: admin.admin_dashboard
# ERIŞIM  : SA veya ADMIN kullanıcısı
# --------------------------------------------------
@admin_bp.route("/")
def admin_dashboard():
    # Yetkisiz kullanıcıyı ERP dashboard'a yönlendir
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))

    # Kullanıcı listesi ve departman listesini template'e gönder
    users = get_users_with_departments()
    departments = get_departments()
    return render_template("adminpanel/dashboard_pro.html", users=users, departments=departments)


# --------------------------------------------------
# KULLANICI YÖNETİMİ SAYFASI
# URL     : /admin/users
# ENDPOINT: admin.admin_users
# ERIŞIM  : SA veya ADMIN kullanıcısı
# --------------------------------------------------
@admin_bp.route("/users")
def admin_users():
    # Yetkisiz kullanıcıyı ERP dashboard'a yönlendir
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))

    # Kullanıcı ve departman listelerini template'e gönder
    users = get_users_with_departments()
    departments = get_departments()
    return render_template("adminpanel/users_management_pro.html", users=users, departments=departments)


# --------------------------------------------------
# KULLANICI EKLE (API)
# URL     : /admin/api/users/add
# METHOD  : POST (JSON body)
# ERIŞIM  : SA veya ADMIN
# BODY    : { adsoyad, kullanici_adi, sifre, yetki_kodu, departman_id, email }
# DÖNDÜRÜR: { success: bool, message: str }
# --------------------------------------------------
@admin_bp.route("/api/users/add", methods=["POST"])
def api_add_user():
    guard = _require_admin_write()
    if guard:
        return guard

    # JSON body'den veri al
    data = request.get_json(silent=True) or {}
    actor_role = _current_role()
    target_role = normalize_role(data.get("yetki_kodu") or "USER")
    if target_role not in {"SA", "ADMIN", "MANAGER", "USER"}:
        return jsonify({"success": False, "message": "Geçersiz sistem rolü."}), 400
    if target_role in {"SA", "ADMIN"}:
        return jsonify({"success": False, "message": "Sistem yöneticisi ve ADMIN hesapları bu ekrandan oluşturulamaz."}), 403
    # Zorunlu alan kontrolü: adsoyad, kullanici_adi ve sifre boş olamaz
    if not data.get("adsoyad") or not data.get("kullanici_adi") or not data.get("sifre"):
        return jsonify({"success": False, "message": "Ad Soyad, Kullanıcı Adı ve Şifre zorunludur."}), 400

    critical_log_id = None
    if target_role in {"SA", "ADMIN"}:
        try:
            critical_log_id = start_critical_action(
                "USER_SYSTEM_ROLE_CREATE",
                "Sistem rolünde kullanıcı oluşturma",
                risk_level="KRITIK",
                target_type="USER",
                before=None,
                after={"username": data.get("kullanici_adi"), "role": target_role},
            )
        except Exception:
            return _critical_failure("Sistem rolü oluşturma audit kaydı açılamadı; işlem durduruldu.")

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Veritabanı bağlantısı başarısız"}), 500

    try:
        cursor = conn.cursor()

        # Şifreyi güvenli hash'e çevir (werkzeug pbkdf2)
        hashed_password = generate_password_hash(data.get("sifre", ""))

        # Yeni kullanıcı INSERT sorgusu
        # Aktifmi = 1 → yeni kullanıcılar varsayılan olarak aktif eklenir
        query = """
        INSERT INTO Tbl_900_Kullanicilar
        (AdSoyad, KullaniciAdi, Sifre, YetkiKodu, Aktifmi, DepartmanID, `e-mail`, KayitTarihi)
        VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
        """
        values = (
            data.get("adsoyad"),                    # Ad Soyad
            data.get("kullanici_adi"),              # Kullanıcı Adı (login için kullanılır)
            hashed_password,                        # Hash'lenmiş şifre
            target_role,                              # Yetki kodu (varsayılan: USER)
            1,                                      # Aktifmi = 1 (aktif)
            data.get("departman_id") or None,       # Departman (boşsa NULL)
            data.get("email")                       # E-posta adresi
        )

        cursor.execute(query, values)
        conn.commit()

        # Yeni oluşan kullanıcının ID'sini al (log veya yanıt için)
        new_user_id = cursor.lastrowid
        if critical_log_id:
            finish_critical_action(critical_log_id, "TAMAMLANDI", approver_id=session.get("user_id"), after={"user_id": new_user_id, "role": target_role})

        return jsonify({
            "success": True,
            "message": "Kullanıcı başarıyla eklendi",
            "user_id": new_user_id
        })
    except Error as e:
        if critical_log_id:
            try:
                finish_critical_action(critical_log_id, "HATA", approver_id=session.get("user_id"), note="Kullanıcı oluşturma veritabanı hatası")
            except Exception:
                pass
        # Veritabanı hatası (örn. duplicate KullaniciAdi)
        return jsonify({"success": False, "message": "Sunucu hatası oluştu."}), 500
    finally:
        # Her durumda bağlantı kapatılır
        cursor.close()
        conn.close()


# --------------------------------------------------
# KULLANICI BİLGİLERİNİ GETİR (API)
# URL     : /admin/api/users/get/<user_id>
# METHOD  : GET
# ERIŞIM  : admin veya sa
# DÖNDÜRÜR: { success: bool, user: { ... } }
# KULLANIM: Güncelleme modalı açıldığında mevcut verileri forma yüklemek için
# --------------------------------------------------
@admin_bp.route("/api/users/get/<int:user_id>", methods=["GET"])
def api_get_user(user_id):
    # Yetki kontrolü
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Veritabanı bağlantısı başarısız"}), 500

    try:
        # dictionary=True: sütun adı → değer dict'i döner
        cursor = conn.cursor(dictionary=True)

        # Kullanıcıyı ID ile sorgula (şifre hariç tüm alanlar)
        cursor.execute("""
            SELECT
                User_Id,
                AdSoyad,
                KullaniciAdi,
                YetkiKodu,
                Aktifmi,
                DepartmanID,
                `e-mail` AS email
            FROM Tbl_900_Kullanicilar
            WHERE User_Id = %s
            LIMIT 1
        """, (user_id,))

        user = cursor.fetchone()

        # Kullanıcı bulunamadıysa 404 döndür
        if not user:
            return jsonify({"success": False, "message": "Kullanıcı bulunamadı"}), 404
        # GET işlemi şifre hash'ini döndürmez; ADMIN ve SA sistem hesaplarını
        # yalnızca görüntüleyebilir. Değişiklik ayrı ve sınırlı endpointlerdedir.
        return jsonify({"success": True, "user": user})

    except Error as e:
        return jsonify({"success": False, "message": "Sunucu hatası oluştu."}), 500
    finally:
        cursor.close()
        conn.close()


# --------------------------------------------------
# KULLANICI GÜNCELLE (API)
# URL     : /admin/api/users/update
# METHOD  : POST (JSON body)
# ERIŞIM  : admin veya sa
# BODY    : { user_id, adsoyad, kullanici_adi, yetki_kodu, departman_id, email, sifre (opsiyonel) }
# DÖNDÜRÜR: { success: bool, message: str }
# NOT     : Şifre boş gönderilirse değiştirilmez
# --------------------------------------------------
@admin_bp.route("/api/users/update", methods=["POST"])
def api_update_user():
    guard = _require_admin_write()
    if guard:
        return guard

    # JSON body'den veri al
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")

    # user_id zorunlu alan kontrolü
    if not user_id:
        return jsonify({"success": False, "message": "Kullanıcı ID gereklidir."}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Veritabanı bağlantısı başarısız"}), 500

    critical_log_id = None
    old_role = None
    new_role = normalize_role(data.get("yetki_kodu"))
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT User_Id, KullaniciAdi, YetkiKodu, Aktifmi FROM Tbl_900_Kullanicilar WHERE User_Id=%s LIMIT 1", (user_id,))
        target_user = cursor.fetchone()
        if not target_user:
            return jsonify({"success": False, "message": "Kullanıcı bulunamadı"}), 404
        old_role = normalize_role(target_user.get("YetkiKodu"))
        protected_mutation = _reject_system_account_mutation(target_role=old_role, message="Sistem hesapları genel kullanıcı düzenleme ekranından değiştirilemez.")
        if protected_mutation is not None:
            return protected_mutation
        new_role = new_role or old_role
        if old_role != new_role:
            if not can_assign_role(_current_role(), new_role, old_role):
                return jsonify({"success": False, "message": "Bu rol değişikliğine yetkiniz yok."}), 403
            critical_log_id = start_critical_action(
                "USER_ROLE_CHANGE",
                "Kullanıcı sistem rolü değişikliği",
                risk_level="KRITIK",
                target_user_id=int(user_id),
                target_type="USER",
                target_id=user_id,
                before={"role": old_role, "username": target_user.get("KullaniciAdi")},
                after={"role": new_role},
            )

        if data.get("sifre"):
            # Şifre gönderildiyse hash'le ve güncelle
            hashed_password = generate_password_hash(data.get("sifre"))
            query = """
            UPDATE Tbl_900_Kullanicilar
            SET AdSoyad=%s, KullaniciAdi=%s, Sifre=%s, YetkiKodu=%s,
                DepartmanID=%s, `e-mail`=%s
            WHERE User_Id=%s
            """
            values = (
                data.get("adsoyad"),
                data.get("kullanici_adi"),
                hashed_password,                    # Yeni hash'lenmiş şifre
                new_role,
                data.get("departman_id") or None,
                data.get("email"),
                user_id
            )
        else:
            # Şifre gönderilmediyse şifre alanı güncellenmez
            query = """
            UPDATE Tbl_900_Kullanicilar
            SET AdSoyad=%s, KullaniciAdi=%s, YetkiKodu=%s,
                DepartmanID=%s, `e-mail`=%s
            WHERE User_Id=%s
            """
            values = (
                data.get("adsoyad"),
                data.get("kullanici_adi"),
                new_role,
                data.get("departman_id") or None,
                data.get("email"),
                user_id
            )

        cursor.execute(query, values)
        conn.commit()
        if critical_log_id:
            finish_critical_action(critical_log_id, "TAMAMLANDI", approver_id=session.get("user_id"), after={"user_id": int(user_id), "role": new_role})

        return jsonify({"success": True, "message": "Kullanıcı başarıyla güncellendi"})
    except Error as e:
        if critical_log_id:
            try:
                finish_critical_action(critical_log_id, "HATA", approver_id=session.get("user_id"), note="Rol değişikliği veritabanı hatası")
            except Exception:
                pass
        return jsonify({"success": False, "message": "Sunucu hatası oluştu."}), 500
    finally:
        cursor.close()
        conn.close()


# --------------------------------------------------
# ADMIN KENDİ PAROLASINI DEĞİŞTİR (API)
# --------------------------------------------------
@admin_bp.route("/api/account/change-password", methods=["POST"])
def api_change_own_password():
    """Oturumdaki ADMIN hesabının mevcut parolayı doğrulayarak değişimi."""
    guard = _require_admin_write()
    if guard:
        return guard

    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password")
    new_password = data.get("new_password")
    confirm_password = data.get("confirm_password")
    if not all(isinstance(value, str) and value for value in (current_password, new_password, confirm_password)):
        return jsonify({"success": False, "message": "Mevcut parola, yeni parola ve doğrulama zorunludur."}), 400
    if new_password != confirm_password:
        return jsonify({"success": False, "message": "Yeni parola doğrulaması eşleşmiyor."}), 400
    if len(new_password) < 12:
        return jsonify({"success": False, "message": "Yeni parola en az 12 karakter olmalıdır."}), 400
    if new_password == current_password:
        return jsonify({"success": False, "message": "Yeni parola mevcut paroladan farklı olmalıdır."}), 400

    user_id = session.get("user_id") or session.get("User_Id")
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Veritabanı bağlantısı başarısız."}), 500
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT Sifre, KullaniciAdi, YetkiKodu FROM Tbl_900_Kullanicilar WHERE User_Id=%s LIMIT 1",
            (user_id,),
        )
        account = cursor.fetchone()
        if not account:
            return jsonify({"success": False, "message": "Bu parola akışı yalnızca ADMIN hesabı için kullanılabilir."}), 403
        if normalize_role(account.get("YetkiKodu")) != "ADMIN":
            return jsonify({"success": False, "message": "Bu parola akışı yalnızca ADMIN hesabı için kullanılabilir."}), 403

        stored_hash = str(account.get("Sifre") or "").strip()
        try:
            password_ok = check_password_hash(stored_hash, current_password)
        except (TypeError, ValueError):
            password_ok = False
        if not password_ok:
            return jsonify({"success": False, "message": "Mevcut parola doğrulanamadı."}), 400

        hashed_password = generate_password_hash(new_password)
        cursor.execute(
            """
            UPDATE Tbl_900_Kullanicilar
            SET Sifre=%s, BasarisizGirisSayisi=0, KilitBitisTarihi=NULL
            WHERE User_Id=%s
            """,
            (hashed_password, user_id),
        )
        conn.commit()
        # Audit kaydında parola veya hash tutulmaz.
        _safe_admin_audit("ADMIN_SELF_PASSWORD_CHANGE", "ADMIN hesabı kendi parolasını değiştirdi.")
        session.modified = True
        return jsonify({"success": True, "message": "Parolanız başarıyla değiştirildi."}), 200
    except Error:
        try:
            conn.rollback()
        except Exception:
            pass
        return jsonify({"success": False, "message": "Parola değişikliği sırasında sunucu hatası oluştu."}), 500
    finally:
        if cursor:
            cursor.close()
        conn.close()


# --------------------------------------------------
# KULLANICI AKTİF/PASİF YAP (API)
# URL     : /admin/api/users/toggle-status
# METHOD  : POST (JSON body)
# ERIŞIM  : admin veya sa
# BODY    : { user_id: int }
# DÖNDÜRÜR: { success: bool, message: str, new_status: int (0 veya 1) }
# ÖNEMLİ : Kullanıcı pasife alındığında (new_status=0) aktif oturumu
#           Tbl_900_AktifOturumlar tablosundan silinerek anında sistemden atılır.
#           Eğer bu tablo yoksa işlem yine de başarılı sayılır.
# --------------------------------------------------
@admin_bp.route("/api/users/toggle-status", methods=["POST"])
def api_toggle_user_status():
    guard = _require_admin_write()
    if guard:
        return guard

    # JSON body'den user_id al
    data = request.get_json(silent=True) or {}
    user_id = data.get("user_id")

    # user_id zorunlu alan kontrolü
    if not user_id:
        return jsonify({"success": False, "message": "Kullanıcı ID gereklidir."}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Veritabanı bağlantısı başarısız"}), 500

    critical_log_id = None
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT YetkiKodu, Aktifmi FROM Tbl_900_Kullanicilar WHERE User_Id=%s LIMIT 1", (user_id,))
        target_row = cursor.fetchone()
        if not target_row:
            return jsonify({"success": False, "message": "Kullanıcı bulunamadı"}), 404
        target_role = normalize_role(target_row[0])
        if target_role in {"SA", "ADMIN"}:
            return jsonify({"success": False, "message": "Sistem hesaplarının aktiflik durumu değiştirilemez."}), 403
        if int(user_id) == int(session.get("user_id") or 0) and target_role == "SA":
            return jsonify({"success": False, "message": "SA kendi hesabını pasife alamaz."}), 409
        if target_role in {"SA", "ADMIN"}:
            critical_log_id = start_critical_action(
                "SYSTEM_USER_STATUS_CHANGE",
                "Sistem kullanıcısı aktiflik değişikliği",
                risk_level="KRITIK",
                target_user_id=int(user_id), target_type="USER", target_id=user_id,
                before={"role": target_role, "active": int(target_row[1] or 0)},
                after={"role": target_role},
            )

        # Kullanıcının mevcut Aktifmi durumunu al
        try:
            cursor.execute("SELECT Aktifmi FROM Tbl_900_Kullanicilar WHERE User_Id=%s", (user_id,))
            result = cursor.fetchone()
        except Exception as e:
            return jsonify({"success": False, "message": f"Veritabanında Aktifmi sütunu bulunamadı. Lütfen veritabanı şemasını kontrol ediniz. Hata: {str(e)}"}), 500

        # Kullanıcı bulunamadıysa hata döndür
        if not result:
            return jsonify({"success": False, "message": "Kullanıcı bulunamadı"}), 404

        # Mevcut durum: 1=Aktif, 0=Pasif
        current_status = result[0]
        # Yeni durum: mevcut durumun tersi
        new_status = 0 if current_status == 1 else 1

        # Aktifmi alanını güncelle
        try:
            cursor.execute(
                "UPDATE Tbl_900_Kullanicilar SET Aktifmi=%s WHERE User_Id=%s",
                (new_status, user_id)
            )
        except Exception as e:
            return jsonify({"success": False, "message": f"Güncelleme sırasında hata oluştu (Aktifmi sütunu eksik olabilir): {str(e)}"}), 500
        conn.commit()
        if critical_log_id:
            finish_critical_action(critical_log_id, "TAMAMLANDI", approver_id=session.get("user_id"), after={"role": target_role, "active": new_status})

        # --------------------------------------------------
        # PASİF YAPILINCA ANINDA SİSTEMDEN AT
        # Kullanıcı pasife alındıysa (new_status=0):
        # Tbl_900_AktifOturumlar tablosundaki oturum kaydı silinerek
        # kullanıcı bir sonraki istekte login sayfasına yönlendirilir.
        # Flask session'ları server-side değil client-side olduğundan
        # oturum tablosu üzerinden kontrol yapılır.
        # --------------------------------------------------
        if new_status == 0:
            try:
                # Aktif oturum kaydını sil (tablo yoksa hata görmezden gelinir)
                cursor.execute(
                    "DELETE FROM Tbl_900_AktifOturumlar WHERE UserID=%s",
                    (user_id,)
                )
                conn.commit()
            except Exception:
                # Tablo yoksa veya hata olursa sessizce geç (kritik değil)
                pass

        return jsonify({
            "success" : True,
            "message" : "Durum güncellendi",
            "new_status": new_status  # 0=Pasif, 1=Aktif
        })
    except Error as e:
        if critical_log_id:
            try:
                finish_critical_action(critical_log_id, "HATA", approver_id=session.get("user_id"), note="Sistem hesabı durum değişikliği veritabanı hatası")
            except Exception:
                pass
        return jsonify({"success": False, "message": "Sunucu hatası oluştu."}), 500
    finally:
        cursor.close()
        conn.close()


# --------------------------------------------------
# ROL YÖNETİMİ SAYFASI
# URL     : /admin/roles
# ENDPOINT: admin.admin_roles
# --------------------------------------------------
@admin_bp.route("/roles")
def admin_roles():
    # ADMIN yönetebilir; SA aynı ekranı yalnızca görüntüleyebilir.
    if not check_admin_access():
        return redirect(url_for("admin.admin_dashboard"))
    
    try:
        from adminpanel.services.role_service import role_service
        page = request.args.get('page', 1, type=int)
        result = role_service.get_all_roles(page=page, per_page=10)

        # Normalize service output to the template's expected keys
        raw_roles = result.get('roles', []) or []
        roles = []
        for r in raw_roles:
            roles.append({
                'role_code': r.get('RoleCode') or r.get('role_code'),
                'role_name': r.get('RoleCode') or r.get('role_name') or r.get('RoleCode'),
                'description': r.get('description') or r.get('Description') or '-',
                'user_count': r.get('UserCount') or r.get('user_count') or 0,
                'created_at': r.get('created_at')
            })

        return render_template(
            "adminpanel/roles_management.html",
            roles=roles,
            page=result.get('page', 1),
            total_pages=result.get('total_pages', 1),
            total=result.get('total', 0),
            can_edit=is_full_admin_user(),
            read_only=not is_full_admin_user(),
        )
    except Exception as e:
        print(f"Hata: {str(e)}")
        return render_template(
            "adminpanel/roles_management.html",
            roles=[],
            page=1,
            total_pages=1,
            total=0,
            can_edit=is_full_admin_user(),
            read_only=not is_full_admin_user(),
        )

# --------------------------------------------------
# ROL KULLANICILARINI GETİR (API)
# --------------------------------------------------
@admin_bp.route("/api/roles/users/<role_code>")
def api_role_users(role_code):
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403
    
    try:
        from adminpanel.services.role_service import role_service
        result = role_service.get_role_users(role_code, per_page=100)
        return jsonify({"success": True, "users": result.get('users', [])})
    except Exception as e:
        return jsonify({"success": False, "message": "Sunucu hatası oluştu."}), 500


# --------------------------------------------------
# ROL CRUD API'LERI
# --------------------------------------------------
@admin_bp.route('/api/roles/create', methods=['POST'])
def api_create_role():
    guard = _require_admin_write()
    if guard:
        return guard

    data = request.get_json(silent=True) or {}
    role_code = normalize_role(data.get('role_code'))
    description = (data.get('description') or '').strip()[:255]
    if not role_code or role_code in {"SA", "ADMIN"}:
        return jsonify({"success": False, "message": "Geçerli bir özel rol kodu gerekli."}), 400
    try:
        audit_id = start_critical_action(
            "ROLE_CREATE", "Sistem rolü oluşturma", risk_level="YUKSEK",
            target_type="ROLE", target_id=role_code, after={"role": role_code},
        )
    except Exception:
        return _critical_failure("Rol oluşturma audit kaydı açılamadı; işlem durduruldu.")
    from adminpanel.services.role_service import role_service
    ok = role_service.create_role(role_code, description=description)
    finish_critical_action(audit_id, "TAMAMLANDI" if ok else "HATA", approver_id=session.get("user_id"), note=None if ok else "Rol servisi başarısız")
    return jsonify({"success": ok})


@admin_bp.route('/api/roles/rename', methods=['POST'])
def api_rename_role():
    guard = _require_admin_write()
    if guard:
        return guard

    data = request.get_json(silent=True) or {}
    old = normalize_role(data.get('old'))
    new = normalize_role(data.get('new'))
    description = (data.get('description') or '').strip()[:255]
    if not old or not new:
        return jsonify({"success": False, "message": "old ve new gerekli"}), 400
    if not can_change_role_definition(_current_role(), old, new):
        return jsonify({"success": False, "message": "Sistem rolleri yeniden adlandırılamaz; yalnızca operasyon rolleri değiştirilebilir."}), 409
    try:
        audit_id = start_critical_action(
            "ROLE_RENAME", "Sistem rolü yeniden adlandırma", risk_level="KRITIK",
            target_type="ROLE", target_id=old,
            before={"role": old}, after={"role": new},
        )
    except Exception:
        return _critical_failure("Rol değişikliği audit kaydı açılamadı; işlem durduruldu.")
    from adminpanel.services.role_service import role_service
    ok = role_service.rename_role(old, new, description=description if description else None)
    finish_critical_action(audit_id, "TAMAMLANDI" if ok else "HATA", approver_id=session.get("user_id"), after={"role": new})
    return jsonify({"success": ok})


@admin_bp.route('/api/roles/delete', methods=['POST'])
def api_delete_role():
    guard = _require_admin_write()
    if guard:
        return guard

    data = request.get_json(silent=True) or {}
    role_code = normalize_role(data.get('role_code'))
    target = normalize_role(data.get('target_role') or 'USER')
    if not role_code:
        return jsonify({"success": False, "message": "role_code gerekli"}), 400
    if role_code == "SA" or target == "SA":
        return jsonify({"success": False, "message": "SA rolü silinemez ve hedef rol olamaz."}), 409
    try:
        audit_id = start_critical_action(
            "ROLE_DELETE", "Sistem rolü silme", risk_level="KRITIK",
            target_type="ROLE", target_id=role_code,
            before={"role": role_code}, after={"target_role": target},
        )
    except Exception:
        return _critical_failure("Rol silme audit kaydı açılamadı; işlem durduruldu.")
    from adminpanel.services.role_service import role_service
    ok = role_service.delete_role(role_code, target_role=target)
    finish_critical_action(audit_id, "TAMAMLANDI" if ok else "HATA", approver_id=session.get("user_id"), after={"target_role": target})
    return jsonify({"success": ok})


@admin_bp.route('/api/roles/assign', methods=['POST'])
def api_assign_role():
    guard = _require_admin_write()
    if guard:
        return guard

    data = request.get_json(silent=True) or {}
    requested_user_ids = data.get('user_ids')
    role_code = normalize_role(data.get('role_code'))
    if not requested_user_ids or not isinstance(requested_user_ids, list) or not role_code:
        return jsonify({"success": False, "message": "user_ids (dizi) ve role_code gerekli"}), 400
    if role_code in {"SA", "ADMIN"}:
        return jsonify({"success": False, "message": "ADMIN, SA veya ADMIN sistem rolü atayamaz."}), 403

    from adminpanel.services.role_service import role_service
    if not role_service.is_valid_role_code(role_code):
        return jsonify({"success": False, "message": "Geçersiz sistem rolü."}), 400

    try:
        normalized_user_ids = list(dict.fromkeys(int(value) for value in requested_user_ids))
    except (TypeError, ValueError):
        return jsonify({"success": False, "message": "Geçersiz kullanıcı ID listesi."}), 400
    if not normalized_user_ids or any(value <= 0 for value in normalized_user_ids):
        return jsonify({"success": False, "message": "Geçersiz kullanıcı ID listesi."}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Veritabanı bağlantısı başarısız."}), 500
    cursor = None
    try:
        cursor = conn.cursor(dictionary=True)
        placeholders = ",".join(["%s"] * len(normalized_user_ids))
        cursor.execute(
            f"SELECT User_Id, YetkiKodu FROM Tbl_900_Kullanicilar WHERE User_Id IN ({placeholders})",
            tuple(normalized_user_ids),
        )
        target_rows = cursor.fetchall()
    except Error:
        return jsonify({"success": False, "message": "Kullanıcı rolü doğrulanamadı."}), 500
    finally:
        if cursor:
            cursor.close()
        conn.close()

    found_ids = {int(row.get("User_Id")) for row in target_rows}
    if found_ids != set(normalized_user_ids):
        return jsonify({"success": False, "message": "Kullanıcılardan biri bulunamadı."}), 404
    if any(normalize_role(row.get("YetkiKodu")) in {"SA", "ADMIN"} for row in target_rows):
        return jsonify({"success": False, "message": "Sistem hesaplarının rolü bu ekrandan değiştirilemez."}), 403

    try:
        audit_id = start_critical_action(
            "ROLE_ASSIGN", "Kullanıcılara sistem rolü atama", risk_level="KRITIK",
            target_type="USER_LIST", target_id=','.join(str(value) for value in normalized_user_ids)[:100],
            after={"role": role_code, "user_ids": normalized_user_ids},
        )
    except Exception:
        return _critical_failure("Rol atama audit kaydı açılamadı; işlem durduruldu.")
    ok = role_service.assign_role_to_users(normalized_user_ids, role_code)
    finish_critical_action(audit_id, "TAMAMLANDI" if ok else "HATA", approver_id=session.get("user_id"), after={"role": role_code})
    return jsonify({"success": ok})


@admin_bp.route('/api/roles/list', methods=['GET'])
def api_roles_list():
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403
    try:
        from adminpanel.services.role_service import role_service
        result = role_service.get_all_roles(page=1, per_page=1000)
        # extract role codes
        roles = [r['RoleCode'] for r in result.get('roles', [])]
        return jsonify({"success": True, "roles": roles})
    except Exception as e:
        return jsonify({"success": False, "message": "Sunucu hatası oluştu."}), 500


# --------------------------------------------------
# SİSTEM LOGLARI SAYFASI
# URL     : /admin/logs
# ENDPOINT: admin.admin_logs
# --------------------------------------------------
@admin_bp.route("/logs")
def admin_logs():
    # Yetkisiz kullanıcıyı ERP dashboard'a yönlendir
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))

    return render_template("adminpanel/system_logs.html")


# --------------------------------------------------
# KİLİTLİ HESAPLAR SAYFASI
# URL     : /admin/locked-users
# ENDPOINT: admin.admin_locked_users
# --------------------------------------------------
@admin_bp.route("/locked-users")
def admin_locked_users():
    # Yetkisiz kullanıcıyı ERP dashboard'a yönlendir
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))
    
    try:
        from adminpanel.services.locked_accounts_service import locked_accounts_service
        page = request.args.get('page', 1, type=int)
        current_user = {
            'user_id': session.get('user_id'),
            'yetki_kodu': session.get('YetkiKodu')
        }
        result = locked_accounts_service.get_locked_accounts(page=page, per_page=10, current_user=current_user)
        
        return render_template(
            "adminpanel/locked_accounts.html",
            locked_accounts=result.get('locked_accounts', []),
            page=result.get('page', 1),
            total_pages=result.get('total_pages', 1),
            total=result.get('total', 0),
            current_user=current_user,
            can_edit=is_full_admin_user(),
            read_only=not is_full_admin_user(),
        )
    except Exception as e:
        return "Sunucu hatası oluştu.", 500
        return render_template(
            "adminpanel/locked_accounts.html", 
            locked_accounts=[], 
            page=1, 
            total_pages=1, 
            total=0
        )


# --------------------------------------------------
# SİSTEM AYARLARI SAYFASI
# URL     : /admin/settings
# ENDPOINT: admin.admin_settings
# --------------------------------------------------
@admin_bp.route("/settings")
def admin_settings():
    # Yetkisiz kullanıcıyı ERP dashboard'a yönlendir
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))

    return render_template("adminpanel/system_settings.html")


# ==================================================
# DENETIM MASASI (AUDIT LOGS)
# ==================================================
@admin_bp.route("/audit-logs")
def audit_logs():
    """
    Sistem loglarını (Tbl_900_Log) gösteren denetim masası.
    Kullanıcı rolüne göre filtreleme yapılır:
    - SA: Tüm logları görebilir
    - ADMIN: Sadece aynı departmandaki ve kendi işlemlerini görebilir
    - Diğer: Sadece kendi işlemlerini görebilir
    """
    # Yetki kontrolü: Sadece SA ve ADMIN görebilir
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))
    
    from adminpanel.services.log_service import LogService
    
    # Sayfa numarası
    page = request.args.get('page', 1, type=int)
    limit = 50
    offset = (page - 1) * limit
    
    # Filtreler
    filters = {}
    if request.args.get('user_id'):
        filters['user_id'] = request.args.get('user_id')
    if request.args.get('modul'):
        filters['modul'] = request.args.get('modul')
    if request.args.get('islem_tipi'):
        filters['islem_tipi'] = request.args.get('islem_tipi')
    
    # Mevcut kullanıcı bilgisi
    current_user = {
        'user_id': session.get('user_id'),
        'yetki_kodu': session.get('YetkiKodu'),
        'departman_id': session.get('departman_id')
    }
    
    # Logları çek
    result = LogService.get_system_logs(
        limit=limit, 
        offset=offset, 
        filters=filters,
        current_user=current_user
    )
    
    # Filtre combobox verileri
    all_users = get_users_with_departments()
    modules = ["Giriş", "Kullanıcı", "Stok", "Fason", "Rapor", "Ayarlar", "Admin"]
    action_types = ["Giriş", "Çıkış", "Ekleme", "Güncelleme", "Silme", "Hata"]
    
    total_pages = (result['total'] + limit - 1) // limit
    
    return render_template(
        "adminpanel/audit_logs.html",
        logs=result['logs'],
        total=result['total'],
        page=page,
        total_pages=total_pages,
        all_users=all_users,
        modules=modules,
        action_types=action_types
    )


# ==================================================
# KRİTİK OLAY YÖNETİMİ
# ==================================================
@admin_bp.route("/critical-events")
def critical_events():
    """
    Kritik olayları (Tbl_900_CriticalEvent) gösteren alarm merkezi.
    Kullanıcı rolüne göre filtrelede yapılır:
    - SA: Tüm kritik olayları görebilir
    - ADMIN: Sadece aynı departmandaki ve kendi işlemlerini görebilir  
    - Diğer: Sadece kendi işlemlerini görebilir
    """
    # Kritik olay merkezi yalnızca SA tarafından yönetilir.
    if not is_sa_user():
        return redirect(url_for("admin.admin_dashboard"))
    
    from adminpanel.services.critical_event_service import CriticalEventService
    
    page = request.args.get('page', 1, type=int)
    limit = 50
    offset = (page - 1) * limit
    
    # Filtreler
    filters = {}
    if request.args.get('incelendi'):
        filters['incelendi'] = int(request.args.get('incelendi'))
    if request.args.get('event_tipi'):
        filters['event_tipi'] = request.args.get('event_tipi')
    
    # Mevcut kullanıcı bilgisi
    current_user = {
        'user_id': session.get('user_id'),
        'yetki_kodu': session.get('YetkiKodu'),
        'departman_id': session.get('departman_id')
    }
    
    result = CriticalEventService.get_critical_events(
        limit=limit, 
        offset=offset, 
        filters=filters,
        current_user=current_user
    )
    unreviewed_count = CriticalEventService.get_unreviewed_count(current_user=current_user)
    
    total_pages = (result['total'] + limit - 1) // limit
    
    return render_template(
        "adminpanel/critical_events.html",
        events=result['events'],
        total=result['total'],
        unreviewed_count=unreviewed_count,
        page=page,
        total_pages=total_pages
    )


# ==================================================
# KRİTİK OLAY İNCELEME API
# ==================================================
@admin_bp.route("/api/critical-events/review", methods=["POST"])
def review_critical_event():
    """
    Kritik olayı incelendi olarak işaretler ve SA/ADMIN notu kaydeder.
    Yetki kontrolü yapılır:
    - SA: Tüm olayları inceleyebilir
    - ADMIN: Sadece kendi departmanını ve kendi işlemlerini inceleyebilir
    """
    if not is_sa_user():
        return jsonify({"success": False, "message": "Kritik olay incelemesi yalnızca SA tarafından yapılabilir."}), 403
    
    from adminpanel.services.critical_event_service import CriticalEventService
    
    data = request.get_json(silent=True) or {}
    event_id = data.get('event_id')
    sa_islem = data.get('sa_islem', '')
    
    if not event_id:
        return jsonify({"success": False, "message": "Event ID gerekli"}), 400
    
    # ======================================
    # ADMIN İÇİN YETKİ KONTROLÜ
    # ======================================
    if session.get("YetkiKodu") == "ADMIN":
        # Olayın sahibinin YetkiKodu'sunu kontrol et
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("""
                SELECT k.YetkiKodu
                FROM Tbl_900_CriticalEvent ce
                LEFT JOIN Tbl_900_Log l ON ce.LogID = l.LogID
                LEFT JOIN Tbl_900_Kullanicilar k ON l.UserID = k.User_Id
                WHERE ce.EventID = %s
            """, (event_id,))
            
            event = cursor.fetchone()
            
            if not event:
                cursor.close()
                return jsonify({"success": False, "message": "Olay bulunamadı"}), 404
            
            # Sadece USER rolündeki olayları inceleyebilir (veya kendi işlemleri)
            if event['YetkiKodu'] != 'USER' and event['UserID'] != session.get('user_id'):
                cursor.close()
                conn.close()
                return jsonify({
                    "success": False, 
                    "message": "Sadece USER rolündeki olayları müdahale edebilirsiniz"
                }), 403
            
            cursor.close()
            conn.close()
        
        except Error as e:
            print(f"[REVIEW_EVENT] Yetki kontrolü hatası: {e}")
            if conn:
                conn.close()
            return jsonify({"success": False, "message": "Yetki kontrolü sırasında hata"}), 500
    
    # ======================================
    # INCELEME IŞLEMINI GERÇEKLEŞTIR
    # ======================================
    success = CriticalEventService.mark_event_as_reviewed(event_id, sa_islem)
    
    return jsonify({
        "success": success, 
        "message": "Olay incelendi olarak işaretlendi" if success else "Hata oluştu"
    })


# ==================================================
# KRİTİK OLAY DETAYLARI API
# ==================================================
@admin_bp.route("/api/critical-events/<int:event_id>/details", methods=["GET"])
def get_critical_event_details(event_id):
    """
    Belirli bir kritik olayın detaylarını döndürür.
    Yetki kontrolü yapılır:
    - SA: Tüm olayları görebilir
    - ADMIN: Sadece kendi departmanını ve kendi işlemlerini görebilir
    """
    if not is_sa_user():
        return jsonify({"success": False, "message": "Kritik olay detayları yalnızca SA tarafından görüntülenebilir."}), 403
    
    from adminpanel.services.critical_event_service import CriticalEventService
    
    # Mevcut kullanıcı bilgisi
    current_user = {
        'user_id': session.get('user_id'),
        'yetki_kodu': session.get('YetkiKodu'),
        'departman_id': session.get('departman_id')
    }
    
    # ======================================
    # ADMIN İÇİN YETKİ KONTROLÜ
    # ======================================
    if session.get("YetkiKodu") == "ADMIN":
        # Olayın sahibinin YetkiKodu'sunu kontrol et
        conn = None
        try:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            
            cursor.execute("""
                SELECT k.YetkiKodu, l.UserID
                FROM Tbl_900_CriticalEvent ce
                LEFT JOIN Tbl_900_Log l ON ce.LogID = l.LogID
                LEFT JOIN Tbl_900_Kullanicilar k ON l.UserID = k.User_Id
                WHERE ce.EventID = %s
            """, (event_id,))
            
            event = cursor.fetchone()
            
            if not event:
                cursor.close()
                return jsonify({"success": False, "message": "Olay bulunamadı"}), 404
            
            # Sadece USER rolündeki olayları görebilir (veya kendi işlemleri)
            if event['YetkiKodu'] != 'USER' and event['UserID'] != session.get('user_id'):
                cursor.close()
                conn.close()
                return jsonify({
                    "success": False, 
                    "message": "Sadece USER rolündeki olayları görüntüleyebilirsiniz"
                }), 403
            
            cursor.close()
            conn.close()
        
        except Error as e:
            print(f"[EVENT_DETAILS] Yetki kontrolü hatası: {e}")
            if conn:
                conn.close()
            return jsonify({"success": False, "message": "Yetki kontrolü sırasında hata"}), 500
    
    # ======================================
    # OLAY DETAYLARINI AL
    # ======================================
    event_details = CriticalEventService.get_event_details(event_id, current_user)
    
    if not event_details:
        return jsonify({"success": False, "message": "Olay bulunamadı"}), 404
    
    return jsonify({
        "success": True,
        "event": event_details
    })


# ==================================================
# KULLANICI BAZLI İZİN YÖNETİMİ
# ==================================================
@admin_bp.route('/user-permissions')
def user_permissions():
    if not check_admin_access():
        return redirect(url_for('admin.admin_dashboard'))
    from services.permission_service import get_user_permission_matrix

    users = [user for user in get_users_with_departments() if not _is_system_user_record(user)]
    selected_user_id = request.args.get('user_id', type=int)
    selected_user = next((user for user in users if int(user.get('User_Id') or 0) == selected_user_id), None)
    matrix = get_user_permission_matrix(
        selected_user_id,
        (selected_user.get('KullaniciAdi'), selected_user.get('YetkiKodu')) if selected_user else (),
    ) if selected_user_id and selected_user else []
    return render_template(
        'adminpanel/user_permissions.html',
        users=users,
        selected_user_id=selected_user_id,
        matrix=matrix,
        can_edit=is_full_admin_user(),
        read_only=not is_full_admin_user(),
    )


@admin_bp.route('/api/user-permissions/<int:user_id>', methods=['GET'])
def api_get_user_permissions(user_id):
    if not check_admin_access():
        return jsonify({'success': False, 'error': 'Yetkisiz erişim.'}), 403
    from services.permission_service import get_user_permission_matrix

    users = [user for user in get_users_with_departments() if not _is_system_user_record(user)]
    selected_user = next((user for user in users if int(user.get('User_Id') or 0) == user_id), None)
    if not selected_user:
        return jsonify({'success': False, 'error': 'Kullanıcı bulunamadı.'}), 404
    matrix = get_user_permission_matrix(user_id, (selected_user.get('KullaniciAdi'), selected_user.get('YetkiKodu')))
    return jsonify({'success': True, 'user': {'User_Id': user_id, 'AdSoyad': selected_user.get('AdSoyad'), 'KullaniciAdi': selected_user.get('KullaniciAdi')}, 'matrix': matrix})


@admin_bp.route('/api/user-permissions/update', methods=['POST'])
def api_update_user_permission():
    guard = _require_admin_write()
    if guard:
        return guard
    from services.permission_service import update_user_permission

    data = request.get_json(silent=True) or {}
    try:
        user_id = int(data.get('user_id'))
    except (TypeError, ValueError):
        user_id = 0
    if user_id <= 0 or not isinstance(data.get('permissions'), dict):
        return jsonify({'success': False, 'error': 'Kullanıcı ve izin bilgisi zorunludur.'}), 400
    users = [user for user in get_users_with_departments() if not _is_system_user_record(user)]
    if not any(int(user.get('User_Id') or 0) == user_id for user in users):
        return jsonify({'success': False, 'error': 'Kullanıcı bulunamadı.'}), 404
    try:
        audit_id = start_critical_action(
            "USER_PERMISSION_CHANGE", "Kullanıcı işlem yetkisi değişikliği", risk_level="YUKSEK",
            target_user_id=user_id, target_type="USER", target_id=user_id,
            after={"module": data.get('module_code'), "permissions": data.get('permissions')},
        )
    except Exception:
        return _critical_failure("Yetki değişikliği audit kaydı açılamadı; işlem durduruldu.")
    result = update_user_permission(
        user_id,
        data.get('module_code'),
        data.get('permissions'),
        session.get('user_id') or session.get('User_Id'),
    )
    finish_critical_action(
        audit_id,
        "TAMAMLANDI" if result.get('success') else "HATA",
        approver_id=session.get('user_id'),
        after={"module": data.get('module_code'), "success": bool(result.get('success'))},
    )
    return jsonify(result), 200 if result.get('success') else 400


# ==================================================
# YETKİ MATRİSİ YÖNETİMİ
# ==================================================
@admin_bp.route("/permission-matrix")
def permission_matrix():
    """Eski adresi yeni kullanıcı bazlı izin ekranına yönlendirir."""
    return redirect(url_for('admin.user_permissions'))


# ==================================================
# YETKİ GÜNCELLEME API
# ==================================================
@admin_bp.route("/api/permissions/update", methods=["POST"])
def update_permission():
    """
    Yetki matrisini günceller.
    """
    guard = _require_admin_write()
    if guard:
        return guard
    
    from adminpanel.services.permission_service import PermissionService
    
    data = request.get_json(silent=True) or {}
    permission_id = data.get('permission_id')
    
    success = PermissionService.update_permission(
        permission_id,
        data.get('goruntule', 0),
        data.get('ekle', 0),
        data.get('guncelle', 0),
        data.get('sil', 0),
        data.get('export', 0),
        data.get('rapor', 0)
    )
    
    return jsonify({"success": success, "message": "Yetki güncellendi" if success else "Hata oluştu"})


# ==================================================
# SİSTEM AYARLARI
# ==================================================
@admin_bp.route("/system-config")
def system_config():
    """
    Sistem konfigürasyonlarını (Tbl_900_SystemConfig) gösteren ve düzenlemeye izin veren sayfa.
    """
    # ADMIN ve SA ayarları görüntüleyebilir; kritik güncelleme API’si SA-only’dir.
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))
    
    from adminpanel.services.config_service import ConfigService
    
    page = request.args.get('page', 1, type=int)
    limit = 50
    offset = (page - 1) * limit
    
    result = ConfigService.get_config_list(limit=limit, offset=offset)
    total_pages = (result['total'] + limit - 1) // limit
    
    # Tüm ayarları al ve settings objesi oluştur
    all_configs = ConfigService.get_all_configs()
    
    # Settings objesi oluştur (template'in beklediği format)
    class Settings:
        def __init__(self, configs):
            self.site_title = configs.get('site_title', 'Parazit ERP')
            self.company_name = configs.get('company_name', '')
            self.default_language = configs.get('default_language', 'tr')
            self.timezone = configs.get('timezone', 'Europe/Istanbul')
            self.maintenance_mode = configs.get('maintenance_mode', 'false').lower() == 'true'
            self.session_timeout = int(configs.get('session_timeout', 30))
            self.password_min_length = int(configs.get('password_min_length', 8))
            self.max_login_attempts = int(configs.get('max_login_attempts', 5))
            self.two_factor_auth = configs.get('two_factor_auth', 'false').lower() == 'true'
    
    settings = Settings(all_configs)
    
    # Versiyon Bilgisi
    system_version = "v1.0.36"
    
    return render_template(
        "adminpanel/system_config.html",
        configs=result['configs'],
        settings=settings,
        total=result['total'],
        page=page,
        total_pages=total_pages,
        system_version=system_version,
        smtp_config=get_public_config(),
        backups=list_backups(),
        table_status=get_table_status(),
        can_edit=is_full_admin_user(),
        read_only=not is_full_admin_user(),
    )


# ==================================================
# MERKEZİ TANIMLAR
# ==================================================
@admin_bp.route("/definitions")
def admin_definitions():
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))
    from cari.services import get_lookup_definitions
    return render_template(
        "adminpanel/definitions.html",
        definitions=get_lookup_definitions(include_option_rows=True),
        can_edit=is_full_admin_user(),
        read_only=not is_full_admin_user(),
    )


@admin_bp.route("/api/definitions/<lookup_key>", methods=["GET"])
def api_definition_rows(lookup_key):
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403
    from cari.services import get_lookup_data
    result = get_lookup_data(lookup_key)
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@admin_bp.route("/api/definitions/<lookup_key>", methods=["POST"])
def api_definition_create(lookup_key):
    guard = _require_admin_write()
    if guard:
        return guard
    from cari.services import create_lookup_row
    result = create_lookup_row(lookup_key, request.get_json(silent=True) or {})
    if result.get("success"):
        _safe_admin_audit("DEFINITION_CREATE", "Tanım eklendi: %s" % str(lookup_key)[:80])
    status = 201 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@admin_bp.route("/api/definitions/<lookup_key>/<path:row_id>", methods=["PUT"])
def api_definition_update(lookup_key, row_id):
    guard = _require_admin_write()
    if guard:
        return guard
    from cari.services import update_lookup_row
    result = update_lookup_row(lookup_key, row_id, request.get_json(silent=True) or {})
    if result.get("success"):
        _safe_admin_audit("DEFINITION_UPDATE", "Tanım güncellendi: %s/%s" % (str(lookup_key)[:60], str(row_id)[:60]))
    status = 200 if result.get("success") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


@admin_bp.route("/api/definitions/<lookup_key>/<path:row_id>", methods=["DELETE"])
def api_definition_delete(lookup_key, row_id):
    guard = _require_admin_write()
    if guard:
        return guard
    from cari.services import delete_lookup_row
    result = delete_lookup_row(lookup_key, row_id)
    if result.get("success"):
        _safe_admin_audit("DEFINITION_DELETE", "Tanım silindi: %s/%s" % (str(lookup_key)[:60], str(row_id)[:60]))
    status = 200 if result.get("success") else 409 if result.get("related_count") else 400
    return jsonify({"success": bool(result.get("success")), **result}), status


# ==================================================
# YEDEKLEME API'LERİ
# ==================================================
@admin_bp.route("/api/backup/create", methods=["POST"])
def api_backup_create():
    guard = _require_admin_write()
    if guard:
        return guard
    from adminpanel.services.backup_service import BackupError, create_backup
    try:
        audit_id = start_critical_action(
            "DATABASE_BACKUP_CREATE", "Veritabanı yedeği oluşturma", risk_level="YUKSEK",
            target_type="BACKUP", after={"requested": True},
        )
        backup = create_backup()
        finish_critical_action(audit_id, "TAMAMLANDI", approver_id=session.get("user_id"), after={"name": backup["name"], "size": backup.get("size")})
        _safe_admin_audit("DATABASE_BACKUP_CREATE", "Veritabanı yedeği oluşturuldu: %s" % backup["name"])
        return jsonify({"success": True, "backup": backup}), 201
    except BackupError as exc:
        return jsonify({"success": False, "message": str(exc)}), 400
    except Exception:
        return _critical_failure("Yedek oluşturma audit kaydı veya işlemi başarısız; işlem durduruldu.")


@admin_bp.route("/api/backup/delete", methods=["POST"])
def api_backup_delete():
    guard = _require_admin_write()
    if guard:
        return guard
    from adminpanel.services.backup_service import BackupError, delete_backup
    filename = (request.get_json(silent=True) or {}).get("filename")
    try:
        audit_id = start_critical_action(
            "DATABASE_BACKUP_DELETE", "Veritabanı yedeği silme", risk_level="KRITIK",
            target_type="BACKUP", target_id=str(filename)[:100],
            before={"filename": filename}, after=None,
        )
        delete_backup(filename)
        finish_critical_action(audit_id, "TAMAMLANDI", approver_id=session.get("user_id"), after={"deleted": True, "filename": filename})
        _safe_admin_audit("DATABASE_BACKUP_DELETE", "Veritabanı yedeği silindi: %s" % str(filename)[:180])
        return jsonify({"success": True, "message": "Yedek silindi."})
    except BackupError as exc:
        return jsonify({"success": False, "message": str(exc)}), 400
    except Exception:
        return _critical_failure("Yedek silme audit kaydı veya işlemi başarısız; işlem durduruldu.")


@admin_bp.route("/backup/download/<path:filename>")
def download_backup(filename):
    if not is_sa_user():
        return redirect(url_for("admin.admin_dashboard"))
    from adminpanel.services.backup_service import BackupError, get_backup_path
    try:
        path = get_backup_path(filename)
    except BackupError:
        return jsonify({"success": False, "message": "Yedek dosyası bulunamadı."}), 404
    return send_file(path, as_attachment=True, download_name=path.name, mimetype="application/sql")


# ==================================================
# SİSTEM AYARI GÜNCELLEME API
# ==================================================
@admin_bp.route("/api/config/update", methods=["POST"])
def update_config():
    """
    Sistem konfigürasyonunu günceller.
    """
    guard = _require_admin_write()
    if guard:
        return guard
    
    from adminpanel.services.config_service import ConfigService
    
    data = request.get_json(silent=True) or {}
    config_id = data.get('config_id')
    value = data.get('value')
    
    if not config_id or value is None:
        return jsonify({"success": False, "message": "Gerekli alanlar eksik"}), 400
    
    success = ConfigService.update_config(config_id, value)
    
    return jsonify({"success": success, "message": "Konfigürasyon güncellendi" if success else "Hata oluştu"})


# ==================================================
# MAIL DESK SMTP YAPILANDIRMA API'LERİ
# ==================================================
@admin_bp.route("/api/mail/config", methods=["GET"])
def api_mail_config():
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403
    config = get_public_config()
    config["success"] = True
    return jsonify(config), 200


@admin_bp.route("/api/mail/config", methods=["POST"])
def api_save_mail_config():
    guard = _require_admin_write()
    if guard:
        return guard
    data = request.get_json(silent=True) or {}
    try:
        result = save_config(data, session.get("user_id") or session.get("User_Id"))
    except MailConfigError as exc:
        return jsonify({"success": False, "message": str(exc)}), 400
    if not result.get("success"):
        return jsonify({"success": False, "message": result.get("error", "SMTP ayarı kaydedilemedi.")}), 400
    _safe_admin_audit(
        "MAIL_SMTP_CONFIG_UPDATE",
        "SMTP profil ayarları güncellendi: host=%s, port=%s, mode=%s, secretUpdated=%s" %
        (result.get("host"), result.get("port"), result.get("securityMode"), result.get("secretUpdated")),
    )
    result.pop("password", None)
    return jsonify({"success": True, "message": "SMTP ayarları kaydedildi.", "config": result}), 200


@admin_bp.route("/api/mail/test-connection", methods=["POST"])
def api_test_mail_connection():
    guard = _require_admin_write()
    if guard:
        return guard
    if _smtp_test_rate_limited():
        return jsonify({"success": False, "message": "SMTP testi için kısa süre bekleyin."}), 429
    data = request.get_json(silent=True) or {}
    try:
        candidate = build_candidate_config(data)
        result = SmtpMailProvider(candidate).test_connection()
        record_test_result(candidate.get("mailConfigID"), True, result.get("message", "Başarılı"))
        _safe_admin_audit(
            "MAIL_SMTP_CONNECTION_TEST",
            "SMTP bağlantı testi başarılı: host=%s, port=%s, mode=%s" %
            (candidate.get("host"), candidate.get("port"), candidate.get("securityMode")),
        )
        return jsonify(result), 200
    except (MailConfigError, MailProviderError) as exc:
        message = str(exc)[:500]
        record_test_result(data.get("mailConfigID"), False, message)
        _safe_admin_audit("MAIL_SMTP_CONNECTION_TEST_FAILED", "SMTP bağlantı testi başarısız: %s" % message)
        return jsonify({"success": False, "message": message}), 400


@admin_bp.route("/api/mail/send-test", methods=["POST"])
def api_send_test_mail():
    guard = _require_admin_write()
    if guard:
        return guard
    if _smtp_test_rate_limited():
        return jsonify({"success": False, "message": "Test e-postası için kısa süre bekleyin."}), 429
    data = request.get_json(silent=True) or {}
    try:
        target = validate_email(data.get("targetAddress"), "Test alıcısı")
        if not target:
            raise MailConfigError("Test alıcısı zorunludur.")
        candidate = build_candidate_config(data)
        provider = SmtpMailProvider(candidate)
        result = provider.send(
            subject="Parazit ERP SMTP bağlantı testi",
            body_text="Bu ileti Parazit ERP Admin Dashboard SMTP bağlantı testi tarafından gönderilmiştir.",
            recipients=[{"type": "TO", "address": target}],
        )
        record_test_result(candidate.get("mailConfigID"), True, "Test e-postası gönderildi.")
        _safe_admin_audit("MAIL_SMTP_TEST_MESSAGE_SENT", "SMTP test e-postası gönderildi: target=%s" % target)
        return jsonify({"success": True, "message": "Test e-postası gönderildi.", "provider": result.get("provider")}), 200
    except (MailConfigError, MailProviderError) as exc:
        message = str(exc)[:500]
        _safe_admin_audit("MAIL_SMTP_TEST_MESSAGE_FAILED", "SMTP test e-postası başarısız: %s" % message)
        return jsonify({"success": False, "message": message}), 400


# ==================================================
# VERİ DEĞİŞİKLİĞİ AUDIT KAYITLARI
# ==================================================
@admin_bp.route("/data-audit")
def data_audit():
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))
    from adminpanel.services.data_audit_service import DataAuditService
    page = request.args.get("page", 1, type=int)
    page = max(page, 1)
    limit = 50
    filters = {
        "user_id": request.args.get("user_id", "").strip(),
        "table_name": request.args.get("table_name", "").strip(),
        "operation": request.args.get("operation", "").strip(),
        "date_from": request.args.get("date_from", "").strip(),
        "date_to": request.args.get("date_to", "").strip(),
    }
    result = DataAuditService.get_logs(limit=limit, offset=(page - 1) * limit, filters=filters)
    total_pages = max((result["total"] + limit - 1) // limit, 1)
    return render_template(
        "adminpanel/data_audit.html",
        logs=result["logs"], total=result["total"], page=page,
        total_pages=total_pages, filters=filters,
    )


# ==================================================
# KİLİTLİ HESAPLAR API'LERİ
# ==================================================
@admin_bp.route("/api/locked-accounts/unlock", methods=["POST"])
def api_unlock_account():
    """
    Kilitli bir hesabı açar (Aktifmi = 1 yapar). Yalnız ADMIN kullanabilir.
    """
    guard = _require_admin_write()
    if guard:
        return guard
    
    from adminpanel.services.locked_accounts_service import locked_accounts_service
    
    data = request.get_json(silent=True) or {}
    user_id = data.get('user_id')
    
    if not user_id:
        return jsonify({"success": False, "message": "Kullanıcı ID gerekli"}), 400
    
    # Yetki kontrolü
    current_user = {
        'user_id': session.get('user_id'),
        'yetki_kodu': session.get('YetkiKodu')
    }
    
    # Hesap bilgilerini kontrol et
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT YetkiKodu FROM Tbl_900_Kullanicilar WHERE User_Id = %s", (user_id,))
        account = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if account:
            can_unlock = False
            if current_user['yetki_kodu'] == 'SA':
                can_unlock = True
            elif current_user['yetki_kodu'] == 'ADMIN':
                can_unlock = (account['YetkiKodu'] == 'USER' or account['User_Id'] == current_user['user_id'])
            
            if not can_unlock:
                return jsonify({"success": False, "message": "Bu hesabı açma yetkiniz yok"}), 403
    
    result = locked_accounts_service.unlock_account(user_id)
    return jsonify(result)


@admin_bp.route("/api/locked-accounts/attempts")
def api_get_failed_attempts():
    """
    Bir kullanıcının başarısız giriş denemelerini getirir.
    Yetki kontrolü yapılır.
    """
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403
    
    from adminpanel.services.locked_accounts_service import locked_accounts_service
    
    user_id = request.args.get('user_id', type=int)
    
    if not user_id:
        return jsonify({"success": False, "message": "Kullanıcı ID gerekli"}), 400
    
    # Yetki kontrolü
    current_user = {
        'user_id': session.get('user_id'),
        'yetki_kodu': session.get('YetkiKodu')
    }
    
    # Hesap bilgilerini kontrol et
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT YetkiKodu FROM Tbl_900_Kullanicilar WHERE User_Id = %s", (user_id,))
        account = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if account:
            can_view = False
            if current_user['yetki_kodu'] == 'SA':
                can_view = True
            elif current_user['yetki_kodu'] == 'ADMIN':
                can_view = (account['YetkiKodu'] == 'USER' or account['User_Id'] == current_user['user_id'])
            
            if not can_view:
                return jsonify({"success": False, "message": "Bu hesap için yetkiniz yok"}), 403
    
    attempts = locked_accounts_service.get_failed_login_attempts(user_id)
    return jsonify({"success": True, "attempts": attempts})
