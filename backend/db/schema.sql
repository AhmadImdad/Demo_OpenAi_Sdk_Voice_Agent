-- Elite AI Voice Agent — Database Schema
-- Run this in the Supabase SQL Editor (Dashboard → SQL Editor → New query)
-- After running, enable real-time replication on both tables:
--   Dashboard → Database → Replication → Enable for 'calls' and 'leads'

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

-- Indexes for common queries
create index if not exists idx_calls_started_at on calls(started_at desc);
create index if not exists idx_leads_call_id on leads(call_id);
create index if not exists idx_leads_created_at on leads(created_at desc);
