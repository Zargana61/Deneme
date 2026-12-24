# ai_assistant/ollama_client.py
import os
import json
import urllib.request
from urllib.error import URLError, HTTPError

class OllamaClient:
    def __init__(self, base_url: str = None):
        # Son aldığınız Colab tünel adresi varsayılan olarak tanımlanmıştır
        default_url = os.getenv("COLAB_TUNNEL_URL", "https://seeker-nutritional-requirement-fuji.trycloudflare.com/")
        self.base_url = (base_url or default_url).rstrip('/')

    def _make_request(self, endpoint: str, payload: dict = None, method: str = 'GET', timeout: int = 120):
        url = f"{self.base_url}{endpoint}"
        headers = {
            'Content-Type': 'application/json',
            'Bypass-Tunnel-Remainder': 'true',
            'User-Agent': 'Mozilla/5.0'
        }
        
        data = json.dumps(payload).encode('utf-8') if payload else None
        req = urllib.request.Request(url, data=data, headers=headers, method=method)

        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode('utf-8')), None
        except HTTPError as e:
            return None, f"HTTP Hatası ({e.code}): Colab sunucusu yanıt vermedi."
        except URLError as e:
            return None, f"Colab tüneline ulaşılamıyor ({e.reason}). Tünel adresi değişmiş olabilir."
        except Exception as e:
            return None, f"Bağlantı Hatası: {str(e)}"

    def get_models(self):
        data, err = self._make_request('/api/tags', method='GET', timeout=10)
        if err:
            return [], err
        models = [m['name'] for m in data.get('models', [])]
        return models, None

    def generate(self, model: str, prompt: str):
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False
        }
        data, err = self._make_request('/api/generate', payload=payload, method='POST', timeout=180)
        if err:
            return None, err
        return data.get('response', ''), None