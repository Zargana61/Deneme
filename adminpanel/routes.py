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
from flask import render_template, session, redirect, url_for, request, jsonify
# Admin blueprint ana nesnesi (adminpanel/__init__.py'de tanımlı)
from . import admin_bp
# Veritabanı bağlantısı için merkezi fonksiyon
from database import get_db_connection
# MySQL hata sınıfı: try/except bloklarında hata yakalamak için
from mysql.connector import Error
# Şifre hash'leme: yeni kullanıcı eklerken veya şifre güncellenirken kullanılır
from werkzeug.security import generate_password_hash
# datetime: kayıt tarihi gibi zaman damgaları için
from datetime import datetime


def check_admin_access():
    """
    Admin paneline erişim kontrolü yapar.
    Sadece SA (YetkiKodu boş) ve ADMIN (YetkiKodu='ADMIN') kullanıcılarına izin verir.
    
    Returns:
        bool: Erişim izni varsa True, yoksa False
    """
    kullanici_adi = session.get("kullanici_adi", "").lower()
    yetki_kodu = session.get("YetkiKodu", "")
    
    # SA kontrolü: YetkiKodu boş veya 'sa' kullanıcısı
    if kullanici_adi == "sa" or yetki_kodu == "":
        return True
    
    # ADMIN kontrolü: YetkiKodu='ADMIN' veya 'admin' kullanıcısı
    if kullanici_adi == "admin" or yetki_kodu == "ADMIN":
        return True
    
    return False


# Veritabanı bağlantısı merkezi `database.py` içindeki `get_db_connection` fonksiyonu üzerinden sağlanır.
# Bu dosya içindeki fonksiyonlara doğrudan `get_db_connection()` çağrıları yapılır.


