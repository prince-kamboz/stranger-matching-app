"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "../lib/api";

type FriendRequest = {
  id: string;
  requester_id: string;
  recipient_id: string;
  status: string;
};

type Friend = {
  user_id: string;
};

export default function FriendsPage() {
  const [requests, setRequests] = useState<FriendRequest[]>([]);
  const [friends, setFriends] = useState<Friend[]>([]);
  const [recipient, setRecipient] = useState("");

  async function load() {
    const reqRes = await apiFetch("/friends/requests");
    if (reqRes.ok) setRequests(await reqRes.json());
    const frRes = await apiFetch("/friends");
    if (frRes.ok) setFriends(await frRes.json());
  }

  useEffect(() => {
    load();
  }, []);

  async function sendRequest() {
    if (!recipient) return;
    await apiFetch("/friends/requests", {
      method: "POST",
      body: JSON.stringify({ recipient }),
    });
    setRecipient("");
    await load();
  }

  async function action(id: string, type: "accept" | "reject" | "revoke") {
    await apiFetch(`/friends/requests/${id}/${type}`, { method: "POST" });
    await load();
  }

  return (
    <main className="shell">
      <section className="panel single">
        <div className="left">
          <h1>Friends</h1>
          <div className="controls">
            <input
              className="input"
              placeholder="Recipient @username or user id"
              value={recipient}
              onChange={(e) => setRecipient(e.target.value)}
            />
            <button className="btn" onClick={sendRequest}>Send request</button>
          </div>

          <h3>Requests</h3>
          <div className="list">
            {requests.map((req) => (
              <div key={req.id} className="list-item">
                <div>{req.requester_id} → {req.recipient_id}</div>
                <div className="pill">{req.status}</div>
                <div className="row">
                  <button className="btn ghost" onClick={() => action(req.id, "accept")}>Accept</button>
                  <button className="btn ghost" onClick={() => action(req.id, "reject")}>Reject</button>
                  <button className="btn ghost" onClick={() => action(req.id, "revoke")}>Revoke</button>
                </div>
              </div>
            ))}
          </div>

          <h3>Friends list</h3>
          <div className="list">
            {friends.map((fr) => (
              <div key={fr.user_id} className="list-item">
                <div>{fr.user_id}</div>
              </div>
            ))}
          </div>
        </div>
      </section>
    </main>
  );
}
