# Backend — How to Run

## Prerequisites
- Python 3.11+
- API keys for Groq, Deepgram, and Supabase (all free tier)

## Setup

1. Copy `.env.example` to `.env` and fill in your API keys
2. Run the database schema in Supabase SQL Editor (`db/schema.sql`)
3. Enable real-time replication on `calls` and `leads` tables in Supabase Dashboard

## Install & Run

```bash
pip install -r requirements.txt
python main.py
```

The backend starts on `http://localhost:8765`.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /session/start | Start a voice session (WebRTC offer/answer) |
| POST | /session/end/{call_id} | End an active session |
| GET | /calls | List recent calls |
| GET | /calls/{call_id} | Get a single call with transcript |
| GET | /leads | List all leads |
| GET | /health | Health check |
