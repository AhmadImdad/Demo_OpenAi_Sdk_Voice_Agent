/**
 * LeadTicket — horizontal card styled as a dispatch ticket.
 * Left edge: colored StatusStub indicating outcome.
 * Contents: business/contact name, key learning, outcome pill, timestamp.
 */

import StatusStub from "./StatusStub";
import type { Lead } from "@/lib/supabaseClient";

interface LeadTicketProps {
  lead: Lead;
}

const OUTCOME_PILL_COLORS: Record<string, string> = {
  booked: "bg-success/15 text-success border-success/30",
  callback: "bg-warning/15 text-warning border-warning/30",
  do_not_call: "bg-danger/15 text-danger border-danger/30",
  not_interested: "bg-neutral-status/15 text-neutral-status border-neutral-status/30",
  voicemail: "bg-neutral-status/15 text-neutral-status border-neutral-status/30",
  in_progress: "bg-accent/15 text-accent border-accent/30",
};

function formatTimestamp(iso: string): string {
  try {
    const d = new Date(iso);
    return d.toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
    }) +
      " " +
      d.toLocaleTimeString("en-US", {
        hour: "numeric",
        minute: "2-digit",
        hour12: true,
      });
  } catch {
    return iso;
  }
}

export default function LeadTicket({ lead }: LeadTicketProps) {
  const outcome = lead.calls?.outcome || "in_progress";
  const pillClass = OUTCOME_PILL_COLORS[outcome] || OUTCOME_PILL_COLORS.in_progress;

  return (
    <div className="lead-ticket group">
      <StatusStub outcome={outcome} />

      <div className="flex-1 min-w-0 p-4 flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4">
        {/* Name block */}
        <div className="shrink-0 min-w-0">
          <div className="font-mono font-bold text-ink truncate">
            {lead.business_name || lead.contact_name || "Unknown"}
          </div>
          {lead.business_name && lead.contact_name && (
            <div className="font-mono text-xs text-ink-muted truncate">
              {lead.contact_name}
            </div>
          )}
        </div>

        {/* Key learnings */}
        {lead.key_learnings && (
          <div className="flex-1 min-w-0">
            <p className="text-sm text-ink truncate leading-relaxed">
              {lead.key_learnings}
            </p>
          </div>
        )}

        {/* Right side: outcome pill + timestamp */}
        <div className="flex items-center gap-3 shrink-0 sm:ml-auto">
          <span
            className={`inline-flex items-center px-2 py-0.5 rounded-sm text-xs font-mono font-medium tracking-wide uppercase border ${pillClass}`}
          >
            {outcome.replace(/_/g, " ")}
          </span>
          <span className="font-mono text-xs text-ink-muted whitespace-nowrap">
            {formatTimestamp(lead.created_at)}
          </span>
        </div>
      </div>

      {/* Follow-up indicator */}
      {lead.followup_datetime && (
        <div className="px-4 pb-3 sm:pb-0 sm:pr-4 sm:pl-0 sm:py-4 shrink-0">
          <span className="font-mono text-xs text-success">
            📅 {lead.followup_datetime}
          </span>
        </div>
      )}
    </div>
  );
}
