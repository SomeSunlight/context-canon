export type Coverage = {scope: string; availability: string; reason: string | null; observation: string | null};
export type Node = {
  address: string; object: string; kind: string; scope: string; revision: string | null;
  slot: string; label: string; availability: string; owner: string | null;
  owner_occurrence: string | null; locator: string | null; aliases: string[]; role: string;
};
export type Edge = {address: string; scope: string; kind: string; source: string; target: string;
  binding: {source_revision: string | null; target_revision: string | null; projection: string | null} | null};
export type Response = {
  observation: string; scope: {loaded: string[]; current: string | null}; coverage: Coverage[];
  nodes?: Node[]; edges?: Edge[]; node?: Node; detail?: Record<string, unknown>;
  page?: {offset: number; limit: number; observed_count: number; has_more: boolean; search_bound_reached?: boolean};
};
export type Query = {
  operation: "contexts" | "nodes" | "edges" | "lookup" | "detail" | "search" | "navigate" | "consumers";
  observation: string; loaded: string[]; current?: string; address?: string; text?: string;
  kinds?: string[]; roles?: string[]; incident?: boolean; offset?: number; limit?: number;
};

const KEY = "contextcanon-session";
const hash = window.location.hash;
if (hash.startsWith("#session=")) {
  sessionStorage.setItem(KEY, hash.slice("#session=".length));
  history.replaceState(null, "", "#/library");
}

export async function request(path: string, data?: unknown, signal?: AbortSignal): Promise<Response> {
  const token = sessionStorage.getItem(KEY);
  if (!token) throw new Error("No local session. Open the session URL printed by contextcanon gui.");
  const response = await fetch("/api/v1/" + path, {
    method: data === undefined ? "GET" : "POST",
    headers: {"Authorization": "Bearer " + token, ...(data === undefined ? {} : {"Content-Type": "application/json"})},
    body: data === undefined ? undefined : JSON.stringify(data),
    signal, cache: "no-store", credentials: "omit", redirect: "error",
  });
  const payload = await response.json();
  if (!response.ok) throw new Error(typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail));
  return payload as Response;
}

export function query(data: Query, signal?: AbortSignal) {
  return request("query", data, signal);
}
