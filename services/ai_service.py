
import requests
import json

class AIService:
    def __init__(self):
        # Colab çıktısında aldığınız güncel localtunnel URL'sini buraya yazın
        self.base_url = "https://twelve-schools-tease.loca.lt"

    def ask_ai(self, prompt, system_message=""):
        # localtunnel onayını ve HTTP istek engellerini aşmak için gerekli başlıklar
        headers = {
            "Content-Type": "application/json",
            "Bypass-Tunnel-Reminder": "true",
            "User-Agent": "Mozilla/5.0"
        }
        
        # Ollama API endpoint'i
        url = f"{self.base_url}/api/generate"
        
        # Qwen 2.5 Coder modeli için gönderilecek veri yapısı
        payload = {
            "model": "qwen2.5-coder:7b",
            "prompt": f"{system_message}\nKullanıcı: {prompt}",
            "stream": False
        }

        try:
            # Colab yanıt süresini dikkate alarak 60 saniyelik zaman aşımı tanıyoruz
            response = requests.post(url, json=payload, headers=headers, timeout=60)
            
            if response.status_code == 200:
                data = response.json()
                return data.get("response", "Yanıt alınamadı.")
            else:
                return f"Yapay zeka tünel hatası (HTTP {response.status_code}): {response.text}"
                
        except requests.exceptions.Timeout:
            return "Yapay zeka yanıt verme süresi aşıldı (Timeout). Model Colab üzerinde işlenirken gecikti."
        except requests.exceptions.ConnectionError:
            return "Yapay zeka bağlantı hatası (Colab açık mı? URL güncel mi?)"
        except Exception as e:
            return f"Beklenmeyen bir hata oluştu: {str(e)}"
