import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr


class MailProviderError(RuntimeError):
    pass


class BaseMailProvider:
    code = "BASE"

    def send(self, *, subject, body_text, recipients, attachments=None):
        raise NotImplementedError

    def test_connection(self):
        raise NotImplementedError


class SmtpMailProvider(BaseMailProvider):
    code = "SMTP"
    DEFAULT_TIMEOUT = 20

    def __init__(self, config=None):
        if config is None:
            from adminpanel.services.mail_config_service import get_effective_config
            config = get_effective_config()
        config = config or {}
        self.host = str(config.get("host", config.get("MAIL_SMTP_HOST", "")) or "").strip()
        if self.host:
            try:
                from adminpanel.services.mail_config_service import validate_smtp_host
                self.host = validate_smtp_host(self.host)
            except Exception as exc:
                raise MailProviderError(str(exc)[:500]) from exc
        try:
            self.port = int(config.get("port", config.get("MAIL_SMTP_PORT", 587)) or 587)
        except (TypeError, ValueError) as exc:
            raise MailProviderError("SMTP port geçersiz.") from exc
        self.security_mode = str(
            config.get("securityMode", config.get("MAIL_SMTP_SECURITY_MODE", "")) or ""
        ).strip().upper()
        if not self.security_mode:
            use_tls = str(config.get("MAIL_SMTP_USE_TLS", os.environ.get("MAIL_SMTP_USE_TLS", "1"))).lower()
            self.security_mode = "STARTTLS" if use_tls not in {"0", "false", "no"} else "NONE"
        if self.security_mode not in {"STARTTLS", "SSL", "NONE"}:
            raise MailProviderError("SMTP güvenlik modu STARTTLS, SSL veya NONE olmalıdır.")
        self.username = str(config.get("username", config.get("MAIL_SMTP_USERNAME", "")) or "").strip()
        self.password = str(config.get("password", config.get("MAIL_SMTP_PASSWORD", "")) or "")
        self.sender = str(config.get("senderAddress", config.get("MAIL_FROM", self.username)) or self.username).strip()
        self.sender_name = str(config.get("senderName", config.get("MAIL_FROM_NAME", "")) or "").strip()
        self.reply_to = str(config.get("replyTo", config.get("MAIL_REPLY_TO", "")) or "").strip()
        self.source = str(config.get("source", "ENV") or "ENV")

    def is_configured(self):
        return bool(self.host and self.sender)

    def _validate_before_connect(self):
        if not self.is_configured():
            raise MailProviderError("SMTP ayarları yapılandırılmamış.")
        if not 1 <= self.port <= 65535:
            raise MailProviderError("SMTP port geçersiz.")
        if self.username and not self.password:
            raise MailProviderError("SMTP kullanıcı adı var ancak parola tanımlı değil.")

    def _open_connection(self):
        self._validate_before_connect()
        try:
            if self.security_mode == "SSL":
                smtp = smtplib.SMTP_SSL(
                    self.host,
                    self.port,
                    timeout=self.DEFAULT_TIMEOUT,
                    context=ssl.create_default_context(),
                )
            else:
                smtp = smtplib.SMTP(self.host, self.port, timeout=self.DEFAULT_TIMEOUT)
                if self.security_mode == "STARTTLS":
                    smtp.starttls()
            if self.username:
                smtp.login(self.username, self.password)
            return smtp
        except (OSError, smtplib.SMTPException) as exc:
            raise MailProviderError(str(exc)[:1000]) from exc

    def _build_message(self, *, subject, body_text, recipients, attachments=None, body_html=None):
        message = EmailMessage()
        message["Subject"] = subject or ""
        message["From"] = formataddr((self.sender_name, self.sender)) if self.sender_name else self.sender
        if self.reply_to:
            message["Reply-To"] = self.reply_to
        for recipient in recipients or []:
            address = recipient.get("address")
            if not address:
                continue
            header = str(recipient.get("type", "TO")).upper()
            if header not in {"TO", "CC", "BCC"}:
                continue
            message[header] = ", ".join(filter(None, [message.get(header), address]))
        if body_html:
            message.set_content(body_text or "")
            message.add_alternative(body_html, subtype="html")
        else:
            message.set_content(body_text or "")
        for attachment in attachments or []:
            content = attachment.get("content")
            if not content:
                continue
            mime_type = attachment.get("mimeType") or "application/octet-stream"
            maintype, _, subtype = mime_type.partition("/")
            message.add_attachment(
                content,
                maintype=maintype or "application",
                subtype=subtype or "octet-stream",
                filename=attachment.get("filename") or "ek.bin",
            )
        return message

    def test_connection(self):
        self._validate_before_connect()
        smtp = None
        try:
            smtp = self._open_connection()
            return {
                "success": True,
                "provider": self.code,
                "host": self.host,
                "port": self.port,
                "securityMode": self.security_mode,
                "source": self.source,
                "message": "SMTP bağlantısı ve kimlik doğrulama başarılı.",
            }
        except MailProviderError:
            raise
        except (OSError, smtplib.SMTPException) as exc:
            raise MailProviderError(str(exc)[:1000]) from exc
        finally:
            if smtp is not None:
                try:
                    smtp.quit()
                except Exception:
                    try:
                        smtp.close()
                    except Exception:
                        pass

    def send(self, *, subject, body_text, recipients, attachments=None, body_html=None):
        message = self._build_message(
            subject=subject,
            body_text=body_text,
            body_html=body_html,
            recipients=recipients,
            attachments=attachments,
        )
        smtp = None
        try:
            smtp = self._open_connection()
            smtp.send_message(message)
        except MailProviderError:
            raise
        except (OSError, smtplib.SMTPException) as exc:
            raise MailProviderError(str(exc)[:1000]) from exc
        finally:
            if smtp is not None:
                try:
                    smtp.quit()
                except Exception:
                    try:
                        smtp.close()
                    except Exception:
                        pass
        return {
            "providerMessageID": message.get("Message-ID"),
            "provider": self.code,
            "securityMode": self.security_mode,
            "source": self.source,
        }


def get_mail_provider(config=None):
    if config is None:
        provider_name = os.environ.get("MAIL_PROVIDER", "SMTP").strip().upper()
    else:
        provider_name = str(config.get("providerCode", config.get("MAIL_PROVIDER", "SMTP")) or "SMTP").strip().upper()
    if provider_name == "SMTP":
        return SmtpMailProvider(config)
    raise MailProviderError(f"Desteklenmeyen e-posta sağlayıcısı: {provider_name}")
