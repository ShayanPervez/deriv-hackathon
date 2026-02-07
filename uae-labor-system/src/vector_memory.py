import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


class VectorMemory:
    def __init__(self, dim=384):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self.index = faiss.IndexFlatL2(dim)
        self.texts = []

    def add(self, text):
        emb = self.model.encode([text])
        self.index.add(np.array(emb).astype("float32"))
        self.texts.append(text)

    def search(self, query, k=3):
        if len(self.texts) == 0:
            return []
        emb = self.model.encode([query])
        _, idx = self.index.search(np.array(emb).astype("float32"), k)
        return [self.texts[i] for i in idx[0] if i < len(self.texts)]
