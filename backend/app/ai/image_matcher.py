# backend/app/ai/image_matcher.py
"""
OpenCV-based image similarity engine.
Uses color histograms + structural similarity for fast comparison.
Falls back gracefully if images are unavailable.
"""
from __future__ import annotations

import io
import numpy as np
from typing import Optional
from loguru import logger


class ImageMatcher:
    """
    Image similarity engine using OpenCV.
    Combines color histogram and ORB feature matching.
    """

    def __init__(self):
        self._cv2 = None

    def _get_cv2(self):
        if self._cv2 is None:
            try:
                import cv2
                self._cv2 = cv2
            except ImportError:
                logger.warning("OpenCV not available. Image matching disabled.")
        return self._cv2

    def bytes_to_image(self, image_bytes: bytes):
        """Convert raw bytes to OpenCV image array."""
        cv2 = self._get_cv2()
        if cv2 is None:
            return None
        try:
            nparr = np.frombuffer(image_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            return img
        except Exception as exc:
            logger.error(f"Image decode failed: {exc}")
            return None

    def compute_color_histogram(self, image) -> Optional[np.ndarray]:
        """
        Compute normalized HSV color histogram.
        HSV is more robust to lighting changes than RGB.
        """
        cv2 = self._get_cv2()
        if cv2 is None or image is None:
            return None
        try:
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            hist = cv2.calcHist(
                [hsv], [0, 1, 2], None,
                [8, 8, 8],
                [0, 180, 0, 256, 0, 256]
            )
            cv2.normalize(hist, hist, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)
            return hist.flatten()
        except Exception as exc:
            logger.error(f"Histogram computation failed: {exc}")
            return None

    def histogram_similarity(self, hist1: np.ndarray, hist2: np.ndarray) -> float:
        """Compare two histograms using correlation method."""
        cv2 = self._get_cv2()
        if cv2 is None or hist1 is None or hist2 is None:
            return 0.0
        try:
            score = cv2.compareHist(
                hist1.astype(np.float32),
                hist2.astype(np.float32),
                cv2.HISTCMP_CORREL,
            )
            return max(0.0, min(1.0, float(score)))
        except Exception as exc:
            logger.error(f"Histogram comparison failed: {exc}")
            return 0.0

    def compute_orb_similarity(self, img1, img2) -> float:
        """
        ORB feature matching for structural similarity.
        Good for detecting same object from different angles.
        """
        cv2 = self._get_cv2()
        if cv2 is None or img1 is None or img2 is None:
            return 0.0
        try:
            orb = cv2.ORB_create(nfeatures=500)
            gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

            kp1, des1 = orb.detectAndCompute(gray1, None)
            kp2, des2 = orb.detectAndCompute(gray2, None)

            if des1 is None or des2 is None or len(kp1) < 5 or len(kp2) < 5:
                return 0.0

            bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
            matches = bf.match(des1, des2)

            if not matches:
                return 0.0

            # Good matches have low distance
            good_matches = [m for m in matches if m.distance < 50]
            total = min(len(kp1), len(kp2))

            if total == 0:
                return 0.0

            score = len(good_matches) / total
            return max(0.0, min(1.0, score))
        except Exception as exc:
            logger.error(f"ORB matching failed: {exc}")
            return 0.0

    def compute_image_embedding(self, image_bytes: bytes) -> list[float]:
        """
        Generate a compact image embedding from color histogram.
        Used for FAISS indexing.
        """
        img = self.bytes_to_image(image_bytes)
        if img is None:
            return [0.0] * 512

        hist = self.compute_color_histogram(img)
        if hist is None:
            return [0.0] * 512

        # Pad or truncate to 512 dimensions
        if len(hist) < 512:
            hist = np.pad(hist, (0, 512 - len(hist)))
        else:
            hist = hist[:512]

        return hist.tolist()

    def compare_images_from_bytes(
        self, bytes1: bytes, bytes2: bytes
    ) -> float:
        """
        Compare two images from raw bytes.
        Combines histogram (70%) and ORB (30%) similarity.

        Returns:
            Similarity score between 0.0 and 1.0.
        """
        img1 = self.bytes_to_image(bytes1)
        img2 = self.bytes_to_image(bytes2)

        if img1 is None or img2 is None:
            return 0.0

        hist1 = self.compute_color_histogram(img1)
        hist2 = self.compute_color_histogram(img2)
        hist_score = self.histogram_similarity(hist1, hist2)

        orb_score = self.compute_orb_similarity(img1, img2)

        # Weighted combination
        combined = (hist_score * 0.70) + (orb_score * 0.30)
        return round(max(0.0, min(1.0, combined)), 4)

    def compare_embeddings(
        self, emb1: list[float], emb2: list[float]
    ) -> float:
        """Compare two pre-computed image embeddings using cosine similarity."""
        if not emb1 or not emb2:
            return 0.0
        try:
            v1 = np.array(emb1, dtype=np.float32)
            v2 = np.array(emb2, dtype=np.float32)
            norm1 = np.linalg.norm(v1)
            norm2 = np.linalg.norm(v2)
            if norm1 == 0 or norm2 == 0:
                return 0.0
            similarity = float(np.dot(v1, v2) / (norm1 * norm2))
            return max(0.0, min(1.0, similarity))
        except Exception as exc:
            logger.error(f"Embedding comparison failed: {exc}")
            return 0.0


# Global singleton instance
image_matcher = ImageMatcher()
