import pandas as pd
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import uuid
import os
import math

DATA_PATH = "RAG_datasets/final_corpus.csv"
DB_DIR = "chroma_db"
BATCH_SIZE = 500   # ChromaDB max batch limit = 5461, we keep safe 500

# Load CSV
print("🔍 Loading dataset...")
df = pd.read_csv(DATA_PATH)

# Combine all text columns into one "document"
def combine_row(row):
    return " ".join([str(v) for v in row if pd.notna(v)])

df["document"] = df.apply(combine_row, axis=1)
texts = df["document"].tolist()

print(f"📄 Total documents: {len(texts)}")

# Load embedding model
print("⚙ Loading embedding model (sentence-transformers/all-MiniLM-L6-v2)...")
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# Create ChromaDB folder
if not os.path.exists(DB_DIR):
    os.makedirs(DB_DIR)

# Initialize ChromaDB
print("🗂 Creating ChromaDB...")
client = chromadb.PersistentClient(path=DB_DIR)

collection = client.get_or_create_collection(
    name="healthai_rag",
    metadata={"hnsw:space": "cosine"}
)

# Process in batches
total_batches = math.ceil(len(texts) / BATCH_SIZE)

print(f"📦 Inserting in {total_batches} batches (batch size = {BATCH_SIZE})…")

for batch_i in range(total_batches):
    start = batch_i * BATCH_SIZE
    end = min(len(texts), start + BATCH_SIZE)

    batch_texts = texts[start:end]

    # Generate embeddings
    embeddings = model.encode(batch_texts).tolist()

    ids = [str(uuid.uuid4()) for _ in range(len(batch_texts))]

    # Insert batch
    collection.add(
        ids=ids,
        documents=batch_texts,
        embeddings=embeddings
    )

    print(f"✅ Batch {batch_i+1}/{total_batches} inserted ({len(batch_texts)} items).")

print("\n🎉 DONE! Vector store created successfully!")
print(f"📌 Saved at: {DB_DIR}")
