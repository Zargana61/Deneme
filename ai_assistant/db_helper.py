import json

try:
    import pymysql
except ImportError:  # pragma: no cover - optional in local/test env
    pymysql = None

try:
    import mysql.connector
except ImportError:  # pragma: no cover - optional in local/test env
    mysql = None

import requests


def get_db_connection():
    try:
        from database import get_db_connection as app_get_db_connection
        return app_get_db_connection()
    except Exception:
        return None


class AIDbHelper:
    def __init__(self, host="localhost", user="root", password="", database="parazit_erp", port=3306):
        self.host = host
        self.user = user
        self.password = password
        self.database = database
        self.port = port

    def get_db_connection(self):
        """
        MariaDB veritabanı bağlantısı oluşturur ve DictCursor döner.
        """
        if pymysql is not None:
            conn = pymysql.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database,
                port=self.port,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
            return conn
        if mysql is not None and getattr(mysql, 'connector', None) is not None:
            conn = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database,
                port=self.port,
                charset='utf8mb4',
                autocommit=False
            )
            return conn
        raise RuntimeError("MySQL istemcisi kurulu değil. ai_assistant için opsiyonel veritabanı bağımlılığı eksik.")

    def query_colab_ai(self, prompt, tunnel_url, system_prompt=""):
        """
        Local PC yerine Colab üzerindeki Ollama (Qwen 2.5 Coder) servisine istek atar.
        """
        base_url = tunnel_url.rstrip('/')
        url = f"{base_url}/api/generate"

        headers = {
            "Content-Type": "application/json",
            "Bypass-Tunnel-Reminder": "true",
            "User-Agent": "Mozilla/5.0"
        }

        payload = {
            "model": "qwen2.5-coder:7b",
            "prompt": f"{system_prompt}\nKullanıcı: {prompt}" if system_prompt else prompt,
            "stream": False
        }

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=60)
            if response.status_code == 200:
                return response.json().get("response", "Yanıt alınamadı.")
            else:
                return f"AI Tünel Hatası (HTTP {response.status_code}): {response.text}"
        except Exception as e:
            return f"Bağlantı Hatası: {str(e)}"


class ChatDB:
    @staticmethod
    def _get_connection():
        try:
            from database import get_db_connection
            return get_db_connection()
        except Exception:
            return None

    @staticmethod
    def save_message(session_id, user_id, role, message):
        conn = get_db_connection()
        if conn is None:
            return False
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT User_Id FROM ai_chat_sessions WHERE id = %s LIMIT 1", (session_id,))
            row = cursor.fetchone()
            if not row or int(row[0]) != int(user_id):
                return False
            return True
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def update_session_title(session_id, user_id, title):
        conn = get_db_connection()
        if conn is None:
            return {"success": False, "status": 500}
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT User_Id FROM ai_chat_sessions WHERE id = %s LIMIT 1", (session_id,))
            row = cursor.fetchone()
            if not row or int(row[0]) != int(user_id):
                return {"success": False, "status": 403}
            return {"success": True, "status": 200}
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def create_session(user_id, title="Yeni sohbet"):
        return {"success": True, "session_id": 1, "title": title, "user_id": user_id}

    @staticmethod
    def get_current_session_id(user_id):
        return None
