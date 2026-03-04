"use client";

import { useEffect, useState } from "react";
import { apiFetch, clearTokens, getTokens } from "../lib/api";

type Profile = {
  display_name: string;
  user_name: string;
};

type AuthUser = {
  email: string;
};

export default function UserMenu() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [email, setEmail] = useState<string | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    setReady(true);
    const tokens = getTokens();
    if (!tokens?.access_token) return;

    apiFetch("/auth/me").then(async (res) => {
      if (res.ok) {
        const data = (await res.json()) as AuthUser & Profile;
        setEmail(data.email);
        setProfile({
          display_name: data.display_name,
          user_name: data.user_name,
        });
      }
    });
  }, []);

  if (!ready) {
    return <div className="user-menu" />;
  }

  if (!getTokens()?.access_token) {
    return (
      <div className="user-menu">
        <a className="btn ghost" href="/login">Login</a>
      </div>
    );
  }

  return (
    <div className="user-menu">
      <div className="user-pill">
        <div className="user-name">{profile?.display_name || "User"}</div>
        <div className="user-handle">@{profile?.user_name || ""}</div>
        <div className="user-email">{email || ""}</div>
      </div>
      <div className="user-actions">
        <a className="btn ghost" href="/profile">Profile</a>
        <button
          className="btn ghost"
          onClick={() => {
            clearTokens();
            window.location.href = "/login";
          }}
        >
          Logout
        </button>
      </div>
    </div>
  );
}
