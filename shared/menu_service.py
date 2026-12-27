# ==================================================
# shared/menu_service.py
# ==================================================
# AMAC   : Veritabanından (Tbl_900_Menu) aktif menüleri çeker.
#           Menüleri hiyerarşik (parent-child) yapıda döndürür.
# ==================================================

import mysql.connector
from mysql.connector import Error
from config import Config
from flask import session
from copy import deepcopy
from services.permission_service import has_permission


def normalize_menu_url(menu_url):
    """Menü URL'lerini güvenli ve tutarlı hale getirir."""
    if not menu_url:
        return '#'

    url = str(menu_url).strip()
    if not url:
        return '#'

    if url.lower().startswith('javascript:'):
        return '#'
    if url.startswith(('http://', 'https://', 'mailto:', 'tel:', '#')):
        return url

    cleaned = url.lower().replace('\\', '/').replace('_', '').replace('-', '').replace(' ', '')
    if not cleaned.startswith('/'):
        cleaned = '/' + cleaned

    alias_map = {
        '/dashboard': '/dashboard',
        '/cari': '/cari/',
        '/siparis': '/siparis/',
        '/stok': '/stok/',
        '/fatura': '/fatura/',
        '/modelhane': '/modelhane/',
        '/uretim': '/uretim/',
        '/fason': '/fason/',
        '/raporlar': '/raporlar/',
        '/ayarlar': '/ayarlar/',
        '/genelayarlar': '/ayarlar/',
        '/carikartlar': '/cari/',
        '/cari/carikartlar': '/cari/',
        '/stokkartlar': '/stok/',
        '/stok/stokkartlar': '/stok/',
    }

    # Kök modül yolları standartlaştırılır; alt sayfaların (/cari/hareketler/ gibi)
    # kök modüle ezilmemesi gerekir. Eski prefix yaklaşımı bütün alt yolları
    # /cari/ adresine düşürdüğü için kaldırılmıştır.
    if cleaned in alias_map:
        return alias_map[cleaned]
    normalized_key = cleaned.rstrip('/') or '/'
    if normalized_key in alias_map:
        return alias_map[normalized_key]

    return url if url.startswith('/') else '/' + url


def build_menu_tree(rows):
    """Gerçek menü kaydındaki ParentMenuID değerleri sayısal/string karışık olsa da doğru ağaç yapısını kurar."""
    menu_dict = {}
    menu_tree = []

    for row in rows:
        menu_id = row.get('MenuID')
        if menu_id is None:
            continue

        key = int(menu_id)
        menu_dict[key] = {
            'MenuID': key,
            'ParentMenuID': row.get('ParentMenuID'),
            'MenuAdi': row.get('MenuAdi'),
            'MenuKodu': row.get('MenuKodu') or row.get('MenuAdi'),
            'MenuUrl': normalize_menu_url(row.get('MenuUrl')),
            'MenuIcon': row.get('MenuIcon'),
            'MenuSirasi': row.get('MenuSirasi', 0),
            'children': []
        }

    for row in rows:
        menu_id = row.get('MenuID')
        if menu_id is None:
            continue

        key = int(menu_id)
        parent_value = row.get('ParentMenuID')
        parent_id = None
        if parent_value not in (None, '', 0, '0'):
            try:
                parent_id = int(parent_value)
            except (TypeError, ValueError):
                parent_id = None

        if parent_id is None or parent_id not in menu_dict:
            menu_tree.append(menu_dict[key])
        else:
            menu_dict[parent_id]['children'].append(menu_dict[key])

    # Menü sırası, gerçek tablodaki sıra korunur; ana menüler ve child'lar sıralı görünür.
    menu_tree.sort(key=lambda item: int(item.get('MenuSirasi') or 0))
    for item in menu_tree:
        item['children'].sort(key=lambda child: int(child.get('MenuSirasi') or 0))

    return menu_tree


_MENU_MODULES = (
    ('/cari/hareketler', 'CARI_HAREKET'),
    ('/cari', 'CARI'),
    ('/fatura', 'FATURA'),
    ('/stok', 'STOK'),
    ('/siparis', 'SIPARIS'),
    ('/fason', 'FASON'),
    ('/uretim', 'URETIM'),
    ('/modelhane', 'MODELHANE'),
    ('/maildesk', 'MAILDESK'),
    ('/raporlar', 'RAPOR'),
    ('/ayarlar', 'AYARLAR'),
)


