import json
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer
from tqdm import tqdm
import os


CHUNKS_FILE = "processed/jsonl/uon_chunks.jsonl"
INDEX_FILE = "vectorstore/uon_faiss.faiss"
META_FILE = "vectorstore/uon_metadata.json"
MODEL_NAME = "all-MiniLM-L6-v2"

os.makedirs("vectorstore", exist_ok=True)


print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

texts = []
metadata = []

print("Reading chunks...")
with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
    for line in f:
        obj = json.loads(line)
        texts.append(obj["text"])
        metadata.append({
            "chunk_id": obj["chunk_id"],
            "source": obj.get("source", ""),
            "page_range": obj.get("page_range", ""),
            "text": obj["text"]
        })

print(f"Total chunks: {len(texts)}")

#embedding generation
print("Generating embeddings...")
embeddings = model.encode(
    texts,
    show_progress_bar=True,
    batch_size=32
)

embeddings = np.array(embeddings).astype("float32")

#Faiss index creation
dim = embeddings.shape[1]
index = faiss.IndexFlatL2(dim)
index.add(embeddings)


faiss.write_index(index, INDEX_FILE)

with open(META_FILE, "w", encoding="utf-8") as f:
    json.dump(metadata, f, indent=2)

print("FAISS index and metadata saved successfully")
