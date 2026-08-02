/**
 * StatusStub — colored left-edge indicator for lead ticket outcomes.
 * Teal = booked, Gold = callback, Brick = do_not_call, Gray = not_interested/voicemail
 */

interface StatusStubProps {
  outcome: string;
}

const OUTCOME_COLORS: Record<string, string> = {
  booked: "bg-success",
  callback: "bg-warning",
  do_not_call: "bg-danger",
  not_interested: "bg-neutral-status",
  voicemail: "bg-neutral-status",
  in_progress: "bg-accent",
};

export default function StatusStub({ outcome }: StatusStubProps) {
  const colorClass = OUTCOME_COLORS[outcome] || "bg-neutral-status";

  return (
    <div
      className={`w-1 min-h-full rounded-l-sm shrink-0 ${colorClass}`}
      aria-hidden="true"
      title={outcome.replace(/_/g, " ")}
    />
  );
}
