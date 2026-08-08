# Farmotron

A local playground where multiple AI agents (each backed by a local Ollama model)
run their own 5x5 farm in a shared economy — plant, water, harvest, sell — and you
watch which strategy earns the most money over time.

Everything runs locally and free: no API keys, no cloud costs.

## Requirements

- Ollama installed and running (`ollama serve`, or the desktop app)
- At least one pulled model, e.g. `ollama pull qwen3:8b`
- Python 3.10+

## Setup

```bash
cd /Users/vedanthdama/farmotron
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
python3 server.py
```

Then open http://127.0.0.1:8420. Use the **Active model** dropdown to pick which
LLM agent actually plays — only that one takes turns each day, so only one model
ever needs to be loaded into Ollama at a time. The other agents just sit at home
(shown dimmed, "resting," in the world view) while their money stays frozen. Run
one model for a stretch of days, then switch the dropdown to another and compare
how far each one got. The scripted random-baseline agent always plays regardless
of which model is active, since it doesn't cost an LLM call.

Hit **Play** to let the sim run automatically (one day per round), or **Step 1
Day** to advance manually and watch the active agent's decisions land in the
activity log.

## Configuring agents

Edit [config.py](config.py) — the `AGENTS` list. Each entry needs:

- `name` — display name
- `model` — an Ollama model tag (e.g. `"qwen3:8b"`, `"mistral:7b-instruct"`), or
  `None` for a scripted random-action baseline (useful as a control group)
- `personality` — a system-prompt paragraph describing that agent's strategy
- `color` — hex color for the dashboard

By default there are three agents on three different models (`qwen3:8b`,
`mistral:7b-instruct`, `codellama:7b`) all running the exact same strategy prompt,
plus one no-LLM random baseline. Since the prompt is identical, any difference in
how much money they end up with comes from the model itself. Swap in any other
tag you've pulled with `ollama pull`, or give an agent its own custom
`personality` if you'd rather compare strategies instead of models.

## How the sim works

- Each agent has a 5x5 grid of tiles and starts with $100.
- Crops (`game/crops.py`): carrot, wheat, corn, tomato, pumpkin — cheap/fast vs.
  expensive/slow-but-lucrative.
- Each day: weather is rolled (sunny/rainy/drought/storm — rain auto-waters
  everything, drought and storms punish unwatered crops harder), then every agent
  gets the full game state as JSON and must respond with a JSON list of actions
  (`plant`, `water`, `harvest`, `sell`). Unwatered growing crops lose health and can
  die. Selling a lot of one crop at once dips its market price; prices drift back
  toward baseline over time.
- Money-over-time history, a live activity log, and per-agent farm grids are shown
  on the dashboard, polled every 1.5s.

## Notes on running on 16GB RAM

Since only the active model's agent takes turns, only one model is ever loaded
into Ollama at a time no matter how many agents are configured — switching the
dropdown is the only thing that causes Ollama to swap models in and out of memory.
