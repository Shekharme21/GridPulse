
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from server import GRID, analyze
from live_service import handle_live_session
from routes.incident_routes import create_incident_router


BASE_DIR = Path(__file__).resolve().parent


app = FastAPI(
    title="GridPulse API",
    description="Voice co-pilot for a simulated power grid",
    version="3.2.2"
)


# Register Incident Management APIs

app.include_router(
    create_incident_router()
)


# Mount static files

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)


class FaultReport(BaseModel):

    report: str = Field(
        min_length=1,
        max_length=2000
    )


# Original GridPulse Dashboard

@app.get("/")
def home():

    return FileResponse(
        BASE_DIR / "index.html"
    )


# Gemini Live Voice Dashboard

@app.get("/live")
def live_page():

    return FileResponse(
        BASE_DIR / "live.html"
    )


# Application Health and Configuration

@app.get("/api/health")
def health():

    return {

        "status": "healthy",

        "application": "GridPulse",

        "version": "3.2.2",

        "environment": "simulation",

        "live_voice_enabled": True,

        "incident_management_enabled": True,

        "incident_storage": "SQLite",

        "operator_confirmation_required": True
    }


# Simulated Grid Information

@app.get("/api/grid")
def get_grid():

    return GRID


# Existing Fault Classification API

@app.post("/api/analyze")
def analyze_fault(request: FaultReport):

    try:

        return analyze(request.report)

    except Exception as error:

        print(
            "Classification error:",
            type(error).__name__
        )

        return JSONResponse(
            status_code=502,
            content={
                "error": "Fault analysis unavailable."
            }
        )


# Gemini Live WebSocket Integration

@app.websocket("/ws/live")
async def live_websocket(websocket: WebSocket):

    allowed_origins = {
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    }

    origin = websocket.headers.get("origin")

    if origin not in allowed_origins:

        await websocket.close(code=1008)
        return

    await handle_live_session(websocket)
