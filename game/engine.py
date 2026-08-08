import random
import threading
import time
from collections import deque
from itertools import groupby

import config
from .agent import Agent
from .crops import CROPS
from .farm import roll_weather
from .llm_client import request_actions
from .market import Market

MAX_LOG = 300


class GameEngine:
    def __init__(self):
        self.lock = threading.RLock()
        self.market = Market()
        self.agents = [
            Agent(a["name"], a["model"], a["personality"], a["color"], config.GRID_SIZE, config.STARTING_MONEY)
            for a in config.AGENTS
        ]
        self.day = 1
        self.weather = "sunny"
        self.playing = False
        self.current_turn = None
        self.log = deque(maxlen=MAX_LOG)
        self._thread = None
        self._stop = threading.Event()

        llm_models = [a.model for a in self.agents if a.model]
        self.available_models = sorted(set(llm_models))
        self.active_model = llm_models[0] if llm_models else None

        self._record_history()

    def set_active_model(self, model_name: str) -> bool:
        with self.lock:
            if model_name not in self.available_models:
                return False
            if model_name == self.active_model:
                return True
            self.active_model = model_name
        self._add_log(f"Switched the active model to {model_name}. Other models are sitting this out.")
        return True

    # ---------- control ----------

    def start(self):
        with self.lock:
            self.playing = True
        if self._thread is None or not self._thread.is_alive():
            self._stop.clear()
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()

    def pause(self):
        with self.lock:
            self.playing = False

    def step(self):
        """Run exactly one round, even if paused. Safe to call while a loop thread exists."""
        threading.Thread(target=self._safe_run_round, daemon=True).start()

    def _safe_run_round(self):
        with self.lock:
            already_running = self.current_turn is not None
        if already_running:
            return
        self.run_round()

    def _loop(self):
        while not self._stop.is_set():
            with self.lock:
                playing = self.playing
            if not playing:
                time.sleep(0.3)
                continue
            self.run_round()
            time.sleep(config.ROUND_PAUSE_SECONDS)

    # ---------- logging ----------

    def _add_log(self, text: str, agent_name: str = None):
        with self.lock:
            self.log.append({"day": self.day, "agent": agent_name, "text": text})

    def _record_history(self):
        with self.lock:
            for a in self.agents:
                a.history.append([self.day, round(a.money, 2)])

    # ---------- round resolution ----------

    def run_round(self):
        with self.lock:
            weather = roll_weather()
            self.weather = weather
            for agent in self.agents:
                agent.farm.apply_weather_auto_water(weather)
        self._add_log(f"Day {self.day}: weather is {weather}.")

        # Only the active model takes a turn each round (plus any scripted, LLM-free
        # agents, which are free) so just one Ollama model ever needs to be loaded.
        with self.lock:
            active_model = self.active_model
        keyed = sorted(self.agents, key=lambda a: (a.model is None, a.model or ""))
        for model, group in groupby(keyed, key=lambda a: a.model):
            if model is not None and model != active_model:
                continue
            for agent in group:
                self._take_turn(agent)

        deaths_total = 0
        with self.lock:
            for agent in self.agents:
                deaths = agent.farm.advance_day(self.weather)
                deaths_total += len(deaths)
                if deaths:
                    self._add_log(
                        f"{agent.name} lost {len(deaths)} crop(s) to neglect/weather: {', '.join(deaths)}.",
                        agent.name,
                    )
            self.market.end_of_day_drift()
            self.day += 1
            self.current_turn = None
        self._record_history()

    def _take_turn(self, agent: Agent):
        with self.lock:
            self.current_turn = agent.name
        try:
            if agent.model is None:
                actions = self._scripted_random_actions(agent)
            else:
                state = self._state_for_agent(agent)
                actions = request_actions(agent.model, agent.personality, state)
        except Exception as exc:
            with self.lock:
                agent.parse_failures += 1
            self._add_log(f"{agent.name} failed to respond ({exc.__class__.__name__}); no actions taken.", agent.name)
            return

        with self.lock:
            agent.turns_taken += 1
            applied = 0
            for action in actions[:50]:
                ok, msg = self._apply_action(agent, action)
                if ok:
                    applied += 1
                if msg:
                    self._add_log(msg, agent.name)
            if applied == 0 and actions:
                self._add_log(f"{agent.name} submitted actions but none were valid.", agent.name)

    def _state_for_agent(self, agent: Agent):
        return {
            "day": self.day,
            "weather": self.weather,
            "your_money": round(agent.money, 2),
            "your_inventory": agent.inventory,
            "your_grid": agent.farm.to_list(),
            "grid_size": agent.farm.size,
            "market_prices": self.market.snapshot(),
            "opponents": [
                {"name": o.name, "money": round(o.money, 2)} for o in self.agents if o.name != agent.name
            ],
        }

    def _apply_action(self, agent: Agent, action: dict):
        if not isinstance(action, dict):
            return False, None
        atype = action.get("type")
        try:
            if atype == "plant":
                tile = int(action["tile"])
                crop_name = str(action.get("crop", "")).lower()
                if crop_name not in CROPS:
                    return False, f"{agent.name} tried to plant unknown crop '{crop_name}'."
                if not (0 <= tile < len(agent.farm.tiles)):
                    return False, None
                cost = CROPS[crop_name].seed_cost
                if agent.money < cost:
                    return False, f"{agent.name} couldn't afford {crop_name} seeds (${cost})."
                if not agent.farm.plant(tile, crop_name):
                    return False, f"{agent.name} tried to plant on an occupied tile ({tile})."
                agent.money -= cost
                return True, f"{agent.name} planted {crop_name} on tile {tile} (-${cost})."

            if atype == "water":
                tile = int(action["tile"])
                if not (0 <= tile < len(agent.farm.tiles)):
                    return False, None
                if agent.farm.water(tile):
                    return True, f"{agent.name} watered tile {tile}."
                return False, None

            if atype == "harvest":
                tile = int(action["tile"])
                if not (0 <= tile < len(agent.farm.tiles)):
                    return False, None
                result = agent.farm.harvest(tile)
                if result is None:
                    return False, f"{agent.name} tried to harvest a tile that wasn't ready ({tile})."
                crop_name, qty = result
                agent.add_inventory(crop_name, qty)
                return True, f"{agent.name} harvested {qty}x {crop_name} from tile {tile}."

            if atype == "sell":
                crop_name = str(action.get("crop", "")).lower()
                qty = int(action.get("qty", 0))
                if crop_name not in CROPS or qty <= 0:
                    return False, None
                if not agent.remove_inventory(crop_name, qty):
                    return False, f"{agent.name} tried to sell {qty}x {crop_name} but didn't have enough."
                price = self.market.price(crop_name)
                revenue = round(price * qty, 2)
                agent.money += revenue
                self.market.record_sale(crop_name, qty)
                return True, f"{agent.name} sold {qty}x {crop_name} for ${revenue}."

            return False, None
        except (KeyError, ValueError, TypeError):
            return False, None

    def _scripted_random_actions(self, agent: Agent):
        actions = []
        for tile in agent.farm.growing_unwatered_tiles():
            actions.append({"type": "water", "tile": tile})
        for tile in agent.farm.ready_tiles():
            actions.append({"type": "harvest", "tile": tile})
        affordable = [c for c in CROPS.values() if c.seed_cost <= agent.money]
        for tile in agent.farm.empty_tiles():
            if affordable and random.random() < 0.3:
                crop = random.choice(affordable)
                actions.append({"type": "plant", "tile": tile, "crop": crop.name})
        for crop_name, qty in list(agent.inventory.items()):
            if qty > 0 and random.random() < 0.5:
                sell_qty = random.randint(1, qty)
                actions.append({"type": "sell", "crop": crop_name, "qty": sell_qty})
        return actions

    # ---------- read-only snapshots for the API ----------

    def state_snapshot(self):
        with self.lock:
            return {
                "day": self.day,
                "weather": self.weather,
                "playing": self.playing,
                "current_turn": self.current_turn,
                "market": self.market.snapshot(),
                "agents": [a.to_dict() for a in self.agents],
                "active_model": self.active_model,
                "available_models": self.available_models,
            }

    def history_snapshot(self):
        with self.lock:
            return {a.name: list(a.history) for a in self.agents}

    def log_snapshot(self, limit=100):
        with self.lock:
            return list(self.log)[-limit:][::-1]
