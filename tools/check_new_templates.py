import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app

TEMPLATES = [
    "stok/index.html",
    "stok/detay.html",
    "modelhane/index.html",
    "modelhane/yeni.html",
    "modelhane/detay.html",
    "siparis/index.html",
    "siparis/alinan.html",
    "siparis/verilen.html",
    "siparis/yeni.html",
    "siparis/detay.html",
]

for template_name in TEMPLATES:
    app.jinja_env.get_template(template_name)
    print(f"OK {template_name}")
