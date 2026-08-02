"""
Voice pipeline — builds the Pipecat pipeline:
  SmallWebRTCTransport → Groq STT → Groq LLM (with tools) → Deepgram TTS → WebRTC out

Optimised for Vapi-level latency and natural voice quality:
  - Token-level text aggregation (no sentence buffering)
  - Capped LLM output tokens for snappy responses
  - Natural Deepgram Aura-2 voice
  - Office background noise via SoundfileMixer
  - Tuned VAD to ignore ambient noise
"""

import logging
import os
from typing import Any

from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.openai_llm_context import OpenAILLMContext
from pipecat.services.deepgram.tts import DeepgramTTSService
from pipecat.services.groq.llm import GroqLLMService
from pipecat.services.groq.stt import GroqSTTService
from pipecat.transports.smallwebrtc.transport import SmallWebRTCTransport
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.audio.mixers.soundfile_mixer import SoundfileMixer
from pipecat.transports.base_transport import TransportParams
from pipecat.processors.transcript_processor import TranscriptProcessor
from pipecat.services.tts_service import TextAggregationMode

from config import (
    GROQ_API_KEY,
    GROQ_STT_MODEL,
    GROQ_LLM_MODEL,
    DEEPGRAM_API_KEY,
    DEEPGRAM_TTS_VOICE,
)
from agent.system_prompt import SYSTEM_PROMPT
from agent.tools import TOOL_SCHEMAS, register_tools
from db import supabase_client as db

logger = logging.getLogger(__name__)

# Resolve the office noise path relative to THIS file so it works
# regardless of which directory the server is started from.
_ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")
_OFFICE_NOISE_PATH = os.path.join(_ASSETS_DIR, "office_noise.wav")


async def create_pipeline(
    webrtc_connection: Any,
    call_id: str,
) -> PipelineTask:
    """
    Build and return a PipelineTask for a single voice session.
    Optimised for sub-500ms end-to-end latency.
    """

    # --- Build audio mixer if office noise file exists ---
    mixer = None
    if os.path.exists(_OFFICE_NOISE_PATH):
        try:
            mixer = SoundfileMixer(
                sound_files={"office": _OFFICE_NOISE_PATH},
                default_sound="office",
                volume=0.15,
                loop=True,
            )
        except Exception as e:
            logger.warning(f"Could not create SoundfileMixer: {e}")

    # --- Transport (WebRTC) ---
    transport = SmallWebRTCTransport(
        webrtc_connection=webrtc_connection,
        params=TransportParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            vad_enabled=True,
            vad_analyzer=SileroVADAnalyzer(
                params=VADParams(
                    confidence=0.8,       # high → ignores background noise
                    start_secs=0.15,      # quick to detect speech start
                    stop_secs=0.5,        # 500ms silence = user is done
                    min_volume=0.6,       # ignore quiet ambient sounds
                )
            ),
            vad_audio_passthrough=True,
            audio_out_mixer=mixer,
        ),
    )

    # --- STT (Groq Whisper — streaming) ---
    stt = GroqSTTService(
        api_key=GROQ_API_KEY,
        settings=GroqSTTService.Settings(
            model=GROQ_STT_MODEL,
        ),
    )

    # --- LLM (Groq, OpenAI-compatible) ---
    # Cap max_completion_tokens to force short, punchy responses
    # and reduce token burn + latency. Temperature 1.0 for natural variation.
    llm = GroqLLMService(
        api_key=GROQ_API_KEY,
        settings=GroqLLMService.Settings(
            model=GROQ_LLM_MODEL,
            temperature=1.0,
            max_completion_tokens=200,
        ),
    )

    # Register tool handlers
    register_tools(llm)

    # --- TTS (Deepgram Aura-2 WebSocket) ---
    # Key optimisation: text_aggregation_mode=TOKEN streams each LLM token
    # directly to TTS instead of buffering whole sentences.
    # This eliminates the "4-5 word buffer" stutter.
    tts = DeepgramTTSService(
        api_key=DEEPGRAM_API_KEY,
        voice=DEEPGRAM_TTS_VOICE,
        text_aggregation_mode=TextAggregationMode.TOKEN,
    )

    # --- LLM Context (system prompt + tools) ---
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT,
        },
    ]

    context = OpenAILLMContext(messages=messages, tools=TOOL_SCHEMAS)
    # Attach call_id to context so tool handlers can access it
    context._call_id = call_id

    context_aggregator = llm.create_context_aggregator(context)

    # --- Transcript Processor ---
    transcript = TranscriptProcessor()

    @transcript.event_handler("on_transcript_update")
    async def on_transcript_update(processor, frame):
        """Log speech to Supabase transcript in real time."""
        for message in frame.messages:
            role = "caller" if message.role == "user" else "agent"
            if hasattr(message, "content") and message.content.strip():
                try:
                    db.append_transcript(call_id, role, message.content.strip())
                except Exception as e:
                    logger.error(f"Transcript write failed: {e}")

    # --- Pipeline ---
    pipeline = Pipeline(
        [
            transport.input(),
            stt,
            transcript.user(),
            context_aggregator.user(),
            llm,
            tts,
            transport.output(),
            transcript.assistant(),
            context_aggregator.assistant(),
        ]
    )

    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            allow_interruptions=True,
            enable_metrics=True,
        ),
    )

    # Attach task to context so end_call tool can cancel it
    context._pipeline_task = task

    # Register event handlers to start/stop the call
    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        """When the user connects, have the agent start speaking."""
        logger.info(f"Participant joined call {call_id}")
        await task.queue_frames([context_aggregator.user().get_context_frame()])

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        """When the user disconnects, end the pipeline."""
        logger.info(f"Participant left call {call_id}")
        await task.cancel()

    logger.info(f"Pipeline created for call {call_id}")
    return task
