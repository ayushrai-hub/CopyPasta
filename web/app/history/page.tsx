"use client";

import { useEffect, useState } from "react";
import { api, HistoryItem, TransformResult } from "../../lib/api";

export default function HistoryPage() {
  const [items, setItems] = useState<HistoryItem[]>([]);
  const [detail, setDetail] = useState<(TransformResult & { created_at: string }) | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      setItems(await api.history());
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function open(id: number) {
    setDetail(await api.historyItem(id));
    window.scrollTo({ top: 0 });
  }

  return (
    <>
      <div className="row" style={{ justifyContent: "space-between" }}>
        <h1>History</h1>
        <button
          className="small"
          onClick={async () => {
            await api.clearHistory();
            setItems([]);
            setDetail(null);
          }}
        >
          Clear all
        </button>
      </div>

      {error && <div className="banner">{error}</div>}

      {detail && (
        <div className="panel" style={{ marginBottom: 20 }}>
          <div className="row">
            <strong>{detail.mode}</strong>
            <span className="muted">{new Date(detail.created_at).toLocaleString()}</span>
            <span style={{ flex: 1 }} />
            <button className="small" onClick={() => navigator.clipboard.writeText(detail.transformed)}>Copy</button>
            <button className="small" onClick={() => setDetail(null)}>Close</button>
          </div>
          <p style={{ whiteSpace: "pre-wrap" }}>{detail.transformed}</p>
        </div>
      )}

      {items.length === 0 ? (
        <p className="muted">No transformations saved. History can be disabled in settings.</p>
      ) : (
        <table className="list">
          <thead>
            <tr>
              <th>Date</th><th>Mode</th><th>Model</th><th>Words</th><th>Warnings</th><th></th>
            </tr>
          </thead>
          <tbody>
            {items.map((it) => (
              <tr key={it.id}>
                <td>{new Date(it.created_at).toLocaleString()}</td>
                <td>{it.mode}</td>
                <td>{it.model}</td>
                <td>{it.word_count}</td>
                <td className={it.warning_count ? "warn" : "pass"}>{it.warning_count}</td>
                <td>
                  <button className="small" onClick={() => open(it.id)}>Open</button>{" "}
                  <button
                    className="small"
                    onClick={async () => {
                      await api.deleteHistory(it.id);
                      load();
                    }}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
