import { useState } from "react";
import StatusStub from "./StatusStub";
import type { Call } from "@/lib/supabaseClient";

interface CallTicketProps {
  call: Call;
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

export default function CallTicket({ call }: CallTicketProps) {
  const [expanded, setExpanded] = useState(false);
  const outcome = call.outcome || "in_progress";
  const pillClass = OUTCOME_PILL_COLORS[outcome] || OUTCOME_PILL_COLORS.in_progress;

  return (
    <div className="lead-ticket flex flex-col group">
      <div className="flex relative">
        <StatusStub outcome={outcome} />
        
        <div 
          className="flex-1 min-w-0 p-4 flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4 cursor-pointer"
          onClick={() => setExpanded(!expanded)}
        >
          {/* Main call info */}
          <div className="shrink-0 min-w-0">
            <div className="font-mono font-bold text-ink truncate">
              Call {call.id.split('-')[0]}
            </div>
          </div>

          <div className="flex-1 min-w-0">
             <span className="text-sm text-ink-muted">
               {call.transcript?.length || 0} messages
             </span>
          </div>

          {/* Right side: outcome pill + timestamp */}
          <div className="flex items-center gap-3 shrink-0 sm:ml-auto">
            <span
              className={`inline-flex items-center px-2 py-0.5 rounded-sm text-xs font-mono font-medium tracking-wide uppercase border ${pillClass}`}
            >
              {outcome.replace(/_/g, " ")}
            </span>
            <span className="font-mono text-xs text-ink-muted whitespace-nowrap">
              {formatTimestamp(call.started_at)}
            </span>
            <span className="text-ink-muted text-xs ml-2">
              {expanded ? "▼" : "▶"}
            </span>
          </div>
        </div>
      </div>

      {expanded && call.transcript && call.transcript.length > 0 && (
        <div className="p-4 border-t border-line bg-paper-subtle">
           <h4 className="eyebrow text-ink font-bold mb-3">Transcript</h4>
           <div className="space-y-3 max-h-64 overflow-y-auto pr-2">
             {call.transcript.map((msg, i) => (
               <div key={i} className={`flex ${msg.speaker === "agent" ? "justify-start" : "justify-end"}`}>
                 <div className={`max-w-[80%] rounded-md p-3 text-sm ${msg.speaker === "agent" ? "bg-accent/10 border border-accent/20 text-ink" : "bg-paper border border-line text-ink"}`}>
                   <span className="block text-[10px] uppercase font-mono text-ink-muted mb-1">{msg.speaker}</span>
                   {msg.text}
                 </div>
               </div>
             ))}
           </div>
        </div>
      )}
    </div>
  );
}
