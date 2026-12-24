"""
Admin Panel - Kullanıcı Yönetimi Routes

Bu dosya:
- BaseCRUD kullanır
- Soft delete mimarisi içerir
- Şifreleri hashleyerek kaydeder
- SA kendini silemez
- Log kaydı tutar
- Transaction güvenli çalışır
"""

from flask import render_template, redirect, url_for, flash, session, request
from werkzeug.security import generate_password_hash

from . import users_bp
from adminpanel.utils import role_required
from services.base_crud import BaseCRUD
from adminpanel.services.admin_log_service import log_admin_action
from database import get_db_connection

user_crud = BaseCRUD("Tbl_900_Kullanicilar", "User_Id")



# ==================================================
# 1) AKTİF KULLANICILARI LİSTELE
# ==================================================

@users_bp.route("/")
@role_required("SA", "ADMIN")
def index():
    """
    Aktif kullanıcıları listeler.
    Aktifmi filtresi BaseCRUD içinde otomatik uygulanır.
    """

    users = user_crud.get_all(order_by="User_Id ASC")

    return render_template(
        "adminpanel/users/index.html",
        users=users
    )


# ==================================================
# 2) PASİF KULLANICILARI LİSTELE (SA)
# ==================================================

@users_bp.route("/pasif")
@role_required("SA")
def passive_users():
    """
    Pasif kullanıcıları listeler.
    """

    users = user_crud.get_passive()

    return render_template(
        "adminpanel/users/pasif.html",
        users=users
    )


# ==================================================
# 3) YENİ KULLANICI OLUŞTUR
# ==================================================

@users_bp.route("/create", methods=["POST"])
@role_required("SA")
def create_user():
    """
    Yeni kullanıcı oluşturur.
    Şifre hashlenerek kaydedilir.
    """

    # --------------------------------------------------
    # Form verilerini al
    # --------------------------------------------------

    adsoyad = request.form.get("adsoyad")
    kullaniciadi = request.form.get("kullaniciadi")
    sifre = request.form.get("sifre")
    yetki = request.form.get("yetki")

    # --------------------------------------------------
    # Zorunlu alan kontrolü
    # --------------------------------------------------

    if not adsoyad or not kullaniciadi or not sifre or not yetki:
        flash("Tüm alanlar zorunludur.", "error")
        return redirect(url_for("admin_users.index"))

    # --------------------------------------------------
    # Şifreyi hashle (güvenlik)
    # --------------------------------------------------

    hashed_password = generate_password_hash(sifre)

    data = {
        "AdSoyad": adsoyad,
        "KullaniciAdi": kullaniciadi,
        "Sifre": hashed_password,
        "YetkiKodu": yetki
    }

    try:
        # BaseCRUD üzerinden kayıt oluştur
        new_id = user_crud.create(data)

        # Log kaydı
        log_admin_action(
            islem="Kullanıcı Oluşturma",
            aciklama=f"Yeni kullanıcı oluşturuldu ID: {new_id}"
        )

        flash("Kullanıcı oluşturuldu.", "success")

    except Exception:
        flash("Kullanıcı oluşturulurken hata oluştu.", "error")

    return redirect(url_for("admin_users.index"))


# ==================================================
# 4) SOFT DELETE (PASİFE ALMA)
# ==================================================

@users_bp.route("/delete/<int:user_id>")
@role_required("SA")
def delete_user(user_id):
    """
    Kullanıcıyı fiziksel silmez.
    Aktifmi = 0 yapar.
    """

    # --------------------------------------------------
    # SA kendi hesabını silemesin
    # --------------------------------------------------

    if session.get("user_id") == user_id:
        flash("Kendi hesabınızı pasife alamazsınız.", "error")
        return redirect(url_for("admin_users.index"))

    try:
        user_crud.soft_delete(user_id)

        log_admin_action(
            islem="Kullanıcı Pasife Alma",
            aciklama=f"User ID {user_id} pasife alındı."
        )

        flash("Kullanıcı pasife alındı.", "success")

    except Exception:
        flash("İşlem sırasında hata oluştu.", "error")

    return redirect(url_for("admin_users.index"))


# ==================================================
# 5) RESTORE (TEKRAR AKTİF ETME)
# ==================================================

@users_bp.route("/restore/<int:user_id>")
@role_required("SA")
def restore_user(user_id):
    """
    Pasif kullanıcıyı tekrar aktif yapar.
    """

    try:
        user_crud.restore(user_id)

        log_admin_action(
            islem="Kullanıcı Aktifleştirme",
            aciklama=f"User ID {user_id} tekrar aktif edildi."
        )

        flash("Kullanıcı tekrar aktif edildi.", "success")

    except Exception:
        flash("İşlem sırasında hata oluştu.", "error")

    return redirect(url_for("admin_users.index"))

# --------------------------------------------------
# 6) MANUEL KILIT ACMA
# --------------------------------------------------
@users_bp.route("/unlock/<int:user_id>")
@role_required("SA")
def unlock_user(user_id):

    try:
        user_crud.unlock_user(user_id)

        log_admin_action(
            islem="Kilit Acma",
            aciklama=f"User ID {user_id} kilidi manuel olarak acildi."
        )

        flash("Kullanici kilidi acildi.", "success")

    except Exception:
        flash("Islem sirasinda hata olustu.", "error")

    return redirect(url_for("admin_users.index"))

# --------------------------------------------------
# 6) KILITLI KULLANICILAR LISTESI
# --------------------------------------------------
@users_bp.route("/locked")
@role_required("SA")
def locked_users():
    """
    Kilitli kullanicilari listeler.
    """

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            User_Id,
            AdSoyad,
            KullaniciAdi,
            YetkiKodu,
            BasarisizGirisSayisi,
            KilitBitisTarihi
        FROM Tbl_900_Kullanicilar
        WHERE KilitBitisTarihi IS NOT NULL
          AND KilitBitisTarihi > NOW()
        ORDER BY KilitBitisTarihi DESC
    """)

    users = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "adminpanel/users/locked.html",
        users=users
    )

