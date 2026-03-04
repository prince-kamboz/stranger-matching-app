"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "../lib/api";

type ConnectionLog = {
  match_session_id: string;
  peer_user_id: string;
  peer_user_name?: string | null;
  peer_display_name?: string | null;
  started_at: string;
  ended_at?: string | null;
  duration_seconds: number;
};

function formatDuration(seconds: number) {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}m ${secs}s`;
}

function shortId(id: string) {
  return id.slice(0, 8);
}

export default function ConnectionsPage() {
  const [logs, setLogs] = useState<ConnectionLog[]>([]);

  useEffect(() => {
    apiFetch("/logs/connections").then(async (res) => {
      if (res.ok) {
        setLogs(await res.json());
      }
    });
  }, []);

  return (
    <main className="shell">
      <section className="panel single">
        <div className="left">
          <h1>Connection history</h1>
          <p>Past video sessions and their durations.</p>
          <div className="list">
            {logs.map((log) => (
              <div key={`${log.peer_user_id}-${log.started_at}`} className="list-item">
                <div>
                  <strong>{log.peer_display_name || "Unknown"}</strong>
                </div>
                <div className="room">
                  @{log.peer_user_name || shortId(log.peer_user_id)}
                </div>
                <div className="room">
                  Started: {new Date(log.started_at).toLocaleString()}
                </div>
                <div className="room">
                  Duration: {formatDuration(log.duration_seconds)}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}
