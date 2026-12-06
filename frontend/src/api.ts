// Typed client for the backend API (see docs/api.md). Token lives in sessionStorage only.

export type Role = "employee" | "manager" | "hr" | "finance" | "it_admin" | "knowledge_admin";
export const ROLES: Role[] = ["employee", "manager", "hr", "finance", "it_admin", "knowledge_admin"];
export type Mode = "hybrid" | "semantic" | "keyword";

export interface DemoUser { tenant_id: string; user_id: string; display_name: string; title: string; department: string; roles: Role[] }
export interface Me {
  id: string; tenant_id: string; tenant_name: string; username: string; display_name: string; title: string;
  department: string; roles: Role[]; active: boolean; acl_version: number;
  can: { manage_documents: boolean; manage_users: boolean; diagnostics: boolean; evaluation: boolean };
}
export interface Citation {
  n: number; document_id: string; doc_key: string; title: string; version: number; effective_date: string;
  section: string; page: number | null; chunk_id: string; snippet: string;
}
export interface TimelineStep { agent: string; action: string; detail: Record<string, unknown>; duration_ms: number }
export interface Conflict { topic: string; sources: { title: string; version: number; effective_date: string; value: string; n: number | null }[] }
export interface ChatResponse {
  conversation_id: string; status: "answered" | "refused" | "profile" | "smalltalk"; answer: string;
  citations: Citation[]; warnings: string[]; conflicts: Conflict[]; timeline: TimelineStep[]; cached: boolean;
}
export interface DocMeta {
  id: string; tenant_id: string; doc_key: string; title: string; version: number; department: string;
  visibility: "tenant" | "department" | "restricted"; allowed_departments: string[]; allowed_roles: Role[];
  effective_date: string; status: "indexing" | "ready" | "failed" | "deleted"; media_type: string; chunk_count: number;
  injection_flags: string[]; error: string | null; created_at: string; updated_at: string; is_current?: boolean;
}
export interface DocChunk { id: string; ordinal: number; section: string; page: number | null; text: string }
export interface DocDetail extends DocMeta { chunks: DocChunk[] }
export interface User { id: string; tenant_id: string; username: string; display_name: string; department: string; roles: Role[]; title: string; active: boolean; acl_version: number }
export interface AuditEvent { tenant_id: string; actor_id: string; action: string; target: string; outcome: string; detail: Record<string, unknown>; at: string }
export interface DiagRow { rank: number; document_id: string; title: string; version: number; section: string; chunk_id: string; score: number; scores: Record<string, number> }
export interface Diagnostics { as_user: string; department: string; roles: Role[]; tenant_chunks: number; readable_documents: number; modes: Record<Mode, DiagRow[]> }
export interface ModeMetrics { recall_at_k: number; precision_at_k: number; mrr: number; hit_at_1: number; queries: number; k: number }
export interface ScenarioResult {
  id: string; category: string; user: string; question: string; status: string; passed: boolean; recall: number | null;
  grounded: number | null; citation_ok: number | null; refusal_ok: boolean | null; access_ok: boolean; cited: string[]; answer: string; notes: string;
}
export interface EvalReport {
  generated_at: string; config: Record<string, unknown>; scenario_count: number;
  summary: {
    retrieval_recall_at_k: number; groundedness: number; citation_accuracy: number; refusal_correctness: number; answer_correctness: number;
    access_control_pass_rate: number; access_control_tests: number; access_control_failures: number; log_leak_check: string; overall_pass_rate: number;
  };
  by_category: Record<string, { count: number; passed: number }>;
  retrieval_comparison: Record<Mode, ModeMetrics>;
  scenarios: ScenarioResult[];
}

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

const TOKEN_KEY = "ka_token";
export const token = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  set: (t: string) => sessionStorage.setItem(TOKEN_KEY, t),
  clear: () => sessionStorage.removeItem(TOKEN_KEY),
};

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const t = token.get();
  if (t) headers.set("Authorization", `Bearer ${t}`);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const res = await fetch(`/api${path}`, { ...init, headers });
  if (res.status === 401) {
    token.clear();
    if (!location.pathname.startsWith("/login")) location.assign("/login");
  }
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const body = await res.json();
      msg = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch { /* non-JSON error */ }
    throw new ApiError(res.status, msg);
  }
  return res.json() as Promise<T>;
}

const json = (method: string, body: unknown): RequestInit => ({ method, body: JSON.stringify(body) });

export const api = {
  demoUsers: () => request<DemoUser[]>("/auth/demo-users"),
  demoLogin: (tenant_id: string, user_id: string) => request<{ access_token: string }>("/auth/demo-login", json("POST", { tenant_id, user_id })),
  me: () => request<Me>("/me"),
  chat: (message: string, conversation_id: string | null, mode: Mode) => request<ChatResponse>("/chat", json("POST", { message, conversation_id, mode })),
  documents: () => request<DocMeta[]>("/documents"),
  document: (id: string) => request<DocDetail>(`/documents/${encodeURIComponent(id)}`),
  adminDocuments: () => request<DocMeta[]>("/admin/documents"),
  upload: (form: FormData) => request<DocMeta>("/admin/documents", { method: "POST", body: form }),
  reindex: (id: string) => request<DocMeta>(`/admin/documents/${encodeURIComponent(id)}/reindex`, { method: "POST" }),
  remove: (id: string) => request<DocMeta>(`/admin/documents/${encodeURIComponent(id)}`, { method: "DELETE" }),
  changeAccess: (id: string, body: { visibility: string; allowed_departments: string[]; allowed_roles: Role[] }) =>
    request<DocMeta>(`/admin/documents/${encodeURIComponent(id)}/access`, json("PATCH", body)),
  users: () => request<User[]>("/admin/users"),
  updateUser: (id: string, body: Partial<Pick<User, "roles" | "department" | "active">>) => request<User>(`/admin/users/${encodeURIComponent(id)}`, json("PATCH", body)),
  audit: (limit = 200) => request<AuditEvent[]>(`/admin/audit?limit=${limit}`),
  diagnostics: (query: string, as_user_id: string | null, k: number) => request<Diagnostics>("/admin/diagnostics", json("POST", { query, as_user_id, k })),
  evaluation: () => request<EvalReport>("/admin/evaluation"),
};
