"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { Room, createLocalTracks, Track, RoomEvent } from "livekit-client";
import { apiFetch, getTokens } from "./lib/api";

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

type Profile = {
  display_name: string;
};

export default function Home() {
  const [status, setStatus] = useState<
    "idle" | "waiting" | "matched" | "error"
  >("idle");
  const [ticket, setTicket] = useState<string | null>(null);
  const [peerName, setPeerName] = useState<string | null>(null);
  const [peerId, setPeerId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [displayName, setDisplayName] = useState<string | null>(null);

  const roomRef = useRef<Room | null>(null);
  const localVideoRef = useRef<HTMLDivElement | null>(null);
  const remoteVideoRef = useRef<HTMLDivElement | null>(null);
  const remoteAudioRef = useRef<HTMLDivElement | null>(null);

  const canStart = useMemo(() => status === "idle", [status]);
  const canNext = useMemo(() => status === "matched", [status]);
  const hasAuth = useMemo(() => !!getTokens()?.access_token, []);

  useEffect(() => {
    if (!hasAuth) return;
    apiFetch("/profiles/me").then(async (res) => {
      if (res.ok) {
        const profile = (await res.json()) as Profile;
        setDisplayName(profile.display_name);
      }
    });
  }, [hasAuth]);

  async function startMatch() {
    if (!hasAuth) {
      window.location.href = "/login";
      return;
    }

    setError(null);
    setStatus("waiting");

    const res = await apiFetch(`/match/join`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });

    if (!res.ok) {
      setError("Failed to join queue. Login required.");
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
    const res = await apiFetch(`/match/poll/${currentTicket}`);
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
    setPeerId(data.peer_user_id || null);

    const room = new Room({
      adaptiveStream: true,
      dynacast: true,
      stopLocalTrackOnUnpublish: true,
    });

    roomRef.current = room;

    room.on(RoomEvent.ParticipantDisconnected, () => {
      setPeerName(null);
      setPeerId(null);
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

    setStatus("matched");
  }

  async function leaveMatch() {
    if (ticket) {
      await apiFetch(`/match/leave`, {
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
    setPeerName(null);
    setPeerId(null);
    setStatus("idle");
  }

  async function nextMatch() {
    await leaveMatch();
    await startMatch();
  }

  async function blockUser() {
    if (!peerId) return;
    await apiFetch("/blocks", {
      method: "POST",
      body: JSON.stringify({ blocked_id: peerId }),
    });
  }

  async function reportUser() {
    if (!peerId) return;
    await apiFetch("/reports", {
      method: "POST",
      body: JSON.stringify({
        reported_id: peerId,
        reason: "inappropriate",
      }),
    });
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
          <div className="brand">Stranger Matching App</div>
          <div className="pill">LiveKit Session</div>
        </div>
        <div className="sub">Instant 1:1 video matching with FastAPI + Redis</div>
      </header>

      <section className="panel">
        <div className="left">
          <h1>Find a stranger and start talking</h1>
          <p>
            Welcome {displayName || ""}. You must be logged in to start matching.
          </p>

          <div className="stats">
            <div className="stat">Redis-backed queue</div>
            <div className="stat">LiveKit rooms</div>
            <div className="stat">2-person sessions</div>
          </div>

          <div className="controls">
            <button className="btn" onClick={startMatch} disabled={!canStart}>
              Start
            </button>

            <button className="btn ghost" onClick={nextMatch} disabled={!canNext}>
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

          <div className="controls">
            <button className="btn ghost" onClick={blockUser} disabled={!peerId}>
              Block
            </button>
            <button className="btn ghost" onClick={reportUser} disabled={!peerId}>
              Report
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
