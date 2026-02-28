"""HackGrid FastAPI Backend - Power & Networking Dashboard"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
import os
from backend.services.firestore import get_firestore_client
from backend.routers import devices, outlets, power, participants, chat, emergency

# Load environment variables
load_dotenv(Path(__file__).parent.parent / ".env")

# Initialize FastAPI app
app = FastAPI(
    title="HackGrid",
    description="Hackathon Power Management & Networking AI Dashboard",
    version="0.1.0",
)

app.include_router(devices.router, prefix="/api")
app.include_router(outlets.router, prefix="/api")
app.include_router(power.router, prefix="/api")
app.include_router(participants.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(emergency.router, prefix="/api")



@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok"}


@app.get("/api/firestore-test")
async def firestore_test():
    """Test Firestore connectivity"""
    try:
        get_firestore_client()
        return {"connected": True}
    except Exception as e:
        return {"connected": False, "error": str(e)}


# Serve frontend static files (from Docker build)
static_dir = Path(__file__).parent.parent / "static"
if static_dir.exists():
    app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
