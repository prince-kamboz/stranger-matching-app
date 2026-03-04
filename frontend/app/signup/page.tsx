"use client";

import { useState } from "react";
import { apiFetch, setTokens } from "../lib/api";

export default function SignupPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [userName, setUserName] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const res = await apiFetch("/auth/register", {
        method: "POST",
        body: JSON.stringify({
          email,
          password,
          user_name: userName,
          display_name: displayName,
        }),
      });
      if (!res.ok) {
        setError("Sign up failed");
        return;
      }
      const data = await res.json();
      setTokens(data);
      window.location.href = "/profile";
    } catch {
      setError("Sign up failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="shell">
      <section className="panel single">
        <div className="left">
          <h1>Create account</h1>
          <p>Set up your profile and start matching.</p>
          <form className="controls" onSubmit={handleSubmit}>
            <input
              className="input"
              placeholder="Email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
            <input
              className="input"
              placeholder="Password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
            <input
              className="input"
              placeholder="Public username"
              value={userName}
              onChange={(e) => setUserName(e.target.value)}
            />
            <input
              className="input"
              placeholder="Display name"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
            />
            <button className="btn" type="submit" disabled={loading}>
              {loading ? "Creating..." : "Sign up"}
            </button>
          </form>
          {error && <div className="error">{error}</div>}
          <div className="room">Already have an account? <a href="/login">Login</a></div>
        </div>
      </section>
    </main>
  );
}
