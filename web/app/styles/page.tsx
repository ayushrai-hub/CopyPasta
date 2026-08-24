"use client";

import { useEffect, useState } from "react";
import { api, StyleProfile } from "../../lib/api";

export default function StylesPage() {
  const [profiles, setProfiles] = useState<StyleProfile[]>([]);
  const [name, setName] = useState("");
  const [samplesText, setSamplesText] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function load() {
    setProfiles(await api.profiles().catch(() => []));
  }

  useEffect(() => {
    load();
  }, []);

  async function create() {
    setError(null);
    const samples = samplesText.split(/\n\s*\n/).map((s) => s.trim()).filter(Boolean);
    if (!name.trim() || samples.length < 1 || samples.length > 10) {
      setError("Give the profile a name and paste 1–10 writing samples, separated by blank lines.");
      return;
    }
    const res = await api.createProfile(name.trim(), samples);
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      setError(body.detail ?? `Failed (${res.status})`);
      return;
    }
    setName("");
    setSamplesText("");
    load();
  }

  return (
    <>
      <h1>My Style</h1>
      <p className="muted" style={{ marginTop: -10 }}>
        Paste genuine samples of your own writing (3–10 short passages work best). Samples stay on this machine,
        are never uploaded, and you can delete them at any time.
      </p>

      <div className="grid2">
        <div className="panel">
          <label htmlFor="pname">Profile name</label>
          <input
            id="pname"
            value={name}
            onChange={(e) => setName(e.target.value)}
            style={{ width: "100%", marginTop: 6, marginBottom: 14 }}
          />
          <label htmlFor="psamples">Writing samples (separate with blank lines)</label>
          <textarea id="psamples" value={samplesText} onChange={(e) => setSamplesText(e.target.value)} />
          <div className="row" style={{ marginTop: 12 }}>
            <button className="primary" onClick={create}>Create profile</button>
          </div>
          {error && <div className="banner" role="alert">{error}</div>}
        </div>

        <div className="panel">
          <div className="muted">Existing profiles</div>
          {profiles.length === 0 && <p className="muted">None yet.</p>}
          {profiles.map((p) => (
            <div className="qrow" key={p.id}>
              <span>
                <strong>{p.name}</strong>{" "}
                <span className="muted">({p.sample_count} samples)</span>
                <br />
                <span className="muted">{p.summary}</span>
              </span>
              <button
                className="small"
                onClick={async () => {
                  await api.deleteProfile(p.id);
                  load();
                }}
              >
                Delete
              </button>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}
