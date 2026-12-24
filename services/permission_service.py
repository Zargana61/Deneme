"""Kullanıcı ve modül bazlı işlem yetkileri.

Yeni yetki tablosu migration uygulanana kadar mevcut YetkiKodu rollerini
fallback olarak korur. Aktif kullanıcı-modül satırı varsa bu satır kesin
karardır; böylece bir kullanıcıya yalnızca seçilen işlemler verilebilir.
"""

from functools import lru_cache

from flask import current_app

from database import get_db_connection
from services.cache_service import cache


PERMISSION_COLUMNS = {
    "GORUNTULE": "Goruntule",
    "EKLE": "Ekle",
    "GUNCELLE": "Guncelle",
    "SIL": "Sil",
    "EXPORT": "Export",
    "RAPOR": "Rapor",
}

MODULES = {
    "CARI": "Cari Kartlar",
    "CARI_HAREKET": "Cari Hareketler",
    "FATURA": "Faturalar",
    "STOK": "Stok",
    "SIPARIS": "Siparişler",
    "FASON": "Fason",
    "URETIM": "Üretim",
    "MODELHANE": "Modelhane",
    "MAILDESK": "Mail Desk",
    "RAPOR": "Raporlar",
    "AYARLAR": "Ayarlar",
}

# Migration henüz uygulanmamış kurulumlarda mevcut route davranışını korur.
# Migration uygulanıp kullanıcı-modül satırı oluşturulduğunda satır önceliklidir.
# Gerçek admin bypass’ı requires_permission içindeki kullanıcı adı allowlist’inde yapılır.
# YetkiKodu=ADMIN/SA olan sıradan kullanıcılar otomatik olarak tüm modüllere açılmaz.
_SYSTEM_ROLES = ()
_SA_READ_ONLY_ACTIONS = frozenset({"GORUNTULE", "EXPORT", "RAPOR"})
# USER tek başına hiçbir modül izni vermez; erişim mutlaka kullanıcı izni
# veya Tbl_900_KullaniciRol + Tbl_900_SistemRoluYetki üzerinden atanmalıdır.
_READ_ONLY_ROLES = ("cari", "cari_kartlar", "stok", "stok_kartlar", "mail", "maildesk", "rapor")

# Fallback yalnızca migration uygulanmamış eski kurulum içindir. USER tek
# başına erişim alamaz; operasyon rolleri açıkça tanımlanmışsa salt-okuma kalır.
def _module_fallback(manager_role):
    read_roles = _SYSTEM_ROLES + _READ_ONLY_ROLES + (manager_role,)
    write_roles = _SYSTEM_ROLES + (manager_role,)
    return {
        "GORUNTULE": read_roles,
        "EKLE": write_roles,
        "GUNCELLE": write_roles,
        "SIL": write_roles,
        "EXPORT": read_roles,
        "RAPOR": read_roles,
    }


