/**
 * Supabase client — shared instance for the frontend.
 * Used for real-time subscriptions on calls and leads tables.
 */

import { createClient, SupabaseClient, RealtimeChannel } from "@supabase/supabase-js";

const SUPABASE_URL = process.env.NEXT_PUBLIC_SUPABASE_URL || "";
const SUPABASE_ANON_KEY = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || "";

let client: SupabaseClient | null = null;

export function getSupabaseClient(): SupabaseClient {
  if (!client) {
    if (!SUPABASE_URL || !SUPABASE_ANON_KEY) {
      console.warn("Supabase credentials not configured. Real-time features will be disabled.");
    }
    client = createClient(SUPABASE_URL, SUPABASE_ANON_KEY);
  }
  return client;
}

export interface Lead {
  id: string;
  call_id: string;
  business_name: string | null;
  contact_name: string | null;
  key_learnings: string | null;
  followup_datetime: string | null;
  created_at: string;
  updated_at: string;
  calls?: {
    outcome: string;
    started_at: string;
  };
}

export interface Call {
  id: string;
  started_at: string;
  ended_at: string | null;
  outcome: string;
  transfer_requested: boolean;
  transcript: Array<{
    speaker: string;
    text: string;
    at: string;
  }>;
  notes: string | null;
}

/**
 * Subscribe to real-time changes on the leads table.
 */
export function subscribeToLeads(
  onInsert: (lead: Lead) => void,
  onUpdate: (lead: Lead) => void,
): RealtimeChannel {
  const supabase = getSupabaseClient();
  const channel = supabase
    .channel("leads-realtime")
    .on(
      "postgres_changes",
      { event: "INSERT", schema: "public", table: "leads" },
      (payload) => onInsert(payload.new as Lead),
    )
    .on(
      "postgres_changes",
      { event: "UPDATE", schema: "public", table: "leads" },
      (payload) => onUpdate(payload.new as Lead),
    )
    .subscribe();

  return channel;
}

/**
 * Subscribe to real-time changes on the calls table (for transcript updates).
 */
export function subscribeToCalls(
  onUpdate: (call: Call) => void,
): RealtimeChannel {
  const supabase = getSupabaseClient();
  const channel = supabase
    .channel("calls-realtime")
    .on(
      "postgres_changes",
      { event: "UPDATE", schema: "public", table: "calls" },
      (payload) => onUpdate(payload.new as Call),
    )
    .subscribe();

  return channel;
}

/**
 * Fetch all leads (initial load, before real-time kicks in).
 */
export async function fetchLeads(): Promise<Lead[]> {
  const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8765";
  try {
    const res = await fetch(`${API_URL}/leads`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.leads || [];
  } catch {
    console.warn("Failed to fetch leads from API");
    return [];
  }
}

/**
 * Fetch all calls.
 */
export async function fetchCalls(): Promise<Call[]> {
  const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8765";
  try {
    const res = await fetch(`${API_URL}/calls`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.calls || [];
  } catch {
    console.warn("Failed to fetch calls from API");
    return [];
  }
}

/**
 * Fetch a single call's transcript for live viewing.
 */
export async function fetchCallTranscript(
  callId: string,
): Promise<Call | null> {
  const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8765";
  try {
    const res = await fetch(`${API_URL}/calls/${callId}`);
    if (!res.ok) return null;
    return await res.json();
  } catch {
    console.warn("Failed to fetch call transcript");
    return null;
  }
}
