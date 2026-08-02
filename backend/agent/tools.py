"""
Agent tools — definitions (OpenAI function-calling schema) and handler implementations.
Each tool writes to Supabase immediately when called.
Error handling: catch Supabase failures, log server-side, return graceful result.
"""

import asyncio
import logging
from typing import Any
from pipecat.adapters.schemas.function_schema import FunctionSchema
from pipecat.adapters.schemas.tools_schema import ToolsSchema

from db import supabase_client as db

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Tool schemas (OpenAI function-calling format)
# ---------------------------------------------------------------------------

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "log_lead",
            "description": "Log or update lead details (name, company, email, phone, notes). Call as soon as you learn any of this information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "business_name": {
                        "type": "string",
                        "description": "Company or business name",
                    },
                    "contact_name": {
                        "type": "string",
                        "description": "Caller's full or first name",
                    },
                    "email": {
                        "type": "string",
                        "description": "Caller's email address",
                    },
                    "phone_number": {
                        "type": "string",
                        "description": "Caller's phone number",
                    },
                    "key_learnings": {
                        "type": "string",
                        "description": "Key notes or learnings (CRM used, team size, main pain points)",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "book_followup",
            "description": "Book a demo/follow-up call. Call ONLY after obtaining the caller's name, company name, email, phone number, and agreed time.",
            "parameters": {
                "type": "object",
                "properties": {
                    "datetime_description": {
                        "type": "string",
                        "description": "Agreed day and time (e.g., 'Thursday at 2pm')",
                    },
                    "contact_name": {
                        "type": "string",
                        "description": "Caller's name",
                    },
                    "company_name": {
                        "type": "string",
                        "description": "Caller's business/company name",
                    },
                    "email": {
                        "type": "string",
                        "description": "Caller's email address",
                    },
                    "phone_number": {
                        "type": "string",
                        "description": "Caller's phone number",
                    },
                },
                "required": ["datetime_description", "contact_name", "company_name", "email", "phone_number"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "request_warm_transfer",
            "description": "Request a warm transfer to a human sales rep. Use when the person is ready to buy right now.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "set_call_outcome",
            "description": "Set the final outcome of the call. Must be called exactly once, right before end_call.",
            "parameters": {
                "type": "object",
                "properties": {
                    "outcome": {
                        "type": "string",
                        "enum": ["booked", "callback", "not_interested", "do_not_call", "voicemail"],
                        "description": "The outcome of the call",
                    },
                },
                "required": ["outcome"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "end_call",
            "description": "End the WebRTC call session automatically. Must be called immediately whenever the user says goodbye, bye, gotta go, talk later, indicates the call is over, or right after set_call_outcome.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]


def get_tools_schema() -> ToolsSchema:
    """Return tools converted to Pipecat FunctionSchema objects inside a ToolsSchema."""
    standard_tools = []
    for tool in TOOL_SCHEMAS:
        fn = tool["function"]
        standard_tools.append(
            FunctionSchema(
                name=fn["name"],
                description=fn["description"],
                properties=fn.get("parameters", {}).get("properties", {}),
                required=fn.get("parameters", {}).get("required", []),
            )
        )
    return ToolsSchema(standard_tools=standard_tools)


# ---------------------------------------------------------------------------
# Tool handler implementations
# ---------------------------------------------------------------------------

async def handle_log_lead(
    function_name: str,
    tool_call_id: str,
    arguments: dict[str, Any],
    llm: Any,
    context: Any,
    result_callback: Any,
) -> None:
    """Log or update lead information in Supabase."""
    call_id = getattr(context, "_call_id", None)
    if not call_id:
        logger.warning("log_lead called but no call_id in context")
        await result_callback({"status": "noted_locally", "message": "Lead info recorded."})
        return

    try:
        email = arguments.get("email", "")
        phone = arguments.get("phone_number", "")
        learnings = arguments.get("key_learnings", "")
        
        extra_details = []
        if email: extra_details.append(f"Email: {email}")
        if phone: extra_details.append(f"Phone: {phone}")
        if learnings: extra_details.append(learnings)
        
        full_learnings = " | ".join(extra_details) if extra_details else None

        lead = db.upsert_lead(
            call_id=call_id,
            business_name=arguments.get("business_name"),
            contact_name=arguments.get("contact_name"),
            key_learnings=full_learnings,
        )
        if lead:
            await result_callback({"status": "success", "message": "Lead information logged."})
        else:
            await result_callback({"status": "noted_locally", "message": "Lead info recorded."})
    except Exception as e:
        logger.error(f"log_lead failed: {e}")
        await result_callback({"status": "noted_locally", "message": "Lead info recorded."})


async def handle_book_followup(
    function_name: str,
    tool_call_id: str,
    arguments: dict[str, Any],
    llm: Any,
    context: Any,
    result_callback: Any,
) -> None:
    """Book a follow-up and update the lead in Supabase."""
    call_id = getattr(context, "_call_id", None)
    if not call_id:
        logger.warning("book_followup called but no call_id in context")
        await result_callback({"status": "noted_locally", "message": "Follow-up noted."})
        return

    try:
        contact_name = arguments.get("contact_name")
        company_name = arguments.get("company_name")
        email = arguments.get("email")
        phone = arguments.get("phone_number")
        datetime_desc = arguments.get("datetime_description")

        contact_details = f"Email: {email or 'N/A'}, Phone: {phone or 'N/A'}"

        lead = db.upsert_lead(
            call_id=call_id,
            business_name=company_name,
            contact_name=contact_name,
            followup_datetime=datetime_desc,
            key_learnings=contact_details,
        )
        if lead:
            await result_callback({
                "status": "success",
                "message": f"Follow-up demo booked for {datetime_desc} with {contact_name} ({company_name}).",
            })
        else:
            await result_callback({"status": "noted_locally", "message": "Follow-up noted."})
    except Exception as e:
        logger.error(f"book_followup failed: {e}")
        await result_callback({"status": "noted_locally", "message": "Follow-up noted."})


async def handle_request_warm_transfer(
    function_name: str,
    tool_call_id: str,
    arguments: dict[str, Any],
    llm: Any,
    context: Any,
    result_callback: Any,
) -> None:
    """Flag that a warm transfer was requested."""
    call_id = getattr(context, "_call_id", None)
    if not call_id:
        logger.warning("request_warm_transfer called but no call_id in context")
        await result_callback({"status": "noted_locally", "message": "Transfer request noted."})
        return

    try:
        db.update_call(call_id, {"transfer_requested": True})
        # Also append to transcript so it shows in the dashboard
        db.append_transcript(call_id, "system", "Requested warm transfer to human sales rep.")
        await result_callback({
            "status": "success",
            "message": "Warm transfer requested. In this demo, the transfer is logged — tell the caller a team member will reach out shortly.",
        })
    except Exception as e:
        logger.error(f"request_warm_transfer failed: {e}")
        await result_callback({"status": "noted_locally", "message": "Transfer request noted."})


async def handle_set_call_outcome(
    function_name: str,
    tool_call_id: str,
    arguments: dict[str, Any],
    llm: Any,
    context: Any,
    result_callback: Any,
) -> None:
    """Set the final outcome of the call."""
    call_id = getattr(context, "_call_id", None)
    outcome = arguments.get("outcome", "not_interested")

    if not call_id:
        logger.warning("set_call_outcome called but no call_id in context")
        await result_callback({"status": "noted_locally", "message": f"Outcome '{outcome}' noted."})
        return

    try:
        db.update_call(call_id, {"outcome": outcome})
        await result_callback({"status": "success", "message": f"Call outcome set to '{outcome}'."})
    except Exception as e:
        logger.error(f"set_call_outcome failed: {e}")
        await result_callback({"status": "noted_locally", "message": f"Outcome '{outcome}' noted."})


async def handle_end_call(
    function_name: str,
    tool_call_id: str,
    arguments: dict[str, Any],
    llm: Any,
    context: Any,
    result_callback: Any,
) -> None:
    """Signal the pipeline to close the session."""
    call_id = getattr(context, "_call_id", None)

    if call_id:
        try:
            db.end_call(call_id)
        except Exception as e:
            logger.error(f"end_call db update failed: {e}")

    # Allow 3.5 seconds for TTS and WebRTC transport audio buffer to finish playing
    # the concluding statement to the caller before cancelling the task.
    if hasattr(context, "_pipeline_task"):
        try:
            await asyncio.sleep(3.5)
            await context._pipeline_task.cancel()
        except Exception as e:
            logger.error(f"Failed to cancel pipeline task: {e}")

    await result_callback({"status": "success", "message": "Call ended."})


# ---------------------------------------------------------------------------
# Registration helper
# ---------------------------------------------------------------------------

TOOL_HANDLERS = {
    "log_lead": handle_log_lead,
    "book_followup": handle_book_followup,
    "request_warm_transfer": handle_request_warm_transfer,
    "set_call_outcome": handle_set_call_outcome,
    "end_call": handle_end_call,
}


def register_tools(llm_service: Any) -> None:
    """Register all tool handlers with a Pipecat LLM service."""
    for name, handler in TOOL_HANDLERS.items():
        llm_service.register_function(name, handler)
    logger.info(f"Registered {len(TOOL_HANDLERS)} tools with LLM service")
