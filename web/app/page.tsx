"use client";

import { useEffect, useState } from "react";
import { api, TransformResult } from "../lib/api";

const MODES = ["natural", "professional", "academic", "technical", "casual", "concise", "my_style"];

export default function EditorPage() {
  const [text, setText] = useState("");
  const [mode, setMode] = useState("natural");
  const [profiles, setProfiles] = useState<{ id: number; name: string }[]>([]);
  const [profileId, setProfileId] = useState<number | null>(null);
  const [numbers, setNumbers] = useState(true);
  const [citations, setCitations] = useState(true);
  const [quotes, setQuotes] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<TransformResult | null>(null);
  const [view, setView] = useState<"result" | "diff">("result");
  const [runtime, setRuntime] = useState<{ runtime: string; recommended: string | null } | null>(null);

  useEffect(() => {
    api.profiles().then(setProfiles).catch(() => {});
    api.models().then(setRuntime).catch(() => setRuntime({ runtime: "unreachable", recommended: null }));
  }, []);

  async function run() {
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const r = await api.transform({
        text,
        mode,
        style_profile_id: mode === "my_style" ? profileId : null,
        preserve_numbers: numbers,
        preserve_citations: citations,
        preserve_quotes: quotes,
      });
      setResult(r);
      setView("result");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  }

  function copy() {
    if (result) navigator.clipboard.writeText(result.transformed);
  }

  function download(ext: "txt" | "md") {
    if (!result) return;
    const blob = new Blob([result.transformed], { type: "text/plain" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `transformed.${ext}`;
    a.click();
    URL.revokeObjectURL(a.href);
  }

  const q = result?.quality;

  return (
    <>
      <h1>Make the draft sound like you</h1>
      <p className="muted" style={{ marginTop: -10 }}>
        Local processing. Your document is not sent to any cloud service.
        {runtime?.runtime === "ollama"
          ? ` Model: ${runtime.recommended ?? "qwen3:4b"}`
          : " Ollama unreachable — see setup in README."}
      </p>

      <textarea
        aria-label="Draft to transform"
        placeholder="Paste or write your draft…"
        value={text}
        onChange={(e) => setText(e.target.value)}
      />

      <div style={{ margin: "14px 0" }}>
        <div className="muted" style={{ marginBottom: 6 }}>Style</div>
        <div className="pills" role="radiogroup" aria-label="Style">
          {MODES.map((m) => (
            <button
              key={m}
              role="radio"
              aria-checked={mode === m}
              className={`pill ${mode === m ? "on" : ""}`}
              onClick={() => setMode(m)}
            >
              {m === "my_style" ? "My Style" : m[0].toUpperCase() + m.slice(1)}
            </button>
          ))}
        </div>

        {mode === "my_style" && (
          <select
            aria-label="Style profile"
            value={profileId ?? ""}
            onChange={(e) => setProfileId(e.target.value ? Number(e.target.value) : null)}
            style={{ marginTop: 10 }}
          >
            <option value="">Select a profile…</option>
            {profiles.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
        )}
      </div>

      <details className="advanced">
        <summary>Advanced</summary>
        <div className="row" style={{ marginTop: 10 }}>
          <label className="check"><input type="checkbox" checked={numbers} onChange={(e) => setNumbers(e.target.checked)} /> Numbers</label>
          <label className="check"><input type="checkbox" checked={citations} onChange={(e) => setCitations(e.target.checked)} /> Citations</label>
          <label className="check"><input type="checkbox" checked={quotes} onChange={(e) => setQuotes(e.target.checked)} /> Quoted text</label>
        </div>
      </details>

      <div className="row" style={{ margin: "18px 0 26px" }}>
        <button className="primary" disabled={!text.trim() || busy || (mode === "my_style" && !profileId)} onClick={run}>
          {busy ? "Transforming…" : "Transform"}
        </button>
        {busy && <span className="muted">Analyzing, transforming and validating locally — this can take a minute on small models.</span>}
      </div>

      {error && (
        <div className="banner" role="alert">
          {error}
        </div>
      )}

      {result && q && (
        <>
          <div className="row" style={{ marginBottom: 12 }}>
            <button className={`small ${view === "result" ? "primary" : ""}`} onClick={() => setView("result")}>Result</button>
            <button className={`small ${view === "diff" ? "primary" : ""}`} onClick={() => setView("diff")}>Diff</button>
            <span style={{ flex: 1 }} />
            <button className="small" onClick={copy}>Copy</button>
            <button className="small" onClick={() => download("md")}>Export .md</button>
            <button className="small" onClick={() => download("txt")}>Export .txt</button>
          </div>

          <div className="grid2">
            <div className="panel">
              {view === "result" ? (
                <>
                  <div className="muted">Transformed</div>
                  <p style={{ whiteSpace: "pre-wrap" }}>{result.transformed}</p>
                </>
              ) : (
                <>
                  <div className="muted">Diff</div>
                  {result.diff.map((op, i) =>
                    op.type === "equal" ? (
                      <span key={i}> {op.text} </span>
                    ) : op.type === "removed" ? (
                      <span key={i} className="diff-removed"> {op.text} </span>
                    ) : op.type === "added" ? (
                      <span key={i} className="diff-added"> {op.text} </span>
                    ) : (
                      <span key={i} className="diff-block">
                        <span className="diff-removed">{op.before}</span>
                        {" → "}
                        <span className="diff-added">{op.after}</span>
                      </span>
                    )
                  )}
                </>
              )}
            </div>

            <div className="panel">
              <div className="muted">Quality report</div>
              {[
                ["Protected spans", q.protected_span_integrity],
                ["Numbers preserved", q.numbers_preserved],
                ["Citations preserved", q.citations_preserved],
                ["URLs preserved", q.urls_preserved],
                ["Structure preserved", q.structure_preserved],
              ].map(([label, ok]) => (
                <div className="qrow" key={label as string}>
                  <span>{label}</span>
                  <span className={ok ? "pass" : "fail"}>{ok ? "✓" : "✗"}</span>
                </div>
              ))}
              <div className="qrow">
                <span>Semantic similarity</span>
                <span className="muted">{q.semantic_similarity == null ? "n/a (install nomic-embed-text)" : q.semantic_similarity.toFixed(3)}</span>
              </div>
              <div className="qrow">
                <span>Readability</span>
                <span className="muted">
                  {q.readability_before ?? "?"} → {q.readability_after ?? "?"}
                </span>
              </div>
              {q.warnings.map((w, i) => (
                <p className="warn" key={i} style={{ fontSize: 13 }}>
                  ⚠ {w.check}: {w.detail}
                </p>
              ))}
              {result.style_match && (
                <>
                  <div className="muted" style={{ marginTop: 12 }}>Style match</div>
                  {result.style_match.map((s) => (
                    <div className="qrow" key={s.aspect}>
                      <span>{s.aspect}</span>
                      <span className={s.verdict.includes("drifted") ? "warn" : "pass"}>{s.verdict}</span>
                    </div>
                  ))}
                </>
              )}
              <p className="muted" style={{ marginTop: 14 }}>
                Stages: {result.stages.join(" · ")} — model {result.model}
                {result.stages.includes("failed") && " — review warnings above; output needs manual attention."}
              </p>
            </div>
          </div>
        </>
      )}

      {!result && !busy && !error && runtime && runtime.runtime !== "ollama" && (
        <div className="banner info">
          Ollama is not reachable. Install from https://ollama.com then run:
          {"\n"}ollama serve
          {"\n"}ollama pull qwen3:4b
        </div>
      )}
    </>
  );
}
