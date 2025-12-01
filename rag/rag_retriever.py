# rag/rag_retriever.py
import os
from chromadb import PersistentClient
from sentence_transformers import SentenceTransformer

# Paths
CHROMA_PATH = os.environ.get("CHROMA_PATH") or "rag/chroma_db"
COLLECTION_NAME = os.environ.get("CHROMA_COLLECTION") or "healthai_rag"

print("🔍 Loading embedding model for RAG retrieval...")
embed_model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# Initialize Chroma
try:
    client = PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(
        COLLECTION_NAME,
        embedding_function=None,  # IMPORTANT
        metadata={"hnsw:space": "cosine"}
    )
    print(f"✔ RAG collection loaded: {COLLECTION_NAME}")
except Exception as e:
    print("❌ Chroma initialization failed:", e)
    collection = None


def get_rag_context(query, top_k=2):
    """
    Retrieves top-k most relevant documents for the query.
    """
    if not collection:
        return ""  # fallback: no context

    try:
        query_embedding = embed_model.encode([query]).tolist()

        results = collection.query(
            query_embeddings=query_embedding,
            n_results=top_k
        )

        docs = results.get("documents", [[]])[0]
        return "\n".join(docs)

    except Exception as e:
        print("⚠ RAG retrieval error:", e)
        return ""
        return {"error": "Query is required"}, 400  