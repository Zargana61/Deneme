import secrets
from functools import wraps
from hmac import compare_digest

from flask import flash, redirect, session, url_for, jsonify, request
from services.permission_service import fallback_roles_for, has_permission


_SYSTEM_ADMIN_ROLES = frozenset({"ADMIN", "SA"})
_SA_READ_ONLY_ACTIONS = frozenset({"GORUNTULE", "EXPORT", "RAPOR"})



def normalize_username(value):
    """Kullanıcı adını karşılaştırmalar için tek biçime getirir."""
    return str(value or "").strip().casefold()


def _session_role_for(username=None):
    session_username = normalize_username(session.get("kullanici_adi", ""))
    candidate_username = session_username if username is None else normalize_username(username)
    if candidate_username != session_username:
        return ""
    return str(session.get("YetkiKodu", "") or "").strip().upper()


def is_sa_user(username=None):
    """Mevcut session kullanıcısının SA olup olmadığını belirler.

    `YetkiKodu=SA` veritabanı rolü tek yetki kaynağıdır; kullanıcı adı tek başına
    SA erişimi vermez.
    """
    if username is None:
        username = session.get("kullanici_adi", "")
    return _session_role_for(username) == "SA"


def is_admin_user(username=None):
    """Admin veya SA kullanıcısının yönetim alanına erişimini belirler."""
    if username is None:
        username = session.get("kullanici_adi", "")
    role = _session_role_for(username)
    return role in _SYSTEM_ADMIN_ROLES


def is_full_admin_user(username=None):
    """ADMIN rolünün tam yönetim yetkisini belirler; SA bu kapsama dahil değildir."""
    if username is None:
        username = session.get("kullanici_adi", "")
    return _session_role_for(username) == "ADMIN"


def is_sa_read_only_action(action_code):
    """SA için ERP/Admin geçişlerinde izin verilen salt-okuma aksiyonlarını belirler."""
    return str(action_code or "").strip().upper() in _SA_READ_ONLY_ACTIONS


def _normalize_role_value(value):
    if not value:
        return ""
    return str(value).strip().lower().replace(" ", "_").replace("-", "_")



_CSRF_SESSION_KEY = "_csrf_token"


def csrf_token():
    """Oturum için CSRF token üretir veya mevcut tokenı döndürür."""
    token = session.get(_CSRF_SESSION_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        session[_CSRF_SESSION_KEY] = token
    return token


def is_valid_csrf_token(candidate):
    """Form veya JSON isteğinden gelen tokenı sabit süreli karşılaştırır."""
    expected = session.get(_CSRF_SESSION_KEY)
    return bool(expected and candidate and compare_digest(str(expected), str(candidate)))


def requires_admin_or_sa(func):
    """Yönetim ekranlarını yalnızca ADMIN veya SA rollerine açar."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        user_id = session.get("user_id") or session.get("User_Id")
        username = session.get("kullanici_adi", "")
        if not user_id or not username:
            flash("Bu sayfaya erişebilmek için giriş yapmalısınız.", "error")
            return redirect(url_for("auth.login"))
        if not is_admin_user(username):
            flash("Bu yönetim alanına erişim yetkiniz yok.", "error")
            return redirect(url_for("dashboard.dashboard"))
        return func(*args, **kwargs)
    return wrapper


def requires_sa(func):
    """SA seviyesindeki kritik yönetim işlemlerini korur."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        user_id = session.get("user_id") or session.get("User_Id")
        username = session.get("kullanici_adi", "")
        if not user_id or not username:
            if request_wants_json():
                return jsonify({"success": False, "message": "Oturum açmanız gerekir."}), 401
            flash("Bu sayfaya erişebilmek için giriş yapmalısınız.", "error")
            return redirect(url_for("auth.login"))
        if not is_sa_user(username):
            if request_wants_json():
                return jsonify({"success": False, "message": "Bu kritik işlem yalnızca SA tarafından yapılabilir."}), 403
            flash("Bu kritik işlem yalnızca Sistem Yöneticisi tarafından yapılabilir.", "error")
            return redirect(url_for("admin.admin_dashboard"))
        return func(*args, **kwargs)
    return wrapper


def request_wants_json():
    try:
        return bool(request.is_json or request.accept_mimetypes.best == "application/json")
    except Exception:
        return False


def requires_permission(module_code, action_code, fallback_roles=None):
    """Kullanıcıya atanmış modül/işlem iznini route seviyesinde zorunlu kılar."""
    module = str(module_code or '').strip().upper()
    action = str(action_code or '').strip().upper()
    fallback = fallback_roles if fallback_roles is not None else fallback_roles_for(module, action)

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user_id = session.get('user_id') or session.get('User_Id')
            username = session.get('kullanici_adi', '')
            if not user_id or not username:
                flash('Bu sayfaya erişebilmek için giriş yapmalısınız.', 'error')
                return redirect(url_for('auth.login'))
            role = _session_role_for(username)
            if role == "ADMIN":
                return func(*args, **kwargs)
            if role == "SA":
                if is_sa_read_only_action(action):
                    return func(*args, **kwargs)
                flash('SA hesabı ERP ve Admin Paneli işlemlerinde salt-okunurdur.', 'error')
                return redirect(url_for('dashboard.dashboard'))
            roles = (username, session.get('YetkiKodu'))
            if has_permission(user_id, module, action, roles, fallback):
                return func(*args, **kwargs)
            flash('Bu işlem için yetkiniz yok.', 'error')
            return redirect(url_for('dashboard.dashboard'))
        return wrapper
    return decorator


def requires_roles(*roles):
    """Oturumdaki kullanıcı adı veya yetki koduna göre route erişimini sınırlar."""
    allowed_roles = {_normalize_role_value(role) for role in roles if role}

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            user_id = session.get("user_id")
            kullanici_adi = _normalize_role_value(session.get("kullanici_adi", ""))
            yetki_kodu = _normalize_role_value(session.get("YetkiKodu", ""))

            if not user_id or not kullanici_adi:
                flash("Bu sayfaya erişebilmek için giriş yapmalısınız.", "error")
                return redirect(url_for("auth.login"))

            user_roles = {kullanici_adi, yetki_kodu}
            # ADMIN tam yönetici olarak kabul edilir. Bu bypass yalnızca
            # oturumdaki gerçek YetkiKodu=ADMIN için geçerlidir; kullanıcı adı
            # tek başına ayrıcalık sağlayamaz. SA otomatik bypass edilmez.
            if yetki_kodu == "admin":
                return func(*args, **kwargs)

            if allowed_roles & user_roles:
                return func(*args, **kwargs)

            flash("Bu sayfaya erişim yetkiniz yok.", "error")
            return redirect(url_for("dashboard.dashboard"))

        return wrapper

    return decorator
