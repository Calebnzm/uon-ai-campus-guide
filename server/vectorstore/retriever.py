import faiss
import json
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

BASE_DIR = Path(__file__).resolve().parents[1]  # project root
VECTORSTORE_DIR = BASE_DIR / "vectorstore"

INDEX_FILE = VECTORSTORE_DIR / "uon_faiss.faiss"
META_FILE = VECTORSTORE_DIR / "uon_metadata.json"
MODEL_NAME = "all-MiniLM-L6-v2"


model = SentenceTransformer(MODEL_NAME)
index = faiss.read_index(str(INDEX_FILE))

with open(META_FILE, "r", encoding="utf-8") as f:
    metadata = json.load(f)

#top-k retrieval 
def retrieve_top_k(query, k=5):
    query_embedding = model.encode([query])
    query_embedding = np.array(query_embedding).astype("float32")

    distances, indices = index.search(query_embedding, k)

    results = []
    for idx in indices[0]:
        if idx < len(metadata):
            results.append(metadata[idx])

    return results


#testing the retriever
if __name__ == "__main__":
    query = "How do I connect to EduRoam on Android?"
    results = retrieve_top_k(query, k=3)

    for r in results:
        print("\nSOURCE:", r["source"])
        print("PAGES:", r["page_range"])
        print("TEXT PREVIEW:", r["text"][:200])
