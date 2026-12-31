import hashlib
import math
import re
from google import genai
from google.genai import types
from app.config import settings


class EmbeddingService:
    """Generates normalized embeddings via Gemini API with deterministic local fallback."""

    LOCAL_DIM = 384

    def embed_texts(
        self, texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT"
    ) -> list[list[float]]:
        if not texts:
            return []
        if settings.has_gemini_key:
            try:
                model_name = settings.embedding_model
                if not model_name.startswith("models/"):
                    model_name = f"models/{model_name}"
                client = genai.Client(api_key=settings.gemini_api_key)
                vectors: list[list[float]] = []
                for text in texts:
                    res = client.models.embed_content(
                        model=model_name,
                        contents=text,
                        config=types.EmbedContentConfig(task_type=task_type),
                    )
                    vectors.append(self._normalize(list(res.embeddings[0].values)))
                return vectors
            except Exception:
                pass
        return [self._local_embed(t) for t in texts]

    def embed_query(self, query: str) -> list[float]:
        vectors = self.embed_texts([query], task_type="RETRIEVAL_QUERY")
        return vectors[0] if vectors else [0.0] * self.LOCAL_DIM

    def _local_embed(self, text: str) -> list[float]:
        vec = [0.0] * self.LOCAL_DIM
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        if not tokens:
            return vec

        ngrams = list(tokens) + [
            f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1)
        ]
        for token in ngrams:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "big") % self.LOCAL_DIM
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign
        return self._normalize(vec)

    @staticmethod
    def _normalize(vec: list[float]) -> list[float]:
        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return vec
        return [v / norm for v in vec]


embedding_service = EmbeddingService()
