"""
Session route — POST /session/start
Creates a new call, initializes the Pipecat pipeline, handles WebRTC signaling.
"""

import asyncio
import logging

from fastapi import APIRouter, Request, HTTPException
from pipecat.transports.smallwebrtc.connection import SmallWebRTCConnection
from typing import Any

from db import supabase_client as db
from pipeline.voice_pipeline import create_pipeline

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/session", tags=["session"])

# Track active sessions and their pipeline tasks
_active_sessions: dict[str, asyncio.Task] = {}
_active_pipelines: dict[str, Any] = {}


@router.post("/start")
async def start_session(request: Request):
    """
    Start a new voice session.

    Expects a JSON body with the WebRTC offer SDP:
    {
        "sdp": "...",
        "type": "offer"
    }

    Returns:
    {
        "call_id": "uuid",
        "sdp": "...",
        "type": "answer"
    }
    """
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail={"error": "Invalid JSON body"})

    offer_sdp = body.get("sdp")
    offer_type = body.get("type")

    if not offer_sdp or offer_type != "offer":
        raise HTTPException(
            status_code=400,
            detail={"error": "Request must include 'sdp' and 'type': 'offer'"},
        )

    # 1. Create a call row in Supabase
    try:
        call_row = db.create_call()
        call_id = call_row["id"]
    except Exception as e:
        logger.error(f"Failed to create call: {e}")
        raise HTTPException(
            status_code=500,
            detail={"error": "Failed to create call session"},
        )

    # 2. Create WebRTC connection and process the offer
    try:
        webrtc_conn = SmallWebRTCConnection()
        await webrtc_conn.initialize(offer_sdp, offer_type)
        answer = webrtc_conn.get_answer()
        if not answer:
            raise Exception("Failed to get SDP answer")
    except Exception as e:
        logger.error(f"WebRTC offer handling failed: {e}")
        raise HTTPException(
            status_code=500,
            detail={"error": "Failed to establish WebRTC connection"},
        )

    # 3. Build and start the Pipecat pipeline in the background
    try:
        pipeline_task = await create_pipeline(webrtc_conn, call_id)

        from pipecat.pipeline.runner import PipelineRunner
        runner = PipelineRunner()

        async def run_pipeline():
            try:
                await runner.run(pipeline_task)
            except asyncio.CancelledError:
                logger.info(f"Pipeline for call {call_id} cancelled")
            except Exception as e:
                logger.error(f"Pipeline error for call {call_id}: {e}")
            finally:
                # Clean up
                _active_sessions.pop(call_id, None)
                _active_pipelines.pop(call_id, None)
                db.end_call(call_id)
                logger.info(f"Pipeline for call {call_id} ended")

        bg_task = asyncio.create_task(run_pipeline())
        _active_sessions[call_id] = bg_task
        _active_pipelines[call_id] = pipeline_task

    except Exception as e:
        logger.error(f"Failed to create pipeline for call {call_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail={"error": "Failed to initialize voice pipeline"},
        )

    logger.info(f"Session started: call_id={call_id}")

    return {
        "call_id": call_id,
        "sdp": answer["sdp"],
        "type": answer["type"],
    }


@router.post("/end/{call_id}")
async def end_session(call_id: str):
    """End an active session by call_id."""
    pipeline_task = _active_pipelines.get(call_id)
    if pipeline_task:
        await pipeline_task.cancel()
        _active_pipelines.pop(call_id, None)
        _active_sessions.pop(call_id, None)
        db.end_call(call_id)
        logger.info(f"Session ended by request: call_id={call_id}")
        return {"status": "ended", "call_id": call_id}
    else:
        raise HTTPException(
            status_code=404,
            detail={"error": f"No active session found for call_id={call_id}"},
        )
