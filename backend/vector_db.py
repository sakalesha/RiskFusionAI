import asyncio
import numpy as np
import os
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
from sentence_transformers import SentenceTransformer

class VectorDB:
    def __init__(self):
        print("Loading sentence-transformers model 'all-MiniLM-L6-v2'...")
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        print("Model loaded successfully.")
        
        self.documents = [
            {
                "id": "INC-2021-04",
                "type": "incident_report",
                "content": "Gas H2S sustained rise during Hot Work in Coke Oven led to minor deflagration.",
            },
            {
                "id": "SOP-4.12",
                "type": "regulation",
                "content": "Evacuate Zone immediately if Confined Space permit is active and any gas exceeds threshold.",
            },
            {
                "id": "ISO-9001-HAZ",
                "type": "regulation",
                "content": "Zones with flammable materials must have ventilation if adjacent to Furnace.",
            }
        ]
        
        # Embed and cache all documents at initialization
        print("Embedding document corpus...")
        texts = [doc["content"] for doc in self.documents]
        self.doc_embeddings = self.model.encode(texts)
        print("Corpus embedded.")

    async def search(self, facts: list, top_k: int = 2) -> list:
        """
        Semantic search using local embeddings and cosine similarity.
        """
        # A tiny sleep to yield to event loop so this CPU-bound task doesn't block entirely
        await asyncio.sleep(0.01)
        
        if not facts:
            return []

        # Convert facts to a natural language query
        # e.g., "Zone A has active permit Hot Work. Zone A gas h2s trend RISING."
        query_parts = []
        for f in facts:
            query_parts.append(f"{f.entity} {f.attribute.replace('_', ' ')} {f.value}.")
        query_text = " ".join(query_parts)
        
        # Embed the query
        q_emb = self.model.encode([query_text])[0]
        
        # Compute cosine similarity: dot product / (norm(doc_embeddings) * norm(q_emb))
        doc_norms = np.linalg.norm(self.doc_embeddings, axis=1)
        q_norm = np.linalg.norm(q_emb)
        
        sims = (self.doc_embeddings @ q_emb) / (doc_norms * q_norm)
        
        # Get top_k indices sorted descending
        top_idx = np.argsort(sims)[::-1][:top_k]
        
        results = []
        for i in top_idx:
            score = float(sims[i])
            if score > 0.1:  # Basic relevancy threshold
                results.append({
                    "doc_id": self.documents[i]["id"],
                    "type": self.documents[i]["type"],
                    "content": self.documents[i]["content"],
                    "score": round(score, 2)
                })
                
        return results

vector_db = VectorDB()