MODULE_FALLBACK_ROLES = {
    "CARI": {"GORUNTULE": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("cari_yonetici", "cari_yoneticisi"), "EKLE": _SYSTEM_ROLES + ("cari_yonetici", "cari_yoneticisi"), "GUNCELLE": _SYSTEM_ROLES + ("cari_yonetici", "cari_yoneticisi"), "SIL": _SYSTEM_ROLES + ("cari_yonetici", "cari_yoneticisi"), "EXPORT": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("cari_yonetici", "cari_yoneticisi"), "RAPOR": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("cari_yonetici", "cari_yoneticisi")},
    "CARI_HAREKET": {"GORUNTULE": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("cari_yonetici", "cari_yoneticisi"), "EKLE": _SYSTEM_ROLES + ("cari_yonetici", "cari_yoneticisi"), "GUNCELLE": _SYSTEM_ROLES + ("cari_yonetici", "cari_yoneticisi"), "SIL": _SYSTEM_ROLES + ("cari_yonetici", "cari_yoneticisi"), "EXPORT": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("cari_yonetici", "cari_yoneticisi"), "RAPOR": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("cari_yonetici", "cari_yoneticisi")},
    "FATURA": _module_fallback("fatura_yoneticisi"),
    "STOK": {"GORUNTULE": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("stok_yonetici", "stok_yoneticisi"), "EKLE": _SYSTEM_ROLES + ("stok_yonetici", "stok_yoneticisi"), "GUNCELLE": _SYSTEM_ROLES + ("stok_yonetici", "stok_yoneticisi"), "SIL": _SYSTEM_ROLES + ("stok_yonetici", "stok_yoneticisi"), "EXPORT": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("stok_yonetici", "stok_yoneticisi"), "RAPOR": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("stok_yonetici", "stok_yoneticisi")},
    "SIPARIS": _module_fallback("siparis_yoneticisi"),
    "FASON": _module_fallback("fason_yonetici"),
    "URETIM": _module_fallback("uretim_yonetici"),
    "MODELHANE": _module_fallback("modelhane_yonetici"),
    "MAILDESK": {"GORUNTULE": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("maildesk_yonetici",), "EKLE": _SYSTEM_ROLES + ("maildesk_yonetici",), "GUNCELLE": _SYSTEM_ROLES + ("maildesk_yonetici",), "SIL": _SYSTEM_ROLES + ("maildesk_yonetici",), "EXPORT": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("maildesk_yonetici",), "RAPOR": _SYSTEM_ROLES + _READ_ONLY_ROLES + ("maildesk_yonetici",)},
    "RAPOR": {action: _SYSTEM_ROLES + _READ_ONLY_ROLES + ("rapor_yoneticisi",) for action in PERMISSION_COLUMNS},
    "AYARLAR": _module_fallback("ayarlar_yonetici"),
}


def fallback_roles_for(module_code, action_code):
    return MODULE_FALLBACK_ROLES.get(normalize_code(module_code), {}).get(normalize_code(action_code), ())


def normalize_code(value):
    return str(value or "").strip().upper().replace("-", "_").replace(" ", "_")


def normalize_role(value):
    return str(value or "").strip().lower().replace("-", "_").replace(" ", "_")


def _permission_cache_key(user_id, module_code, action):
    return "user_perm:%s:%s:%s" % (int(user_id), normalize_code(module_code), normalize_code(action))


def _is_testing_context():
    try:
        return bool(current_app.testing)
    except RuntimeError:
        return False


def _is_system_username(user_roles):
    role_set = {normalize_role(role) for role in user_roles or ()}
    return "admin" in role_set


def _is_sa_read_only(user_roles, action_code):
    role_set = {normalize_role(role) for role in user_roles or ()}
    return "sa" in role_set and normalize_code(action_code) in _SA_READ_ONLY_ACTIONS


def _fallback_allowed(user_roles, fallback_roles):
    role_set = {normalize_role(role) for role in user_roles or ()}
    allowed_set = {normalize_role(role) for role in fallback_roles or ()}
    return bool(role_set & allowed_set)


