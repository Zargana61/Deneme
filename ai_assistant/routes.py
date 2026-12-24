# ai_assistant/routes.py
import uuid
from datetime import datetime, timezone

from flask import Blueprint, render_template, request, jsonify, session

from .db_helper import ChatDB
from .document_processor import DocumentProcessor
from .ollama_client import OllamaClient

ai_bp = Blueprint('ai_assistant', __name__, template_folder='.')
ollama_client = OllamaClient()


@ai_bp.route('/', methods=['GET'])
def ai_index():
    return render_template('ai_assistant_index.html', now=datetime.now(timezone.utc))


@ai_bp.route('/session/new', methods=['POST'])
def ai_session_new():
    payload = request.get_json(silent=True) or {}
    if not payload:
        return jsonify({'success': False, 'error': 'Oturum verisi eksik'}), 400
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'success': False, 'error': 'Oturum bulunamadı'}), 401
    result = ChatDB.create_session(user_id, payload.get('title', 'Yeni sohbet'))
    return jsonify(result)


@ai_bp.route('/parazit-ai', methods=['GET'])
def parazit_ai():
    return render_template('ai_assistant_index.html', now=datetime.now(timezone.utc))


@ai_bp.route('/test', methods=['GET'])
def test_connection():
    models, err = ollama_client.get_models()
    if err:
        return jsonify({'status': 'disconnected', 'error': err}), 500
    return jsonify({'status': 'connected'})


@ai_bp.route('/api/models', methods=['GET'])
def get_models():
    models, err = ollama_client.get_models()
    if err:
        return jsonify({'models': [], 'error': err}), 500
    return jsonify({'models': [{'name': m} for m in models]})


@ai_bp.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'Dosya seçilmedi'}), 400

    file = request.files['file']
    selected_model = request.form.get('model', 'gemma:2b')

    if file.filename == '':
        return jsonify({'error': 'Geçersiz dosya adı'}), 400

    try:
        file.stream.seek(0, 2)
        size = file.stream.tell()
        file.stream.seek(0)
        if size > 5 * 1024 * 1024:
            return jsonify({'error': 'Dosya boyutu 5 MB üzerinde olamaz.'}), 413
    except Exception:
        pass

    try:
        doc_id = str(uuid.uuid4())
        chunk_count = DocumentProcessor.process_and_index(file, doc_id)

        summary_context = DocumentProcessor.search_similar_context(
            query='Sistem Mimarisi, Genel Özet ve İletişim Detayları', top_k=5
        )

        prompt = (
            f"Aşağıdaki metin '{file.filename}' isimli dokümandan alınmıştır.\n"
            f"Lütfen bu belgenin ana fikrini, öne çıkan noktalarını detaylıca özetle:\n\n"
            f"{summary_context}"
        )

        analysis, err = ollama_client.generate(selected_model, prompt)
        if err:
            return jsonify({'error': f"Model analizi başarısız: {err}"}), 500

        return jsonify({
            'analysis': analysis,
            'file_info': {
                'original_name': file.filename,
                'doc_id': doc_id,
                'chunks_processed': chunk_count
            }
        })

    except RuntimeError as exc:
        return jsonify({'error': str(exc)}), 503
    except Exception as e:
        return jsonify({'error': f'Dosya işleme hatası: {str(e)}'}), 500


@ai_bp.route('/ask', methods=['POST'])
def ask_ai():
    data = request.get_json() or {}
    question = data.get('question', '')
    selected_model = data.get('model', 'gemma:2b')

    if not question:
        return jsonify({'error': 'Soru alanı boş olamaz'}), 400

    relevant_context = DocumentProcessor.search_similar_context(query=question, top_k=4)

    if relevant_context:
        final_prompt = (
            f"Sen Parazit ERP Yapay Zeka Asistanısın. Yüklenen doküman bilgilerini dikkate alarak yanıt ver.\n\n"
            f"DOKÜMAN BAĞLAMI:\n{relevant_context}\n\n"
            f"KULLANICI SORUSU: {question}\n\n"
            f"CEVAP:"
        )
    else:
        final_prompt = f"Sen Parazit ERP Yapay Zeka Asistanısın.\nKULLANICI SORUSU: {question}\nCEVAP:"

    response_text, err = ollama_client.generate(selected_model, final_prompt)
    if err:
        return jsonify({'error': f"Yanıt üretilemedi: {err}"}), 500

    return jsonify({'response': response_text})
