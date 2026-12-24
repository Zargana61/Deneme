import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/')
def index():
    return '''
        <!DOCTYPE html>
        <html lang="tr">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Parazit ERP Soru-Cevap</title>
            <style>
                body {
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                    margin: 0;
                    background-color: #f4f6f9;
                }
                .container {
                    background: white;
                    padding: 30px;
                    border-radius: 12px;
                    box-shadow: 0 4px 15px rgba(0,0,0,0.1);
                    text-align: center;
                    width: 400px;
                }
                h1 { color: #333; margin-bottom: 20px; font-size: 24px; }
                input[type="text"] {
                    width: 80%;
                    padding: 12px;
                    font-size: 16px;
                    border: 2px solid #ddd;
                    border-radius: 8px;
                    outline: none;
                }
                button {
                    margin-top: 15px;
                    padding: 12px 25px;
                    font-size: 16px;
                    background-color: #5c6bc0;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    cursor: pointer;
                }
                #result {
                    margin-top: 25px;
                    font-size: 16px;
                    color: #444;
                    line-height: 1.5;
                    text-align: left;
                    background: #f9f9f9;
                    padding: 15px;
                    border-radius: 8px;
                    border-left: 4px solid #5c6bc0;
                    min-height: 40px;
                }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Parazit AI Soru-Cevap</h1>
                <input type="text" id="question" placeholder="Sorunuzu buraya yazın...">
                <br>
                <button onclick="sendQuestion()">Yapay Zekaya Sor</button>
                <div id="result">Cevap burada görünecek...</div>
            </div>

            <script>
                async function sendQuestion() {
                    const question = document.getElementById('question').value;
                    const resultDiv = document.getElementById('result');
                    if (question) {
                        resultDiv.innerText = 'Düşünülüyor...';
                        try {
                            // Hatalı /ask adresi yerine tam ve mutlak URL verildi
                            const response = await fetch('http://127.0.0', {
                                method: 'POST',
                                headers: {
                                    'Content-Type': 'application/json'
                                },
                                body: JSON.stringify({ question })
                            });
                            const data = await response.json();
                            resultDiv.innerText = data.response;
                        } catch (error) {
                            resultDiv.innerText = 'Sorun cevaplanırken bir bağlantı hatası oluştu.';
                        }
                    }
                }
            </script>
        </body>
        </html>
    '''

@app.route('/ask', methods=['POST'])
def ask():
    question = request.json.get('question')
    if not question:
        return jsonify({'error': 'Soru gereklidir.'}), 400

    data = {
        'model': 'qwen2.5-coder:7b',
        'prompt': question,
        'stream': False
    }
    
    try:
        response = requests.post('http://127.0.0', json=data, timeout=60)
        return jsonify({'response': response.json()['response']})
    except Exception as e:
        return jsonify({'response': f'Ollama baglanti hatasi: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5050, debug=True)
