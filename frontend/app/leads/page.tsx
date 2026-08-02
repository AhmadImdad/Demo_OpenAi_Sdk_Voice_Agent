"use client";

import { useState, useEffect, useCallback } from "react";
import LeadTicket from "@/components/LeadTicket";
import EmptyState from "@/components/EmptyState";
import {
  fetchLeads,
  subscribeToLeads,
  Lead,
} from "@/lib/supabaseClient";

/**
 * Leads page — ticket-style table of all leads.
 * Subscribes to Supabase real-time for live updates.
 */
export default function LeadsPage() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [loading, setLoading] = useState(true);
  const [newLeadIds, setNewLeadIds] = useState<Set<string>>(new Set());

  // Initial fetch
  useEffect(() => {
    fetchLeads().then((data) => {
      setLeads(data);
      setLoading(false);
    });
  }, []);

  // Real-time subscription
  useEffect(() => {
    const channel = subscribeToLeads(
      // On insert
      (newLead) => {
        setLeads((prev) => {
          // Avoid duplicates
          if (prev.some((l) => l.id === newLead.id)) return prev;
          return [newLead, ...prev];
        });
        // Mark as new for animation
        setNewLeadIds((prev) => new Set(prev).add(newLead.id));
        // Remove animation class after it plays
        setTimeout(() => {
          setNewLeadIds((prev) => {
            const next = new Set(prev);
            next.delete(newLead.id);
            return next;
          });
        }, 300);
      },
      // On update
      (updatedLead) => {
        setLeads((prev) =>
          prev.map((l) => (l.id === updatedLead.id ? updatedLead : l)),
        );
      },
    );

    return () => {
      channel.unsubscribe();
    };
  }, []);

  const handleRefresh = useCallback(async () => {
    setLoading(true);
    const data = await fetchLeads();
    setLeads(data);
    setLoading(false);
  }, []);

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="eyebrow text-ink font-bold">LEADS</h2>
        <button
          onClick={handleRefresh}
          className="eyebrow text-accent hover:text-accent-hover transition-colors cursor-pointer"
          aria-label="Refresh leads"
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
      ) : leads.length === 0 ? (
        <EmptyState />
      ) : (
        <div className="space-y-3" role="list" aria-label="Lead tickets">
          {leads.map((lead) => (
            <div
              key={lead.id}
              role="listitem"
              className={newLeadIds.has(lead.id) ? "lead-ticket-enter" : ""}
            >
              <LeadTicket lead={lead} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
