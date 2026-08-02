"use client";

import { useState, useEffect, useCallback } from "react";
import CallTicket from "@/components/CallTicket";
import EmptyState from "@/components/EmptyState";
import {
  fetchCalls,
  subscribeToCalls,
  Call,
} from "@/lib/supabaseClient";

/**
 * Calls page — ticket-style table of all calls.
 * Subscribes to Supabase real-time for live updates.
 */
export default function CallsPage() {
  const [calls, setCalls] = useState<Call[]>([]);
  const [loading, setLoading] = useState(true);
  const [newCallIds, setNewCallIds] = useState<Set<string>>(new Set());

  // Initial fetch
  useEffect(() => {
    fetchCalls().then((data) => {
      setCalls(data);
      setLoading(false);
    });
  }, []);

  // Real-time subscription
  useEffect(() => {
    const channel = subscribeToCalls(
      // On update (Supabase Realtime for calls is configured for UPDATE only for transcripts and outcome)
      // Actually we also need to handle INSERT if we want new calls to appear live without refresh.
      // But for now, we'll listen to updates and insert if it's new.
      (updatedCall) => {
        setCalls((prev) => {
          const exists = prev.some((c) => c.id === updatedCall.id);
          if (!exists) {
             // New call!
             setNewCallIds((prevSet) => new Set(prevSet).add(updatedCall.id));
             setTimeout(() => {
               setNewCallIds((prevSet) => {
                 const next = new Set(prevSet);
                 next.delete(updatedCall.id);
                 return next;
               });
             }, 300);
             return [updatedCall, ...prev];
          }
          return prev.map((c) => (c.id === updatedCall.id ? updatedCall : c));
        });
      }
    );

    return () => {
      channel.unsubscribe();
    };
  }, []);

  const handleRefresh = useCallback(async () => {
    setLoading(true);
    const data = await fetchCalls();
    setCalls(data);
    setLoading(false);
  }, []);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="eyebrow text-ink font-bold">CALLS</h2>
        <button
          onClick={handleRefresh}
          className="eyebrow text-accent hover:text-accent-hover transition-colors cursor-pointer"
          aria-label="Refresh calls"
        >
          ↻ REFRESH
        </button>
      </div>

      {loading ? (
        <div className="text-center py-16">
          <span className="font-mono text-sm text-ink-muted tracking-wide">
            LOADING...
          </span>
        </div>
      ) : calls.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="space-y-3" role="list" aria-label="Call tickets">
          {calls.map((call) => (
            <div
              key={call.id}
              role="listitem"
              className={newCallIds.has(call.id) ? "lead-ticket-enter" : ""}
            >
              <CallTicket call={call} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
