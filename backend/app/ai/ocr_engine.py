# backend/app/ai/ocr_engine.py
"""
EasyOCR-based text extraction from images.
Supports English and Bengali text.
Masks sensitive information like phone numbers and NID numbers.
"""
from __future__ import annotations

import re
import io
from typing import Optional
from loguru import logger


# Patterns for sensitive data masking
SENSITIVE_PATTERNS = [
    # Bangladesh phone numbers
    (r"\b(?:\+?88)?01[3-9]\d{8}\b", "[PHONE]"),
    # NID numbers (10 or 17 digits)
    (r"\b\d{10}\b|\b\d{17}\b", "[NID]"),
    # Passport numbers
    (r"\b[A-Z]{2}\d{7}\b", "[PASSPORT]"),
    # Bank account numbers (rough pattern)
    (r"\b\d{13,16}\b", "[ACCOUNT]"),
    # Email addresses
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[EMAIL]"),
]


class OCREngine:
    """
    Singleton OCR engine using EasyOCR.
    Supports English and Bengali (bn) text extraction.
    """
    _instance: Optional["OCREngine"] = None
    _reader = None

    def __new__(cls) -> "OCREngine":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def load_model(self, languages: list[str] = None) -> None:
        """Load EasyOCR reader into memory."""
        if self._reader is not None:
            return
        if languages is None:
            languages = ["en"]  # Start with English only for speed
        try:
            import easyocr
            logger.info(f"Loading EasyOCR for languages: {languages}")
            self._reader = easyocr.Reader(
                languages,
                gpu=False,  # CPU mode for compatibility
                verbose=False,
            )
            logger.info("EasyOCR loaded successfully.")
        except Exception as exc:
            logger.error(f"EasyOCR load failed: {exc}")
            raise

    @property
    def reader(self):
        if self._reader is None:
            self.load_model()
        return self._reader

    def extract_text(self, image_bytes: bytes) -> str:
        """
        Extract all text from an image.

        Args:
            image_bytes: Raw image bytes.

        Returns:
            Extracted text as a single string.
        """
        try:
            import numpy as np
            nparr = np.frombuffer(image_bytes, np.uint8)

            results = self.reader.readtext(
                nparr,
                detail=0,           # Return text only, not bounding boxes
                paragraph=True,     # Merge nearby text into paragraphs
                min_size=10,        # Ignore very small text
                text_threshold=0.7, # Confidence threshold
            )

            extracted = " ".join(results).strip()
            logger.debug(f"OCR extracted {len(extracted)} characters")
            return extracted

        except Exception as exc:
            logger.error(f"OCR extraction failed: {exc}")
            return ""

    def extract_with_confidence(
        self, image_bytes: bytes
    ) -> list[dict]:
        """
        Extract text with bounding boxes and confidence scores.

        Returns:
            List of dicts with keys: text, confidence, bbox.
        """
        try:
            import numpy as np
            nparr = np.frombuffer(image_bytes, np.uint8)

            results = self.reader.readtext(
                nparr,
                detail=1,
                min_size=10,
                text_threshold=0.5,
            )

            return [
                {
                    "text": result[1],
                    "confidence": round(float(result[2]), 3),
                    "bbox": result[0],
                }
                for result in results
                if result[2] > 0.5
            ]
        except Exception as exc:
            logger.error(f"OCR with confidence failed: {exc}")
            return []

    def mask_sensitive_data(self, text: str) -> str:
        """
        Replace sensitive information with placeholder tokens.
        Protects PII before storing OCR results.

        Args:
            text: Raw extracted text.

        Returns:
            Text with sensitive data replaced.
        """
        if not text:
            return text

        masked = text
        for pattern, replacement in SENSITIVE_PATTERNS:
            masked = re.sub(pattern, replacement, masked, flags=re.IGNORECASE)

        return masked

    def extract_and_mask(self, image_bytes: bytes) -> str:
        """
        Extract text from image and mask sensitive data.
        This is the main method to call for document images.
        """
        raw_text = self.extract_text(image_bytes)
        return self.mask_sensitive_data(raw_text)

    def extract_keywords(self, text: str) -> list[str]:
        """
        Extract meaningful keywords from OCR text.
        Removes common stop words and short tokens.
        """
        if not text:
            return []

        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at",
            "to", "for", "of", "with", "by", "from", "is", "are",
            "was", "were", "be", "been", "have", "has", "had",
        }

        words = re.findall(r"\b[a-zA-Z0-9]{3,}\b", text.lower())
        keywords = [w for w in words if w not in stop_words]

        # Deduplicate while preserving order
        seen = set()
        unique = []
        for kw in keywords:
            if kw not in seen:
                seen.add(kw)
                unique.append(kw)

        return unique[:20]  # Return top 20 keywords


# Global singleton instance
ocr_engine = OCREngine()
