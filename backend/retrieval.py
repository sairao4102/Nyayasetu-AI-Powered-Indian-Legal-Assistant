# backend/retrieval.py

import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer

# MODEL_NAME = "all-mpnet-base-v2"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class Retriever:
    def __init__(self, dataset_path, index_path, meta_path):
        self.dataset_path = dataset_path
        self.index_path = index_path
        self.meta_path = meta_path
        self.model = SentenceTransformer(MODEL_NAME)
        self.index, self.texts, self.meta = self._load_or_build()

    def _load_or_build(self):
        try:
            index = faiss.read_index(self.index_path)
            with open(self.meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            with open(self.dataset_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            texts = [d.get("content") or d.get("text") or str(d) for d in data]
            return index, texts, meta
        except Exception as e:
            print(f"⚠️ Could not load existing index ({e}). Rebuilding...")
            with open(self.dataset_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            texts = [d.get("content") or d.get("text") or str(d) for d in data]
            meta = [
                {
                    "id": d.get("id", ""),
                    "title": d.get("title", ""),
                    "type": d.get("type", "raw")
                }
                for d in data
            ]
            print("🔄 Encoding dataset with", MODEL_NAME)
            embeddings = self.model.encode(
                texts,
                convert_to_numpy=True,
                show_progress_bar=True
            )
            embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
            index = faiss.IndexFlatIP(embeddings.shape[1])
            index.add(embeddings)
            faiss.write_index(index, self.index_path)
            with open(self.meta_path, "w", encoding="utf-8") as f:
                json.dump(meta, f, indent=2, ensure_ascii=False)
            print(f"✅ Built FAISS index for {len(texts)} entries → {self.index_path}")
            return index, texts, meta

    def search(self, query, top_k=3, threshold=0.7):
        q_emb = self.model.encode([query], convert_to_numpy=True)
        q_emb = q_emb / np.linalg.norm(q_emb, axis=1, keepdims=True)
        D, I = self.index.search(q_emb.astype("float32"), top_k)
        results = []
        for score, idx in zip(D[0], I[0]):
            results.append({
                "score": float(score),
                "id": self.meta[idx].get("id", ""),
                "title": self.meta[idx].get("title", ""),
                "type": self.meta[idx].get("type", ""),
                "content": self.texts[idx]
            })
        
        # Filter by threshold and format as string context
        if not results or results[0]["score"] < threshold:
            return ""
        
        # Format results as readable context
        context_text = ""
        for i, result in enumerate(results, 1):
            title = result.get("title", "Unknown")
            content = result.get("content", "")
            context_text += f"{i}. {title}\n{content}\n\n"
        
        return context_text.strip()
