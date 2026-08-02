"""
Leads route — GET /leads
"""

import logging

from fastapi import APIRouter, HTTPException

from db import supabase_client as db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/leads", tags=["leads"])


@router.get("")
async def list_leads():
    """List all leads, most recent first."""
    try:
        leads = db.list_leads()
        return {"leads": leads}
    except Exception as e:
        logger.error(f"Failed to list leads: {e}")
        raise HTTPException(
            status_code=500,
            detail={"error": "Failed to retrieve leads"},
        )
