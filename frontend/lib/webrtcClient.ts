/**
 * WebRTC client — handles mic capture, signaling, and peer connection
 * to the backend Pipecat pipeline.
 */

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8765";

export interface TranscriptEntry {
  speaker: "agent" | "caller" | "system";
  text: string;
  at: string;
}

export interface SessionInfo {
  callId: string;
  peerConnection: RTCPeerConnection;
  dataChannel: RTCDataChannel | null;
}

type TranscriptCallback = (entry: TranscriptEntry) => void;
type StateCallback = (state: "connecting" | "connected" | "disconnected" | "error") => void;

/**
 * Start a WebRTC voice session with the backend.
 */
export async function startSession(
  onTranscript: TranscriptCallback,
  onStateChange: StateCallback,
): Promise<SessionInfo> {
  onStateChange("connecting");

  // 1. Get mic access
  let stream: MediaStream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        echoCancellation: true,
        noiseSuppression: true,
        autoGainControl: true,
      },
      video: false,
    });
  } catch (err) {
    onStateChange("error");
    throw new Error("Microphone access denied. Please allow mic access and try again.");
  }

  // 2. Create peer connection
  const pc = new RTCPeerConnection({
    iceServers: [{ urls: "stun:stun.l.google.com:19302" }],
  });

  // Add mic tracks to the connection
  stream.getTracks().forEach((track) => {
    pc.addTrack(track, stream);
  });

  // Set up remote audio playback
  pc.ontrack = (event) => {
    const audio = new Audio();
    audio.srcObject = event.streams[0];
    audio.play().catch((e) => console.warn("Audio autoplay blocked:", e));
  };

  // Set up data channel for transcript messages
  let dataChannel = pc.createDataChannel("pipecat");
  dataChannel.onmessage = (msgEvent) => {
    try {
      const entry: TranscriptEntry = JSON.parse(msgEvent.data);
      onTranscript(entry);
    } catch {
      console.warn("Unparseable data channel message:", msgEvent.data);
    }
  };

  // Monitor connection state
  pc.onconnectionstatechange = () => {
    switch (pc.connectionState) {
      case "connected":
        onStateChange("connected");
        break;
      case "disconnected":
      case "closed":
      case "failed":
        onStateChange("disconnected");
        break;
    }
  };

  // 3. Create offer
  const offer = await pc.createOffer();
  await pc.setLocalDescription(offer);

  // Wait for ICE gathering to complete (or timeout after 3s)
  await new Promise<void>((resolve) => {
    if (pc.iceGatheringState === "complete") {
      resolve();
      return;
    }
    const timeout = setTimeout(resolve, 3000);
    pc.onicegatheringstatechange = () => {
      if (pc.iceGatheringState === "complete") {
        clearTimeout(timeout);
        resolve();
      }
    };
  });

  // 4. Send offer to backend, get answer
  let response: Response;
  try {
    response = await fetch(`${API_URL}/session/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        sdp: pc.localDescription?.sdp,
        type: pc.localDescription?.type,
      }),
    });
  } catch (err) {
    pc.close();
    stream.getTracks().forEach((t) => t.stop());
    onStateChange("error");
    throw new Error("Could not connect to the backend. Is it running?");
  }

  if (!response.ok) {
    pc.close();
    stream.getTracks().forEach((t) => t.stop());
    onStateChange("error");
    const errBody = await response.json().catch(() => ({}));
    throw new Error(errBody.error || `Backend returned ${response.status}`);
  }

  const data = await response.json();
  const callId: string = data.call_id;

  // 5. Set remote description (answer)
  await pc.setRemoteDescription({
    type: data.type,
    sdp: data.sdp,
  });

  onStateChange("connected");

  return {
    callId,
    peerConnection: pc,
    dataChannel,
  };
}

/**
 * End a voice session.
 */
export async function endSession(session: SessionInfo): Promise<void> {
  // Close peer connection
  session.peerConnection.close();

  // Tell backend to end the session
  try {
    await fetch(`${API_URL}/session/end/${session.callId}`, {
      method: "POST",
    });
  } catch (err) {
    console.warn("Failed to notify backend of session end:", err);
  }
}