def get_users_with_departments():
    """
    Tbl_900_Kullanicilar tablosunu Tbl_900_Departman ile JOIN ederek
    tüm kullanıcıları (aktif ve pasif) departman bilgisiyle birlikte döndürür.
    SA kullanıcıları lislenemez.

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
        WHERE u.KullaniciAdi != 'sa' AND u.YetkiKodu != 'SA'
        ORDER BY u.User_Id DESC
        """
        cursor.execute(query)
        users = cursor.fetchall()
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
    # Yetki kontrolü: sadece SA veya ADMIN ekleyebilir
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403

    # JSON body'den veri al
    data = request.get_json()

    # Zorunlu alan kontrolü: adsoyad, kullanici_adi ve sifre boş olamaz
    if not data.get("adsoyad") or not data.get("kullanici_adi") or not data.get("sifre"):
        return jsonify({"success": False, "message": "Ad Soyad, Kullanıcı Adı ve Şifre zorunludur."}), 400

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
            data.get("yetki_kodu", "USER"),         # Yetki kodu (varsayılan: USER)
            1,                                      # Aktifmi = 1 (aktif)
            data.get("departman_id") or None,       # Departman (boşsa NULL)
            data.get("email")                       # E-posta adresi
        )

        cursor.execute(query, values)
        conn.commit()

        # Yeni oluşan kullanıcının ID'sini al (log veya yanıt için)
        new_user_id = cursor.lastrowid

        return jsonify({
            "success": True,
            "message": "Kullanıcı başarıyla eklendi",
            "user_id": new_user_id
        })
    except Error as e:
        # Veritabanı hatası (örn. duplicate KullaniciAdi)
        return jsonify({"success": False, "message": f"Hata: {str(e)}"}), 500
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

        return jsonify({"success": True, "user": user})

    except Error as e:
        return jsonify({"success": False, "message": f"Hata: {str(e)}"}), 500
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
    # Yetki kontrolü
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403

    # JSON body'den veri al
    data = request.get_json()
    user_id = data.get("user_id")

    # user_id zorunlu alan kontrolü
    if not user_id:
        return jsonify({"success": False, "message": "Kullanıcı ID gereklidir."}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Veritabanı bağlantısı başarısız"}), 500

    try:
        cursor = conn.cursor()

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
                data.get("yetki_kodu"),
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
                data.get("yetki_kodu"),
                data.get("departman_id") or None,
                data.get("email"),
                user_id
            )

        cursor.execute(query, values)
        conn.commit()

        return jsonify({"success": True, "message": "Kullanıcı başarıyla güncellendi"})
    except Error as e:
        return jsonify({"success": False, "message": f"Hata: {str(e)}"}), 500
    finally:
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
    # Yetki kontrolü
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403

    # JSON body'den user_id al
    data = request.get_json()
    user_id = data.get("user_id")

    # user_id zorunlu alan kontrolü
    if not user_id:
        return jsonify({"success": False, "message": "Kullanıcı ID gereklidir."}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Veritabanı bağlantısı başarısız"}), 500

    try:
        cursor = conn.cursor()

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
        return jsonify({"success": False, "message": f"Hata: {str(e)}"}), 500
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
    # Yetkisiz kullanıcıyı ERP dashboard'a yönlendir
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))
    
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
                'created_at': r.get('created_at') if isinstance(r.get('created_at'), object) else None
            })

        return render_template(
            "adminpanel/roles_management.html",
            roles=roles,
            page=result.get('page', 1),
            total_pages=result.get('total_pages', 1),
            total=result.get('total', 0)
        )
    except Exception as e:
        print(f"Hata: {str(e)}")
        return render_template(
            "adminpanel/roles_management.html", 
            roles=[], 
            page=1, 
            total_pages=1, 
            total=0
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
        return jsonify({"success": False, "message": str(e)})
    except Exception as e:
        print(f"Hata: {str(e)}")
        return render_template(
            "adminpanel/roles_management.html", 
            roles=[], 
            page=1, 
            total_pages=1, 
            total=0
        )


# --------------------------------------------------
# ROL CRUD API'LERI
# --------------------------------------------------
@admin_bp.route('/api/roles/create', methods=['POST'])
def api_create_role():
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403

    data = request.get_json() or {}
    role_code = data.get('role_code')
    if not role_code:
        return jsonify({"success": False, "message": "role_code gerekli"}), 400

    from adminpanel.services.role_service import role_service
    ok = role_service.create_role(role_code)
    return jsonify({"success": ok})


@admin_bp.route('/api/roles/rename', methods=['POST'])
def api_rename_role():
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403

    data = request.get_json() or {}
    old = data.get('old')
    new = data.get('new')
    if not old or not new:
        return jsonify({"success": False, "message": "old ve new gerekli"}), 400

    from adminpanel.services.role_service import role_service
    ok = role_service.rename_role(old, new)
    return jsonify({"success": ok})


@admin_bp.route('/api/roles/delete', methods=['POST'])
def api_delete_role():
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403

    data = request.get_json() or {}
    role_code = data.get('role_code')
    target = data.get('target_role', 'USER')
    if not role_code:
        return jsonify({"success": False, "message": "role_code gerekli"}), 400

    from adminpanel.services.role_service import role_service
    ok = role_service.delete_role(role_code, target_role=target)
    return jsonify({"success": ok})


@admin_bp.route('/api/roles/assign', methods=['POST'])
def api_assign_role():
    if not check_admin_access():
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403

    data = request.get_json() or {}
    user_ids = data.get('user_ids')
    role_code = data.get('role_code')
    if not user_ids or not isinstance(user_ids, list) or not role_code:
        return jsonify({"success": False, "message": "user_ids (dizi) ve role_code gerekli"}), 400

    from adminpanel.services.role_service import role_service
    ok = role_service.assign_role_to_users(user_ids, role_code)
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
        return jsonify({"success": False, "message": str(e)})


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
            current_user=current_user
        )
    except Exception as e:
        return f"Hata: {str(e)}"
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
    # Yetki kontrolü: Sadece SA ve ADMIN görebilir
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))
    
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
    if session.get("YetkiKodu") not in ["SA", "ADMIN"] and session.get("kullanici_adi", "").lower() not in ["admin", "sa"]:
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403
    
    from adminpanel.services.critical_event_service import CriticalEventService
    
    data = request.get_json()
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
    if session.get("YetkiKodu") not in ["SA", "ADMIN"] and session.get("kullanici_adi", "").lower() not in ["admin", "sa"]:
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403
    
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
# YETKİ MATRİSİ YÖNETİMİ
# ==================================================
@admin_bp.route("/permission-matrix")
def permission_matrix():
    """
    Yetki matrisini (Tbl_900_PermissionMatrix) gösteren ve düzenlemeye izin veren sayfa.
    Departman bazlı "Görüntüle, Ekle, Güncelle, Sil, Export" yetkilerini yönetir.
    """
    # Yetki kontrolü: Sadece SA ve ADMIN görebilir
    if not check_admin_access():
        return redirect(url_for("dashboard.dashboard"))
    
    from adminpanel.services.permission_service import PermissionService
    
    page = request.args.get('page', 1, type=int)
    limit = 50
    offset = (page - 1) * limit
    
    result = PermissionService.get_permission_matrix(limit=limit, offset=offset)
    total_pages = (result['total'] + limit - 1) // limit
    
    return render_template(
        "adminpanel/permission_matrix.html",
        permissions=result['permissions'],
        total=result['total'],
        page=page,
        total_pages=total_pages
    )


