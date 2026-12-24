# Cari iletişim ve belge paylaşım analiz kaynakları

1. OWASP File Upload Cheat Sheet — yüklenen dosyalarda allowlist, MIME/signature doğrulama, UUID dosya adı, boyut limiti, yetkilendirme, webroot dışı depolama, antivirüs/sandbox/CDR ve CSRF kontrolleri:
   https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html

2. Microsoft Graph `sendMail` — JSON/MIME gönderim, inline file attachment, 202 Accepted davranışı, `Mail.Send` izinleri ve taslak gönderim modeli:
   https://learn.microsoft.com/en-us/graph/api/user-sendmail?view=graph-rest-1.0

3. Microsoft Graph message attachments — file/item/reference attachment türleri ve ek boyut sınırı örneği:
   https://learn.microsoft.com/en-us/graph/api/message-post-attachments?view=graph-rest-1.0

4. RFC 2045 — MIME-Version, Content-Type, Content-Transfer-Encoding ve multipart mesaj gövdesi standardı:
   https://datatracker.ietf.org/doc/html/rfc2045

5. Microsoft Graph — Create draft message; taslakların Drafts klasörüne kaydedilmesi, sonradan güncellenmesi ve ardından gönderilmesi:
   https://learn.microsoft.com/en-us/graph/api/user-post-messages?view=graph-rest-1.0

6. Microsoft Graph — Message resource; alıcılar, conversationId, draft/sent metadata, custom properties ve mesaj ekleri:
   https://learn.microsoft.com/en-us/graph/api/resources/message?view=graph-rest-1.0

7. Microsoft Support — Outlook People overview; kişi listesi, arama, kişi kartı, doğrudan mesaj/meeting aksiyonları ve linked contacts yaklaşımı:
   https://support.microsoft.com/en-us/outlook/people-overview-outlook-web-app

8. Microsoft Support — View sent email; Sent Items, Outbox ve gönderilen mesaj araması:
   https://support.microsoft.com/en-us/outlook/view-sent-email
