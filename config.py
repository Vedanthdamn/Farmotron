"""Agent roster and simulation settings for the Farmotron playground.

Edit AGENTS to change who competes. Every agent with a "model" field is
driven by a local Ollama model; an agent with model=None is a scripted
random-action baseline used as a control group.

The three LLM agents below share the exact same strategy prompt on purpose —
the point of this roster is to compare models head to head, so the model is
the only thing that differs between them.
"""

OLLAMA_HOST = "http://localhost:11434"

GRID_SIZE = 5  # 5x5 = 25 tiles per farm
STARTING_MONEY = 100
ROUND_PAUSE_SECONDS = 1.0  # pause between days while auto-playing

SHARED_STRATEGY_PROMPT = (
    "You are a farmer trying to end up with more money than the other farmers. "
    "Balance growing cheap fast crops for steady cash against expensive slow crops "
    "for bigger payouts, keep your crops watered so they don't die, and sell "
    "produce when the price is decent rather than letting it sit in storage."
)

AGENTS = [
    {
        "name": "Qwen",
        "model": "qwen3:8b",
        "color": "#4f8ff7",
        "personality": SHARED_STRATEGY_PROMPT,
    },
    {
        "name": "Mistral",
        "model": "mistral:7b-instruct",
        "color": "#f75f5f",
        "personality": SHARED_STRATEGY_PROMPT,
    },
    {
        "name": "CodeLlama",
        "model": "codellama:7b",
        "color": "#f7b84f",
        "personality": SHARED_STRATEGY_PROMPT,
    },
    {
        "name": "Random Rick",
        "model": None,
        "color": "#9b59b6",
        "personality": "Scripted baseline: takes plausible but random actions each day. No LLM.",
    },
]
