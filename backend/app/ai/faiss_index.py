# backend/app/ai/faiss_index.py
"""
FAISS vector index for fast semantic search.
Indexes text embeddings of found items for rapid nearest-neighbor search.
"""
from __future__ import annotations

import os
import uuid
import numpy as np
from typing import Optional
from loguru import logger


class FAISSIndex:
    """
    Manages a FAISS flat index for semantic item search.
    Supports add, search, save, and load operations.
    """

    def __init__(self, dimension: int = 384):
        self.dimension = dimension
        self._index = None
        self._id_map: list[str] = []  # Maps FAISS index position → item UUID

    def _get_faiss(self):
        try:
            import faiss
            return faiss
        except ImportError:
            logger.warning("FAISS not available. Semantic search disabled.")
            return None

    def _ensure_index(self) -> bool:
        """Initialize FAISS index if not already done."""
        faiss = self._get_faiss()
        if faiss is None:
            return False
        if self._index is None:
            self._index = faiss.IndexFlatIP(self.dimension)  # Inner product (cosine with normalized vectors)
            logger.info(f"FAISS index initialized (dim={self.dimension})")
        return True

    def add(self, item_id: str, embedding: list[float]) -> bool:
        """
        Add an item embedding to the index.

        Args:
            item_id: UUID string of the item.
            embedding: Normalized embedding vector.

        Returns:
            True if added successfully.
        """
        if not self._ensure_index():
            return False
        try:
            vector = np.array([embedding], dtype=np.float32)
            # Normalize for cosine similarity via inner product
            faiss = self._get_faiss()
            faiss.normalize_L2(vector)
            self._index.add(vector)
            self._id_map.append(item_id)
            return True
        except Exception as exc:
            logger.error(f"FAISS add failed: {exc}")
            return False

    def add_batch(self, items: list[tuple[str, list[float]]]) -> int:
        """
        Add multiple items to the index at once.

        Args:
            items: List of (item_id, embedding) tuples.

        Returns:
            Number of items successfully added.
        """
        if not self._ensure_index() or not items:
            return 0
        try:
            faiss = self._get_faiss()
            ids = [item[0] for item in items]
            vectors = np.array([item[1] for item in items], dtype=np.float32)
            faiss.normalize_L2(vectors)
            self._index.add(vectors)
            self._id_map.extend(ids)
            logger.info(f"FAISS batch add: {len(items)} items indexed")
            return len(items)
        except Exception as exc:
            logger.error(f"FAISS batch add failed: {exc}")
            return 0

    def search(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        min_score: float = 0.3,
    ) -> list[tuple[str, float]]:
        """
        Find the most similar items to a query embedding.

        Args:
            query_embedding: Query vector to search against.
            top_k: Number of results to return.
            min_score: Minimum similarity score threshold.

        Returns:
            List of (item_id, score) tuples sorted by score descending.
        """
        if not self._ensure_index() or self._index is None:
            return []
        if self._index.ntotal == 0:
            return []

        try:
            faiss = self._get_faiss()
            query = np.array([query_embedding], dtype=np.float32)
            faiss.normalize_L2(query)

            k = min(top_k, self._index.ntotal)
            scores, indices = self._index.search(query, k)

            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < 0 or idx >= len(self._id_map):
                    continue
                if float(score) < min_score:
                    continue
                results.append((self._id_map[idx], round(float(score), 4)))

            return results
        except Exception as exc:
            logger.error(f"FAISS search failed: {exc}")
            return []

    def remove(self, item_id: str) -> bool:
        """
        Remove an item from the index.
        Note: FAISS FlatIndex doesn't support direct removal.
        We mark it as removed and rebuild periodically.
        """
        if item_id in self._id_map:
            idx = self._id_map.index(item_id)
            self._id_map[idx] = "__REMOVED__"
            return True
        return False

    def save(self, path: str) -> bool:
        """Persist the FAISS index and ID map to disk."""
        if self._index is None:
            return False
        try:
            faiss = self._get_faiss()
            os.makedirs(os.path.dirname(path) if os.path.dirname(path) else ".", exist_ok=True)
            faiss.write_index(self._index, f"{path}.index")
            with open(f"{path}.ids", "w") as f:
                f.write("\n".join(self._id_map))
            logger.info(f"FAISS index saved to {path}")
            return True
        except Exception as exc:
            logger.error(f"FAISS save failed: {exc}")
            return False

    def load(self, path: str) -> bool:
        """Load a persisted FAISS index from disk."""
        try:
            faiss = self._get_faiss()
            if faiss is None:
                return False
            self._index = faiss.read_index(f"{path}.index")
            with open(f"{path}.ids", "r") as f:
                self._id_map = f.read().splitlines()
            logger.info(f"FAISS index loaded: {self._index.ntotal} vectors")
            return True
        except Exception as exc:
            logger.warning(f"FAISS load failed (will rebuild): {exc}")
            return False

    @property
    def total_indexed(self) -> int:
        return self._index.ntotal if self._index else 0


# Global singleton instances - one for lost items, one for found items
lost_items_index = FAISSIndex(dimension=384)
found_items_index = FAISSIndex(dimension=384)
