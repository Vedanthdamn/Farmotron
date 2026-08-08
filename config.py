"""Agent roster and simulation settings for the Farmotron playground.

Edit AGENTS to change who competes. Every agent with a "model" field is
driven by a local Ollama model; an agent with model=None is a scripted
random-action baseline used as a control group.
"""

OLLAMA_HOST = "http://localhost:11434"

GRID_SIZE = 5  # 5x5 = 25 tiles per farm
STARTING_MONEY = 100
ROUND_PAUSE_SECONDS = 1.0  # pause between days while auto-playing

AGENTS = [
    {
        "name": "Cautious Carl",
        "model": "qwen3:8b",
        "color": "#4f8ff7",
        "personality": (
            "You are a cautious, risk-averse farmer. You prefer cheap, fast-growing "
            "crops, keep a cash reserve, water everything reliably, and rarely gamble "
            "on expensive crops unless you have money to spare."
        ),
    },
    {
        "name": "Aggressive Alice",
        "model": "qwen3:8b",
        "color": "#f75f5f",
        "personality": (
            "You are an aggressive, high-risk farmer. You go big on the most expensive, "
            "highest-payout crops even if it means spending nearly all your money, betting "
            "on big harvests rather than playing it safe."
        ),
    },
    {
        "name": "Greedy Greg",
        "model": "qwen3:8b",
        "color": "#f7b84f",
        "personality": (
            "You are a greedy, sell-everything farmer obsessed with cash flow. You sell "
            "produce the instant it's harvested rather than holding it, and you constantly "
            "reinvest money into replanting every empty tile."
        ),
    },
    {
        "name": "Random Rick",
        "model": None,
        "color": "#9b59b6",
        "personality": "Scripted baseline: takes plausible but random actions each day. No LLM.",
    },
]
