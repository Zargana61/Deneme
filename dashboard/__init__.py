# Flask Blueprint modülünü import ediyoruz
from flask import Blueprint

# Dashboard blueprint'ini oluşturuyoruz
dashboard_bp = Blueprint(
    "dashboard",  # Blueprint ismi (diğer yerlerde bu isimle referans alınacak)
    __name__,     # Mevcut modülün ismi (__init__.py)
    template_folder="templates"  # Blueprint'e özel template klasörü yolu
)
