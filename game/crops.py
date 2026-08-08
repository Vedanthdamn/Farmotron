from dataclasses import dataclass


@dataclass(frozen=True)
class Crop:
    name: str
    seed_cost: int
    grow_days: int
    base_price: float
    yield_min: int
    yield_max: int


CROPS = {
    "carrot": Crop("carrot", seed_cost=5, grow_days=2, base_price=9, yield_min=2, yield_max=4),
    "wheat": Crop("wheat", seed_cost=8, grow_days=3, base_price=14, yield_min=3, yield_max=5),
    "corn": Crop("corn", seed_cost=12, grow_days=4, base_price=22, yield_min=3, yield_max=6),
    "tomato": Crop("tomato", seed_cost=18, grow_days=5, base_price=34, yield_min=4, yield_max=7),
    "pumpkin": Crop("pumpkin", seed_cost=30, grow_days=7, base_price=70, yield_min=2, yield_max=4),
}

CROP_NAMES = list(CROPS.keys())
