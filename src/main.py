import uvicorn
from fastapi import FastAPI

from src.routes import router


app = FastAPI(
    title="AIModerator",
    description="AIModerator is a moderation service for AI-generated content.",
    version="0.1.0",
)

app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)