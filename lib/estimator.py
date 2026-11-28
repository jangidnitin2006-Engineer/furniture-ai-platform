"""
AI/ML Cost Estimator using scikit-learn
Predicts interior project cost using Linear Regression trained on synthetic data.
"""
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from typing import Tuple


# ── Training data (synthetic but realistic Indian market rates) ────────────
# Features: [area_sqft, budget_tier (0=eco,1=std,2=prem), num_rooms, floor_num]
# Target: total_cost in INR

TRAINING_ROOMS = [
    # [area, budget, rooms, floors, cost]
    [800,  0, 3, 1, 520000],
    [1000, 0, 3, 1, 680000],
    [1200, 0, 4, 2, 840000],
    [1500, 0, 4, 2, 1050000],
    [800,  1, 3, 1, 900000],
    [1000, 1, 3, 1, 1150000],
    [1200, 1, 4, 2, 1400000],
    [1500, 1, 4, 2, 1750000],
    [2000, 1, 5, 3, 2400000],
    [800,  2, 3, 1, 1800000],
    [1000, 2, 3, 1, 2200000],
    [1200, 2, 4, 2, 2700000],
    [1500, 2, 4, 2, 3400000],
    [2000, 2, 5, 3, 4600000],
    [2500, 2, 6, 3, 5800000],
    [600,  0, 2, 1, 390000],
    [600,  1, 2, 1, 680000],
    [600,  2, 2, 1, 1350000],
    [3000, 1, 7, 4, 3200000],
    [3000, 2, 7, 4, 6400000],
]

BUDGET_MAP = {"economy": 0, "standard": 1, "premium": 2}


class CostEstimator:
    """AI model that predicts interior project cost."""

    def __init__(self):
        self.model   = LinearRegression()
        self.scaler  = StandardScaler()
        self._trained = False
        self._train()

    def _train(self):
        data = np.array(TRAINING_ROOMS)
        X = data[:, :4]          # area, budget, rooms, floors
        y = data[:, 4]           # cost

        # Add some noise for realism
        np.random.seed(42)
        y_noisy = y * (1 + np.random.normal(0, 0.05, len(y)))

        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled, y_noisy)
        self._trained = True

    def predict(self, area_sqft: float, budget: str,
                num_rooms: int, num_floors: int = 1) -> Tuple[float, float, float]:
        """
        Returns (predicted_cost, lower_bound, upper_bound)
        Provides a 15% confidence interval.
        """
        if not self._trained:
            return 0.0, 0.0, 0.0

        budget_num = BUDGET_MAP.get(budget, 1)
        X = np.array([[area_sqft, budget_num, num_rooms, num_floors]])
        X_scaled = self.scaler.transform(X)
        pred = max(0, self.model.predict(X_scaled)[0])

        lower = pred * 0.85
        upper = pred * 1.15
        return round(pred), round(lower), round(upper)

    def cost_per_sqft(self, total_cost: float, area: float) -> float:
        if area <= 0:
            return 0
        return round(total_cost / area)

    def budget_comparison(self, area_sqft: float, num_rooms: int) -> dict:
        """Return cost predictions for all 3 budget tiers."""
        result = {}
        for tier in ["economy", "standard", "premium"]:
            pred, lo, hi = self.predict(area_sqft, tier, num_rooms)
            result[tier] = {"predicted": pred, "lower": lo, "upper": hi}
        return result


# Singleton instance
_estimator = None


def get_estimator() -> CostEstimator:
    global _estimator
    if _estimator is None:
        _estimator = CostEstimator()
    return _estimator
