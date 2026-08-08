from .farm import Farm


class Agent:
    def __init__(self, name: str, model, personality: str, color: str, grid_size: int, starting_money: int):
        self.name = name
        self.model = model  # None => scripted random baseline
        self.personality = personality
        self.color = color
        self.money = float(starting_money)
        self.inventory = {}  # crop_name -> qty harvested, unsold
        self.farm = Farm(grid_size)
        self.parse_failures = 0
        self.turns_taken = 0
        self.history = []  # list of (day, money)

    def add_inventory(self, crop_name: str, qty: int):
        self.inventory[crop_name] = self.inventory.get(crop_name, 0) + qty

    def remove_inventory(self, crop_name: str, qty: int) -> bool:
        have = self.inventory.get(crop_name, 0)
        if have < qty:
            return False
        remaining = have - qty
        if remaining <= 0:
            self.inventory.pop(crop_name, None)
        else:
            self.inventory[crop_name] = remaining
        return True

    def to_dict(self):
        return {
            "name": self.name,
            "model": self.model or "scripted-random",
            "color": self.color,
            "money": round(self.money, 2),
            "inventory": self.inventory,
            "grid": self.farm.to_list(),
            "parse_failures": self.parse_failures,
            "turns_taken": self.turns_taken,
        }