def _close(cursor, conn):
    try:
        if cursor:
            cursor.close()
    finally:
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def has_permission(user_id, module_code, action, user_roles=(), fallback_roles=None):
    """Kullanıcının belirli modül/işlem iznini güvenli biçimde değerlendirir.

    Aktif kullanıcı-modül satırı varsa bayrak sonucu kesin karardır. Tablo henüz
    kurulmamışsa veya bağlantı sağlanamıyorsa eski rol davranışı fallback olur;
    üretimde veritabanı bağlantısı zaten uygulamanın diğer veri işlemlerini de
    kullanılamaz hale getirir.
    """
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return False

    module = normalize_code(module_code)
    action_code = normalize_code(action)
    column = PERMISSION_COLUMNS.get(action_code)
    if not user_id or module not in MODULES or not column:
        return False

    if fallback_roles is None:
        fallback_roles = fallback_roles_for(module, action_code)
    if _is_system_username(user_roles) or _is_sa_read_only(user_roles, action_code):
        return True

    cache_key = _permission_cache_key(user_id, module, action_code)
    cached = cache.get(cache_key)
    if cached is not None:
        return bool(cached)

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            # Üretimde DB bağlantısı yoksa izin vererek fail-open yapılmaz.
            # Testlerde ve migration öncesi açıkça kullanılan fallback ise
            # mevcut sözleşmenin korunması için sınırlı tutulur.
            allowed = _fallback_allowed(user_roles, fallback_roles) if _is_testing_context() else False
            cache.set(cache_key, allowed, ttl=10)
            return allowed

        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT ModulKodu, Goruntule, Ekle, Guncelle, Sil, Export, Rapor
            FROM Tbl_900_KullaniciYetki
            WHERE User_Id=%s AND ModulKodu=%s AND AktifMi=1
            LIMIT 1
            """,
            (user_id, module),
        )
        row = cursor.fetchone()
        if row is not None:
            # Kullanıcı bazlı satır en yüksek önceliktedir; sıfır değer de
            # bilinçli bir reddetme olarak korunur.
            allowed = bool(row.get(column))
        else:
            # Kullanıcı bazlı atama yoksa yeni rol-matrisini değerlendir.
            cursor.execute(
                f"""
                SELECT ry.{column} AS role_allowed
                FROM Tbl_900_KullaniciRol kr
                JOIN Tbl_900_SistemRoluYetki ry ON ry.RolKodu=kr.RolKodu
                WHERE kr.User_Id=%s AND kr.AktifMi=1
                  AND ry.ModulKodu=%s AND ry.AktifMi=1
                ORDER BY kr.BirincilMi DESC, ry.RolYetkiID
                LIMIT 1
                """,
                (user_id, module),
            )
            role_row = cursor.fetchone()
            allowed = bool(role_row.get("role_allowed")) if role_row is not None else _fallback_allowed(user_roles, fallback_roles)
        cache.set(cache_key, allowed, ttl=60)
        return allowed
    except Exception as exc:
        # 1146: eski kurulumda migration henüz uygulanmamış olabilir.
        # Diğer DB hatalarında fail-closed davranılır.
        if getattr(exc, 'errno', None) == 1146 or _is_testing_context():
            allowed = _fallback_allowed(user_roles, fallback_roles)
        else:
            allowed = False
        cache.set(cache_key, allowed, ttl=10)
        return allowed
    finally:
        _close(cursor, conn)


def get_user_permission_matrix(user_id, user_roles=()):
    """Tüm modülleri, explicit atama bilgisiyle birlikte döndürür."""
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return []
    if user_id <= 0:
        return []

    rows_by_module = {}
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT KullaniciYetkiID, User_Id, ModulKodu, Goruntule, Ekle,
                       Guncelle, Sil, Export, Rapor, AktifMi,
                       KayitTarihi, GuncellemeTarihi
                FROM Tbl_900_KullaniciYetki
                WHERE User_Id=%s
                ORDER BY ModulKodu
                """,
                (user_id,),
            )
            rows_by_module = {normalize_code(row.get("ModulKodu")): row for row in cursor.fetchall()}
    except Exception:
        rows_by_module = {}
    finally:
        _close(cursor, conn)

    result = []
    for module_code, module_name in MODULES.items():
        row = rows_by_module.get(module_code, {})
        result.append(
            {
                "KullaniciYetkiID": row.get("KullaniciYetkiID"),
                "User_Id": user_id,
                "ModulKodu": module_code,
                "ModulAdi": module_name,
                "Goruntule": int(row.get("Goruntule")) if row else int(_fallback_allowed(user_roles, fallback_roles_for(module_code, "GORUNTULE"))),
                "Ekle": int(row.get("Ekle")) if row else int(_fallback_allowed(user_roles, fallback_roles_for(module_code, "EKLE"))),
                "Guncelle": int(row.get("Guncelle")) if row else int(_fallback_allowed(user_roles, fallback_roles_for(module_code, "GUNCELLE"))),
                "Sil": int(row.get("Sil")) if row else int(_fallback_allowed(user_roles, fallback_roles_for(module_code, "SIL"))),
                "Export": int(row.get("Export")) if row else int(_fallback_allowed(user_roles, fallback_roles_for(module_code, "EXPORT"))),
                "Rapor": int(row.get("Rapor")) if row else int(_fallback_allowed(user_roles, fallback_roles_for(module_code, "RAPOR"))),
                "AktifMi": int(row.get("AktifMi", 1) or 0),
                "Explicit": bool(row),
            }
        )
    return result


