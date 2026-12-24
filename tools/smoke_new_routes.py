import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app

app.config.update(TESTING=True, SECRET_KEY='test-secret')
client = app.test_client()

with client.session_transaction() as session:
    session['user_id'] = 1
    session['kullanici_adi'] = 'admin'
    session['YetkiKodu'] = 'ADMIN'
    session['adsoyad'] = 'Test Admin'

for path in ('/stok/', '/modelhane/', '/siparis/', '/siparis/alinan', '/siparis/verilen'):
    response = client.get(path)
    assert response.status_code == 200, (path, response.status_code)
    print(f'OK {path}')
