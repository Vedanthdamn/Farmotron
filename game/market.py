import random

from .crops import CROPS


class Market:
    """Shared market: prices drift toward a base value and dip when agents sell a lot."""

    def __init__(self):
        self.prices = {name: float(crop.base_price) for name, crop in CROPS.items()}

    def price(self, crop_name: str) -> float:
        return round(self.prices.get(crop_name, 0.0), 2)

    def record_sale(self, crop_name: str, qty: int):
        crop = CROPS[crop_name]
        impact = min(0.35, 0.015 * qty)
        self.prices[crop_name] = max(crop.base_price * 0.4, self.prices[crop_name] * (1 - impact))

    def end_of_day_drift(self):
        for name, crop in CROPS.items():
            current = self.prices[name]
            # drift back toward base price
            current += (crop.base_price - current) * 0.08
            # small random walk
            current *= 1 + random.uniform(-0.05, 0.05)
            current = max(crop.base_price * 0.3, min(crop.base_price * 2.2, current))
            self.prices[name] = current

    def snapshot(self):
        return {name: self.price(name) for name in CROPS}
