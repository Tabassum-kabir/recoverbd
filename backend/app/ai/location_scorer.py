# backend/app/ai/location_scorer.py
"""
Geographic similarity scoring for lost and found items.
Uses Haversine formula for distance calculation.
Bangladesh division/district hierarchy for fuzzy matching.
"""
from __future__ import annotations

import math
from typing import Optional


# Bangladesh divisions and their approximate centers (lat, lng)
DIVISION_CENTERS = {
    "dhaka":        (23.8103, 90.4125),
    "chittagong":   (22.3569, 91.7832),
    "rajshahi":     (24.3745, 88.6042),
    "khulna":       (22.8456, 89.5403),
    "sylhet":       (24.8949, 91.8687),
    "barisal":      (22.7010, 90.3535),
    "rangpur":      (25.7439, 89.2752),
    "mymensingh":   (24.7471, 90.4203),
}

# Max distance in km for scoring (beyond this = 0 score)
MAX_DISTANCE_KM = 100.0


class LocationScorer:
    """Computes geographic similarity between two locations."""

    def haversine_distance(
        self,
        lat1: float, lon1: float,
        lat2: float, lon2: float,
    ) -> float:
        """
        Calculate great-circle distance between two coordinates.

        Returns:
            Distance in kilometers.
        """
        R = 6371.0  # Earth radius in km

        lat1_r = math.radians(lat1)
        lat2_r = math.radians(lat2)
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)

        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(lat1_r) * math.cos(lat2_r) * math.sin(dlon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    def distance_to_score(self, distance_km: float) -> float:
        """
        Convert distance to similarity score using exponential decay.

        - 0 km   → 1.0 (same location)
        - 5 km   → ~0.95
        - 20 km  → ~0.82
        - 50 km  → ~0.61
        - 100 km → ~0.37
        - 200 km → ~0.14
        """
        if distance_km <= 0:
            return 1.0
        score = math.exp(-distance_km / MAX_DISTANCE_KM)
        return round(max(0.0, min(1.0, score)), 4)

    def compute_location_similarity(
        self,
        lat1: Optional[float], lon1: Optional[float],
        lat2: Optional[float], lon2: Optional[float],
        division1: Optional[str] = None,
        division2: Optional[str] = None,
        district1: Optional[str] = None,
        district2: Optional[str] = None,
    ) -> float:
        """
        Compute location similarity using available data.
        Falls back gracefully from GPS → district → division.

        Priority:
        1. GPS coordinates (most accurate)
        2. District match
        3. Division match
        4. No location data → 0.5 (neutral)
        """
        # GPS coordinates available for both
        if all(v is not None for v in [lat1, lon1, lat2, lon2]):
            distance = self.haversine_distance(lat1, lon1, lat2, lon2)
            return self.distance_to_score(distance)

        # One has GPS, use division center for the other
        if lat1 and lon1 and division2:
            center = DIVISION_CENTERS.get(division2.lower())
            if center:
                distance = self.haversine_distance(lat1, lon1, *center)
                return self.distance_to_score(distance) * 0.8  # Penalty for imprecision

        if lat2 and lon2 and division1:
            center = DIVISION_CENTERS.get(division1.lower())
            if center:
                distance = self.haversine_distance(lat2, lon2, *center)
                return self.distance_to_score(distance) * 0.8

        # District-level matching
        if district1 and district2:
            if district1.lower().strip() == district2.lower().strip():
                return 0.85  # Same district
            # Check if same division
            if division1 and division2:
                if division1.lower().strip() == division2.lower().strip():
                    return 0.60  # Same division, different district
            return 0.10  # Different district

        # Division-level matching
        if division1 and division2:
            if division1.lower().strip() == division2.lower().strip():
                return 0.50  # Same division
            return 0.05  # Different division

        # No location data at all
        return 0.30  # Neutral score

    def compute_date_similarity(
        self,
        lost_date,
        found_date,
    ) -> float:
        """
        Score based on how close the lost and found dates are.
        Found item should be on or after lost date.

        - Same day      → 1.0
        - 1 day apart   → 0.90
        - 3 days apart  → 0.75
        - 7 days apart  → 0.55
        - 14 days apart → 0.35
        - 30+ days      → 0.10
        """
        if lost_date is None or found_date is None:
            return 0.5  # Neutral

        try:
            diff = abs((found_date - lost_date).days)

            if diff == 0:
                return 1.0
            elif diff <= 1:
                return 0.90
            elif diff <= 3:
                return 0.75
            elif diff <= 7:
                return 0.55
            elif diff <= 14:
                return 0.35
            elif diff <= 30:
                return 0.20
            else:
                return 0.05
        except Exception:
            return 0.5


# Global singleton instance
location_scorer = LocationScorer()
