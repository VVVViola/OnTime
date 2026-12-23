"""Persistent MiniLM retrieval for the GrabFood Malaysia knowledge base."""
import argparse
import hashlib
import json
from pathlib import Path

import chromadb
import numpy as np
from chromadb.config import Settings
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

ROOT = Path(__file__).resolve().parents[1]
KB = ROOT / "knowledge_base"
CACHE = ROOT / ".rag_cache"
MODEL = "all-MiniLM-L6-v2"


# Search descriptions only. Keep source text unchanged for downstream citations.
TOPICS = {
    "D01-a-rider-is-making-another-stop":
        "Contact a rider by chat or phone when the updated ETA has passed.",
    "D03-report-a-late-delivery-or-missing-item":
        "Contact customer support about a changed delivery ETA, delays or missing food.",
    "D06-order-for-later-or-collect-in-person":
        "Schedule a meal for a future day. Advance orders for breakfast, lunch or dinner.",
}


class Retriever:
    def __init__(self, build=False, baseline=False):
        raw = (KB / "processed/chunks.json").read_bytes()
        rows = json.loads(raw)
        topics = {} if baseline else TOPICS
        fingerprint = raw + (json.dumps(topics, sort_keys=True).encode() if topics else b"")
        name = "grabfood-minilm-" + hashlib.sha256(fingerprint).hexdigest()[:16]
        self.encoder = ONNXMiniLM_L6_V2()
        self.encoder.DOWNLOAD_PATH = CACHE / MODEL
        self.client = chromadb.PersistentClient(
            path=str(CACHE / "chroma"), settings=Settings(anonymized_telemetry=False)
        )
        if build:
            texts = [row["text"] for row in rows]
            vectors = self.encode([
                (topics.get(row["id"], "") + "\n" + row["text"]).strip()
                for row in rows
            ])
            self.collection = self.client.get_or_create_collection(
                name, embedding_function=None,
                configuration={"hnsw": {"space": "cosine"}},
                metadata={"model": MODEL},
            )
            self.collection.upsert(ids=[row["id"] for row in rows],
                                   documents=texts, embeddings=vectors,
                                   metadatas=[row["metadata"] for row in rows])
        else:
            self.collection = self.client.get_collection(name, embedding_function=None)
        if self.collection.count() != len(rows):
            raise RuntimeError("Incomplete index. Run retrieval.py --build")

    def encode(self, texts):
        vectors = np.asarray(self.encoder(texts), dtype=np.float32)
        if vectors.shape != (len(texts), 384) or not np.isfinite(vectors).all():
            raise ValueError("Invalid MiniLM vectors")
        return vectors

    def search(self, question, k=3):
        if not question.strip() or k < 1:
            raise ValueError("Supply a non-empty question and positive k")
        hits = self.collection.query(query_embeddings=self.encode([question.strip()]),
                                     n_results=min(k, self.collection.count()),
                                     include=["documents", "metadatas", "distances"])
        return [
            dict(id=cid, text=text, metadata=meta, similarity=round(1-distance, 6))
            for cid, text, meta, distance in zip(
                *(hits[key][0] for key in ("ids", "documents", "metadatas", "distances"))
            )
        ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--query")
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    retriever = Retriever(build=args.build, baseline=args.baseline)
    print(retriever.collection.name, retriever.collection.count(), "vectors")
    if args.query:
        print(json.dumps(retriever.search(args.query, args.k), indent=2))
