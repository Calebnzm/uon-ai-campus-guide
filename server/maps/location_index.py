import json
import faiss
import os
from sentence_transformers import SentenceTransformer
import numpy as np
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parents[1] 
LOCATIONS_DIR = BASE_DIR / "maps"
LOCATIONS_FILE = LOCATIONS_DIR / "locations.json"
MODEL_NAME = "all-MiniLM-L6-v2"
INDEX_PATH = LOCATIONS_DIR / "location_index.faiss"
META_PATH = LOCATIONS_DIR / "location_meta.json"


def build_embedding_text(loc):
    parts = [
        loc["name"],
        f"Aliases: {', '.join(loc.get('aliases', []))}",
        f"Campus: {loc['campus']}",
        f"Description: {loc['description']}"
    ]

    if loc["indoor_locations"]:
        indoor = []
        for i in loc["indoor_locations"]:
            indoor.append(
                f"{i['name']} ({i.get('type','')}): {i.get('description','')}"
            )
        parts.append("Indoor locations: " + " ".join(indoor))

    return ". ".join(parts)


def load_locations():
    with open(LOCATIONS_FILE, "r", encoding="utf-8") as f:
        raw_locations = json.load(f)

    locations = list(raw_locations.values())

    for loc in locations:
        loc['embedding_text'] = build_embedding_text(loc)

    return locations

def save_location_index(index, meta, index_path: str, meta_path: str):
    faiss.write_index(index, index_path)

    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)



def load_location_index(index_path: str, meta_path: str):
    index = faiss.read_index(index_path)

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    return index, meta


def build_location_index(
    locations: list[dict],
    model_name: str = "all-MiniLM-L6-v2"
):
    model = SentenceTransformer(model_name)

    texts = []
    meta = []

    for loc in locations:
        text = build_embedding_text(loc)
        texts.append(text)
        meta.append(loc)

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(np.asarray(embeddings, dtype="float32"))

    return index, meta



def get_or_build_location_index():
    model = SentenceTransformer(MODEL_NAME)

    if os.path.exists(str(INDEX_PATH)) and os.path.exists(str(META_PATH)):
        try:
            index, meta = load_location_index(
                str(INDEX_PATH),
                str(META_PATH)
            )
            return index, meta, model
        except Exception:
            print("⚠️ Location index corrupted. Rebuilding...")

    locations = load_locations()
    index, meta = build_location_index(
        locations,
        model_name=MODEL_NAME
    )

    save_location_index(
        index,
        meta,
        str(INDEX_PATH),
        str(META_PATH)
    )

    return index, meta, model


def resolve_location_query(
    query: str,
    index,
    meta: list[dict],
    model,
    top_k: int = 3
) -> list[dict]:
    """
    Resolve a user query to candidate locations using similarity search.
    """
    q_emb = model.encode(
        [query],
        normalize_embeddings=True
    )

    scores, indices = index.search(q_emb, top_k)

    results = []
    for score, idx in zip(scores[0], indices[0]):
        results.append({
            "location": meta[idx],
            "score": float(score)
        })

    return results

def interpret_location_results(
    results: list[dict],
    min_score: float = 0.35,
    ambiguity_margin: float = 0.05
):
    """
    Interpret similarity results into a clear outcome.
    """
    if not results or results[0]["score"] < min_score:
        return {"status": "NOT_FOUND"}

    if (
        len(results) > 1 and
        abs(results[0]["score"] - results[1]["score"]) < ambiguity_margin
    ):
        return {
            "status": "AMBIGUOUS",
            "candidates": results[:2]
        }

    return {
        "status": "MATCH",
        "location": results[0]["location"],
        "score": results[0]["score"]
    }


def generate_maps_link(location: dict) -> str:
    """
    Generate a Google Maps directions link for a building-level location.
    """
    coords = location.get("coordinates")
    if not coords:
        return ""

    lat = coords["latitude"]
    lon = coords["longitude"]

    return (
        "https://www.google.com/maps/dir/"
        f"?api=1&destination={lat},{lon}"
    )

