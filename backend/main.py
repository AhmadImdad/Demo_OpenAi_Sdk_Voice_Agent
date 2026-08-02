"""
Elite AI Voice Agent — FastAPI Backend

Hosts the WebRTC signaling endpoint, REST API for the dashboard,
and the live Pipecat voice pipeline.
"""

import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import HOST, PORT
from routes import session, calls, leads

# --- Logging ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# --- App ---
app = FastAPI(
    title="Elite AI Voice Agent",
    description="AI outbound sales voice agent backend",
    version="1.0.0",
)

# --- CORS (allow frontend) ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Routes ---
app.include_router(session.router)
app.include_router(calls.router)
app.include_router(leads.router)


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "elite-ai-voice-agent"}


# --- Run ---
if __name__ == "__main__":
    logger.info(f"Starting Elite AI Voice Agent backend on {HOST}:{PORT}")
    uvicorn.run(
        "main:app",
        host=HOST,
        port=PORT,
        reload=True,
        log_level="info",
    )
