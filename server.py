from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from game.engine import GameEngine

app = FastAPI(title="Farmotron")
engine = GameEngine()

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ControlRequest(BaseModel):
    action: str  # "play" | "pause" | "step" | "set_active"
    value: str | None = None


@app.get("/", response_class=HTMLResponse)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/state")
def get_state():
    return engine.state_snapshot()


@app.get("/api/history")
def get_history():
    return engine.history_snapshot()


@app.get("/api/log")
def get_log(limit: int = 100):
    return engine.log_snapshot(limit)


@app.post("/api/control")
def control(req: ControlRequest):
    if req.action == "play":
        engine.start()
    elif req.action == "pause":
        engine.pause()
    elif req.action == "step":
        engine.step()
    elif req.action == "set_active":
        if not req.value or not engine.set_active_model(req.value):
            return {"ok": False, "error": "unknown model"}
    else:
        return {"ok": False, "error": "unknown action"}
    return {"ok": True, "playing": engine.playing, "active_model": engine.active_model}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8420)
