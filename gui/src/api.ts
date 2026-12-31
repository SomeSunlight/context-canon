export type Coverage = {scope: string; availability: string; reason: string | null; observation: string | null};
export type Node = {
  address: string; object: string; kind: string; scope: string; revision: string | null;
  slot: string; label: string; availability: string; owner: string | null;
  owner_occurrence: string | null; locator: string | null; aliases: string[]; role: string;
};
export type Edge = {address: string; scope: string; kind: string; source: string; target: string;
  binding: {source_revision: string | null; target_revision: string | null; projection: string | null} | null};
export type Link = {edge: Edge; target: Node; in_scope: boolean; declaration: Record<string,unknown> | null};
export type DocumentContent = {status: "available"|"unavailable"; revision?: {sha256:string;size:number}; name?:string; carrier?:string|null; package_path?:string|null; text?:string|null; format?:"markdown"|"text"};
export type Response = {
  observation: string; scope: {loaded: string[]; current: string | null}; coverage: Coverage[];
  replacement?:string;
  tree_metadata?:Record<string,{label:string;group?:string;origin?:string;original?:string;comparison:"match"|"different"|"unknown"|null}>;
  sources?: Record<string,{location:string;revision:string|null;mode?:string;runtime?:string;upgrade_backup?:boolean;on_demand?:boolean;outputs?:import("./generated").Outputs}>;
  editable_scopes?: string[];
  processing_scopes?:string[];work_edit_scopes?:string[];processing_nodes?:Record<string,string[]>;
  registry_key?: string; registration_keys?: Record<string,string>;
  document?: DocumentContent; links?: Link[];
  explanation?: {status:"current"|"stale"|"not-authored"|"unavailable"; node:Node|null; detail:{text:string;rule_revision:string;current_rule_revision:string;stale:boolean}|null};
  preview?: {format:"markdown"; name:string; revision:{sha256:string;size:number}; text:string|null};
  resolution?: {status:string;target:Node|null;package_path?:string|null;fragment?:string|null};
  nodes?: Node[]; edges?: Edge[]; node?: Node; detail?: Record<string, unknown>;
  page?: {offset: number; limit: number; observed_count: number; has_more: boolean; search_bound_reached?: boolean; reveal?:"found"|"not-in-view"};
};
export type Query = {
  operation: "contexts" | "nodes" | "edges" | "lookup" | "detail" | "search" | "navigate" | "usages" | "consumers" | "document" | "links" | "download" | "resolve-link" | "context-preview" | "download-preview" | "rule-explanation";
  observation: string; loaded: string[]; selected?:string[]; current?: string; address?: string; text?: string;
  tree?:boolean; effective_tree?:boolean; kinds?: string[]; roles?: string[]; incident?: boolean; offset?: number; limit?: number;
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

export async function downloadDocument(data: Query, name: string, operation: "download"|"download-preview" = "download") {
  const token = sessionStorage.getItem(KEY);
  if (!token) throw new Error("No local session.");
  const response = await fetch("/api/v1/query", {
    method:"POST", headers:{"Authorization":"Bearer "+token,"Content-Type":"application/json"},
    body:JSON.stringify({...data,operation}), cache:"no-store", credentials:"omit", redirect:"error"
  });
  if (!response.ok) throw new Error((await response.json()).detail ?? "Download failed");
  const bytes = await response.blob();
  const url = URL.createObjectURL(bytes);
  const a = document.createElement("a");
  a.href=url; a.download=name.replace(/[\\/]/g,"_"); document.body.appendChild(a);
  a.click(); a.remove(); setTimeout(()=>URL.revokeObjectURL(url),1000);
}

export type RuleFields = {title:string;statement:string;why:string;group:string};
export type RuleEditResult = {status:"saved";receipt:unknown;library:Response|null;saved_node:Node|null;warning:string|null};
export function editRule(spec:Query, fields:RuleFields, create=false):Promise<RuleEditResult> {
  return saveElement(spec, fields, create?"create-rule":"edit-rule");
}
export type TopicTargetFields = {kind:"resource"|"context-node";intent:"required"|"optional";locator:string;why:string|null};
export type TopicFields = {group?:string;title:string;condition:string;targets:TopicTargetFields[]};
export async function readTopicDraft(spec:Query, signal?:AbortSignal):Promise<TopicFields> {
  return await request("topic-draft",{observation:spec.observation,loaded:spec.loaded,address:spec.address},signal) as unknown as TopicFields;
}
export function editTopic(spec:Query, fields:TopicFields, create=false):Promise<RuleEditResult> {
  return saveElement(spec, fields, create?"create-topic":"edit-topic");
}
export function editExplanation(spec:Query, text:string|null):Promise<RuleEditResult> {
  return saveElement(spec, {text}, "edit-explanation");
}
async function saveElement(spec:Query, fields:RuleFields|TopicFields|{text:string|null}, endpoint:string):Promise<RuleEditResult> {
  const token=sessionStorage.getItem(KEY);
  if(!token)throw new Error("No local session.");
  let response:globalThis.Response;
  try{
    response=await fetch("/api/v1/"+endpoint, {
      method:"POST",headers:{"Authorization":"Bearer "+token,"Content-Type":"application/json"},
      body:JSON.stringify({observation:spec.observation,loaded:spec.loaded,address:spec.address,...fields}),
      cache:"no-store",credentials:"omit",redirect:"error"
    });
  }catch{
    throw new Error("Save not confirmed. Refresh and inspect the authority before retrying.");
  }
  if(response.status>=500)throw new Error("Save not confirmed. Refresh and inspect the authority before retrying.");
  let data;
  try{data=await response.json();}catch{throw new Error("Save not confirmed. Refresh and inspect the authority before retrying.");}
  if(!response.ok)throw new Error(typeof data.detail==="string"?data.detail:JSON.stringify(data.detail));
  if(data.status!=="saved")throw new Error("Save not confirmed. Refresh and inspect before retrying.");
  return data as RuleEditResult;
}
