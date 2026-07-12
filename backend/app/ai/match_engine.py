# backend/app/ai/match_engine.py
"""
Core AI match engine for RecoverBD.
Combines all similarity signals into a weighted confidence score.

Weight distribution:
  Text similarity     : 30%
  Image similarity    : 25%
  Location similarity : 20%
  Date similarity     : 10%
  Category similarity :  8%
  Attribute similarity:  7%
  Total               : 100%
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
from loguru import logger

from app.ai.text_matcher import text_matcher
from app.ai.image_matcher import image_matcher
from app.ai.location_scorer import location_scorer


# ─── Weights ───────────────────────────────────────────────────────────────────
WEIGHTS = {
    "text":      0.30,
    "image":     0.25,
    "location":  0.20,
    "date":      0.10,
    "category":  0.08,
    "attribute": 0.07,
}

# Minimum confidence to create a match record
MIN_CONFIDENCE_THRESHOLD = 0.25


@dataclass
class MatchScores:
    """Container for all individual similarity scores."""
    text: float = 0.0
    image: float = 0.0
    location: float = 0.0
    date: float = 0.0
    category: float = 0.0
    attribute: float = 0.0
    confidence: float = 0.0
    explanation: dict = field(default_factory=dict)
    reasoning: str = ""

    def to_dict(self) -> dict:
        return {
            "text": round(self.text, 4),
            "image": round(self.image, 4),
            "location": round(self.location, 4),
            "date": round(self.date, 4),
            "category": round(self.category, 4),
            "attribute": round(self.attribute, 4),
        }


class MatchEngine:
    """
    Orchestrates all AI components to produce a match confidence score.
    """

    def compute_category_similarity(
        self, category1: str, category2: str
    ) -> float:
        """Exact category match = 1.0, no match = 0.0."""
        if not category1 or not category2:
            return 0.5
        return 1.0 if category1.lower() == category2.lower() else 0.0

    def compute_attribute_similarity(
        self, item1: dict, item2: dict
    ) -> float:
        """
        Compare physical attributes: brand, model, color, size.
        Partial matches are rewarded proportionally.
        """
        fields = ["brand", "model", "color", "size"]
        scores = []

        for field_name in fields:
            v1 = (item1.get(field_name) or "").lower().strip()
            v2 = (item2.get(field_name) or "").lower().strip()

            if not v1 or not v2:
                continue  # Skip if either is missing

            if v1 == v2:
                scores.append(1.0)
            elif v1 in v2 or v2 in v1:
                scores.append(0.7)  # Partial match
            else:
                scores.append(0.0)

        if not scores:
            return 0.5  # Neutral if no attributes to compare

        return round(sum(scores) / len(scores), 4)

    def generate_reasoning(self, scores: MatchScores, lost: dict, found: dict) -> str:
        """Generate human-readable explanation of the match."""
        parts = []

        if scores.text >= 0.7:
            parts.append("descriptions are highly similar")
        elif scores.text >= 0.5:
            parts.append("descriptions share common keywords")

        if scores.image >= 0.7:
            parts.append("images appear visually similar")
        elif scores.image >= 0.4:
            parts.append("images have some visual overlap")

        if scores.category >= 1.0:
            parts.append(f"both are in the '{lost.get('category')}' category")

        if scores.location >= 0.8:
            parts.append("found very close to where item was lost")
        elif scores.location >= 0.5:
            parts.append("found in the same general area")

        if scores.date >= 0.8:
            parts.append("found within a day of being lost")
        elif scores.date >= 0.5:
            parts.append("dates are reasonably close")

        if scores.attribute >= 0.7:
            parts.append("physical attributes (brand/color/model) match")

        if not parts:
            return "Low confidence match based on partial similarities."

        confidence_label = (
            "High" if scores.confidence >= 0.7
            else "Moderate" if scores.confidence >= 0.45
            else "Low"
        )

        return (
            f"{confidence_label} confidence match ({scores.confidence:.0%}): "
            + ", ".join(parts) + "."
        )

    def generate_explanation(self, scores: MatchScores) -> dict:
        """Generate structured explanation with weights."""
        return {
            "weights": WEIGHTS,
            "scores": scores.to_dict(),
            "weighted_contributions": {
                k: round(getattr(scores, k) * WEIGHTS[k], 4)
                for k in WEIGHTS
            },
            "confidence": round(scores.confidence, 4),
            "threshold": MIN_CONFIDENCE_THRESHOLD,
            "passes_threshold": scores.confidence >= MIN_CONFIDENCE_THRESHOLD,
        }

    async def compute_match_score(
        self,
        lost_item: dict,
        found_item: dict,
        lost_image_embeddings: Optional[list[list[float]]] = None,
        found_image_embeddings: Optional[list[list[float]]] = None,
    ) -> MatchScores:
        """
        Compute full match score between a lost and found item.

        Args:
            lost_item: Dict of lost item fields.
            found_item: Dict of found item fields.
            lost_image_embeddings: Pre-computed image embeddings for lost item.
            found_image_embeddings: Pre-computed image embeddings for found item.

        Returns:
            MatchScores with all individual scores and final confidence.
        """
        scores = MatchScores()

        # ── 1. Text Similarity (30%) ──────────────────────────────────────────
        lost_text = text_matcher.build_item_text(lost_item)
        found_text = text_matcher.build_item_text(found_item)

        if lost_item.get("text_embedding") and found_item.get("text_embedding"):
            # Use pre-computed embeddings
            scores.text = text_matcher.cosine_similarity(
                lost_item["text_embedding"],
                found_item["text_embedding"],
            )
        else:
            scores.text = text_matcher.compute_text_similarity(lost_text, found_text)

        # ── 2. Image Similarity (25%) ─────────────────────────────────────────
        if lost_image_embeddings and found_image_embeddings:
            # Compare all image pairs, take the best match
            best_image_score = 0.0
            for emb1 in lost_image_embeddings:
                for emb2 in found_image_embeddings:
                    score = image_matcher.compare_embeddings(emb1, emb2)
                    best_image_score = max(best_image_score, score)
            scores.image = best_image_score
        else:
            scores.image = 0.0  # No images available

        # ── 3. Location Similarity (20%) ──────────────────────────────────────
        scores.location = location_scorer.compute_location_similarity(
            lat1=lost_item.get("latitude"),
            lon1=lost_item.get("longitude"),
            lat2=found_item.get("latitude"),
            lon2=found_item.get("longitude"),
            division1=lost_item.get("lost_division") or lost_item.get("division"),
            division2=found_item.get("found_division") or found_item.get("division"),
            district1=lost_item.get("lost_district") or lost_item.get("district"),
            district2=found_item.get("found_district") or found_item.get("district"),
        )

        # ── 4. Date Similarity (10%) ──────────────────────────────────────────
        scores.date = location_scorer.compute_date_similarity(
            lost_item.get("lost_date"),
            found_item.get("found_date"),
        )

        # ── 5. Category Similarity (8%) ───────────────────────────────────────
        scores.category = self.compute_category_similarity(
            str(lost_item.get("category", "")),
            str(found_item.get("category", "")),
        )

        # ── 6. Attribute Similarity (7%) ──────────────────────────────────────
        scores.attribute = self.compute_attribute_similarity(lost_item, found_item)

        # ── Final Weighted Confidence Score ───────────────────────────────────
        scores.confidence = round(
            scores.text      * WEIGHTS["text"] +
            scores.image     * WEIGHTS["image"] +
            scores.location  * WEIGHTS["location"] +
            scores.date      * WEIGHTS["date"] +
            scores.category  * WEIGHTS["category"] +
            scores.attribute * WEIGHTS["attribute"],
            4,
        )

        # ── Generate Explanation ──────────────────────────────────────────────
        scores.explanation = self.generate_explanation(scores)
        scores.reasoning = self.generate_reasoning(scores, lost_item, found_item)

        logger.debug(
            f"Match score computed: confidence={scores.confidence:.2%} | "
            f"text={scores.text:.2f} img={scores.image:.2f} "
            f"loc={scores.location:.2f} date={scores.date:.2f}"
        )

        return scores


# Global singleton instance
match_engine = MatchEngine()