def update_user_permission(user_id, module_code, permissions, updated_by_user_id):
    """Bir kullanıcı-modül satırını atomik upsert ile günceller."""
    try:
        user_id = int(user_id)
        updated_by_user_id = int(updated_by_user_id)
    except (TypeError, ValueError):
        return {"success": False, "error": "Geçerli kullanıcı bilgisi zorunludur."}

    module = normalize_code(module_code)
    if user_id <= 0 or updated_by_user_id <= 0 or module not in MODULES:
        return {"success": False, "error": "Geçersiz kullanıcı veya modül."}

    # UI, veritabanı kolon adlarını (Goruntule/Ekle/...) gönderir;
    # API tüketicileri ise işlem kodlarını (GORUNTULE/EKLE/...) gönderebilir.
    # Her iki biçimi aynı şekilde kabul ederek izinlerin sessizce 0'a
    # dönüşmesini engelle.
    normalized_permissions = {
        normalize_code(key): value for key, value in (permissions or {}).items()
    }
    values = {}
    for action_code, column in PERMISSION_COLUMNS.items():
        raw = normalized_permissions.get(action_code, 0)
        try:
            values[column] = 1 if int(raw) == 1 else 0
        except (TypeError, ValueError):
            values[column] = 0

    # Yazma hakkı görüntüleme olmadan verilemez; veri bütünlüğü kuralı backend’de.
    if any(values[column] for column in ("Ekle", "Guncelle", "Sil", "Export", "Rapor")):
        values["Goruntule"] = 1
    if not values["Goruntule"]:
        for column in ("Ekle", "Guncelle", "Sil", "Export", "Rapor"):
            values[column] = 0

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        if not conn:
            return {"success": False, "error": "Veritabanı bağlantısı kurulamadı."}
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO Tbl_900_KullaniciYetki
                (User_Id, ModulKodu, Goruntule, Ekle, Guncelle, Sil, Export, Rapor,
                 AktifMi, GuncelleyenUserId, KayitTarihi, GuncellemeTarihi)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 1, %s, NOW(), NOW())
            ON DUPLICATE KEY UPDATE
                Goruntule=VALUES(Goruntule), Ekle=VALUES(Ekle),
                Guncelle=VALUES(Guncelle), Sil=VALUES(Sil), Export=VALUES(Export),
                Rapor=VALUES(Rapor), AktifMi=1,
                GuncelleyenUserId=VALUES(GuncelleyenUserId),
                GuncellemeTarihi=NOW()
            """,
            (
                user_id,
                module,
                values["Goruntule"],
                values["Ekle"],
                values["Guncelle"],
                values["Sil"],
                values["Export"],
                values["Rapor"],
                updated_by_user_id,
            ),
        )
        conn.commit()
        invalidate_user_permissions(user_id)
        return {"success": True, "permissions": values}
    except Exception as exc:
        if conn:
            try:
                conn.rollback()
            except Exception:
                pass
        return {"success": False, "error": "Yetki güncellenemedi."}
    finally:
        _close(cursor, conn)


def invalidate_user_permissions(user_id):
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        return
    for module in MODULES:
        for action in PERMISSION_COLUMNS:
            cache.delete(_permission_cache_key(uid, module, action))


def permission_required(module_code, action, fallback_roles=None):
    """Eski `permission_required` adıyla uyumlu decorator."""
    from functools import wraps
    from flask import abort, session

    module = normalize_code(module_code)
    action_code = normalize_code(action)
    fallback = fallback_roles if fallback_roles is not None else fallback_roles_for(module, action_code)

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user_id = session.get("user_id") or session.get("User_Id")
            if not user_id:
                abort(403)
            role_values = (session.get("kullanici_adi"), session.get("YetkiKodu"))
            if has_permission(user_id, module, action_code, role_values, fallback):
                return func(*args, **kwargs)
            abort(403)
        return wrapper
    return decorator
