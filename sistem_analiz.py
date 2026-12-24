import os
import sys

def dosya_oku(yol):
    if not os.path.exists(yol):
        return f"HATA: {yol} dosyası bulunamadı!"
    try:
        with open(yol, 'r', encoding='utf-8') as f:
            lines = f.readlines()
            # Sadece önemli satırları ve URL tanımlarını ayıkla
            sonuc = []
            for i, line in enumerate(lines):
                if "OLLAMA" in line or "url" in line.lower() or "bp" in line or "blueprint" in line.lower():
                    sonuc.append(f"  Satır {i+1}: {line.strip()}")
            return "\n".join(sonuc) if sonuc else "  [Ollama veya URL tanımı bu dosyada bulunamadı]"
    except Exception as e:
        return f"HATA: Okunurken hata oluştu -> {str(e)}"

print("=" * 70)
print("             PARAZİT ERP - DETAYLI KOD VE ROTA ANALİZİ")
print("=" * 70)

print("\n[1] ai_assistant/routes.py İncelemesi:")
print(dosya_oku("ai_assistant/routes.py"))

print("\n[2] app.py İçindeki Blueprint Kayıtları:")
print(dosya_oku("app.py"))

print("\n[3] Çevre Değişkenleri (Environment Variables):")
print(f"  - OLLAMA_URL: {os.environ.get('OLLAMA_URL', 'TANIMLANMAMIŞ')}")

print("\n" + "=" * 70)
print(" Analiz Bitti. Lütfen yukarıdaki satırları benimle paylaşın.")
print("=" * 70)
