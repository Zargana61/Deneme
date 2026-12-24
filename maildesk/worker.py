from .services import process_maildesk_outbox


def run_once(limit=10):
    """Cron veya kalıcı worker tarafından tek çevrim çalıştırılır."""
    return process_maildesk_outbox(limit=limit)
