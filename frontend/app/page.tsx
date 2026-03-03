"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Room, createLocalTracks, Track, RoomEvent } from "livekit-client";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

type JoinResponse = {
  status: "waiting" | "matched";
  ticket?: string;
  session_id?: string;
  room?: string;
  token?: string;
  peer_user_id?: string;
  peer_name?: string;
  livekit_url?: string;
};

export default function Home() {
  const [name, setName] = useState("");
  const [status, setStatus] = useState<
    "idle" | "waiting" | "matched" | "error"
  >("idle");
  const [ticket, setTicket] = useState<string | null>(null);
  const [roomName, setRoomName] = useState<string | null>(null);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [peerName, setPeerName] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const roomRef = useRef<Room | null>(null);
  const localVideoRef = useRef<HTMLDivElement | null>(null);
  const remoteVideoRef = useRef<HTMLDivElement | null>(null);
  const remoteAudioRef = useRef<HTMLDivElement | null>(null);

  const canStart = useMemo(() => status === "idle", [status]);
  const canNext = useMemo(() => status === "matched", [status]);

  async function startMatch() {
    setError(null);
    setStatus("waiting");

    const res = await fetch(`${API_BASE}/join`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: name || "Guest" }),
    });

    if (!res.ok) {
      setError("Failed to join queue");
      setStatus("error");
      return;
    }

    const data: JoinResponse = await res.json();

    if (data.status === "waiting") {
      setTicket(data.ticket || null);
      setStatus("waiting");
      return;
    }

    if (data.status === "matched") {
      setTicket(data.ticket || null);
      setStatus("matched");
      await connectToRoom(data);
    }
  }

  async function pollForMatch(currentTicket: string) {
    const res = await fetch(`${API_BASE}/poll/${currentTicket}`);
    if (!res.ok) {
      setError("Ticket expired. Try again.");
      setStatus("error");
      setTicket(null);
      return;
    }

    const data: JoinResponse = await res.json();
    if (data.status === "matched") {
      setTicket(data.ticket || null);
      setStatus("matched");
      await connectToRoom(data);
    }
  }

  async function connectToRoom(data: JoinResponse) {
    if (!data.livekit_url || !data.token || !data.room) {
      setError("Missing LiveKit credentials");
      setStatus("error");
      return;
    }
    setPeerName(data.peer_name || "Partner");

    const room = new Room({
      adaptiveStream: true,
      dynacast: true,
      stopLocalTrackOnUnpublish: true,
    });

    roomRef.current = room;

    room.on(RoomEvent.ParticipantDisconnected, () => {
      setPeerName(null);
    });

    room.on(RoomEvent.TrackSubscribed, (track) => {
      if (track.kind === Track.Kind.Video && remoteVideoRef.current) {
        const el = track.attach();
        el.className = "video";
        remoteVideoRef.current.innerHTML = "";
        remoteVideoRef.current.appendChild(el);
      }
      if (track.kind === Track.Kind.Audio && remoteAudioRef.current) {
        const el = track.attach();
        el.autoplay = true;
        el.controls = false;
        remoteAudioRef.current.innerHTML = "";
        remoteAudioRef.current.appendChild(el);
      }
    });

    room.on(RoomEvent.TrackUnsubscribed, (track) => {
      if (track.kind === Track.Kind.Video && remoteVideoRef.current) {
        remoteVideoRef.current.innerHTML = "";
      }
      if (track.kind === Track.Kind.Audio && remoteAudioRef.current) {
        remoteAudioRef.current.innerHTML = "";
      }
    });

    try {
      await room.connect(data.livekit_url, data.token, {
        autoSubscribe: true,
      });
      await room.startAudio();
    } catch (err) {
      setError("Failed to connect to LiveKit");
      setStatus("error");
      room.disconnect();
      roomRef.current = null;
      return;
    }

    const tracks = await createLocalTracks({
      audio: true,
      video: { facingMode: "user" },
    });

    tracks.forEach((track) => {
      room.localParticipant.publishTrack(track);
      if (track.kind === Track.Kind.Video && localVideoRef.current) {
        const el = track.attach();
        el.className = "video";
        localVideoRef.current.innerHTML = "";
        localVideoRef.current.appendChild(el);
      }
    });

    // Catch any remote tracks that published before handlers attached.
    room.participants.forEach((participant) => {
      participant.tracks.forEach((publication) => {
        if (!publication.track) return;
        if (publication.track.kind === Track.Kind.Video && remoteVideoRef.current) {
          const el = publication.track.attach();
          el.className = "video";
          remoteVideoRef.current.innerHTML = "";
          remoteVideoRef.current.appendChild(el);
        }
        if (publication.track.kind === Track.Kind.Audio && remoteAudioRef.current) {
          const el = publication.track.attach();
          el.autoplay = true;
          el.controls = false;
          remoteAudioRef.current.innerHTML = "";
          remoteAudioRef.current.appendChild(el);
        }
      });
    });

    setRoomName(data.room);
    setSessionId(data.session_id || null);
    setStatus("matched");
  }

  async function leaveMatch() {
    if (ticket) {
      await fetch(`${API_BASE}/leave`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticket }),
      });
    }

    if (roomRef.current) {
      roomRef.current.disconnect();
      roomRef.current = null;
    }

    if (localVideoRef.current) {
      localVideoRef.current.innerHTML = "";
    }
    if (remoteVideoRef.current) {
      remoteVideoRef.current.innerHTML = "";
    }
    if (remoteAudioRef.current) {
      remoteAudioRef.current.innerHTML = "";
    }

    setTicket(null);
    setRoomName(null);
    setSessionId(null);
    setPeerName(null);
    setStatus("idle");
  }

  async function nextMatch() {
    await leaveMatch();
    await startMatch();
  }

  useEffect(() => {
    if (status !== "waiting" || !ticket) return;

    const timer = setInterval(() => {
      pollForMatch(ticket);
    }, 2000);

    return () => clearInterval(timer);
  }, [status, ticket]);

  return (
    <main className="shell">
      <header className="header">
        <div className="brand-row">
          <div className="brand">Stranger Pairing</div>
          <div className="pill">LiveKit Session</div>
        </div>
        <div className="sub">Instant 1:1 video matching with FastAPI + Redis</div>
      </header>

      <section className="panel">
        <div className="left">
          <h1>Find a stranger and start talking</h1>
          <p>
            This is a minimal Omegle-style demo. The first user waits, the
            second user connects, and video starts instantly.
          </p>

          <div className="stats">
            <div className="stat">Redis-backed queue</div>
            <div className="stat">LiveKit rooms</div>
            <div className="stat">2-person sessions</div>
          </div>

          <div className="controls">
            <input
              className="input"
              placeholder="Your display name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              disabled={status !== "idle"}
            />

            <button
              className="btn"
              onClick={startMatch}
              disabled={!canStart}
            >
              Start
            </button>

            <button
              className="btn ghost"
              onClick={nextMatch}
              disabled={!canNext}
            >
              Next
            </button>

            <button
              className="btn ghost"
              onClick={leaveMatch}
              disabled={status === "idle"}
            >
              Leave
            </button>
          </div>

          <div className="status">
            <span className={`dot ${status}`} />
            <span>
              {status === "idle" && "Idle"}
              {status === "waiting" && "Waiting for a match..."}
              {status === "matched" && `Matched with ${peerName || "Partner"}`}
              {status === "error" && "Error"}
            </span>
          </div>

          {error && <div className="error">{error}</div>}

          <div className="meta">
            {roomName && <div className="room">Room: {roomName}</div>}
            {sessionId && <div className="room">Session: {sessionId}</div>}
          </div>
        </div>

        <div className="right">
          <div className="video-card">
            <div className="label">You</div>
            <div className="video-stage" ref={localVideoRef}>
              <div className="video-placeholder">Camera preview</div>
            </div>
          </div>
          <div className="video-card">
            <div className="label">Stranger</div>
            <div className="video-stage" ref={remoteVideoRef}>
              <div className="video-placeholder">Waiting for partner</div>
            </div>
          </div>
        </div>
      </section>
      <div ref={remoteAudioRef} />
    </main>
  );
}
