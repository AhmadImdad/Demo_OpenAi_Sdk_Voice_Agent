"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import {
  startSession,
  endSession,
  SessionInfo,
  TranscriptEntry,
} from "@/lib/webrtcClient";
import { subscribeToCalls, Call } from "@/lib/supabaseClient";

type CallState = "idle" | "connecting" | "active" | "ended" | "error";

export default function CallPanel() {
  const [callState, setCallState] = useState<CallState>("idle");
  const [transcript, setTranscript] = useState<TranscriptEntry[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [callId, setCallId] = useState<string | null>(null);
  const sessionRef = useRef<SessionInfo | null>(null);
  const transcriptEndRef = useRef<HTMLDivElement>(null);

  // Auto-scroll transcript
  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [transcript]);

  // Subscribe to real-time call updates for transcript
  useEffect(() => {
    if (!callId) return;

    const channel = subscribeToCalls((call: Call) => {
      if (call.id === callId && call.transcript) {
        setTranscript(
          call.transcript.map((t) => ({
            speaker: t.speaker as "agent" | "caller" | "system",
            text: t.text,
            at: t.at,
          })),
        );

        // If call ended, update state
        if (call.ended_at && callState === "active") {
          setCallState("ended");
        }
      }
    });

    return () => {
      channel.unsubscribe();
    };
  }, [callId, callState]);

  const handleStartCall = useCallback(async () => {
    setError(null);
    setTranscript([]);
    setCallState("connecting");

    try {
      const session = await startSession(
        // On transcript entry from data channel
        (entry) => {
          setTranscript((prev) => [...prev, entry]);
        },
        // On state change
        (state) => {
          switch (state) {
            case "connecting":
              setCallState("connecting");
              break;
            case "connected":
              setCallState("active");
              break;
            case "disconnected":
              setCallState("ended");
              break;
            case "error":
              setCallState("error");
              break;
          }
        },
      );

      sessionRef.current = session;
      setCallId(session.callId);
    } catch (err) {
      setCallState("error");
      setError(err instanceof Error ? err.message : "Failed to start call");
    }
  }, []);

  const handleEndCall = useCallback(async () => {
    if (sessionRef.current) {
      await endSession(sessionRef.current);
      sessionRef.current = null;
    }
    setCallState("ended");
  }, []);

  return (
    <div className="space-y-6">
      {/* Intake Card */}
      <div className="intake-card">
        <div className="eyebrow mb-4">NEW DISPATCH</div>

        {callState === "idle" && (
          <button
            onClick={handleStartCall}
            className="btn-primary w-full"
          >
            Start Call
          </button>
        )}

        {callState === "connecting" && (
          <div className="text-center py-4">
            <div
              className="inline-block w-5 h-5 border-2 border-accent border-t-transparent rounded-full animate-spin mr-2"
              role="status"
            />
            <span className="font-mono text-sm text-ink-muted">
              CONNECTING...
            </span>
          </div>
        )}

        {callState === "active" && (
          <div className="space-y-3">
            <div className="flex items-center gap-2">
              <span className="live-dot" />
              <span className="font-mono text-sm text-success font-medium tracking-wide">
                CALL ACTIVE
              </span>
              {callId && (
                <span className="font-mono text-xs text-ink-muted ml-auto">
                  ID: {callId.slice(0, 8)}
                </span>
              )}
            </div>
            <button
              onClick={handleEndCall}
              className="btn-danger w-full"
            >
              End Call
            </button>
          </div>
        )}

        {callState === "ended" && (
          <div className="space-y-3">
            <div className="font-mono text-sm text-ink-muted text-center tracking-wide">
              CALL ENDED
            </div>
            <button
              onClick={() => {
                setCallState("idle");
                setTranscript([]);
                setCallId(null);
                setError(null);
              }}
              className="btn-primary w-full"
            >
              New Call
            </button>
          </div>
        )}

        {callState === "error" && (
          <div className="space-y-3">
            <div className="font-mono text-sm text-danger text-center">
              ERROR
            </div>
            <button
              onClick={() => {
                setCallState("idle");
                setError(null);
              }}
              className="btn-primary w-full"
            >
              Try Again
            </button>
          </div>
        )}
      </div>

      {/* Error display */}
      {error && (
        <div
          className="border-2 border-dashed border-danger/40 rounded-sm p-3"
          role="alert"
        >
          <p className="text-sm text-danger">{error}</p>
        </div>
      )}

      {/* Live Transcript */}
      {(callState === "active" || callState === "ended") &&
        transcript.length > 0 && (
          <div className="intake-card">
            <div className="eyebrow mb-3">TRANSCRIPT</div>
            <div
              className="max-h-80 overflow-y-auto space-y-2 pr-1"
              role="log"
              aria-live="polite"
              aria-label="Call transcript"
            >
              {transcript.map((entry, i) => (
                <div key={i} className="flex gap-2 text-sm">
                  <span
                    className={`font-mono font-bold shrink-0 tracking-wide ${
                      entry.speaker === "agent"
                        ? "text-accent"
                        : entry.speaker === "system"
                          ? "text-ink-muted"
                          : "text-ink"
                    }`}
                  >
                    {entry.speaker === "agent"
                      ? "ALEX:"
                      : entry.speaker === "system"
                        ? "SYS:"
                        : "YOU:"}
                  </span>
                  <span className="text-ink leading-relaxed">
                    {entry.text}
                  </span>
                </div>
              ))}
              <div ref={transcriptEndRef} />
            </div>
          </div>
        )}

      {/* Screen reader announcements */}
      <div aria-live="polite" className="sr-only">
        {callState === "connecting" && "Connecting call..."}
        {callState === "active" && "Call is now active."}
        {callState === "ended" && "Call has ended."}
        {callState === "error" && `Call error: ${error}`}
      </div>
    </div>
  );
}
