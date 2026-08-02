# 🎙️ Elite AI — Real-Time Outbound Voice Sales Agent

An enterprise-grade, real-time AI sales voice agent designed to act as an SDR ("Maya") for home service businesses. Built for ultra-low latency (<500ms TTFB), natural conversational flow, streaming function calls, and live dashboard tracking.

Powered by **Pipecat**, **SmallWebRTC**, **Groq LPU / Google Gemini LLM**, **Deepgram STT/TTS**, **FastAPI**, **Next.js**, and **Supabase**.

---

## 🌟 Key Features

* **Sub-500ms End-to-End Latency**: Optimized turn-taking using Deepgram Nova-3 real-time streaming STT, Groq LPU inference (`llama-3.1-8b-instant`), and token-streamed Deepgram Aura-2 TTS.
* **Human-like Conversational SDR ("Maya")**: Natural tone matching, dynamic turn length, natural filler word usage ("um", "you know", "like"), and instant interruption handling.
* **Non-Blocking Real-Time Lead Logging**: Async function calling writes leads, contact details, and follow-up calendar bookings to Supabase in the background without causing speech delays or pauses.
* **Function Tag Sanitization**: Includes custom Pipecat frame processors (`FunctionTagFilter`) to ensure tool syntax and JSON payloads never leak into spoken audio or user-facing transcripts.
* **Interactive Frontend & Dashboard**: Real-time WebRTC audio connection, live call state monitoring, and auto-updating Supabase lead tracking dashboard built with Next.js.
* **VAD & Ambient Noise Suppression**: Tuned Silero VAD parameters to ignore background HVAC/fan hum while instantly triggering turn-taking when the user finishes speaking.

---

## 🏗️ Architecture & Pipeline Flow

```
[ User Microphone ] 
        │ (WebRTC Audio Stream)
        ▼
[ SmallWebRTCTransport (FastAPI Server) ]
        │
        ▼
[ Silero VAD Analyzer (Voice Activity Detection) ]
        │
        ▼
[ Deepgram Nova-3 Streaming STT ]
        │ (Real-Time Speech Transcript)
        ▼
[ OpenAILLMContext / Groq LLM Service (llama-3.1-8b-instant) ]
        │ ├── Real-Time Speech Tokens -> FunctionTagFilter
        │ └── Native Function Calls -> Async Supabase DB Writes
        ▼
[ Deepgram Aura-2 WebSocket TTS (Token Aggregation) ]
        │ (24kHz Audio Buffer)
        ▼
[ WebRTC Audio Output -> User Browser Speaker ]
```

---

## 📁 Repository Structure

```
├── backend/
│   ├── agent/
│   │   ├── system_prompt.py    # SDR System Prompt & Conversation Rules
│   │   └── tools.py            # Function Calling Schemas & Handlers
│   ├── db/
│   │   ├── schema.sql          # Supabase SQL Schema (Calls & Leads)
│   │   └── supabase_client.py  # Async Supabase Client & DB Handlers
│   ├── pipeline/
│   │   └── voice_pipeline.py   # Pipecat Voice Pipeline Setup & VAD Config
│   ├── routes/
│   │   ├── calls.py            # Call History Endpoints
│   │   ├── leads.py            # Lead Tracking Endpoints
│   │   └── session.py          # WebRTC Signaling Endpoint (/session/start)
│   ├── assets/                 # Background Audio Assets (Office Noise)
│   ├── config.py               # Environment Configuration Loader
│   ├── main.py                 # FastAPI Application Entrypoint
│   ├── .env.example            # Backend Environment Variables Template
│   └── requirements.txt        # Python Dependencies
├── frontend/
│   ├── app/                    # Next.js App Router (Dashboard & WebRTC Client)
│   ├── components/             # UI Components (Lead Table, Call Card)
│   ├── lib/
│   │   ├── webrtcClient.ts     # WebRTC Transport Client
│   │   └── supabase.ts         # Supabase Client Setup
│   ├── .env.example            # Frontend Environment Variables Template
│   └── package.json            # Node.js Dependencies
├── .gitignore                  # Root Git Ignore (Protects .env and Secrets)
└── README.md                   # Project Documentation
```

