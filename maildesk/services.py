import json
import os
import re
import uuid
from datetime import datetime, timedelta

from database import get_db_connection
from mysql.connector import Error


EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
ALLOWED_RECIPIENT_TYPES = {"TO", "CC", "BCC"}
ALLOWED_FOLDERS = {"DRAFT", "OUTBOX", "SENT", "FAILED", "ARCHIVED"}


def _close(cursor, conn):
    if cursor is not None:
        try:
            cursor.close()
        except Exception:
            pass
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _clean_text(value, limit=None):
    value = str(value or "").strip()
    return value[:limit] if limit else value


def _safe_error(exc):
    return str(exc)[:500]


def _get_recipients(cursor, message_id):
    cursor.execute(
        """
        SELECT mesajAliciID, mesajID, yetkiliID, yetkiliIletisimID,
               aliciTipi, aliciAdresSnapshot, aliciAdSnapshot,
               izinKontrolSonucu, teslimatDurumu
        FROM Tbl_107_CariMesajAlici
        WHERE mesajID=%s
        ORDER BY FIELD(aliciTipi, 'TO', 'CC', 'BCC'), mesajAliciID
        """,
        (message_id,),
    )
    return cursor.fetchall() or []


def _get_attachments(cursor, message_id):
    cursor.execute(
        """
        SELECT e.*, d.storageKey, d.guvenlikDurumu
        FROM Tbl_108_CariMesajEk e
        LEFT JOIN Tbl_110_CariDosya d ON d.dosyaID=e.dosyaID
        WHERE e.mesajID=%s
        ORDER BY e.mesajEkID
        """,
        (message_id,),
    )
    return cursor.fetchall() or []


