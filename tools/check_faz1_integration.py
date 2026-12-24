import sys

sys.path.insert(0, '.')

from app import app

expected = {
    'stok.index',
    'stok.yeni_stok',
    'stok.detay',
    'stok.tedarikci_ekle',
    'modelhane.index',
    'modelhane.yeni_model',
    'modelhane.detay',
    'modelhane.renk_ekle',
    'modelhane.sku_ekle',
    'siparis.index',
    'siparis.alinan',
    'siparis.verilen',
    'siparis.yeni',
    'siparis.detay',
}
actual = {rule.endpoint for rule in app.url_map.iter_rules()}
missing = sorted(expected - actual)
if missing:
    print('MISSING:', ', '.join(missing))
    raise SystemExit(1)

for endpoint in sorted(expected):
    rules = sorted(str(rule) for rule in app.url_map.iter_rules() if rule.endpoint == endpoint)
    print(f'OK {endpoint}: {", ".join(rules)}')
