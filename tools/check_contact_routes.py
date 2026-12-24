from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from flask import render_template

from app import app
from tools.check_cari_template import helpers
from cari.services import get_lookup_definitions

with app.test_request_context('/cari/'):
    rules = {rule.rule for rule in app.url_map.iter_rules()}
    required = {
        '/cari/api/communications/<int:cari_id>',
        '/cari/api/communications',
        '/cari/api/communications/<int:communication_id>',
        '/cari/api/communications/<int:cari_id>/<int:communication_id>',
    }
    missing = required - rules
    if missing:
        raise SystemExit(f'MISSING_ROUTES={sorted(missing)}')
    html = render_template(
        'cari/index.html',
        cariler=[{
            'cariID': 2,
            'cariKod': 'CR-002',
            'firmaAdi': 'Örnek Firma A.Ş.',
            'ad': None,
            'soyad': None,
            'cariTipAdi': 'Müşteri',
            'vergiDairesi': '',
            'vergiNo': '',
            'adres': '',
            'il': '',
            'ilce': '',
            'durum': 1,
        }],
        stats={'total': 1, 'active': 1, 'passive': 0, 'e_invoice': 0},
        helpers=helpers,
        lookup_definitions=get_lookup_definitions(),
        can_write=True,
    )
    for marker in ('openCommunicationModal(2', 'Örnek Firma', 'communicationModal', '/cari/api/communications/'):
        if marker not in html:
            raise SystemExit(f'MISSING_HTML_MARKER={marker}')
print('CONTACT_ROUTE_RENDER_OK')
