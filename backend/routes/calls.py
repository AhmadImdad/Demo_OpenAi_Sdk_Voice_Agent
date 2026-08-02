"""
Calls route — GET /calls, GET /calls/{call_id}
"""

import logging

from fastapi import APIRouter, HTTPException

from db import supabase_client as db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/calls", tags=["calls"])


@router.get("")
async def list_calls():
    """List recent calls, most recent first."""
    try:
        calls = db.list_calls()
        return {"calls": calls}
    except Exception as e:
        logger.error(f"Failed to list calls: {e}")
        raise HTTPException(
            status_code=500,
            detail={"error": "Failed to retrieve calls"},
        )


@router.get("/{call_id}")
async def get_call(call_id: str):
    """Get a single call by ID, including transcript."""
    try:
        call = db.get_call(call_id)
        if not call:
            raise HTTPException(
                status_code=404,
                detail={"error": f"Call {call_id} not found"},
            )
        return call
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get call {call_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail={"error": "Failed to retrieve call"},
        )
