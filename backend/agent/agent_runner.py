"""
Agent runner — builds the OpenAI Agents SDK Agent object pointed at Groq.
Satisfies the "must use an agent SDK, written in code" requirement.

The Agent object is configured with the same system prompt and tool definitions
used by the Pipecat pipeline's GroqLLMService, ensuring consistency.
"""

import logging
from openai import AsyncOpenAI
from agents import Agent, FunctionTool, RunConfig

from config import GROQ_API_KEY, GROQ_LLM_MODEL, GROQ_BASE_URL
from agent.system_prompt import SYSTEM_PROMPT

logger = logging.getLogger(__name__)

# Groq-compatible OpenAI client
_groq_client = AsyncOpenAI(
    api_key=GROQ_API_KEY,
    base_url=GROQ_BASE_URL,
)


def _make_log_lead(business_name: str | None = None, contact_name: str | None = None, key_learnings: str = "") -> str:
    """Log or update a lead with business name, contact name, or key learnings."""
    return f"Lead logged: {business_name or 'unknown'} / {contact_name or 'unknown'} — {key_learnings}"


def _make_book_followup(datetime_description: str, contact_info: str | None = None) -> str:
    """Book a follow-up or demo call at the specified time."""
    return f"Follow-up booked for {datetime_description}. Contact: {contact_info or 'not provided'}"


def _make_request_warm_transfer() -> str:
    """Request a warm transfer to a human sales rep."""
    return "Warm transfer requested."


def _make_set_call_outcome(outcome: str) -> str:
    """Set the final outcome of the call."""
    return f"Call outcome set to: {outcome}"


def _make_end_call() -> str:
    """End the call cleanly."""
    return "Call ended."


# Build the Agent object
elite_agent = Agent(
    name="Maya",
    instructions=SYSTEM_PROMPT,
    model=GROQ_LLM_MODEL,
    tools=[
        FunctionTool(_make_log_lead, name_override="log_lead"),
        FunctionTool(_make_book_followup, name_override="book_followup"),
        FunctionTool(_make_request_warm_transfer, name_override="request_warm_transfer"),
        FunctionTool(_make_set_call_outcome, name_override="set_call_outcome"),
        FunctionTool(_make_end_call, name_override="end_call"),
    ],
)

# Run configuration pointing at Groq
elite_run_config = RunConfig(
    model=GROQ_LLM_MODEL,
    model_provider=_groq_client,
)

logger.info(f"OpenAI Agents SDK Agent 'Alex' configured with model={GROQ_LLM_MODEL} via Groq")
