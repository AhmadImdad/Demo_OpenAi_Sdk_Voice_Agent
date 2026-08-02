# Elite AI Voice Agent

An AI voice agent that runs natural outbound sales conversations in-browser, powered by Pipecat, Groq, and Deepgram.

## Architecture

```
Browser (Next.js Dashboard)
  ↔ WebRTC ↔
FastAPI Backend (Pipecat Pipeline)
  → Groq STT (Whisper) → Groq LLM (Llama 3.3 70B) → Deepgram TTS (Aura 2)
  → Supabase (calls, leads, transcripts)
```

## Quick Start

### 1. Backend

```bash
cd backend
cp .env.example .env
# Fill in your API keys in .env
pip install -r requirements.txt
python main.py
```

### 2. Frontend

```bash
cd frontend
cp .env.local.example .env.local
# Fill in your Supabase keys in .env.local
npm install
npm run dev
```

### 3. Use

1. Open http://localhost:3000
2. Click "Start Call"
3. Grant mic permission
4. Talk to Alex — the AI sales agent

## Required API Keys (all free tier, no credit card)

- **Groq** — [console.groq.com](https://console.groq.com) — STT + LLM
- **Deepgram** — [deepgram.com](https://deepgram.com) — TTS ($200 free credit)
- **Supabase** — [supabase.com](https://supabase.com) — Database + Realtime

## Tech Stack

| Layer | Tool |
|---|---|
| Voice orchestration | Pipecat (SmallWebRTCTransport) |
| Speech-to-text | Groq (Whisper large-v3-turbo) |
| LLM | Groq (Llama 3.3 70B) |
| Agent framework | OpenAI Agents SDK → Groq |
| Text-to-speech | Deepgram Aura 2 |
| Backend | Python 3.11+, FastAPI |
| Database | Supabase (Postgres) |
| Frontend | Next.js 14+, TypeScript, Tailwind CSS |
