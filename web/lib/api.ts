export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export interface QualityReport {
  semantic_similarity: number | null;
  protected_span_integrity: boolean;
  numbers_preserved: boolean;
  citations_preserved: boolean;
  urls_preserved: boolean;
  structure_preserved: boolean;
  readability_before: number | null;
  readability_after: number | null;
  warnings: { check: string; detail: string }[];
}

export interface DiffOp {
  type: "equal" | "removed" | "added" | "rewritten";
  text?: string;
  before?: string;
  after?: string;
}

export interface TransformResult {
  id: number | null;
  original: string;
  transformed: string;
  mode: string;
  model: string;
  stages: string[];
  quality: QualityReport;
  style_match: { aspect: string; verdict: string }[] | null;
  diff: DiffOp[];
}

export interface HistoryItem {
  id: number;
  created_at: string;
  mode: string;
  model: string;
  word_count: number;
  preview: string;
  warning_count: number;
}

export interface StyleProfile {
  id: number;
  name: string;
  sample_count: number;
  features: Record<string, unknown>;
  summary: string;
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      /* keep default */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  transform: (body: {
    text: string;
    mode: string;
    style_profile_id?: number | null;
    preserve_numbers: boolean;
    preserve_citations: boolean;
    preserve_quotes: boolean;
  }) =>
    fetch(`${API}/api/v1/transform`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then((r) => handle<TransformResult>(r)),

  history: () => fetch(`${API}/api/v1/history`).then((r) => handle<HistoryItem[]>(r)),
  historyItem: (id: number) => fetch(`${API}/api/v1/history/${id}`).then((r) => handle<TransformResult & { created_at: string }>(r)),
  deleteHistory: (id: number) => fetch(`${API}/api/v1/history/${id}`, { method: "DELETE" }),
  clearHistory: () => fetch(`${API}/api/v1/history`, { method: "DELETE" }),

  profiles: () => fetch(`${API}/api/v1/style-profiles`).then((r) => handle<StyleProfile[]>(r)),
  createProfile: (name: string, samples: string[]) =>
    fetch(`${API}/api/v1/style-profiles`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, samples }),
    }),
  deleteProfile: (id: number) => fetch(`${API}/api/v1/style-profiles/${id}`, { method: "DELETE" }),

  models: () =>
    fetch(`${API}/api/v1/models`).then(
      (r) =>
        handle<{ runtime: string; installed: string[]; recommended: string | null }>(r)
    ),
};
