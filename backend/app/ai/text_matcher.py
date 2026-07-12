# backend/app/ai/text_matcher.py
"""
Sentence-BERT based text similarity engine.
Uses multilingual model to support both English and Bengali text.
"""
from __future__ import annotations

import numpy as np
from typing import Optional
from loguru import logger


class TextMatcher:
    """
    Singleton text matcher using Sentence-BERT.
    Model is loaded once and reused across all requests.
    """
    _instance: Optional["TextMatcher"] = None
    _model = None

    def __new__(cls) -> "TextMatcher":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def load_model(self, model_name: str = "paraphrase-multilingual-MiniLM-L12-v2") -> None:
        """Load Sentence-BERT model into memory."""
        if self._model is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading Sentence-BERT model: {model_name}")
            self._model = SentenceTransformer(model_name)
            logger.info("Sentence-BERT model loaded successfully.")
        except Exception as exc:
            logger.error(f"Failed to load Sentence-BERT model: {exc}")
            raise

    @property
    def model(self):
        if self._model is None:
            self.load_model()
        return self._model

    def encode(self, text: str) -> list[float]:
        """
        Encode a text string into a dense embedding vector.

        Args:
            text: Input text (English or Bengali).

        Returns:
            List of floats representing the embedding.
        """
        if not text or not text.strip():
            return [0.0] * 384  # MiniLM embedding dimension

        try:
            embedding = self.model.encode(
                text.strip(),
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            return embedding.tolist()
        except Exception as exc:
            logger.error(f"Text encoding failed: {exc}")
            return [0.0] * 384

    def encode_batch(self, texts: list[str]) -> list[list[float]]:
        """Encode multiple texts efficiently in a single batch."""
        if not texts:
            return []
        try:
            embeddings = self.model.encode(
                texts,
                normalize_embeddings=True,
                show_progress_bar=False,
                batch_size=32,
            )
            return embeddings.tolist()
        except Exception as exc:
            logger.error(f"Batch encoding failed: {exc}")
            return [[0.0] * 384 for _ in texts]

    def cosine_similarity(
        self, embedding1: list[float], embedding2: list[float]
    ) -> float:
        """
        Compute cosine similarity between two embeddings.

        Returns:
            Float between 0.0 (no similarity) and 1.0 (identical).
        """
        if not embedding1 or not embedding2:
            return 0.0
        try:
            v1 = np.array(embedding1, dtype=np.float32)
            v2 = np.array(embedding2, dtype=np.float32)

            # Vectors are already normalized if encoded with normalize_embeddings=True
            similarity = float(np.dot(v1, v2))

            # Clamp to [0, 1] range
            return max(0.0, min(1.0, similarity))
        except Exception as exc:
            logger.error(f"Cosine similarity failed: {exc}")
            return 0.0

    def compute_text_similarity(self, text1: str, text2: str) -> float:
        """
        Compute similarity between two text strings end-to-end.

        Args:
            text1: First text (e.g. lost item description).
            text2: Second text (e.g. found item description).

        Returns:
            Similarity score between 0.0 and 1.0.
        """
        if not text1 or not text2:
            return 0.0

        emb1 = self.encode(text1)
        emb2 = self.encode(text2)
        return self.cosine_similarity(emb1, emb2)

    def build_item_text(self, item: dict) -> str:
        """
        Combine item fields into a single rich text for embedding.
        Weights important fields by repeating them.
        """
        parts = []

        # Title is most important - repeat it
        if item.get("title"):
            parts.append(item["title"])
            parts.append(item["title"])

        if item.get("description"):
            parts.append(item["description"])

        # Physical attributes
        for field in ["brand", "model", "color", "size", "subcategory"]:
            if item.get(field):
                parts.append(item[field])

        if item.get("distinctive_features"):
            parts.append(item["distinctive_features"])

        if item.get("category"):
            parts.append(str(item["category"]))

        return " ".join(parts)


# Global singleton instance
text_matcher = TextMatcher()