# ==================================================
# YETKİ GÜNCELLEME API
# ==================================================
@admin_bp.route("/api/permissions/update", methods=["POST"])
def update_permission():
    """
    Yetki matrisini günceller.
    """
    if session.get("YetkiKodu") not in ["SA", "ADMIN"] and session.get("kullanici_adi", "").lower() not in ["admin", "sa"]:
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403
    
    from adminpanel.services.permission_service import PermissionService
    
    data = request.get_json()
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
    # Yetki kontrolü: Sadece SA ve ADMIN görebilir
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
        system_version=system_version
    )


# ==================================================
# SİSTEM AYARI GÜNCELLEME API
# ==================================================
@admin_bp.route("/api/config/update", methods=["POST"])
def update_config():
    """
    Sistem konfigürasyonunu günceller.
    """
    if session.get("YetkiKodu") not in ["SA", "ADMIN"] and session.get("kullanici_adi", "").lower() not in ["admin", "sa"]:
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403
    
    from adminpanel.services.config_service import ConfigService
    
    data = request.get_json()
    config_id = data.get('config_id')
    value = data.get('value')
    
    if not config_id or value is None:
        return jsonify({"success": False, "message": "Gerekli alanlar eksik"}), 400
    
    success = ConfigService.update_config(config_id, value)
    
    return jsonify({"success": success, "message": "Konfigürasyon güncellendi" if success else "Hata oluştu"})


# ==================================================
# KİLİTLİ HESAPLAR API'LERİ
# ==================================================
@admin_bp.route("/api/locked-accounts/unlock", methods=["POST"])
def api_unlock_account():
    """
    Kilitli bir hesabı açar (Aktifmi = 1 yapar).
    Yetki kontrolü yapılır:
    - SA: Tüm hesapları açabilir
    - ADMIN: USER rolündeki hesapları ve kendi hesabını açabilir
    """
    if session.get("YetkiKodu") not in ["SA", "ADMIN"] and session.get("kullanici_adi", "").lower() not in ["admin", "sa"]:
        return jsonify({"success": False, "message": "Yetkisiz erişim"}), 403
    
    from adminpanel.services.locked_accounts_service import locked_accounts_service
    
    data = request.get_json()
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
    if session.get("YetkiKodu") not in ["SA", "ADMIN"] and session.get("kullanici_adi", "").lower() not in ["admin", "sa"]:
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
