from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src.config import get_settings
from src.db import init_db
from src.routes import router

settings = get_settings()
init_db(settings)

app = FastAPI(
    title="AIModerator",
    description="Automated story moderation prototype.",
    version="0.1.0",
)

static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")
app.include_router(router)


@app.get("/")
async def dashboard() -> FileResponse:
    return FileResponse(static_dir / "dashboard.html")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
