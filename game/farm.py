import random
from dataclasses import dataclass, field
from typing import Optional

from .crops import CROPS

WEATHER_CHOICES = ["sunny", "rainy", "drought", "storm"]
WEATHER_WEIGHTS = [0.60, 0.20, 0.12, 0.08]


def roll_weather() -> str:
    return random.choices(WEATHER_CHOICES, weights=WEATHER_WEIGHTS, k=1)[0]


@dataclass
class Tile:
    crop: Optional[str] = None
    health: int = 100
    days_grown: int = 0
    watered_today: bool = False
    ready: bool = False

    def to_dict(self, idx: int):
        return {
            "tile": idx,
            "crop": self.crop,
            "health": self.health,
            "days_grown": self.days_grown,
            "grow_days": CROPS[self.crop].grow_days if self.crop else None,
            "watered_today": self.watered_today,
            "ready": self.ready,
        }


class Farm:
    def __init__(self, size: int):
        self.size = size
        self.tiles = [Tile() for _ in range(size * size)]

    def plant(self, idx: int, crop_name: str) -> bool:
        tile = self.tiles[idx]
        if tile.crop is not None or crop_name not in CROPS:
            return False
        tile.crop = crop_name
        tile.health = 100
        tile.days_grown = 0
        tile.watered_today = False
        tile.ready = False
        return True

    def water(self, idx: int) -> bool:
        tile = self.tiles[idx]
        if tile.crop is None:
            return False
        tile.watered_today = True
        return True

    def harvest(self, idx: int):
        tile = self.tiles[idx]
        if not tile.ready or tile.crop is None:
            return None
        crop = CROPS[tile.crop]
        qty = random.randint(crop.yield_min, crop.yield_max)
        name = tile.crop
        self.tiles[idx] = Tile()
        return name, qty

    def apply_weather_auto_water(self, weather: str):
        if weather == "rainy":
            for tile in self.tiles:
                if tile.crop is not None:
                    tile.watered_today = True

    def advance_day(self, weather: str):
        """Resolve growth/health for every tile at end of day. Returns list of dead crops."""
        deaths = []
        for tile in self.tiles:
            if tile.crop is None:
                continue
            crop = CROPS[tile.crop]
            if tile.watered_today:
                tile.days_grown += 1
                tile.health = min(100, tile.health + 5)
            else:
                loss = 40 if weather == "drought" else 25
                tile.health -= loss

            if weather == "storm" and random.random() < 0.15:
                tile.health -= 30

            if tile.health <= 0:
                deaths.append(tile.crop)
                tile.crop = None
                tile.health = 100
                tile.days_grown = 0
                tile.ready = False
            elif tile.days_grown >= crop.grow_days:
                tile.ready = True

            tile.watered_today = False
        return deaths

    def to_list(self):
        return [t.to_dict(i) for i, t in enumerate(self.tiles)]

    def empty_tiles(self):
        return [i for i, t in enumerate(self.tiles) if t.crop is None]

    def ready_tiles(self):
        return [i for i, t in enumerate(self.tiles) if t.ready]

    def growing_unwatered_tiles(self):
        return [i for i, t in enumerate(self.tiles) if t.crop is not None and not t.watered_today]
