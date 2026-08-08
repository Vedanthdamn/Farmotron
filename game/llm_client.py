import json
import re

import requests

from .crops import CROPS
from config import OLLAMA_HOST

ACTION_RULES = """
Each day you may submit a list of actions for your farm. Valid action types:
- {"type": "water", "tile": <int>}            water a growing tile so it survives and grows today
- {"type": "plant", "tile": <int>, "crop": "<crop_name>"}   plant a crop on an EMPTY tile (costs seed money immediately)
- {"type": "harvest", "tile": <int>}          harvest a tile whose "ready" is true, adds produce to your inventory
- {"type": "sell", "crop": "<crop_name>", "qty": <int>}     sell produce from your inventory at the current market price

Rules:
- You can submit as many actions as you want in one day, but each tile can only be planted/watered/harvested once per day.
- Crops that aren't watered lose health and can die (wasting the seed cost). Rain waters everything for free.
- Selling a lot of one crop at once drops its market price.
- You start each day seeing your farm grid, money, inventory, and current market prices.

Respond with ONLY a single JSON object, no explanation, no markdown fences, in this exact shape:
{"actions": [ ... ]}
If you want to do nothing, respond {"actions": []}.
"""


def build_system_prompt(personality: str) -> str:
    crop_lines = "\n".join(
        f"- {c.name}: seed cost ${c.seed_cost}, grows in {c.grow_days} days, "
        f"base price ${c.base_price}, yields {c.yield_min}-{c.yield_max} units"
        for c in CROPS.values()
    )
    return (
        f"You are playing a farming economy simulation game against other AI farmers. "
        f"Your goal is to end up with the most money.\n\n"
        f"{personality}\n\n"
        f"Available crops:\n{crop_lines}\n\n"
        f"{ACTION_RULES}"
    )


def build_user_prompt(state: dict) -> str:
    return "Current game state (JSON):\n" + json.dumps(state) + "\n\nRespond with your actions JSON now."


_JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


def parse_actions(raw_text: str):
    """Extract a JSON {"actions": [...]} object from a possibly messy LLM response."""
    match = _JSON_BLOCK_RE.search(raw_text)
    if not match:
        raise ValueError("no JSON object found in response")
    data = json.loads(match.group(0))
    actions = data.get("actions", [])
    if not isinstance(actions, list):
        raise ValueError("actions is not a list")
    return actions


def request_actions(model: str, personality: str, state: dict, timeout: int = 120):
    """Call the local Ollama model and return a parsed list of actions.

    Raises on network/parse failure so the caller can log it and fall back safely.
    """
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": build_system_prompt(personality)},
            {"role": "user", "content": build_user_prompt(state)},
        ],
        "stream": False,
        "format": "json",
        "think": False,  # reasoning models (e.g. qwen3) otherwise burn 10s-60s+ per turn on hidden thinking
        "options": {"temperature": 0.5},
        "keep_alive": "5m",
    }
    resp = requests.post(f"{OLLAMA_HOST}/api/chat", json=payload, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()
    content = data.get("message", {}).get("content", "")
    return parse_actions(content)