---

## ⚙️ Environment Configuration

> ⚠️ **SECURITY WARNING**: Never commit `.env` or `.env.local` files containing actual API keys to Git. Keep template keys in `.env.example`.

### 1. Backend Configuration (`backend/.env`)

Copy `backend/.env.example` to `backend/.env`:
```bash
cp backend/.env.example backend/.env
```

Fill in the required credentials:
```env
# Groq — sign up at console.groq.com
GROQ_API_KEY=gsk_your_groq_api_key
GROQ_STT_MODEL=whisper-large-v3-turbo
GROQ_LLM_MODEL=llama-3.1-8b-instant

# Deepgram — sign up at deepgram.com
DEEPGRAM_API_KEY=your_deepgram_api_key
DEEPGRAM_TTS_VOICE=aura-2-luna-en

# Supabase — create a free project at supabase.com
SUPABASE_URL=https://your-supabase-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your_supabase_service_role_key

# Server
HOST=0.0.0.0
PORT=8765
```

### 2. Frontend Configuration (`frontend/.env.local`)

Copy `frontend/.env.example` to `frontend/.env.local`:
```bash
cp frontend/.env.example frontend/.env.local
```

Fill in your frontend keys:
```env
NEXT_PUBLIC_SUPABASE_URL=https://your-supabase-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your_supabase_anon_key
NEXT_PUBLIC_API_URL=http://localhost:8765
```

---

## 🗄️ Database Setup (Supabase)

1. Open your **Supabase Dashboard** -> **SQL Editor**.
2. Run the contents of [`backend/db/schema.sql`](file:///Volumes/Ahmad/Demo_Ai/elite-ai-agent/backend/db/schema.sql) to create the `calls` and `leads` tables:

```sql
create table if not exists calls (
  id uuid primary key default gen_random_uuid(),
  started_at timestamptz default now(),
  ended_at timestamptz,
  outcome text check (outcome in ('booked','callback','not_interested','do_not_call','voicemail','in_progress')) default 'in_progress',
  transfer_requested boolean default false,
  transcript jsonb default '[]'::jsonb,
  notes text
);

create table if not exists leads (
  id uuid primary key default gen_random_uuid(),
  call_id uuid references calls(id) not null,
  business_name text,
  contact_name text,
  key_learnings text,
  followup_datetime text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Enable real-time replication in Database -> Replication for 'calls' and 'leads'
```

---

## 🚀 Quick Start Guide

### Prerequisites

* Python 3.11+
* Node.js 18+ & npm
* Supabase Account
* Groq API Key
* Deepgram API Key

---

### Step 1: Start the Backend Server

```bash
cd backend

# Create & activate a virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Launch FastAPI server
python main.py
```
The server will start on `http://localhost:8765`.

---

### Step 2: Start the Frontend Application

In a new terminal window:

```bash
cd frontend

# Install Node dependencies
npm install

# Start Next.js development server
npm run dev
```
The app will be accessible at `http://localhost:3000`.

---

## 🧪 Testing the Agent

1. Open `http://localhost:3000` in your web browser.
2. Click **Start Call** to initialize the WebRTC session.
3. Allow microphone permissions when prompted.
4. Speak naturally with **Maya**. Try asking about:
   * Company pricing and trial ("How much does it cost?")
   * Booking a demo ("I'd like to schedule a call for Wednesday at 2pm")
5. Monitor real-time lead capture and transcript logging on the dashboard!

---

## 🔒 Security & Git Practices

* Sensitive credentials (`.env`, `.env.local`) are excluded via `.gitignore`.
* Never push production keys to public GitHub repositories.
* Use `.env.example` templates for onboarding collaborators safely.

---

## 📜 License

MIT License. Designed for high-performance AI voice agent production environments.
