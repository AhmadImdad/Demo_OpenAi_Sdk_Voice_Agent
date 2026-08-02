/**
 * EmptyState — shown when no leads exist yet.
 * Plain, direct copy. No decorative illustration.
 */

export default function EmptyState() {
  return (
    <div className="text-center py-16 px-6">
      <p className="font-mono text-sm text-ink-muted tracking-wide uppercase mb-2">
        NO LEADS
      </p>
      <p className="text-ink-muted text-sm max-w-sm mx-auto leading-relaxed">
        No calls dispatched yet. Start one from the Dispatch page.
      </p>
    </div>
  );
}
