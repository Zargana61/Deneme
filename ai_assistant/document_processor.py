# ai_assistant/document_processor.py
import io

try:
    import chromadb
    from chromadb.config import Settings
except ImportError:  # pragma: no cover - optional dependency in local/test env
    chromadb = None
    Settings = None

try:
    from sentence_transformers import SentenceTransformer
except ImportError:  # pragma: no cover - optional dependency in local/test env
    SentenceTransformer = None

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover - optional dependency in local/test env
    PdfReader = None


class DocumentProcessor:
    _embedding_model = None
    _chroma_client = None
    _collection = None

    @classmethod
    def _get_embedding_model(cls):
        if SentenceTransformer is None:
            raise RuntimeError("sentence-transformers bağımlılığı kurulu değil. AI doküman işleme için gerekli olan opsiyonel paket eksik.")
        if cls._embedding_model is None:
            # Hafif ve hızlı Türkçe/Çok dilli model
            cls._embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        return cls._embedding_model

    @classmethod
    def _get_collection(cls):
        if chromadb is None or Settings is None:
            raise RuntimeError("chromadb bağımlılığı kurulu değil. AI doküman işleme için gerekli olan opsiyonel paket eksik.")
        if cls._collection is None:
            cls._chroma_client = chromadb.Client(Settings(anonymized_telemetry=False))
            cls._collection = cls._chroma_client.get_or_create_collection(name="parazit_docs")
        return cls._collection

    @classmethod
    def extract_text_from_file(cls, file_storage) -> str:
        filename = file_storage.filename.lower()
        content = ""

        if filename.endswith('.pdf'):
            if PdfReader is None:
                raise RuntimeError("pypdf bağımlılığı kurulu değil. PDF işleme için gerekli olan opsiyonel paket eksik.")
            pdf_bytes = io.BytesIO(file_storage.read())
            reader = PdfReader(pdf_bytes)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    content += extracted + "\n"
        else:
            # .txt veya düz metin dosyaları
            content = file_storage.read().decode('utf-8', errors='ignore')

        return content

    @classmethod
    def process_and_index(cls, file_storage, doc_id: str, chunk_size: int = 500) -> int:
        text = cls.extract_text_from_file(file_storage)
        if not text.strip():
            raise ValueError("Dosya içeriği boş veya okunamadı.")

        # Metni parçalara (chunks) bölme
        words = text.split()
        chunks = []
        for i in range(0, len(words), chunk_size):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)

        if not chunks:
            return 0

        # Embeddings üretme ve ChromaDB'ye ekleme
        model = cls._get_embedding_model()
        collection = cls._get_collection()

        embeddings = model.encode(chunks).tolist()
        ids = [f"{doc_id}_{idx}" for idx in range(len(chunks))]
        metadatas = [{"doc_id": doc_id, "chunk_index": idx} for idx in range(len(chunks))]

        collection.add(
            documents=chunks,
            embeddings=embeddings,
            metadatas=metadatas,
            ids=ids
        )
        return len(chunks)

    @classmethod
    def search_similar_context(cls, query: str, top_k: int = 4) -> str:
        try:
            collection = cls._get_collection()
            if collection.count() == 0:
                return ""

            model = cls._get_embedding_model()
            query_embedding = model.encode([query]).tolist()

            results = collection.query(
                query_embeddings=query_embedding,
                n_results=min(top_k, collection.count())
            )

            documents = results.get('documents', [[]])[0]
            return "\n---\n".join(documents)
        except Exception as e:
            print(f"[RAG SEARCH HATA]: {str(e)}")
            return ""