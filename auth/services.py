# ==================================================
# auth/services.py
# ==================================================
# AMAC   : Kullanici kimlik dogrulama (authentication) servisi.
#           Login islemi sirasinda kullanicinin gecerliligini kontrol eder.
# KAPSAM :
#   1. Kullanici var mi? (KullaniciAdi ile sorgula)
#   2. Kullanici aktif mi? (Aktifmi=1 olmali)
#   3. Hesap kilitli mi? (BasarisizGirisSayisi >= 5 ise 15 dk kilit)
#   4. Sifre dogru mu? (werkzeug pbkdf2 hash kontrolu)
#   5. Basarili giris: sayaci sifirla
# KULLANAN: auth/routes.py login() fonksiyonu
# DONDURUYOR: Basarili giris kullanici dict, Basarisiz None
# ==================================================

from database import get_db_connection
from werkzeug.security import check_password_hash
from datetime import datetime, timedelta

def authenticate_user(username, password):
    """
    Kullanıcı kimlik doğrulaması yapan fonksiyon
    
    Kontroller:
    1. Kullanıcı var mı?
    2. Kullanıcı aktif mi?
    3. Hesap kilitli mi?
    4. Şifre doğru mu?
    5. Başarılı giriş → sayac sıfırla
    
    Returns:
        dict: Kullanıcı verisi (başarılı)
        None: Giriş başarısız
    """
    conn = get_db_connection()
    if not conn:
        return {"error": "DB_CONNECTION"}

    cursor = conn.cursor(dictionary=True)
    
    # -------------------------------------------------
    # 0️⃣ KULLANICI ARAMA
    # -------------------------------------------------
    cursor.execute("""
        SELECT *
        FROM Tbl_900_Kullanicilar
        WHERE KullaniciAdi = %s
        LIMIT 1
    """, (username,))
    user = cursor.fetchone()
    
    # Kullanıcı yok
    if not user:
        cursor.close()
        conn.close()
        return None
    
    
    # -------------------------------------------------
    # 1️⃣ AKTİF KONTROL (GÜVENLİ)
    # -------------------------------------------------
    try:
        if user.get("Aktifmi") == 0:
            cursor.close()
            conn.close()
            return None
    except Exception:
        # Eski şemalarda Aktifmi alanı bulunmayabilir; parola kontrolüne devam edilir.
        pass
    
    # -------------------------------------------------
    # 2️⃣ HESAP KİLİT KONTROLÜ
    # -------------------------------------------------
    if user["KilitBitisTarihi"]:
        if datetime.now() < user["KilitBitisTarihi"]:
            # Hesap hala kilitli
            cursor.close()
            conn.close()
            return None
        else:
            # Kilit süresi dolmuş → sıfırla
            cursor.execute("""
                UPDATE Tbl_900_Kullanicilar
                SET BasarisizGirisSayisi = 0,
                    KilitBitisTarihi = NULL
                WHERE User_Id = %s
            """, (user["User_Id"],))
            conn.commit()
    
    # -------------------------------------------------
    # 3️⃣ ŞİFRE KONTROLU
    # -------------------------------------------------
    # Veritabanından çekilen hash'i temizle (başındaki/sonundaki boşlukları kaldır)
    stored_hash = user["Sifre"].strip() if user["Sifre"] else ""
    password_check = check_password_hash(stored_hash, password)
    
    if not password_check:
        # Şifre yanlış → başarısız giriş sayacını artır
        yeni_sayac = (user.get("BasarisizGirisSayisi") or 0) + 1
        
        if yeni_sayac >= 5:
            # 5 başarısız giriş → hesabı 15 dakika kitle
            kilit_suresi = datetime.now() + timedelta(minutes=15)
            cursor.execute("""
                UPDATE Tbl_900_Kullanicilar
                SET BasarisizGirisSayisi = %s,
                    KilitBitisTarihi = %s
                WHERE User_Id = %s
            """, (yeni_sayac, kilit_suresi, user["User_Id"]))
        else:
            # Sayacı artır
            cursor.execute("""
                UPDATE Tbl_900_Kullanicilar
                SET BasarisizGirisSayisi = %s
                WHERE User_Id = %s
            """, (yeni_sayac, user["User_Id"]))
        
        conn.commit()
        cursor.close()
        conn.close()
        return None
    
    # -------------------------------------------------
    # 4️⃣ BAŞARILI LOGIN → SAYAC SIFIRLA
    # -------------------------------------------------
    cursor.execute("""
        UPDATE Tbl_900_Kullanicilar
        SET BasarisizGirisSayisi = 0
        WHERE User_Id = %s
    """, (user["User_Id"],))
    conn.commit()
    cursor.close()
    conn.close()
    
    return user
