"""
Supabase client — single shared instance + helper functions for calls and leads.
Every write has real error handling; failures are logged, never silently swallowed.
"""

import logging
from datetime import datetime, timezone
from typing import Any

from supabase import create_client, Client

from config import SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY

logger = logging.getLogger(__name__)

# Single shared client instance
_client: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)


def get_client() -> Client:
    """Return the shared Supabase client."""
    return _client


# ---------------------------------------------------------------------------
# Calls
# ---------------------------------------------------------------------------

def create_call() -> dict[str, Any]:
    """Create a new call row with outcome='in_progress'. Returns the full row."""
    try:
        result = _client.table("calls").insert({
            "outcome": "in_progress",
            "transcript": [],
        }).execute()
        row = result.data[0]
        logger.info(f"Created call {row['id']}")
        return row
    except Exception as e:
        logger.error(f"Failed to create call: {e}")
        raise


def update_call(call_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
    """Update fields on a call row. Returns the updated row or None on failure."""
    try:
        result = _client.table("calls").update(updates).eq("id", call_id).execute()
        if result.data:
            logger.info(f"Updated call {call_id}: {list(updates.keys())}")
            return result.data[0]
        return None
    except Exception as e:
        logger.error(f"Failed to update call {call_id}: {e}")
        return None


def append_transcript(call_id: str, speaker: str, text: str) -> bool:
    """Append a transcript entry to the call's transcript jsonb array.
    Uses Supabase's RPC or a fetch-then-update pattern.
    """
    try:
        # Fetch current transcript
        result = _client.table("calls").select("transcript").eq("id", call_id).execute()
        if not result.data:
            logger.warning(f"Call {call_id} not found for transcript append")
            return False

        current = result.data[0].get("transcript", [])
        entry = {
            "speaker": speaker,
            "text": text,
            "at": datetime.now(timezone.utc).isoformat(),
        }
        current.append(entry)

        _client.table("calls").update({"transcript": current}).eq("id", call_id).execute()
        logger.debug(f"Appended transcript to call {call_id}: [{speaker}] {text[:50]}...")
        return True
    except Exception as e:
        logger.error(f"Failed to append transcript to call {call_id}: {e}")
        return False


def end_call(call_id: str) -> bool:
    """Mark a call as ended with a timestamp."""
    result = update_call(call_id, {"ended_at": datetime.now(timezone.utc).isoformat()})
    return result is not None


def list_calls(limit: int = 50) -> list[dict[str, Any]]:
    """List recent calls, most recent first."""
    try:
        result = _client.table("calls").select("*").order(
            "started_at", desc=True
        ).limit(limit).execute()
        return result.data
    except Exception as e:
        logger.error(f"Failed to list calls: {e}")
        return []


def get_call(call_id: str) -> dict[str, Any] | None:
    """Get a single call by ID."""
    try:
        result = _client.table("calls").select("*").eq("id", call_id).execute()
        return result.data[0] if result.data else None
    except Exception as e:
        logger.error(f"Failed to get call {call_id}: {e}")
        return None


# ---------------------------------------------------------------------------
# Leads
# ---------------------------------------------------------------------------

def upsert_lead(
    call_id: str,
    business_name: str | None = None,
    contact_name: str | None = None,
    key_learnings: str | None = None,
    followup_datetime: str | None = None,
) -> dict[str, Any] | None:
    """Upsert a lead for a given call_id. Creates if not exists, updates if it does."""
    try:
        # Check if a lead already exists for this call
        existing = _client.table("leads").select("*").eq("call_id", call_id).execute()

        data: dict[str, Any] = {"call_id": call_id}
        if business_name is not None:
            data["business_name"] = business_name
        if contact_name is not None:
            data["contact_name"] = contact_name
        if key_learnings is not None:
            data["key_learnings"] = key_learnings
        if followup_datetime is not None:
            data["followup_datetime"] = followup_datetime

        if existing.data:
            # Update existing lead
            lead_id = existing.data[0]["id"]
            data["updated_at"] = datetime.now(timezone.utc).isoformat()
            result = _client.table("leads").update(data).eq("id", lead_id).execute()
            logger.info(f"Updated lead {lead_id} for call {call_id}")
        else:
            # Insert new lead
            result = _client.table("leads").insert(data).execute()
            logger.info(f"Created lead for call {call_id}")

        return result.data[0] if result.data else None
    except Exception as e:
        logger.error(f"Failed to upsert lead for call {call_id}: {e}")
        return None


def list_leads(limit: int = 50) -> list[dict[str, Any]]:
    """List all leads, most recent first."""
    try:
        result = _client.table("leads").select(
            "*, calls(outcome, started_at)"
        ).order("created_at", desc=True).limit(limit).execute()
        return result.data
    except Exception as e:
        logger.error(f"Failed to list leads: {e}")
        return []