def get_maildesk_caris(search=None, limit=100):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        params = []
        where = ["COALESCE(c.durum, 1)=1"]
        if search:
            term = f"%{_clean_text(search, 100)}%"
            where.append("(c.cariKod LIKE %s OR c.firmaAdi LIKE %s OR c.ad LIKE %s OR c.soyad LIKE %s)")
            params.extend([term, term, term, term])
        params.append(max(1, min(_as_int(limit) or 100, 500)))
        cursor.execute(
            f"""
            SELECT c.cariID, c.cariKod, c.firmaAdi, c.ad, c.soyad,
                   c.vergiNo, c.vergiStatusu
            FROM Tbl_100_Cari c
            WHERE {' AND '.join(where)}
            ORDER BY COALESCE(NULLIF(c.firmaAdi, ''), CONCAT(COALESCE(c.ad, ''), ' ', COALESCE(c.soyad, ''))), c.cariID
            LIMIT %s
            """,
            tuple(params),
        )
        return {"success": True, "caris": cursor.fetchall() or []}
    except Error as exc:
        return {"success": False, "caris": [], "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def get_maildesk_contacts(cari_id=None, search=None, limit=200):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        params = []
        where = ["y.aktifMi=1", "ci.aktifMi=1", "COALESCE(c.durum, 1)=1"]
        if cari_id:
            where.append("y.cariID=%s")
            params.append(cari_id)
        if search:
            term = f"%{_clean_text(search, 100)}%"
            where.append("(y.ad LIKE %s OR y.soyad LIKE %s OR y.unvan LIKE %s OR ci.kanalDegeri LIKE %s OR c.firmaAdi LIKE %s)")
            params.extend([term, term, term, term, term])
        params.append(max(1, min(_as_int(limit) or 200, 1000)))
        cursor.execute(
            f"""
            SELECT y.yetkiliID, y.cariID, y.ad, y.soyad, y.unvan,
                   y.departman, y.yetkiliRolKodu, c.cariKod, c.firmaAdi,
                   ci.yetkiliIletisimID, ci.kanalTipi, ci.kanalDegeri,
                   ci.etiket, ci.birincilMi, ci.dogrulandiMi, ci.dogrulamaTarihi
            FROM Tbl_104_CariYetkili y
            INNER JOIN Tbl_100_Cari c ON c.cariID=y.cariID
            LEFT JOIN Tbl_105_CariYetkiliIletisim ci ON ci.yetkiliID=y.yetkiliID
            WHERE {' AND '.join(where)}
            ORDER BY c.firmaAdi, y.ad, y.soyad, ci.birincilMi DESC, ci.yetkiliIletisimID
            LIMIT %s
            """,
            tuple(params),
        )
        return {"success": True, "contacts": cursor.fetchall() or []}
    except Error as exc:
        return {"success": False, "contacts": [], "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def set_maildesk_contact_verification(channel_id, verified, user_id, reason=None):
    """Yetkili kullanıcının iletişim kanalını manuel doğrulama kararını kaydeder."""
    channel_id = _as_int(channel_id)
    if not channel_id:
        return {"success": False, "error": "Geçerli bir iletişim kanalı gereklidir."}
    verified = bool(verified)
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT ci.*, y.cariID, y.ad, y.soyad
            FROM Tbl_105_CariYetkiliIletisim ci
            INNER JOIN Tbl_104_CariYetkili y ON y.yetkiliID=ci.yetkiliID
            WHERE ci.yetkiliIletisimID=%s AND ci.aktifMi=1 AND y.aktifMi=1
            FOR UPDATE
            """,
            (channel_id,),
        )
        before = cursor.fetchone()
        if not before:
            return {"success": False, "error": "Aktif iletişim kanalı bulunamadı."}
        if bool(before.get("dogrulandiMi")) == verified:
            return {
                "success": True,
                "changed": False,
                "verified": verified,
                "message": "İletişim kanalı zaten bu durumda.",
            }
        cursor.execute(
            """
            UPDATE Tbl_105_CariYetkiliIletisim
            SET dogrulandiMi=%s,
                dogrulamaTarihi=CASE WHEN %s=1 THEN CURRENT_TIMESTAMP ELSE NULL END,
                guncellemeTarihi=CURRENT_TIMESTAMP
            WHERE yetkiliIletisimID=%s
            """,
            (1 if verified else 0, 1 if verified else 0, channel_id),
        )
        cursor.execute("SELECT * FROM Tbl_105_CariYetkiliIletisim WHERE yetkiliIletisimID=%s", (channel_id,))
        after = cursor.fetchone() or {}
        operation = "CONTACT_CHANNEL_VERIFY" if verified else "CONTACT_CHANNEL_UNVERIFY"
        default_reason = "İletişim kanalı yetkili kullanıcı tarafından doğrulandı" if verified else "İletişim kanalı doğrulaması kaldırıldı"
        _write_contact_audit(cursor, before["cariID"], operation, before, after, user_id, _clean_text(reason, 500) or default_reason)
        conn.commit()
        return {
            "success": True,
            "changed": True,
            "verified": verified,
            "dogrulamaTarihi": after.get("dogrulamaTarihi"),
            "message": "İletişim kanalı doğrulandı." if verified else "İletişim kanalı doğrulaması kaldırıldı.",
        }
    except Error as exc:
        if conn:
            conn.rollback()
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def get_maildesk_message_list(folder="SENT", cari_id=None, search=None, limit=100):
    folder = _clean_text(folder, 20).upper() or "SENT"
    if folder not in ALLOWED_FOLDERS:
        folder = "SENT"
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        params = [folder]
        where = ["m.klasor=%s"]
        if cari_id:
            where.append("m.cariID=%s")
            params.append(cari_id)
        if search:
            term = f"%{_clean_text(search, 120)}%"
            where.append("(m.konu LIKE %s OR c.firmaAdi LIKE %s OR c.cariKod LIKE %s)")
            params.extend([term, term, term])
        params.append(max(1, min(_as_int(limit) or 100, 500)))
        cursor.execute(
            f"""
            SELECT m.mesajID, m.cariID, m.konusmaKodu, m.klasor, m.durum,
                   m.konu, m.gonderenKullaniciID, m.denemeSayisi,
                   m.sonHataMesaji, m.olusturmaTarihi, m.guncellemeTarihi,
                   m.gonderimTarihi, c.cariKod, c.firmaAdi,
                   (SELECT COUNT(*) FROM Tbl_107_CariMesajAlici a WHERE a.mesajID=m.mesajID) AS aliciSayisi,
                   (SELECT COUNT(*) FROM Tbl_108_CariMesajEk e WHERE e.mesajID=m.mesajID) AS ekSayisi
            FROM Tbl_106_CariMesaj m
            LEFT JOIN Tbl_100_Cari c ON c.cariID=m.cariID
            WHERE {' AND '.join(where)}
            ORDER BY m.guncellemeTarihi DESC, m.mesajID DESC
            LIMIT %s
            """,
            tuple(params),
        )
        return {"success": True, "messages": cursor.fetchall() or [], "folder": folder}
    except Error as exc:
        return {"success": False, "messages": [], "folder": folder, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def get_maildesk_message(message_id):
    message_id = _as_int(message_id)
    if not message_id:
        return {"success": False, "error": "Geçerli bir mesaj ID gereklidir."}
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT m.*, c.cariKod, c.firmaAdi,
                   COALESCE(NULLIF(c.firmaAdi, ''), CONCAT(COALESCE(c.ad, ''), ' ', COALESCE(c.soyad, ''))) AS cariAdi
            FROM Tbl_106_CariMesaj m
            LEFT JOIN Tbl_100_Cari c ON c.cariID=m.cariID
            WHERE m.mesajID=%s
            LIMIT 1
            """,
            (message_id,),
        )
        message = cursor.fetchone()
        if not message:
            return {"success": False, "error": "Mesaj bulunamadı."}
        message["recipients"] = _get_recipients(cursor, message_id)
        message["attachments"] = _get_attachments(cursor, message_id)
        return {"success": True, "message": message}
    except Error as exc:
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def get_maildesk_counts():
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT klasor, COUNT(*) AS adet FROM Tbl_106_CariMesaj GROUP BY klasor")
        counts = {row["klasor"]: int(row["adet"]) for row in cursor.fetchall() or []}
        return {"success": True, "counts": counts}
    except Error as exc:
        return {"success": False, "counts": {}, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def _validate_recipient(raw):
    if not isinstance(raw, dict):
        return None, "Alıcı verisi geçersiz."
    address = _clean_text(raw.get("address") or raw.get("aliciAdres"), 320)
    if not EMAIL_RE.match(address):
        return None, f"Geçersiz e-posta adresi: {address or '-'}"
    recipient_type = _clean_text(raw.get("type") or raw.get("aliciTipi") or "TO", 5).upper()
    if recipient_type not in ALLOWED_RECIPIENT_TYPES:
        return None, "Alıcı türü yalnızca TO, CC veya BCC olabilir."
    return {
        "address": address,
        "name": _clean_text(raw.get("name") or raw.get("aliciAd"), 255),
        "type": recipient_type,
        "yetkiliID": _as_int(raw.get("yetkiliID")),
        "yetkiliIletisimID": _as_int(raw.get("yetkiliIletisimID")),
    }, None


def _recipient_values(data):
    recipients = []
    for raw in data.get("recipients") or data.get("aliciListesi") or []:
        recipient, error = _validate_recipient(raw)
        if error:
            return None, error
        recipients.append(recipient)
    return recipients, None


def _insert_recipients(cursor, message_id, recipients):
    for recipient in recipients:
        cursor.execute(
            """
            INSERT INTO Tbl_107_CariMesajAlici
                (mesajID, yetkiliID, yetkiliIletisimID, aliciTipi,
                 aliciAdresSnapshot, aliciAdSnapshot, izinKontrolSonucu)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                message_id,
                recipient["yetkiliID"],
                recipient["yetkiliIletisimID"],
                recipient["type"],
                recipient["address"],
                recipient["name"] or None,
                "MANUEL_ALICI",
            ),
        )


def create_maildesk_draft(data, user_id):
    data = data if isinstance(data, dict) else {}
    recipients, error = _recipient_values(data)
    if error:
        return {"success": False, "error": error}
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            INSERT INTO Tbl_106_CariMesaj
                (cariID, konusmaKodu, klasor, durum, konu, govdeHTML, govdeText, gonderenKullaniciID)
            VALUES (%s, %s, 'DRAFT', 'DRAFT', %s, %s, %s, %s)
            """,
            (
                _as_int(data.get("cariID") or data.get("cari_id")),
                _clean_text(data.get("konusmaKodu"), 160) or None,
                _clean_text(data.get("konu") or data.get("subject"), 500) or None,
                _clean_text(data.get("govdeHTML") or data.get("bodyHTML"), 60000) or None,
                _clean_text(data.get("govdeText") or data.get("bodyText"), 60000) or None,
                _as_int(user_id),
            ),
        )
        message_id = cursor.lastrowid
        _insert_recipients(cursor, message_id, recipients)
        conn.commit()
        return {"success": True, "messageID": message_id, "message": "Taslak kaydedildi."}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def update_maildesk_draft(message_id, data, user_id):
    message_id = _as_int(message_id)
    if not message_id:
        return {"success": False, "error": "Geçerli bir mesaj ID gereklidir."}
    data = data if isinstance(data, dict) else {}
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT klasor, durum FROM Tbl_106_CariMesaj WHERE mesajID=%s FOR UPDATE", (message_id,))
        current = cursor.fetchone()
        if not current:
            return {"success": False, "error": "Taslak bulunamadı."}
        if current["klasor"] != "DRAFT" or current["durum"] != "DRAFT":
            return {"success": False, "error": "Yalnızca taslaklar düzenlenebilir."}
        cursor.execute(
            """
            UPDATE Tbl_106_CariMesaj
            SET cariID=%s, konu=%s, govdeHTML=%s, govdeText=%s,
                guncellemeTarihi=CURRENT_TIMESTAMP
            WHERE mesajID=%s
            """,
            (
                _as_int(data.get("cariID") or data.get("cari_id")),
                _clean_text(data.get("konu") or data.get("subject"), 500) or None,
                _clean_text(data.get("govdeHTML") or data.get("bodyHTML"), 60000) or None,
                _clean_text(data.get("govdeText") or data.get("bodyText"), 60000) or None,
                message_id,
            ),
        )
        if "recipients" in data or "aliciListesi" in data:
            recipients, error = _recipient_values(data)
            if error:
                conn.rollback()
                return {"success": False, "error": error}
            cursor.execute("DELETE FROM Tbl_107_CariMesajAlici WHERE mesajID=%s", (message_id,))
            _insert_recipients(cursor, message_id, recipients)
        conn.commit()
        return {"success": True, "messageID": message_id, "message": "Taslak güncellendi."}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def queue_maildesk_send(message_id, user_id):
    message_id = _as_int(message_id)
    if not message_id:
        return {"success": False, "error": "Geçerli bir mesaj ID gereklidir."}
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Tbl_106_CariMesaj WHERE mesajID=%s FOR UPDATE", (message_id,))
        message = cursor.fetchone()
        if not message:
            return {"success": False, "error": "Mesaj bulunamadı."}
        if message["klasor"] != "DRAFT" or message["durum"] != "DRAFT":
            return {"success": False, "error": "Yalnızca taslaklar gönderim kuyruğuna alınabilir."}
        recipients = _get_recipients(cursor, message_id)
        if not message.get("konu"):
            return {"success": False, "error": "Gönderimden önce konu yazılmalıdır."}
        if not any(row.get("aliciTipi") == "TO" for row in recipients):
            return {"success": False, "error": "En az bir TO alıcısı gereklidir."}
        cursor.execute(
            """
            UPDATE Tbl_106_CariMesaj
            SET klasor='OUTBOX', durum='QUEUED', denemeSayisi=0,
                gonderimTarihi=NULL, nextAttemptAt=CURRENT_TIMESTAMP,
                claimToken=NULL, claimWorkerID=NULL, claimBaslangicTarihi=NULL,
                lastAttemptAt=NULL, guncellemeTarihi=CURRENT_TIMESTAMP
            WHERE mesajID=%s
            """,
            (message_id,),
        )
        cursor.execute(
            """
            INSERT INTO Tbl_109_CariGonderimDenemesi
                (mesajID, denemeNo, durum, baslangicTarihi)
            VALUES (%s, 1, 'QUEUED', CURRENT_TIMESTAMP)
            """,
            (message_id,),
        )
        cursor.execute(
            """
            INSERT INTO Tbl_111_CariMesajAudit
                (mesajID, islemTipi, yeniDegerlerJSON, kullaniciID)
            VALUES (%s, 'QUEUE', %s, %s)
            """,
            (message_id, '{"durum":"QUEUED"}', _as_int(user_id)),
        )
        conn.commit()
        return {"success": True, "messageID": message_id, "message": "İleti gönderim kuyruğuna alındı."}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def _retry_delay_seconds(retry_no):
    retry_no = max(1, int(retry_no or 1))
    return min(3600, 30 * (2 ** (retry_no - 1)))


def _worker_id():
    return _clean_text(
        f"{os.environ.get('HOSTNAME', 'parazit-worker')}:{os.getpid()}",
        160,
    )


def _claim_maildesk_message(message_id, worker_id=None, lease_seconds=300):
    conn = cursor = None
    worker_id = worker_id or _worker_id()
    claim_token = uuid.uuid4().hex
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Tbl_106_CariMesaj WHERE mesajID=%s FOR UPDATE", (message_id,))
        current = cursor.fetchone()
        if not current:
            return {"success": False, "error": "Mesaj bulunamadı."}
        status = current.get("durum")
        folder = current.get("klasor")
        now = datetime.now()
        claim_started = current.get("claimBaslangicTarihi")
        stale = bool(
            status == "PROCESSING"
            and claim_started
            and (now - claim_started).total_seconds() >= lease_seconds
        )
        due = not current.get("nextAttemptAt") or current.get("nextAttemptAt") <= now
        eligible = folder == "OUTBOX" and ((status in {"QUEUED", "RETRY"} and due) or stale)
        if not eligible:
            return {"success": False, "skipped": True, "messageID": message_id}
        attempt_no = int(current.get("denemeSayisi") or 0) + 1
        cursor.execute(
            """
            UPDATE Tbl_106_CariMesaj
            SET durum='PROCESSING', denemeSayisi=%s, claimToken=%s,
                claimWorkerID=%s, claimBaslangicTarihi=CURRENT_TIMESTAMP,
                lastAttemptAt=CURRENT_TIMESTAMP, guncellemeTarihi=CURRENT_TIMESTAMP
            WHERE mesajID=%s
            """,
            (attempt_no, claim_token, worker_id, message_id),
        )
        cursor.execute(
            """
            UPDATE Tbl_109_CariGonderimDenemesi
            SET durum='PROCESSING', baslangicTarihi=CURRENT_TIMESTAMP,
                bitisTarihi=NULL, hataMesaji=NULL
            WHERE mesajID=%s AND denemeNo=%s
            """,
            (message_id, attempt_no),
        )
        if cursor.rowcount == 0:
            cursor.execute(
                """
                INSERT INTO Tbl_109_CariGonderimDenemesi
                    (mesajID, denemeNo, durum, baslangicTarihi)
                VALUES (%s, %s, 'PROCESSING', CURRENT_TIMESTAMP)
                """,
                (message_id, attempt_no),
            )
        cursor.execute(
            """
            INSERT INTO Tbl_111_CariMesajAudit
                (mesajID, islemTipi, yeniDegerlerJSON, degisiklikNedeni)
            VALUES (%s, 'CLAIM', %s, %s)
            """,
            (message_id, json.dumps({"durum": "PROCESSING", "worker": worker_id}, ensure_ascii=False), "Outbox worker lease aldı"),
        )
        conn.commit()
        return {"success": True, "messageID": message_id, "claimToken": claim_token, "attemptNo": attempt_no}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def _update_delivery_result(message_id, attempt_no, success, provider_result=None, error_message=None, claim_token=None):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Tbl_106_CariMesaj WHERE mesajID=%s FOR UPDATE", (message_id,))
        current = cursor.fetchone() or {}
        if not current:
            return {"success": False, "error": "Mesaj bulunamadı."}
        if claim_token and current.get("claimToken") != claim_token:
            return {"success": False, "error": "Mesaj lease sahibi değişmiş; sonuç yazılmadı."}
        if success:
            cursor.execute(
                """
                UPDATE Tbl_106_CariMesaj
                SET klasor='SENT', durum='SENT', providerMessageID=%s,
                    saglayiciKodu=%s, gonderimTarihi=CURRENT_TIMESTAMP,
                    nextAttemptAt=NULL, claimToken=NULL, claimWorkerID=NULL,
                    claimBaslangicTarihi=NULL, guncellemeTarihi=CURRENT_TIMESTAMP
                WHERE mesajID=%s
                """,
                ((provider_result or {}).get("providerMessageID"), (provider_result or {}).get("provider"), message_id),
            )
            cursor.execute(
                """
                UPDATE Tbl_109_CariGonderimDenemesi
                SET durum='SENT', saglayiciKodu=%s, providerResponse=%s,
                    bitisTarihi=CURRENT_TIMESTAMP
                WHERE mesajID=%s AND denemeNo=%s
                """,
                ((provider_result or {}).get("provider"), str(provider_result or {})[:2000], message_id, attempt_no),
            )
            audit_payload = json.dumps({"klasor": "SENT", "durum": "SENT"}, ensure_ascii=False)
            audit_type = "SENT"
        else:
            retries = int(current.get("denemeSayisi") or attempt_no or 0)
            final_failure = retries >= 3
            next_attempt = None if final_failure else (datetime.now() + timedelta(seconds=_retry_delay_seconds(retries)))
            cursor.execute(
                """
                UPDATE Tbl_106_CariMesaj
                SET klasor=%s, durum=%s, sonHataMesaji=%s,
                    sonHataTarihi=CURRENT_TIMESTAMP, nextAttemptAt=%s,
                    claimToken=NULL, claimWorkerID=NULL, claimBaslangicTarihi=NULL,
                    guncellemeTarihi=CURRENT_TIMESTAMP
                WHERE mesajID=%s
                """,
                ("FAILED" if final_failure else "OUTBOX", "FAILED" if final_failure else "RETRY", error_message, next_attempt, message_id),
            )
            cursor.execute(
                """
                UPDATE Tbl_109_CariGonderimDenemesi
                SET durum=%s, hataMesaji=%s, bitisTarihi=CURRENT_TIMESTAMP
                WHERE mesajID=%s AND denemeNo=%s
                """,
                ("FAILED" if final_failure else "RETRY", error_message, message_id, attempt_no),
            )
            audit_payload = json.dumps({"durum": "FAILED" if final_failure else "RETRY", "nextAttemptAt": str(next_attempt) if next_attempt else None}, ensure_ascii=False)
            audit_type = "FAILED" if final_failure else "RETRY"
        cursor.execute(
            """
            INSERT INTO Tbl_111_CariMesajAudit
                (mesajID, islemTipi, yeniDegerlerJSON, degisiklikNedeni)
            VALUES (%s, %s, %s, %s)
            """,
            (message_id, audit_type, audit_payload, error_message),
        )
        conn.commit()
        return {"success": True, "status": audit_type}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def process_maildesk_outbox(limit=10):
    """Kuyruktaki iletileri lease alarak gönderir; cron veya kalıcı worker çağırabilir."""
    from .email_provider import MailProviderError, get_mail_provider

    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT mesajID
            FROM Tbl_106_CariMesaj
            WHERE klasor='OUTBOX'
              AND durum IN ('QUEUED', 'RETRY', 'PROCESSING')
              AND (nextAttemptAt IS NULL OR nextAttemptAt <= CURRENT_TIMESTAMP OR durum='PROCESSING')
            ORDER BY COALESCE(nextAttemptAt, guncellemeTarihi), mesajID
            LIMIT %s
            """,
            (max(1, min(_as_int(limit) or 10, 100)),),
        )
        messages = cursor.fetchall() or []
    except Error as exc:
        return {"success": False, "processed": 0, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)

    try:
        provider = get_mail_provider()
    except MailProviderError as exc:
        return {"success": False, "processed": 0, "error": str(exc)}

    worker_id = _worker_id()
    processed = 0
    results = []
    for candidate in messages:
        message_id = candidate["mesajID"]
        claim = _claim_maildesk_message(message_id, worker_id=worker_id)
        if not claim.get("success"):
            continue
        processed += 1
        attempt_no = claim["attemptNo"]
        claim_token = claim["claimToken"]
        read_result = get_maildesk_message(message_id)
        if not read_result.get("success"):
            error_message = read_result.get("error") or "Mesaj okunamadı."
            result = _update_delivery_result(message_id, attempt_no, False, error_message=error_message, claim_token=claim_token)
            results.append({"messageID": message_id, "success": False, "status": result.get("status", "RETRY"), "error": error_message})
            continue
        message = read_result["message"]
        recipients = message.get("recipients", [])
        try:
            attachment_result = get_maildesk_send_attachments(message_id)
            if not attachment_result.get("success"):
                raise MailProviderError(attachment_result.get("error") or "Ek dosyalar hazırlanamadı.")
            provider_result = provider.send(
                subject=message.get("konu") or "",
                body_text=message.get("govdeText") or "",
                body_html=message.get("govdeHTML") or None,
                recipients=[{"type": row.get("aliciTipi"), "address": row.get("aliciAdresSnapshot")} for row in recipients],
                attachments=attachment_result.get("attachments", []),
            )
            update_result = _update_delivery_result(message_id, attempt_no, True, provider_result, claim_token=claim_token)
            results.append({"messageID": message_id, "success": update_result.get("success", False), "status": "SENT"})
        except Exception as exc:
            error_message = str(exc)[:1000]
            update_result = _update_delivery_result(message_id, attempt_no, False, error_message=error_message, claim_token=claim_token)
            results.append({"messageID": message_id, "success": False, "status": update_result.get("status", "RETRY"), "error": error_message})
    return {"success": True, "processed": processed, "results": results}


def _validate_channel(channel):
    channel = channel if isinstance(channel, dict) else {}
    channel_type = _clean_text(channel.get("kanalTipi") or channel.get("type"), 30).upper()
    value = _clean_text(channel.get("kanalDegeri") or channel.get("value"), 320)
    if channel_type not in {"EMAIL", "MOBILE", "PHONE"}:
        return None, "Kanal türü EMAIL, MOBILE veya PHONE olmalıdır."
    if not value:
        return None, "İletişim değeri boş bırakılamaz."
    if channel_type == "EMAIL" and not EMAIL_RE.match(value):
        return None, "Geçerli bir e-posta adresi girilmelidir."
    return {
        "type": channel_type,
        "value": value,
        "label": _clean_text(channel.get("etiket") or channel.get("label"), 100) or None,
        "primary": 1 if channel.get("birincilMi") or channel.get("primary") else 0,
        "verified": 1 if channel.get("dogrulandiMi") or channel.get("verified") else 0,
    }, None


def _write_contact_audit(cursor, cari_id, operation, before, after, user_id, reason):
    cursor.execute(
        """
        INSERT INTO Tbl_100_CariDegisiklikLog
            (cariID, cariVersiyonID, islemTipi, degisiklikNedeni,
             eskiDegerlerJSON, yeniDegerlerJSON, kullaniciID)
        VALUES (%s, NULL, %s, %s, %s, %s, %s)
        """,
        (
            cari_id,
            operation,
            reason,
            json.dumps(before or {}, ensure_ascii=False, default=str, sort_keys=True),
            json.dumps(after or {}, ensure_ascii=False, default=str, sort_keys=True),
            _as_int(user_id),
        ),
    )


def create_maildesk_contact(data, user_id):
    data = data if isinstance(data, dict) else {}
    cari_id = _as_int(data.get("cariID") or data.get("cari_id"))
    name = _clean_text(data.get("ad") or data.get("firstName"), 100)
    if not cari_id or not name:
        return {"success": False, "error": "Firma ve yetkili adı gereklidir."}
    channels = []
    for raw in data.get("channels") or data.get("iletisimler") or []:
        channel, error = _validate_channel(raw)
        if error:
            return {"success": False, "error": error}
        channels.append(channel)
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT cariID FROM Tbl_100_Cari WHERE cariID=%s LIMIT 1", (cari_id,))
        if not cursor.fetchone():
            return {"success": False, "error": "Firma bulunamadı."}
        role_code = _clean_text(data.get("yetkiliRolKodu") or data.get("roleCode"), 50) or None
        if role_code:
            cursor.execute("SELECT yetkiliRolKodu FROM Tbl_112_CariYetkiliRol WHERE yetkiliRolKodu=%s AND aktifMi=1", (role_code,))
            if not cursor.fetchone():
                return {"success": False, "error": "Yetkili rolü bulunamadı."}
        cursor.execute(
            """
            INSERT INTO Tbl_104_CariYetkili
                (cariID, ad, soyad, unvan, departman, yetkiliRolKodu,
                 aktifMi, notlar, olusturanKullaniciID)
            VALUES (%s, %s, %s, %s, %s, %s, 1, %s, %s)
            """,
            (
                cari_id, name, _clean_text(data.get("soyad") or data.get("lastName"), 100) or None,
                _clean_text(data.get("unvan") or data.get("title"), 150) or None,
                _clean_text(data.get("departman") or data.get("department"), 100) or None,
                role_code, _clean_text(data.get("notlar") or data.get("notes"), 500) or None, _as_int(user_id),
            ),
        )
        contact_id = cursor.lastrowid
        for channel in channels:
            cursor.execute(
                """
                INSERT INTO Tbl_105_CariYetkiliIletisim
                    (yetkiliID, kanalTipi, kanalDegeri, etiket, birincilMi, dogrulandiMi, olusturanKullaniciID)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (contact_id, channel["type"], channel["value"], channel["label"], channel["primary"], channel["verified"], _as_int(user_id)),
            )
        _write_contact_audit(cursor, cari_id, "CONTACT_PERSON_CREATE", None, {"yetkiliID": contact_id, "ad": name, "channelCount": len(channels)}, user_id, _clean_text(data.get("reason"), 500) or "Firma kontağı eklendi")
        conn.commit()
        return {"success": True, "yetkiliID": contact_id, "message": "Firma kontağı kaydedildi."}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def update_maildesk_contact(contact_id, data, user_id):
    contact_id = _as_int(contact_id)
    data = data if isinstance(data, dict) else {}
    if not contact_id:
        return {"success": False, "error": "Geçerli bir yetkili ID gereklidir."}
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Tbl_104_CariYetkili WHERE yetkiliID=%s FOR UPDATE", (contact_id,))
        before = cursor.fetchone()
        if not before:
            return {"success": False, "error": "Firma kontağı bulunamadı."}
        role_code = _clean_text(data.get("yetkiliRolKodu") or data.get("roleCode"), 50) or None
        if role_code:
            cursor.execute("SELECT yetkiliRolKodu FROM Tbl_112_CariYetkiliRol WHERE yetkiliRolKodu=%s AND aktifMi=1", (role_code,))
            if not cursor.fetchone():
                return {"success": False, "error": "Yetkili rolü bulunamadı."}
        cursor.execute(
            """
            UPDATE Tbl_104_CariYetkili
            SET ad=%s, soyad=%s, unvan=%s, departman=%s, yetkiliRolKodu=%s,
                aktifMi=%s, notlar=%s, guncellemeTarihi=CURRENT_TIMESTAMP
            WHERE yetkiliID=%s
            """,
            (
                _clean_text(data.get("ad") or data.get("firstName"), 100) or before.get("ad"),
                _clean_text(data.get("soyad") or data.get("lastName"), 100) or None,
                _clean_text(data.get("unvan") or data.get("title"), 150) or None,
                _clean_text(data.get("departman") or data.get("department"), 100) or None,
                role_code, 1 if data.get("aktifMi", True) else 0,
                _clean_text(data.get("notlar") or data.get("notes"), 500) or None, contact_id,
            ),
        )
        cursor.execute("SELECT * FROM Tbl_104_CariYetkili WHERE yetkiliID=%s", (contact_id,))
        after = cursor.fetchone()
        _write_contact_audit(cursor, before["cariID"], "CONTACT_PERSON_UPDATE", before, after, user_id, _clean_text(data.get("reason"), 500) or "Firma kontağı güncellendi")
        conn.commit()
        return {"success": True, "yetkiliID": contact_id, "message": "Firma kontağı güncellendi."}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def deactivate_maildesk_contact(contact_id, user_id, reason=None):
    contact_id = _as_int(contact_id)
    if not contact_id:
        return {"success": False, "error": "Geçerli bir yetkili ID gereklidir."}
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM Tbl_104_CariYetkili WHERE yetkiliID=%s FOR UPDATE", (contact_id,))
        before = cursor.fetchone()
        if not before:
            return {"success": False, "error": "Firma kontağı bulunamadı."}
        cursor.execute("UPDATE Tbl_104_CariYetkili SET aktifMi=0, guncellemeTarihi=CURRENT_TIMESTAMP WHERE yetkiliID=%s", (contact_id,))
        cursor.execute("UPDATE Tbl_105_CariYetkiliIletisim SET aktifMi=0 WHERE yetkiliID=%s", (contact_id,))
        _write_contact_audit(cursor, before["cariID"], "CONTACT_PERSON_DEACTIVATE", before, {"yetkiliID": contact_id, "aktifMi": 0}, user_id, reason or "Firma kontağı pasifleştirildi")
        conn.commit()
        return {"success": True, "message": "Firma kontağı pasifleştirildi."}
    except Error as exc:
        if conn:
            conn.rollback()
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def add_maildesk_attachments(message_id, file_storages, user_id):
    from .attachments import persist_upload

    message_id = _as_int(message_id)
    if not message_id:
        return {"success": False, "error": "Geçerli bir mesaj ID gereklidir."}
    conn = cursor = None
    saved_files = []
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT mesajID, klasor, durum, cariID FROM Tbl_106_CariMesaj WHERE mesajID=%s FOR UPDATE", (message_id,))
        message = cursor.fetchone()
        if not message:
            return {"success": False, "error": "Mesaj bulunamadı."}
        if message["klasor"] != "DRAFT" or message["durum"] != "DRAFT":
            return {"success": False, "error": "Yalnızca taslağa ek dosya eklenebilir."}
        for file_storage in file_storages or []:
            metadata = persist_upload(file_storage)
            if not metadata.get("success"):
                conn.rollback()
                return {"success": False, "error": metadata.get("error")}
            saved_files.append(metadata)
            cursor.execute(
                """
                INSERT INTO Tbl_110_CariDosya
                    (cariID, yukleyenKullaniciID, gorunenDosyaAdi, storageKey,
                     mimeType, byteSize, sha256, dosyaKategorisi, guvenlikDurumu, guvenlikMesaji)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'MAIL_EK', 'PASSED', 'Allowlist ve içerik imzası doğrulandı')
                """,
                (message["cariID"], _as_int(user_id), metadata["original_name"], metadata["storage_key"], metadata["mime_type"], metadata["byte_size"], metadata["sha256"]),
            )
            file_id = cursor.lastrowid
            cursor.execute(
                """
                INSERT INTO Tbl_108_CariMesajEk
                    (mesajID, ekTipi, dosyaID, gorunenDosyaAdi, mimeType, byteSize, sha256)
                VALUES (%s, 'DOSYA', %s, %s, %s, %s, %s)
                """,
                (message_id, file_id, metadata["original_name"], metadata["mime_type"], metadata["byte_size"], metadata["sha256"]),
            )
        if saved_files:
            cursor.execute(
                """
                INSERT INTO Tbl_111_CariMesajAudit
                    (mesajID, islemTipi, yeniDegerlerJSON, kullaniciID)
                VALUES (%s, 'ATTACHMENT_ADD', %s, %s)
                """,
                (message_id, json.dumps({"count": len(saved_files), "files": [item["original_name"] for item in saved_files]}, ensure_ascii=False), _as_int(user_id)),
            )
        conn.commit()
        return {"success": True, "messageID": message_id, "count": len(saved_files), "message": "Ek dosyalar taslağa eklendi."}
    except Error as exc:
        if conn:
            conn.rollback()
        for metadata in saved_files:
            try:
                metadata["target"].unlink(missing_ok=True)
            except Exception:
                pass
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def get_maildesk_send_attachments(message_id):
    result = get_maildesk_message(message_id)
    if not result.get("success"):
        return result
    from .attachments import read_storage_file

    attachments = []
    for row in result["message"].get("attachments", []):
        if row.get("guvenlikDurumu") != "PASSED":
            return {"success": False, "error": "Güvenlik taraması tamamlanmamış ek dosya gönderilemez."}
        content = read_storage_file(row.get("storageKey"))
        if content is None:
            return {"success": False, "error": f"Ek dosya bulunamadı: {row.get('gorunenDosyaAdi') or '-'}"}
        attachments.append({"filename": row.get("gorunenDosyaAdi"), "mimeType": row.get("mimeType"), "content": content})
    return {"success": True, "attachments": attachments}


def get_firma_directory(search=None, limit=200):
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        params = []
        where = ["COALESCE(c.durum, 1)=1"]
        if search:
            term = f"%{_clean_text(search, 120)}%"
            where.append("(c.firmaAdi LIKE %s OR c.cariKod LIKE %s OR c.vergiNo LIKE %s)")
            params.extend([term, term, term])
        params.append(max(1, min(_as_int(limit) or 200, 1000)))
        cursor.execute(
            f"""
            SELECT c.cariID, c.cariKod, c.firmaAdi, c.ad, c.soyad,
                   c.vergiNo, c.vergiStatusu, c.durum,
                   (SELECT COUNT(DISTINCT y.yetkiliID)
                    FROM Tbl_104_CariYetkili y
                    WHERE y.cariID=c.cariID AND y.aktifMi=1) AS yetkiliSayisi,
                   (SELECT COUNT(*)
                    FROM Tbl_103_Iletisim i
                    WHERE i.cariID=c.cariID) AS genelIletisimSayisi
            FROM Tbl_100_Cari c
            WHERE {' AND '.join(where)}
            ORDER BY COALESCE(NULLIF(c.firmaAdi, ''), CONCAT(COALESCE(c.ad, ''), ' ', COALESCE(c.soyad, ''))), c.cariID
            LIMIT %s
            """,
            tuple(params),
        )
        return {"success": True, "firms": cursor.fetchall() or []}
    except Error as exc:
        return {"success": False, "firms": [], "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)


def get_firma_contact_detail(cari_id):
    cari_id = _as_int(cari_id)
    if not cari_id:
        return {"success": False, "error": "Geçerli bir firma ID gereklidir."}
    conn = cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            """
            SELECT c.cariID, c.cariKod, c.firmaAdi, c.ad, c.soyad,
                   c.vergiNo, c.tckn, c.vergiDairesi, c.vergiStatusu,
                   c.vergiMukellefiMi, c.durum, c.adres, c.il, c.ilce, c.pk
            FROM Tbl_100_Cari c
            WHERE c.cariID=%s
            LIMIT 1
            """,
            (cari_id,),
        )
        firm = cursor.fetchone()
        if not firm:
            return {"success": False, "error": "Firma bulunamadı."}
        general_communications = []
        try:
            cursor.execute(
                """
                SELECT i.iletisimID, i.iletisimTipID, t.iletisimAdi AS iletisimTipAdi,
                       i.iletisimAciklama, i.varsayilanMi
                FROM Tbl_103_Iletisim i
                LEFT JOIN Tbl_121_IletisimTipi t ON t.iletisimTipID=i.iletisimTipID
                WHERE i.cariID=%s
                ORDER BY i.varsayilanMi DESC, t.iletisimAdi, i.iletisimID
                """,
                (cari_id,),
            )
            general_communications = cursor.fetchall() or []
        except Error:
            general_communications = []
        contacts_result = get_maildesk_contacts(cari_id=cari_id)
        return {
            "success": True,
            "firma": firm,
            "general_communications": general_communications,
            "contacts": contacts_result.get("contacts", []) if contacts_result.get("success") else [],
            "warning": contacts_result.get("error"),
        }
    except Error as exc:
        return {"success": False, "error": _safe_error(exc)}
    finally:
        _close(cursor, conn)