def menu_module_code(menu_url):
    path = str(menu_url or '').split('?', 1)[0].rstrip('/') or '/'
    for prefix, module in _MENU_MODULES:
        if path == prefix or path.startswith(prefix + '/'):
            return module
    return None


# Bazı menü hedefleri modülün GÖRÜNTÜLE değil EKLE (veri girişi) yetkisine bağlıdır.
# Bu sayfalar yalnızca ilgili işlem yetkisi olan kullanıcıya menüde gösterilir.
_MENU_ACTIONS = (
    ('/cari/yeni', 'CARI', 'EKLE'),
    ('/cari/hareketler/tekli', 'CARI_HAREKET', 'EKLE'),
    ('/cari/hareketler/toplu', 'CARI_HAREKET', 'EKLE'),
    ('/fatura/yeni', 'FATURA', 'EKLE'),
    ('/siparis/yeni', 'SIPARIS', 'EKLE'),
    ('/stok/yeni', 'STOK', 'EKLE'),
    ('/modelhane/yeni', 'MODELHANE', 'EKLE'),
)


def menu_permission_rule(menu_url):
    """Menü hedefi için (modül, işlem) kuralını döndürür; varsayılan GÖRÜNTÜLE."""
    path = str(menu_url or '').split('?', 1)[0].rstrip('/') or '/'
    for prefix, module, action in _MENU_ACTIONS:
        if path == prefix:
            return module, action
    module = menu_module_code(menu_url)
    if not module:
        return None, None
    return module, 'GORUNTULE'


def filter_menu_tree(menu_tree):
    """Menüde yalnızca kullanıcının işlem yetkisi olan hedefleri bırakır."""
    user_id = session.get('user_id') or session.get('User_Id')
    roles = (session.get('kullanici_adi'), session.get('YetkiKodu'))

    def filter_node(node):
        filtered_children = [child for child in (filter_node(item) for item in node.get('children', [])) if child]
        module, action = menu_permission_rule(node.get('MenuUrl'))
        permitted = True if not module else bool(user_id and has_permission(user_id, module, action, roles))
        if not permitted and not filtered_children:
            return None
        result = deepcopy(node)
        result['children'] = filtered_children
        if module and not permitted:
            result['MenuUrl'] = '#'
        return result

    return [filtered for item in menu_tree for filtered in [filter_node(item)] if filtered]


def get_db_connection():
    """MariaDB / MySQL bağlantısını açar."""
    try:
        connection = mysql.connector.connect(
            host=Config.DB_HOST,
            user=Config.DB_USER,
            password=Config.DB_PASSWORD,
            database=Config.DB_NAME,
            charset="utf8mb4"
        )
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"[MENU_SERVICE] DB BAĞLANTI HATASI: {e}")
        return None

def get_sidebar_menu():
    """
    Tbl_900_Menu tablosundan aktif menüleri çeker ve hiyerarşik ağaç yapısına dönüştürür.
    """
    connection = None
    try:
        connection = get_db_connection()
        if not connection:
            print("[MENU_SERVICE] Baglanti kurulamadi.")
            return []
        
        cursor = connection.cursor(dictionary=True)
        
        # --------------------------------------------------
        # MENÜ SORGUSU
        # --------------------------------------------------
        sql = """
            SELECT
                MenuID,
                ParentMenuID,
                MenuAdi,
                MenuUrl,
                MenuIcon,
                MenuSirasi
            FROM Tbl_900_Menu
            WHERE AktifMi = 1
            ORDER BY MenuSirasi ASC
        """
        cursor.execute(sql)
        rows = cursor.fetchall()
        cursor.close()

        if not rows:
            print("[MENU_SERVICE] Tablodan hic veri donmedi (AktifMi=1 olan kayit yok mu?)")
            return []

        print(f"[MENU_SERVICE] {len(rows)} adet menu satiri okundu.")
        return filter_menu_tree(build_menu_tree(rows))

    except Error as e:
        print(f"[MENU_SERVICE] SQL HATASI: {e}")
        return []
    except Exception as e:
        print(f"[MENU_SERVICE] BEKLENMEYEN HATA: {e}")
        return []
    finally:
        if connection and connection.is_connected():
            connection.close()
