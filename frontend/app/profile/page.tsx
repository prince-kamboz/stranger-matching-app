"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "../lib/api";

type Profile = {
  user_id: string;
  user_name: string;
  display_name: string;
  avatar_url?: string;
  bio?: string;
  gender?: string;
  age?: number;
  country?: string;
  city?: string;
  interests?: string[];
  state?: string;
};

const GENDERS = ["male", "female", "non-binary", "prefer-not-say"];

export default function ProfilePage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    apiFetch("/profiles/me").then(async (res) => {
      if (!res.ok) {
        setError("Please login first.");
        return;
      }
      const data = (await res.json()) as Profile;
      setProfile(data);
    });
  }, []);

  useEffect(() => {
    if (!profile) return;
    if (profile.country || profile.city || profile.state) return;

    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(async (pos) => {
        const { latitude, longitude } = pos.coords;
        try {
          const res = await fetch(
            `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${latitude}&lon=${longitude}`
          );
          if (!res.ok) return;
          const data = await res.json();
          const address = data.address || {};
          setProfile((prev) =>
            prev
              ? {
                  ...prev,
                  country: address.country || prev.country,
                  state: address.state || address.region || prev.state,
                  city: address.city || address.town || address.village || prev.city,
                }
              : prev
          );
        } catch {
          return;
        }
      });
    }
  }, [profile]);

  async function saveProfile() {
    if (!profile) return;
    setSaving(true);
    setError(null);
    const res = await apiFetch("/profiles/me", {
      method: "PUT",
      body: JSON.stringify(profile),
    });
    if (!res.ok) {
      setError("Failed to save profile");
    } else {
      setProfile(await res.json());
    }
    setSaving(false);
  }

  if (!profile) {
    return (
      <main className="shell">
        <section className="panel single">
          <div className="left">
            <h1>Profile</h1>
            <p>Loading...</p>
            {error && <div className="error">{error}</div>}
          </div>
        </section>
      </main>
    );
  }

  return (
    <main className="shell">
      <section className="panel single">
        <div className="left">
          <h1>Edit profile</h1>
          <p>We auto-fill location using browser signals. You can edit if needed.</p>
          <div className="form-grid">
            <div className="form-section">
              <h3>Public Identity</h3>
              <div className="controls">
                <label className="field">
                  <span>Public username</span>
                  <input
                    className="input"
                    placeholder="e.g. prince"
                    value={profile.user_name}
                    onChange={(e) => setProfile({ ...profile, user_name: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Display name</span>
                  <input
                    className="input"
                    placeholder="e.g. Prince K"
                    value={profile.display_name}
                    onChange={(e) => setProfile({ ...profile, display_name: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>Avatar URL</span>
                  <input
                    className="input"
                    placeholder="https://..."
                    value={profile.avatar_url || ""}
                    onChange={(e) => setProfile({ ...profile, avatar_url: e.target.value })}
                  />
                </label>
              </div>
            </div>

            <div className="form-section">
              <h3>Personal</h3>
              <div className="controls">
                <label className="field">
                  <span>Gender</span>
                  <select
                    className="input"
                    value={profile.gender || ""}
                    onChange={(e) => setProfile({ ...profile, gender: e.target.value })}
                  >
                    <option value="">Select gender</option>
                    {GENDERS.map((g) => (
                      <option key={g} value={g}>
                        {g}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>Age</span>
                  <input
                    className="input"
                    placeholder="e.g. 24"
                    type="number"
                    value={profile.age || ""}
                    onChange={(e) => setProfile({ ...profile, age: Number(e.target.value) })}
                  />
                </label>
                <label className="field">
                  <span>Bio</span>
                  <input
                    className="input"
                    placeholder="Short bio"
                    value={profile.bio || ""}
                    onChange={(e) => setProfile({ ...profile, bio: e.target.value })}
                  />
                </label>
              </div>
            </div>

            <div className="form-section">
              <h3>Location</h3>
              <div className="controls">
                <label className="field">
                  <span>Country</span>
                  <input
                    className="input"
                    placeholder="Country"
                    value={profile.country || ""}
                    onChange={(e) => setProfile({ ...profile, country: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>State</span>
                  <input
                    className="input"
                    placeholder="State"
                    value={profile.state || ""}
                    onChange={(e) => setProfile({ ...profile, state: e.target.value })}
                  />
                </label>
                <label className="field">
                  <span>City</span>
                  <input
                    className="input"
                    placeholder="City"
                    value={profile.city || ""}
                    onChange={(e) => setProfile({ ...profile, city: e.target.value })}
                  />
                </label>
              </div>
            </div>

            <div className="form-section">
              <h3>Interests</h3>
              <div className="controls">
                <label className="field">
                  <span>Interests</span>
                  <input
                    className="input"
                    placeholder="music, travel, coding"
                    value={profile.interests?.join(", ") || ""}
                    onChange={(e) =>
                      setProfile({
                        ...profile,
                        interests: e.target.value
                          .split(",")
                          .map((item) => item.trim())
                          .filter(Boolean),
                      })
                    }
                  />
                </label>
              </div>
            </div>
          </div>

          <button className="btn" onClick={saveProfile} disabled={saving}>
            {saving ? "Saving..." : "Save profile"}
          </button>
          {error && <div className="error">{error}</div>}
        </div>
      </section>
    </main>
  );
}
